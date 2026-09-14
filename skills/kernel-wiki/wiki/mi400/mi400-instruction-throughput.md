---
{
  "id": "mi400-instruction-throughput",
  "title": "Instruction Throughput — Repeat Rates and Shared Bus Limits",
  "type": "instruction",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "throughput",
    "repeat-rate",
    "salu",
    "smem",
    "valu",
    "wmma",
    "lds",
    "buffer",
    "global",
    "coalescing",
    "atomics",
    "bus",
    "rates"
  ],
  "ip_blocks": [
    "SP",
    "SQ",
    "SQC",
    "LDS",
    "TA",
    "TD",
    "TCP"
  ],
  "sources": [
    "spg-mi400"
  ],
  "related": [
    "spg-performance-index",
    "mi400-instruction-latency",
    "mi400-valu-coexec",
    "mi400-gpr-banking",
    "mi400-issue-arbitration",
    "mi400-occupancy-resources",
    "mi400-dependency-counters",
    "mi400-pattern-spg-stalls",
    "mi400-pattern-lds-conflicts",
    "mi400-lds-gl0",
    "mi400-valu-performance-classes",
    "mi400-ecc-reliability",
    "mi400-scalar-pipeline",
    "mi400-wmma-hazards",
    "mi400-corrections-ledger",
    "mi400-event-wmma-cycles",
    "mi400-event-xdlmacc",
    "mi400-trace-att-sqtt"
  ]
}
---

# Instruction Throughput — Repeat Rates and Shared Bus Limits

## Subject and IPs

Sustained issue rates per instruction class, and the shared buses that cap them.
**IPs**: SP (VALU/SALU), SQ (arbiter), SQC (scalar caches), LDS, TA/TD (texture address/data), TCP.

## Definitions used by the source (§5.7, printed 230 / physical 239) — read these first

| Term | Source definition |
|------|-------------------|
| **Throughput** | *"how often can independent instructions of various types be issued"* |
| **Latency** | *"how much delay is there from one instruction to another"* |
| **Wait-State** | *"an idle cycle between two measured instructions"* |
| **Repeat rate** | *"the rate at which the **same** instruction can be issued back to back continuously, under ideal conditions. For example, a '2' in the table means 'repeat every 2 cycles'"* |
| **Dependent** | output of one instruction is used as an input to the next |
| **Independent** | no data dependencies between instructions |

> **Ideal-case definition, verbatim** (§5.7, printed 230): *"Shader performance is measured
> under ideal case conditions: **caches hit** (unless otherwise specified), instructions have
> **no GPR bank conflicts**, **no other activity** is going on, and **EXEC has all bits set to
> one**."*
>
> **Hedge, verbatim**: *"There exist cases where instructions may run slower (e.g. GPR bank
> conflicts) or faster (e.g. constant inputs or source reuse) not detailed here."* and
> *"data-dependent instruction repeat rates are **approximate and may vary from
> product-to-product, and may vary depending on which SIMD is used**."*
>
> Dependent repeat rates are measured *"with back-to-back dependent ALU ops, or **memory ops
> followed by `s_wait_idle`**"*. **A dependent memory repeat rate therefore includes a full
> round trip, not just a pipeline depth.**

**All values below are source-reported vendor estimates. No value on this page was measured.**
**MI400 is wave32-only** — wave64 references in the source are inherited text.

---

## 1. Peak issue capability (SOURCE FACT)

§5.7.2, printed 231–232 (physical 240–241). Per-SIMD arbiter, per cycle, ideal conditions:

- 1 VALU
- 1 SALU **or** SMEM
- 1 VMEM (Tex **or** LDS) — *"Tex and LDS busses are shared by 2 SIMDs, limiting them to **one
  per cycle per two SIMDs**"*
- 1 Branch or Message
- every wave may issue one **internal** instruction per cycle (subject to fetch bandwidth)

See `mi400-issue-arbitration` for the arbitration rules behind these.

---

## 2. SALU and SMEM (SOURCE FACT)

§5.7.4, printed 232 (physical 241). *"There is one SALU with associated SGPRs per SIMD … The
SMEM path is shared with the SALU so one or the other can be executed at once, but not both."*

> **`visual-review: pending` is CLEARED — IMAGE-VERIFIED in Batch 3.** Printed 232
> (physical 241) was rendered at 300 dpi in two overlapping bands and read cell-by-cell
> (`images/spg_printed232_phys241_band{1,2}of2_300dpi.png`; footer `232 of 339`). **All 11 data
> rows and both value columns match the transcription below exactly.** Newly captured structural
> detail: the table carries **three full-width group-header rows** — `SALU Instructions`,
> `Scalar Memory Load` and `Branch and Control Instructions` — which the text layer did not
> distinguish from data rows. The header reads `Instruction Repeat Rate` / `Independent` /
> `Dependent`, and the four Branch/Control rows carry an explicit `-` (not a blank) in the
> `Dependent` column. See §19.

| Instruction | Independent | Dependent |
|-------------|-------------|-----------|
| `S_ADD_U64`, `S_SUB_U64` | 1 | 2 |
| `S_MUL_I32` | 2 | 3 |
| `S_MUL_U64` | 5 | 6 |
| `S_ADD_f32` | 1 | 4 |
| **SALU not otherwise listed** | **1** | **2** |
| `S_LOAD_B32` (scalar memory load) | 1 | **~29** |
| Branch Not Taken | 3 | – |
| Branch Taken (hit IS-cache) | **9+** | – |
| Branch Taken (miss IS$, hit SQC-I$) | **24** | – |
| SALU jump/call/set_pc/swap_pc/rfe (hit IS$) | **17** | – |

