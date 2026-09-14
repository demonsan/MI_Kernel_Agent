---
{
  "id": "mi400-dependency-counters",
  "title": "Dependency and Completion Counters — and Why They Are Not PMCs",
  "type": "hardware",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "dependency",
    "counters",
    "loadcnt",
    "storecnt",
    "dscnt",
    "kmcnt",
    "asynccnt",
    "tensorcnt",
    "xcnt",
    "xack",
    "waitcnt",
    "scoreboard",
    "interlock",
    "sched-mode",
    "not-pmc"
  ],
  "ip_blocks": [
    "SQ",
    "SP",
    "UTCL0",
    "TDM",
    "LDS"
  ],
  "sources": [
    "spg-mi400"
  ],
  "related": [
    "spg-performance-index",
    "mi400-issue-arbitration",
    "mi400-gpr-banking",
    "mi400-instruction-latency",
    "mi400-memory-ordering-barriers",
    "mi400-async-multicast-paths",
    "mi400-tdm-sync",
    "mi400-pattern-spg-stalls",
    "mi400-pattern-translation",
    "mi400-technique-pmc-strategy",
    "mi400-pmc-records",
    "mi400-corrections-ledger",
    "mi400-scalar-pipeline",
    "mi400-wmma-hazards",
    "mi400-cache-scope-temporal-hints",
    "mi400-valu-coexec"
  ]
}
---

# Dependency and Completion Counters — and Why They Are Not PMCs

## 0. THE CRITICAL DISTINCTION (read this first)

**Everything on this page is wave-private architectural state, not performance-monitoring
hardware.**

| | Dependency / completion counters (this page) | PMC / Perfmon registers (`mi400-pmc-records`) |
|---|---|---|
| Purpose | **Enforce correctness**: block issue until a hazard clears | **Observe** activity for profiling |
| Scope | **Per wave** (one exception: `TENSOR_SIMD_CNT`, per SIMD) | Per block instance (WGP / SE / channel) |
| Read by | The wave itself, via `S_WAIT_*CNT` / `S_WAIT_ALU` | Host profiler via selector-programmed registers |
| Width | 1–6 bits, saturating-by-stall | Wide accumulating counters |
| Has an `event_name`? | **No such concept** | Yes — **unknown/`null` in this pack** |
| Has a `selector`? | **No such concept** | Yes — **unknown/`null` in this pack** |
| Can be summed over time? | No — it is an outstanding-op level, not an event count | Yes |

> **HARD RULE APPLIED IN THIS PASS**: *no* PMC selector or event binding was derived from any
> name on this page. `TENSORcnt`, `ASYNCcnt`, `LOADcnt`, `XCNT`, `VA_VDST`, `VM_VSRC`,
> `SA_SDST` are **not** hardware event names. Any future record that appears to bind one of
> these must be rejected.
>
> Corroborating source evidence: SPG **§8, printed 287 (physical 296)** states the counter list
> lives in a *different* document — `GFX12_SH_perfcounter_users_guide.docx` — which is **not**
> among the available sources. The SPG is therefore **not** a PMC-binding source. That is *not*
> evidence that named events do not exist.

Two further safeguards: a coverage family is **not** guaranteed to consume exactly one
hardware counter register, and a per-block register budget alone does **not** guarantee that a
profiling pass is schedulable.

---

## 1. Subject and IPs

Hazard-resolution machinery: the memory dependency counters, the ALU dependency counters, the
per-wave scoreboard, the conservative per-instruction-class wait table, and expert scheduling
mode.
**IPs**: SQ (wave controller, scoreboard, counters), SP (VALU/SALU completion), UTCL0
(translation ⇒ XACK/XNACK ⇒ XCNT), TDM, LDS.

---

## 2. Memory dependency counters (SOURCE FACT)

§3.1 Table 10, printed 27–28 (physical 36–37); §4.3.7.2, printed 86–90 (physical 95–99).

> *"These counters **count instructions, not threads**."* — §4.3.7.2, printed 86
> *"Hardware prevents these counters from overflowing by **stalling the issue** of any
> instruction that by incrementing the counter would cause it to overflow."*

| Counter | Bits | Increments on | Decrements on | Wait instruction |
|---------|------|---------------|---------------|------------------|
| `LOADcnt` | 6 | vector-memory **load** or **atomic-with-return** (VIMAGE/VBUFFER/FLAT/Scratch/Global) issued; also `GLOBAL_INV` | *"when that instruction **and those before it** have completed"* | `S_WAIT_LOADCNT` |
| `STOREcnt` | 6 | vector-memory **store** or **atomic-without-return**; also `GLOBAL_WB`/`WBINV` | *"when the data has been written to the memory hierarchy level **specified in the SCOPE bits**"* | `S_WAIT_STORECNT` |
| `DScnt` | 6 | every LDS instruction; **also every Flat instruction** | LDS loads/atomic-with-return: data returned to VGPRs. LDS stores: data written to LDS. Flat: when the **LDS portion** completes | `S_WAIT_DSCNT` |
| `KMcnt` | 5 | **+1** for 32-bit-and-smaller scalar loads, **+2** for larger; **+1** per `S_SENDMSG` | −1 per DWORD returned from the scalar data cache; −1 when a message is sent out of the WGP | `S_WAIT_KMCNT` |
| `ASYNCcnt` | 6 | each async memory load or store issued | each operation completed | `S_WAIT_ASYNCCNT` |
| `TENSORcnt` | 6 | each TDM transfer issued | each operation completed | `S_WAIT_TENSORCNT` |
| `XCNT` | 6 | memory instruction issued | address **translated** (XACK or XNACK returned). *"Decrements in issue-order for VMEM ops, but **out of order for SMEM ops**."* | `S_WAIT_XCNT` |
| `VM_VSRC` | 4 | VMEM instruction wins arbitration | instruction has **read all of its VGPR sources** | (via `S_WAIT_ALU`) |
| `VA_VDST` | 5 | each VALU instruction issued | instruction writes its results to GPRs | (via `S_WAIT_ALU`) |

`S_WAIT_*CNT <N>` waits for the named counter **≤ N** (not just ==0), and the wave is
*"effectively asleep (inactive, unable to issue instructions)"* while waiting
(§4.3.7, printed 85 / physical 94).

> **`S_WAIT_*CNT <N>` also performs an `S_WAIT_XCNT <N>`.** — §4.3.7 Table 35, printed 85.
> **But see §2.3 — this implied XCNT wait does not cover TDM.**

