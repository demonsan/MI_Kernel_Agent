# 08 — Counter and metric names: where they come from

Counter names differ between GPU generations, between ROCm releases, and
between the ROCm built-in definitions and the ones a skill bundles. This
skill **does not keep its own list**: every name comes from one of the
sources below, and a name not found there is not used.

| Generation | Counter names | Metric ids + formulas | Verdicts |
|---|---|---|---|
| gfx950 (MI350 / MI355X) | rocprofiler-compute gfx950 `sdk_config` names, as extracted into kernel-wiki [`mi350_bottleneck_pmc.json`](../../kernel-wiki/data/mi350_bottleneck_pmc.json) `counters` (104 entries); background: [rocprofv3_counters.md](../../mi355-profiling/references/rocprofv3_counters.md) | same JSON, `metrics` (48) | per metric: `formula-ok` / `reference-only` / `untestable-here` / `open` / `formula-wrong`; per counter: `confirmed`, `functional`, `semantic-note`, `not-exercised`, … or none |
| gfx1250 (MI450 / MI430) | `skills/mi450-pmc-collect/counters/config.yaml` (5768 gfx1250 entries) and its lists [`counters/*.txt`](../../mi450-pmc-collect/counters/); kernel-wiki [`mi450_bottleneck_pmc.json`](../../kernel-wiki/data/mi450_bottleneck_pmc.json) `counters` (309 entries, all `config-defined`) | same JSON, `metrics` | every metric `unvalidated` |

kernel-wiki rule: **`event_name: null` means unknown.** The MI400 spec-side
records in `kernel-wiki/data/pmc.json` are all `unbound` with
`event_name: null`; they describe what the hardware has, not what rocprofv3
accepts. Never turn one into a counter name, selector or encoding.
[`mi450_spec_to_toolchain.json`](../../kernel-wiki/data/mi450_spec_to_toolchain.json)
is a hand-made spec ↔ toolchain mapping with per-row confidence, not a
binding.

---

## gfx950 naming

```bash
cd skills/kernel-wiki
python scripts/bottleneck_pmc.py --counter TCC_HIT_sum --json   # definition, expression, verdict
python scripts/bottleneck_pmc.py --metric l2_hit --json         # formula, counters, same_pass, verdict
```

- **Raw block counters** — e.g. `SQ_INSTS_VALU`, `SQ_VALU_MFMA_BUSY_CYCLES`,
  `GRBM_GUI_ACTIVE`, `TCC_HIT`. Per-instance counters (TCC channels, TCP
  per CU) are summed into one CSV value by rocprofv3.
- **`_sum` derived names** — e.g. `TCC_HIT_sum`, `TCP_TOTAL_CACHE_ACCESSES_sum`,
  `TA_TOTAL_WAVEFRONTS_sum`: defined as `reduce(<raw>, sum)` in the gfx950
  config. kernel-wiki metrics use the `_sum` form; collect that name. The
  instance count changes with the partition mode.
- **`_ACCUM` names** — e.g. `SQ_LEVEL_WAVES_ACCUM`, `SQ_INST_LEVEL_VMEM_ACCUM`:
  `accumulate(<level>, HIGH_RES)`. rocprofv3 1.1.0 silently drops them unless
  defined with `-E` [`extra_counters.yaml`](../../kernel-wiki/references/mi350-pmc-passes/extra_counters.yaml);
  put at most one `_ACCUM` per pass and never next to its raw level counter.
- **GRBM per-XCD** — raw `GRBM_GUI_ACTIVE` (and `GRBM_SPI_BUSY`) is the sum
  over all XCDs, idle ones included. kernel-wiki formulas use
  `GRBM_GUI_ACTIVE_PER_XCD` = raw / `num_xcd`; the helper evaluates it that
  way and records the assumption. GRBM ticks near, but not at, the shader
  clock — do not convert it to time with `max_sclk`.
- **GC-side scope** — `TCC_EA0_*` are L2→EA request counts inside the
  graphics core, not DRAM-controller or fabric counters; every metric built
  on them is `reference-only`.
