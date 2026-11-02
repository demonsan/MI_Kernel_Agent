---
{
  "name": "mi450-spm-capture",
  "description": "Portable SPM (streaming performance monitor / RLC hardware counter sampling) capture for AMD MI450 / gfx1250. Ships a vendored rocprofiler-sdk develop runtime (release binaries expose 0 SPM counters on gfx1250), the full PMC counter lists, the VMP arming/check tool, a Gate-G0 health check, single-counter sweep tooling, offline derived-metric evaluation (latency = LEVEL/REQ, rates, bytes) and interval plotting. Use whenever the task is to collect PMCs on MI450 — device-wide SPM sampling or exact per-dispatch `--pmc` — and to derive metrics or charts from them.",
  "trigger": "Task mentions MI450 / gfx1250 / MI400-family GPU and performance counters: collect PMCs, SPM, rocprofv3 --spm / --pmc, hardware counter sampling, GL2/TX/SQ/SQC counters, latency from level counters, interval charts, 'why are all counters zero', or asks to profile a kernel on a gfx1250 node. Also use before writing any ad-hoc rocprofv3 SPM command line — the flag set, VMP gate and single-counter rule here are non-obvious and failure modes are silent."
}
---

# mi450-spm-capture — portable SPM / PMC capture for MI450 (gfx1250)

This skill packages everything needed to collect MI450 hardware counters on **any** node with a
compatible ROCm userspace, not just the machine it was developed on. It exists because the release
toolchain quietly does not work on this ASIC and because several failure modes are silent.

Conventions used below: `SKILL` is the directory that contains this `SKILL.md` — wherever you
unpacked the skill. Every script derives its paths from that directory (`$SPD_HOME`), so no
command depends on the current working directory or on a particular machine layout. Invoke
scripts with `bash` (or after `install.sh`, from the installed copy) to avoid exec-bit issues.

Working directory layout (this file lives at the skill root):

```
counters/   PMC lists + the canonical gfx1250 counter DB (derived expressions included)
scripts/    env.sh install.sh build_runtime.sh vmp_setup.sh gate_check.sh
            spm_collect.py pmc_collect.py spm_derive.py spm_plot.py
            spm_repeat_check.py aql_identity_check.py att_first.sh sanity_app.cpp
runtime/    vendored rocprofiler-sdk develop build (populated by install.sh)
docs/       PROTOCOL.md PITFALLS.md RECOVERY.md
```

## 0. The three facts that make or break a run

1. **The release profiler is useless here.** On ROCm 10.1/10.2, `rocprofv3 --list-avail --spm` reports
   *"No spm counters supported"* for gfx1250. A build of `ROCm/rocm-systems@develop` with
   `-DROCPROFILER_BUILD_AQLPROFILE=ON` exposes **208** SPM counters. Use `runtime/` (or build it with
   `scripts/build_runtime.sh`).
2. **VMP must be armed 8/8.** Otherwise the whole `TX_*` family and much of GL2/TX read exactly 0 while
   `rocprofv3` exits 0. VMP is persistent shared GPU state, reset by a reboot; arming needs `sudo` and
   the `umr` tool, and must be authorised on shared hosts.
3. **One counter per SPM pass.** A multi-counter `--spm A B` pass on this stack writes a DB full of
   zeros (instances present, every value 0.0) and can leave the SPM subsystem wedged. The skill
   enforces this in three independent layers:
   * **input**: counter lists are split on commas/whitespace and every token is validated against
     `^[A-Z][A-Z0-9_]{2,}$`; anything else exits before the GPU is touched;
   * **command**: each pass builds `--spm <one token>` and asserts the token contains no
     whitespace/comma;
   * **post-pass**: the resulting DB must instantiate exactly one counter — otherwise the whole
     sweep aborts with **exit code 4** and a `ABORT multi-counter` status line.
   (`pmc_collect.py` is different: PMC grouping several counters per pass is a supported mechanism.)

## 0.5 Dependencies — what is bundled and what the machine must provide

