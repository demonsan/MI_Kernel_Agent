---
{
  "id": "mi400-async-multicast-paths",
  "title": "Async Global-LDS, Cluster Multicast, Direct Copy and Prefetch Paths",
  "type": "technique",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "async",
    "global-to-lds",
    "cluster-load",
    "multicast",
    "direct-copy",
    "bypass",
    "wgp-cache",
    "prefetch",
    "scope",
    "temporal-hint",
    "block-load",
    "transpose",
    "gemm"
  ],
  "ip_blocks": [
    "TCP",
    "GL1C",
    "GL1A",
    "GL2",
    "LDS",
    "TDM",
    "UTCL0"
  ],
  "sources": [
    "spg-mi400"
  ],
  "related": [
    "spg-performance-index",
    "mi400-tdm-programming",
    "mi400-tdm-sync",
    "mi400-dependency-counters",
    "mi400-memory-ordering-barriers",
    "mi400-instruction-throughput",
    "mi400-occupancy-resources",
    "mi400-pattern-multicast",
    "mi400-pattern-gl1-hotspots",
    "mi400-gl1a-gl1c",
    "mi400-lds-gl0",
    "mi400-corrections-ledger"
  ]
}
---

# Async Global-LDS, Cluster Multicast, Direct Copy and Prefetch Paths

## Subject and IPs

The non-TDM data-movement paths between global memory and LDS/VGPRs: asynchronous copies,
cluster multicast loads, direct-copy WGP$ bypass, prefetch, block VGPR transfers and
load-transpose.
**IPs**: TCP/WGP$, GL1C (multicast merge), GL1A, GL2, LDS, UTCL0, TDM (for contrast).

Primary sections: **§4.9.6–4.9.10 printed 190–197 (physical 199–206)**,
**§4.10.2 printed 201–202 (physical 210–211)**, §2.4 printed 25, §5.7.7 printed 237.

---

## 1. Asynchronous memory load and store (SOURCE FACT)

§4.9.9, printed 193–195 (physical 202–204). *"MI400 adds new async load and store instructions."*

> *"Asynchronous load and store instructions transfer data between cache/memory and LDS.
> **No data is loaded into VGPRs or stored from VGPRs, but addresses are supplied by VGPRs**
> (and optionally SGPRs)."*

| Opcode | Encoding | Counter |
|--------|----------|---------|
| `GLOBAL_LOAD_ASYNC_TO_LDS_B{8,32,64,128}` | VGLOBAL | `ASYNCcnt` |
| `GLOBAL_STORE_ASYNC_FROM_LDS_B{8,32,64,128}` | VGLOBAL | `ASYNCcnt` |

Fields (§4.9.9): `VADDR` = global address or offset (per lane); **`VSRC` supplies the LDS
address for STOREs**; **`VDST` supplies the LDS address for LOADs**; `SCOPE` (2), `TH` (3,
temporal hint), `IOFFSET` (24-bit **signed** byte offset), `SADDR` (7, NULL to disable),
`SVE` unused.

### 1.1 Addressing (SOURCE FACT)

Modes **GV** and **GVS** only:
- `GV`: `global_mem_addr = INST_OFFSET + VADDR[63:0]`
- `GVS`: `global_mem_addr = INST_OFFSET + SADDR[63:0] + VADDR[31:0]`
- `ScaleFactor = ISA.SCALE_OFFSET == 0 ? 1 : InstructionDataSize(bytes)`,
  where `InstructionDataSize` = 1/2/4/…/16 bytes for 8/16/32/…/128-bit data.

Per-lane semantics, verbatim:
```
GLOBAL_LOAD_ASYNC_TO_LDS_B{8,32,64,128}, GV addressing:
    for lane in 0 .. nlanes-1                       // WAVE32=32
        for byte in 0 .. nbytes-1                   // B8=1,B32=4,B64=8,B128=16
            LDS[VGPR[VDST][lane] + byte + INST_OFFSET] =
              GLOBAL_MEMORY[VGPR[VADDR][lane] + INST_OFFSET + byte];
```

**⇒ Async is a per-lane, EXEC-relevant, VGPR-addressed transfer.** This is the fundamental
structural difference from TDM (uniform SGPR descriptor, EXEC ignored, no VGPRs) — see §5.

### 1.2 Ordering (SOURCE FACT — read carefully)

> *"Async loads and stores are both tracked with the memory dependency counter: `ASYNCcnt`.
> Async loads and stores are **kept in order with each other when accessing global memory**.
> **Async Loads and stores may access LDS out-of-order (not just between loads & stores, but a
> pair of loads may write LDS out of order).** Async loads return 'done' (decrement `ASYNCcnt`)
> **in order**, and stores return done in order with other stores, but **loads vs. stores return
> 'done' out of order**."*

> *"`ASYNCcnt` is also used for `DS_ATOMIC_ASYNC_BARRIER_ARRIVE_B64` and is **kept in-order with
> async-loads**."*

