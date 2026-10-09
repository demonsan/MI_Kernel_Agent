---
{
  "id": "mi400-occupancy-resources",
  "title": "Residency Resources — SGPR, VGPR, LDS, Workgroups, Clusters and Barriers",
  "type": "hardware",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "occupancy",
    "residency",
    "vgpr",
    "sgpr",
    "lds",
    "waveslot",
    "workgroup",
    "cluster",
    "barrier",
    "granularity",
    "allocation",
    "wgp",
    "partition",
    "banks"
  ],
  "ip_blocks": [
    "SPI",
    "SQ",
    "LDS",
    "TCP",
    "WGP"
  ],
  "sources": [
    "spg-mi400"
  ],
  "related": [
    "spg-performance-index",
    "mi400-pattern-occupancy",
    "mi400-lds-gl0",
    "mi400-pattern-lds-conflicts",
    "mi400-cpc-spi",
    "mi400-instruction-throughput",
    "mi400-instruction-latency",
    "mi400-memory-ordering-barriers",
    "mi400-gpr-banking",
    "mi400-corrections-ledger",
    "mi400-pmc-records",
    "mi400-scalar-pipeline",
    "mi400-ecc-reliability",
    "mi400-technique-pmc-strategy",
    "mi400-tdm-programming",
    "mi400-attribution-rules",
    "mi400-event-accum-prev-level"
  ]
}
---

# Residency Resources — SGPR, VGPR, LDS, Workgroups, Clusters and Barriers

## Subject and IPs

The finite per-WGP resources that determine how many waves and workgroups are simultaneously
resident, and therefore how much independent work exists to hide the latencies in
`mi400-instruction-latency`.
**IPs**: SPI (allocation and wave creation), SQ (wave slots), LDS/TCP (shared WGP SRAM), WGP.

Primary sections: **§2.2–2.3 printed 23–25 (physical 32–34)**, **§3.3 printed 30–37
(physical 39–46)**, **§4.7.1 printed 160 (physical 169)**, **§5.7.3 printed 232 (physical 241)**.

---

## 1. SGPRs — fixed, NOT an occupancy lever (SOURCE FACT)

§3.3.1.1, printed 30 (physical 39).

> *"**Every wave is allocated a fixed number of SGPRs**"*:

| Item | Count |
|------|-------|
| Normal SGPRs | **106** (`S0`–`S105`) |
| `VCC_HI`, `VCC_LO` | 2 (stored in SGPRs 106 and 107) |
| Trap-temporary SGPRs (`TTMP0`–`TTMP15`) | **16** |
| Unusable RAM locations (hidden behind NULL, M0, EXEC_LO, EXEC_HI) | 4 — indices 124 (Dynamic VGPR table lo), 125 (hi), 126 (`SCRATCH_BASE_LO`), 127 (`SCRATCH_BASE_HI`) |

> *"Physically SGPRs are allocated by: **128 × WaveID**, and do not wrap around the SGPR ram."*

**⇒ SGPR count is FIXED per wave (106 + 16 TTMP). Reducing scalar register usage does NOT
increase occupancy on MI400.** This is a change in mental model from architectures where SGPR
pressure is an occupancy term. Confirmed by §3.1 Table 10 (printed 27): *"All waves are
allocated 106 SGPRs + 16 TTMPs."*

**Alignment constraints** (§3.3.1.2, printed 31) — correctness, affects codegen not occupancy:
even-alignment for any 64-bit data (including PC); quad-alignment for >64-bit operands and for
the data SGPR when a scalar memory op handles >2 DWORDs. *"It is illegal to use mis-aligned
source or destination SGPRs for data larger than 32 bits and results are unpredictable."*

---

## 2. VGPRs — the primary occupancy lever (SOURCE FACT)

§3.3.2.1, printed 32–33 (physical 41–42).

| Property | Value | Unit |
|----------|-------|------|
| **Allocation granularity (wave32)** | **16 VGPRs** = 16 × 32 = **512 DWORDs** | VGPRs per block |
| Maximum per wave (compute, wave32) | **1024** | VGPRs |
| Maximum per wave (graphics) | 256 | VGPRs |
| Maximum per wave (Dynamic-VGPR mode) | **256** | VGPRs |
| **MI450 physical pool** | **1024 VGPRs per SIMD** | |
| **SPI allocation pool** | **64 blocks** | blocks per SIMD |
| Block size, 1024-VGPR chip | **16** wave32 VGPRs | |
| Block size, 1536-VGPR chip | 24 wave32 VGPRs | |
| Minimum | *"A wave may **not** be created with zero VGPRs."* | |

> *"SPI allocates VGPRs out of a pool of **64 blocks**, where 1 block is 16 wave32 vgprs …
> for a 1024-vgpr chip, or 12/24 vgprs respectively for a 1536 VGPR chip."*
> — §3.3.2.1, printed 33

### 2.1 The occupancy arithmetic (SOURCE FACT + labelled inference)

**Source facts**: 64 blocks per SIMD; 16 VGPRs per block on a 1024-VGPR chip; MI450 has 1024
VGPRs/SIMD. 64 × 16 = 1024 ✔ — the pool is exactly the physical file.

**Inference (labelled)**: waves per SIMD is bounded by
`floor(64 / ceil(VGPRs_used / 16))`.

| VGPRs used | Blocks | **Waves/SIMD (inferred bound)** |
|-----------|--------|-------------------------------|
| ≤ 16 | 1 | 64 |
| 32 | 2 | 32 |
| 64 | 4 | 16 |
| 96 | 6 | 10 |
| 128 | 8 | 8 |
| 168 → 176 | 11 | 5 |
| 256 | 16 | 4 |
| 512 | 32 | 2 |
| 1024 | 64 | 1 |

