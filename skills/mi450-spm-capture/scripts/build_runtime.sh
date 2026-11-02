#!/usr/bin/env bash
# build_runtime.sh — build rocprofiler-sdk (with the vendored aqlprofile that supports gfx1250)
# from ROCm/rocm-systems into $TARGET/runtime.
#
# This is the verified source recipe: the release binaries expose **zero** SPM counters for
# gfx1250, while a develop build exposes 208.  Needs network + a ROCm userspace.
#
# Usage: build_runtime.sh [--target DIR] [--src DIR] [--branch develop] [--jobs N]
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=env.sh
source "$HERE/env.sh"

TARGET="${SPD_RUNTIME}"
SRC="${SPD_SRC:-$HOME/rocm-systems}"
BRANCH="${SPD_BRANCH:-develop}"
JOBS="${SPD_JOBS:-$(nproc)}"
while [ $# -gt 0 ]; do
    case "$1" in
        --target) TARGET="$2"; shift 2 ;;
        --src)    SRC="$2"; shift 2 ;;
        --branch) BRANCH="$2"; shift 2 ;;
        --jobs)   JOBS="$2"; shift 2 ;;
        *) echo "unknown arg $1" >&2; exit 2 ;;
    esac
done

echo "== target: $TARGET"
mkdir -p "$TARGET"

echo "== host deps =="
missing=""
for h in libdw.h sqlite3.h popt.h zlib.h; do
    [ -e "/usr/include/$h" ] || missing="$missing $h"
done
if [ -n "$missing" ]; then
    echo "  missing headers:$missing"
    echo "  install them first (needs root), e.g.:"
    echo "    apt-get install -y libdw-dev libsqlite3-dev libpopt-dev zlib1g-dev python3-dev"
    exit 2
fi
command -v cmake >/dev/null || { echo "cmake missing" >&2; exit 2; }
command -v ninja >/dev/null || { echo "ninja missing" >&2; exit 2; }

echo "== source =="
if [ ! -d "$SRC/projects/rocprofiler-sdk" ]; then
    git clone --filter=blob:none --no-checkout --depth 1 --branch "$BRANCH" \
        https://github.com/ROCm/rocm-systems "$SRC"
    ( cd "$SRC"
      git sparse-checkout init --cone
      git sparse-checkout set projects/rocprofiler-sdk projects/aqlprofile projects/rocprofiler-register
      git sparse-checkout add shared     # REQUIRED: shared/sha256
      git checkout "$BRANCH" )
fi
echo "  HEAD $(git -C "$SRC" rev-parse HEAD)"

echo "== configure =="
cmake -S "$SRC/projects/rocprofiler-sdk" -B "$TARGET/build" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_INSTALL_PREFIX="$TARGET" \
    -DCMAKE_PREFIX_PATH="$SPD_ROCM;/opt/rocm" \
    -DROCPROFILER_BUILD_AQLPROFILE=ON \
    -DROCPROFILER_BUILD_TESTS=OFF \
    -DROCPROFILER_BUILD_SAMPLES=OFF \
    -DROCPROFILER_BUILD_BENCHMARK=OFF | tail -5

echo "== build ($JOBS jobs) =="
ninja -C "$TARGET/build" -j "$JOBS" | tail -3
ninja -C "$TARGET/build" install | tail -3

echo "== verify =="
"$TARGET/bin/rocprofv3" --version 2>&1 | head -3
echo
echo "runtime ready: $TARGET/bin/rocprofv3"
echo "NOTE: the build tree $TARGET/build can be removed to save ~1 GB:"
echo "      rm -rf $TARGET/build"
