---
{
  "id": "mi400-pmc-records",
  "title": "MI400 PMC Counter Coverage Records",
  "type": "counter",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "pmc",
    "counter",
    "perfmon",
    "coverage",
    "binding",
    "unbound"
  ],
  "ip_blocks": [
    "CPC",
    "SPI",
    "SQG",
    "SQ",
    "GL0",
    "UTCL0",
    "UTCL1",
    "GL1A",
    "GL1C",
    "GLARBA",
    "GLARBC",
    "GL2A",
    "GL2C",
    "EA"
  ],
  "sources": [
    "perfmon-mi400",
    "spg-mi400"
  ],
  "source_kind": "counter-catalog",
  "source_locator": "data/pmc.json",
  "source_version": "v0.2",
  "related": [
    "mi400-cpc-spi",
    "mi400-sq-sqg",
    "mi400-lds-gl0",
    "mi400-gl1a-gl1c",
    "mi400-glarb",
    "mi400-gl2-ea",
    "mi400-tdm-sync",
    "mi400-technique-pmc-strategy",
    "mi400-corrections-ledger",
    "mi400-event-xdlmacc",
    "mi400-event-wmma-cycles",
    "mi400-event-lds-bank-conflict",
    "mi400-event-gl1c-multicast-unicast",
    "mi400-event-accum-prev-level",
    "mi400-attribution-rules",
    "mi400-trace-att-sqtt"
  ]
}
---

# MI400 PMC Counter Coverage Records

The authoritative counter coverage records are stored in `data/pmc.json` (74 records across 13 blocks). This page is the counter-type entry point for the framework's cross-reference system.

## Summary

| Item | Count |
|------|-------|
| PMC blocks | 13 |
| Counter coverage records | 74 |
| Bound counters | 0 |
| Binding status | All `unbound` |
| record_kind | All `coverage-family` |
| raw_units | All `null` (unknown raw counter unit) |
| units | All `null` |
| aggregation_scope | All `null` (candidate_scope populated) |
| catalog_id_note | Every record |

## Quality Verification

Run `.\quality_check.ps1` from the private pack root. It asserts:
- Every record has `record_kind='coverage-family'`
- Every record has `event_name=null`, `selector=null`, `raw_units=null`, `units=null`, `aggregation_scope=null`
- Every record has `desired_metric_units`, `desired_metric_units_status='interpretation-not-raw-counter-unit'`, `catalog_id_note`, `source_refs`, `source_locators`
- GL1C `register_budget=4` (not 4+4)
- Every block has `ownership_status`
- No absolute "not provided by the perfmon deck" assertions
- Unique counter IDs (currently 74/74)

Current run: 74 counters, 13 blocks, 0 errors, 0 warnings.

## Per-IP Coverage (Concrete)

### CPC (2 counters)
| ID | Family | Desired Metric |
|----|--------|---------------|
| MI400_CPC_WG_DISPATCH | CPC_DISPATCH | workgroups |
| MI400_CPC_SPI_STALL | CPC_SPI_INTERFACE | cycles |

**Diagnosis**: If WG commit latency is high and dispatch rate is low, CP/SPI front-end is the bottleneck. Check CPC-SPI interface stalls. Source: Perfmon P11, P13, P27.

### SPI (6 counters, 12 records)
| ID | Family | Desired Metric |
|----|--------|---------------|
| MI400_SPI_WAVE_DISPATCH | SPI_WAVE_DISPATCH | waves |
| MI400_SPI_PER_PIPE_OCCUPANCY | SPI_PIPE_OCCUPANCY | waves |
| MI400_SPI_PER_QUEUE_OCCUPANCY | SPI_QUEUE_OCCUPANCY | waves |
| MI400_SPI_RESOURCE_WAVESLOT_FULL | SPI_RESOURCE | percent |
| MI400_SPI_RESOURCE_VGPR_PRESSURE | SPI_RESOURCE | percent |
| MI400_SPI_RESOURCE_LDS_FULL | SPI_RESOURCE | percent |
| MI400_SPI_RESOURCE_BARRIER | SPI_RESOURCE | percent |
| MI400_SPI_RESOURCE_BULKY | SPI_RESOURCE | percent |
| MI400_SPI_RESOURCE_TEMP | SPI_RESOURCE | percent |
| MI400_SPI_RESOURCE_TG_LIMIT | SPI_RESOURCE | percent |
| MI400_SPI_RESOURCE_WAVE_LIMIT | SPI_RESOURCE | percent |
| MI400_SPI_WG_CLUSTER_COMMIT | SPI_COMMIT | cycles |

