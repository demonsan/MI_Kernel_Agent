#!/usr/bin/env bash
# Arm the VMP performance-monitor registers so PMC collection returns real numbers.
#
# Without this, whole counter blocks (the TX_* family among them) read exactly zero no
# matter what the workload does -- indistinguishable from "no traffic" or from an
# unpopulated column. Verified on gfx1250: TX_PERF_SEL_VMW_VCA_REQ_READ was 0 across both
# a direct-copy and a WGP$ path, and became 8454656 once these registers were set.
#
# One register per XCD at VMP_BASE + xcd*XCD_STRIDE, each set to 0x400. The multi-AID
# formula (base + xcd*stride + aid*0x100000) yields the same address set on an 8-XCD /
# 2-AID part, since 4*0x40000 == 0x100000, so the linear sweep covers it.
#
#   ./vmp_setup.sh            # read, write where needed, verify
#   ./vmp_setup.sh --check    # read only, report state, change nothing
#
# Overrides: UMR_BIN, UMR_SRC, UMR_BUILD, GPU_INSTANCE, XCD_COUNT, VMP_BASE, XCD_STRIDE
set -uo pipefail

VMP_BASE="${VMP_BASE:-0x3B120}"
XCD_STRIDE="${XCD_STRIDE:-0x40000}"
XCD_COUNT="${XCD_COUNT:-8}"
EXPECTED=0x400
UMR_REPO="${UMR_REPO:-https://gitlab.freedesktop.org/tomstdenis/umr.git}"
CHECK_ONLY=0
[ "${1:-}" = "--check" ] && CHECK_ONLY=1

# Exit codes are meaningful, because "cannot check" and "not armed" call for different
# responses and callers (pmc_run.sh) distinguish them:
#   0 = all registers armed
#   1 = reachable, but some registers are not armed
#   2 = cannot determine (no sudo, no GPU, no usable umr) -- e.g. running in a container
CANNOT=2
die() { echo "error: $*" >&2; exit "$CANNOT"; }

# VMP registers live on the host. Inside a container this cannot be determined -> exit 2.
if [ -f /.dockerenv ] || [ -f /run/.containerenv ]; then
    echo "vmp_setup: running INSIDE a container. VMP must be checked/armed on the HOST." >&2
    echo "  host$ sudo <skill>/scripts/vmp_setup.sh [--check]" >&2
    exit 2
fi

sudo -n true 2>/dev/null \
    || die "passwordless sudo required (run 'sudo -v'); VMP setup must run on the HOST"

