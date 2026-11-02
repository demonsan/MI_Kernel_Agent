# 06 — Diagnosis playbook: signal → kernel-wiki bottleneck

Read this after the six-dimension walk ([05](05-analysis-dimensions.md)).
This file does **not** hold formulas, thresholds or technique tables — those
live in kernel-wiki and change there. It tells you which kernel-wiki
bottleneck an observed signal points to, which helper line to look at, what
confirms or refutes it, and where PMC is blind.

```bash
cd skills/kernel-wiki
python scripts/bottleneck_pmc.py <id>              # gfx950 (default --arch mi350)
python scripts/bottleneck_pmc.py --arch mi450 <id> # gfx1250
python scripts/get_page.py <page-id>
```

**Generation status.** gfx950 (`mi350`) metrics carry hardware-calibrated
verdicts from stage-0 on MI355X / rocprofv3 1.1.0 (scope: that node and
toolchain). gfx1250 (`mi450`) formulas are all **`unvalidated`** and its
triage thresholds are explicitly uncalibrated: on gfx1250 every pattern below
is at most a direction to test with a same-kernel A/B, and must be reported
as such. Confirm the stepping (A0 vs B0) before comparing gfx1250 numbers.

Most kernels match two to four patterns. Rank them with the template at the
end, not by the order they were found.

---

## Map

| # | Observed signal (where you see it) | gfx950 id | gfx1250 id | Wiki page id |
|---|---|---|---|---|
| A | few workgroups / waves per CU (`derived:`), fill metrics low and confirmed against density | `low-cu-utilization` | `low-occupancy` | `mi350-bottleneck-low-cu-utilization` / `mi450-bottleneck-low-occupancy` |
| B | partial last wave (hand-computed `r / C`), uniform per-WG time | `tail-effect` | `tail-effect` | `mi350-bottleneck-tail-effect` / `mi450-bottleneck-tail-effect` |
| C | grouped/MoE GEMM, uneven per-expert rows, padding | `moe-load-imbalance` | — (no id; use A/B pages + routing stats) | `mi350-bottleneck-moe-load-imbalance` |
| D | residency capped by VGPR/AGPR/SGPR/LDS, `Scratch_Size > 0` | `register-pressure` | `register-pressure` | `mi350-bottleneck-register-pressure` / `mi450-bottleneck-register-pressure` |
| E | matrix pipe busy and near its dtype peak, or busy but diluted by VALU/CVT | `compute-bound` | `compute-bound` | `mi350-bottleneck-compute-bound` / `mi450-bottleneck-compute-bound` |
| F | low-precision kernel whose MFMA dtype counters do not match the intended dtype | `dtype-emulation` | — (check via `compute-bound` + `wmma_flop_mix`) | `mi350-bottleneck-dtype-emulation` |
| G | bytes moved near the measured achievable rate | `memory-bound` | `memory-bound` | `mi350-bottleneck-memory-bound` / `mi450-bottleneck-memory-bound` |
| H | matrix pipe and bandwidth both low, waves mostly waiting | `pipeline-stalls` | `pipeline-stalls` | `mi350-bottleneck-pipeline-stalls` / `mi450-bottleneck-pipeline-stalls` |
| I | LDS bank / address conflicts | (secondary of `pipeline-stalls`) | `lds-conflict` | `mi350-bottleneck-pipeline-stalls` / `mi450-bottleneck-lds-conflict` |
| J | kernel time small relative to wall time per call | `launch-bound` | `launch-bound` | `mi350-bottleneck-launch-bound` / `mi450-bottleneck-launch-bound` |
| K | gfx1250 only: TDM/async expected but absent; multicast downgraded; translation misses; icache misses | — | `tdm-async`, `multicast-cluster`, `translation-tlb`, `scalar-ifetch` | `mi450-bottleneck-<id>` |

kernel-wiki names its `data/<arch>_bottleneck_pmc.json` as the source of
truth and renders the mi350 pages from it; if a page and the JSON disagree,
the JSON wins. The JSON's `kernelwiki` field (`pattern-…`) is not a
resolvable page id in this repository — use the ids in the last column.

---

## How to read one pattern

For every candidate:

