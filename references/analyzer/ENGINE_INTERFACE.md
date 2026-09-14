# ENGINE_INTERFACE — what the implementer must build (analyzer v0.1)

**Audience**: the coding model that implements the engine.
**Rule**: everything below is decided. No further design decisions are required or
permitted. Where this document says "refuse", it means refuse — not warn, not
approximate.

---

## 0. Two absolute constraints

1. **Rule packs are DATA, loaded at runtime.** The engine source contains **no**
   device-specific constants: no event names, no selectors, no block names, no
   register budgets, no instance counts, no frequencies, no request sizes, no
   architecture strings. A grep of the engine package for any such literal is a
   build failure. The only literals the engine may contain are the **closed
   vocabularies** defined in the public schemas (verdicts, absence kinds, unit names,
   precondition ids, conversion ids, refusal ids).
2. **Refusal is a first-class success.** Emitting a precise negative is the product.
   The engine must never substitute a default, an assumed constant, or a "best
   effort" number when a precondition is unmet.

Stdlib only, Python ≥ 3.10, no network, no hardware execution, no PyYAML. JSON in,
JSON out.

---

## 1. Package layout and module boundaries

```
lib/analyzer/
├── __init__.py
├── model.py         # dataclasses for capture, rule pack, results. NO logic beyond validation helpers.
├── capture_io.py    # load + validate a normalized capture (capture.schema.json)
├── rulepack.py      # load + validate a rule pack (rulepack.schema.json + observability.schema.json)
├── schema.py        # the stdlib "jsonschema-ish" subset validator
├── scope.py         # same_pass / windows / denominators / clock-domain resolution
├── convert.py       # C1..C9 conversions and the precondition evaluator
├── guardrails.py    # guardrail predicate evaluation
├── observability.py # question evaluation → verdict records
├── metrics.py       # metric computation (only for answerable/partially-answerable)
├── targets.py       # optimization-target emission
└── report.py        # JSON and text rendering

scripts/
├── analyze.py       # main CLI
└── capture_check.py # capture-only validation CLI
```

**Boundaries (enforced by import direction):**

```
schema.py  ← capture_io.py, rulepack.py
model.py   ← everything
scope.py   ← convert.py, observability.py, metrics.py
convert.py ← metrics.py, observability.py
guardrails.py ← observability.py, metrics.py, convert.py
observability.py ← metrics.py, targets.py
report.py  ← scripts only
```

`metrics.py` must not import `capture_io.py` or `rulepack.py`. `report.py` must not
compute anything. No module may import `scripts/`.

---

## 2. Function signatures (normative)

### 2.1 `schema.py`

```python
def validate(instance: object, schema: dict, *, path: str = "$") -> list[str]:
    """Return a list of human-readable errors; empty list means valid.
    Supports exactly: type, properties, required, additionalProperties, items,
    enum, const, oneOf, and local "$ref" into "#/definitions/...".
    Raises ValueError on an unsupported schema keyword (fail loudly, never skip)."""
```

### 2.2 `capture_io.py`

```python
def load_capture(path: str | Path) -> Capture:
    """Read JSON, validate against capture.schema.json, then apply the
    CAPTURE_CONTRACT §13 semantic rules. Raises CaptureInvalid (→ exit 3)."""

def semantic_check(raw: dict) -> list[str]:
    """The CAPTURE_CONTRACT §13 rules 1-8, as explicit checks. Pure function."""
```

### 2.3 `rulepack.py`

```python
def load_rulepack(root: str | Path) -> RulePack:
    """Load manifest.json + signals.json + metrics.json + questions.json +
    guardrails.json from `root`. Validate each against its schema, then
    cross-validate. Raises RulePackInvalid (→ exit 4)."""

def cross_validate(pack: RulePack) -> list[str]:
    """Every metric.required_signals / denominator_signal_ids resolves to a signal.
    Every question.required_signals resolves. Every referenced guardrail_id and
    conversion id exists. Every signal/metric/question/guardrail carries a non-empty
    wiki_ref and a non-empty provenance list -- missing either is an ERROR.
    Every signal with requires_pairing=true has a resolvable pairing_requirement.
    Signal ids are unique; metric ids are unique; question ids are unique."""
```

### 2.4 `scope.py`

```python
def same_pass(a: Observation, b: Observation) -> bool
def relation(a: Observation, b: Observation) -> str      # "same-pass" | "cross-pass" | "cross-run"
def resolve_window(cap: Capture, scope: str, dispatch_id: str | None) -> Window | None
def resolve_denominator(cap: Capture, pack: RulePack, metric: Metric,
                        numerator: Observation) -> tuple[Observation | None, str | None]
    """Returns (denominator_observation, refusal_reason_id)."""
def clock_for(cap: Capture, time_base_id: str, window: Window) -> tuple[float | None, str]
    """Returns (frequency_hz_or_None, frequency_status)."""
```

