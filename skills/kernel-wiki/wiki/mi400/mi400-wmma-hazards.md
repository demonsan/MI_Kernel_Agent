---
{
  "id": "mi400-wmma-hazards",
  "title": "MI400 WMMA/SWMMAC Data Hazards — V_NOP Requirements (image-verified)",
  "type": "instruction",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "wmma",
    "swmmac",
    "xdl",
    "hazard",
    "v-nop",
    "co-execution",
    "raw",
    "war",
    "waw",
    "image-verified",
    "mi450",
    "mi430"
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
    "mi400-valu-coexec",
    "mi400-valu-performance-classes",
    "mi400-instruction-throughput",
    "mi400-instruction-latency",
    "mi400-dependency-counters",
    "mi400-gpr-banking",
    "mi400-corrections-ledger",
    "spg-mi400"
  ]
}
---

# MI400 WMMA/SWMMAC Data Hazards — `V_NOP` Requirements

**Source**: SPG **§4.6.12.1 "Requirements for WMMA data hazards"**, printed **148–150**
(physical **157–159**). Section §4.6.12 as a whole was `NOT-REVIEWED` after Batch 1; the
Batch-2 triage classified it **NEEDS-VISUAL** and it was then image-verified.

**Confidence: `source-reported` · Visual status: IMAGE-VERIFIED.**
Printed 148, 149 and 150 were rendered at **300 dpi in three overlapping bands each** and
read with image input. Both hazard tables are plain **3-column** (`1st instruction` /
`2nd instruction` / `Software Requirement`) grids with **no merged cells and no blanks**;
every row below was confirmed cell-by-cell.

> **These are software-enforced hazards, not hardware interlocks.**
> §4.6.12.1 is a *software requirement* table. Getting it wrong on MI450 is a **correctness**
> failure, not merely a slowdown. Contrast the MI430 table, most of whose rows describe
> **hardware stalls** (a performance cost that hardware absorbs for you). This asymmetry is
> the single most important fact on this page.

---

## 0. Definitions (verbatim from printed 148)

> "In the table below "**V_NOP**" means either a `V_NOP` instruction **or another unrelated
> (independent) VALU instruction** in between the first and second instruction in the table.
> "**Same**" implies either source and dest are the **exact same VGPRs, or partially
> overlapping sets of VGPRs**."
>
> *"The `V_NOP`s required correspond to the **number of co-execution slots + 1**. (The extra
> `V_NOP` is due to the overlap XDL scheduling.)"*
>
> "**The `V_NOP` requirements are reduced when VALU co-execution is disabled.**"

Three consequences that follow directly:

1. **A padding `V_NOP` is wasted work; an independent VALU instruction in the same gap is
   free work.** The requirement is a *distance*, not a *nop*. Scheduling real independent
   VALU work into the gap costs nothing extra.
2. The `+1` applies only to the **XDL→XDL (RAW on Matrix A/B/Index)** family. The
   **VALU-consumer** family requires exactly *N* = the slot count, with no `+1`.
3. **Disabling co-execution shrinks the requirement** — see §3.

---

## 1. MI450 / XCD-ML — `V_NOP`s required for WMMA

### 1.1 Family A — second instruction is another XDL WMMA/SWMMAC

2nd instruction (identical for every row): *"Any XDL WMMA/SWMMAC instruction with Matrix
A/B/Index **same as** previous instruction's Matrix D **(RAW)**"*

