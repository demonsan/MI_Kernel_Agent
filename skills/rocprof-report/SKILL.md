---
name: rocprof-report
description: Use before deciding how to optimize an AMD GPU kernel (HIP, Triton, CK/aiter, assembly) on MI355X/gfx950 or MI450/gfx1250, when a kernel is slower than expected, and whenever you are about to run rocprofv3 or read its output — instead of guessing at the bottleneck, writing a one-off CSV script, or eyeballing counter tables. One run directory, rocprofv3 kernel-trace and counter passes planned by kernel-wiki, then offline helpers that compute every kernel-wiki metric per dispatch and per pass (never spliced), carry each formula's hardware verdict, list per-bottleneck evidence and write a report skeleton; ATT when counters are blind. Also when someone asks to profile a kernel, read a rocprof capture or write an optimization plan ("profile 一下", "为什么慢", "rocprof 报告", "看一下这份 counter"). The helpers run no GPU work; collection follows the existing MI runbooks and needs authorization.
---

# Skill: AMD GPU kernel profiling report (rocprofv3)

> **INTERNAL-ONLY.** Structure adapted from the MIT-licensed
> [ncu-report-skill](https://github.com/mit-han-lab/ncu-report-skill) (see
> [PROVENANCE.md](PROVENANCE.md)); all AMD content, formulas and verdicts come
> from this repository's [kernel-wiki](../kernel-wiki/SKILL.md) and profiling
> skills.

**When to use:** before choosing what to optimize in a GPU kernel, when a kernel
misses its budget or baseline, after a change whose effect you do not
understand, and every time you are about to run `rocprofv3` or read a capture —
so the bottleneck comes from measurements, not guesses.

**Written for:** rocprofv3 CSV output on **MI355X / gfx950** (kernel-wiki
formulas calibrated on hardware) and **MI450 / gfx1250** (kernel-wiki formulas
exist but are `unvalidated` — say so whenever you use one). Other generations:
the helpers refuse to compute metrics rather than borrow another generation's
formulas.

---

## Golden rule

**Profile → Diagnose → Plan, in that order. Never guess.**

Do not invent a hypothesis before the capture exists. Do not start a fix before
the observed pattern matches a kernel-wiki bottleneck with its confirm/refute
conditions checked. Rank at most 3–5 directions by evidence and expected impact.

## What this skill adds, and what it reuses

| Need | Where it lives |
|---|---|
| Run directory, workflow, analysis dimensions, playbook, report | **this skill** ([reference/](reference/)) |
| Parse rocprofv3 CSV, compute metrics per dispatch & pass, compare, report skeleton | **this skill** ([helpers/](helpers/README.md)) |
| Counter formulas, hardware verdicts, bottleneck definitions, levers, pass grouping | [kernel-wiki](../kernel-wiki/SKILL.md) `data/<arch>_bottleneck_pmc.json`, `scripts/bottleneck_pmc.py` |
| Architecture knowledge, PMC semantics, observability matrix, ATT ingestion | kernel-wiki `query.py` / `get_page.py` / `capture_check.py` / `analyze.py` |
| gfx950 collection knowledge | [mi355-profiling](../mi355-profiling/SKILL.md) |
| gfx1250 PMC / ATT collection runbooks | [mi450-pmc-collect](../mi450-pmc-collect/SKILL.md), [mi450-att-collect](../mi450-att-collect/SKILL.md) |
| Stall diagnosis method | [ATT-first diagnosis](../../agent/method/att-first-diagnosis.md) |

The helpers never hold their own formula table: they evaluate kernel-wiki's, so a
correction there reaches every report.

---

## Quickstart ("profile this kernel")

0. **Authorization and a new run directory.** GPU collection happens only inside
   an approved task (intake / G0–G1) on a node you have confirmed is free; one
   profiler session per node. Create a **new** run directory — never reuse one —
   with `harness/ reports/ analysis/` and a `REPORT.md`
   ([00-directory-layout](reference/00-directory-layout.md)).
1. **Frame the question** — exact kernel name/regex, representative shape,
   dispatch path, the question, the baseline ([01-workflow](reference/01-workflow.md)).
2. **Get a profile target** — the real code with a small driver, or a HIP
   harness; record compiler, flags and code object ([02-target-and-build](reference/02-target-and-build.md)).
