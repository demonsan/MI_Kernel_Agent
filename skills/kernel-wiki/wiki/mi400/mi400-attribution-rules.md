---
{
  "id": "mi400-attribution-rules",
  "title": "Strict Attribution Rules for PMC-Derived Performance Claims",
  "type": "technique",
  "arch": "mi400",
  "classification": "private",
  "confidence": "cross-checked",
  "tags": [
    "attribution",
    "claim-strength",
    "methodology",
    "pmc",
    "bottleneck",
    "stall",
    "static-bound",
    "frequency-limiter",
    "insufficient-evidence",
    "reporting-discipline",
    "positive-control",
    "cross-run"
  ],
  "ip_blocks": [
    "SQ",
    "SQG",
    "SPI",
    "TCP",
    "LDS",
    "GL1C",
    "GL2C",
    "EA"
  ],
  "sources": [
    "mi400-sources-registry",
    "spg-mi400",
    "perfmon-mi400"
  ],
  "related": [
    "mi400-event-xdlmacc",
    "mi400-event-wmma-cycles",
    "mi400-event-lds-bank-conflict",
    "mi400-event-gl1c-multicast-unicast",
    "mi400-event-accum-prev-level",
    "mi400-trace-att-sqtt",
    "matrix-efficiency-metrics",
    "mi400-technique-pmc-strategy",
    "mi400-pattern-spg-stalls",
    "mi400-occupancy-resources",
    "mi400-dependency-counters",
    "mi400-pmc-records",
    "mi400-corrections-ledger"
  ]
}
---

# Strict Attribution Rules for PMC-Derived Performance Claims

This page defines **five** permitted output categories for a performance claim
and the exact preconditions each one requires. It exists because the recurring
failure mode in this pack has not been arithmetic — every reproduction has been
bit-exact — but **category error**: reporting a static ceiling as a measurement,
a local stall as a wall-time loss, an active limiter as an exclusive one, or a
correlation as a bottleneck.

**Every claim must be assigned to exactly one of the five categories below.**
If a claim fits none of them, the correct output is category 5.

## 0. The strength taxonomy this page uses

Inherited unchanged from `CLAIM_STRENGTH_AUDIT.md` §0.1.

| Level | Meaning |
|---|---|
| **DIRECTLY-OBSERVABLE** | The raw counter value itself, no formula. "Counter X read value Y in pass Z." |
| **DERIVED-WITH-STATED-ASSUMPTIONS** | Computed from raw values with an explicit formula; every assumption listed. |
| **SPECIFICATION-CONFIRMED** | The value matches a stated spec or vendor claim; the spec is cited. |
| **CONSISTENT-WITH-MODEL** | The observed value does not contradict a hypothesis, but alternative explanations exist. |
| **CAUSAL-HYPOTHESIS** | Asserts X caused Y; requires controlled isolation. |
| **UNSUPPORTED** | Not backed by evidence in the capture or in the static sources. |

### 0.1 Standing constraints that apply to all five rules

1. **Arithmetic reproduction establishes arithmetic correctness only.** It does
   not establish semantic correctness of a counter, validity of an assumed unit,
   validity of an assumed aggregation scope, or any causal relation. **No claim
   is graded upward on the strength of a reproduction.**
2. **A KB catalog ID is not a hardware event name.** All 74 records in
   `data/pmc.json` remain `binding_status: unbound`. Never report a catalog ID
   as if it were a programmable selector.
3. **Cross-pass is not same-pass.** In a multi-pass replay capture, two counters
   from different groups were never observed simultaneously. Any ratio between
   them must be labelled cross-pass.
4. **Unverified selector programming caps every claim.** If the profiler's
   configuration is not in the artifact set, *no* claim may assert that a
   counter was programmed to the selector its name implies.
5. **The strictest marking wins.** A value derived from an `AMDONLY` event is
   PRIVATE even if the other input was `PUBLIC`. A value derived from a
   `Validated = No` event inherits that weakness.
6. **Never claim `measured` confidence** on a wiki page unless the page carries
   explicit benchmark fields (`env`, `dtype`, `shape`, `metric`, `value`,
   `source`).

---

## 1. RULE 1 — Static Resource Bounds

