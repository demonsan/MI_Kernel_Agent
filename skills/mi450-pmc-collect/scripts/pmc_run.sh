#!/usr/bin/env bash
# Run a workload under rocprofv3 counter collection, discovering the environment rather
# than assuming it.
#
# Three things have to be right or collection fails silently -- zeros, or no output, but
# never an error. This script handles two of them (metrics path, library path) and checks
# the third (VMP registers, armed by vmp_setup.sh).
#
#   ./pmc_run.sh -o /abs/out -- ./my_workload --args
#   ./pmc_run.sh -o /abs/out -c mi450_pmc.txt -- ./my_workload
#   ./pmc_run.sh -o /abs/out -k tdm_read -n 1 -- ./my_workload
#   ./pmc_run.sh -o /abs/out -c mi450_pmc.txt -g -- ./my_workload
#   ./pmc_run.sh -o /abs/out -c mi450_pmc.txt -g --require-idle-gpu -- ./my_workload
#
# Overrides: ROCM_PATH, PMC_COUNTERS (list file), PMC_METRICS_PATH (definition dir),
# ROCPROF (binary), SKIP_ARCH_CHECK=1, PMC_GROUP_TIMEOUT (seconds, -g mode only,
# default 900), REQUIRE_IDLE_GPU=1 (same as --require-idle-gpu: gate every
# rocprofv3 invocation on rocm-smi reporting the GPU idle), ROCM_SMI (rocm-smi
# binary), GPU_GATE_TRIES (default 20), GPU_GATE_INTERVAL (default 60),
# GPU_GATE_PROBE_TIMEOUT (default 30)
set -uo pipefail

SELF_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(dirname "$SELF_DIR")"
COUNTERS_DIR="${PMC_METRICS_PATH:-$SKILL_DIR/counters}"
COUNTER_LIST="sanity_pmc.txt"
OUT_DIR=""
KERNEL_RE=""
ITER_RANGE=""
PER_GROUP=0
REQUIRE_IDLE_GPU="${REQUIRE_IDLE_GPU:-0}"
EXPECT_ARCH="gfx1250"

die() { echo "error: $*" >&2; exit 1; }
warn() { echo "warning: $*" >&2; }

usage() {
    cat >&2 <<EOF
usage: $0 -o <abs-out-dir> [-c <counter-list>] [-k <kernel-regex>] [-n <iter-range>] [-g]
       [--require-idle-gpu] -- <command...>
  -c  counter list: a name inside $COUNTERS_DIR, or an absolute path
      (sanity_pmc.txt = 6 counters / 1 group; mi450_pmc.txt = 4863 / 89 groups)
  -g  per-group mode: run rocprofv3 once per counter group, strictly sequentially,
      with per-group output dir <out>/gNNN. Avoids the replay deadlock the one-shot
      form hits with multi-process workloads. PMC_GROUP_TIMEOUT (default 900 s)
      bounds each group via 'timeout -k 30'.
  --require-idle-gpu
      gate every rocprofv3 invocation (before EACH group in -g mode) on
      rocm-smi reporting no KFD PIDs; also enabled with REQUIRE_IDLE_GPU=1.
      Three-state: exit 75 = GPU still busy after GPU_GATE_TRIES checks,
      exit 3 = the probe itself failed (rocm-smi missing / non-zero / timed
      out -- never read as 'busy'). Env: ROCM_SMI, GPU_GATE_TRIES (20),
      GPU_GATE_INTERVAL (60), GPU_GATE_PROBE_TIMEOUT (30).
EOF
    exit 2
}

while [ $# -gt 0 ]; do
    case "$1" in
        -o) OUT_DIR="${2:-}"; shift 2 ;;
        -c) COUNTER_LIST="${2:-}"; shift 2 ;;
        -k) KERNEL_RE="${2:-}"; shift 2 ;;
        -n) ITER_RANGE="${2:-}"; shift 2 ;;
        -g|--per-group) PER_GROUP=1; shift ;;
        --require-idle-gpu) REQUIRE_IDLE_GPU=1; shift ;;
        --) shift; break ;;
        -h|--help) usage ;;
        *) die "unknown option $1 (workload goes after --)" ;;
    esac
