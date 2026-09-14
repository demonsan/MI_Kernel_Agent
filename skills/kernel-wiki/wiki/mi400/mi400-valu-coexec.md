---
{
  "id": "mi400-valu-coexec",
  "title": "VALU Pipelines, Co-Execution, WMMA Hazards and Rate Fuses",
  "type": "instruction",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "valu",
    "wmma",
    "swmmac",
    "xdl",
    "trans",
    "coexec",
    "co-issue",
    "vopd",
    "hazard",
    "v_nop",
    "derate",
    "fuses",
    "fp64",
    "matrix"
  ],
  "ip_blocks": [
    "SP",
    "SQ"
  ],
  "sources": [
    "spg-mi400"
  ],
  "related": [
    "spg-performance-index",
    "mi400-instruction-throughput",
    "mi400-instruction-latency",
    "mi400-gpr-banking",
    "mi400-issue-arbitration",
    "mi400-dependency-counters",
    "mi400-pattern-spg-stalls",
    "mi400-sq-sqg",
    "mi400-valu-performance-classes",
    "mi400-wmma-hazards",
    "mi400-ecc-reliability",
    "mi400-corrections-ledger"
  ]
}
---

# VALU Pipelines, Co-Execution, WMMA Hazards and Rate Fuses

## Subject and IPs

The three VALU math pipelines, what may execute in parallel with what, the **software-managed**
WMMA data hazard, and the export-control rate-reduction fuses.
**IPs**: SP (CoreMACC, SideMACC, Trans MACC, XDL MACC, DP MACC), SQ (instruction arbiter, rate limiter).

> **Inherited source hedge** (§5 preamble, printed 212 / physical 221) — Chapter 5 values are
> vendor **estimates**. **MI400 is wave32-only.**

Primary sections: **§5.3.5 printed 221–224 (physical 230–233)**, **§5.6 printed 227–229
(physical 236–238)**, **§5.7.5 printed 233–235 (physical 242–244)**, §4.3.7.1 printed 86.

---

## 1. Pipeline structure (SOURCE FACT)

§5.7.5, printed 233 (physical 242) — IMAGE-VERIFIED.

> *"Internally, the VALU has **three math pipelines**: one for general math including FMA, one
> for **WMMA** ops, and another for **Transcendental** functions."*

| Pipeline | Also called | Depth | Dependent-issue requirement |
|----------|-------------|-------|----------------------------|
| **Main / FMA** = CoreMACC + SideMACC | "core/side macc" | **5 stages** | **4 waitstates** or independent instructions |
| **Transcendental** | "trans macc" (16- and 32-bit only) | **7 stages** | **6 waitstates** |
| **XDL** | WMMA and DOT on 16-bit-and-smaller data | (see co-exec grids) | see §3 — **software-managed** |
| Instructions using **both** pipelines | — | **7 stages** | 6 waitstates |
| DP-MACC | FP64; 64-bit trans ops *"are treated like DPMACC ops"* | — | 8 waitstates (fma_f64 → fma_f64) |

- *"The FMA pipe can accept up to 1 instruction per cycle, but the transcendental pipe requires
  **at least 2 cycles per wave32 instruction**."* (§5.7.5)
- *"The 'main'/'FMA' pipeline is actually composed of two separate execution units: the
  **CoreMACC and SideMACC**. In some cases both of these can be used in parallel (e.g. for
  **VOPD**…)."* (§5.7.5)
- *"WMMA ops using **16-bit data or smaller** run on the '**XDL**' math pipeline."* (§5.7.5)

**Completion ordering** (§4.3.7.1, printed 86 / physical 95): the four classes
**Core/Side Macc**, **Trans Macc**, **DP-macc**, **XDL-macc** each complete in order internally
but **out of order with respect to each other**. `Trans64` is in order with DP-macc;
"trans-macc" is 16-/32-bit only.

---

## 2. Co-issue vs. co-execution — the source's own definitions (SOURCE FACT)

§5.3.5.2, printed 222 (physical 231). **These two terms are not synonyms.**

| Term | Source definition |
|------|-------------------|
| **Co-Issue** | *"issuing 2 VALU instructions in the same cycle, **1 each from two different waves**"* |
| **Co-Execute** | *"begin executing a multi-cycle VALU instruction and **in subsequent cycles**, issue and execute another instruction which executes in parallel with the first"* |

**VOPD is a third, distinct thing**: *"The VALU can issue and execute two wave32 VALU
instructions at the same time **from a single wave** using a VOPD ('D' = dual) instruction
encoding."* (§5.3.5.2.1). §5.3.5.2.2 restates: *"VOPD/VOPD3: the instruction itself is two
instructions (core + side MACC)."*

### 2.1 Transcendental co-execution (SOURCE FACT)

§5.3.5.2.2, printed 222–223 (physical 231–232).

> **Wave32**: *"After issuing a 32-bit transcendental (which takes 2 cycles to execute), there
> are N-1 opportunities for co-execution … During this time, any core or side-macc op may be
> issued and co-execute with the trans op."*

Confirmed by §5.7.5 (printed 233): *"one wave should be able to issue this instruction sequence
at 1 instruction per cycle (wave32): `{ trans32, mul_f32, mul_f32, mul_f32 }`."*

> **Wave64 text is present in the source but is inherited** — MI400 has no wave64.

### 2.2 Allowed co-execution combinations — NEW for MI400 (SOURCE FACT)

§5.3.5.2.2, printed 223 (physical 232) — IMAGE-VERIFIED. Marked *"New for MI400 (not in Navi4)"*.

> *"The VALU can co-execute **FP16/BF16 and smaller data type DOT and WMMA ops** with other
> 'normal' math operations. **Multi-cycle 'normal' math operations generally do not co-execute
> or co-issue** with other instructions."*

Allowed:
- **WMMA then core/side MACC** operation, from the same or different wave
  — *"This includes VOPD/VOPD3 so long as the ops are **not FP64**"*
- **WMMA then trans MACC** operation, same or different wave
- **Trans then core/side MACC** operation, same or different wave
- **VOPD/VOPD3** — the instruction itself is two instructions (core + side MACC)
- **NOT: SGEMM/DGEMM operations**

> *"The shader can co-execute **two but not three** instructions simultaneously
> (not: WMMA + Trans + multicycle-vector)."* — §5.3.5.2.2, printed 224 (IMAGE-VERIFIED)

---

