---
{
  "id": "mi400-event-xdlmacc",
  "title": "Event: SQ_PERF_SEL_INSTS_VALU_XDLMACC (SQ event 144, gfx1250)",
  "type": "counter",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "pmc",
    "event",
    "counter-semantics",
    "sq",
    "xdlmacc",
    "wmma",
    "matrix",
    "instructions",
    "deterministic",
    "gfx1250"
  ],
  "ip_blocks": [
    "SQ"
  ],
  "sources": [
    "mi400-sources-registry"
  ],
  "source_kind": "counter-definition-file",
  "source_locator": "mi_automation/meta/asic/MI450/pmc_config/counter_defs.yaml",
  "related": [
    "mi400-event-wmma-cycles",
    "mi400-event-accum-prev-level",
    "mi400-attribution-rules",
    "matrix-efficiency-metrics",
    "mi400-valu-coexec",
    "mi400-valu-performance-classes",
    "mi400-instruction-throughput",
    "mi400-wmma-hazards",
    "mi400-pmc-records",
    "mi400-corrections-ledger"
  ]
}
---

# Event: `SQ_PERF_SEL_INSTS_VALU_XDLMACC`

## 0. Catalog ID vs hardware event name — read this first

Two naming systems exist in this knowledge pack and they must never be conflated.

| Kind | Example | Where it lives | Status |
|---|---|---|---|
| **KB catalog ID** | `MI400_SQG_INSTR_MIX_VALU`, `MI400_SQ_IPC` | `data/pmc.json` (74 coverage-family records) | **All 74 remain `binding_status: unbound`**; `event_name`, `selector`, `raw_units` are `null` |
| **Hardware event name** | `SQ_PERF_SEL_INSTS_VALU_XDLMACC` | `counter_defs.yaml`, workbook `Master List`, rocprofv3 CSV output | Named, selector-numbered, and **observed in profiler output** |

**This page documents a hardware event name.** It does **not** bind any
`data/pmc.json` catalog ID. `data/pmc.json` is unchanged by this page
(SHA-256 `1EFD3E69FDD621BA43A08DBA84B1FDE179713EFA30F18BA248316773EE651601`).
Creating a binding would require selector-programming verification that does
not exist — see §8.

## 1. Identity

| Field | Value |
|---|---|
| Hardware event name | `SQ_PERF_SEL_INSTS_VALU_XDLMACC` |
| Physical block | `SQ` |
| Selector (event number) | **144** |
| Select register | `SQ_PERFCOUNTER0_SELECT` |
| Target architecture | `gfx1250` |
| Subsystem (workbook) | `SH` |
| Determinism tag | `{deterministic}` |

## 2. Verbatim source definition

From `mi_automation/meta/asic/MI450/pmc_config/counter_defs.yaml` (now also at
`skills/mi450-pmc-collect/counters/config.yaml`, same SHA-256),
**lines 13711–13718**, quoted byte-for-byte:

```yaml
  - name: SQ_PERF_SEL_INSTS_VALU_XDLMACC
    properties: []
    description: Number of instructions issued that execute on the xdl-macc. {deterministic}
    definitions:
    - architectures:
      - gfx1250
      block: SQ
      event: 144
```

**Source file provenance**

| Field | Value |
|---|---|
| Path | `mi_automation/meta/asic/MI450/pmc_config/counter_defs.yaml` |
| SHA-256 | `8C40FC64ECB0B2A9709ADAAD696DFCF03E429776F069BAB352501AFDC2D18870` |
| Size | 1 497 370 bytes |
| Total lines | 45 543 |
| Lines quoted | 13711–13718 |
| In-repo copy | `skills/mi450-pmc-collect/counters/config.yaml` — same SHA-256, byte-for-byte identical. The `mi_automation/…` path above records where this file was obtained at provenance time; the in-repo copy makes it clone-resolvable. |

### 2.1 Immediate neighbour — do not confuse

`counter_defs.yaml` lines 13705–13710 define a **different** event whose
description differs by one hyphenated word:

```yaml
    description: Number of instructions issued that execute on the side-macc. {deterministic}
    definitions:
    - architectures:
      - gfx1250
      block: SQ
      event: 143
```

