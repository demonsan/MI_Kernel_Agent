#!/usr/bin/env bash
# Capture a full PM record around an ARBITRARY workload, not just this project's probe.
#
# pm_sweep.sh is bound to bw_tdm's argument list; this one wraps any command running in
# any container, so a real kernel (aiter, a GEMM benchmark, an inference run) can be
# measured with the same instrumentation the synthetic probe used, and the two become
# directly comparable.
#
# What it records, and why each piece is needed:
#   idle_r1.csv     the baseline. Idle is ~45% of the loaded figure on this part and is
#                   NOT a low-power state, so every increment is meaningless without it.
#   pm_<tag>.csv    AGT PM log at PM_PERIOD ms: all rails, all clocks, all 24 frequency
#                   limiters. This is what the power breakdown is computed from.
#   trace_<tag>.csv sysfs clocks at TRACE_PERIOD ms. The PM log cannot resolve whether a
#                   low clock is a steady state or an oscillation; this can.
#   out_<tag>.txt   the workload's own stdout, so its reported performance sits next to
#                   the power numbers.
#
# AGT runs on the HOST (needs sudo and the PM interfaces) while the workload runs in its
# container; both act on the same GPU. clk_trace also runs on the host, and follows the
# workload by watching the `docker exec` process, so no in-container PID is needed.
#
# agt_internal is located by search (/opt, /usr/local, /tmp), preferring an installed
# binary over extracting a tarball. Override with AGT_BIN, AGT_TGZ or AGT_SEARCH if it
# lives elsewhere. OUT_DIR is required and must be absolute -- this script cd's to its
# own directory to find clk_trace.py, so a relative path would not mean what it looks
# like.
#
#   sudo -v && CONTAINER=blyu_power CWORK=/app/aiter TAG=flydsl \
#     OUT_DIR=$PWD/pm_flydsl ./pm_capture.sh bash run_flydsl.sh
set -uo pipefail

SELF_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SELF_DIR"

SMI="${SMI:-$(command -v rocm-smi 2>/dev/null || echo /opt/rocm/bin/rocm-smi)}"
CONTAINER="${CONTAINER:?set CONTAINER}"
CWORK="${CWORK:-/}"
TAG="${TAG:-run}"
# No default on purpose. This script cd's to its own directory (to find clk_trace.py), so
# a relative default would write the capture next to the script rather than where the
# caller expects it. Refusing to start is better than putting the data somewhere unseen.
OUT_DIR="${OUT_DIR:?set OUT_DIR to an ABSOLUTE path for the capture}"
# AGT is not installed to a fixed location and its version varies by host, so search for
# it rather than assume. Override with AGT_BIN (a binary) or AGT_TGZ (a tarball to
# extract); AGT_DIR is where a tarball gets extracted to.
AGT_BIN="${AGT_BIN:-}"
AGT_TGZ="${AGT_TGZ:-}"
AGT_DIR="${AGT_DIR:-}"
AGT_SEARCH="${AGT_SEARCH:-/opt /usr/local /tmp}"
PM_PERIOD="${PM_PERIOD:-50}"
# 1 ms is right for an 11 ms dispatch and absurd for a 10 minute run; default to
# something that stays a manageable file size over minutes.
TRACE_PERIOD="${TRACE_PERIOD:-10}"
IDLE_SECONDS="${IDLE_SECONDS:-6}"
SKIP_IDLE="${SKIP_IDLE:-0}"
SETTLE="${SETTLE:-3}"
BASE_T="${BASE_T:-54}"