**⇒ In-order `ASYNCcnt` decrement does NOT imply in-order LDS writes.** Two async loads whose
LDS destinations overlap have no defined outcome. See `mi400-memory-ordering-barriers` §1.3.

Out-of-range: *"Async load to LDS: if the LDS address is out-of-range of the LDS space allocated
to this wave or workgroup, **the write to LDS is dropped**."* (§3.3.3, printed 36) — a silent
data-loss mode, not a fault.

### 1.3 Async throughput ceiling (SOURCE FACT)

§5.7.7, printed 237 (physical 246), verbatim:
> *"**ASYNC load and store run at a peak rate of 16 threads per cycle per SIMD-pair**, and are
> also limited by the bus sizes data transfers."*

**⇒ Half the 32-lane rate, and shared across a SIMD pair.** An async copy cannot exceed this
regardless of cache hit rate.

---

## 2. Direct copy — compliance is NOT a guarantee (SOURCE FACT)

### 2.1 Async front-end condition (§4.9.9.1, printed 194 / physical 203)

> *"**When accesses are 128-byte aligned, the copy can be 'direct'** meaning it can **bypass the
> WGP$** and go straight to the next level cache or to the LDS **without disturbing WGP$
> contents**."*
>
> *"Direct copy operations load/store data to/from Global memory **without staging the data in
> the WGP-Cache**, potentially saving **power and bandwidth**. If async copy requests are
> **128B or more aligned chunks across all lanes**, then VMEM **may automatically optimize**
> these as a direct copy operation."*
>
> *"**Due to limitations on the number of outstanding direct copies operations that may be
> in-flight in the WGP-cache, a direct-copy compliant operation may or may not follow the
> optimized path.**"*

### 2.2 TDM front-end condition is DIFFERENT (§4.10.2, printed 201–202) — IMAGE-VERIFIED

> *"TDM generates direct-copy compliant operations under the following conditions:*
> - *The fetch that TDM is performing is **128B or 256B** and the Global Address at least **128B aligned***
> - *the **first tile dimension is 128B, or greater than or equal to 256B***
> - *LDS address is at least **4 byte aligned***
> - *Padding can be used, but the padding interval must **128B or larger** and for best
>   performance should be **128B granular**. Non 128B granular padding will lead to some
>   operations as direct copy and same operations as indirect."*

Preceded by: *"TDM **may** generate direct copy compliant operations if certain address
alignments are met, but **otherwise does not generally attempt to optimize fetches by aligning
requests**."*

### 2.3 The two rules side by side — DO NOT MERGE

| | **Async** (`GLOBAL_*_ASYNC_*_LDS`) | **TDM** (`TENSOR_*`) |
|---|---|---|
| Granularity concept | **per-lane chunks across all lanes** | **tile dimensions** from the D# |
| Alignment | ≥128 B aligned chunks across all lanes | Global Address ≥128 B aligned |
| Size condition | *"128B or more"* | fetch is **128B or 256B** |
| Shape condition | **none** | **first tile dimension exactly 128 B, OR ≥256 B** |
| LDS alignment | not separately stated | **≥4 byte aligned** |
| Padding | n/a | interval **≥128 B**, best **128 B granular** |
| Guarantee | **"may or may not follow the optimized path"** | *"may generate direct copy compliant operations"* |

> **The first-tile-dimension condition is NOT a loose "≥128 B" threshold.**
> Exactly **128 B** qualifies. **129–255 B does NOT.** **≥256 B** qualifies. Units are **bytes**.
> Confirms `mi400-corrections-ledger` item 2 — reverified from the source and IMAGE-VERIFIED in
> this pass.

> **Compliant ≠ bypass.** Both paths say *may*. The stated limiter is the **number of
> outstanding direct copies in flight in the WGP-cache**. A kernel that satisfies every
> alignment rule can still be staged through WGP$ under pressure.

**Correction applied in this pass**: `mi400-tdm-sync`'s comparison table previously showed
"Direct-copy: same conditions as async". That understated the difference and has been amended.

---

## 3. Cluster multicast loads (SOURCE FACT)

§4.9.8, printed 192–193 (physical 201–202).

> *"In GEMM applications, it is common to have multiple workgroups request the same data from
> memory. Multicast loads allow a single wave to request that data be loaded from memory and
> **broadcast to multiple WGP's in the same cluster**."*

| Instruction | Dependency counter |
|-------------|--------------------|
| `CLUSTER_LOAD_B{32,64,128}` | **`LOADcnt`** (returns to VGPRs) |
| `CLUSTER_LOAD_ASYNC_TO_LDS_B{32,64,128}` | **`ASYNCcnt`** (returns to LDS) |

Mechanics:
- Each workgroup in a cluster has a `WGinCluster` ID (0 … N−1); each wave is initialized with
  its workgroup's value.
- The mask is delivered in **M0** (not an SGPR — the source notes the software team would
  prefer an SGPR but the VGLOBAL encoding cannot spare a field):
  - `M0[0]`…`M0[15]`: 1 = broadcast result to that workgroup within the cluster
  - **`M0[16]`: 1 = early timeout**, 0 = standard timeout
