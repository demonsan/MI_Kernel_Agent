#!/usr/bin/env bash
# Capture a rocprofv3 ATT (SQTT) thread trace and decode it to the UI JSON tree.
#
# rev2 - portable across BOTH ROCm layouts:
#   * a real install      ($ROCM_PATH/lib holds the whole stack)
#   * the pip-wheel stack (_rocm_sdk_core / _rocm_sdk_devel), as used inside
#     nearly every bring-up container
#
# Two steps, both silent on failure in their own way:
#   1. rocprofv3 --att -- <workload>   -> raw <pid>_..._shader_engine_*.att
#   2. bin/att-decode <lib> <att>      -> ui_output_*/ *.json + summaries
#
# Usage:
#   att_run.sh -o /abs/out -k <kernel_regex> [-n <iter_range>] \
#              [-s <se_mask>] [-m <simd_select>] [--require-idle-gpu] \
#              -- ./workload --args
#
#   -o  absolute output dir (required); trace lands in <out>/tt
#   -k  --kernel-include-regex (STRONGLY recommended; else every kernel is traced)
#   -n  --kernel-iteration-range (default "1"; REQUIRED by rocprofv3 for --att)
#   -s  --att-shader-engine-mask (default 0x1 = one SE; 0xFFFF = all, huge)
#   -m  --att-simd-select        (default 1)
#   --require-idle-gpu  gate the collect step on rocm-smi reporting the GPU
#                       idle (also on via REQUIRE_IDLE_GPU=1). Three-state:
#                       exit 75 = still busy after GPU_GATE_TRIES checks,
#                       exit 3 = the probe itself failed. Default: off.
#   --  everything after is the workload command, run from $PWD
#
# Environment overrides:
#   ATT_SKILL_DIR     skill root (default: parent of this script, symlinks resolved)
#   ROCM_PATH ROCPROF ATT_DECODER ATT_DECODER_LIB SKIP_ARCH_CHECK
#   ATT_AQL_DIR       dir holding the UNVERSIONED libhsa-amd-aqlprofile64.so,
#                     prepended to LD_LIBRARY_PATH (escape hatch for odd stacks)
#   ATT_LIBRARY_PATH  passed to rocprofv3 --att-library-path (decoder search dir)
#   ATT_TIMEOUT       hard cap, seconds, on the collect step (default 1800)
#   ATT_STABLE_SECS   stop collect once output size has been stable this long
#                     (default 240; 0 disables the watchdog)
#   ATT_NOPROGRESS_SECS  give up this many seconds in if NO .att exists yet
#                     (default 0 = disabled). Set it when the traced kernel is
#                     dispatched early: it turns a crashed/wedged workload into a
#                     fast failure instead of burning the whole ATT_TIMEOUT.
#                     Leave it off when a long warm-up precedes the kernel.
#   REQUIRE_IDLE_GPU  1 = same as --require-idle-gpu (the gate is off by default)
#   ROCM_SMI          rocm-smi binary used by the gate (default: none, then try
#                     $ROCM_PATH/bin/rocm-smi, then PATH)
#   GPU_GATE_TRIES    gate attempts before giving up (default 20)
#   GPU_GATE_INTERVAL seconds between gate attempts (default 60)
#   GPU_GATE_PROBE_TIMEOUT  per-probe timeout, seconds (default 30)
set -uo pipefail

