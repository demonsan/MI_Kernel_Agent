---
{
  "id": "mi400-issue-arbitration",
  "title": "Instruction Issue, Arbitration and Wave Priority",
  "type": "hardware",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "issue",
    "arbitration",
    "simd",
    "wave-priority",
    "clause",
    "co-issue",
    "prefetch",
    "preload",
    "branch",
    "exec-skip",
    "ipc",
    "front-end"
  ],
  "ip_blocks": [
    "SQ",
    "SQG",
    "SP",
    "SPI"
  ],
  "sources": [
    "spg-mi400"
  ],
  "related": [
    "spg-performance-index",
    "mi400-sq-sqg",
    "mi400-gpr-banking",
    "mi400-valu-coexec",
    "mi400-dependency-counters",
    "mi400-instruction-latency",
    "mi400-instruction-throughput",
    "mi400-occupancy-resources",
    "mi400-pattern-spg-stalls",
    "mi400-pmc-records",
    "mi400-scalar-pipeline",
    "mi400-cache-scope-temporal-hints",
    "mi400-valu-performance-classes",
    "mi400-wmma-hazards",
    "mi400-corrections-ledger"
  ]
}
---

# Instruction Issue, Arbitration and Wave Priority

## Subject and IPs

Per-SIMD instruction arbitration inside the WGP: which wave issues what, in which cycle.
**IPs**: SQ (per-SIMD wave controller / instruction buffer), SQG (WGP-level sequencer group,
instruction preload tracking), SP (execution units), SPI (wave creation).

> **Inherited source hedge** (§5 preamble, printed 212 / physical 221): Chapter 5 figures are
> *"estimates and are not guaranteed to be maintained in any specific scenario."*
> **MI400 is wave32-only.**

---

## 1. Documented behavior — issue classes (SOURCE FACT)

§5.1.1, printed 212 (physical 221) and §5.7.2, printed 231–232 (physical 240–241).

Each SIMD in a WGP arbitrates **independently**. Each cycle the arbiter examines every wave
that wants to issue each type, and selects **one wave for each instruction type**:

| Issue class | Peak per SIMD per cycle | Shared-resource caveat |
|-------------|------------------------|------------------------|
| VALU | 1 | — |
| SALU **or** SMEM | 1 | SALU and SMEM share the path — one or the other, not both (§5.7.4) |
| VMEM (Tex **and** LDS) | 1 | **Tex and LDS busses are shared by 2 SIMDs** ⇒ 1 per cycle per *two* SIMDs |
| Branch **or** Message | 1 | — |
| "Internal" instructions | every wave, simultaneously | subject to instruction-fetch bandwidth |

> *"The above issue rates are peak, and are limited by resource conflicts (busses and GPR
> banks) and execution time. **Each wave may issue at most one instruction per cycle**."*
> — §5.1.1, printed 212

**Units**: all rates are *instructions per clock cycle*, per SIMD unless stated.

### 1.1 Internal instructions

Issued by **all waves simultaneously**; they **count against clause length**.
*"Using these within a clause is legal but is discouraged."* (§5.1.1, printed 212)

`S_WAIT*CNT`, `S_NOP`, `S_SLEEP`, `S_CLAUSE`, `S_SETHALT`, `S_VERSION` (S_NOP),
`S_BARRIER_WAIT`, `S_SET_VGPR_MSB`, `S_MONITOR_SLEEP`, `S_DELAY_ALU`, `S_SETPRIO`,
`S_SINGLEUSE_VDST`, skipped instructions.

`S_ICACHE_INV` is *similar* to an internal op (does not use the SALU) but is limited to
**1 per cycle per SIMD**.

### 1.2 Branch-or-Message class membership

§5.1.1, printed 212–213: Branches (`S_BRANCH`, `S_CBRANCH`); Messages (`S_SENDMSG*`,
`S_ENDPGM*`, `S_BARRIER_SIGNAL`, `S_GET_BARRIER_STATE`, `S_WAKEUP`, `S_INCPERFLVL`,
`S_DECPERFLVL`, `S_TTRACEDATA*`).

> Mnemonic note: §8.1 (printed 287) spells these `S_INCPERFLEVEL` / `S_DECPERFLEVEL`.
> Source-internal inconsistency (C7) — preserved, not resolved.

---

## 2. Selection priority (SOURCE FACT)

§5.2, printed 213 (physical 222). Highest to lowest:

1. If the execution unit is **full**, do not accept any instructions.
2. If one wave is **in the middle of a clause**, only that wave can win for the execution unit it is using.
3. Wave is in **trap handler**.
4. **Forward progress**.
5. **Wave-priority** — wave age, System & User priority, forward progress.

```
PRIO[7:0] = { high_prio[0], sys_user_prio[1:0], ~waveAge }
     sys_user_prio = MIN(3, (sys_prio + user_prio))
```