- *"Each wave requesting the same data **should have the same value in M0**. Without this, the
  loads **may not be combined** and instead return individually."*
- *"If `M0[15:0] == 0`, this is treated as a **non-Cluster-multicast load**: return only to the
  requesting WGP (it is **not** treated as 'do not return to any wave')."*
- *"Each workgroup identified by the mask … is **expected to make the same memory request** (one
  wave per workgroup), and when they have all requested **(or a configurable timeout occurs)**,
  data is returned to the waves which made requests. If some workgroups request but not all
  before the timeout, then **only the waves which have requested receive the broadcast load**.
  If the remaining workgroups request later, they receive a **separate broadcast load**."*
- **Early timeout**: *"waves make requests and when the L2 cache returns data, whichever waves
  have made requests by then get data returned to them, and subsequent waves generate another
  L2 request. It's as if the timeout is very short. **(There is no notification that a timeout
  has occurred.)**"*
- *"Only the **requesting wave** is informed when the load completes; other waves can be
  informed of the completion **via barriers or memory atomics initiated from the requesting
  wave**."*

### 3.1 Two hard performance facts

> **(a) Multicast forces a WGP$ miss**: *"**Multicast loads bypass (force-miss) the WGP$
> regardless of SCOPE/Temporal bits.**"*
>
> **(b) Amplification is capped at 5×**: *"Performance note: **MI400's GL1 can merge at most 5
> requests together into a data return**, so this can achieve **at most 5× data return
> amplification**."*

**⇒ A 16-workgroup cluster cannot get 16× amplification from one multicast.** The GL1 merge
width is **5**. A mask spanning more than 5 workgroups will be served by multiple merges.
This is the single most important sizing constraint for multicast-based GEMM tiling, and it
corroborates `mi400-pattern-multicast`.

### 3.2 THE NON-CLUSTER HAZARD — two different behaviours (SOURCE FACT, safety-critical)

| Path | Behaviour when used outside a cluster | Citation |
|------|---------------------------------------|----------|
| **ISA `CLUSTER_LOAD_*`** | *"If these cluster loads are used when not in a cluster, they are **downgraded to global loads**."* — **safe** | §4.9.8, printed 192 |
| **TDM cluster load** (`D#.workgroup_mask` ≠ 0 with `TENSOR_LOAD_TO_LDS`) | *"These cluster-load instructions **must only be used in waves that are part of a cluster**. **MI450/MI430 did not implement the logic to force waves not in a cluster to downgrade these to non-cluster loads, so they may cause a hang or data corruption if used when not in a cluster.** Arcadia may fix this GL1…TBD."* — **UNSAFE** | §4.10, printed 198 |

Reinforced by Table 80 (printed 204): `Workgroup_mask` *"**must be zero when not in a
cluster**."*

**⇒ Do not generalize "cluster ops downgrade safely" from the ISA path to the TDM path.**
On MI450 and MI430 this is a hang/corruption hazard, and it is **stepping-specific** (Arcadia
"may fix"). Guard TDM multicast on `IB_STS2.clusterID >= 1`
(see `mi400-occupancy-resources` §5.1).

Related: when not in a cluster, cluster-**barrier** instructions become NOP (§2.3, printed 24) —
a third, different non-cluster behaviour.

### 3.3 Ordering

*"Multicast Cluster-loads are kept in order with other loads which use the same
memory-dependency counter (`LOADcnt` or `ASYNCcnt`), but are **not ordered with other types of
instructions**."* (§4.9.8, printed 193; restated §2.4, printed 26.)

---

## 4. Prefetch, block transfers and load-transpose (SOURCE FACT)

### 4.1 VMEM prefetch (§4.9.6, printed 190 / physical 199)

`FLAT_PREFETCH_B8` and `GLOBAL_PREFETCH_B8`. **SCOPE selects the target cache level:**

| SCOPE | Behaviour |
|-------|-----------|
| **0 (WGP)** | *"Pulls in at **all cache levels** on miss. If it **hits in WGP cache**, then it may not be in higher-level caches (**prefetch stops here on a hit**)."* |
| **1 (SE)** or **2 (DEV)** | *"**Does not prefetch into WGP**, but brings it into the **GL2**."* |
| **3 (SYS)** | *"Does not prefetch into WGP, but brings it into the GL2."* |

Common rules (verbatim):
- *"Specifies **1 byte per lane** to prefetch (bytes avoid any data alignment issues; **fetches
  entire cacheline**)."*
- *"**Every lane enabled by EXEC mask** prefetches the address specified by that lane."*
- 1–2 source VGPRs supply the address; Global supports **GV or GVS (not GT)**.
- *"**Does not return any data** to the wave or its VGPRs."*
- *"**No errors or completion status is returned** to the wave (`LOADcnt` is **not**
  incremented/decremented)."*
- **But**: *"**`XCNT` is incremented, and XACK's** (does not xnack-retry). When a prefetch misses
  in the cache it requests a logical → physical address translation from the UTC, and this is a
  **standard UTC request (it does not understand prefetch vs. demand)**, so **if that address
  translation fails, it will be reported to the host**."*