> **⚠ This table is an INFERENCE from the block arithmetic, NOT a source-stated occupancy
> table.** The **hard wave-slot limit per SIMD is not unambiguously stated in the SPG**: §5.2.3
> says `wave_slot_number` is *"a constant **0..9**"* while the adjacent pseudocode loops
> *"For waves N = **0..15**"* (**C2**). If the true slot limit is 10 or 16, then every row above
> with a value >10 (or >16) is **capped by the slot limit, not by VGPRs**.
> **Do not quote the ≤16-VGPR row as "64 waves/SIMD".**
>
> The safe, source-supported statements are:
> (a) VGPR allocation is in **16-VGPR blocks** out of **64 blocks**;
> (b) crossing a 16-VGPR boundary costs a whole block;
> (c) the **relevant tuning target from §5.7.5.1 is 5 waves/SIMD** to saturate a dependent
> `V_FMA_F32` chain — which needs ≤ 12 blocks ≈ **≤192 VGPRs**, comfortably within both
> candidate slot limits.

The source gives a worked example of granularity waste (for the 1536-VGPR variant):
*"allocating 256 VGPRs to a wave64 requires 22 blocks, that allocates 22×12=264 VGPRs to the
wave (**8 VGPRs are wasted**) … you **cannot allocate 3 wave64's with 256 VGPRs each** (that
would require 2×22=66 blocks, but has only 64)."*
**⇒ The block granularity can waste an entire block-worth of registers and silently cost a
whole wave of occupancy.** Round VGPR usage down to a multiple of 16.

### 2.2 Addressing beyond 256 VGPRs (SOURCE FACT)

§3.3.2.3, printed 34–35 (physical 43–44).
Compute wave32 may have up to 1024 VGPRs; instructions directly address `V0`–`V255`; VGPRs
256–1023 are reached through VGPR-MSB indexing. *"This replaces MI300's `ACCUM_OFFSET` and
`ACCUM` VGPRs."*

8 MODE bits (`MODE.DST, SRC0, SRC1, SRC2`) supply the address MSBs:
`logicalVgprAddr[9:0] = { MSBs[1:0], ISA[7:0] }`
`00`→V0–255, `01`→V256–511, `10`→V512–767, `11`→V768–1023.

- Set via `S_SET_VGPR_MSB` (SOPP) or `S_SETREG_B32 MODE`.
- **Performance note (SOURCE FACT)**: *"`S_SETREG_B32 MODE` incurs **extra delay** but
  `S_SET_VGPR_MSB` does **not**."* `S_SET_VGPR_MSB` also **co-issues** with a preceding
  SALU/VALU (§5.3.3) — except during xnack-replay (`FXPTR!=0`).
- *"Does **not** work with Dynamic VGPR Allocation (which is limited to 256 VGPRs per wave)."*
- `V_WMMA_LD_SCALE` **ignores** VGPR-MSB and acts as if zero.
- Hazard: *"`S_SETREG` to `MODE` followed immediately by `S_SET_VGPR_MSB`: may get incorrect
  result due to co-executing both. Insert an `S_NOP` or any other instruction in between."*
  (§4.3.7.3, printed 90)

> **`visual-review` flag CLEARED — the `VGPR_OFF` encoding matrix is RESOLVED and PUBLISHED.**
> The former note here read *"`visual-review: pending` — the `VGPR_OFF` encoding matrix
> (printed 35) has 7 columns with ambiguous blanks and is **not reproduced here**"*.
> **That obligation was discharged in Batch 3**: the matrix was image-verified and
> transcribed, and **all 70 cells are IMAGE-VERIFIED** — no ambiguous blanks remain.
>
> **→ See `mi400-gpr-banking` §14 for the full `VGPR_OFF` matrix**, together with §14.1's
> constraint that `VADDR3-4` / `RSRC` operands are **VGPRs 0-255 only** — the reason a kernel
> using more than 256 VGPRs can break TDM or buffer operations. `mi400-gpr-banking` also
> carries the §1.5.1 8-RAM view, the VOPD bank rules and the 4-vs-8-bank reconciliation.
>
> It is deliberately **not duplicated here**: this page owns the *capacity and residency*
> budgets; `mi400-gpr-banking` owns the *encoding and banking* detail.

### 2.3 Voluntary VGPR deallocation (SOURCE FACT — an occupancy technique)

§3.3.2.1, printed 32:
> *"A wave may **voluntarily deallocate all of its VGPRs** via `S_SENDMSG`. Once this is done,
> the wave may **not reallocate** them and the **only valid action is to terminate** the wave.
> This can be useful if a wave has issued stores to memory and is waiting for the write-confirms
> before terminating. **Releasing the VGPRs while waiting may allow a new wave to allocate them
> and start earlier.**"*

**Performance meaning**: given a store commit latency of ~**300 cycles**
(`mi400-instruction-latency` §2.4), a wave that ends with stores can hold a full VGPR
allocation hostage for ~300 cycles. Deallocating first converts that dead time into occupancy
for the next wave. This is the source's own stated rationale.

Interaction: §3.2.2.1 notes LDS instructions *"[are] skipped if wave has deallocated all VGPRs,
but [are] not skipped in the 'vmid-reset' cleanup sequence."*

---

## 3. LDS — two DIFFERENT granularities (SOURCE FACT — do not conflate)

§3.3.4, printed 36 (physical 45); corroborated by §4.7.1, printed 160 (physical 169) and
§2.2, printed 24 (physical 33).

