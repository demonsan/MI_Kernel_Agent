"""
observability.py — question evaluation -> verdict records (analyzer v0.1).

Implements OBSERVABILITY_MATRIX.md section 3 exactly, including the section 1
precedence order. Emits one VerdictRecord per question in the pack — never
omits one. The matrix runs BEFORE attribution: no metric is computed for a
question whose verdict is not answerable/partially-answerable.

Verdict resolution order (refusal-first, never upgraded by an assumption):
  1. the question's verdict_rules, in order — first match wins;
  2. otherwise the generic section 3 algorithm, which returns an explicit
     tri-state outcome (never a None sentinel):
       - REFUSED      a step refused; the verdict and reason come from the
                      algorithm;
       - ANSWERABLE   step 7 was reached; the verdict is answerable;
       - NOT_EVALUABLE the engine genuinely cannot evaluate the question's
                      declared requirements;
  3. the pack default_verdict applies ONLY on NOT_EVALUABLE. A NOT_EVALUABLE
     reason states the engine-capability limit and never borrows a
     data-availability reason (a missing denominator, an uncollected signal).
"""

from __future__ import annotations

import enum
from dataclasses import dataclass
from typing import Any, Optional

from . import scope as scope_mod
from .convert import ConversionContext, evaluate_preconditions, PRECONDITIONS
from .guardrails import GuardrailContext, evaluate as guardrails_evaluate
from .model import (
    Capture, RulePack, VerdictRecord, VERDICT_PRECEDENCE,
    ANSWERABLE_REASON_ID, NON_ESTABLISHABLE_WHEN_PREDICATES,
    NOT_EVALUABLE_REASON_IDS,
)


# ---------------------------------------------------------------------------
# signal location
# ---------------------------------------------------------------------------

def _obs_value(obs: dict) -> Any:
    v = obs.get("value")
    if isinstance(v, dict) and v.get("status") == "observed":
        return v.get("value")
    return None


def _kernel_of(cap: Capture, obs: dict) -> Optional[str]:
    disp = cap.dispatch(obs.get("dispatch_id")) if obs.get("dispatch_id") else None
    if disp is None:
        return None
    ks = disp.get("kernel_symbol")
    if isinstance(ks, dict) and ks.get("status") == "observed":
        return ks.get("value")
    return None


def _locate(cap: Capture, pack: RulePack, signal_ids: list) -> dict:
    """Locate observations for the signals, scoped to a single coherent
    (kernel, run) — the pair carrying the most observations of the signals
    (deterministic). Returns signal_id -> [observations]."""
    _kernel, _run, located = scope_mod.select_scope(cap, signal_ids)
    return located if located else {sid: [] for sid in signal_ids}


def _selected_run(cap: Capture, signal_ids: list) -> Optional[str]:
    """The run selected by the coherent scope selection."""
    _kernel, run, _located = scope_mod.select_scope(cap, signal_ids)
    return run


# ---------------------------------------------------------------------------
# fact computation for one question
# ---------------------------------------------------------------------------

