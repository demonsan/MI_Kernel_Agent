# Proposal: reconcile the MI350 bottleneck→PMC map with stage-0 calibration evidence

- **Status:** proposed (NOT applied). Human decision required.
- **Amended 2026-09-29 by human review — see `stage0_work/ERRATA_round1.md`:** A8/A9 and all DRAM/fabric-derived
  items become *reference-only* (rocprofv3 sees graphics-core PMC only); A11 becomes *redesign as MFMA+VALU
  co-issue* (not "untestable"); knowledge corrections for LDS "32 banks" and "SGPR budget/SIMD" are **withdrawn**
  (ISA: 64 banks; SGPR 16–102/wave, separate from VGPR/AGPR).
- **Date:** 2026-09-29
- **Scope:** `skills/kernel-wiki/data/mi350_bottleneck_pmc.json` (+ re-render), `skills/kernel-wiki/scripts/bottleneck_pmc.py`,
  and kernel-wiki pages named below (knowledge corrections go through the corrections ledger).
- **Evidence:** run `stage0-pmc-calib-20260928`, package `stage0_work/collect/stage0-pmc-calib-20260928/`
  (index.md, rollups/{stage0_counter_matrix.csv, metric_verdicts.md, pass_verdicts.md, map_feedback.md}).
  Node: MI355X ×8 SPX, ROCm 7.2.4 container, rocprofv3 1.1.0. Scope of every claim: this node/toolchain.

## A. Map data changes (`mi350_bottleneck_pmc.json`)

| # | Item | Evidence | Change |
|---|---|---|---|
| A1 | `evidence_status.runtime_binding` says UNVERIFIED | 70/70 counters captured; 14/14 passes single-replay-ok (L7) | → "verified on MI355X job 7272 (rocprofv3 1.1.0), stage0-pmc-calib-20260928"; per-counter verdict column added from the matrix |
| A2 | ~~`SQ_VALU_MFMA_BUSY_CYCLES` clamps at 2^32~~ **WITHDRAWN (round 2)** | No clamp: BUSY = c_m·INSTS_MFMA per dispatch (ISA p.51 Table 28), 2^33 seen in one dispatch; 1,912 dispatches audited, 0 anomalies (profile/round2 busy_insts_audit) | no change to `mfma_util` / `mfma_cycles_per_inst`; counter verdict = confirmed |
| A3 | `spi_res_stall`, `spi_scratch_stall` denominators `/(GRBM_SPI_BUSY_PER_XCD*se_per_gpu)` | L3: RES_STALL is per-XCC → /8 not /32 | `spi_res_stall` formula-wrong → correct scope; `spi_scratch_stall` stays untestable-here (no throttle provoked) |
| A4 | `wave_quantization` uses trace `LDS_Per_Workgroup` | trace `LDS_Block_Size` = 0 for dynamic-LDS kernels (L1/L5) | mark formula-wrong for dynamic LDS; take LDS size from code object / launch args |
| A5 | `trace_fields` names (rocprof-compute) | rocprofv3 1.1.0 CSV columns are `VGPR_Count`, `Accum_VGPR_Count`, `SGPR_Count`, `LDS_Block_Size`, `Scratch_Size`; code-object `.vgpr_count` already combines Arch+AGPR (×2 needed for raw feed, L3) | rename fields, document the AGPR combination |
| A6 | `GRBM_GUI_ACTIVE_PER_XCD` runtime variable | raw GUI = Σ over 8 XCDs including idle (L5, K4) | define PER_XCD = raw/8 (in SPX) explicitly |
| A7 | `SQ_BUSY_CU_CYCLES` semantics | Σ-over-SIMD quad-cycles, residency-based (L5 semantic-note); `cu_util` formula-ok as written | add semantic note; no formula change |
| A8 | `l2_fabric_read_bw` weights 32B/64B/128B | R128 = lines exactly; R32 never emitted; R64 not provoked (L6) | keep formula; note 32B term is 0 on this node |
| A9 | `hbm_read_bw` "HBM only" label | formula-ok for DRAM-home; MALL accounting unresolved (K3 null); remote reads excluded | re-caveat: "DRAM-home reads; whether MALL hits are included is unverified" |
| A10 | `lds_dma_waves` = `TA_BUFFER_READ_LDS_WAVEFRONTS_sum` | `global_load_lds` counts in `TA_FLAT_READ_LDS_WAVEFRONTS`, not BUFFER (L6) | add FLAT counter; metric = BUFFER + FLAT (or per form) |
| A11 | `valu_coissue` = `100·VALU2/(VALU−VALU2)` | Round 2 (R2-co): MFMA+VALU co-issue is measured by `SQ_VALU_MFMA_COEXEC_CYCLES` (confirmed: 0 floors, ⊂ BUSY, linear in k, ≈1 cycle per issue); `SQ_ACTIVE_INST_VALU2` is VALU+VALU dual issue only (no same-wave MFMA+VALU; cross-wave not established) | **replace** with `valu_coissue = 100·SQ_VALU_MFMA_COEXEC_CYCLES / SQ_VALU_MFMA_BUSY_CYCLES` (passes R2co.M.2 a–d); add `SQ_VALU_MFMA_COEXEC_CYCLES` to the compute-mix pass; keep VALU2 only as a VALU dual-issue metric |
| A16 | `lds_bank_conflict_rate` = `3.125·B/(X−B)` | Round 2 (R2-lds): IDX = per-instruction LDS pipe cycles; BANK = cycles above the conflict-free cost; every `flat_*` instruction adds 2 IDX with BANK 0, so flat traffic halves the rate (48.44 vs 96.875) | **replace** denominator: `3.125·B/(X − B − 2·SQ_INSTS_FLAT_FLATSEG)`; document 3.125 = 100·c0_rd32/64 = "% of the b32 worst case" (ISA p.104), not 100/32 banks; per-width maxima 3.125·(64−c0)/c0; add `SQ_INSTS_FLAT_FLATSEG` to the pipe-lds pass |
| A17 | `-L` text "SQ_INSTS_LDS … including FLAT" | flat-to-LDS loads add 0 to SQ_INSTS_LDS (R2-lds u9.5) | note: flat-to-LDS not in SQ_INSTS_LDS on rocprofv3 1.1.0 / gfx950 |
| A18 | DRAM/fabric-derived metrics | rocprofv3 sees graphics-core PMC only (human review, ERRATA E2) | label all DRAM/fabric metrics "GC-side proxy — reference only" in the map and rendered pages |
| A12 | `vmem_latency`, `wave_dep_wait/issue_wait/active` | L4 premises refuted (+60 clk/hop timer overhead; one wave does not saturate SIMD) → inconclusive | mark untestable-here with reason; not formula-wrong |
| A13 | `_ACCUM` counters | collectable only via `-E extra_counters.yaml` (silently dropped otherwise) | document in `runtime_variables` / pass notes; ship the extra-counters yaml |
| A14 | MX-scale MFMA accounting | fp8 E4M3 inputs → MOPS_F8; ld_scale prefix invisible to INSTS counters (L1) | resolve the open item in the source page; `mfma_f8_flops` needs no MX exclusion |
| A15 | Method: parallel capture | concurrent rocprofv3 sessions on different GPUs corrupt counters (C-xgpu O4) | add to triage page "collection caveats": one profiler session per node |