`S_WAITCNT` (no suffix) is marked **DEPRECATED** in Table 35: *"Acts like S_WAIT_IDLE … will be
removed in the near future."*
`S_WAIT_IDLE` waits for **all** counters: both dependency counters and memory counters
(`LOADcnt, STOREcnt, ASYNCcnt, TENSORcnt, XCNT, KMcnt, DScnt`) — §4.3.7.4, printed 91.

### 2.1 Which instruction uses which counter (SOURCE FACT)

§4.3.7.2 table, printed 88 (physical 97):

| Instruction | GPR read done | VGPR write done | SGPR write done |
|-------------|---------------|-----------------|-----------------|
| Loads: image, buffer, scratch, global (+inv) | `VM_VSRC` | `LOADcnt` | — |
| **Flat Load** | `VM_VSRC` | **`LOADcnt` AND `DScnt`** | — |
| Stores: image, buffer, scratch, global (+wb/wbinv) | `VM_VSRC` | `STOREcnt` | — |
| **Flat Store** | `VM_VSRC` | **`STOREcnt` AND `DScnt`** | — |
| Scalar cache load & messages | — | — | `KMcnt` |
| LDS | `VM_VSRC` | `DScnt` | — |
| `S_BARRIER_SIGNAL_ISFIRST`, `S_BARRIER_LEAVE`, `S_GET_BARRIER_STATE` | — | — | `KMcnt` |

**New for MI400** (§4.3.7.2, printed 88):

| Opcode | Encoding | Dependency tracking |
|--------|----------|--------------------|
| `S_WAIT_ASYNCCNT` | SOPP | `ASYNCcnt` |
| `S_WAIT_TENSORCNT` | SOPP | `TENSORcnt` |
| `GLOBAL_LOAD_ASYNC_TO_LDS_B{*}` | VGLOBAL | `ASYNCcnt` |
| `GLOBAL_STORE_ASYNC_FROM_LDS_B{*}` | VGLOBAL | `ASYNCcnt` |
| `CLUSTER_LOAD_B{*}` | VGLOBAL | **`LOADcnt`** (to VGPRs) |
| `CLUSTER_LOAD_ASYNC_TO_LDS_B{*}` | VGLOBAL | **`ASYNCcnt`** |
| `TENSOR_LOAD_TO_LDS` | VIMAGE | `TENSORcnt` |
| `TENSOR_STORE_FROM_LDS` | VIMAGE | `TENSORcnt` |
| `DS_ATOMIC_ASYNC_BARRIER_ARRIVE_B64` | VDS | **`ASYNCcnt`** |
| `DS_ATOMIC_BARRIER_ARRIVE_RTN_B64` | VDS | **`DScnt`** |

> **Note the pairing trap**: the two barrier-arrive opcodes differ by **one word** in the
> mnemonic and use **different counters**. `..._ASYNC_BARRIER_ARRIVE_B64` → `ASYNCcnt`
> (and *"is kept in-order with async-loads"*, §4.9.9 printed 193);
> `..._BARRIER_ARRIVE_RTN_B64` → `DScnt`.

### 2.2 Required dependency waits (SOURCE FACT)

§4.3.7.2 Table 36, printed 88 (physical 97):

| First instruction | Second instruction | Required |
|-------------------|-------------------|----------|
| SMEM reads memory, writes SGPRs | uses those SGPRs | `S_WAIT_KMCNT==0` |
| LDS op reads LDS | Buffer or Flat/Scratch/Global **writes** LDS | `S_WAIT_DSCNT==0` (**WAR hazard**) |
| VMEM read → VGPRs or LDS | reads those VGPRs or LDS | `S_WAIT_LOADCNT` |
| VMEM writes VGPRs to memory | VALU/VMEM overwrites those source VGPRs | **Hardware prevents this** |
| Flat reads data → VGPRs, LDS | uses that data | `S_WAIT_LOADcnt/STOREcnt` **and** `DScnt` |
| Flat reads into a VGPR | Flat reads into the **same** VGPR | `S_WAIT_LOADcnt/STOREcnt` and `DScnt` (**WAW**) |
| `S_SENDMSG` that returns data | uses that data | `S_WAIT_KMcnt==0` |

**SMEM out-of-order caveat** (§4.3.7.2.1, printed 89): *"SMEM instructions return out of order
**even to the same address**, so the only sensible way to use the counter is:
`S_WAIT_KMcnt <= 0`."* Partial `KMcnt` waits on SMEM are **incorrect**.

**Store→load same-address is safe** (§4.3.7.2.2, printed 89): *"There is also no hazard between
a memory store to one memory location followed by a load from the same location (if both are
from the same wave) — the load and store to the same address stay in order."*
Also: *"There is no hazard on issuing a memory store followed by a subsequent instruction
overwriting the source GPRs."*

**Flat WAW trap** (§4.3.7.2.3, printed 89) — SOURCE EXAMPLE, reproduced as a *hazard*
illustration, not as recommended code:
```
    A: flat_load_B32 v10, v[0:1]
    B: flat_load_B32 v10, v[2:3]
```
*"if 'A' reads from vector memory, while 'B' reads from LDS, it is likely B completes first,
and then A overwrites the data from B causing a Write-After-Write hazard."*

### 2.3 XCNT / XACK — translation, NOT data (SOURCE FACT, high-value)

`XCNT` counts *"memory instructions issued but have **not yet translated addresses**
(responded with XACK or XNACK)"* — §3.1 Table 10, printed 28.

Corroboration: the §5.7.9 latency row `Global → s_wait_xcnt` is annotated **"hit UTC-L0"**
(printed 240, IMAGE-VERIFIED) — UTC-L0 is the translation cache, not a data cache.

| Row | Wave32 waitstates | Note |
|-----|------------------|------|
| `Global → s_wait_xcnt` | **Load: 46, Store: 55** | hit UTC-L0 |
| `Global load → s_wait_loadcnt` | **68** | hit VMEM-cache |
| `Global store → s_wait_loadcnt` *(sic — see C5)* | **300** | VMEM cache is write-thru |

**⇒ XACK ≈ 46–55 cycles; data ≈ 68 cycles. XACK is NOT data visibility.**

Also (§6.9-related, printed 240 and §4.3.7): *"VMEM operations can return 'done' (decrement
`LOADcnt`/`STOREcnt`) **before or after** XACK/XNACK. For this reason, any time a user executes
`s_wait_*cnt <N>` on `STOREcnt` or `ASYNCcnt` (including `s_wait_idle`…) hardware
automatically waits on `STOREcnt` or `ASYNCcnt`."* And: *"'Done' … may be returned before or
[after XACK] … `S_WAIT_XCNT N` to keep the appearance of being in-order."*

