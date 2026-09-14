---
{
  "id": "mi400-instruction-latency",
  "title": "Instruction Latency, Waitstates and Sources of Variability",
  "type": "instruction",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "latency",
    "waitstate",
    "raw",
    "war",
    "waw",
    "hazard",
    "forwarding",
    "barrier-latency",
    "xcnt",
    "loadcnt",
    "salu",
    "valu",
    "vmem"
  ],
  "ip_blocks": [
    "SP",
    "SQ",
    "LDS",
    "TA",
    "TD",
    "UTCL0"
  ],
  "sources": [
    "spg-mi400"
  ],
  "related": [
    "spg-performance-index",
    "mi400-instruction-throughput",
    "mi400-dependency-counters",
    "mi400-gpr-banking",
    "mi400-valu-coexec",
    "mi400-issue-arbitration",
    "mi400-memory-ordering-barriers",
    "mi400-pattern-spg-stalls"
  ]
}
---

# Instruction Latency, Waitstates and Sources of Variability

## Subject and IPs

Instruction-to-instruction delay: how many idle cycles separate a producer from its consumer,
which counter enforces the wait, and what perturbs the number.
**IPs**: SP (VALU/SALU pipelines, forwarding), SQ (wave controller, counters), LDS, TA/TD, UTCL0.

Primary section: **§5.7.9 "Instruction Latency", printed 238–240 (physical 247–249)** —
**IMAGE-VERIFIED**. Supplementary: §5.3.4 printed 221; §5.7.9.1 printed 240.

---

## 0. Scope caveats the source states about this very section (verbatim)

> *"The table below shows the instruction-to-instruction latency under an **ideal-case
> scenario**: the shader is **idle** before issuing the first instruction, and **no other
> activity is going on** during or between the first and second instructions. It describes
> delay in **wait states** … The VALU instructions are 'common rate' (1 cycle for wave32…)."*
>
> *"The latency data in this section is **approximate and may vary slightly between chips in a
> family**."*
>
> *"**This section should never be made public nor shared with partners unless absolutely
> necessary.** … It is **borderline-impossible to get right** and results in many, many back
> and forth conversations and document corrections because while it's possible to specify the
> best/common-case latency for many instructions, there are **lots of variables which can alter
> the timing**…"*
>
> *"**MI400's WGP layout has different latencies for near and far SIMDs (likely 2 clk diff).
> Test & document this.**"* ← an **open TODO in the source itself**.

> **⇒ Treat every number below as a common-case vendor estimate with a documented ±~2 cycle
> SIMD-position uncertainty. No number here was measured.**
> **MI400 is wave32-only** — the Wave64 column is inherited text (see §4).

---

## 1. Symbol key (SOURCE FACT, verbatim — IMAGE-VERIFIED printed 239)

- `RAW` = Read After Write · `WAR` = Write After Read · `WAW` = Write After Write.
  *"These 3 indicate the **potential** for a hazard, not necessarily the existence of a true
  hazard. Unless otherwise indicated, **hardware stalls because of the potential for a hazard
  regardless of whether or not a real hazard exists.**"*
- Arrow **from** instruction **to** storage = a **write** (`VALU ⇒ SGPR`)
- Arrow **from** storage **to** instruction = a **read** (`VGPR ⇒ VMEM`)
- Double arrow = read **or** write
- `!` = second instruction accesses a **different** storage element
- `*` = **any** GPR — *"shader stalls regardless if it's the same or different"*

| Notation | Meaning |
|----------|---------|
| `valu ⇒ vgpr ⇒ vmem` | valu writes VGPR, then VMEM reads the **same** VGPR |
| `valu ⇒ vgpr !⇒ vmem` | valu writes VGPR, then VMEM reads a **different** VGPR |
| `valu ⇒ vgpr *⇒ vmem` | valu writes VGPR, then VMEM reads **any** VGPR |
| `salu ⇒ sgpr ⇐ valu` | salu writes SGPR, then valu **writes** the same SGPR |
| `salu → vmem` | salu then vmem, **no specific data dependency** |

**This `*` notation is the key to reading the table**: rows marked `*` are **conservative,
address-blind stalls** — they fire even when there is no real dependency. They are the
documented origin of false serialization (see `mi400-dependency-counters` §3.2).

---

## 2. Latency table (SOURCE FACT — IMAGE-VERIFIED, printed 239–240)

`Wave32 waitstates` is the operative column for MI400.

### 2.1 SALU-produced

