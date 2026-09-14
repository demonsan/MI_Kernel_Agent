---
{
  "id": "mi400-memory-ordering-barriers",
  "title": "Memory Ordering, Barriers and Producer-Consumer Correctness",
  "type": "technique",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "memory-ordering",
    "barrier",
    "named-barrier",
    "cluster-barrier",
    "split-barrier",
    "fence",
    "producer-consumer",
    "ring-buffer",
    "scope",
    "flat",
    "ordering"
  ],
  "ip_blocks": [
    "SQ",
    "LDS",
    "TDM",
    "GL2",
    "SPI"
  ],
  "sources": [
    "spg-mi400"
  ],
  "related": [
    "spg-performance-index",
    "mi400-dependency-counters",
    "mi400-async-multicast-paths",
    "mi400-tdm-sync",
    "mi400-occupancy-resources",
    "mi400-instruction-latency",
    "mi400-pattern-spg-stalls",
    "mi400-corrections-ledger"
  ]
}
---

# Memory Ordering, Barriers and Producer-Consumer Correctness

## Subject and IPs

The MI400 memory ordering model, the barrier hierarchy, and what is actually required before a
consumer may read producer data or a ring-buffer slot may be reused.
**IPs**: SQ (wave controller, barrier state), LDS, TDM, GL2 (store commit scope), SPI (barrier allocation).

Primary sections: **§2.4 printed 25–26 (physical 34–35)**, **§4.3.6 printed 75–79
(physical 84–88)**, §4.3.7.2 printed 86–90, §5.7.9 printed 240.

---

## 1. The ordering model in one rule (SOURCE FACT)

§2.4, printed 25 (physical 34), verbatim:

> *"A wave may issue multiple VMEM operations of different types before any complete.
> **VMEM operations are processed in-order within a type, but completely out of order between
> types.**"*

The source's own enumeration of **types**:

| # | VMEM type |
|---|-----------|
| 1 | LDS |
| 2 | Load (global, scratch, flat, buffer) |
| 3 | Store (global, scratch, flat, buffer) |
| 4 | **Tensor DMA** — *"loads and stores are kept in order with each other"* |
| 5 | **Async load** |
| 6 | **Async store** |
| 7 | **Multi-cast cluster loads** |

> *"Navi4 no longer supports ordering modes or the `SPI_PGM_RSRC*.MEM_ORDERED` field."*
> — §2.4, printed 25. **There is no global program-order memory mode to fall back on.**

### 1.1 Same-wave guarantees (SOURCE FACT)

> *"Within a wave, consecutive loads and stores are executed **in-order of issue** but the
> **return-data and instruction-done decrements can return out-of-order**. The shader should
> use the corresponding op-type done-counter (e.g. `LOADcnt`) to ensure completion."*
>
> *"**Loads may return data to VGPRs out of order** with other loads from that wave **but
> reports 'read-done' (decrement `LOADcnt`) in-order**. This may be important if there are
> multiple loads outstanding returning to the same VGPR. **That is not a safe operation unless
> each load has a non-overlapping EXEC mask.**"* — §2.4, printed 26

**⇒ Two distinct orderings must be kept separate:**
- **counter-decrement order** — in-order within a type (this is what `S_WAIT_*CNT <N>` relies on)
- **data-landing order** — may be out of order (this is what causes WAW corruption)

A partial wait (`S_WAIT_LOADCNT 1`) is valid *because* decrements are in-order. It does **not**
mean the later load's data has not already landed.

### 1.2 Cross-wave: no ordering at all (SOURCE FACT)

> *"**Between different waves, instructions can be issued, executed and completed with no
> specific order.**"* — §2.4, printed 25–26

**⇒ There is no implicit cross-wave ordering of any kind.** Every cross-wave producer-consumer
relationship requires an explicit barrier or an atomic.

### 1.3 Per-type ordering summary (SOURCE FACT)

