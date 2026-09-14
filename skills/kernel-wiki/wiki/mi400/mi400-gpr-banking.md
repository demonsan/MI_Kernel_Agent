---
{
  "id": "mi400-gpr-banking",
  "title": "GPR Banking, Source Cache and Data Forwarding",
  "type": "hardware",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "vgpr",
    "sgpr",
    "bank-conflict",
    "source-cache",
    "forwarding",
    "waitstate",
    "register-file",
    "port-conflict",
    "power"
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
    "mi400-issue-arbitration",
    "mi400-valu-coexec",
    "mi400-instruction-latency",
    "mi400-instruction-throughput",
    "mi400-occupancy-resources",
    "mi400-dependency-counters",
    "mi400-pattern-spg-stalls",
    "mi400-sq-sqg",
    "mi400-scalar-pipeline",
    "mi400-wmma-hazards",
    "mi400-valu-performance-classes",
    "mi400-ecc-reliability",
    "mi400-tdm-programming",
    "mi400-corrections-ledger"
  ]
}
---

# GPR Banking, Source Cache and Data Forwarding

## Subject and IPs

The physical register-file structure that decides whether an instruction achieves its table
repeat rate or loses cycles to bank/port conflicts.
**IPs**: SP (VGPR/SGPR RAMs, source cache, MACC pipelines), SQ (issue, scoreboard).

> **Inherited source hedge** (§5 preamble, printed 212 / physical 221): Chapter 5 values are
> vendor **estimates**, not guarantees. **MI400 is wave32-only.**

Primary section: **§5.3.2 "GPRs and Banking", printed 219–220 (physical 228–229)**.
Supplementary: §5.7.9.1, printed 240 (physical 249); §5.7.4, printed 232 (physical 241).

---

## 1. Documented behavior

### 1.1 Access priority order (SOURCE FACT)

§5.3.2, printed 219. Highest to lowest:

| Port | Priority order (high → low) |
|------|------------------------------|
| **VGPR read** | VMEM (LDS + TX) → VALU |
| **VGPR write** | SPI (vgpr init) → TX return → LDS return → VALU result |
| **SGPR read** | VMEM → VALU source → SALU/SMEM source |
| **SGPR write** | SPI → SMEM return → VALU result → SALU result |

**Performance meaning**: VMEM is the **highest-priority VGPR reader**, so
*"VMEM … rarely stalls, but bank conflicts within an instruction may be an issue"*
(§5.3.6, printed 224). Conversely **VALU is the lowest-priority reader and the lowest-priority
writer** — a VALU instruction is the first thing to lose a cycle when VMEM traffic is heavy.

### 1.2 VGPR bank structure (SOURCE FACT)

§5.3.2, printed 219 (physical 228).

- VGPRs are arranged in **4 banks**, each composed of **2 × 32-bit-wide sub-banks (lo & hi)**.
- Successive VGPRs occupy successive banks:
  `V0 → bank0.lo, V1 → bank0.hi, V2 → bank1.lo, V3 → bank1.hi, … V8 → bank0.lo`.

> **Verbatim source text**: *"V0 in bank0lo, V1 in bank0hi, V2 in bank1lo, V3 in bank1hi,
> **V8 in bank0lo**, etc."*
>
> **Do not extrapolate a general formula from this.** The listed sequence (V0,V1→bank0;
> V2,V3→bank1) implies a period of 8 VGPRs across 4 banks × 2 sub-banks, and V8→bank0lo is
> consistent with that period. However the source does **not** state a closed-form mapping,
> and V4–V7 are not enumerated. The safe, source-supported statement is: **VGPR bank index
> cycles with a period of 8 registers.** Anything finer is inference.

- *"Every cycle, each RAM bank can read one value that is used by: VMEM address/data or VALU
  inputs. **If an instruction requires multiple values from the same bank, it takes multiple
  cycles to read.**"*

### 1.3 The VGPR source cache (SOURCE FACT) — the key optimization lever

§5.3.2, printed 219–220 (physical 228–229).

| Property | Value |
|----------|-------|
| Depth | **4 entries** |
| Read ports | **3 per SRAM bank** |
| Port dedication | ports are **dedicated to particular instruction sources: srcA, srcB, srcC** |
| Supply capability, per bank | either **3 sets of 64-bit operands** (SRC-A, B, C), **or** two sets of 32-bit-or-smaller operands (A,B,C ; A,B,C) |
| Conflict penalty | *"If there is a conflict (2 reads from the same port in the same cycle), the instruction is **delayed a cycle** to perform both reads."* |
| Eviction policy | **LRU** (least recently used) |

> *"**All instruction operands are sourced from the source-cache (or data forwarding), but not
> directly from the VGPR rams.** Code should be scheduled to reuse data from this cache
> whenever possible to reduce RAM reads both for power and performance."*

**Source-cache invalidation events** (§5.3.2, printed 220):
- reallocation
- SPI or memory-write-hit
- pipeflush
- *"The source cache is also invalidated (**per wave**) whenever the **SALU changes the exec
  mask**."*

Corroborated and extended in §5.7.9.1, printed 240 (physical 249) — IMAGE-VERIFIED:
- *"**SALU/VALU instructions which change EXEC invalidate the VALU's source-operand cache for
  that wave.** `V_READLANE` and `V_READFIRSTLANE` act as if they changed EXEC (temporarily)
  and incur this extra cycle."*