**SALU special cases** (verbatim, §5.7.4):
- SGPRs are physically **8 banks of 64-bit-wide SRAMs**. **Bank conflicts on source operands
  add an extra cycle.**
- Data can be forwarded to a subsequent instruction with **1 wait-state (typically)**, avoiding
  the SGPR bank read.
- *"Each wave may have only **one write to M0** and **3 to EXEC** in flight at once (limited by
  `SA_M0` and `SA_EXEC` counter sizes)."*
- **"There is no data-forwarding from SALU to SMEM operations"** ⇒ ~8-cycle delay (§5.3.4).
- **SGPR gathering**: a bank-resident SGPR value stays valid indefinitely; reuse cuts latency
  by **2 cycles**. All-constant sources also cut **2 cycles**.

**SMEM notes** (verbatim, §5.7.4, printed 233 — IMAGE-VERIFIED):
- SQC-D$ cachelines are **64 bytes**; the cache has **2 banks** which can read up to
  **32 bytes each per cycle**.
- SQC-D$ data return bus is **16 bytes, separately to each SIMD** (data from only 1 cache bank
  at a time).
- **Misaligned cache accesses may take longer.**
- *"The peak SQC-D$ rate is returning **16 bytes per cycle to each of SIMDs** per cycle."*

**Performance meaning**: `S_LOAD_B32` dependent repeat is **~29 cycles**. A scalar load whose
result is consumed immediately costs roughly 29× a normal SALU op. Scalar loads must be hoisted
and batched. The 16 B/cycle/SIMD return bus caps aggregate scalar-constant bandwidth
independently of issue rate.

---

## 3. VALU and matrix (SOURCE FACT) — **IMAGE-VERIFIED**

§5.7.5, printed 233–234 (physical 242–243). Wave32. **Both table pages were read with image
input**; the column structure below is confirmed, including the odd `HPCGP` header (C4).

Columns as printed: `MI430/XCD-HPC Independent` · `MI430/XCD-HPCGP Dependent` ·
`MI450/XCD-ML Independent` · `MI450/XCD-ML Dependent`.

| Instruction Repeat Rate | MI430 indep | MI430 dep | **MI450 indep** | **MI450 dep** |
|-------------------------|------------|-----------|-----------------|---------------|
| VALU VOPD | 1 | 5 | 1 | 5 |
| VALU "Normal rate" (not otherwise listed) | 1 | 5 | 1 | 5 |
| VALU "Packed Math" | 1 | 5 | 1 | 5 |
| Trans ops: F16, F32 | 2 | 8 | 2 | 8 |
| Trans ops: F64 | 1 | 7 | **32** | 38 |
| VALU "Pseudo-scalar trans" | ~2 | 8 | ~2 | 8 |
| VALU Int32 (Mul, Mad) | 1 | 8 | **4** | 8 |
| VALU Int32 cmp | 1 | 6 | **1** | 6 |
| VALU Int64/bit64 (shift, cmp) | 1 | 6 | **2** | 6 |
| VALU `Mul_i/u64` | 4 | 10 | **32** | 38 |
| DPP8/DPP16 with `v_mov_b32` | 2 | 6 | 2 | 6 |
| QSAD | 4 | 6 | 4 | 6 |
| ADD U64 | 1 | 5 | **2** | 6 |
| Min/Max 64 | 1 | 5 | **32** | 37 |
| **FP64** (`v_add_f64` etc, incl. `v_pk…f64`) | **1** | 6 | **32** | 37 |
| `DOT4_I32_IU8` or U8 | 2 | 6 | 4 | 8 |
| `DOT8_I32_IU4` or U4 | 2 | 6 | 4 | 8 |
| `V_CVT_SCALE*PK32*` | 16 | 16 | 16 | 16 |
| `V_CVT_SCALE*PK16*` | 8 | 8 | 8 | 8 |
| `V_CVT_SCALE*PK8*` | 4 | 8 | 4 | 8 |
| `V_PERM_PK16_*_U4` | 4 | 8 | 4 | 8 |
| `V_WMMA_F64_16x16x4_F64` | 16 | 16 | **n/a** | **n/a** |
| `V_WMMA_F32_16X16X4_F32` | 16 | 16 | 16 | 16 |
| `V_WMMA_F16_16X16X32_F16` | 16 | 16 | **8** | 8 |
| `V_WMMA_F16_16X16X64_FP8/BF8` | 16 | 16 | **4** | 4 |
| `V_WMMA_F16_16X16X128_FP8/BF8` | 16 | 16 | **8** | 8 |
| `V_WMMA_F32_16x16x128_F8F6F4`: only FP4 | 16 | 16 | **4** | 4 |
| `V_WMMA_F32_16x16x128_F8F6F4`: any FP6 or FP8 | 32 | 32 | **8** | 8 |
| `V_WMMA_F32_32x16x128_F4` | 32 | 32 | **8** | 8 |
| `V_WMMA_F32_16x16x64_IU8` | 32 | 32 | **16** | 16 |

**Notes (verbatim, §5.7.5)**:
- *"`V_WMMA_F32_16x16x128_F8F6F4` and `V_WMMA_F32_32x16x128_F4` also have '**SCALE16**'
  variants with the same performance."*
- *"VALU instructions can include **up to 2 SGPR sources** and run at full rate (if no SGPR bank
  conflicts)."*
- *"VALU instructions which write SGPRs throughput is limited by the size of the SP→SQ SGPR fifo
  (**limits to about 50% peak rate**)."*
- *"**SWMMAC ops run at double the rate** of comparable WMMA ops (same number of cycles,
  effectively twice the matrix size)."*
