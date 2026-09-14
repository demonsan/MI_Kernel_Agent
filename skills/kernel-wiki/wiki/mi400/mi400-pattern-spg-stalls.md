---
{
  "id": "mi400-pattern-spg-stalls",
  "title": "Pattern — SPG-Documented Stall Symptoms, Hypotheses and Experiments",
  "type": "pattern",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "pattern",
    "symptom",
    "stall",
    "diagnosis",
    "triage",
    "experiment",
    "hypothesis",
    "tuning",
    "bottleneck"
  ],
  "ip_blocks": [
    "SQ",
    "SQG",
    "SP",
    "SPI",
    "LDS",
    "TCP",
    "GL1C",
    "GL2C",
    "UTCL0",
    "TDM"
  ],
  "sources": [
    "spg-mi400"
  ],
  "related": [
    "spg-performance-index",
    "mi400-issue-arbitration",
    "mi400-gpr-banking",
    "mi400-dependency-counters",
    "mi400-valu-coexec",
    "mi400-instruction-throughput",
    "mi400-instruction-latency",
    "mi400-occupancy-resources",
    "mi400-memory-ordering-barriers",
    "mi400-async-multicast-paths",
    "mi400-technique-pmc-strategy",
    "mi400-pmc-records",
    "mi400-pattern-occupancy",
    "mi400-pattern-lds-conflicts",
    "mi400-pattern-multicast"
  ]
}
---

# Pattern — SPG-Documented Stall Symptoms, Hypotheses and Experiments

## Purpose and scope

A triage table linking an **observed symptom** to the **SPG-documented mechanism** that can
cause it, the **PMC coverage family** that would discriminate it, and a **controlled experiment
design**.

> **Every experiment on this page is a DESIGN ONLY.**
> **No GPU was accessed. No benchmark was run. No throughput, bandwidth, latency or occupancy
> number on this page or on any page it references was measured.** All quantitative values are
> **source-reported vendor estimates** carrying the Chapter 5 hedge
> (*"estimates and are not guaranteed to be maintained in any specific scenario"*).

> **Every PMC family named below is `binding_status: unbound`** — `event_name`, `selector`,
> `raw_units`, `normalization` and `aggregation_scope` are all `null`. `pmc_plan.py` will
> return `refused_configs: true` for all of them. **No executable rocprof configuration can be
> produced from this page.** Naming a family here is a statement about *what would discriminate
> the hypothesis*, not a claim that it is collectable today.

---

## 1. Triage order

The SPG's own structure suggests this order, cheapest discriminator first:

```
1. Is the wave resident?            -> mi400-occupancy-resources     (SPI RESOURCE_* families)
2. Is it issuing?                   -> mi400-issue-arbitration       (SQ *_STALL, SQG WAVE_ISSUE_WAIT)
3. Is it blocked on a counter?      -> mi400-dependency-counters     (SQG WAVE_DEPENDENCY_WAIT)
4. Is the rate below the table?     -> mi400-instruction-throughput  (SQ IPC, FLOP_IOP)
5. Is it a bank/port conflict?      -> mi400-gpr-banking             (NO PMC family exists - gap)
6. Is it a data-path limit?         -> mi400-async-multicast-paths   (GL0/GL1C/GL2C families)
7. Is it synchronization?           -> mi400-memory-ordering-barriers (SPI RESOURCE_BARRIER)
```

---

## 2. Symptom → mechanism → discriminator table

### S1 — IPC below 1 with a single hot wave

| Field | Content |
|-------|---------|
| **Mechanism (source)** | Instruction fetch: IS supplies 4 DWORDs/cycle to each of **two** waves, not 8 to one. Sustained 1 IPC only up to **~2.08 DWORDs/instruction**. 3-DWORD instructions: **16 per 23 cycles (0.69 IPC)**; 4-DWORD: **4 per 7 cycles (0.57 IPC)**. |
| **Citation** | §5.7.1, printed 231 (physical 240) |
| **Discriminator** | `MI400_SQ_IPC` rises toward 1 when a **second** wave is co-resident on the SIMD |
| **Experiment** | Identical dependency structure, three encoding widths (VOP2 / VOP3 / VOP3+literal); sweep waves/SIMD 1→2 |
| **Falsifier** | 1-wave and 2-wave IPC identical ⇒ not front-end |
| **Fix if confirmed** | Raise occupancy to ≥2 waves/SIMD, or reduce literal/VOP3 usage in the hot loop |