- *"**SALU instructions which set EXEC incur an extra cycle before the next VALU instruction
  regardless of how much time passes between the two.**"*

**Performance meaning (SOURCE FACT + labelled inference)**: EXEC manipulation is not free —
it has a *structural* cost (extra cycle, unconditional) **plus** a *cache* cost (loses up to 4
entries of operand reuse for that wave). **Inference**: in a divergence-heavy inner loop,
each `V_CMPX`/`S_MOV EXEC` pair forces subsequent operands back to the VGPR RAMs, so the
effective rate can fall below the §5.7.5 table values even with no dependency stall. The
source states each component fact; the compounding is inference.

### 1.4 SGPR bank structure (SOURCE FACT)

§5.3.2, printed 220 (physical 229); §5.7.4, printed 232 (physical 241).

- SGPRs are banked **8 ways, with 2 DWORDs per bank**: `S0,S1 → bank0; S2,S3 → bank1; …`
- Physically **8 banks of 64-bit-wide SRAMs** (§5.7.4).
- **All 8 banks may be read every cycle**, feeding the SALU, VALU constants and VMEM constants.
- **Asymmetry vs VGPRs**: *"The VGPRs can supply the same VGPR to multiple operands in the
  same cycle, but the **SGPRs require multiple cycles to use the same SGPR value multiple
  times**."*
- *"Bank conflicts on source operands add an extra cycle."* (§5.7.4)

**SGPR gathering / value persistence** (§5.7.4, printed 233 — IMAGE-VERIFIED):
> *"If an SGPR is read from a bank, that SGPR remains valid at the bank RAM output
> **indefinitely** (invalidated when that bank address is written). When a subsequent read
> reuses that value, the **latency is reduced by 2 cycles**. Similarly, when an instruction
> uses **only constant sources**, latency is reduced by 2 in the SALU/VALU."*

### 1.5 The global banking rule (SOURCE FACT)

> *"For both SGPRs and VGPRs, it is advantageous to **avoid instructions that use multiple
> operands from the same bank** unless the inputs are likely forwarded from a previous result
> or the source cache."* — §5.3.2, printed 220

### 1.6 Destination buffer and write-back (SOURCE FACT)

§5.3.5, printed 222 (physical 231).
- Math pipeline output goes to a **destination buffer split by pairs of VGPR RAMs, 4-deep
  each**: pairs `0/4, 1/5, 2/6, 3/7`.
- Results from this buffer are written back to VGPRs **and can also forward into math or into
  the source cache**.
- §5.7.9.1: *"The VALU may also stall due to **write-back conflicts**."*
- §5.7.9.1: *"The VALU has **limited capacity (FIFO) to write back scalar values to the
  SGPRs**. If this fills up, the VALU pipeline stalls."*
  Quantified in §5.7.5 (printed 234, IMAGE-VERIFIED): *"VALU instructions which write SGPRs
  throughput is limited by the size of the SP→SQ SGPR fifo (**limits to about 50% peak
  rate**)."*
- §5.7.9.1: *"**SDST can have write-port conflicts** (valu-writes-sgpr, salu)."*

### 1.7 Forwarding (SOURCE FACT)

| Path | Behaviour | Section |
|------|-----------|---------|
| SALU → SALU | 2-stage pipeline forwards result to input ⇒ **1 waitstate** between dependents | §5.3.4, printed 221 |
| SALU → VALU | forwards, same check and delay | §5.3.4 |
| SALU → **SMEM** | **NO forwarding**; *"any SALU followed by an SMEM incurs around an **8-cycle delay**"* | §5.3.4, §5.7.4 |
| SALU → memory / branch / message | **NO forwarding** — full delay, next instruction not issued until the SALU result has been written to SGPRs | §5.3.4 |
| VALU → VALU | forwards from completing instruction into sources of an about-to-launch instruction | §5.3.5.1, printed 222 |
| VALU "fast forward" masks | `{V_CMP, add/sub with carry-out}` → `{v_cndmask, add/sub with carry-in}` = **0 waitstates**; `V_CMPX` → any VALU using EXEC as the execution mask (**not as data**) = **0 waitstates** | §5.3.5.1 |
| VCC → `V_DIV_FMAS` | **cannot** fast-forward — **4-cycle stall** | §5.3.5.1 |

**Note on the hardware SALU scheduler** (§5.3.4, printed 221): it detects back-to-back
dependent SALU pairs and inserts ≥1 idle cycle. *"It does **not** detect this for: M0, SCC,
VCCZ, EXEC or EXECZ, but the SALU execution hardware stalls if necessary to ensure a correct
result."* — i.e. correctness is preserved but the cost is not schedulable by the compiler for
those five.

### 1.8 Power-oriented forwarding features (SOURCE FACT)

- **VGPR Power Reduction** (§5.3.5.3, printed 224 / physical 233): hardware detects
  back-to-back WMMA ops where the first writes a D-matrix VGPR set and the next reads and
  writes the same set; it **skips the first instruction's VGPR writes** and forwards directly,
  *"saving the VGPR-reads feeding the second WMMA."*
  *"Software may make use of this capability to reduce total power consumption by scheduling
  these types of operations back-to-back."*