| Quantity | Value | Which granularity |
|----------|-------|-------------------|
| **Per-workgroup/wave LDS allocation block** | **2048 bytes (2 KB)** | **allocation** |
| LDS + WGP$ combined physical SRAM | **384 kB** | pool |
| **LDS ↔ WGP$ partition chunk** | **64 kB** | **partition** |
| LDS range | **0 – 320 kB** | |
| WGP$ minimum | **≥ 64 kB** (*"at least one segment must be WGP$"*) | |
| Mode | **MI400 operates only in WGP-mode** — LDS space shared by all 4 SIMDs | |

> *"A wave, or a work-group of waves, may have **0kB - 320kB** of LDS space allocated to it,
> **limited by the current WGP-cache vs LDS space partitioning**. **LDS space is allocated in
> blocks of 2048 bytes.** LDS and WGP$ cache share a common memory space of **384kB** and can be
> partitioned in **chunks of 64kB**, with WGP$ **not being smaller than 64kB**. Every SIMD in
> the WGP can access both LDS and WGP$. **MI400 operates only in WGP-mode.**"* — §3.3.4, printed 36

**⇒ These are two different things and must never be merged:**
- **2 KB** is the granularity at which a *workgroup's* LDS request is rounded up.
- **64 KB** is the granularity at which the *WGP SRAM pool* is split between LDS and WGP$.
- A workgroup asking for 2050 bytes consumes 4 KB (2 blocks). A partition change moves 64 KB.

> **Versioned conflict retained**: Perfmon P10 states LDS granularity **1 KB**; SPG §3.3.4
> states **2 KB**. See `mi400-corrections-ledger` item 5. Prefer SPG for MI450-B0.

> **Fixed example cache sizes are NOT universal**: the GLXSS-derived "WGP$ = 256 KB" figure is
> **one partition point** of the 384 kB pool (256 kB WGP$ + 128 kB LDS), not a fixed capacity.
> See `mi400-corrections-ledger` item 12.

### 3.1 LDS physical structure — NEW in this pass (SOURCE FACT)

§4.7.1, printed 160 (physical 169), verbatim:

> *"The LDS is split into **64 banks, each of which is 4-bytes wide**. Internally, LDS is
> divided into 64 banks of 32-bits wide (**64 SRAMs of 256 × 32**). There are **6 rows** of
> these sets of 64 SRAMS, called '**segments**' … for a total of 384kB. The segments are
> allocated to serve either as WGP-cache or as LDS (**at least one segment must be WGP$**), but
> it's possible that **none are LDS**).
> `ADDR[18:0]` is split up as: `{ Segment[2:0], SRAM_address[7:0], Bank[5:0], ByteInBank[1:0] }`"*

Consistency check: 6 segments × 64 banks × 256 entries × 4 B = **393,216 B = 384 kB** ✔.
And 384 kB / 6 segments = **64 kB per segment** — which is exactly the stated partition chunk.
**⇒ The 64 kB partition granularity IS the segment size.** (Labelled inference, but the
arithmetic closes exactly and both figures are source-stated.)

**Bank-conflict rule derived from the address split (labelled inference, arithmetic-exact):**
`Bank = ADDR[7:2]`. Therefore:
- Consecutive DWORDs map to **consecutive banks** — a stride-4 B access across 32 lanes is
  conflict-free (uses banks 0–31 of 64).
- Bank index repeats every **256 bytes** (64 banks × 4 B). A stride of 256 B places **all lanes
  in the same bank** — worst case.
- Padding by 4 B (one bank) per row is the classic fix; the TDM `pad_amount`/`pad_interval`
  fields exist precisely for this (see `mi400-tdm-programming`).

See `mi400-pattern-lds-conflicts` for the pattern treatment.

**Bank conflict cost** (§4.7, printed 160): *"If … more than one access attempt is made to the
same bank at the same time, a bank conflict occurs. In this case, for indexed and atomic
operations, the hardware is designed to prevent the attempted concurrent accesses to the same
bank by **turning them into serial accesses**."*

### 3.2 LDS out-of-range behaviour (SOURCE FACT — correctness)

§3.3.4.1, printed 36–37 (physical 45–46):
- Loads out of range **return zero**, checked per DWORD.
- Stores: in-range bytes written, out-of-range bytes **discarded**.
- Bounds checked at **byte** granularity in UNALIGNED mode, **DWORD** granularity in DWORD mode.
- 32-bit atomics must be 4-byte aligned; 64-bit atomics 8-byte, else **MEMVIOL**.
- MEMVIOL reported only if `SQ_DEBUG.ADDR_OUT_OF_RANGE_REPORTING==1`.
- *"Async load to LDS: if the LDS address is out-of-range of the LDS space allocated to this
  wave or workgroup, **the write to LDS is dropped**."* (§3.3.3, printed 36)

---

## 4. Workgroups and the WGP (SOURCE FACT)

§2.2, printed 23–24 (physical 32–33).

| Limit | Value |
|-------|-------|
| Work-groups per WGP | **up to 32** |
| Work-items per work-group | **maximum 1024** |
| LDS per work-group | up to **320 kB** (partition-limited) |
| SIMDs per WGP | 4 (SIMD32) |

> *"Waves in a work-group are all issued to the **same WGP** but can run on **any of the 4
> SIMD32s** and can share data through LDS."*
>
> **Important exemption, verbatim**: *"**Work-groups consisting of a single wave do not count
> against the limit of 32. They do not allocate a barrier resource, and barrier ops are treated
> as `S_NOP`.**"*

**⇒ Single-wave workgroups are free with respect to both the 32-workgroup limit and the barrier
pool.** For kernels that do not need intra-group sharing, declaring a 1-wave (32-work-item)
workgroup removes two occupancy constraints at once. **Inference**: this makes 32-thread
blocks structurally cheaper than 64-thread blocks on MI400 in ways not captured by VGPR/LDS
accounting alone.

