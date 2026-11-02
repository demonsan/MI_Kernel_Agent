#!/usr/bin/env bash
# env.sh â€” portable environment detection for the mi450-spm-capture skill.
#
# Source this file; it exports everything the other scripts need and never assumes a
# particular machine layout:
#   SPD_HOME      payload root (parent of this scripts/ dir)
#   SPD_RUNTIME   vendored rocprofiler-sdk runtime (bin/, lib/)
#   SPD_ROCM      ROCm userspace used to satisfy the runtime's ABI
#   SPD_COUNTERS  counter list directory
#   SPD_WORK      default scratch dir (not /tmp)
#
# Everything can be overridden by an environment variable of the same name.

# Resolve the payload root from THIS file, following symlinks, so the skill works from any
# directory it is unpacked into (and is not affected by the caller's CWD).
_spd_src="${BASH_SOURCE[0]}"
if command -v readlink >/dev/null 2>&1; then
    _spd_real=$(readlink -f "$_spd_src" 2>/dev/null) && [ -n "$_spd_real" ] && _spd_src="$_spd_real"
fi
SPD_HOME="${SPD_HOME:-$(cd "$(dirname "$_spd_src")/.." && pwd)}"
SPD_RUNTIME="${SPD_RUNTIME:-$SPD_HOME/runtime}"
SPD_COUNTERS="${SPD_COUNTERS:-$SPD_HOME/counters}"
SPD_WORK="${SPD_WORK:-$HOME/spm-capture-work}"

# ---------------------------------------------------------------- ROCm userspace
# The vendored rocprofiler-sdk needs a ROCm userspace with a compatible HSA runtime.
# On ROCm container images the real devel tree is the pip wheel tree; on plain hosts it
# is /opt/rocm.  We accept the first candidate that has lib/cmake or bin/rocprofv3.
spd_find_rocm() {
    if [ -n "${SPD_ROCM:-}" ] && [ -d "$SPD_ROCM" ]; then echo "$SPD_ROCM"; return 0; fi
    local c pat
    # ROCm python wheel trees first: they carry comgr / hsa-runtime64 / rocprofiler-register /
    # rocprof-trace-decoder for the matching ROCm version, whatever the python version is.
    for pat in /usr/local/lib/python3*/dist-packages/_rocm_sdk_devel \
               /usr/lib/python3*/dist-packages/_rocm_sdk_devel \
               /opt/conda/lib/python3*/site-packages/_rocm_sdk_devel \
               "$HOME"/.local/lib/python3*/site-packages/_rocm_sdk_devel; do
        # shellcheck disable=SC2086
        for c in $pat; do [ -d "$c" ] && { echo "$c"; return 0; }; done
    done
    # then a classic ROCm installation
    for c in "${ROCM_PATH:-}" "${ROCM_HOME:-}" /opt/rocm; do
        [ -n "$c" ] && [ -d "$c" ] && { echo "$c"; return 0; }
    done
    return 1
}

spd_activate() {
    SPD_ROCM="${SPD_ROCM:-$(spd_find_rocm)}"
    if [ -z "$SPD_ROCM" ]; then
        echo "env.sh: no ROCm userspace found (set SPD_ROCM)" >&2
        return 1
    fi
    export SPD_ROCM

    # profiler runtime first, then ROCm
    if [ -d "$SPD_RUNTIME/bin" ]; then
        export PATH="$SPD_RUNTIME/bin:$PATH"
        export LD_LIBRARY_PATH="$SPD_RUNTIME/lib:${LD_LIBRARY_PATH:-}"
    fi
    # extra ROCm wheel trees (core/libraries) can hold runtime libs as well
    _spd_extra=""
    for _d in "$(dirname "$SPD_ROCM")/_rocm_sdk_core/lib" \
              "$(dirname "$SPD_ROCM")/_rocm_sdk_libraries/lib"; do
        [ -d "$_d" ] && _spd_extra="$_spd_extra:$_d"
    done
    export LD_LIBRARY_PATH="$LD_LIBRARY_PATH:$SPD_ROCM/lib$_spd_extra:/opt/rocm/lib"
    # the toolchain locates its counter database via ROCPROFILER_METRICS_PATH; the compiled-in
    # fallback points at the build prefix, so always set it explicitly (relocatable install)
    if [ -f "$SPD_RUNTIME/share/rocprofiler-sdk/config.yaml" ]; then
        case ":${ROCPROFILER_METRICS_PATH:-}:" in
            *":$SPD_RUNTIME/share/rocprofiler-sdk:"*) : ;;
            *) export ROCPROFILER_METRICS_PATH="$SPD_RUNTIME/share/rocprofiler-sdk${ROCPROFILER_METRICS_PATH:+:$ROCPROFILER_METRICS_PATH}" ;;
        esac
        # python bindings (rocpd / roctx) that ship with the runtime
        for _py in "$SPD_RUNTIME"/lib/python3*/site-packages; do
            [ -d "$_py" ] && export PYTHONPATH="$_py${PYTHONPATH:+:$PYTHONPATH}"
        done
    fi
    export ROCPROFILER_SPM_BETA_ENABLED=ON
    # some images need this for the strict gfx1250 target id to be accepted
    export HSA_DISABLE_GFX12_STRICT="${HSA_DISABLE_GFX12_STRICT:-0}"
    mkdir -p "$SPD_WORK"
}

# ---------------------------------------------------------------- GPU identity
# Prints: "<gfx_target_version> <asic_rev> <did>"   (asic_rev: 0 = A0, 1 = B0)
spd_gpu_identity() {
    local p gfx cap did="?"
    for p in /sys/class/drm/card*/device/device; do
        [ -f "$p" ] || continue
        [ -d "$(dirname "$p")/ip_discovery" ] || continue
        did=$(cat "$p" 2>/dev/null)
        break
    done
    for p in /sys/devices/virtual/kfd/kfd/topology/nodes/*/properties; do
        gfx=$(awk '/^gfx_target_version/{print $2}' "$p" 2>/dev/null)
        [ "${gfx:-0}" = "0" ] && continue
        cap=$(awk '/^capability /{print $2}' "$p" 2>/dev/null)
        echo "$gfx $(( (cap >> 22) & 0xf )) $did"
        return 0
    done
    echo "0 -1 $did"
}

# DRM card number umr needs (the one with an ip_discovery tree)
spd_gpu_instance() {
    local c n
    for c in /sys/class/drm/card*/device/device; do
        [ -f "$c" ] || continue
        n=$(basename "$(dirname "$(dirname "$c")")")
        n=${n#card}
        [ -d "/sys/class/drm/card${n}/device/ip_discovery" ] || continue
        echo "$n"
        return 0
    done
    return 1
}

spd_require_tools() {
    local missing=0 t
    for t in "$@"; do
        command -v "$t" >/dev/null 2>&1 || { echo "missing tool: $t" >&2; missing=1; }
    done
    return $missing
}

# human readable summary (never fails)
spd_env_summary() {
    echo "SPD_HOME    = $SPD_HOME"
    echo "SPD_RUNTIME = $SPD_RUNTIME"
    echo "SPD_ROCM    = ${SPD_ROCM:-<none>}"
    echo "SPD_WORK    = $SPD_WORK"
    echo "rocprofv3   = $(command -v rocprofv3 || echo '<missing>')"
    echo "gpu         = $(spd_gpu_identity)"
    echo "container   = ${SPD_CONTAINER:-<none>}"
}

if [ "${SPD_NO_ACTIVATE:-0}" != "1" ]; then
    spd_activate || true
fi

