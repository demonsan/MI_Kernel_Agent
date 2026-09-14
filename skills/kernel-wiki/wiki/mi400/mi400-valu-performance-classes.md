---
{
  "id": "mi400-valu-performance-classes",
  "title": "MI400 Table 85 — Performance Classes of VALU Instruction (image-verified)",
  "type": "instruction",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "valu",
    "trans",
    "dpp",
    "qsad",
    "fp64",
    "int64",
    "co-execution",
    "table-85",
    "image-verified",
    "performance-class"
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
    "mi400-valu-coexec",
    "mi400-gpr-banking",
    "mi400-ecc-reliability",
    "mi400-instruction-latency",
    "mi400-corrections-ledger",
    "spg-mi400"
  ]
}
---

# MI400 Table 85 — Performance Classes of VALU Instruction

**Source**: SPG **Table 85, "Performance Classes of VALU Instruction"**.
Caption appears at the bottom of printed **234** (physical 243); the table body occupies
printed **235** (physical **244**).

**Confidence: `source-reported` · Visual status: IMAGE-VERIFIED.**
Printed 235 was re-rendered at **300 dpi in three overlapping horizontal bands** and read
cell-by-cell with image input. Every column header, every merged-cell span, every
instruction entry and every footnote below was confirmed against the image, and then
cross-checked against the linearized text extraction. **They agree completely.**

> This table was withheld from publication in Phase 1 and flagged **HIGH risk** in
> `PENDING_VISUAL_REVIEW.md` because the linearized text collapses a merged-header layout
> into an undifferentiated stream, and mis-assigning an instruction to the wrong performance
> class would be a substantive error. That risk is now **resolved by image verification**.

> **Scope note — this page does NOT carry the §5.6 fuse rate table, and C15 does not apply
> here.** Table 85 (printed 234–235) and the §5.6 fuse rate table (printed **228**) are two
> different tables and are routinely conflated. The fuse table, its `op*bits/clk` arithmetic
> anomaly and correction **C15** live in **`mi400-valu-coexec` §4.3–§4.3.3 and §18**, with the
> ledger entry in `mi400-corrections-ledger` §40 / row C15. The C15 status is stated there in
> two parts that must not be merged: **(a) transcription — IMAGE-VERIFIED** (Batch 3, printed 228
> read cell-by-cell; the published values are correct), and **(b) the source's own arithmetic
> contradiction — PARTIAL-RESOLVED** (real, uniform ×4, conservative reading adopted). Table 85's
> own unresolved items are **C17** and **C18**, both recorded below.

> **Chapter-wide hedge applies** (§5 preamble, printed 212): *"Performance metrics in this
> chapter are estimates and are not guaranteed to be maintained in any specific scenario."*
> Nothing here is a measurement.

---

## 0. Structure of Table 85 — what the merged cells actually mean

Table 85 is **two stacked grids** under one caption, not one 5-column table.

**Grid A** (5 columns) has a **two-level header**: a bold column title row, then a
**class row** naming the pipe/resource that the whole column consumes. The class row is what
makes this a "performance class" table.

**Grid B** (4 columns) has a **single header row** and no class row. Its 3rd and 4th column
headers are **both literally "64bit float ops"** — a continuation split, not two different
classes. This is confirmed in the image: the two columns carry identical header text.

```
Grid A  header      : | F32 Trans | F64 trans | DPP16, 8; Swap | QSAD 64/128 | Control |
Grid A  class row   : | TRANS32   | TRANS64   | Both pipes     | Both pipes  | Both pipes |
Grid A  body        : one instruction list per column (single merged cell per column)

Grid B  header      : | 32bit integer mul/mad ops | 64bit integer ops | 64bit float ops | 64bit float ops |
Grid B  body        : one instruction list per column
```

**No cell in either grid is blank-versus-dash ambiguous**: Grid A's shorter columns simply
end early inside a single merged body cell, and Grid B has no dashes at all.

---

## 1. Grid A — pipe-resource classes

The **class row** is the performance statement. Source definition of "Both pipes", given
immediately above the table on printed 234 (physical 243):

> "In the table below **'Both pipes' refers to the instruction using both the CoreMacc and
> SideMacc, or preventing the other Macc from being used for a different instruction.**"
> — §5.7.5, printed 234