### S2 — IPC below 1 with many resident waves

| Field | Content |
|-------|---------|
| **Mechanism (source)** | Back-end: dependent repeat rates (main pipe **5**, trans **8**, FP64 MI450 **37**), or the conservative counter waits |
| **Citation** | §5.7.5 printed 233–234 (IMAGE-VERIFIED); §5.3.1.3 printed 217–219 (**IMAGE-VERIFIED** — counter table on printed 217 in Batch 3, conservative wait table on printed 218–219 in Batch 4) |
| **Discriminator** | `MI400_SQG_WAVE_DEPENDENCY_WAIT` high vs `MI400_SQG_WAVE_ISSUE_WAIT` high |
| **Experiment** | Sweep waves/SIMD 1→8; §5.7.5.1 predicts **5 waves** saturates a dependent `V_FMA_F32` chain |
| **Fix if confirmed** | Increase ILP in the loop body, or raise occupancy toward 5 waves/SIMD |

### S3 — Rate below the §5.7.5 table with high occupancy and no `S_WAIT_*`

| Field | Content |
|-------|---------|
| **Mechanism (source)** | VGPR bank conflict (multiple operands from one bank ⇒ multi-cycle read); source-cache port conflict (**+1 cycle**); SGPR bank conflict (**+1 cycle**) |
| **Citation** | §5.3.2, printed 219–220 |
| **Discriminator** | **NONE — no PMC coverage family for GPR bank/port conflicts exists in the reviewed material.** This is a gap in the reviewed extraction, **not** proof that no such event exists. `MI400_LDS_BANK_CONFLICT` is an **LDS** family and must **not** be substituted. |
| **Experiment** | A/B operand VGPR indices spread across banks vs. spaced 8 apart (period-8 reading — itself an **inference**); defeat source-cache reuse with fresh operands |
| **Caution** | This experiment tests an inference about the bank mapping, not a source-stated formula |

### S4 — Memory instructions each preceded by a long bubble

| Field | Content |
|-------|---------|
| **Mechanism (source)** | `VALU ⇒ VGPR *⇒ VMEM` = **16 waitstates**, `*` = **any** VGPR. Every VMEM/Flat and LDS-indexed op waits `VA_VDST==0` — a **whole-VALU-pipe drain**, address-blind. |
| **Citation** | §5.7.9 printed 239 (IMAGE-VERIFIED); §5.3.1.3 printed 217–218 (**IMAGE-VERIFIED**, Batches 3–4; the `VA_VDST==0` drain condition is confirmed **unqualified** on both the VMEM-tex & Flat and LDS (indexed) rows) |
| **Discriminator** | `MI400_SQ_VMEM_STALL` + `MI400_SQG_WAVE_DEPENDENCY_WAIT` |
| **Experiment** | A/B **interleaved** vs **grouped** VALU and independent global loads, identical instruction multiset. Second arm: `SCHED_MODE=2` (disables `VA_VDST`/`VM_VSRC`) |
| **⚠ Safety** | Expert mode can silently produce wrong results (§4.3.7.4). **Verify correctness independently in any `SCHED_MODE!=0` arm.** |
| **Fix if confirmed** | Group memory operations (§5.3.6 advises this independently for translation reasons) |

### S5 — ~8-cycle bubble after every scalar address computation

| Field | Content |
|-------|---------|
| **Mechanism (source)** | *"Hardware **cannot forward** data from an SALU instruction into an SMEM instruction … **any SALU followed by an SMEM incurs around an 8-cycle delay**."* Address-blind. *"Other waves may use these cycles."* |
| **Citation** | §5.3.4 printed 221; §5.7.9 printed 239 (`sa_sdst` = 8) |
| **Discriminator** | `MI400_SQ_SALU_STALL`, `MI400_SQG_INSTR_MIX_SALU` |
| **Experiment** | Sweep separation 0→12 instructions between the SALU and the dependent SMEM; then sweep waves/SIMD 1→4 at separation 0 |
| **Fix if confirmed** | Hoist and batch scalar address math; rely on other waves to fill |

### S6 — Reduction kernel orders of magnitude slower than expected