> A **deterministic ceiling** computed from hardware parameters and kernel
> configuration. **It is not a measurement.**

| Aspect | Specification |
|---|---|
| **Input signals** | Hardware capacity constants from a cited source (LDS bytes per WGP, VGPRs per SIMD, wave slots per SIMD, workgroups per WGP, barrier pool size). Kernel configuration fields from the dispatch record (`LDS_Block_Size`, `VGPR_Count`, `Workgroup_Size`, `Grid_Size`). **No counter value participates.** |
| **Preconditions** | (a) Every hardware constant is cited to a specific source and page/line. (b) Every kernel field is read from a dispatch-level artifact, not inferred from prose. (c) The allocation granularity is stated and its source-version conflicts are disclosed. (d) The computation uses `floor`, and the floor's direction is stated. |
| **Deterministic computation** | `ceiling = floor(capacity / per_unit_requirement)`, then the binding resource is `argmin` over all resources. Both the winning resource *and* the runners-up are reported. |
| **Reportable conclusion** | *"Given hardware capacity C and kernel requirement R, at most N units can be resident. This is a **static ceiling derived from configuration**, not an observation."* Strength: **DERIVED-WITH-STATED-ASSUMPTIONS**. |
| **NON-reportable conclusion** | ✗ *"Measured occupancy is N."* ✗ *"Occupancy is N."* ✗ *"The kernel achieves N."* ✗ *"Occupancy limits this kernel."* ✗ Any claim that the ceiling was **reached**. A ceiling is an upper bound; actual residency may be lower for reasons the bound does not model (launch ramp, tail, drain, scheduler policy, co-resident work). |
| **Insufficient-evidence output** | If any hardware constant lacks a citation, or the granularity is version-conflicted in a way that changes the result: *"The static bound cannot be computed unambiguously. Under granularity A the ceiling is N₁; under granularity B it is N₂. The sources conflict; see the corrections ledger."* |

### 1.1 The mandatory sentence

Every static-bound statement must carry, in the same paragraph:

> **This is a static resource bound, not a measured occupancy.**

### 1.2 Why this rule exists

A static bound and a measured occupancy answer different questions and fail
differently. The bound tells you what the configuration *permits*; only a
measurement tells you what happened. The measurement route is often closed
entirely — e.g. when `SQ_PERF_SEL_LEVEL_WAVES` reads 0 in every dispatch, wave
occupancy is **unmeasurable** (see `mi400-event-accum-prev-level`). When that
happens the static bound is the *only* occupancy-adjacent statement available,
and precisely for that reason it must never be dressed up as the measurement
that is missing.

---

## 2. RULE 2 — Recorded Local Stalls

> **A counter value in its native unit**, scoped to the block that counted it.
> **It is not wall-time loss and not a percentage of any other metric.**

| Aspect | Specification |
|---|---|
| **Input signals** | One stall counter, its verbatim definition, its declared unit, its block, its group/pass, its per-dispatch values and their dispersion. |
| **Preconditions** | (a) The unit is taken from the definition text, never assumed. (b) The block is named. (c) The pass/group is named. (d) Per-dispatch values and a dispersion figure (CV or min/max) are given, not just a median. (e) If a rate is wanted, a **same-block, same-pass** cycle-domain denominator exists. |
| **Deterministic computation** | Report the raw value. A rate is permitted **only** as `stall_cycles / same_block_same_pass_total_or_busy_cycles`. Nothing else. |
| **Reportable conclusion** | *"Counter `E` in block `B`, pass `g`, recorded V <unit> per dispatch (values v₁…v₄, CV c %). Its definition states: '<verbatim>'."* Strength: **DIRECTLY-OBSERVABLE**. |
| **NON-reportable conclusion** | ✗ Dividing a cycle counter by an instruction count and calling it a percentage. ✗ Converting stall cycles into microseconds or into "time lost". ✗ *"X % of LDS instructions conflicted."* ✗ *"Removing this stall would save T."* ✗ Comparing a stall counter in block B against a total in block B′. ✗ Ranking two stalls from different blocks against each other as if commensurable. |
| **Insufficient-evidence output** | *"`E` recorded V <unit>. No same-block, same-pass cycle denominator was collected, so **this capture supplies no validated denominator or collection semantics for a stall-time fraction**. The absolute value is reported as-is."* **Say what is missing (a validated denominator and collection semantics), not that the arithmetic is impossible.** |

