---
{
  "id": "mi400-scalar-pipeline",
  "title": "MI400 Scalar Pipeline — SALU Timing, SMEM/KMcnt, Clauses, Prefetch and Time",
  "type": "hardware",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "salu",
    "smem",
    "kmcnt",
    "clause",
    "prefetch",
    "scalar-cache",
    "kcache",
    "timing",
    "waitstates",
    "realtime"
  ],
  "ip_blocks": [
    "SQ",
    "SQC",
    "SP"
  ],
  "sources": [
    "spg-mi400"
  ],
  "related": [
    "spg-performance-index",
    "mi400-instruction-throughput",
    "mi400-instruction-latency",
    "mi400-issue-arbitration",
    "mi400-dependency-counters",
    "mi400-technique-pmc-strategy",
    "mi400-corrections-ledger",
    "spg-mi400"
  ]
}
---

# MI400 Scalar Pipeline — SALU Timing, SMEM/KMcnt, Clauses, Prefetch and Time

Created in **Batch 2** from SPG sections that Batch 1 had marked `NOT-REVIEWED`:
**§4.4.4, §4.4.8, §4.5.1, §4.5.2, §4.5.3, §4.5.6, §3.4.13**.
It complements — and does not replace — `mi400-instruction-throughput` §2 (the §5.7.4
SALU/SMEM repeat-rate table) and `mi400-instruction-latency` (the §5.7.9 waitstate table).

**Confidence: `source-reported`.** All values are vendor statements. Sections outside
Chapter 5 do **not** inherit the §5 estimate hedge, but they are still not measurements.

---

## 1. SALU instruction execution times (§4.4.4, §4.4.8)

These are stated **per instruction, inside the opcode tables**, which is why Batch 1's
Chapter-5-centred pass missed them.

| Instruction class | Execution time | Citation |
|---|---|---|
| SALU integer / bit-wise / compare (default) | **2 cycles** | §4.4.8, printed 105 (physical 114) |
| `S_ADD_U64` | "This instruction takes **2 cycles** to execute." | §4.4.4 Table 41, printed 101 (physical 110) |
| `S_SUB_U64` | "This instruction takes **2 cycles** to execute." | §4.4.4 Table 41, printed 101 |
| `S_MUL_*` (64-bit form in Table 41) | "This instruction takes **5 cycles** to execute." | §4.4.4 Table 41, printed 101 |
| **SALU floating point** (`S_ADD_F32`, `S_FMAC_F32`, `S_CMP_*_F32`, `S_CVT_*`, …) | **4 cycles** | §4.4.8, printed 105 |

### 1.1 The SALU-float waitstate rule (verbatim)

> "These instructions have a **longer latency through the SALU than integer instructions:
> floating point ops take 4 cycles, while the other ops take 2 cycles.** This increases the
> number of waitstates needed between dependent SALU instructions when the first one is a
> float-type. **The SALU preserves instruction order and forwarding and stall as needed to
> preserve correct results.** `S_DELAY_ALU` can be used to insert additional delay between an
> SALU-float op and a dependent SALU op."
> — §4.4.8, printed **105** (physical **114**) — the section opens on printed 104
> (physical 113); this latency paragraph falls on the following page

Three separable facts, kept separate:

1. **Rate**: SALU float = 4 cycles, SALU other = 2 cycles.
2. **Correctness is guaranteed by hardware** — the SALU stalls as needed. A missing
   `S_DELAY_ALU` is a *performance* problem, not a correctness problem, for SALU→SALU.
3. `S_DELAY_ALU` is the software-scheduling lever.

This **corroborates and refines** the §1.5.1 statement that the SALU "can forward results
from itself back into the SALU, providing a 2 cycle feedback path (1 NOP/waitstate) between
dependent instructions. **This can be longer than 2 cycles for a handful of slower SALU
instructions.**" (printed 22 / physical 31). §4.4.8 names that "handful": the float ops, at
4 cycles. **Two sections agree; §4.4.8 supplies the number §1.5.1 withholds.**

### 1.2 What the SALU float set exists for

> "The SALU supports a set of floating point operations to **offload uniform value
> calculation from the VALU pipe**. … These scalar instructions produce identical results with
> their VALU counterparts but with some limitations: the scalar instructions **do not support
> operand modifiers.** The compiler can emulate such modifiers with additional instructions."
> — §4.4.8, printed 104

**Performance trade recorded as stated, not quantified**: moving a uniform float computation
off the VALU frees VALU issue slots, but costs 4 SALU cycles instead of 2 and may cost extra
instructions to emulate `abs`/`neg`/`omod`/`clamp`. The source gives no break-even point and
none is invented.

