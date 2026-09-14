---
name: mi450-att-collect
description: Capture and decode an ATT / SQTT instruction-level thread trace on MI450/gfx1250 with rocprofv3, including the parts that fail silently — the mandatory --kernel-iteration-range, a --kernel-include-regex so you trace one kernel instead of everything, the shader-engine/SIMD scope that controls trace size, the LD_LIBRARY_PATH the decoder needs, and the separate decode step that turns raw .att into the ui_output JSON tree. Use when collecting an ATT/SQTT trace, when rocprofv3 --att writes nothing or no ui_output_*/ JSON appears, or when the user mentions ATT, SQTT, thread trace, att-decode, ui_output JSON, wave timeline, or per-wave instruction traces.
disable-model-invocation: true
---

# MI450 ATT / SQTT collection

An ATT (Advanced Thread Trace, a.k.a. SQTT) is a per-wave, instruction-level
timeline: for the selected shader engine / SIMD it records every instruction
issue, stall and duration for one kernel dispatch. It answers "where did the
waves spend cycles" — the level below PMC counts. Counters tell you *how much*;
ATT tells you *where in the shader*.

Collection is **two steps**, and each fails **silently** in its own way:

| step | tool | silent failure |
|---|---|---|
| 1. collect | `rocprofv3 --att` | no `--kernel-iteration-range` → hard error; wrong/absent `--kernel-include-regex` → traces every kernel (or matches nothing and exits **0** writing no `.att`) |
| 2. decode  | `att-decode <lib> <att>` | missing `/opt/rocm/lib/llvm/lib` on `LD_LIBRARY_PATH` → decoder can't disassemble; run from the wrong CWD → `ui_output_*/` lands somewhere unexpected |

`rocprofv3 --att` writes only the **raw** `<pid>_<tid>_shader_engine_*.att` plus
the code-object dumps. The **JSON the UI/loader reads** (`code.json`, per-wave
`se*_sm*_sl*_wv*.json`, `occupancy.json`, `realtime.json`, `wstates*.json`) is
produced by the *decode* step. Collecting without decoding leaves you with an
opaque binary.

## Prerequisites

- `rocprofv3` (`rocprofv3 --version`). Searched at `$ROCM_PATH/bin` then `PATH`;
  override with `ROCPROF`.
- The trace decoder: `att-decode` + `librocprof-trace-decoder.so`. Bundled here
  in [`bin/`](bin/); a system copy also lives at
  `/opt/rocm/lib/librocprof-trace-decoder.so`. Override with `ATT_DECODER` /
  `ATT_DECODER_LIB`.
- `python3` with `pandas` (only for the summary CSVs in the decode step).
- A workload that launches the kernel **you** want to trace, and its **exact
  kernel symbol name** (or a regex fragment that uniquely matches it) for
  `--kernel-include-regex`. The kernel is always caller-specified — this skill
  makes no assumption about which one. Find the symbol with
  `llvm-readelf -sW <co>` / `rocprofv3 --list-...`, or just run once unfiltered
  and read the kernel column.

Unlike PMC, ATT does **not** need VMP register arming or
`ROCPROFILER_METRICS_PATH` — those are counter-only. It does share the
`LD_LIBRARY_PATH` requirement.

## Step 1 + 2 — the script

Everything the skill needs (`scripts/`, the bundled `bin/` decoder) is resolved
relative to the skill directory, so it runs from wherever the skill is installed.
Point `SKILL` at this directory once:

```sh
SKILL=<path to this skill dir>        # e.g. ~/.cursor/skills/mi450-att-collect

cd <workload dir>
"$SKILL/scripts/att_run.sh" -o /abs/out -k <kernel_regex> -- ./my_workload --args
```

