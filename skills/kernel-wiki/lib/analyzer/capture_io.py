"""
capture_io.py — load + validate a normalized capture (analyzer v0.1).

Validates against references/analyzer/capture.schema.json, then applies the
CAPTURE_CONTRACT.md section 13 semantic rules. Raises CaptureInvalid (exit 3).

Unknown and zero are distinct throughout: a scalar carrying status="observed"
must have a non-null value, any other status must carry value=null, and an
observed zero requires a zero_interpretation object.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional

from .model import Capture, CaptureInvalid, ABSENCE_KINDS, PRECONDITION_IDS
from .schema import validate

_REPO_ROOT = Path(__file__).resolve().parents[2]
CAPTURE_SCHEMA_PATH = _REPO_ROOT / "references" / "analyzer" / "capture.schema.json"

# Fields that use the {value, status} scalar shape anywhere in the capture.
_SCALAR_STATUSES = ABSENCE_KINDS | {"observed"}


def _absence_status(scalar: Any) -> str:
    if isinstance(scalar, dict):
        return str(scalar.get("status", ""))
    return ""


def load_capture(path: str | Path, pack: Any = None) -> Capture:
    """Read JSON, validate against capture.schema.json, then apply the
    CAPTURE_CONTRACT section 13 semantic rules. Raises CaptureInvalid.

    ``pack`` (a RulePack) enables the rules that need the pack:
    rule 2 (signal_id membership) and rule 8 (raw_unit defined by the pack).
    """
    p = Path(path)
    if not p.is_file():
        raise CaptureInvalid(f"capture file not found: {p}")
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise CaptureInvalid(f"capture is not valid JSON: {p}: {e}") from e
    return load_capture_dict(raw, pack=pack, path=p)


def load_capture_dict(raw: dict, pack: Any = None,
                      path: Optional[Path] = None) -> Capture:
    """Validate an already-parsed capture dict (same rules as load_capture)."""
    if not isinstance(raw, dict):
        raise CaptureInvalid("capture must be a JSON object")

    schema = json.loads(CAPTURE_SCHEMA_PATH.read_text(encoding="utf-8"))
    errs = validate(raw, schema, path="$")
    if errs:
        raise CaptureInvalid(
            "capture schema validation failed: " + "; ".join(errs[:20])
        )

    sem_errs = semantic_check(raw, pack=pack)
    if sem_errs:
        raise CaptureInvalid(
            "capture semantic rules (CAPTURE_CONTRACT section 13) failed: "
            + "; ".join(sem_errs[:20])
        )

    return Capture(raw=raw, path=path)


def semantic_check(raw: dict, pack: Any = None) -> list[str]:
    """The CAPTURE_CONTRACT section 13 rules 1-8, as explicit checks."""
    errs: list[str] = []

    # ---- rule 1: observed requires a value; absence requires null ----------
    def _check_scalar(scalar: Any, where: str) -> None:
        if not isinstance(scalar, dict):
            errs.append(f"{where}: scalar field must be an object, got {type(scalar).__name__}")
            return
        value = scalar.get("value")
        status = scalar.get("status")
        if status not in _SCALAR_STATUSES:
            errs.append(f"{where}: invalid scalar status {status!r}")
            return
        if status == "observed":
            if value is None:
                errs.append(
                    f"{where}: status=observed but value is null "
                    f"(a missing field must carry an absence status, never 0 or null-as-value)"
                )
        elif value is not None:
            errs.append(
                f"{where}: status={status!r} but value is {value!r} "
                f"(absence must be null; 0 and null are never interchangeable)"
            )

    _walk_scalars(raw, "$", _check_scalar)

    # ---- rule 2: every signal_id must exist in the loaded rule pack --------
    if pack is not None:
        for i, obs in enumerate(raw.get("observations", [])):
            sid = obs.get("signal_id")
            if sid not in pack.signals:
                errs.append(
                    f"$.observations[{i}]: signal_id {sid!r} is absent from the loaded rule pack"
                )

    # ---- rule 3: observed zero requires zero_interpretation ----------------
    for i, obs in enumerate(raw.get("observations", [])):
        value = obs.get("value", {})
        if isinstance(value, dict) and value.get("status") == "observed" and value.get("value") == 0:
            zi = obs.get("zero_interpretation")
            if not isinstance(zi, dict):
                errs.append(
                    f"$.observations[{i}] ({obs.get('observation_id')}): observed zero "
                    f"without a zero_interpretation object"
                )

    # ---- rule 4: the normalizer must never assert same_pass ----------------
    def _find_same_pass(node: Any, where: str) -> None:
        if isinstance(node, dict):
            for k, v in node.items():
                if k == "same_pass":
                    errs.append(
                        f"{where}: normalizer asserted 'same_pass'; the engine derives it"
                    )
                _find_same_pass(v, f"{where}.{k}")
        elif isinstance(node, list):
            for i, item in enumerate(node):
                _find_same_pass(item, f"{where}[{i}]")

    _find_same_pass(raw, "$")

    # ---- rule 5: mainloop-steady windows must exclude non-loop work --------
    for i, win in enumerate(raw.get("windows", [])):
        if win.get("kind") == "mainloop-steady":
            if win.get("contains_non_loop_work") != "false":
                errs.append(
                    f"$.windows[{i}] ({win.get('window_id')}): mainloop-steady window with "
                    f"contains_non_loop_work={win.get('contains_non_loop_work')!r} (must be 'false')"
                )

    # ---- rule 6: sum-over-instances without instance_count, when a
    #      conversion requiring C3 references the signal ---------------------
    if pack is not None:
        c3_signals: set[str] = set()
        for metric in pack.metrics.values():
            if "C3" in (metric.get("conversions") or []):
                for sid in (metric.get("required_signals") or []):
                    c3_signals.add(sid)
                for sid in (metric.get("denominator_signal_ids") or []):
                    c3_signals.add(sid)
        for i, obs in enumerate(raw.get("observations", [])):
            if obs.get("aggregation_applied") == "sum-over-instances":
                ic = obs.get("instance_count", {})
                ic_status = ic.get("status") if isinstance(ic, dict) else None
                if ic_status != "observed" and obs.get("signal_id") in c3_signals:
                    errs.append(
                        f"$.observations[{i}] ({obs.get('observation_id')}): "
                        f"aggregation_applied=sum-over-instances with instance_count absent, "
                        f"referenced by a conversion requiring C3"
                    )

    # ---- rule 7: slot_order_verified requires config_archived ---------------
    archived_by_source = {
        s.get("source_id"): s.get("config_archived")
        for s in raw.get("sources", [])
    }
    for i, grp in enumerate(raw.get("groups", [])):
        if grp.get("slot_order_verified") is True:
            # find the owning run's source
            run = next((r for r in raw.get("runs", []) if r.get("run_id") == grp.get("run_id")), None)
            src_id = run.get("source_id") if run else None
            if not archived_by_source.get(src_id, False):
                errs.append(
                    f"$.groups[{i}] ({grp.get('group_id')}): slot_order_verified=true while "
                    f"config_archived=false for source {src_id!r}"
                )

    # ---- rule 8: raw_unit must be defined by the rule pack ------------------
    if pack is not None:
        for i, obs in enumerate(raw.get("observations", [])):
            sid = obs.get("signal_id")
            sig = pack.signals.get(sid)
            if sig is None:
                continue  # rule 2 already reported
            raw_unit = obs.get("raw_unit")
            pack_unit = sig.get("unit")
            if raw_unit == "unknown-semantics":
                continue  # explicitly permitted marker
            if raw_unit != pack_unit:
                errs.append(
                    f"$.observations[{i}] ({obs.get('observation_id')}): raw_unit {raw_unit!r} "
                    f"is not the unit the rule pack defines for {sid!r} ({pack_unit!r})"
                )

    # ---- cross-reference integrity (ids resolve inside the capture) --------
    window_ids = {w.get("window_id") for w in raw.get("windows", [])}
    time_base_ids = {t.get("time_base_id") for t in raw.get("time_bases", [])}
    run_ids = {r.get("run_id") for r in raw.get("runs", [])}
    for i, obs in enumerate(raw.get("observations", [])):
        wref = obs.get("window_ref")
        if wref is not None and wref not in window_ids:
            errs.append(f"$.observations[{i}]: window_ref {wref!r} does not resolve")
        tbref = obs.get("time_base_ref")
        if tbref is not None and tbref not in time_base_ids:
            errs.append(f"$.observations[{i}]: time_base_ref {tbref!r} does not resolve")
        if obs.get("run_id") is not None and obs.get("run_id") not in run_ids:
            errs.append(f"$.observations[{i}]: run_id {obs.get('run_id')!r} does not resolve")

    return errs


def _walk_scalars(node: Any, path: str, fn) -> None:
    """Apply fn to every {value, status} object shaped like a scalar."""
    if isinstance(node, dict):
        keys = set(node.keys())
        if keys <= {"value", "status", "note"} and "value" in keys and "status" in keys:
            fn(node, path)
            return  # scalars are leaves
        for k, v in node.items():
            _walk_scalars(v, f"{path}.{k}", fn)
    elif isinstance(node, list):
        for i, item in enumerate(node):
            _walk_scalars(item, f"{path}[{i}]", fn)


def capture_summary(cap: Capture) -> dict:
    """The capture_summary block of the top-level output (ENGINE_INTERFACE section 6)."""
    raw = cap.raw
    groups_by_run: dict[str, set] = {}
    for g in raw.get("groups", []):
        groups_by_run.setdefault(g.get("run_id"), set()).add(g.get("group_id"))
    windows_by_kind: dict[str, int] = {}
    for w in raw.get("windows", []):
        windows_by_kind[w.get("kind")] = windows_by_kind.get(w.get("kind"), 0) + 1
    sources = raw.get("sources", [])
    return {
        "source_kinds": sorted({s.get("source_kind") for s in sources}),
        "run_count": len(raw.get("runs", [])),
        "group_count": len(raw.get("groups", [])),
        "dispatch_count": len(raw.get("dispatches", [])),
        "observation_count": len(raw.get("observations", [])),
        "config_archived": all(s.get("config_archived") for s in sources) if sources else False,
        "programming_verified_all": all(
            o.get("programming_verified") for o in raw.get("observations", [])
        ) if raw.get("observations") else False,
        "windows_by_kind": dict(sorted(windows_by_kind.items())),
    }