### 2.5 `convert.py`

```python
PRECONDITIONS: dict[str, Callable[[ConversionContext], bool]]   # "P.SAMEPASS" -> predicate

def evaluate_preconditions(ctx: ConversionContext, names: list[str]) -> list[str]:
    """Return the ids that FAILED, in declaration order."""

def convert(conversion_id: str, ctx: ConversionContext) -> ConversionResult:
    """conversion_id in {"C1".."C9"}. Never raises for a data problem;
    returns ConversionResult(status="refused", reason_id=..., unmet_preconditions=[...]).
    Raises ValueError only for an unknown conversion_id."""
```

`ConversionResult`:

```python
@dataclass(frozen=True)
class ConversionResult:
    conversion_id: str
    status: str                 # "ok" | "refused"
    value: float | None
    unit: str | None
    labels: list[str]           # e.g. ["cross-pass", "diluted-lower-bound"]
    reason_id: str | None
    unmet_preconditions: list[str]
    message: str
    would_close_it: str | None
    inputs: list[str]           # observation ids
```

### 2.6 `guardrails.py`

```python
PREDICATES: dict[str, Callable[[GuardrailContext], bool]]

def evaluate(pack: RulePack, ctx: GuardrailContext) -> list[GuardrailHit]:
    """Evaluate every guardrail whose applies_to matches ctx.stage.
    Deterministic order: by guardrail_id."""
```

`GuardrailHit`: `{guardrail_id, action, verdict_on_trigger, message, required_label,
would_close_it, evidence[]}`.

The engine implements the **predicate vocabulary**; the rule pack selects and
parameterises it. The v0.1 predicate vocabulary is fixed:

| Predicate id | True when |
|---|---|
| `inputs_span_multiple_runs` | The candidate computation's inputs have ≥ 2 distinct `run_id`, or any `run_id` is null. |
| `inputs_span_multiple_groups_same_run` | Same `run_id`, ≥ 2 distinct `group_id`. |
| `ratio_emitted_without_label` | A ratio's `relation` ≠ `same-pass` and `cross-pass` is not in `labels`. |
| `cycles_to_time_attempted` | Conversion `C2` is in the chain. |
| `clock_not_validated` | `frequency_status ∈ {assumed, unknown}` or no covering `frequency_window_ref`. |
| `clock_domain_unresolved` | Inputs span domains with no `paired-samples-in-capture` correlation, or `clock_regime_id` differs/null. |
| `level_signal_unpaired` | A `quantity_kind = level` input has no satisfied pairing, or `adjacency_verified = false`. |
| `integrator_saturated` | Any input has `saturation_status ∈ {saturated, suspected-saturated}`. |
| `zero_without_positive_control` | An input has `value = 0` and `zero_interpretation.usable_as_negative_result = false`. |
| `quotient_unit_not_dimensionless` | The result unit is not `dimensionless` while the requested presentation is a percentage/share. |
| `unbound_signal_in_config_emission` | Any signal in an emission request has `binding_status ≠ bound` or `executable_config_allowed = false`. |
| `scope_mismatch_kernel_for_mainloop` | Question scope ∈ {`mainloop-steady`,`per-iteration`} while the resolved denominator window kind is `kernel-window`. |
| `traffic_volume_used_as_bottleneck` | A bottleneck claim's only evidence is a volume/bandwidth signal with no wait-side signal and no controlled variation. |
| `static_bound_presented_as_measurement` | A metric with `is_measurement = false` is emitted without its `mandatory_sentence`. |
| `stall_converted_to_wall_time` | A `cycles-stall` input feeds conversion `C2` or a bandwidth/time output. |
| `byte_family_incomplete` | A `C1` family has a member absent from the same pass. |
| `hierarchy_levels_mixed` | Two byte-valued inputs carry different hierarchy-level labels without a declared cross-level model. |
| `reduction_mismatch` | Inputs differ in `aggregation_applied` with no declared compatibility rule. |
| `instance_count_unknown` | `C3` requested with `instance_count.status ≠ observed` or `topology_source ≠ tool-reported`. |
| `limiter_field_set_incomplete` | `limiter_field_set_complete = false` or `result_field_excluded = false`. |
| `distribution_missing` | A metric with `distribution_required = true` has an input whose `dispersion` is null. |
| `covariation_not_enumerated` | A before/after comparison is requested with no enumerated co-variation list. |

An unknown `predicate` id in a rule pack is a **rule-pack validation error**
(exit 4), never a silently skipped guardrail.

### 2.7 `observability.py`

