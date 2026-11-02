# Applied: mi350-bottleneck-pmc-stage0-feedback (section A)

- **Proposal:** [mi350-bottleneck-pmc-stage0-feedback.md](mi350-bottleneck-pmc-stage0-feedback.md) — A1, A3–A18 (A2 withdrawn).
  Section B (tool fix already in place) and section C (kernel-wiki page corrections) were **not** touched.
- **Date:** 2026-09-29. Applied by a delegated agent on human approval of the proposal.
- **Status:** applied to the map data and its rendered outputs; **not admitted**. Per AGENTS.md ("implementation does not
  certify itself") and the proposal's own evaluation plan, items 2–4 (re-evaluate stage-0 captures with the changed
  formulas, unaffected-formula check on the package, fresh-context review) remain for a reviewer that did not author
  this change.
- **How:** `_apply_stage0_feedback.py` (next to this file) rewrites the data file from the frozen baseline. It copies
  verdict text from `stage0_work/profile/round2/metric_verdicts_r2.md` and `stage0_counter_matrix_r2.csv` rather than
  retyping it. Rendered files were regenerated with `bottleneck_pmc.py --render`; none were hand-edited.
- **Scope of every verdict:** MI355X job 7272 (SPX), ROCm 7.2.4 container, rocprofv3 1.1.0, run `stage0-pmc-calib-20260928` rounds 1–2.

Paths: `DATA` = `skills/kernel-wiki/data/mi350_bottleneck_pmc.json`, `TOOL` = `skills/kernel-wiki/scripts/bottleneck_pmc.py`,
`R2` = `stage0_work/profile/round2`.

## Item → change → evidence