**Bundled, nothing else to install:** the whole source-built profiler install prefix —
`runtime/bin` (8 tools), `runtime/lib` (SDK libs + gotcha + python bindings), `runtime/libexec`
(doctor, launch-compiler), `runtime/share/rocprofiler-sdk` (counter database `config.yaml`,
`derived_counters.xml`, `basic_counters.xml`) and `runtime/include` — **including aqlprofile**. The aqlprofile code is *statically linked* into `librocprofiler-sdk.so`:
`readelf -d` shows no aqlprofile `NEEDED` entry, the library defines 26 `aqlprofile_*` symbols, and
`LD_DEBUG=files` shows **no** `libhsa-amd-aqlprofile64.so` opened at runtime. Do **not** ship or point
at a system aqlprofile — the release one does not know gfx1250.

**The machine must provide a ROCm userspace** (this is inherent to profiling, not to this skill):

| library | provided by |
|---|---|
| `libamd_comgr.so.3` | ROCm comgr |
| `libhsa-runtime64.so.1` | ROCm HSA runtime |
| `librocprofiler-register.so.0` | rocprofiler-register (ROCm) |
| `librocprof-trace-decoder.so.0.2` | ROCm (optional; PC sampling only) |
| `libdw`, `libelf`, `libdrm`, `libdrm_amdgpu`, `libsqlite3`, `libz`, glibc/libstdc++ | system |

`scripts/deps_check.sh` audits all of this on the target (it also prints the SPM counter count, which
is 208 with this build and 0 with a release build). `install.sh` runs it automatically.

## 0.9 Path rules (why this works anywhere)

* Every script resolves the payload root from **its own location** (`BASH_SOURCE` + `readlink -f`,
  or `__file__` for Python), not from the current working directory and not from a machine layout.
* Paths derive from `SPD_HOME` (skill root): `SPD_RUNTIME=$SPD_HOME/runtime`,
  `SPD_COUNTERS=$SPD_HOME/counters`, `SPD_WORK=${SPD_WORK:-$HOME/spm-capture-work}`.
* Every default is overridable: `SPD_HOME`, `SPD_RUNTIME`, `SPD_ROCM`, `SPD_COUNTERS`, `SPD_WORK`,
  `SPD_INSTALL_TARGET`, `SPD_SRC`, `SPD_BRANCH`, `SPD_JOBS`, `SPD_PASS_TIMEOUT`.
* Only **system detection candidates** are absolute: `/opt/rocm`, ROCm python wheel trees,
  `/sys/class/drm/...`, `/dev/kfd`, `/var/lib/gpu-lock`. They are probed, never required.
* Quoting is space-safe: unpacking under a path with spaces works (verified).
* Invoke scripts as `bash <skill>/scripts/<script>` — exec bits do not survive archives.

## 1. Install the payload on the target machine

The skill must be installed **where the profiler will run** (host or container — the container needs
`/dev/kfd`, `/dev/dri`, `CAP_PERFMON`, and the numeric video/render groups).

```bash
# inside the ROCm container or on the host
SKILL=/path/to/mi450-spm-capture          # where you unpacked this skill
bash "$SKILL/scripts/install.sh" --target "$HOME/spm-skill"     # unpacks the vendored runtime
#   --runtime-from DIR  reuse an existing rocprofiler-sdk develop install instead
#   --build             build it from source instead (slow, needs network)
source "$HOME/spm-skill/scripts/env.sh"   # spd_env_summary shows what was detected
```

`env.sh` auto-detects the ROCm userspace (pip `_rocm_sdk_devel` wheel tree on ROCm images, `/opt/rocm`
on plain hosts), the GPU identity from sysfs, and the vendored runtime. Override with `SPD_ROCM`,
`SPD_RUNTIME`, `SPD_WORK`.

## 2. Gate G0 — never skip

```bash
SKILL=$HOME/spm-skill
"$SKILL/scripts/gate_check.sh"                  # uses the built-in sanity workload
"$SKILL/scripts/gate_check.sh" --app "./my_app --iters 1"
```

Requires all of: GPU identity readable, `rocprofv3 --version` answers, `vmp_setup.sh --check` reports
**8/8 armed**, and a one-counter SPM pass produces **non-zero** samples.