- *"The Flat version … **does nothing for lanes that map to LDS memory**."*
- *"There is **no delay** after issuing this instruction before any other instruction (except
  `VM_VSRC`)."*

**⇒ Prefetch is untracked for data (`LOADcnt`) but IS tracked for translation (`XCNT`).**
It cannot be waited on for data, it can stall on `S_WAIT_XCNT`, and **a bad prefetch address is
a real fault reported to the host** — prefetching speculatively past an allocation is not safe.

### 4.2 Block VGPR load/store (§4.9.7, printed 191 / physical 200)

`GLOBAL_LOAD_BLOCK`, `GLOBAL_STORE_BLOCK`, `SCRATCH_LOAD_BLOCK`, `SCRATCH_STORE_BLOCK` —
move **up to 32 consecutive VGPRs** to/from consecutive DWORDs in memory per thread.

- **M0 carries a bitmask** of which VGPRs to transfer (1) or skip (0); LSB = first VGPR.
- *"The block load/store addresses memory **as if the `IOFFSET` field was incremented by 4 bytes
  for each VGPR, regardless of whether it was actually transferred** or not."* — skipped VGPRs
  still consume their memory slot; **data is not compacted**.
- *"If `M0==0`, **no data is transferred**."*
- Addressing: GLOBAL supports **GV/GVS not GT**; SCRATCH supports **SS/SV/SVS not ST**.
  *"Hardware actually supports GT and ST modes but there is no software use case."*
- **Tracking**: *"The entire block load/store is tracked with `LOADcnt` or `STOREcnt`:
  **increments 1 for the entire block transfer**, and decrements when the block transfer has
  completed."*
- **Hazard**: *"**Block loads must not load data into their own source VGPRs.** This can prevent
  successful instruction replay after an XNACK-retry."*

**⇒ One counter increment for up to 32 VGPRs** — block transfers are far cheaper in counter
pressure than 32 individual loads, which matters against the 6-bit `LOADcnt` (max 63).

### 4.3 WMMA load-transpose (§4.9.10, printed 195–197 / physical 204–206)

`GLOBAL_LOAD_TR16_B128` (16×16 of 16-bit → 4 VGPRs), `GLOBAL_LOAD_TR8_B64` (16×16 of 8-bit →
2 VGPRs), `GLOBAL_LOAD_TR6_B96` (16×32 of 6-bit → 3 VGPRs), `GLOBAL_LOAD_TR4_B64`
(16×32 of 4-bit → 2 VGPRs).

- *"**these load-transpose instructions are wave32-only**."*
- *"**If `EXEC==0`, the instruction acts like an `S_NOP`; otherwise these instructions require
  that EXEC be set to all ones, else the operation is undefined.** It's possible hardware may
  force EXEC to all ones for these instructions."*
- *"If an XNACK-retry occurs, this instruction **replays all lanes and ignores the XNACK-mask**."*
- *"**Misaligned loads are allowed but may result in lower performance.**"*
- Tracked with `LOADcnt`; *"All fields … identical to `GLOBAL_LOAD_B64` and `_B128`."*
- Row-major A-matrix address: `(col# + row# * K) * ElementSize`;
  column-major B-matrix: `(col# * N + row#) * ElementSize`.

> **VISUALLY INSPECTED (Batch 4, 2026-09-09) — flag cleared.** The lane→matrix-element diagrams
> occupy printed **196** (physical **205**) only; printed 195 and 197 carry the surrounding prose
> and tables. They were rendered at 300 dpi and the embedded figure raster was extracted at its
> native 2015×1027 and re-cropped at 600 dpi. **The figure carries ZERO text-layer content** — it
> is a pure raster, which is why no earlier text-based pass could see it. The mapping **is**
> faithfully reducible to text and is transcribed in §4.4 below, with the source's own
> elisions preserved as elisions. **No lane mapping is inferred without an explicit label.**

**⇒ The all-ones-EXEC requirement is a correctness trap**: a partially-divergent wave issuing a
load-transpose has **undefined** behaviour, not merely masked lanes.

### 4.4 Lane → matrix-element maps (SOURCE FACT — VISUALLY INSPECTED, printed 196 / physical 205)

Source framing, verbatim (printed 195): *"The diagrams below show which matrix element each of
the 32 lanes in a wave32 loads in a A-matrix. E.g. lane 0 loads 64 bits of contiguous memory and
stores it in the matrix: K=0, M=0..7. B-matrix loads are similar: one lane loads multiple
contiguous N-values along single K-dimension index."*

**Common structure of all four diagrams.** A 2-D grid: **K** on the horizontal axis (a labelled
header band), **M** on the vertical axis (`0`–`9`, `A`–`F` = 16 rows). Each cell region is
labelled with exactly one `Lane n`. Shading is **structural only** (pale-blue axis bars, cream
header bands); **no colour carries meaning**. For `TR16_B128` and `TR8_B64` the M axis is split
into **two half-blocks, M=0..7 and M=8..F**, so a lane covers 8 M-values at one K. For
`TR6_B96` and `TR4_B64` there is **no split**: a lane covers all 16 M-values at one K. That is
consistent with the bit budgets — 8×16b=128, 8×8b=64, 16×6b=96, 16×4b=64.

