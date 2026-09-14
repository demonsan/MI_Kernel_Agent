---
{
  "id": "mi400-soc-topology",
  "title": "MI400 SoC Topology and Compute Hierarchy",
  "type": "hardware",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "soc",
    "topology",
    "xcd",
    "aid",
    "mid",
    "wgp",
    "xcc",
    "se",
    "sa",
    "hbm",
    "package"
  ],
  "ip_blocks": [
    "XCD",
    "AID",
    "MID",
    "WGP",
    "XCC",
    "SE",
    "SA"
  ],
  "sources": [
    "spg-mi400",
    "glxss-mi400",
    "perfmon-mi400"
  ],
  "related": [
    "mi400-sources-registry",
    "mi400-cpc-spi",
    "mi400-sq-sqg",
    "mi400-lds-gl0",
    "mi400-gl1a-gl1c",
    "mi400-glarb",
    "mi400-gl2-ea"
  ]
}
---

# MI400 SoC Topology and Compute Hierarchy

## Package / Die Vocabulary

| Term | Meaning |
|------|---------|
| **XCD** | Accelerated Compute Die; TSMC N2, 17 metal layers, 10.52 × 14.4 mm. Carries XCC/SE/WGP compute and XCD-side cache request path. |
| **AID** | Active Interposer Die; TSMC N3P, 19 metal layers, 25.57 × 31.85 mm. Carries shared/AID-side GL2 and memory-side fabric structures. |
| **MID** | Media IO Die; TSMC N3P, 17 metal layers, 25.57 × 10.3 mm. |

*Evidence: GLXSS P3.*

## Full MI450 Configuration

- 12-stack HBM4, 2 × MID with full I/O lanes, 2500 W TBP.
- The package image does **not** establish a software-visible one-to-one HBM-stack↔XCD/GL2C mapping.
- *Evidence: GLXSS P4* (prior-session visual).

## Compute Hierarchy

| Level | Count | Notes |
|-------|-------|-------|
| AID per socket | 2 | |
| XCC per AID | 4 | MI430 also has 4 XCC/AID |
| SE per XCC | 2 | Shader Engine |
| SA per SE | 2 | Shader Array |
| WGP per SA | 8 | |
| **WGP per socket** | **256** | 4 × 2 × 2 × 8 × 2 = 256 |

*Evidence: Perfmon P4; GLXSS P5.*

## XCC / WGP Physical Facts

| Item | Value |
|------|-------|
| CUs per XCC | 34 physical, 32 enabled |
| SIMD32 per CU | 4 |
| CUs per SE | 8 + 9 (asymmetric across XCC) |
| ISA generation | CDNA4, GFX12 (Navi4-based) |
| Wave mode | Wave32 |
| Wave slots per SIMD | 16 |
| Issue rate | One-cycle issue Wave32 |
| VGPR storage | 128 KB/SIMD32 |
| WGP composition | 4 SIMD32, one SQ per SIMD, one SQC per WGP |
| LDS/GL0 combined | 384 KB per WGP (partitioned: LDS 0–320 KB, WGP$ ≥64 KB) |
| SIMD↔LDS/GL0 bus | Dual-port 256 B |

*Evidence: GLXSS P5; Perfmon P5; SPG §3.3.4 pp35–36.*

## Cache and Transaction Hierarchy (Logical Flow)

```
shader/SIMD, TDM, TCP/SQC clients
   → GL1A request arbitration → GL1C channels
   → GLARB (XCD side) → GL2R → GL2A → GL2C (AID side)
   → EA → Data Fabric / target HBM, Host CPU, PCIe, remote node
```

- A 4-XCD grouping shares 96 GL2 channels (1 MB per GL2C, 192 MB package total cited).
- GLARB resides in XCD; GL2R/GL2A/GL2C/EA reside in AID.
- *Evidence: GLXSS P5, P7, P16; Perfmon P4, P9.*

## Link Granularity (Interface Data Widths)

| Direction | Link Width |
|-----------|-----------|
| GL1 → TCP, read | 256 B |
| TCP → GL1, write | 128 B |
| GL2 → GL1, read | 128 B |
| GL1 → GL2, write | 128 B |
| EA → GL2, read | 64 B |
| GL1 → EA, write | 64 B |

*Source: GLXSS P7. These are interface widths — not transaction sizes, cache-line fill promises, or TDM burst guarantees.*
*Note: `GL1 → EA 64 B` label from P7 may be a typo vs. topology (GL1 does not reach EA directly); preserve label and flag.*

## Uncertainty / Version Conflicts

- GLXSS P7 "17 TCP + 17 SQC ⇒ 2 × 12 GL1C" client count conflicts with Perfmon P4's "12 GL1/SE" scope. Both original phrasings retained; counting scope unresolved.
- LDS allocation granularity: Perfmon P10 lists 1 KB; SPG §3.3.4 lists 2 KB. Prefer SPG (newer, from MI450-B0 spec) but flag conflict.
- GL2 capacity: GLXSS cites 96 channels/4 XCD and 192 MB package; Perfmon cites 96 GL2C/AID. Do not collapse into uniform-cache assumption; physical ownership/locality matters.