| # | 1st instruction | `V_NOP`s | Decomposition | Co-exec disabled |
|---|---|---|---|---|
| A1 | Dense WMMA: `WMMA_*F16`, `WMMA_*BF16` | **5** | 1 NOP + **4** Coexec Slots | **1** `V_NOP` |
| A2 | Dense WMMA: `WMMA_*FP8FP8 (16x16x64)`, `WMMA_*BF8FP8 (16x16x64)`, `WMMA_*FP8BF8 (16x16x64)`, `WMMA_*BF8BF8 (16x16x64)`, `WMMA_*F8F6F4 and SRCA & SRCB == F4` | **2** | 1 NOP + **1** Coexec Slot | **1** `V_NOP` |
| A3 | Dense WMMA: `WMMA_*FP8FP8 (16x16x128)`, `WMMA_*BF8FP8 (16x16x128)`, `WMMA_*FP8BF8 (16x16x128)`, `WMMA_*BF8BF8 (16x16x128)`, `WMMA_*F8F6F4 and SRCA \| SRCB != F4`, `WMMA_*F4 (32x16x128)` | **4** | 1 NOP + **3** Coexec Slots | **1** `V_NOP` |
| A4 | Dense WMMA: `WMMA_IU8` | **9** | 1 NOP + **8** Coexec Slots | **1** `V_NOP` |
| A5 | Dense SWMMAC: `SWMMAC_*F16`, `SWMMAC_*BF16`, `SWMMAC_*FP8FP8`, `SWMMAC_*BF8FP8`, `SWMMAC_*FP8BF8`, `SWMMAC_*BF8BF8` | **3** | 1 NOP + **2** Coexec Slots | **1** `V_NOP` |
| A6 | Sparse WMMA: `SWMMAC_IU8` | **5** | 1 NOP + **4** Coexec Slots | **1** `V_NOP` |

### 1.2 Family B — second instruction is an ordinary VALU op

2nd instruction (identical for every row, three sub-cases):
*"VALU instruction with **source same** as the previous XDL WMMA instruction's Matrix D
**(RAW)**"* ·
*"VALU instruction with **same vdst** as the previous XDL S/WMMA instruction's Matrix D
**(WAW)**"* ·
*"VALU instruction with **same vdst** as the previous XDL S/WMMA instruction's Matrix
A/B/Index **(WAR)**"*

| # | 1st instruction | `V_NOP`s | Decomposition | Co-exec disabled |
|---|---|---|---|---|
| B1 | Dense WMMA: `WMMA_*F16`, `WMMA_*BF16` | **4** | **4** Coexec Slots | **no** `V_NOP`s |
| B2 | Dense WMMA: `WMMA_*FP8FP8 (16x16x64)` … `WMMA_*F8F6F4 and SRCA & SRCB == F4` | **1** | **1** Coexec Slot | **no** `V_NOP`s |
| B3 | Dense WMMA: `WMMA_*FP8FP8 (16x16x128)` … `WMMA_*F4 (32x16x128)` | **3** | **3** Coexec Slots | **no** `V_NOP`s |
| B4 | `WMMA_IU8` | **8** | **8** Coexec Slots | **no** `V_NOP`s |
| B5 | Dense SWMMAC: `SWMMAC_*F16` … `SWMMAC_*BF8BF8` | **2** | **2** Coexec Slots | **no** `V_NOP`s |
| B6 | Sparse WMMA: `SWMMAC_IU8` | **4** | **4** Coexec Slots | **no** `V_NOP`s |

**Family A = Family B + 1**, exactly as the source's own rule states. Verified row-by-row:
5=4+1 · 2=1+1 · 4=3+1 · 9=8+1 · 3=2+1 · 5=4+1. **The table is internally consistent.**

### 1.3 Cross-check against the co-execution slot table (passes)

The slot counts implied above — **{4, 1, 3, 8, 2, 4}** — must match the co-execution slot
table on printed 235 (§5.7.5, IMAGE-VERIFIED, published in `mi400-valu-performance-classes`
§4 and `mi400-valu-coexec` §3.2):

| Slot table entry | Slots | Matching hazard row |
|---|---|---|
| WMMA dense 4-16 bit (8-cycle) | 4 | A1/B1 (`WMMA_*F16`, `*BF16`) |
| WMMA dense 4-16 bit (16-cycle) | 8 | A4/B4 (`WMMA_IU8`) |
| Scaled-WMMA (8-cycle) | 3 | A3/B3 (16x16x128 group) |
| WMMA sparse 4-16 bit (8-cycle) | 2 | A5/B5 (dense SWMMAC) |
| Transcendental (2-cycle) | 1 | — (not a WMMA row) |
| Scaled-WMMA (16-cycle) | 6 | **no matching hazard row** |

**Two independent sections agree on 4, 8, 3 and 2.** The slot value **1** in row A2/B2 and
**4** in A6/B6 are consistent with the family but are not individually restated in the slot
table, and "Scaled-WMMA (16-cycle) = 6" has **no counterpart** in the hazard table. Neither
gap is filled by inference here.

---

## 2. MI430 / XCD-HPC — a structurally different model

