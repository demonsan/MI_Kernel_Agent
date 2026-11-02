# Workflow — from "profile this" to a plan

The full checklist. Each phase says why it exists and where the detail is.
Golden rule: **Profile → Diagnose → Plan; never guess.**

| Phase | Needs GPU? | Output |
|---|---|---|
| 0 Run directory | no | `$PROFILE_RUN_DIR/{harness,reports,analysis}` |
| 0.5 Frame | no | question block at the top of `REPORT.md` |
| 1 Environment check | yes (read-only probes) | environment block in `REPORT.md` |
| 2 Target | build: no; smoke run: yes | `harness/`, build record |
| 3 Collect | yes, node-exclusive | `reports/<tag>/…` |
| 4 Analyze | no | `analysis/*` |
| 5 Diagnose | no | per-dimension evidence |
| 6 Plan + report | no | `REPORT.md` |

**Authorization comes first.** In this repository no build, kernel run,
benchmark or profile happens before the human has approved the task's intake
gate ([task-loop §1](../../../agent/loop/task-loop.md#1-intake-first),
[AGENTS.md](../../../AGENTS.md)). A command printed in this skill is not
permission to run it. Phases 0, 0.5, 4, 5 and 6 can be done on existing
captures without any GPU.

---

## Phase 0 — New run directory

```bash
export PROFILE_RUN_DIR=<profile_root>/<descriptive_run_name>
mkdir -p "$PROFILE_RUN_DIR"/{harness,reports,analysis}
```

New name every time; a new revision, workload bucket or GPU is a new run.
Details: [00-directory-layout](00-directory-layout.md).

---

## Phase 0.5 — Frame the question (before any command)

Write these five answers into `REPORT.md` first:

1. **Which kernel?** The exact symbol or a regex that matches only it. HIP kernel
   names in the trace are **mangled** (`_Z8s1_c01_kILi0EE…` in this repo's
   captures); decide whether you match the mangled or demangled form
   ([02](02-target-and-build.md#kernel-names)).
2. **Which workload?** A concrete shape from the task's workload buckets, not an
   invented one. Profile the heaviest bucket first; add others only when they can
   change the answer.
3. **Which dispatch path?** Host code often picks a different template, tile or
   grid by shape. One path per tag; the helper flags a kernel whose launch
   geometry varies within a capture.
4. **Which question?** "Why slow" is not one. "At M=512, is this kernel bound by
   MFMA issue or by L2→fabric reads?" is.
5. **Which baseline?** The frozen baseline revision (or reference library) to
   compare against, with its own run directory.

If 1–4 are unclear, ask the task owner; if nobody can answer, choose, and record
the choice and the reason.

---

## Phase 1 — Environment check

Read-only probes, run where the GPU is, inside the approved task:

```bash
rocprofv3 --version                 # record it; counter availability is toolchain-scoped
rocminfo | grep -i gfx              # gfx950 = MI350/MI355X, gfx1250 = MI450
```

Record in `REPORT.md`:

| Item | Why | Source |
|---|---|---|
| gfx target, confirmed not assumed | picks the counter set, the kernel-wiki data file and the formulas | [mi355-profiling](../../mi355-profiling/SKILL.md) |
| gfx1250 stepping (A0/B0) | A0 and B0 PMC data are not comparable; `rocminfo` may report `gfx1250` on A0 | [mi450 data collection_notes](../../kernel-wiki/data/mi450_bottleneck_pmc.json) |
| partition mode, visible CUs, XCDs | CPX etc. change visible CUs and L2 channels; `num_xcd` is 8/4/2/1 for SPX/DPX/QPX/CPX | [mi350 runtime_variables](../../kernel-wiki/data/mi350_bottleneck_pmc.json) |
| ROCm / rocprofv3 version, container image | kernel-wiki's gfx950 binding was verified on rocprofv3 1.1.0 / ROCm 7.2.4 only | [kernel-wiki SKILL](../../kernel-wiki/SKILL.md) |
| node reservation | any rocprofv3 session is `node-exclusive` | [gpu-scheduling](../../../agent/policies/gpu-scheduling.md) |

**Node exclusivity is a correctness rule, not courtesy.** Concurrent rocprofv3
sessions on one node — even on different GPUs — corrupted SQ counters and
`kernel_ns` in this repository's calibration run (C-xgpu O4,
[mi350 data](../../kernel-wiki/data/mi350_bottleneck_pmc.json),
[gpu-scheduling](../../../agent/policies/gpu-scheduling.md)). An idle probe is
not a lock; a failed probe means *unknown*, not idle. The `--require-idle-gpu`
gate of the MI450 runbooks is node-wide and is an extra fail-closed probe, not the
reservation itself.

Do not change clocks, power, VMP registers or other global state unless that
operation is separately authorized ([AGENTS.md](../../../AGENTS.md)). Monitor and
record the clock instead.

---

## Phase 2 — A profile target

[02-target-and-build](02-target-and-build.md). Either the real code driven by a
small driver, or a standalone HIP harness. Record compiler, flags, `--offload-arch`,
binary and code-object hashes, and the kernel symbol. Run it once **without** the
profiler to prove it launches and completes.

---

## Phase 3 — Collect, cheapest first

[03-collection](03-collection.md). Each tier answers a question the previous one
could not; stop when the question is answered.

| Tier | What | Answers | Cost |
|---|---|---|---|
| T0 | `rocprofv3 --kernel-trace` | which kernels ran (engagement), how many dispatches, grid/workgroup, VGPR/AGPR/SGPR, static LDS, scratch | no counter slots |
| T1 | kernel-wiki triage passes (`bottleneck_pmc.py --triage` / `--emit-pmc`) | which bottleneck family to suspect | 3 replays on gfx950 |
| T2 | passes for the suspected bottleneck (`--emit-pmc <bottleneck>`) | confirm/refute that bottleneck | per bottleneck |
| T3 | ATT (thread trace) | *where* waves wait: the pipeline-stall, timeline and tail questions PMC cannot see | heavy; narrow scope |

Two orderings are valid:

- **Generic triage** (this skill's default when no stall question exists yet):
  T0 → T1 → T2 → T3 when PMC is blind.
- **ATT-first** (this repository's preferred order for optimizing an executable
  kernel): frozen baseline and actual path → bounded ATT → targeted PMC to separate
  competing explanations ([att-first-diagnosis](../../../agent/method/att-first-diagnosis.md)).
  The T0–T3 pages are reference plans, not a requirement to collect PMC before ATT.

Every kernel-wiki bottleneck carries a `pmc_blind` statement — what its counters
cannot show. When the deciding question sits there (which `s_waitcnt` stalls,
whether a tail exists, how the timeline evolves), go to ATT rather than adding
counter passes.

---

## Phase 4 — Check, then compute

Never compute from a capture you have not checked
([AGENTS.md](../../../AGENTS.md): check a capture before computing; missing ≠ zero).

```bash
# 1. what can this capture support? (observability matrix, no metrics)
cd skills/kernel-wiki
python scripts/capture_check.py --capture "$PROFILE_RUN_DIR/reports/<tag>" --json \
    > "$PROFILE_RUN_DIR/analysis/capture_check_<tag>.json"

# 2. per-kernel metrics from kernel-wiki formulas, per dispatch and per pass
python3 <skill>/helpers/analyze_run.py --run-dir "$PROFILE_RUN_DIR" \
    --capture "$PROFILE_RUN_DIR/reports/<tag1>" --tag <tag1> \
    [--capture "$PROFILE_RUN_DIR/reports/<tag2>" --tag <tag2>] [--kernel REGEX]

# 3. REPORT.md skeleton (never overwrites without --force)
python3 <skill>/helpers/make_report.py --run-dir "$PROFILE_RUN_DIR"
```

For ATT trees and decoded instructions use kernel-wiki `analyze.py --capture …`
(observability first; refusals are results). Output files, statuses and options:
[04-helpers-and-outputs](04-helpers-and-outputs.md).

Then **open the files yourself**: `summary_<tag>.txt` for the headline,
`bottlenecks_<tag>.md` for each bottleneck's metrics with their confirm/refute
text, `metrics_<tag>.json` for anything else.

---

## Phase 5 — Diagnose

Walk every dimension in [05-analysis-dimensions](05-analysis-dimensions.md), then
match the observed pattern to a kernel-wiki bottleneck with
[06-diagnosis-playbook](06-diagnosis-playbook.md). For each claim write the metric,
its value, its formula verdict and what it means:

> `mfma_util` = 0.31 [formula-ok] and `l2_hit` = 0.85 [formula-ok] with
> `cu_util` = 0.25 [formula-ok] at 256 workgroups on 256 visible CUs: the
> grid fills one wave of CUs once; neither MFMA issue nor L2 is saturated.

(Placeholder values — use yours.) "Memory-bound" without numbers is not a
diagnosis. Check each candidate bottleneck's **refute** condition, not only its
confirm condition.

---

## Phase 6 — Plan and report

[07-report-template](07-report-template.md): setup and scope, a one-line read,
per-dimension evidence, 3–5 directions ranked by evidence and expected impact,
each with a predicted metric movement and a falsifier, then confidence and
caveats. A kernel-wiki lever's recorded effect was measured on other kernels: it
is a hypothesis for this one.

---

## Anti-patterns

- ❌ **Quoting a profiled duration as performance.** Counter collection replays
  the kernel and tracing adds overhead; a profiled run is a diagnosis
  ([common_pitfalls](../../mi355-profiling/references/common_pitfalls.md)).
  Speed claims come from the unprofiled A/A–A/B protocol with held-out rerun owned
  by the Evidence Owner ([gpu-scheduling](../../../agent/policies/gpu-scheduling.md),
  [att-first-diagnosis](../../../agent/method/att-first-diagnosis.md)). Never rank
  candidates by profiled time.
- ❌ **Splicing passes.** `pmc_1` and `pmc_2` are different executions; a ratio
  whose numerator and denominator came from different replays is not a
  measurement. The helpers report such metrics as `cross-pass`; collect the inputs
  in one pass instead ([kernel-wiki triage rules](../../kernel-wiki/data/mi350_bottleneck_pmc.json)).
- ❌ **Borrowing another generation's formulas or counter names.** gfx950 and
  gfx1250 have different blocks (`TCP_*`/`TA_*` are gfx9 names, absent on gfx1250 —
  [mi450-pmc-collect](../../mi450-pmc-collect/SKILL.md)) and different semantics.
  The helpers refuse to compute metrics for an unknown gfx target.
- ❌ **Resting a conclusion on a weak verdict alone.** gfx950 metrics marked
  `reference-only` (all DRAM/fabric bandwidth proxies — rocprofv3 sees
  graphics-core PMC only), `open` or `untestable-here`, and every gfx1250 metric
  (`unvalidated`), need corroboration from a `formula-ok` metric, ATT or a timing
  A/B ([mi350 data evidence_status](../../kernel-wiki/data/mi350_bottleneck_pmc.json)).
- ❌ **Dumping CSV into the report.** Extract the values, cite the file and the
  metric, add the reading.
- ❌ **Fixed thresholds.** kernel-wiki's triage rules are deliberately relative;
  compare against the same kernel's A/B and measured achievable peaks, not an
  imported percentage.
- ❌ **Skipping engagement.** If the kernel you tuned is not in the T0 kernel
  trace, every later number describes some other kernel
  ([engagement_verification](../../mi355-profiling/references/engagement_verification.md)).
- ❌ **Synthetic shapes** that the task's workload buckets do not contain.
- ❌ **Chasing the second finding first.** Rank by impact; a grid that leaves
  most CUs idle outweighs a cache-hit tweak.
