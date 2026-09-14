"""
targets.py — optimization-target emission (analyzer v0.1).

Regime selection is itself a claim: 'compute-bound' or 'memory-bound' may be
asserted only when an end-to-end bottleneck claim is supported or the caller
supplies the regime as a stated assumption. The default is 'undetermined';
high traffic volume alone does not select memory-bound, and a non-zero stall
alone does not select compute-bound (OPTIMIZATION_TARGETS.md section 1).
"""

from __future__ import annotations

from typing import Optional

from .model import Capture, RulePack, TargetRecord, MetricResult

_COMPUTE_ANTI_PATTERNS = [
    "shrink_denominator_by_deleting_required_work",
    "inflate_numerator_with_useless_work",
    "cherry_pick_best_iteration",
    "denominator_scope_switch",
]
_MEMORY_ANTI_PATTERNS = [
    "count_redundant_traffic_as_bandwidth",
    "shrink_denominator_by_narrowing_window",
    "inflate_numerator_with_useless_traffic",
    "hierarchy_level_swap",
]


def emit_targets(cap: Capture, pack: RulePack, verdicts: list,
                 metrics: list, asserted_regime: Optional[str] = None) -> list:
    """Emit optimization targets. Regime defaults to 'undetermined';
    asserted_regime sets regime_basis='caller-asserted' and is echoed as an
    assumption."""
    if asserted_regime not in (None, "compute-bound", "memory-bound"):
        raise ValueError(f"invalid regime {asserted_regime!r}")

    metric_by_id = {m.metric_id: m for m in metrics}

    # primary metric selection is data-driven from the pack
    compute_metric = _pick_metric(pack, levels=("mainloop-steady", "per-tile", "per-wave"),
                                  denominator_scopes=("mainloop-steady", "per-iteration"))
    memory_metric = _pick_metric(pack, output_units=("bytes_per_second",))

    same_work_invariants = []
    for mid in sorted(pack.metrics):
        if "same_work" in mid or "invariant" in mid:
            same_work_invariants.append(mid)
    if not same_work_invariants:
        same_work_invariants = ["a shape-derived operation count or a verified output check"]

    targets: list[TargetRecord] = []
    regime = asserted_regime or "undetermined"

    if regime in ("undetermined", "compute-bound"):
        targets.append(_target_record(
            "compute-continuity", regime, pack, metric_by_id, compute_metric,
            "maximize", "mainloop-steady", "mainloop-steady", True,
            ["distribution-not-mean"], _COMPUTE_ANTI_PATTERNS, same_work_invariants,
        ))
    if regime in ("undetermined", "memory-bound"):
        targets.append(_target_record(
            "effective-bandwidth", regime, pack, metric_by_id, memory_metric,
            "maximize", "kernel-window", "kernel-window", True,
            ["hierarchy-level-must-be-stated", "useful-vs-total"],
            _MEMORY_ANTI_PATTERNS, same_work_invariants,
        ))
    return targets


def _pick_metric(pack: RulePack, levels=(), denominator_scopes=(), output_units=()) -> Optional[str]:
    for mid in sorted(pack.metrics):
        m = pack.metrics[mid]
        if levels and m.get("level") in levels:
            return mid
        if denominator_scopes and m.get("denominator_scope") in denominator_scopes:
            return mid
        if output_units and m.get("output_unit") in output_units:
            return mid
    return None


def _target_record(target_id: str, regime: str, pack: RulePack,
                   metric_by_id: dict, primary_metric_id: Optional[str],
                   objective: str, scope: str, denominator_scope: str,
                   distribution_required: bool, mandatory_labels: list,
                   anti_patterns: list, same_work_invariants: list) -> TargetRecord:
    status = "conditional"
    reason_id: Optional[str] = None
    wiki_ref = "OPTIMIZATION_TARGETS.md"
    if regime != "undetermined" and primary_metric_id is not None:
        m = metric_by_id.get(primary_metric_id)
        if m is not None:
            if m.status == "ok":
                status = "emitted"
            elif m.status == "refused":
                status = "refused"
                reason_id = m.reason_id
            else:  # skipped
                status = "refused"
                reason_id = m.reason_id or "metric_not_licensed"
            wiki_ref = m.wiki_ref or wiki_ref
    elif regime != "undetermined" and primary_metric_id is None:
        status = "refused"
        reason_id = "metric_not_licensed"

    return TargetRecord(
        target_id=target_id,
        regime=regime,
        regime_basis="caller-asserted" if regime != "undetermined" else "undetermined",
        objective=objective,
        primary_metric_id=primary_metric_id,
        scope=scope,
        denominator_scope=denominator_scope,
        distribution_required=distribution_required,
        mandatory_labels=list(mandatory_labels),
        anti_patterns=list(anti_patterns),
        same_work_invariants=list(same_work_invariants),
        status=status,
        reason_id=reason_id,
        wiki_ref=wiki_ref,
    )