# TIME_ATTRIBUTION_MODEL — the missing time model (analyzer v0.1)

**Status**: contract only. Vendor-neutral. Device-specific values live in the rule pack.

This document defines **what time means** in this analyzer, which denominators are
permitted per scope, what may and may not be turned into wall time, and the exact
conditions under which a stall may be called *hideable* rather than *on the critical
path*.

Everything here is enforceable: each rule maps to a precondition the engine checks
and a named refusal it emits when the precondition fails.

---

## 1. Four different quantities that are routinely confused

| Quantity | What it measures | Native unit | What it is **not** |
|---|---|---|---|
| **Elapsed time** | Wall-clock duration of a window, from a timestamped source. | time | Not an indication that anything was busy. |
| **Pipe busy** | Cycles in which a named hardware block reported itself busy. | cycles, in **that block's** clock domain | Not device utilization. Not elapsed time. Not the same domain as another block. |
| **Issue occupancy** | Cycles in which work was *sent* to a pipe, or the minimum back-to-back issue interval for that pipe. | cycles, in the **issue** domain | Not completion. Not latency. Not "the pipe was doing useful work for that long". |
| **Instruction latency** | Time from issue until a dependent consumer may use the result. | cycles | Not the repeat rate / issue occupancy. Generally **larger**. |

**Engine rule**: these four are distinct quantity kinds. The rule pack assigns a
`quantity_kind` to every signal; the engine refuses any formula that mixes two kinds
unless the metric definition declares the mix and states the assumption.

> **Issue occupancy ≠ pipe busy ≠ elapsed time.** A metric built on "cycles of work
> sent" is an *issue-side* measure. Calling it "pipe utilization" adds a denominator,
> an instance-reduction convention and a window that the issue-side signal does not
> carry. Each of those must be supplied explicitly or the metric is refused.

---

## 2. Permitted denominator scopes

A denominator is legal only when its **scope**, **clock domain**, **run**, **pass**
and **instance aggregation** all match the numerator's, or the metric declares and
justifies the mismatch.

| Scope id | Denominator | Legal numerators | Required evidence | Typical refusal |
|---|---|---|---|---|
| `kernel-window` | Total cycles (or elapsed time) of the whole dispatch/kernel window. | Whole-kernel totals from the same run and pass. | A window of kind `kernel-window` with `start`/`end` observed, or a same-pass total-cycle signal in the same block. | `whole_kernel_denominator_for_mainloop_question` when the question asked about the steady loop. |
| `mainloop-steady` | Cycles (or time) of the steady-state loop only, excluding prologue/epilogue/ramp/drain. | Per-iteration or steady-loop-scoped numerators. | A window of kind `mainloop-steady` with `derivation ∈ {tool-reported, derived-from-trace, caller-annotated}` **and** `contains_non_loop_work = false` **and** `boundary_evidence` present. | `mainloop_window_unestablished` → verdict `not-computable`. |
| `per-iteration` | `mainloop_window_length / iteration_count`. | Per-iteration numerators. | All of `mainloop-steady` **plus** `iteration_count.status = observed`. | `iteration_count_absent`. |
| `per-wave` | The lifetime of a single traced wave, in the trace's own clock domain. | Per-wave trace fields only. | An `instruction-trace` source with `aggregation_scope = per-wave`. | `per_wave_denominator_for_device_claim` — a per-wave denominator can never fund a device-level statement. |
| `per-block-busy` | A busy-cycle counter **of the same block**, same group, same pass. | Counters from that same block. | `same_pass(numerator, denominator) = true` **and** identical block **and** identical `aggregation_applied`. | `missing_denominator` — and the refusal must **name** the specific missing signal and block. |

### 2.1 Denominators that are always illegal

1. A denominator from a **different run** (guardrail `cross_run_division`).
2. A denominator from a **different group in the same run**, presented as same-pass
   (guardrail `cross_group_ratio_as_same_pass`). It may be computed and reported
   **only** with an explicit `cross-pass` label.
3. A denominator from a **different block** than the numerator, unless the metric
   definition declares the cross-block mapping and the capture supplies compatible
   `aggregation_applied` and `instance_count` for both.
