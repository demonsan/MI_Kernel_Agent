---
{
  "id": "mi400-lds-gl0",
  "title": "LDS, GL0/WGP$, Addresser/DMA, UTCL0/UTCL1 — Local Storage and Translation",
  "type": "hardware",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "lds",
    "gl0",
    "wgp",
    "cache",
    "addresser",
    "dma",
    "utcl0",
    "utcl1",
    "translation",
    "bank-conflict",
    "lfifo"
  ],
  "ip_blocks": [
    "LDS",
    "GL0",
    "UTCL0",
    "UTCL1",
    "Addresser",
    "DMA"
  ],
  "sources": [
    "spg-mi400",
    "perfmon-mi400",
    "glxss-mi400"
  ],
  "related": [
    "mi400-sources-registry",
    "mi400-soc-topology",
    "mi400-sq-sqg",
    "mi400-gl1a-gl1c",
    "mi400-tdm-programming",
    "mi400-pmc-records",
    "mi400-pattern-lds-conflicts",
    "mi400-pattern-translation",
    "spg-performance-index",
    "mi400-occupancy-resources",
    "mi400-instruction-throughput",
    "mi400-async-multicast-paths"
  ]
}
---

# LDS, GL0/WGP$, Addresser/DMA, UTCL0/UTCL1

## Architecture Overview

WGP's 384 KB shared local storage = LDS RAM (up to 320 KB) + GL0/WGP$ cache RAM (at least 64 KB). Partitioned in 64 KB chunks; LDS allocated in 2 KB blocks.

Perfmon P7 diagram shows the internal structure: SIMD request arbitration → TX Addresser/DMA → coalescing → tag lookup → cache RAM (64 KB) / LDS RAM (320 KB) → LFIFOs (640 entries each) → address translation → GL1 interface.

*Evidence: SPG §3.3.4 printed 36 (physical 45); Perfmon P7; GLXSS P7.*

**Correction**: LDS per-WG allocation is 2 KB blocks (SPG §3.3.4), not 1 KB as stated in Perfmon P10. Prefer SPG for MI450-B0 stepping. Flag versioned conflict.

## LDS Physical Bank and Segment Structure — ADDED 2026-09-09 (task `spg-performance-opus`)

New primary-source detail from **SPG §4.7.1, printed 160 (physical 169)**, verbatim:

> *"The LDS is split into **64 banks, each of which is 4-bytes wide**. Internally, LDS is
> divided into 64 banks of 32-bits wide (**64 SRAMs of 256 × 32**). There are **6 rows** of
> these sets of 64 SRAMS, called '**segments**' … for a total of 384kB. The segments are
> allocated to serve either as WGP-cache or as LDS (**at least one segment must be WGP$**), but
> it's possible that **none are LDS**).
> `ADDR[18:0]` is split up as: `{ Segment[2:0], SRAM_address[7:0], Bank[5:0], ByteInBank[1:0] }`"*

| Quantity | Value |
|----------|-------|
| Banks | **64**, each **4 bytes** wide |
| SRAM per bank | 256 × 32 bits |
| Segments (rows of 64 SRAMs) | **6** |
| Total | 6 × 64 × 256 × 4 B = **393,216 B = 384 kB** ✔ |
| **Bank index** | **`ADDR[7:2]`** |
| Segment index | `ADDR[18:16]` |

**Consistency (inference, arithmetic-exact)**: 384 kB / 6 segments = **64 kB per segment**,
which is exactly the stated LDS↔WGP$ partition chunk. **⇒ The 64 kB partition granularity IS the
segment size**, and `MI400_LDS_SEGMENT_CONFLICT` refers to these 6 physical rows.

**Bank-conflict stride rule (inference from the address split)**:
- Consecutive DWORDs → consecutive banks; stride-4 B across 32 lanes is conflict-free.
- The bank index repeats every **256 bytes** ⇒ a **256 B stride puts all lanes in one bank**
  (worst case).
- Conflicts become **serial accesses** (§4.7, printed 160), not dropped requests.

**Do not conflate the two LDS granularities**: **2 KB** is the per-workgroup *allocation* block;
**64 kB** is the *partition/segment* chunk. See `mi400-occupancy-resources` §3.

Cross-links added: `mi400-occupancy-resources`, `mi400-instruction-throughput` (LDS repeat
rates and the **1-atomic-unit-per-CU** `DS_ADD_F32` cliff), `mi400-async-multicast-paths`.

## Perfmon Counter Budget

| Block | HW Counter Registers |
|-------|---------------------|
| GL0/UTCL0 (combined) | 8 |
| UTCL1 | 4 |

