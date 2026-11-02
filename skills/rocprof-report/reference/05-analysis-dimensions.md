# 05 — Six analysis dimensions (AMD Instinct, rocprofv3)

A profile is ambiguous until it is read through fixed lenses. Walk **all six**
for every kernel you report on; the first striking number is rarely the whole
story. For each dimension:

- **Question** — what you are answering.
- **Metric ids** — kernel-wiki ids from
  [`mi350_bottleneck_pmc.json`](../../kernel-wiki/data/mi350_bottleneck_pmc.json)
  (gfx950) and [`mi450_bottleneck_pmc.json`](../../kernel-wiki/data/mi450_bottleneck_pmc.json)
  (gfx1250), with kernel-wiki's formula verdict. Formulas are not repeated
  here: `python scripts/bottleneck_pmc.py [--arch mi450] --metric <id>`.
- **Reading** — how to interpret, and what the number cannot tell you.
- **Helper output** — where the value is printed ([04](04-helpers-and-outputs.md)).
- **kernel-wiki bottlenecks** — ids to look up next ([06](06-diagnosis-playbook.md)).

Generation rule: gfx950 formulas carry hardware-calibrated verdicts
(`formula-ok`, `reference-only`, `untestable-here`, `open`); **every gfx1250
formula is `unvalidated`** and kernel-wiki gives no calibrated thresholds for
it ("compare the same kernel's A/B"). Never move a rule, factor or threshold
from one generation to the other.

Worked numbers below come from one real gfx950 capture
(`evidence/runs/stage1-mxfp8-tech-ab-20260929/…/C01/…/out`, kernel
`…kILi0…`, three passes, 96 dispatches each). They illustrate **how to read**;
they are not a diagnosis of that kernel, and its durations are profiled.

---

## Dimension 1 — Launch geometry, occupancy & CU fill

**Question:** is there enough parallel work to fill the visible CUs, and which
resource caps residency?

| | gfx950 id (verdict) | gfx1250 id (`unvalidated`) |
|---|---|---|
| geometry | trace fields `Grid_Size`, `Workgroup_Size`, `VGPR_Count`, `Accum_VGPR_Count`, `SGPR_Count`, `LDS_Block_Size`, `Scratch_Size` | same field names, **not column-checked on MI450** (`trace_fields` note); `grid_wgs` |
| register cap | `occ_limit_regs` (formula-ok) | — (`ra_vgpr_full` is a stall rate, not a cap) |
| resident waves | `wave_occupancy` (formula-ok) | `wave_occupancy` (SPI-based, different formula) |
| fill | `cu_util` (formula-ok, scoped), `se_util` (formula-ok, provisional) | `wgp_util`, `active_wgps`, `spi_util` |
| why waves wait for resources | `spi_vgpr_starved`, `spi_lds_starved`, `spi_waveslot_starved`, `spi_res_stall` (formula-ok), `spi_scratch_stall` (untestable-here) | `res_no_alloc`, `ra_vgpr_full`, `ra_lds_full`, `ra_waveslot_full`, `ra_barrier_full`, `ra_tempspace_full` |
| spill | `scratch_spill` (formula-ok; a 0/1 flag) | — (Scratch_Size + compile report; PMC cannot isolate spill traffic) |

**Reading:**

- Start from `derived:` in `summary_<tag>.txt`: `workgroups`,
  `waves_per_workgroup`, `total_waves`, `workgroups_per_cu`. Waves per CU =
  `total_waves / cu_per_gpu`. Use the **visible** CU count (`agent_info`
  `Cu_Count`); partition modes change it.
- **Register cap (gfx950):** on rocprofv3 1.1.0 the trace `VGPR_Count` is the
  combined Arch-VGPR + AGPR pool **halved**; `occ_limit_regs` already doubles
  it. AGPRs share the pool, so moving accumulators to AGPR does not raise
  occupancy. SGPRs are a separate limit not covered by `occ_limit_regs`.
  The compiler's "Occupancy [waves/SIMD]" remark is a predicted upper bound;
  measured residency comes from `wave_occupancy` or ATT. `LDS_Block_Size` is
  static LDS only — dynamic LDS is invisible in the trace.