---

## 5. Workgroup clusters (SOURCE FACT)

§2.3, printed 24–25 (physical 33–34).

| Property | Value |
|----------|-------|
| Workgroups per cluster | **up to 16** |
| Placement | *"scheduled on the **same shader engine**"*; **each workgroup in a cluster runs on a separate WGP** |
| Dimensionality | 1D, 2D or 3D |
| Uniformity | *"Each workgroup in a cluster is the **same size**, and each cluster in the dispatch is the **same size**."* |
| Co-tenancy | *"WGP's may simultaneously host **multiple workgroups — each from a different cluster**."* |
| Hierarchy | Grid → Cluster → Workgroup → Wave → Work-item |
| Synchronization | *"a single **cluster-wide split-barrier** (signal + arrive)"*, plus another shared cluster-wide barrier for trap synchronization |

> *"**Clusters of a single workgroup are not considered a cluster.** Waves are identified as
> being part of a cluster based on **`ClusterID==0` (not in cluster) or `>=1` (in cluster)**.
> When not in a cluster, cluster-barrier instructions (including the message) are **disabled
> (become NOP)**."*

### 5.1 Cluster state visible to the wave (SOURCE FACT)

| State | Location | Meaning |
|-------|----------|---------|
| `WG_in_Cluster[3:0]` | wave state (`IB_STS2`) | Logical workgroup ID 0..(N−1). **Persists across context-switch.** |
| `Cluster_ID[3:0]` | wave state (`IB_STS2`) | Physical cluster ID; 0 = not in cluster; 1–15 = cluster 1–15. **Not CWSR invariant.** |
| Cluster ID Z[15:0] | `TTMP7[31:16]` | cluster position in grid, Z, in units of workgroup-size-Z |
| Cluster ID Y[15:0] | `TTMP7[15:0]` | Y |
| Cluster ID X[31:0] | `TTMP9[31:0]` | X |
| `flat_NWG[3:0]` | `TTMP6[27:24]` | flat number of workgroups in cluster, **minus 1** |
| `nwg_z/y/x[3:0]` | `TTMP6[23:20]/[19:16]/[15:12]` | workgroups in cluster per dimension, **minus 1** |
| `wg_z/y/x[3:0]` | `TTMP6[11:8]/[7:4]/[3:0]` | position in cluster per dimension |

Readable via `IB_STS2.clusterID` and `IB_STS2.wg_in_cluster`; both initialized to zero
(non-cluster) or with cluster status at wave start.

> **HAZARD — see `mi400-async-multicast-paths` §D1**: TDM cluster loads used **outside** a
> cluster *"may cause a hang or data corruption"* on MI450/MI430 because the downgrade logic
> was not implemented. ISA `CLUSTER_LOAD_*` **does** downgrade safely. **Different behaviours —
> do not merge.**

---

## 6. Barriers as a residency resource (SOURCE FACT)

§4.3.6.2–4.3.6.3, printed 76 (physical 85).