| Column | Class | Meaning |
|---|---|---|
| **F32 Trans** | `TRANS32` | Executes on the 32-bit transcendental pipe |
| **F64 trans** | `TRANS64` | Executes on the 64-bit transcendental pipe |
| **DPP16, 8; Swap** | **Both pipes** | Occupies CoreMacc **and** SideMacc, or blocks the other Macc |
| **QSAD 64/128** | **Both pipes** | Occupies CoreMacc **and** SideMacc, or blocks the other Macc |
| **Control** | **Both pipes** | Occupies CoreMacc **and** SideMacc, or blocks the other Macc |

**Co-execution consequence**: an instruction in a "Both pipes" column cannot be co-executed
with another Macc instruction, because it either uses or blocks the second Macc. This is the
resource-level reason behind the co-execution slot budget in §2 below. Cross-reference
`mi400-valu-coexec` §3 for the cycle-by-cycle `I`/`X` grids.

### 1.1 `F32 Trans` → `TRANS32` (16 entries, verbatim, in source order)

```
EXP_F32        RCP_*F16
LOG_F32        SQRT_*F16
RCP_F32        RSQ_*F16
RCP_IFLAG_F32  LOG_*F16
RSQ_F32        EXP_*F16
SQRT_F32       SIN_*F16
SIN_F32        COS_*F16
COS_F32        TANH_*
```

Note the source's own naming inconsistency, **preserved as printed**: the F32 entries have no
`V_` prefix and no wildcard (`EXP_F32`), while the F16 entries use a leading wildcard
(`RCP_*F16`) and `TANH_*` uses a trailing wildcard. `TANH_*` therefore covers **all** TANH
width variants, including F32, even though F32 TANH is not listed separately.

### 1.2 `F64 trans` → `TRANS64` (4 entries, verbatim)

```
RCP_F64
RSQ_F64
SQRT_F64
TRIG_PREOP_F64
```

> **Cross-table consistency check (passes).** §5.7.5's repeat-rate table (printed 233,
> IMAGE-VERIFIED, published in `mi400-instruction-throughput`) gives "Trans F64" a repeat rate
> of **32 (indep) / 38 (dep)** on MI450/XCD-ML versus **1 / 7** on MI430/XCD-HPC. The four
> instructions above are exactly the population of that row. **Table 85 supplies the
> membership; the repeat-rate table supplies the rate. Neither table alone is sufficient.**

Note `TRIG_PREOP_F64` appears **twice** in Table 85: here in `F64 trans`, and again in
Grid B's `64bit integer ops` column as `V_TRIG_PREOP_F64 (ncx)`. Both occurrences are
IMAGE-VERIFIED as printed. See C17 in `mi400-corrections-ledger`.

### 1.3 `DPP16, 8; Swap` → Both pipes (3 entries, verbatim)

```
DPP8
DPP16
SWAP_B32 / B16
```

Directly connected to the footnote below the table:

> "**DPP instructions incur an extra cycle of delay to execute, and this requires an
> additional cycle between a VALU op that uses DPP and a dependent op that consumes that
> result, otherwise a pipeline stall occurs.**"
> — §5.7.5, printed 235 (physical 244) — IMAGE-VERIFIED

Corroborated verbatim in §4.6.9 (printed 137–142): *"DPP ops require an additional cycle
between a VALU op that uses DPP and a dependent op that consumes that result, otherwise a
pipeline stall occurs."* **Two independent sections agree.**

### 1.4 `QSAD 64/128` → Both pipes (3 entries, verbatim)

```
QSAD_PK_U16_U8
MQSAD_PK_U16_U8
MQSAD_U32_U8
```

### 1.5 `Control` → Both pipes (1 entry, verbatim)

```
PIPEFLUSH
```

---

## 2. Grid B — wide-datatype classes

Grid B has **no class row**. Its performance meaning comes from the `(ncx)` annotation and
from the repeat-rate table on printed 233–234.

> **Footnote, verbatim and IMAGE-VERIFIED**: `"ncx" = no Co-execution`

### 2.1 `32bit integer mul/mad ops` (8 entries, verbatim)

| Instruction | `ncx`? |
|---|---|
| `V_MUL_LO_U32` | — |
| `V_MUL_HI_U32` | — |
| `V_MUL_HI_I32` | — |
| `V_MAD_U32` | — |
| `V_MAD_NC_U64_U32` | **(ncx)** |
| `V_MAD_NC_I64_I32` | **(ncx)** |
| `V_MAD_CO_U64_U32` | **(ncx)** |
| `V_MAD_CO_I64_I32` | **(ncx)** |