---

## 2. SMEM dependency counting — `KMcnt` increment arithmetic (§4.5.2)

**New, exact rule** not present in the Batch-1 `mi400-dependency-counters` page:

> - "`KMcnt` is incremented by **1** for every fetch of a **single DWORD**, or cache
>   invalidates."
> - "`KMcnt` is incremented by **2** for every fetch of **two or more DWORDs**."
> - "`KMcnt` is decremented by an **equal amount** when each instruction completes."
> — §4.5.2, printed 110 (physical 119)

| Operation | `KMcnt` delta |
|---|---|
| 1-DWORD scalar load | **+1** |
| ≥2-DWORD scalar load (up to `S_LOAD_B512` / 16 DWORDs) | **+2** |
| Scalar cache invalidate | **+1** |
| Completion | −(the same amount) |

**Occupancy consequence, stated conservatively**: `KMcnt` is **5 bits** (§3.1 Table 10,
printed 27–28 / physical 36–37 — see `mi400-dependency-counters`). Because a multi-DWORD load
costs **2**, the number of *outstanding multi-DWORD SMEM loads* a wave can have in flight is
bounded by half the counter range, not by the full range. **The source does not state this
consequence explicitly; it follows directly from the two stated facts and is labelled here as
`inferred` rather than `source-reported`.**

### 2.1 Why only `S_WAIT_KMCNT 0` is usable (verbatim)

> "Scalar memory loads **can return data out-of-order** from how they were issued; they can
> **return partial results at different times when the load crosses two cache lines.** …
> Because the instructions can return out-of-order, **the only sensible way to use this
> counter is to implement `S_WAIT_KMCNT 0`**; this imposes a wait for **all** data to return
> from previous SMEMs before continuing. **Cache invalidate instructions are not known to have
> completed until the shader waits for `KMcnt==0`.**"
> — §4.5.2, printed 110

**This is a hard scheduling constraint with a real cost.** Unlike `LOADcnt` (which reports
"read-done" *in order* even though data returns out of order — §2.4, printed 26), `KMcnt`
admits **no partial wait**. A single slow scalar load therefore serialises *every* pending
scalar load in the wave. Any pipelining strategy that relies on `S_WAIT_KMCNT N` for N > 0 is
**unsound on MI400**.

Cross-reference: this is the mechanism behind the §9.1 "Cache Invalidation Race" example
(printed 288), already published in `mi400-pattern-spg-stalls`.

---

## 3. Scalar memory clauses and groups (§4.5.3)

> "A **clause** is a sequence of instructions starting with `S_CLAUSE` and continuing for
> **2-63 instructions**. **Clauses lock the instruction arbiter onto this wave until the clause
> completes.**
> A **group** is a set of the same type of instruction that happen to occur in the code but
> are not necessarily executed as a clause. A group ends when a non-SMEM instruction is
> encountered. Scalar memory instructions are issued in groups. **The hardware does not
> enforce that a single wave executes an entire group before issuing instructions from another
> wave.**
> Group restrictions:
> • **`INV` must be in a group by itself and may not be in a clause**"
> — §4.5.3, printed 111 (physical 120)

| Construct | Arbiter effect | Length |
|---|---|---|
| **Clause** (`S_CLAUSE`) | **Locks the arbiter onto this wave** until complete | 2–63 instructions |
| **Group** (incidental) | **No** arbiter lock — other waves may interleave | ends at first non-SMEM instruction |