- *"WMMA's are built from: **DOT16** for F16, BF16 · **DOT32** for I8, F8 · **DOT64** for I4, F6, F4."*
- VOP3 + literal creates a **96-bit** instruction; *"the machine cannot run at full rate with
  long strings of 96 bit instructions"* — see `mi400-issue-arbitration` §4.
- DPP: *"DPP instructions incur an **extra cycle of delay** to execute, and this requires an
  additional cycle between a VALU op that uses DPP and a dependent op that consumes that
  result, otherwise a pipeline stall occurs."*
- *"See Error Correction Codes (ECC) for differences in behavior when ECC is present and
  enabled."* — **Chapter 10 was not read in this pass.**

### 3.1 Multi-wave latency hiding (SOURCE FACT)

§5.7.5.1, printed 236 (physical 245): *"One wave may issue dependent instructions with the
appropriate number of wait-states (e.g. 4 wait states between `V_FMA_F32` ops). It should be
possible for other waves to fill in these cycles … **5 different waves issuing dependent
`V_FMA_F32` with appropriate use of `S_DELAY_ALU` should be able to keep the VALU 100% busy.**"*

**This is the source's own occupancy target for the VALU: 5 waves per SIMD** for a dependent
FMA chain (matching the dependent repeat rate of 5). It is stated as a design expectation
("should be able to"), **not** as a measurement.

### 3.2 Table 85 — Performance Classes of VALU Instruction

§5.7.5, printed 234–235 (physical 243–244). Column headers as printed:
`F32 Trans` · `F64 trans` · `DPP16, 8; Swap` · `QSAD 64/128` · `Control`
over the sub-row `TRANS32` · `TRANS64` · `Both pipes` · `Both pipes` · `Both pipes`.

> **`visual-review` flag CLEARED — Table 85 is RESOLVED and PUBLISHED.**
> The former note here read *"`visual-review: pending` — CONTENT DELIBERATELY NOT
> PUBLISHED"*, on the grounds that the merged-cell text extraction did not recover the
> instruction→class assignment. **That obligation was discharged in Batch 2/3**: printed 235
> was rendered at 300 dpi in three bands and read cell-by-cell, with **no ambiguous cells
> remaining**.
>
> **Table 85 is transcribed in full on its own page: → `mi400-valu-performance-classes`.**
> That page carries the `TRANS32` / `TRANS64` / "Both pipes" class membership, the full
> `(ncx)` no-co-execution list, the 64-bit int/float class membership, and the co-exec slot
> table. **It is not duplicated here** — see §17 of this page for why the two pages are kept
> separate (Table 85 gives instruction *membership*; the §5.6 fuse table and the §5.7.x rate
> tables give the *rates*).

The two facts most often needed alongside the rate tables, retained here verbatim:

> *"'ncx' = **no Co-execution**"* — a marker appearing on `V_MUL_U64`,
> `V_TRIG_PREOP_F64`, `V_MAD_NC_U64_U32`, `V_MAD_NC_I64_I32`, `V_MAD_CO_U64_U32`,
> `V_MAD_CO_I64_I32`.

> *"In the table below 'Both pipes' refers to the instruction using both the CoreMacc and
> SideMacc, or preventing the other Macc from being used for a different instruction."*

For the complete per-column instruction lists, go to `mi400-valu-performance-classes`.

---

## 4. LDS (SOURCE FACT)

§5.7.6, printed 236 (physical 245). Table 86 "LDS Indexed and Atomic Throughput Rates
(Continuous Execution Rate)". Wave32.

> **Scope, verbatim**: *"Access to LDS is shared by a pair of SIMDs: **only one can be sending
> an instruction at one time**. In CU-mode, this rate can be maintained by each of the two
> SIMD-pairs inside the WGP, but in **WGP-mode may be limited to once [sic] SIMD-pair at a
> time**."* (source reads "once SIMD-pair"; **preserved as printed**)
> **MI400 operates only in WGP-mode** (§3.3.4, printed 36) — so the WGP-mode limit is the
> operative one.
>
> *"**MI400 has significantly longer latency to LDS than GFX12.**"*
> Dependent rates measured as `DS_<op> ; S_WAIT_IDLE`.

> **IMAGE-VERIFIED (Phase 2, 2026-09-09)** — printed 236 (physical 245) was read with image
> input. Table 86 is a 3-column table (`Instruction Repeat Rate` / `Wave32 Independent` /
> `Wave32 Dependent`); all 16 rows below match the source cell-for-cell.

| Instruction | Independent | Dependent |
|-------------|-------------|-----------|
| `DS_LOAD_B32` / `DS_LOAD_ADDTID_B32` | 1 | ~52 |
| `DS_LOAD_B64` | 1 | ~52 |
| `DS_LOAD_B96` | 2 | ~58 |
| `DS_LOAD_B128` | 2 | ~58 |
| `DS_STORE_ADDTID_B32` | 1 | 52 |
| `DS_STORE_B32` | 1 | 52 |
| `DS_STORE_B64` | 2 | 53 |
| `DS_STORE_B96` | 3 | 56 |
| `DS_STORE_B128` | 3 | 56 |
| `DS_STORE_2ADDR_B32` | 3 | 37 |
| `DS_STORE_2ADDR_B64` | 5 | 41 |
| `DS_ADD_U32`, `DS_CMP/MIN/MAX_F32` | 2 | ~35 |
| `DS_ADD_U64` | 6 | ~41 |
| **`DS_ADD_F32`** | **96** | ~130 |
| `DS_MASKOR`, `DS_CMPSTORE` | 3 | ~37 |
| `DS_*PERMUTE_B32` | 3 | ~37 |

Also (§5.7.6): *"MI400 can do a `ds_store_b32` in 1 cycle if no vgpr read bank conflicts,
`ds_store_b64` in 2 clks, and a `ds_store_b128` in 3 cycles."*

