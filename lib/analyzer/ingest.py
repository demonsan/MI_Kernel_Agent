"""
ingest.py — raw capture directory -> normalized capture object (analyzer v0.1).

Detects and parses three source kinds into the CAPTURE_CONTRACT.md shape:
  - counter-collection CSV trees (per-group counter_collection.csv + agent_info.csv)
  - instruction-trace CSV/JSON (decoded timeline, per-address stats, ui_output)
  - power-telemetry CSV (periodic samples on their own clock)

Rules the normalizer obeys:
  - A field it cannot fill gets the explicit unknown marker, never 0, never a
    guess. 0 and null are never interchangeable.
  - Column order is never assumed: parsing is by header name.
  - Large integers survive exactly (Decimal -> int when integral).
  - The normalizer never asserts same_pass; the engine derives it.
  - Saturation is detected only from the rule pack's own saturation model
    (data), never from an engine-side constant.
  - config_archived=false forces programming_verified=false and
    slot_order_verified=false on everything from that source.
"""

from __future__ import annotations

import ast
import csv
import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Optional

from .model import RulePack

_GROUP_RE = re.compile(r"^g\d+$", re.IGNORECASE)
_DISPATCH_RE = re.compile(r"dispatch_(\d+)")


# ---------------------------------------------------------------------------
# numeric parsing (exact integers)
# ---------------------------------------------------------------------------

def _num(s: str) -> Optional[int | float]:
    """Parse a tool numeric string exactly: integral -> int, else float."""
    if s is None:
        return None
    t = str(s).strip().strip('"')
    if not t:
        return None
    try:
        d = Decimal(t)
    except InvalidOperation:
        return None
    if d == d.to_integral_value():
        return int(d)
    return float(d)


# The capture schema's raw_unit vocabulary has "unknown-semantics" for a unit
# that is not established; a rule-pack signal whose unit is "unknown" maps to
# that marker (recorded, not interpreted).
_RAW_UNIT_ENUM = frozenset({
    "instructions", "cycles", "requests", "bytes", "waves", "workgroups",
    "events", "nanoseconds", "hertz", "watts", "celsius", "dimensionless",
    "unit-of-paired-signal", "unknown-semantics",
})


def _raw_unit_for(sig: dict) -> str:
    unit = sig.get("unit", "unknown-semantics")
    if unit in _RAW_UNIT_ENUM:
        return unit
    return "unknown-semantics"


def _scalar(value, status: str = "observed", note: Optional[str] = None):
    out = {"value": value, "status": status}
    if note:
        out["note"] = note
    return out


def _scalar_auto(value):
    """A numeric scalar whose status follows the value: observed when present,
    unknown when absent (never observed-with-null)."""
    if value is None:
        return {"value": None, "status": "unknown"}
    return {"value": value, "status": "observed"}


def _text(value, status: str = "observed"):
    return {"value": value, "status": status}


def _text_auto(value):
    """A text scalar whose status follows the value: observed when present,
    unknown when absent (never observed-with-null)."""
    if value is None or (isinstance(value, str) and not value):
        return {"value": None, "status": "unknown"}
    return {"value": value, "status": "observed"}


# ---------------------------------------------------------------------------
# saturation model evaluation (data from the rule pack)
# ---------------------------------------------------------------------------

def _eval_ceiling_expression(expr: str, instance_count: int) -> Optional[int]:
    """Evaluate a pack-supplied ceiling expression like
    '(2^32 - 1) * instance_count'. '^' means power in these data expressions."""
    try:
        py = expr.replace("^", "**")
        tree = ast.parse(py, mode="eval")
        for node in ast.walk(tree):
            if not isinstance(node, (ast.Expression, ast.BinOp, ast.UnaryOp,
                                     ast.Add, ast.Sub, ast.Mult, ast.Div,
                                     ast.Pow, ast.USub, ast.UAdd,
                                     ast.Constant, ast.Name, ast.Load)):
                return None
            if isinstance(node, ast.Constant) and not isinstance(node.value, (int, float)):
                return None
            if isinstance(node, ast.Name) and node.id != "instance_count":
                return None
        env = {"__builtins__": {}}
        return int(eval(compile(tree, "<ceiling>", "eval"), env,
                       {"instance_count": instance_count}))
    except Exception:
        return None


def _detect_saturation(value: int | float, values_across_dispatches: list,
                        saturation_model: Optional[dict]) -> str:
    """Suspected saturation: the value is identical across every dispatch of
    the kernel AND at or above the minimal ceiling of the pack's own model
    (the instance_count=1 member of the model family). The engine contributes
    no register width of its own."""
    if not saturation_model:
        return "not-saturated"
    if saturation_model.get("ceiling_status") == "unknown":
        return "unknown"
    expr = saturation_model.get("ceiling_expression")
    if not isinstance(expr, str):
        return "unknown"
    minimal = _eval_ceiling_expression(expr, 1)
    if minimal is None:
        return "unknown"
    identical = len(values_across_dispatches) > 1 and all(
        v == values_across_dispatches[0] for v in values_across_dispatches
    )
    if identical and isinstance(value, (int, float)) and value >= minimal:
        return "suspected-saturated"
    return "not-saturated"