**Diagnosis**: Primary occupancy diagnosis block. High % LDS full + low active WGP = LDS staging ring limits residency. High VGPR pressure = register-limited. Source: Perfmon P13, P27.

### SQG (8 counters, 8 records)
| ID | Family | Desired Metric |
|----|--------|---------------|
| MI400_SQG_INSTR_MIX_SALU | SQG_INSTR_MIX | instructions |
| MI400_SQG_INSTR_MIX_VALU | SQG_INSTR_MIX | instructions |
| MI400_SQG_WAVE_DEPENDENCY_WAIT | SQG_WAVE_LIFE | cycles |
| MI400_SQG_WAVE_ISSUE_WAIT | SQG_WAVE_LIFE | cycles |
| MI400_SQG_WAVE_EXEC | SQG_WAVE_LIFE | cycles |
| MI400_SQG_WAVE_OCCUPANCY | SQG_WAVE_LIFE | waves |
| MI400_SQG_WAVE_DIVERGENCE | SQG_WAVE_LIFE | events |
| MI400_SQG_VMEM_LOAD_LATENCY | SQG_MEM_LATENCY | cycles |

**Diagnosis**: Instruction mix and wave life. High dependency wait = insufficient latency hiding. Source: Perfmon P13, P15.

### SQ (8 counters, 8 records)
| ID | Family | Desired Metric |
|----|--------|---------------|
| MI400_SQ_IPC | SQ_PIPELINE | instructions_per_cycle |
| MI400_SQ_ACTIVE_WGPS | SQ_PIPELINE | wgps |
| MI400_SQ_SP_GL0_BUS_UTIL | SQ_BUS | percent |
| MI400_SQ_GL0_SP_BUS_UTIL | SQ_BUS | percent |
| MI400_SQ_FLOP_IOP | SQ_COMPUTE | operations |
| MI400_SQ_VALU_STALL | SQ_STALL | cycles |
| MI400_SQ_VMEM_STALL | SQ_STALL | cycles |
| MI400_SQ_SALU_STALL | SQ_STALL | cycles |

**Diagnosis**: Compute activity and issue stalls. P16 (FLOP/IOP) is image-only — individual event names not extractable from text. Source: Perfmon P13, P15, P16.

### GL0/UTCL0 (8 counters, 13 records — shared block)
| ID | Family | Desired Metric |
|----|--------|---------------|
| MI400_GL0_UTIL | GL0_CACHE | percent |
| MI400_GL0_HIT_MISS | GL0_CACHE | accesses |
| MI400_GL0_CAPACITY_STALL | GL0_CACHE | cycles |
| MI400_GL0_LFIFO_STALL | GL0_CACHE | cycles |
| MI400_GL0_GL1_BW | GL0_GL1_INTERFACE | bytes |
| MI400_GL0_GL1_STALL | GL0_GL1_INTERFACE | cycles |
| MI400_LDS_BANK_CONFLICT | LDS | events |
| MI400_LDS_SEGMENT_CONFLICT | LDS | events |
| MI400_LDS_BW | LDS | bytes |
| MI400_UTCL0_HIT_MISS | UTCL0 | requests |
| MI400_UTCL0_UTCL1_LATENCY | UTCL0 | cycles |
| MI400_ADDRESSER_TENSOR_INSTR | ADDRESSER_DMA | instructions |
| MI400_ADDRESSER_ASYNC_BW | ADDRESSER_DMA | bytes |