class _Facts:
    """Atomic facts about a question's candidate computation."""

    def __init__(self, cap: Capture, pack: RulePack, question: dict):
        self.cap = cap
        self.pack = pack
        self.question = question
        self.located: dict[str, list] = {}
        self.missing_required: list[dict] = []
        self.unsatisfied_groups: set[str] = set()
        self.unknown_semantics: list[str] = []
        self.failed_preconditions: list[str] = []
        self.implied_preconditions: list[str] = []
        self.guardrail_hits: list = []
        self.subclaims: dict[str, dict] = {}      # subclaim_id -> {supported, reason}
        self.inputs: list[dict] = []
        self.labels: list[str] = []
        self.evidence: list[str] = []
        self.would_close_it: Optional[str] = None
        self.denominator: Optional[dict] = None
        self.window: Optional[dict] = None
        self.cross_run_missing: set[str] = set()

    def compute(self) -> None:
        q = self.question
        reqs = q.get("required_signals") or []

        # ---- resolve signals (algorithm step 2) ---------------------------
        req_ids: list[str] = []
        for r in reqs:
            if r.get("necessity") == "optional":
                continue
            req_ids.append(r.get("signal_id"))
        # include one-of members so the locator can see them
        one_of_ids = [r.get("signal_id") for r in reqs if r.get("necessity") == "one-of"]
        self.located = _locate(
            self.cap, self.pack, sorted(set(req_ids + one_of_ids))
        )

        for r in reqs:
            sid = r.get("signal_id")
            necessity = r.get("necessity")
            present = bool(self.located.get(sid))
            if necessity == "required" and not present:
                self.missing_required.append({
                    "signal_id": sid, "role": r.get("role"), "kind": "not-collected",
                })
            if necessity == "one-of":
                group = r.get("one_of_group")
                if group:
                    members = [x.get("signal_id") for x in reqs
                               if x.get("one_of_group") == group]
                    if not any(self.located.get(m) for m in members):
                        self.unsatisfied_groups.add(group)
            # semantics check on present signals
            if present:
                sig = self.pack.signals.get(sid)
                if sig is not None and sig.get("semantics_status") == "unknown":
                    self.unknown_semantics.append(sid)

        # candidate inputs: all located observations
        for sid in sorted(self.located):
            self.inputs.extend(self.located[sid])
        self.inputs.sort(key=lambda o: str(o.get("observation_id")))

        # required signals absent from the selected scope but present in other
        # runs: a cross-run condition, not a collection gap
        selected_run = _selected_run(self.cap, req_ids + one_of_ids)
        for m in self.missing_required:
            sid = m["signal_id"]
            other_runs = {o.get("run_id") for o in self.cap.observations_for(sid)
                          if _obs_value(o) is not None and o.get("run_id") != selected_run}
            if other_runs:
                self.cross_run_missing.add(sid)

        # evidence trail
        for obs in self.inputs:
            self.evidence.append(f"observation:{obs.get('observation_id')}")
        for w in self.cap.raw.get("windows", []):
            if w.get("kind") in (q.get("scope"), "kernel-window", "mainloop-steady"):
                self.evidence.append(f"window:{w.get('window_id')}")

        # ---- denominator / window resolution -------------------------------
        self._resolve_denominator_and_window()

        # ---- validity conditions (algorithm step 4) -------------------------
        ctx = ConversionContext(
            cap=self.cap, pack=self.pack, conversion_id="",
            inputs=self.inputs, window=self.window, scope=q.get("scope"),
            question=q, labels=list(q.get("on_answerable", {}).get("mandatory_labels") or []),
            family_signal_ids=[r.get("signal_id") for r in reqs
                               if r.get("role") == "family-member"],
        )
        declared = list(q.get("validity_conditions") or [])
        self.implied_preconditions = self._implied_arithmetic_preconditions(declared)
        self.failed_preconditions = evaluate_preconditions(
            ctx, declared + self.implied_preconditions)

        # ---- guardrails (algorithm step 5) ---------------------------------
        gctx = GuardrailContext(
            cap=self.cap, pack=self.pack, stage="question",
            inputs=self.inputs, conversion_ids=q.get("conversions") or [],
            metric=None, question=q,
            labels=list(q.get("on_answerable", {}).get("mandatory_labels") or []),
            family_signal_ids=[r.get("signal_id") for r in reqs
                               if r.get("role") == "family-member"],
            denominator=self.denominator, window=self.window,
            scope=q.get("scope"),
        )
        # a question that names a guardrail opts into it at question stage
        # regardless of the guardrail's applies_to list
        self.guardrail_hits = guardrails_evaluate(
            self.pack, gctx, explicit_ids=set(q.get("guardrails") or []))

        # ---- decomposition (algorithm step 6) -------------------------------
        for sub in q.get("subclaims") or []:
            self.subclaims[sub.get("subclaim_id")] = self._evaluate_subclaim(sub)

    def _implied_arithmetic_preconditions(self, declared: list) -> list:
        """Arithmetic-licensing preconditions implied by the question's OWN
        declared roles, beyond the ones the rule pack happened to list.

        OBSERVABILITY_MATRIX section 3 step 4 places the whole arithmetic-
        licensing class (denominator, window, pairing, same-pass, clock,
        saturation, instance count / reduction) at the QUESTION stage. Reading
        step 4 as "only what the pack wrote down" lets a pack omission turn
        into an `answerable` verdict for a capture whose signals cannot in fact
        be combined — the refusal would then surface only later, at the metric
        stage, after the matrix already said the question was answerable.
        The requirement is therefore derived from the question's declared
        roles, not from pack goodwill.

        A question declaring BOTH a numerator-role and a denominator-role
        signal forms a quotient. A quantity reduced one way over hardware
        instances divided by one reduced another way is not the ratio it
        appears to be, so P.AGG.COMPATIBLE is implied. This only ever ADDS a
        refusal condition: it can never license an answer.
        """
        reqs = self.question.get("required_signals") or []
        roles = {r.get("role") for r in reqs
                 if r.get("necessity") in ("required", "one-of")}
        implied: list[str] = []
        if "numerator" in roles and "denominator" in roles:
            if "P.AGG.COMPATIBLE" not in declared:
                implied.append("P.AGG.COMPATIBLE")
        return implied

    def _resolve_denominator_and_window(self) -> None:
        q = self.question
        # denominator: first located observation of a denominator-role signal
        for r in q.get("required_signals") or []:
            if r.get("role") == "denominator":
                for obs in self.located.get(r.get("signal_id")) or []:
                    if _obs_value(obs) is not None:
                        self.denominator = obs
                        break
            if self.denominator is not None:
                break
        # window: the question scope's window, else the denominator's window
        scope = q.get("scope")
        self.window = scope_mod.resolve_window(self.cap, scope)
        if self.window is None and self.denominator is not None:
            wref = self.denominator.get("window_ref")
            if wref:
                self.window = self.cap.window(wref)

    def _evaluate_subclaim(self, sub: dict) -> dict:
        """A subclaim is supported when its required signals are present and
        its validity conditions hold over them. A subclaim with NO required
        signals has no evidence source in the capture: it is unsupported
        (it would have to be asserted by the caller or the rule pack)."""
        reqs = sub.get("required_signals") or []
        if not reqs:
            return {
                "supported": False,
                "reason_id": "caller_assertion_required",
                "missing": [],
                "failed_preconditions": [],
            }
        sub_located = _locate(
            self.cap, self.pack, sorted({r.get("signal_id") for r in reqs})
        )
        missing = []
        inputs: list[dict] = []
        for r in reqs:
            sid = r.get("signal_id")
            obs = sub_located.get(sid) or []
            if not obs:
                missing.append({"signal_id": sid, "role": r.get("role"),
                                "kind": "not-collected"})
            inputs.extend(obs)
        inputs.sort(key=lambda o: str(o.get("observation_id")))
        if missing:
            return {"supported": False, "reason_id": "required_signal_absent",
                    "missing": missing, "failed_preconditions": []}
        ctx = ConversionContext(
            cap=self.cap, pack=self.pack, conversion_id="",
            inputs=inputs, window=self.window, scope=self.question.get("scope"),
            question=self.question,
        )
        failed = evaluate_preconditions(ctx, sub.get("validity_conditions") or [])
        if failed:
            return {"supported": False, "reason_id": "precondition_failed",
                    "missing": [], "failed_preconditions": failed}
        return {"supported": True, "reason_id": "", "missing": [],
                "failed_preconditions": []}

    # ---- special facts (when-predicates beyond the generic algorithm) ----
    def single_capture(self) -> bool:
        # No v0.1 capture field can declare a controlled-variation design
        # (varied factor, held factors, before/after pairing). A single
        # capture therefore never contains a controlled variation.
        return True

    def config_not_archived(self) -> bool:
        sources = self.cap.raw.get("sources", [])
        return bool(sources) and not all(s.get("config_archived") for s in sources)

    def only_unbound_catalog_families(self) -> bool:
        q = self.question
        sigs = [self.pack.signals.get(r.get("signal_id"))
                for r in q.get("required_signals") or []]
        sigs = [s for s in sigs if s is not None]
        if not sigs:
            return False
        return all(
            s.get("binding_status") in ("unbound", "unknown")
            and s.get("name_kind") == "catalog-id"
            for s in sigs
        )

    def dispatch_launch_config_absent(self) -> bool:
        for d in self.cap.raw.get("dispatches", []):
            lc = d.get("launch_config") or {}
            for key in ("grid_size", "workgroup_size"):
                v = lc.get(key)
                if not (isinstance(v, dict) and v.get("status") == "observed"):
                    return True
        return False

    def both_instrument_sources_present(self) -> bool:
        kinds = self.cap.source_kinds()
        return "counter-collection" in kinds and "instruction-trace" in kinds

    def window_no_overlap(self) -> bool:
        """The telemetry/analysis window that would carry the required signals
        does not exist or does not overlap the analysis window."""
        q = self.question
        needed_kinds = {"telemetry-window"} if q.get("scope") == "telemetry-window" else {
            "telemetry-window", "kernel-window", "mainloop-steady"}
        windows = [w for w in self.cap.raw.get("windows", [])
                   if w.get("kind") in needed_kinds]
        if not windows:
            return True
        # required signals must have observations inside such a window
        for r in q.get("required_signals") or []:
            if r.get("necessity") == "required":
                if not (self.located.get(r.get("signal_id")) or []):
                    return True
        return False

    def useful_byte_requirement_absent(self) -> bool:
        return "C8" in (self.question.get("conversions") or [])

    def input_quantity_kind(self, kind: str) -> bool:
        for obs in self.inputs:
            sig = self.pack.signals.get(obs.get("signal_id"))
            if sig is not None and sig.get("quantity_kind") == kind:
                return True
        return False

    def pipe_gap_zero(self) -> bool:
        # A zero pipe gap is establishable only from per-execution trace
        # records; v0.1 captures carry window-level trace aggregates, so this
        # fact is not establishable and the rule does not fire.
        return False

    def denominator_absent(self) -> bool:
        if self.denominator is not None:
            return False
        q = self.question
        roles = {r.get("role") for r in q.get("required_signals") or []}
        return "denominator" in roles


