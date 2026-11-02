#!/usr/bin/env bash
# Helios R 1P4G configuration helper. Default is dry-run.
# Explicit --part secure|unsecure and --stage are required.
set -u
set -o pipefail

PART=""
STAGE=""
MODE="dry-run"
AFM_AGENT=""
AFM_SLOT=""
UBENCH_DIR=""
ROCM_LIB=""

usage() {
  echo "Usage: $0 --part secure|unsecure --stage preflight|driver|bpc19|ifoe|afm|ualink|ubench|tdm [--apply]"
}
step() { printf "\n===== %s =====\n" "$1"; }
ok() { printf "[OK] %s\n" "$*"; }
fail() { printf "[FAIL] %s\n" "$*" >&2; }
plan() { printf "[PLAN] %s\n" "$*"; }
need_apply() { [[ "$MODE" = apply ]] || { fail "dry-run; rerun with --apply after approval"; exit 64; }; }
run() {
  if [[ "$MODE" = apply ]]; then "$@"; else printf "[PLAN]"; printf " %q" "$@"; printf "\n"; fi
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --part) PART="$2"; shift 2 ;;
    --stage) STAGE="$2"; shift 2 ;;
    --apply) MODE="apply"; shift ;;
    --afm-agent) AFM_AGENT="$2"; shift 2 ;;
    --slot) AFM_SLOT="$2"; shift 2 ;;
    --ubench-dir) UBENCH_DIR="$2"; shift 2 ;;
    --rocm-lib) ROCM_LIB="$2"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) fail "unknown argument: $1"; usage; exit 64 ;;
  esac
done
[[ "$PART" = secure || "$PART" = unsecure ]] || { fail "--part secure|unsecure required"; exit 64; }
[[ -n "$STAGE" ]] || { fail "--stage required"; exit 64; }

step "Common preflight ($MODE)"
plan "host=$(hostname -s) part=$PART stage=$STAGE"
if [[ "$MODE" = apply ]]; then sudo -n true || { fail "passwordless sudo required"; exit 77; }; fi

case "$STAGE" in
preflight)
  step "Read-only host evidence"
  run hostname -s
  run uptime
  run dkms status
  run sudo -n cat /sys/kernel/debug/dri/1/amdgpu_firmware_info
  plan "For driver build below 2351230, stop and obtain approved legacy command."
  ;;
driver)
  need_apply
  step "Driver load: explicit part branch"
  if [[ "$PART" = unsecure ]]; then
    run sudo -n modprobe amdgpu gpu_recovery=0 halt_if_hws_hang=1
  else
    run sudo -n modprobe amdgpu gpu_recovery=0 ip_block_mask=0xcff
  fi
  step "Required one-time ROCm enumeration"
  run timeout 60 /opt/rocm/bin/rocm-smi --showproductname
  run test -e /dev/kfd
  run bash -c "n=$(ls /dev/dri/renderD* 2>/dev/null | wc -l); echo renderD=$n; test $n = 8"
  ;;
bpc19)
  step "BKC26.09 interactive BPC19 stage"
  plan "wget http://dcgpuval-storage.amd.com/users/cheechia/MI450/agt/perf_setup_BPC19.sh"
  plan "sudo chmod +x perf_setup_BPC19.sh"
  plan "sudo ./perf_setup_BPC19.sh -enable-csc"
  plan "Choose A at driver prompt: NC / XNACK enabled."
  plan "Use administrator-approved default at voltage prompt."
  if [[ "$PART" = secure ]]; then
    plan "Secure: skip helper ddvs write/readback. Do not infer BPC19 internal behavior."
  else
    plan "Unsecure: sudo /usr/local/bin/ddvs regmi w GFX_ICG_TCP_CTRL2 xcd* 0x2"
    plan "Unsecure: read back GFX_ICG_TCP_CTRL2 on xcd*."
  fi
  plan "sudo cpupower frequency-set -g performance"
  ;;
ifoe)
  need_apply
  step "Load and verify IFOE modules"
  run sudo -n modprobe ifoe
  run sudo -n modprobe ifoe_cfg
  run sudo -n modprobe ifoe_cmd
  run lsmod
  plan "Verify lsmod contains ifoe, ifoe_cfg, ifoe_cmd; sizes/use counts may vary."
  ;;
afm)
  need_apply
  step "AFM device state"
  run sudo -n afmctl show device
  plan "Pass only when configuration phase is ACTIVE."
  if [[ -n "$AFM_AGENT" ]]; then
    [[ -x "$AFM_AGENT" ]] || { fail "AFM agent not executable"; exit 69; }
    if [[ -n "$AFM_SLOT" ]]; then run env LD_LIBRARY_PATH=/opt/rocm/lib "$AFM_AGENT" start node "$AFM_SLOT"; else run "$AFM_AGENT"; fi
    run sudo -n afmctl show device
  else
    plan "No AFM agent started. Supply --afm-agent and optional --slot."
  fi
  ;;
ualink)
  need_apply
  step "UALink raw state"
  run sudo -n sh -c "for f in /sys/class/drm/card*/device/ualink/local_accels /sys/class/drm/card*/device/ualink/setup/local_accels /sys/class/drm/card*/device/ualink/stations/lane_en_bitmap /sys/class/drm/card*/device/ualink/station_lane_en_bitmap /sys/class/drm/card*/device/ualink/accel_state; do [ -e "$f" ] && { echo ---$f; cat "$f"; }; done"
  plan "Reference 3 2 1 0, ff333..., and ready values may vary by IFOE setup; report raw output."
  ;;
ubench)
  need_apply
  [[ -n "$UBENCH_DIR" ]] || { fail "--ubench-dir required"; exit 64; }
  step "ubench06 build and execution"
  if [[ -n "$ROCM_LIB" ]]; then
    run env LD_LIBRARY_PATH="$ROCM_LIB" bash -c "cd $UBENCH_DIR/06_interconnect_bandwidth && ./rebuild.sh && cd build && ./interconnect_bandwidth.exe"
  else
    run bash -c "cd $UBENCH_DIR/06_interconnect_bandwidth && ./rebuild.sh && cd build && ./interconnect_bandwidth.exe"
  fi
  plan "Report raw benchmark output; threshold requires administrator confirmation."
  ;;
tdm)
  step "TDM validation gate"
  plan "Requires separate explicit approval, secret-safe registry authentication, image tag, and expected 1600 GB/s threshold."
  plan "No docker login, pull, or run is performed by this helper."
  ;;
*) fail "unknown stage: $STAGE"; usage; exit 64 ;;
esac

if [[ "$PART" = secure ]]; then plan "Secure rule: helper did not perform ddvs write/readback."; fi
