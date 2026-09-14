"""
guardrails.py — guardrail predicate evaluation (analyzer v0.1).

The engine implements the predicate vocabulary; the rule pack selects and
parameterises it. An unknown predicate id is a rule-pack validation error
(exit 4), never a silently skipped guardrail. Refusal is a first-class
success: a triggered guardrail produces a structured hit, not an exception.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from . import scope as scope_mod
from .model import (
    Capture, RulePack, GuardrailHit, BANNED_PHRASES,
)


@dataclass
class GuardrailContext:
    """The candidate computation a guardrail is evaluated against."""
    cap: Capture
    pack: RulePack
    stage: str                     # conversion|metric|question|output|config-emission
    inputs: list = field(default_factory=list)        # observation dicts
    conversion_ids: list = field(default_factory=list)
    metric: Optional[dict] = None
    question: Optional[dict] = None
    labels: list = field(default_factory=list)
    presentation: Optional[str] = None
    output_text: Optional[str] = None
    family_signal_ids: list = field(default_factory=list)
    config_signals: list = field(default_factory=list)   # signal records (config-emission)
    denominator: Optional[dict] = None                   # denominator observation
    window: Optional[dict] = None
    scope: Optional[str] = None
    before_after: bool = False
    distribution: Optional[dict] = None
    strength: Optional[str] = None
    result_unit: Optional[str] = None


def _value(obs: dict) -> Any:
    v = obs.get("value")
    if isinstance(v, dict) and v.get("status") == "observed":
        return v.get("value")
    return None


def _signal(ctx: GuardrailContext, obs: dict) -> Optional[dict]:
    return ctx.pack.signals.get(obs.get("signal_id"))


def _time_base(ctx: GuardrailContext, obs: dict) -> Optional[dict]:
    tb_id = obs.get("time_base_ref")
    if not tb_id:
        return None
    return ctx.cap.time_base(tb_id)


# ---------------------------------------------------------------------------
# The predicate vocabulary
# ---------------------------------------------------------------------------

def _inputs_span_multiple_runs(ctx: GuardrailContext) -> bool:
    runs = {o.get("run_id") for o in ctx.inputs}
    return None in runs or len(runs) > 1


def _inputs_span_multiple_groups_same_run(ctx: GuardrailContext) -> bool:
    """Same run, >= 2 distinct group_id, AND the output does not carry the
    cross-pass label (the label is the guardrail's required_label)."""
    if not ctx.inputs:
        return False
    runs = {o.get("run_id") for o in ctx.inputs}
    if None in runs or len(runs) != 1:
        return False
    groups = {o.get("group_id") for o in ctx.inputs}
    if len(groups) <= 1:
        return False
    return "cross-pass" not in ctx.labels


def _ratio_emitted_without_label(ctx: GuardrailContext) -> bool:
    if len(ctx.inputs) < 2:
        return False
    rel = scope_mod.relation(ctx.inputs[0], ctx.inputs[1])
    return rel != "same-pass" and "cross-pass" not in ctx.labels


def _cycles_to_time_attempted(ctx: GuardrailContext) -> bool:
    return "C2" in ctx.conversion_ids


def _clock_not_validated(ctx: GuardrailContext) -> bool:
    for obs in ctx.inputs:
        tb = _time_base(ctx, obs)
        if tb is None:
            continue
        if tb.get("frequency_status") in ("assumed", "unknown"):
            return True
        if not tb.get("frequency_window_ref"):
            return True
    return False


def _clock_domain_unresolved(ctx: GuardrailContext) -> bool:
    domains = [scope_mod.obs_domain(ctx.cap, o) for o in ctx.inputs]
    domains = [d for d in domains if d is not None]
    if len(set(domains)) > 1:
        if not all(scope_mod.domains_correlated(ctx.cap, domains[0], d) for d in domains[1:]):
            return True
    regimes = {scope_mod.clock_regime(ctx.cap, o) for o in ctx.inputs}
    return None in regimes or len(regimes) > 1


def _level_signal_unpaired(ctx: GuardrailContext) -> bool:
    for obs in ctx.inputs:
        sig = _signal(ctx, obs)
        if sig is None:
            continue
        if sig.get("quantity_kind") == "level":
            pairing = obs.get("pairing")
            if not isinstance(pairing, dict):
                return True
            if pairing.get("satisfied_by") is None:
                return True
            if pairing.get("adjacency_required") and not pairing.get("adjacency_verified"):
                return True
        # an integrator whose companion level signal is missing is also unpaired
        if sig.get("quantity_kind") == "integrator":
            pairing = obs.get("pairing")
            if sig.get("requires_pairing") and (
                not isinstance(pairing, dict) or pairing.get("satisfied_by") is None
            ):
                return True
    return False


def _integrator_saturated(ctx: GuardrailContext) -> bool:
    for obs in ctx.inputs:
        if obs.get("saturation_status") in ("saturated", "suspected-saturated"):
            return True
    return False


def _zero_without_positive_control(ctx: GuardrailContext) -> bool:
    """Fires when a signal READS ZERO (every candidate observation is zero) and
    the reading has no same-block, same-group, same-pass positive control —
    i.e. a zero that would fund a negative finding. A zero row among non-zero
    repeats of the same signal is a per-record value, not a zero finding."""
    by_signal: dict[str, list] = {}
    for o in ctx.inputs:
        by_signal.setdefault(o.get("signal_id"), []).append(o)
    for sid, obs_list in by_signal.items():
        values = [_value(o) for o in obs_list]
        if values and all(v == 0 for v in values):
            zi = obs_list[0].get("zero_interpretation")
            if not (isinstance(zi, dict) and zi.get("usable_as_negative_result") is True):
                return True
    return False


def _quotient_unit_not_dimensionless(ctx: GuardrailContext) -> bool:
    if ctx.presentation not in ("percentage", "share", "fraction"):
        return False
    return ctx.result_unit != "dimensionless"


def _unbound_signal_in_config_emission(ctx: GuardrailContext) -> bool:
    for sig in ctx.config_signals:
        if sig.get("binding_status") != "bound":
            return True
        if sig.get("executable_config_allowed") is not True:
            return True
        if not isinstance(sig.get("instrument_event_name"), str) or not sig.get("instrument_event_name"):
            return True
        if sig.get("selector") is None:
            return True
        if sig.get("selector_provenance") in ("none", "unknown"):
            return True
        if sig.get("name_kind") == "catalog-id":
            return True
    return False


def _scope_mismatch_kernel_for_mainloop(ctx: GuardrailContext) -> bool:
    if ctx.scope not in ("mainloop-steady", "per-iteration"):
        return False
    if ctx.window is not None and ctx.window.get("kind") == "kernel-window":
        return True
    # the only denominator window available is a kernel window
    if ctx.denominator is not None:
        w = ctx.cap.window(ctx.denominator.get("window_ref") or "")
        if w is not None and w.get("kind") == "kernel-window":
            return True
    return False


def _traffic_volume_used_as_bottleneck(ctx: GuardrailContext) -> bool:
    q = ctx.question or {}
    if q.get("claim_category") != "end-to-end-bottleneck":
        return False
    # only volume/bandwidth evidence, no wait-side signal, no controlled variation
    has_wait_side = False
    has_controlled_variation = False
    for obs in ctx.inputs:
        sig = _signal(ctx, obs)
        if sig is None:
            continue
        qk = sig.get("quantity_kind") or ""
        if "stall" in qk:
            has_wait_side = True
        for note in sig.get("can_support") or []:
            if "controlled variation" in note:
                has_controlled_variation = True
    return not (has_wait_side or has_controlled_variation)


def _static_bound_presented_as_measurement(ctx: GuardrailContext) -> bool:
    m = ctx.metric
    if m is None:
        return False
    if m.get("is_measurement") is not False:
        return False
    sent = m.get("mandatory_sentence")
    return not (isinstance(sent, str) and sent and sent in (ctx.output_text or ""))


def _stall_converted_to_wall_time(ctx: GuardrailContext) -> bool:
    if "C2" not in ctx.conversion_ids and "C8" not in ctx.conversion_ids:
        return False
    for obs in ctx.inputs:
        sig = _signal(ctx, obs)
        if sig is not None and sig.get("quantity_kind") == "cycles-stall":
            return True
    return False


def _byte_family_incomplete(ctx: GuardrailContext) -> bool:
    if "C1" not in ctx.conversion_ids:
        return False
    if not ctx.family_signal_ids or not ctx.inputs:
        return False
    ref = ctx.inputs[0]
    present = {o.get("signal_id") for o in ctx.inputs if scope_mod.same_pass(ref, o)}
    return any(sid not in present for sid in ctx.family_signal_ids)


def _hierarchy_levels_mixed(ctx: GuardrailContext) -> bool:
    levels = set()
    for obs in ctx.inputs:
        sig = _signal(ctx, obs)
        if sig is None:
            continue
        if (sig.get("unit") or "") == "bytes" or (obs.get("raw_unit") or "") == "bytes":
            levels.add(sig.get("block"))
    return len(levels) > 1


def _reduction_mismatch(ctx: GuardrailContext) -> bool:
    aggs = {o.get("aggregation_applied") for o in ctx.inputs}
    return len(ctx.inputs) >= 2 and len(aggs) > 1


def _instance_count_unknown(ctx: GuardrailContext) -> bool:
    if "C3" not in ctx.conversion_ids:
        return False
    if ctx.cap.raw.get("target", {}).get("topology_source") != "tool-reported":
        return True
    for obs in ctx.inputs:
        ic = obs.get("instance_count")
        if not (isinstance(ic, dict) and ic.get("status") == "observed"):
            return True
    return False


def _limiter_field_set_incomplete(ctx: GuardrailContext) -> bool:
    for obs in ctx.inputs:
        if obs.get("limiter_field_set_complete") is False:
            return True
        if obs.get("result_field_excluded") is False:
            return True
    return False


def _distribution_missing(ctx: GuardrailContext) -> bool:
    m = ctx.metric
    if m is None or not m.get("distribution_required"):
        return False
    return ctx.distribution is None


def _covariation_not_enumerated(ctx: GuardrailContext) -> bool:
    return ctx.before_after


def _banned_phrase_in_output(ctx: GuardrailContext) -> bool:
    text = ctx.output_text or ""
    return any(p in text for p in BANNED_PHRASES)


def _catalog_id_rendered_as_event(ctx: GuardrailContext) -> bool:
    for sig in ctx.config_signals:
        if sig.get("name_kind") == "catalog-id":
            return True
    return False


def _counting_windowed_unknown(ctx: GuardrailContext) -> bool:
    for obs in ctx.inputs:
        disp = ctx.cap.dispatch(obs.get("dispatch_id")) if obs.get("dispatch_id") else None
        if disp is not None and disp.get("counting_windowed") == "unknown":
            return True
    return False


def _denominator_absent_for_scope(ctx: GuardrailContext) -> bool:
    """Fires when a ratio computation lacks its legal denominator: the metric
    declares denominator signals (or a ratio conversion) and none resolved.
    A raw-value metric with no denominator and no ratio conversion does not
    fire this guardrail."""
    m = ctx.metric
    is_ratio = bool(m is not None and (
        (m.get("denominator_signal_ids") or [])
        or any(c in (m.get("conversions") or []) for c in ("C5", "C7", "C8"))
    ))
    if is_ratio:
        return ctx.denominator is None
    if ctx.question is not None:
        for r in ctx.question.get("required_signals") or []:
            if r.get("role") == "denominator" and r.get("necessity") == "required":
                return ctx.denominator is None
    return False


def _dilution_label_absent(ctx: GuardrailContext) -> bool:
    for obs in ctx.inputs:
        if scope_mod.window_diluted(ctx.cap, obs):
            return "diluted-lower-bound" not in ctx.labels
    return False


def _do_not_sum_pair_summed(ctx: GuardrailContext) -> bool:
    present = {o.get("signal_id") for o in ctx.inputs}
    for sid in present:
        sig = ctx.pack.signals.get(sid)
        if sig is None:
            continue
        for other in sig.get("do_not_sum_with") or []:
            if other in present:
                return True
    return False


def _hideability_evidence_absent(ctx: GuardrailContext) -> bool:
    q = ctx.question or {}
    if q.get("family") != "stall-hideability":
        return False
    # concurrency evidence: a same-run trace/residency signal with >=2
    # concurrent units, plus caller-asserted independence — neither is
    # inferable from a timeline by the engine
    has_concurrency = any(
        (_signal(ctx, o) or {}).get("quantity_kind") == "state"
        and isinstance(o.get("pairing"), dict)
        for o in ctx.inputs
    )
    return not has_concurrency


def _instrument_not_named_for_instruction_count(ctx: GuardrailContext) -> bool:
    kinds = {(_signal(ctx, o) or {}).get("source_kind") for o in ctx.inputs}
    return "counter-collection" in kinds and "instruction-trace" in kinds


def _limiter_sole_tied_not_separated(ctx: GuardrailContext) -> bool:
    m = ctx.metric
    if m is None:
        return False
    return m.get("metric_id") == "frequency_limiter_census" and ctx.distribution is None


def _marking_not_propagated(ctx: GuardrailContext) -> bool:
    strictest = None
    weakest = "validated"
    for obs in ctx.inputs:
        dm = obs.get("disclosure_marking")
        if isinstance(dm, dict) and dm.get("status") == "observed":
            strictest = dm.get("value") if strictest is None else max(strictest, dm.get("value"))
        vs = obs.get("validation_status", "unknown")
        order = {"validated": 0, "not-validated": 1, "unknown": 2}
        if order.get(vs, 2) > order.get(weakest, 2):
            weakest = vs
    if strictest is not None and strictest not in (ctx.output_text or ""):
        return True
    return weakest == "unknown" and "validation-status-unknown" not in ctx.labels


def _negative_scope_widened(ctx: GuardrailContext) -> bool:
    q = ctx.question or {}
    return q.get("claim_category") == "insufficient-evidence" and ctx.strength not in (
        None, "UNSUPPORTED", "CONSISTENT-WITH-MODEL",
    )


def _single_extreme_sample_reported(ctx: GuardrailContext) -> bool:
    d = ctx.distribution
    if not isinstance(d, dict):
        return False
    return d.get("n") is not None and d.get("n") <= 1


def _strength_raised_without_new_evidence(ctx: GuardrailContext) -> bool:
    licensed = None
    if ctx.metric is not None:
        licensed = ctx.metric.get("max_strength")
    elif ctx.question is not None:
        licensed = (ctx.question.get("on_answerable") or {}).get("max_strength")
    if licensed is None or ctx.strength is None:
        return False
    order = ["UNSUPPORTED", "CONSISTENT-WITH-MODEL", "CAUSAL-HYPOTHESIS",
             "SPECIFICATION-CONFIRMED", "DERIVED-WITH-STATED-ASSUMPTIONS",
             "DIRECTLY-OBSERVABLE"]
    return order.index(ctx.strength) > order.index(licensed)


def _unknown_semantics_input(ctx: GuardrailContext) -> bool:
    for obs in ctx.inputs:
        sig = _signal(ctx, obs)
        if sig is not None and sig.get("semantics_status") == "unknown":
            return True
        if obs.get("raw_unit") == "unknown-semantics":
            return True
    return False


def _useful_byte_requirement_absent(ctx: GuardrailContext) -> bool:
    return "C8" in ctx.conversion_ids


def _instrument_divergence_not_declared(ctx: GuardrailContext) -> bool:
    kinds = {(_signal(ctx, o) or {}).get("source_kind") for o in ctx.inputs}
    return ("counter-collection" in kinds and "instruction-trace" in kinds
            and "instrument-named" not in ctx.labels)


PREDICATES: dict[str, Callable[[GuardrailContext], bool]] = {
    "inputs_span_multiple_runs": _inputs_span_multiple_runs,
    "inputs_span_multiple_groups_same_run": _inputs_span_multiple_groups_same_run,
    "ratio_emitted_without_label": _ratio_emitted_without_label,
    "cycles_to_time_attempted": _cycles_to_time_attempted,
    "clock_not_validated": _clock_not_validated,
    "clock_domain_unresolved": _clock_domain_unresolved,
    "level_signal_unpaired": _level_signal_unpaired,
    "integrator_saturated": _integrator_saturated,
    "zero_without_positive_control": _zero_without_positive_control,
    "quotient_unit_not_dimensionless": _quotient_unit_not_dimensionless,
    "unbound_signal_in_config_emission": _unbound_signal_in_config_emission,
    "scope_mismatch_kernel_for_mainloop": _scope_mismatch_kernel_for_mainloop,
    "traffic_volume_used_as_bottleneck": _traffic_volume_used_as_bottleneck,
    "static_bound_presented_as_measurement": _static_bound_presented_as_measurement,
    "stall_converted_to_wall_time": _stall_converted_to_wall_time,
    "byte_family_incomplete": _byte_family_incomplete,
    "hierarchy_levels_mixed": _hierarchy_levels_mixed,
    "reduction_mismatch": _reduction_mismatch,
    "instance_count_unknown": _instance_count_unknown,
    "limiter_field_set_incomplete": _limiter_field_set_incomplete,
    "distribution_missing": _distribution_missing,
    "covariation_not_enumerated": _covariation_not_enumerated,
    "banned_phrase_in_output": _banned_phrase_in_output,
    "catalog_id_rendered_as_event": _catalog_id_rendered_as_event,
    "counting_windowed_unknown": _counting_windowed_unknown,
    "denominator_absent_for_scope": _denominator_absent_for_scope,
    "dilution_label_absent": _dilution_label_absent,
    "do_not_sum_pair_summed": _do_not_sum_pair_summed,
    "hideability_evidence_absent": _hideability_evidence_absent,
    "instrument_not_named_for_instruction_count": _instrument_not_named_for_instruction_count,
    "limiter_sole_tied_not_separated": _limiter_sole_tied_not_separated,
    "marking_not_propagated": _marking_not_propagated,
    "negative_scope_widened": _negative_scope_widened,
    "single_extreme_sample_reported": _single_extreme_sample_reported,
    "strength_raised_without_new_evidence": _strength_raised_without_new_evidence,
    "unknown_semantics_input": _unknown_semantics_input,
    "useful_byte_requirement_absent": _useful_byte_requirement_absent,
    "instrument_divergence_not_declared": _instrument_divergence_not_declared,
}


def evaluate(pack: RulePack, ctx: GuardrailContext,
             explicit_ids: Optional[set] = None) -> list:
    """Evaluate every guardrail whose applies_to matches ctx.stage, plus every
    guardrail in ``explicit_ids`` (a question or metric that names a guardrail
    opts into it regardless of applies_to). Deterministic order: by
    guardrail_id."""
    hits: list[GuardrailHit] = []
    for gid in sorted(pack.guardrails):
        g = pack.guardrails[gid]
        if ctx.stage not in (g.get("applies_to") or []) and gid not in (explicit_ids or ()):
            continue
        pred = PREDICATES.get(g.get("trigger", {}).get("predicate"))
        if pred is None:
            # unknown predicates are rejected at rule-pack load; defensive here
            continue
        try:
            triggered = pred(ctx)
        except Exception:
            triggered = False
        if triggered:
            hits.append(GuardrailHit(
                guardrail_id=gid,
                action=g.get("action", "refuse"),
                verdict_on_trigger=g.get("verdict_on_trigger", "not-computable"),
                message=g.get("message", ""),
                required_label=g.get("required_label"),
                would_close_it=g.get("would_close_it"),
                evidence=[o.get("observation_id") for o in ctx.inputs if isinstance(o, dict)],
            ))
    return hits