| Case | Wait counter | Wave32 | Wave64* | Notes |
|------|--------------|--------|---------|-------|
| `SALU ⇒ SGPR ⇒ SALU` | – | **1** | 1 | forwarding, same SGPR |
| `SALU ⇒ SGPR !⇒ SALU` | – | **0** | 0 | different SGPR |
| `SALU ⇒ SGPR ⇒ VALU` | – | **1** | 1 | |
| `SALU ⇒ SGPR !⇒ VALU` | – | **0** | 0 | |
| `SALU ⇒ SGPR ⇐* VALU` | `sa_sdst` | **8** | 8 | `*` = any GPR |
| `SALU ⇒ M0 → MOVREL/SMEM/LDS-direct/param` | `sa_sdst` | **8** | 8 | |
| `SALU ⇒ SGPR/EXEC → SMEM/VMEM` | `sa_sdst` | **8** | 8 | **no forwarding path** |
| `SALU ⇒ SCC/VCCZ/EXECZ ⇒ CBRANCH` | `sa_sdst` | **8** | 8 | |

### 2.2 VALU-produced

| Case | Wait counter | Wave32 | Wave64* | Notes |
|------|--------------|--------|---------|-------|
| `VALU ⇒ SGPR *⇒ SALU/SMEM` | `va_sdst` | **16** | 17 | |
| `VALU ⇐ SGPR/M0/Exec ⇐*⇒ SALU/SMEM` | `va_ssrc` | **6** | 6 | |
| `VALU ⇒ EXEC ⇒ SALU` | `va_exec` | **16** | 17 | |
| `VALU ⇒ EXEC ⇒ v_readfirstlane` | `va_exec` | **16** | 17 | any valu using EXEC as **data** |
| `VALU ⇒ SGPR *⇒ Tex/LDS/Export` | `va_sdst` | **16** | 17 | |
| `VALU ⇒ VCC !⇒ SALU` | `va_ssrc` | **4** | 5 | salu reads **other** SGPR |
| `VALU ⇒ VCCZ/EXECZ ⇒ CBRANCH` | `va_sdst` | **16** | 17 | |
| `VALU ⇒ VGPR *⇒ VMEM, Export` | `va_vdst` | **16** | 17 | **`*` — any VGPR** |
| `VALU (fma_f32) ⇒ VGPR ⇒ VALU (fma_f32)` | pipeline | **4** | 4 | 5-stage main pipe |
| `VALU (trans_f32) ⇒ VGPR ⇒ VALU (fma_f32)` | pipeline | **6** | 6 | 7-stage trans pipe |
| `VALU (fma_f64) ⇒ VGPR ⇒ VALU (fma_f64)` | pipeline | **8** | 8 | |
| **Fast Forward**: `{V_CMP, add/sub carry-out}` → `{v_cndmask, add/sub carry-in}` | – | **0** | 0 | |
| **Fast Forward**: `V_CMPX` → any VALU op | – | **0** | 0 | EXEC as mask, not data |

### 2.3 Memory-source

| Case | Wait counter | Wave32 | Wave64* | Notes |
|------|--------------|--------|---------|-------|
| `Tex/Lds ⇐ SGPR/VGPR → VALU/SALU` | `vm_vsrc` | **7+** | 8+ | |
| `Tex/Lds → Lds/Tex` | `vm_vsrc` | **7+** | 8+ | **wait when switching types** |

### 2.4 Barriers and memory round trips (printed 240 — IMAGE-VERIFIED)

| Case | Wait counter | Wave32 | Notes (verbatim) |
|------|--------------|--------|------------------|
| `S_BARRIER_SIGNAL` (workgroup) → `S_BARRIER_WAIT` | – | **~11** | |
| `S_BARRIER_SIGNAL` → other instr | – | **0** | |
| `S_BARRIER_WAIT` (barrier met) → other instr | – | **0** | |
| `S_BARRIER_SIGNAL` (**cluster**) → `S_BARRIER_WAIT` **WGP0** | – | **~30** | |
| `S_BARRIER_SIGNAL` (**cluster**) → `S_BARRIER_WAIT` **WGP8** | – | **81** | *"for WGP0. add **7 cycles/WGP** (4/wgp MSG, 3/wgp CMD)."* |
| `Global → s_wait_xcnt` | `xcnt` | **Load: 46, Store: 55** | **hit UTC-L0** |
| `Global load → s_wait_loadcnt` | `loadcnt` | **68** | **hit VMEM-cache** |
| `Global store → s_wait_loadcnt` *(sic)* | `loadcnt` | **300** | **VMEM cache is write-thru** |