> #### TDM EXCEPTION — `S_WAIT_XCNT` cannot observe TDM
> *"Note that Tensor ops (include load & store) **do not increment XCNT**, and XACK/xnack-error
> from TDM **does not decrement XCNT**."* — §4.10.1, printed 199 (physical 208)
>
> Rationale given by the source: the wave must be able to enter the trap handler before
> tensor load/store have XACK'd.
>
> **Consequence**: the TDM issue-to-XACK limits (3/wave via `TENSOR_WAVE_CNT`, 6/SIMD via
> `TENSOR_SIMD_CNT` — §4.10.8, printed 207) are enforced by hardware but are **not observable
> or waitable by the shader**. Only `S_WAIT_TENSORCNT` (issue-to-**completion**, capacity 63)
> is exposed. See `mi400-tdm-sync`.

`S_GETREG_B32` and `S_SETREG_B32` both **wait for `XCNT==0`** before issuing (§5.3.1.3,
printed 219).

---

## 3. ALU dependency counters (SOURCE FACT)

§5.3.1.3, printed 217 (physical 226). *"These are the major counters."*
Source cross-reference given: `//gfxip/gfx12/doc/architecture/subsystem/SH/GFX12_data_dependency.docx`
(**not available**).

> **`visual-review: pending` is CLEARED — IMAGE-VERIFIED in Batch 3.** Printed 217
> (physical 226) was rendered at 300 dpi in two overlapping bands and read cell-by-cell
> (`images/spg_printed217_phys226_band{1,2}of2_300dpi.png`; footer `217 of 339`). The table is a
> plain **4-column** grid (`Counter` / `Name` / `Max` / `Notes`) with **9 rows, no merged cells
> and no blank cells**. **Every `Name`↔`Max` association below matches the image exactly**, so
> the Phase-1 reading-order inference was correct. See §16.

| Counter (name) | Max | Meaning |
|----------------|-----|---------|
| `SA_SDST` | 15 | SALU SGPR writes pending, **except to M0**. *"Implies SCC as well (even if EXEC or M0 is dest if SCC set)."* `S_ROUND_MODE` and `S_DENORM_MODE` increment **no** counter. |
| `SA_EXEC` | 3 | SALU writes to EXEC not yet complete. *"Any instruction which increments `SA_EXEC` also increments `SA_SDST`."* |
| `SA_M0` | 1 | SALU M0 writes. *"Any instruction which increments `SA_M0` also increments `SA_SDST`."* |
| `VM_VSRC` | 15 | VMEM instructions issued but not yet read VGPRs |
| `VA_SDST` | 15 | outstanding VALU writes to SGPRs **other than VCC** |
| `VA_SSRC` | 7 | # of SGPR/M0/EXEC instruction reads pending |
| `VA_VCC` | 7 | flag: all VALU SDST writes are to VCC and nothing else (optimizes the unused carry-out case) |
| `VA_EXEC` | 3 | VALU writes to EXEC (`v_cmpx`) issued but not complete |
| `VA_VDST` | 31 | VALU instructions issued but not complete **regardless of whether they write VGPRs** |

Increment at issue; decrement at completion (writes results) **or at source read** for
`VM_VSRC` and `VA_SSRC`.
*"`VM_VSRC` is shared by LDS (indexed) and Texture (image, buffer, flat, scratch, global) and
those two **execute out of order**."*

> **Width inconsistency (C1)**: §4.3.7.2 lists `VM_VSRC` size **4** and `VA_VDST` size **5**
> bits (max 15 and 31 — consistent with the Max column here). §4.3.7.4 adds: *"the `VM_VSRC`
> counter is 4 bits, but the **wait field** for `VM_VSRC` is only 3 bits. The value 7 means
> **don't wait** on `VM_VSRC`, 6 means wait for `VM_VSRC <= 6`."* Counter width ≠ wait-field
> width — a real trap for tooling.

### 3.1 The wave scoreboard (SOURCE FACT)

§5.3.1.2, printed 216–217 (physical 225–226).

- Each wave has a scoreboard tracking destination SGPRs/VGPRs of *"a few previous
  instructions"*, preventing back-to-back dependent issue faster than the ALU can process.
- When a VALU instruction issues, **the time when it produces a result is recorded**.
- `S_DELAY_ALU` consults the scoreboard: if issuing now would stall, the instruction is
  delayed, and *"other waves (which by definition are not dependent) may issue instructions to
  fill the ALU pipeline."*
- **Scope limit**: *"This scoreboard **only** tracks: SALU writing SGPRs that feed into SALU or
  VALU instructions, and VALU writing VGPRs that feed into VALU ops. Hardware interlocks
  protect memory instruction sources from being overwritten before they are read."*
- **XDL fidelity caveat**: *"XDL (WMMA, SWMMAC) instructions are recorded as **TRANS**
  instructions in the scoreboard (used by `s_delay_alu`). In the VALU, XDL and TRANS ops can
  complete **out of order** and the scoreboard does not understand this. However since the
  scoreboard is entered in FIFO order and entries are removed as their timers reach zero this
  is not a big loss of fidelity."*

### 3.2 Hardware interlocks (SOURCE FACT)

§5.3.1.1, printed 216: SALU SGPR reads consult a scoreboard of outstanding SALU **and** VALU
ops that write SGPRs or EXEC; on dependency *"the instruction pipeline stalls for that
instruction type."* The VALU has forwarding logic for SGPR results and stalls when needed; it
also checks VGPR reads for dependency and stalls until resolved.

§5.3.1.3: *"This is a **conservative** check: **the actual source & dest GPRs are not
compared**."* This is the origin of *false* dependency stalls — and the motivation for expert
mode (§5).

### 3.3 Per-instruction-class conservative wait table

§5.3.1.3. **The wait table itself is printed 218–219 (physical 227–228)** — printed 217
(physical 226) carries §5.3.1.3's *counter* table (`Counter/Name/Max/Notes`, §3 above), not this
one. The earlier "printed 217–219" citation conflated the two.

> **`visual-review: pending` is CLEARED — IMAGE-VERIFIED (Batch 4).**
> **IMAGE-VERIFIED 2026-09-09: cell-for-cell agreement with printed 218–219 (physical
> 227–228) at 300 dpi. No value or condition changed.** Both page footers (`218 of 339`,
> `219 of 339`) re-confirm `printed = physical − 9`. Images:
> `tasks/visual-verification-followup-opus/images/spg_printed218_phys227.png`,
> `spg_printed219_phys228.png`. Detail: §17.
>
> The condensation below was **expanded** in Batch 4 — four instruction-class rows that the
> earlier condensation dropped are now present, and per-condition qualifiers are restored
> verbatim. **No previously published condition was found to be wrong.**

