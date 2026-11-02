---
name: heliosr-1p4g-config
description: Guided, administrator-approved Helios R 1P4G post-reboot configuration and validation runbook. Requires an explicit secure/unsecure driver choice before loading amdgpu; secure uses ip_block_mask=0xcff and skips helper-managed ddvs configuration/verification. Covers BKC26.09 interactive setup, legacy VinPCC and WD/WI/MS branches, IFOE, AFM ACTIVE, UALink inspection, ubench06, and optional TDM validation. Ask for each branch choice and require verification after every stage. Never auto-run.
disable-model-invocation: true
---

# Helios R 1P4G configuration

Use only for a confirmed Helios R 1P4G host after the administrator confirms OS boot and stable SSH.

> Every stage is gated: show a command plan, ask approval, run only the approved stage on the named host/BMC, show raw output and pass/fail criteria, then wait for continue/retry/stop. No host is currently authorized.

## Helper script

The companion helper is [scripts/heliosr_1p4g_config.sh](scripts/heliosr_1p4g_config.sh). It defaults to dry-run and requires explicit part type and stage.

~~~bash
S=/absolute/path/to/heliosr-1p4g-config/scripts/heliosr_1p4g_config.sh
$S --part secure --stage preflight
$S --part unsecure --stage driver --apply
$S --part secure --stage ifoe --apply
~~~

It does not automate BPC19 because BPC19 reads directly from /dev/tty.

## Required choice sheet

Ask for and record each item before choosing a branch.

| decision | choices |
|---|---|
| target | host, explicit 1P4G confirmation, OS boot/SSH ready |
| part | secure or unsecure; must be selected before driver load |
| BKC | exact BKC and administrator-selected branch at boundaries |
| legacy extras | BKC26.08.xx or older: VinPCC, WI/WD/MS, IBC Pgood yes/no |
| AFM | no AFM, inband AFM, or another approved access method |
| validation | UALink, ubench06, TDM yes/no |

Do not store BMC, AMC, Docker, or registry credentials in a skill, helper, terminal history, workspace, or transcript. Use an approved secret path only when needed.

# Stage 1 - driver branch and required validation

First record driver and firmware state:

~~~bash
dkms status
sudo cat /sys/kernel/debug/dri/1/amdgpu_firmware_info
~~~

For driver build below 2351230, stop and obtain the administrator-approved legacy command. Never guess it.

Ask secure/unsecure and run only the selected command:

~~~bash
# Unsecure part
sudo modprobe amdgpu gpu_recovery=0 halt_if_hws_hang=1

# Secure part: a08-1, c3-1, c3-2
sudo modprobe amdgpu gpu_recovery=0 ip_block_mask=0xcff
~~~

Verification gate: run exactly one ROCm enumeration, then verify KFD and 8 renderD nodes.

~~~bash
/opt/rocm/bin/rocm-smi || rocm-smi
test -e /dev/kfd
ls /dev/dri/renderD* | wc -l
~~~

Do not automatically repeat rocm-smi after this required verification.

# Stage 2 - BKC platform configuration

Ask the administrator to select the exact BKC branch.

## BKC26.09.xx onward

Run BPC19 in a real interactive terminal after approval:

~~~bash
wget http://dcgpuval-storage.amd.com/users/cheechia/MI450/agt/perf_setup_BPC19.sh
sudo chmod +x perf_setup_BPC19.sh
sudo ./perf_setup_BPC19.sh -enable-csc
~~~

At driver menu choose A: NC / XNACK enabled. At voltage prompt use the administrator-approved default.

After BPC19:

~~~bash
sudo cpupower frequency-set -g performance
~~~

### ddvs rule by part type

- **Unsecure:** after explicit approval, apply and read back:

~~~bash
sudo /usr/local/bin/ddvs regmi w GFX_ICG_TCP_CTRL2 'xcd*' 0x2
sudo /usr/local/bin/ddvs regmi r GFX_ICG_TCP_CTRL2 'xcd*'
~~~

- **Secure:** skip this skill/helper ddvs configuration and verification. Do not infer, modify, or undo any ddvs behavior internal to BPC19. In other words: **Secure: skip helper ddvs write/readback.**

Verification gate: report BPC19 result, CPU governor, part-specific ddvs handling, KFD/renderD count, and MES grep.

## Earlier BKC branches

Use the corresponding legacy branch in heliosr-config only after the administrator selects it. Preserve NUMA/performance-script order and version-specific MGCG choice.

# Stage 3 - legacy 1P4G extras (BKC26.08.xx or older only)