### 4.1 LDS atomic units — the `DS_ADD_F32` cliff (SOURCE FACT)

Number of atomic units in LDS, **per CU**:

| Atomic Type | Int32 | Int64 | F32 Cmp/Min/Max | **F32 Add** | PK_ADD_F16/BF16 | F64 Cmp/Min/Max | **F64 Add** |
|-------------|-------|-------|-----------------|-------------|-----------------|-----------------|-------------|
| Number of units | 32 | 16 | 32 | **1** | **1** | 16 | **1** |

> **IMAGE-VERIFIED (Phase 2, 2026-09-09)** — the 7-column atomic-unit table on printed 236 was
> read with image input. Header→value association confirmed exactly as transcribed above
> (`Int32 32` · `Int64 16` · `F32 Cmp/Min/Max 32` · `F32 Add 1` · `PK_ADD_F16/BF16 1` ·
> `F64 Cmp/Min/Max 16` · `F64 Add 1`).

> *"Each atomic unit has a **3-cycle pipeline** and only accepts a new input **once per 3
> cycles**. `DS_ADD_F32`, for example, thus has a **1/96 rate (32 lanes take 96 cycles)**. It
> accepts one lane every 3 cycles since the adder has a 3 stage pipeline and **does not
> optimize for independent lanes**."*

**Performance meaning — this is the single sharpest cliff on this page.** LDS float-add,
packed-f16-add and f64-add atomics have **exactly one unit per CU** and are fully serialized
across all 32 lanes at 3 cycles/lane. `DS_ADD_U32` (32 units) is **48× faster** per instruction
than `DS_ADD_F32` (1 unit). Any reduction using LDS float atomics should be restructured —
e.g. into DPP/permute tree reductions (`DS_*PERMUTE_B32` at repeat 3) followed by a single
atomic per wave.

### 4.2 LDS caveats (verbatim)

> **Locator**: these trailing notes sit on **printed 237 (physical 246)**, immediately before
> the §5.7.7 heading — §5.7.6 spans printed 236–237, with Table 86 itself on printed 236.

- *"`DS_STORE_2ADDR` should be faster but are limited by LDS input FIFO being 2 and 6 entries
  short, respectively."*
- *"Atomics were measured with **every thread using a different dword address**: 0, 4, 8, 12, …"*
  — i.e. the atomic rates above are the **conflict-free** case.
- *"Note: `LDS_DIRECT` has no specific performance target."*
- *"These latencies could change slightly with different floorplans and different numbers of
  repeaters (latency)."*
- *"'**Continuous rates**' may require **2 waves** to achieve due to limited size of `KMcnt`."*
- *"Larger data payloads do not meet peak performance due to limited size of LDS's FIFOs or
  output aligner."*
- *"**When bank conflicts occur, these operations take more cycles.**"*

For the bank/segment structure that produces those conflicts (64 banks × 4 B, 6 segments,
`ADDR[18:0] = {Segment[2:0], SRAM_address[7:0], Bank[5:0], ByteInBank[1:0]}`) see
`mi400-occupancy-resources` §LDS and `mi400-pattern-lds-conflicts`.

---

## 5. VMEM buses — Texture, LDS and FLAT (SOURCE FACT)

§5.3.6, printed 224–226 (physical 233–235); §5.7.7, printed 237 (physical 246).

*"Texture and LDS are accessed via a **shared bus**: shared both by TA and LDS, and by **both
SIMD32's on the same row**. A simd-arbiter decides which SIMD gets to use the bus next,
generally preferring to give each SIMD equal access and TA/LDS equal access, but if one unit is
stalled (e.g. TA) the arbiter can select instructions for the other execution unit (e.g. LDS)
from either SIMD."*

| Bus | Capability |
|-----|-----------|
| VGPR reads for memory | *"Memory instruction read **one address component per clock** (32 lanes, 32 or 64 bits for flat or global)."* VMEM is the highest-priority VGPR reader and *"rarely stalls, but bank conflicts within an instruction may be an issue."* |
| Command bus | *"takes **one cycle for all instructions**"* |
| Address + write-data bus | *"can supply **32 lanes of 64 bit address, or 64-bits of data per clock** to TA and LDS"* |
| Return bus | *"The data return bus for memory reads through TD or LDS return **64 DWORDs per cycle**"* |

§5.7.7 restates with more precision: *"Two SIMDs in a CU share one bus from shader to texture
(and shared with LDS). (**There are 2 busses for the 4 SIMDs**). This bus can carry at most one
instruction per cycle, and (2 DWORDS × 32-threads) of address and data from one VGPR-pair from
one wave. The bus can carry a 64-bit address in one cycle, or 2 DWORDs of data. **For LDS, it
can carry both a 32-bit address and 32-bits of data in one cycle.** There is also a 64 DWORD
(32-threads × 64 bits) bus for returning data from either TEX or LDS to VGPRs."*

> **ASYNC rate, verbatim** (§5.7.7): *"**ASYNC load and store run at a peak rate of 16 threads
> per cycle per SIMD-pair**, and are also limited by the bus sizes data transfers."*
> — i.e. **half** the 32-lane rate. See `mi400-async-multicast-paths`.

### 5.1 Scheduling advice (verbatim, §5.3.6 / §5.3.6.1)

- *"For better performance, it is advisable to **schedule similar memory operations in a
  group** because there is extra [time] after the last instruction in the group waiting to see
  if all of the instructions passed address translation."*
- *"For reads from structured buffers (e.g. vertex buffers) it is suggested to **use clauses**
  to force hardware to stay on one wave and reuse cached data."*
- *"Each SIMD may issue one VMEM instruction every cycle (LDS or TA), but **a pair of SIMDs
  compete** to get on the same bus … so each SIMD might see only **1/2 of the bandwidth**."*
