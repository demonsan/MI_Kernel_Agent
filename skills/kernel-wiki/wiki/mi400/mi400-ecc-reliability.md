---
{
  "id": "mi400-ecc-reliability",
  "title": "MI400 ECC — Performance Impact, Resource Associations and Observability",
  "type": "hardware",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "ecc",
    "reliability",
    "memory",
    "diagnostics",
    "poison",
    "valu",
    "vgpr",
    "lds",
    "half-rate"
  ],
  "ip_blocks": [
    "SP",
    "SQ",
    "SQG",
    "LDS",
    "TCP",
    "GL0",
    "RLC"
  ],
  "sources": [
    "spg-mi400"
  ],
  "related": [
    "spg-performance-index",
    "mi400-instruction-throughput",
    "mi400-valu-performance-classes",
    "mi400-valu-coexec",
    "mi400-gpr-banking",
    "mi400-lds-gl0",
    "mi400-technique-pmc-strategy",
    "mi400-corrections-ledger",
    "spg-mi400"
  ]
}
---

# MI400 ECC — Performance Impact, Resource Associations and Observability

**Source**: SPG Chapter 10 "Error Correction Codes (ECC)", printed **290–291**
(physical **299–300**). **IMAGE-VERIFIED** — both pages were rendered locally at 170 dpi
and read with image input; the transcription below was additionally cross-checked against
two independent text extractions (PyMuPDF linearized text and a MarkItDown conversion of a
2-page sub-PDF). All three agree.

> Chapter 10 is the target of the §5.7.5 cross-reference *"See Error Correction Codes (ECC)
> for differences in behavior when ECC is present and enabled."* (printed 235 / physical 244,
> IMAGE-VERIFIED). That is why a reliability chapter carries a performance obligation.

---

## 0. Scope guard — read this first

**ECC events in this chapter are reliability events, not performance counters.**
`POISON_ERR`, `FATAL_HALT`, poison propagation and FUE are **wave state bits and RAS
signals**. They are architecturally distinct from Perfmon sampling registers, and
**no PMC binding, event name or selector was derived from any of them.** See
`mi400-technique-pmc-strategy` for why the SPG is not a PMC binding source.

The chapter gives **no quantitative ECC penalty figure** other than the *relative*
statement "half rate". Specifically: **no cycle count, no nanosecond figure, and no
bandwidth number for ECC is stated anywhere in Chapter 10.** None has been supplied here.

---

## 1. Performance-impact statements (a)

### 1.1 The only stated performance effect — VALU half rate on sub-DWORD writes

> "**When ECC is present, the VALU runs at half rate for instructions that write 16-bits or
> less.** This is because in order to preserve the other bits in the VGPR, the hardware needs
> to perform a read-modify-write of the VGPR which it does by inserting a `V_MOV_PRSV_B32`
> instruction before the 8/16-bit operation."
> — §10.1.6 *Performance*, printed 291 (physical 300)

Restated in §10.1.1 with the same mechanism:

> "**VALU**: the VALU allows instructions to write less than 32 bits into a VGPR, but this
> operation **may be slower (half rate)**. The VALU converts these into read-modify-write
> operations to preserve the non-written VGPR bits.
> ◦ This is accomplished using the **internal-only `V_MOV_PRSV_B32`** instruction that
> hardware generates as needed **before the 16-bit operation**."
> — §10.1.1 *VALU*, printed 290 (physical 299)

| Property | Value | Note |
|---|---|---|
| Affected class | VALU instructions **writing ≤16 bits** to a VGPR | 8-bit and 16-bit destinations |
| Effect | **Half rate** | Relative statement only |
| Mechanism | HW-inserted `V_MOV_PRSV_B32` before the 8/16-bit op → read-modify-write | Instruction is **internal-only**; not user-encodable |
| Quantified penalty | **No quantitative ECC penalty figure in source** | No cycles / ns / bandwidth given |
| Hedge in source | §10.1.1 says "**may be** slower (half rate)"; §10.1.6 says "**runs at** half rate" | The two wordings differ in certainty — recorded as printed, **not harmonised** |

