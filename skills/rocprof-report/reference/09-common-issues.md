# Common issues

Recurring problems with rocprofv3 captures on MI355X/gfx950 and MI450/gfx1250,
each with its local source. If an issue is not listed, do not guess a fix:
record the symptom and what would close it.

---

## Collection produced nothing, or zeros

### rocprofv3 exited 0 but no CSV exists

rc 0 is not success. On MI450 three prerequisites fail silently
([mi450-pmc-collect](../../mi450-pmc-collect/SKILL.md)):

| Missing | Symptom | Fix (runbook) |
|---|---|---|
| `ROCPROFILER_METRICS_PATH` → directory holding the bundled `config.yaml` | counter names not recognised, exit 0, nothing written | `pmc_run.sh` sets it; by hand, point it at `skills/mi450-pmc-collect/counters/` |
| `LD_LIBRARY_PATH` with the ROCm SDK libs (incl. the unversioned aqlprofile soname) | profiler library never loads; or `aqlprofile API table load failed` + SIGABRT | let `pmc_run.sh` / `att_run.sh` build the path; do not symlink the soname (hangs at teardown) |
| kernel regex matches nothing / iteration range past the end | exit 0, no output (`.att` or CSV) | test the regex on a T0 run ([02](02-target-and-build.md#kernel-names)) |

The only reliable signal is a produced file with rows for the expected kernel and
counters. gfx950: a `*_ACCUM` counter without `-E extra_counters.yaml` is dropped
with rc 0 and no row ([mi350 data](../../kernel-wiki/data/mi350_bottleneck_pmc.json)).

### Whole counter blocks read exactly 0 (MI450)

VMP registers not armed: blocks such as `TX_*` read 0 regardless of traffic.
`scripts/vmp_setup.sh --check` reports state (exit 0 armed, 1 not armed, 2 cannot
tell). Arming writes persistent GPU state shared with every tenant — it needs
explicit authorization ([mi450-pmc-collect](../../mi450-pmc-collect/SKILL.md),
[AGENTS.md](../../../AGENTS.md)). A zero from an unarmed block is **not** a
measured zero; record it as invalid.

### Counter missing from the capture

Missing ≠ zero ≠ "defined but not collected" ([AGENTS.md](../../../AGENTS.md)).
The helpers report `missing` with the counter names. Run
`bottleneck_pmc.py --check-avail avail.txt` against `rocprofv3 -L` from **this**
node ([03](03-collection.md#check-availability-on-this-node)). On gfx1250,
`rocprofv3-avail` shows only ROCm's built-in counters by design.

### Profiler hangs

- MI450 multi-process workload in one-shot mode: hangs in `waitpid()` after group 1;
  use `-g` ([mi450-pmc-collect](../../mi450-pmc-collect/SKILL.md)).
- rocprofv3 wrapped around a shell loop of launches did not exit; profile the binary
  directly ([C0-env](../../../evidence/runs/stage1-mxfp8-tech-ab-20260929/checkpoints/C0-env.md)).
- MI450 ATT: the profiler may hang after writing the trace, and an interrupted
  teardown leaves `ui_output_*/` empty; `att_run.sh` handles this (exit 73 =
  incomplete). Do not run it under job control (`set -m`)
  ([mi450-att-collect](../../mi450-att-collect/SKILL.md)).

---

## Output is a `.db`, not CSV

Newer ROCm makes rocprofv3 write a database by default with `rocpd` as the
export tool (stated for ROCm 7.0 in
[tooling_overview](../../mi355-profiling/references/tooling_overview.md)). The
helpers find no `*_kernel_trace.csv` / `*_counter_collection.csv`, see `*.db`
files and stop with a hint ([rocprof_io.py](../helpers/rocprof_io.py)). Re-collect
with CSV output (`-f csv` / `--output-format csv` as in the MI runbooks). A `rocpd`
conversion route is **unverified here**.

---

## Concurrent profiler sessions

Two rocprofv3 sessions on one node — **even on different GPUs** — corrupted SQ
counters and `kernel_ns` in this repo's calibration run (C-xgpu O4). One profiler
session per node; any rocprofv3 session is `node-exclusive`
([mi350 data](../../kernel-wiki/data/mi350_bottleneck_pmc.json),
[gpu-scheduling](../../../agent/policies/gpu-scheduling.md)). A capture taken while
another session ran is invalid, not "noisy". The runbooks' `--require-idle-gpu`
gate is node-wide and is a probe, not a reservation; a failed probe (exit 3) means
unknown, never idle.

---

## Kernel not matched / wrong kernel

- `Kernel_Name` in the trace is mangled for HIP kernels; the helpers' `--kernel`
  matches mangled or demangled (demangling needs `llvm-cxxfilt` or `c++filt` on
  `PATH`) ([rocprof_io.py](../helpers/rocprof_io.py)).
- A regex that matches several template instances mixes them; anchor on the
  mangled template arguments.
- Your symbol absent from T0 → the kernel did not run (fallback path, untuned
  config, failed load) ([engagement_verification](../../mi355-profiling/references/engagement_verification.md)).
- Two captures name the kernel differently (renamed variant) → `compare` pairs
  nothing; use `--kernel` or `--compare-by rank` and check the pairs
  ([analyze_run.py](../helpers/analyze_run.py)).

---

## Partition mode changes the machine

CPX and other compute partitions expose fewer CUs and fewer XCDs/L2 channels to the
process: `num_xcd` is 8/4/2/1 for SPX/DPX/QPX/CPX
([mi350 data runtime_variables](../../kernel-wiki/data/mi350_bottleneck_pmc.json)).
Every per-CU, per-XCD and %-of-peak number depends on it. The helpers take
`cu_per_gpu` from `agent_info.Cu_Count` and `num_xcd` from `Num_Xcc`; record the
partition mode in the report, and do not compare runs across modes. A tuning DB
keyed on CU count does not match a partitioned device
([engagement_verification](../../mi355-profiling/references/engagement_verification.md)).
On gfx1250, `XCD_COUNT` defaults to 8 in `pmc_run.sh`; confirm with `rocminfo`.

`se_per_gpu` is read from `agent_info.Num_Shader_Banks` on the **assumption** that
it equals rocminfo's "Shader Engines"; override with `--var se_per_gpu=N` if not
([wiki_bridge.py](../helpers/wiki_bridge.py)).

---

## GRBM counters are summed over XCDs

On gfx950, raw `GRBM_GUI_ACTIVE` and `GRBM_SPI_BUSY` from rocprofv3 are sums over
all XCDs **including idle ones**; divide by `num_xcd` before using them as a
denominator. `raw/8` approximates a per-XCD max in SPX but is not an identity.
GRBM ticks at ~2.40–2.44 GHz per XCD, close to but not the shader clock — do not
convert it to time with `max_sclk` ([mi350 data](../../kernel-wiki/data/mi350_bottleneck_pmc.json)).
On gfx1250 the GRBM budget is 1 counter per pass, so ratios of two GRBM counters
(e.g. `spi_util`) can only come from two replays; the helpers refuse that as
`cross-pass` ([mi450 data](../../kernel-wiki/data/mi450_bottleneck_pmc.json)).

---

## Kernel-trace resource columns

Measured on rocprofv3 1.1.0 / MI355X ([mi350 data trace_fields](../../kernel-wiki/data/mi350_bottleneck_pmc.json)):

| Column | Meaning | Trap |
|---|---|---|
| `VGPR_Count` | half of the combined Arch-VGPR + AGPR allocation; `Accum_VGPR_Count` was 0 on every measured kernel | occupancy needs `2 × (VGPR_Count + Accum_VGPR_Count)` |
| `SGPR_Count` | SGPRs aligned to 16 | SGPR is a separate occupancy limit |
| `LDS_Block_Size` | **static** LDS bytes only | dynamic LDS is invisible: 0 for dynamic-only kernels |
| `Scratch_Size` | bytes per lane | > 0 means spills/private memory |

Dynamic LDS therefore has to come from the launch code or the code object, not the
trace; occupancy reasoning from `LDS_Block_Size` alone can be wrong. The compiler's
occupancy remark is a compile-time upper bound, not measured residency
(register-pressure entry in the same file). On gfx1250 none of these columns is
verified; do not carry the ×2 rule over
([mi450 data trace_fields](../../kernel-wiki/data/mi450_bottleneck_pmc.json)).

---

## Profiling perturbs what you measure

- Counter collection replays the kernel; tracing adds overhead. Profiled durations
  are diagnostic, never performance ([common_pitfalls](../../mi355-profiling/references/common_pitfalls.md)).
- Under counter replay each group runs in isolation, so power pressure and DPM
  throttling do not build up: two data configurations 27 % apart standalone were
  under 1 % apart in PMC on MI450 ([mi450-pmc-collect](../../mi450-pmc-collect/SKILL.md)).
  Same for a single ATT dispatch.
- Short kernels (< ~1 ms): occupancy figures can be inaccurate
  ([mi350 collection_notes](../../kernel-wiki/data/mi350_bottleneck_pmc.json)).
- Speed claims: unprofiled A/A–A/B with held-out rerun, node conditions recorded
  ([gpu-scheduling](../../../agent/policies/gpu-scheduling.md)). Clock locking is a
  global change; in this repo do it only with authorization, otherwise monitor and
  record ([AGENTS.md](../../../AGENTS.md)).

---

## Multi-GPU: which agent is which

The kernel trace labels the device as `Agent_Id` = `"Agent N"`; that `N` is the
`Node_Id` of a row in `*_agent_info.csv` (CPU and GPU agents share the numbering).
The helpers map `Agent N` → `Node_Id N` to read `Gfx_Target_Version`, `Cu_Count`,
`Num_Xcc`, `Wave_Front_Size` ([rocprof_io.py](../helpers/rocprof_io.py); e.g.
`"Agent 4"` in this repo's C01 capture). This is not the HIP device ordinal; record
the physical device you reserved (PCI/UUID) separately
([gpu-scheduling](../../../agent/policies/gpu-scheduling.md)). A run log line
"Attempt to enable hip visiblity for agent-2 which is not visible to HSA" appears in
a capture whose manifest records rc 0 and all passes written
([run.log](../../../evidence/runs/stage1-mxfp8-tech-ab-20260929/corpus/C01/profile/abpmc-C01/20260929T194110Z-1277308/run.log));
its meaning is not established here.

---

## Metrics with weak verdicts

Every helper output carries the kernel-wiki verdict of the formula
([analyze_run.py](../helpers/analyze_run.py), [make_report.py](../helpers/make_report.py)):

| Verdict | Meaning | Use |
|---|---|---|
| `formula-ok` | formula checked on MI355X hardware | cite, with scope (that node/toolchain) |
| `reference-only` | GC-side proxy: all DRAM/fabric bandwidth and stall metrics on gfx950 | direction only; confirm with timing A/B |
| `untestable-here` | could not be validated in the calibration (e.g. `wave_dep_wait`, `vmem_latency`) | corroborate with ATT or another metric |
| `open` | formula still open (`wave_quantization`, `valu_dual_issue`) | do not use alone |
| `formula-wrong` | known wrong | do not use |
| `unvalidated` | every gfx1250 metric (vendor expression or composed; not certified as a formula) | say so at each use |

Note that kernel-wiki's gfx950 `pipeline-stalls` triage rule rests on
`wave_dep_wait`, which is `untestable-here` — a stall verdict from it needs ATT
([mi350 data](../../kernel-wiki/data/mi350_bottleneck_pmc.json)).
Counter-level caveats also matter: `SQ_INSTS_LDS` does **not** include flat-to-LDS
loads despite the `-L` description; an MX-scale MFMA with any fp8 operand counts in
`SQ_INSTS_VALU_MFMA_MOPS_F8` (same file).

---

## Helper statuses and the cross-pass refusal

| Status | Meaning | What closes it |
|---|---|---|
| `missing` | an input counter is not in that pass | collect it (kernel-wiki pass for that metric) |
| `cross-pass` | every input exists, but only spread over different passes | put them in **one** `pmc:` line and re-collect |
| `not-evaluable` | formula is prose/placeholder, or needs `reduce(X, max)` that the aggregated CSV cannot recover | another instrument, or the per-instance data |
| `undefined` | denominator is 0 in that dispatch | read the raw counts; e.g. `cvt_per_mfma` on a kernel with no MFMA is NA, not 0 |

The cross-pass message reads: *"needs A, B; they were collected in different
passes (pmc_1, pmc_2) — different replays are not spliced. Collect them in one
pass."* It is a refusal by design: `pmc_1` and `pmc_2` are different executions,
and kernel-wiki's own rules say not to splice across replays
([analyze_run.py](../helpers/analyze_run.py),
[mi350 triage rules](../../kernel-wiki/data/mi350_bottleneck_pmc.json),
[att-first-diagnosis](../../../agent/method/att-first-diagnosis.md)). If one pass
cannot hold the inputs (slot budget, [03](03-collection.md#slot-limits)), the
metric is not measurable with this tool on this part; say that in the report.

`metrics computed N/M` in the summary is expected to be well below M after triage
only — most metrics belong to T2 passes you did not run.

---

## Arch not recognised

`arch: gfx=… — no kernel-wiki bottleneck data for it; metrics NOT computed` means
the agent's `Gfx_Target_Version` maps to neither `mi350` nor `mi450`. The helpers
will not borrow another generation's formulas. If the detection is wrong (e.g. an
`agent_info` without GPU rows), pass `--arch` explicitly and say why in the report
([analyze_run.py](../helpers/analyze_run.py)).
