# CHANGES v3

Changes versus the original v1 bundle (the stale v2 archive at 450_profile_skills_v2.tar.gz missed most of these fixes).

## LD_LIBRARY_PATH ordering / aqlprofile unversioned soname (both scripts)
- Devel libs (_rocm_sdk_devel/lib) are now prepended before core/ROCM_PATH so that the unversioned libhsa-amd-aqlprofile64.so resolves first, avoiding "aqlprofile API table load failed" (SIGABRT) and "Error loading decoder: 37" from a conflicting versioned-only build in $ROCM_PATH/lib.

## ATT ui_output completeness gate and exit 73
- att_run.sh now validates that each ui_output_*/ tree contains code.json (written LAST by rocprofv3) plus at least one se*wv*.json. A stable-but-truncated tree exits 73 so callers can distinguish "ran but did not finalise" from other failures.

## ATT collect watchdog, PID-only signalling, ATT_TIMEOUT / ATT_STABLE_SECS / ATT_NOPROGRESS_SECS
- The collect step runs in its own PID group but only the rocprofv3 PID is ever signalled (never the process group), avoiding empty ui_output trees observed under job control.
- A byte-stability watchdog (ATT_STABLE_SECS, default 240) cuts a hung post-finalize profiler short once output growth stops AND the completeness gate passes.
- ATT_NOPROGRESS_SECS (default 0 = off) gives a fast failure when no .att appears within N seconds -- the workload is crashed/wedged and waiting for ATT_TIMEOUT is pointless.

## ATT SKILL_DIR override and validation
- ATT_SKILL_DIR can override the skill root; the script validates that both att_decode.py and att-decode exist under it (exit 66 if not), surviving being copied or symlinked.

## PMC per-group mode (-g) and the replay-deadlock rationale
- New -g / --per-group flag runs rocprofv3 once per counter group strictly sequentially, each bounded by PMC_GROUP_TIMEOUT (default 900 s). This avoids the replay deadlock where the one-shot form finishes group 1 but then hangs in waitpid() with multi-process workloads, never reaching group 2.

## Three-state GPU gate (--require-idle-gpu) and why it is not a boolean
- The idle gate returns three distinct codes: 0 = idle, 1 = still busy after GPU_GATE_TRIES checks (exit 75), 3 = probe itself failed -- rocm-smi missing/non-zero/timed-out (exit 3). A missing or D-state rocm-smi must never be read as "busy"; the three-state design prevents the gate from burning 20+ minutes of wait time on a wedged GPU.

## att_decode.py cwd fix and missing-realtime.csv tolerance
- att_decode.py now resolves paths relative to its own directory instead of CWD, so it works when called from any working directory. It tolerates a missing realtime.csv (the decoder does not always produce one) instead of crashing.
