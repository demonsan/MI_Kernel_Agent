# Pitfalls — silent failure modes on MI450 SPM/PMC (each cost an incident)

## A. Counters read zero although the workload is busy

| cause | how to recognise | fix |
|---|---|---|
| **VMP not armed** | `vmp_setup.sh --check` shows `0/8 armed`; the whole `TX_*` family and much of GL2/TX is 0 | arm it (`sudo vmp_setup.sh`); needs authorisation — persistent shared GPU state |
| **GPU in the SPM zero-state** | single-counter pass returns rows but `nonzero = 0`; VMP still 8/8; container restart does not help | GPU reset / node reboot (docs/RECOVERY.md) |
| **AIGC (GL2C/GL2A) SPM pass wedges the GPU** | pass hangs >90 s; dmesg: `MES(0,0) failed to respond to msg=REMOVE_QUEUE`, `failed to suspend all gangs`, `device wedged`; can escalate to a stuck GPU reset and KFD-wide failure (`/dev/kfd` EINVAL, all `hipMalloc` fail) | **node reboot** (observed on a08-1 2026-11-01). `spm_collect.py` now skips AIGC counters unless `--allow-aigc` is given |
| **multi-counter SPM pass** | DB exists, both counters instantiated, every value `0.0` | one counter per pass — enforced by `spm_collect.py` (input validation + command assert + post-pass DB check, exit 4) and by `gate_check.sh` for `SPD_SANITY_COUNTER` |
| **counter is emulated / derived** | name present in the catalogue but it is a composite metric | use a raw counter + offline derivation |
| **GRBM used as an SPM alignment reference** | `rocprofv3 -L` shows `SPM: Not Supported` for all GRBM counters; the SPM list has no GRBM entry | GRBM is PMC-only; use `spm_align.py` with an SPM activity counter, or calibrate with PMC GRBM |
| **workload does not touch the block** | PMC of the same counter is also 0 | not a bug: report as "block idle in this window" |

Two false zeros agreeing with each other is **not** evidence — the `TX_*` family and the AIGC blocks
were both written off this way. Always run Gate G0.

## B. Numbers are exactly 2× too large

The measurement app launched the kernel twice (warmup + measured iteration) and both dispatches were
summed. Fix: no warmup, one launch; or divide by the dispatch count recorded in the CSV
(`Dispatch_Id`).

## C. Still non-deterministic counters

* cycle/stall/occupancy counters vary ~1–2 % (median) run-to-run on a shared GPU, and up to tens of
  percent for small-magnitude counters; request/instruction/wave/WMMA-FLOP counters are bit-identical.
* do not use noisy counters for strict A/B comparisons; report medians and the spread.

## D. `pkill -f <pattern>` kills itself

`pkill -9 -f my_app` matches its own command line and terminates before killing the target.
Use `pkill -x <name>`, `pgrep -f '[m]y_app'` (bracket trick), or kill explicit PIDs.

## E. Timeout outside `docker exec` only kills the client

`timeout -s KILL N docker exec …` kills the docker client; the container-side profiler keeps running,
keeps the SPM session and keeps writing. Put `timeout -s KILL N` **inside** the container command and
keep the outer one as a backstop. Add `ulimit -f` so a hung session cannot fill the disk (one 149 GB
DB was produced by a single hung pass).

## F. fd limit breaks symbolisation

Inside some containers the soft fd limit is 1024 and rocprofv3 fails or hangs on
`symbolize_elf … Unable to get high fd`. `ulimit -n 65536` before running.

## G. Missing `--spm-sample-interval-unit`

`--spm` alone always aborts with `Invalid input parameter`; the default unit is `none`.

## H. Release profiler has no gfx1250 SPM counters

`--list-avail --spm` → "No spm counters supported". Use the vendored develop runtime.

## I. Disk and scratch space

* Never point rocprofv3 at `/tmp` on a node that reboots, and never at a full root filesystem.
* `SPD_WORK` defaults to `$HOME/spm-capture-work`; on nodes with a large `/data` use
  `/data/<user>/spm-work`.
* A single hung SPM pass can produce tens of GB; always set a per-pass timeout and a size cap.

## J. Wrong stepping assumptions

`rocminfo` may print `gfx1250` for an A0 part. Determine stepping from sysfs
(`gfx_target_version` + `capability` bits 25:22) and record it. Kernel `.co` files are stepping
specific (`gfx1250` vs `gfx1250-strict`).

## K. Instance scope in ratios

`GL2C`/`GL1C`/`TX` are per-XCD/per-channel instanced. `reduce(...,sum)` vs `reduce(...,max)` changes
the unit. Ratios are only valid when numerator and denominator use the same reduction; never mix a
`sum` numerator with a `max` denominator.

## L. Shared-machine hygiene

* serialise with **gpu-lock**; never hold the lock while parsing results;
* do not change clocks/voltage/registries or global profiling state without authorisation;
* do not kill other tenants' processes; a hung SPM session that survives your cleanup is a node-level
  problem — escalate.
