---
{
  "id": "mi400-technique-pmc-strategy",
  "title": "Technique: Rotating PMC Collection Strategy and TDM Performance Diagnosis Order",
  "type": "technique",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "technique",
    "pmc",
    "profiling",
    "rotating",
    "pass",
    "strategy",
    "tdm",
    "diagnosis",
    "order",
    "collection-design",
    "ratio-design",
    "window"
  ],
  "ip_blocks": [
    "CPC",
    "SPI",
    "SQG",
    "SQ",
    "GL0",
    "UTCL0",
    "UTCL1",
    "GL1A",
    "GL1C",
    "GLARBA",
    "GLARBC",
    "GL2A",
    "GL2C",
    "EA"
  ],
  "sources": [
    "perfmon-mi400",
    "spg-mi400"
  ],
  "related": [
    "mi400-pmc-records",
    "mi400-tdm-sync",
    "mi400-tdm-programming",
    "mi400-pattern-occupancy",
    "mi400-pattern-lds-conflicts",
    "mi400-pattern-gl1-hotspots",
    "mi400-pattern-return-backpressure",
    "mi400-pattern-translation",
    "mi400-pattern-gl2-hbm-remote",
    "mi400-pattern-multicast",
    "spg-performance-index",
    "mi400-dependency-counters",
    "mi400-pattern-spg-stalls",
    "mi400-occupancy-resources",
    "mi400-ecc-reliability",
    "mi400-wmma-hazards",
    "mi400-cache-scope-temporal-hints",
    "mi400-scalar-pipeline",
    "mi400-corrections-ledger",
    "mi400-attribution-rules",
    "mi400-trace-att-sqtt",
    "matrix-efficiency-metrics"
  ]
}
---

# Technique: Rotating PMC Collection Strategy and TDM Performance Diagnosis Order

## What the SPG Says About Profiling Hardware — ADDED 2026-09-09 (task `spg-performance-opus`)

SPG Chapter 8 (printed 287 / physical 296) was read in full in this pass. It is the SPG's own
statement about profiling hardware, and it **bounds what this pack can ever bind from the SPG**.

> **The SPG is NOT a PMC-binding source.** Verbatim: *"The full list of performance counters is
> in `//gfxip/gfx12/doc/architecture/subsystem/SH/GFX12_SH_perfcounter_users_guide.docx`"* —
> a document **not** among the available sources. Thread trace is likewise deferred to
> `GFX12_threadtrace_users_guide.docx`.
>
> **This is positive evidence that the SPG cannot supply event names or selectors. It is NOT
> evidence that named events do not exist.** All 13 blocks / 74 coverage records therefore
> remain `binding_status: unbound`.

Architectural facts the SPG *does* supply:

| Fact | Detail |
|------|--------|
| Counter scope | *"**Every WGP has its own set of performance counters** that count events within that WGP."* |
| **Counter windowing** | *"Each wave is tagged as contributing to performance counters or not by SPI (`PERF_EN` bit). This feature is referred to as '**performance counter windowing**'."* |
| Per-wave opt-out | `S_SETREG MODE.disable_perf`, initialized from `SPI_SHADER_PGM_RSRC1.disable_perf` at wave create. **⚠ C8**: the source says *"When `disable_perf==0`, no wave-specific events are counted"*, which reads **inverted** for a field named *disable*. Preserved, not corrected. |
| **Stochastic performance sampling** | Picks **one wave on each SIMD** at a programmable interval (by cycles **or** instructions issued), redirects it to the trap handler, and records the wave's **PC**, the **instruction type it was trying to issue** or whether it was **waiting on a dependency**, and **why it did not issue** (no instructions / waiting on a dependency / other wave issued / execution unit stalled). |
| **Thread trace** | Logs wave start/end and instruction execution. *"Due to the large I/O bandwidth … **only a single WGP (per SE) can have tracing enabled at one time**. Wave start and end events are recorded for all waves on all WGP's, but **instruction execution is limited to a single WGP**."* |
| **Latency monitoring** (§8.1) | Two counters — a count of waves entering a monitored region, and a **level-count** incremented on entry and decremented on exit whose **sum over time** the counter reports ⇒ average latency = level-sum / wave-count. Driven by `S_INCPERFLEVEL` / `S_DECPERFLEVEL` (spelled `S_INCPERFLVL`/`S_DECPERFLVL` in §5.1 — **C7**). |