4. A **saturated** accumulator (`saturation_status ∈ {saturated, suspected-saturated}`).
5. A **whole-kernel** denominator substituted for a **mainloop** question
   (guardrail `whole_kernel_denominator_for_mainloop_question`).
6. A denominator whose `unit_status` is `inferred` or `unknown`.

### 2.2 The counting-window dilution rule

When `time_base.window_is_larger_than_dispatch` is `true` or `unknown`, the counting
window includes activity outside the dispatch. Every fraction derived from such
counters is therefore a **diluted lower bound** of the kernel-internal ratio.

**Engine behaviour**: the metric is emitted with
`bound_direction: "lower-bound"` and the phrase *"lower bound"* is mandatory in the
rendered text. Emitting it as "the kernel spends X %" is a contract violation.

---

## 3. What may and may not be converted to wall time

### 3.1 May be converted

| From | To | Required |
|---|---|---|
| Timestamps in a `host-wall` or `fixed-frequency` domain | time | Nothing beyond the timestamps themselves and a stated domain. |
| Cycles in domain *D* | time | A **validated frequency source for domain D, valid over the same window** — `frequency_status ∈ {measured-in-window, reported-constant}` **and** `frequency_window_ref` covering the conversion window **and** `clock_regime_id` equal for source and window. |
| Cycles in domain *D₁* compared against time in domain *D₂* | comparison | An explicit `correlated_domains` entry linking *D₁* and *D₂* with `evidence = paired-samples-in-capture`, plus equal `clock_regime_id`. |

### 3.2 May **not** be converted — ever, in v0.1

| Attempted conversion | Why it is refused | Refusal id |
|---|---|---|
| Cycles → time with `frequency_status ∈ {assumed, unknown}` | No validated frequency source. | `cycles_to_time_without_validated_clock` |
| Cycles → time where the frequency was measured in a **different window or clock regime** | The regime moved; the number would be a fabrication of the analyzer. | `cycles_to_time_clock_regime_mismatch` |
| **Stall cycles in block B** → "time lost" / "time saved" | A local stall is not a wall-time loss. It may be fully hidden. See §4. | `stall_cycles_to_wall_time` |
| A counter from run A → time using a frequency from run B | Cross-run arithmetic. | `cross_run_division` |
| A per-wave trace duration → a device-level time share | Coverage is a subset; waves overlap. | `per_wave_denominator_for_device_claim` |
| Sum of per-wave latency ÷ elapsed time → "utilization" | Latency is inclusive of stall; waves overlap; coverage is partial. All three defeat it independently. | `latency_sum_as_utilization` |

> **A cycle count becomes time only through a clock the counter does not carry.**
> The clock must be supplied, validated, and scoped to the same window and regime.
> Otherwise the engine emits `not-computable` with the named refusal — never a
> best-effort number.

---

## 4. Hideable versus critical path

This is the single most abused distinction in kernel analysis, so the analyzer
treats it as a **claim with preconditions**, not an interpretation.

### 4.1 Definitions

- A stall is **on the critical path** over window *W* if removing it would reduce the
  elapsed time of *W*.
- A stall is **hideable** over window *W* if, for the duration of the stall, the same
  execution resource was making progress on **independent** work, so that removing
  the stall would not reduce elapsed time.

### 4.2 Evidence required to call a stall hideable

**All four**, or the verdict is `unknown`:

1. **Concurrency evidence**: direct observation, in the *same* run and window, of
   independent work executing during the stall. Acceptable forms:
   - a trace showing ≥ 2 concurrently active waves/slots whose activity overlaps the
     stall interval, **within the trace's stated coverage**; or
   - a same-pass residency/level signal, non-saturated and correctly paired, showing
     ≥ 2 resident units during the window.
2. **Independence evidence**: the concurrent work does not depend on the stalled
   operation's result. In v0.1 this must be **explicitly asserted by the caller or
   the rule pack**; the engine does not infer independence from a timeline.
3. **Saturation check**: if the stall precedes an instruction on a pipe that issues at
   a fixed cadence, the measured **pipe gap before that execution** must be > 0.
   A stall with a zero preceding pipe gap is **back-pressure from a saturated pipe**,
   not recoverable idle.
4. **Same-window, same-run scoping**: all of the above come from the same
   `run_id` and overlap the stall's window in the stall's own clock domain.