# --- the GPU's DRM instance -------------------------------------------------------
# umr's -i is the card number. Do not assume 0 or 1: on this class of host most
# /sys/class/drm/card* entries have no device id at all, and lib/umr.py in mi_automation
# hardcodes -i 1 while the GPU sat on card0.
find_instance() {
    [ -n "${GPU_INSTANCE:-}" ] && { echo "$GPU_INSTANCE"; return 0; }
    local c n
    for c in /sys/class/drm/card*/device/device; do
        [ -f "$c" ] || continue
        n=$(basename "$(dirname "$(dirname "$c")")")   # cardN
        n=${n#card}
        # An AMD GPU that umr can talk to has an ip_discovery tree.
        [ -d "/sys/class/drm/card${n}/device/ip_discovery" ] || continue
        echo "$n"; return 0
    done
    return 1
}

# --- locate a working umr ---------------------------------------------------------
# "Working" means it recognises this ASIC. A stale build fails with
# "Cannot find asic file [<did>.asic]" on a newer part, and a binary built inside a
# container links that container's libLLVM and cannot run on the host at all.
umr_works() {
    local bin="$1" inst="$2"
    [ -x "$bin" ] || return 1
    local out
    out=$(sudo env LD_LIBRARY_PATH="${UMR_LLVM_LIB:-/opt/rocm/lib/llvm/lib}" \
          "$bin" -i "$inst" -go 0 -vmp -r "$VMP_BASE" 2>&1)
    [ $? -eq 0 ] && grep -qE '^0x[0-9a-fA-F]+' <<<"$out"
}

build_umr() {
    local src="${UMR_SRC:-}" build="${UMR_BUILD:-$HOME/umr-build-host}"
    if [ -z "$src" ]; then
        for cand in "$HOME/mi_automation/tools/umr" "$HOME/umr" "$HOME/umr-build-host/src"; do
            [ -f "$cand/CMakeLists.txt" ] && { src="$cand"; break; }
        done
    fi
    if [ -z "$src" ]; then
        src="$build-src"
        echo "  cloning umr into $src"
        git clone --depth 1 "$UMR_REPO" "$src" >/dev/null 2>&1 \
            || die "no umr source found and clone failed; set UMR_SRC or UMR_BIN"
    fi
    echo "  building from $src (UMR_NO_LLVM: VMP access needs no disassembler)"
    # -DUMR_NO_LLVM sidesteps the LLVM version entirely. umr only wants LLVM for shader
    # disassembly; register read/write does not touch it, and matching whatever LLVM the
    # host happens to have is otherwise a fight.
    cmake -DUMR_NO_LLVM=ON -DUMR_NO_GUI=ON -DUMR_NO_SERVER=ON \
          -DCMAKE_BUILD_TYPE=Release -S "$src" -B "$build" >/dev/null 2>&1 \
        || die "cmake configure failed (need cmake, libdrm-dev, libncurses-dev, libpciaccess-dev)"
    cmake --build "$build" -j"$(nproc)" >/dev/null 2>&1 || die "umr build failed"
    echo "$build/src/app/umr"
}

INSTANCE=$(find_instance) || die "no AMD GPU with an ip_discovery tree under /sys/class/drm"
echo "GPU instance: card$INSTANCE"

UMR=""
for cand in "${UMR_BIN:-}" "$(command -v umr 2>/dev/null)" \
            "$HOME/umr-build-host/src/app/umr" /usr/local/bin/umr /usr/bin/umr; do
    [ -n "$cand" ] || continue
    if umr_works "$cand" "$INSTANCE"; then UMR="$cand"; break; fi
done

if [ -z "$UMR" ]; then
    echo "no working umr found (an existing one may predate this ASIC); building"
    UMR=$(build_umr)
    umr_works "$UMR" "$INSTANCE" || die "freshly built umr still cannot read $VMP_BASE"
fi
echo "umr: $UMR"
echo

rd() { sudo env LD_LIBRARY_PATH="${UMR_LLVM_LIB:-/opt/rocm/lib/llvm/lib}" \
       "$UMR" -i "$INSTANCE" -go 0 -vmp -r "$1" 2>/dev/null | head -1; }
wr() { sudo env LD_LIBRARY_PATH="${UMR_LLVM_LIB:-/opt/rocm/lib/llvm/lib}" \
       "$UMR" -i "$INSTANCE" -go 0 -vmp -w "$1" "$EXPECTED" >/dev/null 2>&1; }

printf '%-6s %-12s %-12s %s\n' XCD ADDRESS VALUE STATE
ok=0; changed=0; failed=0
for i in $(seq 0 $((XCD_COUNT - 1))); do
    addr=$(printf '0x%x' $(( VMP_BASE + i * XCD_STRIDE )))
    val=$(rd "$addr")
    if [ "$(( val ))" = "$(( EXPECTED ))" ] 2>/dev/null; then
        printf '%-6s %-12s %-12s %s\n' "$i" "$addr" "$val" "already set"
        ok=$((ok + 1)); continue
    fi
    if [ "$CHECK_ONLY" = 1 ]; then
        printf '%-6s %-12s %-12s %s\n' "$i" "$addr" "$val" "NOT SET (expected $EXPECTED)"
        failed=$((failed + 1)); continue
    fi
    wr "$addr"
    val=$(rd "$addr")
    if [ "$(( val ))" = "$(( EXPECTED ))" ] 2>/dev/null; then
        printf '%-6s %-12s %-12s %s\n' "$i" "$addr" "$val" "set"
        changed=$((changed + 1))
    else
        printf '%-6s %-12s %-12s %s\n' "$i" "$addr" "$val" "WRITE FAILED"
        failed=$((failed + 1))
    fi
done

echo
if [ "$CHECK_ONLY" = 1 ]; then
    echo "check: $ok/$XCD_COUNT armed, $failed not set"
    [ "$failed" -eq 0 ] || echo "run without --check to set them"
else
    echo "armed: $((ok + changed))/$XCD_COUNT  (already $ok, written $changed, failed $failed)"
fi
[ "$failed" -eq 0 ] || exit 1

echo
echo "This is persistent GPU state and is shared with every other tenant on the part."
