---
{
  "id": "mi400-event-accum-prev-level",
  "title": "Events: SQ_PERF_SEL_ACCUM_PREV and SQ_PERF_SEL_LEVEL_WAVES (SQ events 1 / 6, gfx1250)",
  "type": "counter",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "pmc",
    "event",
    "counter-semantics",
    "sq",
    "accum-prev",
    "level-waves",
    "occupancy",
    "saturation",
    "counter-pairing",
    "slot-adjacency",
    "gfx1250"
  ],
  "ip_blocks": [
    "SQ",
    "SQG"
  ],
  "sources": [
    "mi400-sources-registry",
    "perfmon-mi400"
  ],
  "source_kind": "counter-definition-file",
  "source_locator": "mi_automation/meta/asic/MI450/pmc_config/counter_defs.yaml",
  "related": [
    "mi400-event-xdlmacc",
    "mi400-event-wmma-cycles",
    "mi400-attribution-rules",
    "mi400-occupancy-resources",
    "mi400-pattern-occupancy",
    "mi400-technique-pmc-strategy",
    "mi400-sq-sqg",
    "mi400-pmc-records",
    "mi400-corrections-ledger"
  ]
}
---

# Events: `SQ_PERF_SEL_ACCUM_PREV` and `SQ_PERF_SEL_LEVEL_WAVES`