- **VGPR Write Reduction** (§5.3.5.4, printed 224): `S_SINGLEUSE_VDST` is a compiler **hint**
  (like `S_DELAY_ALU`) marking a VALU result consumed in the next few instructions and not
  used again. Note from §5.3.3: `S_SINGLEUSE_VDST` **never co-issues** in either direction.

> These are described by the source as **power** optimizations. The source does **not** claim
> a throughput gain for either. Do not report them as speedups.

---

## 2. Prerequisites, conditions and units

| Quantity | Value | Unit | Condition |
|----------|-------|------|-----------|
| VGPR banks | 4 | banks | each with lo/hi 32-bit sub-banks |
| VGPR bank period | 8 | VGPRs | source-enumerated; finer mapping is inference |
| VGPR bank read | 1 | value / bank / cycle | multiple values from one bank ⇒ multiple cycles |
| Source cache depth | 4 | entries | per wave context |
| Source cache read ports | 3 | ports / SRAM bank | dedicated to srcA / srcB / srcC |
| Source-cache port conflict | +1 | cycle | 2 reads on same port in same cycle |
| SGPR banks | 8 | banks | 2 DWORDs each, 64-bit-wide SRAM |
| SGPR bank conflict | +1 | cycle | on source operands |
| SGPR reuse from bank output | −2 | cycles latency | value still valid, bank address not written |
| All-constant sources | −2 | cycles latency | SALU/VALU; SALU counts SCC as constant |
| SALU→SALU dependent | 1 | waitstate | 2-stage pipe with forwarding |
| SALU→SMEM | ~8 | cycles | **no forwarding path exists** |
| VALU SGPR-write throughput | ~50% | of peak rate | limited by SP→SQ SGPR FIFO |
| VALU SGPR sources | up to 2 | SGPRs | full rate *if no SGPR bank conflicts* |
| Destination buffer | 4 | deep, per VGPR-RAM pair | pairs 0/4, 1/5, 2/6, 3/7 |
| In-flight per wave | 3 SA→EXEC, 1 →M0, 3 VALU→EXEC, 7 VA→SGPR | writes | §5.7.9.1 |

---

## 3. Bottleneck symptoms

| Symptom | Mechanism | Section |
|---------|-----------|---------|
| Instruction misses its §5.7.5 repeat rate despite high occupancy and no `S_WAIT*` | VGPR bank conflict or source-cache port conflict (+1 cycle each) | §5.3.2 |
| Buffer/global instruction takes 2 cycles to issue instead of 1 | SGPR bank conflict between the 4-SGPR V# read and the SOFFSET read | §5.7.7.1, printed 237 |
| VALU rate collapses in divergent code even where EXEC is stable | EXEC writes invalidate the per-wave source cache **and** cost an unconditional extra cycle | §5.3.2, §5.7.9.1 |
| VALU pipeline stalls with no memory traffic | SP→SQ SGPR write-back FIFO full (VALU writing SGPRs) | §5.7.5, §5.7.9.1 |
| ~8-cycle bubble after every scalar address computation | SALU→SMEM has no forwarding path | §5.3.4, §5.7.4 |
| Scalar-heavy loop slower than instruction count predicts | repeated use of the *same* SGPR across operands (needs multiple cycles, unlike VGPRs) | §5.3.2 |
| `V_DIV_FMAS` sequence unexpectedly slow | VCC cannot fast-forward into it — 4-cycle stall | §5.3.5.1 |

---

## 4. Tuning guidance derived from the source

| Guidance | Basis |
|----------|-------|
| Spread multi-operand instruction sources across different VGPR banks (period 8) | §5.3.2 explicit advice |
| Maximise operand reuse within a 4-entry LRU window | §5.3.2 explicit advice ("schedule to reuse data from this cache whenever possible") |
| Hoist EXEC manipulation out of inner loops | §5.3.2 + §5.7.9.1 (invalidation + unconditional extra cycle) |
| Separate SALU address computation from the dependent SMEM by ≥8 cycles of useful work | §5.3.4 (~8-cycle delay; *"Other waves may use these cycles"*) |
| Avoid VALU instructions that write SGPRs on hot paths | §5.7.5 (~50% peak rate cap) |
| Keep WMMA D-matrix accumulation chains back-to-back | §5.3.5.3 — **power**, not throughput |
| Prefer inline constants where possible | §5.7.4 (−2 cycles for all-constant sources) |

---

## 5. Relevant existing PMC coverage IDs

**All `binding_status: unbound`.** No event names, no selectors.

| Concern | Coverage record ID | Block |
|---------|-------------------|-------|
| Issue rate degradation | `MI400_SQ_IPC` | MI400-SQ |
| VALU pipeline backpressure | `MI400_SQ_VALU_STALL` | MI400-SQ |
| SALU backpressure | `MI400_SQ_SALU_STALL` | MI400-SQ |
| Wave stalled on data | `MI400_SQG_WAVE_DEPENDENCY_WAIT` | MI400-SQG |
| Wave executing | `MI400_SQG_WAVE_EXEC` | MI400-SQG |
| Compute pipe utilization | `MI400_SQ_FLOP_IOP` | MI400-SQ |