| Type | Same-wave ordering | Cross-wave |
|------|--------------------|-----------|
| Loads | in order with other loads | none |
| Stores | ordered against other stores. *"Stores from a wave are **not kept in order** with stores from that same wave **when they write to different addresses**"* (§4.3.7.2) | none |
| Store→load **same address**, same wave | **stays in order** — *"no hazard"* (§4.3.7.2.2) | n/a |
| LDS | *"LDS instructions are kept in order"* (§4.3.7.2.4) | none |
| **Async** | *"kept in order with each other **when accessing global memory**"*; **loads return done in order**, stores in order with stores; **loads vs stores out of order**. *"Async Loads and stores may access LDS out-of-order (not just between loads & stores, but **a pair of loads may write LDS out of order**)."* (§4.9.9) | none |
| **TDM** | in order with other Tensor ops of the same wave (loads **and** stores) | **unordered** |
| Multicast cluster loads | *"ordered with other ops that use the **same dependency counter** (`ASYNCcnt` or `LOADcnt`), but are **not ordered with other types**"* (§2.4, §4.9.8) | none |
| SMEM | **out of order even to the same address** — only `S_WAIT_KMcnt <= 0` is valid (§4.3.7.2.1) | none |

> **The async-LDS caveat is the sharpest trap here**: *a pair of async loads may write LDS out
> of order.* `ASYNCcnt` decrements in order, but the LDS writes themselves do not. Two async
> loads targeting overlapping LDS ranges therefore have **no** defined outcome even within one
> wave, even with correct `S_WAIT_ASYNCCNT` usage.

### 1.4 Flat: one instruction, two counters, two completion times (SOURCE FACT)

§4.3.7.2.3, printed 89 (physical 98).

> *"Flat instructions effectively work as if **both a VMEM and an LDS instruction were issued at
> the same time**, with complementary EXEC masks. Once launched, **each half completes on its
> own schedule with no respect to the other**."*

Every Flat instruction increments **both** `DScnt` **and** `LOADcnt`/`STOREcnt`; they are
decremented at **different times** (`DScnt` when LDS finishes its work-items;
`LOADcnt`/`STOREcnt` when vector memory finishes). The LDS portion stays in order with other
LDS-indexed instructions; the global portion with other buffer/image/global/scratch.

*"FLAT and LDS instructions issued from a single wave stay in order as they move through LDS
and as they complete (and decrement `DScnt`). **However the threads serviced by LDS complete
out of order with respect to threads serviced by global memory.**"* (§4.3.7.2.3, printed 90)

**⇒ Waiting on only one of the two counters after a Flat instruction is a bug.**
Table 36 requires `S_WAIT_LOADcnt/STOREcnt` **and** `DScnt`.

---

## 2. Store scope — what `STOREcnt` actually guarantees (SOURCE FACT)

§4.3.7.2, printed 87 (physical 96), verbatim:

> `STOREcnt` is *"Decremented for stores when the data has been written to **the memory
> hierarchy level specified in the SCOPE bits**."*

**⇒ `S_WAIT_STORECNT 0` does not mean "globally visible". It means "visible at the scope you
asked for".** A store issued with `SCOPE = WGP` and waited to completion is **not** guaranteed
visible to another WGP. The scope field is part of the correctness contract, not just a cache
hint.

> *"It is only necessary to wait on `STOREcnt` when the shader must know that previous writes
> are committed to memory before issuing subsequent writes."* (§4.3.7.2.2)

Related: *"Global invalidate instructions are tracked with `LOADcnt`, and Global write-back
(and write-back-invalidate) are tracked with `STOREcnt`. The shader must use `S_WAIT*CNT` to
know that these have completed."* (§4.3.7.2.2)

And the scalar cache is **not coherent**: *"The scalar data cache is read-only, and is **not
coherent with the first or second level vector memory cache**. Users must **manually
invalidate** caches … The user must use `S_WAIT_KMcnt<=0` after sending cache-invalidate to
confirm it has completed."* (§4.3.7.2.1, printed 89)

---

## 3. The barrier hierarchy (SOURCE FACT)

§4.3.6.3, printed 76 (physical 85). Table 31 "Barrier ID's":

| Bar# | Barrier | Description |
|------|---------|-------------|
| **−4** | Cluster Trap Barrier | dedicated to the trap handler, synchronizes the entire cluster |
| **−3** | Cluster User Barrier | synchronizes all work-groups within a cluster |
| **−2** | Work-group Trap Barrier | dedicated to the trap handler, all waves in the work-group |
| **−1** | Work-group barrier | synchronizes all waves in a work-group |
| **0** | Named Barrier Null | *"not a barrier"* |
| **1–16** | Work-group named barrier | allocated at dispatch time |

- Barrier instructions: `S_BARRIER_SIGNAL{_ISFIRST}`, `S_BARRIER_WAIT`, `S_GET_BARRIER_STATE`.
- Bar# may come from M0 or an inline constant — **except `S_BARRIER_WAIT`, which can only take
  an inline constant.**