- **`cu_util` low-density bias (gfx950):** `SQ_BUSY_CU_CYCLES` counts wave
  *residency* summed over SIMDs, and the formula was validated on a
  4-waves-per-CU family. At 1–2 waves per CU it reads low while the CUs are in
  fact occupied. Always pair it with waves/CU and `wave_occupancy`.

  *Example:* `workgroups=256`, `waves_per_workgroup=1`, `cu_per_gpu=256` → 1
  wave/CU. `cu_util` = 24.57 %, `se_util` = 98.33 %, `wave_occupancy` =
  251.8 waves vs `total_waves` = 256. Read: every CU holds its one wave almost
  the whole time; the 24.6 % is the density bias, **not** idle CUs. The real
  finding is "1 wave per CU, 1 of 4 SIMDs used" — a parallelism question
  (Dimension 3 decides whether that matters).
- `wave_occupancy` (gfx950) is the device-wide time-averaged resident wave
  count. It needs `-E extra_counters.yaml` (the `_ACCUM` name is dropped
  otherwise) and is unreliable for kernels shorter than about 1 ms.
- `spi_*_starved` / `spi_res_stall` > 0 says which resource refused a wave
  launch; `spi_res_stall` is verified in SPX only.
- **gfx1250:** "CU" means different sizes in different sources (WGP vs SIMD
  pair); normalise WGP counts by **active** WGPs as kernel-wiki
  `runtime_variables` describes. wave32. `active_wgps` counts WGPs with a
  valid wave regardless of whether it does anything — residency, not
  utilisation. Do not apply the gfx950 ×2 VGPR rule.

**Helper output:** summary `geometry:` / `derived:` / `runtime vars:` lines;
headline rows `cu_util`, `se_util`, `wave_occupancy`, `occ_limit_regs`;
`metrics_<tag>.json` for `spi_*` / `ra_*`.

**kernel-wiki bottlenecks:** `low-cu-utilization` (gfx950) /
`low-occupancy` (gfx1250), `register-pressure`, `tail-effect`.

---

## Dimension 2 — Workgroup balance & tail

**Question:** do workgroups finish together, or does a partial last wave or a
few slow workgroups stretch the kernel?

| | gfx950 | gfx1250 |
|---|---|---|
| last-wave fill | `wave_quantization` (**open**, prose → helper `not-evaluable`) | `grid_wgs` + `active_wgps`, `wgp_util` |
| per-workgroup timing | none in PMC | none in PMC |
| MoE padding | `mfma_useful_ratio` (formula-ok on its calibration loop; placeholder → `not-evaluable`) | — |

**Reading:**

