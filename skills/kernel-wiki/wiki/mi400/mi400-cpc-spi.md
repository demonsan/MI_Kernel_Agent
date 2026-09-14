---
{
  "id": "mi400-cpc-spi",
  "title": "CPC and SPI — Dispatch, Residency, and Resource Tracking",
  "type": "hardware",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "cpc",
    "spi",
    "dispatch",
    "residency",
    "occupancy",
    "resource",
    "wave",
    "workgroup",
    "cluster"
  ],
  "ip_blocks": [
    "CPC",
    "SPI"
  ],
  "sources": [
    "spg-mi400",
    "perfmon-mi400"
  ],
  "related": [
    "mi400-sources-registry",
    "mi400-soc-topology",
    "mi400-sq-sqg",
    "mi400-pmc-records",
    "mi400-pattern-occupancy",
    "mi400-technique-pmc-strategy"
  ]
}
---

# CPC and SPI — Dispatch, Residency, and Resource Tracking

## Architecture Role

- **CPC** (Command Processor Controller) → **SPI** (Shader Processor Interface) is the workgroup-dispatch interface.
- SPI per SE manages: 8 queues, wave controller, resource management, wave dispatch, VGPR/SGPR initialization.
- SPI architecture includes: Queues 0–7, Wave Controller, Resource Mgmt, Wave Dispatch, SGPR Init, VGPR Init, plus Sequencers feeding SIMDs.
- *Evidence: Perfmon P10* (prior-session visual for GLXSS).

## Resource Capacity (per SE)

| Resource | Capacity | Granularity |
|----------|----------|-------------|
| VGPR (per SIMD) | 1024 | 16 |
| SGPR | 2048 | 128 (fixed) |
| LDS (per WGP) | 320 KB | 2 KB (SPG §3.3.4); Perfmon P10 lists 1 KB |
| Barrier (per WGP) | 32 | 1 |
| Named Barrier (per WGP) | 64 | 4 |
| Wave slots (per SIMD) | 16 | 1 |
| Bulky (per WGP) | 1 | 1 |
| Cluster (per SE) | 15 | 1 |

*Evidence: Perfmon P10. LDS granularity conflict: SPG §3.3.4 says 2 KB blocks; Perfmon P10 says 1 KB. Prefer SPG for MI450-B0 stepping but flag versioned conflict.*

**Important correction**: LDS per-WGP allocation is 2 KB blocks (SPG §3.3.4), not 1 KB. The 384 KB combined SRAM is partitioned in 64 KB chunks between LDS and WGP$; LDS can be 0–320 KB, WGP$ at least 64 KB.

## Perfmon Counter Budget

| IP | HW Counter Registers |
|----|---------------------|
| CPC | 2 |
| SPI | 6 |

*Evidence: Perfmon P11.*

## SPI Resource Tracking (Observable via PMC)

SPI resource tracking counters answer *why* occupancy is low:

| Metric | What It Indicates |
|--------|-------------------|
| `% waveslot full` | Overall wave-slot utilization |
| `% VGPR pressure` | Register-file pressure limiting waves |
| `% LDS full` | LDS allocation limiting waves — for TDM, correlates with staging ring depth |
| `% Barrier` | Barrier resource exhaustion |
| `% Bulky` | Bulky-wave limitation |
| `% Temp` | Temporary resource pressure |
| `% tg_limit` | Threadgroup count limit hit |
| `% wave_limit` | Wave count limit hit |

*Evidence: Perfmon P13, P27.*

## SPI Dispatch Observables

| Category | Visible Metrics |
|----------|----------------|
| Wave dispatch | Workgroups/waves dispatched, wave latency, wave scheduling rate, VGPR init cycles, SGPR init cycles |
| Per-pipe occupancy | Waves per pipeline |
| Per-queue occupancy | 32 queue slots |
| WG/Cluster/GOG commit | Latency and count |

*Evidence: Perfmon P13, P27.*

## Tuning Interpretation

- **Low active WGP + high `%LDS full`** → LDS tile/ring footprint limits residency. Increasing TDM pipeline depth can reduce latency hiding overall. Check if LDS staging ring can be shrunk.
- **Low active WGP + high VGPR pressure** → Register-limited kernel, not HBM-limited. Reduce per-wave VGPR usage or increase occupancy via smaller workgroups.
- **High WG commit latency + low dispatch rate** → CP/SPI front-end bottleneck vs. back-end. Investigate CP-SPI interface stalls (CPC counters).
- **High `% tg_limit`/`% wave_limit`** → Architectural limit hit; kernel launch configuration may need restructuring.

## Cross-links
- PMC records: see `mi400-pmc-records`
- Occupancy pattern diagnosis: see `mi400-pattern-occupancy`
- Rotating PMC collection strategy: see `mi400-technique-pmc-strategy`