**Diagnosis**: Shared 8-register block covering LDS, GL0 cache, UTCL0, Addresser/DMA, shader<->GL0 bus, and GL0<->GL1 interface. Trade-offs required. P18/P19/P20 are image-only. Source: Perfmon P14, P17.

### GL1A (4 counters, 3 records)
| ID | Family | Desired Metric |
|----|--------|---------------|
| MI400_GL1A_ARB_UTIL | GL1A_ARBITER | percent |
| MI400_GL1A_ARB_LATENCY | GL1A_ARBITER | cycles |
| MI400_GL1A_ARB_STALL | GL1A_ARBITER | cycles |

**Diagnosis**: New in MI430. Request path busyness and contention among TCP/SQC/TDM clients. Source: Perfmon P14, P21.

### GL1C (4 counters TOTAL, 6 records)
| ID | Family | Desired Metric |
|----|--------|---------------|
| MI400_GL1C_UNICAST_UTIL | GL1C_UNICAST | percent |
| MI400_GL1C_UNICAST_BW | GL1C_UNICAST | bytes |
| MI400_GL1C_UNICAST_OUT_OF_BUF | GL1C_UNICAST | events |
| MI400_GL1C_MULTICAST_TIMEOUT | GL1C_MULTICAST | events |
| MI400_GL1C_MULTICAST_LATE_ARRIVAL | GL1C_MULTICAST | events |
| MI400_GL1C_MULTICAST_BW | GL1C_MULTICAST | bytes |

**Diagnosis**: New in MI430. 4 counters TOTAL — NOT 4 unicast + 4 multicast. P22 (Multicast) and P23 (Bandwidth) image-only. Source: Perfmon P14, P21.

### GLARBA (4 counters, 2 records)
| ID | Family | Desired Metric |
|----|--------|---------------|
| MI400_GLARBA_BW | GLARB | bytes |
| MI400_GLARBA_ARB_EFFICIENCY | GLARB | percent |

**Diagnosis**: New in MI430. XCD-side aggregation. Source: Perfmon P14.

**GLARBA / GLARBC split — no prose definition, but the event names give the topology.**
Neither the SPG (no `GLARB` match anywhere in the document) nor the Perfmon deck defines the two
in words. The counter set does: `GLARBA_PERF_SEL_STALL_GLARBC0 … GLARBC9+` — the **A** block
carries a per-**C** stall counter for each C instance, so **A sits upstream of multiple C's**.
That matches `GLARBA` = **Arbiter** side, `GLARBC` = **Client** side (repo-confirmed).
Perfmon P4 adds "**24 GLARB Buffers per XCC**"; P11 gives each block 4 perfmon counters.
*Searched: SPG full text (`GLARB` — zero hits); Perfmon P2/P4/P8/P11/P12/P14; `config.yaml`
`GLARBA_PERF_SEL_*` (54 events) and `GLARBC_PERF_SEL_*`.*

### GLARBC (4 counters, 2 records)
| ID | Family | Desired Metric |
|----|--------|---------------|
| MI400_GLARBC_GL2_BW | GLARB_GL2_INTERFACE | bytes |
| MI400_GLARBC_GL2_STALL | GLARB_GL2_INTERFACE | cycles |

**Diagnosis**: New in MI430. GLARB<->GL2 interface stalls indicate GL2A/GL2C/EA backpressure. Source: Perfmon P14.

### GL2A (4 counters, 3 records)
| ID | Family | Desired Metric |
|----|--------|---------------|
| MI400_GL2A_ARB_UTIL | GL2A_ARBITRATION | percent |
| MI400_GL2A_ARB_LATENCY | GL2A_ARBITRATION | cycles |
| MI400_GL2A_ARB_STALL | GL2A_ARBITRATION | cycles |

**Diagnosis**: AID-side arbitration. High stall = multi-client/XCD contention before cache channels. Source: Perfmon P14, P24.

