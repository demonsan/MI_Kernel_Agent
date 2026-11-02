#!/usr/bin/env python3
"""rocprof_io.py — read rocprofv3 CSV output trees without guessing.

Reads, by header name (never by column position):
  *_kernel_trace.csv        one row per dispatch (timestamps + launch geometry)
  *_counter_collection.csv  one row per (dispatch, counter)
  *_agent_info.csv          one row per agent (CPU and GPU)

A capture "pass" is the directory that holds one counter_collection.csv set
(rocprofv3 -i input.txt writes pmc_1/, pmc_2/, ...; each is a separate replay).
Values from different passes are never merged into one dispatch: different
replays are different executions.

Stdlib only; no GPU, no network.
"""

from __future__ import annotations

import csv
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path

GEOMETRY_FIELDS = ("Grid_Size", "Workgroup_Size", "LDS_Block_Size", "Scratch_Size", "VGPR_Count",
                   "Accum_VGPR_Count", "SGPR_Count")
XYZ = ("X", "Y", "Z")


def num(text):
    """Exact numeric parse: integral -> int, else float, empty/garbage -> None (never 0)."""
    if text is None:
        return None
    t = str(text).strip().strip('"')
    if not t:
        return None
    try:
        d = Decimal(t)
    except InvalidOperation:
        return None
    return int(d) if d == d.to_integral_value() else float(d)


def read_csv(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return [{(k or "").strip(): v for k, v in row.items()} for row in csv.DictReader(fh)]


@dataclass
class Dispatch:
    pass_id: str
    dispatch_id: int
    kernel_name: str
    agent: str | None = None
    start_ns: int | None = None
    end_ns: int | None = None
    geometry: dict = field(default_factory=dict)      # Grid_Size, Workgroup_Size, VGPR_Count, ...
    counters: dict = field(default_factory=dict)      # Counter_Name -> value (this pass only)
    sources: set = field(default_factory=set)         # which files contributed

    @property
    def duration_ns(self):
        if self.start_ns is None or self.end_ns is None:
            return None
        return self.end_ns - self.start_ns


@dataclass
class Capture:
    root: Path
    agents: dict = field(default_factory=dict)        # node id (str) -> agent_info row (numbers parsed)
    passes: dict = field(default_factory=dict)        # pass_id -> {dispatch_id: Dispatch}
    files: list = field(default_factory=list)
    warnings: list = field(default_factory=list)

    def dispatches(self, kernel_regex: str | None = None):
        rx = re.compile(kernel_regex) if kernel_regex else None
        for pass_id in sorted(self.passes):
            for did in sorted(self.passes[pass_id]):
                d = self.passes[pass_id][did]
                if rx is None or rx.search(d.kernel_name) or rx.search(demangle(d.kernel_name)):
                    yield d

    def gpu_agent(self, agent_label: str | None = None) -> dict | None:
        """agent_label like 'Agent 4' (kernel trace) -> agent_info row with Node_Id 4."""
        gpus = {k: v for k, v in self.agents.items() if str(v.get("Agent_Type", "")).upper() == "GPU"}
        if agent_label:
            m = re.search(r"(\d+)", str(agent_label))
            if m and m.group(1) in gpus:
                return gpus[m.group(1)]
        return next(iter(gpus.values()), None)


def _pass_id(root: Path, file: Path) -> str:
    rel = file.parent.relative_to(root)
    parts = [p for p in rel.parts]
    for p in parts:
        if re.fullmatch(r"pmc_\d+", p, re.IGNORECASE):
            return p.lower()
    return "/".join(parts) or "."


def load_capture(root: str | Path) -> Capture:
    root = Path(root).resolve()
    cap = Capture(root=root)
    if not root.exists():
        raise FileNotFoundError(root)
    traces = sorted(root.rglob("*kernel_trace.csv"))
    counters = sorted(root.rglob("*counter_collection.csv"))
    agents = sorted(root.rglob("*agent_info.csv"))
    cap.files = [str(p.relative_to(root)) for p in traces + counters + agents]
    if not traces and not counters:
        db = sorted(root.rglob("*.db"))
        hint = f" Found {len(db)} .db file(s): rocprofv3 wrote the rocpd SQLite format; re-run with --output-format csv or convert it to CSV first." if db else ""
        cap.warnings.append("no *_kernel_trace.csv or *_counter_collection.csv under the capture root." + hint)

    for f in agents:
        for row in read_csv(f):
            node = str(row.get("Node_Id", "")).strip()
            if node:
                cap.agents.setdefault(node, {k: (num(v) if num(v) is not None else v) for k, v in row.items()})

    def get(pass_id, did, name, agent=None):
        bucket = cap.passes.setdefault(pass_id, {})
        d = bucket.get(did)
        if d is None:
            d = bucket[did] = Dispatch(pass_id=pass_id, dispatch_id=did, kernel_name=name, agent=agent)
        return d

    for f in traces:
        pid = _pass_id(root, f)
        for row in read_csv(f):
            did = num(row.get("Dispatch_Id"))
            if did is None:
                cap.warnings.append(f"{f.name}: row without Dispatch_Id skipped")
                continue
            d = get(pid, did, row.get("Kernel_Name", ""), row.get("Agent_Id"))
            d.sources.add("kernel_trace")
            d.start_ns, d.end_ns = num(row.get("Start_Timestamp")), num(row.get("End_Timestamp"))
            geo = d.geometry
            for key in ("LDS_Block_Size", "Scratch_Size", "VGPR_Count", "Accum_VGPR_Count", "SGPR_Count"):
                if num(row.get(key)) is not None:
                    geo[key] = num(row.get(key))
            for kind in ("Grid_Size", "Workgroup_Size"):
                dims = [num(row.get(f"{kind}_{a}")) for a in XYZ]
                if all(v is not None for v in dims):
                    geo[f"{kind}_XYZ"] = dims
                    geo[kind] = dims[0] * dims[1] * dims[2]

    for f in counters:
        pid = _pass_id(root, f)
        for row in read_csv(f):
            did = num(row.get("Dispatch_Id"))
            name = (row.get("Counter_Name") or "").strip()
            if did is None or not name:
                continue
            d = get(pid, did, row.get("Kernel_Name", ""), row.get("Agent_Id"))
            d.sources.add("counter_collection")
            value = num(row.get("Counter_Value"))
            if name in d.counters and d.counters[name] != value:
                cap.warnings.append(f"{pid} dispatch {did}: {name} appears twice with different values; kept the first")
            else:
                d.counters[name] = value
            for key in GEOMETRY_FIELDS:
                if key not in d.geometry and num(row.get(key)) is not None:
                    d.geometry[key] = num(row.get(key))
            if d.start_ns is None:
                d.start_ns, d.end_ns = num(row.get("Start_Timestamp")), num(row.get("End_Timestamp"))
    return cap


_DEMANGLE_CACHE: dict[str, str] = {}


def demangle(name: str) -> str:
    """Best effort via llvm-cxxfilt / c++filt; returns the input unchanged if unavailable."""
    if not name or not name.startswith("_Z"):
        return name
    if name in _DEMANGLE_CACHE:
        return _DEMANGLE_CACHE[name]
    tool = shutil.which("llvm-cxxfilt") or shutil.which("c++filt")
    out = name
    if tool:
        try:
            out = subprocess.run([tool, name], capture_output=True, text=True, timeout=5).stdout.strip() or name
        except (OSError, subprocess.SubprocessError):
            out = name
    _DEMANGLE_CACHE[name] = out
    return out


def short_name(name: str, width: int = 60) -> str:
    n = demangle(name)
    return n if len(n) <= width else n[: width - 1] + "…"