**`GLOBAL_LOAD_TR_B128` (= `GLOBAL_LOAD_TR16_B128`), K = 0..F, M split at 8** — every cell read:

| K | `0` | `1` | `2` | `3` | `4` | `5` | `6` | `7` | `8` | `9` | `A` | `B` | `C` | `D` | `E` | `F` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **M=0..7** | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 |
| **M=8..F** | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 24 | 25 | 26 | 27 | 28 | 29 | 30 | 31 |

Closed form (**derived**, checked against all 32 cells): `lane = (K mod 8) + 8·(M div 8) + 16·(K div 8)`.

**`GLOBAL_LOAD_TR_B64` (= `GLOBAL_LOAD_TR8_B64`), K = 0..F, M split at 8** — every cell read:

| K | `0` | `1` | `2` | `3` | `4` | `5` | `6` | `7` | `8` | `9` | `A` | `B` | `C` | `D` | `E` | `F` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **M=0..7** | 0 | 1 | 2 | 3 | 8 | 9 | 10 | 11 | 16 | 17 | 18 | 19 | 24 | 25 | 26 | 27 |
| **M=8..F** | 4 | 5 | 6 | 7 | 12 | 13 | 14 | 15 | 20 | 21 | 22 | 23 | 28 | 29 | 30 | 31 |

Closed form (**derived**, checked against all 32 cells): `lane = (K mod 4) + 4·(M div 8) + 8·(K div 4)`.

**`GLOBAL_LOAD_TR6_B96`, K = 0..1F, M = 0..F unsplit.** This diagram's header is **not
monotonic** — the K labels are printed in a permuted column order. Columns as printed, left to
right:

| K label | `0` | `1` | `2` | `3` | `8` | `9` | `A` | `B` | `10` | `11` | `12` | `13` | `18` | `19` | `1A` | `1B` | `4` | `5` | `6` | `7` | `C` | `D` | `E` | `F` | `…` | *(5 unlabelled)* | `1E` | `1F` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Lane | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 24 | 25–29 | 30 | 31 |

**`GLOBAL_LOAD_TR4_B64`, K = 0..1F, M = 0..F unsplit.** Header **is** monotonic:

| K label | `0`–`7` | `8`–`F` | `10`,`11`,`12` | `…` *(unlabelled)* | `1E` | `1F` |
|---|---|---|---|---|---|---|
| Lane | 0–7 | 16–23 | 8, 9, 10 | 11–15, then 24–29 | 30 | 31 |

> **Elision is in the SOURCE, not in this transcription.** Both 32-wide diagrams print a literal
> **`…`** and leave several K labels unprinted (`TR6_B96`: the labels over the Lane 24–29
> columns; `TR4_B64`: the labels over the Lane 11–29 columns). The **lane** label of every one of
> the 32 columns is printed and has been read. **No unprinted K label is published above as a
> source fact.**
>
> *Inference, labelled as such and not adopted as source:* the printed groups run in blocks of 4
> (`TR6_B96`) and 8 (`TR4_B64`), so the elided labels are almost certainly `14`–`17` and `1C`,`1D`
> for `TR6_B96`, and `13`–`1D` for `TR4_B64`. That completion is **consistent with the printed
> `1E`/`1F` endpoints** but is **not** stated by the source.

**Load-bearing consequence.** `TR6_B96` and `TR4_B64` do **not** share a lane→K mapping even
though they share the *same lane order* down the page (`0`–`7`, `16`–`23`, `8`–`15`, `24`–`31`).
**The printed labels alone settle this**, with no reliance on any elided label: `TR4_B64`
advances in **blocks of 8** (`K=0..7→lane 0..7`, then `K=8..F→lane 16..23`, then
`K=10,11,12→lane 8,9,10`), whereas `TR6_B96` advances in **blocks of 4**
(`K=0..3→lane 0..3`, then `K=8,9,A,B→lane 4..7`, then `K=10..13→lane 16..19`). The two headers
therefore assign a **different K to the same lane** — e.g. **lane 4** is `K=4` under `TR4_B64`
but `K=8` under `TR6_B96`, and **lane 16** is `K=8` under `TR4_B64` but `K=10` under `TR6_B96`.
**Do not reuse one instruction's swizzle for the other.**

*(The tidier block statements `K=10..17→lane 8..15` and `K=18..1F→lane 24..31` for `TR4_B64`
follow **only** from the labelled inference above — `13`–`1D` are elided in the source — and are
therefore **not** asserted here as source facts.)*

*Basis: image inspection of the rendered/extracted figure, not reproduction of the original
vector source. Images:
`tasks/visual-verification-followup-opus/images/spg_printed196_phys205.png`,
`…_fig_xref824.png`, `…_crop_{A_TR16_B128,B_TR8_B64,B2_TR8_B64_left,C_TR6_B96,C2_TR6_B96_left,D_TR4_B64,D2_TR4_B64_left}.png`.*