- Primary mode: **oldest wave = highest priority**. `~age` is used because age 0 is highest
  priority while `user_prio==3` is highest.
- High priority ("high_prio"): waves in / entering the trap handler; waves whose next
  instruction is `S_ENDPGM`; hardware-generated instructions.
- **Forward-progress mode**: engaged if any valid wave on the SIMD has the forward-progress
  bit set (settable **only at wave create time**). Every wave gets a chance to execute 1
  instruction on a regular but infrequent basis. **N is typically 4096 clocks.** Waves start
  with `issued=1`. Purpose: avoid deadlocks.
- **Separate priority process for VMEM** (Tex & LDS): chooses across Tex and LDS from **both
  SIMDs that share a texture unit**, attempting equal cycle share; can pick exclusively from
  one unit if the other is busy.

### 2.1 Work-group priority rotation — NEW for MI400

§5.2.1, printed 214 (physical 223).

`S_SETPRIO_INC_WG SIMM16` adds a constant **1–3** to `USER_PRIO` of **every wave in the same
workgroup on the same SIMD**.

- Intended use: set initial `USER_PRIO` per wave from `waveIdInWorkgroup` (e.g. 0 and 2 for a
  2-wave WG; 0–3 for a 4-wave WG), then rotate with `+1`/`+2`.
- Applies **immediately** to currently-living waves; works if some waves have exited early or
  have not yet been created.
- **Does not affect waves of the same workgroup on other SIMDs.**
- Issued as an SALU op (1 wave/cycle) but **does not** increment/decrement `SA_SDST`
  (avoids extra delay on following SALU ops).
- **Takes around 4 cycles to take effect.**

### 2.2 Work-group equal priority (round-robin)

§5.2.2, printed 214–215 (physical 223–224).

```
wavePrio = ~ageOfOldestWaveInWG + (waveIDinWG + rotateFactor) % numWavesInWG
complete: PRIO[7:0] = { high_prio[0], sys_user_prio[1:0], wavePrio }
```

- Workgroup takes the priority of its **oldest wave**, then member priorities rotate
  **periodically (e.g. every 32 clocks)**.
- Enabled at draw/dispatch via an `SPI_PGM_RSRC`/`COMPUTE_PGM_RSRC` register bit; mode bit
  lives in `SQ_ARB_CONFIG`.
- **If any wave on the SIMD is in equal-priority mode, the entire SIMD operates in that mode.**
- Applies only to **CS, HS and GS** waves (PS waves are never in workgroups). A PS wave
  attempting to enable it at launch is ignored.
- Restorable by the context-restore trap handler via `S_SETREG_B32 STATE_PRIV`.

> **KNOWN ISSUE (source-reported, tracked)**: *"WG round-robin mode does not work well with
> S_SETPRIO (USERPRIO) per wave. When waves in a work-group have different USER_PRIO values,
> the waves with the highest priority have priority over other waves, but the round-robin does
> not evenly distribute priority between those waves."*
> Tracker `DEGGIGXX2-2303`. — §5.2.2, printed 214.
>
> **Tuning consequence**: do **not** combine per-wave `S_SETPRIO` with WG round-robin. Pick one.

### 2.3 Random priority

§5.2.3, printed 215 (physical 224). Control register `SQ_RANDOM_WAVE_PRIO`.

| Field | Meaning | Units |
|-------|---------|-------|
| `RNG` | 14-bit LFSR seed. **Must be non-zero.** `[13:7]` = random-enable value, `[6:0]` = priority randomizer | bits |
| `RUI` | RNG Update Interval: 4, 8, 16, …, 256 clocks (3 bits, **1 register per chip**) | clocks |
| `RET` | Random-wave Enable Threshold (7 bits). **Disable by setting RET = MAX (127)** | — |

When active, `(SYS_PRIO + USER_PRIO)` for each wave is overridden with
`(wave_slot_number XOR RNG[3:0])`.
LFSR: `RNG[13:0] = {RNG[12:0], RNG[13] ^ RNG[4] ^ RNG[2] ^ RNG[0]}`.

> **SOURCE AMBIGUITY (C2)**: the prose says *"where `wave_slot_number` is a constant **0..9**"*
> while the adjacent pseudocode loops *"For waves N = **0..15**"*. Waves-per-SIMD is therefore
> **not** unambiguously established by this section. **No occupancy claim is derived from it here** —
> see `mi400-occupancy-resources`.

---

## 3. Clauses and co-issue (SOURCE FACT)

### 3.1 Clauses

A wave in the middle of a clause **monopolises** its execution unit against other waves
(priority rule 2, §5.2). Recommended for *"reads from structured buffers (e.g. vertex
buffers) … to force hardware to stay on one wave and reuse cached data"* (§5.3.6, printed 225).

**Tensor instructions may not occur in a clause** (§4.10.1, printed 199 / physical 208).

### 3.2 Co-issue of control instructions