# ---------------------------------------------------------------------------
# CSV reading (header-based, order-independent)
# ---------------------------------------------------------------------------

def _read_csv(path: Path) -> list[dict]:
    """Header-based CSV reading; never assumes column order. Header names and
    values are stripped (some tools emit 'a, b, c' headers)."""
    with open(path, encoding="utf-8", errors="replace", newline="") as fh:
        rows = []
        for row in csv.DictReader(fh):
            rows.append({
                (k.strip() if isinstance(k, str) else k):
                    (v.strip() if isinstance(v, str) else v)
                for k, v in row.items()
            })
        return rows


def _find_files(root: Path, pattern: str) -> list:
    return sorted(root.rglob(pattern))


# ---------------------------------------------------------------------------
# main entry
# ---------------------------------------------------------------------------

def ingest_capture(root: str | Path, pack: RulePack,
                   capture_id: Optional[str] = None) -> dict:
    """Build the normalized capture object from a raw capture directory."""
    root = Path(root)
    if not root.is_dir():
        raise ValueError(f"capture root not found or not a directory: {root}")

    counter_files = [p for p in _find_files(root, "*_counter_collection.csv")]
    stats_files = [p for p in root.glob("stats_*.csv")]
    decoded_files = [p for p in root.glob("decoded_instructions.csv")]
    realtime_summary = [p for p in root.glob("*realtime-summary.csv")]
    realtime_raw = [p for p in root.glob("realtime.csv")]
    ui_dirs = [d for d in sorted(root.glob("ui_output_*")) if d.is_dir()]

    capture = _skeleton(capture_id or root.name, pack)

    if counter_files:
        _ingest_counter_collection(capture, root, pack, counter_files)
    if stats_files or decoded_files or ui_dirs:
        _ingest_instruction_trace(capture, root, pack, stats_files,
                                  decoded_files, ui_dirs)
    if realtime_summary or realtime_raw:
        _ingest_power_telemetry(capture, root, pack,
                                realtime_summary or realtime_raw)

    _register_unknowns(capture, pack)
    return capture


def _skeleton(capture_id: str, pack: RulePack) -> dict:
    return {
        "capture_id": capture_id,
        "schema_version": 1,
        "normalizer": {"name": "analyzer-ingest", "version": "0.1"},
        "ingested_utc": "1970-01-01T00:00:00Z",
        "target": {
            "target_id": _text(None, "unknown"),
            "architecture": _text(None, "unknown"),
            "stepping": _text(None, "unknown"),
            "device_instance": _text(None, "unknown"),
            "topology": [],
            "topology_source": "unknown",
        },
        "sources": [],
        "time_bases": [],
        "runs": [],
        "groups": [],
        "dispatches": [],
        "observations": [],
        "windows": [],
        "unknowns": [],
        "provenance": {
            "rule_pack_id": pack.rule_pack_id,
            "rule_pack_version": pack.rule_pack_version,
            "notes": [
                "Normalized by lib/analyzer/ingest.py; unknown fields carry "
                "explicit unknown markers, never 0.",
            ],
        },
    }


# ---------------------------------------------------------------------------
# counter-collection ingest
# ---------------------------------------------------------------------------

