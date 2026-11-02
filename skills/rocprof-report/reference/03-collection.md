# Collection with rocprofv3

What to run, in which order, and what each pass is for. This page **plans**
collection and states the rules the helpers depend on; it does not replace the
MI runbooks. For gfx1250 the collection procedure *is*
[mi450-pmc-collect](../../mi450-pmc-collect/SKILL.md) and
[mi450-att-collect](../../mi450-att-collect/SKILL.md) — follow them, do not
re-derive their environment by hand. Those runbooks are
`disable-model-invocation`: a human starts them, inside an approved task.

Flags below are the ones this repository's sources use. Anything else: check
`rocprofv3 --help` on the node; flag sets differ between rocprofv3 versions.

---

## Before any collection

- [ ] Task approved for GPU work; node reserved **exclusively** for the profiler
      ([gpu-scheduling](../../../agent/policies/gpu-scheduling.md)). One rocprofv3
      session per node: concurrent sessions, even on different GPUs, corrupted SQ
      counters and `kernel_ns` here ([mi350 data](../../kernel-wiki/data/mi350_bottleneck_pmc.json)).
- [ ] Target builds and runs plainly; symbol known ([02](02-target-and-build.md)).
- [ ] gfx target and stepping confirmed; ROCm/rocprofv3 version recorded ([01](01-workflow.md#phase-1--environment-check)).
- [ ] Counter names checked against **this** node (`-L` + `--check-avail`, below).
- [ ] Output goes to `$PROFILE_RUN_DIR/reports/<tag>/…` as **CSV** (below).
- [ ] No clock / power / global profiling state change unless separately authorized
      ([AGENTS.md](../../../AGENTS.md)). VMP arming on MI450 is such a global change.

## Output format: CSV

The helpers and kernel-wiki's ingestion read the CSV tree:
`pmc_N/<host>/<pid>_kernel_trace.csv`, `_counter_collection.csv`,
`_agent_info.csv` ([rocprof_io.py](../helpers/rocprof_io.py)). The MI450 runbook
passes `-d <dir> -f csv` ([pmc_run.sh](../../mi450-pmc-collect/scripts/pmc_run.sh));
its ATT command uses `--output-format csv` ([mi450-att-collect](../../mi450-att-collect/SKILL.md)).
Newer ROCm defaults rocprofv3 to a database plus the `rocpd` export tool
(stated for ROCm 7.0 in [tooling_overview](../../mi355-profiling/references/tooling_overview.md)).
If a tree holds only `*.db`, the helpers stop with a hint; re-collect with CSV
output. Converting a `.db` with `rocpd` is **unverified here**.

---

## T0 — kernel trace (no counter slots)

```bash
rocprofv3 --kernel-trace --stats -d "$PROFILE_RUN_DIR/reports/<tag>/trace" -f csv -- ./harness <args>
```

Gives per dispatch: `Kernel_Name`, `Agent_Id`, `Dispatch_Id`, start/end
timestamps, `Grid_Size_X/Y/Z`, `Workgroup_Size_X/Y/Z`, `VGPR_Count`,
`Accum_VGPR_Count`, `SGPR_Count`, `LDS_Block_Size`, `Scratch_Size` (columns as
observed in this repo's rocprofv3 1.1.0 captures). It answers:

- **engagement** — is *your* symbol in the list, or a fallback
  ([engagement_verification](../../mi355-profiling/references/engagement_verification.md));
- how many dispatches, how long relative to each other (diagnostic only);
- launch geometry and resources for the occupancy reasoning.

Read the gfx950 semantics before using the resource columns: `VGPR_Count` needs ×2,
`LDS_Block_Size` is static LDS only, `Scratch_Size` is bytes per lane
([09](09-common-issues.md#kernel-trace-resource-columns)). For gfx1250 these
columns are not verified column by column — print the header first
([mi450 data trace_fields](../../kernel-wiki/data/mi450_bottleneck_pmc.json)).

Launch-bound question (kernel short vs wall time per call): kernel-wiki uses
`rocprofv3 --kernel-trace --runtime-trace` for dispatch gaps, no PMC
([mi350 data](../../kernel-wiki/data/mi350_bottleneck_pmc.json)). For a timeline
view, `rocprofv3 --hip-trace --kernel-trace --output-format pftrace` or
`rocprof-sys-run` ([trace_analysis](../../mi355-profiling/references/trace_analysis.md));
the helpers do not read Perfetto output.

---

## Planning counter passes with kernel-wiki

kernel-wiki owns counter names, pass grouping, formulas and verdicts; ask it
instead of writing a list ([kernel-wiki SKILL](../../kernel-wiki/SKILL.md)):

```bash
cd skills/kernel-wiki
python scripts/bottleneck_pmc.py --list                                  # bottleneck ids
python scripts/bottleneck_pmc.py --triage --json                         # T1 passes + triage rules
python scripts/bottleneck_pmc.py --emit-pmc > "$PROFILE_RUN_DIR/reports/<tag>/input_pmc.txt"            # T1 only
python scripts/bottleneck_pmc.py --emit-pmc memory-bound > "$PROFILE_RUN_DIR/reports/<tag>/input_pmc.txt"  # one bottleneck
python scripts/bottleneck_pmc.py "pipeline stalls" --json               # metrics, confirm/refute, pmc_blind, passes
python scripts/bottleneck_pmc.py --arch mi450 --emit-pmc compute-bound   # gfx1250 groups for pmc_run.sh -c
```

`--emit-pmc` prints one `pmc:` line per pass; **one line = one replay**. With no
bottleneck argument it emits the triage passes. Pre-rendered files live in
[references/mi350-pmc-passes/](../../kernel-wiki/references/mi350-pmc-passes/README.md)
and [references/mi450-pmc-passes/](../../kernel-wiki/references/mi450-pmc-passes/).
`scripts/pmc_plan.py "<objective>" --json` gives a *conceptual* plan from the
MI400 spec-side counter data; it is not a validated pass file.

### Check availability on this node

```bash
rocprofv3 -L > "$PROFILE_RUN_DIR/reports/avail.txt"
cd skills/kernel-wiki && python scripts/bottleneck_pmc.py --check-avail "$PROFILE_RUN_DIR/reports/avail.txt"
```

Exit 1 = some plan counter is absent from `-L`. It also lists `*_ACCUM` names that
need `-E` (below). kernel-wiki's gfx950 binding was verified once (MI355X,
rocprofv3 1.1.0, ROCm 7.2.4); elsewhere this check comes first
([kernel-wiki SKILL](../../kernel-wiki/SKILL.md)). For gfx1250 note that
`rocprofv3-avail` lists only ROCm's built-in counters because it overwrites
`ROCPROFILER_METRICS_PATH` ([mi450-pmc-collect](../../mi450-pmc-collect/SKILL.md));
whether `rocprofv3 -L` reflects the bundled `config.yaml` is **unverified here** —
the runbook's sanity pass and a produced CSV are the reliable check there.

### Slot limits

Each hardware block has a fixed number of counter slots per pass; a pass that
exceeds them is split by rocprofv3 into more replays (more wall time; and any
formula spanning the split becomes cross-pass). Budgets from kernel-wiki
(`block_budget` in the data files):

| Block | gfx950 | gfx1250 |
|---|---|---|
| SQ | 8 | 8 (and SQG 8) |
| SPI | 6 | 6 |
| TCC (gfx950) / GL2C, GL2A (gfx1250) | 4 | 4 each |
| TCP | 4 | 8 |
| TA, TD | 2 each | — (no TA/TD/TCP-family gfx9 names on gfx1250) |
| GRBM | 2 | **1** |
| CPC | 2 | 2 |
| GL1A, GL1C, GLARBA, GLARBC | — | 4 each |
| GCEA_SE / GC_UTCL1 | — | 2 / 4 |

gfx950: source rocprof-compute GPU spec; the block-budget model and the `_ACCUM`
slot convention were confirmed on rocprofv3 1.1.0 / MI355X
([mi350 data](../../kernel-wiki/data/mi350_bottleneck_pmc.json)). gfx1250: MI400
Perfmon table, GRBM = 1 confirmed in-repo, at most 12 counters per pass; **pass
grouping not verified** — the real replay count is what `pmc_run.sh -g` reports
([mi450 data](../../kernel-wiki/data/mi450_bottleneck_pmc.json)).

Accumulator counters (`*_ACCUM`, gfx950): at most one per pass, never next to its
raw level counter, and collected only when defined via
`-E skills/kernel-wiki/references/mi350-pmc-passes/extra_counters.yaml` — without
it rocprofv3 1.1.0 drops the name silently (rc 0, no row). The passes that need it:
`occ-waves`, `mem-vmem-lat`, `pipe-lds-lat`.

---

## gfx950 (MI355X / MI350X) recipes

`KW` below is the kernel-wiki skill root (`skills/kernel-wiki`, absolute path).

T1 triage (3 replays):

```bash
python "$KW/scripts/bottleneck_pmc.py" --emit-pmc > "$PROFILE_RUN_DIR/reports/<tag>/input_pmc.txt"
rocprofv3 --kernel-trace -i "$PROFILE_RUN_DIR/reports/<tag>/input_pmc.txt" \
    -d "$PROFILE_RUN_DIR/reports/<tag>/pmc" -f csv -- ./harness <args>
```

T2 for one bottleneck (include `-E` whenever the emitted file lists an `_ACCUM`):

```bash
python "$KW/scripts/bottleneck_pmc.py" --emit-pmc pipeline-stalls \
    > "$PROFILE_RUN_DIR/reports/<tag>_stall/input_pmc.txt"
rocprofv3 --kernel-trace -E "$KW/references/mi350-pmc-passes/extra_counters.yaml" \
    -i "$PROFILE_RUN_DIR/reports/<tag>_stall/input_pmc.txt" \
    -d "$PROFILE_RUN_DIR/reports/<tag>_stall/pmc" -f csv -- ./harness <args>
```

kernel-wiki's pass README pairs `--kernel-trace` with `-i`
([mi350-pmc-passes](../../kernel-wiki/references/mi350-pmc-passes/README.md)); in
this repo's captures every `pmc_N` holds its own `_kernel_trace.csv`, so each pass
carries its own timestamps and geometry. After the run, confirm one `pmc_N` per `pmc:` line (this repo's manifests record
`passes_written` vs `pmc_lines`) and that every expected counter has rows.

Collection order and why ([mi350-bottleneck-triage](../../kernel-wiki/wiki/mi350/mi350-bottleneck-triage.md)):

| Pass | Group | For |
|---|---|---|
| `triage-1` | T1 | MFMA / VALU / CVT mix, CU busy, L2 hit |
| `triage-2` | T1 | L2→fabric read bytes by request size; wave time split |
| `triage-3` | T1 | HBM share of reads/writes (same-pass ratios), SE busy |
| `occ-waves` | occupancy | time-averaged resident waves (accumulator, alone) |
| `occ-spi` | occupancy | which residency resource blocks wave launch |
| `mem-fabric`, `-2`, `-3` | memory | fabric read latency and HBM credit back-pressure; remote reads, 64B write share; streaming (NT) engagement and write bytes |
| `mem-l1`, `mem-coalesce`, `mem-lds-dma` | memory | vL1D hit (approx.), VMEM counts; coalescing, L1 pending on L2, direct-to-LDS loads |
| `mem-vmem-lat` | memory | VMEM round-trip latency (accumulator, alone) |
| `pipe-lds`, `pipe-lds-rate`, `pipe-lds-lat` | pipeline | LDS bank conflicts and FIFO back-pressure; conflict rate with the FLAT correction in one replay; LDS latency (accumulator) |
| `compute-mix`, `compute-coissue` | compute | MFMA dtype mix (fp8 emulation check), transcendental/scalar overhead; MFMA+VALU co-issue, VALU dual issue |

Bottleneck → passes: `low-cu-utilization` triage-1/3, occ-waves, occ-spi ·
`tail-effect` and `moe-load-imbalance` triage-1, occ-waves · `memory-bound`
triage-2/3 + all `mem-*` · `compute-bound` and `dtype-emulation` triage-1,
compute-mix, compute-coissue · `pipeline-stalls` triage-2, pipe-lds*, mem-vmem-lat ·
`register-pressure` occ-waves, occ-spi · `launch-bound` no PMC.

All DRAM/fabric bandwidth metrics on gfx950 are `reference-only`: rocprofv3 sees
graphics-core PMC only, so `TCC_EA0_*` is the L2→EA request side, not the DRAM
controller ([mi350 data evidence_status](../../kernel-wiki/data/mi350_bottleneck_pmc.json)).

### rocprof-compute (alternative on gfx950)

For a speed-of-light / roofline view without designing passes
([rocprof_compute_workflow](../../mi355-profiling/references/rocprof_compute_workflow.md)):

```bash
rocprof-compute profile --name <run> --roof-only -- ./harness <args>   # roofline only, fast
rocprof-compute profile --name <run> -- ./harness <args>                # full counter set, many replays
rocprof-compute analyze -p workloads/<run>/<SoC>/ [--dispatch K] [--roofline-data-type FP16]
```

Output lands in `workloads/<name>/<SoC>/` under the working directory; run it from
`reports/<tag>/` so it stays in the run. The SoC folder name does not identify the
SKU — record the part. The `profile` stage-2 roofline runs on-device
microbenchmarks; that is GPU work like any other. The helpers are **not verified**
on rocprof-compute output; use its own `analyze`. Its derived metrics are not
kernel-wiki's verdict-carrying formulas: cite them as rocprof-compute values.

---

## gfx1250 (MI450) — follow the runbooks

| Step | Where | Notes for this skill |
|---|---|---|
| VMP arming | [mi450-pmc-collect §Step 1](../../mi450-pmc-collect/SKILL.md) | global, persistent, shared with other tenants: needs explicit authorization; `--check` first |
| Sanity pass | `counters/sanity_pmc.txt` via `pmc_run.sh` | always first; a CSV must exist and a VMP-dependent counter must be non-zero |
| Counter groups | `bottleneck_pmc.py --arch mi450 --emit-pmc <bottleneck>` → `pmc_run.sh -c <file> -g -k <regex> -n <range>` | `-g` = one rocprofv3 per group; required for multi-process workloads |
| Output | `<out>/pmc_<n>/…` or, with `-g`, `<out>/gNNN/pmc_<n>/…` | point `-o` at `$PROFILE_RUN_DIR/reports/<tag>/pmc` (absolute path); the helpers walk the tree |
| ATT | [mi450-att-collect](../../mi450-att-collect/SKILL.md) `att_run.sh -o <abs> -k <regex> -n <iter>` | start narrow: one SE (`-s 0x1`), one SIMD, one dispatch |

Every gfx1250 metric in kernel-wiki is `unvalidated`, triage thresholds are not
calibrated, and stepping (A0/B0) must be recorded; PMC data does not compare
across steppings ([mi450 data](../../kernel-wiki/data/mi450_bottleneck_pmc.json)).
Counter replay does not reproduce power/DPM pressure; clock and power behaviour
comes from `mi450-pm-capture`, separately authorized
([mi450-pmc-collect](../../mi450-pmc-collect/SKILL.md)).

---

## Kernel filtering

Profile only the dispatches you care about; other kernels lengthen replay and
dilute the capture.

| Flag | Seen in | Meaning |
|---|---|---|
| `--kernel-include-regex <re>` | [pmc_run.sh](../../mi450-pmc-collect/scripts/pmc_run.sh), [mi450-att-collect](../../mi450-att-collect/SKILL.md) | only matching kernels; a regex matching nothing exits 0 with no output |
| `--kernel-iteration-range <r>` | same | which matching dispatches (counts warm-up, `1` = first); **required** with `--att` |

Both appear only in the gfx1250 runbooks here; on gfx950 they are rocprofv3 CLI
options but **unverified on gfx950 in local sources** — confirm with
`rocprofv3 --help` and a T0 run. Whatever the filter, the helpers' `--kernel REGEX`
selects again at analysis time (mangled or demangled name).

---

## ATT (thread trace) — when PMC is blind

Use ATT when the deciding question is *where* waves wait: which `s_waitcnt` or
barrier, which loop stage, whether a tail exists, how issue evolves over time.
kernel-wiki's `pipeline-stalls` entry says PMC only splits stalls into broad
classes and points to `rocprofv3 --att`
([mi350-bottleneck-pipeline-stalls](../../kernel-wiki/wiki/mi350/mi350-bottleneck-pipeline-stalls.md)).
In this repo ATT is often the *first* diagnostic for an executable kernel
([att-first-diagnosis](../../../agent/method/att-first-diagnosis.md)): predeclare
the question and the smallest scope (dispatch, code object, SE/SIMD), check
observability before interpreting, and remember a sampled wave's local stall share
is not end-to-end time share.

- **gfx1250:** [mi450-att-collect](../../mi450-att-collect/SKILL.md). Output
  `<out>/tt/…/*.att`, code-object dumps, and `ui_output_agent_<n>_dispatch_<d>/`
  (populated only if rocprofv3 finished its teardown — an empty tree is a failed
  capture). `-att-decoder-summary.csv` `kernelDurationNs`/`meanGfxFreq` are the
  quick sanity check.
- **gfx950:** kernel-wiki lists `rocprofv3 --att` and PC sampling (ROCm 7.0+ on
  MI350/MI355X) as T3 ([mi350-bottleneck-triage](../../kernel-wiki/wiki/mi350/mi350-bottleneck-triage.md)).
  No gfx950 ATT runbook exists in this repo; the MI450 runbook's flags
  (`--att-simd-select`, `--att-shader-engine-mask`, …) are **unverified on gfx950
  here**. Streaming SQ counters into the trace (`--att-perfcounter-ctrl`,
  `--att-perfcounters`, `--att-activity`) are ROCm 7.0+ per
  [rocprofv3_counters](../../mi355-profiling/references/rocprofv3_counters.md).
- **Analysis:** kernel-wiki `analyze.py --capture <tree>` ingests ATT `ui_output`
  and decoded instructions, observability matrix first.

Put ATT trees under `reports/<tag>_att/` with their own manifest.

---

## After every collection

1. A CSV (or `.att` + populated `ui_output_*`) actually exists — rocprofv3 exiting
   0 proves nothing ([mi450-pmc-collect](../../mi450-pmc-collect/SKILL.md)).
2. One `pmc_N` per `pmc:` line; every planned counter has rows for your kernel.
3. `manifest.txt` written: command, input file hash, binary hash, node, GPU
   mapping, admission, rc, start/end ([00](00-directory-layout.md#standard-layout)).
4. kernel-wiki `capture_check.py` before any metric ([01 Phase 4](01-workflow.md#phase-4--check-then-compute)).
5. Bulk artifacts recorded in `evidence/` (hash, location, retention, owner).
