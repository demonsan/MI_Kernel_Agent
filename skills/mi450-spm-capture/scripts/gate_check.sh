#!/usr/bin/env bash
# gate_check.sh â€” Gate G0 for any MI450 SPM/PMC campaign.
#
# Refuses to declare the environment usable until all of the following hold:
#   1. GPU identity is readable (gfx target + ASIC revision from sysfs, not from rocminfo)
#   2. the profiler runtime answers (`rocprofv3 --version`)
#   3. VMP is armed on every XCD (8/8)                    -> vmp_setup.sh --check
#   4. a one-counter SPM pass produces NON-ZERO samples
#
# Exit codes:  0 ok | 2 environment broken | 3 SPM zero-state (needs GPU reset)
#
# Usage: gate_check.sh [--workdir DIR] [--app "CMD"] [--skip-spm]
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=env.sh
source "$HERE/env.sh"

WORKDIR="${SPD_WORK}/gate"
APP_CMD=""
SKIP_SPM=0
ALLOW_UNVERIFIED_VMP="${ALLOW_UNVERIFIED_VMP:-0}"
while [ $# -gt 0 ]; do
    case "$1" in
        --workdir)   WORKDIR="$2"; shift 2 ;;
        --app)       APP_CMD="$2"; shift 2 ;;
        --skip-spm)  SKIP_SPM=1; shift ;;
        --allow-unverified-vmp) ALLOW_UNVERIFIED_VMP=1; shift ;;
        *) echo "unknown arg: $1" >&2; exit 2 ;;
    esac
done

echo "=== G0.1 GPU identity (sysfs, authoritative) ==="
read -r GFX ASICREV DID <<<"$(spd_gpu_identity)"
echo "  gfx_target_version=$GFX  asic_rev=$ASICREV  did=$DID"
if [ "$GFX" != "120500" ]; then
    echo "  WARNING: not gfx1250 (MI450). This skill's counter lists target gfx1250."
fi
case "$ASICREV" in
    0) echo "  stepping: A0 â€” compile kernels for gfx1250-strict" ;;
    1) echo "  stepping: B0 â€” compile kernels for gfx1250" ;;
    *) echo "  stepping: unknown ($ASICREV) â€” do not trust A0/B0 assumptions" ;;
esac

echo
echo "=== G0.2 profiler runtime ==="
spd_env_summary
if ! command -v rocprofv3 >/dev/null 2>&1; then
    echo "  FAIL: rocprofv3 not found. Run install.sh first." >&2
    exit 2
fi
rocprofv3 --version 2>&1 | head -3

echo
echo "=== G0.3 VMP armed on all XCDs ==="
vmp_ok=0
if [ -x "$HERE/vmp_setup.sh" ]; then
    vmp_out=$("$HERE/vmp_setup.sh" --check 2>&1); vmp_rc=$?
    printf "%s\n" "$vmp_out" | tail -4
    [ "$vmp_rc" -eq 0 ] && vmp_ok=1
    case "$vmp_rc" in
        1) VMP_REASON="VMP is NOT armed (registers readable)" ;;
        2) VMP_REASON="cannot determine from here (container / no umr / no sudo) â€” check on the HOST" ;;
        *) VMP_REASON="vmp check failed (rc=$vmp_rc)" ;;
    esac
else
    VMP_REASON="vmp_setup.sh missing"
fi
if [ "$vmp_ok" -ne 1 ]; then
    case "${SPD_VMP_STATE:-unknown}" in
        armed)
            echo "  VMP unverified here ($VMP_REASON); trusting SPD_VMP_STATE=armed (attested on the host)." ;;
        *)
            if [ "${ALLOW_UNVERIFIED_VMP:-0}" = "1" ]; then
                echo "  WARNING: VMP unverified ($VMP_REASON) and --allow-unverified-vmp given." >&2
                echo "  Any TX_*/GL2 result may be a false zero." >&2
            else
                echo "  FAIL: VMP not verified: $VMP_REASON" >&2
                echo "  Without VMP the whole TX_* family and much of GL2/TX reads 0 silently." >&2
                echo "  On the HOST:  sudo $HERE/vmp_setup.sh --check   (arm with: sudo $HERE/vmp_setup.sh)" >&2
                echo "  Then re-run with SPD_VMP_STATE=armed, or pass --allow-unverified-vmp to override." >&2
                exit 2
            fi ;;
    esac
else
    echo "  VMP: 8/8 armed"
fi

[ "$SKIP_SPM" = "1" ] && { echo; echo "=== G0.4 skipped (--skip-spm) ==="; exit 0; }

echo
echo "=== G0.4 SPM sanity pass (one counter must be non-zero) ==="
if [ -z "$APP_CMD" ]; then
    echo "  no --app given: running the built-in memory-stream sanity workload"
    APP_CMD="$HERE/sanity_app"
fi

mkdir -p "$WORKDIR"
SANITY_COUNTER="${SPD_SANITY_COUNTER:-GL2C_EA_RDREQ}"
# the SPM capture must be exactly one counter: reject whitespace/commas here, before the GPU is touched
case "$SANITY_COUNTER" in
    *[[:space:],]*)
        echo "  FAIL: SPD_SANITY_COUNTER='$SANITY_COUNTER' is not a single counter name" >&2
        exit 2 ;;
esac
CMD=(rocprofv3 --spm-beta-enabled --spm "$SANITY_COUNTER"
     --spm-sample-interval 300 --spm-sample-interval-unit refclk_cycles
     --output-format rocpd -o "$WORKDIR/sanity" -- $APP_CMD)
echo "  $ ${CMD[*]}"
ulimit -n 65536 2>/dev/null || true
timeout -s KILL "${SPD_PASS_TIMEOUT:-120}" "${CMD[@]}" >"$WORKDIR/sanity.log" 2>&1
rc=$?
echo "  rc=$rc"

python3 - "$WORKDIR" <<'PY'
import glob, sqlite3, sys
d = sys.argv[1]
dbs = glob.glob(d + "/sanity_results.db")
if not dbs:
    print("  FAIL: no rocpd DB written"); raise SystemExit(3)
con = sqlite3.connect(dbs[0]); cur = con.cursor()
t = [r[0] for r in cur.execute("select name from sqlite_master where type='table'")]
ev = [x for x in t if x.startswith("rocpd_pmc_event")][0]
n, nz, mx = cur.execute(
    "select count(*), sum(case when value!=0 then 1 else 0 end), coalesce(max(value),0) "
    "from %s" % ev).fetchone()
print("  rows=%s non-zero=%s max=%s" % (n, nz, mx))
if not nz:
    print("  FAIL: SPM produced only zeros  -> GPU is in the SPM zero-state.")
    print("  A container restart does NOT clear it. See docs/RECOVERY.md (GPU reset / node reboot).")
    raise SystemExit(3)
print("  G0 PASS")
PY
rc=$?
if [ "$rc" -eq 3 ]; then exit 3; fi
if [ "$rc" -ne 0 ]; then exit 2; fi
exit 0

