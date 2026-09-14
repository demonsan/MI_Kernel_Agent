"""
model.py — dataclasses and closed vocabularies for the analyzer v0.1.

NO logic beyond validation helpers. NO device-specific constants: the only
literals here are the closed vocabularies defined by the public schemas in
references/analyzer/ (verdicts, absence kinds, unit names, precondition ids,
conversion ids, refusal ids, predicate ids).

Companion contracts: ENGINE_INTERFACE.md, CAPTURE_CONTRACT.md,
UNIT_CONVERSION_RULES.md, TIME_ATTRIBUTION_MODEL.md, OBSERVABILITY_MATRIX.md.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

# ---------------------------------------------------------------------------
# Closed vocabularies (from the public schemas; the engine may not extend these)
# ---------------------------------------------------------------------------

ANALYZER_VERSION = "0.1"
SCHEMA_VERSION = 1

ABSENCE_KINDS = frozenset({
    "not-collected",
    "not-present-in-capture",
    "not-emitted-by-tool",
    "not-applicable",
    "unknown-semantics",
    "unknown",
})

SOURCE_KINDS = frozenset({
    "counter-collection", "instruction-trace", "power-telemetry",
})

VERDICTS = frozenset({
    "answerable", "partially-answerable", "not-collected", "not-computable",
    "not-measurable-by-this-instrument", "unknown-semantics", "unknown",
})

# OBSERVABILITY_MATRIX.md section 1 precedence order (highest first).
VERDICT_PRECEDENCE = [
    "unknown-semantics",
    "not-measurable-by-this-instrument",
    "not-collected",
    "not-computable",
    "partially-answerable",
    "answerable",
    "unknown",
]

SCOPES = frozenset({
    "kernel-window", "mainloop-steady", "per-iteration", "per-wave",
    "per-block-busy", "collection-window", "telemetry-window",
})

CLAIM_CATEGORIES = frozenset({
    "static-bound", "recorded-local-observation", "limiter-census",
    "end-to-end-bottleneck", "insufficient-evidence",
})

STRENGTHS = frozenset({
    "DIRECTLY-OBSERVABLE", "DERIVED-WITH-STATED-ASSUMPTIONS",
    "SPECIFICATION-CONFIRMED", "CONSISTENT-WITH-MODEL", "CAUSAL-HYPOTHESIS",
    "UNSUPPORTED",
})

SIGNAL_ROLES = frozenset({
    "numerator", "denominator", "pairing-companion", "positive-control",
    "identity", "window", "frequency-source", "family-member", "context",
})

NECESSITIES = frozenset({"required", "one-of", "optional"})

CONVERSION_IDS = frozenset({"C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8", "C9"})

# UNIT_CONVERSION_RULES.md section 1 (named precondition vocabulary).
PRECONDITION_IDS = frozenset({
    "P.UNIT.CONFIRMED", "P.SAMEPASS", "P.SAMERUN", "P.SAMEBLOCK",
    "P.AGG.COMPATIBLE", "P.AGG.INSTANCE_KNOWN", "P.TOPOLOGY.REPORTED",
    "P.NOSAT", "P.PAIRED", "P.CLOCK.VALIDATED", "P.CLOCK.WINDOW",
    "P.CLOCK.REGIME", "P.CLOCK.DOMAIN", "P.WINDOW.SCOPED",
    "P.WINDOW.MAINLOOP", "P.ITER.KNOWN", "P.PAIRSET.COMPLETE",
    "P.SIZECONST.SOURCED", "P.ZERO.CONTROLLED", "P.PROGVERIFIED",
    "P.LEVEL.NOTLEVEL",
})

# Refusal ids emittable by the engine (UNIT_CONVERSION_RULES.md section 4,
# TIME_ATTRIBUTION_MODEL.md section 7, OBSERVABILITY_MATRIX.md, OPTIMIZATION_TARGETS.md).
REFUSAL_IDS = frozenset({
    "incomplete_request_size_family",
    "cycles_to_time_without_validated_clock",
    "cycles_to_time_clock_regime_mismatch",
    "cycles_to_time_domain_uncorrelated",
    "instance_count_unknown",
    "topology_assumed",
    "reduction_not_invertible",
    "reduction_mismatch",
    "iteration_count_absent",
    "mainloop_window_unestablished",
    "whole_kernel_denominator_for_mainloop_question",
    "missing_denominator",
    "cost_per_instruction_called_percentage",
    "level_counter_unpaired",
    "level_read_without_integrator",
    "saturated_accumulator",
    "saturated_denominator",
    "cross_block_utilization_unvalidated",
    "bandwidth_window_mismatch",
    "cross_hierarchy_byte_comparison",
    "shape_constant_unsourced",
    "zero_without_positive_control",
    "cross_run_division",
    "cross_group_ratio_as_same_pass",
    "stall_cycles_to_wall_time",
    "per_wave_denominator_for_device_claim",
    "latency_sum_as_utilization",
    "hideability_unsupported",
    "distribution_missing",
    "no_matching_dispatch",
    "unbound_signal_in_config_emission",
    "question_not_in_pack",
    "metric_not_licensed",
    "not_computable_in_v01",
})

# Guardrail predicate vocabulary the engine implements. The rule pack selects
# and parameterises these; an unknown predicate id is a rule-pack validation
# error (exit 4), never a silently skipped guardrail.
GUARDRAIL_PREDICATES = frozenset({
    # ENGINE_INTERFACE.md section 2.6 core vocabulary
    "inputs_span_multiple_runs",
    "inputs_span_multiple_groups_same_run",
    "ratio_emitted_without_label",
    "cycles_to_time_attempted",
    "clock_not_validated",
    "clock_domain_unresolved",
    "level_signal_unpaired",
    "integrator_saturated",
    "zero_without_positive_control",
    "quotient_unit_not_dimensionless",
    "unbound_signal_in_config_emission",
    "scope_mismatch_kernel_for_mainloop",
    "traffic_volume_used_as_bottleneck",
    "static_bound_presented_as_measurement",
    "stall_converted_to_wall_time",
    "byte_family_incomplete",
    "hierarchy_levels_mixed",
    "reduction_mismatch",
    "instance_count_unknown",
    "limiter_field_set_incomplete",
    "distribution_missing",
    "covariation_not_enumerated",
    # supporting predicates used by conforming rule packs
    "banned_phrase_in_output",
    "catalog_id_rendered_as_event",
    "counting_windowed_unknown",
    "denominator_absent_for_scope",
    "dilution_label_absent",
    "do_not_sum_pair_summed",
    "hideability_evidence_absent",
    "instrument_not_named_for_instruction_count",
    "limiter_sole_tied_not_separated",
    "marking_not_propagated",
    "negative_scope_widened",
    "single_extreme_sample_reported",
    "strength_raised_without_new_evidence",
    "unknown_semantics_input",
    "useful_byte_requirement_absent",
    "instrument_divergence_not_declared",
})

# Atomic "when" predicate forms for question verdict_rules
# (OBSERVABILITY_MATRIX.md section 2 + conforming rule packs).
WHEN_PREDICATES = frozenset({
    "always",
    "any_required_signal_absent",
    "both_instrument_sources_present",
    "denominator_absent_for_scope",
    "dispatch_launch_config_absent",
    "input_quantity_kind",
    "one_of_group_unsatisfied",
    "only_unbound_catalog_families_available",
    "pipe_gap_zero",
    "single_capture_no_controlled_variation",
    "source_config_not_archived",
    "subclaim_supported",
    "subclaim_unsupported",
    "useful_byte_requirement_absent",
    "window_no_overlap_with_analysis_window",
    # parameterised forms (guardrail_triggered:<id>, precondition_failed:<P.*>,
    # one_of_group_unsatisfied:<group>) are validated by prefix
})

WHEN_PARAMETERISED = frozenset({
    "guardrail_triggered", "precondition_failed", "one_of_group_unsatisfied",
    "input_quantity_kind", "subclaim_supported", "subclaim_unsupported",
})

# "when" predicate forms the engine cannot establish from ANY capture (v0.1).
# A question whose verdict_rules depend on one of these cannot be fully
# evaluated: the engine can still refuse on established facts (OBSERVABILITY_
# MATRIX section 3 steps 1-5), but it can never confirm an answer while a
# declared rule is undecidable. This is an engine-capability limit, not a
# data-availability condition.
NON_ESTABLISHABLE_WHEN_PREDICATES = frozenset({
    # A zero pipe gap is establishable only from per-execution trace records;
    # v0.1 captures carry window-level trace aggregates.
    "pipe_gap_zero",
})

# NOT_EVALUABLE reason vocabulary (engine-capability class). The generic
# section 3 algorithm returns NOT_EVALUABLE when it genuinely cannot evaluate
# a question's declared requirements. A NOT_EVALUABLE reason must state that
# engine limit and must NEVER borrow a data-availability reason (a missing
# denominator, an uncollected signal): those belong to REFUSED outcomes backed
# by resolved facts. A pack default_verdict applies ONLY on NOT_EVALUABLE, so
# a default_reason_id drawn from this vocabulary can never contradict the
# resolved facts of a capture the rules already cleared.
NOT_EVALUABLE_REASON_IDS = frozenset({
    # generic: the engine could not evaluate the question's requirements
    "engine_cannot_evaluate_requirements",
    # specific: a declared verdict rule depends on a fact that no capture can
    # establish (see NON_ESTABLISHABLE_WHEN_PREDICATES)
    "requirement_fact_not_establishable",
})

# Reason id the generic section 3 algorithm emits when it reaches step 7:
# every declared requirement was evaluated and none refused.
ANSWERABLE_REASON_ID = "all_requirements_satisfied"

# Labels that propagate to every derived value and never weaken
# (UNIT_CONVERSION_RULES.md section 3, ENGINE_INTERFACE.md section 7).
PROPAGATING_LABELS = frozenset({
    "cross-pass", "diluted-lower-bound", "derived-from-shape",
    "total-traffic-not-useful-traffic",
})

BANNED_PHRASES = (
    "appears to be",
    "seems to",
    "no observable exists",
    "we can conclude that",
)

# Exit codes (ENGINE_INTERFACE.md section 4).
EXIT_OK = 0
EXIT_USAGE = 1
EXIT_INTERNAL = 2
EXIT_CAPTURE_INVALID = 3
EXIT_RULEPACK_INVALID = 4
EXIT_STRICT = 5
EXIT_CONFIG_REFUSED = 6


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------

class AnalyzerError(Exception):
    """Base class; carries the exit code the CLI must use."""


class CaptureInvalid(AnalyzerError):
    """Capture failed schema or CAPTURE_CONTRACT section 13 validation (exit 3)."""


class RulePackInvalid(AnalyzerError):
    """Rule pack failed schema or cross validation (exit 4)."""


# ---------------------------------------------------------------------------
# Dataclasses (validated dicts + indexes; no computation here)
# ---------------------------------------------------------------------------

def _scalar_value(scalar: Any) -> Optional[Any]:
    """Value of a {value, status} scalar object, or None when absent."""
    if isinstance(scalar, dict):
        return scalar.get("value")
    return None


def _scalar_status(scalar: Any) -> str:
    if isinstance(scalar, dict):
        return str(scalar.get("status", "unknown"))
    return "unknown"


@dataclass(frozen=True)
class Capture:
    """A validated normalized capture object (CAPTURE_CONTRACT.md)."""
    raw: dict
    path: Optional[Path] = None

    # -- lookup helpers (no analysis logic) --
    @property
    def capture_id(self) -> str:
        return str(self.raw.get("capture_id", ""))

    def observations_for(self, signal_id: str) -> list[dict]:
        return [o for o in self.raw.get("observations", [])
                if o.get("signal_id") == signal_id]

    def observation(self, observation_id: str) -> Optional[dict]:
        for o in self.raw.get("observations", []):
            if o.get("observation_id") == observation_id:
                return o
        return None

    def window(self, window_id: str) -> Optional[dict]:
        for w in self.raw.get("windows", []):
            if w.get("window_id") == window_id:
                return w
        return None

    def time_base(self, time_base_id: str) -> Optional[dict]:
        for tb in self.raw.get("time_bases", []):
            if tb.get("time_base_id") == time_base_id:
                return tb
        return None

    def group(self, group_id: str) -> Optional[dict]:
        for g in self.raw.get("groups", []):
            if g.get("group_id") == group_id:
                return g
        return None

    def run(self, run_id: str) -> Optional[dict]:
        for r in self.raw.get("runs", []):
            if r.get("run_id") == run_id:
                return r
        return None

    def dispatch(self, dispatch_id: str) -> Optional[dict]:
        for d in self.raw.get("dispatches", []):
            if d.get("dispatch_id") == dispatch_id:
                return d
        return None

    def source(self, source_id: str) -> Optional[dict]:
        for s in self.raw.get("sources", []):
            if s.get("source_id") == source_id:
                return s
        return None

    def source_kinds(self) -> set:
        return {s.get("source_kind") for s in self.raw.get("sources", [])}


@dataclass(frozen=True)
class RulePack:
    """A validated rule pack (rulepack.schema.json + observability.schema.json)."""
    raw_manifest: dict
    signals: dict            # signal_id -> signal record
    metrics: dict            # metric_id -> metric record
    questions: dict          # question_id -> question record
    guardrails: dict         # guardrail_id -> guardrail record
    root: Optional[Path] = None

    @property
    def rule_pack_id(self) -> str:
        return str(self.raw_manifest.get("rule_pack_id", ""))

    @property
    def rule_pack_version(self) -> str:
        return str(self.raw_manifest.get("rule_pack_version", ""))

    @property
    def classification(self) -> str:
        return str(self.raw_manifest.get("classification", "public"))


@dataclass(frozen=True)
class GuardrailHit:
    guardrail_id: str
    action: str
    verdict_on_trigger: str
    message: str
    required_label: Optional[str]
    would_close_it: Optional[str]
    evidence: list = field(default_factory=list)


@dataclass(frozen=True)
class ConversionResult:
    conversion_id: str
    status: str                 # "ok" | "refused"
    value: Optional[float]
    unit: Optional[str]
    labels: list = field(default_factory=list)
    reason_id: Optional[str] = None
    unmet_preconditions: list = field(default_factory=list)
    message: str = ""
    would_close_it: Optional[str] = None
    inputs: list = field(default_factory=list)


@dataclass(frozen=True)
class MetricResult:
    metric_id: str
    status: str                  # "ok" | "refused" | "skipped"
    value: Optional[float] = None
    unit: Optional[str] = None
    denominator_scope: str = "none"
    distribution: Optional[dict] = None
    labels: list = field(default_factory=list)
    strength: str = "UNSUPPORTED"
    is_measurement: bool = True
    mandatory_sentence: Optional[str] = None
    reason_id: Optional[str] = None
    unmet_preconditions: list = field(default_factory=list)
    triggered_guardrails: list = field(default_factory=list)
    evidence: list = field(default_factory=list)
    wiki_ref: str = ""
    provenance: list = field(default_factory=list)
    bound_direction: Optional[str] = None
    formula: str = ""
    input_observations: list = field(default_factory=list)
    message: str = ""
    would_close_it: Optional[str] = None


@dataclass(frozen=True)
class VerdictRecord:
    question_id: str
    verdict: str
    scope: str
    claim_category: str
    reason_id: str
    message: str
    supported_subclaims: list = field(default_factory=list)
    unsupported_subclaims: list = field(default_factory=list)
    missing: list = field(default_factory=list)
    failed_preconditions: list = field(default_factory=list)
    triggered_guardrails: list = field(default_factory=list)
    evidence: list = field(default_factory=list)
    would_close_it: Optional[str] = None
    labels: list = field(default_factory=list)
    wiki_ref: str = ""
    strength: str = "UNSUPPORTED"


@dataclass(frozen=True)
class TargetRecord:
    target_id: str
    regime: str
    regime_basis: str
    objective: str
    primary_metric_id: Optional[str]
    scope: str
    denominator_scope: str
    distribution_required: bool
    mandatory_labels: list = field(default_factory=list)
    anti_patterns: list = field(default_factory=list)
    same_work_invariants: list = field(default_factory=list)
    status: str = "conditional"
    reason_id: Optional[str] = None
    wiki_ref: str = ""


@dataclass(frozen=True)
class Refusal:
    stage: str                   # conversion|metric|question|output|config-emission
    reason_id: str
    guardrail_id: Optional[str]
    message: str
    evidence: list = field(default_factory=list)
    would_close_it: Optional[str] = None


@dataclass(frozen=True)
class AnalysisResult:
    capture: Capture
    pack: RulePack
    verdicts: list
    metrics: list
    conversions: list
    refusals: list
    targets: list
    labels_applied: list
    refused_configs: bool
    executable: bool
    config_emission: Optional[dict] = None
    highlighted_questions: list = field(default_factory=list)
    asserted_regime: Optional[str] = None