- *"It is likely better to **group memory instructions that reuse the same cache lines** into an
  instruction group or clause, and to **break clauses between different surfaces or regions of
  memory**. **The VMEM-arbiter does not do this currently.**"*
- *"Most LDS-indexed operations can run at full rate (100% utilization of the bus), but a few
  cannot … LDS must receive the entire instruction before it begins processing it and due to
  the limited size of its ADDR/DATA input FIFO **some atomics run slower**."*

---

## 6. Buffer / global issue cost and coalescing (SOURCE FACT)

§5.7.7.1, printed 237 (physical 246).

*"Vector Memory Instructions are issued **at most once every clock cycle**. There are a few
factors that can make an instruction take longer. **If any of these occur, the instruction takes
the amount of time required by the slowest factor (not the sum of them).**"*

| # | Factor | Cost |
|---|--------|------|
| 1 | **SOFFSET** — all buffer instructions require **4 SGPR reads** for the V# resource; using SOFFSET requires **another** SGPR read. *"If these two sets of reads have bank conflicts, then it takes **2 cycles instead of 1** to issue."* | ×2 |
| 2 | **ADDRESS** — *"**1 cycle per VGPR address** sent to the texture unit, so using both Index and Offset from VGPRs takes **2 clocks instead of 1**."* | +1/VGPR |
| 3 | **DATA** — for stores, *"**1 clock DWORD of data per work-item**… **in addition to addresses sent**. A 2-DWORD store with an address-index takes **3 cycles** to send."* | +1/DWORD |

*"Performance can be further limited by **VGPR-read-port conflicts**."*
*"This section applies both to buffer and image operations."*

### 6.1 Address coalescing (SOURCE FACT, §5.7.7.2, printed 238 / physical 247)

> *"Texture cache coalesced across **32 addresses to map them into 4 probes** where each probe
> maps to a **different partition** in the address range. **If the load/store requires more than
> 1 address per partition, the op is multi-cycled.** Otherwise, all 32 requests are processed in
> parallel."*
>
> *"For **stores**, if multiple threads store to the same address, the data from the **higher
> numbered thread overrides** the data from the lower numbered thread while write combining."*
>
> *"In addition, **atomics where multiple threads access the same DWORD are serialized** to
> multiple requests in order of lower to higher thread **to GL2 where atomics are resolved**
> (which thread is successful depends on GL2)."*

**Performance meaning — the coalescing rule in one line**: a wave32 vector memory access is
single-cycle **iff** its 32 addresses distribute across the 4 partitions with **at most one
address per partition per probe**. This is the concrete, source-stated definition of
"coalesced" for MI400 — it is a **4-probe/partition** rule, not a "contiguous 128 B" rule.

> **Not stated by the source**: the partition→address-bit mapping. **Do not infer it.**
> Without it, the exact address strides that produce 1-probe vs 4-probe behaviour cannot be
> derived. See §12.

---

## 7. Other documented rates (SOURCE FACT)

§5.7.8, printed 238 (physical 247):
- **GCR (Graphics Cache Rinse)**: *"process a GCR request within **32 cycles** in SQC (**goal,
  not hard requirement**)"*
- **Message bus bandwidth**: **54 wave-done messages out of every 64 cycles**
  (unused cycles usable by "other"); **2 interrupt messages every 64 cycles**;
  **8 other messages** (some may use unused wave-done cycles)
- **No specific performance goal**: xnack-replay delay · exception handling · GRBM interaction
- *"`S_DELAY_ALU`: **this needs to be fully verified** that it inserts the correct amount of
  delay between pairs of dependent instructions even when there are independent instructions
  (potentially of different types or math pipes) in between them."* — **an open item in the source.**

§5.7.3, printed 232 (physical 241) — wave creation/completion, controlled by SPI:
see `mi400-occupancy-resources`.

---

## 8. Bottleneck symptoms

| Symptom | Likely cause | Section |
|---------|-------------|---------|
| Reduction kernel orders of magnitude slow | `DS_ADD_F32` — **1 atomic unit/CU**, 96-cycle repeat | §5.7.6 |
| FP64 kernel far slower on one part | MI450 FP64 repeat **32** vs MI430 **1** | §5.7.5 |
| Scalar-constant-heavy kernel stalls | `S_LOAD_B32` dependent ~29; SQC-D$ return 16 B/cycle/SIMD | §5.7.4 |
| Buffer loads take 2–3 cycles to issue | SOFFSET SGPR bank conflict, or multiple VGPR address components, or store data DWORDs | §5.7.7.1 |
| Vector access "multi-cycled" | >1 address per partition among the 4 probes | §5.7.7.2 |
| Two SIMDs each see ~½ LDS/TA bandwidth | shared bus per SIMD pair; **WGP-mode may limit to one pair at a time** | §5.3.6.1, §5.7.6 |
| Async copy at half expected rate | ASYNC peak is **16 threads/cycle/SIMD-pair** | §5.7.7 |
| Atomic contention much worse than expected | same-DWORD atomics serialize **to GL2**, low→high thread order | §5.7.7.2 |
| Dependent VALU chain at 1/5 rate | main pipe 5-deep; source expects **5 waves** to fill it | §5.7.5.1 |
| `DS_STORE_2ADDR` slower than expected | LDS input FIFO 2 and 6 entries short | §5.7.6 |

---

## 9. Relevant existing PMC coverage IDs

**All `binding_status: unbound`; `event_name`/`selector`/`raw_units`/`normalization`/`aggregation_scope` = `null`.**