**Two-sided performance consequence, both sides stated by the source:**
- A clause improves scalar-cache locality (same wave's SMEMs issue back-to-back), **but**
- it **starves every other wave on that SIMD for up to 63 instructions**. On a
  latency-bound kernel that depends on multi-wave overlap, a long scalar clause is a
  self-inflicted occupancy stall.

The source states the mechanism and the 2–63 bound. It does **not** quantify the starvation
cost, and none is invented. This complements the §4.3.3 clause material already summarised in
`mi400-issue-arbitration`.

---

## 4. Scalar prefetch (§4.5.6, §4.5.1)

### 4.1 `MODE.SCALAR_PREFETCH_EN` and "prefetch on first wave"

> "These instructions are **skipped (treated as `S_NOP`) if `MODE.SCALAR_PREFETCH_EN == 0`**.
> This bit is initialized when waves are created. When shader **'prefetch on first wave'** is
> enabled for the dispatch, **the first wave using each shader program per WGP has this bit
> set to 1 and the others have it set to zero.** This is to **avoid every wave from issuing
> prefetch instructions when they would all prefetch the same data or instructions.** When
> this 'prefetch on first wave' feature is not used, every [wave] starts with
> `MODE.SCALAR_PREFETCH_EN=1`. Waves can simply turn this bit on/off with `S_SETREG`."
> — §4.5.6, printed 113 (physical 122). *("every starts" is verbatim — a missing word,
> preserved.)*

This is a **real, dispatch-level performance feature**: without it, N waves per WGP issue N
redundant prefetches of the same lines.

### 4.2 Prefetch front-end throughput

> "**The SQC I$ should be able to process 4 32-DWORD prefetch checks per cycle (1 per bank).**"
> — §4.5.6, printed 113

Note the hedged verb ("should be able to"), preserved. This is the only *rate* figure given
for the scalar prefetch path.

### 4.3 Prefetch length encoding

> "Prefetch Length: `SOFFSET` holds an SGPR/M0 (int) with the length, or set to NULL for zero,
> and `SDATA` carries a literal constant value (set to 0 to ignore). **The sum is 0-31
> (modulo 32 — upper bits dropped) representing a prefetch size of 1-32 chunks of 128 Bytes.**"
> — §4.5.6, printed 113

| Instruction | Address forcing | Length |
|---|---|---|
| `S_PREFETCH_DATA` | `& ~0x07f` → **128 B aligned** | 1–32 chunks × 128 B |
| `S_BUFFER_PREFETCH_DATA` | `& ~0x07f` | 1–32 **cacheline-pairs**, units of 128 B |
| `S_PREFETCH_DATA_PC_REL` | `& ~0x07f` | 1–32 chunks × 128 B |
| `S_PREFETCH_INST` | `& ~0x07f` | 1–32 chunks × 128 B |
| `S_PREFETCH_INST_PC_REL` | `& ~0x07f`, `SBASE` ignored | 1–32 chunks × 128 B |

Maximum prefetch reach: **32 × 128 B = 4096 B** per instruction.
The **modulo-32 wrap is a real footgun**: `SOFFSET + #SDATA == 32` encodes length 0, not 32.

### 4.4 Prefetch does **not** use `KMcnt` or `XCNT`

> "The shader can request that instructions or data be prefetched into the first-level cache
> via shader instructions. **These do not use `KMcnt`.**" — §4.5.6, printed 112
>
> "These instructions issue address translation cache **'probes'** … They do not return
> anything to the shader (**fire & forget**) including not returning any errors for page
> translations that are not found. **They do not use `KMcnt` (and not `Xcnt`).**"
> — §4.5.1, printed 109 (physical 118)

**Observability consequence**: there is **no wait instruction and no wave-visible counter**
that tells you a scalar prefetch has landed. This is structurally the same blind spot as the
TDM issue-to-XACK stage (see `mi400-tdm-sync` and `SEMANTIC_VERIFICATION.md` §V2a). Prefetch
effectiveness on MI400 is **not observable from inside the wave**.

### 4.5 Intent versus implementation — an explicit source admission

> "**The intent was** for prefetch ops to only probe the UTC-L0 (or up to UTC-L2) but not cause
> a page-table walk, and not report errors either to the wave or to the host (via UTC).
> **What hardware actually does is treat prefetches exactly like demand-fetches**: attempt to
> translate as far as needed (UTC doesn't know they're prefetches), and while errors are not
> sent back to the wave for a prefetch failure, **the UTC will inform the host of the
> translation and this will likely cause the process to be terminated.**"
> — §4.5.6, printed 112 (physical 121)

> "They also **do not 'xnack-retry'**." — §4.5.6, printed 112

**This is a correctness hazard, not just a performance note**: prefetching a speculatively
computed (possibly unmapped) scalar address can terminate the process. Registered in
`mi400-corrections-ledger` as **C19** (documented intent ≠ documented implementation).

### 4.6 Stepping-specific prefetch bug (MI450 **and** MI430)

> "**BUG in MI450 and MI430 in xnack-replay mode: Shaders must `s_wait_xcnt 0` before any
> `s_prefetch` (data and inst).**" — §4.5.6, printed 113 (physical 122)

| Chip | Applies | Condition | Required action |
|---|---|---|---|
| MI450 / XCD-ML | **yes** | xnack-replay mode | `s_wait_xcnt 0` before **every** `s_prefetch` |
| MI430 / XCD-HPC | **yes** | xnack-replay mode | `s_wait_xcnt 0` before **every** `s_prefetch` |

**Performance cost of the workaround**: `s_wait_xcnt 0` drains *all* outstanding
address translations for the wave (§4.3.7.2). Placing one before every prefetch **defeats a
large part of the prefetch's purpose** in xnack-replay mode. The source does not acknowledge
this trade-off; the observation follows from its own definition of `XCNT` and is labelled
`inferred`.

### 4.7 `SCALE_OFFSET` runs at half rate

> "…element sizes using the `SCALE_OFFSET` ISA bit. The `ScaleFactor` is determined by the
> instruction's data size. E.g. B8 = 1, B16 = 2, B96 = 12, etc. **This is supported only for
> simple loads, not `S_BUFFER_LOAD` nor prefetch ops.**"
> "**To meet timing in SQ and not incur much extra area, SQ.EX may perform this operation over
> 2 cycles (running these instructions at half rate) to perform the address multiply.**"
> — §4.5.1.1, printed 108–109 (physical 117–118)

| Feature | Cost |
|---|---|
| `SCALE_OFFSET` on a simple `S_LOAD` | **half rate** (2 cycles in SQ.EX) — hedged "**may**" |
| `SCALE_OFFSET` on `S_BUFFER_LOAD` or prefetch | **not supported** |

### 4.8 Cache-policy scope of prefetch

> "The cache reuse policies are controlled through the `SCOPE` and `TH` bits and **apply to
> data-prefetch, but not instruction prefetch.**" — §4.5.6, printed 113

See `mi400-cache-scope-temporal-hints`.

---

## 5. Reading time inside the shader (§3.4.13)

> "There are two methods for measuring time in the shader:
> • **'TIME'** — measure cycles in shader core clocks (**64 bit counter**)
> • **'REALTIME'** — measure time based on a fixed frequency, constantly running clock
>   (typically 100MHz), providing a 64-bit value."
> — §3.4.13, printed 49 (physical 58)

| Property | `TIME` | `REALTIME` |
|---|---|---|
| Read via | `S_GET_SHADER_CYCLES_U64` | `S_SENDMSG_RTN_B64 S[2:3] REALTIME` then `S_WAIT_KMcnt == 0` |
| Domain | shader core clock | fixed-frequency clock generator |
| Nominal width | 64-bit | 64-bit |
| **Actual width** | "really **60 bits**" | "really only **56 bits** in RLC" |
| Stops when chip idle | yes (core clock) | **no** |
| Valid across SIMDs | **NO** | **yes** |
| Read cost | "**typical latency of around 8 cycles**" through the SALU | uses `S_SENDMSG` ⇒ `KMcnt` |
| Frequency | shader clock | "typically **27 MHz** in discrete GPUs and **100 MHz** in APUs" |

### 5.1 The two hard constraints on in-shader timing

> "**This counter is not synchronized across different SIMDs and should only be used to
> measure time-delta within one wave.** Reading the counter is handled through the SALU which
> has a **typical latency of around 8 cycles**." — §3.4.13, printed 49

1. **`TIME` deltas are only valid within one wave.** Cross-wave or cross-SIMD timing built on
   `S_GET_SHADER_CYCLES_U64` is **invalid**. Use `REALTIME` for that.
2. **The ~8-cycle read latency is a floor on measurement granularity.** Timing a region
   shorter than the read cost measures the instrument, not the region.

### 5.2 A source-internal inconsistency on `REALTIME` frequency

§3.4.13 opens with "**typically 100MHz**" and then states "The realtime clock frequency is
**typically 27MHz in discrete GPUs and 100MHz in APUs**". For a discrete MI400 part the two
statements disagree. Logged as **C20** in `mi400-corrections-ledger`.
**No frequency value is adopted; wall-clock conversion of `REALTIME` deltas is unsafe from
this source alone.**

### 5.3 `TIME` is not a PMC

`S_GET_SHADER_CYCLES_U64` and `REALTIME` are **shader-readable clocks**, not Perfmon events.
**No PMC binding is derived from either.** They are, however, the only *in-kernel* timing
primitives the SPG documents, and are therefore the natural instrument for the controlled
experiments in `mi400-pattern-spg-stalls`.

---

## 6. Provenance

| Field | Value |
|---|---|
| Source page | `spg-mi400` |
| Sections | §3.4.13 (49) · §4.4.4 (101) · §4.4.8 (104) · §4.5.1 (107–109) · §4.5.2 (110) · §4.5.3 (111) · §4.5.6 (112–113) |
| Physical pages | 58 · 110 · 113 · 116–118 · 119 · 120 · 121–122 |
| Confidence | `source-reported`, except items explicitly labelled `inferred` in §2 and §4.6 |
| Visual verification | **not image-verified** — all content above is prose or 3-column opcode tables whose column association is unambiguous in the linearized text. **No merged-cell table is transcribed on this page.** |
| Measurement claims | **none** |
| PMC bindings derived | **none** |