**Occupancy / resource-consumption consequence, stated conservatively**: the inserted
`V_MOV_PRSV_B32` is an *extra VALU instruction issued by hardware*. The source does **not**
state whether it consumes an issue slot visible to the arbiter, whether it counts as an
instruction for performance counting, whether it participates in co-execution, or whether it
consumes a VGPR source-cache port. **None of that is claimed here.** Contrast the explicitly
documented analogous case for `V_WMMA_LD_SCALE` (§4.6.12, printed 159): there the source
*does* say hardware "will performance-count this as one instruction (simply not count the
LD_SCALE) although thread-trace will record LD-Scale as a unique INST". **No such statement
exists for `V_MOV_PRSV_B32`** — see §6 Open questions.

### 1.2 The explicitly stated *non*-penalty — LDS 16-bit indexed stores and atomics

> "**ECC/EDC**: when ECC exists, **16-bit indexed stores and atomics function normally and
> preserve the other 16 bits of data without running slower.** 8-bit or 16-bit loads from
> global memory to LDS however store zero to the other bits, writing a full 32-bits."
> — §10.1.4 *LDS*, printed 291 (physical 300)

This is a **direct asymmetry with the VALU**: the LDS path preserves the unwritten half
**without** a rate penalty; the VALU path does not. Do not generalise the VALU half-rate rule
to LDS.

### 1.3 No stated bandwidth or latency effect

Chapter 10 makes **no** statement about ECC effects on:
memory bandwidth · cache bandwidth · load/store latency · LDS bandwidth ·
wave occupancy · SGPR/VGPR/LDS allocation. **No such effect is asserted here.**

The only *indirect* resource statement is the compilation constraint in §10.1:

> "When ECC is present on a device, **shaders must be compiled differently** to accommodate
> small changes in data handling that ECC cause. The difference is that when ECC is present,
> **VGPRs can write only full DWORDs**."
> — §10.1, printed 290 (physical 299)

---

## 2. Execution / storage resource associations (b)

### 2.1 Which storage is ECC-protected

> "**MI450 has ECC protection on: SGPRs, VGPRs, LDS, and cache data.**"
> — Chapter 10 preamble, printed 290 (physical 299)

| Protected resource | In scope |
|---|---|
| SGPRs | yes |
| VGPRs | yes |
| LDS | yes |
| Cache data | yes |

The source says "cache data" without naming a cache level. **Which of I$ / K$ / WGP$ / GL1 /
GL2 is meant is not stated** and is not inferred here.

### 2.2 Which data paths change behaviour

| Path | ECC-present behaviour | Citation |
|---|---|---|
| **VALU** → VGPR | Sub-DWORD writes become read-modify-write via `V_MOV_PRSV_B32`; **half rate** | §10.1.1, printed 290 |
| **VMEM** loads → VGPR | Loads returning <32 bits **write the entire VGPR**; the portion not supplied by memory is written with **zero** | §10.1.2, printed 291 |
| **Buffer** load/store → VGPR | *All* memory-load instructions store the **full 32 bits** into VGPRs; undefined bits written with zero | §10.1.3, printed 291 |
| **Global → LDS** (8/16-bit) | Store **zero** to the other bits, writing a full 32 bits | §10.1.4, printed 291 |
| **LDS** 16-bit indexed store / atomic | Function normally, preserve the other 16 bits, **no slowdown** | §10.1.4, printed 291 |
| **Flat / Global / Scratch** `D16`, `D16_HI` | Write the **full 32 bits** of the VGPR, unused portion filled with **zero** | §10.1.5, printed 291 |

### 2.3 The ECC-absent baseline (for contrast, verbatim)

> **ECC not present:**
> - "Loads on one 16-bit element write only that half of the VGPR, leaving the other VGPR
>   bits unchanged."
> - "Loads of 3 16-bit elements write the entire first VGPR and the lower half of the second
>   VGPR, leaving the remaining upper bits unaltered."
>
> **ECC present:**
> - "All loads write full 32-bit VGPRs, writing the undefined bits with zero.
>   8-bit or 16-bit loads from global memory write the full 32-bits writing zeros into the
>   other bits."
> — §10.1.3, printed 291 (physical 300)