`side-macc` is **event 143**; `xdl-macc` is **event 144**. They are separate
selectors and are not interchangeable.

## 3. Classification label — workbook Master List

From `tasks/pmc-binding-opus/classification/extract/sheet_master_list.json`,
**row 5985** of 7 302:

| Column | Value |
|---|---|
| `Subsystem` | `SH` |
| `Block` | `SQ` |
| `DJ Component` | `SQ` |
| `Register` | `SQ_PERFCOUNTER0_SELECT` |
| `Num` | `144` |
| `Event` | `SQ_PERF_SEL_INSTS_VALU_XDLMACC` |
| `Architected` | `0` |
| `Validated` | **`No`** |
| `Disclosure` | **`AMDONLY`** |
| `Disclosure Change` | `PUBLIC` |
| `Public Perfmon Candidates` | `PUBLIC` |
| `IP Arch Signoff & Date` | `Brian Emberling Dec2025` |
| `Description` | identical to the `counter_defs.yaml` description |

**Two consequences that must be carried into any report.**

1. `Disclosure = AMDONLY` at the time of extraction. This page and every value
   derived from this event are **PRIVATE**. `Disclosure Change = PUBLIC` records
   a *proposed* change, not an effected one.
2. `Validated = No`. The vendor's own workbook does **not** assert that this
   event has been validated. This is the strongest single reason not to treat
   its count as authoritative without corroboration.

**The two locators are not independent.** The `counter_defs.yaml` description
and the workbook `Description` are byte-identical, which is consistent with a
common upstream origin. Agreement between them is **not** cross-validation.

## 4. Unit

| Aspect | Value | Basis |
|---|---|---|
| Unit | **instructions** | **Confirmed** by the source text: *"Number of **instructions** issued"* |
| Not | cycles | The description says instructions, and the sibling `INST_CYCLES_*` family exists precisely to express cycles |
| Not | FLOP, MACs, operations | No operation-count semantics appear in the definition |
| Not | waves, work-items | No wave or lane scope appears in the definition |

The unit is **stated in the definition, not inferred**. This is the strongest
unit evidence available for any event in this pack.

## 5. Increment semantics

- **Instruction-count.** The counter increments on instruction *issue* to the
  xdl-macc execution resource.
- **Issue, not retire.** The definition says "instructions issued". Nothing in
  the definition licenses treating the count as completions.
- `{deterministic}` — the definition's own tag. Interpreted here as: repeated
  execution of the same instruction stream is expected to yield the same count.
  This is consistent with the CV = 0 % across dispatches that is routinely
  observed for this event, but the tag's precise vendor-side meaning is **not
  defined in any source available to this pack** and is recorded, not
  interpreted further.
- **Instances are summed.** SQ counters typically arrive already aggregated over
  hardware instances. The per-instance divisor is generally not stated in the
  profiler output and is not recoverable from this event alone.

### 5.1 What "xdl-macc" does and does not delimit

The definition names an **execution resource**, not an opcode. It says
"instructions … that execute on the xdl-macc".

- It therefore counts **every** instruction that issues to that resource.
- It does **not** restrict to a single WMMA opcode.
- It does **not** restrict to one shape, one data type, or one instruction
  encoding.
- Any claim of the form "this counter equals the number of
  `V_WMMA_<specific-shape>` instructions" is an **added assumption**, not a
  reading of the definition.

## 6. What this event CAN support

1. **A count of instructions issued to the xdl-macc resource** over the
   collection window, in units of instructions, at device level after instance
   summation.
2. **A denominator for cycles-per-instruction ratios** where the numerator is a
   cycle counter of the same block and the instance multiplier cancels — see
   `mi400-event-wmma-cycles` §6.5 and the same-group requirement there.
3. **A same-work check across two builds.** If two configurations of the same
   problem report the identical value, the amount of xdl-macc work issued is the
   same to the precision of this counter.
4. **A comparison against a shape-derived expectation**, provided the
   expectation is labelled as derived-from-shape and not as measured.

## 7. What this event CANNOT support