- **PMC is blind here.** Counters are per-dispatch totals: "half full the
  whole time" and "full, then a long tail" give the same sums. Evidence must
  come from a timeline:
  1. ATT per-wave start/end (`<label>-att-decoder-summary.csv`, `se*wv*.json`;
     [04 §6](04-helpers-and-outputs.md#6-att-outputs));
  2. in-kernel `s_memtime` stamps per workgroup;
  3. a kernel-trace size sweep: `kernel_ns` vs grid size, with steps at
     multiples of the concurrent capacity.
- **Last-wave arithmetic (do it by hand):** concurrent capacity
  `C = cu_per_gpu × wg_per_cu`, where `wg_per_cu` is set by the tightest of
  registers (`occ_limit_regs`), LDS (static + dynamic bytes) and wave slots.
  `r = workgroups mod C`. Only `0 < r` with small `r / C` indicates a partial
  last wave; `r = 0` is ambiguous (perfect fill and an empty tail both give
  0). With `workgroups < C` the whole kernel is one partial wave — that is
  Dimension 1, not a tail.
- Large variance of per-workgroup time → imbalance (`moe-load-imbalance`,
  `low-cu-utilization`), not quantization (kernel-wiki `refute` of
  `tail-effect`). For MoE, the per-expert row counts come from routing
  statistics, not PMC.

**Helper output:** `derived:` line (workgroups, `workgroups_per_cu`);
`wave_quantization` row (expect `OPEN / not-evaluable`); ATT summaries.

**kernel-wiki bottlenecks:** `tail-effect`, `low-cu-utilization` /
`low-occupancy`, `moe-load-imbalance` (gfx950 only).

---

## Dimension 3 — Instruction mix & stalls

**Question:** what does each wave execute, and what is it waiting for?

| | gfx950 id (verdict) | gfx1250 id (`unvalidated`) |
|---|---|---|
| issue rate | `ipc` (formula-ok) | `issue_stall_all`, `wave_ready` |
| mix | `valu_non_mfma_per_mfma`, `cvt_per_mfma`, `trans_per_mfma` (formula-ok) | `wmma_per_valu`, `exec_skip_share`, `exec_mask_change` |
| co-issue | `valu_coissue` (formula-ok), `valu_dual_issue` (**open**) | `valu_side_util` (A0: VOPD not counted) |
| wave time split | `wave_dep_wait`, `wave_issue_wait`, `wave_active` (**untestable-here**) | `wave_wait_cnt`, `wave_wait_any`, `wave_life` |
| per-pipe issue stalls | `lds_fifo_full`, `vmem_ta_fifo_full` (formula-ok, A/B delta only) | `issue_stall_valu`, `issue_stall_vmem`, `issue_stall_lds`, `issue_stall_salu`, `issue_stall_smem`, `issue_stall_tdm`, `vmem_arb_full` |
| latencies | `vmem_latency` (untestable-here), `lds_latency` (formula-ok) | `vmem_load_lat`, `lds_access_lat`, `smem_lat` |

**Reading:**

- **ATT first** for stalls ([att-first-diagnosis](../../../agent/method/att-first-diagnosis.md)).
  PMC wait shares say *that* waves waited, not on which `s_waitcnt`/barrier;
  compilers can widen a wait to `vmcnt(0)`, which only ISA/ATT shows. An ATT
  local stall share is not end-to-end time share. Without interpretable ATT,
  label conclusions "PMC-only".
- `ipc` is instructions per Σ-SIMD quad-cycle; it equals instructions per
  CU-cycle only at 4 waves/CU, and `SQ_INSTS` counts `s_waitcnt` / `s_nop`.
  Compare `ipc` within one kernel's A/B, not across kernels.
  *Example:* `ipc` 0.24 at 1 wave/CU is not comparable to a 4-wave kernel.
- `SQ_INSTS_VALU` includes MFMA; `valu_non_mfma_per_mfma` subtracts it. These
  ratios are `undefined` when `SQ_INSTS_MFMA = 0` — then read the raw
  `SQ_INSTS_VALU`, `SQ_INSTS_VALU_CVT` counts. *Example:*
  `valu_non_mfma_per_mfma` = 340.8 and `cvt_per_mfma` = 16 — hundreds of VALU
  instructions per MFMA (Dimension 4 continues).
- `wave_dep_wait` etc. are `untestable-here` on gfx950: units are confirmed
  but no calibrated band exists. Use them for direction in an A/B and as a
  pointer to ATT, never as a stand-alone verdict.
- gfx1250: `SQ_PERF_SEL_INST_CYCLES_VALU_WMMA` counts cycles, not
  instructions; on A0, `SQ_PERF_SEL_INST_CYCLES_VALU_SIDE` does not count
  VOPD/VOPD3, so the core/side split is distorted. Confirm the stepping first.

**Helper output:** headline `ipc`, `valu_non_mfma_per_mfma`, `cvt_per_mfma`,
`wave_dep_wait`; the rest in `metrics_<tag>.json`; ATT via kernel-wiki
`analyze.py`.

**kernel-wiki bottlenecks:** `pipeline-stalls`, `dtype-emulation` (gfx950),
`compute-bound` (scale/dequant chain), `lds-conflict` and `scalar-ifetch`
(gfx1250).

---

## Dimension 4 — Matrix cores (MFMA / WMMA) and the dtype path

**Question:** is the matrix pipe the critical resource, is it running the
intended dtype natively, and how far is it from the dtype's peak?

| | gfx950 id (verdict) | gfx1250 id (`unvalidated`) |
|---|---|---|
| pipe busy | `mfma_util` (formula-ok) | `wmma_pipe_util` |
| delivered rate vs peak | `mfma_f8_flops`, `mfma_f6f4_flops`, `mfma_bf16_flops` (formula-ok; peak expression in the formula note) | `wmma_flop_mix` (per-dtype values side by side, not summed) |
| per-instruction cost | `mfma_cycles_per_inst` (formula-ok) | — |
| dtype path | raw `SQ_INSTS_VALU_MFMA_MOPS_F8`, `…_F6F4`, `…_BF16`, `…_F16`, `SQ_INSTS_VALU_CVT` | raw `SQ_PERF_SEL_VALU_WMMA_FLOP_{FP4,FP6,FP8,BF16,FP16,FP32}` |
| useful vs executed | `mfma_useful_ratio` (needs `<dtype>` and the problem sizes: compute by hand) | — |
| dilution | `cvt_per_mfma`, `valu_non_mfma_per_mfma`, `valu_coissue` | `wmma_per_valu`, `valu_core_util` |

**Reading:**

- Rates use `kernel_ns` from a **profiled** dispatch and `max_sclk` (the
  maximum clock, not the run clock): read "% of peak" as mechanism evidence,
  not as a performance number.
- gfx950 MX-scale f8f6f4: any fp8 operand counts in `MOPS_F8`; fp6/fp4 in
  `MOPS_F6F4`; the `ld_scale` prefix word is in none of the instruction
  counters. Classical fp8×fp8 opcodes reach only half the f8f6f4 peak.
- **dtype-emulation signal:** on a kernel whose source dtype is fp8, `MOPS_F8`
  ≈ 0 while `SQ_INSTS_VALU_CVT` or `MOPS_F16`/`MOPS_BF16` is non-zero. The
  kernel's intended dtype comes from source/ISA, not from its name. Confirm
  with an ISA census (differential recompile), not PMC alone.

  *Example:* `SQ_INSTS_MFMA` = 65,536, `SQ_INSTS_VALU_MFMA_MOPS_F8` = 0,
  `…_F6F4` = 0, `SQ_INSTS_VALU_CVT` = 1,048,576 per dispatch; `mfma_util`
  = 0.061 %. MFMAs ran, but none were F8/F6F4; `MOPS_BF16`/`MOPS_F16` were
  **not collected**, so which dtype they used is unknown (missing ≠ zero).
  Next step: collect the `compute-mix` pass, check the ISA — then decide
  between `dtype-emulation` and `compute-bound (dequant/scale overhead)`.
  At 0.06 % pipe busy, the matrix pipe is not the limiter of this kernel as
  profiled.
- High `mfma_util` with high `cvt_per_mfma` / `valu_non_mfma_per_mfma` →
  scale/dequant chain competes with the MFMA stream (kernel-wiki triage rule).
- `valu_coissue` was validated with `v_fma_f32` only, and plateaus differ by
  MFMA shape — compare within one shape.
- gfx1250: WMMA FLOP weights were measured only for specific B0 shapes; A0
  weights must not be derived by simply halving them (kernel-wiki triage
  `followups`, `compute-dtype`).

**Helper output:** headline `mfma_util`, `cvt_per_mfma`; `mfma_*_flops` and
`mfma_cycles_per_inst` in `metrics_<tag>.json`; raw MOPS counts via
`counters_by_pass` and the CSV.

**kernel-wiki bottlenecks:** `compute-bound`, `dtype-emulation` (gfx950),
`moe-load-imbalance` (gfx950).

---

## Dimension 5 — Memory hierarchy

**Question:** which level moves the bytes, is it near its achievable limit,
and is access efficient (coalescing, reuse, LDS conflicts, spills)?

| Level | gfx950 id (verdict) | gfx1250 id (`unvalidated`) |
|---|---|---|
| vL1D / GL0 | `vl1d_hit_approx`, `coalescing`, `l1_pending_stall` (formula-ok) | `gl0_hit`, `gl0_capacity_stall`, `gl0_lfifo_stall` |
| L2 | `l2_hit`, `streaming_req_frac` (formula-ok) | `gl2_hit`, `gl2_rd_miss`, `gl2_util`, `gl2_tag_stall` |
| L2 → fabric / HBM | `l2_fabric_read_bw`, `l2_fabric_write_bw`, `hbm_read_bw`, `remote_read_bw`, `dram_read_frac`, `dram_write_frac`, `fabric_read_latency`, `hbm_read_stall`, `fabric_read_stall` (**all reference-only**) | `hbm_rd_bytes`, `hbm_wr_bytes`, `remote_rd_bytes`, `ea_dram_stall`, `gl2_ea_rd_lat` |
| VMEM latency | `vmem_latency` (untestable-here) | `vmem_load_lat` |
| LDS | `lds_bank_conflict_rate`, `lds_latency` (formula-ok) | `lds_bank_conflict`, `lds_access_lat`, `lds_stall` |
| global→LDS direct | `lds_dma_waves` (formula-ok) | `tdm_dma_wavefronts`, `async_load_bytes` |
| translation | — | `utcl0_hit`, `utcl1_hit`, `utcl0_thrash` |
| spill | `scratch_spill` + `Scratch_Size` | `Scratch_Size` (trace) |

**Reading:**

- **GC-side proxy.** On gfx950 rocprofv3 sees only graphics-core PMC; every
  `TCC_EA0_*`-based metric is the L2→EA request side, not a DRAM-controller
  or fabric counter. Use it for A/B direction; a bandwidth conclusion needs a
  timing A/B against a **measured achievable** HBM rate on that box, not the
  nameplate. On the stage-0 node `TCC_EA0_RDREQ_32B` was never emitted and the
  64B term was not provoked; write bandwidth needs `TCC_EA0_WRREQ_64B_sum`
  (pass `mem-fabric-3`) — if absent the write side is unknown, not 0.
- gfx1250 byte counters (`hbm_rd_bytes` …) are **bytes, not rates**; and under
  counter replay power pressure does not accumulate, so two configurations
  that differ in standalone bandwidth can look alike in PMC (kernel-wiki
  `pmc_blind` of `memory-bound`). Power/clock behaviour needs
  `mi450-pm-capture`.
- `l2_hit`: UC reads count as misses per the MI350 perfmon text — UC-heavy
  kernels are outside the metric's supported scope. *Example:* `l2_hit` =
  84.78 % (pmc_1), `dram_read_frac` = 100 % (pmc_2, reference-only).
- `vl1d_hit_approx` omits atomic requests (wrong for atomic-heavy kernels);
  `coalescing` assumes dword accesses (width-blind for others).
- `lds_bank_conflict_rate` is "% of the b32 worst case": its maximum depends
  on the access width — compare only within one width.
- `streaming_req_frac` does not prove an NT hint engaged; that needs the ISA
  bit plus an A/B that changes only that bit.
- `lds_dma_waves` > 0 means a direct global→LDS path engaged
  (`TA_BUFFER_READ_LDS_WAVEFRONTS_sum` for buffer, `TA_FLAT_READ_LDS_WAVEFRONTS_sum`
  for global loads).
- Roofline placement: arithmetic intensity needs FLOPs (Dimension 4) and
  bytes from the same pass; with reference-only bytes the point is a
  reference. Empirical roofs: [roofline_on_mi](../../mi355-profiling/references/roofline_on_mi.md).

**Helper output:** headline `l2_hit`, `vl1d_hit_approx`, `coalescing`,
`lds_bank_conflict_rate`, `l2_fabric_read_bw`, `hbm_read_bw`; the rest in
`metrics_<tag>.json`. Expect many `missing` here: triage passes collect few
memory counters (`--emit-pmc memory-bound` adds them).

**kernel-wiki bottlenecks:** `memory-bound`, `pipeline-stalls` (latency, not
bandwidth); gfx1250 also `lds-conflict`, `tdm-async`, `multicast-cluster`,
`translation-tlb`.

---

## Dimension 6 — Dispatch timeline & launch overhead

**Question:** is the time inside the kernel at all, and is it stable across
dispatches?

| | gfx950 | gfx1250 |
|---|---|---|
| kernel duration | `kernel_ns` (formula-ok; caveat: one rocprofv3 session per node) | `kernel_ns` |
| host residue | `host_gap` (untestable-here, prose → `not-evaluable`) | — (launch-bound secondaries: `cpc_util`, `wave_dispatch_rate`, `spi_thread_dispatch_rate`, `cpc_prealloc_stall`, `wave_commit_latency`) |

**Reading:**

- `duration_ns_profiled` pools every pass; read `cv_pct`, `min`, `max`, and
  check the first dispatch of each pass. *Example:* median 1.40 ms, max
  1.687 ms; the first dispatch of each pass is 1.682 / 1.682 / 1.687 ms, the
  next ones ≈ 1.40 ms — the max and much of the 2.1 % CV are first-call
  effects. Say so instead of quoting the max.
- **Gaps between dispatches** are not computed by the helpers; compute them
  from `rocprof_io` (sort by `start_ns`, `next.start_ns − prev.end_ns`) on a
  **trace-only** capture. In PMC passes the gap is a collection artifact.
  *Example:* median gap 126 µs (pmc_1), 140 µs (pmc_2), 56 µs (pmc_3) for the
  same program — it depends on the counter set.
- `host_gap` (wall time per call − Σ `kernel_ns`) needs a host-side wall time
  and `--runtime-trace` / HIP API trace
  ([trace_analysis](../../mi355-profiling/references/trace_analysis.md)).
  Launch-bound is confirmed when wall time barely changes with problem size
  and host time ≫ kernel time; first measure the empty-launch / graph-replay
  floor.
- **Profiled timing is not a performance result.** Any speed claim needs the
  unprofiled A/A–A/B protocol ([performance](../../../agent/method/performance.md)):
  correctness first, warm-up, repeats, interleaving, central tendency plus
  dispersion, no min-of-N ranking, same environment.

**Helper output:** summary `profiled duration ns:` line; `kernel_ns` row;
`compare_<a>_vs_<b>.txt` duration ratio (diagnostic only).

**kernel-wiki bottlenecks:** `launch-bound`.

---

## Cross-dimension synthesis

After the six walks, write one sentence that joins them. It must name the
limiter, the 2–4 values that support it (with unit and verdict), the
dimension that rules out the main alternative, and what is still unknown:

> **`<kernel>` (`<shape>`, `<arch>`) is limited by `<mechanism>`:**
> `<metric>` = `<value unit>` [`<verdict>`] and `<metric>` = `<value>` [`<verdict>`]
> (Dimension `<n>`), while `<alternative>` is unlikely because `<metric>` =
> `<value>` (Dimension `<m>`). **Not established:** `<what PMC is blind to /
> missing metric>` — `<the capture or ATT that would settle it>`.

Example shape (from the worked numbers; still a hypothesis):

> At this launch shape the kernel runs one wave per CU (`total_waves` = 256 on
> 256 CUs; `wave_occupancy` = 251.8 [formula-ok]) and spends hundreds of
> non-MFMA VALU instructions per MFMA (`valu_non_mfma_per_mfma` = 340.8,
> `cvt_per_mfma` = 16 [formula-ok]) with the matrix pipe almost idle
> (`mfma_util` = 0.061 % [formula-ok]); `cu_util` = 24.6 % is the
> low-density bias, not idle CUs. **Not established:** the MFMA dtype
> (`MOPS_BF16/F16` not collected) and where waves wait (no ATT;
> `wave_dep_wait` not collected).