| Concern | Coverage record ID | Block |
|---------|-------------------|-------|
| Achieved issue rate | `MI400_SQ_IPC` | MI400-SQ |
| Compute throughput by data type | `MI400_SQ_FLOP_IOP` | MI400-SQ |
| VALU / SALU / VMEM issue backpressure | `MI400_SQ_VALU_STALL`, `MI400_SQ_SALU_STALL`, `MI400_SQ_VMEM_STALL` | MI400-SQ |
| SP↔GL0 bus pressure (the shared VMEM/LDS bus) | `MI400_SQ_SP_GL0_BUS_UTIL`, `MI400_SQ_GL0_SP_BUS_UTIL` | MI400-SQ |
| LDS bandwidth | `MI400_LDS_BW` | MI400-GL0-UTCL0 |
| LDS bank conflicts | `MI400_LDS_BANK_CONFLICT` | MI400-GL0-UTCL0 |
| LDS segment conflicts | `MI400_LDS_SEGMENT_CONFLICT` | MI400-GL0-UTCL0 |
| Async bandwidth at the addresser | `MI400_ADDRESSER_ASYNC_BW` | MI400-GL0-UTCL0 |
| GL0 utilization / hit-miss / capacity stall | `MI400_GL0_UTIL`, `MI400_GL0_HIT_MISS`, `MI400_GL0_CAPACITY_STALL` | MI400-GL0-UTCL0 |
| GL2 atomic/RW bandwidth (where same-DWORD atomics resolve) | `MI400_GL2C_RW_ATOMIC_BW` | MI400-GL2C |
| Instruction mix | `MI400_SQG_INSTR_MIX_SALU`, `MI400_SQG_INSTR_MIX_VALU` | MI400-SQG |

> **Explicit gaps in the reviewed material** — no coverage family currently describes:
> (a) **GPR bank conflicts**, (b) **VMEM coalescing probe count**, (c) **LDS atomic-unit
> occupancy**. **No record was fabricated for any of them.** `MI400_LDS_BANK_CONFLICT` is an
> LDS-bank family and must **not** be used as a proxy for GPR bank conflicts or for atomic-unit
> serialization — `DS_ADD_F32` is slow at **conflict-free** addresses.

---

## 10. Diagnostic hypotheses and controlled experiments

**None executed. No GPU access. No measurement is claimed anywhere on this page.**

### H1 — "LDS float-add atomics are unit-limited, not conflict-limited"
- **Prediction**: `DS_ADD_F32` runs at ≈96 cycles/instruction **regardless** of whether lane
  addresses are bank-conflict-free or maximally conflicting, because there is 1 unit/CU.
  `DS_ADD_U32` (32 units) shows the **opposite**: strongly address-dependent.
- **Experiment (design only)**: 2×2 design — {`DS_ADD_F32`, `DS_ADD_U32`} × {stride-4 B
  conflict-free, stride-256 B all-same-bank}. Measure cycles/instruction.
- **Compare**: `MI400_LDS_BANK_CONFLICT` should move for `DS_ADD_U32`/conflicting only.
- **Falsifier**: if `DS_ADD_F32` is address-sensitive, the 1-unit model is wrong.
- **Value**: distinguishes a *restructure-the-algorithm* problem from a *pad-the-stride* problem.

### H2 — "The 4-probe rule, not contiguity, defines coalescing"
- **Prediction**: 32 addresses hitting 4 distinct partitions once each are single-cycle even if
  **non-contiguous**; 32 contiguous addresses that land >1-per-partition are multi-cycled.
- **Experiment (design only)**: sweep address stride over a wide range and look for
  **periodicity** in cycles/instruction. The period reveals the partition mapping empirically.
- **Explicit caveat**: the partition→address-bit mapping is **not in the source**. This
  experiment would *discover* it. Any resulting mapping is **experimental**, not
  source-reported, and must be recorded as such.

### H3 — "5 waves/SIMD saturates a dependent FMA chain"
- **Prediction**: VALU utilization rises roughly linearly with waves/SIMD to ~5 and plateaus.
- **Experiment (design only)**: dependent `V_FMA_F32` chain with `S_DELAY_ALU`; sweep
  waves/SIMD 1→8 by varying VGPR allocation (see `mi400-occupancy-resources`).
- **Basis**: §5.7.5.1 states this as a design expectation. **Confirmation** experiment.
- **Confounder**: changing VGPR count changes bank behaviour; hold operand indices fixed.

### H4 — "ASYNC is capped at 16 threads/cycle/SIMD-pair"
- **Prediction**: `GLOBAL_LOAD_ASYNC_TO_LDS_B32` achieves at most half the per-lane rate of an
  equivalent `GLOBAL_LOAD_B32` + `DS_STORE_B32` pair in the bus-limited regime.
- **Experiment (design only)**: matched-footprint A/B, L2-resident data to remove HBM effects.
- **Compare**: `MI400_ADDRESSER_ASYNC_BW`, `MI400_SQ_SP_GL0_BUS_UTIL`.

### H5 — "Scalar loads must be hoisted"
- **Prediction**: `S_LOAD_B32` immediately followed by a consumer costs ~29 cycles; separating
  by ≥29 cycles of independent work makes it free at 1 wave/SIMD.
- **Experiment (design only)**: sweep the separation distance 0→40 instructions.
- **Basis**: §5.7.4 dependent repeat rate. **Confirmation** experiment.

---

## 11. Applicability