§5.3.3, printed 220 (physical 229). The instruction buffer can issue **one "normal"
instruction plus one "internal control" instruction** in the same cycle. The co-issued
control instruction *applies to the **next** instruction*, not to the one it was co-issued
with — program order is preserved (§5.7.1, printed 231).

| Co-issue? | First instruction | Second instruction |
|-----------|-------------------|--------------------|
| **Yes** | SALU/SMEM, VALU, VMEM | `S_WAIT_ALU` |
| **Yes** | SALU, VALU | `S_DELAY_ALU`, `S_SET_VGPR_MSB` |
| No | `S_SINGLEUSE_VDST` | Any instruction |
| No | Any instruction | `S_SINGLEUSE_VDST` |
| No | `S_SET_VGPR_MSB` | Any instruction |
| No | `S_DELAY_ALU` | Any instruction |
| No | `S_WAIT_ALU` | Any instruction |

*"Cases not listed do not co-issue."*

- **VMEM → `S_SET_VGPR_MSB` co-issue does not occur when xnack-replay is occurring**
  (specifically `FXPTR != 0`).
- `S_WAIT_ALU` improvement (from Navi4): may be co-issued with the previous instruction,
  *"making it essentially free in many cases"*, and it **pre-executes** when waiting on a
  count — when the count decrements the next instruction executes without an extra cycle for
  the `S_WAIT_ALU` itself. **It may not be co-issued with `S_DELAY_ALU`.**
- Never co-issue (any circumstance): `S_WAIT*`, `S_NOP`, `S_*SLEEP*`, `S_BARRIER_WAIT`,
  `S_CLAUSE`, `S_SETHALT`, `S_SET_VGPR_MSB`, `S_DELAY_ALU`, `S_SETPRIO`, `S_ICACHE_INV`,
  `S_VERSION`, `S_SINGLEUSE_VDST`.
- Non-internal instructions that do not co-issue: `S_SETREG`; **any branch or instruction
  that directly reads or writes the PC**; **instructions during xnack-replay**.

**Performance meaning**: `S_WAIT_ALU` and `S_DELAY_ALU` are near-free scheduling hints;
`S_SETREG`, branches and any xnack-replay window are **not** — each costs a full issue slot.

---

## 4. Instruction fetch and delivery (SOURCE FACT)

§5.7.1, printed 231 (physical 240).

- L1 instruction cache (**per WGP**) can supply **8 DWORDs to each of 4 SIMDs per cycle**.
- Those 8 DWORDs land in the **Instruction Store (IS)**, which supplies **4 DWORDs per cycle
  to each of two different waves per cycle** — *not* 8 DWORDs to the same wave — subject to
  bank conflicts in the L1 and IS caches.
- IS cache is **4 kB per SIMD**, shared by all waves on that SIMD (§5.4, printed 226).

| Instruction size | 1 Wave32 | 2 Wave32's |
|------------------|----------|-----------|
| 1 DWORD | 1 per cycle | 1 inst per cycle |
| 2 DWORD | 1 per cycle | 1 inst per cycle |
| 3 DWORD | **16 per 23 cycles (0.69 IPC)** | 1 inst per cycle |
| 4 DWORD | **4 per 7 cycles (0.57 IPC)** | 1 inst per cycle |

> *"Hardware appears to be able to sustain 1 instruction per clock up to roughly **2.08
> dwords/instruction**."*

**Performance meaning (SOURCE FACT + direct consequence)**: a single wave executing a long
run of wide encodings (VOP3+literal = 96-bit = 3 DWORDs, VOPD3, 4-DWORD forms) is
**front-end limited below 1 IPC** even with a perfect back end. §5.7.5 (printed 233) states
this directly for VOP3+literal: *"the machine cannot run at full rate with long strings of 96
bit instructions."* Two waves alternating restore 1 inst/cycle.

### 4.1 Prefetch and preload

§5.4–5.5, printed 226–227 (physical 235–236).

- Hardware prefetches **3 × 64-byte cachelines ahead of the current PC** per wave into the
  first-level instruction cache.
- `MODE.SCALAR_PREFETCH_EN` lets only selected waves prefetch — including *only the first
  wave of each draw/dispatch launched to each WGP*.
- **Shader Preload** ("initial shader prefetch"): driver sets `INST_PREF_SIZE` =
  *"Number of bytes to prefetch in units of 128 bytes: (0 - 255) × 128 bytes."*
  Registers: `SPI_PGM_RSRC{PS,GS,HS}4`, `COMPUTE_PGM_RSRC3`. **Set `INST_PREF_SIZE = 0` to
  disable.**
- SQG keeps a table of `PC+VMID` with a per-WGP bitmask; the **first wave to each WGP with a
  unique PC** performs the preload and gets `SCALAR_PREFETCH_EN=1`. FIFO replacement. Table is
  flushed when preload is turned off, or on a GCR that flushes instruction caches, or by
  writing `SQG_CONFIG.SQG_ICPFT_CLR`.