> **Explicit gap**: no coverage family in the current pack is described as counting **GPR bank
> conflicts** or **source-cache port conflicts**. The Perfmon material reviewed to date does
> not surface one. **This absence is a gap in the reviewed extraction, not proof that no such
> event exists.** No new record was fabricated. `MI400_LDS_BANK_CONFLICT` exists but is an
> **LDS** bank-conflict family — it is **not** a GPR bank-conflict counter and must not be
> substituted for one.

---

## 6. Diagnostic hypotheses and controlled experiments

**None executed. No GPU access. No measured values.**

### H1 — "VGPR bank conflicts cost exactly the documented +1 cycle"
- **Prediction**: an instruction whose operands are 8 VGPRs apart (same bank) issues 1 cycle
  slower than the same instruction with operands 2 VGPRs apart.
- **Experiment (design only)**: two kernels, identical opcode/count/dependency structure,
  differing only in source VGPR indices — (a) `v[0], v[2], v[4]` (distinct banks),
  (b) `v[0], v[8], v[16]` (all bank0.lo per the period-8 reading). One wave per SIMD.
  Compare cycles per instruction.
- **Confounder to control**: the source cache may absorb the conflict entirely if operands are
  reused. Use **fresh** operand values each iteration to defeat reuse.
- **Falsifier**: no difference ⇒ either the period-8 reading is wrong, or the source cache
  masks it.
- **Note**: this experiment tests an **inference** (the period-8 bank mapping), not a
  source-stated formula.

### H2 — "Source-cache invalidation by EXEC writes is a measurable inner-loop tax"
- **Prediction**: inserting a semantically-neutral `S_MOV_B32 EXEC_LO, EXEC_LO` per iteration
  costs more than 1 cycle/iteration when operands would otherwise be reused, and ≈1
  cycle/iteration when they would not.
- **Experiment (design only)**: A/B a loop with high operand reuse and a loop with no reuse;
  in each, A/B the neutral EXEC write. The **difference of differences** isolates the cache
  effect from the unconditional extra cycle.
- **Compare**: `MI400_SQ_IPC`, `MI400_SQG_WAVE_EXEC`.

### H3 — "SALU→SMEM 8-cycle gap is fillable by other waves, not by the same wave"
- **Prediction**: at 1 wave/SIMD the gap is ~8 cycles; at ≥2 independent waves/SIMD aggregate
  throughput hides it (§5.3.4: *"Other waves may use these cycles"*).
- **Experiment (design only)**: scalar-address→SMEM chain, sweep waves/SIMD 1→4.
- **Falsifier**: no improvement with wave count ⇒ the limit is elsewhere (e.g. SQC-D$ return
  bus, §5.7.4: 16 bytes/cycle per SIMD).

### H4 — "VALU-writes-SGPR is capped near 50% peak"
- **Prediction**: a stream of `V_READFIRSTLANE`/`V_CMP`-to-SGPR runs at ≈2 cycles/instruction
  where the equivalent VGPR-writing form runs at 1.
- **Experiment (design only)**: A/B VGPR-dest vs SGPR-dest VALU streams, matched count.
- **Basis**: §5.7.5 states the ~50% cap directly; this is a **confirmation** experiment.

---

## 7. Applicability

| Aspect | MI450 / XCD-ML | MI430 / XCD-HPC | Stepping |
|--------|----------------|-----------------|----------|
| VGPR 4-bank / 2-sub-bank structure | applies | applies | **unknown** |
| 4-entry, 3-port source cache | applies | applies | **unknown** |
| SGPR 8-bank structure | applies | applies | **unknown** |
| SALU→SMEM ~8 cycles | applies | applies | **unknown** |
| VALU→SGPR ~50% cap | applies | applies | **unknown** |
| Physical VGPR pool | **1024 per SIMD** (§3.3.2.1, printed 33) | not separately stated | — |
| 1536-VGPR variant (24/12-VGPR blocks) | *"Some chips have a physical pool 1.5× larger"* — **not attributed to MI450 or MI430** | likewise unattributed | — |

§5.3.2 carries **no** stepping label. Do not assume B0.

---

## 8. Evidence classification

| Class | Content |
|-------|---------|
| **Source fact** | All numbered tables in §1; all quoted text |
| **Inference (labelled)** | §1.2 period-8 VGPR bank mapping; §1.3 compounding of EXEC cost; H1 rests on the inference |
| **Example code** | none |
| **Measurement** | **none** |

---

## 9. Confidence

`source-reported`. Single source. §1.3 and §1.4 quotations were **IMAGE-VERIFIED** on printed
233 and 240. The period-8 VGPR bank mapping is explicitly marked **inference** and is *not*
carried at source-reported confidence.

---

## 10. Unresolved questions

1. **Exact VGPR→bank formula.** The source enumerates V0–V3 and V8 only. V4–V7 unstated.
   A closed-form mapping is **not** source-supported.
2. Whether the source cache is per-wave or per-SIMD in *capacity* — the source says
   invalidation is *"per wave"* but does not state whether the 4 entries are per-wave or a
   shared structure. **Unresolved; affects whether occupancy dilutes reuse.**
3. Quantified cost of a source-cache **miss** (vs. the stated +1 cycle for a *port conflict*).
4. Whether "memory-write-hit" invalidation (§5.3.2) refers to VMEM return data writing a
   cached VGPR — plausible but **not stated**.
