# Provenance

- **Structure and workflow idea:** [mit-han-lab/ncu-report-skill](https://github.com/mit-han-lab/ncu-report-skill)
  (MIT license; Nsight Compute on NVIDIA Blackwell), read 2026-10-19 at `main`.
  This skill keeps its shape — one run directory per profile, a fixed
  workflow, six analysis dimensions, a pattern → cause → fix playbook, a report
  template, offline report helpers — and its golden rule *Profile → Diagnose →
  Plan*. No text or code is copied; NVIDIA-specific content (ncu sets, metric
  names, rule engine, PM sampling, `ncu_report` API) has no counterpart here.
- **AMD content:** this repository only —
  [kernel-wiki](../kernel-wiki/SKILL.md) (`data/mi350_bottleneck_pmc.json`
  calibrated on MI355X with rocprofv3 1.1.0; `data/mi450_bottleneck_pmc.json`
  unvalidated), [mi355-profiling](../mi355-profiling/SKILL.md) (public-sourced,
  see its PROVENANCE), [mi450-pmc-collect](../mi450-pmc-collect/SKILL.md),
  [mi450-att-collect](../mi450-att-collect/SKILL.md), and the repository
  invariants in [AGENTS.md](../../AGENTS.md).
- **Helper validation:** unit tests on synthetic captures
  (`tests/test_helpers.py`), plus local runs on the internal rocprofv3 CSV
  captures under `evidence/runs/stage1-mxfp8-tech-ab-20260929/` (MI355X,
  gfx950). Those captures are not copied into this skill.
- **Classification:** INTERNAL-ONLY, like the kernel-wiki data it reads.