## 3. THE WMMA / XDL SOFTWARE HAZARD (SOURCE FACT — correctness-critical)

§5.3.5.2.2, printed 223 (physical 232) — IMAGE-VERIFIED, emphasised in the source itself.

> *"**The VALU cannot detect hazards between co-executing XDL instructions and
> core/side/trans ops.** If there is a data hazard, then a number of `V_NOP`s or independent
> VALU ops must be issued **equal to the number of 'co-execution cycles' of the earlier
> instruction of the pair** that have a data hazard."*

| Pairing | Hazard? | Who resolves it |
|---------|---------|-----------------|
| single-cycle **then** multi-cycle | **no hazard** | — |
| multi-cycle **then** single-cycle | **hazard possible** | **software** |
| multi-cycle **then** multi-cycle | **hazard possible** | **software** |
| **trans then core/side** | hazard | **hardware detects and stalls** — explicitly excluded |

Restated in §4.3.7.3, printed 90 (physical 99): *"This is new for MI400: Hardware does not
detect data dependencies between co-executing multicycle instructions from the same wave. The
user must insert either `V_NOP`s or independent VALU instructions to cover the co-execution
cycles … For TRANS ops, the requirement is: **1 independent op or `V_NOP`** (since TRANS takes
2 cycles) after the trans op before its sources can be overwritten or the output of the trans
op can be used."*

**This is a silent-wrong-answer class of bug, not a performance issue.** It is listed here
because the mitigation (`V_NOP` padding) has a direct throughput cost.

### 3.1 Co-execution cycle grids

`[I]` = **Issue** co-exec — a cycle in which the user may *start* a new instruction
co-executing during an XDL instruction, or continue a previously issued multicycle
instruction. *"In practice, this is limited to TRANS and Tensor-LUT (`v_perm_pk16`)
instructions."*
`[X]` = **Exec** co-exec — a cycle in which a previously issued multicycle vector instruction
can continue to execute **if it does not read any VGPRs during this cycle**.

Source reference given: `//gpuH.er/mi400/doc/architecture/subsystem/SH/Feature_Specs/MI400 VALU co-issue and co-exection.docx` (**export restricted; not available**).

#### Co-execution cycles in **MI450-B0** — §5.3.5.2.2, printed 223–224 — **IMAGE-VERIFIED**

| Op | Data | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8–15 |
|----|------|---|---|---|---|---|---|---|---|------|
| WMMA | F16/BF16 | X | X | I | I | X | X | I | I | *(blank)* |
| WMMA | INT8 | X | X | I | I | X | X | I | I | `XXIIXXII` |
| SWMMA | F16/BF16/F8 | X | X | X | I | X | X | X | I | *(blank)* |
| SWMMA | INT8 | X | X | X | I | X | X | X | I | `XXXIXXXI` |
| WMMA 16x16x64 | FP8/BF8 | X | X | X | I | | | | | |
| WMMA 16x16x128 | FP8/BF8 | X | X | X | I | X | X | I | I | |
| WMMA 16x16x128 | F8F6F4: !both F4 | X | X | X | I | X | X | I | I | |
| WMMA 16x16x128 | F8F6F4: both F4 | X | X | X | I | | | | | |
| WMMA 32x16x128 | F4 | X | X | X | I | X | I | X | I | |
| `V_TRANS` | – | X | I | | | | | | | |
| `V_PERM_PK16*` | – | X | I | I | I | | | | | |

#### Co-execution cycles in **MI430** — §5.3.5.2.2, printed 224 — **IMAGE-VERIFIED**

| Op | Data | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8–15 |
|----|------|---|---|---|---|---|---|---|---|------|
| WMMA | F16/BF16 | X | X | X | I | I | X | I | I | `XXIIXXII` |
| WMMA | INT8 | X | X | I | I | X | X | I | I | `IIXXIIXX` |
| SWMMA | F16/BF16 | X | X | X | I | I | X | I | I | `XXIIXXII` |
| SWMMA | INT8 | X | X | X | I | I | X | I | I | `XXIIXXII` * |
| WMMA 16x16x64 | FP8/BF8 | X | X | X | I | I | X | I | I | `XXIIXXII` |
| WMMA 16x16x128 | FP8/BF8 | X | X | X | I | I | X | I | I | `XXIIXXII` * |
| WMMA 16x16x128 | F8F6F4: !both F4 | X | X | X | I | I | X | I | I | `XXIIXXII` * |
| WMMA 16x16x128 | F8F6F4: both F4 | X | X | X | I | I | X | I | I | `XXIIXXII` |
| WMMA 32x16x128 | F4 | X | X | X | I | I | X | I | I | `XXIIXXII` * |
| `V_TRANS` | X | X | I | | | | | | | |
| `V_PERM_PK16*` | X | X | I | I | I | | | | | |

> **Footnote, verbatim**: *"`*`: MI430: 1x1x6x128_F8F6F4, F4, and Int8 take **32 cycles**.
> Repeat the same pattern except **cycle 18 is "I"**."*
> `1x1x6x128` is almost certainly a typo for `16x16x128` — **preserved as printed, not corrected.**
>
> **Also verbatim**: *"The **final cycle of matrix operations is not available for
> co-execution if the next instruction is a WMMA with load-scale**."*
>
> Source oddity: in the MI430 table the `V_TRANS` and `V_PERM_PK16*` rows carry `X` in the
> **Data** column (where the MI450 table has `–`). Preserved as printed.

### 3.2 Co-execution slot counts (SOURCE FACT)

§5.7.5, printed 235 (physical 244). *"how many VALU (core/side-macc) instructions can be issued
and co-executed with the first multi-cycle instruction."*

| Instruction | Wave32 co-exec slots |
|-------------|---------------------|
| Transcendental (2-cycle) | **1** |
| WMMA dense 4–16 bit (8-cycle) | **4** |
| WMMA dense 4–16 bit (16-cycle) | **8** |
| Scaled-WMMA (8-cycle) | **3** |
| Scaled-WMMA (16-cycle) | **6** |
| WMMA sparse 4–16 bit (8-cycle) | **2** |

> **`visual-review` flag CLEARED — this table is IMAGE-VERIFIED.**
> The former note here read *"`visual-review: pending` — this short table was **not**
> image-verified (printed 235)"*. That flag is **stale**: printed 235 (physical 244) was
> rendered at **300 dpi in three bands and read cell-by-cell** in Batch 2, and **all six rows
> and both column headers match the values published above exactly** — see **§14** of this page.
> No value changed; only the flag was cleared.
>
> The §5.3.1.x grids above are **also** verified. Cross-check retained: the MI450-B0 F16/BF16
> WMMA row has 4 `I` cycles in cycles 0–7, matching "WMMA dense 4–16 bit (8-cycle) → 4".
> **Self-consistent.**