def _ingest_counter_collection(capture: dict, root: Path, pack: RulePack,
                               counter_files: list) -> None:
    ev2sig = {s.get("instrument_event_name"): s for s in pack.signals.values()
              if s.get("instrument_event_name")
              and s.get("source_kind") == "counter-collection"}

    # group files by (run, group)
    by_run_group: dict[tuple, list] = {}
    for f in counter_files:
        rel = f.relative_to(root).parts
        group = next((p for p in rel if _GROUP_RE.match(p)), None)
        if group is None:
            continue
        pre = rel[:rel.index(group)]
        run = pre[0] if pre else "run-1"
        by_run_group.setdefault((run, group), []).append(f)

    if not by_run_group:
        return

    all_runs = sorted({rg[0] for rg in by_run_group})

    for run in all_runs:
        run_id = f"{run}"
        counter_tb = f"tb-counter-{run_id}"
        wall_tb = f"tb-wall-{run_id}"
        source_id = f"src-{run_id}-counters"
        capture["sources"].append({
            "source_id": source_id,
            "source_kind": "counter-collection",
            "tool": {
                "name": _text("counter-collection-csv", "observed"),
                "version": _text(None, "unknown"),
                "version_status": "unknown",
            },
            "config_archived": False,
            "config_archived_evidence": None,
            "coverage": {
                "scope": "whole-device",
                "complete": True,
                "described": "Aggregated event counts per dispatch over the "
                             "collection window, grouped into passes",
            },
            "time_base_ref": counter_tb,
            "artifacts": [],
        })
        capture["runs"].append({
            "run_id": run_id,
            "source_id": source_id,
            "boot_epoch_id": None,
            "binary_id": None,
            "clock_regime_id": None,
            "process_id": _text(None, "unknown"),
        })
        capture["time_bases"].append({
            "time_base_id": counter_tb,
            "domain_id": f"counter-cycles-{run_id}",
            "domain_kind": "cycle-counter",
            "tick_unit": "cycles",
            "frequency": _scalar(None, "unknown"),
            "frequency_unit": "unknown",
            "frequency_status": "unknown",
            "frequency_window_ref": None,
            "correlated_domains": [],
            "window_is_larger_than_dispatch": None,
        })
        capture["time_bases"].append({
            "time_base_id": wall_tb,
            "domain_id": f"host-wall-{run_id}",
            "domain_kind": "host-wall",
            "tick_unit": "nanoseconds",
            "frequency": _scalar(None, "unknown"),
            "frequency_unit": "unknown",
            "frequency_status": "unknown",
            "frequency_window_ref": None,
            "correlated_domains": [],
            "window_is_larger_than_dispatch": None,
        })

    for (run, group) in sorted(by_run_group):
        run_id = f"{run}"
        source_id = f"src-{run_id}-counters"
        counter_tb = f"tb-counter-{run_id}"
        wall_tb = f"tb-wall-{run_id}"
        group_id = f"{run_id}:{group}"

        # read all csv files of this group
        rows: list[dict] = []
        for f in by_run_group[(run, group)]:
            rows.extend(_read_csv(f))
            capture_source = next(s for s in capture["sources"]
                                  if s["source_id"] == source_id)
            capture_source["artifacts"].append({
                "role": "counter-collection",
                "relative_path": str(f.relative_to(root)).replace("\\", "/"),
                "sha256": None,
            })
            agent = f.parent.glob("*_agent_info.csv")
            for af in agent:
                capture_source["artifacts"].append({
                    "role": "agent-info",
                    "relative_path": str(af.relative_to(root)).replace("\\", "/"),
                    "sha256": None,
                })
                _ingest_target_from_agent_info(capture, af)

        if not rows:
            continue

        # dispatch grouping: (Correlation_Id, Dispatch_Id, Kernel_Name)
        dispatch_rows: dict[tuple, list] = {}
        for r in rows:
            key = (r.get("Correlation_Id"), r.get("Dispatch_Id"), r.get("Kernel_Name"))
            dispatch_rows.setdefault(key, []).append(r)

        # majority kernel of this group (most dispatches; ties: lexicographic)
        kernel_counts: dict[str, int] = {}
        for (corr, disp, kname) in dispatch_rows:
            kernel_counts[kname or "?"] = kernel_counts.get(kname or "?", 0) + 1
        majority_kernel = sorted(kernel_counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]

        # per-signal values across majority-kernel dispatches (saturation,
        # positive controls)
        signal_values: dict[str, list] = {}
        for (corr, disp, kname), drows in dispatch_rows.items():
            if kname != majority_kernel:
                continue
            for r in drows:
                sig = ev2sig.get(r.get("Counter_Name"))
                if sig is None:
                    continue
                v = _num(r.get("Counter_Value"))
                if v is not None:
                    signal_values.setdefault(sig["signal_id"], []).append(v)

        positive_controls = sorted(
            sid for sid, vals in signal_values.items()
            if vals and all(v != 0 for v in vals)
        )

        # group record
        collected_signals = sorted({sig["signal_id"]
                                    for r in rows
                                    if (sig := ev2sig.get(r.get("Counter_Name")))})
        capture["groups"].append({
            "group_id": group_id,
            "run_id": run_id,
            "signal_refs": collected_signals,
            "slot_index": [
                {"signal_id": sid, "slot": _scalar(None, "unknown")}
                for sid in collected_signals
            ],
            "slot_order_verified": False,
            "positive_control_refs": positive_controls,
            "label_is_not_a_run": True,
        })

        # dispatches, windows, observations
        for (corr, disp, kname) in sorted(dispatch_rows, key=lambda k: (str(k[0]), str(k[1]))):
            drows = dispatch_rows[(corr, disp, kname)]
            dispatch_id = f"{run_id}:{group}:{disp}"
            window_id = f"win-{dispatch_id}"
            first = drows[0]
            start_ts = _num(first.get("Start_Timestamp"))
            end_ts = _num(first.get("End_Timestamp"))
            capture["windows"].append({
                "window_id": window_id,
                "kind": "kernel-window",
                "run_id": run_id,
                "time_base_ref": wall_tb,
                "start": _scalar_auto(start_ts),
                "end": _scalar_auto(end_ts),
                "derivation": "tool-reported",
                "iteration_count": _scalar(None, "unknown"),
                "boundary_evidence": _text(None, "unknown"),
                "contains_non_loop_work": "unknown",
            })
            capture["dispatches"].append({
                "dispatch_id": dispatch_id,
                "run_id": run_id,
                "group_id": group_id,
                "kernel_symbol": _text_auto(kname),
                "kernel_id": _text_auto(first.get("Kernel_Id")),
                "correlation_id": _text_auto(corr),
                "queue_id": _text_auto(first.get("Queue_Id")),
                "launch_config": {
                    "grid_size": _scalar_auto(_num(first.get("Grid_Size"))),
                    "workgroup_size": _scalar_auto(_num(first.get("Workgroup_Size"))),
                    "local_memory_block_size": _scalar_auto(_num(first.get("LDS_Block_Size"))),
                    "scratch_size": _scalar_auto(_num(first.get("Scratch_Size"))),
                    "vector_register_count": _scalar_auto(_num(first.get("VGPR_Count"))),
                    "accum_register_count": _scalar_auto(_num(first.get("Accum_VGPR_Count"))),
                    "scalar_register_count": _scalar_auto(_num(first.get("SGPR_Count"))),
                },
                "window_ref": window_id,
                "counting_windowed": "unknown",
            })
            for r in drows:
                sig = ev2sig.get(r.get("Counter_Name"))
                if sig is None:
                    continue
                sid = sig["signal_id"]
                v = _num(r.get("Counter_Value"))
                if v is None:
                    continue
                obs_id = f"obs-{dispatch_id}:{sid}"
                sat = _detect_saturation(
                    v, signal_values.get(sid, [v]), sig.get("saturation_model"))
                # pairing
                pairing = None
                if sig.get("requires_pairing"):
                    pr = sig.get("pairing_requirement") or {}
                    companion = pr.get("companion_signal_id")
                    satisfied = None
                    if companion in collected_signals:
                        satisfied = [f"obs-{dispatch_id}:{companion}"]
                    pairing = {
                        "requires": [companion] if companion else [],
                        "satisfied_by": satisfied,
                        "adjacency_required": bool(pr.get("adjacency_required")),
                        "adjacency_verified": False,
                    }
                obs = {
                    "observation_id": obs_id,
                    "signal_id": sid,
                    "signal_name_verbatim": r.get("Counter_Name") or "",
                    "signal_name_kind": sig.get("name_kind", "instrument-event-name"),
                    "source_id": source_id,
                    "run_id": run_id,
                    "group_id": group_id,
                    "dispatch_id": dispatch_id,
                    "value": _scalar(v),
                    "raw_unit": _raw_unit_for(sig),
                    "unit_status": sig.get("unit_status", "unknown"),
                    "aggregation_applied": sig.get("aggregation_default", "unknown"),
                    "aggregation_scope": sig.get("aggregation_scope", "unknown"),
                    "instance_count": _scalar(None, "unknown"),
                    "time_base_ref": counter_tb,
                    "window_ref": window_id,
                    "saturation_status": sat,
                    "pairing": pairing,
                    "programming_verified": False,
                    "dispersion": None,
                    "determinism_tag": _text(sig.get("determinism_tag"),
                                            "observed" if sig.get("determinism_tag")
                                            else "not-applicable"),
                    "constraint_tags": list(sig.get("constraint_tags") or []),
                    "disclosure_marking": _text(sig.get("disclosure_marking"),
                                                "observed" if sig.get("disclosure_marking")
                                                else "not-applicable"),
                    "validation_status": sig.get("validation_status", "unknown"),
                    "trace_field_role": "not-applicable",
                    "field_family": "counter",
                    "limiter_field_set_complete": None,
                    "result_field_excluded": None,
                    "zero_interpretation": None,
                }
                if v == 0:
                    same_block_controls = [
                        pc for pc in positive_controls
                        if (pack.signals.get(pc) or {}).get("block")
                        == sig.get("block")
                    ]
                    companion_saturated = False
                    if pairing and pairing.get("satisfied_by"):
                        for po in capture["observations"]:
                            if po["observation_id"] in pairing["satisfied_by"] \
                                    and po.get("saturation_status") in (
                                    "saturated", "suspected-saturated"):
                                companion_saturated = True
                    obs["zero_interpretation"] = {
                        "positive_control_present": bool(same_block_controls),
                        "positive_control_refs": same_block_controls,
                        "alternative_explanations": list(
                            sig.get("known_zero_explanations") or []),
                        "usable_as_negative_result": bool(same_block_controls)
                        and not companion_saturated,
                    }
                capture["observations"].append(obs)


