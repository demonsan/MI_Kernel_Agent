---
name: mi450-pm-capture
description: Capture AGT PM telemetry logs on MI450/gfx1250 around ANY GPU workload, from a single-kernel microbenchmark to a multi-hour LLM end-to-end run. Covers AGT invocation, SMU mutex cleanup, sampling period selection, idle baselines, and exclusive-access verification. Use when recording GPU power/clock telemetry, or when the user mentions agt_internal, unilog, PM log, pm_capture or clk_trace. Capture only — analysis of the resulting log is out of scope.
disable-model-invocation: true
---

# MI450 PM log capture

AGT's PM unified log is the only view of per-rail power and per-limiter state on this
part. It writes ~558 columns at a fixed period, timestamped, while a workload runs
elsewhere — so it is workload-agnostic by construction.

**AGT runs on the HOST** (needs sudo and the PM interfaces) while the workload typically
runs in a container holding the ROCm runtime. Both act on the same GPU.

Capture everything. Do not filter, downselect columns, or trim samples at capture time —
a log is cheap to narrow later and impossible to widen. This matters most for e2e runs,
which execute thousands of different kernels at every occupancy level; anything discarded
during capture is a kernel that cannot be accounted for afterwards.

Scripts live in [`scripts/`](scripts/) next to this file and are self-contained
(`clk_trace.py` uses only the standard library):

| path | role |
|---|---|
| `scripts/pm_capture.sh` | the entry point — wraps any command, records everything |
| `scripts/clk_trace.py` | sysfs clock/power sampler; called by `pm_capture.sh`, also usable alone |
| `scripts/gpu_clear.sh` | kill leftover GPU tenants before a capture |
| `scripts/vendor/AGT_Internal_4.1.159.0_Linux_64bit.tar.gz` | AGT itself, so a host without it can still capture |

Execute them; they are not templates to adapt.

## AGT resolves itself

AGT is not installed to a fixed path and its version varies by host, so `pm_capture.sh`
searches instead of assuming. In order:

1. `AGT_BIN`, if set
2. `agt_internal` on `PATH`
3. an executable `agt_internal` under `AGT_SEARCH` (default `/opt /usr/local /tmp`)
4. `AGT_TGZ`, if set
5. the highest-versioned `AGT_Internal_*.tar.gz` under `AGT_SEARCH`
6. `scripts/vendor/AGT_Internal_*.tar.gz` shipped here

An installed binary always wins over extracting a tarball, and step 6 means a host with
no AGT at all still works — nothing to fetch, nothing to ask for. It prints the path it
chose. Only ask the user for a path if a *specific* version is required, or if the search
somehow fails; the error message lists the three overrides.

Extraction goes to `AGT_DIR`, or a `mktemp -d` if unset. Unpacked size is ~138 MB.

`LD_LIBRARY_PATH` must point at AGT's own directory — it loads `libparquet_wrapper.so`
from there. The script handles this; a hand-rolled invocation must too.

## Ask the user where the capture goes

`OUT_DIR` is required, must be absolute, and has no default — the script refuses to start
without it, and rejects a relative path. **Ask the user where the capture should go**
rather than choosing one: these are multi-MB artefacts that outlive the session and
belong next to whatever will analyse them.

## Capture any workload

`pm_capture.sh` wraps an arbitrary command — a probe binary, an aiter benchmark, a
pytest, a serving run:

```sh
sudo -v      # AGT needs sudo; cache it before a long run
S=~/.cursor/skills/mi450-pm-capture/scripts

CONTAINER=blyu_co CWORK=/app/aiter TAG=moe_gemm OUT_DIR=$PWD/pm_moe \
  $S/pm_capture.sh python bench_moe.py --iters 20000

CONTAINER=vllm CWORK=/workspace TAG=llama_e2e PM_PERIOD=200 TRACE_PERIOD=50 \
  OUT_DIR=$PWD/pm_llama $S/pm_capture.sh python -m vllm.entrypoints.benchmark \
  --model ... --num-prompts 500
```

The script cd's to its own directory so it can find `clk_trace.py` — which is why
`OUT_DIR` has to be absolute rather than merely present.

Four artefacts, each answering a question the others cannot:

| file | why it is needed |
|---|---|
| `idle_r1.csv` | the baseline. **Idle is ~45% of the loaded figure on this part and is not a low-power state** — every increment is meaningless without it |
| `pm_<tag>.csv` | the PM log: all rails, all clocks, all 24 frequency limiters, timestamped |
| `trace_<tag>.csv` | sysfs clocks at `TRACE_PERIOD`. The PM log has no executed-clock column and cannot resolve whether a low clock is a steady state or an oscillation; this can |
| `out_<tag>.txt` | the workload's own stdout, so its reported performance and timestamps sit beside the telemetry |

Environment: `CONTAINER` and `OUT_DIR` (both required), `CWORK`, `TAG`, `PM_PERIOD`,
`TRACE_PERIOD`, `IDLE_SECONDS`, `SKIP_IDLE`, `SETTLE`, `BASE_T`, `AGT_BIN`, `AGT_TGZ`,
`AGT_DIR`, `AGT_SEARCH`, `SMI`.