The MI430 table is **not** a re-parameterised MI450 table. Its top rows describe **hardware
stalls**, not software `V_NOP` requirements.

| # | 1st instruction | 2nd instruction | Software Requirement (verbatim) |
|---|---|---|---|
| M1 | `Any XDL *WMMA/SWMMAC instruction` | `Any XDL WMMA/SWMMAC instruction with Matrix C same as previous instruction's Matrix D (RAW)` | "**No Stall if 1st and 2nd XDL instructions are the same type. Otherwise, hardware stalls in between the two XDL instructions.**" |
| M2 | *(same 1st cell)* | `Any XDL WMMA/SWMMAC instruction with Matrix C overlapped with previous XDL *WMMA/SWMMAC instruction's Matrix D (RAW)` | "**HW stalls if the previous Matrix D has not been written back.**" |
| M3 | **16 Pass**: Dense WMMA & Sparse WMMA — `V_WMMA_*_16X16X32_{F16,BF16}`, `V_WMMA_{F32,F16}_16X16X64_{FP8,BF8}*`, `V_WMMA_F32_16x16x128_F8F6F4 (F4 only)`, `V_SWMMAC_*_16X16X64_{F16,BF16}`, `V_SWMMAC_{F32,F16}_16X16X128_{FP8,BF8}*` | `Any XDL WMMA/SWMMAC instruction with Matrix A/B/Index same/overlapped with previous instruction's Matrix D (RAW)` | **9 `V_NOP`** — 1 NOP + **8** Coexec Slots |
| M4 | *(same 16-Pass set)* | `VALU instruction with source same/overlapped … Matrix D (RAW)` / `… same/overlapped vdst … Matrix D (WAW)` / `… same/overlapped vdst … Matrix A/B/Index (WAR)` | **8 `V_NOP`** — **8** Coexec Slots |
| M5 | **32 Pass**: Dense WMMA & Sparse WMMA — `V_WMMA_F32_16x16x128_F8F6F4`, `V_WMMA_{F32,F16}_16X16X128_{FP8,BF8}*`, `V_WMMA_F32_32X16X128_F4 (not all F4)`, `V_WMMA_I32_16X16X64_IU8`, `V_SWMMAC_I32_16X16X128_IU8` | `Any XDL WMMA/SWMMAC instruction with Matrix A/B/Index same/overlapped with previous instruction's Matrix D (RAW)` | **17 `V_NOP`** — 1 NOP + **16** Coexec Slots |
| M6 | *(same 32-Pass set)* | `VALU instruction with source same/overlapped … (RAW)` / `… vdst … (WAW)` / `… vdst … (WAR)` | **16 `V_NOP`** — **16** Coexec Slots |
| M7 | `DGEMM/SGEMM ops` | `DGEMM/SGEMM instruction with Matrix A/B/Index same or overlapped with previous *WMMA instruction's Matrix D` | "**1 `V_NOP` in between two \*WMMA\* instructions is needed (or unrelated VALU instruction)**" |

### 2.1 MI450 vs MI430 — the actionable differences

| Aspect | MI450 / XCD-ML | MI430 / XCD-HPC |
|---|---|---|
| Row taxonomy | by **instruction family and shape** (6 groups) | by **pass count** ("16 Pass" / "32 Pass") + a hardware-stall group |
| Matrix **C** RAW hazard | **not a listed row** | **listed** (M1, M2) — handled by hardware stalls |
| Worst-case XDL→XDL requirement | **9** `V_NOP` (`WMMA_IU8`) | **17** `V_NOP` (32-Pass set) |
| Worst-case XDL→VALU requirement | **8** `V_NOP` | **16** `V_NOP` |
| "co-exec disabled" relief column | **present** on every row | **absent** — the MI430 table states no disabled-case relief |
| DGEMM/SGEMM row | **absent** | **present** (M7, 1 `V_NOP`) |
| Failure mode | **software must insert the gap** | several rows are **hardware stalls** |

**Scheduling consequence, stated conservatively.** MI430's 32-Pass instructions demand a
**17-instruction** independent-work window between a WMMA and a dependent consumer — roughly
**double** MI450's worst case. A kernel scheduled for MI450's 9/8 window and run on MI430 has
**no valid guarantee**; the source does not state that MI430 hardware covers the shortfall for
rows M3–M6 (only M1/M2 are described as hardware stalls). **Portability across the two parts
is not assumed here.**