```python
def evaluate_questions(cap: Capture, pack: RulePack,
                       filter_ids: list[str] | None = None) -> list[VerdictRecord]:
    """Implements OBSERVABILITY_MATRIX.md §3 exactly, including the §1 precedence
    order. Emits one VerdictRecord per question in the pack -- never omits one.
    `filter_ids` selects which questions to REPORT PROMINENTLY; all are still emitted."""
```

### 2.8 `metrics.py`

```python
def compute(cap: Capture, pack: RulePack,
            verdicts: list[VerdictRecord]) -> list[MetricResult]:
    """Compute only metrics referenced by verdicts whose value is 'answerable' or
    'partially-answerable'. For every other metric emit MetricResult(status='skipped',
    reason_id=<the question's reason_id>)."""
```

`MetricResult`:

```python
@dataclass(frozen=True)
class MetricResult:
    metric_id: str
    status: str                  # "ok" | "refused" | "skipped"
    value: float | None
    unit: str | None
    denominator_scope: str
    distribution: dict | None    # {"n","min","max","median","p10","p90","cv"}
    labels: list[str]
    strength: str
    is_measurement: bool
    mandatory_sentence: str | None
    reason_id: str | None
    unmet_preconditions: list[str]
    triggered_guardrails: list[str]
    evidence: list[str]
    wiki_ref: str
    provenance: list[dict]
```

**Hard rule**: if `distribution_required` is true and `distribution` is `None`, the
result is `refused` with `reason_id = "distribution_missing"`. A mean alone is never
emitted for such a metric.

### 2.9 `targets.py`

```python
def emit_targets(cap: Capture, pack: RulePack, verdicts: list[VerdictRecord],
                 metrics: list[MetricResult],
                 asserted_regime: str | None = None) -> list[TargetRecord]:
    """Regime defaults to 'undetermined'. asserted_regime sets
    regime_basis='caller-asserted' and must be echoed in the output as an assumption."""
```

### 2.10 `report.py`

```python
def render_json(result: AnalysisResult) -> str      # canonical, sorted keys, indent=2
def render_text(result: AnalysisResult) -> str      # human summary; no new facts
```

---

## 3. CLI contract

### 3.1 `scripts/analyze.py`

```
python scripts/analyze.py --capture PATH --rulepack PATH [options]

  --capture PATH        normalized capture JSON (required)
  --rulepack PATH       rule pack root directory (required)
  --question ID         repeatable; highlight these questions
  --scope SCOPE         kernel-window|mainloop-steady|per-iteration|per-wave|per-block-busy
  --assert-regime R     compute-bound|memory-bound  (recorded as caller-asserted)
  --json                emit the JSON result to stdout (default: text summary)
  --strict              exit 5 if ANY guardrail triggered (default: guardrail hits
                        are reported and exit stays 0)
  --emit-config         request an executable instrument configuration (see §5)
```

**No `--force`, no `--assume-*`, no `--best-effort` flag exists.** Adding one is a
contract violation.

### 3.2 `scripts/capture_check.py`

```
python scripts/capture_check.py --capture PATH [--rulepack PATH] [--json]
```

Validates the capture, prints the `unknowns[]` register and, with a rule pack, the
full observability verdict table **without computing any metric**. This is the
"what can this capture support?" command.

---

## 4. Exit codes

| Code | Meaning |
|---|---|
| `0` | Ran to completion. Verdicts and refusals in the output are **not** errors. |
| `1` | Usage error (bad arguments, unreadable path). |
| `2` | Internal error (a bug). Must never be used for a data condition. |
| `3` | Capture invalid: schema failure or a CAPTURE_CONTRACT §13 semantic violation. |
| `4` | Rule pack invalid: schema failure, cross-validation failure, missing `wiki_ref`, missing provenance, or an unknown predicate/conversion id. |
| `5` | `--strict` was given and at least one guardrail triggered. |
| `6` | `--emit-config` was requested and refused (§5). |

---

## 5. Executable-configuration emission

`--emit-config` produces an instrument configuration **only** when every requested
signal satisfies **all** of:

- `binding_status == "bound"`, and
- `executable_config_allowed == true`, and
- `instrument_event_name` is a non-null string, and
- `selector` is non-null, and
- `selector_provenance != "none"` and `!= "unknown"`.

If any requested signal fails any clause, the engine emits **no configuration at all**
(not a partial one), sets `"refused_configs": true`, lists the offending signal ids
with the failing clause, and exits `6`.

**A catalog id is never emitted as an instrument event name.** Any signal with
`name_kind == "catalog-id"` fails emission unconditionally.

---

## 6. Top-level output shape