| Resource | Value |
|----------|-------|
| **Named barriers per work-group** | up to **16** (allocated at dispatch time) |
| **Named barrier pool per WGP** | **64** |
| Work-group barrier | 1 implicit (Bar# −1) |
| Work-group trap barrier | Bar# −2 |
| Cluster user barrier | Bar# −3 |
| Cluster trap barrier | Bar# −4 |
| Named Barrier Null | Bar# 0 |
| Work-group named barriers | Bar# **1–16** |

> *"Dispatches declare how many named barriers a work-group needs, and they are allocated out
> of a **pool of 64 per WGP**."*
> *"`NumNamedBars` … 0..16. Attempting to use named barriers **not allocated** to this wave
> results in **`S_NOP` behavior**."*
> Named barriers support a declared **member count** — e.g. a 16-wave workgroup may have the
> primary barrier requiring 16 signals plus others completing at 4 or 7 signals.

**⇒ Named barriers are a per-WGP pool of 64.** A kernel declaring many named barriers per
workgroup directly reduces how many workgroups fit per WGP: `≤ floor(64 / NumNamedBars)`
workgroups from barrier pressure alone (**inference** from the stated pool and per-WG limit).
Single-wave workgroups allocate **no** barrier resource (§4).

Barrier **cost** (not capacity) is in `mi400-instruction-latency` §2.4: workgroup ~11 cycles,
cluster ~30–81.

---

## 7. Wave creation and completion rates (SOURCE FACT)

§5.7.3, printed 232 (physical 241). *"This is controlled by SPI but is listed here for
completeness."*

| Rate | Value |
|------|-------|
| Wave creation | **at most 1 wave per cycle per Shader Engine** |
| Workgroup creation | **1 workgroup per 2 cycles** |
| VGPR init writes | 2 sets/cycle (32 bits × 32 lanes) to each of one "left" and one "right" SIMD per SE |
| SGPR init writes | 2 sets/cycle (32 bits × 8 values) to each of one "left" and one "right" SIMD per SE |
| Parameter-cache → LDS | 768 bits/cycle to one LDS (pixel parameter init) |
| Wave termination | **at most 1 wave may end per cycle per SE** (recorded by SPI) |
| Message-bus tuning | *"up to about **70%** of this rate for 1-SA configs, and about **92%** for 2-SA configs"* |

**⇒ Very short kernels are launch-rate bound, not execution bound**: at 1 wave/cycle/SE and
1 WG/2 cycles, filling a large machine takes thousands of cycles before any steady state
exists. Also note the **termination** side is equally limited (1/cycle/SE) and is
message-bus-constrained to ~70–92% of that. Compare §5.7.8's *"54 wave-done messages out of
every 64 cycles"* (= 84%) in `mi400-instruction-throughput` §7.

---

## 8. Bottleneck symptoms

| Symptom | Mechanism | Section |
|---------|-----------|---------|
| Reducing scalar register usage does not improve occupancy | **SGPRs are fixed at 106+16** | §3.3.1.1 |
| Occupancy drops a whole wave for +1 VGPR | **16-VGPR block granularity** | §3.3.2.1 |
| Occupancy lower than VGPR math predicts | wave-slot limit (**C2: 10 or 16, unresolved**), or LDS, or workgroup, or barrier pressure | §5.2.3, §3.3.4, §2.2, §4.3.6.2 |
| LDS request of *N*+1 bytes costs 2 KB | **2 KB allocation granularity** | §3.3.4 |
| Available LDS smaller than 320 kB | WGP$ holds ≥1 of the 6 × 64 kB segments | §3.3.4, §4.7.1 |
| Few workgroups per WGP despite low LDS/VGPR | **32-workgroup limit**, or **64-named-barrier pool** | §2.2, §4.3.6.2 |
| Many small workgroups unexpectedly cheap | **single-wave WGs do not count against 32 and allocate no barrier** | §2.2 |
| Wave holds registers ~300 cycles after its last store | did not use `S_SENDMSG` VGPR dealloc | §3.3.2.1 |
| LDS bandwidth collapses at stride 256 B | `Bank = ADDR[7:2]` — all lanes to one bank | §4.7.1 |
| Short kernel dominated by ramp-up | 1 wave/cycle/SE, 1 WG/2 cycles | §5.7.3 |
| Cluster kernel hangs or corrupts | TDM cluster load used outside a cluster | §4.10 (see `mi400-async-multicast-paths`) |

---

## 9. Relevant existing PMC coverage IDs

**All `binding_status: unbound`; `event_name`/`selector`/`raw_units`/`normalization`/`aggregation_scope` = `null`.**

The SPI block is unusually well-matched to this page — its coverage families name the exact
resources above:

| Resource | Coverage record ID | Block |
|----------|-------------------|-------|
| Wave slots exhausted | `MI400_SPI_RESOURCE_WAVESLOT_FULL` | MI400-SPI |
| VGPR pressure | `MI400_SPI_RESOURCE_VGPR_PRESSURE` | MI400-SPI |
| LDS exhausted | `MI400_SPI_RESOURCE_LDS_FULL` | MI400-SPI |
| **Barrier** resource | `MI400_SPI_RESOURCE_BARRIER` | MI400-SPI |
| Threadgroup limit | `MI400_SPI_RESOURCE_TG_LIMIT` | MI400-SPI |
| Wave limit | `MI400_SPI_RESOURCE_WAVE_LIMIT` | MI400-SPI |
| "Bulky" / "Temp" resource classes | `MI400_SPI_RESOURCE_BULKY`, `MI400_SPI_RESOURCE_TEMP` | MI400-SPI |
| Wave dispatch rate | `MI400_SPI_WAVE_DISPATCH` | MI400-SPI |
| Per-pipe / per-queue occupancy | `MI400_SPI_PER_PIPE_OCCUPANCY`, `MI400_SPI_PER_QUEUE_OCCUPANCY` | MI400-SPI |
| **Cluster** commit | `MI400_SPI_WG_CLUSTER_COMMIT` | MI400-SPI |
| Workgroup dispatch from CPC | `MI400_CPC_WG_DISPATCH` | MI400-CPC |
| CPC→SPI backpressure | `MI400_CPC_SPI_STALL` | MI400-CPC |
| Achieved wave occupancy | `MI400_SQG_WAVE_OCCUPANCY` | MI400-SQG |
| Active WGPs | `MI400_SQ_ACTIVE_WGPS` | MI400-SQ |
| LDS bank / segment conflicts | `MI400_LDS_BANK_CONFLICT`, `MI400_LDS_SEGMENT_CONFLICT` | MI400-GL0-UTCL0 |

**Diagnostic value**: the SPI `RESOURCE_*` family set is precisely the discriminator needed for
the §8 row *"occupancy lower than VGPR math predicts"* — it distinguishes waveslot vs VGPR vs
LDS vs barrier vs TG-limit as the binding constraint. **But every one is `unbound`**, so no
rocprof configuration can be emitted. `pmc_plan.py` will report `refused_configs: true`.

> **`MI400_LDS_SEGMENT_CONFLICT` gains meaning from §3.1**: the 6 physical **segments** are now
> a documented structure, not just a label. This page supplies that context; the record's
> `description` is updated accordingly (see `mi400-pmc-records`). **No binding was added.**

> Note also: **register budget alone does not guarantee a valid profiling pass.** MI400-SPI has
> a stated budget of 6 registers but 12 coverage records — these families **cannot** all be
> collected in one pass, and a family is not guaranteed to cost exactly one register.

---

## 10. Diagnostic hypotheses and controlled experiments

**None executed. No GPU access. No measured occupancy figure appears on this page.**

### H1 — "The real wave-slot limit per SIMD is 10, not 16 (or vice versa)" — resolves C2
- **Prediction**: sweeping VGPR allocation downward, achieved waves/SIMD plateaus at the slot
  limit rather than continuing to rise. The plateau value **is** the answer.
- **Experiment (design only)**: a kernel with a `__launch_bounds__`-style VGPR cap swept from
  256 down to 16; measure achieved occupancy per SIMD.
- **Compare**: `MI400_SQG_WAVE_OCCUPANCY` against `MI400_SPI_RESOURCE_WAVESLOT_FULL` — when the
  latter becomes the binding constraint, the plateau is the slot limit.
- **Value**: this would **resolve a real ambiguity in the source (C2)**. Result should be
  recorded as `experimental` confidence, **not** promoted to `source-reported`.
- **Falsifier**: no plateau below 64 ⇒ VGPR blocks are the only limit, which would itself be
  informative.

### H2 — "16-VGPR granularity produces a visible occupancy staircase"
- **Prediction**: achieved occupancy is a **step function** of requested VGPRs with steps at
  multiples of 16, not a smooth curve.
- **Experiment (design only)**: sweep VGPR count 60→80 in steps of 1; plot occupancy.
- **Basis**: §3.3.2.1. **Confirmation** experiment; also validates the tooling.

### H3 — "LDS allocation granularity is 2 KB (SPG) not 1 KB (Perfmon)" — resolves ledger item 5
- **Prediction**: workgroups per WGP steps at 2048-byte boundaries of requested LDS.
- **Experiment (design only)**: sweep `__shared__` size from 2040 to 2060 bytes and from 4088
  to 4108; look for the step location.
- **Compare**: `MI400_SPI_RESOURCE_LDS_FULL`.
- **Value**: **directly resolves a documented versioned conflict** between two sources. A clean
  result would upgrade the ledger entry from "conflict retained" to "resolved by experiment"
  at `experimental` confidence.

### H4 — "Single-wave workgroups escape both the 32-WG limit and the barrier pool"
- **Prediction**: with 32-work-item workgroups, resident workgroups per WGP exceeds 32;
  `MI400_SPI_RESOURCE_BARRIER` stays flat.
- **Experiment (design only)**: A/B 32-work-item vs 64-work-item workgroups at matched total
  thread count and matched per-thread VGPR/LDS.
- **Basis**: §2.2 exemption. **Confirmation** experiment.

### H5 — "Named-barrier declarations reduce workgroup residency"
- **Prediction**: declaring *k* named barriers caps workgroups/WGP at ≈`floor(64/k)`.
- **Experiment (design only)**: sweep declared named-barrier count 1→16.
- **Compare**: `MI400_SPI_RESOURCE_BARRIER`, `MI400_SQG_WAVE_OCCUPANCY`.
- **Note**: tests an **inference** (§6), not a source-stated formula.

### H6 — "VGPR deallocation before the final store-wait recovers occupancy"
- **Prediction**: adding the `S_SENDMSG` dealloc before the terminal `S_WAIT_STORECNT` raises
  wave launch rate in a store-terminated kernel by roughly the store latency (~300 cycles)
  times the wave rate.
- **Experiment (design only)**: A/B a store-terminated kernel with and without dealloc.
- **Compare**: `MI400_SPI_WAVE_DISPATCH`, `MI400_SQG_WAVE_OCCUPANCY`.
- **Basis**: §3.3.2.1 states the rationale explicitly; magnitude is **inference**.

---

## 11. Applicability

| Aspect | MI450 / XCD-ML | MI430 / XCD-HPC | Stepping |
|--------|----------------|-----------------|----------|
| SGPR 106 + 16 TTMP fixed | applies | applies | **unknown** |
| VGPR 16-block granularity, 64-block pool | applies | applies | unknown |
| **1024 VGPRs per SIMD** | **stated for MI450** (§3.3.2.3, printed 33) | **not separately stated** | unknown |
| 1536-VGPR variant (24/12 blocks) | *"Some chips"* — **not attributed** to either part | **not attributed** | — |
| LDS 2 KB alloc / 64 kB partition / 384 kB pool / 320 kB max | applies | applies | unknown |
| 64 banks × 4 B, 6 segments, `ADDR` split | applies | applies | unknown |
| WGP-mode only | applies | applies | — |
| 32 WGs/WGP, 1024 work-items/WG | applies | applies | unknown |
| Cluster ≤16 WGs, 1 WG per WGP | applies | applies | unknown |
| Named barriers 16/WG, pool 64/WGP | applies | applies | unknown |
| SPI create/end rates | applies | applies | unknown |
| Dynamic VGPR | **not supported** — SPG §1.1.1.1 printed 3, *"Dynamic VGPRs are not supported"* (DEGFXMI400-6784). The ≤256/wave figure is the **feature's own** cap, not an MI450 wave limit | not stated separately | unlabelled |

**No section on this page carries an A0/B0 label.**

---

## 12. Evidence classification

| Class | Content |
|-------|---------|
| **Source fact** | §§1, 2 (except 2.1 table), 3, 3.1 quotation, 3.2, 4, 5, 6, 7 |
| **Inference (labelled)** | §2.1 waves/SIMD table (**explicitly flagged as inference and capped by C2**); §3.1 "64 kB partition = segment size" and the bank-conflict stride rule (arithmetic-exact); §4 "32-thread blocks structurally cheaper"; §6 `floor(64/k)` workgroup bound; §7 launch-bound consequence |
| **Example code** | none |
| **Measurement** | **none** — no occupancy was measured |
| **Visual-review pending** | **NONE remaining.** §2.2's `VGPR_OFF` encoding matrix was **resolved in Batch 3** — all 70 cells IMAGE-VERIFIED — and is published in `mi400-gpr-banking` §14 |
| **Static bound, not measurement** | Every occupancy ceiling on this page is a **static resource bound** computed from capacity constants and kernel configuration. It is **not** a measured occupancy. See `mi400-attribution-rules` §1. Note that the measurement route is often independently closed — e.g. a zero `LEVEL_WAVES` reading — which makes the static bound the only occupancy-adjacent statement available and makes mislabelling it more tempting, not less |

---

## 13. Confidence

`source-reported` for the stated resource values; the derived occupancy arithmetic in §2.1 is
**explicitly demoted to inference** and is bounded by an unresolved source ambiguity (C2).
Single source; not `cross-checked`. The LDS granularity value is in **known conflict** with
Perfmon P10 (ledger item 5).

---

## 14. Unresolved questions

1. **C2 — waves per SIMD.** `0..9` vs `0..15` in §5.2.3. **This is the single most important
   open question on this page**, because it caps the entire §2.1 occupancy table. Candidate
   resolution: H1.
2. **LDS allocation granularity 2 KB (SPG) vs 1 KB (Perfmon P10)** — ledger item 5. Candidate
   resolution: H3.
3. Whether MI450 or MI430 is a 1024- or 1536-VGPR part — the source describes both variants but
   attributes the 1536 case only to *"some chips"*.
4. Whether the 4-entry VGPR source cache is per-wave or shared (see `mi400-gpr-banking` §10) —
   determines whether higher occupancy dilutes operand reuse.
5. Whether the 32-workgroup WGP limit interacts with the cluster requirement that each cluster
   workgroup occupy a **separate** WGP — i.e. the maximum number of concurrent clusters per SE
   is not stated.
6. `MI400_SPI_RESOURCE_BULKY` and `MI400_SPI_RESOURCE_TEMP` name resource classes with **no
   corresponding SPG concept found in this pass**. Meaning unresolved.
7. ~~Dynamic VGPR allocation is referenced (SGPR indices 124/125 hold the "Dynamic VGPR table")
   but §3.3 does not describe its allocation granularity or its occupancy effect.~~
   **CLOSED 2026-09-30 — feature absent.** §1.1.1.1 printed 3 lists *"Dynamic VGPRs are not
   supported"* (DEGFXMI400-6784). SGPR 124/125 holding a "Dynamic VGPR table" is **inherited
   Navi4 wave state**, not evidence the feature works here. There is no granularity or occupancy
   effect to describe. See the correction in §"Two hard constraints" below.
   **Consequence for occupancy modelling:** every wave in a workgroup receives the **same** VGPR
   allocation on MI450 (unequal per-wave allocation is exactly what Dynamic VGPR would have
   provided), and that allocation may be up to 1024.

---

# BATCH 2 ADDITIONS (2026-09-09)

From SPG **§3.4.10 "Hardware Internal Registers"** (printed 43–46 / physical 52–55) and
**§3.3.2.3** (printed 34–35 / physical 43–44), both `NOT-REVIEWED` after Batch 1.
Nothing above this line was altered.

## 15. `LDS_ALLOC` states a **third** LDS granularity — 1024 bytes

> "**Amount of LDS space assigned to this wave, in units of 1024 bytes (LDS is allocated in
> blocks of 1024 bytes): `[0-1024kB)`.**
> See `//gfxip/gfx12/doc/architecture/subsystem/SH/GFX12_SH_perfcounter_users_guide.docx`"
> — §3.4.10 `LDS_ALLOC`, printed 43–46 (physical 52–55)