### GL2C (4 counters, 6 records)
| ID | Family | Desired Metric |
|----|--------|---------------|
| MI400_GL2C_UTIL | GL2C | percent |
| MI400_GL2C_HIT_MISS | GL2C | accesses |
| MI400_GL2C_LOOKUP_STALL | GL2C | cycles |
| MI400_GL2C_WB_INV | GL2C | events |
| MI400_GL2C_PIPELINE_STALL | GL2C | cycles |
| MI400_GL2C_RW_ATOMIC_BW | GL2C | bytes |

**Diagnosis**: Cache hit/miss and pipeline stalls. P25 image-only. Source: Perfmon P14, P24.

### EA (2 counters, 6 records)
| ID | Family | Desired Metric |
|----|--------|---------------|
| MI400_EA_REQ_BREAKDOWN | EA | requests |
| MI400_EA_DF_REQ_STALL | EA | cycles |
| MI400_EA_DF_BW_HBM | EA_PER_TARGET | bytes |
| MI400_EA_DF_BW_HOST | EA_PER_TARGET | bytes |
| MI400_EA_DF_BW_PCIE | EA_PER_TARGET | bytes |
| MI400_EA_DF_BW_REMOTE | EA_PER_TARGET | bytes |

**Diagnosis**: Per-target bandwidth distinguishes HBM, Host CPU, PCIe, Remote Node. P26 image-only. Source: Perfmon P12, P14.

### UTCL1 (4 counters, 3 records)
| ID | Family | Desired Metric |
|----|--------|---------------|
| MI400_UTCL1_REQUESTS | UTCL1 | requests |
| MI400_UTCL1_LATENCY | UTCL1 | cycles |
| MI400_UTCL1_RESPONSES | UTCL1 | responses |

**Diagnosis**: Translation miss traffic and next-level TLB latency. Source: Perfmon P11, P17.

## Binding Status

**All 74 conceptual coverage IDs remain `binding_status: unbound` in `data/pmc.json`.** That is not a claim that named hardware events cannot be collected. The later D93 spec comparison and E8/E12/E13 runtime evidence are distinct sources from the original extraction; see [measured validation](mi450-pmc-measured-validation.md). Selected gfx1250 event definitions, frozen passes, VMP state, complete target columns and raw identity have now been checked. Full physical-instance/selector-register binding and arbitrary derived-metric units remain unverified; do not silently bind the conceptual IDs.

## Image-Only Event Tables

The following Perfmon slides have event tables that are image-only in extracted text (event names may exist in original PPTX):
P16 (FLOP/IOP), P18 (GL0/LDS BW), P19 (LDS Bank Conflict), P20 (GL0-GL1 Interface), P22 (GL1 Multicast), P23 (GL1 BW), P25 (GL2 Request/Bandwidth), P26 (GL2-SoC BW)

## Sampling Caveats

- All conceptual catalog IDs remain unbound; named runtime events have separate, scoped E8/E12/E13 validation. Original extraction gaps are not a blanket claim of absent event names or never-measured hardware.
- Counter budgets are per-block-instance; physical-instance multiplication not shown
- GL0/UTCL0 shares 8 registers across LDS, GL0, UTCL0, Addresser/DMA — cannot collect all simultaneously
- LDS granularity conflict: SPG 2KB (section 3.3.4) vs. Perfmon 1KB (P10) — prefer SPG for MI450-B0

## Hardware event names — a SEPARATE namespace from these catalog IDs

Everything above is a **KB catalog ID** (`MI400_*`) in `data/pmc.json`. Those
remain **74 / 74 unbound**, with `event_name`, `selector`, `raw_units` and
`aggregation_scope` all `null`.

Separately, this pack now documents **hardware event names** — real selectors
with verbatim definitions, observed in profiler output. **Documenting a
hardware event name is not the same act as binding a catalog ID above.** No
binding was created and `data/pmc.json` is byte-unchanged
(SHA-256 `1EFD3E69FDD621BA43A08DBA84B1FDE179713EFA30F18BA248316773EE651601`).