| exit | meaning | action |
|---|---|---|
| 0 | environment usable | continue |
| 2 | environment broken (no runtime / VMP not armed) | fix and re-run; VMP needs authorisation |
| 3 | **SPM zero-state** — the GPU's SPM subsystem is wedged | docs/RECOVERY.md (GPU reset or reboot); container restart does NOT fix it |
| 4 | `spm_collect.py`: a pass instantiated more than one counter (multi-counter mode) | should be impossible; inspect the log, then re-run `gate_check.sh` |

On a shared node, wrap the gate and every collection in the **gpu-lock** skill.

### Inside a container the VMP check must be attested

VMP registers are host state. `vmp_setup.sh` exits **2** inside a container by design. Do the check
once on the host and pass the result in:

```bash
# host
sudo <skill>/scripts/vmp_setup.sh --check        # expect: check: 8/8 armed
# container
SPD_VMP_STATE=armed  <skill>/scripts/gate_check.sh
```

`--allow-unverified-vmp` exists for throw-away experiments only; every `TX_*` / GL2 number then has to
be treated as possibly-false-zero.

## 3. Collect

```bash
# SPM sampling (device-wide, time-resolved)
spm_collect.py --app "./my_app --iters 1" --counters safe --workdir "$SPD_WORK"
#   --counters: all(208) | safe(162, no GL2C/GL2A) | aigc | file | A,B,C
#   --interval N --unit refclk_cycles|sclk_cycles   (default 300 refclk ≈ 3 µs)
#   --timeout 60       per-pass hard timeout
#   --resume           skip passes that already have data
#   --zero-abort 4     stop when the GPU enters the zero-state

# exact per-dispatch counters (works even when SPM is unavailable)
pmc_collect.py --app "./my_app --iters 1 --warmup 0" --counters raw --launch-mark my_kernel
```

Both write into `$SPD_WORK`:

```
runs/000_SQ_WAVES_results.db …   per-counter rocpd DBs + .log
status.txt                       per-pass outcome
spm_values.csv                   counter,sum,max,nonzero_samples,total_samples   (SPM)
pmc/pmc_values.csv               counter,pmc_value                               (PMC)
```

**Per-launch vs per-window:** SPM sums are sampling-window sums; PMC values are exact counts for the
dispatches that ran. If you want *per-launch* PMC numbers, make the application do exactly one launch
(no warmup) and pass the corresponding flags.

## 3.5 Replay identity and ATT-first (default workflow)

**Requirement:** the AQL packet the CP decodes must carry the same input. Window alignment across
passes is **not** required; repeat/window checks are **not** part of the workflow.

Verify the observable packet signature (kernel code, grid/block, LDS/VGPR/SGPR, dispatch order):

```bash
python3 scripts/aql_identity_check.py --app "./my_app --iters 1 --warmup 0 --flush-mb 192" \
    --runs 2 --kernel-regex my_kernel --co /path/kernel.co
# verdict: AQL-SIGNATURE IDENTICAL | DIFFER | UNKNOWN
```

It also states explicitly that kerarg **values** are not exposed by rocprofv3 (`rocpd_arg` is empty)
— argument-content identity must come from the application (`--verify`, output checksum, fixed
inputs).

**ATT first, then SPM.** An SPM campaign starts with an ATT/SQTT trace of the same kernel, so the
later interval series has an independent timeline to be read against by phase:

```bash
bash scripts/att_first.sh --app "./my_app --iters 1" --kernel my_kernel --out "$SPD_WORK/att"
bash scripts/spm_collect.py --app "./my_app --iters 1" --counters safe --workdir "$SPD_WORK"
```

`att_first.sh` delegates to the **mi450-att-collect** skill (it owns the decoder and the
collect/decode pitfalls); if that skill is not present it prints the raw `rocprofv3 --att` fallback
and exits 3 — SPM can still run without it.

For latency/rates prefer **PMC** (both counters in one dispatch = exact, window-free); read SPM
series as *shape* and take the *magnitude* from PMC. `scripts/spm_repeat_check.py` remains available
as an optional diagnostic, not a required step.