| Aspect | MI450 / XCD-ML | MI430 / XCD-HPC | Stepping |
|--------|----------------|-----------------|----------|
| VALU/WMMA repeat rates | **chip-split table** — use the MI450 columns | use the MI430 columns | **unknown** |
| FP64 / Int64 / Min-Max-64 / Mul_u64 | **32** | **1–4** | unknown |
| `V_WMMA_F64_16x16x4_F64` | **n/a** | 16 | unknown |
| SALU/SMEM rates (§5.7.4) | **not chip-split** in the source | same table | unknown |
| LDS rates (§5.7.6) | **not chip-split** | same table | unknown |
| LDS atomic unit counts | **not chip-split** | same | unknown |
| Buffer issue / coalescing (§5.7.7) | **not chip-split** | same | unknown |
| WGP-mode LDS limitation | applies (**MI400 is WGP-mode only**) | applies | — |
| Wave64 columns / CU-mode text | **inherited, not applicable** | inherited | — |

Only the §5.7.5 VALU table is chip-split. **Everything else in §5.7 is presented as common to
both parts**, which is itself a source assumption worth flagging.

---

## 12. Evidence classification

| Class | Content |
|-------|---------|
| **Source fact** | §§1–7 tables and quotations |
| **IMAGE-VERIFIED** | §3 VALU repeat-rate table (printed 233, 234); §2 SMEM notes (printed 233) |
| **`visual-review: pending`** | **NONE remaining.** §2 SALU table, §4 LDS table and §4.1 atomic-unit table were cleared in Batch 3 (see §19); **§3.2 Table 85 is RESOLVED and published in `mi400-valu-performance-classes`** (Batch 2/3, all cells read cell-by-cell at 300 dpi) |
| **Inference (labelled)** | §4.1 "48× faster" arithmetic and the restructuring advice; §6.1 "coalescing in one line"; §2 scalar-hoisting advice |
| **Example code** | none |
| **Measurement** | **none** |

---

## 13. Confidence