| Instruction | Conservative wait conditions |
|-------------|------------------------------|
| SALU | `VA_SDST==0` if SA rd/wr sgpr **not VCC, s_movrel** [verbatim comma — the exclusion list is *"not VCC"* and *"not s_movrel"*; those two cases are handled by the next row]; `VA_VCC==0` if SA rd/write VCC or `s_movrel`; `VA_EXEC==0` if SA rd/write EXEC; `SA_M0==0` if is `s_movrel` or SALU-float, or to/from/swap_global, or `s_mov_indexed` if reads M0; `VA_SSRC==0` |
| SMEM | `SA_SDST==0 \|\| SDST_is_SMEM==1`; `SA_M0==0`; `VA_SDST==0`; `VA_VCC==0`; `VA_SSRC==0` |
| VALU | `SA_SDST==0` if valu writes sgpr/VCC, or rd SCC *(+ EXEC (salu could rd EXEC) - or EX can fix this)*; `SA_EXEC==0`; `SA_M0==0` if `v_movrel`/swap-rel or to/from_global/simd; **`VM_VSRC==0`**; `VA_EXEC==0` if `readfirstlane`; **`VA_VCC==0` if `v_div_fmas*`**; `SM_SSRC==0` *: EX actually stalls VALU, no ctr. if valu writes SGPR* |
| VMEM-tex & Flat | `SA_SDST==0`; `SA_EXEC==0`; `SA_M0==0`; `VA_EXEC==0`; **`VA_VDST==0`** *(unqualified)*; `VA_SDST==0`; `VA_VCC==0`; `VM_VSRC==0` **if prev was LDS** |
| LDS (indexed) | `SA_EXEC==0`; `SA_M0==0` *only if "add_tid" instructions*; `VA_EXEC==0`; **`VA_VDST==0`** *(unqualified)*; `VM_VSRC==0` **if prev was VMEM-TA** |
| Branch / Message | `SA_SDST==0` if uses SCC or VCCZ (branch); `SA_EXEC==0` (branch, message); `SA_M0==0` (message); `VA_EXEC==0` (branch, message); `VA_VCC==0` (branch on VCCZ) |
| SendmsgRTN | `SA_SDST==0`, `SA_EXEC==0`, `SA_M0==0`, `VA_VDST==0`, `VM_VSRC==0`, `VA_VCC==0`, `VA_EXEC==0`, `VA_SSRC==0` — *i.e. every counter* |
| Internal (immediate) | `HOLD_CNT==0` (if `ttrace_en`) — *"`hold_cnt` relates to a pipe stage in the instruction arbiter"* |
| `S_GET_BARRIER_STATE`, `S_GET_LOCK_STATE` *(merged cell — one condition set for both)* | `SA_M0==0`; `SA_SDST==0`; `VA_SDST==0`; `VA_SSRC==0` |
| `s_barrier_signal_isfirst`, `s_try_lock`, `s_alloc_vgpr` *(merged cell — one condition set for all three)* | `SA_M0==0`; `SA_SDST==0` *(to know SCC won't change)* |
| `s_barrier_signal`, `s_barrier_init`, `s_wakeup_barrier`, `s_unlock` *(merged cell — one condition set for all four)* | `SA_M0==0` |
| `s_barrier_join` | `SA_M0==0`, `joinPending==0` |
| `s_barrier_wait` | `joinPending==0` |
| `s_barrier_leave` | `SA_SDST==0`, `joinPending==0` |
| **SMEM then VMEM**, **VMEM then SMEM** *(merged cell — one condition for both orderings)* | **`XCNT==0`** |
| **`TENSOR_*`** | *"Same as VMEM, but doesn't use any VGPRs, and EXEC is ignored."* — then `SA_SDST==0`; `SA_EXEC==0`; `SA_M0==0` |

Rows are in **source order**. The last two rows (`SMEM then VMEM`/`VMEM then SMEM` and
`TENSOR_*`) are printed in **red** in the source, the same colour used elsewhere for
MI450-specific material; the source supplies **no legend** for it here, so **no meaning is
assigned** (same discipline as C18).

**Performance meaning (SOURCE FACT)**: every VMEM/Flat and every LDS-indexed instruction waits
for **`VA_VDST==0`** — i.e. *all* outstanding VALU instructions must have written results
before any memory instruction issues. This is a **whole-pipe drain**, not a per-register check,
and it is the single largest documented source of false serialization between VALU and memory
work in a wave.

> **Structural, not data, dependencies — read this before acting on a counter stall.**
> This table records CONSERVATIVE (structural) wait conditions per §5.3.1.3. The conditions
> compare instruction encodings only — they do NOT compare actual source/destination register
> numbers. Therefore, waits triggered by these conditions are structural false dependencies
> (the hardware checks encoding fields, not register identity), not true data dependencies.
> This distinction is critical for optimization: a dependency-counter stall caused by
> `VA_VDST==0` may be a scheduling artifact, not a real data hazard.

This is the source's own framing, not an inference: §5.3.1.3 states *"This is a **conservative**
check: **the actual source & dest GPRs are not compared**."* (printed 217, IMAGE-VERIFIED).

### 3.4 SETREG/GETREG special rules (SOURCE FACT)

§5.3.1.3, printed 219:
- `S_GETREG_B32` **does not wait for idle**. User must `S_WAIT_ALU 0` before `S_GETREG_B32` on
  `STATUS`, `STATE_PRIV`, `EXCP_FLAG_PRIV`, `EXCP_FLAG_USER`. (§5.7.9.1 also lists
  `SCRATCH_BASE`.)
- Both `S_GETREG_B32` and `S_SETREG_B32` wait for `XCNT==0` and increment `SA_M0`, waiting for
  it to be zero before issuing.
- `S_WAIT_ALU` on `SA_SDST`, `S_WAIT_IDLE` and `S_GETREG` all wait on `JOIN_PENDING==0`.
- `S_SETREG_B32` waits: `MODE`/`SCHED_MODE` — nothing before, `SA_SDST==0` after;
  `STATE_PRIV` — all counters (ALU + memory + joinPending) **but not StoreCnt** before, ALU
  zero after; other state — ALU counters zero before **and** after.

---

## 4. `S_WAIT_ALU` encoding (SOURCE FACT)

§4.3.7.4 Table 37, printed 91 (physical 100). SIMM16 fields, bits 15→0:

`va_vdst | va_sdst | va_ssrc | hc | rsvd | vm_vsrc | va_vcc | sa_sdst`

*"Some wait values are smaller than the counters: the max 'wait' value means **don't wait on
this counter**."*

`S_WAIT_ALU` is listed as an **internal-only opcode**: *"For debug or when `SCHED_MODE!=0`."*

---

## 5. Expert Scheduling Mode (SOURCE FACT + explicit warning)

§4.3.7.4, printed 90–92 (physical 99–101).

> *"This feature disables hardware mechanisms which ensure data dependencies are resolved and
> turns that responsibility over to the shader program. **Incorrect use of this feature may
> produce incorrect results. Use at your own risk.**"*

| `SCHED_MODE` | Behaviour |
|--------------|-----------|
| 0 | Normal — all hardware data-dependency checks apply |
| 1 | **Full expert mode** — disables checks against `VA_VDST`, `VA_SDST`, `VA_SSRC`, `VA_VCC`, `VM_VSRC`, `SA_SDST`. *"This mode is considered **experimental and should not be used**. It is not well tested and is quite complex to use."* |
| 2 | Disable **only** `VA_VDST` and `VM_VSRC` checks |
| 3 | Reserved |

- Waves begin in normal mode; enter via `S_SETREG SCHED_MODE`.
- **Always checked regardless of `SCHED_MODE`**: `SA_M0`, `SA_EXEC`, `VA_EXEC` — *"since these
  are exact checks and bad things happen if these are not resolved. There's **no performance
  advantage** to be had by letting software skip those waits."*
- *"When in expert mode, phrases in the preceding text stating '**there is no hazard**' **do
  not apply**."*
- *"**It is not sufficient to wait a certain number of cycles** to know a dependency has been
  resolved."*

**Performance meaning**: mode 2 targets exactly the `VA_VDST`/`VM_VSRC` whole-pipe drains
identified in §3.3 — the highest-value, lowest-risk expert setting. Mode 1 is
source-discouraged.

**Related VALU ordering caveat** (§4.3.7.1, printed 86 / physical 95): VALU issues and executes
in order but returns *done* out of order across Core/Side-Macc, Trans-Macc, DP-macc and
XDL-macc. *"This is important if the shader program uses 'expert mode' or waits for a non-zero
number of VALU instructions to be outstanding."* Special case: an XDL instruction whose
destination has **≥8 VGPRs** decrements `VA_VDST` **after** all earlier instructions, because
it uses all VGPR banks and forces total order.

---

## 6. Bottleneck symptoms

| Symptom | Mechanism | Section |
|---------|-----------|---------|
| Memory instruction cannot issue although its operands are ready | `VA_VDST==0` drain required for all VMEM/Flat/LDS | §5.3.1.3 |
| `S_WAIT_KMCNT` appears with partial counts and behaves nondeterministically | SMEM returns out of order — only `<=0` is valid | §4.3.7.2.1 |
| Wave sleeps ~46–55 cycles before a load's data is even requested | XCNT / translation stage | §5.7.9 |
| Store visible far later than a load (300 vs 68) | VMEM cache is **write-through** | §5.7.9 |
| TDM in-flight limit reached but nothing to wait on | TDM XACK stage is invisible to `S_WAIT_XCNT` | §4.10.1 |
| Flat instruction retires "twice" at different times | Flat increments **both** `DScnt` and `LOADcnt`/`STOREcnt`, decremented at different times | §4.3.7.2.3 |
| Corrupted VGPR with two Flat loads to the same dest | Flat WAW hazard (LDS half completes before VMEM half) | §4.3.7.2.3 |
| Issue stalls at a fixed outstanding-op count | counter saturation (`LOADcnt` 63, `KMcnt` 31, `SA_M0` 1, …) — hardware stalls issue to prevent overflow | §4.3.7.2 |

---

## 7. Relevant existing PMC coverage IDs

**All `binding_status: unbound`; `event_name`, `selector`, `raw_units`, `normalization`,
`aggregation_scope` all `null`.** These are the families that would *observe* the effects
described above — they are **not** these counters.

| Concern | Coverage record ID | Block |
|---------|-------------------|-------|
| Time waves spend blocked on data | `MI400_SQG_WAVE_DEPENDENCY_WAIT` | MI400-SQG |
| Time waves spend waiting to issue | `MI400_SQG_WAVE_ISSUE_WAIT` | MI400-SQG |
| Time waves spend executing | `MI400_SQG_WAVE_EXEC` | MI400-SQG |
| VMEM issue backpressure | `MI400_SQ_VMEM_STALL` | MI400-SQ |
| VALU issue backpressure | `MI400_SQ_VALU_STALL` | MI400-SQ |
| Measured VMEM load latency | `MI400_SQG_VMEM_LOAD_LATENCY` | MI400-SQG |
| Translation behaviour behind XCNT | `MI400_UTCL0_HIT_MISS`, `MI400_UTCL0_UTCL1_LATENCY` | MI400-GL0-UTCL0 |
| UTCL1 behaviour | `MI400_UTCL1_REQUESTS`, `MI400_UTCL1_LATENCY`, `MI400_UTCL1_RESPONSES` | MI400-UTCL1 |
| TDM instruction activity at the addresser | `MI400_ADDRESSER_TENSOR_INSTR` | MI400-GL0-UTCL0 |
| Async bandwidth at the addresser | `MI400_ADDRESSER_ASYNC_BW` | MI400-GL0-UTCL0 |

> **No new PMC record was created for any counter on this page, and no existing record was
> re-bound.** In particular, `MI400_ADDRESSER_TENSOR_INSTR` is a coverage family about TDM
> activity — it is **not** `TENSORcnt` and must never be described as reading it.

---

## 8. Diagnostic hypotheses and controlled experiments

**None executed. No GPU access. No measured value appears on this page.**

### H1 — "`VA_VDST==0` drain is the dominant false dependency in mixed VALU/VMEM loops"
- **Prediction**: a loop alternating VALU and independent global loads runs measurably slower
  than the same loop with VALU and loads **grouped** into runs, because each memory issue
  drains the VALU pipe.
- **Experiment (design only)**: A/B interleaved vs. grouped scheduling, identical instruction
  multiset, identical addresses. Compare `MI400_SQ_VMEM_STALL`,
  `MI400_SQG_WAVE_DEPENDENCY_WAIT`.
- **Second arm**: repeat with `SCHED_MODE=2` (disables `VA_VDST`/`VM_VSRC` checks) — §4.3.7.4
  predicts the interleaved case should recover. **Correctness must be independently verified**;
  expert mode can silently produce wrong results.
- **Falsifier**: no difference between interleaved and grouped ⇒ the drain is being hidden by
  other resident waves; reduce occupancy and retry.

### H2 — "XACK latency and data latency are separable stages"
- **Prediction**: `S_WAIT_XCNT 0` after a global load unblocks ≈46 cycles (load) while
  `S_WAIT_LOADCNT 0` unblocks ≈68, under UTC-L0 and VMEM-cache hits.
- **Experiment (design only)**: identical load, A/B the wait instruction, measure with an
  in-kernel clock read. Warm both the translation cache and the data cache first.
- **Compare**: `MI400_UTCL0_HIT_MISS` (to confirm the translation hit) and
  `MI400_SQG_VMEM_LOAD_LATENCY`.
- **Basis**: §5.7.9 states both numbers; this is a **confirmation** experiment, and the source
  hedge ("approximate, may vary … depending on which SIMD is used") applies.

### H3 — "TDM XACK pressure is invisible to the shader"
- **Prediction**: a wave issuing TDM ops back-to-back stalls at **3 outstanding** with **no**
  `S_WAIT_*` able to report it; `S_WAIT_XCNT 0` returns immediately and does not change the
  stall point.
- **Experiment (design only)**: issue 4+ `TENSOR_LOAD_TO_LDS` with no waits; timestamp each
  issue. Then insert `S_WAIT_XCNT 0` between them and confirm the stall pattern is unchanged.
- **Basis**: §4.10.1 (TDM does not touch XCNT) + §4.10.8 (3/wave to XACK).

### H4 — "Flat dual-counter split is observable as a WAW hazard"
- **Prediction**: the §4.3.7.2.3 two-`flat_load`-same-VGPR sequence yields nondeterministic
  results when one lane set maps to LDS and the other to global.
- **Status**: this is a **correctness** experiment reproducing a source-described hazard, not a
  performance experiment. It should be run only in a disposable context.

---

## 9. Applicability

| Aspect | MI450 / XCD-ML | MI430 / XCD-HPC | Stepping |
|--------|----------------|-----------------|----------|
| All memory dependency counters and widths | applies | applies | **unknown** |
| `S_WAIT_ASYNCCNT` / `S_WAIT_TENSORCNT` / `S_WAIT_XCNT` | "Added" for MI400 (§1.1 change list, printed ~5) | same | unknown |
| TDM does not use XCNT | applies | applies | unknown |
| `SCHED_MODE` 0/1/2 | applies | applies | unknown |
| §5.7.9 latency numbers | table is **not** chip-split (unlike §5.7.5) | same table | unknown |
| `TENSOR_STOP`/`TENSOR_SAVE` counter rows in §4.10.1 | **removed in MI450** — inherited text | same statement | MI450 explicit |

**Stepping**: §§3.1, 4.3.7, 5.3.1 carry **no** A0/B0 label. Do not assume B0.

---

## 10. Evidence classification

| Class | Content |
|-------|---------|
| **Source fact** | All tables in §§2–5, all quotations |
| **Inference (labelled)** | §3.3 "whole-pipe drain" characterization of `VA_VDST==0`; §5 "mode 2 is the highest-value setting" |
| **Example code** | §2.2 Flat WAW snippet — reproduced **as a hazard**, explicitly not recommended code |
| **Measurement** | **none** |
| **Visual-review pending** | **NONE remaining.** **§3 counter table: CLEARED** — IMAGE-VERIFIED in Batch 3, all 9 rows' `Name`↔`Max` association confirmed correct (see §16). **§3.3 wait table: CLEARED** — IMAGE-VERIFIED in Batch 4 on printed **218–219** (physical 227–228) at 300 dpi, cell-for-cell, **no value or condition changed**; the condensation was expanded by four rows (see §17). |

---

## 11. Confidence

`source-reported`. Single source. §2.3 latency rows are **IMAGE-VERIFIED** (printed 240);
the **§3 counter table is IMAGE-VERIFIED** (printed 217, Batch 3 — see §16). The **§3.3
per-instruction-class wait table is IMAGE-VERIFIED** (printed **218–219**, Batch 4 — see §17).
**Every table on this page is now image-verified; no `visual-review: pending` flag remains
anywhere on it.**

---

## 12. Unresolved questions

1. `VM_VSRC` presented as **Max 15** (§5.3.1.3) and **Size 4** (§4.3.7.2) with a **3-bit** wait
   field (§4.3.7.4). Consistent numerically but presented inconsistently (C1).
2. `SM_SSRC` appears once, in the VALU wait row (*"EX actually stalls VALU, no ctr"*), and is
   **never defined**. Unresolved.
3. `HOLD_CNT` is described only as *"a pipe stage in the instruction arbiter"* — no width, no
   wait instruction.
4. `joinPending` / `JOIN_PENDING` is used as a wait condition but never given a width or a
   counter definition.
5. The `Global store → s_wait_loadcnt` row (300 cycles) names **loadcnt** for a store (C5).
   Probable source typo for `storecnt`; **preserved verbatim, not corrected.**
6. The authoritative dependency document
   (`GFX12_data_dependency.docx`, chapter 3) and the XNACK feature spec
   (`MI400_SH_Xnack_Replay.docx`, §2.1) are cited by the SPG but **not available** — several
   "additional waits on `XCNT==0`" are therefore incompletely enumerated here.
7. No PMC coverage family in the pack observes counter *saturation* specifically.

---

# BATCH 2 ADDITIONS (2026-09-09)

From SPG **§3.4.9 "Scheduling Mode"** (printed 43 / physical 52) and **§4.5.2** (printed 110 /
physical 119) — both `NOT-REVIEWED` after Batch 1. Nothing above this line was altered.

> **PMC guard restated.** Everything below is wave-private scoreboard state or a mode register.
> **No PMC event, event name, selector or block is created, renamed or bound.** All 13 blocks /
> 74 records remain `binding_status: unbound`.

## 13. `SCHED_MODE` — the full register, including `DISABLE_XDL_ARB_STALL`

Batch 1 recorded `SCHED_MODE`'s expert-mode behaviour from §4.3.7.4. §3.4.9 gives the **register
definition**, including a **second field** that Batch 1 did not have.

> "`SCHED_MODE` can be written to **allow a shader to disable some of the hardware
> data-dependency enforcement to allow potentially faster execution but requires the shader to
> prevent data hazards for the relaxed rules.**
> **While in the trap handler (priv==1), hardware dependency-checking behaves as if
> `SCHED_MODE` is set to zero (non-expert mode).** The trap handler can read the `SCHED_MODE`
> register and sees the true value, and can write `SCHED_MODE` to any value."
> — §3.4.9, printed 43 (physical 52)

| Field | Bits | Value | Meaning (verbatim) |
|---|---|---|---|
| `DEP_MODE` | 1:0 | 0 | "normal mode (full h/w dependency checking)" |
| | | 1 | "Expert mode: **many h/w dependency counters disabled**" |
| | | 2 | "**Disable `VA_VDST` and `VM_VSRC`** — only these counters are disabled, others are still enforced by hardware." |
| | | 3 | "Reserved." |
| `DISABLE_XDL_ARB_STALL` | 2 | 0 | "normal" |
| | | 1 | "**disable SQ arb stalling after each XDL-WMMA (16bit and smaller). Allows a wave to issue multiple back-to-back WMMA's (up to around 5), but likely prevents any co-execution.**" |

> "**This should have been in bit4, and the register spec erroneously refers to this as
> `DISABLE_VALU_ARB_STALL`.**"
> "If you must try this, more information can be found in:
> `//gfxip/gfx12/doc/architecture/subsystem/SH/GFX12_data_dependency.docx`"
> — §3.4.9, printed 43

### 13.1 Three things this adds

1. **`DEP_MODE == 2` is the safe middle setting.** Batch 1 recorded only "expert mode" (`==1`),
   which the source itself calls *"experimental and should not be used"* (§4.3.7.4). Mode **2**
   is narrower and better specified: it disables exactly **`VA_VDST`** and **`VM_VSRC`** and
   leaves every other interlock enforced. For a kernel whose only false dependencies are
   VALU-write-to-VGPR-destination and VMEM-source hazards, mode 2 is a far smaller risk than
   mode 1. **The source does not recommend either; it only defines them.**
2. **`DISABLE_XDL_ARB_STALL` is a distinct, WMMA-specific lever** — see `mi400-wmma-hazards` §3,
   where it is shown to reduce the MI450 `V_NOP` hazard distance from 9→1 and 8→0, at the cost
   of co-execution. Note both hedges in the source's own wording: *"up to **around** 5"* and
   *"**likely** prevents any co-execution"*. Neither is a firm bound.
3. **Trap handlers always run in non-expert mode.** Relaxed dependency rules do **not** apply
   inside the trap handler, regardless of `SCHED_MODE`. Any expert-mode reasoning stops at the
   trap boundary.

> **Naming hazard, recorded**: the register spec calls bit 2 `DISABLE_VALU_ARB_STALL`, and the
> SPG says that name is **erroneous** and the bit position *"should have been bit4"*. If tooling
> is written against the register spec rather than the SPG, **the name and the intended position
> both differ**. Logged in `mi400-corrections-ledger` alongside C16–C23.

## 14. `KMcnt` increment arithmetic (§4.5.2) — completes the counter table

Batch 1's §2 counter table gave `KMcnt` a width of **5 bits** and its coverage (scalar constant
cache loads and `S_SENDMSG`). §4.5.2 supplies the **increment rule**, which Batch 1 lacked:

> "• `KMcnt` is **incremented by 1** for every fetch of a **single DWORD**, or **cache
>   invalidates**.
> • `KMcnt` is **incremented by 2** for every fetch of **two or more DWORDs**.
> • `KMcnt` is **decremented by an equal amount** when each instruction completes."
> — §4.5.2, printed 110 (physical 119)

**`KMcnt` is the only dependency counter in this document that increments by more than 1 per
instruction.** Every other counter in §2 increments by exactly one per tracked operation.

> "Because the instructions can return out-of-order, **the only sensible way to use this counter
> is to implement `S_WAIT_KMCNT 0`**… **Cache invalidate instructions are not known to have
> completed until the shader waits for `KMcnt==0`.**" — §4.5.2, printed 110

**`KMcnt` therefore admits no partial wait**, unlike `LOADcnt` (which decrements in order, per
§2.4 printed 26). Full detail, including the in-flight-load consequence, is in
`mi400-scalar-pipeline` §2.

**Prefetch does not touch `KMcnt` or `XCNT`** — "They do not use `KMcnt` (and not `Xcnt`)"
(§4.5.1, printed 109). There is consequently **no wave-visible completion signal for scalar
prefetch at all**, structurally the same blind spot as the TDM issue-to-XACK stage (§V2a in
`SEMANTIC_VERIFICATION.md`). See `mi400-scalar-pipeline` §4.4.