- *"Reference to the work-group and trap barriers can only be made with inline constants.
  `M0[4:0]` is … used to reference **only named barriers**."*
- **Member count**: `M0[22:16]` may set a named barrier's member count. *"Setting
  `MemberCnt <= SignalCnt` (pre-increment) is considered **invalid and may cause the barrier to
  not complete**."*
- Guard conditions (from the source pseudocode): the operation returns without effect if not in
  a workgroup; if Bar# ∈ {−2,−4} and not privileged; if Bar# == 0; if Bar# ≥ `numNamedBars`;
  or if not in a cluster and Bar# ∈ {−3,−4}.

### 3.1 Split barrier and `ISFIRST` (SOURCE FACT)

The cluster barrier is a **split barrier (signal + arrive)** — §2.3, printed 24.

`S_BARRIER_SIGNAL_ISFIRST` returns SCC = 1 to the first wave to signal in this round:
- **Work-group barriers** return SCC = 0 or 1 for each `s_barrier_signal_isfirst`.
- **Cluster barriers only write SCC=1 for the first wave** (when barrier-done occurs), **not**
  to other signaling waves.
- *"Uses `KMcnt` to track when SCC has returned **for work-groups, not for clusters**."*
- **`SCC` should only be read after the barrier is complete (after an `S_BARRIER_WAIT`).**
- **Deprecation warning, verbatim**: *"Note that the ability for `S_BARRIER_SIGNAL_ISFIRST` to
  return SCC for **named-barriers is removed in future products**."*
  ⇒ Do **not** build a leader-election idiom on named-barrier `ISFIRST`.

### 3.2 Which barrier ops use `KMcnt` (SOURCE FACT)

§4.3.7.2 table, printed 88: `S_BARRIER_SIGNAL_ISFIRST`, `S_BARRIER_LEAVE`,
`S_GET_BARRIER_STATE` complete via **`KMcnt`** (SGPR write done).
`S_BARRIER_SIGNAL`, `S_BARRIER_INIT`, `S_WAKEUP_BARRIER`, `S_UNLOCK` require `SA_M0 == 0`
before issue; `s_barrier_join` requires `SA_M0==0` **and** `joinPending==0`; `s_barrier_wait`
requires `joinPending==0`; `s_barrier_leave` requires `SA_SDST==0` and `joinPending==0`
(§5.3.1.3, printed 218).

> **Caveat, verbatim** (§4.3.6-related, printed ~75): *"Waiting for `KMcnt==0` does **not**
> guarantee wakeup has been received by all waves (or even this [wave])."*

### 3.3 Barrier exemption for single-wave workgroups (SOURCE FACT)

§2.2, printed 24: *"Work-groups consisting of a single wave … **do not allocate a barrier
resource, and barrier ops are treated as `S_NOP`.**"*

**⇒ In a 1-wave workgroup a barrier is silently a no-op.** Correct (nothing to synchronize),
but any code that *relies* on the barrier also ordering memory gets no ordering. Barriers on
MI400 are **wave-arrival** primitives; they are not documented as memory fences (see §4).

### 3.4 Barrier cost

From `mi400-instruction-latency` §2.4 (§5.7.9, printed 240 — IMAGE-VERIFIED):

| Barrier | Wave32 waitstates |
|---------|-------------------|
| Work-group `SIGNAL → WAIT` | **~11** |
| **Cluster** `SIGNAL → WAIT` WGP0 | **~30** |
| **Cluster** `SIGNAL → WAIT` WGP8 | **81** |
| `S_BARRIER_SIGNAL` → other instr | 0 |
| `S_BARRIER_WAIT` (already met) → other instr | 0 |

> C6: the stated *"add 7 cycles/WGP (4/wgp MSG, 3/wgp CMD)"* does **not** reconcile
> (30 + 7×8 = 86 ≠ 81). Treat 30 and 81 as two anchor points, not a linear model.

**⇒ Cluster synchronization costs roughly 3–7× a workgroup barrier.** Use workgroup scope
wherever cluster scope is not genuinely required.

### 3.5 Named barriers as a resource

Up to 16 per workgroup, from a **pool of 64 per WGP** — see `mi400-occupancy-resources` §6.
*"Attempting to use named barriers not allocated to this wave results in `S_NOP` behavior."*
Member counts may differ per barrier (the source's example: a 16-wave workgroup with a primary
16-signal barrier plus 4-signal and 7-signal named barriers).

---

## 4. Producer-consumer correctness — the required conditions