**Correctness consequence with a performance shape**: under ECC, a partial-width load
**destroys** the untouched half of the destination VGPR. Code that relied on the ECC-absent
"leave the other half alone" behaviour to pack two 16-bit loads into one VGPR must instead
issue separate loads plus explicit packing VALU ops — and those packing ops, if they write
≤16 bits, are themselves subject to the §10.1.6 half-rate rule. **This chain is stated by the
source's own facts; the aggregate cost is not quantified by the source and is not quantified
here.**

### 2.4 IP blocks involved in the error path

| Block | Role | Citation |
|---|---|---|
| Wave / SQ | Detects consumption of poison; halts; sets `STATUS.FATAL_HALT`, `STATE_PRIV.POISON_ERR` | §10.1, printed 290 |
| **SQG** | Carries the poison-error message from the wave to RLC | §10.1, printed 290 |
| **RLC** | Receives the asserted signal / message; "in turn may contact the host" | Chapter 10 preamble + §10.1, printed 290 |
| CP | `VMID_KILL` (`CP_VMID_RESET`) is the only way to kill such a wave | Chapter 10 preamble, printed 290 |

---

## 3. Observability (c) — signalling registers, **not** PMC events

> **These are wave-state bits. They are NOT Perfmon events and carry no event name or
> selector.**

| Signal | Kind | Semantics | Citation |
|---|---|---|---|
| `STATUS . FATAL_HALT` | wave status bit (read-only to shader) | "is set by a wave consuming poison data" | §10.1, printed 290 |
| `STATE_PRIV . POISON_ERR` | privileged wave-state bit | "is set by a wave consuming poison data. **Halts the wave.** Before halting the wave sends a message to **RLC via SQG** to indicate poison-error. The wave is made **high-priority** when it consumes poison data in order to send this message out quickly." | §10.1, printed 290 |
| "fatal_halt" wave state | wave state name | "the wave detects the error, halts and informs the host of the error. This is referred to as a *'fatal_halt' wave state*, and the wave also reports `POISON_ERR`." | Ch.10 preamble, printed 290 |
| RLC signal | RAS side-band | MI400 asserts a signal to RLC instead of a host interrupt (see §4) | Ch.10 preamble, printed 290 |

### 3.1 One genuine performance side-effect of the *reporting* path

> "The wave is **made high-priority** when it consumes poison data in order to send this
> message out quickly." — §10.1, printed 290

A poisoned wave is **promoted in the arbiter's priority order**. Wave priority is the same
mechanism described in §5.2 (`mi400-issue-arbitration`). The source does **not** say which
priority level is applied, nor for how long, nor what this costs other resident waves.
**Not inferred.**

### 3.2 Un-halt for reporting

> "If a wave is halted (**normal halt, not fatal halt**), and it receives a poison-consumption
> indication, the wave **may un-halt** in order to send report poison-error (as a message)."
> — §10.1, printed 290

A debugger-halted wave can therefore spontaneously resume long enough to emit the message.
Relevant to `mi400-technique-pmc-strategy` only as a **caveat on halted-wave experiments**;
it is not a counter.

### 3.3 Explicit PMC non-mapping

| Tempting mapping | Verdict |
|---|---|
| `POISON_ERR` → an ECC-error PMC event | **REFUSED.** No event name, selector or block is given anywhere in the SPG. |
| `FATAL_HALT` → a wave-stall PMC event | **REFUSED.** It is a status bit, not a counted event. |
| Correctable/uncorrectable error counts → PMC | **REFUSED.** Chapter 10 never mentions correctable/uncorrectable *counters*; it describes detection and halting. |
| Half-rate VALU → an existing VALU-rate counter | **REFUSED as a binding.** The *mechanism* is documented; no counter is named. All 74 KB records remain `unbound`. |

---

## 4. Diagnostic guidance (d)

### 4.1 How to detect that ECC is affecting performance

The source provides a **mechanism**, not a detector. What follows is stated only at the
confidence the source supports:

1. **ECC cannot be switched off, so there is no A/B on the same silicon.**
   > "Note also that unlike MI300, **ECC protection is always 'on' — there is not a mode
   > switch to disable it.**" — Ch.10 preamble, printed 290

   This removes the most obvious controlled experiment. Any comparison must be
   *code-shaped*, not *mode-shaped*.