**Performance meaning**: an 8-cycle dense WMMA offers **4** free core/side MACC issue slots.
A GEMM epilogue or a softmax fused into a WMMA-dominated loop can be made close to free — but
only if the interleaved ops are **independent** of the WMMA (§3 hazard) and are **not** FP64.

---

## 4. Reduced-rate VALU operation (export-control fuses) — SOURCE FACT

§5.6, printed 227–229 (physical 236–238). *"This section is AMD-internal only."*

> **APPLICABILITY, verbatim**: *"These fuses **do not exist in MI450 (XCD-ML)**, but **do exist
> in MI430 (XCD-HPC)**."*

### 4.1 Mechanism

- Applies **only** to operations that contribute to FLOP/IOP counts: add/sub, mul, fma, recip,
  trans and operations that include these. **Not** to: Move, Convert, Min/Max/compare, logical
  ops, shifts, round.
- Boot-time fuses written by RLC into `CC_GC_SHADER_RATE_CONFIG`; a user-writable
  `GC_USER_SHADER_RATE_CONFIG` can slow further **but never speed up**:
  `vector_derate = MAX(cc_gc_shader_rate_config.vector_rate, gc_user_shader_rate_config.vector_rate)`
- Implementation: *"issuing and executing the instruction as usual and then having the SQ **not
  accept another VALU instruction for that SIMD** for an amount of time specified by the
  slow-down factor."* Example given: a 2-cycle VALU op with a 1/4 factor ⇒ issue, then refuse
  that type for **7 more cycles**.
- **Does not apply to Texture or LDS.**
- Fuses are applied **based on source operand sizes and types, not destination**. For WMMA this
  is the **A and B matrix** data type, not C or D.

### 4.2 Register bits (SOURCE FACT)

| Bits | `CC_GC_SHADER_RATE_CONFIG` | `GC_USER_SHADER_RATE_CONFIG` |
|------|---------------------------|------------------------------|
| 0 | `WRITE_DIS` | n/a |
| 10:1 | `SHADER_RATE[9:0]` | `SHADER_RATE[9:0]` |
| 1:0 | `RATE` — slow-down for all arithmetic **except FP64** | same |
| 3:2 | `RATE64` — slow-down for FP64 (vector and DGEMM) | same |
| 5:4 | reserved | |
| 6 | `DISABLE_COEXEC` — disables co-execution of WMMA/XDL macc with core/side/trans. Forces `DISABLE_VALU_COEXECUTE=1` **and** `DISABLE_DIFF_WAVE_VALU_COISSUE=1`. *"(does not disable VOPD, only FP64+FP32 vector)"* | |
| 7 | `DISABLE_XDL` — disables all XDL math | |
| 8,9 | reserved / spare | |

Related SQ/SP config bits: `SQ_CONFIG[28]: DISABLE_DIFF_WAVE_VALU_COISSUE`,
`SQ_CONFIG[6]: DISABLE_WMMA_COEXEC` (*"→ rename to 'XDL'"*),
`SP_CONFIG[3]: DISABLE_TRANS_COEXEC`.

> **Safety note, verbatim**: *"the way the SQ is designed, the fuse slow-down logic will be
> **bypassed** if `WAVE_SCHED_MODE.DISABLE_XDL_ARB_STALL==1`. **This would defeat the fuses for
> export control.** For this reason, when the fuses are non-zero, this bit must be forced to
> zero."*

### 4.3 Fuse rate table — **IMAGE-VERIFIED (Batch 3)**

§5.6, printed 228 (physical 237). Slow-down factors — *"'4' = take 4× as long to run the
instruction (run at 1/4 rate)."* Rates are **per-WGP**.

> **`visual-review: pending` is CLEARED.** Printed 228 was rendered at **300 dpi in three
> overlapping bands** and read cell-by-cell with image input
> (`images/spg_printed228_phys237_band{1,2,3}of3_300dpi.png`, plus a full-page
> `images/spg_printed228_phys237.png`). The page footer reads `228 of 339`, re-confirming
> `printed = physical − 9`. **All 9 rows × 9 columns match the transcription below exactly.
> There are no merged cells, no blank cells and no illegible cells anywhere in this table.**
> Full record: `mi400-corrections-ledger` §40.

> **⚠ CHIP ATTRIBUTION IS AMBIGUOUS IN THE SOURCE (C3).** The heading reads
> *"MI430 XCD-ML Calculation for fuses"*, the next sentence reads *"This table is only for
> **MI450/XCD-ML** — it's likely that MI430/XCD-HPC will require some changes"*, and the table
> caption reads *"MI430 Calculation for FUSES"*. **These cannot all be true.**
> Combined with §5.6's opening statement that the fuses **do not exist in MI450**, the most
> coherent reading is that the table is for **MI430**, but the source does not say so
> unambiguously. **Recorded as unresolved; no attribution is asserted.**
>
> **Batch 3, IMAGE-VERIFIED**: all four tokens confirmed verbatim on the rendered page. The
> heading really does read *"**MI430 XCD-ML** Calculation for fuses. Rates are per-WGP"* —
> pairing the **MI430** chip name with the **XCD-ML** die name, which §1/§5.6 bind to **MI450**.
> The body sentence continues *"…it's likely that MI430/XCD-HPC will require some changes and may
> even require a new pair of fuse bits to separately control FMA_F64 and WMMA_F64 rates"*, which
> is hard to reconcile with §5.6's opening claim that the fuses exist **only** on MI430.
> **This is a semantic contradiction in the prose, not a legibility problem — image verification
> could not and did not resolve it. C3 stays UNRESOLVED.**