### 4.2 Shader padding is a prefetch consequence — CORRECTNESS REQUIREMENT

§2.5, printed 26 (physical 35). *"the user must pad all shaders with **64 extra DWORDs (256
bytes)**"*; `S_CODE_END` is recommended padding.

```
EADDR = byte address of S_ENDPGM
NPadBytes = 192 + (EADDR%128 >= 64 ? 64 : 0) + (60-(EADDR%64))
```
IS-cache uses **16-DWORD** cachelines (current + 3 ahead); SQC-I$ uses **32-DWORD (0x80 byte)**
cachelines. Worst case reaches **316 bytes past `S_ENDPGM`**, as little as 192 bytes depending
on alignment.

---

## 5. Branches and EXEC==0 skipping (SOURCE FACT)

§5.3.7, printed 226 (physical 235); §3.2.2.1, printed 29 (physical 38).

| Branch case | Cost |
|-------------|------|
| **Not taken** | penalty of **3 cycles** before continuing |
| **Taken** | flushes the instruction buffer, but may hit in the instruction store |

Repeat-rate view (§5.7.4, printed 232): Branch not taken **3**; branch taken hitting IS-cache
**9+**; branch taken missing IS$ but hitting SQC-I$ **24**; SALU jump/call/set_pc/swap_pc/rfe
hitting IS$ **17**.

*"Branch performance can be improved by ensuring that the branch target is resident in the
instruction store (IS). The instruction store is a cache and **no specific prefetch controls
are needed**."*

### 5.1 EXEC==0 instruction skipping

*"The hardware skips some vector instructions when EXEC==0 and this may reduce the need for
some branches."*

| Class | Skippable when EXEC==0? |
|-------|------------------------|
| VALU | **Yes**, except: writes SGPRs/VCC; **WMMA ops are never skipped**. Skipping is *timing-dependent* and might not occur after a `V_CMPX`. |
| `V_NOP`, `V_PIPEFLUSH`, `V_READLANE`, `V_READFIRSTLANE`, `V_WRITELANE` | **Never** |
| `GLOBAL_INV`, `GLOBAL_WB`, `GLOBAL_WBINV` | **Never** |
| VMEM | Only if `EXEC==0` **and** `LOADcnt / STOREcnt / ASYNCcnt / TENSORcnt == 0`. FLAT additionally requires `DScnt==0`. |
| LDS | Only if `DScnt==0` **and** `EXEC==0` |
| **TDM** | **Never skipped, even if EXEC==0** |

*"Memory instructions can only be skipped when their corresponding counter is already zero,
so by skipping it no data is loaded and it's as if the instruction completed in one cycle."*

**Tuning implication (INFERENCE, clearly labelled)**: EXEC==0 skipping is *opportunistic* and
counter-gated. For a divergent region of more than a few instructions the source explicitly
recommends `CBRANCH` instead (§3.2.2.1, printed 30 / physical 39): *"It is recommended to use
CBRANCH to rapidly skip over code (more than a few instructions) when it is likely that the
EXEC mask is zero."* Relying on skipping to make a long masked-off region free is **not** safe,
because outstanding memory counters suppress it.

---

## 6. Prerequisites, conditions and units

| Quantity | Value | Unit | Condition |
|----------|-------|------|-----------|
| Issue rate per class | 1 | instr / cycle / SIMD | no resource conflict; VMEM shared across 2 SIMDs |
| Forward-progress interval `N` | ~4096 | clocks | forward-progress bit set at wave create |
| WG priority rotation period | ~32 | clocks | equal-priority mode enabled |
| `S_SETPRIO_INC_WG` effect delay | ~4 | cycles | — |
| `RUI` | 4…256 | clocks | 3-bit field, one register per chip |
| Sustainable 1 IPC ceiling | ~2.08 | DWORDs / instruction | single wave |
| IS cache | 4 | kB per SIMD | shared by all waves on that SIMD |
| HW instruction prefetch depth | 3 × 64 | bytes ahead of PC | per wave |
| `INST_PREF_SIZE` unit | 128 | bytes, ×(0–255) | preload |
| Shader padding | ≥192, up to 316 | bytes past `S_ENDPGM` | alignment-dependent |
| Branch not-taken penalty | 3 | cycles | — |

---

## 7. Bottleneck symptoms