3. **Collect** ([03-collection](reference/03-collection.md)):
   - T0 `--kernel-trace` (timestamps, grid, VGPR/AGPR/SGPR, LDS, scratch — no counter slots);
   - T1 triage passes from kernel-wiki: `python scripts/bottleneck_pmc.py --triage` / `--emit-pmc <bottleneck>`;
   - targeted passes for the suspected bottleneck; ATT when counters are blind (stalls, timeline, tail).
   Write each tag's output tree under `reports/<tag>/`, CSV format.
4. **Check, then compute** — kernel-wiki `capture_check.py` for what the capture
   can support, then:

   ```bash
   python3 <skill>/helpers/analyze_run.py --run-dir "$PROFILE_RUN_DIR" \
       --capture "$PROFILE_RUN_DIR/reports/<tag1>" --tag <tag1> \
       [--capture "$PROFILE_RUN_DIR/reports/<tag2>" --tag <tag2>] [--kernel REGEX]
   python3 <skill>/helpers/make_report.py --run-dir "$PROFILE_RUN_DIR"
   ```

   Read `analysis/summary_<tag>.txt`, `bottlenecks_<tag>.md`, `compare_*.txt`
   ([04-helpers-and-outputs](reference/04-helpers-and-outputs.md)).
5. **Diagnose** — walk all six dimensions ([05](reference/05-analysis-dimensions.md)),
   match patterns to kernel-wiki bottlenecks ([06](reference/06-diagnosis-playbook.md)),
   check each bottleneck's confirm/refute text and its PMC blind spot.
6. **Plan and report** — fill `REPORT.md` ([07](reference/07-report-template.md)):
   one-line read, per-dimension evidence, ranked directions with falsifiers.

## Rules that are not negotiable here

1. **Missing is not zero.** A metric the capture cannot support stays
   `missing` / `cross-pass` / `not-evaluable` / `undefined`, with the reason. So does
   a counter that is defined but was not collected.
2. **One pass, one dispatch.** Counters from different replays (`pmc_1`, `pmc_2`, …)
   are never combined into one value. If a formula needs both, collect them in one pass.
3. **Profiled durations are diagnostic.** Performance claims need the unprofiled
   timing protocol (A/A, A/B, held-out rerun); a counter-pass duration is not one.
4. **Carry the verdict.** Every number you quote names its kernel-wiki formula verdict
   (`formula-ok`, `reference-only`, `open`, `untestable-here`, `unvalidated`). Never rest a
   conclusion on `open`, `reference-only` or `unvalidated` values alone.
5. **Evidence carries its scope.** Code, binary, workload, environment (GPU, partition,
   ROCm/rocprofv3, clocks) and protocol go in the report header.
6. **Do not disturb other tenants.** No clock, power or global profiling changes and no
   concurrent profiler sessions without authorization; the MI runbooks state the rules.
7. **Don't delegate understanding.** Open the outputs yourself and cite values:
   not "memory-bound", but "`l2_hit` 84.8 % [formula-ok], `cu_util` 24.6 % [formula-ok] at
   256 single-wave workgroups on 256 CUs …".
8. **Technique effects are other kernels' measurements.** A kernel-wiki lever's
   recorded speedup is a hypothesis with a scope, not a prediction for this kernel.

## Reference index

| File | Content |
|---|---|
| [00-directory-layout](reference/00-directory-layout.md) | run directory convention |
| [01-workflow](reference/01-workflow.md) | end-to-end checklist and anti-patterns |
| [02-target-and-build](reference/02-target-and-build.md) | real code vs harness, build provenance, kernel names |
| [03-collection](reference/03-collection.md) | rocprofv3 recipes, kernel-wiki pass plans, ATT pointers |
| [04-helpers-and-outputs](reference/04-helpers-and-outputs.md) | helper CLI, output files, statuses |
| [05-analysis-dimensions](reference/05-analysis-dimensions.md) | six AMD analysis dimensions |
| [06-diagnosis-playbook](reference/06-diagnosis-playbook.md) | signal → kernel-wiki bottleneck → lever |
| [07-report-template](reference/07-report-template.md) | REPORT.md structure and style |
| [08-counter-names](reference/08-counter-names.md) | where counter names come from per generation |
| [09-common-issues](reference/09-common-issues.md) | empty counters, rocpd vs CSV, partitions, perturbation |

## Tests

```bash
python -m unittest discover -s skills/rocprof-report/tests -v   # from the repository root; no GPU
```