2. **Code-shaped test that follows directly from §10.1.6**: compare a kernel whose VALU
   destinations are ≤16 bits against an otherwise identical kernel whose destinations are
   full 32-bit DWORDs. The source predicts approximately a **2× rate difference** for the
   sub-DWORD variant on ECC silicon. It does **not** predict the magnitude in cycles, and
   §5's chapter-wide hedge ("performance metrics in this chapter are estimates") applies to
   any comparison against the §5.7.5 repeat-rate tables.

3. **Symptom shape**: 16-bit/8-bit-heavy VALU code (packed-math epilogues, FP8/FP16
   conversion and pack sequences writing half-registers) running at ~half the expected VALU
   rate, with **no** LDS bank-conflict, **no** occupancy shortfall and **no** dependency-counter
   stall to explain it. Rule out `mi400-gpr-banking` (bank/port conflicts) and
   `mi400-instruction-latency` (dependent gaps) **first** — both produce the same
   "below-table rate" symptom and are far more common.

4. **The zero-fill behaviour is directly testable and is a correctness check, not a perf
   check**: under ECC a 16-bit load writes the full DWORD with zeros in the unused half
   (§10.1.2/§10.1.3/§10.1.5). Code that observes preserved upper bits is **not** running on
   ECC silicon.

### 4.2 What poison consumption looks like

| Symptom | Meaning | Citation |
|---|---|---|
| Wave halts and cannot be context-switched out | Poison consumed | "The wave may be killed with `VMID_KILL` (`CP_VMID_RESET`), but **cannot be context switched out**." — printed 290 |
| **No trap handler entry** | Do **not** instrument this with a trap handler | "Poison-consumption errors **do not cause waves to enter the trap handler**." — printed 290 |
| **No host interrupt from the wave** | MI400-specific; see §5 | printed 290 |
| Device requires reset | Spontaneous SRAM corruption | "If a data bit in an internal SRAM spontaneously becomes corrupted (e.g. alpha particle strike), this can also be detected and is a **system fatal event, requiring the device to be reset to recover**." — printed 290 |

> **Poison propagates silently until consumed.** "Poison data can be propagated through
> memories and caches, but **when a wave consumes (uses) poison data**, the wave detects the
> error, halts and informs the host of the error." — printed 290. The detection point is
> **consumption**, not production; a poisoned line can travel arbitrarily far through the
> cache hierarchy first.

### 4.3 Referenced authority not available

> "See: `//gfxip/mi400/doc/architecture/system/RAS/MI-400_GC_Data_Poison_Arch_Spec.pdf`"
> — printed 290

This document is **not among the available sources**. Registered in
`mi400-corrections-ledger` alongside the other cited-but-unavailable SPG references.

---

## 5. Version / stepping conditions (e)

| Item | MI450 / XCD-ML | MI430 / XCD-HPC | MI300 (prior gen) | Citation |
|---|---|---|---|---|
| ECC protection on SGPR/VGPR/LDS/cache data | **stated for MI450** | **not stated separately** | — | Ch.10 preamble, printed 290 |
| ECC mode switch | **none — always on** | not stated | **had a mode switch** ("unlike MI300") | printed 290 |
| Error reporting path | wave asserts a signal to **RLC**, which "**may** contact the host" | not stated | wave sent an **interrupt to the host** | printed 290 |
| FUE reporting | same as ECC — no wave→host interrupt | not stated | interrupt | printed 290 |
| Trap handler on poison consumption | **not taken** | not stated | not stated | printed 290 |
| Context-switch of a poisoned wave | **not possible**; kill via `VMID_KILL` only | not stated | not stated | printed 290 |

> **Change-from-MI300 block, verbatim** (rendered as a highlighted callout in the source —
> IMAGE-VERIFIED):
> "Change from MI300: In MI300 when an ECC error occurred, the wave would send an interrupt
> to the host. In **Mi400**, this does not occur (either for ECC or FUE). Instead the wave
> asserts a signal to **RLC** that in turn may contact the host."
> — printed 290 (physical 299). *"Mi400" capitalisation is verbatim source text.*

### 5.1 Stepping (A0 / B0)