| Symptom | Likely mechanism | Section |
|---------|------------------|---------|
| IPC < 1 with a single hot wave and wide encodings | instruction-fetch DWORD limit (>2.08 DW/instr) | §5.7.1 |
| IPC < 1 with many resident waves and short encodings | back-end: GPR banks / dependency counters | §5.3.2, §5.3.1 |
| Two SIMDs each achieving ~½ expected VMEM/LDS rate | Tex/LDS bus shared by the SIMD pair | §5.1.1, §5.3.6.1 |
| Priority inversion / starved waves in a cooperating WG | `S_SETPRIO` combined with WG round-robin (`DEGGIGXX2-2303`) | §5.2.2 |
| High branch cost in a tight loop | branch target missing IS$ (24 cycles vs 9+) | §5.7.4 |
| First-wave-per-WGP latency spike | shader preload / `SCALAR_PREFETCH_EN` behaviour | §5.5 |
| Divergent region not free despite EXEC==0 | outstanding `LOADcnt`/`DScnt`/`TENSORcnt` blocking skip | §3.2.2.1 |

---

## 8. Relevant existing PMC coverage IDs

**All are `binding_status: unbound`** — coverage families only, no event names or selectors.

| Concern | Coverage record ID | Block |
|---------|-------------------|-------|
| Issue rate | `MI400_SQ_IPC` | MI400-SQ |
| VALU issue backpressure | `MI400_SQ_VALU_STALL` | MI400-SQ |
| SALU issue backpressure | `MI400_SQ_SALU_STALL` | MI400-SQ |
| VMEM issue backpressure | `MI400_SQ_VMEM_STALL` | MI400-SQ |
| Wave waiting to be selected | `MI400_SQG_WAVE_ISSUE_WAIT` | MI400-SQG |
| Wave waiting on data | `MI400_SQG_WAVE_DEPENDENCY_WAIT` | MI400-SQG |
| Wave actively executing | `MI400_SQG_WAVE_EXEC` | MI400-SQG |
| Divergence | `MI400_SQG_WAVE_DIVERGENCE` | MI400-SQG |
| Instruction mix | `MI400_SQG_INSTR_MIX_SALU`, `MI400_SQG_INSTR_MIX_VALU` | MI400-SQG |
| Active WGPs | `MI400_SQ_ACTIVE_WGPS` | MI400-SQ |

> These IDs are **KB catalog identifiers, not hardware event names.** A family is **not**
> guaranteed to map to exactly one hardware counter register, and the per-block register
> budget alone does **not** guarantee a schedulable profiling pass.

**Note (§8, printed 287)**: SPG describes an on-chip *"stochastic performance sampling"*
feature that periodically selects one wave per SIMD and records its PC, the instruction type
it was trying to issue, and **why it did not issue** (no instructions / waiting on dependency
/ other wave issued / execution unit stalled). This is architecturally the ideal instrument
for §5.1–5.2 questions. **No binding, event name or enable sequence for it is available**, so
it cannot be planned as a PMC pass.

---

## 9. Diagnostic hypotheses and controlled experiments

**None of the below has been executed. No GPU was accessed. No measurement is claimed.**

### H1 — "Low IPC is front-end (encoding width), not back-end"
- **Prediction**: IPC ceiling tracks DWORDs/instruction, saturating near 2.08 DW/instr.
- **Experiment (design only)**: build three kernels with identical dependency structure and
  identical dynamic instruction count, differing only in encoding width — (a) VOP2 (1 DW),
  (b) VOP3 (2 DW), (c) VOP3 + 32-bit literal (3 DW). Single wave per SIMD to remove
  multi-wave fill. Compare `MI400_SQ_IPC` family.
- **Control**: repeat with 2 waves/SIMD; §5.7.1 predicts 3-DWORD IPC recovers to ~1.
- **Falsifier**: if 1-wave and 2-wave IPC are equal, the limit is not instruction fetch.

### H2 — "VMEM/LDS rate halves because the bus is shared by the SIMD pair"
- **Prediction**: aggregate LDS throughput with waves on both SIMDs of a pair ≈ the same as
  with waves on one SIMD of that pair; distributing across *different* pairs scales.
- **Experiment (design only)**: fix total wave count; vary SIMD placement between
  same-pair and cross-pair. Compare `MI400_LDS_BW`, `MI400_SQ_SP_GL0_BUS_UTIL`.
- **Caveat**: SIMD placement is not directly programmable from HIP; this needs a
  dispatch-shape proxy and should be treated as a **weak** experiment.

### H3 — "`S_SETPRIO` + WG round-robin causes uneven wave progress" (`DEGGIGXX2-2303`)
- **Prediction**: with equal-priority mode on and differing `USER_PRIO`, per-wave retire
  timestamps spread markedly vs. uniform `USER_PRIO`.
- **Experiment (design only)**: cooperative WG kernel writing a per-wave completion
  timestamp; A/B uniform vs. differing `USER_PRIO`. Compare spread, not mean.
- **Note**: this reproduces a **source-reported known issue**; a negative result would be
  evidence about *this* silicon revision, not a refutation of the tracker.

### H4 — "Branch target residency dominates loop overhead"
- **Prediction**: loop bodies sized to fit the 4 kB per-SIMD IS cache show branch-taken cost
  near the 9+ figure; bodies exceeding it approach 24.