def _ingest_target_from_agent_info(capture: dict, agent_csv: Path) -> None:
    rows = _read_csv(agent_csv)
    gpu = next((r for r in rows if r.get("Agent_Type") == "GPU"), None)
    if gpu is None:
        return
    target = capture["target"]
    if target["architecture"]["status"] != "observed":
        target["architecture"] = _text(gpu.get("Name"))
        target["target_id"] = _text(gpu.get("Gpu_Id"))
        target["device_instance"] = _text(gpu.get("Location_Id"))
        target["topology_source"] = "tool-reported"
        levels = [
            ("simd", gpu.get("Simd_Count")),
            ("cu", gpu.get("Cu_Count")),
            ("array", gpu.get("Array_Count")),
            ("xcc", gpu.get("Num_Xcc")),
            ("shader-banks", gpu.get("Num_Shader_Banks")),
            ("shader-arrays-per-engine", gpu.get("Simd_Arrays_Per_Engine")),
        ]
        target["topology"] = [
            {"level": lvl, "count": _scalar(_num(v))}
            for lvl, v in levels
        ]


# ---------------------------------------------------------------------------
# instruction-trace ingest
# ---------------------------------------------------------------------------

def _ingest_instruction_trace(capture: dict, root: Path, pack: RulePack,
                              stats_files: list, decoded_files: list,
                              ui_dirs: list) -> None:
    run_id = "trace-1"
    source_id = f"src-{run_id}-trace"
    trace_tb = f"tb-trace-{run_id}"
    wall_tb = f"tb-wall-{run_id}"
    tele_tb = f"tb-telemetry-{run_id}"

    capture["sources"].append({
        "source_id": source_id,
        "source_kind": "instruction-trace",
        "tool": {
            "name": _text("instruction-trace-csv", "observed"),
            "version": _text(None, "unknown"),
            "version_status": "unknown",
        },
        "config_archived": False,
        "config_archived_evidence": None,
        "coverage": {
            "scope": "slot-subset",
            "complete": False,
            "described": "A timestamped record of instruction executions over "
                         "a subset of the machine (per shader engine, per "
                         "SIMD, per slot, per wave)",
        },
        "time_base_ref": trace_tb,
        "artifacts": [],
    })
    capture["runs"].append({
        "run_id": run_id,
        "source_id": source_id,
        "boot_epoch_id": None,
        "binary_id": None,
        "clock_regime_id": None,
        "process_id": _text(None, "unknown"),
    })
    capture["time_bases"].append({
        "time_base_id": trace_tb,
        "domain_id": f"trace-cycles-{run_id}",
        "domain_kind": "cycle-counter",
        "tick_unit": "cycles",
        "frequency": _scalar(None, "unknown"),
        "frequency_unit": "unknown",
        "frequency_status": "derived-from-correlation",
        "frequency_window_ref": None,
        "correlated_domains": [
            {
                "other_domain_id": f"wall-clock-{run_id}",
                "evidence": "paired-samples-in-capture",
                "window_ref": None,
            }
        ],
        "window_is_larger_than_dispatch": None,
    })
    capture["time_bases"].append({
        "time_base_id": wall_tb,
        "domain_id": f"wall-clock-{run_id}",
        "domain_kind": "host-wall",
        "tick_unit": "nanoseconds",
        "frequency": _scalar(None, "unknown"),
        "frequency_unit": "unknown",
        "frequency_status": "unknown",
        "frequency_window_ref": None,
        "correlated_domains": [
            {
                "other_domain_id": f"trace-cycles-{run_id}",
                "evidence": "paired-samples-in-capture",
                "window_ref": None,
            }
        ],
        "window_is_larger_than_dispatch": None,
    })
    capture["time_bases"].append({
        "time_base_id": tele_tb,
        "domain_id": f"telemetry-clock-{run_id}",
        "domain_kind": "sample-index",
        "tick_unit": "samples",
        "frequency": _scalar(None, "unknown"),
        "frequency_unit": "unknown",
        "frequency_status": "unknown",
        "frequency_window_ref": None,
        "correlated_domains": [],
        "window_is_larger_than_dispatch": None,
    })

    src = capture["sources"][-1]

    # dispatch identity from ui_output dirs / stats filenames
    dispatch_ids: list[str] = []
    for d in ui_dirs:
        m = _DISPATCH_RE.search(d.name)
        dispatch_ids.append(m.group(1) if m else d.name)
    for f in stats_files:
        m = _DISPATCH_RE.search(f.name)
        if m and m.group(1) not in dispatch_ids:
            dispatch_ids.append(m.group(1))
    if not dispatch_ids:
        dispatch_ids = ["1"]
    dispatch_ids = sorted(set(dispatch_ids))

    group_id = f"{run_id}:trace"
    trace_signal_ids = sorted(
        sid for sid, s in pack.signals.items()
        if s.get("source_kind") == "instruction-trace"
    )
    capture["groups"].append({
        "group_id": group_id,
        "run_id": run_id,
        "signal_refs": [],
        "slot_index": [],
        "slot_order_verified": False,
        "positive_control_refs": [],
        "label_is_not_a_run": True,
    })

    # timeline bounds from decoded_instructions.csv
    timeline_start = None
    timeline_end = None
    for f in decoded_files:
        src["artifacts"].append({
            "role": "decoded-timeline",
            "relative_path": str(f.relative_to(root)).replace("\\", "/"),
            "sha256": None,
        })
        times = []
        with open(f, encoding="utf-8", errors="replace", newline="") as fh:
            for r in csv.DictReader(fh):
                t = _num(r.get("time"))
                if t is not None:
                    times.append(t)
        if times:
            timeline_start = min(times) if timeline_start is None else min(timeline_start, min(times))
            timeline_end = max(times) if timeline_end is None else max(timeline_end, max(times))

    # clock correlation pairs from realtime.csv (no header: shader_clock, realtime_clock)
    pair_count = 0
    for f in root.glob("realtime.csv"):
        src["artifacts"].append({
            "role": "clock-correlation-samples",
            "relative_path": str(f.relative_to(root)).replace("\\", "/"),
            "sha256": None,
        })
        with open(f, encoding="utf-8", errors="replace", newline="") as fh:
            for row in csv.reader(fh):
                if len(row) >= 2 and _num(row[0]) is not None and _num(row[1]) is not None:
                    pair_count += 1

    for did in dispatch_ids:
        dispatch_id = f"{run_id}:trace:{did}"
        window_id = f"win-{dispatch_id}"
        kernel_name = _kernel_from_ui(root, ui_dirs, did)
        capture["windows"].append({
            "window_id": window_id,
            "kind": "kernel-window",
            "run_id": run_id,
            "time_base_ref": trace_tb,
            "start": _scalar_auto(timeline_start),
            "end": _scalar_auto(timeline_end),
            "derivation": "derived-from-trace",
            "iteration_count": _scalar(None, "unknown"),
            "boundary_evidence": _text(None, "unknown"),
            "contains_non_loop_work": "unknown",
        })
        lc = _launch_config_from_ui(root, ui_dirs, did)
        capture["dispatches"].append({
            "dispatch_id": dispatch_id,
            "run_id": run_id,
            "group_id": group_id,
            "kernel_symbol": _text_auto(kernel_name),
            "kernel_id": _text(None, "unknown"),
            "correlation_id": _text(None, "unknown"),
            "queue_id": _text(None, "unknown"),
            "launch_config": lc,
            "window_ref": window_id,
            "counting_windowed": "unknown",
        })

        # per-address observations from stats CSV
        for f in stats_files:
            m = _DISPATCH_RE.search(f.name)
            if m and m.group(1) != did:
                continue
            src["artifacts"].append({
                "role": "per-address-stats",
                "relative_path": str(f.relative_to(root)).replace("\\", "/"),
                "sha256": None,
            })
            _emit_trace_observations(capture, root, pack, f, run_id, group_id,
                                     source_id, trace_tb, dispatch_id, window_id)

    # window-level observation for the pack's *.instruction_timestamp signal
    for sid in trace_signal_ids:
        if sid.endswith("instruction_timestamp") and timeline_end is not None:
            capture["observations"].append(_trace_obs(
                run_id, group_id, source_id, trace_tb,
                f"{run_id}:trace:{dispatch_ids[0]}", sid,
                timeline_end, "timestamp", pack,
            ))
        if sid.endswith("wave_state_timeline"):
            n_states = _wave_state_count(root, ui_dirs)
            if n_states is not None:
                capture["observations"].append(_trace_obs(
                    run_id, group_id, source_id, trace_tb,
                    f"{run_id}:trace:{dispatch_ids[0]}", sid,
                    n_states, "state", pack,
                ))
        if sid.endswith("clock_correlation") and pair_count > 0:
            capture["observations"].append(_trace_obs(
                run_id, group_id, source_id, trace_tb,
                f"{run_id}:trace:{dispatch_ids[0]}", sid,
                pair_count, "timestamp", pack,
            ))

    # record collected trace signals on the group
    collected = sorted({o["signal_id"] for o in capture["observations"]
                         if o.get("source_id") == source_id})
    for g in capture["groups"]:
        if g["group_id"] == group_id:
            g["signal_refs"] = collected
            g["slot_index"] = [{"signal_id": s, "slot": _scalar(None, "unknown")}
                               for s in collected]