versus, already published in §5 above:

> "…allocated in blocks of **2048 bytes**" — §3.3.4, printed 36 (physical 45)

| Source | Granularity | Locator |
|---|---|---|
| SPG §3.3.4 | **2048 bytes** | printed 36 (physical 45) |
| **SPG §3.4.10 `LDS_ALLOC`** | **1024 bytes** | printed 43–46 (physical 52–55) |
| Perfmon P10 | **1024 bytes** | ledger item 5 |

**What changed.** Unresolved question 2 above framed this as a **cross-source** conflict
(SPG vs Perfmon). It is now a **source-internal** conflict: the SPG contradicts itself, and the
Perfmon figure is corroborated by a second SPG section rather than being an outlier.

**What did NOT change.** **No single LDS allocation granularity is adopted.** Both values remain
published with their locators, and **no occupancy arithmetic on this page divides by an LDS
granularity.** A plausible reconciliation exists — §3.3.4 may state the *per-workgroup
allocation quantum* while §3.4.10 states the *`LDS_ALLOC` register's encoding unit* — but the
source says neither, and §3.4.10's parenthetical asserts an allocation rule, not merely a
register unit. Tracked as **C23** in `mi400-corrections-ledger` §37–38; ledger item 5 is
**re-characterised, not withdrawn**.