- **Kernel-trace fields** (`Grid_Size`, `Workgroup_Size`, `VGPR_Count`,
  `Accum_VGPR_Count`, `SGPR_Count`, `LDS_Block_Size`, `Scratch_Size`,
  `Start_Timestamp`, `End_Timestamp`) cost no PMC slot. On rocprofv3 1.1.0
  `VGPR_Count` is half the combined VGPR+AGPR pool and `LDS_Block_Size` is
  static LDS only. Other versions may spell columns differently — read the CSV
  header (`rocprof_io` reads by header name and splits `Grid_Size_X/Y/Z`).
- **Slot budget per pass** — kernel-wiki `block_budget.gfx950` (e.g. SQ 8,
  TCP 4, TCC 4, GRBM 2). The validated pass groupings are in
  `bottleneck_pmc.py --emit-pmc <bottleneck>` and
  [`references/mi350-pmc-passes/`](../../kernel-wiki/references/mi350-pmc-passes/).

## gfx1250 naming

- **Definitions file.** `ROCPROFILER_METRICS_PATH` must point at the
  **directory** holding `config.yaml` (the filename is fixed). Without it
  rocprofv3 does not know the names, exits 0 and writes nothing.
  `skills/mi450-pmc-collect/scripts/pmc_run.sh` sets it; VMP registers must be
  armed (`vmp_setup.sh`) or whole blocks read 0 with no error.