**Strategy implications:**

1. **Stochastic sampling is the ideal instrument** for the issue/stall questions in
   `mi400-issue-arbitration` and `mi400-pattern-spg-stalls` — it directly answers *"why did this
   wave not issue?"*, which no coverage family in this pack does. **No binding, event name or
   enable sequence is available**, so it **cannot be planned as a pass**.
2. **Thread trace is single-WGP-per-SE for instruction detail** — a rotating strategy over WGPs
   would be required, and per-WGP results are **not** aggregatable into a device-wide figure.
3. **`S_INCPERFLEVEL`/`S_DECPERFLEVEL` latency monitoring is shader-driven**, not host-driven —
   it requires kernel modification, unlike the coverage families in `mi400-pmc-records`.
4. **Counter windowing (`PERF_EN` / `MODE.disable_perf`) means a collected count may exclude
   waves by design.** Any figure derived from these families must state whether windowing was
   active; otherwise a low count is ambiguous between "did not happen" and "was not counted".

> **No PMC binding was created or modified in this pass.** No selector or event name was derived
> from any ISA mnemonic or from any dependency/completion counter name in the SPG
> (`TENSORcnt`, `ASYNCcnt`, `LOADcnt`, `XCNT`, `VA_VDST`, `VM_VSRC`, `SA_SDST`, …).
> Those are **wave-private architectural counters**, not Perfmon registers —
> see `mi400-dependency-counters` §0.

### D165 measured status (2026-10-08)

This historical source/extraction pass created no catalog binding; later E8/E12/E13 selected hardware events were measured independently. See [measured validation](mi450-pmc-measured-validation.md) for exact code/SO/CO/shape/host/epoch and hashes. Raw SQ levels need a validated integration route; GL1/GLARB/EA fields already described as cycles-in-flight must not be double-integrated. Same-pass complete target sets, nonzero denominators, known work and matched correctness are required before formulas. Physical ROW/channel/instance coordinates are not established from VA stride or workgroup wave parity. Scope-zero is not proof of absent capability or successful optimization; own A/A is descriptive, not a portable5% CI.

### Coverage gaps confirmed by this historical pass

No coverage family in the reviewed material observes:
**GPR bank / source-cache port conflicts** · **barrier latency or arrival skew** ·
**LDS atomic-unit occupancy** (distinct from bank conflicts) ·
**VMEM coalescing probe count** (the 4-probe rule, §5.7.7.2) · **waitstate counts** directly.
**These are gaps in the reviewed extraction, not proof that such events do not exist.**
**No record was fabricated for any of them.**

## Counter Register Budget (Perfmon P11)

| Block | Registers | |
|-------|-----------|----|
| CPC | 2 | |
| SPI | 6 | |
| SQG | 8 | |
| SQ | 8 | |
| GL0/UTCL0 (combined) | 8 | Includes LDS, GL0, UTCL0, Addresser/DMA |
| GL1A | 4 | New in MI430 |
| GL1C | 4 | New in MI430 — 4 TOTAL, not 4 unicast + 4 multicast |
| GLARBA | 4 | New in MI430 |
| GLARBC | 4 | New in MI430 |
| GL2A | 4 | |
| GL2C | 4 | |
| EA | 2 | |
| UTCL1 | not stated in spec Table 1 | Old tooling/planning value4 is not established by the cited Table1; validate a target pass separately. |

All IP blocks can be profiled simultaneously. Each register can be programmed to count different events. Counter-register counts limit simultaneously selected events within that block.

## Rotating PMC Passes

Since counter budgets are limited per block and some blocks share registers (GL0/UTCL0), a rotating pass strategy collects complementary data across multiple kernel invocations:

### Pass A — Dispatch and Compute
**Blocks**: CPC (2), SPI (6), SQG (8), SQ (8)  
**Collect**:
- CPC: workgroup dispatch, CPC-SPI interface stalls
- SPI: occupancy pressure (% waveslot full, % VGPR, % LDS full, % barrier, % bulky, % temp, % tg_limit, % wave_limit), per-pipe/queue occupancy, WG commit latency
- SQG: instruction mix (SALU, VALU, LDS, VMEM, branch), wave life (dependency wait, issue wait, exec, divergence, occupancy)
- SQ: IPC, active WGPs, FLOP/IOP, SP↔GL0 bus utilization, issue stalls (SALU, VALU, SMEM, VMEM, LDS, I$/k$, VMEM Arb)
**Primary question**: Is the kernel residency/compute limited?

