#!/usr/bin/env bash
# deps_check.sh — verify the vendored runtime can actually load on THIS machine.
#
# The skill's runtime (rocprofiler-sdk develop build) needs:
#   * its own lib/ + lib/rocprofiler-sdk        (vendored, inside this skill)
#   * a ROCm userspace:  libamd_comgr.so.3, libhsa-runtime64.so.1,
#                        librocprofiler-register.so.0, librocprof-trace-decoder.so.0.2
#   * system:            glibc, libstdc++, libdw, libelf, libdrm, libdrm_amdgpu, libsqlite3, libz
#
# It does NOT need `libhsa-amd-aqlprofile64.so`: aqlprofile is statically linked into the
# vendored librocprofiler-sdk.so (verified: no NEEDED entry, 26 aqlprofile_* symbols defined,
# and LD_DEBUG=files shows no aqlprofile .so opened at runtime).
#
# Exit: 0 all resolved | 2 something missing (prints which ROCm package owns it)
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=env.sh
source "$HERE/env.sh" >/dev/null 2>&1

echo "runtime : $SPD_RUNTIME"
echo "rocm    : ${SPD_ROCM:-<none>}"
echo "path    : $LD_LIBRARY_PATH"
echo

if [ ! -x "$SPD_RUNTIME/bin/rocprofv3" ]; then
    echo "FAIL: rocprofv3 not found in the runtime (run install.sh first)" >&2
    exit 2
fi

targets=(
    "$SPD_RUNTIME/bin/rocprofv3"
    "$SPD_RUNTIME/bin/rocprofv3-avail"
    "$SPD_RUNTIME/lib/librocprofiler-sdk.so.1.5.0"
    "$SPD_RUNTIME/lib/librocprofiler-sdk-rocpd.so.1.5.0"
    "$SPD_RUNTIME/lib/rocprofiler-sdk/librocprofiler-sdk-tool.so.1.5.0"
    "$SPD_RUNTIME/lib/rocprofiler-sdk/librocprofv3-list-avail.so.1.5.0"
)

missing_total=0
declare -A owners=(
    [libamd_comgr.so.3]="ROCm comgr (in the ROCm install / _rocm_sdk_devel)"
    [libhsa-runtime64.so.1]="ROCm HSA runtime (libhsa-runtime64)"
    [librocprofiler-register.so.0]="rocprofiler-register (ROCm)"
    [librocprof-trace-decoder.so.0.2]="rocprof-trace-decoder (ROCm, optional: PC sampling only)"
    [libdw.so.1]="elfutils (apt: libdw1)"
    [libelf.so.1]="elfutils (apt: libelf1)"
    [libdrm.so.2]="libdrm2"
    [libdrm_amdgpu.so.1]="libdrm-amdgpu1"
    [libsqlite3.so.0]="libsqlite3-0"
    [libz.so.1]="zlib1g"
)

for t in "${targets[@]}"; do
    [ -f "$t" ] || continue
    out=$(ldd "$t" 2>/dev/null | grep 'not found')
    if [ -n "$out" ]; then
        echo "--- $(basename "$t")"
        while read -r line; do
            lib=$(echo "$line" | awk '{print $1}' | sed 's/ =>.*//')
            owner=${owners[$lib]:-unknown package}
            echo "    MISSING $lib   <- $owner"
            missing_total=$((missing_total + 1))
        done <<< "$out"
    fi
done

echo
# informational: confirm aqlprofile is NOT needed externally
if readelf -d "$SPD_RUNTIME/lib/librocprofiler-sdk.so.1.5.0" 2>/dev/null | grep -qi aqlprofile; then
    echo "WARNING: librocprofiler-sdk has an external aqlprofile NEEDED entry:" >&2
    readelf -d "$SPD_RUNTIME/lib/librocprofiler-sdk.so.1.5.0" | grep -i aqlprofile >&2
    missing_total=$((missing_total + 1))
else
    syms=$(nm -D "$SPD_RUNTIME/lib/librocprofiler-sdk.so.1.5.0" 2>/dev/null | grep -c ' aqlprofile_')
    echo "aqlprofile: statically linked into librocprofiler-sdk.so ($syms symbols, no external .so needed)"
fi

# data files the toolchain needs (counter database, derived expressions)
for f in "$SPD_RUNTIME/share/rocprofiler-sdk/config.yaml" \
         "$SPD_RUNTIME/share/rocprofiler-sdk/derived_counters.xml" \
         "$SPD_RUNTIME/share/rocprofiler-sdk/basic_counters.xml"; do
    if [ -f "$f" ]; then
        echo "data: $(basename "$f") present ($(stat -c%s "$f") bytes)"
    else
        echo "MISSING data file: $f" >&2
        missing_total=$((missing_total + 1))
    fi
done
echo "metrics path: ${ROCPROFILER_METRICS_PATH:-<unset>}"

# plotting needs matplotlib (only spm_plot.py); warn, do not fail
if python3 -c "import matplotlib" >/dev/null 2>&1; then
    echo "plotting: matplotlib present ($(python3 -c 'import matplotlib; print(matplotlib.__version__)' 2>/dev/null))"
else
    echo "plotting: matplotlib MISSING -> spm_plot.py unavailable; install with: python3 -m pip install matplotlib"
fi

# informational: how many SPM counters does this runtime expose on this GPU?
if command -v rocprofv3-avail >/dev/null 2>&1; then
    n=$(ROCPROFILER_SPM_BETA_ENABLED=ON rocprofv3-avail list --spm 2>/dev/null \
        | grep -oE '\b(GL2C|GL2A|GL1C|GL1A|GLARBC|SQ|SQC|SQG|SPI|CPC|CPF|CHA|CHC|TX)_[A-Z0-9_]+' \
        | sort -u | wc -l)
    echo "SPM counters exposed here: $n  (expect 208 on gfx1250 with this build; 0 with a release build)"
fi

echo
if [ "$missing_total" -gt 0 ]; then
    echo "RESULT: $missing_total unresolved library/libraries — this machine cannot run the vendored runtime."
    echo "        Fix the ROCm userspace (or rebuild: scripts/build_runtime.sh) and re-run."
    exit 2
fi
echo "RESULT: all runtime dependencies resolved."
exit 0