- **Two levels of names.** Raw events (`SQ_PERF_SEL_*`, `GL2C_PERF_SEL_*`,
  `TX_PERF_SEL_*`, `SPI_PERF_*`, …) and config-defined derived metrics
  (`XDLPipelineUtil`, `SQWaitCountWavesPct`, `GL2CLookupHitRate`, …) whose
  expressions use `reduce(…, max|sum)`. kernel-wiki metric ids name the
  derived metric they mirror in their `counters` field:

  ```bash
  python scripts/bottleneck_pmc.py --arch mi450 --metric wmma_pipe_util --json   # counters: ["XDLPipelineUtil"]
  ```

  Collect the derived name; its value arrives in the CSV under that name. The
  helper cannot rebuild `reduce(X, max)` from aggregated raw counters
  ([04 §3](04-helpers-and-outputs.md#known-limits-of-the-current-helpers)).
- **Lists.** `counters/sanity_pmc.txt` (6 names, 1 group — run first),
  `mi450_important_counters.txt` (3496 / 52 groups), `mi450_pmc.txt`
  (4863 / 89 groups). Use `pmc_run.sh -g` for multi-process workloads.
- **ROCm built-in vs bundled.** The built-in set exposes aggregate names
  (e.g. `GL2C_EA_RDREQ`, `…_32B_sum`); the bundled `config.yaml` exposes raw
  `PERF_SEL` events. `rocprofv3-avail` overwrites `ROCPROFILER_METRICS_PATH`
  with the ROCm path, so its listing shows only built-ins — a mismatch with
  what collection accepts is expected.
- **Stepping.** A0 and B0 data are not comparable; confirm the stepping before
  collecting (mi450 `collection_notes`).
- **Trace fields** — same column names are expected but kernel-wiki marks
  them not column-checked on MI450; print the header first and do not carry
  over the gfx950 VGPR ×2 rule.

## Verifying availability before collection

```bash
rocprofv3 -L > avail.txt                                   # on the target node and toolchain
cd skills/kernel-wiki
python scripts/bottleneck_pmc.py --check-avail avail.txt   # gfx950 plan names missing from avail.txt
python scripts/bottleneck_pmc.py --arch mi450 --check-avail avail.txt
```

The gfx950 runtime binding was verified once (MI355X, rocprofv3 1.1.0,
ROCm 7.2.4); any other node or toolchain needs this check. On gfx1250 an
`-L` listing may reflect only built-in names (see above): the decisive test
is a `sanity_pmc.txt` collection with the bundled definitions that yields
non-empty CSV rows. A name that is absent from the listing is "not
available here", not "zero".

---

## Most-used metric ids per dimension

Verdicts as recorded in kernel-wiki at the time of writing — re-check with
`bottleneck_pmc.py --metric <id>`, which is authoritative.

| Dimension | gfx950 id | Unit | Verdict | gfx1250 id → collected name (all `unvalidated`) |
|---|---|---|---|---|
| 1 geometry / occupancy | `occ_limit_regs` | waves/SIMD | formula-ok | — (trace fields) |
| | `wave_occupancy` | waves | formula-ok | `wave_occupancy` → `SPIWaveOccupancyPerSE` |
| | `cu_util` | % | formula-ok (4-wave/CU scope) | `wgp_util` → `WGPUtil` |
| | `se_util` | % | formula-ok (provisional) | `active_wgps` → `ActiveWGPs` |
| | `spi_vgpr_starved` | % | formula-ok | `ra_vgpr_full` → `SPIResourceAllocVGPRFullFailureRate` |
| | `spi_lds_starved` | % | formula-ok | `ra_lds_full` → `SPIResourceAllocLDSFullFailureRate` |
| | `spi_res_stall` | % | formula-ok (SPX only) | `res_no_alloc` → `SPIResourceNoAllocRate` |
| | `scratch_spill` | flag | formula-ok | — |
| 2 balance / tail | `wave_quantization` | fraction | **open** | `grid_wgs` (trace) |
| | `mfma_useful_ratio` | ratio | formula-ok (calibration loop only) | — |
| 3 mix / stalls | `ipc` | inst/cycle | formula-ok | `issue_stall_all` → `SQInstIssueStallRate` |
| | `valu_non_mfma_per_mfma` | ratio | formula-ok | `wmma_per_valu` (raw SQ_PERF_SEL ratio) |
| | `cvt_per_mfma` | ratio | formula-ok | — |
| | `valu_coissue` | % | formula-ok | `valu_side_util` |
| | `valu_dual_issue` | % | **open** | — |
| | `wave_dep_wait` | fraction | untestable-here | `wave_wait_cnt` → `SQWaitCountWavesPct` |
| | `wave_issue_wait` | fraction | untestable-here | `wave_wait_any` → `SQWaitStateWavesPct` |
| | `wave_active` | fraction | untestable-here | `wave_ready` → `SQReadyStateWavesPct` |
| | `lds_latency` | cycles | formula-ok | `lds_access_lat` → `LDSAccessLatency` |
| | `vmem_latency` | cycles | untestable-here | `vmem_load_lat` → `VMemLoadLatency` |
| 4 matrix cores | `mfma_util` | % | formula-ok | `wmma_pipe_util` → `XDLPipelineUtil` |
| | `mfma_f8_flops`, `mfma_f6f4_flops`, `mfma_bf16_flops` | GFLOP/s | formula-ok | `wmma_flop_mix` (raw `SQ_PERF_SEL_VALU_WMMA_FLOP_*`) |
| | `mfma_cycles_per_inst` | cycles/inst | formula-ok | `valu_core_util` → `CMACCPipelineUtil` |
| | `trans_per_mfma` | ratio | formula-ok | — |
| 5 memory | `l2_hit` | % | formula-ok | `gl2_hit` → `GL2CLookupHitRate` |
| | `vl1d_hit_approx` | % | formula-ok | `gl0_hit` → `TCPLookupHitRate` |
| | `coalescing` | % | formula-ok | — |
| | `l1_pending_stall` | % | formula-ok | — |
| | `lds_bank_conflict_rate` | % of b32 worst case | formula-ok | `lds_bank_conflict` → `LDSBankConflictStallRate` |
| | `lds_dma_waves` | wavefronts | formula-ok | `tdm_dma_wavefronts` → `TX_PERF_SEL_VCA_TENSOR_DMA_WAVEFRONT` |
| | `streaming_req_frac` | % | formula-ok | — |
| | `l2_fabric_read_bw`, `l2_fabric_write_bw` | GB/s | reference-only | — |
| | `hbm_read_bw`, `dram_read_frac`, `dram_write_frac` | GB/s, % | reference-only | `hbm_rd_bytes` → `GL2C_EAHBMRdBW`, `hbm_wr_bytes` → `GL2C_EAHBMWrBW` (bytes) |
| | `hbm_read_stall`, `fabric_read_stall`, `fabric_read_latency` | %, cycles | reference-only | `ea_dram_stall` → `GCEA_SDP_DRAMStall` |
| 6 timeline | `kernel_ns` | ns | formula-ok | `kernel_ns` (trace) |
| | `host_gap` | ns | untestable-here (prose) | — (launch-bound: `cpc_util`, `wave_dispatch_rate`) |

No `formula-wrong` metric is currently in the gfx950 set; if one appears,
the helper tags it `WRONG` and the report must not use it.
