"""
convert.py — C1..C9 conversions and the precondition evaluator (analyzer v0.1).

When a precondition is unmet the conversion is REFUSED with a named reason.
The engine never emits a best-effort number, never substitutes a default,
never falls back to an assumed constant, and never silently degrades a
conversion into a weaker one (UNIT_CONVERSION_RULES.md section 0).

A refused conversion is a successful analysis outcome, not an error.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from . import scope as scope_mod
from .model import Capture, RulePack, ConversionResult


@dataclass
class ConversionContext:
    """Everything a conversion or precondition may look at."""
    cap: Capture
    pack: RulePack
    conversion_id: str
    inputs: list = field(default_factory=list)          # observation dicts
    window: Optional[dict] = None
    scope: Optional[str] = None                         # question/metric scope
    metric: Optional[dict] = None
    question: Optional[dict] = None
    labels: list = field(default_factory=list)          # labels already applied
    presentation: Optional[str] = None                  # "percentage"|"share"|"fraction"|None
    family_signal_ids: list = field(default_factory=list)  # C1 family
    size_constants: Optional[dict] = None                # signal_id -> value (pack-sourced)
    target_unit: Optional[str] = None


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _value(obs: dict) -> Any:
    v = obs.get("value")
    if isinstance(v, dict) and v.get("status") == "observed":
        return v.get("value")
    return None


def _signal(ctx: ConversionContext, obs: dict) -> Optional[dict]:
    return ctx.pack.signals.get(obs.get("signal_id"))


def _blocks(ctx: ConversionContext) -> list:
    out = []
    for obs in ctx.inputs:
        sig = _signal(ctx, obs)
        if sig is not None:
            out.append(sig.get("block"))
    return out


def _time_base_of(ctx: ConversionContext, obs: dict) -> Optional[dict]:
    tb_id = obs.get("time_base_ref")
    if not tb_id:
        return None
    return ctx.cap.time_base(tb_id)


# ---------------------------------------------------------------------------
# The named precondition vocabulary (UNIT_CONVERSION_RULES.md section 1)
# ---------------------------------------------------------------------------

def _p_unit_confirmed(ctx: ConversionContext) -> bool:
    return all(o.get("unit_status") in ("confirmed-by-definition", "stated-by-tool")
               for o in ctx.inputs)


def _p_samepass(ctx: ConversionContext) -> bool:
    if len(ctx.inputs) < 2:
        return bool(ctx.inputs) and ctx.inputs[0].get("run_id") is not None \
            and ctx.inputs[0].get("group_id") is not None
    return all(scope_mod.same_pass(ctx.inputs[0], o) for o in ctx.inputs[1:])


def _p_samerun(ctx: ConversionContext) -> bool:
    if not ctx.inputs:
        return False
    runs = {o.get("run_id") for o in ctx.inputs}
    return len(runs) == 1 and None not in runs


def _p_sameblock(ctx: ConversionContext) -> bool:
    blocks = _blocks(ctx)
    return bool(blocks) and len(set(blocks)) == 1 and None not in blocks


def _p_agg_compatible(ctx: ConversionContext) -> bool:
    aggs = {o.get("aggregation_applied") for o in ctx.inputs}
    return len(aggs) == 1


def _p_agg_instance_known(ctx: ConversionContext) -> bool:
    for o in ctx.inputs:
        ic = o.get("instance_count")
        if not (isinstance(ic, dict) and ic.get("status") == "observed"):
            return False
    return True


def _p_topology_reported(ctx: ConversionContext) -> bool:
    return ctx.cap.raw.get("target", {}).get("topology_source") == "tool-reported"


def _p_nosat(ctx: ConversionContext) -> bool:
    return all(o.get("saturation_status") not in ("saturated", "suspected-saturated")
               for o in ctx.inputs)


def _p_paired(ctx: ConversionContext) -> bool:
    for obs in ctx.inputs:
        sig = _signal(ctx, obs)
        if sig is None or not sig.get("requires_pairing"):
            continue
        pairing = obs.get("pairing")
        if not isinstance(pairing, dict):
            return False
        if pairing.get("satisfied_by") is None:
            return False
        if pairing.get("adjacency_required") and not pairing.get("adjacency_verified"):
            return False
    return True


def _p_clock_validated(ctx: ConversionContext) -> bool:
    for obs in ctx.inputs:
        tb = _time_base_of(ctx, obs)
        if tb is None:
            continue
        if tb.get("frequency_status") not in ("measured-in-window", "reported-constant"):
            return False
    return True


def _p_clock_window(ctx: ConversionContext) -> bool:
    for obs in ctx.inputs:
        tb = _time_base_of(ctx, obs)
        if tb is None:
            continue
        fref = tb.get("frequency_window_ref")
        if not fref:
            return False
        if ctx.window is not None and ctx.window.get("window_id") != fref:
            # a frequency measured in a different window than the one being
            # converted does not cover the conversion window
            return False
    return True


def _p_clock_regime(ctx: ConversionContext) -> bool:
    regimes = set()
    for obs in ctx.inputs:
        regimes.add(scope_mod.clock_regime(ctx.cap, obs))
    if None in regimes or len(regimes) != 1:
        return False
    return True


def _p_clock_domain(ctx: ConversionContext) -> bool:
    domains = [scope_mod.obs_domain(ctx.cap, o) for o in ctx.inputs]
    domains = [d for d in domains if d is not None]
    if not domains:
        return True  # no cycle inputs; nothing to correlate
    if len(set(domains)) == 1:
        return True
    # cross-domain requires a paired-samples-in-capture correlation
    return all(
        scope_mod.domains_correlated(ctx.cap, domains[0], d)
        for d in domains[1:]
    )


def _p_window_scoped(ctx: ConversionContext) -> bool:
    if ctx.window is None:
        return False
    for key in ("start", "end"):
        v = ctx.window.get(key)
        if not (isinstance(v, dict) and v.get("status") == "observed"):
            return False
    return True


def _p_window_mainloop(ctx: ConversionContext) -> bool:
    return scope_mod.mainloop_window_usable(ctx.window)


def _p_iter_known(ctx: ConversionContext) -> bool:
    if ctx.window is None:
        return False
    ic = ctx.window.get("iteration_count")
    return isinstance(ic, dict) and ic.get("status") == "observed"


def _p_pairset_complete(ctx: ConversionContext) -> bool:
    if not ctx.family_signal_ids:
        return True
    if not ctx.inputs:
        return False
    ref = ctx.inputs[0]
    present = {o.get("signal_id") for o in ctx.inputs
              if scope_mod.same_pass(ref, o)}
    return all(sid in present for sid in ctx.family_signal_ids)


def _p_sizeconst_sourced(ctx: ConversionContext) -> bool:
    # Per-unit size constants must come from the rule pack with a cited
    # provenance — not from a name, not from an assumption. v0.1 packs carry
    # no size-constant field, so any conversion needing one is refused.
    return isinstance(ctx.size_constants, dict) and bool(ctx.size_constants)


def _p_zero_controlled(ctx: ConversionContext) -> bool:
    """P.ZERO.CONTROLLED — a zero blocks arithmetic when the signal READS ZERO
    (every candidate observation of that signal is zero) and the reading is not
    a controlled negative. A zero row among non-zero repeats of the same
    signal is a per-record value, not a zero finding."""
    by_signal: dict[str, list] = {}
    for o in ctx.inputs:
        by_signal.setdefault(o.get("signal_id"), []).append(o)
    for sid, obs_list in by_signal.items():
        values = [_value(o) for o in obs_list]
        if values and all(v == 0 for v in values):
            zi = obs_list[0].get("zero_interpretation")
            if not (isinstance(zi, dict) and zi.get("usable_as_negative_result") is True):
                return False
    return True


def _p_progverified(ctx: ConversionContext) -> bool:
    return all(o.get("programming_verified") is True for o in ctx.inputs)


def _p_level_notlevel(ctx: ConversionContext) -> bool:
    for obs in ctx.inputs:
        sig = _signal(ctx, obs)
        if sig is None:
            continue
        if sig.get("quantity_kind") == "level":
            pairing = obs.get("pairing")
            if not (isinstance(pairing, dict) and pairing.get("satisfied_by")):
                return False
    return True


PRECONDITIONS: dict[str, Callable[[ConversionContext], bool]] = {
    "P.UNIT.CONFIRMED": _p_unit_confirmed,
    "P.SAMEPASS": _p_samepass,
    "P.SAMERUN": _p_samerun,
    "P.SAMEBLOCK": _p_sameblock,
    "P.AGG.COMPATIBLE": _p_agg_compatible,
    "P.AGG.INSTANCE_KNOWN": _p_agg_instance_known,
    "P.TOPOLOGY.REPORTED": _p_topology_reported,
    "P.NOSAT": _p_nosat,
    "P.PAIRED": _p_paired,
    "P.CLOCK.VALIDATED": _p_clock_validated,
    "P.CLOCK.WINDOW": _p_clock_window,
    "P.CLOCK.REGIME": _p_clock_regime,
    "P.CLOCK.DOMAIN": _p_clock_domain,
    "P.WINDOW.SCOPED": _p_window_scoped,
    "P.WINDOW.MAINLOOP": _p_window_mainloop,
    "P.ITER.KNOWN": _p_iter_known,
    "P.PAIRSET.COMPLETE": _p_pairset_complete,
    "P.SIZECONST.SOURCED": _p_sizeconst_sourced,
    "P.ZERO.CONTROLLED": _p_zero_controlled,
    "P.PROGVERIFIED": _p_progverified,
    "P.LEVEL.NOTLEVEL": _p_level_notlevel,
}


def evaluate_preconditions(ctx: ConversionContext, names: list) -> list:
    """Return the ids that FAILED, in declaration order."""
    failed: list[str] = []
    for name in names:
        pred = PRECONDITIONS.get(name)
        if pred is None:
            # unknown precondition ids are rejected at rule-pack load; a
            # direct caller passing one is a bug
            raise ValueError(f"unknown precondition id {name!r}")
        if not pred(ctx):
            failed.append(name)
    return failed


# ---------------------------------------------------------------------------
# The conversions (UNIT_CONVERSION_RULES.md section 2)
# ---------------------------------------------------------------------------

def _refused(cid: str, reason_id: str, message: str, unmet: list,
             would_close_it: Optional[str] = None, inputs: Optional[list] = None) -> ConversionResult:
    return ConversionResult(
        conversion_id=cid, status="refused", value=None, unit=None, labels=[],
        reason_id=reason_id, unmet_preconditions=unmet, message=message,
        would_close_it=would_close_it,
        inputs=[o.get("observation_id") for o in (inputs or [])],
    )


def _relation_refusal(ctx: ConversionContext) -> Optional[ConversionResult]:
    """Cross-run and unlabelled cross-pass inputs refuse the whole chain."""
    if not ctx.inputs:
        return None
    runs = {o.get("run_id") for o in ctx.inputs}
    if None in runs or len(runs) > 1:
        return _refused(
            ctx.conversion_id, "cross_run_division",
            "Refused: inputs to this computation come from different runs (or a run_id is null); "
            "there is no shared clock and binary identity is not proven, so quantitative "
            "arithmetic combining them is invalid.",
            ["P.SAMERUN"],
            "Collect both quantities in the same run, or restrict the claim to a qualitative "
            "consistency check naming both runs.",
            ctx.inputs,
        )
    groups = {o.get("group_id") for o in ctx.inputs}
    if len(ctx.inputs) >= 2 and len(groups) > 1 and "cross-pass" not in ctx.labels:
        return _refused(
            ctx.conversion_id, "cross_group_ratio_as_same_pass",
            "Refused: inputs come from different groups of the same run (separate passes); "
            "a cross-pass ratio is permitted only with the explicit 'cross-pass' label.",
            ["P.SAMEPASS"],
            "Collect both counters in one group, or label the ratio 'cross-pass' explicitly.",
            ctx.inputs,
        )
    return None


def convert(conversion_id: str, ctx: ConversionContext) -> ConversionResult:
    """conversion_id in {"C1".."C9"}. Never raises for a data problem; returns
    ConversionResult(status="refused", ...). Raises ValueError only for an
    unknown conversion_id."""
    if conversion_id not in ("C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8", "C9"):
        raise ValueError(f"unknown conversion id {conversion_id!r}")
    ctx.conversion_id = conversion_id
    handler = {
        "C1": _c1, "C2": _c2, "C3": _c3, "C4": _c4, "C5": _c5,
        "C6": _c6, "C7": _c7, "C8": _c8, "C9": _c9,
    }[conversion_id]
    return handler(ctx)


def _c1(ctx: ConversionContext) -> ConversionResult:
    required = ["P.UNIT.CONFIRMED", "P.SAMEPASS", "P.SAMEBLOCK", "P.AGG.COMPATIBLE",
                "P.PAIRSET.COMPLETE", "P.SIZECONST.SOURCED", "P.ZERO.CONTROLLED"]
    rel = _relation_refusal(ctx)
    if rel is not None:
        return rel
    # family completeness first: a partial family silently assumes absent
    # members are zero — refuse rather than partially emit
    fam = _p_pairset_complete(ctx)
    if not fam:
        present = {o.get("signal_id") for o in ctx.inputs}
        missing = [s for s in ctx.family_signal_ids if s not in present]
        return _refused(
            "C1", "incomplete_request_size_family",
            "Refused: the request-size family is incomplete in this pass "
            f"(absent members: {', '.join(missing) or 'unknown'}); summing the present members "
            "alone would silently assume the absent ones are zero.",
            ["P.PAIRSET.COMPLETE"],
            "Design one group containing every member of the request-size family in a single pass.",
            ctx.inputs,
        )
    failed = evaluate_preconditions(ctx, required)
    if failed:
        if "P.SIZECONST.SOURCED" in failed:
            return _refused(
                "C1", "shape_constant_unsourced",
                "Refused: the per-bucket byte size constant is not sourced from the rule pack "
                "with a cited provenance; deriving it from an event name would be an assumption.",
                failed,
                "Add the per-bucket logical size in bytes to the rule pack with a cited provenance.",
                ctx.inputs,
            )
        return _refused(
            "C1", _reason_for_failed(failed),
            f"Refused: preconditions unmet for the requests-to-bytes conversion: {', '.join(failed)}.",
            failed, None, ctx.inputs,
        )
    total = 0.0
    for obs in ctx.inputs:
        size = (ctx.size_constants or {}).get(obs.get("signal_id"))
        total += float(_value(obs)) * float(size)
    return ConversionResult(
        conversion_id="C1", status="ok", value=total, unit="bytes",
        labels=["hierarchy-level-cache-request-side"] + list(ctx.labels),
        message="Logical request bytes at the counting cache level (hierarchy level labelled).",
        inputs=[o.get("observation_id") for o in ctx.inputs],
    )


def _c2(ctx: ConversionContext) -> ConversionResult:
    required = ["P.UNIT.CONFIRMED", "P.CLOCK.VALIDATED", "P.CLOCK.WINDOW",
                "P.CLOCK.REGIME", "P.CLOCK.DOMAIN", "P.NOSAT"]
    # a stall counter may never become wall time
    for obs in ctx.inputs:
        sig = _signal(ctx, obs)
        if sig is not None and sig.get("quantity_kind") == "cycles-stall":
            return _refused(
                "C2", "stall_cycles_to_wall_time",
                "Refused: a local stall counter is not a wall-time loss; it may be fully hidden "
                "by concurrent independent work.",
                [],
                "Hideability requires concurrency + independence evidence; without it no "
                "stall-to-time conversion is emitted.",
                ctx.inputs,
            )
    rel = _relation_refusal(ctx)
    if rel is not None:
        return rel
    failed = evaluate_preconditions(ctx, required)
    if failed:
        if "P.CLOCK.VALIDATED" in failed or "P.CLOCK.WINDOW" in failed:
            return _refused(
                "C2", "cycles_to_time_without_validated_clock",
                "Refused: no validated frequency source covers the conversion window "
                "(frequency_status is assumed or unknown, or the frequency window does not "
                "cover the conversion window).",
                failed,
                "Record a frequency measured in the same window and clock regime, or a "
                "paired-samples correlation between the two domains.",
                ctx.inputs,
            )
        if "P.CLOCK.REGIME" in failed:
            return _refused(
                "C2", "cycles_to_time_clock_regime_mismatch",
                "Refused: the clock regime of the frequency source differs from (or is null "
                "for) the conversion window; the number would be a fabrication of the analyzer.",
                failed, None, ctx.inputs,
            )
        if "P.CLOCK.DOMAIN" in failed:
            return _refused(
                "C2", "cycles_to_time_domain_uncorrelated",
                "Refused: the cycle inputs span clock domains with no paired-samples-in-capture "
                "correlation.",
                failed,
                "Capture paired samples of both clocks in one run, or a tool-reported mapping "
                "between the domains.",
                ctx.inputs,
            )
        return _refused(
            "C2", _reason_for_failed(failed),
            f"Refused: preconditions unmet for cycles-to-time: {', '.join(failed)}.",
            failed, None, ctx.inputs,
        )
    cycle_obs = [o for o in ctx.inputs
                 if (_signal(ctx, o) or {}).get("quantity_kind", "").startswith("cycles")]
    if not cycle_obs:
        cycle_obs = ctx.inputs
    freq = None
    for obs in ctx.inputs:
        tb = _time_base_of(ctx, obs)
        if tb is not None and tb.get("frequency_status") in ("measured-in-window", "reported-constant"):
            f = tb.get("frequency")
            if isinstance(f, dict) and f.get("status") == "observed":
                freq = float(f.get("value"))
                break
    if freq is None:
        return _refused(
            "C2", "cycles_to_time_without_validated_clock",
            "Refused: no validated frequency value is available for the conversion.",
            ["P.CLOCK.VALIDATED"], None, ctx.inputs,
        )
    cycles = float(_value(cycle_obs[0]))
    seconds = cycles / freq
    labels = list(ctx.labels)
    return ConversionResult(
        conversion_id="C2", status="ok", value=seconds, unit="seconds",
        labels=labels,
        message="Cycles converted to time through a validated frequency in the same window and regime.",
        would_close_it=None,
        inputs=[o.get("observation_id") for o in ctx.inputs],
    )


def _c3(ctx: ConversionContext) -> ConversionResult:
    required = ["P.AGG.INSTANCE_KNOWN", "P.TOPOLOGY.REPORTED",
                "P.AGG.COMPATIBLE", "P.UNIT.CONFIRMED"]
    rel = _relation_refusal(ctx)
    if rel is not None:
        return rel
    for obs in ctx.inputs:
        if obs.get("aggregation_applied") == "max-over-instances":
            return _refused(
                "C3", "reduction_not_invertible",
                "Refused: a max-over-instances value cannot be converted to a device total; "
                "max over instances is a different quantity from a sum and no instance count "
                "recovers it.",
                [],
                "Collect a sum-over-instances (or per-instance) value instead of a max reduction.",
                ctx.inputs,
            )
    failed = evaluate_preconditions(ctx, required)
    if failed:
        if "P.AGG.INSTANCE_KNOWN" in failed:
            return _refused(
                "C3", "instance_count_unknown",
                "Refused: the number of instances folded into the value is not stated by the "
                "profiler output; the per-instance divisor is not known.",
                failed,
                "Request per-instance output or a tool-reported instance count for the block.",
                ctx.inputs,
            )
        if "P.TOPOLOGY.REPORTED" in failed:
            return _refused(
                "C3", "topology_assumed",
                "Refused: the instance count would have to be assumed; 'the block has one "
                "instance per unit' is an assumption, not a topology report.",
                failed,
                "Obtain a tool-reported topology for the level being converted.",
                ctx.inputs,
            )
        return _refused(
            "C3", _reason_for_failed(failed),
            f"Refused: preconditions unmet for per-instance/per-device conversion: {', '.join(failed)}.",
            failed, None, ctx.inputs,
        )
    obs = ctx.inputs[0]
    ic = obs.get("instance_count", {}).get("value")
    value = float(_value(obs))
    result = value * float(ic) if obs.get("aggregation_applied") == "none" else value / float(ic)
    return ConversionResult(
        conversion_id="C3", status="ok", value=result, unit=obs.get("raw_unit"),
        labels=list(ctx.labels),
        message="Per-instance/per-device scope conversion with a tool-reported instance count.",
        inputs=[o.get("observation_id") for o in ctx.inputs],
    )


def _c4(ctx: ConversionContext) -> ConversionResult:
    required = ["P.WINDOW.SCOPED", "P.ITER.KNOWN", "P.NOSAT", "P.SAMERUN"]
    rel = _relation_refusal(ctx)
    if rel is not None:
        return rel
    # a whole-kernel total offered for a mainloop-scoped question is a named
    # substitution, not an approximation
    if ctx.scope in ("mainloop-steady", "per-iteration"):
        if ctx.window is not None and ctx.window.get("kind") == "kernel-window":
            return _refused(
                "C4", "whole_kernel_denominator_for_mainloop_question",
                "Refused: the only denominator window is a whole-kernel window; dividing a "
                "whole-kernel total by an iteration count does not produce a mainloop "
                "per-iteration figure (the total includes prologue, epilogue and non-loop work).",
                ["P.WINDOW.MAINLOOP"],
                "Establish a mainloop-steady window with boundary evidence and a stated "
                "iteration count.",
                ctx.inputs,
            )
        if not scope_mod.mainloop_window_usable(ctx.window):
            return _refused(
                "C4", "mainloop_window_unestablished",
                "Refused: no mainloop-steady window meeting the contract exists (derivation, "
                "boundary evidence or non-loop-work exclusion is missing).",
                ["P.WINDOW.MAINLOOP"],
                "Locate the loop boundary from a trace and annotate the window with boundary "
                "evidence, or have the tool report it.",
                ctx.inputs,
            )
        required = ["P.WINDOW.SCOPED", "P.WINDOW.MAINLOOP", "P.ITER.KNOWN", "P.NOSAT", "P.SAMERUN"]
    failed = evaluate_preconditions(ctx, required)
    if failed:
        if "P.ITER.KNOWN" in failed:
            return _refused(
                "C4", "iteration_count_absent",
                "Refused: the iteration count for the window is absent; a per-iteration figure "
                "cannot be computed without it.",
                failed,
                "Annotate the window with a caller-stated iteration count and its evidence.",
                ctx.inputs,
            )
        return _refused(
            "C4", "mainloop_window_unestablished" if "P.WINDOW.MAINLOOP" in failed
            else _reason_for_failed(failed),
            f"Refused: preconditions unmet for the per-iteration conversion: {', '.join(failed)}.",
            failed, None, ctx.inputs,
        )
    ic = float(ctx.window.get("iteration_count", {}).get("value"))
    total = float(_value(ctx.inputs[0]))
    labels = list(ctx.labels)
    if scope_mod.window_diluted(ctx.cap, ctx.inputs[0]):
        labels.append("diluted-lower-bound")
    return ConversionResult(
        conversion_id="C4", status="ok", value=total / ic,
        unit=ctx.inputs[0].get("raw_unit"),
        labels=labels,
        message="Counter total converted to a per-iteration value over the established window.",
        inputs=[o.get("observation_id") for o in ctx.inputs],
    )


def _pick_num_den(ctx: ConversionContext) -> tuple[Optional[dict], Optional[dict]]:
    """Select numerator and denominator observations by the metric's
    denominator_signal_ids (role-based, never by input order)."""
    metric = ctx.metric or {}
    den_ids = set(metric.get("denominator_signal_ids") or [])
    num: Optional[dict] = None
    den: Optional[dict] = None
    if den_ids:
        for obs in ctx.inputs:
            if den is None and obs.get("signal_id") in den_ids:
                den = obs
            elif num is None and obs.get("signal_id") not in den_ids:
                num = obs
        return num, den
    # no declared denominator ids: first two inputs (numerator first)
    if len(ctx.inputs) >= 2:
        return ctx.inputs[0], ctx.inputs[1]
    return (ctx.inputs[0] if ctx.inputs else None), None


def _c5(ctx: ConversionContext) -> ConversionResult:
    """C5 — the forbidden bridge. cycles_of_class / instructions_of_class is a
    COST PER INSTRUCTION: not dimensionless, not bounded by 1, not a percentage,
    not a share, not a fraction of anything."""
    if ctx.presentation in ("percentage", "share", "fraction"):
        return _refused(
            "C5", "cost_per_instruction_called_percentage",
            "Refused: a cycles-per-instruction quotient is a cost, not a dimensionless share; "
            "presenting it as a percentage, share or fraction of anything is a category error.",
            [],
            "Report the quotient in cycles per instruction, or compute a true share with a "
            "same-scope total as denominator.",
            ctx.inputs,
        )
    rel = _relation_refusal(ctx)
    if rel is not None:
        return rel
    if len(ctx.inputs) < 2:
        return _refused(
            "C5", "missing_denominator",
            "Refused: the instruction-total denominator is missing; the cost quotient needs "
            "both the class cycle counter and the class instruction counter.",
            [],
            "Collect the class instruction counter in the same group as the class cycle counter.",
            ctx.inputs,
        )
    required = ["P.UNIT.CONFIRMED", "P.AGG.COMPATIBLE", "P.ZERO.CONTROLLED"]
    failed = evaluate_preconditions(ctx, required)
    if failed:
        if "P.ZERO.CONTROLLED" in failed:
            return _refused(
                "C5", "zero_without_positive_control",
                "Refused: a zero input funds a negative finding with no same-block, same-group, "
                "same-pass non-zero control.",
                failed,
                "Add a same-block, same-group event guaranteed to be non-zero.",
                ctx.inputs,
            )
        return _refused(
            "C5", _reason_for_failed(failed),
            f"Refused: preconditions unmet for the cost quotient: {', '.join(failed)}.",
            failed, None, ctx.inputs,
        )
    labels = list(ctx.labels)
    labels.append("cost-not-percentage")
    if not _p_sameblock(ctx):
        labels.append("not-a-validated-cost-metric")
    num, den = _pick_num_den(ctx)
    if num is None or den is None:
        return _refused(
            "C5", "missing_denominator",
            "Refused: the instruction-total denominator is missing; the cost quotient needs "
            "both the class cycle counter and the class instruction counter.",
            [],
            "Collect the class instruction counter in the same group as the class cycle counter.",
            ctx.inputs,
        )
    den_val = _value(den)
    if den_val in (None, 0):
        return _refused(
            "C5", "missing_denominator",
            "Refused: the instruction-total denominator carries no usable value.",
            [], None, ctx.inputs,
        )
    return ConversionResult(
        conversion_id="C5", status="ok",
        value=float(_value(num)) / float(den_val),
        unit="cycles_per_instruction",
        labels=labels,
        message="Cost per instruction in cycles per instruction; a cost, not a fraction.",
        inputs=[o.get("observation_id") for o in ctx.inputs],
    )


def _c6(ctx: ConversionContext) -> ConversionResult:
    required = ["P.PAIRED", "P.NOSAT", "P.SAMEPASS", "P.UNIT.CONFIRMED", "P.LEVEL.NOTLEVEL"]
    rel = _relation_refusal(ctx)
    if rel is not None:
        return rel
    # the integrator is the integral; a saturated integrator must not be divided
    for obs in ctx.inputs:
        sig = _signal(ctx, obs)
        if sig is not None and sig.get("quantity_kind") == "integrator":
            if obs.get("saturation_status") in ("saturated", "suspected-saturated"):
                return _refused(
                    "C6", "saturated_accumulator",
                    "Refused: the integrator is at or near its saturation ceiling; a saturated "
                    "value must not be divided.",
                    ["P.NOSAT"],
                    "Shorten the dispatch so the integrator stays below its ceiling, or request "
                    "per-instance output.",
                    ctx.inputs,
                )
    for obs in ctx.inputs:
        sig = _signal(ctx, obs)
        if sig is not None and sig.get("quantity_kind") == "level":
            pairing = obs.get("pairing")
            if not isinstance(pairing, dict) or pairing.get("satisfied_by") is None:
                return _refused(
                    "C6", "level_counter_unpaired",
                    "Refused: the level signal is present without its integrator companion "
                    "(or with adjacency unverified because the instrument configuration was "
                    "not archived); a level read on its own is not a total.",
                    ["P.PAIRED"],
                    "Archive the profiler runtime configuration so slot adjacency can be "
                    "verified, and place the integrator in the adjacent slot of the same group.",
                    ctx.inputs,
                )
    failed = evaluate_preconditions(ctx, required)
    if failed:
        return _refused(
            "C6", _reason_for_failed(failed),
            f"Refused: preconditions unmet for the level-to-integral conversion: {', '.join(failed)}.",
            failed, None, ctx.inputs,
        )
    integrator = next((o for o in ctx.inputs
                       if (_signal(ctx, o) or {}).get("quantity_kind") == "integrator"), None)
    if integrator is None:
        return _refused(
            "C6", "level_read_without_integrator",
            "Refused: no integrator observation is among the inputs.",
            ["P.PAIRED"], None, ctx.inputs,
        )
    return ConversionResult(
        conversion_id="C6", status="ok", value=float(_value(integrator)),
        unit=integrator.get("raw_unit"),
        labels=list(ctx.labels),
        message="Window integral taken from the paired integrator companion.",
        inputs=[o.get("observation_id") for o in ctx.inputs],
    )


def _c7(ctx: ConversionContext) -> ConversionResult:
    required = ["P.UNIT.CONFIRMED", "P.SAMEPASS", "P.SAMEBLOCK", "P.AGG.COMPATIBLE",
                "P.CLOCK.DOMAIN", "P.NOSAT", "P.ZERO.CONTROLLED"]
    rel = _relation_refusal(ctx)
    if rel is not None:
        return rel
    failed = evaluate_preconditions(ctx, required)
    if failed:
        if "P.SAMEBLOCK" in failed:
            return _refused(
                "C7", "cross_block_utilization_unvalidated",
                "Refused: numerator and denominator come from different blocks without a "
                "declared cross-block mapping.",
                failed, None, ctx.inputs,
            )
        if "P.AGG.COMPATIBLE" in failed:
            return _refused(
                "C7", "reduction_mismatch",
                "Refused: numerator and denominator differ in aggregation (e.g. summed vs "
                "max-reduced); the quotient is then a different quantity and is refused.",
                failed,
                "Collect both counters with the same reduction over instances.",
                ctx.inputs,
            )
        if "P.ZERO.CONTROLLED" in failed:
            return _refused(
                "C7", "zero_without_positive_control",
                "Refused: a zero input funds a negative finding with no same-block, same-group, "
                "same-pass non-zero control.",
                failed,
                "Add a same-block, same-group event guaranteed to be non-zero.",
                ctx.inputs,
            )
        return _refused(
            "C7", _reason_for_failed(failed),
            f"Refused: preconditions unmet for the utilization fraction: {', '.join(failed)}.",
            failed, None, ctx.inputs,
        )
    num, den = _pick_num_den(ctx)
    if num is None or den is None:
        return _refused(
            "C7", "missing_denominator",
            "Refused: no legal denominator for the requested scope.",
            [], None, ctx.inputs,
        )
    den_val = _value(den)
    if den_val in (None, 0):
        return _refused(
            "C7", "missing_denominator",
            "Refused: the denominator observation carries no usable value.",
            [], None, ctx.inputs,
        )
    labels = list(ctx.labels)
    if scope_mod.window_diluted(ctx.cap, num):
        labels.append("diluted-lower-bound")
    return ConversionResult(
        conversion_id="C7", status="ok",
        value=float(_value(num)) / float(den_val), unit="dimensionless",
        labels=labels,
        message="Utilization fraction from same-block, same-pass cycle counters.",
        inputs=[o.get("observation_id") for o in ctx.inputs],
    )


def _c8(ctx: ConversionContext) -> ConversionResult:
    required = ["P.WINDOW.SCOPED", "P.SAMERUN"]
    rel = _relation_refusal(ctx)
    if rel is not None:
        return rel
    failed = evaluate_preconditions(ctx, required)
    if failed:
        return _refused(
            "C8", "bandwidth_window_mismatch",
            "Refused: the byte figure and the elapsed time come from different windows or runs.",
            failed,
            "Joint capture of the byte counters and a same-run, same-window timing source.",
            ctx.inputs,
        )
    return _refused(
        "C8", "not_computable_in_v01",
        "Refused: effective bandwidth requires a useful-byte classification; v0.1 has no "
        "signal that separates useful from redundant bytes, so the output can only be a "
        "traffic figure labelled total-traffic-not-useful-traffic.",
        [],
        "Supply an algorithmic useful-byte requirement, or report traffic with the "
        "total-traffic-not-useful-traffic label.",
        ctx.inputs,
    )


def _c9(ctx: ConversionContext) -> ConversionResult:
    if not _p_sizeconst_sourced(ctx):
        return _refused(
            "C9", "shape_constant_unsourced",
            "Refused: the per-unit shape constant is not sourced from the rule pack with a "
            "cited provenance; deriving it from a name would be an assumption.",
            ["P.SIZECONST.SOURCED"],
            "Add the shape constant to the rule pack with a cited provenance.",
            ctx.inputs,
        )
    return _refused(
        "C9", "not_computable_in_v01",
        "Refused: the shape-derived expectation arithmetic is not licensed by this rule pack.",
        [], None, ctx.inputs,
    )


def _reason_for_failed(failed: list) -> str:
    """Map failed preconditions to the primary refusal reason id."""
    mapping = {
        "P.UNIT.CONFIRMED": "missing_denominator",
        "P.SAMEPASS": "cross_group_ratio_as_same_pass",
        "P.SAMERUN": "cross_run_division",
        "P.SAMEBLOCK": "cross_block_utilization_unvalidated",
        "P.AGG.COMPATIBLE": "reduction_mismatch",
        "P.AGG.INSTANCE_KNOWN": "instance_count_unknown",
        "P.TOPOLOGY.REPORTED": "topology_assumed",
        "P.NOSAT": "saturated_denominator",
        "P.PAIRED": "level_counter_unpaired",
        "P.CLOCK.VALIDATED": "cycles_to_time_without_validated_clock",
        "P.CLOCK.WINDOW": "cycles_to_time_without_validated_clock",
        "P.CLOCK.REGIME": "cycles_to_time_clock_regime_mismatch",
        "P.CLOCK.DOMAIN": "cycles_to_time_domain_uncorrelated",
        "P.WINDOW.SCOPED": "mainloop_window_unestablished",
        "P.WINDOW.MAINLOOP": "mainloop_window_unestablished",
        "P.ITER.KNOWN": "iteration_count_absent",
        "P.PAIRSET.COMPLETE": "incomplete_request_size_family",
        "P.SIZECONST.SOURCED": "shape_constant_unsourced",
        "P.ZERO.CONTROLLED": "zero_without_positive_control",
        "P.PROGVERIFIED": "not_computable_in_v01",
        "P.LEVEL.NOTLEVEL": "level_read_without_integrator",
    }
    for name in failed:
        if name in mapping:
            return mapping[name]
    return "not_computable_in_v01"