### 2.2 `64bit integer ops` (12 entries + 2 `ncx` entries, verbatim)

| Instruction | `ncx`? |
|---|---|
| `V_LSHLREV_B64` | — |
| `V_LSHRREV_B64` | — |
| `V_ASHRREV_I64` | — |
| `V_MOV_B64` | — |
| `V_LSHL_ADD_U64` | — |
| `V_MAX_U64` | — |
| `V_MAX_I64` | — |
| `V_MIN_U64` | — |
| `V_MIN_I64` | — |
| `V_ADD_NC_U64` | — |
| `V_SUB_NC_U64` | — |
| `V_CMP*_{I, U}64` | — |
| *(blank separator row in source)* | |
| `V_MUL_U64` | **(ncx)** |
| `V_TRIG_PREOP_F64` | **(ncx)** |

The blank row before the two `(ncx)` entries is **present in the source** (IMAGE-VERIFIED;
the linearized text renders it as a lone non-breaking space). It visually separates the
co-executable entries from the `ncx` entries. It is **not** a missing value.

### 2.3 `64bit float ops` — column 3 (13 entries, verbatim)

```
V_CMP*_F64          V_CVT_F64_U32
V_CVT_I32_F64       V_TRUNC_F64
V_CVT_F64_I32       V_CEIL_F64
V_CVT_F32_F64       V_RNDNE_F64
V_CVT_F64_F32       V_FLOOR_F64
V_CVT_U32_F64       V_FREXP_EXP_I32_F64
                    V_FREXP_MANT_F64
```

### 2.4 `64bit float ops` — column 4, same class, continuation (12 entries, verbatim)

```
V_FRACT_F64         V_MIN_NUM_F64
V_FMA_F64           V_MAX_NUM_F64
V_DIV_FIXUP_F64     V_LDEXP_F64
V_DIV_FMAS_F64      V_MINIMUM_F64
V_DIV_SCALE_F64     V_MAXIMUM_F64
V_ADD_F64
V_MUL_F64
```

> **Cross-table consistency check (passes).** The repeat-rate table gives "FP64 vector ops"
> **32 (indep) / 37 (dep)** on MI450/XCD-ML versus **1 / 6** on MI430/XCD-HPC, and
> "Min/Max 64" **32 / 37** vs **1 / 5**. Columns 3+4 (25 instructions) are the population of
> those rows. The **≈32×** MI450-vs-MI430 FP64 gap therefore applies to *every* instruction
> listed in §2.3 and §2.4 — not merely to `V_FMA_F64`. **This is the single most actionable
> fact on this page.**

---

## 3. Source colour-coding — observed, semantics NOT stated

**Eight** entries in Grid B's `64bit integer ops` column and **one** in
`32bit integer mul/mad ops` — **nine in total** — are rendered in **red text on a pale
highlight** in the source PDF (IMAGE-VERIFIED):

`V_MAD_U32` · `V_MOV_B64` · `V_LSHL_ADD_U64` · `V_MAX_U64` · `V_MAX_I64` ·
`V_MIN_U64` · `V_MIN_I64` · `V_ADD_NC_U64` · `V_SUB_NC_U64`

**Table 85 provides no legend for this colouring.** In the *repeat-rate* table on printed
233–234 red cells were separately observed to mark MI450-specific values, but **that legend
is not stated for Table 85 either**, and transferring it here would be an inference.
**No meaning is assigned to the red highlight.** Recorded as an observation only, and logged
as **C18** in `mi400-corrections-ledger`.

---

## 4. VALU co-execution slot table (same page, now IMAGE-VERIFIED)

Immediately below Table 85 on printed 235:

> "**VALU Co-execution Rates:** The table below describes how many VALU (core/side-macc)
> instructions can be issued and co-executed with the first multi-cycle instruction. See
> VALU Co-Execution for details." — printed 235, IMAGE-VERIFIED

| Instruction | Wave32 co-exec slots |
|---|---|
| Transcendental (2-cycle) | **1** |
| WMMA dense 4-16 bit (8-cycle) | **4** |
| WMMA dense 4-16 bit (16-cycle) | **8** |
| Scaled-WMMA (8-cycle) | **3** |
| Scaled-WMMA (16-cycle) | **6** |
| WMMA sparse 4-16 bit (8-cycle) | **2** |

