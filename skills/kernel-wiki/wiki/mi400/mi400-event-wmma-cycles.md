---
{
  "id": "mi400-event-wmma-cycles",
  "title": "Event: SQ_PERF_SEL_INST_CYCLES_VALU_WMMA (SQ event 359, gfx1250)",
  "type": "counter",
  "arch": "mi400",
  "classification": "private",
  "confidence": "measured",
  "tags": [
    "pmc",
    "event",
    "counter-semantics",
    "sq",
    "wmma",
    "cycles",
    "emulated",
    "repeat-rate",
    "trace-measured",
    "gfx1250"
  ],
  "ip_blocks": [
    "SQ"
  ],
  "sources": [
    "mi400-sources-registry",
    "spg-mi400"
  ],
  "source_kind": "counter-definition-file",
  "source_locator": "mi_automation/meta/asic/MI450/pmc_config/counter_defs.yaml",
  "performance_claims": [
    {
      "env": "AMD ATT / SQTT instruction trace 3.1.0, gfxip 12",
      "gpu": "gfx1250",
      "dtype": "bf16",
      "shape": "WMMA 16x16x32",
      "metric": "repeat rate (issue occupancy, back-to-back issue interval)",
      "value": "8 cycles",
      "source_id": "instruction-trace-measurement; full provenance in private task records"
    }
  ],
  "related": [
    "mi400-event-xdlmacc",
    "mi400-event-accum-prev-level",
    "mi400-attribution-rules",
    "mi400-trace-att-sqtt",
    "matrix-efficiency-metrics",
    "mi400-valu-coexec",
    "mi400-valu-performance-classes",
    "mi400-instruction-throughput",
    "mi400-wmma-hazards",
    "mi400-pattern-spg-stalls",
    "mi400-pmc-records",
    "mi400-corrections-ledger"
  ]
}
---

# Event: `SQ_PERF_SEL_INST_CYCLES_VALU_WMMA`

## 0. Catalog ID vs hardware event name

`SQ_PERF_SEL_INST_CYCLES_VALU_WMMA` is a **hardware event name** with a real
selector. KB catalog IDs such as `MI400_SQ_IPC` or `MI400_SQG_INSTR_MIX_VALU`
are **internal identifiers in `data/pmc.json`** and remain
`binding_status: unbound` with `event_name = null`. **This page creates no
binding.** `data/pmc.json` SHA-256 is unchanged:
`1EFD3E69FDD621BA43A08DBA84B1FDE179713EFA30F18BA248316773EE651601`.

## 1. Identity

| Field | Value |
|---|---|
| Hardware event name | `SQ_PERF_SEL_INST_CYCLES_VALU_WMMA` |
| Physical block | `SQ` |
| Selector (event number) | **359** |
| Select register | `SQ_PERFCOUNTER0_SELECT` |
| Target architecture | `gfx1250` |
| Subsystem (workbook) | `SH` |
| Determinism tag | **`{emulated}`** |

## 2. Verbatim source definition

From `mi_automation/meta/asic/MI450/pmc_config/counter_defs.yaml` (now also at
`skills/mi450-pmc-collect/counters/config.yaml`, same SHA-256),
**lines 14722–14729**, quoted byte-for-byte:

```yaml
  - name: SQ_PERF_SEL_INST_CYCLES_VALU_WMMA
    properties: []
    description: Number of cycles of work sent for wmma. {emulated}
    definitions:
    - architectures:
      - gfx1250
      block: SQ
      event: 359
```

**Source file provenance**

| Field | Value |
|---|---|
| Path | `mi_automation/meta/asic/MI450/pmc_config/counter_defs.yaml` |
| SHA-256 | `8C40FC64ECB0B2A9709ADAAD696DFCF03E429776F069BAB352501AFDC2D18870` |
| Size | 1 497 370 bytes |
| Total lines | 45 543 |
| Lines quoted | 14722–14729 |
| In-repo copy | `skills/mi450-pmc-collect/counters/config.yaml` — same SHA-256, byte-for-byte identical. The `mi_automation/…` path above records where this file was obtained at provenance time; the in-repo copy makes it clone-resolvable. |

### 2.1 Immediate neighbour — do not confuse