Chapter 10 carries **no A0/B0 stepping qualifier of any kind**. Unlike §5.3.5.2.2 (which is
explicitly labelled "MI450-B0"), every statement in Chapter 10 is **stepping-unlabelled** ⇒
recorded as **A0/B0 unknown**.

### 5.2 The MI450 / MI430 attribution gap — a real ambiguity, not an omission

The chapter says "**MI450** has ECC protection on: SGPRs, VGPRs, LDS, and cache data" and then
speaks throughout in the conditional — "devices **with** ECC", "chips **with** ECC present",
"when ECC **is present** on a device", "when ECC **exists**". **The source never states
whether MI430/XCD-HPC has ECC.** Therefore:

- Applying the §10.1.6 half-rate rule to **MI430** would be an **unsupported generalisation**.
- Applying it to **MI450** is supported, because MI450 is named as having ECC and ECC is
  always on.

Logged as **C16** in `mi400-corrections-ledger`.

---

## 6. Open questions (explicitly not answered by the source)

1. Does `V_MOV_PRSV_B32` consume a visible issue slot, a co-execution slot, or a VGPR
   source-cache read port? **Not stated.** (Contrast the explicit `V_WMMA_LD_SCALE`
   performance-counting statement in §4.6.12.)
2. Is `V_MOV_PRSV_B32` counted by performance counters or by thread trace? **Not stated.**
3. Does the half-rate rule apply to **packed** 16-bit ops (`V_PK_*`, VOP3P), which write a
   full 32-bit DWORD as two 16-bit halves? The rule is written as "instructions that write
   **16-bits or less**"; a packed op writes 32 bits. **The source does not resolve this.**
   No claim is made either way. This is the single most consequential open question on this
   page for FP16/BF16 kernels.
