---
{
  "id": "mi400-tdm-sync",
  "title": "TDM Synchronization and Completion — Counters, Ordering, and Limits",
  "type": "technique",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "tdm",
    "tensorcnt",
    "tensor",
    "sync",
    "ordering",
    "xack",
    "completion",
    "wait",
    "wave"
  ],
  "ip_blocks": [
    "TDM",
    "SQ"
  ],
  "sources": [
    "spg-mi400"
  ],
  "related": [
    "mi400-tdm-programming",
    "mi400-sq-sqg",
    "mi400-pmc-records",
    "mi400-technique-pmc-strategy",
    "mi400-corrections-ledger",
    "spg-performance-index",
    "mi400-dependency-counters",
    "mi400-async-multicast-paths",
    "mi400-memory-ordering-barriers",
    "mi400-instruction-latency"
  ]
}
---

# TDM Synchronization and Completion — Counters, Ordering, and Limits

## Counter Registers

SPG §4.10.8 p207 explicitly specifies three counters:

| Counter | Scope | # Bits | Increments When | Decrements When |
|---------|-------|--------|-----------------|-----------------|
| **TENSORcnt** | Per wave | 6 | Wave issues a TDM instruction | Tensor_done **AND** waveID == thisWaveID |
| **TENSOR_WAVE_CNT** (new) | Per wave | 2 | Wave issues a TDM instruction | XACK **AND** is_tensor **AND** waveID == thisWaveID |
| **TENSOR_SIMD_CNT** | Per SIMD | 3 (max value 6) | Wave on a given SIMD issues a TDM instruction | XACK **AND** is_tensor |

*Evidence: SPG §4.10.8 p207 lines ~9036–9044.*

**Critical corrections**:
- The **issue-to-XACK limit** is **3/wave** (TENSOR_WAVE_CNT, 2-bit) and **6/SIMD** (TENSOR_SIMD_CNT, 3-bit). These govern how many TDM ops can be in-flight **from issue until XACK**.
- The **issue-to-completion limit** is **63** (TENSORcnt, 6-bit). XACK returns long before "done."
- **NEVER conflate XACK with completed LDS visibility**. XACK means the descriptor is removed from the TDM's descriptor table — it does NOT mean data has landed in LDS. The consumer must wait for TENSORcnt (completion/done).
- The counter register summary uses **2-bit encoding for TENSOR_WAVE_CNT** and **3-bit encoding for TENSOR_SIMD_CNT** — these are NOT 6-bit counters. Only TENSORcnt is 6-bit.

## Completion Protocol

1. **Issue**: Wave issues TDM instruction → TENSORcnt++, TENSOR_WAVE_CNT++, TENSOR_SIMD_CNT++ (if limits not exceeded).
2. **XACK**: TDM returns XACK → TENSOR_WAVE_CNT--, TENSOR_SIMD_CNT--. Descriptor removed from TDM's descriptor table. **XACK does NOT mean data is in LDS** — it means the descriptor slot is freed.
3. **Done**: TDM returns tensor_done → TENSORcnt--. **Data is in LDS only after done**.
4. **Consumer wait**: Use `S_WAIT_TENSORCNT` to block until TENSORcnt reaches the desired value. Tensor-done is once per instruction, not per underlying transfer.
5. **Reuse LDS ring slot**: Need **both** producer completion (TENSORcnt==0 for that op) **and** consumer done with prior data before reusing LDS ring slots.

## Issuing Constraints

- A wave or SIMD **CANNOT issue** a TDM instruction that would overflow any counter or exceed the per-SIMD limit of 6.
- The TDM unit can switch waves or descriptors in the middle — it does NOT need to complete one descriptor before starting the next.
- Configurable arbitration policies allow multiple waves to progress fairly.
- Tensor ops go through the VMEM-ARB (TX) FIFO and can get stalled behind other VMEM ops.
- SQ should not attempt to issue a tensor op to VMEMARB if the wave and SIMD do not have enough free descriptor slots.