| Op | OPS/clk/WGP | #bits | op×bits/clk per WGP | Fuse used | 0 | 1 | 2 | 3 |
|----|------------|-------|--------------------|-----------|---|---|---|---|
| Vector F64 | 512 | 64 | 32768 | `Rate64` | 1 | 2 | 4 | 8 |
| Vector Int64 | 512 | 64 | 32768 | `Rate64` | 1 | 2 | 4 | 8 |
| WMMA F64 | 512 | 64 | 32768 | `Rate64` | 1 | 2 | 4 | 8 |
| WMMA F16 | 4096 | 16 | 65536 | `Rate` | 1 | 2 | 4 | 8 |
| WMMA I8 | 4096 | 8 | 32768 | `Rate` | 1 | 2 | 4 | 8 |
| WMMA F8 – non-block-scale | 8192 | 8 | 65536 | `Rate` | 1 | 2 | 4 | 8 |
| WMMA F8 – block-scale only | 8192 | 8 | 262144 | `Rate` | 1 | 2 | 4 | 8 |
| WMMA F6 | 8192 | 6 | 196608 | `Rate` | 1 | 2 | 4 | 8 |
| WMMA F4 | 16384 | 4 | 262144 | `Rate` | 1 | 2 | 4 | 8 |

Table caption as printed: *"**MI430** Calculation for FUSES"*, with the token `MI430` on a
**yellow highlight** and no legend for it. *(Observation only — **no meaning is assigned to the
highlight**, exactly as with Table 85's unlegended red, C18.)* Column headers verbatim:
`OPS / clk / wgp` · `#bits` · `op*bits/clk per wgp` · `Fuse used` · `0` · `1` · `2` · `3`.

### 4.3.1 The `op*bits/clk` arithmetic anomaly (C15) — **PARTIAL-RESOLVED in Batch 3**

**Product check, row by row** (image-verified values):

| Row | `OPS/clk` × `#bits` | Printed `op*bits/clk` | Verdict |
|---|---|---|---|
| Vector F64 / Vector Int64 / WMMA F64 | 512 × 64 = 32768 | 32768 | ✔ |
| WMMA F16 | 4096 × 16 = 65536 | 65536 | ✔ |
| WMMA I8 | 4096 × 8 = 32768 | 32768 | ✔ |
| WMMA F8 – non-block-scale | 8192 × 8 = 65536 | 65536 | ✔ |
| **WMMA F8 – block-scale only** | 8192 × 8 = **65536** | **262144** | ✘ — printed value is **exactly ×4** |
| **WMMA F6** | 8192 × 6 = **49152** | **196608** | ✘ — **exactly ×4** |
| **WMMA F4** | 16384 × 4 = **65536** | **262144** | ✘ — **exactly ×4** |

**What image verification settled**: the mismatch is **real in the source**, not a text-layer
linearization artifact (that was the other candidate explanation and it is now eliminated), and
it is a **uniform ×4** on all three anomalous rows — never ×2, ×3 or irregular.

**The source's own reconciliation rule**, on the same page immediately below the table
(printed 228, IMAGE-VERIFIED, verbatim):

> **"WMMA F8F6F4 rate rules:**
> ◦ if any input is FP8: use the WMMA-F8 rate - WMMA on F8 runs slower than F4 or F6 (same on gfx13)
> ◦ else if any input is FP6, use the WMMA-F6 rate - because F6 and F4 same perf, but F6 is more bits
> ◦ else use the WMMA-F4 rate This assumes F4 and F6 are the same performance. **The actual rule is:
> chose the setting that has the lower TOPS\*Bits/clock.**"

Evaluated on the **printed** `op*bits/clk` column, this rule reproduces the prose ordering
(F8-non-block-scale 65536 is the family minimum → *"F8 runs slower than F4 or F6"*; F6 196608 <
F4 262144 → *"use the WMMA-F6 rate"*). Evaluated on the **recomputed** products it does **not**
(F6 would fall to 49152, below F8-non-block-scale's 65536, contradicting the prose). So the
printed product column is the one the source's own selection rule is consistent with — **but that
still does not say which factor column is misprinted, and the source states no ×4 multiplier
anywhere.**

| Reading | Content |
|---|---|
| **A** | The `op*bits/clk` column is right and the three `OPS/clk/wgp` cells are understated ×4 (would read 32768 / 32768 / 65536) |
| **B** | The `OPS/clk/wgp` and `#bits` columns are right and the three `op*bits/clk` cells are overstated ×4 |

> **ADOPTED — conservative (lower-throughput) position: Reading B.**
> **No per-WGP throughput above `OPS/clk × #bits` is claimed for `WMMA F8 – block-scale only`
> (≤65536), `WMMA F6` (≤49152) or `WMMA F4` (≤65536) op·bits/clk/WGP.** Reading A is
> **preserved, not deleted.** In practice this changes nothing downstream: **no page in this pack
> derives a FLOP or TOPS rate from this table.** Its published purpose is the *slow-down factor*
> columns `1 / 2 / 4 / 8`, which are uniform across all nine rows and **unaffected by the anomaly**.
>
> Corroboration that the fuse-code columns are correct: printed 229 defines
> `CC_GC_SHADER_RATE_CONFIG` bits `1:0 RATE` and `3:2 RATE64` — **2-bit fields, four codes** —
> matching the four columns `0/1/2/3` exactly, and the `Fuse used` split (`Rate64` on the three
> 64-bit rows, `Rate` on the other six) matches the register-bit descriptions verbatim.

#### 4.3.1.1 A second, purely internal inconsistency in the printed column (Phase 2 review)

Independent re-derivation during Phase 2 review confirmed the ×4 pattern above **exactly** (6 rows
reconcile, 3 do not, each by precisely 4.0000). It also surfaced one fact the Batch-3 analysis did
**not** record, which is **checkable from the table alone and needs no prose**:

> **`WMMA F8 – non-block-scale` and `WMMA F8 – block-scale only` carry IDENTICAL factor cells —
> `OPS/clk/wgp = 8192` and `#bits = 8` in both rows — yet print DIFFERENT products: 65536 and
> 262144.** Two rows with the same two inputs cannot have different products. **The printed
> `op*bits/clk` column is therefore internally inconsistent on its own terms**, independently of
> any comparison with the factor columns.

This matters for how far Reading A can be taken. Under **Reading A** the three anomalous
`OPS/clk/wgp` cells would be restated ×4, making `WMMA F8 – block-scale only` **32768** against
`WMMA F8 – non-block-scale`'s **8192** — i.e. the *block-scale* F8 path would be **4× faster** than
the non-block-scale F8 path, while §5.6's own prose treats F8 as the slow member of the F8/F6/F4
family and never suggests block-scaling accelerates anything. **That consequence is implausible
and unstated**, so Reading A cannot be applied uniformly across all three rows even though it
remains preserved as a possibility.

**Net effect on the adopted position: none — it is reinforced.** Reading B (factor columns
authoritative, the conservative lower-throughput choice) was already adopted, and this observation
independently disfavours the alternative. **C15 remains PARTIAL-RESOLVED**: the anomaly is now
characterised from two directions, but **nothing in the source identifies which cell is
misprinted**, so no upgrade to RESOLVED is warranted.

**C15 status: PARTIAL-RESOLVED.** See `mi400-corrections-ledger` §40.2 and §41.

### 4.3.2 Categories defined in §5.6 that have **no table row** (C24)

The §5.6 bullet list defines `Vector F64`, `Vector F32`, `Vector F16`, `Vector Int32 + SAD`,
`Vector Int64` and `WMMA`. The table has rows for only **`Vector F64`** and **`Vector Int64`** on
the vector side. **There is no `Vector F32`, `Vector F16` or `Vector Int32 + SAD` row**, even
though the table's own footnote discusses F32:
*"\* This chip does not have different fuse handling for FMA_F32 single or dual issue (GFX13 has
this). Rates must consider co-execution of Matrix and Vector math at the same time for Export
Restriction calculations."*

**No `OPS/clk/wgp`, `#bits` or `op*bits/clk` value is claimed for those three categories.** The
absence is recorded as an absence — it is **not** inferred that they are unfused (printed 229's
`RATE` field covers *"all arithmetic operations except FP64"*, which would include them; their
per-WGP op counts are simply not printed). Logged as **C24**.

### 4.3.3 Fuse-category definitions, verbatim (printed 228–229, IMAGE-VERIFIED)

- **Vector F64**: *"FMA, ADD/SUB, MUL on FP64 data (any inst that includes an add or multiply on
  fp64)"* — *"includes WMMA_F64 – since executes on the vector pipe and at vector rates"*