---

## 5. Async vs TDM — structural comparison (SOURCE FACT)

| Aspect | `GLOBAL_*_ASYNC_*_LDS` | TDM `TENSOR_*` |
|--------|------------------------|----------------|
| Address source | **VGPR per lane** (+ optional SGPR base) | **Uniform SGPR D#** (2 groups ≤2D, 4 groups ≤5D) |
| VGPRs used | address only (no data) | **none at all** |
| EXEC | **applies** (per-lane loop) | **ignored** — issued even at `EXEC==0`, never skipped |
| Shape | flat per-lane chunks B8/B32/B64/B128 | structured 1–5D tile with strides, padding, gather, iteration |
| Counter | `ASYNCcnt` / `S_WAIT_ASYNCCNT` | `TENSORcnt` / `S_WAIT_TENSORCNT` |
| Uses `XCNT`? | **yes** (normal VMEM) | **NO** — §4.10.1 |
| In-flight limit | `ASYNCcnt` = 63 | 3/wave + 6/SIMD **to XACK**; 63 **to completion** |
| Direct-copy rule | per-lane, ≥128 B aligned chunks across all lanes | first tile dim **=128 B or ≥256 B** (+3 more conditions) |
| Multicast outside a cluster | ISA `CLUSTER_LOAD_*` **downgrades safely** | **hang / data corruption** on MI450/MI430 |
| Clause | permitted | **"Tensor instructions may not occur in a clause"** |
| LDS write order | **may be out of order** | tensor_done is once per instruction |
| Underlying ops | — | *"TDM breaks down tensor load/store into a series of `GLOBAL_LOAD_ASYNC_TO_LDS`, `CLUSTER_LOAD_ASYNC` or `GLOBAL_STORE_ASYNC_FROM_LDS` **behind the scenes**"* (§4.10.1, printed 199) |

> The last row is important: **TDM is a descriptor-driven front end over the same async
> back-end.** That explains why the *back-end* cache-bypass behaviour is shared while the
> *front-end* compliance rules differ. This matches `mi400-corrections-ledger`
> ("backend cache-bypass shared but NOT identical front-end").

---

## 6. Bottleneck symptoms

| Symptom | Mechanism | Section |
|---------|-----------|---------|
| Async copy at ~half expected lane rate | **16 threads/cycle/SIMD-pair** ceiling | §5.7.7 |
| Multicast amplification plateaus around 5× | **GL1 merges at most 5 requests** | §4.9.8 |
| Some cluster workgroups miss the broadcast | timeout elapsed before all requested; they get a **separate** broadcast | §4.9.8 |
| Multicast returns individually, no merge | waves used **different M0 values** | §4.9.8 |
| WGP$ hit rate collapses under multicast | **multicast force-misses WGP$ regardless of SCOPE/TH** | §4.9.8 |
| Direct copy not engaging despite correct alignment | outstanding direct-copy limit in WGP$ | §4.9.9.1 |
| TDM direct copy not engaging | first tile dim in the **129–255 B dead zone**, or padding not 128 B granular | §4.10.2 |
| Two async loads to overlapping LDS give wrong data | **async LDS writes may land out of order** | §4.9.9 |
| Async data silently missing | **LDS address out of range ⇒ write dropped**, no fault | §3.3.3 |
| Host reports a translation fault from prefetch | prefetch issues a **standard UTC request**; failures are reported | §4.9.6 |
| Prefetch appears to do nothing | SCOPE 1/2/3 **do not prefetch into WGP$** | §4.9.6 |
| Load-transpose returns garbage in divergent code | **EXEC must be all ones or behaviour is undefined** | §4.9.10 |
| Block load/store data not compacted in memory | `IOFFSET` advances for **skipped** VGPRs too | §4.9.7 |
| **Hang or corruption using TDM multicast** | **`workgroup_mask` ≠ 0 outside a cluster — no downgrade logic on MI450/MI430** | §4.10 |

---

## 7. Relevant existing PMC coverage IDs

**All `binding_status: unbound`; `event_name`/`selector`/`raw_units`/`normalization`/`aggregation_scope` = `null`.**