*Evidence: SPG §4.10.8 p207.*

## Ordering

| Relationship | Behavior |
|-------------|----------|
| Same-wave TDM ops | Complete **in order** with each other. `DS_ATOMIC_ASYNC_BARRIER_ARRIVE` keeps ordering between descriptors of the same wave. |
| Cross-wave TDM ops | **Unordered** |
| TDM vs. other memory classes | **Unordered** relative to other memory instruction classes |
| TENSORcnt vs. ASYNCcnt | Distinct counters; `S_WAIT_TENSORCNT` vs. `S_WAIT_ASYNCCNT` |

## Clause Restriction

Tensor instructions **cannot occur in a clause**. `TENSOR_STOP`/`TENSOR_SAVE` no longer exist in MI450.

## CWSR (Context Save/Restore)

MI450 does **NOT support context save and restore for TDM**.

When a SAVE_CONTEXT is received:
- Trap handler entered with TENSOR_CNT potentially non-zero.
- Trap handler may poll on TENSOR_CNT for a while. If it becomes zero, TDM is done and context can be saved.
- If TENSOR_CNT is still non-zero after some time, the context-save handler may kill the TDM operation by issuing `GLOBAL_WAVE_KILL`, then wait for `STORE_CNT==TENSOR_CNT==0`.

*Evidence: SPG §4.10.5 p206.*

## XNACK, Memviol, and Kill

- **XNACK-retry**: TDM does NOT return XNACK-retry to the wave — handled internally in TDM unit.
- **XNACK-error**: May be returned for "write to read-only memory page." Not precise — wave cannot rewind PC to the faulting instruction. XNACK-error from TDM while in trap handler is treated as if from user shader.
- **MEMVIOL**: Returned if tile address falls outside LDS space owned by wave (only if `LDS_CONFIG.ADDR_OUT_OF_RANGE_REPORTING==1`) or global address outside global aperture. Does NOT cause TDM to abort — continues processing and returns MEMVIOL when done.
- **VMID KILL**: Stops all descriptors for affected waves (including XNACK-replay). Killed TDM ops return "done" to decrement TENSORcnt. SQ issues GLOBAL_WAVE_KILL to VMEM subsystem regardless of whether wave has TDM instructions outstanding.
- Memviol and XNACK-error reported once per entire TDM operation, not per data transfer.

*Evidence: SPG §4.10.6–4.10.7 pp206–207.*

## TDM vs. Non-TDM Async Global↔LDS

| Topic | TDM | `GLOBAL_*_ASYNC_*_LDS` |
|-------|-----|------------------------|
| Granularity | Uniform structured 1–5D tile | Per-lane B8/B32/B64/B128 transfer |
| Address input | SGPR D# | VGPR per-lane address + optional SGPR base |
| EXEC | Ignored | Lane-address semantics |
| Counter/wait | TENSORcnt / `S_WAIT_TENSORCNT` | ASYNCcnt / `S_WAIT_ASYNCCNT` |
| LDS layout | Regular TDM padding | Explicit per-lane LDS address |
| Ordering | Same-wave Tensor ops mutually ordered; unordered with other memory types | Async global operations ordered globally; **LDS writes may land out of order — even between a pair of async loads** |
| Uses `XCNT`? | **NO** (§4.10.1 p199) | **Yes** — normal VMEM behaviour |
| Direct-copy front-end rule | **first tile dim = 128 B, or ≥256 B** (+ fetch is 128 B or 256 B, global addr ≥128 B aligned, LDS addr ≥4 B aligned, padding interval ≥128 B) — §4.10.2 | **≥128 B aligned chunks across all lanes**; no tile-dimension concept — §4.9.9.1 |
| Direct-copy guarantee | *"may generate direct copy compliant operations"* | *"**may or may not** follow the optimized path"* — limited by outstanding direct copies in WGP$ |
| Clause | **not permitted** | permitted |