### 4.3 Evidence required to call a stall critical-path

**Both**:

1. A controlled variation in which the stall is the **only** factor changed, with
   every co-varying factor enumerated and held fixed or bounded; **and**
2. an accounting statement: measured Δ elapsed time versus the Δ predicted by the
   mechanism, with the residual reported with sign and magnitude.

Without both, the strongest permitted output is a labelled causal hypothesis plus the
experiment that would test it.

### 4.4 The plain statement

> **Hideability requires evidence of concurrent independent work. It is never an
> assumption, never a default, and never inferred from "occupancy was probably high".**
> With no such evidence the verdict is `unknown` — not "probably hidden" and not
> "therefore critical".

### 4.5 Why `stall = 0` is also not an answer

A zero stall field means *no stall of the kind that field counts was recorded at the
point it observes*. It does not mean "no bottleneck": the pipe may be fully busy,
the stall may be recorded elsewhere, or the field may not be armed. `stall = 0`
therefore enters the same zero-interpretation machinery as any other zero
(positive control required).

---

## 5. Trace-field arithmetic that the model permits

For instruction-trace sources, and **only** within the trace's stated coverage:

| Derived quantity | Formula | Preconditions |
|---|---|---|
| Per-execution base duration | `(latency − stall) / execution_count` | `latency` field role is `latency-inclusive-of-stall`; `execution_count` role is `execution-count`; all three from the same trace, same address, same run. |
| Wave-local elapsed | `end_timestamp − start_timestamp` | Same wave, same trace clock domain. |
| Pipe gap before an execution | `issue_time(n) − (issue_time(n−1) + base_duration(n−1))` | Consecutive executions on the same pipe, same wave, same trace. |

Forbidden without further evidence:

- summing latency across waves for any utilization figure (§3.2);
- treating a trace-derived instruction count as interchangeable with a
  counter-derived instruction count (the two instruments may legitimately disagree —
  the rule pack records where);
- extending any per-wave or per-slot figure to the device.

---

## 6. Cross-source time comparison

| Pair | Permitted | Condition |
|---|---|---|
| counter ↔ counter, same run, same group | quantitative | `same_pass = true`. |
| counter ↔ counter, same run, different group | quantitative **with `cross-pass` label** | Label mandatory in output. |
| counter ↔ counter, different run | **qualitative only** | Direction and structural agreement may be stated; arithmetic is refused. |
| counter ↔ trace, different run | **qualitative only** | Same. No shared clock; binary identity not proven. |
| anything ↔ power-telemetry | quantitative only inside a telemetry window that demonstrably overlaps the analysis window in a correlated domain | Otherwise the telemetry statement is scoped to its own window and says nothing about the other. |

---

## 7. Refusal catalogue produced by this model

Every id below is machine-emittable and appears in the engine's `refusals[]`.

| Refusal id | Trigger |
|---|---|
| `cycles_to_time_without_validated_clock` | Cycles→time with `frequency_status ∈ {assumed, unknown}` or no `frequency_window_ref` covering the window. |
| `cycles_to_time_clock_regime_mismatch` | `clock_regime_id` of the frequency source ≠ that of the conversion window, or either is `null`. |
| `stall_cycles_to_wall_time` | Any attempt to express a stall counter as time lost/saved. |
| `missing_denominator` | No legal denominator for the requested scope. Message must name the missing signal and block. |
| `whole_kernel_denominator_for_mainloop_question` | Question scope is `mainloop-steady`/`per-iteration` but only a `kernel-window` denominator exists. |
| `mainloop_window_unestablished` | No `mainloop-steady` window meeting §2 conditions. |
| `iteration_count_absent` | Per-iteration scope requested with `iteration_count` absent. |
| `cross_run_division` | Numerator and denominator differ in `run_id`. |
| `cross_group_ratio_as_same_pass` | A cross-group ratio emitted without the `cross-pass` label. |
| `per_wave_denominator_for_device_claim` | Per-wave/per-slot denominator used for a device-scoped claim. |
| `latency_sum_as_utilization` | Summed inclusive-latency used as a utilization numerator. |
| `saturated_denominator` | Denominator observation is saturated or suspected-saturated. |
| `hideability_unsupported` | Hideable/critical-path verdict requested without §4 evidence. |
