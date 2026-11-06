---
{
  "id": "mi400-method-wait-vs-contention",
  "title": "MI400 / MI450 (gfx1250) method: separating waiting from contention with the signals this partition already has",
  "type": "technique",
  "arch": "mi400",
  "classification": "private",
  "confidence": "experimental",
  "tags": [
    "mi400",
    "mi450",
    "gfx1250",
    "method",
    "stall",
    "latency-bound",
    "waiting",
    "contention",
    "arbitration",
    "occupancy",
    "waitcnt",
    "backpressure",
    "bank-conflict",
    "pmc",
    "等待vs竞争",
    "依赖等待"
  ],
  "ip_blocks": [
    "SQ",
    "SQG",
    "SPI",
    "LDS",
    "TCP",
    "GL1C",
    "GLARB",
    "GL2C"
  ],
  "sources": [
    "mi450-pmc-reference",
    "spg-mi400",
    "perfmon-mi400"
  ],
  "related": [
    "mi450-bottleneck-pipeline-stalls",
    "mi450-bottleneck-memory-bound",
    "mi450-bottleneck-lds-conflict",
    "mi450-bottleneck-low-occupancy",
    "mi450-bottleneck-scalar-ifetch",
    "mi450-bottleneck-tdm-async",
    "mi450-bottleneck-triage",
    "mi450-pmc-measured-validation",
    "mi400-instruction-latency",
    "mi400-instruction-throughput",
    "mi400-dependency-counters",
    "mi400-occupancy-resources",
    "mi400-trace-att-sqtt",
    "mi400-reference-rates",
    "mi400-method-isa-codegen-checklist",
    "common-method-estimate-before-implementing"
  ]
}
---

# MI400 / MI450 (gfx1250): waiting vs contention

> **Provenance and status.** The rule is an arch-neutral method distilled from an external review
> of a public CUDA performance playbook (locator on `common-method-estimate-before-implementing`).
> **It is NOT validated on our hardware.** This page only maps it onto signals the mi400 partition
> already documents. All derived formulas cited here carry the status of their page: on the
> `mi450-bottleneck-*` pages they are **unvalidated** as formulas (some raw events have separate
> measured scope in [measured validation](mi450-pmc-measured-validation.md)). No threshold is
> introduced. Confidence `experimental`.

## The rule

**Waiting** (dependency, long-latency op, barrier, software wait state) is hidden by more
concurrency; **contention** (lost arbitration, full FIFO, out of credits, bank/segment conflict,
serialized unit) gets worse with more concurrency. Decide by an A/B on concurrency, reading both
columns.

## Symptom → signal map (gfx1250)

### Waiting side

| Signal | Source page | Caveat that must travel with it |
|---|---|---|
| `wave_wait_cnt` = `SQ_PERF_SEL_WAIT_CNT_ANY / SQ_PERF_SEL_WAVE_CYCLES` | [pipeline-stalls](mi450-bottleneck-pipeline-stalls.md) | `WAVE_CYCLES` is **wave·cycles** (living waves per cycle; measured-confirmed on A0, 2026-09-30); the quotient is a time share only if the numerator is also wave·cycles; `{C1}/{C2}` group meaning unknown |
| `wave_wait_any` = `SQ_PERF_SEL_WAIT_ANY / …WAVE_CYCLES` | pipeline-stalls | same denominator caveat; can be high together with `wave_wait_cnt` |
| `vmem_load_lat`, `lds_access_lat`, `smem_lat`, `ifetch_lat`, `gl2_ea_rd_lat`, `gl1_glarb_rd_lat`, `glarb_gl2_rd_lat` | pipeline-stalls, [memory-bound](mi450-bottleneck-memory-bound.md), [LDS](mi450-bottleneck-lds-conflict.md), [scalar/ifetch](mi450-bottleneck-scalar-ifetch.md) | level ÷ count averages; raw SQ levels need a validated integration route (do not double-integrate GL1/EA fields already in cycles-in-flight); `smem_lat` must pair with `INSTS_SMEM_NORM`; several numerators unwindowed |
| Software wait states (`va_vdst` 16, `sa_sdst` 8, `vm_vsrc` 7+) and memory waits (`S_WAIT_LOADCNT/STORECNT/DSCNT/KMCNT/XCNT`) | [instruction latency](mi400-instruction-latency.md), [dependency counters](mi400-dependency-counters.md) | architectural counters, **not events**: no PMC family measures wait states directly |
| Pointer-chase wait per hop by footprint | [measured validation](mi450-pmc-measured-validation.md) | measured, one cohort/host/epoch; relative ordering only |