`source-reported`. Single source. Values carry the §5.7 vendor hedge
(*"approximate … may vary from product-to-product, and may vary depending on which SIMD is
used"*). Not `cross-checked` — no second source corroborates any rate here.

---

## 14. Unresolved questions

1. **Partition→address mapping for the 4-probe coalescing rule is not stated.** Blocks any
   a-priori stride recommendation.
2. ~~**Table 85 instruction→performance-class assignment** withheld pending image review of
   printed 235.~~ **CLOSED (Batch 2/3).** Printed 235 was rendered at 300 dpi in three bands
   and read cell-by-cell; Table 85 is fully transcribed in
   **`mi400-valu-performance-classes`** with no ambiguous cells remaining. See §16 row 2 and
   §17.
3. `HPCGP` column header (C4) — confirmed as printed; meaning unknown.
4. Why `V_WMMA_F16_16X16X128_FP8/BF8` (MI450 rate **8**) is *slower* than
   `V_WMMA_F16_16X16X64_FP8/BF8` (rate **4**) is expected — double K, double cycles — but
   `V_WMMA_F32_16x16x128_F8F6F4: only FP4` is **4**, i.e. same K at half the cost. The source
   does not explain the FP4 advantage beyond "DOT64 for I4, F6, F4".
5. **SWMMAC tension**: §5.7.5 says SWMMAC runs at *double* the rate of comparable WMMA, but the
   co-execution grids give SWMMA **fewer** issue slots. Unreconciled (see `mi400-valu-coexec`).
6. `LDS_DIRECT` has *"no specific performance target"* — unquantified.
7. `S_DELAY_ALU` correctness across intervening instructions is flagged **unverified in the
   source itself** (§5.7.8).
8. ECC effects on VALU behaviour (Chapter 10) **not read**.
9. §5.7.6's *"'Continuous rates' may require 2 waves to achieve due to limited size of `KMcnt`"*
   — `KMcnt` is the *scalar/message* counter; its relevance to **LDS** continuous rates is not
   explained. Possible source error; preserved.

---

# BATCH 2 UPDATES (2026-09-09)

Nothing above this line was altered. Three of the unresolved questions above are now closed or
narrowed.

## 15. Unresolved-question status changes

| # | Question | Batch 2 status |
|---|---|---|
| **2** | Table 85 instruction→performance-class assignment withheld pending image review of printed 235 | **CLOSED.** Printed 235 was rendered at 300 dpi in three bands and read cell-by-cell. Table 85 is fully transcribed in the new page **`mi400-valu-performance-classes`**, with **no ambiguous cells remaining**. |
| **3** | `HPCGP` column header (C4) — confirmed as printed; meaning unknown | **RESOLVED as a typo** for `XCD-HPC`. Rationale (single occurrence, adjacent to the correct spelling, matched independent/dependent column pair) is recorded in `mi400-corrections-ledger` §36 C4. **The header stays printed as-is with `[sic]`; only the interpretation is fixed.** |
| **8** | ECC effects on VALU behaviour (Chapter 10) **not read** | **CLOSED.** Chapter 10 was read and IMAGE-VERIFIED. See §16 below and the new page **`mi400-ecc-reliability`**. |
| **9** | §5.7.6 `KMcnt`↔LDS attribution (C14) | **RESOLVED as a source error.** `KMcnt` covers scalar-cache loads and `S_SENDMSG` (§4.3.7.2, printed 86–88); LDS is covered by `DScnt`. The published LDS rates are unaffected — **only the prose attribution is rejected, and no counter was renamed or re-bound.** See ledger §36 C14. |

Questions 1, 4, 5, 6 and 7 are **unchanged and remain open.**

## 16. ECC changes the VALU rate for ≤16-bit writes

§5.7.5 (printed 235, IMAGE-VERIFIED) ends with:

> "**See Error Correction Codes (ECC) for differences in behavior when ECC is present and
> enabled.**"

Chapter 10 supplies the answer:

> "**When ECC is present, the VALU runs at half rate for instructions that write 16-bits or
> less.**" — §10.1.6, printed 291 (physical 300), IMAGE-VERIFIED

| Condition | Effect on the §5.7.5 repeat rates in §3 above |
|---|---|
| VALU instruction with a **≤16-bit** VGPR destination, on ECC silicon (**MI450**) | **half rate** — the §3 table values do **not** apply as printed |
| VALU instruction with a **32-bit or wider** destination | §3 table values apply |
| **LDS** 16-bit indexed stores and atomics | explicitly **no** slowdown (§10.1.4) — the §4 LDS rates are unaffected |
| **Packed** 16-bit ops (`V_PK_*`, VOP3P), which write a full 32-bit DWORD | **NOT RESOLVED by the source.** No claim made. |

**No quantitative ECC penalty figure exists in the source** — "half rate" is the only
statement, and no cycle, nanosecond or bandwidth number is given. **None was invented.** Full
detail, including the `V_MOV_PRSV_B32` mechanism and the MI430 attribution gap (C16), is in
`mi400-ecc-reliability`.

## 17. Table 85 now published separately

Table 85 ("Performance Classes of VALU Instruction") is **not** duplicated into this page.
It lives in **`mi400-valu-performance-classes`**, which also carries the co-execution slot
table from the same printed page (now **IMAGE-VERIFIED**, `visual-pending` flag cleared).

**Why it matters here**: §3's repeat-rate table gives *rates by row label*
(e.g. "Trans F64" = 32/38 on MI450 vs 1/7 on MI430); Table 85 gives the *instruction membership*
of those rows. **Neither table is usable alone.** The cross-checks in
`mi400-valu-performance-classes` §1.2 and §2.4 confirm that the two tables' populations line up.

## 18. Scalar-side rates moved to a dedicated page

Per-instruction SALU execution times found in **§4.4.4** and **§4.4.8** (`S_ADD_U64`/`S_SUB_U64`
= **2 cycles**, `S_MUL` = **5 cycles**, SALU **float** = **4 cycles** vs **2** for others), plus
the SMEM `KMcnt` increment arithmetic, clause/arbiter-lock rules and scalar-prefetch rates, are
in the new page **`mi400-scalar-pipeline`**. They **complement** §2's §5.7.4 repeat-rate table
rather than replacing it: §5.7.4 gives *issue* repeat rates, §4.4.x gives *execution* cycle
counts. **The two are different quantities and are not merged.**

Note also, from §4.5.1 (printed 108–109): SMEM loads using the **`SCALE_OFFSET`** ISA bit
"**may** perform this operation over 2 cycles (**running these instructions at half rate**)" —
a half-rate case for scalar loads not present in the §5.7.4 table.

---

# BATCH 3 UPDATES — final wrap-up (2026-09-09)

## 19. §2 SALU/SMEM repeat-rate table — `visual-pending` flag **CLEARED**

Printed **232** (physical **241**) was image-verified at 300 dpi. **Every value in §2's table is
confirmed unchanged**; the only new information is structural (the three group-header rows and
the explicit `-` in the Branch/Control `Dependent` cells, both now noted in §2).

**All tables feeding this page are now IMAGE-VERIFIED**: §2 (printed 232) ·
§3 (printed 233–234) · §4 Table 86 + atomic-unit table (printed 236) ·
§3.2 Table 85 via `mi400-valu-performance-classes` (printed 235).
**This page carries no `visual-review: pending` flag anywhere.**

## 20. §5.6 fuse rate table — where it lives and why it is not duplicated here

The §5.6 **reduced-rate VALU (export-control fuse)** table on printed **228** was
**IMAGE-VERIFIED in Batch 3** and is published in **`mi400-valu-coexec` §4.3**, together with the
C15 arithmetic analysis (§4.3.1), the C24 missing-category record (§4.3.2) and the verbatim
fuse-category definitions (§4.3.3). **It is deliberately not duplicated here**, because it is not
an instruction *throughput* table in the sense of §§2–7: its published content is a set of
**slow-down multipliers** (`1 / 2 / 4 / 8`) selected by a boot-time fuse code, not a repeat rate.

**How the two interact — stated only at the level the source supports:**

| Question | Answer |
|---|---|
| Do the §3 VALU repeat rates already include a fuse derate? | **The source does not say.** §5.7.5's table is presented without reference to fuse state. **No composition rule is claimed.** |
| Which chip do the fuses apply to? | **UNDETERMINED (C3).** §5.6 opens *"These fuses do not exist in MI450 (XCD-ML), but do exist in MI430 (XCD-HPC)"*, while the table's own body says *"This table is only for MI450/XCD-ML"*. **No attribution is asserted.** |
| Can a fuse make anything faster? | **No.** `vector_derate = MAX(cc_gc_shader_rate_config.vector_rate, gc_user_shader_rate_config.vector_rate)` — the user register can only slow further. |
| Are `Texture` and `LDS` rates affected? | **No** — *"This rate reduction does not apply to Texture or LDS"* (§5.6, printed 227). So §4 (LDS) and §§5–6 (VMEM) here are fuse-independent. |
| Is FP64 always derated by `Rate64`? | **No** — *"Chips with very slow FP64 rates (e.g. GFX13 and MI400's XCD-ML/Arcadia are already 1/32 rate) **ignore the Vector64 fuse** for FP64"* (printed 229). This corroborates §3's MI450 FP64 repeat rate of **32**. |
| Which specific instructions map to which fuse category? | **BLOCKED.** *"For a list of specific VALU instructions and how they are affected by fuses see the table in: `//gfxip/mi400/doc/architecture/subsystem/SH/Feature_Specs/MI400_SH_Features.docx`"* (printed 229) — **not available**. See `tasks/spg-performance-opus/REQUIRED_EXTERNAL_SOURCES.md`. |

**No derated throughput number is published in this pack for any instruction**, on either chip.
