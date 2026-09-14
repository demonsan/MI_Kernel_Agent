# OBSERVABILITY_MATRIX — question → required signals → validity → verdict (analyzer v0.1)

**Status**: contract only. Vendor-neutral. The **instance** of this matrix for a
given target is rule-pack data (`questions.json`), never engine code.

This is the artifact that answers **"what can this capture support?" before any
attribution is attempted.** The engine runs the matrix first. Metrics are computed
only for questions whose verdict is `answerable` or `partially-answerable`.

---

## 1. Verdict vocabulary (closed, machine-emittable)

| Verdict | Meaning | Actionability |
|---|---|---|
| `answerable` | Every required signal is present, every validity condition holds, every conversion's preconditions are met. | Compute and report. |
| `partially-answerable` | A proper subset of the required signal set is satisfied and the question decomposes into sub-claims, at least one of which is fully supported. The unsupported sub-claims are enumerated. | Report the supported part **and** the enumerated gap. Never round up to `answerable`. |
| `not-collected` | The signal exists on this instrument and was simply not selected in this capture. | **Recoverable in the next capture.** `would_close_it` names the signal(s) and group design. |
| `not-computable` | The signals are present but a required denominator, window, pairing, clock or same-pass relationship is missing, so the arithmetic is not licensed. | Recoverable by capture *design* change (grouping, window, archived configuration). |
| `not-measurable-by-this-instrument` | The instrument class cannot observe the phenomenon at all, regardless of configuration. A different instrument is needed. | Names the instrument that could. |
| `unknown-semantics` | A value exists but its unit, scope or definition is not established by the rule pack. The value must not enter arithmetic. | Recoverable only by obtaining the defining document. |
| `unknown` | None of the above can be determined. Must be rare; each occurrence is itself reportable as a rule-pack gap. | Names what is missing from the rule pack. |

**Precedence when several apply** (the engine emits exactly one verdict):

```
unknown-semantics
  > not-measurable-by-this-instrument
  > not-collected
  > not-computable
  > partially-answerable
  > answerable
  > unknown
```

Rationale: a question whose semantics are undefined cannot be rescued by collecting
more of the same; an instrument-class impossibility cannot be rescued by
re-collecting; a not-collected signal is a stronger blocker than a denominator
problem because the value does not exist at all.

---

## 2. Question record shape

Every question in the matrix carries:

| Field | Purpose |
|---|---|
| `question_id` | Stable id, referenced by outputs and by `unknowns[].blocks`. |
| `question_text` | The question as a user would ask it, precisely restated. |
| `scope` | One of the denominator scopes in `TIME_ATTRIBUTION_MODEL.md` §2. **A question carries its own scope**; a whole-kernel answer never satisfies a mainloop-scoped question. |
| `claim_category` | `static-bound` \| `recorded-local-observation` \| `limiter-census` \| `end-to-end-bottleneck` \| `insufficient-evidence` — the output category the answer must be assigned to. |
| `required_signals[]` | Each: `{signal_id, role, necessity}` where `role ∈ {numerator, denominator, pairing-companion, positive-control, identity, window, frequency-source, family-member}` and `necessity ∈ {required, one-of, optional}`. |
| `one_of_groups[]` | Alternative satisfying sets, for questions with more than one valid instrument path. |
| `validity_conditions[]` | Named preconditions from `UNIT_CONVERSION_RULES.md` §1, plus question-specific ones. |
| `conversions[]` | Conversion ids that must succeed. |
| `guardrails[]` | Guardrail ids that must not trigger. |
| `verdict_rules[]` | Ordered `{when, verdict, reason_id}` rules; first match wins. |
| `default_verdict` + `default_reason_id` | What to emit **only** when the engine genuinely cannot evaluate the question's declared requirements (NOT_EVALUABLE). Never a shortcut to a refusal: a data-availability constraint belongs in a `verdict_rule` with its real precondition, never in the default. |
| `on_answerable` | The metric ids to compute and the mandatory labels to attach. |
| `would_close_it` | Per-verdict text naming the concrete artifact, signal set, group design or experiment. |
| `wiki_ref` | Page id backing the semantics. **Mandatory in every rule-pack instance.** |
| `provenance` | Where each assertion came from. |