- **Experiment (design only)**: sweep loop-body size across the 4 kB IS boundary with a fixed
  trip count. Compare instruction-cache families on `MI400-SQG`.

---

## 10. Applicability

| Aspect | MI450 / XCD-ML | MI430 / XCD-HPC | Stepping |
|--------|----------------|-----------------|----------|
| Issue classes, arbitration, priority (§5.1–5.2) | applies | applies | **unknown** — §5.1/§5.2 carry no stepping label |
| `S_SETPRIO_INC_WG` | "New for MI400" | "New for MI400" | unknown |
| Co-issue table (§5.3.3) | applies | applies | unknown |
| Instruction fetch rates (§5.7.1) | applies | applies | unknown |
| Wave64 rows in related tables | **N/A — MI400 has no wave64** | **N/A** | inherited text |

No section in this page is labelled A0 or B0. Only §5.3.5.2.2 (see `mi400-valu-coexec`)
carries an explicit "MI450-B0" label.

---

## 11. Evidence classification

| Claim class | Where |
|-------------|-------|
| **Source fact** | §§1–5 tables and quotations, all cited to printed/physical pages |
| **Inference** (labelled inline) | §5.1 tuning implication; §4 "front-end limited" consequence |
| **Example code** | none reproduced here; §9.2 waterfall example lives in `mi400-pattern-spg-stalls` |
| **Measurement** | **none** — no benchmark, no GPU run, no measured value on this page |

---

## 12. Confidence

`source-reported`. Single source (`spg-mi400`). Values inherit the Chapter 5 vendor hedge.
Not `cross-checked` — no second independent source corroborates the §5 issue rates.

---

## 13. Unresolved questions

1. **Waves per SIMD** — `0..9` vs `0..15` contradiction in §5.2.3 (C2). Unresolved.
2. Whether the *"Currently no chips support co-issue"* remark in the `CC_GC_SHADER_RATE_CONFIG`
   bit-6 description (§5.6, printed 229) contradicts §5.7.5's *"capable of issuing two VALU
   instructions per cycle per SIMD32 … from different waves"*. Both preserved; see
   `mi400-valu-coexec` §Contradiction.
3. Exact clause-length limit and the interaction of internal instructions with it — §5.1.1
   says internal ops count against clause length but does not state the limit; §4.3 clause
   rules were only **partially read** (printed 65–75, `READ-TARGETED`).
4. Whether IS-cache and SQC-I$ bank conflicts have a documented rate — §5.7.1 mentions them
   ("subject to bank conflicts") without quantifying.
5. No binding exists for the §8 stochastic performance sampler.

---

# BATCH 2 ADDITIONS (2026-09-09)

From SPG **§1.5** (printed 18–19), **§4.6.1** (printed 114–115), **§4.6.2** (printed 116–122)
and **§4.6.9** (printed 137–142) — all `NOT-REVIEWED` after Batch 1. Nothing above this line
was altered.

## 14. §1.5 — the instruction front-end, quantified

Chapter 5 describes issue *policy*. §1.5 describes the *structures*, with numbers Chapter 5
never gives.

> "The shader program is read from the **L1-instruction cache in the SQC block. This cache can
> feed up to 8 DWORDs per clock independently to each SQ in the WGP.** Within each SQ, there is
> a smaller **4kB "Instruction Store Cache" (IS)** to help hide instruction fetch latency from
> SQC. **This cache serves the waves within that SIMD, and can supply 4 DWORDs per cycle to
> each of two different waves.** Each wave has an instruction buffer — **a 16-DWORD FIFO** of
> instructions it has yet to issue. This Instruction Store cache pushes data into each wave's
> Instruction Buffer (IB) to keep waves supplied with instructions. **The IS attempts to
> prefetch 3 cachelines (of 16-DWORDs) from the SQC-I$ ahead of the PC of each running wave to
> reduce IS cache misses. Branches can hit in this instruction-store, but not into the IB.**"
> — §1.5, printed 19 (physical 28)

| Structure | Capacity / rate | Scope |
|---|---|---|
| SQC **L1 instruction cache** | **8 DWORDs per clock**, independently, to **each** SQ | per WGP |
| **IS** (Instruction Store cache) | **4 kB**; **4 DWORDs/cycle to each of 2 different waves** | per SQ (per SIMD) |
| **IB** (Instruction Buffer) | **16-DWORD FIFO** | per wave |
| IS prefetch depth | **3 cachelines of 16 DWORDs** ahead of each running wave's PC | per running wave |
| Branch target lookup | **hits in IS**, **never in IB** | — |

**Three consequences that follow directly from these numbers:**

1. **The IS serves only 2 waves per cycle.** With more than two instruction-hungry waves per
   SIMD, instruction supply itself becomes an arbitration point — independent of any data
   dependency. This is a *structural* limit that occupancy tuning cannot remove.