Set `SKIP_IDLE=1` to reuse an earlier baseline — reasonable between runs of the same
shape, not across a reboot or a clock change.

## Clear the SMU mutexes — every time

AGT guards the SMU with named mutexes in `/dev/shm`. An instance killed while holding one
makes **every later instance block forever in `futex_wait`, with no log and no error**.
It looks like a hang, not a fault. `pm_capture.sh` does this internally; when driving AGT
by hand, do it first:

```sh
sudo pkill -x agt_internal
for _ in $(seq 1 10); do pgrep -x agt_internal >/dev/null || break; sleep 0.5; done
sudo rm -f /dev/shm/TOOLS_SMU_*MUTEX* /dev/shm/SMN_0_5
```

## Driving AGT by hand

When the workload cannot be wrapped — an interactive session, a service already running,
a client on another host:

```sh
AGT=$(find /opt /usr/local /tmp -maxdepth 5 -name agt_internal -type f -perm -u+x \
      2>/dev/null | head -1)      # or the path the user supplied
sudo LD_LIBRARY_PATH="$(dirname "$AGT")" "$AGT" -i=0 -unilog=PM \
     -unilogallgroups -unilogperiod=50 -unilogoutput=/tmp/pm.csv >/dev/null 2>&1 &
agt=$!
for _ in $(seq 1 20); do [ -s /tmp/pm.csv ] && break; sleep 0.5; done   # confirm it writes

# ... workload runs ...

sleep 0.3
sudo kill "$agt"; sudo pkill -x agt_internal
sudo chown "$(id -u):$(id -g)" /tmp/pm.csv
```

`-unilogallgroups` is what makes it record every group; without it the log is a subset.
Device index is `gpu_number * 5`, so a single-GPU host is `-i=0`.

Pair it with a clock trace, since the PM log cannot supply the executed GFXCLK:

```sh
python3 scripts/clk_trace.py --wait-pid <pid> --period 10 --csv /tmp/trace.csv
# or --duration <seconds> when there is no pid to follow
```

## Sampling period

A PM row is ~3.3 KB across 558 columns. The period that suits an 11 ms dispatch is
absurd over ten minutes.

| workload | `PM_PERIOD` | `TRACE_PERIOD` | resulting PM log |
|---|--:|--:|---|
| single kernel, iterated for seconds | 20 ms | 1–10 ms | a few MB |
| microbenchmark, 10 s – 1 min | 50 ms | 10 ms | 2–10 MB |
| e2e run, minutes | 100–200 ms | 50 ms | 10–20 MB per 10 min |
| e2e run, hours | 500 ms | 100 ms | ~25 MB per hour |

**Every state must span several samples.** A phase shorter than ~10 sample periods cannot
be characterised at all. On a benchmark whose stages were too short, the fix was raising
its iteration count until each stage exceeded 50 ms. On an e2e run the equivalent question
is whether the period resolves the phase of interest — 200 ms will not separate individual
decode steps.

**A short dispatch records a throttle-free number.** At ~110 µs a kernel finishes before
the power controller reacts and the gaps between launches let it recover. Same binary,
same data, only dispatch length changed: 1.2% apparent cost at 110 µs versus 21% at
11 ms. For microbenchmarks, size each dispatch to ≥10 ms and iterate for seconds.

## Exclusive access

The machine is shared and other tenants appear without warning. Checking once beforehand
is not enough: a job starting midway lands inside the log and inflates every power number.
`pm_capture.sh` refuses to start if another KFD process holds the GPU, then polls
`rocm-smi --showpids` for the whole run and writes `pids_<tag>.log`, reporting
`CONTAMINATED` with the offending PIDs rather than quietly returning bad data. When
driving AGT by hand, poll it the same way.

To clear the GPU first: `scripts/gpu_clear.sh 5`.

## Thermal state

Run back to back, a hot configuration inherits its predecessor's heat and starts ~7 °C
higher, which changes leakage and therefore power. `pm_capture.sh` waits for a temperature
*plateau* (two equal readings under `BASE_T`) before the idle baseline — not merely a
threshold crossing, since a cooling chip reads lower than a settled one. For a sweep, wait
between points too.

## Capture checklist

```
- [ ] AGT path reported by the script is the intended one
- [ ] OUT_DIR obtained from the user, absolute
- [ ] sudo cached (sudo -v) before a long run
- [ ] SMU mutexes cleared before AGT started
- [ ] GPU exclusive at start; contamination polled for the duration
- [ ] temperature plateau reached before the baseline
- [ ] idle baseline captured, or a valid earlier one deliberately reused
- [ ] PM log confirmed growing before the workload launched
- [ ] -unilogallgroups present, no column selection applied
- [ ] period suits the timescale; the phase of interest spans >= 10 samples
- [ ] clock trace captured alongside (PM log has no executed clock)
- [ ] workload stdout captured for timestamp alignment
- [ ] AGT killed, mutexes cleared, log chowned afterwards
```

Analysis is out of scope here. `~/gcnasm/opus_tdm_power/pm/pm_stats.py` (single steady
state) and `~/gcnasm/opus_tdm_power/pm/stage_stats.py` (per-stage, per-phase) exist for
it.