5. No PMC coverage family for GPR bank/port conflicts in the reviewed material (see §5).
6. §5.7.9.1 lists "**7** VA writes to SGPRs" in flight, while the §5.3.1.3 counter table gives
   `VA_SDST` max **15** and `VA_SSRC` max **7**. Which limit the prose refers to is ambiguous.

---

# BATCH 2 ADDITIONS (2026-09-09)

Sourced from SPG sections that were `NOT-REVIEWED` after Batch 1: **§1.5.1** (printed 20–22),
**§3.3.2.3** (printed 34–35), **§4.6.4** (printed 126–127) and **§4.6.8** (printed 134–136).
Nothing above this line was altered.

## 11. §1.5.1 — the RAM-level view of GPR banking (8 RAMs, not 4 banks)

§5.3.2 (published in §1 above) describes VGPRs in terms of **banks**. §1.5.1 describes the
same storage in terms of **RAMs**, and the two counts differ. Both are in the source.

> "VGPRs are physically stored in SRAMs that can **read and write one DWORD per work-item per
> clock cycle**. **The VGPRs are divided among 8 RAMS in a round-robin fashion**: RAM0 … RAM7 ←
> V0, V1, V2, V3, V4 …"
> — §1.5.1, printed 20–21 (physical 29–30)

> "**SGPRs are similar, but each RAM holds 2 consecutive SGPRs, and there are 8 RAMs**"
> — §1.5.1, printed 21 (physical 30)

| Storage | Structure | Index | Citation |
|---|---|---|---|
| VGPR | **8 RAMs**, round-robin, 1 DWORD/work-item/clock each | `V # 8` (round-robin over V0…V7) | §1.5.1, printed 20–21 |
| SGPR | **8 RAMs**, **2 consecutive SGPRs per RAM** | `(S >> 1) # 8` — **inferred**, see below | §1.5.1, printed 21 |

**The SGPR index formula above is an inference**, not a quote: the source states "each RAM
holds 2 consecutive SGPRs, and there are 8 RAMs", which implies a period-16 pattern, but the
source does not write the formula. Labelled `inferred`, consistent with the treatment of the
period-8 VGPR mapping in §1.2.

### 11.1 The worked bank-conflict example — the clearest statement in the document

> "Shader programmers need to be aware of this GPR banking because although **the hardware can
> issue one VALU instruction per cycle and it can only read each of these RAMs once per
> cycle**, so if the shader contains:
> `V_FMA_F32 V11 = V0 + V8 * V16`
> **All of the source operands are in the same RAM (0), and thus it takes 3 cycles to read the
> operands leading to significantly lower performance.** The hardware does FIFO up a few
> instructions and gathers input operands for multiple instructions at once, trying to get the
> optimal use of the VGPR rams, but **good code scheduling may improve performance**."
> — §1.5.1, printed 21 (physical 30). *("because although … so if" is verbatim.)*

| Fact | Value |
|---|---|
| Reads per RAM per cycle | **1** |
| Cost of 3 sources in the same RAM | **3 cycles** to read the operands |
| Stated effect | "significantly lower performance" |
| Mitigation in hardware | instruction FIFO + multi-instruction operand gathering |
| Mitigation in software | operand scheduling across RAMs |

**Consistency check against §1.2 (passes):** V0, V8 and V16 are congruent mod 8 (0, 0, 0), so
all three land in RAM0 under the round-robin rule. **The source's own example confirms the
period-8 mapping that §1.2 recorded as an inference.** The inference label on §1.2 is
therefore **upgraded to `cross-checked`** — two sections now agree.

### 11.2 Operand gathering and issue

> "When an instruction is issued (selected by the arbiter to be executed), **it is first sent
> to read operands from SGPRs and VGPRs (at the same time). These units both have input FIFOs
> and schedule reads of the GPR RAMs to optimize performance** — they look at all pending
> instructions and if possible find something for each GPR RAM to read. **The result of the
> reads are held on operand gathering stages until the oldest instruction has all of its
> operands at which point the instruction can be executed. Instructions execute in order
> within each instruction type (but not between types).**"
> — §1.5.1, printed 20 (physical 29)

**In-order-within-type is the reason a single bank-conflicted instruction stalls the ones
behind it**: operand gathering is out-of-order, but *execution* is in-order within a type.

### 11.3 Forwarding paths, with their latencies

> "**The scalar ALU can forward results from itself back into the SALU, providing a 2 cycle
> feedback path (1 NOP/waitstate) between dependent instructions. This can be longer than 2
> cycles for a handful of slower SALU instructions.** It can also **forward SALU results into
> VALU inputs with one waitstate.** These forwarded results **bypass the SGPR register file**."
>
> "The vector ALU **reads operands into a source cache**, allowing sources to be reused for
> multiple instructions. It can also **forward data from the output of the ALU back to inputs
> of future instructions, typically in 4 cycles.** ALU results are written back to the VGPR
> RAMs, and may also feed into the source cache and/or directly into [the next instruction]"
> — §1.5.1.2 "Data Forwarding and Caching", printed 22 (physical 31)

| Path | Latency | Bypasses |
|---|---|---|
| SALU → SALU | **2 cycles** (1 waitstate) | SGPR register file |
| SALU → VALU | **1 waitstate** | SGPR register file |
| VALU → VALU | **typically 4 cycles** | VGPR RAMs (also feeds source cache) |
| "handful of slower SALU instructions" | **> 2 cycles** | — |