**Status change**: this table was published in `mi400-valu-coexec` §3.2 in Phase 1 with a
`visual-review: pending` flag. It is now **IMAGE-VERIFIED** and the flag is cleared. All six
rows and both column headers match the previously published values exactly.

**Self-consistency check (passes)**: "WMMA dense 4-16 bit (8-cycle) → 4 slots" matches the
4 `I` cells in cycles 0–7 of the MI450-B0 co-execution grid (§5.3.5.2.2, printed 223,
IMAGE-VERIFIED in Phase 1).

**Cross-check with §4.6.12 (printed 153–159)**: the WMMA data-hazard table states *"The
V_NOPs required correspond to the number of co-execution slots + 1"* and lists 5 / 2 / 4 / 9 /
3 / 5 V_NOPs for the RAW cases, decomposed in the source as "1 NOP + 4 Coexec Slots",
"1 NOP + 1 Coexec Slots", "1 NOP + 3 Coexec Slots", "1 NOP + 8 Coexec Slots",
"1 NOP + 2 Coexec Slots", "1 NOP + 4 Coexec Slots". The slot counts {4, 1, 3, 8, 2, 4} are
consistent with the {4, 1, 3, 8, 2} set above. **Three independent sections agree.**
See `mi400-wmma-hazards`.

---

## 5. ECC interaction (cross-reference is in the source itself)

> "**See Error Correction Codes (ECC) for differences in behavior when ECC is present and
> enabled.**" — §5.7.5, printed 235 (physical 244), IMAGE-VERIFIED

This is the sentence that makes Chapter 10 performance-bearing. Resolved in
`mi400-ecc-reliability`: on ECC silicon the VALU runs at **half rate** for instructions
writing ≤16 bits, because hardware inserts an internal `V_MOV_PRSV_B32` read-modify-write.

**Table 85 lists no ≤16-bit-destination instructions in Grid B**, but Grid A's `F32 Trans`
column contains eight `*F16` entries (`RCP_*F16`, `SQRT_*F16`, `RSQ_*F16`, `LOG_*F16`,
`EXP_*F16`, `SIN_*F16`, `COS_*F16`, and `TANH_*` in its F16 form). Whether the ECC half-rate
rule stacks with the `TRANS32` class rate for those entries is **not stated by either
section** and is **not inferred here** — see `mi400-ecc-reliability` §6 open question 3.

---

## 6. Other statements on the same page (printed 234, above the table)

Verbatim, and relevant to reading Table 85 correctly:

- "VALU instructions can include up to **2 SGPR sources** and run at **full rate** (if no SGPR
  bank conflicts)." — corroborated by §4.6.2 (printed 116–122): *"Instructions may use at most
  two Scalar Values: SGPR, VCC, M0, EXEC, SCC, Literal"*, and *"VCC when used implicitly
  counts against this limit: `ADD*_CI`, `SUB*_CI`, `DIV_FMAS`, `CNDMASK`"*.
- "VALU instructions which write SGPRs throughput is limited by the size of the SP→SQ SGPR
  fifo (**limits to about 50% peak rate**)." *(verbatim, including the ungrammatical
  "instructions which write SGPRs throughput")*
- "**SWMMAC ops run at double the rate of comparable WMMA ops** (same number of cycles,
  effectively twice the matrix size)."
- "WMMA's are built from: **DOT16** for F16, BF16 · **DOT32** for I8, F8 · **DOT64** for I4,
  F6, F4."
- "`V_WMMA_F32_16x16x128_F8F6F4` and `V_WMMA_F32_32x16x128_F4` also have **'SCALE16' variants
  with the same performance**."

---

## 7. Provenance

| Field | Value |
|---|---|
| Source page | `spg-mi400` |
| Section | §5.7.5 "VALU", Table 85 |
| Printed pages | 234 (caption) – 235 (body) |
| Physical pages | 243 – 244 |
| Confidence | `source-reported` (vendor estimate; §5 hedge applies) |
| Visual verification | **IMAGE-VERIFIED** at 300 dpi in 3 bands (`images/spg_printed235_phys244_band{1,2,3}of3_300dpi.png`) plus the 170 dpi full page |
| Ambiguous cells remaining | **none** |
| Measurement claims | **none** |
| PMC bindings derived | **none** |