[ $# -ge 1 ] || {
    echo "usage: CONTAINER=... OUT_DIR=/abs/path [CWORK=...] [TAG=...] $0 <command...>" >&2
    exit 2
}
case "$OUT_DIR" in
    /*) ;;
    *) echo "OUT_DIR must be an absolute path (got '$OUT_DIR')" >&2; exit 2 ;;
esac

temp_i() { "$SMI" 2>/dev/null | awk '/^0 /{gsub(/°C/,"",$5); print int($5)}'; }

# Locate agt_internal. Prefers an existing binary over extracting a tarball, and the
# highest tarball version when it has to extract. Prints the path, or fails with the
# overrides the caller can set.
find_agt() {
    if [ -n "$AGT_BIN" ]; then
        [ -x "$AGT_BIN" ] && { echo "$AGT_BIN"; return 0; }
        echo "AGT_BIN=$AGT_BIN is not executable" >&2; return 1
    fi
    local p
    p=$(command -v agt_internal 2>/dev/null) && { echo "$p"; return 0; }
    # shellcheck disable=SC2086
    p=$(find $AGT_SEARCH -maxdepth 5 -name agt_internal -type f -perm -u+x 2>/dev/null | head -1)
    [ -n "$p" ] && { echo "$p"; return 0; }

    local tgz="$AGT_TGZ"
    if [ -z "$tgz" ]; then
        # shellcheck disable=SC2086
        tgz=$(find $AGT_SEARCH -maxdepth 5 -iname 'AGT_Internal_*.tar.gz' 2>/dev/null \
              | sort -V | tail -1)
    fi
    # Last resort: the copy vendored beside this script, so a host with no AGT installed
    # can still capture without the caller having to source one.
    if [ -z "$tgz" ]; then
        tgz=$(ls "$SELF_DIR"/vendor/AGT_Internal_*.tar.gz 2>/dev/null | sort -V | tail -1)
    fi
    if [ -n "$tgz" ] && [ -f "$tgz" ]; then
        local d="${AGT_DIR:-$(mktemp -d -t agt.XXXXXX)}"
        mkdir -p "$d" || return 1
        tar xzf "$tgz" -C "$d" 2>/dev/null || { echo "could not extract $tgz" >&2; return 1; }
        chmod +x "$d/agt_internal" 2>/dev/null
        [ -x "$d/agt_internal" ] && { echo "$d/agt_internal"; return 0; }
    fi
    return 1
}

# AGT guards the SMU with named mutexes in /dev/shm. An instance killed while holding
# one makes every later instance block forever in futex_wait, with no log and no error.
agt_start() {
    local log="$1"
    sudo pkill -x agt_internal 2>/dev/null
    for _w in $(seq 1 10); do pgrep -x agt_internal >/dev/null || break; sleep 0.5; done
    sudo rm -f /dev/shm/TOOLS_SMU_*MUTEX* /dev/shm/SMN_0_5 2>/dev/null
    # LD_LIBRARY_PATH must point at AGT's own directory -- it loads libparquet_wrapper.so
    # from there.
    sudo LD_LIBRARY_PATH="$(dirname "$AGT")" "$AGT" -i=0 -unilog=PM \
        -unilogallgroups -unilogperiod="$PM_PERIOD" -unilogoutput="$log" \
        >/dev/null 2>&1 &
    AGT_PID=$!
    for _w in $(seq 1 20); do [ -s "$log" ] && break; sleep 0.5; done
    [ -s "$log" ] || echo "  warning: AGT produced no log at $log" >&2
}
agt_stop() {
    sleep 0.3
    sudo kill "$AGT_PID" 2>/dev/null; wait "$AGT_PID" 2>/dev/null
    sudo pkill -x agt_internal 2>/dev/null
    sudo chown "$(id -u):$(id -g)" "$1" 2>/dev/null
}

sudo -n true 2>/dev/null || { echo "need passwordless sudo for AGT; run 'sudo -v' first" >&2; exit 1; }
docker ps --format '{{.Names}}' | grep -qx "$CONTAINER" || {
    echo "container $CONTAINER is not running" >&2; exit 1; }
AGT=$(find_agt) || {
    cat >&2 <<'EOF'
could not locate agt_internal. Provide it with one of:
  AGT_BIN=/path/to/agt_internal              an existing binary
  AGT_TGZ=/path/to/AGT_Internal_*.tar.gz     a tarball to extract
  AGT_SEARCH="/dir1 /dir2"                   where to look (default: /opt /usr/local /tmp)
EOF
    exit 1
}
echo "AGT: $AGT"

pids=$(timeout 30 "$SMI" --showpids 2>&1) || {
    echo "rocm-smi --showpids did not return -- GPU may be wedged" >&2; exit 1; }
grep -q "No KFD PIDs currently running" <<<"$pids" || {
    echo "GPU already in use; measurement would include another tenant:" >&2
    sed -n '/KFD Processes/,/End of ROCm SMI/p' <<<"$pids" >&2; exit 1; }

mkdir -p "$OUT_DIR"

if [ "$SKIP_IDLE" != "1" ]; then
    echo "== idle baseline =="
    i=0
    while [ "$i" -lt 300 ]; do
        a="$(temp_i)"; sleep "$SETTLE"; b="$(temp_i)"
        [ "$a" = "$b" ] && [ "$a" -le "$BASE_T" ] && break
        i=$((i + SETTLE))
    done
    agt_start "$OUT_DIR/idle_r1.csv"
    sleep "$IDLE_SECONDS"
    agt_stop "$OUT_DIR/idle_r1.csv"
    echo "   $(($(grep -c '' "$OUT_DIR/idle_r1.csv") - 1)) samples at $(temp_i) C -> $OUT_DIR/idle_r1.csv"
fi

PM="$OUT_DIR/pm_${TAG}.csv"
TR="$OUT_DIR/trace_${TAG}.csv"
OUTF="$OUT_DIR/out_${TAG}.txt"
PIDLOG="$OUT_DIR/pids_${TAG}.log"

echo "== workload: $* =="
echo "   container $CONTAINER, cwd $CWORK"
agt_start "$PM"

# The workload's own process on the host is the docker exec, so clk_trace can follow it
# without knowing anything about what runs inside.
docker exec -w "$CWORK" "$CONTAINER" "$@" > "$OUTF" 2>&1 &
RUN_PID=$!
t0=$(date +%s)
python3 clk_trace.py --wait-pid "$RUN_PID" --period "$TRACE_PERIOD" --settle 0 \
    --csv "$TR" 2>/dev/null &
TRACE_PID=$!

# This machine is shared and other tenants appear without warning. Checking once
# before the run is not enough: a job that starts midway lands inside the log and
# silently inflates every power number. Poll for the duration and keep the record,
# so a contaminated capture can be identified afterwards rather than trusted.
: > "$PIDLOG"
(
    while kill -0 "$RUN_PID" 2>/dev/null; do
        printf '%s\t%s\n' "$(date +%s.%N)" \
            "$(timeout 10 "$SMI" --showpids 2>/dev/null \
               | awk 'NR>2 && NF>=4 && $1 ~ /^[0-9]+$/ {printf "%s:%s ", $1, $2}')" \
            >> "$PIDLOG"
        sleep 1
    done
) &
WATCH_PID=$!

wait "$RUN_PID"; RC=$?
t1=$(date +%s)
wait "$TRACE_PID" 2>/dev/null
kill "$WATCH_PID" 2>/dev/null; wait "$WATCH_PID" 2>/dev/null
agt_stop "$PM"

# Any KFD process that is not this run's own is a contaminant.
FOREIGN=$(awk -F'\t' '{print $2}' "$PIDLOG" | tr ' ' '\n' | grep -v '^$' \
          | grep -v -E 'python3|python' | sort -u | tr '\n' ' ')
if [ -n "$FOREIGN" ]; then
    echo "   *** CONTAMINATED: other KFD processes seen during the run: $FOREIGN"
    echo "   *** power numbers from this capture include another tenant"
else
    echo "   GPU exclusive for the whole run ($(grep -c '' "$PIDLOG") checks)"
fi

echo "   exit $RC after $((t1 - t0)) s"
echo "   PM     $(($(grep -c '' "$PM") - 1)) samples @ ${PM_PERIOD}ms -> $PM"
echo "   trace  $(($(grep -c '' "$TR") - 1)) samples @ ${TRACE_PERIOD}ms -> $TR"
echo "   stdout $(grep -c '' "$OUTF") lines -> $OUTF"
exit "$RC"
