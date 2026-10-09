---
{
  "id": "mi400-gl2-ea",
  "title": "GL2R, GL2A, GL2C, and EA — AID-Side Routing, Cache, and Fabric Interface",
  "type": "hardware",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "gl2r",
    "gl2a",
    "gl2c",
    "ea",
    "aid",
    "cache",
    "hbm",
    "fabric",
    "nps",
    "hash",
    "atomic"
  ],
  "ip_blocks": [
    "GL2R",
    "GL2A",
    "GL2C",
    "EA"
  ],
  "sources": [
    "perfmon-mi400",
    "glxss-mi400"
  ],
  "related": [
    "mi400-sources-registry",
    "mi400-soc-topology",
    "mi400-glarb",
    "mi400-pmc-records",
    "mi400-pattern-gl2-hbm-remote",
    "mi400-technique-pmc-strategy",
    "mi400-attribution-rules",
    "mi400-corrections-ledger"
  ]
}
---

# GL2R, GL2A, GL2C, and EA — AID-Side Routing, Cache, and Fabric Interface

## Architecture Role

- **GL2R/GL2A/GL2C/EA** are AID-side blocks.
- GL2C per channel: 1 MB cache RAM, 256 sets, 16 ways, 256 B cache line.
- 96 GL2C channels per AID; package total cited as 192 MB.
- GL2C internal structure: Input buffer, Source Data buffer, Cached Rd/Wr/Atomic/WB miss path, Uncached Rd/Wr/Atomic path, Tag lookup, Cache RAM, Exec/Atomic unit, LFIFO (512 entries), Fabric interface, Return Data/Output FIFO.
- GLXSS P16 shows wakeup path via PMR to SQG.
- GL2_CAC/MCA blocks shown near GL2C lack formal names/software semantics in available sources.

*Evidence: Perfmon P4, P9, P24; GLXSS P7, P16, P17 (prior-session visual).*

## Perfmon Counter Budget

| IP | HW Counter Registers |
|----|---------------------|
| GL2A | 4 |
| GL2C | 4 |
| EA | 2 |

*Evidence: Perfmon P11.*

## GL2A Hash / NPS

The GL2A channel hash routes requests across GL2C channels:

```
input PA[51:0]
chHash[12] = PA[12]^PA[17]^PA[22]^PA[27]^PA[32]^PA[37]^PA[18]
chHash[11] = PA[11]^PA[16]^PA[21]^PA[26]^PA[31]^PA[36]^PA[23]
when disabled: chHash[12:11] = PA[12:11]
```

NPS mode ties channel selection to hash bits:

| NPS Mode | Behavior |
|----------|----------|
| NPS1 | Uses hash[12:11] directly |
| NPS2 | Uses hash[12:11] — merged cells |
| NPS4 | High channel bit range-select plus low hash |
| NPS8 | HBM range mapping as shown in P17 |

*Evidence: GLXSS P17 (prior-session visual). NPS1 and NPS2 merged table cells use hash[12:11]. NPS4 uses high channel bit range-select plus low hash. P17 provides HBM range mapping for NPS8 as an example — consult runtime memory map for actual system partition layout.*

**Correction**: GLXSS P17 slide's 72 GB HBM partition figures are example partition selection; do not treat as universal software-visible allocations.

## Per-IP Observable Coverage

### GL2A Arbitration
| Metric | Use |
|--------|-----|
| Utilization | Arbitration path busyness |
| Latency | Arbitration delay |
| Stalls | Multi-client/XCD contention before cache channels |

*Evidence: Perfmon P14, P24.*

### GL2C Cache
| Metric Category | Observable |
|----------------|------------|
| Utilization | Cache activity |
| Request breakdown | Read/Write/Atomic; Request Mtype |
| Request bandwidth | Per-type throughput |
| Cache hit/miss | Cache effectiveness |
| Cache bandwidth | Read/Write/Atomic bandwidth from cache |
| Cache maintenance | Writeback/Invalidate/Cache rinse |
| Pipeline stalls/triage | Lookup stalls, pipeline stalls, triage |

*Evidence: Perfmon P14, P24. P25 has image-only event table for request/bandwidth.*

### GL2↔EA / GL2↔SoC Interface
| Metric | Use |
|--------|-----|
| Transaction/BW | GL2-to-fabric traffic |
| DRAM bandwidth | HBM bandwidth |
| Load/Store latency | Memory latency |
| IO/GMI/DRAM stalls | Target-type stall breakdown |
| Read/Write/Atomic BW | Per-access-type bandwidth |
| Per-target bandwidth | HBM, Host CPU, PCIe, Remote Node, Remote Memory in Node |