- **Vector F32**: same shape for FP32 — *"includes WMMA_F32 – since executes on the vector pipe
  and at vector rates"*
- **Vector F16**: same shape for FP16 — *"Applies to float DOT products, if they exist"*
- **Vector Int32 + SAD**: *"includes ADD, SUB, MUL/MAD and includes both signed and unsigned
  ints."* — applies to *"INT32 and smaller integer formats"*; *"Applies to DOT products (integer)
  – runs at vector rate"*; *"Also includes SAD/QSAD/MQSAD, and all integer add/sub operations
  (like XADD/XAD)"*
- **Vector Int64**: *"includes ADD, SUB, MUL/MAD and includes both signed and unsigned ints."*
- **WMMA**: *"includes all XDL operations, e.g., SWMMAC"*

Also verbatim from printed 228: *"Fuses are applied to instructions based on their **source
operand sizes and types, not destination** sizes or types. For WMMA this applies to the **A and B
matrix** data type, not C or D matrix data types. \"WMMA\" includes SWMMAC for chips with SWMMAC."*

**Special case**: *"Chips with very slow FP64 rates (e.g. GFX13 and MI400's XCD-ML/Arcadia are
already **1/32 rate**) ignore the Vector64 fuse for FP64 and do not further slow-down FP64
math."* — this corroborates the §5.7.5 MI450 FP64 repeat rate of **32**.

### 4.4 Rate limiter and instruction typing (SOURCE FACT)

§5.6.1, printed 229–230 (physical 238–239). SQ.IB classifies each instruction as:

| Type | Meaning |
|------|---------|
| `CoreSideDP` | normal vector ops **affected by fuses**, count for export restrictions |
| `NonMath` | core/side ops that *"don't count for E.R."* and are **never** slowed — bitwise, compare, convert, move |
| `Trans` | ops using the trans macc |
| `XDL` | ops using the XDL macc (WMMA and DOT on 16-bit and smaller) |

*"The Rate Limiter has counters: one for each of the 4 types. When a multicycle instruction is
issued … it sets a count-down timer for that instruction type times the fused slow-down factor,
and will not accept instructions of that type again until the counter decrements to zero. **It
can continue to accept and issue instructions of other types.** This allows co-execution of
instructions of different types and avoids slowing down the 'NonMath' instructions."*

**Performance meaning on MI430**: because the rate limiter is **per type**, a derated FP64 or
WMMA stream does **not** throttle `NonMath` work. Interleaving conversions, moves and compares
with derated math recovers issue slots that would otherwise idle.

---

## 5. Contradiction to preserve

| Statement A | Statement B |
|-------------|-------------|
| §5.7.5, printed 233: *"The shader is capable of issuing **two VALU instructions per cycle per SIMD32**: one to the DPMACC and one other, **from different waves**."* | §5.6, printed 229, `CC_GC_SHADER_RATE_CONFIG` bit 6 description: *"**Currently no chips support co-issue.**"* |

Both are verbatim from the same chapter. **Not resolved.** Do not assert cross-wave VALU
co-issue as an available MI400 optimization on the strength of §5.7.5 alone.

---

## 6. Prerequisites, conditions and units

| Quantity | Value | Unit | Condition |
|----------|-------|------|-----------|
| Main pipe depth | 5 | stages ⇒ 4 waitstates | dependent core/side ops |
| Trans pipe depth | 7 | stages ⇒ 6 waitstates | 16-/32-bit trans |
| Both-pipe ops | 7 | stages ⇒ 6 waitstates | — |
| FP64 dependent | 8 | waitstates | `fma_f64 → fma_f64` |
| Trans issue rate | ≥2 | cycles / wave32 instr | trans pipe |
| Co-exec slots, 8-cycle dense WMMA | 4 | core/side MACC instructions | independent of the WMMA |
| Co-exec slots, 16-cycle dense WMMA | 8 | " | " |
| Max simultaneous co-execution | 2 | instructions | never 3 |
| `V_NOP` padding required | = co-exec cycles of the **earlier** instruction | instructions | only for multi→single and multi→multi with a real hazard |
| Trans hazard padding | 1 | independent op or `V_NOP` | trans takes 2 cycles |
| Derate factors | 1, 2, 4, 8 | ×slower | MI430 only |

---

## 7. Bottleneck symptoms