### Contention side

| Signal | Source page | Caveat |
|---|---|---|
| `issue_stall_valu/vmem/lds/salu/tdm` = `INST_ISSUE_*_STALL / BUSY_CYCLES` | pipeline-stalls, LDS, scalar/ifetch, [TDM/async](mi450-bottleneck-tdm-async.md) | counts **lost arbitration** (a wave wanted to issue and did not win) — port contention, **not** unit saturation |
| `wave_ready` = `WAVE_READY / WAVE_CYCLES` | pipeline-stalls | vendor: READY = arbitration-stall + issuing; high ready ⇒ issue-side competition |
| `vmem_arb_full` = `VMEM_ARB_FIFO_FULL / BUSY_CYCLES` | pipeline-stalls | only counts when a VMEM op was trying to issue — the "too many memory instructions in the queue" signal |
| `issue_stall_smem` | pipeline-stalls, scalar/ifetch | **different mechanism**: DCACHE input FIFO full (backpressure), not arbitration |
| `lds_bank_conflict`, `lds_segment_conflict`, `lds_bank_conflict_rd/wr/atomic` | LDS | denominator is TCP-wide busy (`VMW_BUSY`), A/B only. **Timing evidence without counters (B0 d01-3, 2026-11-06c):** segment contention is real and is a concurrency effect — the two SIMD-parity groups of a WGP are served in the same clock only on different 64 KB segments (one-segment WGP ceiling b128 256 B/clk vs 511 B/clk on two segments; a 32-way conflict costs 32 vs 16 cycles), and a single wave sees no segment effect at all. So `lds_segment_conflict` should rise with waves on both parity groups sharing a segment, and the fix is layout (put the two groups' hot data in different 64 KB windows), not fewer waves. The counter itself was not read (no profiler) — [reference rates](mi400-reference-rates.md) § Follow-up 2026-11-06c. **Pinned follow-up (2026-11-06d): the parity groups are the two LDS pipes** and each pipe has its own cap (b128 256 B/clk, b32 128, st128 171) that more segments do not lift — so a kernel with LDS work on one pipe only is pipe-bound, not segment-bound: expect `lds_segment_conflict` ≈ 0 there and the fix is to put work on both pipes (both SIMD parities) **and** give each pipe its own 64 KB window; `lds_bank_conflict_pipe0/1` imbalance is the counter to check (§ Follow-up 2026-11-06d) |
| TDM / async writes vs `ds_*` on the same WGP | [reference rates](mi400-reference-rates.md) § Follow-up 2026-11-06c and **§ Follow-up 2026-11-06d** (pinned) | timing only (B0 d01-3): TDM does not slow `ds_load` (pinned: −0.6% on the producer's pipe); the cost lands on the **producer wave's pipe** (its SIMD-id parity): `ds_store` writers there −18% in any segment, the TDM itself −20% next to busy same-pipe readers; writers on the other pipe lose only when they write the TDM's segment (−14%). Async b128 (2 waves) takes ~35% of its own pipe's `ds_load` and ~39% of its `ds_store` bandwidth and nothing from the other pipe. Read it as contention on a pipe: more reader/writer waves do not hide it; moving the producer to the other parity or the workers off its pipe does. *Run c's unpinned reading ("segment write budget", "async cuts two-segment readers whichever segment") is superseded in part — it mixed the pipe and segment effects* |
| `gl0_lfifo_stall`, `gl0_capacity_stall`, `gl0_gl1_req_stall` (= `gl1_back_pressure`, same raw counter), `gl1_glarb_req_stall`, `gl2a_c*_req_stall`, `ea_dram_stall` | memory-bound | credit/FIFO/backpressure; a stall counter is a local recorded stall in its native unit, never wall-time lost |
| `ra_vgpr_full`, `ra_lds_full`, `ra_waveslot_full`, `ra_barrier_full`, … | [low-occupancy](mi450-bottleneck-low-occupancy.md) | residency contention at dispatch; units mix clocks and summed CUs/SIMDs — do not compare across rows |
| `DS_ADD_F32` / packed-F16 / F64 add atomics: **1 atomic unit per CU**, repeat 96 | [throughput](mi400-instruction-throughput.md) | serialization, source-reported; conflict-free case |

### Neither column cleanly

| Signal | Why |
|---|---|
| `lds_addr_conflict` (`…LDS_ADDR_CONFLICT`) | vendor meaning is a **read-after-write hazard** stall, not a bank conflict: an ordering wait that padding cannot remove; more concurrency neither hides nor worsens it in a known way |
| `wave_life`, `active_wgps` | occupancy measures ("active" ≠ doing work), not a side |

### The concurrency knob

VGPR blocks of 16 out of 64 per SIMD set the register-limited waves (inferred bound; the per-SIMD
wave-slot limit is ambiguous, 10 vs 16 — C2) — [occupancy resources](mi400-occupancy-resources.md).
SGPRs are fixed per wave and are **not** an occupancy lever. The source's own design expectation is
**5 waves/SIMD** to keep VALU busy on a dependent FMA chain ([throughput](mi400-instruction-throughput.md)).
Whether more waves fill a dependent VALU chain on B0 is **not recorded** (the FP32 FMA measurements were left out of this wiki, see [reference rates](mi400-reference-rates.md) § Scope decision).
Observe the change with `wave_occupancy` / `active_wgps` (low-occupancy page).

## Procedure

1. One bucket, frozen binary, fair protocol (`common-method-fair-variant-comparison`).
2. One concurrency change (VGPR budget across a 16-VGPR block boundary, more independent loads in
   flight, deeper TDM/async pipeline); verify in the ISA that only that changed
   ([codegen checklist](mi400-method-isa-codegen-checklist.md)).
3. Collect `pipeline-stalls` groups and the relevant memory/LDS groups for **both** arms with
   `mi450-pmc-collect` (`-g` per group) under the current authorization; check that every target
   counter was actually collected (rc = 0 or one CSV is not proof).
4. Read A/B deltas: waiting ↓ and time ↓ ⇒ waiting; contention ↑ and time flat/↑ ⇒ contention;
   both ⇒ mixed, report both.
5. Report each signal with its validation status from the source page.

## Gaps — unknown, and what would close them

| Gap | Searched | What would close it |
|---|---|---|
| Which instruction a wave waits on | pipeline-stalls ("PMC 看不到的") | ATT/SQTT on the same binary ([ATT](mi400-trace-att-sqtt.md)) |
| Direct measurement of software wait-state stalls | instruction-latency §8 | no PMC family in the reviewed extraction; ATT, or an ISA A/B (e.g. the `SCHED_MODE` experiment designed there) |
| TDM issue-to-XACK stage | dependency counters (TDM exception) | not observable by `S_WAIT_XCNT`; only `S_WAIT_TENSORCNT` to completion |
| Calibrated bands for any wait/stall ratio | all `mi450-bottleneck-*` formulas unvalidated | the validation runbook (`references/mi450-pmc-passes/VALIDATION_RUNBOOK.md`) |
| Calibrating `lds_segment_conflict` against a known segment pattern | timing-only B0 microbenchmarks (reference rates § Follow-up 2026-11-06c) | one counter pass over the `seg.exe` same-segment vs two-segment configs (needs profiler authorisation) |
| Bytes in flight per WGP (Little's-law input) | memory-bound (`ea_outstanding_rd` counts requests, unvalidated); reference rates (B0 d01-3 microbenchmark, 2026-11-06) | partly closed on B0: one workgroup reading HBM saturates at ~82–89 GB/s once it has ≥ ~64 KiB in flight (256 KiB does not raise it), so beyond that point a per-WGP limit, not latency, binds — [reference rates](mi400-reference-rates.md); the in-flight count at the EA and any A0 value remain open |