def _trace_obs(run_id, group_id, source_id, tb, dispatch_id, sid, value,
               role, pack: RulePack) -> dict:
    sig = pack.signals.get(sid) or {}
    return {
        "observation_id": f"obs-{dispatch_id}:{sid}",
        "signal_id": sid,
        "signal_name_verbatim": sig.get("instrument_event_name") or sid,
        "signal_name_kind": sig.get("name_kind", "tool-column"),
        "source_id": source_id,
        "run_id": run_id,
        "group_id": group_id,
        "dispatch_id": dispatch_id,
        "value": _scalar(value),
        "raw_unit": _raw_unit_for(sig),
        "unit_status": sig.get("unit_status", "unknown"),
        "aggregation_applied": sig.get("aggregation_default", "none"),
        "aggregation_scope": sig.get("aggregation_scope", "per-instruction-address"),
        "instance_count": _scalar(None, "unknown"),
        "time_base_ref": tb,
        "window_ref": None,
        "saturation_status": "not-saturated",
        "pairing": None,
        "programming_verified": False,
        "dispersion": None,
        "determinism_tag": _text(None, "not-applicable"),
        "constraint_tags": [],
        "disclosure_marking": _text(None, "not-applicable"),
        "validation_status": sig.get("validation_status", "unknown"),
        "trace_field_role": role,
        "field_family": "counter",
        "limiter_field_set_complete": None,
        "result_field_excluded": None,
        "zero_interpretation": None,
    }


