# UNIT_CONVERSION_RULES — declarative conversions with required preconditions (analyzer v0.1)

**Status**: contract only. Vendor-neutral. All device-specific constants
(request sizes, instance counts, frequencies, event names) live in the rule pack.

---

## 0. The default behaviour

> **When a precondition is unmet, the conversion is REFUSED with a named reason.
> The engine never emits a best-effort number, never substitutes a default, never
> falls back to an assumed constant, and never silently degrades a conversion into a
> weaker one.**

A refused conversion returns:

```json
{
  "conversion_id": "C2",
  "status": "refused",
  "reason_id": "cycles_to_time_without_validated_clock",
  "unmet_preconditions": ["P.CLOCK.VALIDATED", "P.CLOCK.WINDOW"],
  "message": "<one factual sentence>",
  "would_close_it": "<concrete artifact, signal, or experiment>"
}
```

`would_close_it` is mandatory whenever the missing input is recoverable in a future
capture. That is what turns a dead end into a capture-design action item.

---

## 1. Shared precondition vocabulary

Conversions are defined against these named preconditions. Each is a boolean the
engine evaluates from the normalized capture alone.

| Id | Condition |
|---|---|
| `P.UNIT.CONFIRMED` | Every input's `unit_status ∈ {confirmed-by-definition, stated-by-tool}`. |
| `P.SAMEPASS` | All inputs satisfy `same_pass` (same `run_id` **and** same `group_id`, both non-null). |
| `P.SAMERUN` | All inputs share a non-null `run_id`. |
| `P.SAMEBLOCK` | All inputs come from the same hardware block. |
| `P.AGG.COMPATIBLE` | All inputs share the same `aggregation_applied`, or a declared reduction-compatibility rule in the metric covers the mismatch. |
| `P.AGG.INSTANCE_KNOWN` | Every input has `instance_count.status = observed`. |
| `P.TOPOLOGY.REPORTED` | `target.topology_source = tool-reported` for the level being converted. |
| `P.NOSAT` | No input has `saturation_status ∈ {saturated, suspected-saturated}`. |
| `P.PAIRED` | Every input whose rule-pack entry declares `requires_pairing` has its pairing satisfied **and** `adjacency_verified = true`. |
| `P.CLOCK.VALIDATED` | The target domain's `frequency_status ∈ {measured-in-window, reported-constant}`. |
| `P.CLOCK.WINDOW` | `frequency_window_ref` covers the conversion window. |
| `P.CLOCK.REGIME` | `clock_regime_id` is non-null and equal across every input and the frequency source. |
| `P.CLOCK.DOMAIN` | Every cycle input shares one `domain_id`; cross-domain requires a `correlated_domains` entry with `evidence = paired-samples-in-capture`. |
| `P.WINDOW.SCOPED` | A window of the required `kind` exists with `start`/`end` observed. |
| `P.WINDOW.MAINLOOP` | The window is `mainloop-steady` with `contains_non_loop_work = false`, `boundary_evidence` present and `derivation ≠ unknown`. |
| `P.ITER.KNOWN` | `window.iteration_count.status = observed`. |
| `P.PAIRSET.COMPLETE` | Every member of a declared signal family needed by the formula is present in the same pass. |
| `P.SIZECONST.SOURCED` | Any per-unit size constant (bytes per request, ops per instruction, …) comes from the rule pack with a cited provenance, not from a name, not from an assumption. |
| `P.ZERO.CONTROLLED` | Any input equal to zero has `zero_interpretation.usable_as_negative_result = true`. |
| `P.PROGVERIFIED` | Every input has `programming_verified = true`. |
| `P.LEVEL.NOTLEVEL` | No input is a `level`-kind signal being read without its integrator. |

---

## 2. The conversions

Each conversion states: **inputs → output unit**, its preconditions, and its failure
mode. `required` preconditions refuse on failure. `caveat` preconditions do not
refuse but force a mandatory label on the output.

---

### C1 — requests → bytes

| | |
|---|---|
| **Inputs** | A set of request-count observations, one per logical-size bucket of a declared family; the per-bucket byte size from the rule pack. |
| **Formula** | `bytes = Σ_b ( requests_b × size_bytes_b )` over **every** bucket `b` in the family. |
| **Output unit** | `bytes`, scoped to **the counting block's view of logical request bytes**. |
| **Required** | `P.UNIT.CONFIRMED`, `P.SAMEPASS`, `P.SAMEBLOCK`, `P.AGG.COMPATIBLE`, `P.PAIRSET.COMPLETE`, `P.SIZECONST.SOURCED`, `P.ZERO.CONTROLLED` |
| **Caveat labels** | Output is always labelled with its **hierarchy level**. |
| **Failure mode** | If any family member is absent: `incomplete_request_size_family`. Computing the sum over the present members alone silently assumes the absent ones are zero — that assumption is untested, so the byte figure is refused, not partially emitted. |
| **Never** | The result is not device memory traffic, not delivered bytes, and not comparable to a byte counter at a different hierarchy level without declaring a cross-level model (`cross_hierarchy_byte_comparison`). |

