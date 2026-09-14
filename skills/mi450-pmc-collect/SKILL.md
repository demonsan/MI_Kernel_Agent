---
name: mi450-pmc-collect
description: Collect hardware performance counters (PMC) on MI450/gfx1250 with rocprofv3, including the two prerequisites that fail silently — VMP register arming via umr, and pointing ROCPROFILER_METRICS_PATH at gfx1250 counter definitions. Use when gathering PMC data, when counters read zero or rocprofv3 produces no output, or when the user mentions rocprofv3 counters, ROCPROFILER_METRICS_PATH, VMP registers, PERF_SEL counters or per-dispatch counter collection.
disable-model-invocation: true
---

# MI450 PMC collection

Counters come from `rocprofv3`. Everything below exists because three things fail
**silently** — producing zeros, or no output at all, but never an error:

| failure | symptom |
|---|---|
| VMP registers not armed | whole counter blocks (`TX_*` among them) read exactly `0` regardless of traffic |
| `ROCPROFILER_METRICS_PATH` unset | rocprofv3 does not recognise the counter names, exits **0**, writes nothing |
| `LD_LIBRARY_PATH` missing ROCm SDK libs (especially `_rocm_sdk_devel` for the unversioned aqlprofile soname) | profiler library never loads; workload runs to completion, no counters; or `aqlprofile API table load failed` + SIGABRT |

## Prerequisites

- `rocprofv3`. Verify with `rocprofv3 --version`. Searched at `$ROCM_PATH/bin` then on
  `PATH`; override with `ROCPROF`.
- Passwordless sudo **on the host**, for the VMP step only.
- `cmake` + `libdrm-dev` `libncurses-dev` `libpciaccess-dev`, only if umr has to be built.

Everything else — SDK library paths, GPU instance number, counter definitions — is
discovered or bundled. Nothing in this skill hardcodes a ROCm version, a Python version,
or a card number.

## Moving to another machine

| assumption | how it is handled | if it does not hold |
|---|---|---|
| GPU is gfx1250 | `pmc_run.sh` compares against `rocminfo` and warns | supply matching definitions via `PMC_METRICS_PATH`, or `SKIP_ARCH_CHECK=1` |
| 8 XCDs | `XCD_COUNT` default | set `XCD_COUNT` |
| VMP base `0x3B120`, stride `0x40000` | defaults, gfx1250-specific | set `VMP_BASE` / `XCD_STRIDE` |
| ROCm at `/opt/rocm` | searched, symlinks resolved | set `ROCM_PATH` |
| SDK under a Python prefix | searched across wheel libs (`_rocm_sdk_devel`, `_rocm_sdk_core`, `_rocm_sdk_libraries`), prepended before `$ROCM_PATH/lib` | set `PMC_AQL_DIR` or `LD_LIBRARY_PATH` |
| GPU DRM instance | probed via `ip_discovery` | set `GPU_INSTANCE` |
| a usable umr exists | probed by reading a register; built if not | set `UMR_BIN` or `UMR_SRC` |

The counter definitions are the one genuinely architecture-bound piece: they are
generated per-ASIC, and on a different GPU the names resolve to nothing. Collection then
produces no output rather than wrong numbers, so the failure is at least loud once the
CSV check is applied.

## Step 1 — arm the VMP registers

Run this **on the host** — it needs sudo and direct register access.

```sh
scripts/vmp_setup.sh --check     # report state, change nothing
scripts/vmp_setup.sh             # read, write 0x400 where needed, verify
```

Exit codes are distinguishable, because "not armed" and "cannot tell" need different
responses: `0` all armed, `1` reachable but not armed, `2` cannot determine (no sudo, no
GPU, no usable umr — the normal result inside a container).

One register per XCD at `0x3B120 + xcd*0x40000`, each set to `0x400`. The script finds
the GPU's DRM instance, locates or builds a working umr, then reads back every register
it writes.

It is worth knowing what it handles, because each of these cost a debugging round:

- **The DRM instance is not fixed.** umr's `-i` is the card number. On this class of host
  most `/sys/class/drm/card*` entries have no device id; the script picks the one with an
  `ip_discovery` tree. (`mi_automation`'s `lib/umr.py` hardcodes `-i 1` while the GPU was
  on card0.)
- **An installed umr may predate the ASIC.** A 2023 build fails with
  `Cannot find asic file [0x75c1.asic]`. The script *probes by reading a register* rather
  than trusting that the binary exists, and rebuilds if the probe fails.
- **A umr built inside a container will not run on the host.** It links that container's
  `libLLVM.so.18.1`. The rebuild uses `-DUMR_NO_LLVM=ON` — LLVM is only for shader
  disassembly, and register access does not need it.

Overrides: `UMR_BIN`, `UMR_SRC`, `UMR_BUILD`, `GPU_INSTANCE`, `XCD_COUNT`, `VMP_BASE`,
`XCD_STRIDE`.

These registers are **persistent GPU state shared with every other tenant** on the part.
Arming them only enables monitoring, but it is a global change.

## Step 2 — collect

