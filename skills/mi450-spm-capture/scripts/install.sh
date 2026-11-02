#!/usr/bin/env bash
# install.sh â€” deploy the mi450-spm-capture payload into a working directory.
#
# Typical use (on the machine that will run the profiler â€” host or container):
#   ./install.sh                                   # -> $HOME/.local/share/mi450-spm-capture
#   bash install.sh                                 # -> $HOME/.local/share/mi450-spm-capture
#   bash install.sh --target /any/writable/dir      # explicit location
#   bash install.sh --runtime-from /path/to/develop/install   # reuse an existing build
#   ./install.sh --build                           # build the runtime from source (slow)
#
# The payload is self-contained: scripts/, counters/, runtime/ (rocprofiler-sdk bin+lib),
# plus a compiled sanity workload for the gate check.
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HOME_DIR="$(cd "$HERE/.." && pwd)"
TARGET="${SPD_INSTALL_TARGET:-${HOME}/.local/share/mi450-spm-capture}"
RUNTIME_FROM=""
DO_BUILD=0
DO_SANITY=1
while [ $# -gt 0 ]; do
    case "$1" in
        --target)        TARGET="$2"; shift 2 ;;
        --runtime-from)  RUNTIME_FROM="$2"; shift 2 ;;
        --build)         DO_BUILD=1; shift ;;
        --no-sanity-app) DO_SANITY=0; shift ;;
        *) echo "unknown arg: $1" >&2; exit 2 ;;
    esac
done

echo "== payload source: $HOME_DIR"
echo "== target        : $TARGET"
mkdir -p "$TARGET"/{scripts,counters,docs,runtime}
cp -a "$HOME_DIR/scripts/." "$TARGET/scripts/"
cp -a "$HOME_DIR/counters/." "$TARGET/counters/"
[ -d "$HOME_DIR/docs" ] && cp -a "$HOME_DIR/docs/." "$TARGET/docs/"
chmod +x "$TARGET"/scripts/*.sh "$TARGET"/scripts/*.py 2>/dev/null
# safety net: strip CRLF / BOM that can sneak in when the payload crosses filesystems
for f in "$TARGET"/scripts/*.sh "$TARGET"/scripts/*.py "$TARGET"/counters/*.txt "$TARGET"/counters/*.yaml; do
    [ -f "$f" ] || continue
    sed -i '1s/^\xEF\xBB\xBF//' "$f" 2>/dev/null || true
    sed -i 's/\r$//' "$f" 2>/dev/null || true
done

# ---------------------------------------------------------------- runtime
if [ -n "$RUNTIME_FROM" ]; then
    echo "== runtime: copying from $RUNTIME_FROM"
    mkdir -p "$TARGET/runtime"
    cp -a "$RUNTIME_FROM/bin" "$RUNTIME_FROM/lib" "$TARGET/runtime/" 2>/dev/null
    for d in libexec share include; do
        [ -d "$RUNTIME_FROM/$d" ] && cp -a "$RUNTIME_FROM/$d" "$TARGET/runtime/"
    done
    chmod +x "$TARGET"/runtime/bin/* 2>/dev/null
elif [ -x "$TARGET/runtime/bin/rocprofv3" ]; then
    echo "== runtime: already present"
elif [ -f "$HOME_DIR/scripts/vendor/spm_runtime.tar.gz" ] || [ -f "$HOME_DIR/runtime/spm_runtime.tgz" ]; then
    TGZ="$HOME_DIR/scripts/vendor/spm_runtime.tar.gz"
    [ -f "$TGZ" ] || TGZ="$HOME_DIR/runtime/spm_runtime.tgz"
    echo "== runtime: unpacking vendored tarball ($TGZ)"
    mkdir -p "$TARGET/runtime"
    tar xzf "$TGZ" -C "$TARGET/runtime"
    chmod +x "$TARGET"/runtime/bin/* 2>/dev/null
    [ -x "$TARGET/runtime/bin/rocprofv3" ] && echo "   ok: $TARGET/runtime/bin/rocprofv3" \
        || echo "   WARNING: tarball did not yield bin/rocprofv3"
elif [ "$DO_BUILD" = "1" ]; then
    echo "== runtime: building from source (this takes a while)"
    SPD_RUNTIME="$TARGET/runtime" bash "$TARGET/scripts/build_runtime.sh" --target "$TARGET/runtime"
else
    echo "== runtime: NOT present."
    echo "   Provide one of:"
    echo "     --runtime-from <existing develop install>"
    echo "     --build"
    echo "   (a release ROCm's rocprofv3 exposes 0 SPM counters for gfx1250, so the vendored"
    echo "    develop build matters)"
fi

# ---------------------------------------------------------------- sanity workload
if [ "$DO_SANITY" = "1" ] && [ -f "$TARGET/scripts/sanity_app.cpp" ]; then
    SPD_NO_ACTIVATE=0
    # shellcheck source=env.sh
    source "$TARGET/scripts/env.sh" >/dev/null 2>&1
    HIPCC=""
    for c in "$SPD_ROCM/bin/hipcc" /opt/rocm/bin/hipcc; do
        [ -x "$c" ] && { HIPCC="$c"; break; }
    done
    if [ -n "$HIPCC" ]; then
        ( cd "$TARGET/scripts" && \
          HIP_PATH="$SPD_ROCM" ROCM_PATH="$SPD_ROCM" "$HIPCC" -O2 sanity_app.cpp -o sanity_app \
          >/dev/null 2>&1 ) && echo "== sanity_app compiled: $TARGET/scripts/sanity_app" \
          || echo "== WARNING: sanity_app compile failed (gate needs --app then)"
    else
        echo "== WARNING: hipcc not found; compile sanity_app manually or pass --app to gate_check.sh"
    fi
fi

echo
echo "== dependency audit =="
bash "$TARGET/scripts/deps_check.sh" 2>&1 | tail -6
echo
echo "== done. next steps =="
echo "  source $TARGET/scripts/env.sh"
echo "  $TARGET/scripts/gate_check.sh                    # G0: identity + VMP + SPM sanity"
echo "  $TARGET/scripts/spm_collect.py --app \"<your app>\" --counters safe --workdir \$SPD_WORK"
echo "  $TARGET/scripts/spm_derive.py --dir \$SPD_WORK --metric GL2C_EARdLatency --interval 300 --out lat.csv"
echo "  $TARGET/scripts/spm_plot.py --csv lat.csv --out lat.png"