2. **A taken branch discards the IB but may still hit in the IS.** The IB is a 16-DWORD FIFO of
   *sequential* instructions; a branch invalidates it. Short backward loops that fit inside the
   IS therefore cost far less than loops that miss it. The source states the mechanism; it
   gives **no cycle cost for the IB refill**, and none is invented.
3. **IS prefetch is 3×16 = 48 DWORDs ahead.** Straight-line code longer than that between
   branches keeps the prefetcher useful; dense branching outruns it.

This quantifies §5.7.1's otherwise unquantified statement that instruction fetch is "subject to
bank conflicts" — **unresolved question 4 above is narrowed, not closed**: the *capacities* are
now known, the *conflict rate* is still unstated.

### 14.1 Issue classes, restated from §1.5 (corroborates §1)

> "**Every clock cycle, each SQ chooses one wave to issue one instruction of each type** and
> issues it to the corresponding execution unit:
> • Scalar ALU or Scalar Memory
> • Vector ALU
> • Vector Memory (Texture & LDS)
> • One of: Branch, Message, Barrier"
> — §1.5, printed 19 (physical 28)

**Note that "Scalar ALU **or** Scalar Memory" share one slot, and Branch/Message/Barrier share
one slot.** Two independent sections now agree on this grouping.

### 14.2 The VMEM/LDS shared bus and `VMEMarb`

> "**Vector Memory and LDS operations share a common bus from the pair of SP's (SIMD32's) in a
> row to LDS and TA. The bus can carry up to one wave32 LDS or TA (buffer) instruction per
> clock, but LDS and TA can stall each other.** Each of the two SQ's picks either one LDS or
> one TA instruction per clock and sends it a shared arbiter (**"VMEMarb"**). This arbiter
> decides between the two SIMD and between TA and LDS — **if one execution unit is full (e.g.
> TA) it can still send instructions to the other. This bus structure allows FLAT instructions
> to run at the same rate as GLOBAL.**"
> — §1.5, printed 19 (physical 28). *("sends it a shared arbiter" is verbatim.)*

| Fact | Value |
|---|---|
| Bus scope | one per **SIMD pair** (a "row") |
| Bus rate | **one wave32 LDS *or* TA instruction per clock** |
| Cross-stall | **LDS and TA can stall each other** |
| Arbiter | `VMEMarb` — arbitrates between the 2 SIMDs *and* between TA and LDS |
| Head-of-line relief | a full TA does **not** block LDS (and vice versa) |
| Consequence | **FLAT runs at the same rate as GLOBAL** |

**This names the arbiter (`VMEMarb`) and the exact sharing granularity (SIMD pair)** that
`mi400-instruction-throughput` §5 describes from the Chapter 5 side. **Two sections agree.**
`VMEMarb` is a **hardware block name, not a PMC event** — no binding is derived from it.

### 14.3 Execution-unit summary from §1.5

> "A WGP is composed of:
> • **4 SIMD32's** — executes Vector ALU ops on 32 work-items per cycle, and contains VGPRs
> • **4 SQ's** — one per SIMD32. Handles waves state, instruction issue and executes scalar instructions
> • **1 instruction cache and 1 constant cache** (SQC, Instruction Cache and Scalar Data Cache)
> • **1 Combined LDS and CU-cache**
>   ◦ **Each SIMD-pair shares a bus into the LDS/WGP$**
>   ◦ This unit also contains the matrix (tensor) DMA unit (**"TDM"), per SIMD-pair**"
>
> "**Wave32 ALU instructions can typically execute in one cycle and are issued every cycle.**
> **Only wave32 is supported.**"
> — §1.5, printed 18 (physical 27)

**"TDM per SIMD-pair"** ⇒ **2 TDM units per WGP**. Cross-linked to `mi400-tdm-sync`, whose
`TENSOR_SIMD_CNT` limit of 6 is per SIMD.

> "The Scalar-ALU **typically processes one instruction per cycle**, taking 2 inputs from:
> SGPRs or hardware registers, and producing a single output…"
> "The vector ALU (SIMD32) … **can compute one instruction on each of 32 lanes once per
> cycle.** … Internally, it is **divided into a main (FMA) math pipeline and a parallel
> transcendental pipeline.**"
> — §1.5, printed 19

## 15. §4.6.1 — instruction width can cost issue bandwidth

> "…formats may use a 64-bit literal constant. Note however that **VOP3 plus a literal makes a
> 96-bit instruction and excessive use of this combination may reduce performance.**"
> — §4.6.1, printed 115 (physical 124)

A 96-bit instruction consumes **3 DWORDs** of the 16-DWORD IB and of the IS's 4-DWORD/cycle
supply (§14). **The source states the effect qualitatively ("may reduce performance") and does
not quantify it.** The mechanism is nonetheless clear from §1.5's numbers and is recorded as
`inferred`: heavy VOP3+literal code reduces the number of instructions the front-end can keep
buffered per wave.