> **Anomalies preserved verbatim, not corrected:**
> - **C5**: the last row names **`loadcnt`** for a *store*. Almost certainly `storecnt`.
> - **C6**: the cluster-barrier arithmetic does not close — 30 + 7×8 = 86, but the table says
>   **81**; and the "for WGP0" note is attached to the **WGP8** row. **Do not use the
>   7-cycles/WGP rule to extrapolate**; it is inconsistent with the two anchor values.

**Performance meaning of §2.4 — the three-stage memory timeline (SOURCE FACT):**

```
issue ──[~46 cyc, XACK/translation, hit UTC-L0]──> address translated
      ──[~68 cyc total, data, hit VMEM-cache]────> data in VGPR
stores ──[~300 cyc]────────────────────────────> committed (cache is write-through)
```
Translation and data are **separately observable stages**. A store commit is **~4.4× a load
return** because the VMEM cache is write-through. See `mi400-dependency-counters` §2.3.

**Barrier cost scaling**: a workgroup barrier is ~11 cycles; a **cluster** barrier is ~30 at
WGP0 and 81 at WGP8 — **roughly 3–7× a workgroup barrier**. Cluster-wide synchronization is
materially more expensive than workgroup synchronization and should not be used where a
workgroup barrier suffices.

---

## 3. SALU pipeline detail (SOURCE FACT)

§5.3.4, printed 221 (physical 230).

> *"SALU instructions are first placed into a '**gathering**' stage where it accumulates
> inputs. When all inputs are available, the instruction is sent to the SALU to be executed.
> The scalar ALU is a **2-stage pipeline that can forward results back into input** (thus
> requiring **1 wait-state** between dependent instructions). Instructions execute in the order
> they were issued."*

Worked example from the source (reproduced as a **source example**, not measured):

| Independent | Dependent | Separated Dependent |
|-------------|-----------|--------------------|
| `S_ADD_U32 S0, S1, S2`<br>`S_ADD_U32 S3, S4, S5` | `S_ADD_U32 S0, S1, S2`<br>*(1 cycle stall)*<br>`S_ADD_U32 S3, S4, S0` | `S_ADD_U32 S0, S1, S2`<br>`S_ADD_U32 S6, S7, S8`<br>`S_ADD_U32 S3, S4, S0` |
| **No stalls** | **1 stall cycle** | **No stalls** |

> *"The hardware scheduler detects if two back-to-back SALU instructions are dependent … It
> does **not** detect this for: **M0, SCC, VCCZ, EXEC or EXECZ**, but the SALU execution
> hardware **stalls if necessary** to ensure a correct result."*
>
> *"The SALU can also forward results into VALU operation … The SALU **does not forward into
> memory, branch, or message instructions**. These experience the **full delay** (the next
> instruction is not issued until the SALU instruction has written its result to SGPRs)."*
>
> *"Hardware **cannot forward** data from an SALU instruction into an SMEM instruction, and
> because the scheduler is **not tracking actual SGPR#'s**, **any SALU followed by an SMEM
> incurs around an 8-cycle delay**. **Other waves may use these cycles.**"*

**⇒ The 8-cycle SALU→SMEM penalty is unconditional and address-blind.** It is the single most
avoidable scalar-path cost, and it is fillable by *other waves* but not by the same wave.

---

## 4. Wave64 column — inherited text (IMPORTANT)

The Wave64 column is fully populated in the source and was **IMAGE-VERIFIED** as present. But
§5 preamble (printed 212) states: *"MI400 does not support wave64 so ignore any comments about
wave64 operation in this or subsequent chapters."*

**⇒ The Wave64 values are reproduced above for fidelity but are NOT MI400 facts.** They are
marked `*` in the tables. Do not use them for MI400 tuning, and do not treat the +1 wave32→
wave64 deltas as evidence about MI400 behaviour.

---

## 5. Sources of latency variability (SOURCE FACT — §5.7.9.1, printed 240, IMAGE-VERIFIED)

> *"This section is **exemplary and does not describe every possible cause** of latency variation."*

> *"The execution hardware **aggressively attempts to execute instructions as early as
> possible** employing techniques such as reading GPRs for future instructions, caching GPR
> reads, and data forwarding. For these reasons, these latencies are 'common case' but many
> factors can increase or decrease these latencies."*