### Pass B — Local Data and TDM
**Blocks**: SQ (8), GL0/UTCL0 (8), UTCL1 (4)  
**Collect**:
- SQ: VMEM load/store latency, I$/scalar cache hit/miss/stall
- GL0/UTCL0: Addresser tensor instruction count, Async BW (TDM, Copy), LDS BW/bank conflict/segment conflict/latency, GL0 hit/miss/capacity stall/LFIFO stall, GL0↔GL1 BW/stall/latency, UTCL0 hit/miss/latency
- UTCL1: UTCL0↔UTCL1 requests, latency, responses
**Primary question**: Did TDM issue; is LDS or translation the problem?

### Pass C — Request and Return
**Blocks**: GL1A (4), GL1C (4), GLARBA (4), GLARBC (4)  
**Collect**:
- GL1A: arbiter utilization, latency, stalls
- GL1C: unicast tracker utilization/BW/out-of-buffer, multicast transaction/BW/timeout/late arrival/early exit
- GLARBA: request arbitration, per-port/channel request and stall counts, in-flight levels; byte-sized request fields are in GLARBC, not a GLARBA byte counter.
- GLARBC: GLARB↔GL2 interface BW, request latency, interface stalls
**Primary question**: Is request tracking or return/arb contention limiting?

### Pass D — Cache and Fabric
**Blocks**: GL2A (4), GL2C (4), EA (2)  
**Collect**:
- GL2A: arbitration utilization, latency, stalls
- GL2C: utilization, hit/miss, R/W/A BW, pipeline stall/triage, WB/invalidate, GL2↔EA transaction/BW, DRAM BW, IO/GMI/DRAM stall
- EA: request breakdown, EA–DF requests/stalls, EA–DF BW per target (HBM, Host, PCIe, Remote)
**Primary question**: Is it GL2 channel, HBM, fabric, or wrong target placement?

## TDM Performance Diagnosis Order

When diagnosing TDM kernel performance, follow this ordered sequence:

### Step 1: SPI — Occupancy and Residency
- Active WGPs, occupancy pressure (% LDS full, % VGPR, % wave_limit)
- WG commit latency and count
- **Ensure staging did not kill residency.** If occupancy is low, no amount of memory optimization helps.

### Step 2: Addresser/DMA + SQ — Verify Traffic Issued
- Addresser tensor instruction count, Async BW (TDM, Copy)
- SQ: VMEM issue stall, IPC
- **Verify TDM/async traffic is actually issued.** If TDM ops are not issuing, check SQ VMEM arb stall and TENSOR_SIMD_CNT limits.

### Step 3: LDS — Destination Layout
- LDS bandwidth, bank conflict, segment conflict, latency
- **If TDM completed but consumer is slow, inspect LDS conflicts and layout.** Change D# padding, LDS pitch, consumer access/swizzle — not HBM pitch alone.

### Step 4: GL1/GLARB — Request Path
- GL1A arb latency/stall, GL1C out-of-buffer, GL1↔GLARB interface stall
- GL1 multicast timeout/late arrival (if using cluster multicast)
- **Identify request tracking or return/arb contention.**

### Step 5: GL2/EA — Cache and Target
- GL2C hit/miss, pipeline stall/triage
- GL2A arbitration stall
- EA target BW (HBM vs. remote)
- IO/GMI/DRAM stall breakdown
- **Distinguish GL2 cache bottleneck, DRAM/HBM saturation, fabric route, and target type.**

### Step 6: Wave Wait — Measure Actual Impact
- SQ: wave dependency wait, `S_WAIT_TENSORCNT` / `S_WAIT_ASYNCCNT` wait cycles
- **Measure real pipeline wait after lower-level observations.** This confirms whether the identified bottleneck actually delays wave execution.

## Caveats

