# OPTIMIZATION_TARGETS — the optimization-target contract (analyzer v0.1)

**Status**: contract only. Vendor-neutral. Any device-specific instruction class,
pipe name, cadence or capacity lives in the rule pack.

An *optimization target* is a declarative statement of **what a proposed change must
increase or decrease**, together with **the denominator it is measured against** and
the **anti-patterns that would move the number without moving performance**.

The analyzer emits a target only when the regime that selects it has been
**established**, not assumed.

---

## 1. Regime selection is itself a claim

| Regime | May be asserted only when |
|---|---|
| `compute-bound` | An end-to-end bottleneck claim is supported (isolation + accounting + ruled-out alternatives), **or** the caller supplies the regime as a stated assumption. |
| `memory-bound` | Same bar. |
| `undetermined` | Default. High traffic volume alone does **not** select `memory-bound`; a non-zero stall alone does **not** select `compute-bound`. |

> **High traffic is not a bottleneck.** A data path can carry large volume without
> being the constraint, because the consumer may receive data before it needs it.
> Volume counters measure *traffic*, not *waiting*.

When the regime is `undetermined`, the engine emits both target definitions marked
`conditional`, with the experiment that would select between them. It does not pick
one.

---

## 2. Target: compute-bound

**Objective**: maximize **effective continuity of the target compute-instruction
class within the steady loop**.

| | |
|---|---|
| **Primary metric scope** | `mainloop-steady` or `per-iteration`. **Never `kernel-window`.** |
| **Numerator** | Cycles (or time) attributable to the target instruction class within the scope. |
| **Denominator** | The measured steady-loop period for the same scope, same run, same pass. |
| **Secondary metric** | Chain continuity: the distribution of contiguous run-lengths of the target class, and the distribution of inter-execution pipe gaps. |
| **Reporting requirement** | **Distribution, not mean.** Median and percentiles at minimum; a small number of anomalous iterations distorts a mean. Reporting only the best iteration is cherry-picking and is a contract violation. |
| **Optimization direction** | Lengthen contiguous chains of the target class to reduce pipeline restart gaps; reduce the per-iteration period without removing required work. |

### 2.1 What this target IS

- A measure of how continuously the target pipeline is fed within the loop.
- The primary compute-bound optimization target.

### 2.2 What this target is NOT

- Not a measure of whole-device utilization — other execution resources and other
  concurrent work are outside its scope.
- Not a measure of memory efficiency; that is a separate analysis.
- Not valid when the denominator was artificially reduced or the numerator
  artificially inflated (§4).

### 2.3 Anti-patterns (each is a detectable, named check)

| Anti-pattern | Why it is invalid | Detection |
|---|---|---|
| `shrink_denominator_by_deleting_required_work` | Removing prologue/epilogue work shrinks the denominator without improving throughput. | Metric improves while an end-to-end time or a same-work invariant does not. |
| `inflate_numerator_with_useless_work` | Adding target-class instructions that compute nothing raises the numerator and wastes power. | Metric improves while a shape-derived expected operation count is exceeded. |
| `cherry_pick_best_iteration` | Reporting the best iteration hides the distribution. | Output lacks a distribution block. |
| `denominator_scope_switch` | Quoting a whole-kernel fraction for a mainloop question. | Guardrail `whole_kernel_denominator_for_mainloop_question`. |

---

## 3. Target: memory-bound

**Objective**: maximize **effective bandwidth** — useful bytes delivered per unit
time at the hierarchy level that constrains the kernel.

| | |
|---|---|
| **Primary metric scope** | `kernel-window` or `mainloop-steady`, stated explicitly. |
| **Numerator** | **Useful** bytes: bytes required by the algorithm at the stated hierarchy level. |
| **Denominator** | Elapsed time of the same window, same run, from a timestamped source or a validated cycles→time conversion. |
| **Mandatory labels** | Hierarchy level of the byte figure; `useful-vs-total` classification; `diluted-lower-bound` when the counting window exceeds the dispatch. |
| **Reporting requirement** | Distribution across dispatches/iterations, with dispersion. |
| **Optimization direction** | Increase useful bytes per unit time: improve reuse, improve request granularity and alignment, overlap transfer with compute, avoid redundant refetch. |

### 3.1 What this target is NOT

- Not a count of transactions at an arbitrary hierarchy level presented as device
  traffic. Byte figures from different levels differ by hits, allocation policy and
  request granularity, and comparing them is a **cross-level model**, not a
  consistency check.
- Not "bytes moved" when part of those bytes are redundant refetches.

### 3.2 Anti-patterns

| Anti-pattern | Why it is invalid | Detection |
|---|---|---|
| `count_redundant_traffic_as_bandwidth` | Re-fetching the same data raises measured bytes/second while doing no additional useful work. | Bandwidth improves while useful-byte accounting (algorithmic requirement) is unchanged or worsens. |
| `shrink_denominator_by_narrowing_window` | Measuring bandwidth over a hand-picked burst rather than the stated window. | Window `derivation = caller-annotated` with no `boundary_evidence`. |
| `inflate_numerator_with_useless_traffic` | Issuing extra transfers to raise the byte count. | Byte total exceeds the shape-derived algorithmic requirement. |
| `hierarchy_level_swap` | Numerator from one level, comparison target from another. | Guardrail / refusal `cross_hierarchy_byte_comparison`. |

### 3.3 The useful-versus-total problem, stated honestly

If the capture supplies no signal that separates useful bytes from redundant bytes,
then **effective bandwidth is not computable**. The engine emits
`total-traffic-not-useful-traffic` and the target is expressed as a *traffic* figure
with that label, or the verdict is `not-computable`. It is **never** silently renamed
"effective bandwidth".

---

## 4. The universal denominator-integrity rule

For **every** target:

> A proposed change is an improvement only if it moves the target metric **and**
> leaves the algorithmic work invariant. The engine therefore requires, for any
> before/after comparison:
>
> 1. a **same-work invariant** — a quantity that must be identical if the same
>    problem was computed (e.g. a shape-derived operation count, a verified output
>    check); and
> 2. an **enumerated co-variation list** — every factor that changed between the two
>    configurations.
>
> If the co-variation list has more than one entry, the comparison is descriptive:
> it does not isolate a cause.

---

## 5. Target record shape (machine-emittable)

```json
{
  "target_id": "compute-continuity",
  "regime": "compute-bound|memory-bound|undetermined",
  "regime_basis": "established|caller-asserted|conditional",
  "objective": "maximize|minimize",
  "primary_metric_id": "...",
  "scope": "mainloop-steady",
  "denominator_scope": "mainloop-steady",
  "distribution_required": true,
  "mandatory_labels": ["..."],
  "anti_patterns": ["shrink_denominator_by_deleting_required_work", "..."],
  "same_work_invariants": ["..."],
  "status": "emitted|conditional|refused",
  "reason_id": null,
  "wiki_ref": "..."
}
```

`regime_basis = caller-asserted` is permitted and must be printed in the output as an
assumption, alongside the experiment that would establish it.