| Factor | Direction | Detail |
|--------|-----------|--------|
| All arguments in the **source cache**, or constant | **−up to 2 cycles** | *"(SALU considers SCC a constant)"* |
| **SALU instruction sets EXEC** | **+1 cycle** before the next VALU | *"regardless of how much time passes between the two"* |
| SALU/VALU **changes EXEC** | invalidates the VALU source-operand cache **for that wave** | `V_READLANE`/`V_READFIRSTLANE` *"act as if they changed EXEC (temporarily) and incur this extra cycle"* |
| **SDST write-port conflicts** | + | valu-writes-sgpr vs salu |
| In-flight limits **per wave** | stall | 3 SA writes to EXEC, **1** write to M0, 3 VALU writes to EXEC, 7 VA writes to SGPRs |
| **LDS write-then-read same location** | **+1 cycle** | |
| VALU **write-back conflicts** | + | |
| VALU **SGPR write-back FIFO full** | pipeline stall | see `mi400-instruction-throughput` §3 (~50% peak) |
| **Fast-forward paths** | **0 waitstates** | EXEC or masks from one VALU to a dependent |
| `S_GETREG` / `S_SETREG` | + | `S_GETREG` does not wait-idle but **does wait `XCNT==0`**; `S_SETREG` waits ALU-idle **before and after**, except `MODE`/`SCHED_MODE` which do not wait before |
| **Near vs far SIMD in the WGP** | **~2 clocks** | *"MI400's WGP layout has different latencies for near and far SIMDs (likely 2 clk diff). **Test & document this.**"* — unresolved in the source |
| External Export and VMEM GPR reads | + | |
| Internal GPR bank read/write conflicts | + | see `mi400-gpr-banking` |

Cross-reference cited by the source: *"See also 'Specific Additional Waits' section of
`//gfxip/gfx12/doc/architecture/subsystem/SH/GFX12_data_dependency.docx`"* — **not available**.

---

## 6. Prerequisites, conditions and units

All values in **wait states** (idle cycles between the two instructions), wave32, ideal
conditions: shader idle beforehand, no other activity, caches hit, no GPR bank conflicts,
EXEC all ones.

| Group | Range | Enforced by |
|-------|-------|-------------|
| SALU→SALU/VALU forwarding | 0–1 | pipeline forwarding |
| Any `sa_sdst`-gated case | 8 | `SA_SDST` counter |
| Any `va_sdst`/`va_exec`/`va_vdst` case | 16 | VALU counters |
| `va_ssrc` cases | 4–6 | `VA_SSRC` |
| VALU pipeline RAW (same class) | 4 (fma_f32) / 6 (trans_f32) / 8 (fma_f64) | pipeline depth |
| Fast-forward cases | 0 | dedicated forwarding paths |
| `vm_vsrc` cases | 7+ | `VM_VSRC` |
| Workgroup barrier | ~11 | barrier hardware |
| Cluster barrier | ~30 (WGP0) … 81 (WGP8) | cluster barrier + message/command busses |
| Global load XACK | 46 | `XCNT`, UTC-L0 hit |
| Global store XACK | 55 | `XCNT`, UTC-L0 hit |
| Global load data | 68 | `LOADcnt`, VMEM-cache hit |
| Global store commit | 300 | write-through cache |

---

## 7. Bottleneck symptoms

| Symptom | Mechanism | Section |
|---------|-----------|---------|
| Every memory instruction preceded by a long bubble | `VALU ⇒ VGPR *⇒ VMEM` = **16** waitstates, `*` = **any** VGPR — a full VALU drain | §5.7.9 |
| Scalar address chain costs ~8 cycles per step | `SALU ⇒ SGPR/EXEC → SMEM/VMEM` = 8; no forwarding | §5.3.4, §5.7.9 |
| VCC-consuming compare chains slower than expected | `VALU ⇒ SGPR *⇒ SALU/SMEM` = 16, unless it hits the 0-waitstate fast-forward pattern | §5.7.9 |
| Predication with `V_CMPX` is cheap, with `S_MOV EXEC` is not | `V_CMPX →` any VALU = **0**; SALU-set-EXEC = **+1 unconditional** + source-cache invalidation | §5.7.9.1 |
| Alternating LDS and Tex instructions is slow | `Tex/Lds → Lds/Tex` = **7+**, *"wait when switching types"* | §5.7.9 |
| Cluster-scoped kernel dominated by sync | cluster barrier ~30–81 vs workgroup ~11 | §5.7.9 |
| Store-heavy kernel with `s_wait` before reuse | store commit ~**300** (write-through) | §5.7.9 |
| Same kernel timing differs run-to-run by ~2 cycles/op | **near vs far SIMD** placement in the WGP | §5.7.9.1 |
| `S_SETREG`-heavy setup code very slow | waits ALU-idle **before and after** | §5.7.9.1, §5.3.1.3 |