| Symptom | Mechanism | Section |
|---------|-----------|---------|
| WMMA-dominated kernel achieves matrix rate but wastes all scalar/vector slots | co-execution slots not filled with independent core/side ops | §5.3.5.2.2, §5.7.5 |
| Interleaving FP64 into a WMMA loop kills co-execution | *"This includes VOPD/VOPD3 so long as the ops are **not FP64**"* | §5.3.5.2.2 |
| Kernel produces **wrong results** only at high optimization | missing `V_NOP` padding for the XDL/core-side hazard | §5.3.5.2.2, §4.3.7.3 |
| Dependent VALU chain runs at 1/5 of peak | 5-stage main pipe with no independent work | §5.3.5, §5.7.5 |
| Dependent trans chain runs at 1/8 | 7-stage trans pipe (repeat rate 8 dependent) | §5.7.5 |
| FP64 catastrophically slow on one part but not another | **MI450 FP64 repeat rate 32 vs MI430 1** | §5.7.5 |
| Matrix rate lower than the fuse table implies on MI430 | derate fuse non-zero; check `GC_USER_SHADER_RATE_CONFIG` too | §5.6 |
| Last WMMA cycle unusable | *"final cycle … not available … if the next instruction is a WMMA with load-scale"* | §5.3.5.2.2 |

---

## 8. Relevant existing PMC coverage IDs

**All `binding_status: unbound`.**

| Concern | Coverage record ID | Block |
|---------|-------------------|-------|
| Compute throughput by data type | `MI400_SQ_FLOP_IOP` | MI400-SQ |
| VALU issue backpressure | `MI400_SQ_VALU_STALL` | MI400-SQ |
| Instruction mix (VALU) | `MI400_SQG_INSTR_MIX_VALU` | MI400-SQG |
| Overall issue rate | `MI400_SQ_IPC` | MI400-SQ |
| Wave dependency wait | `MI400_SQG_WAVE_DEPENDENCY_WAIT` | MI400-SQG |

The existing `mi400-sq-sqg` page records a **"Co-exec: Dual-issue / co-execution
utilization"** coverage item under SQ Compute Activity (evidence: Perfmon P13/P15/P16). That is
the family that would observe §3.2 slot fill. It carries **no** event name and **no** selector
and is part of `MI400_SQ_FLOP_IOP`/`MI400_SQ_IPC` territory — **no new record was created and
no binding was invented for it.**

> Perfmon P16 (FLOP/IOP event table) is one of the **image-only** slides listed in the private
> README as not yet reviewed. Its event names, if any, remain uncaptured — that is a gap in the
> reviewed extraction, **not** evidence of absence.

---

## 9. Diagnostic hypotheses and controlled experiments

**None executed. No GPU access. No measured value on this page.**

### H1 — "WMMA co-execution slots are real and fillable"
- **Prediction**: interleaving *N* independent `V_FMA_F32` into a stream of 8-cycle dense
  F16 WMMA costs **zero** additional cycles for N ≤ 4, and costs linearly for N > 4.
- **Experiment (design only)**: fixed WMMA count; sweep N = 0…8 independent FMAs between
  consecutive WMMAs; operands chosen so **no** VGPR overlaps the WMMA A/B/C/D sets (avoids §3
  hazard entirely). Measure cycles/WMMA.
- **Compare**: `MI400_SQ_IPC`, `MI400_SQ_FLOP_IOP`.
- **Control arm**: repeat with the interleaved op being **FP64** — §5.3.5.2.2 predicts
  co-execution is **not** allowed, so cost should appear immediately at N = 1.
- **Falsifier**: cost appears at N = 1 for FP32 ⇒ co-execution is not engaging (check
  `SQ_CONFIG[6]`/`SP_CONFIG[3]` and `CC_GC_SHADER_RATE_CONFIG` bit 6 are clear).

### H2 — "The grid `I` positions predict where issue is accepted"
- **Prediction**: for MI450-B0 F16/BF16 WMMA, attempting to issue a co-executing op at
  cycles 2, 3, 6, 7 succeeds; at 0, 1, 4, 5 it is deferred.
- **Experiment (design only)**: place a single `V_TRANS` at a controlled offset after the WMMA
  by padding with `S_NOP`, and time the pair; sweep the offset 0–7.
- **Caveat**: `S_NOP` is an *internal* instruction that all waves can issue simultaneously
  (§5.1.1), so it may not consume the intended slot. This experiment is **weak** and its
  negative result would not refute the grid.

### H3 — "MI450 FP64 is 32× the MI430 rate"
- **Prediction**: an FP64 FMA stream shows ~32 cycles/instruction repeat on MI450/XCD-ML and
  ~1 on MI430/XCD-HPC.
- **Experiment (design only)**: identical independent `V_FMA_F64` stream on both parts.
- **Basis**: §5.7.5 table (IMAGE-VERIFIED) plus the §5.6 "already 1/32 rate" remark. This is a
  **confirmation** experiment across two parts, requiring access to both.

### H4 — "The XDL hazard is real and `V_NOP` padding is the fix"
- **Status**: **correctness**, not performance. Should only be attempted in a disposable
  context with result checking, since the failure mode is silent corruption. Recommended
  instead: verify that the toolchain already inserts the padding, and measure the *cost* of
  that padding rather than reproducing the bug.

---

## 10. Applicability

| Aspect | MI450 / XCD-ML | MI430 / XCD-HPC | Stepping |
|--------|----------------|-----------------|----------|
| Three-pipeline structure | applies | applies | unknown |
| Co-execution combinations (§5.3.5.2.2 prose) | applies | applies | unknown |
| **Co-execution cycle grid** | **explicitly "MI450-B0"** | **separate MI430 grid** | **B0 for MI450** |
| 32-cycle `*` footnote variants | — | **MI430 only** | — |
| Rate-reduction fuses | **absent** | **present** | unknown |
| FP64 vector / trans / min-max / mul_u64 repeat rate | **32** | **1–4** | unknown |
| `V_WMMA_F64_16x16x4_F64` | **n/a** | 16 | unknown |
| WMMA F16 16x16x32 repeat rate | **8** | 16 | unknown |
| Co-exec slot-count table (§5.7.5) | not chip-split in the source | not chip-split | unknown |

**§5.3.5.2.2 is the only section in Chapter 5 carrying an explicit stepping label ("MI450-B0").**
Everything else on this page is **stepping-unknown**.

---

## 11. Evidence classification

