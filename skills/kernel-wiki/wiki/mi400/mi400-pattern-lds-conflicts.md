---
{
  "id": "mi400-pattern-lds-conflicts",
  "title": "Pattern: LDS Bank Conflicts and TDM Destination Layout",
  "type": "pattern",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "pattern",
    "lds",
    "bank-conflict",
    "segment-conflict",
    "tdm",
    "padding",
    "layout",
    "swizzle"
  ],
  "ip_blocks": [
    "LDS",
    "TDM",
    "Addresser"
  ],
  "sources": [
    "perfmon-mi400",
    "spg-mi400"
  ],
  "related": [
    "mi400-lds-gl0",
    "mi400-tdm-programming",
    "mi400-pmc-records",
    "mi400-pattern-occupancy",
    "mi400-technique-pmc-strategy",
    "spg-performance-index",
    "mi400-occupancy-resources",
    "mi400-instruction-throughput",
    "mi400-pattern-spg-stalls"
  ]
}
---

# Pattern: LDS Bank Conflicts and TDM Destination Layout

## Symptom → Diagnosis

```
TDM load completes (TENSORcnt==0) but consumer kernel is slow
├─ High LDS bank conflict (load and/or store)?
│   └─ Fix: Adjust TDM D# padding (pad_interval, pad_amount) or LDS pitch
├─ High LDS segment conflict?
│   └─ Fix: Change consumer access pattern or D# padding
├─ High LDS latency (load/store)?
│   └─ Fix: Consumer swizzle or access pattern redesign
└─ Low LDS BW despite no conflicts?
    └─ Check Shader↔GL0 bus stall or GL0/GL1 backpressure — LDS may be starved
```

## Key Correction

**Do not change HBM global pitch alone to fix LDS conflicts**. TDM padding is the primary tool for LDS destination layout. The global pitch affects GL1 channel hash distribution (see `mi400-pattern-gl1-hotspots`), not LDS bank behavior.

## TDM Padding for Bank-Conflict Mitigation

TDM D# fields that control padding:

| Field | Range | Purpose |
|-------|-------|---------|
| `pad_enable` | 0/1 | Enable padding on memory→LDS loads |
| `pad_interval` | 0–7 (encodes 2–256 DWORDs) | How many DWORDs between padding gaps |
| `pad_amount` | 0–127 (encodes 1–128 DWORDs) | How much padding to insert |

- Padding skipped locations in LDS (does not write zeros).
- Ignored for LDS→memory stores.
- `tile_dim0` must be multiple of 4 bytes for padding to work.
- Both `pad_interval` and `pad_amount` must both be zero or both non-zero.
- Padding that exceeds allocated LDS is ignored (no error).

*Evidence: SPG §4.10.2 pp200–201.*

## LDS Bank Structure — QUANTIFIED 2026-09-09 (task `spg-performance-opus`)

Previously this section said only "LDS is 32-bit-banked". **SPG §4.7.1, printed 160
(physical 169)** gives the full structure, verbatim:

> *"The LDS is split into **64 banks, each of which is 4-bytes wide** … (**64 SRAMs of 256 × 32**).
> There are **6 rows** of these sets of 64 SRAMS, called '**segments**' … for a total of 384kB …
> `ADDR[18:0]` is split up as: `{ Segment[2:0], SRAM_address[7:0], Bank[5:0], ByteInBank[1:0] }`"*

| Field | Address bits | Consequence |
|-------|--------------|-------------|
| `ByteInBank` | `ADDR[1:0]` | byte within a 4-byte bank word |
| **`Bank`** | **`ADDR[7:2]`** | **64 banks; index repeats every 256 bytes** |
| `SRAM_address` | `ADDR[15:8]` | 256 entries per bank |
| **`Segment`** | `ADDR[18:16]` | **6 segments = the 64 kB partition chunks** |

**Actionable stride rules (inference from the address split, arithmetic-exact):**

| Access stride | Bank behaviour |
|---------------|----------------|
| **4 B** (consecutive DWORDs) | conflict-free — 32 lanes use banks 0–31 of 64 |
| **8 B** | 32 lanes use every other bank — still conflict-free |
| **128 B** | 32 lanes → 2 distinct banks ⇒ **16-way conflict** |
| **256 B** | **all 32 lanes → the SAME bank ⇒ 32-way conflict (worst case)** |
| 256 B **+ 4 B** (one-DWORD pad) | conflict-free again — the classic padding fix |