---

## 8. Relevant existing PMC coverage IDs

**All `binding_status: unbound`.**

| Concern | Coverage record ID | Block |
|---------|-------------------|-------|
| Wave time blocked on data | `MI400_SQG_WAVE_DEPENDENCY_WAIT` | MI400-SQG |
| Wave time waiting to issue | `MI400_SQG_WAVE_ISSUE_WAIT` | MI400-SQG |
| Wave time executing | `MI400_SQG_WAVE_EXEC` | MI400-SQG |
| **Measured** VMEM load latency | `MI400_SQG_VMEM_LOAD_LATENCY` | MI400-SQG |
| Translation stage behind XCNT | `MI400_UTCL0_HIT_MISS`, `MI400_UTCL0_UTCL1_LATENCY` | MI400-GL0-UTCL0 |
| UTCL1 latency | `MI400_UTCL1_LATENCY` | MI400-UTCL1 |
| Barrier resource pressure at dispatch | `MI400_SPI_RESOURCE_BARRIER` | MI400-SPI |
| Issue rate | `MI400_SQ_IPC` | MI400-SQ |

The `mi400-sq-sqg` page additionally records SQ/SQG **Memory Latency** coverage items —
VMEM load/store latency, instruction-cache latency, scalar-data-cache latency, LDS load/store
latency (evidence Perfmon P13/P15). Those are the families that would let §2.4's estimates be
checked in situ.

> **No PMC binding was derived from any wait-counter name on this page.** `xcnt`, `loadcnt`,
> `va_vdst`, `sa_sdst`, `vm_vsrc` in the "Wait Counter" column are **architectural wave
> counters**, not events. See `mi400-dependency-counters` §0.
>
> **No coverage family in the pack measures waitstate counts directly.** Latency families
> measure elapsed time, which is a different quantity. This absence is a gap in the reviewed
> extraction, not evidence that no such event exists.

---

## 9. Diagnostic hypotheses and controlled experiments

**None executed. No GPU access. No measured value on this page.**

### H1 — "`VALU ⇒ VGPR *⇒ VMEM` is address-blind (16 waitstates regardless)"
- **Prediction**: the gap before a VMEM instruction is ~16 waitstates **whether or not** the
  VMEM instruction reads the VGPR the preceding VALU wrote — because the row is marked `*`.
- **Experiment (design only)**: A/B a `V_FMA_F32 v10,…` followed by
  (a) `GLOBAL_LOAD_B32 v20, v[10:11]` (true dependence) vs
  (b) `GLOBAL_LOAD_B32 v20, v[30:31]` (no dependence, address precomputed).
  One wave/SIMD to expose the bubble. Measure cycles between issues.
- **Falsifier**: case (b) is materially faster ⇒ the check is not address-blind, contradicting
  the `*` notation.
- **Follow-up**: repeat with `SCHED_MODE=2` (disables `VA_VDST`/`VM_VSRC`) — §4.3.7.4 predicts
  the bubble disappears. **Verify results for correctness independently.**
- **Value**: this is the highest-leverage question on the page — it determines whether
  VALU/VMEM interleaving is free or costs 16 cycles per transition.

### H2 — "XACK and data are separable, ~46 vs ~68"
- **Prediction**: `S_WAIT_XCNT 0` unblocks ≈46 cycles after a global load; `S_WAIT_LOADCNT 0`
  ≈68, with both UTC-L0 and the VMEM cache warm.
- **Experiment (design only)**: identical load, A/B the wait, in-kernel clock delta. Pre-warm.
- **Compare**: `MI400_UTCL0_HIT_MISS` to confirm the translation hit.
- **Basis**: §5.7.9 states both. **Confirmation** experiment; expect ±2 cycles from SIMD
  position per §5.7.9.1.

### H3 — "Store commit really is ~4.4× load return"
- **Prediction**: waiting for store completion costs ≈300 cycles vs ≈68 for a load.
- **Experiment (design only)**: A/B `GLOBAL_STORE_B32; S_WAIT_STORECNT 0` against
  `GLOBAL_LOAD_B32; S_WAIT_LOADCNT 0`, same address, warm cache.