- **All PMC event selectors in this pack are unbound**: No rocprof event names or selector encodings are provided by the Perfmon deck. Actual event binding requires the MI400 perfmon event list / register spec.
- **Counter budget is per-instance**: 8 SQ counters × 4 SIMD × 256 WGP = 8192 total SQ counter registers. Physical-instance multiplication must account for profiling topology.
- **GL0/UTCL0 sharing**: 8 registers must cover LDS, GL0 cache, UTCL0, Addresser/DMA, Shader↔GL0 bus, and GL0↔GL1 interface. Trade-offs required within this block.
- **Image-only slides**: P16, P18, P19, P20, P22, P23, P25, P26 contain event tables visible in original PPTX but not in extracted text.

---

# BATCH 2 ADDITIONS (2026-09-09) — observability findings, still zero bindings

From SPG **§3.4.2**, **§3.4.3**, **§3.4.10**, **§3.4.12**, **§3.5.2**, **§4.2.1**, **§4.2.2**,
**§4.6.12** and **Chapter 10** — all `NOT-REVIEWED` after Batch 1.

> **Standing guard, restated.** Nothing below binds a PMC. **No event name, no selector, no
> block assignment and no profiler configuration is produced.** All 13 blocks / 74 records
> remain `binding_status: unbound`, with `event_name`, `selector`, `raw_units` and
> `aggregation_scope` = `null`. Items below are **mode bits, wave-state bits and documented
> counter *behaviours***, not events.

## A. The `DISABLE_PERF` polarity is now settled (C8 RESOLVED)

Batch 1 flagged §8's sentence *"When `disable_perf==0`, no wave-specific events are counted for
this wave"* (printed 287) as reading **inverted**. Three register definitions read in Batch 2
settle it:

| Locator | Statement |
|---|---|
| §3.4.3 MODE, bit 27, printed 40 | "`DISABLE_PERF` — **1 = temporarily disable performance counting for this wave.**" |
| §3.4.2 `STATE_PRIV`, bit 19, printed 39 | "**Performance counters are enabled for this wave**" (`PERF_EN`) |
| §3.5.2 Table 17, printed 50–51 | `DISABLE_PERF` initialised "from SPI register: **`SPI_SHADER_PGM_RSRC1.disable_perf`**"; `PERF_EN` initialised "From **performance counter enable register**" |

**Adopted: `DISABLE_PERF == 1` ⇒ counting OFF; `DISABLE_PERF == 0` ⇒ counting ON.** §8's
sentence is inverted. Tracked as **C8 = RESOLVED** in `mi400-corrections-ledger` §36.

**Operational consequence**: per-wave counter masking exists and is driven from an SPI register
at wave launch, plus a shader-writable MODE bit (`S_SETREG`). Any measurement that assumes *all*
waves are counted must confirm `disable_perf == 0` in `SPI_SHADER_PGM_RSRC1`. **This is a
configuration caveat, not a binding.**

## B. A documented way to silently break a counter

> "`SCALAR_PREFETCH_EN` 24 — 1 = enable scalar prefetch instructions (both instruction & data);
> 0 = ignore them (`S_NOP`). **Setting this bit to 1 may cause SMEM LEVEL perf-counters to not
> function correctly (not return to zero).**"
> — §3.4.3 MODE register, printed 40 (physical 49)

**This is the only statement in the SPG that names a specific counter family and a specific
condition under which it misreports.** "SMEM LEVEL perf-counters" is a **family description,
not an event name** — no binding is created.

**Diagnostic rule added**: when interpreting any SMEM-level occupancy/level counter, check
`MODE.SCALAR_PREFETCH_EN`. If scalar prefetch is enabled (which is the default unless
"prefetch on first wave" is configured — see `mi400-scalar-pipeline` §4.1), **the counter may
not return to zero and its value may be unusable.** This is a *known-bad measurement
configuration*, and it would be invisible without this sentence.

## C. The stochastic performance snapshot — structure, still unbound

§3.4.10 (printed 43–46) exposes wave-readable snapshot registers, and §3.4.12 (printed 47–48)
the trap that produces them:

| Register / bit | Description (verbatim) |
|---|---|
| `PERF_SNAPSHOT_DATA` | "Data captured during performance snapshot" |
| `PERF_SNAPSHOT_DATA1` | "Data captured during performance snapshot" |
| `PERF_SNAPSHOT_DATA2` | "Data captured during performance snapshot" |
| `PERF_SNAPSHOT_PC_LO` | "`PC[31:0]` of performance snapshot" |
| `PERF_SNAPSHOT_PC_HI` | "`PC[39:32]` of performance snapshot" |
| `TRAP_CTRL` bit 10 | "Trap handler has been called due to a **stochastic performance snapshot**" |

Snapshot payload fields (verbatim from §3.4.10):

> "1 — **1: wave issued an instruction on the cycle it was snapshot; 0 = did not issue.**"
> `INST_TYPE` …
> "3 — **did not win arbitration vs. other waves**"
> "16:9 — **SIMD issued an instruction of these types during the snapshot cycle**"
> "24:17 — **SIMD was stalled from issuing an instruction of these types during the snapshot
> cycle** — Same as above, +11." (the issued-type list includes "Vector ALU DPMACC";
> the paired heading reads "Issued Stalled")

**What this is**: a PC-sampling mechanism that records, per sampled wave, **whether it issued**,
**what type it attempted**, and — critically — **why it did not issue**, including the explicit
reason *"did not win arbitration vs. other waves"*. That is precisely the observable this pack
has repeatedly recorded as **missing** (see `mi400-issue-arbitration` unresolved question 5 and
the confirmed-gap list below).

**What this is NOT**: a binding. §3.4.10 gives **bit positions inside wave-readable snapshot
registers**, reachable only through `S_GETREG_B32` **and a trap handler**. It gives:
- **no** enable sequence,
- **no** sampling-interval register,
- **no** Perfmon event name or selector,
- **no** host-side collection path.

It also defers explicitly: *"See `//gfxip/gfx12/doc/architecture/subsystem/SH/GFX12_SH_perfcounter_users_guide.docx`"*
— **not among the available sources**.

**Therefore**: the stochastic sampler remains **unplannable as a PMC pass**, exactly as Batch 1
concluded. What Batch 2 adds is that its *payload structure is now known*, which is useful for
deciding whether pursuing the missing document is worthwhile. **No record was added to
`pmc.json` and no count was inflated.**

> Also from §3.4.12: *"a shader may set this bit to 1 to cause a save-context trap, and **due to
> hardware latency the shader may execute a few additional instructions before taking the
> trap**."* — a **sampling-skid** caveat for any PC-based attribution. The skid is **not
> quantified** ("a few").

## D. Counters and thread trace disagree on instruction count

> "…two separate instructions. **Hardware hides this fact from software** … **Hardware will
> performance-count this as one instruction (simply not count the `LD_SCALE`) although
> thread-trace will record LD-Scale as a unique INST**"
> — §4.6.12, printed ~159 (physical ~168)

**Explicit, source-stated divergence between counter-derived and trace-derived instruction
counts** for scaled WMMA: they differ by exactly the number of `V_WMMA_LD_SCALE`s. Any IPC or
instruction-mix figure must state which instrument produced it. See `mi400-wmma-hazards` §4.3.

## E. In-shader timing primitives (the instrument for controlled experiments)

§3.4.13 (printed 49) documents `S_GET_SHADER_CYCLES_U64` (**shader-clock**, ~**8-cycle** SALU
read latency, **valid only within one wave**) and `REALTIME` via `S_SENDMSG_RTN_B64`
(**fixed-frequency**, valid across SIMDs). Full detail and the C20 frequency conflict are in
`mi400-scalar-pipeline` §5.

**These are shader-readable clocks, not PMCs**, but they are the only *in-kernel* timing
instruments the SPG documents, and therefore the natural basis for the controlled experiments
in `mi400-pattern-spg-stalls`. **The ~8-cycle read latency is a floor on measurement
granularity.**

## F. Confirmed coverage gaps added in Batch 2 (no records fabricated)