| Class | Content |
|-------|---------|
| **Source fact** | §§1–4, all quotations; both co-exec grids (**IMAGE-VERIFIED**) |
| **Inference (labelled)** | §3.2 "GEMM epilogue can be made close to free"; §4.4 "interleaving NonMath recovers slots"; §3.2 self-consistency cross-check |
| **Example code** | `{ trans32, mul_f32, mul_f32, mul_f32 }` — quoted **from the source** as an illustration, not measured |
| **Measurement** | **none** |
| **Visual-review pending** | **NONE.** ~~§3.2 slot-count table (printed 235)~~ cleared in Batch 2; ~~§4.3 fuse rate table (printed 228)~~ **cleared in Batch 3** (see §15). |

---

## 12. Confidence

`source-reported`. Single source. The two co-execution grids, the §1/§2 quotations, the §3.2
slot-count table **and the §4.3 fuse rate table** are all **IMAGE-VERIFIED**
(printed 223, 224, 228, 233, 234, 235). **No table on this page carries a `visual-pending` flag
any longer.** What remains open on this page is **semantic**, not visual: C3 (chip attribution),
C11 (co-issue), C15 Reading A vs B, C24 (missing rows) — none of which any rendering could
resolve.

---

## 13. Unresolved questions

1. **Chip attribution of the §5.6 fuse table** (C3) — heading says MI430, body says MI450, caption says MI430.
2. **`op*bits/clk` arithmetic does not close** for WMMA F6, F8 block-scale and F4 (§4.3). Unexplained multiplier.
3. **`1x1x6x128_F8F6F4`** in the MI430 footnote — almost certainly `16x16x128`. Preserved as printed.
4. **Co-issue contradiction** (§5) — *"two VALU per cycle from different waves"* vs *"Currently no chips support co-issue."*
5. `V_TRANS`/`V_PERM_PK16*` rows carry `X` in the **Data** column of the MI430 grid only. Meaning unknown.
6. The authoritative co-issue/co-execution feature spec is **export restricted and unavailable**.
7. §5.7.5's *"SWMMAC ops run at double the rate of comparable WMMA ops (same number of cycles,
   effectively twice the matrix size)"* is not reconciled with the SWMMA grid rows, which show
   **fewer** `I` slots than dense WMMA (3 vs 4 for 8-cycle). Throughput and co-exec slots move
   in opposite directions here; the source does not comment.
8. §5.7.8 flags `S_DELAY_ALU` itself as needing verification: *"this needs to be fully verified
   that it inserts the correct amount of delay between pairs of dependent instructions even
   when there are independent instructions … in between them."* — an open item **in the source**.
9. Chapter 10 (ECC) is referenced by §5.7.5 for behavioural differences when ECC is enabled.
   **Not read in this pass.**

---

# BATCH 2 UPDATES (2026-09-09)

Nothing above this line was altered.

## 14. §3.2 co-execution slot table — `visual-pending` flag **CLEARED**

The 6-row `Instruction / Wave32 co-exec slots` table published in §3.2 above with a
`visual-review: pending` flag has been **IMAGE-VERIFIED**. Printed 235 (physical 244) was
rendered at 300 dpi in three bands and read cell-by-cell.

| Instruction | Wave32 co-exec slots |
|---|---|
| Transcendental (2-cycle) | 1 |
| WMMA dense 4-16 bit (8-cycle) | 4 |
| WMMA dense 4-16 bit (16-cycle) | 8 |
| Scaled-WMMA (8-cycle) | 3 |
| Scaled-WMMA (16-cycle) | 6 |
| WMMA sparse 4-16 bit (8-cycle) | 2 |

**All six rows and both column headers match the previously published values exactly.**
The Phase-1 transcription was correct. **Confidence on §3.2 is raised from
`source-reported / visual-pending` to `source-reported / IMAGE-VERIFIED`.**

The introductory sentence is also confirmed verbatim: *"**VALU Co-execution Rates:** The table
below describes how many VALU (core/side-macc) instructions can be issued and co-executed with
the first multi-cycle instruction."*

### 14.1 Third-way cross-check (new, passes)

§4.6.12.1 (printed 148–150, **IMAGE-VERIFIED in Batch 2**) decomposes its WMMA `V_NOP`
requirements as *"1 NOP + N Coexec Slots"*, giving an independent reading of N:

| Slot count | From §5.7.5 slot table | From §4.6.12.1 decomposition | From the §3.1 co-exec grid |
|---|---|---|---|
| 4 | WMMA dense 4-16 bit (8-cycle) | `WMMA_*F16`/`*BF16` → "1 NOP + 4 Coexec Slots" | 4 `I` cells in cycles 0–7 (MI450-B0 F16/BF16 row) |
| 8 | WMMA dense 4-16 bit (16-cycle) | `WMMA_IU8` → "1 NOP + 8 Coexec Slots" | — |
| 3 | Scaled-WMMA (8-cycle) | 16x16x128 group → "1 NOP + 3 Coexec Slots" | — |
| 2 | WMMA sparse 4-16 bit (8-cycle) | dense SWMMAC → "1 NOP + 2 Coexec Slots" | — |

**Three independent sections agree on the value 4, and two agree on 8, 3 and 2.** This is now
one of the best-corroborated quantities in the pack.

**Gap noted, not filled**: "Scaled-WMMA (16-cycle) = **6**" has **no counterpart** in the
§4.6.12.1 hazard table. No hazard requirement is inferred for it.

## 15. `SCHED_MODE.DISABLE_XDL_ARB_STALL` — the co-execution off-switch

§3.4.9 (printed 43 / physical 52), read for the first time in Batch 2, defines the bit that
turns co-execution off:

> "**`DISABLE_XDL_ARB_STALL`** bit 2 — `0` = normal; `1` = **disable SQ arb stalling after each
> XDL-WMMA (16bit and smaller). Allows a wave to issue multiple back-to-back WMMA's (up to
> around 5), but likely prevents any co-execution.**"

This is the mechanism behind the *"If co-exec is disabled"* relief column in the MI450 WMMA
hazard table, where the `V_NOP` requirement drops from **9 → 1** (XDL→XDL) and **8 → 0**
(XDL→VALU). The full trade is analysed in `mi400-wmma-hazards` §3.

**Both hedges preserved**: *"up to **around** 5"* and *"**likely** prevents any co-execution"*.
Neither is a firm bound, and **no break-even point is claimed** — the source gives none.

> The SPG also records that the register spec **misnames** this bit as
> `DISABLE_VALU_ARB_STALL` and that it *"should have been in bit4"*. See
> `mi400-dependency-counters` §13.

## 16. Unresolved-question status changes