# ---------------------------------------------------------------------------
# when-form evaluation
# ---------------------------------------------------------------------------

def _when_fires(when: str, facts: _Facts, hit_ids: set) -> bool:
    for clause in when.split(" AND "):
        clause = clause.strip()
        if not _clause_fires(clause, facts, hit_ids):
            return False
    return bool(when.strip())


def _clause_fires(clause: str, facts: _Facts, hit_ids: set) -> bool:
    if clause == "always":
        return True
    if clause == "any_required_signal_absent":
        return bool(facts.missing_required)
    if clause == "both_instrument_sources_present":
        return facts.both_instrument_sources_present()
    if clause == "denominator_absent_for_scope":
        return facts.denominator_absent()
    if clause == "dispatch_launch_config_absent":
        return facts.dispatch_launch_config_absent()
    if clause == "only_unbound_catalog_families_available":
        return facts.only_unbound_catalog_families()
    if clause == "pipe_gap_zero":
        return facts.pipe_gap_zero()
    if clause == "single_capture_no_controlled_variation":
        return facts.single_capture()
    if clause == "source_config_not_archived":
        return facts.config_not_archived()
    if clause == "useful_byte_requirement_absent":
        return facts.useful_byte_requirement_absent()
    if clause == "window_no_overlap_with_analysis_window":
        return facts.window_no_overlap()
    if clause.startswith("guardrail_triggered:"):
        return clause.split(":", 1)[1] in hit_ids
    if clause.startswith("precondition_failed:"):
        return clause.split(":", 1)[1] in facts.failed_preconditions
    if clause.startswith("one_of_group_unsatisfied:"):
        return clause.split(":", 1)[1] in facts.unsatisfied_groups
    if clause.startswith("input_quantity_kind:"):
        return facts.input_quantity_kind(clause.split(":", 1)[1])
    if clause.startswith("subclaim_supported:"):
        sc = facts.subclaims.get(clause.split(":", 1)[1])
        return sc is not None and sc.get("supported") is True
    if clause.startswith("subclaim_unsupported:"):
        sc = facts.subclaims.get(clause.split(":", 1)[1])
        return sc is not None and sc.get("supported") is False
    return False