`att_run.sh` discovers ROCm, builds `LD_LIBRARY_PATH` (ROCm + the rocm-sdk core
under the active python prefix + `llvm/lib`), runs `rocprofv3 --att`, **checks a
`.att` was actually produced** (exit 0 with none means the regex matched no
launched kernel or the iteration range does not exist), then decodes every
`.att` into `<out>/tt/ui_output_*/`.

Options: `-o` absolute out dir (required), `-k` kernel regex (strongly
recommended), `-n` iteration range (default `1`), `-s` shader-engine mask
(default `0x1`), `-m` SIMD select (default `1`), `--require-idle-gpu` (opt-in
GPU idle gate, see below). Overrides: `ATT_SKILL_DIR`, `ROCM_PATH`, `ROCPROF`,
`ATT_DECODER`, `ATT_DECODER_LIB`, `SKIP_ARCH_CHECK`, `ATT_AQL_DIR`,
`ATT_LIBRARY_PATH`, `ATT_TIMEOUT`, `ATT_STABLE_SECS` — see
[Portability](#portability-other-systems-and-containers).

### Scope controls trace size — start narrow

An ATT buffer fills fast. Trace **one SE, one SIMD, one dispatch** first:

| knob | narrow (default) | wide | effect |
|---|---|---|---|
| `-s` shader-engine-mask | `0x1` (SE0) | `0xFFFF` (all SEs) | linear in trace size |
| `-m` simd-select | `1` | — | which SIMD within the WGP |
| `-n` iteration-range | `1` | `50000` | which dispatch of the matched kernel |

`--kernel-iteration-range` is **required** by rocprofv3 for `--att`. It counts
dispatches *matching the regex*, warmup included; `1` is the first one. Pick a
later index only if you specifically want steady state and have enough
iterations to reach it.

### The GPU idle gate (opt-in)

`--require-idle-gpu` (or `REQUIRE_IDLE_GPU=1`) makes `att_run.sh` refuse to
start the collect step unless `rocm-smi --showpids` reports the GPU idle. It is
off by default; without the flag or the env var the script behaves exactly as
before. The gate runs once, immediately before the profiler is launched, and
the profiler is never started when the gate trips.

The gate is deliberately **three-state**, and the states map to exit codes:

| gate returns | meaning | `att_run.sh` exit |
|---|---|---|
| `0` | `No KFD PIDs currently running` seen | proceed to the collect step |
| `1` | still busy after `GPU_GATE_TRIES` checks, `GPU_GATE_INTERVAL` s apart | `75` |
| `3` | **probe failed** — `rocm-smi` unresolvable, non-zero exit, or timed out | `3` |

Only the literal string `No KFD PIDs currently running` counts as idle. The
probe is wrapped in `timeout "${GPU_GATE_PROBE_TIMEOUT:-30}"`; the binary is
`$ROCM_SMI` if set, else `$ROCM_PATH/bin/rocm-smi`, else the first `rocm-smi`
on `PATH`. While the GPU is busy, each check prints the attempt number and the
tail of the `rocm-smi` output, so you can see *who* is on the GPU. Knobs:
`GPU_GATE_TRIES` (default 20), `GPU_GATE_INTERVAL` (default 60 s),
`GPU_GATE_PROBE_TIMEOUT` (default 30 s), `ROCM_SMI` (binary override).

**Why three states and not a boolean.** Both incidents that motivated this gate
were *failed probes misread as negative results*. Once, `rocm-smi` was not on
`PATH` in a detached non-login shell, so the runner's `"command not found"` was
treated as "GPU busy" — it waited 20 minutes and then skipped the captures
entirely. Another time `rocm-smi` itself hung in D-state on a wedged GPU and
the runner spun for 100 minutes, again reading a broken probe as "busy". A
two-state gate collapses "I could not check" into "the GPU is busy", which
turns a broken probe into a silent, unbounded wait. Do not simplify this back
into a boolean: a probe failure must surface as exit `3`, never as "busy".

## The manual equivalent

If the script cannot be used — note that all three env pieces are required and
omitting any is silent:

```sh
cd <workload dir> && env HSA_XNACK=0 \
  LD_LIBRARY_PATH=$ROCM_PATH/lib:<...>/_rocm_sdk_core/lib:<...>/_rocm_sdk_core/lib/rocm_sysdeps/lib:<...>/_rocm_sdk_libraries/lib:$ROCM_PATH/lib/llvm/lib \
  rocprofv3 --att \
    --att-simd-select 1 --att-shader-engine-mask 0x1 \
    --kernel-iteration-range 1 \
    --kernel-include-regex <kernel_regex> \
    -d /abs/out/tt --output-format csv \
    -- ./my_workload --args

# then decode each raw .att -> ui_output_*/ json. The decoder writes ui_output_*/
# next to the .att it is given, so CWD does not matter:
"$SKILL/bin/att-decode" "$SKILL/bin/librocprof-trace-decoder.so" \
  /abs/out/tt/<host>/<pid>_<tid>_shader_engine_*.att
```

The `<...>` python prefix varies by host; find it with
`python3 -c "import sysconfig;print(sysconfig.get_paths()['purelib'])"`.
`"$SKILL/scripts/att_decode.py" -folder /abs/out/tt` wraps the decoder over
every `*.att` in a folder and also writes the `-att-decoder-summary.csv` /
`-att-realtime-summary.csv` aggregates (it finds `bin/` relative to itself).

## Output layout

```
<out>/tt/
  <host>/<pid>_<tid>_shader_engine_0_2.att      raw trace (binary)
  <host>/<pid>_gfx1250_code_object_id_*.out     disassembled code objects
  <host>/<pid>_agent_info.csv
  ui_output_agent_<n>_dispatch_<d>/             <- the JSON the UI/loader reads
    code.json                                   instructions + source mapping
    se0_sm1_sl0_wv0.json ...                    per-wave instruction timeline
    occupancy.json  realtime.json  wstates*.json  other_simd_se0_0.json
  stats_ui_output_agent_<n>_dispatch_<d>.csv
  <label>-att-decoder-summary.csv               per-file wave start/end, kernel ns, mean gfx freq
  <label>-att-realtime-summary.csv              shader_clock vs realtime_clock
  realtime.csv  decoded_instructions.csv
```

`kernelDurationNs` and `meanGfxFreq` in the decoder-summary are the quickest
sanity check that a real dispatch was traced: a non-zero duration that matches
the kernel's expected runtime and a plausible GHz-range gfx clock.

## mi_automation (yaml-driven) alternative

The same capture runs through `mi_automation`, which additionally records the
perf log and keeps everything under `out/<label>/`. Set `collect.att: true`, an
`att:` block, and disable the network mount / rocprof install so it does not
reach out:

```yaml
collect: { perf: true, att: true, pmlog: false, counters: false }
att:
  kernel_iteration_range: "1"
  kernel_include_regex: <kernel_regex>
  simd_select: 1
  shader_engine_mask: "0x1"
skip_mnt: true
skip_rocprof_install: true
workload_cmd: ./my_workload --args
workload_cwd: /abs/workload/dir
label: my_att_run
```

```sh
cd mi_automation && python3 mi_hlp.py yaml/my_att_run.yaml
```

Its `lib/collection.py:collect_sqtt` builds the identical `rocprofv3 --att`
command and `lib/att-decode.py` is the decode step this skill's
`att_decode.py` is ported from.

## Reading the results

Instruction/event semantics — the issue/stall model, the WGP/SIMD layout the
wave files map to, and how ATT relates to the counter hierarchy — are in the
[`mi400-perfmon-arch`](../mi400-perfmon-arch/SKILL.md) skill. For *how much*
rather than *where*, capture counters with
[`mi450-pmc-collect`](../mi450-pmc-collect/SKILL.md); ATT and PMC are
complementary (ATT is one dispatch on one SE; PMC aggregates all).

**ATT is one dispatch in isolation.** Like PMC replay, a single traced dispatch
on one SE does not accumulate power pressure, so DPM throttling that only shows
up under sustained load will not appear here. Capture power/clock behaviour
separately.

## Portability: other systems and containers

The same skill has to run against two different ROCm layouts, and the failure
modes of getting that wrong are loud but misleading. `att_run.sh` handles both;
this section exists so you recognise the signatures if you hit them by hand.

| layout | where the libs live |
|---|---|
| real install (bare-metal host) | `$ROCM_PATH/lib` holds the whole stack |
| pip wheel (most bring-up containers) | `/opt/rocm` is a symlink into `<purelib>/_rocm_sdk_core`; `<purelib>/_rocm_sdk_devel/lib` holds the rest |

**`LD_LIBRARY_PATH` order is load-bearing.** rocprofiler-sdk `dlopen`s the
**unversioned** `libhsa-amd-aqlprofile64.so`. In the wheel stack that soname
exists *only* under `_rocm_sdk_devel/lib`, while `/opt/rocm/lib` may ship a
versioned-only, differently-built copy. Two distinct aborts follow:

| symptom | cause | fix |
|---|---|---|
| `aqlprofile API table load failed: HSA_STATUS_ERROR` then signal 6 / `Resource deadlock avoided` | no unversioned soname anywhere on the path | put `_rocm_sdk_devel/lib` on `LD_LIBRARY_PATH` (or set `ATT_AQL_DIR`) |
| `att_lib_wrapper.cpp: Error loading decoder: 37` | `$ROCM_PATH/lib` came **first** and its mismatched build won the lookup | wheel dirs must precede `$ROCM_PATH/lib` |

`att_run.sh` therefore builds the path as
`ATT_AQL_DIR : _rocm_sdk_devel/lib : _rocm_sdk_core/lib : rocm_sysdeps/lib : _rocm_sdk_libraries/lib : $ROCM_PATH/lib : $ROCM_PATH/lib/llvm/lib`,
skipping whatever does not exist — on a real install that collapses back to the
original `$ROCM_PATH/lib:$ROCM_PATH/lib/llvm/lib`. It also prints the
aqlprofile it resolved, and warns before launching if none was found.

**Do not "fix" this by symlinking** `libhsa-amd-aqlprofile64.so -> .so.1` in
`/opt/rocm/lib`. The mismatched build then loads happily and **hangs rocprofv3
at teardown** instead — a much worse failure to debug.

**The gfx1250 arch check runs after `LD_LIBRARY_PATH` is exported.** In
containers `rocminfo` may not link without the right library path, and a failed
probe used to print a misleading "GPU is not gfx1250" warning. The script now
distinguishes three outcomes: rocminfo absent (`arch check skipped: rocminfo not
found`), rocminfo ran without gfx1250 (real warning), and rocminfo failed to run
(`arch check skipped: rocminfo failed`).

**The profiler may hang after it has already finished.** On some stacks
rocprofv3 writes a complete `.att`, runs its output generation, and then never
exits, ignoring `SIGTERM` (its own crash handler swallows it). The script runs
the collect step in its own process group and watches the output directory: once
the byte count stops growing and the `ui_output_*/` tree is complete (both `code.json` and `se*wv*.json` present) for `ATT_STABLE_SECS` (default 240) it kills the
profiler and proceeds. `ATT_TIMEOUT` (default 1800 s) is the hard backstop. A
non-zero collect exit no longer discards the trace — if a `.att` exists, the
decode step runs anyway.

**Running the script from outside the skill tree** is supported: `SKILL_DIR` is
resolved through symlinks and can be forced with `ATT_SKILL_DIR`. The script
fails fast (exit 66) with the expected paths rather than dying later inside the
decode step. `ATT_DECODER` / `ATT_DECODER_LIB` are exported for
`att_decode.py`, so the bundled decoder is used no matter where it is invoked
from.

**The decoder writes into its CWD.** `att_decode.py` runs it with `cwd` set to
the trace folder, because a container's image WORKDIR is frequently not writable
by the calling user. A decode that produces no `realtime.csv` is reported and
skipped instead of aborting the whole batch.

### Who actually produces `ui_output_*/`

This one is easy to get backwards. **`bin/att-decode` does NOT build the
per-wave JSON tree** — it only emits `realtime.csv` and
`decoded_instructions.csv`, which `att_decode.py` aggregates into the two
summary CSVs. The populated `ui_output_agent_<n>_dispatch_<d>/` tree
(`code.json`, `se*_sm*_sl*_wv*.json`, `occupancy.json`, `wstates*.json`) and
`stats_ui_output_*.csv` are written by **rocprofv3 itself, during its teardown**,
after the workload exits.

Consequence: anything that stops rocprofv3 between "the `.att` is written" and
"output generation finished" leaves an **empty** or **truncated** `ui_output_*/`
directory while everything else looks fine. The original script treated the mere
existence of that directory as success; it now requires `code.json` AND at least
one `se*wv*.json` in each `ui_output_*/` and exits 73 listing the missing files
(the raw `.att` and the summary CSVs from that run remain valid;
`ATT_STABLE_SECS` and/or `ATT_TIMEOUT` can be raised to wait longer).

The watchdog that stops a hung profiler now includes a **completeness gate**:
even when the output byte count stabilises, it waits for `code.json` + at least
one `se*wv*.json` before firing (logging `[att_run] output stable but ui_output
incomplete (no code.json yet); still waiting` each cycle). `ATT_TIMEOUT` remains
the hard backstop. The default `ATT_STABLE_SECS` was raised from 90 s to 240 s
after observing generation stalls lasting ~60–90 s on real hardware.

The sharpest way to trip over this: **do not run the profiler under job control.**
Four consecutive captures started under `set -m` each left an **empty**
`ui_output_*/` tree, the output size stalled around 43.7 MB and never grew;
without `set -m` and signalling only the PID, captures produced complete 11-file
trees and output that grew to ~47 MB (verified on two hosts). That is an observed
correlation and a working remedy, not an established mechanism: the
`caught signal 15 ... finalizing after signal 15` line appears at the same point
(right after `Failed to destroy queue`) in the **successful** captures too, so it
is **not** a reliable failure indicator on its own. Check the artefact instead:
an **empty or incomplete `ui_output_*/`** directory — no `code.json` — is the
reliable failure indicator, whatever the log says. `att_run.sh` therefore starts
the profiler in the script's own process group and, when the watchdog has to
intervene, signals the PID (SIGTERM, 30 s grace, then SIGKILL to the PID and its
children) and never the group.

## Checklist

```
- [ ] rocprofv3 present and reporting a version
- [ ] kernel symbol name known and passed via -k / --kernel-include-regex
- [ ] --kernel-iteration-range set (required for --att)
- [ ] LD_LIBRARY_PATH includes $ROCM_PATH/lib/llvm/lib
- [ ] a .att actually exists under <out>/tt (exit 0 does not imply output)
- [ ] decode ran and <out>/tt/ui_output_*/ contains code.json + se*_wv*.json
- [ ] decoder-summary kernelDurationNs / meanGfxFreq look like a real dispatch
- [ ] started narrow (one SE, one SIMD, one dispatch) before widening the mask
- [ ] in a container: att_run.sh printed an `aqlprofile:` line (not the warning)
- [ ] collect exited on its own, or the watchdog stopped a post-finalize hang
- [ ] `ui_output_*/` is POPULATED, not just present (empty = exit 73)
- [ ] a workload that can fault: set `ATT_NOPROGRESS_SECS` so it fails fast
- [ ] GPU must be exclusive? pass --require-idle-gpu (exit 75 = busy, 3 = probe failed)
```