> **CORRECTION APPLIED (2026-09-09, task `spg-performance-opus`)**: this table previously read
> *"Direct-copy: Same conditions as async"*. That understated the difference. **TDM and non-TDM
> async have DISTINCT front-end conditions** — TDM's is a *tile-dimension* rule, async's is a
> *per-lane chunk* rule. Only the **back-end** WGP$ bypass behaviour is shared. Re-verified and
> IMAGE-VERIFIED from SPG printed 202 (physical 211) in this pass. See
> `mi400-async-multicast-paths` §2.3 and `mi400-corrections-ledger` item 2.

*Evidence: SPG §4.9.9 pp193–195, §4.10 pp198–207 (printed pagination; physical = printed + 9).*

## TDM XACK Is Not Observable by the Shader — NEW (verified 2026-09-09)

> *"Note that Tensor ops (include load & store) **do not increment XCNT**, and XACK/xnack-error
> from TDM **does not decrement XCNT**. This is necessary as the wave must be able to enter the
> trap handler before tensor-load and -store have XACK'd."*
> — SPG §4.10.1, printed 199 (physical 208)

**Consequence**: the issue-to-XACK limits (3/wave, 6/SIMD) are enforced by hardware but there is
**no user-visible wait instruction for that stage**. `S_WAIT_XCNT` covers ordinary VMEM
translation, **not** TDM. Only `S_WAIT_TENSORCNT` (issue-to-**completion**, capacity 63) is
exposed to software.

For contrast, ordinary VMEM XACK latency *is* observable and is ~46 cycles (load) / ~55 (store)
against ~68 for load data — see `mi400-dependency-counters` §2.3 and `mi400-instruction-latency` §2.4.

Related: TDM ops are **never skipped even when `EXEC==0`** (§3.2.2.1, printed 29), and the
`TENSOR_*` dependency-check row is *"Same as VMEM, but doesn't use any VGPRs, and EXEC is
ignored"* (§5.3.1.3, printed 219).

## TDM Is a Descriptor Front End Over the Async Back End — NEW (verified 2026-09-09)

> *"The TDM breaks down tensor load/store into a series of `GLOBAL_LOAD_ASYNC_TO_LDS`,
> `CLUSTER_LOAD_ASYNC` or `GLOBAL_STORE_ASYNC_FROM_LDS` **behind the scenes**."*
> — SPG §4.10.1, printed 199 (physical 208)

This explains why back-end cache-bypass behaviour is shared with async while the front-end
compliance rules differ, and it is consistent with `mi400-corrections-ledger` item on
"backend cache-bypass shared but NOT identical front-end".

## Non-Cluster Multicast: TDM and ISA Behave DIFFERENTLY — NEW (verified 2026-09-09)

| Path | Outside a cluster |
|------|-------------------|
| ISA `CLUSTER_LOAD_*` | *"downgraded to global loads"* — **safe** (§4.9.8, printed 192) |
| **TDM** (`D#.workgroup_mask != 0`) | *"MI450/MI430 **did not implement the logic** to force waves not in a cluster to downgrade … so they **may cause a hang or data corruption**"* (§4.10, printed 198) |

`D#.workgroup_mask` *"must be zero when not in a cluster"* (Table 80, printed 204).
**Guard on `IB_STS2.clusterID >= 1`.** See `mi400-async-multicast-paths` §3.2.

## Uncertainty

- Exact TDM source-port identity (which TCP/GL1 client it uses) not specified in available sources.
- Cache-policy-specific fill/bypass behavior of TDM at WGP$, GL1, and GL2 not fully specified.
- TDM outstanding limits from SPG §4.10.8 p207 are authoritative (3/wave to XACK, 6/SIMD to XACK, 63 to completion). Local microbenchmark measured claims treated as implementation confirmation only pending formal TDM spec from Design.

## Cross-links
- TDM programming and D# descriptor: see `mi400-tdm-programming`
- TDM perf diagnosis order: see `mi400-technique-pmc-strategy`
- SQ/SQG: see `mi400-sq-sqg`
- Corrections ledger: see `mi400-corrections-ledger`