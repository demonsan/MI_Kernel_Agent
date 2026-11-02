# Run directory layout and naming

**Read before collecting anything.** Most broken profiling reports are layout
failures: two kernel versions writing into one tree, a counter pass from last
week mixed with today's trace, an analysis file that nobody can tie back to the
binary it describes. The rules here prevent that; they are not optional.

---

## Where the profile root is

All artifacts of one profiling effort live under a single **profile root**:

1. If the task names a location — its `records/` area, or the evidence location
   given at intake ([task-loop §1](../../../agent/loop/task-loop.md#1-intake-first)) — use it.
2. Otherwise create one outside every source tree, and **write its path into
   `REPORT.md`** so the next reader can find it.

Never put captures inside the kernel's source directories, inside this skill, or
inside the repository's tracked tree. In this repository **bulk evidence stays
out of Git**: captures, binaries and decoded traces live in private storage, and
`evidence/` holds only a record of each — hash, location, retention and backup
owner ([AGENTS.md](../../../AGENTS.md), [evidence/README.md](../../../evidence/README.md)).
Do not `git add` a run directory.

```
<profile_root>/                     ← private storage, not Git
├── <run_a>/
├── <run_b>/
└── <run_a>_vs_<run_b>/             ← comparison run (no captures of its own)
```

---

## One run = one new directory

Every profiling session gets a **new** directory: a new kernel, a new revision of
the same kernel, the same revision on another workload bucket, another GPU or
partition mode, another ROCm/rocprofv3. Never write into an existing run.

Why:

- A/B needs both sides intact; overwriting the baseline destroys the comparison.
- The run directory *is* the provenance: harness source, build command and
  code-object hash say what was profiled.
- `analysis/` outputs are derived from a specific set of capture trees; mixing
  trees silently mixes executions.

### Naming

Short, `snake_case`, saying **what** and **why** (not how):

| Good | Bad |
|---|---|
| `mxfp8_gemm_v1_baseline_m512` | `test/` |
| `mxfp8_gemm_v2_lds_swizzle_m512` | `run1/` |
| `attn_fwd_gfx1250_b0_triage` | `20261019/` |
| `mxfp8_gemm_v2_vs_v1` (comparison) | `final/` |

Same kernel, same version, two sessions on one day: append a distinguisher
(`..._20261019_am`). Put the GPU/stepping in the name when a project profiles
more than one (`_gfx950`, `_gfx1250_b0`).

---

## Standard layout

```
$PROFILE_RUN_DIR/
├── REPORT.md                        ← the human-readable result (07-report-template.md)
├── harness/
│   ├── <driver or harness source>   ← exactly what was compiled / run
│   ├── build.sh                     ← exact compile command, compiler version, flags
│   ├── BUILD.md                     ← code-object / binary SHA-256, .s location, symbol names
│   └── build/                       ← optional: binary, .s, intermediates
├── reports/
│   ├── <tag1>/                      ← one rocprofv3 output tree per tag
│   │   ├── trace/                   ← T0 kernel-trace only (optional separate tree)
│   │   ├── pmc/                     ← counter passes: pmc_1/, pmc_2/, … (each one replay)
│   │   ├── input_pmc.txt            ← the exact -i file used
│   │   └── manifest.txt             ← command, env, node, admission, rc, hashes (below)
│   ├── <tag1>_att/                  ← ATT tree, if collected (03-collection.md)
│   └── <tag2>/
└── analysis/
    ├── summary_<tag>.txt            ← analyze_run.py
    ├── metrics_<tag>.json           ← analyze_run.py
    ├── bottlenecks_<tag>.md         ← analyze_run.py
    ├── compare_<a>_vs_<b>.txt       ← analyze_run.py (first tag vs each later tag)
    ├── capture_check_<tag>.json     ← kernel-wiki capture_check.py output
    └── <one-off script>.py          ← any ad-hoc analysis, next to its output
```

What rocprofv3 puts inside a counter tree — as observed in this repository's
captures — is `pmc_N/<host>/<pid>_kernel_trace.csv`, `_counter_collection.csv`
and `_agent_info.csv`, one `pmc_N` per `pmc:` line of the input file
(example: `evidence/runs/stage1-mxfp8-tech-ab-20260929/corpus/C01/profile/abpmc-C01/*/out/`).
The helpers walk the whole tree under `--capture` and treat each `pmc_N` as a
separate execution ([rocprof_io.py](../helpers/rocprof_io.py)).

Notes:

- **`<tag>`** names the workload bucket and dispatch path, e.g. `path_a_m512`,
  `splitk_m8192`. Short and meaningful; never a PID or timestamp.
- One tag only? You may still keep `reports/<tag>/`: the helpers key every output
  file by tag, and a second tag later needs no renaming.
- A capture with several kernels gives one section per kernel inside each
  `analysis/*_<tag>.*` file; select with `--kernel REGEX` ([04](04-helpers-and-outputs.md)).
- Write a `manifest.txt` per tree. The captures in this repo record the profiled
  binary and args, `binary_sha256`, image digest, GPU visibility, admission
  (`node-exclusive`), output format, exit code, start/end and `passes_written`
  vs `pmc_lines` (example `manifest.txt` beside the tree above). Copy that habit.

---

## Comparison runs

A before/after comparison is its own run that **references** the two underlying
runs and holds no captures:

```
<kernel>_v2_vs_v1/
├── REPORT.md                 ← both setups, the comparison, scope of each claim
└── analysis/
    └── compare_v1_vs_v2.txt  ← analyze_run.py with --capture pointing into the two runs
```

```bash
ROOT=<profile_root>
python3 <skill>/helpers/analyze_run.py --run-dir "$ROOT/<kernel>_v2_vs_v1" \
    --capture "$ROOT/<kernel>_v1_baseline/reports/<tag>" --tag v1 \
    --capture "$ROOT/<kernel>_v2_opt/reports/<tag>"      --tag v2
```

`compare_*.txt` is diagnostic (counters and profiled durations). Whether v2 is
*faster* is answered only by the unprofiled A/A–A/B timing protocol, recorded
separately ([01-workflow](01-workflow.md#anti-patterns)).

---

## What does not belong in a run directory

- **Backups of earlier captures** (`pmc_1.old/`). A previous version is a previous run.
- **Workload datasets.** Reference them by path and hash; do not copy them in.
- **Scratch output** from failed attempts. Use a temp directory; record the failure
  in `REPORT.md` instead of keeping half-written trees next to good ones.
- **Captures from a concurrent profiler session** on the same node — they are not
  valid evidence ([09](09-common-issues.md#concurrent-profiler-sessions)).
- **Anything that would go into Git.** Record its hash and location in `evidence/`.

---

## `PROFILE_RUN_DIR`

Commands below read the run from one variable so they can be redirected:

```bash
export PROFILE_RUN_DIR=<profile_root>/<descriptive_run_name>
mkdir -p "$PROFILE_RUN_DIR"/{harness,reports,analysis}
```

`<skill>` in commands is this skill's directory (`skills/rocprof-report`).

## Checklist before a run

1. New name; `mkdir -p "$PROFILE_RUN_DIR"/{harness,reports,analysis}`.
2. Harness/driver source and build command copied into `harness/`; binary and
   code-object hashes recorded ([02](02-target-and-build.md)).
3. Every rocprofv3 output goes to `reports/<tag>/…` with its input file and manifest.
4. Analysis outputs and one-off scripts only under `analysis/`.
5. `REPORT.md` at the run root, naming the profile root if you created it.
6. Hash/location/retention/owner recorded in `evidence/` for the bulk artifacts.
7. Next session → back to step 1 with a new name.