```sh
S=~/.cursor/skills/mi450-pmc-collect/scripts

cd <workload dir>
$S/pmc_run.sh -o /abs/out -- ./my_workload --args           # 6-counter sanity list
$S/pmc_run.sh -o /abs/out -c mi450_pmc.txt -- ./my_workload  # all 4863 (single-process workloads only)
$S/pmc_run.sh -o /abs/out -c mi450_pmc.txt -g -- ./my_workload  # all 4863, one rocprofv3 per group (recommended full sweep)
$S/pmc_run.sh -o /abs/out -k tdm_read -n 1 -- ./my_workload  # narrow to one kernel
```

`pmc_run.sh` discovers the environment instead of assuming it: it locates `rocprofv3`,
builds `LD_LIBRARY_PATH` by searching for the ROCm SDK under whatever Python prefix
exists, sets `ROCPROFILER_METRICS_PATH`, checks the GPU architecture against the bundled
definitions, reports the VMP state, and **verifies a CSV was actually produced** — which
is the only reliable success signal, since rocprofv3 exits 0 having written nothing when
counter names do not resolve.

Options: `-o` absolute output dir (required), `-c` counter list, `-k` kernel regex,
`-n` iteration range, `-g`/`--per-group` one rocprofv3 invocation per counter group,
sequential and individually bounded (see "Replay deadlock" below),
`--require-idle-gpu` opt-in GPU idle gate (see "The GPU idle gate" below).
Overrides: `ROCM_PATH`, `ROCPROF`, `PMC_METRICS_PATH`, `SKIP_ARCH_CHECK`,
`PMC_AQL_DIR` (escape hatch for unversioned `libhsa-amd-aqlprofile64.so`
location), `PMC_GROUP_TIMEOUT` (seconds per group in `-g` mode, default 900),
`REQUIRE_IDLE_GPU` (same as the flag), `ROCM_SMI`, `GPU_GATE_TRIES`,
`GPU_GATE_INTERVAL`, `GPU_GATE_PROBE_TIMEOUT` (gate knobs).

Output is `<out>/pmc_<n>/<host>/<pid>_counter_collection.csv`, one row per
(dispatch, counter) pair with kernel name, grid size, VGPR/SGPR/LDS and timestamps.

The equivalent by hand, if the script cannot be used — note that all three of these
environment pieces are required and that omitting any is silent:

```sh
cd <workload dir> && env HSA_XNACK=0 \
  LD_LIBRARY_PATH=$ROCM_PATH/lib:<...>/_rocm_sdk_core/lib:<...>/_rocm_sdk_core/lib/rocm_sysdeps/lib:<...>/_rocm_sdk_libraries/lib \
  ROCPROFILER_METRICS_PATH=<skill>/counters/ \
  rocprofv3 -i <skill>/counters/sanity_pmc.txt -d /abs/out -f csv -- ./my_workload
```

The `<...>` prefix varies by host; find it with
`python3 -c "import sysconfig;print(sysconfig.get_paths()['purelib'])"` or by locating
`_rocm_sdk_core/lib` directly.

### Counter definitions

`ROCPROFILER_METRICS_PATH` points at a **directory**, and rocprofiler-sdk looks for
exactly `config.yaml` inside it — the filename is hardcoded in `metrics.cpp` and
`firmware_restrictions.cpp`. Bundled here as [`counters/config.yaml`](counters/config.yaml):

| | ROCm built-in | bundled here |
|---|--:|--:|
| counter entries | 1142 (232 for gfx1250) | **5768, all gfx1250** |
| `GL2C_PERF_SEL_READ` etc. | absent | present |

The built-in set exposes aggregate metrics (`GL2C_EA_RDREQ`, `..._32B_sum`); the bundled
one exposes raw hardware `PERF_SEL` events, a level below. It also carries a
`firmware_restrictions:` section read from the same file, so do not hand-trim it.

Note `rocprofv3-avail` **overwrites** `ROCPROFILER_METRICS_PATH` with the ROCm path
(`rocprofv3-avail.py`), so it always lists only the built-in counters. Its output
disagreeing with what collection accepts is expected, not a fault.

### Counter lists

| list | counters | groups | use |
|---|--:|--:|---|
| [`counters/sanity_pmc.txt`](counters/sanity_pmc.txt) | 6 | 1 | validate the pipeline first |
| [`counters/mi450_important_counters.txt`](counters/mi450_important_counters.txt) | 3496 | 52 | curated subset |
| [`counters/mi450_pmc.txt`](counters/mi450_pmc.txt) | 4863 | 89 | everything |

Groups matter: rocprofv3 **replays the whole workload once per group**. 89 groups over a
~3 ms dispatch took ~80 s. Always start with `sanity_pmc.txt`. With a multi-process
workload that replay deadlocks inside a single rocprofv3 — see "Replay deadlock"
below; use `-g`.

rocprofv3 warns that this text format is deprecated in favour of YAML/JSON
(`jobs: - pmc: [...]`); it still works.

### Replay deadlock: multi-process workloads