| Concern | Coverage record ID | Block |
|---------|-------------------|-------|
| Async bandwidth at the addresser | `MI400_ADDRESSER_ASYNC_BW` | MI400-GL0-UTCL0 |
| TDM instruction activity | `MI400_ADDRESSER_TENSOR_INSTR` | MI400-GL0-UTCL0 |
| **Multicast timeout** | `MI400_GL1C_MULTICAST_TIMEOUT` | MI400-GL1C |
| **Multicast late arrival** | `MI400_GL1C_MULTICAST_LATE_ARRIVAL` | MI400-GL1C |
| **Multicast bandwidth** | `MI400_GL1C_MULTICAST_BW` | MI400-GL1C |
| Unicast utilization / bandwidth / buffer exhaustion | `MI400_GL1C_UNICAST_UTIL`, `MI400_GL1C_UNICAST_BW`, `MI400_GL1C_UNICAST_OUT_OF_BUF` | MI400-GL1C |
| GL1A arbitration | `MI400_GL1A_ARB_UTIL`, `MI400_GL1A_ARB_LATENCY`, `MI400_GL1A_ARB_STALL` | MI400-GL1A |
| WGP$/GL0 hit-miss and capacity stall (direct-copy bypass effects) | `MI400_GL0_HIT_MISS`, `MI400_GL0_CAPACITY_STALL`, `MI400_GL0_UTIL` | MI400-GL0-UTCL0 |
| GL0→GL1 bandwidth/stall | `MI400_GL0_GL1_BW`, `MI400_GL0_GL1_STALL` | MI400-GL0-UTCL0 |
| LDS bandwidth (async landing) | `MI400_LDS_BW` | MI400-GL0-UTCL0 |
| Translation behind prefetch/XCNT | `MI400_UTCL0_HIT_MISS`, `MI400_UTCL0_UTCL1_LATENCY` | MI400-GL0-UTCL0 |
| GL2 side | `MI400_GL2C_HIT_MISS`, `MI400_GL2C_UTIL` | MI400-GL2C |

**Diagnostic fit**: `MI400_GL1C_MULTICAST_TIMEOUT` and `MI400_GL1C_MULTICAST_LATE_ARRIVAL` map
directly onto §3's timeout behaviour — the source says *"there is no notification that a timeout
has occurred"* to the **shader**, but the GL1C block has coverage families for it. That makes
these two the highest-value families on this page.

> **All are unbound**: `pmc_plan.py` will return `refused_configs: true`. **No new PMC record was
> created and no binding was derived from any opcode name here.**
> Note GL1C's register budget is **4 total** (not 4 unicast + 4 multicast — ledger item 7),
> while 6 coverage records exist for the block ⇒ **they cannot all be collected in one pass**,
> and a family is not guaranteed to cost exactly one register.

---

## 8. Diagnostic hypotheses and controlled experiments

**None executed. No GPU access. No measured value on this page.**

### H1 — "Multicast amplification saturates at 5×"
- **Prediction**: GL2-side request count for a broadcast to *k* workgroups falls as `ceil(k/5)`,
  not as 1, so effective amplification plateaus at 5 and steps at k = 5, 10, 15.
- **Experiment (design only)**: cluster of 16 workgroups; sweep the M0 mask population
  k = 1…16 with identical addresses and identical M0 across requesters.
- **Compare**: `MI400_GL1C_MULTICAST_BW` vs `MI400_GL2C_HIT_MISS` request counts; look for the
  step at multiples of 5.
- **Falsifier**: smooth 1/k scaling ⇒ the merge width is not 5 in this configuration.
- **Value**: directly sizes GEMM cluster tiling.

### H2 — "Early timeout trades amplification for latency"
- **Prediction**: `M0[16]=1` reduces requester wait time but increases GL2 request count
  (later waves generate a second request).
- **Experiment (design only)**: deliberately skew workgroup arrival times; A/B `M0[16]`.
- **Compare**: `MI400_GL1C_MULTICAST_TIMEOUT`, `MI400_GL1C_MULTICAST_LATE_ARRIVAL`,
  `MI400_GL2C_HIT_MISS`.
- **Value**: the source gives no guidance on when early timeout is preferable; this would
  produce it. Result is `experimental`, not `source-reported`.

### H3 — "The TDM 129–255 B first-dimension dead zone is real"
- **Prediction**: TDM tiles with first dimension 128 B and 256 B take the direct-copy path,
  while 192 B does not — showing a **non-monotonic** WGP$ disturbance as the dimension grows.
- **Experiment (design only)**: sweep first tile dimension over {64, 128, 160, 192, 224, 256,
  320} bytes at fixed total tile bytes; hold global alignment ≥128 B and LDS alignment ≥4 B.
- **Compare**: `MI400_GL0_HIT_MISS` / `MI400_GL0_CAPACITY_STALL` for a resident victim working
  set — direct copy should **not** disturb WGP$.
- **Falsifier**: monotonic behaviour ⇒ the "128 B or ≥256 B" reading is wrong.
- **Value**: this is the most testable of the corrections-ledger claims, and a clean result
  would raise ledger item 2 from `source-reported` to `cross-checked`/`experimental`.
- **Confounder to control**: §4.9.9.1's outstanding-direct-copy limit can suppress the path
  independently of shape — keep the number of concurrent copies low.

### H4 — "Async is capped at 16 threads/cycle/SIMD-pair"
- **Prediction**: `GLOBAL_LOAD_ASYNC_TO_LDS_B32` achieves at most ~half the per-lane rate of
  `GLOBAL_LOAD_B32` + `DS_STORE_B32` in the bus-limited regime, even though it uses fewer
  instructions and no data VGPRs.