## B. Tool changes (already applied during the run, listed for review)
- `bottleneck_pmc.py --check-avail` returned a false "present" for `_ACCUM` names (base-counter token). Fixed during
  the run: returns `{missing, needs_extra_counters}`; test updated (10/10 pass). Needs independent review.

## C. kernel-wiki knowledge corrections (to the corrections ledger, not edited here)
- ~~`mi350-arch-lds`: behaviour matches 32 banks half-wave (M32h)~~ — **WITHDRAWN (ERRATA E1)**: ISA p.103 gives 64 banks; the stride curve does not determine bank count.
- `mi350-index`: VGPR granule 8 (not 16) on MI350 (L3.wiki.1) — consistent with ISA p.20 §3.6.4 "groups of eight"; combined pool applies to Arch VGPR + AGPR only (ISA p.20–21).
- ~~`mi350-arch-registers-occupancy`: SGPR budget/SIMD ∈ [672, 784)~~ — **WITHDRAWN (ERRATA E4)**: not in the ISA; back-solved from one occupancy point. SGPR per ISA p.20: 16–102/wave, units of 16.
- `mi350-pmc-units-normalization`: `SQ_BUSY_CU_CYCLES` per-CU scope contradicted (Σ-over-SIMD) (L5.wiki.5); SPI FULL "SIMDs/CUs" units do not close (L3.wiki.5).
- `mi350-arch-compute-mfma` Tab.4.3: F8F6F4 cycles have a format split (fp4/fp6 = ½ fp8) (L1.wiki.1).
- `mi350-bottleneck-memory-bound` (inferred): direct-to-LDS recipe incomplete for GLOBAL form (L6.wiki.3).
- Confirmations to record: MOPS = ops/512, MFMA BUSY in cycles, TG_CHUNK_SIZE = 1, HW_ID/XCC_ID stable, GATE_EN1 free-running.

## Evaluation (chosen before applying)
1. After the change, `bottleneck_pmc.py --check` clean and tests pass; re-render diff reviewed.
2. Re-evaluate the stage-0 captures with the changed formulas (A3/A4/A10): the formula-wrong verdicts turn formula-ok on the same data.
3. Unaffected check: every formula not listed evaluates identically on the stage-0 package.
4. Review by an agent that did not run stage 0 (fresh context).

## Frozen baseline
`skills/kernel-wiki/data/mi350_bottleneck_pmc.json` and rendered outputs as of 2026-09-28 (pre-run), plus the
`check_avail` fix listed in B.