| Hardware event name | Block | Selector | Unit | Page |
|---|---|---|---|---|
| `SQ_PERF_SEL_INSTS_VALU_XDLMACC` | SQ | 144 | instructions | `mi400-event-xdlmacc` |
| `SQ_PERF_SEL_INST_CYCLES_VALU_WMMA` | SQ | 359 | cycles | `mi400-event-wmma-cycles` |
| `TX_PERF_SEL_VMW_LDS_BANK_CONFLICT` | TCP | 132 | **cycles** | `mi400-event-lds-bank-conflict` |
| `GL1C_PERF_SEL_REQ_MULTICAST_256B` | GL1C | 40 | requests | `mi400-event-gl1c-multicast-unicast` |
| `GL1C_PERF_SEL_REQ_UNICAST_128B` | GL1C | 41 | requests | `mi400-event-gl1c-multicast-unicast` |
| `SQ_PERF_SEL_ACCUM_PREV` | SQ | 1 | unit of counter N−1 | `mi400-event-accum-prev-level` |
| `SQ_PERF_SEL_LEVEL_WAVES` | SQ | 6 | waves (level) | `mi400-event-accum-prev-level` |

Machine-readable form: **`data/event_semantics.json`**.
The historical `data/event_semantics.json` programming flags are not automatically upgraded by this page. E8/E12/E13 now archive hash-bound configuration, runtime roles, complete target columns and separate raw VMP receipts; see [measured validation](mi450-pmc-measured-validation.md). Those artifacts validate named collection scopes, **not** every physical selector register, slot adjacency or instance coordinate. Configuration bytes alone do not prove VMP arming or programmed physical slots.

**Watch the unit mismatches against the catalog above.** `MI400_LDS_BANK_CONFLICT`
desires `events`, while `TX_PERF_SEL_VMW_LDS_BANK_CONFLICT` counts **cycles**;
`MI400_GL1C_*_BW` desire `bytes`, while GL1C events 40/41 count **requests**.
These are exactly the mismatches that make an unconsidered binding wrong.

## Aliased selectors — different selectors, one physical signal

Two selectors may target the **same physical signal**. When that happens they
are not independent evidence, and combining them arithmetically double-counts.

### `WAIT_BARRIER` (SQ:39) and `INST_BARRIER_STALL` (SQ:329)

- **Observation**: `WAIT_BARRIER` (SQ selector 39) and `INST_BARRIER_STALL`
  (SQ selector 329) have been observed to produce **bit-identical values**.
- **Reading**: the recorded equality is consistent with a shared signal or alias, but does not by itself identify the physical wire. Treat the two as non-independent observations **within the measured scope** until wiring or a discriminating experiment establishes more.
- **Rules**:
  1. **Do not treat them as independent evidence.** Agreement between them
     is not independent corroboration; a shared wire remains a hypothesis.
  2. **Do not add or subtract them.** Any sum double-counts; any difference is
     structurally zero and carries no information.
  3. **Do not interpret either as "per-wave barrier time".** The signal is a
     **SIMD-level gate**, not a per-wave accumulation. Dividing it by a wave
     count does not yield time-per-wave.
- **Collection consequence**: spending two SQ select registers on this pair
  uses two slots, not half of the source SQ8-register budget. When the actual
  scope is redundant, select one and reserve the freed slot for a matching
  same-group cycle-domain denominator.

### General rule

Before treating two counters as corroborating evidence, check whether they are
bit-identical across every dispatch. If they are, treat them as one signal until
a source or an experiment shows otherwise, and record the aliasing here.

## Cross-links
- **Hardware event semantics: see `mi400-event-xdlmacc`, `mi400-event-wmma-cycles`, `mi400-event-lds-bank-conflict`, `mi400-event-gl1c-multicast-unicast`, `mi400-event-accum-prev-level`**
- **How to phrase a claim from a counter: see `mi400-attribution-rules`**
- **Instruction-trace semantics: see `mi400-trace-att-sqtt`**
- PMC collection strategy: see `mi400-technique-pmc-strategy`
- TDM performance diagnosis order: see `mi400-technique-pmc-strategy` Step 1-6
- Corrections ledger: see `mi400-corrections-ledger`
- Source registry: see `mi400-sources-registry`
- Every hardware page links back here for its block's PMC records