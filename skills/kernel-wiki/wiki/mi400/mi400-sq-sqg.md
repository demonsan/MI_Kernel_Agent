---
{
  "id": "mi400-sq-sqg",
  "title": "SQ and SQG — Shader Execution, Issue, and Memory-Induced Stalls",
  "type": "hardware",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "sq",
    "sqg",
    "shader",
    "simd",
    "issue",
    "stall",
    "instruction",
    "ipc",
    "flop",
    "iop",
    "compute"
  ],
  "ip_blocks": [
    "SQ",
    "SQG"
  ],
  "sources": [
    "spg-mi400",
    "perfmon-mi400"
  ],
  "related": [
    "mi400-sources-registry",
    "mi400-lds-gl0",
    "mi400-cpc-spi",
    "mi400-soc-topology",
    "mi400-pmc-records",
    "mi400-pattern-occupancy",
    "mi400-technique-pmc-strategy"
  ]
}
---

# SQ and SQG — Shader Execution, Issue, and Memory-Induced Stalls

## Architecture Role

- **SQ** (SeQuencer): Execution front end per SIMD. One SQ per SIMD32 within each WGP.
- **SQG** (SeQuencer Group): Groups SQ functions at WGP level. One SQC (SQ Cache) per WGP.
- SIMDs issue instructions through pipelines: SALU/SMEM, VALU (Core, Side, Double-Prec, Trans, Matrix/WMMA), VMEM/LDS.
- *Evidence: Perfmon P5, P15; GLXSS P6* (prior-session visual).

## Perfmon Counter Budget

| IP | HW Counter Registers |
|----|---------------------|
| SQG | 8 |
| SQ | 8 |

*Evidence: Perfmon P11.*

## SQ/SQG Observables

### Instruction Mix
| Category | Detail |
|----------|--------|
| SALU/SMEM | Scalar ALU and scalar memory instructions |
| VALU | Includes Double-Precision, Transcendental, WMMA sub-categories |
| LDS | Load, Store, Atomic, Other |
| VMEM | Load, Store, Atomic; categorized by Flat/Global/Scratch |
| Branch | Branch instructions |
| Internal | Internal micro-ops |

*Characterizes arithmetic intensity and operation mix.*

### Compute Activity
| Metric | Use |
|--------|-----|
| FLOP/IOP count (all data types) | Compute roofline — hierarchical analysis via per-data-type counting |
| IPC | Instructions per cycle |
| Active WGPs | How many WGPs have work |
| Compute pipeline utilization | Per-pipeline (VALU, SALU, etc.) utilization |
| Co-exec | Dual-issue / co-execution utilization |

*Evidence: Perfmon P13, P15, P16. P16 has image-only event tables for FLOP/IOP.*

### Local Data Buses
| Metric | Use |
|--------|-----|
| SP→GL0 bus utilization | Near-compute data-path pressure toward LDS/GL0 |
| GL0→SP bus utilization | Return path pressure |
| SP→GL0 bus stall | Bus contention at compute side |

### Issue Stalls
| Stall Type | What It Means |
|------------|---------------|
| SALU issue stall | SALU pipeline cannot accept |
| VALU issue stall | VALU pipeline full |
| SMEM issue stall | Scalar memory path blocked |
| VMEM issue stall | Vector memory path blocked |
| LDS issue stall | LDS path blocked |
| I$/k$ Cache Req stall | Instruction/constant cache request stall |
| VMEM Arb stall | VMEM arbitration stall |

*Separates scheduler/compute problems from memory-side backpressure.*

### Wave Life
| Metric | Use |
|--------|-----|
| Dependency wait | Waiting on data from previous instructions |
| Issue wait | Waiting to be selected for issue |
| Execution | Actively executing |
| Threads/Waves | Wave population statistics |
| Save/Restore | Context-switch activity |
| Occupancy | Wave occupancy tracking |
| Divergence | Branch divergence impact |

*Insufficient independent work vs. data dependency / divergence.*

### Memory Latency
| Metric | Use |
|--------|-----|
| VMEM load latency | Measured wait for global memory loads |
| VMEM store latency | Measured wait for stores |
| Instruction cache latency | Front-end fetch latency |
| Scalar data cache latency | Scalar memory latency |
| LDS load latency | Local data share access latency |
| LDS store latency | LDS write latency |

*Locate measured wait domain — distinguishes LDS vs. VMEM vs. I$ latency.*

### Instruction/Scalar Cache
| Metric | Use |
|--------|-----|
| I$/k$ bandwidth | Instruction cache throughput |
| I$/k$ latency | Fetch latency |
| I$/k$ hit/miss/duplicate miss | Cache effectiveness |
| I$/k$ stall | Front-end stall cycles |
| Scalar data cache bandwidth/latency/hit/miss/stall | Scalar memory path pressure |

*Evidence: Perfmon P13, P15.*

## Tuning Interpretation

- **High I$/k$ miss + stall** → Code layout or instruction footprint exceeds cache. Consider code restructuring or hot-loop co-location.
- **High VMEM issue stall + low IPC** → Memory-bound kernel. Check GL1/GL2/EA for downstream bottleneck.
- **High dependency wait + low active waves** → Insufficient latency hiding. Increase occupancy or restructure to interleave independent work.
- **High divergence** → Branch divergence impacting SIMD efficiency.

## Cross-links
- PMC records: see `mi400-pmc-records`
- Occupancy patterns: see `mi400-pattern-occupancy`
- PMC strategy: see `mi400-technique-pmc-strategy`
- TDM diagnosis: see `mi400-tdm-sync`