---

## 3. Evaluation algorithm (normative)

For each question, in order:

1. **Resolve identity.** If the capture has no dispatch matching the question's
   kernel/scope filter → `not-collected` (`no_matching_dispatch`).
2. **Resolve signals.** For each `required` and each satisfied `one-of` group,
   locate observations. Any `required` signal absent from the capture →
   `not-collected`, with `would_close_it` naming it.
   A signal present but whose rule-pack entry has `semantics_status = unknown` →
   `unknown-semantics`.
3. **Instrument-class check.** If the rule pack marks the question
   `not_measurable_by[source_kind]` for every source kind present in the capture →
   `not-measurable-by-this-instrument`.
4. **Validity conditions.** Evaluate every named precondition. Any failure whose
   class is *arithmetic licensing* (denominator, window, pairing, same-pass, clock,
   saturation, instance count) → `not-computable` with the failing precondition ids.
   The set evaluated here is the question's declared `validity_conditions` **plus
   the arithmetic-licensing preconditions its own declared roles imply**. Step 4
   is a property of the candidate computation, not of what a pack author
   remembered to write down: a pack omission must never be able to turn an
   uncomputable quotient into an `answerable` verdict that the metric stage then
   refuses. Implied today: a question declaring both a `numerator`-role and a
   `denominator`-role signal forms a quotient, so `P.AGG.COMPATIBLE` is required
   whether or not the pack lists it — a quantity reduced one way over hardware
   instances divided by one reduced another way is not the ratio it appears to
   be. Implied preconditions only ever ADD a refusal; they never license an
   answer, and the resulting refusal is a resolved fact about the capture, never
   a NOT_EVALUABLE engine-capability statement.
5. **Guardrails.** Evaluate every referenced guardrail against the candidate
   computation. A trigger → the guardrail's own verdict (normally `not-computable`)
   and its refusal message, verbatim.
6. **Decomposition.** If the question declares sub-claims and only some survive
   steps 2–5 → `partially-answerable`, listing supported and unsupported sub-claims
   separately.
7. Otherwise → `answerable`.

**Verdict resolution (normative).** For each question the engine resolves the
verdict in this order:

1. The question's `verdict_rules`, in order — first match wins.
2. Otherwise the section 3 algorithm above, which returns an explicit tri-state
   outcome — never an ambiguous sentinel:
   - **REFUSED** — a step refused (steps 1–6). The verdict and `reason_id` come
     from the algorithm.
   - **ANSWERABLE** — step 7 was reached. The verdict is `answerable`; the pack
     default never overrides a successful evaluation.
   - **NOT_EVALUABLE** — the engine genuinely cannot evaluate the question's
     declared requirements (for example, a declared `verdict_rule` depends on a
     fact that no capture can establish, such as per-execution trace structure).
     Refusals grounded in established facts (steps 1–5) still win over this
     state; only the *answer* conclusion requires that every declared
     requirement was actually evaluated.
3. The pack `default_verdict` applies **ONLY on NOT_EVALUABLE**. On ANSWERABLE
   the verdict is `answerable`; on REFUSED the verdict and reason come from the
     algorithm.

**NOT_EVALUABLE reasons are engine-capability statements.** The reason must
state that the engine could not evaluate the question's requirements and must
NOT borrow a data-availability reason such as a missing denominator or an
uncollected signal — those belong to REFUSED outcomes backed by resolved facts.
The NOT_EVALUABLE reason vocabulary is distinct:
`engine_cannot_evaluate_requirements`, `requirement_fact_not_establishable`.

**Rule-pack invariant (enforced at rule-pack load):** a question's
`default_verdict.reason_id` MUST NOT equal any `reason_id` used by that same
question's `verdict_rules`. A default that reuses a rule reason can emit, on a
capture the rules already cleared, a statement of fact the resolved facts
contradict. A pack declaring a substantive data-availability constraint must
express it as a `verdict_rule` with its real precondition, never as a default.

**Every verdict carries `evidence[]`** — the observation ids, window ids and
precondition results that produced it. A verdict with no evidence trail is invalid.