### 2.1 The unit-mismatch trap, spelled out

```
WRONG: TX_PERF_SEL_VMW_LDS_BANK_CONFLICT / <LDS instruction count>
```

The numerator is **cycles** (TCP block); the denominator is **instructions**
(SQ block). The quotient's unit is **cycles-per-instruction**, which is
**dimensionally legal** and is a meaningful cost figure when properly scoped.
The error is what the number is then *called*: it is not dimensionless, is not
bounded by 1, and therefore **cannot be a conflict-instruction percentage**.
Separately, such a quotient is unvalidated whenever it crosses two blocks with
different instance counts and different aggregation and — in a multi-pass
capture — is cross-pass as well.

**This is not a blanket ban on division.** A properly scoped cost-per-instruction
metric is legitimate; what is typically missing is the aggregation and
cross-replay correspondence that would validate one. See
`mi400-event-lds-bank-conflict` §4.1.

### 2.2 Why a local stall is not a wall-time loss

Stall cycles recorded in one block may be **fully hidden** by other resident
waves, by independent work in the same wave, or by a longer concurrent stall
elsewhere. Converting them to time requires an end-to-end accounting model —
which is Rule 4, not Rule 2.

### 2.3 A matching group label is not a matching run

Two configurations whose counters were collected under the **same `gNN` group
label** were still executed as **separate runs, processes and time windows**. A
label match is a collection-group label, not simultaneous collection and not
freedom from run-to-run effects. Such readings may be compared **descriptively**
with their scopes stated; they are not a simultaneously paired ratio and do not
by themselves isolate a cause.

---

## 3. RULE 3 — Frequency Limit Sources

> **Which limiter is active in a sample.** It is **not** proof that other
> limiters are not bottlenecks, and it says nothing outside its own window.

| Aspect | Specification |
|---|---|
| **Input signals** | The full set of exported per-sample limiter columns, the result/GLOBAL column, sample timestamps, and the sample count. |
| **Preconditions** | (a) **Every** exported limiter field is enumerated by name — a partial list invalidates an argmin. (b) The result column is excluded from the competition. (c) The window is stated with start and end timestamps. (d) **Sole minimum and tied minimum are counted separately.** (e) The clock regime of the window is stated. |
| **Deterministic computation** | Per sample, take the `min` over the limiter fields and record which attain it. Classify each sample as `sole` (strictly below all others), `tied` (at the minimum with ≥1 other field equal), or `not-minimum`. Report all three counts. |
| **Reportable conclusion** | *"In window W (t₀–t₁), among the K exported limiter fields (listed), field `F` was at the minimum in n/N samples — **sole** in s/N and **tied** in t/N (tied with: …). The result column equalled `F` in e/N samples."* Strength: **DIRECTLY-OBSERVABLE**, window- and field-scoped. |
| **NON-reportable conclusion** | ✗ *"`F` is the sole binding limiter"* without the field-set qualifier. ✗ Extending the finding to a window with no data. ✗ *"Therefore power is the bottleneck."* ✗ *"Therefore the kernel is not memory-bound."* ✗ Treating "at the minimum" and "strictly sole minimum" as the same statistic. |
| **Insufficient-evidence output** | *"Limiter telemetry exists only for window W. The window of interest W′ has no limiter data (different clock regime, no overlap), so **which limiter binds during W′ is unknown**."* |

### 3.1 Three qualifiers that are never optional

1. **"Sole among the exported fields."** If the arbitration considers internal
   limiters not surfaced by the telemetry tool, they are invisible. The claim is
   about the export, not about the hardware.
2. **"In this window."** A limiter census in a steady-state run at one clock
   says nothing about a profiling replay at another.
3. **"Active ≠ exclusive."** Being the minimum means it is the currently binding
   constraint on *frequency*. It does not rank causes of *kernel time*, and it
   does not exclude any other bottleneck.

### 3.2 The sole-vs-tied distinction