Full rationale: `docs/DETERMINISM.md`.

## 3.6 Per-instance / per-SIMD selection (offline only)

SPM cannot be told at capture time to sample one SIMD/CU (there is no `--spm-target-*`; ATT has
`--att-target-cu`, SPM does not). A pass samples **every instance** of the counter. But the DB keeps
one row per instance and `rocpd_info_pmc` carries the hardware coordinates, so the selection is done
offline:

| coordinate | range on gfx1250 (SQ counters) |
|---|---|
| `xcc` | 0..7 (8 XCDs) |
| `shader_engine` | 0..1 |
| `shader_array` | 0..1 |
| `wgp` | 0..8 |

=> 8 x 2 x 2 x 9 = **288 instance slots**; `(xcc, shader_engine, shader_array)` gives **32 SIMD groups**.
One WGP slot per group is always zero on gfx1250 (observed 32 zero instances), i.e. 8 real WGPs
per SIMD group.

**Instance semantics differ per block — check before aggregating:**

| class | example | measured (opus GEMM) | rule |
|---|---|---|---|
| `INDEPENDENT` | `SQ_CYCLES`, `TX_VCA_VCA_BUSY` | 180 / 254 distinct totals across 288 slots | per-instance analysis valid; sum to get device level |
| `REPLICATED` | **`GL2C_EA_RDREQ`, `GL2C_EA_WRREQ`** | **1 distinct total across 104 slots** | block-level value broadcast; take ONE instance, **do not sum** |
| `MOSTLY REPLICATED` | `TX_VMW_REQ` | 7 distinct totals across 288 slots (249 identical) | treat as block-level |

`spm_instance_filter.py --list` prints the class and warns on replication. This matters for absolute
values: summing a replicated GL2C counter multiplies it by the instance count (104). Ratios such as
`LEVEL/REQ` are unaffected because both sides are replicated identically.

**There is no DRAM-channel counter block in this catalogue** (no `UMC_*` / `DF_*`): the finest
memory-side granularity would be the GL2C slice, and SPM reports it replicated, so channel-level
traffic is not obtainable on this stack.

```bash
# what does this counter expose?
python3 scripts/spm_instance_filter.py --db runs/066_SQ_CYCLES_results.db --list
# one SIMD (sum of its 9 WGPs)
python3 scripts/spm_instance_filter.py --db runs/066_SQ_CYCLES_results.db --simd 0,0,0 --out simd.csv
# all 32 SIMD groups as columns
python3 scripts/spm_instance_filter.py --db runs/066_SQ_CYCLES_results.db --split-simd --out per_simd.csv
```

If the goal is "one SIMD sees the same work", that is a workload/grid-mapping question, not an SPM
one: constrain the launch (cluster/grid shape) and verify with ATT (`--att-target-cu`).

## 3.7 Aligning replay SPM results

The natural reference would be `GRBM_ACTIVE_CYCLE` (GPU-active cycles), but on this stack:

* **GRBM is not SPM-collectable** — `rocprofv3 -L` prints `SPM: Not Supported` for every GRBM counter
  and the 208-entry SPM list contains **zero** GRBM entries. GRBM is PMC-only.
* There is no counter literally named `GRBM_ACTIVE_CYCLE`; the catalogue has `GRBM_COUNT`,
  `GRBM_GUI_ACTIVE`, `GRBM_*_BUSY` (PMC-only, per-dispatch totals — a window *length*, not a trace).
* `--spm` and `--kernel-trace` cannot be combined in one invocation (rc=2), so the dispatch window
  cannot be taken from a trace inside the SPM pass.

What is available instead:

1. **Every SPM sample has an absolute timestamp** (`rocpd_sample.timestamp`, spaced by the sampling
   interval), so a sample index maps to time inside a pass.
2. **Any SPM-collectable activity counter can be the reference envelope.** Good candidates:
   `SQ_BUSY_CYCLES` / `SQ_CYCLES` (independent per-SIMD), `GL2C_CYCLE` (replicated block cycles),
   `TX_VCA_VCA_BUSY` (independent per-WGP).