## 16. Other §3.4.10 residency-relevant registers

> "These registers are read-only and can be accessed by the `S_GETREG_B32` instruction. They
> return information about hardware allocation and status. … **`HW_ID` and the various `*_BASE`
> values are not predictable and may change over the lifetime of a wave if context-switching
> can occur.**" — §3.4.10, printed 43

`HW_ID1` fields, verbatim:

| Field | Bits | Description |
|---|---|---|
| `WAVE_ID` | 4:0 | "Wave id within the SIMD." |
| `SIMD_ID` | 9:8 | "SIMD_ID within the WGP: `[0]` = CU within WGP, `[1]` = SIMD within CU. (`[0]` = row, `[1]` = column.)" |
| `WGP_ID` | 13:10 | "Physical WGP ID. `[3]` = Tier (above/below SPI); `[2:0]` = distance from SPI (0 = nearest; 7 = farthest)" |
| `SA_ID` | 16 | "Shader Array ID" |

> **`WGP_ID[2:0]` encodes *physical distance from SPI*.** This is a topology fact with a
> latency shape — §5.7.9's cluster-barrier row already shows WGP0 ≈ 30 cycles vs WGP8 = 81
> (C6). `HW_ID1.WGP_ID` is therefore the wave-readable handle for *which* WGP a wave landed on,
> and hence for position-dependent barrier cost. **The source does not state a
> distance→latency function**, and the only two data points available are the C6 endpoints,
> whose arithmetic does not close. **No interpolation is performed.**