# ---------------------------------------------------------------------------
# verdict computation
# ---------------------------------------------------------------------------

_VERDICT_STRENGTH = {
    "answerable": None,  # from on_answerable
    "partially-answerable": None,
    # A not-collected verdict means the required signal is ABSENT from this
    # capture: there is no observation, so no claim can be graded
    # DIRECTLY-OBSERVABLE (which the strength ladder reserves for the raw
    # observed value itself). UNSUPPORTED ("not backed by evidence in the
    # capture") is the only correct grade for a collection gap.
    "not-collected": "UNSUPPORTED",
    "not-computable": "CONSISTENT-WITH-MODEL",
    "not-measurable-by-this-instrument": "CONSISTENT-WITH-MODEL",
    "unknown-semantics": "CONSISTENT-WITH-MODEL",
    "unknown": "UNSUPPORTED",
}


class GenericState(enum.Enum):
    """The three states of the generic section 3 algorithm. Never overload a
    None sentinel: 'step 7 reached' and 'nothing decided' are different
    outcomes and the D2 defect was exactly their conflation."""

    REFUSED = "refused"            # a step refused; carries verdict + reason
    ANSWERABLE = "answerable"      # step 7 reached
    NOT_EVALUABLE = "not_evaluable"  # the engine cannot evaluate the question