**Note the absence, do not fill it.** The MI430 table has **no** "If co-exec is disabled"
column at all. Whether MI430 offers the same relief as MI450 is **not stated**. Logged as
**C22** in `mi400-corrections-ledger`.

---

## 3. Disabling co-execution as a scheduling lever

MI450 relief is large and precisely stated:

| Case | Co-exec **enabled** | Co-exec **disabled** | Reduction |
|---|---|---|---|
| A4 `WMMA_IU8` → XDL (RAW) | 9 `V_NOP` | **1** `V_NOP` | −8 |
| B4 `WMMA_IU8` → VALU | 8 `V_NOP` | **0** `V_NOP` | −8 |
| A1 `WMMA_*F16` → XDL (RAW) | 5 `V_NOP` | **1** `V_NOP` | −4 |
| B1 `WMMA_*F16` → VALU | 4 `V_NOP` | **0** `V_NOP` | −4 |

The mechanism for disabling is `SCHED_MODE.DISABLE_XDL_ARB_STALL` (§3.4.9, printed 43 /
physical 52 — see `mi400-dependency-counters`):

> "`0` = normal; `1` = **disable SQ arb stalling after each XDL-WMMA (16bit and smaller).
> Allows a wave to issue multiple back-to-back WMMA's (up to around 5), but likely prevents
> any co-execution.**"

**This is a genuine trade, and the source is explicit about both sides**: you gain
back-to-back WMMA issue and a much shorter hazard distance, and you lose co-execution of
ordinary VALU work with the XDL pipe. §4.6.12 states the co-execution restriction
independently:

> "**Co-execution with other ops**: F32 and F64 source WMMA **cannot** co-execute with other
> ops; **16-bit and smaller may co-execute (runs on XDL macc), but not with transcendental
> ops.**" — §4.6.12, printed ~146 (physical ~155)

**Which side wins is workload-dependent and is not decided here.** The source gives no
break-even and no measurement. Note also the hedged wording *"likely prevents any
co-execution"* and *"up to around 5"* — both preserved as printed; neither is a firm bound.

---

## 4. Other performance-bearing statements in §4.6.12

### 4.1 EXEC is ignored

> "The wave **does not skip WMMA regardless of the EXEC mask value**, and the math is
> performed forcing all bits in EXEC to 1." — §4.6.12, printed 144 (physical 153)

Same shape as the TDM rule (§4.10.1) already recorded in `mi400-tdm-sync`: `EXEC==0` does
**not** make a WMMA free. Corroborates §3.2.2.1 (printed 29) on instruction skipping.

### 4.2 The `V_CMPX` in-flight-EXEC hazard

> "…running (e.g. due to a previous `V_CMPX` that has not yet completed and is going to set
> EXEC to zero). **Software needs to ensure this via either knowing no EXEC changes via VALU
> instructions are in-flight, or waiting by using an SALU instruction that reads EXEC.**"
> — §4.6.12, printed ~147 (physical ~156)

The workaround — an SALU instruction that reads `EXEC` — is itself a scheduling cost
(`SA_EXEC` is one of the ALU dependency counters, max 3; see `mi400-dependency-counters`).

Related and independently stated in §4.6.2 (printed 116–122):
> "`V_PERMLANE*` **may not occur immediately after a `V_CMPX`**. To prevent this, any other
> VALU opcode may be inserted (e.g. `V_NOP`)."

### 4.3 `V_WMMA_LD_SCALE` is folded into the WMMA — with an observability caveat

> "…two separate instructions. **Hardware hides this fact from software**: SQ will never halt,
> trap, save-context, or single-step between the `LD_SCALE` and the WMMA. **Hardware will
> performance-count this as one instruction (simply not count the `LD_SCALE`) although
> thread-trace will record LD-Scale as a unique INST**"
> — §4.6.12, printed ~159 (physical ~168)

**This is a direct, explicit statement that performance counting and thread trace disagree on
instruction count for scaled WMMA.** Any IPC or instruction-mix metric computed from counters
will differ from one computed from thread trace by exactly the number of `LD_SCALE`s. Added
to `mi400-technique-pmc-strategy` as a counter-versus-trace reconciliation caveat.