```json
{
  "schema_version": 1,
  "analyzer_version": "0.1",
  "capture_id": "...",
  "rule_pack": {"id": "...", "version": "...", "classification": "public|private"},
  "target": { "...": "echo of capture.target" },
  "capture_summary": {
    "source_kinds": ["counter-collection"],
    "run_count": 0, "group_count": 0, "dispatch_count": 0, "observation_count": 0,
    "config_archived": false,
    "programming_verified_all": false,
    "windows_by_kind": {"kernel-window": 0, "mainloop-steady": 0}
  },
  "unknowns": [ { "...": "capture.unknowns entries, plus any the engine derived" } ],
  "verdicts": [ { "...": "observability.schema.json verdict_record" } ],
  "metrics": [ { "...": "MetricResult" } ],
  "conversions": [ { "...": "ConversionResult" } ],
  "refusals": [
    {
      "stage": "conversion|metric|question|output|config-emission",
      "reason_id": "...",
      "guardrail_id": "... or null",
      "message": "...",
      "evidence": ["..."],
      "would_close_it": "... or null"
    }
  ],
  "optimization_targets": [ { "...": "TargetRecord" } ],
  "labels_applied": ["cross-pass", "diluted-lower-bound"],
  "refused_configs": true,
  "executable": false
}
```

Ordering is deterministic: `verdicts` by `question_id`, `metrics` by `metric_id`,
`refusals` by `(stage, reason_id, guardrail_id)`, `unknowns` by `ref`. Keys are
sorted. Two runs over the same inputs must produce byte-identical JSON.

---

## 7. Required refusal behaviour (summary of the non-negotiables)

1. Preconditions are checked **before** arithmetic; no value is computed and then
   discarded.
2. A refusal record always carries `reason_id`, a one-sentence factual `message`,
   `evidence[]`, and `would_close_it` whenever the gap is recoverable.
3. The engine never rewrites a refusal as a hedge. Banned in all generated text:
   "appears to be", "seems to", "likely" without a stated prior and alternative,
   "no observable exists", "we can conclude that … although". `report.py` must
   contain an explicit banned-phrase check over its own output and fail (exit 2) if
   it emits one.
4. An insufficient-evidence output has five parts: the question restated, what is
   observable, what is not observable **and of which kind**, what would close the
   gap, and the explicit refusal sentence. `report.py` renders exactly these.
5. Labels never weaken downstream: `cross-pass`, `diluted-lower-bound`,
   `derived-from-shape`, `total-traffic-not-useful-traffic` and hierarchy-level
   labels propagate to every derived value.
6. Strictest `disclosure_marking` and weakest `validation_status` propagate.
7. `programming_verified = false` on any input propagates to the output and caps the
   claim; it never silently disappears.
8. Every emitted claim carries `wiki_ref` and `provenance` inherited from the rule
   pack entry that licensed it. A claim with no `wiki_ref` is a bug (exit 2).

---

## 8. Test obligations

The implementer must ship tests covering at minimum:

| Test | Expected |
|---|---|
| Capture with a missing field encoded as `0` | exit `3` |
| Capture with `status != observed` and non-null `value` | exit `3` |
| Rule-pack entry without `wiki_ref` | exit `4` |
| Rule pack referencing an unknown guardrail predicate | exit `4` |
| Ratio across two `run_id`s | refusal `cross_run_division`, no value |
| Ratio across two `group_id`s in one run, unlabelled | guardrail `cross_group_ratio_as_same_pass` |
| Same ratio with `cross-pass` in labels | allowed, label present in output |
| Cycles→time with `frequency_status = assumed` | refusal `cycles_to_time_without_validated_clock` |
| Level signal without its integrator | refusal `level_counter_unpaired` |
| Saturated integrator used as a denominator | refusal `saturated_accumulator` |
| Zero input without positive control | refusal `zero_without_positive_control` |
| Cost-per-instruction requested as a percentage | refusal `cost_per_instruction_called_percentage` |
| `--emit-config` with an unbound signal | exit `6`, `refused_configs: true`, no config |
| Mainloop question with only a kernel window | refusal `whole_kernel_denominator_for_mainloop_question` |
| Distribution-required metric with `dispersion = null` | refusal `distribution_missing` |
| Determinism run: same inputs twice | byte-identical JSON |
| Grep of `lib/analyzer/` for device-specific literals | no matches |

---

## 9. What the implementer must NOT do

- Do not add a device-specific constant to the engine, even as a "default".
- Do not infer a unit, an instance count, a frequency, an iteration count or a window
  boundary that the capture did not state.
- Do not compute a metric for a question whose verdict is not
  `answerable`/`partially-answerable`.
- Do not merge `cross-pass` into `same-pass` under any circumstance.
- Do not treat `0` as absent or absent as `0`.
- Do not emit a partial configuration, a partial byte-family sum, or a partial
  limiter census.
- Do not upgrade a verdict or a strength level on the basis of arithmetic
  reproduction. Reproducing a number establishes arithmetic correctness only.