Reporting a limiter as "sole in 100 % of samples" when a strict-inequality test
finds ties in a subset is a **material misstatement of the statistic**, even
when the headline conclusion survives. Report both counts. Tied rows commonly
cluster at a run's start and end — i.e. at ramp and drain — which is itself
informative and is erased by a flat "100 % sole" summary.

---

## 4. RULE 4 — End-to-End Dominant Bottleneck

> The strongest claim available, and the one almost never earned. It requires
> **isolation**, **accounting**, and **ruled-out alternatives** — all three.

| Aspect | Specification |
|---|---|
| **Input signals** | A controlled experiment set in which the candidate factor is varied **one at a time**, plus an end-to-end time or throughput metric, plus counters covering every plausible alternative. |
| **Preconditions — ALL THREE REQUIRED** | **(a) Isolation.** One factor varies; everything else is held fixed — same kernel binary family, same grid, same tile, same register and LDS allocation, same clock policy. **(b) Accounting.** The observed end-to-end delta is quantitatively explained by the proposed mechanism, with the arithmetic shown, and the residual is stated. **(c) Ruled-out alternatives.** Every co-varying factor is enumerated and each is either held fixed or shown insufficient to explain the delta. |
| **Deterministic computation** | Δt measured end-to-end; predicted Δt from the mechanism; residual = measured − predicted, reported with sign and magnitude. |
| **Reportable conclusion** | *"With factor X isolated (all of Y₁…Yₙ held fixed) end-to-end time changed by Δt. The mechanism predicts Δt′, leaving residual r. Alternatives A₁…Aₖ were each held fixed or bounded below r. X is therefore the dominant contributor over the tested range."* Strength: **DERIVED-WITH-STATED-ASSUMPTIONS**; without full isolation it collapses to **CAUSAL-HYPOTHESIS**. |
| **NON-reportable conclusion** | ✗ *"The kernel is memory-bandwidth-bound"* from a hit-rate and a bandwidth counter. ✗ *"The gain came from removing bank conflicts"* when six other things changed. ✗ *"The entire gain is efficiency"* used to imply mechanism exclusivity. ✗ Any bottleneck named from a single capture with no controlled variation. ✗ Any decision tree whose leaf asserts a bottleneck unconditionally. |
| **Insufficient-evidence output** | *"Factors F₁…Fₙ changed together between the two configurations; none is isolated. The observed delta is consistent with several of them. **No dominant bottleneck can be identified from this capture.** Experiment E would isolate F₁."* |

### 4.1 The accounting-vs-mechanism distinction

An accounting statement and a mechanism statement are different claims with
different evidence bars.

- **Accounting** (allowed, and often strong): *"the clock moved **down** while
  iteration time improved, so per-cycle efficiency must have risen by the
  product of the two factors; the clock is a headwind, not a contributor."*
  This is arithmetic on measured quantities, with both factors shown.
- **Mechanism** (a CAUSAL-HYPOTHESIS): *"the gain came from eliminating LDS bank
  conflicts."* This names a cause.

The word **"entire"** is the classic bridge between them. In the narrow
accounting sense it can be defensible; readers hear **exclusivity of
mechanism** — "other factors have been ruled out". Prefer explicit accounting
language and never let a quantitative accounting statement carry a mechanism
connotation.

### 4.2 The co-variation checklist

Before any Rule 4 claim, enumerate what else moved. For a two-configuration
comparison, at minimum: kernel symbol, grid size, workgroup count, VGPR count,
LDS block size, tile shape, pipeline depth/slots, clock, and every counter that
changed by more than its own dispersion. If the list has more than one entry,
the honest output is category 5.

---

## 5. RULE 5 — Insufficient-Evidence Output

> Not a failure mode. **A required deliverable.** A well-formed
> insufficient-evidence statement is more useful than a hedged assertion,
> because it is actionable.

### 5.1 Required structure

A conforming insufficient-evidence output has **five** parts:

1. **The question**, restated precisely.
2. **What IS observable**, with values, units and provenance.
3. **What is NOT observable, and why** — distinguishing:
   - *not collected* (the event exists and was simply not selected),
   - *not present in the capture* (the artifact is absent),
   - *not computable* (the denominator or the same-pass window is missing),
   - *not measurable in principle from this instrument*.