# --- locate the skill (D3: survive being copied/symlinked elsewhere) --------
_self="${BASH_SOURCE[0]}"
while [[ -L "$_self" ]]; do
  _t="$(readlink "$_self")"
  if [[ "$_t" = /* ]]; then _self="$_t"; else _self="$(dirname "$_self")/$_t"; fi
done
_selfdir="$(cd "$(dirname "$_self")" && pwd)"
SKILL_DIR="${ATT_SKILL_DIR:-$(cd "$_selfdir/.." && pwd)}"
if [[ ! -f "$SKILL_DIR/scripts/att_decode.py" || ! -f "$SKILL_DIR/bin/att-decode" ]]; then
  echo "error: ATT skill assets not found under SKILL_DIR=$SKILL_DIR" >&2
  echo "       expected $SKILL_DIR/scripts/att_decode.py and $SKILL_DIR/bin/att-decode" >&2
  echo "       set ATT_SKILL_DIR to the mi450-att-collect directory" >&2
  exit 66
fi

OUT=""; KREGEX=""; ITER="1"; SEMASK="0x1"; SIMD="1"
REQUIRE_IDLE_GPU="${REQUIRE_IDLE_GPU:-0}"
while [[ $# -gt 0 ]]; do
  case "$1" in
    -o) OUT="$2"; shift 2;;
    -k) KREGEX="$2"; shift 2;;
    -n) ITER="$2"; shift 2;;
    -s) SEMASK="$2"; shift 2;;
    -m) SIMD="$2"; shift 2;;
    --require-idle-gpu) REQUIRE_IDLE_GPU=1; shift;;
    --) shift; break;;
    *) echo "unknown arg: $1" >&2; exit 64;;
  esac
done
WORKLOAD=("$@")
[[ -n "$OUT" ]] || { echo "error: -o <abs out dir> required" >&2; exit 64; }
[[ "$OUT" = /* ]] || { echo "error: -o must be absolute" >&2; exit 64; }
[[ ${#WORKLOAD[@]} -gt 0 ]] || { echo "error: no workload after --" >&2; exit 64; }

ATT_TIMEOUT="${ATT_TIMEOUT:-1800}"
ATT_STABLE_SECS="${ATT_STABLE_SECS:-240}"
ATT_NOPROGRESS_SECS="${ATT_NOPROGRESS_SECS:-0}"

# --- optional GPU idle gate (three-state; opt-in only) ----------------------
# NOT called unless --require-idle-gpu / REQUIRE_IDLE_GPU=1. A gate that cannot
# answer must never be read as an answer: a missing rocm-smi once read as "GPU
# busy" (20 min waited, captures skipped) and a D-state rocm-smi on a wedged
# GPU once read as "busy" too (100 min spun). Return codes:
#   0 = GPU idle, 1 = still busy after GPU_GATE_TRIES checks, 3 = PROBE FAILED.
gpu_gate() {
  local smi="${ROCM_SMI:-}"
  if [[ -z "$smi" ]]; then
    smi="${ROCM_PATH:-/opt/rocm}/bin/rocm-smi"
    [[ -x "$smi" ]] || smi="$(command -v rocm-smi 2>/dev/null || true)"
  fi
  if [[ -z "$smi" ]] || [[ ! -x "$smi" ]]; then
    echo "gpu_gate: PROBE FAILED: no usable rocm-smi (checked the ROCM_SMI override, ${ROCM_PATH:-/opt/rocm}/bin/rocm-smi, and PATH). This is NOT the GPU being busy; set ROCM_SMI to the rocm-smi binary to override." >&2
    return 3
  fi
  local tries="${GPU_GATE_TRIES:-20}" interval="${GPU_GATE_INTERVAL:-60}"
  case "$tries" in ''|*[!0-9]*) tries=20 ;; esac
  case "$interval" in ''|*[!0-9]*) interval=60 ;; esac
  local i out rc
  for ((i = 1; i <= tries; i++)); do
    out="$(timeout "${GPU_GATE_PROBE_TIMEOUT:-30}" "$smi" --showpids 2>&1)"; rc=$?
    if [[ "$rc" -ne 0 ]]; then
      echo "gpu_gate: PROBE FAILED: the rocm-smi probe exited rc=$rc (124 = it hit the ${GPU_GATE_PROBE_TIMEOUT:-30}s GPU_GATE_PROBE_TIMEOUT; 127 = 'timeout' or rocm-smi not found). This is a probe failure, NOT the GPU being busy -- not treating it as busy." >&2
      return 3
    fi
    if grep -q 'No KFD PIDs currently running' <<< "$out"; then
      [[ "$i" -gt 1 ]] && echo "gpu_gate: GPU idle (check $i/$tries)"
      return 0
    fi
    echo "gpu_gate: check $i/$tries: GPU busy; tail of rocm-smi --showpids (who is on the GPU):" >&2
    tail -n 5 <<< "$out" | sed 's/^/  | /' >&2
    [[ "$i" -lt "$tries" ]] && sleep "$interval"
  done
  return 1
}

# --- discover ROCm ---------------------------------------------------------
ROCM_PATH="${ROCM_PATH:-/opt/rocm}"
ROCPROF="${ROCPROF:-$ROCM_PATH/bin/rocprofv3}"
[[ -x "$ROCPROF" ]] || ROCPROF="$(command -v rocprofv3 || true)"
[[ -x "$ROCPROF" ]] || { echo "error: rocprofv3 not found (set ROCPROF)" >&2; exit 69; }

# --- LD_LIBRARY_PATH -------------------------------------------------------
# ORDER MATTERS, and getting it wrong fails in two different ways:
#   * rocprofiler-sdk dlopen()s the UNVERSIONED libhsa-amd-aqlprofile64.so. In the
#     pip-wheel stack that soname exists ONLY in _rocm_sdk_devel/lib, so leaving
#     devel out gives "aqlprofile API table load failed: HSA_STATUS_ERROR" + SIGABRT.
#   * $ROCM_PATH/lib may hold a DIFFERENT, versioned-only build. Put it first and it
#     wins the lookup, giving "att_lib_wrapper.cpp: Error loading decoder: 37".
# So: wheel dirs first when they exist, then $ROCM_PATH/lib, then llvm/lib.
PURELIB="$(python3 -c 'import sysconfig;print(sysconfig.get_paths()["purelib"])' 2>/dev/null || true)"
ATT_LD=""
add_ld() { if [[ -d "$1" ]]; then ATT_LD="${ATT_LD:+$ATT_LD:}$1"; fi; return 0; }
add_ld "${ATT_AQL_DIR:-}"
if [[ -n "$PURELIB" ]]; then
  add_ld "$PURELIB/_rocm_sdk_devel/lib"
  add_ld "$PURELIB/_rocm_sdk_core/lib"
  add_ld "$PURELIB/_rocm_sdk_core/lib/rocm_sysdeps/lib"
  add_ld "$PURELIB/_rocm_sdk_libraries/lib"
fi
add_ld "$ROCM_PATH/lib"
add_ld "$ROCM_PATH/lib/llvm/lib"
export LD_LIBRARY_PATH="${ATT_LD}${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export HSA_XNACK=0
export ATT_DECODER="${ATT_DECODER:-$SKILL_DIR/bin/att-decode}"
export ATT_DECODER_LIB="${ATT_DECODER_LIB:-$SKILL_DIR/bin/librocprof-trace-decoder.so}"

# --- arch check (definitions/decoder are gfx1250-bound) --------------------
# Moved AFTER the LD_LIBRARY_PATH export because rocminfo needs it to link.
if [[ "${SKIP_ARCH_CHECK:-0}" != "1" ]]; then
  if ! command -v rocminfo >/dev/null 2>&1; then
    echo "[att_run] arch check skipped: rocminfo not found" >&2
  elif _arch_out="$(rocminfo 2>/dev/null)"; then
    if ! grep -q gfx1250 <<< "$_arch_out"; then
      echo "warning: GPU is not gfx1250; the bundled trace decoder is gfx1250-bound" >&2
    fi
  else
    echo "[att_run] arch check skipped: rocminfo failed to run (rc=$?)" >&2
  fi
fi

# preflight: the unversioned aqlprofile soname must be resolvable, else --att
# aborts at init. Do NOT auto-symlink a versioned copy -- a mismatched build
# loads fine and then hangs rocprofv3 at teardown.
_aql=""
IFS=: read -r -a _ldirs <<< "$LD_LIBRARY_PATH"
for _d in "${_ldirs[@]}"; do
  if [[ -e "$_d/libhsa-amd-aqlprofile64.so" ]]; then _aql="$_d/libhsa-amd-aqlprofile64.so"; break; fi
done
if [[ -z "$_aql" ]]; then
  echo "warning: no unversioned libhsa-amd-aqlprofile64.so on LD_LIBRARY_PATH." >&2
  echo "         rocprofv3 --att will likely abort with 'aqlprofile API table load failed'." >&2
  echo "         Set ATT_AQL_DIR to a dir shipping that soname (wheel stacks: <purelib>/_rocm_sdk_devel/lib)." >&2
else
  echo "[att_run] aqlprofile: $_aql"
fi

# decoder search path: only override when $ROCM_PATH/lib has no decoder at all
ATT_LIB_ARG=()
if [[ -n "${ATT_LIBRARY_PATH:-}" ]]; then
  ATT_LIB_ARG=(--att-library-path "$ATT_LIBRARY_PATH")
elif ! compgen -G "$ROCM_PATH/lib/librocprof-trace-decoder*" >/dev/null 2>&1; then
  ATT_LIB_ARG=(--att-library-path "$SKILL_DIR/bin")
  echo "[att_run] no decoder under $ROCM_PATH/lib; using bundled $SKILL_DIR/bin" >&2
fi

TT="$OUT/tt"
mkdir -p "$TT"

# --- step 1: collect -------------------------------------------------------
cmd=("$ROCPROF" --att
     --att-simd-select "$SIMD"
     --att-shader-engine-mask "$SEMASK"
     --kernel-iteration-range "$ITER"
     "${ATT_LIB_ARG[@]}"
     -d "$TT" --output-format csv)
[[ -n "$KREGEX" ]] && cmd+=(--kernel-include-regex "$KREGEX")
cmd+=(-- "${WORKLOAD[@]}")

echo "[att_run] collect -> $TT"
echo "[att_run] LD_LIBRARY_PATH=$LD_LIBRARY_PATH"
echo "[att_run] ${cmd[*]}"

# --- optional GPU idle gate: the last thing before the profiler starts ------
if [[ "$REQUIRE_IDLE_GPU" == "1" ]]; then
  gpu_gate
  case $? in
    0) echo "[att_run] GPU idle gate: passed" ;;
    1) echo "error: GPU still busy after ${GPU_GATE_TRIES:-20} checks -- not starting the profiler" >&2
       exit 75 ;;
    3) echo "error: GPU idle gate: probe failed -- not starting the profiler (see the gpu_gate messages above)" >&2
       exit 3 ;;
  esac
fi

out_bytes() { du -sb "$TT" 2>/dev/null | awk '{print $1+0}'; }

# D4: rocprofv3 can finalize the trace and then hang forever, ignoring SIGTERM.
# Run it in its own process group and watch the output dir: once it stops growing
# the capture is done, so stop waiting instead of blocking the decode step.
# Deliberately NO `set -m`. Under job control, four consecutive captures each
# ended with an EMPTY ui_output_*/ tree; the same captures without job control
# produced complete trees. That is an observed correlation, not an established
# mechanism -- the "caught signal 15 ... finalizing after signal 15" line shows
# up at the same point in SUCCESSFUL captures too, so the earlier "rocprofv3
# SIGTERMs itself under job control" explanation is unproven. The actionable
# rule stands regardless: never run the profiler under job control, and when it
# must be stopped, signal the PID only, never the process group. (The populated
# ui_output_*/ tree comes from rocprofv3, not from att-decode, which only emits
# realtime.csv / decoded_instructions.csv.)
"${cmd[@]}" &
collect_pid=$!
collect_rc=""

# Never signal the process GROUP, for the same reason.
stop_collect() {
  echo "[att_run] $1 -- asking the profiler to stop" >&2
  kill -TERM "$collect_pid" 2>/dev/null
  local g=0
  while kill -0 "$collect_pid" 2>/dev/null && [[ "$g" -lt 30 ]]; do sleep 2; g=$((g + 2)); done
  if kill -0 "$collect_pid" 2>/dev/null; then
    echo "[att_run] still alive ${g}s after SIGTERM; SIGKILL" >&2
    pkill -9 -P "$collect_pid" 2>/dev/null
    kill -9 "$collect_pid" 2>/dev/null
  else
    echo "[att_run] profiler exited after SIGTERM (grace ${g}s)" >&2
  fi
}
_last=-1; _stable=0; _elapsed=0
while kill -0 "$collect_pid" 2>/dev/null; do
  sleep 5; _elapsed=$((_elapsed + 5))
  _now="$(out_bytes)"
  if [[ "$ATT_STABLE_SECS" != "0" && "$_now" -gt 0 ]]; then
    if [[ "$_now" -eq "$_last" ]]; then
      _stable=$((_stable + 5))
      if [[ "$_stable" -ge "$ATT_STABLE_SECS" ]]; then
        # Completeness gate: stability alone is not enough - wait for the
        # ui_output_*/ JSON tree to be fully written.  rocprofv3 writes
        # code.json LAST, so its presence + at least one se*wv*.json means
        # output generation ran to completion.
        _ui_ok=0
        for _ud in "$TT"/ui_output_*; do
          if [[ -d "$_ud" ]] && [[ -f "$_ud/code.json" ]] \
             && [[ -n "$(find "$_ud" -maxdepth 1 -name 'se*wv*.json' -print -quit 2>/dev/null)" ]]; then
            _ui_ok=1; break
          fi
        done
        if [[ "$_ui_ok" -eq 1 ]]; then
          stop_collect "output stable at ${_now}B for ${_stable}s; profiler appears hung after finalize"
          collect_rc=0; break
        fi
        if [[ -z "${_stable_warned:-}" ]]; then
          echo "[att_run] output stable but ui_output incomplete (no code.json yet); still waiting" >&2
          _stable_warned=1
        fi
      fi
    else
      _stable=0; _last="$_now"
    fi
  fi
  # A workload that faults (e.g. HSA_STATUS_ERROR_MEMORY_FAULT) can leave the
  # profiler's children wedged, so kill -0 stays true and the full ATT_TIMEOUT
  # is burned for nothing. Opt in to a shorter verdict when no .att has appeared.
  if [[ "$ATT_NOPROGRESS_SECS" != "0" && "$_elapsed" -ge "$ATT_NOPROGRESS_SECS" ]] \
     && [[ -z "$(find "$TT" -name '*.att' -print -quit 2>/dev/null)" ]]; then
    stop_collect "no .att after ${_elapsed}s (ATT_NOPROGRESS_SECS=${ATT_NOPROGRESS_SECS})"
    collect_rc=125; break
  fi
  if [[ "$_elapsed" -ge "$ATT_TIMEOUT" ]]; then
    stop_collect "ATT_TIMEOUT (${ATT_TIMEOUT}s) reached"
    collect_rc=124; break
  fi
done
if [[ -z "$collect_rc" ]]; then
  wait "$collect_pid"; collect_rc=$?
else
  wait "$collect_pid" 2>/dev/null || true
fi

# rocprofv3 exits 0 having written nothing if the regex matched no kernel.
shopt -s globstar nullglob
att_files=("$TT"/**/*.att)
if [[ ${#att_files[@]} -eq 0 ]]; then
  echo "error: no .att produced (collect rc=$collect_rc) -- did -k '$KREGEX' match a launched kernel," \
       "and does iteration range '$ITER' exist?" >&2
  exit 71
fi
# D4: a complete trace must not be thrown away just because the tool died badly.
if [[ "$collect_rc" -ne 0 ]]; then
  echo "[att_run] note: collect exited rc=$collect_rc but ${#att_files[@]} .att file(s) exist; decoding anyway" >&2
fi
echo "[att_run] raw traces: ${#att_files[@]} .att file(s)"

# --- step 2: decode -> ui_output_*/ json + summaries -----------------------
LABEL="$(basename "$OUT")"
echo "[att_run] decode -> $TT/ui_output_* (label=$LABEL)"
python3 "$SKILL_DIR/scripts/att_decode.py" -folder "$TT" -label "$LABEL" \
  || { echo "error: att decode failed" >&2; exit 72; }

# Validate each ui_output_* tree: rocprofv3 writes code.json LAST, so a
# complete tree MUST contain code.json AND at least one se*wv*.json.
# A truncated tree (the watchdog fired too early) has wstates*.json and
# occupancy.json but no code.json.  The raw .att and summary CSVs remain valid.
json_dirs=("$TT"/ui_output_*)
_complete=0
_declared_missing=0
for _d in "${json_dirs[@]}"; do
  if [[ -d "$_d" ]]; then
    _missing=()
    [[ -f "$_d/code.json" ]] || _missing+=("code.json")
    if [[ -z "$(find "$_d" -maxdepth 1 -name 'se*wv*.json' -print -quit 2>/dev/null)" ]]; then
      _missing+=("se*wv*.json")
    fi
    if [[ ${#_missing[@]} -eq 0 ]]; then
      _complete=$((_complete + 1))
      _nfiles="$(find "$_d" -maxdepth 1 -type f | wc -l)"
      echo "[att_run]   $_d: ${_nfiles} files (complete)"
    else
      if [[ "$_declared_missing" -eq 0 ]]; then
        echo "error: ui_output_* json tree is incomplete:" >&2
        _declared_missing=1
      fi
      echo "       $_d: missing ${_missing[*]}" >&2
    fi
  fi
done
if [[ "$_complete" -eq 0 ]]; then
  echo "       The per-wave JSON comes from rocprofv3's own teardown, not from att-decode:" >&2
  echo "       it was stopped before output generation finished (code.json was never written)." >&2
  echo "       The raw .att and the *-att-decoder-summary.csv under $TT are still valid." >&2
  echo "       Retry with a larger ATT_STABLE_SECS and/or ATT_TIMEOUT." >&2
  exit 73
fi
echo "[att_run] OK: $_complete complete dispatch json tree(s)"
echo "[att_run]   raw:     $TT/<host>/*.att"
echo "[att_run]   json:    $TT/ui_output_*/ (code.json, se*_wv*.json, occupancy.json, ...)"
echo "[att_run]   summary: $TT/${LABEL}-att-decoder-summary.csv"