| Field | Content |
|-------|---------|
| **Mechanism (source)** | LDS has **1 atomic unit per CU** for F32-Add, PK_ADD_F16/BF16 and F64-Add (vs **32** for Int32). 3-cycle pipeline, one lane per 3 cycles ⇒ `DS_ADD_F32` repeat rate **96**, dependent **~130**. *"does not optimize for independent lanes"* |
| **Citation** | §5.7.6, printed 236 (physical 245) |
| **Discriminator** | `MI400_LDS_BW` low while `MI400_LDS_BANK_CONFLICT` is **flat** — the tell is that it is slow at **conflict-free** addresses |
| **Experiment** | 2×2: {`DS_ADD_F32`, `DS_ADD_U32`} × {conflict-free stride-4 B, all-same-bank stride-256 B} |
| **Falsifier** | `DS_ADD_F32` address-sensitive ⇒ the 1-unit model is wrong |
| **Fix if confirmed** | Restructure to `DS_*PERMUTE_B32` / DPP tree reduction (repeat rate **3**) with a single atomic per wave — a **~32×** instruction-level difference (inference from the unit counts) |

### S7 — Occupancy lower than VGPR arithmetic predicts

| Field | Content |
|-------|---------|
| **Mechanism (source)** | Binding constraint may be wave slots (**C2: 0..9 vs 0..15, unresolved**), LDS 2 KB granularity, the 32-workgroup WGP limit, or the 64-named-barrier WGP pool |
| **Citation** | §5.2.3 printed 215; §3.3.4 printed 36; §2.2 printed 24; §4.3.6.2 printed 76 |
| **Discriminator** | The SPI `RESOURCE_*` set is **exactly** the discriminator: `MI400_SPI_RESOURCE_WAVESLOT_FULL` vs `_VGPR_PRESSURE` vs `_LDS_FULL` vs `_BARRIER` vs `_TG_LIMIT` vs `_WAVE_LIMIT` |
| **Experiment** | Sweep VGPR cap 256→16 and watch for an occupancy **plateau** — the plateau value resolves **C2** |
| **Value** | Would resolve a genuine ambiguity in the source. Record as `experimental`, **never** promote to `source-reported`. |
| **Budget caveat** | MI400-SPI has a **6-register budget** but **12** coverage records — these cannot all be collected in one pass, and a family is not guaranteed to cost exactly one register |

### S8 — Async/TDM copy fails to overlap with math

| Field | Content |
|-------|---------|
| **Mechanism (source)** | (a) ASYNC peak is **16 threads/cycle/SIMD-pair**; (b) TDM in-flight is **3/wave, 6/SIMD to XACK** — and that XACK stage is **not observable** because TDM does not use `XCNT`; (c) *"Tensor (TDM) ops go through the VMEM-ARB (TX) FIFO … they can get stalled behind other VMEM ops"* |
| **Citation** | §5.7.7 printed 237; §4.10.8 printed 207 (IMAGE-VERIFIED); §4.10.1 printed 199; §4.10.8 printed 208 |
| **Discriminator** | `MI400_ADDRESSER_ASYNC_BW`, `MI400_ADDRESSER_TENSOR_INSTR`, `MI400_SQ_VMEM_STALL` |
| **Experiment** | Sweep outstanding TDM descriptors 1→4 per wave; the stall should appear at **3** with **no** `S_WAIT_*` able to report it (`S_WAIT_XCNT 0` returns immediately) |
| **Fix if confirmed** | Spread TDM issues across more waves (the SIMD limit is 6, wave limit 3) rather than deepening per-wave pipelining |

### S9 — Multicast amplification below expectation

| Field | Content |
|-------|---------|
| **Mechanism (source)** | *"MI400's GL1 can merge **at most 5 requests** together into a data return, so this can achieve at most **5× data return amplification**."* Plus: waves must use the **same M0** or *"the loads may not be combined"*; and timeouts split the broadcast. |
| **Citation** | §4.9.8, printed 192 (physical 201) |
| **Discriminator** | `MI400_GL1C_MULTICAST_BW`, `MI400_GL1C_MULTICAST_TIMEOUT`, `MI400_GL1C_MULTICAST_LATE_ARRIVAL` — the source notes the **shader** gets no timeout notification, but GL1C has coverage for it |
| **Experiment** | Sweep M0 mask population k = 1…16; look for steps at multiples of **5** in GL2 request count |
| **Fix if confirmed** | Size cluster broadcast groups to **≤5 consumers per merge**; consider `M0[16]` early timeout when arrival is skewed |
| **Budget caveat** | GL1C budget is **4 total** (ledger item 7) but **6** coverage records exist ⇒ multiple passes required |