The one-shot form (`-c mi450_pmc.txt` without `-g`) replays the workload once per
group **inside a single rocprofv3 process**. If the workload spawns multiprocessing
children that outlive the collection, rocprofv3 collects group 1, writes its CSV,
then **hangs forever in `waitpid()`** waiting for a child that never exits — the
sweep never reaches group 2. In the worst case observed, this wedged the KFD
interface so badly that `rocm-smi` went into uninterruptible D-state and the host
had to be rebooted.

Two mitigations, combinable:

1. **Use a single-process workload.** No leftover children, nothing for rocprofv3 to
   wait on. The one-shot `-c mi450_pmc.txt` form is **only safe for single-process
   workloads**.
2. **Use `-g`** so each group is a separate, bounded rocprofv3 invocation. A wedged
   group is killed after `PMC_GROUP_TIMEOUT` seconds (default 900, via
   `timeout -k 30`), logged as `csv=NONE`, and the sweep continues; three consecutive
   failures abort the sweep as a broken setup. Measured: the full 89-group sweep ran
   17.5 minutes with zero failures this way.

With `-g`, each group writes `<out>/gNNN/pmc_<n>/<host>/<pid>_counter_collection.csv`
and prints one greppable progress line per group
(`[pmc_run] group NNN/TOTAL rc=0 csv_bytes=... rows=...`); the script exits non-zero
if any group failed.

### The GPU idle gate (opt-in)

`--require-idle-gpu` (or `REQUIRE_IDLE_GPU=1`) refuses to launch rocprofv3
unless `rocm-smi --showpids` reports the GPU idle — before the single
invocation in one-shot mode, and before **every** group in `-g` mode, since a
neighbour can start between groups. It is off by default; without the flag or
the env var the script behaves exactly as before. When the gate trips
mid-sweep, the sweep aborts cleanly and prints the summary of the groups
collected so far (plus the failed-group list and the output location) instead
of dying silently.

The gate is deliberately **three-state**, and the states map to exit codes:

| gate returns | meaning | `pmc_run.sh` exit |
|---|---|---|
| `0` | `No KFD PIDs currently running` seen | proceed |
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

## Reading the results

Event *semantics* — the WGP/GL0/GL1/GLARB/GL2/EA counting hierarchy, instance
counts to normalise by, the slide-name ↔ `PERF_SEL` mapping, unit traps and
closure identities — are in the [`mi400-perfmon-arch`](../mi400-perfmon-arch/SKILL.md)
skill. What follows is the minimum needed to not misread a dump.

**Counter naming carries semantics.** A bare counter is an event count. The `_LEVEL`
suffix accumulates queue depth *every cycle*, so it is occupancy, not a count. `_LEVEL_<n>`
is a histogram bucket: cycles spent at depth `n`.

Their quotient is the mean cycles a request stays outstanding — Little's law per block:

```
mean latency = GL1C_PERF_SEL_GL2_REQ_READ_LEVEL / GL1C_PERF_SEL_GL2_REQ_READ
```

Confusing occupancy for a count turns a latency result into an apparent traffic increase.
Measured example: request counts flat at 0.97x between two configurations while occupancy
rose 2.24x — the traffic was identical and the latency had doubled.

**Counters accumulate over the dispatch**, so divide by `Runtime_us` before comparing
configurations whose kernels differ in length.

**Prefer aggregates over single `_LEVEL_<n>` buckets.** Individual buckets showed 13–38x
swings where the summed histogram moved 1.64x.

### gfx1250 block names

There are **no `TCP_*`, `TA_*`, `TD_*`, `TCX_*` or `TCA_*` counters** on this part — those
are gfx9 names. The WGP-level cache is **GL0**, and `GL0_GL1ReadBandwidth` is what
distinguishes a direct-to-LDS path (floor noise, ~2e3) from one going through the WGP
cache (~5e5). GL1 and GL2 are traversed either way.

### What PMC collection cannot measure

Under counter replay each group runs in isolation, so **power pressure never
accumulates and DPM does not throttle**. Two data configurations that differ 27% in
bandwidth when run standalone differed under 1% here. Use PMC for microarchitectural
questions (queueing, hit rates, request paths) and capture power/clock behaviour
separately — see the `mi450-pm-capture` skill.

## Checklist

```
- [ ] rocprofv3 present and reporting a version
- [ ] VMP registers armed (scripts/vmp_setup.sh --check shows 8/8)
- [ ] ROCPROFILER_METRICS_PATH points at a directory containing config.yaml
- [ ] LD_LIBRARY_PATH includes the ROCm SDK library paths
- [ ] pipeline validated with sanity_pmc.txt before a large list
- [ ] multi-process workload run with `-g` (one-shot replay deadlocks in waitpid)
- [ ] a counter_collection.csv actually exists (exit 0 does not imply output)
- [ ] a counter known to need VMP (e.g. TX_PERF_SEL_VMW_VMW_BUSY) is non-zero
- [ ] counters normalised by Runtime_us before comparing configurations
- [ ] _LEVEL counters read as occupancy, not as counts
- [ ] GPU must be exclusive? pass --require-idle-gpu (exit 75 = busy, 3 = probe failed)
```