| Gap | Evidence that it is a gap |
|---|---|
| Prefetch **dropped on UTC-L0 miss** | §4.2.1: the drop is "**silently dropped with no errors reported to the wave or host**" |
| **NV → non-NV cache-line demotion** | §4.2.2 describes the demotion and names no observable |
| **Scope-forced forwarding** (ISA.scope > cache scope) | §4.2.1 describes the decision and names no observable |
| **Scalar prefetch completion** | §4.5.1/§4.5.6: prefetch uses neither `KMcnt` nor `XCNT` — no wave-visible signal at all |
| **ECC `V_MOV_PRSV_B32` insertion** | Ch. 10 describes the inserted instruction; says nothing about whether it is counted |
| **ECC poison events** | Ch. 10 gives wave-state bits (`FATAL_HALT`, `POISON_ERR`) and an RLC signal — **no counter** |
| **`SCALE_OFFSET` half-rate SMEM** | §4.5.1 states the half-rate behaviour; names no observable |
| **VOPD bank-conflict multi-cycling** | §4.6.8 states the effect; names no observable |

**Every one of these was left as a gap. Nothing was invented to fill any of them.**

## G. ECC is a reliability path, not a counter family

Chapter 10's `POISON_ERR` / `FATAL_HALT` / FUE / RLC signalling is **RAS**, not Perfmon. See
`mi400-ecc-reliability` §3.3 for the explicit refusal table. **No ECC event was added to
`pmc.json`.** The one *performance* fact from Chapter 10 — VALU **half rate** for ≤16-bit
writes on ECC silicon — is a rate statement about the VALU, **not** a counter.

## H. PMC record audit (Batch 2)

A read-only audit of all 74 records was run (`tasks/spg-performance-opus/pmc_audit.py`),
covering the 10 records supplemented in Batch 1 plus global checks. Result: **13 blocks,
74 counters, 74 unbound, 0 bound, 0 derived metrics.** One issue was found and corrected
(a `normalization` value on 15 unbound records that stated the *desired metric's*
normalization; it now carries an explicit `normalization_status` qualifier, and **no value was
deleted**). Full report: `tasks/spg-performance-opus/PMC_AUDIT.md`.

# COLLECTION DESIGN GUIDANCE

Design the group **before** the run. Most unanswerable questions in PMC analysis
are group-design failures, not hardware limitations.

## Ratio Design Principles

- Numerator and denominator must be: **same group** (same rocprof pass), **same
  block**, **same scope**.
- When measuring **compute efficiency**: pair instruction-cycle counters with a
  cycle-domain denominator in the same group.
- When measuring **memory efficiency**: pair bandwidth counters with a
  cycle-domain denominator in the same group.
- When measuring **stall composition**: pair stall counters with a busy-cycle
  denominator in the same group.

If the denominator is absent, the percentage is an insufficient-evidence output
and the missing event name and block must be stated — see
`mi400-attribution-rules` §6.4.

## Window Awareness

- **The PMC counting window is larger than the dispatch duration.** Free-running
  counters count idle periods between dispatches.
- Therefore **any fraction derived from PMC counters is a DILUTED lower bound of
  the kernel-internal ratio**, not an exact measurement. Say "lower bound", not
  "the kernel spends X %".
- Use an instruction trace, or shader-side perf-level markers, to bound the
  active kernel window when exact windowing matters. See `mi400-trace-att-sqtt`
  and section E above (in-shader timing primitives).

## Minimum Viable Group Design

- One group should contain: **at least one cycle-domain denominator** + the
  events of interest.
- Include a **positive control** — an event in the same block expected to be
  non-zero — so that a zero reading is interpretable
  (`mi400-attribution-rules` §6.1).
- **Before collecting**: verify every event exists in the counter catalog for the
  target gfx target and stepping.
- **Do not spend two select registers on aliased selectors.** Check for
  bit-identical pairs first (`mi400-pmc-records`, "Aliased selectors").
- **Archive**, alongside the counter output: the `rocprof` / `pmc_line`
  configuration, the ROCm and driver versions, the GPU device ID, the binary
  hash, and the dispatch parameters. Without the profiler configuration, slot
  adjacency cannot be verified and `programming-verified` can never move to
  `true`.

## Cross-links
- PMC records (per-IP detail): see `mi400-pmc-records`
- Each pattern page maps PMC passes to specific symptoms
- TDM sync (counter semantics): see `mi400-tdm-sync`
- ECC observability (reliability ≠ PMC): see `mi400-ecc-reliability`
- Scalar-path timing and prefetch observability: see `mi400-scalar-pipeline`
- Cache scope / NV observability gaps: see `mi400-cache-scope-temporal-hints`
- Counter-vs-trace divergence: see `mi400-wmma-hazards`