---

### C2 — cycles → time

| | |
|---|---|
| **Inputs** | A cycle-valued observation in domain *D*; a frequency for *D*. |
| **Formula** | `time_seconds = cycles / frequency_hz` |
| **Output unit** | `seconds` (report in `nanoseconds`), **in domain D's regime**. |
| **Required** | `P.UNIT.CONFIRMED`, `P.CLOCK.VALIDATED`, `P.CLOCK.WINDOW`, `P.CLOCK.REGIME`, `P.CLOCK.DOMAIN`, `P.NOSAT` |
| **Caveat labels** | If the frequency is `derived-from-correlation`, the output carries `frequency_evidence: derived-from-correlation` and names both windows. |
| **Failure mode** | `cycles_to_time_without_validated_clock` (no validated frequency or no covering window) · `cycles_to_time_clock_regime_mismatch` (regime differs or unknown) · `cycles_to_time_domain_uncorrelated` (cross-domain with no paired-sample evidence). |
| **Never** | A frequency measured during a different run, a different regime, or a telemetry window that does not overlap the conversion window may not be used. A *mean* frequency over a longer window is not a frequency for a shorter one unless the regime is shown constant. |

---

### C3 — per-instance → per-device (and back)

| | |
|---|---|
| **Inputs** | An observation with a known `aggregation_scope` and `instance_count`; the topology level being converted. |
| **Formula** | `per_device = per_instance × instance_count` — or, for an already-summed value, `per_instance = summed / instance_count`. |
| **Output unit** | Same unit, different scope. |
| **Required** | `P.AGG.INSTANCE_KNOWN`, `P.TOPOLOGY.REPORTED`, `P.AGG.COMPATIBLE`, `P.UNIT.CONFIRMED` |
| **Failure mode** | `instance_count_unknown` · `topology_assumed` (when `topology_source ≠ tool-reported`) · `reduction_not_invertible`. |
| **Never** | A `max`-reduced value **cannot** be converted to a device total: `max` over instances is a different quantity from a sum, and no instance count recovers it. The engine refuses `reduction_not_invertible` rather than multiplying. Equally, "the block has one instance per unit" is an assumption, not a topology report. |

---

### C4 — counter total → per-iteration