@dataclass(frozen=True)
class GenericOutcome:
    """The explicit tri-state result of the generic algorithm. ``verdict`` is
    set only for REFUSED; ANSWERABLE and NOT_EVALUABLE carry no verdict of
    their own (the pack default_verdict applies on NOT_EVALUABLE)."""

    state: GenericState
    verdict: Optional[str] = None
    reason_id: str = ""
    message: str = ""
    # Set only when the algorithm knows a closer more specific than the
    # question-level one (an engine-derived refusal the pack did not declare).
    would_close_it: Optional[str] = None


def _refused(verdict: str, reason_id: str, message: str,
             would_close_it: Optional[str] = None) -> GenericOutcome:
    return GenericOutcome(state=GenericState.REFUSED, verdict=verdict,
                          reason_id=reason_id, message=message,
                          would_close_it=would_close_it)


def _declares_non_establishable_when(question: dict) -> Optional[str]:
    """The first when-form clause in the question's verdict_rules that the
    engine cannot establish from any capture, or None. A question declaring
    such a rule cannot be fully evaluated: the engine can refuse on established
    facts, but it can never confirm an answer while a declared rule is
    undecidable (the rule might have refused)."""
    for rule in question.get("verdict_rules") or []:
        for clause in rule.get("when", "").split(" AND "):
            head, _sep, _param = clause.strip().partition(":")
            if head in NON_ESTABLISHABLE_WHEN_PREDICATES:
                return clause.strip()
    return None