- **Note**: the source row names `loadcnt` for the store (C5). Use `STOREcnt`, which is what
  §4.3.7.2 defines for stores, and **record the discrepancy** in any result.

### H4 — "Cluster barriers cost 3–7× workgroup barriers"
- **Prediction**: replacing a cluster barrier with a workgroup barrier in a kernel that does
  not actually need cluster scope recovers ~20–70 cycles per synchronization point.
- **Experiment (design only)**: identical kernel, A/B barrier scope, sweep synchronization
  frequency. Compare total time and `MI400_SQG_WAVE_ISSUE_WAIT`.
- **Caveat**: the WGP0/WGP8 numbers do not reconcile with the stated 7-cycles/WGP rule (C6), so
  treat 30 and 81 as **two anchor points**, not a linear model.

### H5 — "Near/far SIMD placement causes ~2 cycles of latency variance"
- **Status**: this is an **open TODO in the source** (*"Test & document this"*). It would be a
  genuinely new finding, but SIMD placement is not directly controllable from HIP, so any
  experiment is indirect. **Recorded as a known unknown, not proposed as a Phase-1 experiment.**

---

## 10. Applicability

| Aspect | MI450 / XCD-ML | MI430 / XCD-HPC | Stepping |
|--------|----------------|-----------------|----------|
| Entire §5.7.9 latency table | **not chip-split in the source** | same table | **unknown** |
| `fma_f64 ⇒ fma_f64` = 8 waitstates | listed once, unqualified — **but** §5.7.5 gives MI450 FP64 a repeat rate of **32** vs MI430 **1** | same | unknown |
| Barrier latencies | not chip-split | same | unknown |
| Memory latencies (46/55/68/300) | not chip-split | same | unknown |
| Wave64 column | **N/A — inherited** | **N/A** | — |
| Near/far SIMD ~2 clk | *"MI400's WGP layout"* — applies to the family | applies | unknown |

> **Tension worth flagging**: §5.7.9 gives a single `fma_f64 → fma_f64` figure of **8**
> waitstates with no chip split, while §5.7.5 splits FP64 **repeat rate** 1 (MI430) vs 32
> (MI450). Latency and throughput are different quantities, so these are not strictly
> contradictory — but the unqualified 8 should **not** be read as implying MI450 FP64 dependent
> chains cost only 8 cycles. §5.7.5's MI450 FP64 **dependent** repeat rate is **37**.

---

## 11. Evidence classification

| Class | Content |
|-------|---------|
| **Source fact / IMAGE-VERIFIED** | §1, §2 (printed 239 and 240 both read as images), §5 |
| **Source fact, not image-verified** | §3 (printed 221) |
| **Inference (labelled)** | §2.4 three-stage timeline diagram; "8-cycle penalty is the most avoidable scalar cost"; §10 latency-vs-throughput tension |
| **Example code** | §3 SALU stall example — **quoted from the source**, not measured |
| **Measurement** | **none** |

---

## 12. Confidence

`source-reported`. Single source. §§1, 2, 5 are **IMAGE-VERIFIED**. The source itself
characterizes this section as *"approximate"*, *"borderline-impossible to get right"*, and
contains an unresolved TODO about near/far SIMD latency. **Confidence in the *existence* of
each mechanism is high; confidence in each *number* is explicitly qualified by the vendor.**

---

## 13. Unresolved questions

1. **C5** — `Global store → s_wait_loadcnt` names the wrong counter. Preserved as printed.
2. **C6** — cluster barrier: 30 + 7×8 ≠ 81, and the scaling note is attached to the wrong row.
   **The 7-cycles/WGP rule cannot be trusted for extrapolation.**
3. **Near/far SIMD ~2 clk difference is an explicit open TODO in the source.** Untested.
4. Whether `Tex/Lds → Lds/Tex` "7+" grows with instruction size or stays flat — the `+` is
   unquantified.
5. Whether the 16-waitstate `va_vdst` rows are reduced by `SCHED_MODE=2` in practice (H1
   follow-up) — the source implies yes but does not state a resulting number.
6. `GFX12_data_dependency.docx` "Specific Additional Waits" is cited but **unavailable**, so the
   list in §5 is explicitly incomplete (*"exemplary"*).
7. §5.7.9.1 says **7** VA writes to SGPRs may be in flight, while §5.3.1.3 gives `VA_SDST`
   max **15**. Which limit governs is ambiguous.
8. No PMC coverage family measures waitstates directly (§8).