4. **What would close the gap** — a concrete artifact, event set, or experiment.
5. **The explicit refusal**: *"No conclusion about Q is drawn."*

### 5.2 Worked template

> **Question**: Is this kernel occupancy-limited?
> **Observable**: `SQ_PERF_SEL_LEVEL_WAVES` = 0 on every dispatch of the group
> that carries it. `SQ_PERF_SEL_ACCUM_PREV` in the same group is saturated at
> (2³²−1) × instance_count on every dispatch.
> **Not observable**: average wave life is **not computable** — the accumulator
> is saturated and slot adjacency is unverifiable without the profiler config.
> A zero level reading has at least five distinct explanations
> (`mi400-event-accum-prev-level` §6) and this capture cannot distinguish them.
> **Would close it**: a shorter dispatch keeping `ACCUM_PREV` below the ceiling;
> the profiler `config.yaml` to verify slot adjacency; per-instance counter
> output.
> **Refusal**: **Wave occupancy is unmeasurable from this capture. No occupancy
> conclusion is drawn in either direction.**

### 5.3 Wording that is banned in an insufficient-evidence output

| Banned | Why |
|---|---|
| "appears to be" / "seems to" | Hedged assertion, not a refusal |
| "likely" / "probably" without a stated prior and a stated alternative | Smuggles a conclusion |
| "no observable exists" | Almost always over-broad — see §5.4 |
| "we can conclude that … although" | Concessive framing that keeps the conclusion |
| Silence | Omitting the question lets a reader assume it was answered |

### 5.4 The "no observable exists" trap

A negative about a **search** is not a negative about **capability**. Distinguish
rigorously:

| Statement | Scope |
|---|---|
| "No event name among the N collected in this capture matches pattern P" | About **this capture**. Verifiable, narrow, usually true. |
| "No event matching P exists in the M-row event catalog" | About **the catalog**. Requires the sweep to have actually run every advertised pattern over every row and column. |
| "The hardware has no observability for phenomenon Q" | About **the hardware**. Essentially never supportable from a catalog search. |

This pack has already been burned once by conflating the first with the second:
a sweep advertising six patterns executed only two, and the resulting narrow
negative was restated as a catalog-wide absence. It was **refuted** on re-run.
The practical difference matters: a phenomenon that is *not collected* moves
from "permanently missing evidence" to **"recoverable in the next capture"**.

---

## 6. Standing rules that cut across Rules 1–5

These four rules apply to any claim, whatever category it falls into.

### 6.1 POSITIVE CONTROL RULE

> **A counter reading 0 is a valid negative result ONLY IF another counter in
> the same block, same group, same pass reads non-zero — **corroborating** that
> the block is collecting. This is necessary evidence, not proof of the target
> selector, unit, instance binding or full target set. Current instrument state,
> actual configuration and target columns must also be checked. Without them,
> 0 can mean an untriggered event or an invalid collection.**

Practical consequence: when a group is designed to test for the *absence* of an
event, deliberately include at least one event in the same block that is
guaranteed to be non-zero. A zero without a positive control is an
insufficient-evidence output (Rule 5), not a negative finding.

### 6.2 HIGH TRAFFIC != BOTTLENECK

> **A data path can carry high traffic (amplification, bytes, bandwidth)
> without being the bottleneck. The compute path may issue data requests early
> enough (prefetch, TDM, async copy) that data arrives before the wave needs
> it. High memory traffic and compute-bound are not contradictory.**

Traffic counters measure *volume*, not *waiting*. Establishing that a path is
the bottleneck requires evidence that the consumer waited on it — a stall
attributable to that path, or a controlled experiment under Rule 4.

### 6.3 CROSS-RUN COMPARISON BOUNDARY

> **When comparing trace data with PMC data from different runs: qualitative
> consistency checks are valid (direction agrees, structural ratios match);
> quantitative arithmetic combining values from different runs is invalid (no
> shared clock, binary identity not proven).**

Permitted: "the trace and the counters agree that the matrix path dominates the
instruction mix." Not permitted: dividing a PMC total by a trace-derived
instruction count, or subtracting a trace-derived cycle figure from a PMC cycle
figure.