def _emit_trace_observations(capture, root, pack, stats_csv, run_id, group_id,
                             source_id, trace_tb, dispatch_id, window_id) -> None:
    rows = _read_csv(stats_csv)
    sig_by_suffix = {}
    for sid, s in pack.signals.items():
        if s.get("source_kind") == "instruction-trace":
            sig_by_suffix[sid.rsplit(".", 1)[-1]] = sid
    col_map = {
        "Latency": "latency",
        "Stall": "stall",
        "Hitcount": "hitcount",
        "Idle": "idle",
    }
    for i, r in enumerate(rows):
        for col, suffix in col_map.items():
            sid = sig_by_suffix.get(suffix)
            if sid is None:
                continue
            v = _num(r.get(col))
            if v is None:
                continue
            sig = pack.signals.get(sid) or {}
            obs = {
                "observation_id": f"obs-{dispatch_id}:a{i:05d}:{sid}",
                "signal_id": sid,
                "signal_name_verbatim": col,
                "signal_name_kind": "tool-column",
                "source_id": source_id,
                "run_id": run_id,
                "group_id": group_id,
                "dispatch_id": dispatch_id,
                "value": _scalar(v),
                "raw_unit": _raw_unit_for(sig),
                "unit_status": sig.get("unit_status", "unknown"),
                "aggregation_applied": sig.get("aggregation_default", "none"),
                "aggregation_scope": "per-instruction-address",
                "instance_count": _scalar(None, "unknown"),
                "time_base_ref": trace_tb,
                "window_ref": window_id,
                "saturation_status": "not-saturated",
                "pairing": None,
                "programming_verified": False,
                "dispersion": None,
                "determinism_tag": _text(None, "not-applicable"),
                "constraint_tags": [],
                "disclosure_marking": _text(None, "not-applicable"),
                "validation_status": sig.get("validation_status", "unknown"),
                "trace_field_role": {
                    "latency": "latency-inclusive-of-stall",
                    "stall": "stall",
                    "hitcount": "execution-count",
                    "idle": "idle",
                }.get(suffix, "unknown-semantics"),
                "field_family": "counter",
                "limiter_field_set_complete": None,
                "result_field_excluded": None,
                "zero_interpretation": None,
            }
            if v == 0:
                obs["zero_interpretation"] = {
                    "positive_control_present": False,
                    "positive_control_refs": [],
                    "alternative_explanations": list(
                        sig.get("known_zero_explanations") or []),
                    "usable_as_negative_result": False,
                }
            capture["observations"].append(obs)