### S10 — Direct copy not engaging despite "correct" alignment

| Field | Content |
|-------|---------|
| **Mechanism (source)** | Two separate causes: (a) TDM first tile dimension in the **129–255 B dead zone** — the rule is *"128B, or greater than or equal to 256B"*, **not** ≥128 B; (b) *"Due to limitations on the number of outstanding direct copies … a direct-copy compliant operation **may or may not** follow the optimized path."* |
| **Citation** | §4.10.2 printed 201–202 (IMAGE-VERIFIED); §4.9.9.1 printed 194 |
| **Discriminator** | `MI400_GL0_HIT_MISS` / `MI400_GL0_CAPACITY_STALL` on a resident **victim** working set — direct copy should not disturb WGP$ |
| **Experiment** | Sweep first tile dimension {64, 128, 160, 192, 224, 256, 320} B at fixed total bytes; expect **non-monotonic** WGP$ disturbance |
| **Confounder** | Keep concurrent copies low so cause (b) does not mask cause (a) |
| **Value** | Would raise `mi400-corrections-ledger` item 2 to `experimental` corroboration |

### S11 — Cluster kernel dominated by synchronization

| Field | Content |
|-------|---------|
| **Mechanism (source)** | Workgroup barrier **~11** waitstates; cluster barrier **~30** (WGP0) to **81** (WGP8) |
| **Citation** | §5.7.9, printed 240 (IMAGE-VERIFIED) |
| **Discriminator** | `MI400_SQG_WAVE_ISSUE_WAIT`, `MI400_SPI_RESOURCE_BARRIER`, `MI400_SPI_WG_CLUSTER_COMMIT` |
| **Experiment** | A/B barrier scope `-1` vs `-3` at matched semantics; sweep sync frequency |
| **⚠ Caveat** | **C6** — 30 + 7×8 = 86 ≠ 81. Treat 30 and 81 as **two anchor points**, not a linear model |
| **Fix if confirmed** | Use workgroup scope wherever cluster-wide agreement is not required |

### S12 — Store-heavy kernel stalls at the end

| Field | Content |
|-------|---------|
| **Mechanism (source)** | `Global store → s_wait_loadcnt` = **300** waitstates, *"VMEM cache is write-thru"* — vs **68** for a load return. Additionally the wave holds its full VGPR allocation while waiting. |
| **Citation** | §5.7.9 printed 240 (IMAGE-VERIFIED); §3.3.2.1 printed 32 |
| **Discriminator** | `MI400_SQG_WAVE_DEPENDENCY_WAIT`, `MI400_GL2C_UTIL`, `MI400_SPI_WAVE_DISPATCH` |
| **Experiment** | A/B terminal `S_SENDMSG` VGPR-dealloc before the final store wait; measure wave launch rate |
| **Source rationale (verbatim)** | *"**Releasing the VGPRs while waiting may allow a new wave to allocate them and start earlier.**"* |
| **Note** | The source row names `loadcnt` for a store (**C5**) — probable typo for `storecnt`. Use `STOREcnt` and record the discrepancy. |

### S13 — Divergent region not free despite `EXEC==0`

