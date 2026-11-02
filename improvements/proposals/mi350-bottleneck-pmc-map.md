# Proposal: MI350 bottleneck → PMC → gfx950 technique map in kernel-wiki

- **Status:** proposed (knowledge + tooling; not admitted)
- **Date:** 2026-09-28
- **Scope:** `skills/kernel-wiki/` — `data/mi350_bottleneck_pmc.json`,
  `scripts/bottleneck_pmc.py`, rendered `wiki/mi350/mi350-bottleneck-*.md`,
  `wiki/mi350/mi350-rocm-pmc-reference-source.md`, `queries/by-bottleneck.md`,
  `references/mi350-pmc-passes/`, `tests/test_bottleneck_pmc.py`; links in
  `SKILL.md`, `index.md`, `wiki/mi350/mi350-index.md`; `data/manifest.json`,
  `data/search_index.json`.

## Motivating evidence (gap, not a measurement)

- The agent had no queryable answer to "for this suspected bottleneck on
  MI355X, which PMC do I collect, how are they read, and which gfx950 levers
  have evidence". Existing `wiki/mi350/mi350-pmc-*` pages interpret the MI350
  perfmon PDF and deliberately emit no rocprof configuration.
- KernelWiki `queries/by-problem.md` gives a bottleneck taxonomy whose
  techniques are Blackwell-specific (CLC, TMEM, TMA, 2-SM MMA).
- GEAK `kernel_workflow/knowledge/learned/` holds gfx950 cards (positive and
  closed-axis) that were not indexed by bottleneck.

## Change

One JSON source of truth rendered into pages, a query index and rocprofv3 pass
files, plus a CLI (`--list`, bottleneck/alias query, `--counter`, `--metric`,
`--triage`, `--emit-pmc`, `--check-avail`, `--render`, `--check`).

Evidence tiers carried in the data and on every page:

| Item | Tier | Basis |
|---|---|---|
| 100 counter names, block / reduce / accumulate expression | source-reported | rocprofiler-compute `profile_configs/sdk_config.yaml` gfx950 entries (develop, 2026-09-28) |
| Formulas marked `rocprof-compute:<panel>` | source-reported | `analysis_configs/gfx950/*.yaml` |
| Other formulas, bottleneck mapping, triage rules, pass grouping | inferred | this proposal |
| Technique effects | external, advisory | GEAK card ratios against each card's own baseline |
| rocprofv3 acceptance on MI355X | **UNVERIFIED** | not run |

Existing `mi350-perfmon` (PDF) pages and `data/pmc.json` are not modified;
the new source page records that the ROCm-doc source is distinct from the PDF.

## What it would invalidate if wrong

- A counter absent or renamed on the installed ROCm → every metric and pass
  naming it (`--counter <name>` lists them).
- The block budget or accumulate slot rule → all pass groupings.
- The MX-scale MFMA accounting (`MOPS_F8` vs `MOPS_F6F4`) → `mfma_f8_flops`,
  `mfma_useful_ratio`, the dtype-emulation rule.

## Evaluation (chosen before results)

1. Static, done: `bottleneck_pmc.py --check` clean; `validate.py` clean;
   `tests/test_bottleneck_pmc.py` 10/10 including negative cases (budget
   overflow, two accumulators, broken same-pass ratio); all 54 cited GEAK card
   filenames present in the GEAK INDEX at fetch time.
2. Unaffected-case check: full `python -m unittest discover tests` result
   recorded with the admission decision.
3. Deferred live evaluation on an authorized MI355X: `rocprofv3 -L` →
   `--check-avail`; run each file in `references/mi350-pmc-passes/` against one
   opus MXFP8 BMM kid and record which passes rocprofv3 accepts, which counters
   return zero, and whether `MOPS_F8` or `MOPS_F6F4` counts MX-scale MFMA.
   Until then the runtime binding stays UNVERIFIED.

## Frozen baseline

Pre-change `skills/kernel-wiki` at commit `d319a5d` plus the uncommitted MI300/
MI350 corpus already in the working tree.