def _generic_verdict(facts: _Facts) -> GenericOutcome:
    """The OBSERVABILITY_MATRIX section 3 algorithm. Returns an explicit
    tri-state GenericOutcome: REFUSED (a step refused), ANSWERABLE (step 7
    reached) or NOT_EVALUABLE (the engine genuinely cannot evaluate the
    question's declared requirements)."""
    if not facts.cap.raw.get("dispatches"):
        return _refused("not-collected", "no_matching_dispatch",
                       "The capture contains no dispatch matching the question's scope.")
    if facts.missing_required:
        # a required signal that exists only in OTHER runs is a cross-run
        # condition, not a collection gap
        missing_ids = {m["signal_id"] for m in facts.missing_required}
        if missing_ids and missing_ids <= facts.cross_run_missing:
            sids = ", ".join(sorted(missing_ids))
            return _refused(
                "not-computable", "cross_run_division",
                f"Required signal(s) {sids} exist only in other runs of "
                f"this capture; quantitative arithmetic across runs is "
                f"refused (no shared clock, binary identity not proven).")
        sids = ", ".join(m["signal_id"] for m in facts.missing_required)
        return _refused("not-collected", "required_signal_absent",
                       f"Required signal(s) absent from this capture: {sids}.")
    if facts.unknown_semantics:
        sids = ", ".join(facts.unknown_semantics)
        return _refused(
            "unknown-semantics", "semantics_not_established",
            f"A required signal's semantics are not established by the rule "
            f"pack: {sids}; the value must not enter arithmetic.")
    # instrument-class check
    q = facts.question
    nm = set(q.get("not_measurable_by") or [])
    present = facts.cap.source_kinds()
    if nm and nm >= present:
        return _refused(
            "not-measurable-by-this-instrument", "instrument_class_cannot_observe",
            "No source kind present in this capture can observe the phenomenon.")
    if facts.failed_preconditions:
        implied_failed = [p for p in facts.failed_preconditions
                          if p in facts.implied_preconditions]
        extra = ""
        closer = None
        if implied_failed:
            extra = (" " + ", ".join(implied_failed) + " is implied by this "
                     "question's own numerator/denominator roles (it forms a "
                     "quotient); the located inputs do not satisfy it, so no "
                     "value may be derived regardless of what the rule pack "
                     "listed.")
            closer = ("Obtain the numerator and the denominator under the same "
                      "reduction over hardware instances, or request per-instance "
                      "output so one consistent reduction can be applied in "
                      "analysis.")
        return _refused(
            "not-computable", "precondition_failed",
            "Arithmetic licensing preconditions failed: "
            + ", ".join(facts.failed_preconditions) + "." + extra,
            would_close_it=closer)
    if facts.guardrail_hits:
        hit = facts.guardrail_hits[0]
        if hit.action == "refuse":
            return _refused(hit.verdict_on_trigger, hit.guardrail_id, hit.message)
    # Steps 1-5 refusals above are grounded in established facts and stand on
    # their own. Confirming an ANSWER (step 6 decomposition partial support or
    # step 7 answerable) additionally requires that every declared requirement
    # was actually evaluated: a verdict rule whose when-form the engine cannot
    # establish from any capture leaves the question's declared decision path
    # undecidable, so no answer verdict can be confirmed. This is an
    # engine-capability limit, never a statement about this capture's data.
    non_est = _declares_non_establishable_when(q)
    if non_est is not None:
        return GenericOutcome(
            state=GenericState.NOT_EVALUABLE,
            reason_id="requirement_fact_not_establishable",
            message="The engine could not evaluate this question's declared "
                    f"requirements: its verdict rules depend on the when-form "
                    f"'{non_est}', a fact that no v0.1 capture can establish. "
                    f"This is an engine-capability limit, not a statement "
                    f"about this capture's data.")
    # decomposition
    if q.get("subclaims"):
        supported = [sid for sid, s in facts.subclaims.items() if s.get("supported")]
        unsupported = [sid for sid, s in facts.subclaims.items() if not s.get("supported")]
        if supported and unsupported:
            return _refused(
                "partially-answerable", "subclaims_partially_supported",
                "Some sub-claims are supported and others are not; "
                "the unsupported ones are enumerated.")
        if unsupported and not supported:
            return _refused(
                "not-computable", "subclaims_unsupported",
                "No sub-claim is supported by this capture.")
    return GenericOutcome(state=GenericState.ANSWERABLE)


def evaluate_questions(cap: Capture, pack: RulePack,
                        filter_ids: list | None = None) -> list:
    """Implements OBSERVABILITY_MATRIX.md section 3. Emits one VerdictRecord
    per question in the pack — never omits one. ``filter_ids`` selects which
    questions to REPORT PROMINENTLY; all are still emitted."""
    verdicts: list[VerdictRecord] = []
    for qid in sorted(pack.questions):
        q = pack.questions[qid]
        verdicts.append(_evaluate_one(cap, pack, q))
    return verdicts