| | |
|---|---|
| **Inputs** | A counter total accumulated over a window; the iteration count for that window. |
| **Formula** | `per_iteration = total / iteration_count` |
| **Output unit** | Input unit per iteration. |
| **Required** | `P.WINDOW.SCOPED`, `P.WINDOW.MAINLOOP` (when the question's scope is the steady loop), `P.ITER.KNOWN`, `P.NOSAT`, `P.SAMERUN` |
| **Caveat labels** | If `window_is_larger_than_dispatch ≠ false`, the output is labelled `diluted-lower-bound`. |
| **Failure mode** | `iteration_count_absent` · `mainloop_window_unestablished` · `whole_kernel_denominator_for_mainloop_question` (when a `kernel-window` total is offered for a mainloop-scoped question). |
| **Never** | Dividing a whole-kernel total by an iteration count does **not** produce a mainloop per-iteration figure: the total includes prologue, epilogue and non-loop work. That substitution is a named guardrail violation, not an approximation. |

---

### C5 — instruction-share versus time-share

These are **two different metrics** and the conversion between them does not exist
in v0.1.

| | Instruction share | Time share |
|---|---|---|
| **Definition** | `instructions_of_class / instructions_total` | `cycles_attributable_to_class / cycles_of_the_scope` |
| **Output unit** | dimensionless, bounded by 1 | dimensionless, bounded by 1 |
| **Required** | `P.UNIT.CONFIRMED`, `P.SAMEPASS`, `P.SAMEBLOCK`, `P.AGG.COMPATIBLE`, `P.ZERO.CONTROLLED` | the same, **plus** `P.CLOCK.DOMAIN` and a denominator legal under `TIME_ATTRIBUTION_MODEL.md` §2 |
| **Failure mode** | `missing_denominator` naming the specific missing instruction-total signal and block | `missing_denominator` naming the specific missing cycle-domain signal and block |

**The forbidden bridge**: `cycles_of_class / instructions_of_class` is a legal
quantity — a **cost per instruction**, in cycles per instruction. It is:

- **not** dimensionless,
- **not** bounded by 1,
- **not** a percentage, a share, or a fraction of anything.

Calling it a percentage is guardrail `cost_per_instruction_called_percentage`.
Computing it is permitted **only** with `P.SAMEBLOCK` (or a declared cross-block
mapping), `P.SAMEPASS` (or an explicit `cross-pass` label), and `P.AGG.COMPATIBLE`;
otherwise the numeric quotient may be calculated but must be reported as
**not a validated cost metric**.

---

### C6 — level signal → window integral

| | |
|---|---|
| **Inputs** | A `level`-kind signal and its declared integrator companion. |
| **Formula** | `integral = value(integrator)`, then any quotient the signal's own definition prescribes. |
| **Output unit** | `unit(level) × cycles`, then whatever the prescribed quotient yields. |
| **Required** | `P.PAIRED` (companion present **and** `adjacency_verified = true`), `P.NOSAT`, `P.SAMEPASS`, `P.UNIT.CONFIRMED`, `P.LEVEL.NOTLEVEL` |
| **Failure mode** | `level_counter_unpaired` (no companion, or adjacency unverified because the instrument configuration was not archived) · `saturated_accumulator` (the integrator is at its ceiling; a saturated value must not be divided) · `level_read_without_integrator`. |
| **Never** | A level signal read on its own at the end of a window is **not** a total. A zero level reading is **not** a measurement of zero — it has multiple distinct explanations that the capture cannot distinguish (see the rule pack's `known_zero_explanations`). |

---

### C7 — cycle count → utilization fraction

| | |
|---|---|
| **Inputs** | A cycle numerator and a cycle-domain denominator. |
| **Formula** | `fraction = numerator_cycles / denominator_cycles` |
| **Output unit** | dimensionless, in `[0, 1]` |
| **Required** | `P.UNIT.CONFIRMED`, `P.SAMEPASS`, `P.SAMEBLOCK`, `P.AGG.COMPATIBLE`, `P.CLOCK.DOMAIN`, `P.NOSAT`, `P.ZERO.CONTROLLED` |
| **Caveat labels** | `diluted-lower-bound` when the counting window exceeds the dispatch. |
| **Failure mode** | `missing_denominator` (must name the signal and block) · `cross_block_utilization_unvalidated` · `reduction_mismatch` (numerator summed, denominator max-reduced, or vice versa — the quotient is then a different quantity and is refused). |

---

### C8 — elapsed time → effective bandwidth

| | |
|---|---|
| **Inputs** | A byte figure from C1 (or a tool-reported byte figure) and an elapsed time for the **same** window and run. |
| **Formula** | `bandwidth = bytes / seconds` |
| **Output unit** | bytes per second, **at the hierarchy level of the byte figure**. |
| **Required** | C1 satisfied, `P.WINDOW.SCOPED`, `P.SAMERUN`, and either a timestamped window or C2 satisfied. |
| **Caveat labels** | Mandatory hierarchy-level label; mandatory `useful-vs-total` label (see below). |
| **Failure mode** | `bandwidth_window_mismatch` (bytes and time from different windows or runs) · `cross_hierarchy_byte_comparison` (bytes from one level, time or comparison target from another). |
| **Never** | Redundant or re-fetched traffic counted as bandwidth is **traffic**, not *effective* bandwidth. v0.1 has no signal that separates useful from redundant bytes unless the rule pack supplies one; absent that, the output is labelled `total-traffic-not-useful-traffic` and must not be presented as an efficiency gain. |

---

### C9 — shape-derived expectation → comparison

| | |
|---|---|
| **Inputs** | Problem shape and per-instruction shape constants from the rule pack; an observed count. |
| **Formula** | `expected = f(shape)` using integer arithmetic only. |
| **Output unit** | Same unit as the observed count. |
| **Required** | `P.SIZECONST.SOURCED` |
| **Caveat labels** | Output is always labelled `derived-from-shape`, never `measured`. |
| **Failure mode** | `shape_constant_unsourced`. |
| **Never** | Agreement between an observed count and a shape-derived expectation does **not** prove one-increment-per-operation semantics or the absence of redundant work; it proves the two numbers are equal. |

---

## 3. Conversion-chain rules

1. **Preconditions compose by conjunction.** A chained conversion requires the union
   of every step's preconditions; failure anywhere refuses the whole chain.
2. **Labels propagate and never weaken.** `cross-pass`, `diluted-lower-bound`,
   `derived-from-shape`, `total-traffic-not-useful-traffic` and hierarchy-level
   labels attach to every downstream value.
3. **Strictest marking wins.** A derived value inherits the strictest
   `disclosure_marking` and the weakest `validation_status` of its inputs.
4. **`programming_verified = false` on any input** sets it on the output. It does not
   by itself refuse a conversion, but it caps every claim built on the result and
   must appear in the output record.
5. **Refusals are not errors.** A refused conversion is a successful analysis
   outcome: it answers "what can this capture support?" with a precise negative.

---

## 4. Refusal id index

`incomplete_request_size_family` ·
`cycles_to_time_without_validated_clock` ·
`cycles_to_time_clock_regime_mismatch` ·
`cycles_to_time_domain_uncorrelated` ·
`instance_count_unknown` ·
`topology_assumed` ·
`reduction_not_invertible` ·
`reduction_mismatch` ·
`iteration_count_absent` ·
`mainloop_window_unestablished` ·
`whole_kernel_denominator_for_mainloop_question` ·
`missing_denominator` ·
`cost_per_instruction_called_percentage` ·
`level_counter_unpaired` ·
`level_read_without_integrator` ·
`saturated_accumulator` ·
`cross_block_utilization_unvalidated` ·
`bandwidth_window_mismatch` ·
`cross_hierarchy_byte_comparison` ·
`shape_constant_unsourced` ·
`zero_without_positive_control` ·
`cross_run_division` ·
`cross_group_ratio_as_same_pass`