Conflict cost (§4.7, printed 160): *"the hardware is designed to prevent the attempted
concurrent accesses to the same bank by **turning them into serial accesses**."*

**Why TDM padding is the right tool**: `pad_amount` is expressed **in DWORDs** (1–128) and
`pad_interval` in DWORDs (2–256), i.e. directly in units of the bank index `ADDR[7:2]`. Adding
`pad_amount = 0` (encodes 1 DWORD) per row shifts every subsequent row by one bank.

> **Note the unit trap**: TDM `pad_interval`/`pad_amount` are in **DWORDs**, while the
> **direct-copy** conditions in the same section are in **bytes** (interval must be ≥128 B).
> A padding interval of 32 DWORDs = 128 B is the smallest that is simultaneously
> direct-copy-compliant. See `mi400-async-multicast-paths` §2.

TDM may apply regular destination padding to:
1. Enable efficient matrix transpose (reorder data layout in LDS).
2. Avoid bank conflicts during consumer loads.

## Conflict-Independent LDS Slowness — ADDED 2026-09-09

**Not every slow LDS operation is a bank conflict.** SPG §5.7.6 (printed 236 / physical 245)
documents a **structural** limit that is invisible to bank-conflict counters:

| Atomic type | Int32 | Int64 | F32 Cmp/Min/Max | **F32 Add** | **PK_ADD_F16/BF16** | F64 Cmp/Min/Max | **F64 Add** |
|-------------|-------|-------|-----------------|-------------|---------------------|-----------------|-------------|
| **Units per CU** | 32 | 16 | 32 | **1** | **1** | 16 | **1** |

Each unit has a 3-cycle pipeline accepting one lane per 3 cycles ⇒ `DS_ADD_F32` repeat rate is
**96** (32 lanes × 3 cycles), *"does not optimize for independent lanes"*. The source notes these
rates were measured *"with **every thread using a different dword address**"* — i.e. **at
conflict-free addresses**.

**⇒ If `MI400_LDS_BANK_CONFLICT` is flat but `MI400_LDS_BW` is low on a float-atomic kernel, the
cause is the 1-unit-per-CU limit, not layout.** Padding will not help; restructuring to
`DS_*PERMUTE_B32` (repeat rate 3) tree reduction plus one atomic per wave will.
See `mi400-instruction-throughput` §4.1 and `mi400-pattern-spg-stalls` S6.

## PMC Observables

From the GL0/UTCL0 block (8 counters total, shared between all sub-blocks):

| Counter Family | What It Tells You |
|----------------|-------------------|
| LDS bank conflict (load/store) | Destination layout problem — fix with D# padding or consumer swizzle |
| LDS segment conflict | Wider structural LDS conflict |
| LDS bandwidth (load/store/atomic) | Actual LDS throughput vs. theoretical |
| LDS load latency | Consumer wait time for LDS data |
| LDS store latency | Producer write time (TDM writes to LDS) |

*Evidence: Perfmon P17, P19. P19 (LDS Bank Conflict) is image-only — no individual event selectors.*

## TDM Perf Diagnosis Order (LDS Step)

In the TDM diagnosis order (see `mi400-technique-pmc-strategy`), step 3 focuses on LDS after confirming TDM traffic was issued (step 2: Addresser/DMA counters):

1. Verify TDM issued: Addresser tensor instruction count + Async BW.
2. Check TDM done: `S_WAIT_TENSORCNT` wait time.
3. **Check LDS**: bandwidth, bank/segment conflict, latency.
4. If LDS is clean but consumer slow → check GL1/GLARB/GL2 (steps 4–5).
5. If LDS has conflicts → adjust D# padding, LDS pitch, or consumer access/swizzle.

## Cross-links
- TDM programming (D# padding): see `mi400-tdm-programming`
- LDS/GL0 hardware: see `mi400-lds-gl0`
- PMC strategy: see `mi400-technique-pmc-strategy`
- Occupancy pattern: see `mi400-pattern-occupancy`