### 4.1 What the source establishes

1. **No cross-wave ordering exists** (§1.2).
2. **A counter decrement is a per-wave, per-type completion signal** — it says nothing about
   other waves.
3. **`STOREcnt` completion is scope-relative** (§2).
4. **Async LDS writes may land out of order** even when `ASYNCcnt` decrements in order (§1.3).
5. **TDM `TENSORcnt` decrement (tensor_done) is the LDS-visibility signal; XACK is not**
   (§4.10.8; see `mi400-tdm-sync`). And TDM XACK is **not** observable via `S_WAIT_XCNT`
   (§4.10.1; see `mi400-dependency-counters` §2.3).
6. A barrier is a **wave-arrival** primitive; the source does **not** describe it as flushing
   or ordering memory.

### 4.2 The resulting rule for a producer→consumer handoff (INFERENCE, clearly labelled)

**This synthesis is an inference from the six source facts above. The SPG does not state it as
a single rule.**

For wave P to hand LDS data to wave C in the same workgroup:

```
P:  <issue transfer>                 // TDM / async / DS store
P:  S_WAIT_TENSORCNT 0               //  or S_WAIT_ASYNCCNT 0 / S_WAIT_DSCNT 0
                                     //  -- producer completion, per-type
P:  S_BARRIER_SIGNAL  -1
C:  S_BARRIER_WAIT    -1             //  -- cross-wave arrival
C:  <read LDS>
```

Both steps are required:
- **without the wait**, the barrier only proves P *reached* the barrier, not that its transfer
  landed;
- **without the barrier**, the wait only constrains P's own view — §1.2 gives no cross-wave order.

### 4.3 Ring-slot reuse needs a SECOND, opposite condition (INFERENCE, labelled)

To let P overwrite an LDS slot that C has been reading, **producer completion is not enough**:

| Requirement | Signal | Who observes it |
|-------------|--------|-----------------|
| (a) Producer's transfer landed | `TENSORcnt`/`ASYNCcnt`/`DScnt` decrement | **P only** |
| (b) **Consumer finished reading** | *nothing automatic* — needs a second barrier or an LDS atomic driven by C | **C must tell P** |

**⇒ Producer completion and consumer completion are distinct requirements before ring-slot
reuse.** (a) is a WAR hazard guard, (b) is not covered by any producer-side counter. A
double-buffered TDM pipeline therefore needs **two** synchronization points per iteration, not
one. This matches the source's own WAR warning in Table 36: *"LDS op reads LDS → Buffer or
Flat/Scratch/Global writes LDS: `S_WAIT_DSCNT==0` **to prevent WAR hazard**"* — which is the
same hazard **within** a wave.

### 4.4 The TDM-provided helper (SOURCE FACT)

§4.10.3, printed 202 (physical 211) — IMAGE-VERIFIED:
> *"A tensor op may optionally request that an **LDS atomic occur after the tensor completes**
> by setting `D#.atomic_barrier_enable`. When set, **after a tensor operation completes** it
> sends **`DS_ATOMIC_ASYNC_BARRIER_ARRIVE`** to signal its completion (controlled by the D#).
> The atomic operates on the **64-bit LDS data at address `D#.atomic_barrier_address`**."*
>
> *"The TDM sends `DS_ATOMIC_ASYNC_BARRIER_ARRIVE` to keep ordering of operations **between
> descriptors of the same wave**."*

`atomic_barrier_address[18:3]` is a **64-bit-aligned** LDS location, *"missing 3 LSBs (assumed
to be zero)"* (Table 80, printed 204).

**⇒ This is the hardware-provided producer-side completion signal that other waves can poll**,
converting a per-wave counter event into shared LDS state. It is the intended mechanism for
(a) in §4.3. It does **not** solve (b).

**Counter caution**: `DS_ATOMIC_ASYNC_BARRIER_ARRIVE_B64` uses **`ASYNCcnt`** and is kept
in-order with async loads; the similarly-named `DS_ATOMIC_BARRIER_ARRIVE_RTN_B64` uses
**`DScnt`** (§4.3.7.2, printed 88). Confusing them breaks the ordering argument.

---

## 5. Bottleneck symptoms