| Field | Content |
|-------|---------|
| **Mechanism (source)** | Skipping is **counter-gated**: VMEM skips only if `LOADcnt/STOREcnt/ASYNCcnt/TENSORcnt == 0` (FLAT also needs `DScnt==0`); LDS only if `DScnt==0`. **WMMA never skips. TDM never skips.** Skipping after `V_CMPX` is *"timing-dependent"*. |
| **Citation** | §3.2.2.1, printed 29 (physical 38) |
| **Discriminator** | `MI400_SQG_WAVE_DIVERGENCE`, `MI400_SQ_IPC` |
| **Fix (source's own advice, verbatim)** | *"It is recommended to use **CBRANCH** to rapidly skip over code (more than a few instructions) when it is likely that the EXEC mask is zero."* |

### S14 — VALU rate collapses in divergent code even where EXEC is stable

| Field | Content |
|-------|---------|
| **Mechanism (source)** | Two compounding costs: *"**SALU instructions which set EXEC incur an extra cycle** before the next VALU **regardless of how much time passes**"*, **and** *"SALU/VALU instructions which change EXEC **invalidate the VALU's source-operand cache for that wave**."* `V_READLANE`/`V_READFIRSTLANE` act as if they changed EXEC. |
| **Citation** | §5.7.9.1 printed 240 (IMAGE-VERIFIED); §5.3.2 printed 220 |
| **Discriminator** | `MI400_SQ_IPC`, `MI400_SQG_WAVE_EXEC` |
| **Experiment** | Difference-of-differences: {high operand reuse, no reuse} × {neutral EXEC write present, absent} — isolates the cache effect from the unconditional extra cycle |
| **Fix if confirmed** | Hoist EXEC manipulation out of inner loops; prefer `V_CMPX` (0-waitstate fast-forward into any VALU using EXEC as mask) over `S_MOV EXEC` |

### S15 — Kernel produces wrong results only at high optimization

| Field | Content |
|-------|---------|
| **Mechanism (source)** | *"**The VALU cannot detect hazards between co-executing XDL instructions and core/side/trans ops.**"* Software must issue `V_NOP`s or independent VALU ops equal to the earlier instruction's co-execution cycles. multi→single and multi→multi are exposed; single→multi is safe; trans→core/side is hardware-handled. |
| **Citation** | §5.3.5.2.2, printed 223 (IMAGE-VERIFIED); §4.3.7.3, printed 90 |
| **Discriminator** | **None — this is a correctness defect, not a performance signature.** |
| **Action** | **Do not reproduce the bug.** Verify statically that the toolchain inserts the padding, then measure the **cost** of that padding. |

### S16 — Hang or data corruption when using cluster loads

| Field | Content |
|-------|---------|
| **Mechanism (source)** | **TDM** cluster load (`D#.workgroup_mask != 0`) outside a cluster: *"MI450/MI430 **did not implement the logic to force waves not in a cluster to downgrade** these to non-cluster loads, so they **may cause a hang or data corruption**."* ISA `CLUSTER_LOAD_*` **does** downgrade safely — **different behaviour, do not merge**. |
| **Citation** | §4.10, printed 198 (physical 207); §4.9.8, printed 192 |
| **Discriminator** | **None — do not attempt to reproduce.** |
| **Action** | Static guard: `D#.workgroup_mask` must be **0** whenever `IB_STS2.clusterID == 0`. Table 80: *"This field must be zero when not in a cluster."* |
| **Stepping** | Unfixed on **both** MI450 and MI430; *"Arcadia may fix this GL1…TBD"* |

---

## 3. Source-provided example patterns (quoted, not authored here)

### 3.1 Cache invalidation race — §9.1, printed 288 (physical 297)

The source presents a **deliberately broken** sequence and then its fix:

> *"`Scalar_read AddrN` / `Vmem_write AddrN` / `Dcache_invalidate` / `Waitcnt == 0` /
> `Scalar_read AddrN`* … *The problem is that the `Dcache-invalidate` (scalar cache) **may occur
> before the vmem-write has completed**. Another thread may sneak in after the invalidate and
> cause the old data to be brought back into cache before the write-data has updated memory.
> **The solution … is simply to add a `waitcnt 0` after the `vmem write` and before the
> `dcache_invalidate`.**"*

> ⚠ **The first form is an ANTI-PATTERN reproduced only to name the hazard.** It must never be
> extracted as recommended code. Note also that it uses the **deprecated** `S_WAITCNT` spelling
> (§4.3.7 Table 35 marks `S_WAITCNT` *"DEPRECATED … will be removed in the near future"*).
> Related source fact: the scalar data cache is **read-only and not coherent** with L0/L1 vector
> caches (§4.3.7.2.1, printed 89).

### 3.2 ALU "waterfalling" — §9.2, printed 288–289 (physical 297–298)

The source gives a waterfall loop for per-lane-indexed operands
(`V_READFIRSTLANE` → `V_CMPX_EQ` → op → `S_AND_NOT2_WREXEC_B64` → `S_CBRANCH_EXECNZ`),
costing one iteration per **distinct** index value.

> **Two caveats recorded, not silently inherited:**
> 1. The listing uses `S_MOV_B64 S2, EXEC` and 64-bit EXEC saves — **wave64-shaped register
>    usage in a wave32-only part**. Treat as **inherited example text**, not MI400-verified code.
> 2. Its cost interacts with S14: each `V_CMPX` iteration writes EXEC, so each iteration pays
>    the source-cache invalidation. **The waterfall cost is not just "one pass per distinct
>    index"** — that is an inference, but it follows directly from §5.7.9.1.

---

## 4. Experiments explicitly NOT proposed

| Item | Reason |
|------|--------|
| TDM cluster load outside a cluster (S16) | Documented **hang / data corruption** hazard |
| XDL/core-side hazard reproduction (S15) | Silent wrong answers; static verification is the correct instrument |
| Cross-wave handoff without a barrier | Silent corruption; a lint over disassembly is appropriate instead |
| Racy single-barrier double-buffered TDM | Build only the correct two-barrier version and measure its cost |
| `STOREcnt` scope probe as a *guarantee* test | An apparent pass proves nothing — the architecture permits but does not require wider visibility |
| Any `SCHED_MODE=1` (full expert mode) arm | Source: *"considered experimental and should not be used … not well tested"* |
| Near/far SIMD latency (~2 clk) | An **open TODO in the source**; SIMD placement is not controllable from HIP |

---

## 5. Applicability

Symptoms S1–S5, S7, S13, S14 derive from sections presented as common to MI450 and MI430.
Chip-specific rows:

| Symptom | MI450 / XCD-ML | MI430 / XCD-HPC |
|---------|----------------|-----------------|
| S2 (FP64 dependent chains) | FP64 repeat **32** indep / **37** dep | **1** / **6** |
| S2 (WMMA rates) | F16 16x16x32 = **8** | **16** |
| S15 (co-exec cycle positions) | **MI450-B0** grid | **MI430** grid, plus 32-cycle `*` variants |
| Rate-reduction fuses | **absent** | **present** |
| S16 (TDM non-cluster hazard) | **present** | **present** |

**Stepping**: only the §5.3.5.2.2 co-execution grid is labelled (**MI450-B0**). Everything else
referenced by this page is **stepping-unknown**. Do not assume B0.

---

## 6. Evidence classification

| Class | Content |
|-------|---------|
| **Source fact** | Every "Mechanism" cell, with printed/physical page citations |
| **IMAGE-VERIFIED** | S2, S4, S9, S10, S11, S12, S14, S15, S16 mechanisms |
| **Inference (labelled)** | S6 "~32× instruction-level difference"; S3 period-8 bank reading; §3.2 waterfall/EXEC compounding; triage ordering in §1 |
| **Example code** | §3.1 and §3.2 — **quoted from the source**; §3.1 is explicitly an anti-pattern |
| **Measurement** | **NONE ANYWHERE** |

---

## 7. Confidence

`source-reported`. Single source (`spg-mi400`). Mechanisms are source-documented; the
**mapping** from symptom to mechanism, and the triage ordering, are **inference**. No experiment
result exists, so nothing here is `experimental` or `measured`.

---

## 8. Unresolved questions

1. **No PMC coverage family discriminates GPR bank/port conflicts** (S3) — the highest-value
   gap on this page, since S3 is otherwise undiagnosable.
2. **No PMC family measures barrier latency or arrival skew** (S11).
3. **No PMC family measures LDS atomic-unit occupancy** (S6) — `MI400_LDS_BANK_CONFLICT` will
   not show it.
4. **No PMC family reports VMEM coalescing probe count** (the 4-probe rule, §5.7.7.2).
5. **C2** (waves/SIMD 0..9 vs 0..15) blocks any absolute occupancy target — S7 is the proposed
   resolution.
6. **C5** (`loadcnt` named for a store) and **C6** (cluster barrier arithmetic) affect S12 and
   S11 respectively.
7. Whether `SCHED_MODE=2` actually removes the S4 bubble in practice, and at what correctness
   cost.
8. All named families are **unbound**; until the MI400 perfmon event list / register spec is
   available, **none of these experiments can be instrumented with rocprof**. The SPG itself
   defers the counter list to `GFX12_SH_perfcounter_users_guide.docx` (§8, printed 287), which
   is **not** among the available sources.