*Evidence: Perfmon P12, P14, P24. P26 has image-only event table for GL2-SoC bandwidth.*

### EA / Data Fabric
| Metric | Use |
|--------|-----|
| Request breakdown | EA request types |
| EA–Data Fabric requests/stalls | Fabric interface pressure |
| EA–Data Fabric bandwidth (per target) | Is traffic going to local HBM vs. host/PCIe/remote? Is fabric stalled despite low HBM BW? |

*Evidence: Perfmon P12, P14.*

## Tuning Interpretation — CANDIDATE INTERPRETATIONS, NOT DIAGNOSES

> **Downgraded.** This table previously had a "Diagnosis" column whose first row read
> *"HBM/DRAM bandwidth dominates — kernel is memory-bandwidth-bound"* and whose third row
> read *"Data placement wrong"*. Both asserted conclusions that a counter pattern cannot
> establish. Every row is now a **candidate interpretation requiring additional evidence**.
> Naming a dominant bottleneck requires **isolation + accounting + ruled-out alternatives** —
> all three — per `mi400-attribution-rules` §4. Note also that **all 74 catalog records
> remain unbound** in the conceptual catalog; that does not make named config events unavailable. A selected hardware-event subset has scoped runtime validation in [measured validation](mi450-pmc-measured-validation.md), without a blanket unit/instance/selector-register certificate.

| Observation | Candidate interpretation | Additional evidence required |
|---|---|---|
| GL2 miss high + EA DRAM BW high | DRAM-side traffic is a **contributor** | Achieved-vs-attainable bandwidth against a cited ceiling; confirmation the kernel is not simultaneously issue-, latency- or occupancy-limited; a controlled footprint/reuse variation. **Not reportable: "the kernel is memory-bandwidth-bound"** |
| GL2 miss high + EA DRAM BW low + GL2/EA stall high | A GL2 channel / NPS / fabric / IO-GMI / target-routing effect rather than raw HBM bandwidth | Per-channel distribution measurement; the NPS mode actually in force |
| EA per-target shows Host/PCIe/remote instead of expected HBM | A non-HBM target is being exercised | The allocation call and flags; NUMA/partition topology; NPS mode; a same-pass per-target breakdown. **"Data placement is wrong" is a conclusion, not an observation** — see `mi400-pattern-gl2-hbm-remote` for the six enumerated possible causes |
| GL2A stall high | Contention ahead of the cache channels; multi-XCD sharing is **one** possible source | Workgroup-to-XCC distribution; address distribution |
| GL2C pipeline stall/triage | A GL2C-internal resource is recording **stall cycles** | Report the cycles in their native unit (`mi400-attribution-rules` §2); do **not** convert to time lost or to a percentage of another block's metric |
| GL2 hit high + low EA BW | The working set is largely GL2-resident | Consistent with good reuse; does **not** establish that memory is not a limiter — a high hit rate can coexist with a latency- or throughput-bound cache path |

**Standing rules**: a stall counter is a **Recorded Local Stall** in its **native unit**; two
counters from **different profiling passes** were never observed together; and "not X" is
never established by "Y is high".

## D165 / E13 byte and latency models

[Measured validation](mi450-pmc-measured-validation.md) tested accurate source-work read/write/RW footprints64MiB–2GiB and same-instruction hot controls. EA_WRREQ roughly logicalwrite/128 is an empirical coalesced-scope relation, not a universal bus/HBM packet size. Weighted read buckets were about1.198×logicalbytes; DRAM×32/logical varied by operation (readonlyread1.192–1.198, RWread0.785–0.815, write/RWwrite~1.4375). Canonical vendor expressions are retained as request-side byte models, **not validated absolute physical HBM accounting**. EA_WRREQ_64B is absent from the searched canonical definitions; instance variant `_64` is not a64B size bucket. LEVEL/request is a same-window population-specific diagnostic, not certified absolute ns or cache-tier residency.

## Uncertainty

- GL2_CAC, MCA, GRBMA, PMR block names shown in GLXSS P16 lack formal names/software semantics in available sources.
- Full physical address map (GL2C↔HBM stack/home routing, cross-AID behavior) requires Design/Architecture documentation.
- Runtime NPS configuration and actual HBM/LPDDR partition layout are target-system specific.
- GL2 capacity: GLXSS cites 96 channels/4 XCD, 192 MB package; Perfmon says 96 GL2C/AID. Do not collapse into uniform-cache assumption.

## Cross-links
- GLARB: see `mi400-glarb`
- GL2/HBM/remote diagnosis pattern: see `mi400-pattern-gl2-hbm-remote`