| # | What changed (file / field) | Evidence |
|---|---|---|
| A1 | `DATA.evidence_status.runtime_binding` → verified on MI355X job 7272, rocprofv3 1.1.0, ROCm 7.2.4, run rounds 1–2; new `counter_verdicts`, `gc_scope`, `collection_caveats`; `pass_grouping` → measured (14 passes single-replay-ok). Per-counter `verdict` / `verdict_evidence` / `verdict_note` on every counter that appears in a pass (from the r2 matrix). TOOL `check()` now requires a known verdict on every pass counter; the query page renders a verdict column. | `R2/stage0_counter_matrix_r2.csv`; `stage0_work/profile/pass_verdicts.md` |
| A2 | Withdrawn → no formula change to `mfma_util` / `mfma_cycles_per_inst`. `SQ_VALU_MFMA_BUSY_CYCLES` verdict = confirmed; its `verdict_note` restates BUSY = k·INSTS_MFMA with no clamp wording. Round-1 matrix sentences asserting a clamp were **dropped** when copied (the proposal's own round-1 wording is left alone). New test `test_no_clamp_claim_anywhere`. | `stage0_work/ERRATA_round1.md` (E3 amendment); `R2/stage0_counter_matrix_r2.csv` row BUSY |
| A3 | `spi_res_stall.formula` → `100 * SPI_RA_RES_STALL_CSN / (GRBM_SPI_BUSY_PER_XCD * num_xcd)` (per-XCC, not per-SE); `verdict` formula-ok (corrected), `verdict_r2` formula-wrong, `correction`, `caveat` (SPX-only, full-GPU starved launches). New runtime variable `GRBM_SPI_BUSY_PER_XCD` (the old formulas used it undefined). `spi_scratch_stall`: formula kept, verdict untestable-here, caveat names the same denominator shape as unmeasured. | `stage0_work/profile/L3-occ/report.md` §P7 (L3.p7.1: /32 → 24.4–24.9 %, /8 → 97.6–99.8 %; p7.2 0 %), §P8; `R2/metric_verdicts_r2.md` |
| A4 | `wave_quantization.formula`: LDS per WG now from the code object's static LDS + dynamic LDS bytes from the launch args; `LDS_Per_Workgroup` removed from `trace`. `verdict` **open** (replacement input not re-run against the L5 oracle), `verdict_r2` formula-wrong. | `stage0_work/profile/L5-grid/report.md` (grid.61, §9 item 3/6); `R2/R2-lds/report.md` §5 |
| A5 | `DATA.trace_fields.fields` → `Start_Timestamp, End_Timestamp, Grid_Size, Workgroup_Size, VGPR_Count, Accum_VGPR_Count, SGPR_Count, LDS_Block_Size, Scratch_Size`; `note` documents VGPR_Count = align8(align4(Arch)+AGPR)/2, Accum_VGPR_Count = 0, ×2 feed, LDS_Block_Size static-only, Scratch_Size per lane. `occ_limit_regs.formula` → `min(8, floor(512 / align8(2 * (VGPR_Count + Accum_VGPR_Count))))` (+ code-object form), caveat keeps SGPR separate (ISA units, occ-6 as observation). `scratch_spill` → `Scratch_Size > 0`. `register-pressure` text updated accordingly. | `stage0_work/profile/L3-occ/report.md` L3.p9.4 + §10 items 1–2; `R2/R2-lds/report.md` §5; `stage0_work/ERRATA_round1.md` E4 |
| A6 | `runtime_variables.GRBM_GUI_ACTIVE_PER_XCD` → raw / num_xcd, = raw/8 in SPX; raw sums all 8 XCDs incl. idle; GRBM clock ≠ sclk. | `stage0_work/profile/L5-grid/report.md` (K4, §9 items 2, 7); `R2/stage0_counter_matrix_r2.csv` GRBM_GUI_ACTIVE |
| A7 | `cu_util.caveat` and `ipc.caveat`: SQ_BUSY_CU_CYCLES is Σ-over-SIMD quad-cycles, residency-based; exact at 4 waves/CU. No formula change. | `stage0_work/profile/L5-grid/report.md` §9 item 4 |
| A8 | `l2_fabric_read_bw`: formula kept; caveat: 32B term 0 on this node, 64B not provoked; reference-only (A18). | `stage0_work/profile/L6-mem/report.md` K1 |
| A9 | `hbm_read_bw.name` → "Read Bandwidth - DRAM-home (GC-side proxy)"; caveat: DRAM-home reads, MALL inclusion unverified (K3), remote excluded. Same K3 caveat on `dram_read_frac`. | `stage0_work/profile/L6-mem/report.md` §4 (K3 unresolved); `R2/metric_verdicts_r2.md` |
| A10 | `lds_dma_waves.formula` → `TA_BUFFER_READ_LDS_WAVEFRONTS_sum + TA_FLAT_READ_LDS_WAVEFRONTS_sum` (report both terms); new counters `TA_FLAT_READ_LDS_WAVEFRONTS` (TA) / `_sum` (reduce); new pass `mem-lds-dma` = L6 pmc line 6 verbatim, added to `memory-bound`. `memory-bound.gfx950_note` names both forms. | `stage0_work/profile/L6-mem/report.md` L6.ldsf.1/.2, lane table; `stage0_work/design/L6-mem/pmc.txt` line 6 |
| A11 | `valu_coissue` → `100 * SQ_VALU_MFMA_COEXEC_CYCLES / SQ_VALU_MFMA_BUSY_CYCLES` (MFMA+VALU co-issue), verdict formula-ok (corrected), `verdict_r2` untestable-here, caveats (v_fma_f32 only; S16 vs S32 plateau; knee). Old VALU2 formula kept as **new metric `valu_dual_issue`** (verdict open: counter confirmed as VALU+VALU, ratio never calibrated). New counter `SQ_VALU_MFMA_COEXEC_CYCLES` (SQ). New pass `compute-coissue` = R2-co P1 minus GRBM_COUNT, added to `compute-bound` and `dtype-emulation`. | `R2/R2-co/report.md` (R2co.M.1/M.2, R2co.14 V0, R2co.16 W2); `stage0_work/ERRATA_round1.md` E3; `stage0_work/design/round2/R2-co/pmc.txt` line 1 |
| A12 | `vmem_latency`, `wave_dep_wait`, `wave_issue_wait`, `wave_active`: formulas kept; verdict untestable-here; caveat gives the reason (+60 clk/hop timer overhead; one wave does not saturate the SIMD); "not formula-wrong". | `stage0_work/profile/L4-wave/report.md` §metric table, §10 item 3 |
| A13 | New rendered file `references/mi350-pmc-passes/extra_counters.yaml` (TOOL `render_extra_counters`, rocprofiler-sdk schema as used on job 7272; HIGH_RES `_ACCUM` names the passes use). Pass README, bottleneck pages and triage notes tell the user to pass `-E`. `block_budget.accumulate_rule` notes the L7 confirmation. `wave_occupancy` / `lds_latency` / `vmem_latency` caveats mention `-E`. | `stage0_work/profile/map_feedback.md` (cross-cutting); `stage0_work/tools/node/extra_counters.yaml` (format) |
| A14 | `mfma_f8_flops.caveat` (MX fp8 → MOPS_F8, no exclusion); `valu_non_mfma_per_mfma.caveat` (ld_scale prefix invisible, K5 VALU includes MFMA); `compute-bound.gfx950_note` resolves the "待确认" item; source page moves it to "已由 stage-0 闭合". | `stage0_work/profile/L1-mfma/report.md` §2, L1.p9.2 |
| A15 | `evidence_status.collection_caveats[0]` (one rocprofv3 session per node), rendered on the triage page ("采集注意"), bottleneck pages and pass README; `kernel_ns.caveat`. | `MI_Kernel_Agent/evidence/runs/stage0-pmc-calib-20260928/checkpoints/C-xgpu.md` (O4) |
| A16 | `lds_bank_conflict_rate.formula` → `3.125 * SQ_LDS_BANK_CONFLICT / (SQ_LDS_IDX_ACTIVE - SQ_LDS_BANK_CONFLICT - 2 * SQ_INSTS_FLAT_FLATSEG)`; unit "% of the b32 worst case"; caveat: 3.125 = 100·c0_rd32/64 (ISA 64 banks), per-width max 3.125·(64−c0)/c0 with c0 = rd32 2, rd64 2, rd128 4, wr32 2, wr64 4, wr128 8, add32 2; read2 and FLAT-width limits. New counter `SQ_INSTS_FLAT_FLATSEG` (SQ). New pass `pipe-lds-rate` = R2-lds REF line minus SQ_INSTS_FLAT / SQ_INSTS_FLAT_NO_LDS, added to `pipeline-stalls`. | `R2/R2-lds/report.md` §3–4 (u9.3, u9.7, m.1); `stage0_work/ERRATA_round1.md` E1 + human c0 confirmation; `stage0_work/design/round2/R2-lds/pmc.txt` line 1 |
| A17 | `SQ_INSTS_LDS.verdict_note` + `lds_latency.caveat` + `collection_caveats[2]`: flat-to-LDS loads are not in SQ_INSTS_LDS on rocprofv3 1.1.0 / gfx950. | `R2/R2-lds/report.md` u9.5; `R2/r2_summary.md` finding 2 |
| A18 | The 9 DRAM/fabric metrics (`l2_fabric_read_bw`, `l2_fabric_write_bw`, `hbm_read_bw`, `remote_read_bw`, `dram_read_frac`, `dram_write_frac`, `fabric_read_latency`, `hbm_read_stall`, `fabric_read_stall`) → `verdict` reference-only, caveat prefix "reference-only (GC-side proxy)…"; `evidence_status.gc_scope`; memory-bound `pmc_blind`/`confirm` and the triage fabric rule say "GC-side proxy, reference only"; page headers say so. | `stage0_work/ERRATA_round1.md` E2; `R2/metric_verdicts_r2.md` |

Every other metric received its round-2 verdict and evidence unchanged (`verdict`, `verdict_evidence`, `verdict_note`).
Totals: 48 metrics — formula-ok 31, reference-only 9, untestable-here 6, open 2 (`wave_quantization`, `valu_dual_issue`).

### Passes (outcome 3)
- All 14 original passes unchanged (each carries `validated_as` = L7 single-replay-ok). Three passes added instead of
  moving counters, so no validated line was altered and no existing same_pass metric lost its pass:
  `compute-coissue` (SQ 6, GRBM 1), `pipe-lds-rate` (SQ 5, GRBM 1), `mem-lds-dma` (TA 2, SQ 3, GRBM 1). All inside
  `block_budget.gfx950`; `--check` enforces it.
- **Deviation from the proposal text:** A11/A16 said to add COEXEC to `compute-mix` and FLATSEG to `pipe-lds`. Both
  passes already hold 8 SQ counters (the gfx950 SQ budget), so adding one would require removing a counter that another
  metric or the validated pass needs. The validated R2 lines were used as separate passes instead.
- The three new passes are subsets of pmc lines that were captured in stage 0; they have not been replayed as map
  passes themselves (`evidence_status.pass_grouping` says so).

### Tool / tests (outcome 7)
- TOOL: metric table gains a "stage-0 结论" column plus ✎ `correction` text; triage page gains a pass "验证" column,
  a "采集注意" section and a "Stage-0 指标结论" table; query page gains a counter verdict column; source page renders
  list-valued evidence and a non-http internal source; new `extra_counters.yaml` output. `check()` additionally
  requires: metric `verdict` ∈ {formula-ok, formula-wrong, untestable-here, reference-only, open}, non-empty
  `verdict_evidence`, a reason for `open`, a `correction` whenever `verdict` ≠ `verdict_r2`, and a known verdict on
  every pass counter. Existing checks (same_pass, budget, one `_ACCUM`, unknown counters/trace fields) unchanged.
- Tests: 4 new (`test_every_metric_has_a_stage0_verdict`, `test_stage0_formula_changes`,
  `test_no_clamp_claim_anywhere`, `test_extra_counters_yaml_covers_accum`); existing 10 unchanged.

## Not applied, and why

| Item | Why not | What would close it |
|---|---|---|
| Section C (kernel-wiki page corrections: VGPR granule 8, SQ_BUSY_CU_CYCLES scope, SPI FULL units, F8F6F4 format split, direct-to-LDS recipe) | Out of scope by instruction: wiki pages go through the corrections ledger. The generated `mi350-bottleneck-*` pages were re-rendered, but hand-written pages (`mi350-index`, `mi350-pmc-units-normalization`, `mi350-arch-compute-mfma`, `mi350-arch-lds`, …) were not edited. | A corrections-ledger entry per item. |
| `wave_quantization` corrected verdict | The replacement LDS input (code object + launch args) is a data-source change that stage 0 did not re-run; claiming formula-ok would be unsupported. Marked `open`. | Re-evaluate L5 grid.61 with the harness-known LDS size (proposal evaluation item 2). |
| `valu_dual_issue` verdict | The VALU2 counter is confirmed, but the ratio `VALU2/(VALU−VALU2)` was never tested against a known dual-issue fraction. Marked `open`, not guessed. | A VALU+VALU arm with a known dual-issue fraction. |
| `spi_scratch_stall` denominator | No throttle was provoked, so the TMP_STALL scope is unmeasured; applying the RES_STALL per-XCC fix by analogy would be a guess. Formula kept, untestable-here. | A kernel that provokes scratch throttling. |
| `spi_res_stall` outside SPX | Only SPX (num_xcd = 8) was measured; formula written with `num_xcd` but the caveat says unverified elsewhere. | A DPX/CPX capture. |
| `mfma_useful_ratio` listing all four MOPS counters (L1 doc note) | Not a proposal item. | Separate proposal. |
| CSN-pipe caveat on all five `spi_*` metrics (L3 §10 item 6) | Not a proposal item; only `spi_res_stall` and `spi_lds_starved` caveats mention CSN as part of their own changes. | Separate proposal. |
| Proposal evaluation items 2–4 (re-evaluate captures, unaffected-formula check on the package, fresh-context review) | Needs the stage-0 package and an independent reviewer; this agent authored the change and must not certify it. A data-level check was done: every formula outside A3/A4/A5/A10/A11/A16 is byte-identical to the baseline. | Reviewer run per the proposal. |

## Checks run (Windows, Python 3.14.7, pytest 9.1.1)
- `python skills/kernel-wiki/scripts/bottleneck_pmc.py --check` → `[OK] bottleneck PMC map consistent.`
- `python skills/kernel-wiki/scripts/bottleneck_pmc.py --render` → 27 files written (incl. new `extra_counters.yaml`).
- `python -m pytest skills/kernel-wiki/tests/test_bottleneck_pmc.py -q` → 14 passed, 63 subtests passed.
- The whole kernel-wiki suite was also run. The failures there are unrelated to this change: sandbox
  temp-directory `PermissionError`/`FileNotFoundError` in the analyzer, private-boundary, regression and wiki_core tests,
  and one `test_e2e_cli` assertion that `AGENTS.md` mentions "Tensor Data Mover".
- Not run: anything on GPUs or remote hosts; `search_index.json` was not rebuilt.

## Files changed
- `skills/kernel-wiki/data/mi350_bottleneck_pmc.json`
- `skills/kernel-wiki/scripts/bottleneck_pmc.py`
- `skills/kernel-wiki/tests/test_bottleneck_pmc.py`
- Rendered: `skills/kernel-wiki/wiki/mi350/mi350-bottleneck-{low-cu-utilization,tail-effect,memory-bound,moe-load-imbalance,compute-bound,pipeline-stalls,register-pressure,launch-bound,dtype-emulation,triage}.md`, `skills/kernel-wiki/wiki/mi350/mi350-rocm-pmc-reference-source.md`, `skills/kernel-wiki/queries/by-bottleneck.md`, `skills/kernel-wiki/references/mi350-pmc-passes/*` (new: `extra_counters.yaml`)
- New: `improvements/proposals/_apply_stage0_feedback.py`, this file.