> **`WAVE_ID` is 5 bits** (values 0–31). This is a *field width*, **not** a statement of
> waves-per-SIMD, and it does **not** resolve C2 (`0..9` vs `0..15`). A field can be wider than
> the implemented count. **C2 remains UNRESOLVED and no occupancy claim is derived from this
> field width.**

`HW_ID2` and related:

> "Each of the compute pipeline has **8 queues** associated with it: **one can be actively
> dispatching work and the other 7 are sleeping.** The compute pipeline **arbitrates between
> them.** The `QUEUE_ID` indicates from which queue the wave came."
> — §3.4.10, printed 44

> "`INST_PREFETCH` 29:28 — current instruction prefetch setting. **Caution: This is currently
> hardwired to 3. This should be removed / deprecated.**" — §3.4.10, printed ~45

**`INST_PREFETCH` is not a tuning knob on MI400** — it is hardwired. Any guidance suggesting it
be tuned is inapplicable. Cross-linked to `mi400-issue-arbitration` §14 (IS prefetch depth =
3 cachelines, consistent with the hardwired value 3).

> `GPR_ALLOC` — "initialized by SPI based on register allocation";
> `LDS_ALLOC` — "initialized by SPI based on LDS space allocation"
> — §3.5.2 Table 17, printed 50–51 (physical 59–60)

## 17. VGPR placement constraints that interact with occupancy (§3.3.2.3)

Two hard constraints, **IMAGE-VERIFIED** and detailed in `mi400-gpr-banking` §14:

| Constraint | Effect on a >256-VGPR kernel |
|---|---|
| `VIMAGE` (= **Tensor DMA**) `VADDR3-4` are **"Not offset: VGPRs 0-255 only"** | TDM address VGPRs 3–4 **cannot** be placed above VGPR255 |
| `VBUFFER` `RSRC` is **"Not offset: VGPRs 0-255 only"** | buffer resource operand **cannot** be placed above VGPR255 |
| `V_WMMA_LD_SCALE` **"ignores VGPR-MSB and instead acts as if they were zero"** | scale operands forced into VGPRs 0–255 |
| VGPR-MSB **"Does not work with Dynamic VGPR Allocation"** (limited to 256 VGPRs/wave) | **inherited Navi4 text — MI450 has no Dynamic VGPR at all**, so this is not a fork on this part. See the correction below. |

> **CORRECTED 2026-09-30 — the "occupancy fork" read here was wrong.**
>
> This page previously concluded that a kernel may use *either* 1024 VGPRs via `S_SET_VGPR_MSB`
> *or* Dynamic VGPR allocation (≤256/wave), "**but not both**", and that unresolved question 7
> was therefore "partly answered".
>
> **MI450 does not support Dynamic VGPR at all.** SPG §1.1.1.1, printed 3, in the list of Navi4
> features MI400 drops:
>
> > *"• **Dynamic VGPRs are not supported**: `https://ontrack-internal.amd.com/browse/DEGFXMI400-6784`"*
>
> There is no fork, because one branch does not exist on this silicon. The AMD-only note on
> printed 35 is **inherited Navi4 text**, the same class as the wave64 text §5 tells the reader
> to ignore.
>
> **What "Dynamic VGPR" actually means** (the root of the misreading): it is SPI's ability to
> give **different waves within one workgroup different VGPR counts**. It is *not* a cap on how
> many VGPRs a wave may have. The two numbers sit in one sentence in §3.3.2.3 (printed 34) and
> belong to different mechanisms:
>
> > *"Compute waves (wave32) may be allocated **up to 1024 VGPRs**. (Graphics waves are limited
> > to 256 VGPRs), and **Dynamic-VGPR can still use at most 256 VGPRs per wave**."*
>
> | Mechanism | What it does | MI450 |
> |---|---|---|
> | `S_SET_VGPR_MSB` + VGPR-indexing | raises a **single wave's** addressable range to 1024 (replaces MI300 ACCUM_OFFSET) | **supported — 1024/wave** |
> | Dynamic VGPR | SPI allocates **unequal VGPR counts to waves in the same workgroup**; the feature's own cap is 256/wave | **not supported** |
>
> So on MI450 every wave in a workgroup gets the **same** VGPR allocation, and that allocation
> may be up to 1024. Unresolved question 7 is **closed as "feature absent"**, not "partly
> answered".
>
> *Searched to establish this: SPG full text for `dynamic.{0,25}VGPR` / `VGPR.{0,25}dynamic` /
> `S_ALLOC_VGPR` / `VGPR_ALLOC` / `dealloc` (6 hits, each read in context); §1.1.1.1 printed 3
> removal list; §3.3.2.1 printed 32–33; §3.3.2.3 printed 34–35; §3.4.10 `GPR_ALLOC` printed 45.*

Also from §3.3.2.1 (printed 33, already partly published):

> "SPI allocates VGPRs out of a pool of **64 blocks**, where 1 block is 16 wave32 vgprs **or 8
> wave32 vgprs for a 1024-vgpr chip**, or **12/24 vgprs respectively for a 1536 VGPR chip**. In
> a 1536-VGPR chip, allocating 256 VGPRs to a wave64 requires 22 blocks, that allocates
> 22*12 = 264 VGPRs to the wave (8 VGPRs are wasted…). **This allocation granularity means that
> you cannot allocate 3 wave64's with 256 VGPRs each** (that would require 2*22 = 66 blocks,
> but has has only 64)."
> *("has has" is verbatim.)*

**The worked example is wave64-shaped and MI400 is wave32-only** (§5 preamble, printed 212), so
the *example* is inherited text. **The 64-block pool and the block sizes are not** — those are
the allocation structure and are retained. Unresolved question 3 above stands: the source
describes 1024-VGPR and 1536-VGPR variants without saying which is MI450 and which is MI430.