| Symptom | Mechanism | Section |
|---------|-----------|---------|
| Consumer reads stale LDS despite `S_WAIT_*CNT 0` | missing cross-wave barrier — counters are per-wave | §2.4 |
| Consumer reads stale data despite a barrier | missing producer-side completion wait before the barrier | §4.2 |
| Ring buffer corrupts under double buffering | missing **consumer**-completion signal (b) | §4.3 |
| Two async loads to overlapping LDS give wrong data | async loads may write LDS **out of order** | §4.9.9 |
| Store not visible to another WGP after `S_WAIT_STORECNT 0` | `STOREcnt` completes at the **SCOPE** level only | §4.3.7.2 |
| Scalar reads stale after a vector write | scalar cache **not coherent**; needs manual invalidate + `S_WAIT_KMcnt<=0` | §4.3.7.2.1 |
| `S_WAIT_KMCNT 3` on SMEM behaves erratically | SMEM returns out of order — only `<=0` is valid | §4.3.7.2.1 |
| Flat-based handoff intermittently wrong | waited on only one of `DScnt` / `LOADcnt` | §4.3.7.2.3 |
| Barrier "works" in 1-wave configs, fails at 2 waves | 1-wave workgroup barriers are `S_NOP` | §2.2 |
| Cluster kernel dominated by sync time | cluster barrier ~30–81 vs workgroup ~11 | §5.7.9 |
| Leader-election idiom breaks on a future part | `ISFIRST` SCC for named barriers is **removed in future products** | §4.3.6.3 |

---

## 6. Relevant existing PMC coverage IDs

**All `binding_status: unbound`.**

| Concern | Coverage record ID | Block |
|---------|-------------------|-------|
| Barrier resource pressure at dispatch | `MI400_SPI_RESOURCE_BARRIER` | MI400-SPI |
| Cluster commit activity | `MI400_SPI_WG_CLUSTER_COMMIT` | MI400-SPI |
| Wave time waiting (barrier waits appear here) | `MI400_SQG_WAVE_ISSUE_WAIT`, `MI400_SQG_WAVE_DEPENDENCY_WAIT` | MI400-SQG |
| Wave occupancy during sync | `MI400_SQG_WAVE_OCCUPANCY` | MI400-SQG |
| LDS bandwidth / conflicts around handoff | `MI400_LDS_BW`, `MI400_LDS_BANK_CONFLICT` | MI400-GL0-UTCL0 |
| Where atomics resolve (same-DWORD serialization) | `MI400_GL2C_RW_ATOMIC_BW` | MI400-GL2C |
| Store commit path | `MI400_GL2C_WB_INV`, `MI400_GL2C_UTIL` | MI400-GL2C |
| TDM activity at the addresser | `MI400_ADDRESSER_TENSOR_INSTR` | MI400-GL0-UTCL0 |
| Async bandwidth | `MI400_ADDRESSER_ASYNC_BW` | MI400-GL0-UTCL0 |

> **No coverage family in the reviewed material specifically measures barrier *latency* or
> barrier *arrival skew*.** That is a gap in the reviewed extraction, not proof of absence.
> **No new record was created and no binding was invented.**
>
> **No PMC binding was derived from any barrier opcode or counter name on this page.**

---

## 7. Diagnostic hypotheses and controlled experiments

**None executed. No GPU access. No measured value on this page.**

### H1 — "Cluster barriers cost 3–7× workgroup barriers"
- **Prediction**: substituting workgroup scope for cluster scope in a kernel that does not need
  cluster-wide agreement recovers ~20–70 cycles per sync point.
- **Experiment (design only)**: identical kernel; A/B `S_BARRIER_SIGNAL -1` vs `-3`; sweep sync
  frequency. Compare wall time and `MI400_SQG_WAVE_ISSUE_WAIT`.
- **Caveat**: C6 means 30 and 81 are anchors, not a model — do not fit a line to WGP index.

### H2 — "Producer wait alone is insufficient across waves"
- **Status**: **correctness**, and the expected failure mode is silent data corruption.
  **Do not run this as a "does it break" experiment.** Instead, verify statically that every
  cross-wave LDS handoff in a kernel has both the type-correct `S_WAIT_*CNT` and a barrier.
  A disassembly lint is the appropriate instrument, not a GPU run.

### H3 — "Double-buffered TDM needs two sync points, not one"
- **Prediction**: a single-barrier double-buffered TDM pipeline exhibits nondeterministic
  results at high occupancy; a two-barrier version is stable at equal or slightly lower
  throughput.
- **Experiment (design only)**: build only the **two-barrier** version and measure its cost
  (the throughput price of correctness). Compare against a **single-buffered** correct baseline.
  Do not build the racy version.
