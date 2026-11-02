# Proposal: `rocprof-report` skill (rocprofv3 → kernel-wiki metrics → diagnosis report)

**Status:** proposed, not admitted. **Date:** 2026-10-19. **Requested by:** user
("参考 mit-han-lab/ncu-report-skill 并结合已有的 kernel wiki skill，做一个类似的
rocprof_report_skill").

## Motivating evidence

- The repository already has these pieces:
  - collection runbooks: `mi450-pmc-collect`, `mi450-att-collect`, and `mi355-profiling` (knowledge);
  - knowledge with calibrated formulas: kernel-wiki `data/mi350_bottleneck_pmc.json`, 48 metrics with hardware verdicts and 9 bottlenecks with levers;
  - an observability-first capture analyzer: kernel-wiki `analyze.py`.

  It has no end-to-end *report* workflow. There is no run-directory convention, no per-kernel computation of every kernel-wiki metric from a rocprofv3 capture, no per-bottleneck evidence summary, no A/B comparison, and no report template.
- Earlier analyses of rocprofv3 CSV in this repository used one-off scripts. Such scripts can silently splice counters across replays and treat a missing counter as 0. kernel-wiki's own triage rules warn against both, and the rules are not enforced in code.
- [ncu-report-skill](https://github.com/mit-han-lab/ncu-report-skill) shows a shape that works for NVIDIA. It pairs one run directory with a fixed workflow, six analysis dimensions, a playbook, a report template, and offline report helpers.

## Change

New `skills/rocprof-report/`:

- **Docs:** `SKILL.md` and `reference/00–09`. These cover the run directory, the workflow, target and build, collection, helpers, six AMD dimensions, a playbook mapped to kernel-wiki bottleneck ids, the report template, counter names, and common issues.
- **Helpers (stdlib, no GPU):**
  - `rocprof_io.py`: reads CSV by header name and keeps passes separate. It refuses rocpd `.db` output.
  - `wiki_bridge.py`: evaluates kernel-wiki's formulas. It never keeps its own copy.
  - `analyze_run.py`, `make_report.py`.
- **Tests:** 14 unittest cases on synthetic captures.

**Invariants enforced in code:**

- A metric is computed only from one dispatch of one pass. A formula whose inputs sit in different passes is reported `cross-pass`.
- Missing, not-evaluable and undefined results are explicit and never 0.
- Every value carries its kernel-wiki formula verdict.
- An unknown generation gets no metrics; formulas are never borrowed from another generation.
- Profiled durations are labelled diagnostic.
- `reduce(X, max)` formulas (gfx1250) are refused, because an aggregated CSV cannot recover them. When the pass collected the vendor-derived metric that kernel-wiki names for that quantity (e.g. `XDLPipelineUtil` for `wmma_pipe_util`), its value is used and the assumption is recorded; the verdict stays `unvalidated`.

kernel-wiki, the MI450 runbooks and `mi355-profiling` are unchanged.

## Evidence so far

- Unit tests: 14/14 pass. They cover:
  - exact number parsing;
  - pass separation;
  - rocpd detection;
  - gfx mapping;
  - every evaluator status;
  - the cross-pass refusal;
  - end to end with the real kernel-wiki data;
  - report generation, including refusing to overwrite;`n  - gfx1250 vendor-derived metric fallback, the per-arch headline, and wiki page ids (all 9 gfx950 ids emitted resolve with `get_page.py`).
- Local runs on the internal MI355X captures under `evidence/runs/stage1-mxfp8-tech-ab-20260929/`. On C01 the run covered 288 dispatch rows over 3 passes.
  - 16 of the 48 metrics were computed. The rest are `missing` with the counters they need, or `not-evaluable` with the reason, such as `wave_quantization`, whose kernel-wiki verdict is `open`.
  - Computed values: `cu_util` 24.6 %, `se_util` 98.3 %, `occ_limit_regs` 4, `l2_hit` 84.8 %.
  - C01 vs C02 with `--compare-by rank` paired different kernel variants and printed the geometry differences.
  - These are tool checks, not new performance claims.
- **No GPU collection has been done with this skill yet.**

## Evaluation before admission

Use one approved kernel task on MI355X with the same model and budget, and compare against the frozen pre-change revision (no skill). Measure:

- time from capture to a first evidence-backed diagnosis;
- the number of claims in the report without a cited value and verdict;
- incidents of cross-pass splicing or missing-as-zero (target 0);
- whether the top-ranked direction was confirmed by the later unprofiled A/B.

On MI450, separately check whether the `unvalidated` formulas agree with the first hardware calibration before relying on them.

Admission requires:

- no invariant violations;
- fewer uncited claims;
- a diagnosis no worse than baseline.