Lines 14716–14721 define a different cycle event whose description **explicitly
includes** WMMA cycles inside a wider bucket:

```yaml
    description: Number of cycles of work sent to DP pipe, include wmma cycles. {emulated}
    definitions:
    - architectures:
      - gfx1250
      block: SQ
      event: 358
```

Event 358 is a **superset bucket**; event 359 is the WMMA-specific one. Summing
them double-counts.

### 2.2 A derived metric in the same file references this event

`counter_defs.yaml` line 20409 contains a pre-declared derived expression:

```
expression: reduce(SQ_PERF_SEL_INST_CYCLES_VALU_WMMA,max)/reduce(SQ_PERF_SEL_BUSY_CYCLES,max)
```

Note the reducer is `max`, **not** `sum`, and the denominator is
`SQ_PERF_SEL_BUSY_CYCLES` (*"Clock cycles while any SQs in SE reporting busy.
{nondeterministic, global, C2}"*, event 3). This is recorded as a fact about the
definition file. It is **not** endorsed here as a correct utilization metric —
its `max` reduction over instances makes it a different quantity from an
instance-summed ratio.

## 3. Classification label — workbook Master List

From `tasks/pmc-binding-opus/classification/extract/sheet_master_list.json`,
**row 6097** of 7 302:

| Column | Value |
|---|---|
| `Subsystem` | `SH` |
| `Block` | `SQ` |
| `Register` | `SQ_PERFCOUNTER0_SELECT` |
| `Num` | `359` |
| `Event` | `SQ_PERF_SEL_INST_CYCLES_VALU_WMMA` |
| `Architected` | `0` |
| `Validated` | **`Yes`** |
| `Disclosure` | **`PUBLIC`** |
| `Public Perfmon Candidates` | `PUBLIC` |
| `IP Arch Signoff & Date` | `Brian Emberling Dec2025` |

**Contrast with `SQ_PERF_SEL_INSTS_VALU_XDLMACC`**, which is `Validated = No` /
`Disclosure = AMDONLY`. The two events most often paired into a
cycles-per-matrix-instruction ratio therefore carry **different validation and
different disclosure levels**. Any value derived from both inherits the
**stricter** marking (PRIVATE) and the **weaker** validation status (`No`).

## 4. Unit

| Aspect | Value | Basis |
|---|---|---|
| Unit | **cycles** | **Confirmed** by the source text: *"Number of **cycles** of work sent for wmma"* |
| Not | instructions | The instruction-count sibling is `SQ_PERF_SEL_INSTS_VALU_XDLMACC` (event 144) |
| Not | wall time | A cycle count becomes time only via a clock that this counter does not carry |
| Domain | SQ / SIMD issue-cycle domain | Follows from the block; not a device-level wall clock |

## 5. Increment semantics

- **Cycle-accumulating.** It accumulates cycles of WMMA work *sent*, not a count
  of instructions and not a count of completions.
- **"Work sent"**, not "work completed" and not "pipe busy". The definition's
  own phrasing is `cycles of work sent for wmma`. It is a measure of issue-side
  occupancy of the WMMA path.
- **`{emulated}` — this is the load-bearing caveat.** The tag is on the event
  itself. Contrast `SQ_PERF_SEL_INSTS_VALU_XDLMACC`, which is
  `{deterministic}`. Whatever the vendor means by `emulated`, the definition
  file distinguishes it from `deterministic`, so **this event must not be
  described as a deterministic hardware cycle count.** No source available to
  this pack defines the tag further; it is recorded, not interpreted.
- **Record the actual reducer and capture scope.** A CSV aggregate or a vendor `reduce(...,max)`/`sum` expression does not certify that every SQ event always has the same physical instance domain. E13 validates particular WMMA work-count relations; physical instance-to-SIMD/WGP binding remains open. See [measured validation](mi450-pmc-measured-validation.md).

## D165 / E13 work-count update (2026-10-08)

For native16×16×K/wave32/FP32acc/4chains/1024waves/R16,64,256 on d07-2/MI450B0/HIP7.16, typed FLOP raw×128(FP32), ×2048(FP16/BF16), ×4096(FP8) exactly equalled known2MNK×Nwmma in every primary sample/pass; vec32WMMA equalledNwmma and matched no-WMMA controls returned0. These are **work-count relations**, not a measured repeat-rate or consumer latency. The old independent ATT8-cycle BF16 execution record below is retained with its original build/SIMD/clock scope, not replaced by a PMC ratio. Full code/SO/CO and evidence hashes: [measured validation](mi450-pmc-measured-validation.md).

## 6. WMMA repeat rate on gfx1250 — 8 cycles

### 6.1 Measured value

| Property | Value |
|---|---|
| Quantity | **Repeat rate** (issue occupancy / back-to-back issue interval) |
| Opcode class | **BF16 WMMA 16x16x32** |
| Architecture | **gfx1250** |
| Value | **8 cycles** |
| Method | **Instruction trace (ATT/SQTT) timestamp measurement** — per-execution base duration `(Latency − Stall) / Hitcount`, constant per opcode |
| Confidence | **measured** for this opcode on this architecture |
| Provenance | measured via instruction trace; full provenance in private task records |
| Scope of the measurement | **One SIMD slot, one build, one clock regime.** The value was constant across every traced execution of the opcode, with no exceptions, but the trace covers a subset of the machine (see `mi400-trace-att-sqtt`, "Coverage") |

**What the scope limitation means.** This is a measurement *of an execution*, not
a specification claim. It does not make the hardware "guarantee 8", and whether
the 8 is invariant across clock regimes, builds and SIMDs is **not established
by this instrument** — the trace observed one of each. Report it as *"trace-measured
at 8 cycles on gfx1250 for this opcode"*, never as *"the gfx1250 BF16 WMMA repeat
rate is 8"* stated as a hardware property.

The per-execution base duration derived from trace timestamps is **constant per
opcode** on gfx12, which is what makes the value a repeat rate rather than an
average over mixed work. See `mi400-trace-att-sqtt` for the field semantics that
this derivation depends on.

### 6.2 Alongside the SPG specification row

The SPG Chapter 5 repeat-rate table, as published elsewhere in this pack
(**unchanged source facts** in their own pages):

- `mi400-valu-coexec` §10: *"WMMA F16 16x16x32 repeat rate | **8** | 16 | unknown"*
  (8 for MI450 / XCD-ML, 16 for MI430 / XCD-HPC).
- `mi400-pattern-spg-stalls` §5: *"S2 (WMMA rates) | F16 16x16x32 = **8** | **16**"*.

> **The SPG spec row is F16; the measurement confirms BF16 at the same 8 cycles
> on gfx1250.** The two are separate facts about two separate data-type rows
> that happen to agree; the spec row is not evidence for BF16 and the
> measurement is not evidence for F16.

Everything taken from SPG Chapter 5 also inherits the source's own hedge:
*"Performance metrics in this chapter are estimates and are not guaranteed to be
maintained in any specific scenario."*

### 6.3 Repeat rate is NOT latency

| Quantity | Status |
|---|---|
| **Repeat rate** = issue occupancy = minimum back-to-back issue interval for the same pipe | **8 cycles**, measured (BF16, gfx1250) |
| **Latency** = time until the result is available to a dependent consumer | **Not measured here.** It may differ, and is generally larger |

A dependent consumer may wait far longer than the repeat rate; see
`mi400-wmma-hazards` for the required `V_NOP` distance. Never restate the repeat
rate as "WMMA latency is 8 cycles".

### 6.4 Superseded caveat

The caveat that the 8-cycle figure *could only be treated as a cross-pass counter
ratio and never called a measurement* is **SUPERSEDED**, and the supersession is
recorded in `mi400-corrections-ledger` **C32**. The reason is a change of
instrument, not a strengthening of the counter ratio: the trace measures the
quantity directly and is not a cross-pass construction at all. The general
warning about cross-pass counter ratios remains in force on its own terms
(ledger **C30**, `mi400-attribution-rules`); it simply does not govern this
quantity.

### 6.5 What a counter ratio can and cannot say

A ratio of `SQ_PERF_SEL_INST_CYCLES_VALU_WMMA` to
`SQ_PERF_SEL_INSTS_VALU_XDLMACC` is still a useful cross-check, subject to:

| Reading | Verdict |
|---|---|
| "The quotient of the two recorded counts" | **Supported** (arithmetic on two recorded values) |
| "Cycles per WMMA instruction in the SQ issue-cycle domain" | **Supported only with stated assumptions**: unit, instance-summation cancellation, and — if the two counters sit in different groups — cross-replay correspondence |
| "This counter ratio is by itself a measured hardware repeat rate" | **NOT supported.** The two exported counters are a cycles-of-work-sent aggregate and an instruction-class aggregate; neither times back-to-back issue intervals. The repeat rate in §6.1 comes from the trace, not from this ratio |
| "The hardware guarantees 8" | **NOT supported.** A measurement on one architecture and opcode is not a guarantee |
| "Peak = 16384 FLOP / 8 cycles is a datasheet peak" | **NOT supported.** It is a derived ceiling; see §7 item 4 |

Both counters must sit in the **same group** for the ratio to be same-pass; see
§10.

## 7. What this event CAN support

1. **A count of cycles of WMMA work sent** over the collection window, in
   cycles, at device level after instance summation.
2. **A numerator for a cycles-per-instruction ratio** when divided by an
   instruction counter of the same block, same group, with provenance stated.
3. **A same-work check across builds** — two builds computing the same problem
   shape should report the same total.
4. **An issue-occupancy ceiling model**, explicitly labelled derived:
   `peak = (FLOP per matrix instruction / repeat rate) × SIMD count × sclk`.
   Report this as an *issue-occupancy ceiling*, never as a vendor datasheet peak.

## 8. What this event CANNOT support

1. **It is not an instruction count.** Do not report it as "number of WMMA
   instructions".
2. **It is not pipeline latency**, and it is not a dependent-issue interval.
3. **It is not "WMMA pipe utilization"** on its own. A utilization figure needs a
   denominator, an agreed instance reduction, and a same-pass window — none of
   which this event carries. Note the file's own derived expression (§2.2) uses
   `max` reduction, which is a different quantity again.
4. **It is not deterministic** — the definition tags it `{emulated}`.
5. **It cannot be compared cycle-for-cycle against `sclk` or a per-iteration
   time from another run.** PMC replay and timing runs commonly sit in different
   clock regimes; mixing them is a mixed-source construction and must be
   declared as one. See `mi400-attribution-rules` (cross-run comparison
   boundary).
6. **It does not establish a bottleneck.** See `mi400-attribution-rules`.

## 9. Runtime status

| Property | Value |
|---|---|
| `programming-verified` | **false** — no rocprofv3 `config.yaml` has been archived alongside a capture of this event; VMP arming unverified |
| `observed-in-capture` | **true** |
| `trace-measured` | **true** for the BF16 repeat rate (§6.1); provenance in private task records |
| `data/pmc.json` binding | **none created** |

## 10. Collection constraints and windowability

- **Windowable**; no "Not windowed" marker in the definition, and captures
  report distinct per-dispatch values.
- **Not a `{level}` counter.** Do not pair it with `ACCUM_PREV`.
- **Grouping requirement for a sound ratio.** To make a cycles-per-instruction
  ratio same-pass, `SQ_PERF_SEL_INST_CYCLES_VALU_WMMA` and
  `SQ_PERF_SEL_INSTS_VALU_XDLMACC` must be placed in the **same** counter group.
  Placing them in different groups is the single most common way to weaken the
  claim. See `mi400-technique-pmc-strategy`.
- **Do not sum with event 358** (`...to DP pipe, include wmma cycles`) — that
  bucket already contains these cycles.

## 11. Cross-references

- Instruction-side companion: `mi400-event-xdlmacc`
- Trace field semantics behind the repeat-rate measurement: `mi400-trace-att-sqtt`
- Using the repeat rate in an efficiency metric: `matrix-efficiency-metrics`
- Attribution phrasing: `mi400-attribution-rules`
- Repeat rates and pipes: `mi400-valu-coexec` §10, `mi400-instruction-throughput`, `mi400-valu-performance-classes`
- Why 8 cycles of issue occupancy is not the consumer's wait: `mi400-wmma-hazards`
- Catalog-ID coverage records: `mi400-pmc-records`