## 15. C1 status update

Unresolved question 1 above (C1: `VM_VSRC` "Max 15" vs "Size 4" vs a 3-bit wait field) is now
tracked as **RESOLVED** in `mi400-corrections-ledger` §36: 4 bits ⇒ max 15, so the two agree,
and the load-bearing third value is the **3-bit `S_WAIT_ALU` wait field** (expressible waits
0–7 against a counter that reaches 15). All three numbers are recorded in §2/§3 above; nothing
was changed.

---

# BATCH 3 UPDATE — final wrap-up (2026-09-09)

## 16. §5.3.1.3 counter table — `visual-pending` flag **CLEARED**

Printed **217** (physical **226**) was rendered at 300 dpi in two overlapping bands and read
with image input. The last un-verified table feeding this page is now closed.

| Check | Result |
|---|---|
| Table shape | **4 columns × 9 data rows** (`Counter` / `Name` / `Max` / `Notes`). No merged cells, no blanks. |
| Column association | **CONFIRMED CORRECT.** The Phase-1 inference from linearized reading order matched the image on **all 9 rows**: `SA_SDST` 15 · `SA_EXEC` 3 · `SA_M0` 1 · `VM_VSRC` 15 · `VA_SDST` 15 · `VA_SSRC` 7 · `VA_VCC` 7 · `VA_EXEC` 3 · `VA_VDST` 31. |
| Risk retired | The "mis-attribution of a `Max` value to the wrong counter" risk recorded since Phase 1 **did not materialise**. |
| `Counter` column (prose names, newly captured) | `SALU SGPR writes pending` · `SALU EXEC writes pending` · `SALU M0 writes pending` · `VMEM not read Vector sources` · `VALU SGPR writes pending` · `VALU Scalar reads pending` · `VALU SGPR writes only VCC` · `VALU EXEC writes pending` · `VALU VGPR writes pending` |
| C1 | **unchanged — RESOLVED.** The image confirms `VM_VSRC` Max **15** in this table, consistent with §4.3.7.2's 4-bit width. The 3-bit `S_WAIT_ALU` wait field remains the load-bearing third number. |
| C12 | **unchanged — UNRESOLVED.** The image confirms `VA_SDST` Max **15** and `VA_SSRC` Max **7**, so §5.7.9.1's prose figure of **7** in-flight VALU→SGPR writes still matches `VA_SSRC` rather than the semantically-matching `VA_SDST`. **Neither value is asserted as "the" limit.** Image verification could not resolve this — it is a prose-vs-table semantic mismatch. |

