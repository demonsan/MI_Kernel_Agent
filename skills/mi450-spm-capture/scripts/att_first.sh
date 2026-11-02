#!/usr/bin/env bash
# att_first.sh — default first step when using SPM: capture an ATT/SQTT trace of the kernel,
# so the later SPM interval series has a rough, independent timeline to be read against.
#
# This is a thin delegator: the ATT collection + decode logic lives in the mi450-att-collect
# skill (it owns the bundled trace decoder and the two-step collect/decode pitfalls). This
# script only locates it, fixes exec bits, and runs it for the same app command line.
#
# Usage
#   att_first.sh --app "./my_app --iters 1" --kernel opus_gemm [--out DIR] [--skill DIR]
#
# Exit: 0 trace captured+decoded | 2 bad usage | 3 ATT skill not found (prints fallback)
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=env.sh
source "$HERE/env.sh" >/dev/null 2>&1

APP=""
KERNEL=""
OUT="${SPD_WORK}/att"
ATT_SKILL="${MI450_ATT_SKILL:-}"
while [ $# -gt 0 ]; do
    case "$1" in
        --app)    APP="$2"; shift 2 ;;
        --kernel) KERNEL="$2"; shift 2 ;;
        --out)    OUT="$2"; shift 2 ;;
        --skill)  ATT_SKILL="$2"; shift 2 ;;
        *) echo "unknown arg: $1" >&2; exit 2 ;;
    esac
done
[ -n "$APP" ] || { echo "need --app" >&2; exit 2; }
[ -n "$KERNEL" ] || { echo "need --kernel (symbol or regex fragment)" >&2; exit 2; }

# ---------------------------------------------------------------- locate the ATT skill
if [ -z "$ATT_SKILL" ]; then
    for cand in "$SPD_HOME/../mi450-att-collect" \
                "$HOME/.agents/skills/mi450-att-collect" \
                "$HOME/.cursor/skills/mi450-att-collect" \
                "$HOME/.claude/skills/mi450-att-collect"; do
        [ -f "$cand/scripts/att_run.sh" ] && { ATT_SKILL="$cand"; break; }
    done
fi

if [ -z "$ATT_SKILL" ] || [ ! -f "$ATT_SKILL/scripts/att_run.sh" ]; then
    echo "att_first: mi450-att-collect skill not found (set MI450_ATT_SKILL=/path/to/skill)." >&2
    echo "  Fallback (needs the trace decoder on LD_LIBRARY_PATH):" >&2
    echo "    rocprofv3 --att --att-consecutive-kernels 1 --kernel-include-regex '$KERNEL' \\" >&2
    echo "              --kernel-iteration-range 0 --output-format rocpd -o $OUT/raw -- $APP" >&2
    echo "  then decode the .att with att-decode <librocprof-trace-decoder.so> <*.att>" >&2
    exit 3
fi

mkdir -p "$OUT"

# exec bits do not survive archives
chmod +x "$ATT_SKILL/scripts/att_run.sh" "$ATT_SKILL/bin/att-decode" 2>/dev/null || true

echo "att_first: skill = $ATT_SKILL"
echo "att_first: out   = $OUT"
echo "att_first: app   = $APP"
# shellcheck disable=SC2086
bash "$ATT_SKILL/scripts/att_run.sh" -o "$OUT" -k "$KERNEL" -- $APP
rc=$?

echo
if [ "$rc" -eq 0 ]; then
    echo "att_first: ATT captured. Files for correlating with SPM:"
    find "$OUT" -maxdepth 3 \( -name '*.att' -o -name 'ui_output_*' -o -name '*summary*.csv' \) 2>/dev/null | head -8
    echo
    echo "Use it as a ROUGH timeline reference only: the ATT wave timeline and the SPM interval"
    echo "series are independent measurement paths with different windows. Correlate by phase"
    echo "(start / main loop / drain), not by exact timestamps."
else
    echo "att_first: ATT collection failed (rc=$rc). SPM can still run; note the missing reference." >&2
fi
exit "$rc"