def _kernel_from_ui(root: Path, ui_dirs: list, dispatch_id: str) -> Optional[str]:
    for d in ui_dirs:
        if dispatch_id in d.name:
            for name in ("code.json", "wstates2.json", "wstates3.json", "wstates4.json"):
                f = d / name
                if not f.is_file():
                    continue
                try:
                    data = json.loads(f.read_text(encoding="utf-8", errors="replace"))
                except (json.JSONDecodeError, OSError):
                    continue
                for ev in data.get("events", {}).get("0", []) if isinstance(data.get("events"), dict) else []:
                    if ev.get("kind") == "dispatch" and ev.get("kernel_name"):
                        return ev.get("kernel_name")
    return None


def _launch_config_from_ui(root: Path, ui_dirs: list, dispatch_id: str) -> dict:
    lc = {
        "grid_size": _scalar(None, "unknown"),
        "workgroup_size": _scalar(None, "unknown"),
        "local_memory_block_size": _scalar(None, "unknown"),
        "scratch_size": _scalar(None, "unknown"),
        "vector_register_count": _scalar(None, "unknown"),
        "accum_register_count": _scalar(None, "unknown"),
        "scalar_register_count": _scalar(None, "unknown"),
    }
    for d in ui_dirs:
        if dispatch_id not in d.name:
            continue
        for name in ("code.json", "wstates2.json"):
            f = d / name
            if not f.is_file():
                continue
            try:
                data = json.loads(f.read_text(encoding="utf-8", errors="replace"))
            except (json.JSONDecodeError, OSError):
                continue
            events = data.get("events")
            if not isinstance(events, dict):
                continue
            for evs in events.values():
                for ev in evs:
                    if ev.get("kind") == "dispatch":
                        if ev.get("thread_dim_x") is not None:
                            lc["grid_size"] = _scalar(_num(ev.get("thread_dim_x")))
                        if ev.get("vgprs") is not None:
                            lc["vector_register_count"] = _scalar(_num(ev.get("vgprs")))
                        if ev.get("sgprs") is not None:
                            lc["scalar_register_count"] = _scalar(_num(ev.get("sgprs")))
                        if ev.get("lds_size") is not None:
                            lc["local_memory_block_size"] = _scalar(_num(ev.get("lds_size")))
                        return lc
    return lc


def _wave_state_count(root: Path, ui_dirs: list) -> Optional[int]:
    total = 0
    found = False
    for d in ui_dirs:
        for f in sorted(d.glob("wstates*.json")):
            try:
                data = json.loads(f.read_text(encoding="utf-8", errors="replace"))
            except (json.JSONDecodeError, OSError):
                continue
            states = data.get("state")
            if isinstance(states, list):
                total += len(states)
                found = True
    return total if found else None


# ---------------------------------------------------------------------------
# power-telemetry ingest
# ---------------------------------------------------------------------------