**Newly captured from the same image** (was already in the text layer, now visually confirmed and
worth stating because it constrains `S_DELAY_ALU` use):

> "**XDL (WMMA, SWMMAC) instructions are record as TRANS instructions in the scoreboard (used by
> `s_delay_alu`).**" — §5.3.1.2, printed 217, rendered in **red on a pale highlight** in the
> source (unlegended; **no meaning assigned to the highlight**, per the C18 discipline). The
> sentence continues: *"In the VALU, XDL and TRANS ops can complete out of order and the
> scoreboard does not understand this. However since the scoreboard is entered in FIFO order and
> entries are removed as their timers reach zero this is not a big loss of fidelity."*
> Verbatim as printed, including *"are record as"* `[sic]`.

**No value on this page changed.** The flag was cleared, not the data.

---

## 17. §5.3.1.3 conservative wait table — `visual-review: pending` **CLEARED** (Batch 4)

**IMAGE-VERIFIED 2026-09-09: cell-for-cell agreement with printed 218–219 (physical 226–228 range
rendered; the table occupies physical 227–228) at 300 dpi. No value or condition changed.**

Images: `tasks/visual-verification-followup-opus/images/spg_printed217_phys226.png`,
`spg_printed218_phys227.png`, `spg_printed219_phys228.png`. Footers `217/218/219 of 339`
re-confirm `printed = physical − 9` for a **fourth** time.