1. **It is not a cycle count.** Do not report it as time, cycles, or occupancy.
2. **It is not a FLOP count.** Converting instructions to FLOP requires an
   assumed ops-per-instruction constant that this event does not supply.
3. **It does not prove "one increment per WMMA instruction."** Multi-pass
   issue, internal expansion, or micro-op fan-out would all raise the count
   without any source in this pack contradicting them. `CLAIM_STRENGTH_AUDIT.md`
   §2 records this as an explicitly **unverified semantic assumption**.
4. **It does not prove "zero redundant matrix work."** That claim is the
   conjunction of (a) a shape-derived expected minimum and (b) the unproven
   one-increment-per-instruction assumption in item 3.
5. **It does not identify which opcode** issued. See §5.1.
6. **It does not measure a rate.** Dividing by wall time mixes this counter's
   pass with a clock domain it was not sampled in. Dividing it by a
   trace-derived instruction count from a different run is likewise invalid —
   see `mi400-attribution-rules` §6.3.
7. **It does not establish a bottleneck.** See `mi400-attribution-rules` §4.

## 8. Runtime status

| Property | Value |
|---|---|
| `programming-verified` | **false** |
| Reason | No rocprofv3 `config.yaml` has been archived alongside a capture of this event, so the counter-definition file actually loaded at runtime is not available. VMP arming has no supporting artifact. |
| `observed-in-capture` | **true** |
| `data/pmc.json` binding | **none created**; all 74 catalog records remain unbound |

### 8.1 Reading observed values

- Report per-dispatch raw values plus a dispersion figure. For this
  `{deterministic}` event, CV = 0 % across dispatches is the expected result and
  a non-zero CV is itself a finding.
- Record the per-dispatch launch fields alongside the counter values (kernel
  symbol, `Grid_Size`, `Workgroup_Size`, `VGPR_Count`, `LDS_Block_Size`); a
  counter value without its dispatch configuration is not reusable.

### 8.2 The shape-derived comparison, stated correctly

For a GEMM of shape M×N×K executed with matrix instructions of shape
m×n×k, pure integer shape arithmetic gives:

```
total_FLOP (2 per FMA)                  = 2 * M * N * K
candidate ops per m x n x k instruction = 2 * m * n * k
expected instruction count              = total_FLOP / candidate ops per instruction
```

When the observed count equals that quotient exactly, the correct statement is:
*the observed count equals the count that would be expected if every issued
xdl-macc instruction performed m×n×k worth of candidate operations and none
were redundant.* The incorrect statement is *"this proves the kernel issues
exactly N matrix instructions with zero redundancy"* — that requires the §7
item 3 assumption. Label the expectation **derived-from-shape**, never measured.

## 9. Collection constraints and windowability

- **SQ block budget.** SQ counters compete for a small number of select
  registers. Placing this event and a cycle event in the **same group** is the
  direct fix for the cross-pass problem described in `mi400-event-wmma-cycles`
  §10, and should be the default group design.
- **Windowable.** The definition carries no "Not windowed" marker (contrast
  `TCP` event 131, *"Count of inflight UTCL0 requests. Not windowed."*), and
  captures report distinct per-dispatch values, so per-dispatch windowing
  behaves as expected.
- **No `ACCUM_PREV` pairing required.** This is a plain incrementing counter,
  not a `{level}` counter. Do not place `ACCUM_PREV` after it expecting an
  average — see `mi400-event-accum-prev-level`.
- **Multi-pass replay.** In a serial multi-pass capture each group is a separate
  replay of the workload. Any ratio combining this event with an event from
  another group is **cross-pass**.

## 10. Cross-references

- Cycle-side companion: `mi400-event-wmma-cycles`
- Level/accumulate pairing rules: `mi400-event-accum-prev-level`
- How to phrase a conclusion from this event: `mi400-attribution-rules`
- Efficiency metrics built on this counter: `matrix-efficiency-metrics`
- Matrix-pipe microarchitecture and repeat rates: `mi400-valu-coexec`, `mi400-valu-performance-classes`, `mi400-instruction-throughput`
- Consumer-side hazards: `mi400-wmma-hazards`
- Catalog-ID coverage records (all unbound): `mi400-pmc-records`
- Correction history: `mi400-corrections-ledger`