Ask explicitly whether each independent operation is required.

## 3A. VinPCC 1.6x

Requires an approved bmc_smc_connect.py source, BMC address, and secret-safe credentials.

~~~bash
python3 bmc_smc_connect.py --bmc-host BMC_IP --rev RevC --eam-mode multi --operation write --tbp-factor 1.6
python3 bmc_smc_connect.py --bmc-host BMC_IP --rev RevC --eam-mode multi --operation read
~~~

Verification gate: administrator confirms read-back TBP/VinPCC is 1.6.

## 3B. WI/WD/MS = 6/30/26

~~~bash
sudo python3 ./ppa_settings.py write_gfxpcc_settings 7 1 1 26 1 6 30
sudo python3 ./ppa_settings.py write_gl2pcc_settings 7 1 1 26 1 6 30
sudo python3 ./ppa_settings.py read_gfxpcc_settings
sudo python3 ./ppa_settings.py read_gl2pcc_settings
sudo python3 FCLK_dfll_stretch.py change_wd_ms --wait-dec 30 --max-stretch 26 --wait-inc 6
~~~

Verification gate: capture GFX/GL2 readbacks and FCLK output before continuing.

## 3C. IBC Pgood workaround

Ask for BMC access and approved pgood.sh path, then after approval:

~~~bash
ssh root@BMC_IP
sh ./pgood.sh
~~~

# Stage 4 - IFOE, AFM, and UALink

Ask whether this stage is authorized and whether AFM is inband.

## 4A. Load IFOE modules

~~~bash
sudo modprobe ifoe
sudo modprobe ifoe_cfg
sudo modprobe ifoe_cmd
lsmod | grep ifoe
~~~

Verification gate: lsmod must contain module names `ifoe_cmd`, `ifoe_cfg`, and `ifoe`. Reference sizes/use counts can vary; do not require 12288/0, 110592/0, or 65536/2 exactly.

## 4B. AFM agent and device phase

Existing package method:

~~~bash
cd /opt/amd/aifm_agent_pkg
./start_aifm_agent.sh
~~~

Generic method, only with an approved package and supplied slot ID:

~~~bash
export LD_LIBRARY_PATH=/opt/rocm/lib/
./afm_agent.sh start node SLOT_ID
~~~

Then inspect:

~~~bash
sudo afmctl show device
~~~

Verification gate: wait until configuration phase is **ACTIVE**. Do not start UALink or benchmark validation earlier.

## 4C. UALink accelerator state

Use whichever sysfs layout exists. Original layout:

~~~bash
sudo cat /sys/class/drm/card*/device/ualink/local_accels
sudo cat /sys/class/drm/card*/device/ualink/setup/local_accels
sudo cat /sys/class/drm/card*/device/ualink/stations/lane_en_bitmap
sudo cat /sys/class/drm/card*/device/ualink/accel_state
~~~

Newer layout:

~~~bash
sudo cat /sys/class/drm/card*/device/ualink/local_accels
sudo cat /sys/class/drm/card*/device/ualink/station_lane_en_bitmap
sudo cat /sys/class/drm/card*/device/ualink/accel_state
~~~

Reference may show accelerator order 3 2 1 0, lane bitmap ff333fffffffffffff, and ready state. Values vary by IFOE setup; report raw output and have the administrator validate intended topology.

# Stage 5 - optional bandwidth validation

Each benchmark requires separate explicit authorization after AFM/UALink verification.

## 5A. ubench06

~~~bash
cd /home/USERNAME
wget http://dcgpuval-storage.amd.com/users/rexyap/MI450/Script/ubench-20260712.tar.gz
tar -xvzf ubench-20260712.tar.gz
cd ubench-20260712/06_interconnect_bandwidth
./rebuild.sh
cd build
./interconnect_bandwidth.exe
~~~

If needed, request exact approved ROCm workaround before:

~~~bash
export LD_LIBRARY_PATH=/opt/rocm-2382472/lib:$LD_LIBRARY_PATH
./interconnect_bandwidth.exe
~~~

Report raw output; administrator supplies expected threshold.

## 5B. TDM validation

For f01-1, f01-2, b45-1, or b45-2, reference target is approximately 1600 GB/s. Requires separately approved secret-safe registry authentication, image, and execution authorization. Never include a password in this skill/helper/transcript. Report raw throughput and exit status.

# Final report

Report all selected branches, commands actually run, verification evidence, skipped stages, and deviations. A completed setup does not independently mean host HEALTHY; cluster monitoring owns availability classification.