These two events are documented together because **`LEVEL_WAVES` is not usable
without a validated integration route** (the source's adjacent `ACCUM_PREV` route, or a separately tested SDK `accumulate` route), and because the most common misreading in this pack's
history involved exactly this pair.

## 0. Catalog ID vs hardware event name

The catalog IDs `MI400_SQG_WAVE_OCCUPANCY` and `MI400_SPI_PER_PIPE_OCCUPANCY`
in `data/pmc.json` are **internal identifiers**, `binding_status: unbound`,
`event_name = null`. `SQ_PERF_SEL_ACCUM_PREV` and `SQ_PERF_SEL_LEVEL_WAVES` are
**hardware event names**. **This page creates no binding.** `data/pmc.json`
SHA-256 unchanged: `1EFD3E69FDD621BA43A08DBA84B1FDE179713EFA30F18BA248316773EE651601`.

## 1. Identity

| Field | `SQ_PERF_SEL_ACCUM_PREV` | `SQ_PERF_SEL_LEVEL_WAVES` |
|---|---|---|
| Physical block | `SQ` | `SQ` |
| Selector (event number) | **1** | **6** |
| Select register | `SQ_PERFCOUNTER0_SELECT` | `SQ_PERFCOUNTER0_SELECT` |
| Target architecture | `gfx1250` | `gfx1250` |
| Subsystem (workbook) | `SH` | `SH` |
| Tags | *(none)* | **`{level, global, C1}`** |

A same-named sibling exists in a different block: `SQG_PERF_SEL_ACCUM_PREV`
(`counter_defs.yaml` line 12670). **`SQ` and `SQG` are different blocks**; do not
substitute one for the other.

## 2. Verbatim source definitions

From `mi_automation/meta/asic/MI450/pmc_config/counter_defs.yaml` (now also at
`skills/mi450-pmc-collect/counters/config.yaml`, same SHA-256),
**lines 12979–12986** and **13020–13029**, quoted byte-for-byte:

```yaml
  - name: SQ_PERF_SEL_ACCUM_PREV
    properties: []
    description: For counter N, increment by the value of counter N-1.
    definitions:
    - architectures:
      - gfx1250
      block: SQ
      event: 1
```

```yaml
  - name: SQ_PERF_SEL_LEVEL_WAVES
    properties: []
    description: "Track the aggregated number of waves over certain period of time,\
      \ Set next\n                counter to ACCUM_PREV and divide by SQ_PERF_SEL_WAVES\
      \ for average wave life\n                cycle.  {level, global, C1}"
    definitions:
    - architectures:
      - gfx1250
      block: SQ
      event: 6
```

Un-escaped, the `LEVEL_WAVES` description reads:

> Track the aggregated number of waves over certain period of time, Set next
> counter to ACCUM_PREV and divide by SQ_PERF_SEL_WAVES for average wave life
> cycle.  {level, global, C1}

**Source file provenance**

| Field | Value |
|---|---|
| Path | `mi_automation/meta/asic/MI450/pmc_config/counter_defs.yaml` |
| SHA-256 | `8C40FC64ECB0B2A9709ADAAD696DFCF03E429776F069BAB352501AFDC2D18870` |
| Total lines | 45 543 |
| Lines quoted | 12979–12986 and 13020–13029 (surrounding context 12975–13035) |
| In-repo copy | `skills/mi450-pmc-collect/counters/config.yaml` — same SHA-256, byte-for-byte identical. The `mi_automation/…` path above records where this file was obtained at provenance time; the in-repo copy makes it clone-resolvable. |

### 2.1 Neighbouring events quoted for context

```yaml
  - name: SQ_PERF_SEL_CYCLES
    description: Total Clock cycles. {nondeterministic, global}          # event 2
  - name: SQ_PERF_SEL_BUSY_CYCLES
    description: Clock cycles while any SQs in SE reporting busy. {nondeterministic,
      global, C2}                                                        # event 3
  - name: SQ_PERF_SEL_WAVES
    description: Count number of waves sent to SQs. {emulated, global, C1}   # event 4
  - name: SQ_PERF_SEL_WAVES_32
    description: Count number of wave32s sent to SQs. {emulated, global, C1} # event 5
  - name: SQ_PERF_SEL_ITEMS
    description: Number of valid work items in SQs. {emulated, global, C1}   # event 7
```

`SQ_PERF_SEL_WAVES` (event 4) is the divisor named in the `LEVEL_WAVES`
description.

### 2.2 `ACCUM_PREV` is used by a whole family, not just `LEVEL_WAVES`

`counter_defs.yaml` lines 14741, 14751, 14765, 14776, 14796, 14807 and 14818
each contain the phrase *"Set next counter to ACCUM_PREV and divide by …"* for
in-flight EXP, SMEM, VMEM, IFETCH and return-instruction level counters. The
pairing rule below therefore generalises across the whole `{level}` family.

## 3. Classification labels — workbook Master List

| | `SQ_PERF_SEL_ACCUM_PREV` | `SQ_PERF_SEL_LEVEL_WAVES` |
|---|---|---|
| Row | **5902** of 7 302 | **5907** of 7 302 |
| `Subsystem` / `Block` | `SH` / `SQ` | `SH` / `SQ` |
| `Register` | `SQ_PERFCOUNTER0_SELECT` | `SQ_PERFCOUNTER0_SELECT` |
| `Num` | `1` | `6` |
| `Architected` | `0` | `0` |
| `Validated` | **`Yes`** | **`No`** |
| `Disclosure` | **`PUBLIC`** | **`AMDONLY`** |
| `Disclosure Change` | *(none)* | `PUBLIC` |
| `Public Perfmon Candidates` | `PUBLIC` | `PUBLIC` |
| `IP Arch Signoff & Date` | `Brian Emberling Dec2025` | `Brian Emberling Dec2025` |

**`SQ_PERF_SEL_LEVEL_WAVES` is `Validated = No` and `Disclosure = AMDONLY`.**
Any occupancy figure derived from it is PRIVATE and rests on an event the
vendor's own workbook does not mark validated.

## 4. Units

| Event | Unit | Basis |
|---|---|---|
| `SQ_PERF_SEL_ACCUM_PREV` | **the unit of counter N−1**, whatever that is | Definition: *"increment by the value of counter N-1"* — it has **no intrinsic unit of its own** |
| `SQ_PERF_SEL_LEVEL_WAVES` | **waves** (a level/instantaneous quantity) | Definition: *"Track the aggregated number of waves"*, tagged `{level}` |
| `LEVEL_WAVES` accumulated via `ACCUM_PREV` | **wave·cycles** | Summing a wave-level once per cycle |
| `(ACCUM_PREV of LEVEL_WAVES) / SQ_PERF_SEL_WAVES` | **cycles** — *average wave life cycle* | The formula the definition itself prescribes |

> **`ACCUM_PREV` inherits its unit from its neighbour. Reporting an `ACCUM_PREV`
> value without naming counter N−1 is meaningless.**

## 5. Increment semantics and the pairing rule

### 5.1 `ACCUM_PREV`

- Each collection tick it **adds the current value of the counter in the
  preceding slot** into itself. It is a running integral of its neighbour.
- It is **slot-relative**, not event-relative. "Counter N−1" means the physical
  select slot below it in the same select register block, **not** a named event.
  Reordering a group silently changes what `ACCUM_PREV` accumulates.
- It carries **no determinism tag**.

### 5.2 `LEVEL_WAVES`

- `{level}` — it reports an **instantaneous level**, not a monotonically
  increasing count. Read on its own at the end of a window it does **not**
  give a total.
- `{global}` — device/SE-wide rather than per-wave.
- `C1` — a constraint marker whose meaning is **not defined in any source
  available to this pack**. Recorded, not interpreted.

### 5.3 THE PAIRING RULE

> **`SQ_PERF_SEL_LEVEL_WAVES` requires the NEXT counter slot to be
> `SQ_PERF_SEL_ACCUM_PREV`.** This is stated by the definition itself: *"Set
> next counter to ACCUM_PREV and divide by SQ_PERF_SEL_WAVES for average wave
> life cycle."*

Correct group layout:

```
slot N     : SQ_PERF_SEL_LEVEL_WAVES     # the level
slot N + 1 : SQ_PERF_SEL_ACCUM_PREV      # integrates slot N
elsewhere  : SQ_PERF_SEL_WAVES           # the divisor
average wave life (cycles) = ACCUM_PREV(slot N+1) / SQ_PERF_SEL_WAVES
```

If the adjacency is broken, `ACCUM_PREV` integrates **something else** and the
quotient is not average wave life. **Adjacency cannot be verified from the CSV
output alone** — the CSV reports event names and values, not slot indices.
Whenever the rocprofv3 `config.yaml` is not archived alongside the capture,
**slot adjacency is unverified** for every group in it.

> **The pairing requirement is MANDATORY, not advisory.** A `{level}` counter at
> slot N without `SQ_PERF_SEL_ACCUM_PREV` at slot N+1 produces no usable
> integral at all. Archive the profiler configuration so the adjacency can be
> checked after the fact; without it, no average-wave-life quotient may be
> published.

## 6. `LEVEL_WAVES = 0` — the reading rule

> **`SQ_PERF_SEL_LEVEL_WAVES = 0` does NOT automatically mean average occupancy
> is 0.**

At least five distinct conditions produce a zero reading, and the capture cannot
distinguish among them:

| # | Condition | Why it yields 0 |
|---|---|---|
| 1 | **`ACCUM_PREV` saturated** | The paired accumulator hit its ceiling; the pair's output is unusable and the level read may be clamped or meaningless |
| 2 | **Wave count genuinely zero in the sampled window** | Nothing was resident when sampled |
| 3 | **Empty or misaligned window** | The level was sampled outside the period in which waves were resident |
| 4 | **Driver / rocprofiler read-path clamp** | The value was zeroed or clamped somewhere between hardware and CSV |
| 5 | **Broken pairing / wrong slot adjacency** | `LEVEL_WAVES` was not followed by `ACCUM_PREV`, so no integration occurred (§5.3) |

A sixth possibility — the counter not being armed at all — cannot be excluded
whenever VMP arming is unverified. Applying the positive-control rule
(`mi400-attribution-rules` §6.1) closes this one: if another counter in the same
block, same group, same pass reads non-zero, the block was armed.

**The only supportable conclusion from a zero reading is: wave occupancy is
UNMEASURABLE from this capture.** That is a statement about the measurement, not
about the hardware, and not about the kernel.

## 7. Saturation — detection, scope, and what it does not prove

### 7.1 Detecting saturation

`SQ_PERF_SEL_ACCUM_PREV` saturates at

```
(2^32 - 1) * instance_count
```

when every instance's 32-bit accumulator has reached its ceiling. A reading that
lands **exactly** on that product, bit-for-bit, across multiple dispatch rows is
a strong saturation signal. Rows landing just *below* the product in the same
capture strengthen the reading — they show the ceiling is a real ceiling and not
a constant emitted by the tooling.

Generic determination method:

1. Is there a `{level}` counter at slot **N** in this group?
2. Is `SQ_PERF_SEL_ACCUM_PREV` at slot **N+1** (the adjacency requirement, §5.3)?
3. Does the `ACCUM_PREV` value equal `(2^32 - 1) * instance_count` for the
   plausible instance count of that block?

If (1)–(3) all hold, the pair's output is saturated and must not be divided.

### 7.2 SCOPE RULE — saturation is slot-local

> **`ACCUM_PREV` saturation affects ONLY the level counter in the adjacent slot.
> Other level counters in different slots, and non-level counters in any slot,
> are unaffected.**

`ACCUM_PREV` is slot-relative (§5.1). A saturated accumulator says nothing about
any counter it does not integrate. Do **not** write "all level counters in this
capture are compromised", and do **not** count "affected groups" as if
saturation propagated. Evaluate each `(level slot N, ACCUM_PREV slot N+1)` pair
independently.

### 7.3 What a saturated value does NOT prove

| Component | Strength |
|---|---|
| The rows read exactly `(2^32 - 1) * instance_count` | **DIRECTLY-OBSERVABLE** |
| The assumed instance count | **CONSISTENT-WITH-MODEL** — needs independent corroboration (e.g. a CU count field, or a wave counter matching the grid's wave count); "SQ has exactly one instance per CU" remains an assumption |
| Observed 32-bit ceiling vs physical register width | **CONSISTENT-WITH-MODEL**, not a physical-width certificate. D93's image-checked MI400 perfmon spec Table 1 lists **64-bit normal perfmon** registers separately from 16/32-bit SPM. A repeated 32-bit-valued maximum can arise from a mode, read path, software clamp or aggregation; the observed value does not prove normal PMC hardware is 32 bits. |
| Clamp rather than wrap | **CONSISTENT-WITH-MODEL**, strongly favoured; several independent rows landing on exactly the maximum is strong against wrap-around, which would leave differing residues |

**Alternatives a saturated value alone cannot exclude**: twice the instance count
with half of them reading 0 (arithmetically identical); half the instance count
reporting twice into the sum; a much larger population of narrower counters
(arithmetically valid, physically absurd — excluded by plausibility, not by the
value). **The value selects a family of models, not a unique one.**

**Mechanism and locus are undetermined**: hardware clamp-on-increment, hardware
sticky saturation, and a clamp applied in the driver / profiler read path all
produce identical observations.

Do **not** write "this single number proves three things at once". That phrasing
was graded an over-reach and corrected — see `mi400-corrections-ledger`.

## 8. What these events CAN support

1. **`ACCUM_PREV` as a running integral of an explicitly named neighbour**, with
   the neighbour named and the slot adjacency verified.
2. **Average wave life in cycles**, via the definition's own formula, *provided*
   adjacency is verified, `ACCUM_PREV` is **not** saturated, and
   `SQ_PERF_SEL_WAVES` is collected.
3. **Detection of saturation** — a value equal to `(2^32 − 1) × N` is a strong
   saturation signal and should trigger a redesign of the window, not a
   division.
4. **A negative result about measurability**: "wave occupancy is unmeasurable
   from this capture" is a supportable, useful conclusion.

## 9. What these events CANNOT support

1. **`LEVEL_WAVES = 0` ⇏ occupancy is zero.** §6.
2. **`LEVEL_WAVES = 0` ⇏ the kernel is occupancy-limited**, and equally ⇏ that
   it is not. It supports **no** occupancy claim in either direction.
3. **A saturated `ACCUM_PREV` cannot be divided.** Any quotient with a saturated
   numerator is a lower bound at best, and in practice is meaningless.
4. **`ACCUM_PREV` alone reports nothing.** Without naming counter N−1 it has no
   unit and no referent.
5. **The instance count, the register width and the clamp mechanism are not
   proven** by the saturated value. §7.
6. **Occupancy claims from these events cannot substitute for the static
   resource bound.** A deterministic ceiling from hardware parameters plus
   kernel configuration is a *different kind of statement* and must be labelled
   as such — see `mi400-attribution-rules` §1.
7. **Saturation elsewhere in the capture is not evidence about this pair.**
   Saturation is slot-local; see §7.2.

## D165 / E13 measured update (2026-10-08)

The new [measured validation](mi450-pmc-measured-validation.md) records separate, admitted windows on d07-2/MI450B0/gfx1250/wave32/HIP7.16. RAW22 collected both LEVEL_WAVES and ACCUM_PREV as 0 while WAVES/WAVE_CYCLES were positive. The first APPEND attempt had 19 missing target columns, **NOT_ADMITTED, not numeric zero**: this SDK did not read APPEND. A NEW combined config directory (unchanged canonical base + one unique derived block), new diagnostic executor and a new GO produced the actual derived target in all19PMC samples. `reduce(accumulate(LEVEL_WAVES,HIGH_RES),sum)` equalled **same-window WAVE_CYCLES +1**, with WAVES=1, at H64/512/4096. This validates the single-wave integration diagnostic only, not general multiwave occupancy, all instance coordinates or direct proof of physical slot adjacency. Historical saturation/refusal observations above remain scoped to their original capture.

## 10. Runtime status

| Property | Value |
|---|---|
| `programming-verified` | Historical physical-slot flag remains **false**: archived configuration alone does not prove actual adjacent selectors. E13 now has SHA-bound configuration/GO/PREPOST and raw VMP receipts; RAW LEVEL/ACCUM still returned 0. DERIVED2's distinct SDK integration route was measured as described below, without claiming every physical slot or instance binding. |
| `observed-in-capture` | **true**, both events |
| `data/pmc.json` binding | **none created** |

### 10.1 Reading `ACCUM_PREV` values across groups

`ACCUM_PREV` takes **different values in different groups** — it accumulates
whatever sits in the preceding slot, and that differs per group. This is exactly
what §5.1 predicts.

> **A bare "`ACCUM_PREV` = X" statement is unreadable without its group and its
> neighbour.** Always report the group and the event occupying slot N.

A non-saturated `ACCUM_PREV` value is usable in principle, but only if the
preceding slot is known. When the profiler configuration is absent, it is not —
so no quotient may be computed from it.

## 11. Collection constraints and windowability

- **`{level}` counters are not windowable in the ordinary sense.** They report a
  level; the window integral is what `ACCUM_PREV` produces.
- **Slot adjacency is a hard requirement** and consumes **two** SQ select
  registers for one metric — a real cost against the SQ budget.
- **`ACCUM_PREV` must not be shared.** One `ACCUM_PREV` integrates exactly one
  neighbour. Two level counters need two `ACCUM_PREV` slots.
- **Shorten the window to avoid saturation.** A deliberately shorter dispatch
  keeping `ACCUM_PREV` below the ceiling would make the divisor recoverable and
  would expose the per-instance ceiling directly.
- **`SQ_PERF_SEL_WAVES` must be in the same pass** for the average-wave-life
  quotient to be same-pass.
- **Per-instance (non-aggregated) output**, if rocprofv3 can emit it, would make
  the instance count directly countable rather than inferred.

## 12. Cross-references

- Static occupancy ceilings from hardware parameters: `mi400-occupancy-resources`, `mi400-pattern-occupancy`
- The static-bound vs measurement distinction: `mi400-attribution-rules` §1
- PMC pass design and level-counter traps: `mi400-technique-pmc-strategy`
- SQ/SQG block distinction: `mi400-sq-sqg`
- Positive-control and missing-denominator rules: `mi400-attribution-rules` §6
- Correction history for the "proves three things" over-reach: `mi400-corrections-ledger`
- Catalog-ID coverage records (all unbound): `mi400-pmc-records`