def _ingest_power_telemetry(capture: dict, root: Path, pack: RulePack,
                            telemetry_files: list) -> None:
    run_id = "trace-1"
    source_id = f"src-{run_id}-telemetry"
    tele_tb = f"tb-telemetry-{run_id}"
    if not any(tb["time_base_id"] == tele_tb for tb in capture["time_bases"]):
        capture["time_bases"].append({
            "time_base_id": tele_tb,
            "domain_id": f"telemetry-clock-{run_id}",
            "domain_kind": "sample-index",
            "tick_unit": "samples",
            "frequency": _scalar(None, "unknown"),
            "frequency_unit": "unknown",
            "frequency_status": "unknown",
            "frequency_window_ref": None,
            "correlated_domains": [],
            "window_is_larger_than_dispatch": None,
        })
    capture["sources"].append({
        "source_id": source_id,
        "source_kind": "power-telemetry",
        "tool": {
            "name": _text("power-telemetry-csv", "observed"),
            "version": _text(None, "unknown"),
            "version_status": "unknown",
        },
        "config_archived": False,
        "config_archived_evidence": None,
        "coverage": {
            "scope": "sampled-periodic",
            "complete": None,
            "described": "Periodically sampled device-level state on its own "
                         "sampling clock",
        },
        "time_base_ref": tele_tb,
        "artifacts": [],
    })
    src = capture["sources"][-1]

    group_id = f"{run_id}:telemetry"
    sig_by_suffix = {}
    for sid, s in pack.signals.items():
        if s.get("source_kind") == "power-telemetry":
            sig_by_suffix[sid.rsplit(".", 1)[-1]] = sid

    window_id = f"win-{group_id}"
    samples: list[tuple] = []  # (sample_index, timestamp, value, signal_id)
    for f in telemetry_files:
        src["artifacts"].append({
            "role": "telemetry-samples",
            "relative_path": str(f.relative_to(root)).replace("\\", "/"),
            "sha256": None,
        })
        rows = _read_csv(f)
        for i, r in enumerate(rows):
            ts = _num(r.get("realtime_clock"))
            freq = _num(r.get("gfx frequency"))
            sid = sig_by_suffix.get("gfxclk_effective")
            if sid is not None and freq is not None:
                samples.append((i, ts, freq, sid))
    if not samples:
        return

    capture["windows"].append({
        "window_id": window_id,
        "kind": "telemetry-window",
        "run_id": run_id,
        "time_base_ref": tele_tb,
        "start": _scalar_auto(samples[0][1]),
        "end": _scalar_auto(samples[-1][1]),
        "derivation": "tool-reported",
        "iteration_count": _scalar(None, "unknown"),
        "boundary_evidence": _text(None, "unknown"),
        "contains_non_loop_work": "unknown",
    })
    capture["groups"].append({
        "group_id": group_id,
        "run_id": run_id,
        "signal_refs": sorted({s[3] for s in samples}),
        "slot_index": [],
        "slot_order_verified": False,
        "positive_control_refs": [],
        "label_is_not_a_run": True,
    })
    for (i, ts, freq, sid) in samples:
        sig = pack.signals.get(sid) or {}
        capture["observations"].append({
            "observation_id": f"obs-{group_id}:s{i:05d}:{sid}",
            "signal_id": sid,
            "signal_name_verbatim": "gfx frequency",
            "signal_name_kind": "tool-column",
            "source_id": source_id,
            "run_id": run_id,
            "group_id": group_id,
            "dispatch_id": None,
            "value": _scalar(freq),
            "raw_unit": _raw_unit_for(sig),
            "unit_status": sig.get("unit_status", "unknown"),
            "aggregation_applied": "none",
            "aggregation_scope": "per-sample",
            "instance_count": _scalar(None, "unknown"),
            "time_base_ref": tele_tb,
            "window_ref": window_id,
            "saturation_status": "not-saturated",
            "pairing": None,
            "programming_verified": False,
            "dispersion": None,
            "determinism_tag": _text(None, "not-applicable"),
            "constraint_tags": [],
            "disclosure_marking": _text(None, "not-applicable"),
            "validation_status": sig.get("validation_status", "unknown"),
            "trace_field_role": "not-applicable",
            "field_family": "frequency",
            "limiter_field_set_complete": None,
            "result_field_excluded": None,
            "zero_interpretation": None,
        })


# ---------------------------------------------------------------------------
# unknowns register
# ---------------------------------------------------------------------------

def _register_unknowns(capture: dict, pack: RulePack) -> None:
    collected = {o.get("signal_id") for o in capture["observations"]}
    for sid in sorted(pack.signals):
        if sid in collected:
            continue
        sig = pack.signals[sid]
        capture["unknowns"].append({
            "ref": f"signals/{sid}",
            "kind": "not-collected",
            "subject": sid,
            "why": f"Signal {sid} was not selected in this capture "
                   f"(binding_status={sig.get('binding_status')}).",
            "would_close_it": f"Design a collection pass containing {sid} "
                              f"and its required companions.",
            "blocks": [f"signal:{sid}"],
        })
    for s in capture["sources"]:
        if not s.get("config_archived"):
            capture["unknowns"].append({
                "ref": f"sources/{s.get('source_id')}/config_archived",
                "kind": "not-present-in-capture",
                "subject": s.get("source_id"),
                "why": "The instrument's runtime configuration was not "
                       "archived with the capture.",
                "would_close_it": "Archive the profiler runtime configuration "
                                   "alongside the capture.",
                "blocks": ["question:selector-programming-verified",
                           "conversion:C6"],
            })
    for d in capture["dispatches"]:
        if d.get("counting_windowed") == "unknown":
            capture["unknowns"].append({
                "ref": f"dispatches/{d.get('dispatch_id')}/counting_windowed",
                "kind": "unknown",
                "subject": d.get("dispatch_id"),
                "why": "Whether per-wave counter masking/windowing was active "
                       "is not stated by any capture artifact.",
                "would_close_it": None,
                "blocks": ["question:counter-windowing-completeness"],
            })
            break
    capture["unknowns"].sort(key=lambda u: u.get("ref", ""))