Also from §4.1 (printed 57 / physical 66):

> "The following instruction formats may be followed by a **32-bit literal constant**: SOP2,
> SOP1, SOPC, VOP1, VOP2, VOPC, VOP3, VOP3SD, VOP3P, VOPD.
> The following instruction formats may be followed by a **64-bit literal constant**: SOP2,
> SOP1, SOPC, VOP1, VOP2, VOPC."

**VOP3/VOP3SD/VOP3P/VOPD may take a 32-bit literal but not a 64-bit one.**

## 16. §4.6.2 — the two-scalar-value issue limit

> "'scalar value' = SGPR, VCC, M0, EXEC, SCC **or literal constant**, and also: `shared_base`,
> `shared_limit`, `flat_scratch_base_lo`, `flat_scratch_base_hi`
> • **Instructions may use at most two Scalar Values**: SGPR, VCC, M0, EXEC, SCC, Literal
> • All instruction formats including VOP3 and VOP3P **may use one literal constant**
>   ◦ **Inline constants are free** (do not count against 2 scalar value limit).
>   ◦ **Literals may not be used with DPP**
>   ◦ It is permissible for both scalar values to be SGPRs, although **VCC counts as an SGPR**.
>     ▪ **VCC when used implicitly counts against this limit: `ADD*_CI`, `SUB*_CI`, `DIV_FMAS`,
>       `CNDMASK`**
>   ◦ **64-bit shift instructions can use only one scalar value input, and can't use the same
>     one twice** (inlines don't count against this limit)
>   ◦ Using the same scalar value twice only counts as a single scalar value…"
> — §4.6.2, printed 118–120 (physical 127–129)

| Rule | Cost of violating |
|---|---|
| ≤ **2** scalar values per instruction | encoding illegal |
| **Inline** constants | **free** — do not count |
| **VCC counts as an SGPR**, even when implicit | silently consumes one of the two slots |
| 64-bit shifts | **only 1** scalar value, and not repeated |
| Literals + DPP | **illegal combination** |

**The implicit-VCC clause is the trap.** `V_ADD_CO_CI_U32`, `V_SUB_CO_CI_U32`, `V_DIV_FMAS_*`
and `V_CNDMASK_*` consume a scalar slot **without naming VCC in the assembly**. A sequence that
looks like it uses one SGPR may actually be at the limit.

This connects directly to §5.7.5 (printed 234): *"VALU instructions can include up to 2 SGPR
sources and **run at full rate (if no SGPR bank conflicts)**."* **Two sections agree on the
limit of 2**; §5.7.5 adds the bank-conflict caveat, §4.6.2 adds what counts toward it.

> "`V_PERMLANE*` **may not occur immediately after a `V_CMPX`**. To prevent this, any other
> VALU opcode may be inserted (e.g. `V_NOP`)." — §4.6.2, printed 121

A **1-instruction scheduling hole** that hardware does not fill. Same family as the WMMA
`V_CMPX` hazard in `mi400-wmma-hazards` §4.2.

> "The readlane lane-select is **limited to the valid range of lanes (0-31 for wave32) by
> ignoring upper bits** of the lane number." — §4.6.2, printed 119

## 17. §4.6.9 — DPP costs one extra cycle

> "**DPP ops require an additional cycle between a VALU op that uses DPP and a dependent op
> that consumes that result, otherwise a pipeline stall occurs.**"
> — §4.6.9, printed ~140 (physical ~149)

**Identical in substance to the §5.7.5 footnote** (printed 235, IMAGE-VERIFIED): *"DPP
instructions incur an extra cycle of delay to execute, and this requires an additional cycle
between a VALU op that uses DPP and a dependent op that consumes that result, otherwise a
pipeline stall occurs."* **Two independent sections agree** — this is one of the
better-corroborated timing facts in the document. See `mi400-valu-performance-classes` §1.3,
where DPP is additionally classified as a **"Both pipes"** performance class.

The §4.6.9 cross-lane instruction inventory (`V_PERM_B32`, `V_PERMLANE16_B32`,
`V_PERMLANE16_VAR_B32`, `V_PERMLANEX16_B32`, `V_PERMLANEX16_VAR_B32`, `DPP8`, `DPP16`,
`V_PERMLANE_IDX_GEN`, `V_PERMLANE_BCAST_B32`, `V_PERMLANE_UP_B32`, …) carries a per-opcode
`NO DPP` / `Allow DPP` column. **That table is not transcribed here** — it is a functional
capability list, not a performance table, and its column association was not visually
confirmed.

> "**BUG: Navi4x has an issue where 64-bit integer ops using DPP may hang. This is illegal, but
> hardware does not [detect it]**" — §4.6.9, printed ~141

**Attributed to Navi4x, not to MI400.** Recorded as printed; **no MI400 claim is made from it.**