---

## 4. Output record (machine-emittable)

```json
{
  "question_id": "...",
  "verdict": "answerable|partially-answerable|not-collected|not-computable|not-measurable-by-this-instrument|unknown-semantics|unknown",
  "scope": "mainloop-steady",
  "claim_category": "recorded-local-observation",
  "reason_id": "missing_denominator",
  "message": "one factual sentence",
  "supported_subclaims": ["..."],
  "unsupported_subclaims": [{"subclaim": "...", "verdict": "...", "reason_id": "..."}],
  "missing": [{"signal_id": "...", "role": "denominator", "kind": "not-collected"}],
  "failed_preconditions": ["P.SAMEPASS"],
  "triggered_guardrails": ["cross_group_ratio_as_same_pass"],
  "evidence": ["observation:...", "window:...", "group:..."],
  "would_close_it": "...",
  "labels": ["cross-pass", "diluted-lower-bound"],
  "wiki_ref": "...",
  "strength": "DIRECTLY-OBSERVABLE|DERIVED-WITH-STATED-ASSUMPTIONS|SPECIFICATION-CONFIRMED|CONSISTENT-WITH-MODEL|CAUSAL-HYPOTHESIS|UNSUPPORTED"
}
```

---

## 5. Generic question families the matrix must cover

A conforming rule-pack instance must supply at least one question in each family.
Families are vendor-neutral; their signal bindings are not.

| Family | Typical scope | Usual failure |
|---|---|---|
| **Residency / occupancy — measured** | kernel-window | `not-computable` when the level signal is unpaired or its integrator is saturated; `unknown-semantics` when a zero reading has several indistinguishable causes. |
| **Residency — static ceiling** | kernel-window | `answerable` only as a `static-bound` claim; **never** reported as measured occupancy. |
| **Matrix/compute pipeline continuity** | mainloop-steady, per-iteration | `not-computable` when no mainloop window is established. |
| **Instruction mix** | kernel-window | `not-computable` without a same-pass instruction total; instrument divergence must be declared. |
| **Local stall magnitude** | per-block-busy | `answerable` as a raw native-unit observation; the *fraction* is usually `not-computable` for want of a same-block same-pass cycle denominator. |
| **Stall hideability / critical path** | per-wave or mainloop-steady | `unknown` absent concurrency + independence evidence. |
| **Memory traffic / bandwidth** | kernel-window | `not-computable` when a request-size family is incomplete; `cross_hierarchy_byte_comparison` when levels are mixed. |
| **Cache behaviour** | per-block-busy | `not-collected` is the common verdict. |
| **Frequency limiter census** | telemetry-window | `not-computable` when the exported limiter field set is incomplete; always window-scoped, `sole` and `tied` counted separately. |
| **Cycles→time / wall-time attribution** | any | `not-computable` without a validated frequency source and clock domain. |
| **End-to-end bottleneck** | kernel-window | `not-computable` (isolation absent) in every single-capture case. |
| **Why did a wave not issue** | per-wave | typically `not-measurable-by-this-instrument` for counter-collection and instruction-trace alike; names the instrument that could answer it. |

---

## 6. Non-negotiables

1. **The matrix runs before attribution.** An engine that computes a metric before
   emitting the question's verdict violates this contract.
2. **A verdict is never upgraded by a plausible assumption.** Only new evidence in the
   capture, or a rule-pack entry with cited provenance, moves a verdict.
3. **`not-collected` must always carry `would_close_it`.** It is the most actionable
   verdict in the vocabulary and its value is destroyed by leaving it bare.
4. **Silence is not a verdict.** Every question in the loaded matrix appears in the
   output with a verdict, including the ones that were not asked about — the caller
   may filter, the engine may not omit.
5. **"No signal in this capture matches X" is not "the instrument cannot observe X"
   and is not "the phenomenon is unobservable".** These are three different verdicts
   (`not-collected`, `not-measurable-by-this-instrument`, and — for the third — a
   claim the analyzer does not make at all).

---

## 7. Companion schema

`observability.schema.json` in this directory defines the machine-checkable shape of
a question record and a verdict record.