`scripts/spm_align.py` implements this: it detects the active window in the reference and target
series, cross-correlates the envelopes to recover the sample lag, reports both window lengths in µs
(from the timestamps), and writes the target series shifted onto the reference grid.

```bash
python3 scripts/spm_align.py \
    --ref-db runs/NNN_SQ_BUSY_CYCLES_results.db \
    --tgt-db runs/NNN_GL2C_EA_RDREQ_results.db \
    --out aligned.csv --plot aligned.png
```

Report lines to quote: both active windows (sample ranges), the recovered lag, the correlation, and
the window lengths in µs. When GRBM numbers exist from a PMC pass, use them to **calibrate** the
window length (PMC gives the dispatch window in active cycles); do not claim GRBM itself was sampled.

## 4. Derive (offline, from the raw DBs)

The profiler cannot collect derived names (`--spm GL2C_EARdLatency` is rejected; `-L` has no such
entry). Derived metrics are expressions in `counters/derived_gfx1250.yaml` — evaluate them offline:

```bash
spm_derive.py --dir "$SPD_WORK" --metric GL2C_EARdLatency \
              --interval 300 --accumulate-interval --unit ns --ghz 2.4 --out lat.csv
spm_derive.py --dir "$SPD_WORK" --pair GL2C_EA_RDREQ_LEVEL GL2C_EA_RDREQ --interval 300 --out lat_raw.csv
```

The vendor definition of the GL2 latency is, verbatim from the DB:

```
GL2C_EARdLatency  = reduce(GL2C_EA_RDREQ_LEVEL,sum) / reduce(GL2C_EA_RDREQ,sum)
GL2C_EAWrLatency  = reduce(GL2C_EA_WRREQ_LEVEL,sum) / reduce(GL2C_EA_WRREQ,sum)
GL2C_EAAtomicLatency = reduce(GL2C_EA_ATOMIC_LEVEL,sum) / reduce(GL2C_EA_ATOMIC,sum)
```

Notes that change the number:
* `reduce(...,sum)` sums over **instances** (the DB has 105–208 GL2C instance rows).
* SPM samples are *instantaneous* levels, so the per-interval form is
  `latency_cycles = interval_cycles × LEVEL[i] / REQ[i]`  → use `--accumulate-interval`.
* PMC `LEVEL` is a cycle accumulator; its ratio is already in cycles (no interval factor).
* `accumulate(X,HIGH_RES)` in some expressions (SQ `INST_LEVEL_*`) is not reproducible from SPM raw
  without `ACCUM_PREV`; treat such metrics as approximate.
* Level and request counters come from **different passes** (single-counter rule), so per-interval
  pairing is by sample index. Aggregate values are reliable; per-interval values carry an alignment
  caveat.

## 5. Plot

```bash
spm_plot.py --csv lat.csv --out lat.png --title "GL2C read latency per interval"
spm_plot.py --dir "$SPD_WORK" --out raw.png --counters GL2C_EA_RDREQ,GL2C_EA_RDREQ_LEVEL
```
(`matplotlib` is required: `python3 -m pip install matplotlib`.)

## 6. Reporting rules

* **Evidence carries its scope.** Record: node, GPU stepping (A0/B0 from sysfs, *not* `rocminfo`),
  ROCm version, profiler build git revision, VMP state, interval/unit, counter list, app command line,
  and gpu-lock usage. A verdict without them is not a verdict.
* **"Missing" is not zero.** A counter that is not exposed, not collected, or collected-but-all-zero
  are three different states; say which one you observed.
* **Zeros have causes.** Before reporting a zero: check VMP, check single-counter rule, check the SPM
  zero-state (`gate_check.sh`), and only then conclude the workload does not touch that block.
* Do not change clocks, voltage, registries or global profiling state on a shared machine without
  authorisation; VMP arming is such a change.

## 7. Further reading inside the skill

* `docs/PROTOCOL.md` — full measurement protocol (what to collect for a bottleneck question).
* `docs/PITFALLS.md` — the silent failure modes and their fixes.
* `docs/RECOVERY.md` — SPM zero-state, wedged runs, runaway output, WGP/VMP reset.