1. Open `bottlenecks_<tag>.md` at that id: it lists each primary/secondary
   metric with value **and verdict** (or the status explaining why it is
   absent), then kernel-wiki's `confirm`, `refute` and `pmc_blind` text.
2. Check the verdicts before the values. A pattern resting only on
   `reference-only`, `untestable-here`, `open` or `unvalidated` metrics is a
   hypothesis that needs corroboration (ATT, controlled change, timing A/B).
3. Missing primary metrics → the pattern is **untested**, not refuted. The
   next pass is `bottleneck_pmc.py --emit-pmc <id>`.
4. Read `pmc_blind` and decide whether ATT, `s_memtime`, routing statistics,
   an ISA census or a runtime trace is needed to close it.

---

## A — Underfilled CUs / WGPs

- **Look at:** `derived:` (`workgroups`, `total_waves`, `workgroups_per_cu`);
  headline `cu_util`, `se_util`, `wave_occupancy`; gfx1250 `wgp_util`,
  `active_wgps` in `metrics_<tag>.json`.
- **Confirms:** fewer workgroups than the concurrent capacity, together with
  a fill metric that is low *after* the density check ([05 §1](05-analysis-dimensions.md#dimension-1--launch-geometry-occupancy--cu-fill)).
- **Refutes:** fill near full yet still slow → move to E, G, H. On gfx950 a
  low `cu_util` with `wave_occupancy ≈ total_waves` at 1–2 waves/CU is the
  known low-density bias, not idle CUs.
- **PMC blind:** "half full all the time" vs "full, then empty" — needs a
  timeline (ATT / `s_memtime`).
- **gfx1250:** `active_wgps` counts WGPs holding a wave whether or not it
  works; normalise by active WGPs.

## B — Tail / wave quantization

- **Look at:** `derived:` line; `wave_quantization` row (gfx950: `OPEN /
  not-evaluable` — compute `r = workgroups mod C` by hand); gfx1250 `grid_wgs`.
- **Confirms:** `0 < r` and `r / C` small, uniform per-workgroup duration,
  and a timeline whose last segment has few active CUs.
- **Refutes:** large per-workgroup duration variance → C (imbalance), not
  quantization. `r = 0` decides nothing.
- **PMC blind:** completely; the last-wave occupancy never appears in PMC.
  Kernel-trace size sweeps or ATT are the evidence.

## C — Load imbalance (MoE / grouped GEMM)

- **Look at:** `mfma_useful_ratio` (helper: `not-evaluable` — fill `<dtype>`
  and Σ Mₑ·N·K by hand from routing stats), `cu_util`, profiled duration
  spread across dispatches with different routing.
- **Confirms:** executed/useful > 1 (padding) — note kernel-wiki calibrated
  this only on an unpadded BF16 loop, so ">1 means padding" is inferred — or
  workgroup timestamps with a long-running expert.
- **Refutes:** ratio ≈ 1 and fill high → treat as E or G.
- **PMC blind:** per-expert distribution; needs routing statistics and
  per-workgroup timestamps.

## D — Register / resource pressure

- **Look at:** `geometry:` (`VGPR_Count`, `Accum_VGPR_Count`, `SGPR_Count`,
  `LDS_Block_Size`, `Scratch_Size`); `occ_limit_regs`, `scratch_spill`,
  `spi_vgpr_starved`, `spi_lds_starved`, `spi_waveslot_starved`
  (gfx950); `ra_vgpr_full`, `ra_lds_full`, `res_no_alloc` (gfx1250).
- **Confirms:** `Scratch_Size > 0` with spill in the ISA, or a starvation
  metric > 0 with that resource the tightest cap.
- **Refutes:** low occupancy while the matrix pipe is already saturated —
  occupancy is then not the limiter (kernel-wiki records several ~1.00x
  results for raising it).
- **PMC blind:** register counts come from the trace; spill traffic mixes
  with ordinary global traffic. The compiler occupancy remark is an upper
  bound; measured residency is `wave_occupancy` or ATT. SGPR limits are not in
  `occ_limit_regs`. gfx1250: do not apply the gfx950 VGPR ×2 rule.

## E — Compute-bound / matrix pipe not at peak

- **Look at:** `mfma_util`, `mfma_*_flops`, `mfma_cycles_per_inst`,
  `cvt_per_mfma`, `valu_non_mfma_per_mfma`, `valu_coissue` (gfx950);
  `wmma_pipe_util`, `wmma_flop_mix`, `wmma_per_valu`, `valu_core_util`
  (gfx1250, read from the config-defined names — [04 §3](04-helpers-and-outputs.md#known-limits-of-the-current-helpers)).
- **Confirms:** matrix pipe busy high and fabric traffic low; if dilution
  ratios are large, the scale/dequant chain is the work to cut, not the MFMA.
- **Refutes:** matrix pipe busy low → not compute; `MOPS_F8 ≈ 0` on an fp8
  kernel → F.
- **PMC blind:** whether the MFMA shape is the best one and whether MFMA and
  memory interleave — ISA diff and ATT.

## F — Dtype emulation / VALU-bound conversion (gfx950)

- **Look at:** raw `SQ_INSTS_VALU_MFMA_MOPS_F8`, `…_F6F4`, `…_BF16`, `…_F16`,
  `SQ_INSTS_VALU_CVT`, `SQ_INSTS_MFMA` in the CSV (`counters_by_pass` tells
  which pass holds them); `cvt_per_mfma`, `valu_non_mfma_per_mfma`.
- **Confirms:** an fp8 kernel (dtype from source/ISA) with `MOPS_F8 ≈ 0`
  while CVT or F16/BF16 MOPS are non-zero, plus an ISA census locating the
  converts (differential recompile; prologue / main loop / epilogue).
- **Refutes:** `MOPS_F8` consistent with 2·M·N·K → not emulated; continue at E
  (scale chain).
- **Traps:** when `SQ_INSTS_MFMA = 0` the ratios are `undefined` — report NA,
  read the raw counts. A F16/BF16 MOPS counter that was not collected is
  unknown, not zero. Some toolchains warn about non-native fp8 flavours —
  check compiler output before assuming silent emulation.
- **gfx1250:** no separate id; use the `compute-dtype` follow-up
  (`wmma_flop_mix` lands in the expected precision or not).

## G — Memory-bound

- **Look at:** `l2_hit`, `vl1d_hit_approx`, `coalescing`, `l2_fabric_read_bw`,
  `l2_fabric_write_bw`, `hbm_read_bw`, `dram_read_frac`, `hbm_read_stall`
  (gfx950); `gl2_hit`, `gl2_rd_miss`, `hbm_rd_bytes`, `hbm_wr_bytes`,
  `ea_dram_stall` (gfx1250).
- **Confirms:** read + write traffic close to a **measured achievable** HBM
  rate on this box, with credit stalls rising — all GC-side proxies on
  gfx950, so the decisive evidence is a timing A/B that cuts bytes.
- **Refutes:** traffic far below achievable while waves mostly wait → H.
- **PMC blind:** `TCC_EA0_*` are request-side counts inside the graphics
  core, not DRAM-controller counters; fabric traffic mixes DRAM, remote and
  IO. Write bandwidth needs its own pass. gfx1250: replay hides power/clock
  effects, so a large standalone bandwidth difference can shrink to noise in
  PMC — use `mi450-pm-capture` for clocks.

## H — Pipeline stalls / latency-bound

- **Look at:** `wave_dep_wait`, `wave_issue_wait`, `wave_active`,
  `vmem_latency`, `lds_latency`, `l1_pending_stall` (gfx950);
  `wave_wait_cnt`, `wave_wait_any`, `wave_ready`, `issue_stall_*`,
  `vmem_load_lat` (gfx1250). Then the ATT outputs.
- **Confirms:** dependency wait dominates wave time together with high VMEM
  or LDS latency; double-buffering that makes it slower points to a
  dependency chain rather than load latency.
- **Refutes:** active share dominates → issue/compute-bound → E.
- **PMC blind:** which `s_waitcnt` / barrier, and whether the compiler widened
  a wait to `vmcnt(0)`. **ATT first**
  ([att-first-diagnosis](../../../agent/method/att-first-diagnosis.md)); the
  gfx950 wave-time metrics are `untestable-here`, so a PMC-only stall
  diagnosis must say "PMC-only".

## I — LDS conflicts

- **Look at:** `lds_bank_conflict_rate`, `lds_fifo_full` (A/B delta),
  `lds_latency` (gfx950); `lds_bank_conflict`, `lds_segment_conflict`,
  `lds_stall`, `issue_stall_lds` (gfx1250).
- **Confirms:** conflict rate high **within one access width** and an
  LDS-heavy critical path in ATT.
- **Refutes:** conflicts present but the critical path is elsewhere — fewer
  conflicts may not shorten it.
- **PMC blind:** which `ds_` instruction and access pattern — ATT or a
  controlled source experiment.

## J — Launch-bound

- **Look at:** `profiled duration ns:` vs host wall time per call; gaps from a
  trace-only capture ([05 §6](05-analysis-dimensions.md#dimension-6--dispatch-timeline--launch-overhead)).
- **Confirms:** wall time nearly flat across problem sizes and host time ≫
  `kernel_ns`, measured against an empty-launch / graph-replay floor.
- **Refutes:** `kernel_ns` dominates wall time → device-side; restart triage.
- **PMC blind:** entirely — the cost is outside the kernel. Needs
  `--kernel-trace --runtime-trace` or a HIP API trace, and unprofiled wall
  time.

## K — gfx1250-only families

`tdm-async` (expected TDM/async path shows zero `tdm_dma_wavefronts` /
`async_load_bytes`), `multicast-cluster` (`multicast_downgrade` > 0 or
multicast bytes far below unicast), `translation-tlb` (low `utcl0_hit` /
`utcl1_hit` with `utcl0_thrash` > 0), `scalar-ifetch` (low `icache_hit`, high
`ifetch_lat`). Each has a dedicated follow-up pass in
`bottleneck_pmc.py --arch mi450 --triage` (`followups`). For `tdm-async` and
`multicast-cluster`, kernel-wiki warns that misusing `workgroup_mask ≠ 0`
outside a cluster can hang or corrupt data on MI450/MI430 — a correctness
issue PMC will not reveal.

---

## Ranking template

Rank 3–5 directions by **evidence strength × expected impact**. A long list
dilutes the signal.

Evidence strength (state which applies):

| Level | What supports it |
|---|---|
| strong | `formula-ok` metrics agree **and** an independent observation agrees (ATT localisation, ISA census, controlled change, timing A/B) |
| medium | `formula-ok` metrics only (PMC-only), or one strong independent observation |
| weak | rests on `reference-only` / `untestable-here` / `open` / `unvalidated` metrics or on inference |

Impact: what share of the kernel's (unprofiled) time the mechanism can
plausibly remove, argued from the evidence — e.g. the tail's share of the
timeline, the bytes a change avoids against the achievable rate.

```text
Priority N — <direction, concretely: which code / launch parameter changes>
  Pattern / kernel-wiki id: <id> (<arch>), page <arch>-bottleneck-<id>
  Evidence: <metric> = <value unit> [<verdict>], <metric> = … ; ATT/ISA: <observation or "none">
            Strength: <strong|medium|weak>, because <…>
  kernel-wiki technique card: <card file> — measured <effect> [<effective|no-gain|negative>]
            on <its kernel family, shape, baseline>; matching negative cards: <… or none>
  Expected effect here (hypothesis): <direction and rough size> on <workload bucket>
  Falsifier: <PMC direction that must move> and <unprofiled timing direction>;
            if <metric> does not move, the lever did not fire
  Effort / risk: <low|medium|high>; <correctness, register, LDS or bottleneck-shift risk>
```

Rules:

- **A technique card's effect is somebody else's kernel.** kernel-wiki
  technique effects were measured on other kernels, shapes and baselines.
  Quote them with their scope as a hypothesis — never as a prediction for
  this kernel. Cards marked `no-gain` or `negative` are evidence too: list
  the ones that match your situation.
- One lever per priority; combined changes are a new candidate, measured
  separately.
- Every expected effect has a falsifier stated **before** the change.
- The final word on "faster" is an unprofiled A/A–A/B with correctness first
  ([performance](../../../agent/method/performance.md)); the author of a
  change does not certify it.