- **Experiment (design only)**: matched-footprint A/B with L2-resident data.
- **Compare**: `MI400_ADDRESSER_ASYNC_BW`, `MI400_SQ_SP_GL0_BUS_UTIL`, `MI400_LDS_BW`.
- **Value**: determines whether async is a bandwidth win or only a VGPR-pressure/occupancy win.

### H5 — "Multicast force-misses WGP$"
- **Prediction**: repeated `CLUSTER_LOAD_*` of the same address shows **no** WGP$ hit-rate
  benefit across iterations, unlike `GLOBAL_LOAD_*`.
- **Experiment (design only)**: A/B repeated cluster vs global loads of a small resident buffer.
- **Compare**: `MI400_GL0_HIT_MISS`.
- **Basis**: §4.9.8 states it directly. **Confirmation** experiment.

### H6 — TDM non-cluster hazard
- **DO NOT RUN.** §4.10 states this *"may cause a hang or data corruption"* on MI450/MI430.
  The correct action is a **static guard** (assert `IB_STS2.clusterID >= 1`, or ensure
  `D#.workgroup_mask == 0` whenever the dispatch declares no cluster), not an experiment.

---

## 9. Applicability

| Aspect | MI450 / XCD-ML | MI430 / XCD-HPC | Stepping |
|--------|----------------|-----------------|----------|
| Async load/store instructions | "MI400 adds" — applies | applies | **unknown** |
| Async 16 threads/cycle/SIMD-pair | not chip-split | same | unknown |
| Direct-copy conditions (both rules) | applies | applies | unknown |
| `CLUSTER_LOAD_*` safe downgrade | applies | applies | unknown |
| **TDM multicast outside a cluster** | **HAZARD — downgrade logic NOT implemented** | **HAZARD — same** | *"Arcadia may fix this GL1…TBD"* ⇒ **stepping-specific, unfixed on both** |
| GL1 5-request merge cap | *"MI400's GL1"* — family-wide | family-wide | unknown |
| Prefetch SCOPE semantics | applies | applies | unknown |
| Block VGPR load/store | applies | applies | unknown |
| Load-transpose (`TR16/TR8/TR6/TR4`) | *"**MI450** has instructions that simplify loading of 16×16 matrix tiles"* — **stated for MI450** | **not separately stated** | unknown |
| Load-transpose wave32-only | applies (MI400 is wave32-only) | applies | — |

---

## 10. Evidence classification

| Class | Content |
|-------|---------|
| **Source fact** | §§1–5, all quoted with page citations |
| **IMAGE-VERIFIED** | §2.2 TDM direct-copy conditions (printed 202); §4.4-related `atomic_barrier_enable` context (printed 202); **§4.4 (this page) lane→matrix-element maps, all four diagrams, all 128 lane cells (printed 196 / physical 205, Batch 4)** |
| **Inference (labelled)** | §3.1 "16-workgroup cluster cannot get 16×"; §4.2 counter-pressure benefit of block transfers; §5 "descriptor front end over the async back end" (supported by the §4.10.1 decomposition quote) |
| **Example code** | §1.1 addressing pseudocode — **quoted verbatim from the source**, not written here, not run |
| **Measurement** | **none** |
| **Visual-review pending** | **NONE remaining.** The lane→matrix-element diagrams were **VISUALLY INSPECTED in Batch 4** and are now transcribed in **§4.4**; the only content still withheld is the handful of **K labels the source itself elides** behind a literal `…` (the lane label of all 32 columns is printed and published). |

---

## 11. Confidence

`source-reported`. Single source. The TDM direct-copy conditions and the §4.10 non-cluster
hazard were **IMAGE-VERIFIED** in this pass. Not `cross-checked` — the GL1 5-way merge figure
is corroborated only by the existing private `mi400-pattern-multicast` page, which derives from
the same document family.

---

## 12. Unresolved questions

1. **Which TCP/GL1 client port TDM uses is not specified** — carried forward from
   `mi400-tdm-sync`. Unresolved after reading §4.9–4.10 in full.
2. **What the "configurable timeout" value is** for multicast, and where it is configured — the
   source says *"a configurable timeout"* and names `TDM_CONTROL` for TDM arbitration, but gives
   no field.
3. Whether the GL1 5-request merge width applies to `CLUSTER_LOAD_ASYNC_TO_LDS` identically to
   `CLUSTER_LOAD` — the note is attached to §4.9.8 generally.
4. **The exact number of outstanding direct copies** the WGP$ supports — stated as a limit,
   never quantified. Blocks any prediction of when direct copy is suppressed.
5. Whether `SCOPE` / `TH` (temporal hint) affect the async **direct-copy** decision — §4.9.9
   lists both fields but §4.9.9.1 discusses only alignment. Multicast explicitly overrides both;
   async is silent.
6. Load-transpose lane→element mapping is **diagram-only** (printed 195–197). Pending.
7. Whether Arcadia fixes the TDM non-cluster downgrade — source says *"may fix this GL1…TBD"*.
8. `TDM_CONTROL` register fields are named but not enumerated (§4.10.1, printed 199).