> **PMC guard**: this sentence describes *what an unnamed counter does*. It supplies **no
> event name, no selector and no block**. **No PMC binding is derived from it.**

Also: `V_WMMA_LD_SCALE` ignores VGPR-MSB — "**`V_WMMA_LD_SCALE` ignores VGPR-MSB and instead
acts as if they were zero**" (§3.3.2.3, printed 35 / physical 44, IMAGE-VERIFIED). See
`mi400-gpr-banking`.

### 4.4 An SRC2 field encoding with a stated stall penalty

> "…is SRC2: bits[58:50]) **must be set to 0x100 (VGPR0). Setting this field to zero will
> result in additional stall cycles.** DEGFXMI400-12891"
> — §4.6.12, printed ~159–160 (physical ~168–169)

| Field | Required value | Cost of the wrong value |
|---|---|---|
| SRC2, bits[58:50] | `0x100` (VGPR0) | "**additional stall cycles**" — count **not stated** |

A bug ID (`DEGFXMI400-12891`) is attached, indicating a known erratum. **The number of stall
cycles is not given and is not invented.** This is a pure encoding-hygiene item with a real
performance cost — easy to get wrong and invisible without this sentence.

### 4.5 `FP16_OVFL` applies to WMMA

> "For WMMA/SWMMAC instruction operating of 16-bit or smaller data, the `FP16_OVFL` mode bit
> controls whether a large result becomes: `FP16_OVFL==0`: +/- infinity; `FP16_OVFL==1`:
> +/- maxValue." — printed 148, IMAGE-VERIFIED. *("operating of" is verbatim.)*

Numerical behaviour, not performance. Recorded for completeness.

### 4.6 What §4.6.12 explicitly declines to provide

> "**It is not a goal to provide tutorial material on using the instructions or optimizing
> performance.** While that is valuable, it does not go into this ISA spec."
> — §4.6.12 preamble, printed 144

The section also points at an external tool (the AMD Matrix Instruction Calculator) for
"computational throughput and register usage". **That tool is not among the available sources
and nothing was taken from it.**

---

## 5. Deliberately not published

- **§4.6.12.2 "Matrix Element Storage in VGPRs"** (printed 150–159, physical 159–168) —
  lane→element maps.

  > **VISUAL-VERIFICATION-PENDING: §4.6.12.2 matrix element storage maps at printed 150–159
  > (physical 159–168).**
  > **Status: ACTIVE — DEFERRED by decision.** **Load-bearing: NO** — these are layout maps
  > containing **no rate, limit or stall**, and no conclusion on any page depends on them.
  > The older `NEEDS-VISUAL` marker for this item is retired in favour of this unified form;
  > the pack-wide `NEEDS-VISUAL` count is **zero** (all three items so classified were closed —
  > see `mi400-corrections-ledger` §41). See `PENDING_VISUAL_REVIEW.md` (Batch 3 disposition
  > table, "DEFERRED — no performance content").
  >
  > **Precedent (Batch 4):** the structurally similar WMMA **load-transpose** lane→element
  > diagrams (printed 196) were previously deferred on the same grounds and have now been
  > visually inspected and fully transcribed in `mi400-async-multicast-paths` §4.4. That shows
  > this class of figure **is** tractable; §4.6.12.2 remains deferred on *priority*, not on
  > feasibility.
- **WMMA repeat rates** — these live in §5.7.5 and are already published in
  `mi400-instruction-throughput`. They are **not** restated here to avoid a second copy
  drifting from the first.

---

## 6. Provenance

| Field | Value |
|---|---|
| Source page | `spg-mi400` |
| Section | §4.6.12 "Wave Matrix Multiply Accumulate (WMMA)", §4.6.12.1 "Requirements for WMMA data hazards" |
| Printed pages | 144–150 (hazard tables: 148–150) |
| Physical pages | 153–159 (hazard tables: 157–159) |
| Confidence | `source-reported` |
| Visual verification | **IMAGE-VERIFIED** at 300 dpi in 3 bands per page (`images/spg_printed{148,149,150}_phys{157,158,159}_band{1,2,3}of3_300dpi.png`) |
| Ambiguous cells remaining | **none** in either hazard table |
| Measurement claims | **none** |
| PMC bindings derived | **none** |