The "handful of slower SALU instructions" is **named in Batch 2** by §4.4.8: the SALU **float**
ops, at **4 cycles**. See `mi400-scalar-pipeline` §1. **Two sections agree.**

---

## 12. §4.6.8 VOPD — the bank rules, with the 4-vs-8 bank reconciliation

This is the passage that reconciles the **4-bank** rule in §5.3.2 with the **8-RAM** structure
in §1.5.1. It is explicit, and it settles the question.

> "• Instructions **must not exceed the VGPR source-cache port limits**
>   ◦ **`SRCX0` and `SRCY0` must come from different VGPR banks (bank# = `SRC % 4`)**, or be
>     the same VGPR and same sized operand. **Same for `SRC1`.**
>   ◦ There are **4 VGPR banks (indexed by `SRC[1:0]`)**, and each bank has a cache
>     ▪ **MI400 actually has 8 banks (indexed by `SRC[2:0]`), and each bank has a cache, but to
>       keep software compatibility with the GFX product line, the rules are 4-bank based.**
>   ◦ **Each cache has 3 read ports: one dedicated to `SRC0`, one dedicated to `SRC1` and one
>     for `SRC2`**
>     ▪ **A cache can read all 3 of them at once, but it can't read two `SRC0`'s at once**
>       (or `SRC1`/`2`)."
> — §4.6.8, printed 134 (physical 143)

**Resolution of the 4-vs-8 question**: MI400 hardware has **8** banks (`SRC[2:0]`); the **ISA
rules** are written against **4** banks (`SRC % 4`) purely for GFX software compatibility. The
4-bank rule is therefore **conservative but not tight** on MI400 — a pair that conflicts under
the 4-bank rule may not actually conflict in MI400 hardware. **The source does not license
relying on that slack, and this pack does not.** Recorded as: *follow the 4-bank rule; the
hardware has 8.*

This also **confirms** §1.4's 3-read-port source-cache structure from a second section:
one port each for `SRC0`, `SRC1`, `SRC2`; all three simultaneously; **never two of the same
index**.

### 12.1 VOPD conflict → multi-cycle (the cost)

> "◦ **Dest VGPRs: one must be even and the other odd**
> ◦ **If the VOPD is multi-cycle, the `OPX` instruction must not overwrite sources of the `OPY`
>   instruction.**
>   ▪ **VOPD is multi-cycle if the `OPX` instruction is multicycle (in certain products):**
>     `fma_f64`, `add_f64`, `mul_f64`, `min_num_f64`, `max_num_f64` … only on certain chips.
>   ▪ **This rule also applies if the `OPX` and `OPY` cannot be executed in the same cycle due
>     to VGPR-read bank conflicts. Bank conflicts cause the instruction to be multi-cycled.**
>   ▪ **"bank conflict" includes `OPX` and `OPY` reading the same VGPR: the two opcodes read
>     the VGPR separately for each `OP*`.** (seems like we should improve this)"
> — §4.6.8, printed 135 (physical 144). *(The parenthetical aside is verbatim source text.)*

| Rule | Consequence |
|---|---|
| Dest VGPRs: one even, one odd | hard encoding requirement |
| `SRCX0` / `SRCY0` in the same bank (mod 4) | **bank conflict → VOPD becomes multi-cycle** |
| `OPX` and `OPY` reading the **same VGPR** | **also counts as a bank conflict** (each op reads it separately) |
| `OPX` is a multi-cycle F64 op (certain chips) | VOPD is multi-cycle |
| Multi-cycle VOPD | `OPX` **must not** overwrite `OPY`'s sources — **correctness**, not just perf |

**This is the sharpest bank-conflict cost statement in the document**: a VOPD bank conflict
does not merely add a cycle, it **converts the dual-issue instruction into a multi-cycle
instruction**, silently discarding the entire benefit of using VOPD. And the "same VGPR counts
as a conflict" clause is deeply counter-intuitive — reusing one VGPR across both halves of a
VOPD is *worse* than using two VGPRs in different banks.

> "VOPD instruction pairs **generate only a single exception if either or both raise an
> exception.**" — §4.6.8, printed 135

Also, per §4.6.8's preamble: VOPD "**is legal only for wave32. It is skipped for wave64**",
and each of the two ops "may use up to 2 VGPRs"; the pair may use "at most 2 SGPRs, or 1 SGPR
+ 1 literal, or share a literal", with "**`SCC` and `EXEC` as data count as one SGPR**".

**VOPD3** (§4.6.8.1, printed 136) is "similar to VOPD but has larger opcode fields, and has
**3 source operands** per [op]". Its bank rules are not restated separately in the reviewed
text; **no VOPD3-specific rule is claimed here.**

---

## 13. §4.6.4 — 16-bit VGPR packing keeps a thread in the same bank

> "16-bit VGPR-pairs are packed into 32-bit VGPRs: the 32-bit VGPR `V0` contains two 16-bit
> VGPRs: `V0.L` representing `V0[15:0]` and `V0.H` representing `V0[31:16]`. **This packing
> format places a given thread in the same bank regardless if it's 32 or 16 bit data, making
> conversions and mixed precision operations simple with no data movement across math units.**"
> — §4.6.4, printed 126 (physical 135)

> "**The packing shown below allows reading or writing in one cycle**:
> • 32 lanes of one 32-bit VGPR: `V0`
> • 64 lanes of one 16-bit VGPR: `V0.L`
> • 32 lanes of two 16-bit VGPRs (a pair, as used by packed math): `V0.L` and `V0.H`"
> — §4.6.4, printed 127 (physical 136)

**Bank-conflict consequence**: converting between 32-bit and 16-bit data **does not change an
operand's bank**. A mixed-precision sequence therefore inherits the *same* bank-conflict
pattern as its 32-bit equivalent — packing does not help and does not hurt.

**Addressing reach differs by encoding** (§4.6.4, printed 126):

| Encoding | 16-bit VGPR addressing | Reach |
|---|---|---|
| VOP1 / VOP2 / VOPC | `SRC/DST[6:0]` = 32-bit VGPR address, `SRC/DST[7]` = hi/lo half | **256** 16-bit VGPRs |
| VOP3 / VOP3P | `SRC/DST[7:0]` = 32-bit VGPR address, `OPSEL` = high/low | **512** 16-bit VGPRs |

**ECC interaction**: a VALU instruction writing only `V0.L` or only `V0.H` is a ≤16-bit write
and is therefore subject to the ECC half-rate rule (§10.1.6). See `mi400-ecc-reliability` §1.1.

---

## 14. §3.3.2.3 `VGPR_OFF` encoding matrix — **IMAGE-VERIFIED, ambiguity resolved**

This matrix was listed in `PENDING_VISUAL_REVIEW.md` with the note *"maps encoding→DST/SRC0/
SRC1/SRC2 with many blanks; **blanks vs. dashes are ambiguous in text**"* and was **not
published** in Phase 1.

**Resolution**: printed 35 (physical 44) was rendered at **300 dpi in three bands** and read
with image input. **Every non-populated cell contains an explicit `-` dash. There are no blank
cells anywhere in the matrix.** The ambiguity is fully resolved: a dash means *this encoding
has no operand of that role*, and there is no third "unconstrained" state to worry about.

The header is a 7-column, two-line construction — `VGPR_OFF ⇒` on the first header line with
`Encoding` beneath it in the same cell, then `DST`, `SRC0`, `SRC1`, `SRC2`, then a two-line
column `Not offset: VGPRs 0-255 only`, then `Notes`.

| Encoding | DST | SRC0 | SRC1 | SRC2 | Not offset: VGPRs 0-255 only | Notes |
|---|---|---|---|---|---|---|
| **VOP1** | `VDST` | `SRC0` | `-` | `-` | `-` | `-` |
| **VOP2** | `VDST` | `SRC0` | `SRC1` | `-` | `-` | `-` |
| **VOPC** | `-` | `SRC0` | `SRC1` | `-` | `-` | `-` |
| **VOP3, VOP3P** | `VDST` | `SRC0` | `SRC1` | `SRC2` | `-` | `-` |
| **VOPD** | `VDSTX` `VDSTY` | `SRC0X` `SRC0Y` | `VSRC1X` `VSRC1Y` | `-` | `-` | `-` |
| **VOPD3** | `VDSTX` `VDSTY` | `SRC0X` `SRC0Y` | `VSRC1X` `VSRC1Y` | `VSRC2X` `VSRC2Y` | `-` | `-` |
| **VDS** | `VDST` | `ADDR` | `DATA0` | `DATA1` | `-` | `-` |
| **VFLAT, VGLOBAL, VSCRATCH** | `VDST` | `ADDR` | `VSRC` | `-` | `-` | Also used for **Async Load to/from LDS** |
| **VBUFFER** | `VDATA` | `VADDR` | `-` | `-` | **`RSRC`** | `-` |
| **VIMAGE** | `VDATA` | `VADDR0` | `VADDR1` | `VADDR2` | **`VADDR3-4`** | Also used for **Tensor DMA** |

*(Cell contents verbatim. Multi-line cells are shown space-separated.)*

### 14.1 What the matrix actually means

The four `MODE` VGPR-MSB fields (`MODE.DST`, `.SRC0`, `.SRC1`, `.SRC2`) supply the upper bits
of the VGPR address. **This matrix says which operand of each encoding each MSB field is
applied to.** Rows are instruction encodings; the DST/SRC0/SRC1/SRC2 columns name the operand
that the correspondingly-named MSB field governs.

**Only two entries appear in the `Not offset: VGPRs 0-255 only` column**, and they are the
load-bearing rows:

| Entry | Meaning |
|---|---|
| `VBUFFER` → **`RSRC`** | The buffer resource operand is **never** VGPR-MSB-offset and must live in VGPRs 0–255. |
| `VIMAGE` → **`VADDR3-4`** | Address VGPRs 3 and 4 are **never** offset and must live in VGPRs 0–255. |

**`VIMAGE` is the Tensor DMA encoding** (the Notes cell says so explicitly). Therefore, for
TDM instructions, **`VADDR3-4` cannot be placed above VGPR255**. This is a hard placement
constraint on any kernel using >256 VGPRs together with TDM. Cross-linked into
`mi400-tdm-programming` and `mi400-occupancy-resources`.

Likewise `VFLAT`/`VGLOBAL`/`VSCRATCH` is annotated "**Also used for Async Load to/from LDS**"
— so async LDS copies follow the `VDST`/`ADDR`/`VSRC` mapping. See
`mi400-async-multicast-paths`.

### 14.2 The exception stated immediately below the matrix

> "**`V_WMMA_LD_SCALE` ignores VGPR-MSB and instead acts as if they were zero.**"
> — §3.3.2.3, printed 35 (physical 44), **IMAGE-VERIFIED**

`V_WMMA_LD_SCALE` scale operands are therefore **forced to VGPRs 0–255** regardless of
`MODE.*`. Combined with §4.6.12's SRC2-must-be-`0x100` requirement (see `mi400-wmma-hazards`
§4.4), scaled-WMMA has **two independent low-VGPR constraints**.