*Evidence: Perfmon P11.*

**Note**: GL0 and UTCL0 share a combined 8-register block. The Addresser/DMA counters are within the same GL0/UTCL0 block — they do not have a separate budget. Do not assume 8 additional Addresser registers.

## Per-IP Observable Coverage

### LDS Accesses
| Metric Category | Observable |
|----------------|------------|
| LDS request mix | Load/Store/Atomic breakdown |
| LDS bandwidth | Read/Write/Atomic bandwidth |
| LDS latency | Load/Store latency |
| Bank conflict | Load bank conflict, Store bank conflict |
| Segment conflict | Segment conflicts |

*Evidence: Perfmon P13, P17. P19 has image-only bank-conflict event table.*

**TDM diagnosis**: If TDM completed (TENSORcnt==0) but consumer is slow, inspect LDS conflicts and layout. Change D# padding, LDS pitch, or consumer access/swizzle — not HBM pitch alone.

### Shader↔GL0/LDS Interface
| Metric | Use |
|--------|-----|
| Request count | Traffic volume |
| Stalls | Interface congestion |
| Bus utilization | SP→GL0 and GL0→SP bus utilization |
| Latency | Shader-to-LDS/GL0 latency |

### GL0/WGP$ Cache
| Metric Category | Observable |
|----------------|------------|
| Utilization | Cache activity |
| Request breakdown | Read/Write/Atomic |
| Request bandwidth | Per-type bandwidth |
| Cache hit/miss | Cache effectiveness |
| Capacity stall | Cache capacity pressure |
| LFIFO stall | Outstanding miss queue pressure — may indicate downstream (GL1/GLARB/GL2) backpressure |
| Segment conflict | Cache line segment conflicts |
| Cache RAM conflict | |
| Write combining | Write-coalescing effectiveness |

*Evidence: Perfmon P13, P17. P18 has image-only bandwidth event table.*

**Important**: A high LFIFO/capacity stall can be downstream backpressure (GL1 credit, GLARB congestion, or GL2 return), not a local WGP$ sizing issue. Cross-check with GL1/GLARB/GL2 interface stalls.

### GL0↔GL1 Interface
| Metric | Use |
|--------|-----|
| Transaction count | Traffic crossing GL0→GL1 |
| Read/Write/Atomic BW | Data movement |
| Load/Store latency | GL1 response time |
| Interface stalls | GL1 credit/acceptance backpressure |

*Evidence: Perfmon P14, P17. P20 has image-only event table.*

### UTCL0 Translation
| Metric | Use |
|--------|-----|
| UTCL0 requests | Translation request volume |
| Hit/Miss/Duplicate miss | TLB effectiveness |
| Permission miss | Access-right issues |
| UTCL0↔UTCL1 req/return | Miss traffic to next level |
| GL0→UTCL0 latency | Address translation latency |
| UTCL0→UTCL1 latency | Next-level TLB latency |

*Evidence: Perfmon P17.*

### UTCL1
| Metric | Use |
|--------|-----|
| UTCL0↔UTCL1 requests | Aggregate miss traffic |
| Latency | Next-level response time |
| Responses | Translation completion rate |

*Evidence: Perfmon P11, P17.*

### Addresser/DMA
| Metric | Use |
|--------|-----|
| Utilization | DMA path activity |
| Load/store wave instructions | Non-TDM async instructions |
| Async load/store/barrier instructions | GLOBAL_*_ASYNC_*_LDS family |
| Tensor instructions | TDM instruction count |
| DMA load/store/barrier | DMA-specific ops |
| Async BW (TDM, Copy) | TDM and copy data bandwidth |

*Verify TDM/async traffic is actually issued and quantify its local DMA path utilization.*

## D165 measured scope update

[Measured validation](mi450-pmc-measured-validation.md) separates source bank/segment geometry from actual counter-row mapping. D126R7 checked full owned LDS outputs/input/guards and actual endpoint metadata; RAW-address hazard and bank-conflict counters behaved differently. This does **not** turn workgroup wave parity into a universal physical ROW/SIMD binding, or establish continuous residency. Read every TX selector's full row qualification: unsuffixed LFIFO_STALL is Row0 in the spec, while some bank-conflict base selectors describe LDS0+LDS1. No uniform no-suffix-sum rule; source geometry/2KiB allocation facts above remain unchanged.

## Cross-links
- TDM addressing and destination padding: see `mi400-tdm-programming`
- GL1 request path: see `mi400-gl1a-gl1c`
- LDS conflict diagnosis pattern: see `mi400-pattern-lds-conflicts`
- Translation pressure pattern: see `mi400-pattern-translation`