def _evaluate_one(cap: Capture, pack: RulePack, q: dict) -> VerdictRecord:
    facts = _Facts(cap, pack, q)
    facts.compute()
    hit_ids = {h.guardrail_id for h in facts.guardrail_hits}

    verdict = None
    message = ""
    reason_id = ""
    would_close = q.get("would_close_it")

    # 1. verdict rules, first match wins
    for rule in q.get("verdict_rules") or []:
        if _when_fires(rule.get("when", ""), facts, hit_ids):
            verdict = rule.get("verdict")
            reason_id = rule.get("reason_id", "")
            message = rule.get("message", "")
            if rule.get("would_close_it"):
                would_close = rule.get("would_close_it")
            break

    # 2. generic algorithm: explicit tri-state, all three branches distinct
    if verdict is None:
        outcome = _generic_verdict(facts)
        if outcome.state is GenericState.REFUSED:
            # a step refused; the verdict and reason come from the algorithm
            verdict = outcome.verdict
            reason_id = outcome.reason_id
            message = outcome.message
            if outcome.would_close_it:
                would_close = outcome.would_close_it
        elif outcome.state is GenericState.ANSWERABLE:
            # step 7 reached: the verdict is answerable, never the pack default
            verdict = "answerable"
            reason_id = ANSWERABLE_REASON_ID
            message = ("Every required signal is present, every declared "
                       "validity condition holds and no guardrail refused; "
                       "the question is answerable.")
            would_close = None  # answered: no gap to close
        else:
            # NOT_EVALUABLE: the pack default applies ONLY here
            verdict = q.get("default_verdict", "unknown")
            reason_id = q.get("default_reason_id", "")
            if reason_id not in NOT_EVALUABLE_REASON_IDS:
                # a default reason outside the NOT_EVALUABLE vocabulary would
                # borrow a data-availability statement of fact the engine never
                # established; the engine substitutes its own capability reason
                reason_id = "engine_cannot_evaluate_requirements"
            message = outcome.message
            would_close = ("This is an engine-capability limit of analyzer "
                           "v0.1, not a capture gap; no capture-design change "
                           "closes it.")

    # labels: on_answerable mandatory labels + force-label guardrail labels
    labels = list((q.get("on_answerable") or {}).get("mandatory_labels") or [])
    for hit in facts.guardrail_hits:
        if hit.action in ("force-label", "refuse-unless-labelled") and hit.required_label:
            if hit.required_label not in labels:
                labels.append(hit.required_label)

    # strength
    on_ans = q.get("on_answerable") or {}
    if verdict in ("answerable", "partially-answerable"):
        strength = on_ans.get("max_strength", "UNSUPPORTED")
    else:
        strength = _VERDICT_STRENGTH.get(verdict, "UNSUPPORTED")
    if q.get("claim_category") == "insufficient-evidence" and strength not in (
            "UNSUPPORTED", "CONSISTENT-WITH-MODEL"):
        strength = "CONSISTENT-WITH-MODEL"

    # subclaim bookkeeping
    supported_subclaims = [sid for sid, s in sorted(facts.subclaims.items())
                            if s.get("supported")]
    unsupported_subclaims = [
        {"subclaim_id": sid, "verdict": "not-computable" if s.get("reason_id") == "precondition_failed"
         else ("not-collected" if s.get("reason_id") == "required_signal_absent" else "unknown"),
         "reason_id": s.get("reason_id", "")}
        for sid, s in sorted(facts.subclaims.items()) if not s.get("supported")
    ]

    return VerdictRecord(
        question_id=q.get("question_id"),
        verdict=verdict,
        scope=q.get("scope"),
        claim_category=q.get("claim_category"),
        reason_id=reason_id,
        message=message,
        supported_subclaims=supported_subclaims,
        unsupported_subclaims=unsupported_subclaims,
        missing=facts.missing_required,
        failed_preconditions=facts.failed_preconditions,
        triggered_guardrails=sorted(hit_ids),
        evidence=sorted(set(facts.evidence)),
        would_close_it=would_close,
        labels=sorted(set(labels)),
        wiki_ref=q.get("wiki_ref", ""),
        strength=strength,
    )