# Recovery runbook

## 1. SPM zero-state (the most common blocker)

**Symptom.** `gate_check.sh` exits **3**. A single-counter SPM pass completes with `rc=0` and writes a
normal-sized DB, but every `rocpd_pmc_event.value` is `0.0`. VMP may still report 8/8. Restarting the
container, re-arming VMP, and running in a freshly created container all fail to help.

**Cause.** The RLC/SPM subsystem is wedged (observed after multi-counter SPM attempts and after a hung
SPM session). It is GPU state, not process state.

**What does NOT fix it**
* `docker restart <container>` / new `docker run`
* re-arming VMP (`umr` writes succeed, registers read 0x400)
* killing leftover `rocprofv3` / app processes
* waiting a few minutes (observed to persist > 11 h)

**What fixes it** — in escalating order, each needs authorisation on a shared host:

1. **GPU reset** on the host (the GPU must be idle; this resets the whole part):
   ```bash
   rocm-smi --showhw
   sudo rocm-smi --gpureset -d <card_index>
   ```
2. **Node reboot** if the reset is unavailable or the driver refuses.
3. Re-run `gate_check.sh` afterwards. Expect VMP to be **unarmed** after the reset — arm it again.

**Prevention.** Never ask a single SPM pass for more than one counter; always set a per-pass timeout and
`ulimit -f`; stop the campaign on the first all-zero pass instead of hammering the device.

## 1.5 AIGC (GL2C/GL2A) SPM pass wedged the GPU — a08-1, 2026-11-01

Sequence observed on `ctheliosr-1b112-a08-1`, GPU3 (NODE_ID 5), with the vendored 1.5.0 runtime:

1. `--spm SQ_WAVES` → rc=0, DB with 11772 samples, 768 nonzero — healthy.
2. `--spm GL2C_EA_RDREQ` → hang; the 90 s `timeout -s KILL` fired, **no DB**.
3. dmesg: `MES(0,0) failed to respond to msg=REMOVE_QUEUE`, `failed to suspend all gangs`,
   `device wedged, but recovered through reset`.
4. After killing the process and removing the container: `amdgpu 0001:01:00.0: GPU reset begin!`
   never completed; `/dev/kfd` returned EINVAL; `hipMalloc` failed on **all four GPUs**.
5. Recovery required a node reboot (no user-space recovery worked).

Rules that follow:
* never run an AIGC-block SPM pass on a machine you cannot reboot;
* `spm_collect.py` skips `GL2C_*`/`GL2A_*` unless `--allow-aigc` is passed;
* a single hung SPM pass is enough to take down KFD for every tenant on the node — use `safe`
  (the 162-counter preset without AIGC) by default;
* if the pass hangs, do not retry: capture dmesg evidence and escalate.

## 2. A pass hangs / runs away

1. Put the timeout **inside** the container (`timeout -s KILL 60 rocprofv3 …`), not only around
   `docker exec`.
2. After a timeout, kill the container-side leftovers by PID:
   ```bash
   for p in $(pgrep -f '[r]eplay_opus') $(pgrep -f '[r]ocprofv3'); do kill -9 "$p"; done
   ```
   (`pgrep -f '[r]ocprofv3'` — the bracket trick avoids matching yourself.)
3. Check the output size immediately (`du -sh <workdir>`); a runaway pass can write tens of GB.
4. Check `df -h /` — a full root filesystem makes every subsequent write fail silently (including
   `status` files), which looks like a script bug.

## 3. VMP lost

* `vmp_setup.sh --check` shows `0/8 armed` after a reboot or GPU reset → arm it again (`sudo`).
* `vmp_setup.sh` exits **2** and prints "cannot determine": usually a container without `umr` or
  without passwordless sudo. VMP must be armed **on the host**.
* `umr` errors with `Cannot find asic file [<did>.asic]` → the binary predates this ASIC; rebuild umr
  (`UMR_NO_LLVM=ON` is enough, VMP access needs no disassembler).

## 4. Runtime / ABI problems

| symptom | cause | fix |
|---|---|---|
| `aqlprofile API table load failed: HSA_STATUS_ERROR` | image's release aqlprofile cannot handle gfx1250 | use the vendored develop runtime (`runtime/`) |
| `cannot open libamdhip64.so` when compiling | plain `hipcc` links the wrong prefix | `HIP_PATH=$SPD_ROCM ROCM_PATH=$SPD_ROCM $SPD_ROCM/bin/hipcc …` |
| `Shared SHA-256 not found at …/shared/sha256` while building | cone sparse-checkout omitted `shared/` | `git sparse-checkout add shared` |
| `--list-avail --spm` shows 0 counters | release build | build with `-DROCPROFILER_BUILD_AQLPROFILE=ON` |

## 5. Lost work after a reboot

`/tmp` is wiped on reboot. Keep `SPD_WORK` on persistent storage (`$HOME`, `/data/<user>`). If raw DBs
are lost but the aggregated CSVs survive, the derived analysis can still be re-run from `spm_values.csv`.

## 6. When to stop and escalate

Escalate instead of retrying when any of the following is true:
* the zero-state survives a GPU reset;
* `rocm-smi --showhw` no longer lists the GPU, or `dmesg` shows `amdgpu` resets/timeouts;
* another tenant's workload was disturbed by a profiling attempt;
* clearing the state would require a node reboot that you are not authorised to perform.