4. Which cache levels are covered by "cache data"? **Not stated.**
5. Does ECC change SGPR write behaviour (the chapter's rules are all VGPR/LDS-side)?
   **Not stated**, despite SGPRs being listed as ECC-protected.
6. Is there any counter, anywhere, for poison events? **Not in this source.**

---

## 6A. Batch 3 — exhaustive scoping of the two highest-impact open questions

Batch 3 re-read printed **290–291** and additionally ran **doc-wide machine scans over all 348
physical pages** to establish, positively, what the source does and does not say. The scans and
their exact results are recorded so the conclusions are auditable rather than asserted.

### 6A.1 Does the ≤16-bit half-rate rule apply to **packed** ops (`V_PK_*`, VOP3P)?

**Method.** Three scans over the full PDF text layer:

| Scan | Query | Result |
|---|---|---|
| S1 | Every occurrence of `V_PK`, `VOP3P` or `packed` (case-insensitive) **on any page whose text contains `ECC`** | **Zero hits in Chapter 10.** *(Phase 2 review, re-run and tightened: under this scan's own page filter the result is **zero matching pages document-wide** — no page that contains `ECC` contains `V_PK`, `VOP3P` or `packed` anywhere. An earlier wording said "the only matches document-wide are the Chapter 11 table-of-contents lines for `11.3.6. VOP3P` / `11.3.7. VOP3PX2`"; that was imprecise twice over — those TOC lines do **not** satisfy the ECC page filter, and **240 lines document-wide** contain these tokens once the filter is dropped, overwhelmingly in the §4.6 opcode dictionary. The substantive finding is unchanged and in fact stronger: **Chapter 10 and packed math are never discussed on the same page.**)* |
| S2 | Every occurrence of `ECC`, `EDC`, `PRSV` or `poison` **outside** printed 290–291 | 14 lines, on printed 1, 39, 51, 73, 164, 171, 172, 190, 207, 235, 241. **None of them mentions packed math, `V_PK_*` or VOP3P.** Four are the bare cross-reference *"See Error Correction Codes (ECC) for differences in behavior when ECC is present"*. |
| S3 | Any cross-reference **from** Chapter 10 **to** the VALU opcode dictionary (§4.6) or to §4.6.7 *Packed Math* | **None.** Chapter 10's only outbound reference is to `MI-400_GC_Data_Poison_Arch_Spec.pdf`, which is unavailable. |

**What the source actually says, verbatim and complete.** These are the *only* two sentences in
the document that state the rule; there is no third statement anywhere:

> "**When ECC is present, the VALU runs at half rate for instructions that write 16-bits or
> less.** This is because in order to preserve the other bits in the VGPR, the hardware needs to
> perform a read-modify-write of the VGPR which it does by inserting a `V_MOV_PRSV_B32`
> instruction **before the 8/16-bit operation**." — §10.1.6, printed 291

> "**VALU**: the VALU allows instructions to write **less than 32 bits** into a VGPR, but this
> operation **may be slower (half rate)**. The VALU converts these into read-modify-write
> operations to preserve the non-written VGPR bits." — §10.1.1, printed 290

**Answer to each sub-question asked of the source:**

| Sub-question | Answer from the source |
|---|---|
| Does it name specific instruction *classes*? | **No.** It names no encoding, no opcode and no opcode family. It uses only the operational predicate *"instructions that write 16-bits or less"* / *"write less than 32 bits into a VGPR"*. `V_MOV_PRSV_B32` is named as the **hardware-inserted repair instruction**, not as a member of the affected class. |
| Does it use an unqualified general category? | **Yes** — the category is defined **by destination width**, not by encoding. Both sentences are unqualified in every other respect. |
| Does it mention `V_PK_*` or VOP3P at all? | **No — zero occurrences in Chapter 10** (scan S1). |
| Is there a cross-reference that would clarify? | **No** (scan S3). |

> ### CONCLUSION — stated only at the level the source supports
>
> **Source states, verbatim: *"When ECC is present, the VALU runs at half rate for instructions
> that write 16-bits or less."* (§10.1.6, printed 291) and *"the VALU allows instructions to
> write less than 32 bits into a VGPR, but this operation may be slower (half rate)."*
> (§10.1.1, printed 290). Whether this applies to packed `V_PK_*` / VOP3P 16-bit ops that write
> a full 32-bit DWORD as two halves is NOT EXPLICITLY ADDRESSED anywhere in the document.**
>
> **This pack asserts neither that packed ops are excluded nor that packed ops are affected.**
> The rule's own stated *mechanism* — a read-modify-write to *"preserve the non-written VGPR
> bits"* — has no non-written bits to preserve when both halves are written, which is why the
> question arises; **but the source never draws that inference, and neither does this page.**

**One adjacent data point, recorded with its limits.** §5.6 (printed **229**) shows that when
this document wants to distinguish packed from single ops in a *rate* context, it does so
explicitly:

> "The slowdown factors do not treat FMA (2 FLOPs) different from ADD or MUL (1 FLOP), nor do
> they treat **single (`V_MUL_F16`) vs packed-math (`V_PK_MUL_F16`) vs dual-opcodes (VOPD)**
> differently." — §5.6, printed 229

**This is about the export-control fuse derate, which is a completely different mechanism from
the ECC read-modify-write, and it says nothing about ECC.** It is recorded **only** to show that
the document's silence in Chapter 10 is silence, not an established convention that "VALU" always
subsumes packed. **It must not be transferred to the ECC rule.**

**Practical guidance, unchanged and hedged accordingly**: an FP16/BF16 kernel on ECC silicon
should be treated as **rate-uncertain** where its VALU destinations are 16-bit, whether packed or
not, until measured. **No measurement is claimed here.**

### 6A.2 MI430 ECC presence

**Method.** Doc-wide scan for any line containing `MI430` together with any of `ECC`, `EDC`,
`poison`, `Poison`, `FUE` across all 348 physical pages.

**Result: zero matches. Chapter 10 contains no occurrence of the string `MI430` at all.**

| Question | Answer |
|---|---|
| Does Chapter 10 mention MI430? | **No — not once.** |
| Does any other chapter mention ECC **and** MI430 together? | **No — zero lines document-wide.** |
| What does Chapter 10 name? | *"**MI450** has ECC protection on: SGPRs, VGPRs, LDS, and cache data."* Everything thereafter is conditional: *"Devices **with** ECC…"*, *"chips **with** ECC present"*, *"when ECC **is present** on a device"*, *"when ECC **exists**"*. |
| Is there any generation-level statement? | **Yes, one, on printed 1** (§1.1 change list), with **no chip qualifier**: *"ECC is always on (no mode to turn it off), and like MI300, ECC affects shader programming"*. This is an MI400-**generation** statement that neither names MI450 nor excludes MI430. |

> ### CONCLUSION
>
> **Source names only MI450 in an ECC context. MI430/XCD-HPC ECC presence is neither affirmed
> nor denied.** The §1.1 generation-level sentence and Chapter 10's MI450-specific protection
> list are **compatible, and neither resolves the other**.
>
> Consequently **the §10.1.6 half-rate rule is applied to MI450 only** and is **not** extended to
> MI430 anywhere in this pack. Tracked as **C16 (UNRESOLVED)** in `mi400-corrections-ledger`
> §37 and §40.5.

### 6A.3 Explicit open-questions register for this page

Every item below is a question the **source does not answer**. None is answered here.

| # | Open question | Status | Why it stays open |
|---|---|---|---|
| **Q1** | Does the ≤16-bit half-rate rule apply to packed `V_PK_*` / VOP3P ops? | **OPEN — not addressed by the source** | Chapter 10 contains zero occurrences of `V_PK`, `VOP3P` or `packed` (scan S1). **Widest blast radius of any open item for FP16/BF16 kernels.** |
| **Q2** | Does MI430/XCD-HPC have ECC? | **OPEN — neither affirmed nor denied** (C16) | Zero `MI430`+ECC lines document-wide (§6A.2). |
| **Q3** | Does `V_MOV_PRSV_B32` consume a visible issue slot, a co-execution slot, or a VGPR source-cache read port? | **OPEN — not stated** | Contrast the explicit statement that **does** exist for `V_WMMA_LD_SCALE` (§4.6.12, printed 159). No analogue for `V_MOV_PRSV_B32`. |
| **Q4** | Is `V_MOV_PRSV_B32` counted by performance counters or by thread trace? | **OPEN — not stated** | Same contrast as Q3. |
| **Q5** | Which cache levels does "cache data" cover (I$ / K$ / WGP$ / GL1 / GL2)? | **OPEN — not stated** | The chapter names no cache level. |
| **Q6** | Does ECC change **SGPR** write behaviour? | **OPEN — not stated** | SGPRs are listed as ECC-protected, yet every behavioural rule in §10.1.1–§10.1.6 is VGPR- or LDS-side. |
| **Q7** | Is there **any** PMC counter for poison / ECC events? | **OPEN — none in this source** | The SPG is not a PMC-binding source (ledger item 34). All 74 records stay `unbound`. |
| **Q8** | Does the ECC half-rate interact with co-execution slot accounting (§5.3.5.2.2)? | **OPEN — not stated by either section** | Neither Chapter 10 nor §5.3.5 mentions the other on this point. |
| **Q9** | Does the half-rate apply to a ≤16-bit write whose *source* is 32-bit (e.g. a convert-and-pack)? | **OPEN — not stated** | The rule is written purely on the **destination** width; §5.6's fuse rule, by contrast, is explicitly **source**-based. **The two rules use opposite predicates and are not merged.** |
| **Q10** | What is the quantitative penalty in cycles, ns or bandwidth? | **OPEN — the source contains none** | Exhaustively re-confirmed in Batch 3: Chapter 10 has **no** cycle, nanosecond or bandwidth figure. *"Half rate"* is the only quantitative-shaped statement, and it is relative. |

**Nothing in §6A adds a hardware claim.** It converts previously implicit silences into
explicitly scoped, machine-checked non-claims.

---

## 7. Provenance

| Field | Value |
|---|---|
| Source page | `spg-mi400` |
| Section | Chapter 10 (§10, §10.1, §10.1.1–§10.1.6) |
| Printed pages | 290–291 |
| Physical pages | 299–300 |
| Confidence | `source-reported` (vendor estimate; no measurement) |
| Visual verification | **IMAGE-VERIFIED**, both pages, 170 dpi (`images/spg_printed290_phys299.png`, `images/spg_printed291_phys300.png`) |
| Cross-checks | PyMuPDF linearized text · MarkItDown conversion of `extract/ch10_ecc_p290_291.pdf` — **all three agree** |
| Measurement claims | **none** |
| PMC bindings derived | **none** |