| # | Question | Batch 2 status |
|---|---|---|
| **3** | `1x1x6x128_F8F6F4` in the MI430 footnote | **RESOLVED as a typo for `16x16x128`.** §4.6.12's image-verified tables give a **third** independent confirmation of the `16x16x128` naming. **Preserved as printed** here; correction recorded in ledger §36 C13. |
| **9** | Chapter 10 (ECC) not read | **CLOSED.** ECC makes the VALU run at **half rate** for instructions writing ≤16 bits, via a hardware-inserted `V_MOV_PRSV_B32` read-modify-write. See `mi400-ecc-reliability`. **Whether this stacks with co-execution slot accounting is not stated by either section and is not inferred.** |
| **1** (C3 fuse-table chip attribution) | | **still UNRESOLVED** — ledger §36 C3. The §4.3 fuse table keeps its "chip attribution ambiguous" banner. |
| **2** (C15 `op*bits/clk` arithmetic) | | **still UNRESOLVED** at Batch 2 — required image verification of printed 228. **Superseded by Batch 3: see §18.** |
| **4** (C11 co-issue contradiction) | | **still UNRESOLVED.** **No co-issue throughput is claimed anywhere in this pack.** Note the distinction that matters: co-**issue** is unclaimed; co-**execution** is supported, image-verified and published. |

Questions 5, 6, 7 and 8 are **unchanged and remain open**.

## 17. Table 85 cross-reference

The VALU **performance-class** membership table (Table 85, printed 234–235) is published in
**`mi400-valu-performance-classes`**. It is directly relevant to this page because its class row
defines *"Both pipes"* as *"the instruction using both the CoreMacc and SideMacc, **or
preventing the other Macc from being used for a different instruction**"* (§5.7.5, printed 234)
— i.e. **`DPP16/8`, `Swap`, `QSAD 64/128` and `PIPEFLUSH` cannot co-execute with another Macc
instruction.** That is the resource-level reason behind the slot budget in §3.2, and it was not
available to this page in Phase 1.

Table 85 also marks `V_MUL_U64`, `V_TRIG_PREOP_F64` and the four `V_MAD_*_64_*` forms
**`(ncx)` = "no Co-execution"** — an explicit, per-instruction co-execution exclusion list.

---

# BATCH 3 UPDATES — final wrap-up (2026-09-09)

Nothing above this line was altered except the §4.3 heading block, the §4.3 anomaly note
(replaced by §4.3.1–§4.3.3), the §11/§12 flag rows and the §16 C15 row.

## 18. §4.3 fuse rate table — `visual-pending` flag **CLEARED**; C15 → **PARTIAL-RESOLVED**

Printed **228** (physical **237**) was rendered at **300 dpi in three overlapping bands** and
read cell-by-cell with image input. Footer `228 of 339` re-confirms `printed = physical − 9`.

| Dimension | Result |
|---|---|
| Table structure | **9 data rows × 9 columns.** No merged cells, no blank cells, no illegible cells. |
| Transcription accuracy | **Every cell matches the Batch-1 text-layer transcription exactly**, including all three anomalous `op*bits/clk` values. |
| Header text | `OPS / clk / wgp` (two lines), `#bits`, `op*bits/clk per wgp` (two lines), `Fuse used` (two lines), `0`, `1`, `2`, `3` |
| Caption | *"**MI430** Calculation for FUSES"* — `MI430` on a **yellow highlight**, unlegended |
| Ambiguous cells remaining | **none** |
| C15 | **Two separate questions — do not conflate them.** **(a) TRANSCRIPTION: SETTLED / IMAGE-VERIFIED.** The image confirms the published table is correct cell-for-cell, including all three anomalous values; the "linearization artifact" hypothesis is **eliminated**. **(b) SOURCE CONTRADICTION: UNRESOLVED → PARTIAL-RESOLVED.** The arithmetic anomaly is real *in the source*, uniform **×4**, and the source's own *"lower TOPS\*Bits/clock"* rule is consistent with the **printed** product column. Which factor column is misprinted remains undetermined. **Conservative Reading B adopted for any rate claim.** Detail: §4.3.1 and ledger §40.2. **A cleared `visual-pending` flag means the transcription is trustworthy — it does *not* mean the source's arithmetic was repaired.** |
| C3 | **still UNRESOLVED.** All four conflicting tokens confirmed verbatim in the image. This is a *semantic* contradiction, not a legibility one — **no rendering could have resolved it**. |
| **C24 (new)** | The table has **no row** for `Vector F32`, `Vector F16` or `Vector Int32 + SAD`, though §5.6 defines all three as fuse categories. **No rate is claimed for them.** See §4.3.2. |

## 19. Unresolved-question status after Batch 3

| # | Question | Batch 3 status |
|---|---|---|
| 1 | C3 chip attribution of the fuse table | **UNRESOLVED** — image-verified as a genuine four-way prose contradiction |
| 2 | C15 `op*bits/clk` arithmetic | **(a) transcription IMAGE-VERIFIED · (b) source contradiction PARTIAL-RESOLVED** — anomaly confirmed real and uniform ×4; conservative reading adopted; no rate claim depends on it |
| 3 | `1x1x6x128_F8F6F4` typo | RESOLVED in Batch 2 |
| 4 | C11 co-issue contradiction | **UNRESOLVED** — the authoritative doc (`MI400 VALU co-issue and co-exection.docx`, cited printed 223) is **unavailable**. See `tasks/spg-performance-opus/REQUIRED_EXTERNAL_SOURCES.md`. |
| 5 | MI430 `V_TRANS`/`V_PERM_PK16*` `X` in the Data column | **UNRESOLVED** — unchanged |
| 6 | Co-issue/co-execution feature spec unavailable | **CONFIRMED BLOCKED** — now formally registered in the external-sources matrix |
| 7 | SWMMAC rate vs slot-count direction | **UNRESOLVED** — unchanged |
| 8 | `S_DELAY_ALU` verification TODO in the source | **UNRESOLVED — open in the source itself** |
| 9 | Chapter 10 ECC | CLOSED in Batch 2 |
| **10 (new)** | **C24** — the fuse table's three missing vector categories | **UNRESOLVED.** The per-instruction fuse table lives in `MI400_SH_Features.docx` (cited printed 229), which is **unavailable**. |

**Nothing was weakened or reversed in Batch 3.** No hardware value changed; two flags were
cleared by image evidence, one item moved UNRESOLVED → PARTIAL-RESOLVED, and one new absence
(C24) was recorded as an absence.