### 17.1 Citation correction (structural, no value affected)

The §3.3 heading previously cited **printed 217–219**. The image shows the wait table begins on
printed **218** and ends on printed **219**; printed **217** holds §5.3.1.3's *counter* table
(§3/§16) and the §5.3.1.2 scoreboard prose. **Corrected to 218–219.** This also corrects
`PENDING_VISUAL_REVIEW.md`'s Batch-3 claim that "printed 217–218" closed both tables: only the
printed-217 counter table was rendered in Batch 3.

### 17.2 The four load-bearing rows — verified with extreme care

| Row | Question | Image result |
|---|---|---|
| **VMEM-tex & Flat** | Does it say `VA_VDST==0`? Any qualifiers? | **`VA_VDST==0`, YES, and it is UNQUALIFIED.** It sits in a plain 8-item list; the *only* qualified item in the cell is the last, `VM_VSRC==0 if prev was LDS`. |
| **LDS (indexed)** | Is the first condition `VA_VDST==0`? Does `VM_VSRC==0` carry *"if previous was VMEM-TA"*? | `VA_VDST==0` is present and **unqualified** (it is the 4th line, not the 1st — the cell reads `SA_EXEC==0` / `SA_M0==0` *only if "add_tid" instructions* / `VA_EXEC==0` / `VA_VDST==0` / `VM_VSRC==0 if prev was VMEM-TA`). **`VM_VSRC==0` does carry *"if prev was VMEM-TA"*** — confirmed verbatim. |
| **VALU** | `VM_VSRC==0`? Does `VA_VCC==0` carry *"if `v_div_fmas*`"*? | **Both YES.** `VM_VSRC==0` appears unqualified; `VA_VCC==0 if v_div_fmas*` verbatim. |
| **`TENSOR_*`** | *"Same as VMEM, but does not use any VGPRs, and EXEC is ignored"*? | **Substantively YES; wording is *"doesn't"*, not *"does not"*.** Verbatim: *"Same as VMEM, but doesn't use any VGPRs, and EXEC is ignored."* followed by `SA_SDST==0` / `SA_EXEC==0` / `SA_M0==0`. |

**A layout trap that the image resolves.** In the `LDS (indexed)` cell, the italic qualifier
*only if "add_tid" instructions* and the next condition `VA_EXEC==0` are rendered **on the same
physical line**. A reader of the linearized text could bind `VA_EXEC==0` into the `add_tid`
qualifier. The image shows they are **separate conditions**; the existing transcription had
already split them correctly.

### 17.3 Merged cells (newly recorded)

The `Instruction` column contains **four multi-instruction merged cells**, each mapping several
opcodes onto **one** condition set: `S_GET_BARRIER_STATE`+`S_GET_LOCK_STATE`;
`s_barrier_signal_isfirst`+`s_try_lock`+`s_alloc_vgpr`;
`s_barrier_signal`+`s_barrier_init`+`s_wakeup_barrier`+`s_unlock`; and
`SMEM then VMEM`+`VMEM then SMEM` → `XCNT==0`. `Branch / Message` is a **single** label wrapped
over two lines, **not** a merged cell. The `Counter wait (conservative)` column has **no** merged
cells. No blank or illegible cells anywhere.

### 17.4 Completeness gaps closed (no correction — omission)

The Batch-1 condensation dropped **four** instruction-class rows: `SendmsgRTN`,
`S_GET_BARRIER_STATE`/`S_GET_LOCK_STATE`, `s_barrier_signal_isfirst`/`s_try_lock`/`s_alloc_vgpr`,
and `s_barrier_signal`/`s_barrier_init`/`s_wakeup_barrier`/`s_unlock`. It also dropped four
in-cell qualifiers (the VALU `SA_SDST` parenthetical and the `SM_SSRC` gloss, the
`Branch / Message` `(branch)`/`(branch, message)` tags, and the `hold_cnt` gloss). **All are now
restored.** `SendmsgRTN` is notable in its own right: it waits on **every** counter — the
strictest row in the table.

### 17.5 One wording-fidelity fix

The SALU row's first condition is printed *"`VA_SDST==0` if SA rd/wr sgpr **not VCC, s_movrel**"*
— a **comma-separated exclusion list**. The condensation rendered it *"not VCC **or** `s_movrel`"*,
which an English reader can parse as *"…not VCC, **or** [if it is] `s_movrel`"* — the opposite
sense. The comma is now preserved verbatim with a bracketed reading note. **This changes no
counter, threshold or value; it removes an ambiguity in a qualifier.** Logged as a
transcription-fidelity fix, not a source correction — the source is not in error here.

### 17.6 What did NOT change

Every counter name, every `==0` condition, every "if prev was …" qualifier and the whole
`TENSOR_*` sentence were already correct. **No downstream page depends on a changed value**, so
no downstream flagging was required. In particular H1 (`VA_VDST==0` drain) and the `SCHED_MODE=2`
argument in §5 are **strengthened**, not disturbed: `VA_VDST==0` is confirmed unqualified on
*both* the VMEM-tex & Flat and LDS (indexed) rows.