### 14.3 Supporting facts from the same section (IMAGE-VERIFIED, printed 34)

> "There are **8 MODE register bits** associated with each wave that are applied to vector
> instructions to supply the MSBits of the VGPR address: **`MODE . DST, SRC0, SRC1, SRC2`**"
>
> "These bits can be set with **`S_SET_VGPR_MSB`** (as well as `"S_SETREG_B32 MODE"`) and the
> updated bits apply to subsequent instructions."
>
> *"`"S_SETREG_B32 MODE"` incurs extra delay but `S_SET_VGPR_MSB` does not (similar to
> `S_ROUND_MODE`)."*  ← **rendered in grey/de-emphasised type in the source**
>
> "VGPR addresses are computed by taking the 8-bit logical VGPR address from the instruction
> (ISA), and appending the VGPR_MSBs from this instruction into the MSB position. **These bits
> are ignored for non-VGPR operands, but are applied to `V_MOVREL` operations.**"

| `MSB's[1:0]` | `SRC[8]` | `SRC[7:0]` | Meaning |
|---|---|---|---|
| ignored | 0 | `0..0xff` | Scalar Operands |
| `00` | 1 | `0..0xff` | `VGPR0..255` |
| `01` | 1 | `0..0xff` | `VGPR256..511` |
| `10` | 1 | `0..0xff` | `VGPR512..767` |
| `11` | 1 | `0..0xff` | `VGPR768..1023` |