### 6.4 MISSING DENOMINATOR RULE

> **When a same-group cycle-domain denominator is absent, any percentage claim
> must be labelled insufficient-evidence. State the specific missing
> denominator event name and block.**

"No denominator was collected" is not enough. Name it: *"a percentage would
require `<EVENT_NAME>` in block `<BLOCK>` in the same group; it was not
collected."* That converts a dead end into a capture-design action item — see
`mi400-technique-pmc-strategy`.

---

## 7. Decision procedure

```
Is any counter value involved?
├─ No, only hardware constants + kernel config
│    └─→ RULE 1 (Static Resource Bound). Say "not a measurement."
└─ Yes
     ├─ Is the claim about a single counter in its own unit and block?
     │    └─→ RULE 2 (Recorded Local Stall). Report the native unit; any
     │         cross-unit quotient must be named for what it is and scoped.
     ├─ Is the claim about which limiter is active in sampled telemetry?
     │    └─→ RULE 3 (Frequency Limit Source). Enumerate fields; scope the window;
     │         report sole vs tied separately.
     ├─ Is the claim "X is the bottleneck" / "X caused the delta"?
     │    ├─ Isolation AND accounting AND ruled-out alternatives all present?
     │    │    └─→ RULE 4 (End-to-End Dominant Bottleneck).
     │    └─ Otherwise
     │         └─→ RULE 5, and optionally state the mechanism as a labelled
     │              CAUSAL-HYPOTHESIS with the experiment that would test it.
     └─ Is a required denominator / same-pass window / artifact missing?
          └─→ RULE 5 (Insufficient Evidence). Use the 5-part structure.
```

## 8. Pre-publication checklist

- [ ] Every claim assigned to exactly one of Rules 1–5.
- [ ] Every counter named by its **hardware event name**, with block and selector.
- [ ] Every unit taken from the verbatim definition, never assumed.
- [ ] Every ratio labelled **same-pass** or **cross-pass**.
- [ ] Every static bound carries "this is a static resource bound, not a measured occupancy."
- [ ] Every stall reported in its native unit; any cross-unit quotient named correctly (a cost, never a percentage) and its scope validated — not banned outright.
- [ ] No matching `gNN` group label presented as the same execution, process or window.
- [ ] Missing evidence stated as "no validated denominator / collection semantics in this capture", never as "the arithmetic is impossible".
- [ ] Every limiter claim enumerates the field set, scopes the window, and separates sole from tied.
- [ ] Every bottleneck claim shows isolation, accounting **and** ruled-out alternatives — or is demoted.
- [ ] Every co-varying factor enumerated in any two-configuration comparison.
- [ ] Every insufficient-evidence output has all five parts.
- [ ] No KB catalog ID presented as a hardware event name.
- [ ] `programming-verified` status stated wherever selector correctness is load-bearing.
- [ ] Strictest classification marking propagated to every derived value.
- [ ] No page claims `measured` confidence without explicit benchmark fields.
- [ ] Every zero-valued negative result carries a same-block, same-group positive control.
- [ ] No traffic/bandwidth volume presented as proof of a bottleneck.
- [ ] No arithmetic combines values from different runs; cross-run checks are qualitative only.
- [ ] Every blocked percentage names the specific missing denominator event and block.

## 9. Cross-references

- Event semantics these rules operate on: `mi400-event-xdlmacc`, `mi400-event-wmma-cycles`, `mi400-event-lds-bank-conflict`, `mi400-event-gl1c-multicast-unicast`, `mi400-event-accum-prev-level`
- Instruction-trace field semantics and its own scope limits: `mi400-trace-att-sqtt`
- Efficiency-metric denominators and anti-patterns: `matrix-efficiency-metrics`
- Pass design and counter budgets: `mi400-technique-pmc-strategy`
- Symptom → hypothesis → controlled experiment: `mi400-pattern-spg-stalls`
- Static residency capacities: `mi400-occupancy-resources`
- Wave-private dependency counters are **not** PMCs: `mi400-dependency-counters`
- Catalog-ID coverage records (all unbound): `mi400-pmc-records`
- Correction history: `mi400-corrections-ledger`