- **Compare**: `MI400_ADDRESSER_TENSOR_INSTR`, `MI400_SQG_WAVE_ISSUE_WAIT`.

### H4 — "`atomic_barrier_enable` is cheaper than an explicit post-wait barrier"
- **Prediction**: using `D#.atomic_barrier_enable` to publish TDM completion into LDS lets
  consumers poll without the producer executing `S_WAIT_TENSORCNT 0`, removing a producer stall.
- **Experiment (design only)**: A/B (i) producer `S_WAIT_TENSORCNT 0` + barrier, versus
  (ii) `atomic_barrier_enable` + consumer poll on the 64-bit LDS location.
- **Compare**: producer-side `MI400_SQG_WAVE_DEPENDENCY_WAIT` (should fall in (ii)) against
  consumer-side LDS traffic `MI400_LDS_BW` (should rise from polling).
- **Note**: tests a **design intent** stated by the source, with an inferred performance benefit.

### H5 — "`STOREcnt` completion is scope-relative"
- **Prediction**: a store with `SCOPE=WGP` waited to `STOREcnt==0` is **not** observed by a
  wave on another WGP, while the same store with `SCOPE=DEV` is.
- **Experiment (design only)**: cross-WGP flag handoff, sweep the SCOPE field.
- **Caution**: this is a **correctness** probe; a negative result (WGP scope appears to work)
  proves nothing, since the architecture permits but does not require visibility.
  **An apparent pass must not be recorded as a guarantee.**

---

## 8. Applicability

| Aspect | MI450 / XCD-ML | MI430 / XCD-HPC | Stepping |
|--------|----------------|-----------------|----------|
| Ordering model (§2.4) | applies | applies | **unknown** |
| No `MEM_ORDERED` mode | applies (removed in Navi4 lineage) | applies | — |
| Barrier IDs −4…16, pool 64/WGP | applies | applies | unknown |
| Cluster barriers require `ClusterID>=1` | applies | applies | unknown |
| Barrier latencies (~11 / ~30 / 81) | not chip-split in the source | same table | unknown |
| `ISFIRST` SCC for **named** barriers | present now | present now | **"removed in future products"** |
| `atomic_barrier_enable` / `DS_ATOMIC_ASYNC_BARRIER_ARRIVE` | applies | applies | unknown |
| TDM context save/restore interaction | **not supported on MI450** | not stated | MI450 explicit |
| Wave64 barrier column values | **N/A — inherited** | N/A | — |

---

## 9. Evidence classification

| Class | Content |
|-------|---------|
| **Source fact** | §§1, 2, 3, 4.1, 4.4 — all quoted with page citations |
| **IMAGE-VERIFIED** | §3.4 barrier latencies (printed 240); §4.4 `atomic_barrier_enable` text (printed 202) |
| **Inference (clearly labelled)** | §4.2 handoff rule; §4.3 ring-slot two-condition rule; §3.4 "3–7×" ratio |
| **Example code** | §4.2 pseudo-sequence — **constructed by this page as an illustration of the inferred rule**, not quoted from the source and not compiled or run |
| **Measurement** | **none** |

---

## 10. Confidence

`source-reported` for §§1–3 and §4.4. The synthesis in §4.2–4.3 is **inference** and is labelled
as such inline. Single source; not `cross-checked`.

---

## 11. Unresolved questions

1. **Are barriers memory fences?** The SPG describes barrier semantics in terms of **wave
   arrival** and never states that `S_BARRIER_WAIT` orders or flushes memory. §4.2 therefore
   pairs a barrier with an explicit counter wait. **Whether the barrier alone would suffice is
   not answerable from this source.** This is the most consequential open question here.
2. What memory scope, if any, a workgroup barrier implies for LDS versus global.
3. C6 — cluster barrier latency arithmetic does not close.
4. Whether `joinPending` / `S_BARRIER_JOIN` / `S_BARRIER_LEAVE` (referenced in the §5.3.1.3 wait
   table and §4.3.6) form a documented split-barrier API — §4.3.6 was **`READ-TARGETED`**, not
   read end-to-end. Deferred to Phase 2.
5. `S_UNLOCK` / `s_try_lock` / `S_GET_LOCK_STATE` appear in the §5.3.1.3 wait table but are not
   described in the sections read. Deferred.
6. Whether `MemberCnt <= SignalCnt` invalidity is detected or silently hangs — the source says
   *"may cause the barrier to not complete"*.
7. No PMC family measures barrier latency or arrival skew (§6).
