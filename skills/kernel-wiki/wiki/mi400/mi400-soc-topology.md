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
| **SIMD** | — | smallest unit; one SQ per SIMD |
| **CU per WGP** | **2** | **On MI400 a CU is a SIMD *pair*** — see the terminology note below |
| SIMD per WGP | 4 | = 2 CU × 2 SIMD |
| WGP per SA | 8 | |
| SA per SE | 2 | Shader Array |
| WGP per SE | **17 physical, 16 active** | Perfmon P5 verbatim: *"17 Physical WGPs / SE, 16 Active WGPs, 1 SPI per SE"* |
| SE per XCD | 2 | ⇒ 32 WGP per XCD |
| XCD per AID | 4 | ⇒ 128 WGP per AID |
| AID per socket | 2 | |
| **WGP per socket (active)** | **256** | 8 WGP/SA × 2 SA × 2 SE × 4 XCD × 2 AID = 256 |
| **CU per socket** | **512** | 256 WGP × 2 CU |
| **SIMD per socket** | **1024** | 256 WGP × 4 SIMD |

> **Normalise by the ACTIVE count (16/SE), not the physical count (17/SE).** The `8 WGP per SA`
> row is the active figure; `2 SA × 8 = 16 = active`, so the 256 total is an **active-WGP**
> number. The 17th physical WGP per SE is harvested and never dispatched to.

*Evidence: Perfmon P4, **P5** (17/16 wording); GLXSS P5.*

## XCC / WGP Physical Facts

> ### ⚠ "CU" is overloaded — it means two different sizes depending on the source
>
> | Source | "CU" means | Check |
> |---|---|---|
> | This page's `34 physical / 32 enabled` row, and MI300-era docs | **WGP** (4 SIMD) | 34 = 2 SE × 17 physical WGP ✓ |
> | **MI400 SPG** §3.4.10 `SIMD_ID[0] = "CU within WGP"` | **SIMD pair** (2 SIMD) = **half a WGP** | 2 CU/WGP ✓ |
>
> **Both are correct in their own source.** MI300's CU is the scale analogue of MI400's WGP,
> while MI400 *also* uses "CU" for the SIMD pair inside a WGP. Reading the `34 CU/XCC` row with
> the SPG's meaning gives 17 WGP/XCD, which contradicts the 32 WGP/XCD the hierarchy requires —
> that contradiction is a terminology clash, not a source error.
>
> **The SPG bitfield is literally accurate**, not legacy naming:
> `SIMD_ID[0]` selects the CU within the WGP, `SIMD_ID[1]` selects the SIMD within that CU
> (2 × 2 = 4 SIMD/WGP).
>
> **A separate CU does not imply a separate cache scope.** The two CUs each own a VMEM/LDS
> pipe (Perfmon P7: `SIMD0+SIMD1 → TXA0`, `SIMD2+SIMD3 → TXA1` — the pipe boundary *is* the CU
> boundary), but both pipes converge on **one** GL0 and **one** LDS pool per WGP.
>
> *An earlier revision of this page called the SPG bitfield "legacy naming" and denied the CU
> existed as a unit. That was an over-correction: the rebuttal was about cache scope only.*

| Item | Value |
|------|-------|
| CUs (= WGPs **in this row's MI300 sense**) per XCC | 34 physical, 32 enabled — same fact as 17/16 WGP per SE |
| SIMD32 per WGP | 4 (= 2 CU × 2 SIMD) |
| CUs per SE | 8 + 9 (asymmetric across XCC) |
| ISA generation | CDNA4, GFX12 (Navi4-based) |
| Wave mode | Wave32 |
| Wave slots per SIMD | 16 |
| Issue rate | One-cycle issue Wave32 |
| VGPR storage | 128 KB/SIMD32 |
| WGP composition | 4 SIMD32, one SQ per SIMD, one SQC per WGP |
| LDS/GL0 combined | 384 KB per WGP (partitioned: LDS 0–320 KB, WGP$ ≥64 KB) |
| **LDS/GL0 split shown on P7** | **LDS RAM 320 KB + Cache RAM 64 KB** (fixed labels on the diagram) |
| SIMD↔LDS/GL0 bus | Dual-port 256 B |
| **VMEM/LDS pipes per WGP** | **2 — one per CU.** `SIMD0+SIMD1 (CU0) → TXA0`, `SIMD2+SIMD3 (CU1) → TXA1` |

### The two pipes = the two CUs (Perfmon P7 — IMAGE-VERIFIED)

```
         ┌──────── CU0 ────────┐
SIMD0 ┐                                            ┌ LFIFO(640) ┐
      ├─ Arb ─► TXA0 Addresser/DMA ─► CL Coalesce ─┤            │
SIMD1 ┘                                            └────────────┤
                                                                ├─► Tag Lookup ─► Cache RAM (64KB)
SIMD2 ┐                                            ┌ LFIFO(640) ┤                 LDS RAM  (320KB)
      ├─ Arb ─► TXA1 Addresser/DMA ─► CL Coalesce ─┤            │                       │
SIMD3 ┘                                            └────────────┘                    GL1 Intf
         └──────── CU1 ────────┘
```

**The pipe boundary is the CU boundary.** Each CU (SIMD pair) owns one VMEM/LDS pipe with its
own Addresser/DMA, CL Coalesce and LFIFO(640); the two pipes then converge on one Tag Lookup,
one Cache RAM and one LDS RAM. This is why `SIMD_ID[0] = "CU within WGP"` in SPG §3.4.10 names
a real structural unit — and equally why two CUs do **not** give two cache scopes.

- **`VMEM req` and `LDS req` merge into the same Arb at the SIMD output.** On gfx1250 an LDS
  instruction *is* a VMEM instruction, so the "two VMEM pipes" and the "two LDS pipes" are the
  **same pair** — not two independent structures.
- Each pipe has its own CL Coalesce and LFIFO(640); they converge on **one** shared Tag Lookup,
  Cache RAM and LDS RAM. So pipe balance is about **request/port throughput**, not locality.
- Counter names ending `ROW0` / `ROW1` refer to **these two pipes**, *not* to the 6 LDS segments
  of SPG §4.7.1 — the whole 5768-entry config contains only ROW0/ROW1, never ROW2–5.

*Evidence: GLXSS P5; Perfmon P5, **P6, P7** (pipes, IMAGE-VERIFIED); SPG §3.3.4 pp35–36, §4.7.1.*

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