done
[ $# -ge 1 ] || usage
[ -n "$OUT_DIR" ] || die "-o <out-dir> is required"
case "$OUT_DIR" in /*) ;; *) die "-o must be an absolute path (got '$OUT_DIR')" ;; esac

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

# --- rocprofv3 --------------------------------------------------------------------
ROCM_PATH="${ROCM_PATH:-/opt/rocm}"
ROCPROF="${ROCPROF:-}"
if [ -z "$ROCPROF" ]; then
    for c in "$ROCM_PATH/bin/rocprofv3" "$(command -v rocprofv3 2>/dev/null)"; do
        [ -n "$c" ] && [ -x "$c" ] && { ROCPROF="$c"; break; }
    done
fi
[ -n "$ROCPROF" ] || die "rocprofv3 not found; set ROCPROF or ROCM_PATH"

# --- counter list and definitions -------------------------------------------------
case "$COUNTER_LIST" in
    /*) LIST="$COUNTER_LIST" ;;
    *)  LIST="$COUNTERS_DIR/$COUNTER_LIST" ;;
esac
[ -f "$LIST" ] || die "counter list not found: $LIST"
# ROCPROFILER_METRICS_PATH is a DIRECTORY and rocprofiler-sdk looks for exactly
# config.yaml inside it -- the filename is hardcoded in the SDK.
[ -f "$COUNTERS_DIR/config.yaml" ] \
    || die "no config.yaml in $COUNTERS_DIR; counter names will not resolve"

# --- architecture -----------------------------------------------------------------
# The bundled definitions are generated for one architecture. On anything else the names
# resolve to nothing and collection produces no output, so say so up front.
if [ "${SKIP_ARCH_CHECK:-0}" != "1" ]; then
    ARCH=$("$ROCM_PATH/bin/rocminfo" 2>/dev/null | grep -oE 'gfx[0-9a-f]+' | head -1)
    if [ -z "$ARCH" ]; then
        warn "could not determine GPU arch (rocminfo unavailable); proceeding"
    elif [ "$ARCH" != "$EXPECT_ARCH" ]; then
        warn "GPU is $ARCH but bundled definitions target $EXPECT_ARCH."
        warn "Counter names may not resolve. Supply matching definitions via"
        warn "PMC_METRICS_PATH=<dir containing config.yaml>, or SKIP_ARCH_CHECK=1."
    fi
fi

# --- LD_LIBRARY_PATH --------------------------------------------------------------
# ORDER MATTERS. rocprofiler-sdk dlopen()s the UNVERSIONED libhsa-amd-aqlprofile64.so.
# In the pip-wheel stack that soname exists ONLY in _rocm_sdk_devel/lib, so leaving
# devel out gives "aqlprofile API table load failed: HSA_STATUS_ERROR" + SIGABRT.
# $ROCM_PATH/lib may hold a DIFFERENT, versioned-only build. Put it first and it wins
# the lookup. So: wheel dirs first when they exist, then $ROCM_PATH/lib, then llvm/lib.
PURELIB="$(python3 -c 'import sysconfig;print(sysconfig.get_paths()["purelib"])' 2>/dev/null || true)"
PMC_LD=""
add_ld() { if [[ -d "$1" ]]; then PMC_LD="${PMC_LD:+$PMC_LD:}$1"; fi; return 0; }
add_ld "${PMC_AQL_DIR:-}"
if [[ -n "$PURELIB" ]]; then
  add_ld "$PURELIB/_rocm_sdk_devel/lib"
  add_ld "$PURELIB/_rocm_sdk_core/lib"
  add_ld "$PURELIB/_rocm_sdk_core/lib/rocm_sysdeps/lib"
  add_ld "$PURELIB/_rocm_sdk_libraries/lib"
fi
add_ld "$ROCM_PATH/lib"
add_ld "$ROCM_PATH/lib/llvm/lib"
export LD_LIBRARY_PATH="${PMC_LD}${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

# preflight: the unversioned aqlprofile soname must be resolvable, else rocprofv3
# aborts at init. Do NOT auto-symlink a versioned copy -- a mismatched build
# loads fine and then hangs rocprofv3 at teardown.
_aql=""
IFS=: read -r -a _ldirs <<< "$LD_LIBRARY_PATH"
for _d in "${_ldirs[@]}"; do
  if [[ -e "$_d/libhsa-amd-aqlprofile64.so" ]]; then _aql="$_d/libhsa-amd-aqlprofile64.so"; break; fi
done
if [[ -z "$_aql" ]]; then
  echo "warning: no unversioned libhsa-amd-aqlprofile64.so on LD_LIBRARY_PATH." >&2
  echo "         rocprofv3 will likely abort with 'aqlprofile API table load failed'." >&2
  echo "         Set PMC_AQL_DIR to a dir shipping that soname (wheel stacks: <purelib>/_rocm_sdk_devel/lib)." >&2
else
  echo "[pmc_run] aqlprofile: $_aql"
fi

# --- VMP register state -----------------------------------------------------------
# Not fatal: plenty of counters work without it. But the TX_* family reads a flat zero,
# which looks like real data. Exit code 2 means the check could not run at all (no sudo,
# no umr) -- typical inside a container, where the registers may well be armed already
# from the host. Do not report that as "not armed".
if [ -x "$SELF_DIR/vmp_setup.sh" ]; then
    "$SELF_DIR/vmp_setup.sh" --check >/dev/null 2>&1
    case $? in
        0) ;;
        1) warn "VMP registers are NOT armed -- some counter blocks will read zero."
           warn "Run on the host: $SELF_DIR/vmp_setup.sh" ;;
        *) echo "note: VMP state not verifiable here (needs sudo + umr on the host)." ;;
    esac
fi

mkdir -p "$OUT_DIR" || die "cannot create $OUT_DIR"

# --- per-group mode (-g) ------------------------------------------------------------------
# One rocprofv3 invocation per counter group, strictly sequential. The one-shot form
# replays the workload once per group inside a single rocprofv3 process; with a
# workload that spawns multiprocessing children, rocprofv3 finishes group 1, writes
# its CSV, then blocks forever in waitpid() -- the sweep never reaches group 2, and
# in the worst case KFD wedges hard enough (rocm-smi in D-state) to need a reboot.
# Separate, individually bounded invocations cannot hang the whole sweep.
if [ "$PER_GROUP" = 1 ]; then
    mapfile -t GROUP_LINES < <(grep -E '^\s*pmc:' "$LIST" 2>/dev/null)
    TOTAL=${#GROUP_LINES[@]}
    [ "$TOTAL" -ge 1 ] || die "no pmc: groups found in $LIST"

    GROUPS_DIR="$OUT_DIR/.groups"
    mkdir -p "$GROUPS_DIR" || die "cannot create $GROUPS_DIR"

    GROUP_TIMEOUT="${PMC_GROUP_TIMEOUT:-900}"
    case "$GROUP_TIMEOUT" in
        ''|*[!0-9]*) die "PMC_GROUP_TIMEOUT must be a number of seconds (got '$GROUP_TIMEOUT')" ;;
    esac
    TIMEOUT_BIN="$(command -v timeout 2>/dev/null || true)"
    if [ -z "$TIMEOUT_BIN" ]; then
        warn "'timeout' not found -- per-group timeout disabled (PMC_GROUP_TIMEOUT ignored)"
    fi

    echo "rocprofv3:   $ROCPROF"
    echo "counters:    $LIST ($TOTAL group(s), one rocprofv3 invocation each)"
    echo "definitions: $COUNTERS_DIR/config.yaml"
    echo "output:      $OUT_DIR/gNNN (one dir per group)"
    echo
    echo "[pmc_run] LD_LIBRARY_PATH=$LD_LIBRARY_PATH"
    echo

    OK_COUNT=0
    FAILED_GROUPS=""
    CONSEC=0
    CONSEC_GROUPS=""
    IDX=0
    for LINE in "${GROUP_LINES[@]}"; do
        IDX=$((IDX + 1))
        NUM=$(printf '%03d' "$IDX")
        GID="g$NUM"
        GFILE="$GROUPS_DIR/$GID.txt"
        GDIR="$OUT_DIR/$GID"

        # gate before EVERY group: a neighbour can start between groups
        if [ "$REQUIRE_IDLE_GPU" = 1 ]; then
            gpu_gate
            grc=$?
            if [ "$grc" = 1 ]; then
                echo "error: GPU still busy after ${GPU_GATE_TRIES:-20} checks -- aborting the sweep before group $NUM/$TOTAL" >&2
                echo "[pmc_run] summary: groups=$TOTAL done=$((IDX - 1)) ok=$OK_COUNT failed=$((IDX - 1 - OK_COUNT)) aborted=yes (gpu busy)" >&2
                [ -z "$FAILED_GROUPS" ] || echo "[pmc_run] failed groups: $FAILED_GROUPS" >&2
                echo "[pmc_run] output: $OUT_DIR/g* (group lists in $GROUPS_DIR)" >&2
                exit 75
            elif [ "$grc" = 3 ]; then
                echo "error: GPU idle gate probe failed -- aborting the sweep before group $NUM/$TOTAL (see the gpu_gate messages above)" >&2
                echo "[pmc_run] summary: groups=$TOTAL done=$((IDX - 1)) ok=$OK_COUNT failed=$((IDX - 1 - OK_COUNT)) aborted=yes (gate probe failed)" >&2
                [ -z "$FAILED_GROUPS" ] || echo "[pmc_run] failed groups: $FAILED_GROUPS" >&2
                echo "[pmc_run] output: $OUT_DIR/g* (group lists in $GROUPS_DIR)" >&2
                exit 3
            fi
        fi

        printf '%s\n' "$LINE" > "$GFILE" || die "cannot write $GFILE"
        rm -rf "$GDIR"   # stale CSV from an earlier run would read as success
        mkdir -p "$GDIR" || die "cannot create $GDIR"

        CMD=("$ROCPROF" -i "$GFILE" -d "$GDIR" -f csv)
        [ -n "$KERNEL_RE" ] && CMD+=(--kernel-include-regex "$KERNEL_RE")
        [ -n "$ITER_RANGE" ] && CMD+=(--kernel-iteration-range "$ITER_RANGE")
        CMD+=(--)

        if [ -n "$TIMEOUT_BIN" ]; then
            "$TIMEOUT_BIN" -k 30 "$GROUP_TIMEOUT" \
                env HSA_XNACK=0 \
                ROCPROFILER_METRICS_PATH="$COUNTERS_DIR/" \
                "${CMD[@]}" "$@"
        else
            env HSA_XNACK=0 \
                ROCPROFILER_METRICS_PATH="$COUNTERS_DIR/" \
                "${CMD[@]}" "$@"
        fi
        RC=$?

        GCSV=$(find "$GDIR" -name '*counter_collection.csv' 2>/dev/null | head -1)
        if [ -n "$GCSV" ]; then
            CSV_BYTES=$(wc -c < "$GCSV" 2>/dev/null || echo 0)
            CSV_ROWS=$(grep -c '' "$GCSV" 2>/dev/null || echo 1)
            case "$CSV_ROWS" in ''|*[!0-9]*) CSV_ROWS=1 ;; esac
            CSV_ROWS=$((CSV_ROWS - 1))
            echo "[pmc_run] group $NUM/$TOTAL rc=$RC csv_bytes=$((CSV_BYTES + 0)) rows=$CSV_ROWS"
            OK_COUNT=$((OK_COUNT + 1))
            CONSEC=0
            CONSEC_GROUPS=""
        else
            echo "[pmc_run] group $NUM/$TOTAL rc=$RC csv=NONE"
            if [ -n "$TIMEOUT_BIN" ] && { [ "$RC" = 124 ] || [ "$RC" = 137 ]; }; then
                echo "[pmc_run] group $NUM/$TOTAL hit the ${GROUP_TIMEOUT}s per-group timeout"
            fi
            FAILED_GROUPS="${FAILED_GROUPS:+$FAILED_GROUPS }$NUM"
            CONSEC=$((CONSEC + 1))
            CONSEC_GROUPS="${CONSEC_GROUPS:+$CONSEC_GROUPS }$NUM"
            if [ "$CONSEC" -ge 3 ]; then
                echo "error: 3 consecutive group failures ($CONSEC_GROUPS) -- the setup is broken, not one bad group; aborting the sweep" >&2
                echo "[pmc_run] summary: groups=$TOTAL ok=$OK_COUNT failed=$((IDX - OK_COUNT)) aborted=yes" >&2
                [ -z "$FAILED_GROUPS" ] || echo "[pmc_run] failed groups: $FAILED_GROUPS" >&2
                echo "[pmc_run] output: $OUT_DIR/g*" >&2
                exit 1
            fi
        fi
    done

    NFAIL=$((TOTAL - OK_COUNT))
    echo
    echo "[pmc_run] summary: groups=$TOTAL ok=$OK_COUNT failed=$NFAIL"
    [ -z "$FAILED_GROUPS" ] || echo "[pmc_run] failed groups: $FAILED_GROUPS"
    echo "[pmc_run] output: $OUT_DIR/g* (one dir per group; group lists in $GROUPS_DIR)"
    [ "$NFAIL" -eq 0 ] || exit 1
    exit 0
fi

CMD=("$ROCPROF" -i "$LIST" -d "$OUT_DIR" -f csv)
[ -n "$KERNEL_RE" ] && CMD+=(--kernel-include-regex "$KERNEL_RE")
[ -n "$ITER_RANGE" ] && CMD+=(--kernel-iteration-range "$ITER_RANGE")
CMD+=(--)

NGROUPS=$(grep -cE '^\s*pmc:' "$LIST" 2>/dev/null || echo 1)
echo "rocprofv3:   $ROCPROF"
echo "counters:    $LIST ($NGROUPS group(s) -> workload replayed $NGROUPS time(s))"
echo "definitions: $COUNTERS_DIR/config.yaml"
echo "output:      $OUT_DIR"
echo

echo "[pmc_run] LD_LIBRARY_PATH=$LD_LIBRARY_PATH"
echo

# optional GPU idle gate: the last thing before the single rocprofv3 invocation
if [ "$REQUIRE_IDLE_GPU" = 1 ]; then
    gpu_gate
    grc=$?
    if [ "$grc" = 1 ]; then
        echo "error: GPU still busy after ${GPU_GATE_TRIES:-20} checks -- not starting rocprofv3" >&2
        exit 75
    elif [ "$grc" = 3 ]; then
        echo "error: GPU idle gate probe failed -- not starting rocprofv3 (see the gpu_gate messages above)" >&2
        exit 3
    fi
fi

env HSA_XNACK=0 \
    ROCPROFILER_METRICS_PATH="$COUNTERS_DIR/" \
    "${CMD[@]}" "$@"
RC=$?

# rocprofv3 exits 0 having written nothing when the counters do not resolve, so the only
# reliable success signal is the file.
CSV=$(find "$OUT_DIR" -name '*counter_collection.csv' 2>/dev/null | head -1)
echo
if [ -z "$CSV" ]; then
    echo "FAILED: no counter_collection.csv under $OUT_DIR (workload exit $RC)" >&2
    echo "  check: definitions match the GPU arch, LD_LIBRARY_PATH resolved the SDK" >&2
    exit 1
fi
NCTR=$(python3 -c "
import csv,sys
rows=list(csv.DictReader(open('$CSV')))
print(len({r['Counter_Name'] for r in rows}) if rows and 'Counter_Name' in rows[0] else 0)
" 2>/dev/null || echo '?')
echo "collected $NCTR distinct counters over $(( $(grep -c '' "$CSV") - 1 )) rows"
echo "  $CSV"
exit "$RC"