**`S_SET_VGPR_MSB` is the cheap path; `S_SETREG_B32 MODE` "incurs extra delay".** The delay is
**not quantified** and none is invented. Use `S_SET_VGPR_MSB`.

Encoding, verbatim:
```
S_SET_VGPR_MSB    (SOPP)   immediate[7:0]
      {dst[1:0], src2[1:0], src1[1:0], src0[1:0]} = immediate[7:0]  // 4 sets of "MSBs"
  logicalVgprAddr[9:0] = { MSBs[1:0], ISA[7:0] }.
  This is the address of the first VGPR and sequential VGPRs may cross the 255/256 boundary.
  This logicalVgprAddress is used for out-of-range checking.
```

### 14.4 Non-standard operand mappings (printed 34–35, IMAGE-VERIFIED)

> - "**FMAAK**: uses `SRC0` and `SRC1` MSBs"
> - "**FMAMK**: uses `SRC0` and `SRC2` MSBs"
> - "**Accumulation versions of instructions (e.g. `V_FMAC`) use the DST MSB for both `VDST`
>   and `SRC2`**"
> - "**`V_LSHLREV`, `V_SUBREV`**: `SRC0` and `SRC1` apply to the operands **in the order in the
>   ISA (before "reversing")** — e.g. `V_LSHLREV_B32 V0(VDST), V1(SRC0), V2(SRC1) // V0 = V2 << V1`.
>   **DST applies to V0, SRC0 applies to V1, and SRC1 applies to V2.**"
> - "Accumulation instructions apply `DST` to both the destination and one of the source VGPRs"
> - "`S_SET_VGPR_MSB` directly sets **bits 9-10** of the VGPR address. When used with 16-bit
>   VGPR-addressing, this means the following range of 16-bit VGPRs can be accessed:
>   **`{ v0..v127.[lh], v256..v383.[lh] }`**"

**AMD-only notes** (rendered in an indented callout):
> - "**Does not work with Dynamic VGPR Allocation** (which is limited to 256 VGPRs per wave)"
> - "`SRC0/1/2` are applied in **program order** (the user does not need to change the order
>   for 'REV' ops)"

> **Internal inconsistency, recorded not resolved**: the prose says `S_SET_VGPR_MSB` "directly
> sets **bits 9-10** of the VGPR address", while the encoding block gives
> `logicalVgprAddr[9:0] = { MSBs[1:0], ISA[7:0] }` — i.e. bits **8-9**. Both are
> IMAGE-VERIFIED as printed. The 16-bit access range `{v0..v127.[lh], v256..v383.[lh]}`
> is consistent with a shift by one extra bit in the 16-bit addressing mode, which may explain
> the difference, but **the source does not say so**. **No bit position is adopted.**

### 14.5 Batch-2 visual-review status change

| Item | Phase 1 status | Batch 2 status |
|---|---|---|
| §3.3.2.3 `VGPR_OFF` matrix (printed 35) | **PENDING** — blanks vs dashes ambiguous, not published | **IMAGE-VERIFIED** — all cells dashes, published above |
| §3.3.2.3 MSB/`SRC[8]` table (printed 34) | not listed | **IMAGE-VERIFIED** |
| §3.3.2.2 out-of-range Case table (printed 33–34) | not listed | **IMAGE-VERIFIED** (cases 4–8 on printed 34) |
