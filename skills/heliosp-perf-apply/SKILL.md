---
name: heliosp-perf-apply
description: Apply the complete approved MI450 heliosp post-reboot configuration: verify DKMS and MES/MEC firmware, load amdgpu with recovery/hang settings, verify ROCm GPU enumeration, persist HSA runtime settings, then apply NUMA, 11 internal performance scripts, and three ddvs TCP/GFX writes. Use only after an explicit administrator instruction names the target heliosp host. Refuse heliosr systems and stop on a MES remove-queue signature unless an administrator explicitly overrides that guard.
disable-model-invocation: true
---

# Apply heliosp MI450 post-reboot configuration

This skill applies the complete approved heliosp post-reboot procedure in two
ordered phases: host setup first, then platform performance configuration. It
runs on a target host only after the administrator explicitly authorizes a named
heliosp machine. It is never an automatic action of the cluster monitor or
watcher.

> Authorization gate: do not run writes merely because a host is reachable or
> monitor-HEALTHY. Require an explicit administrator instruction naming the
> target. Never use this procedure on a heliosr system.

## Scope

This skill owns the complete heliosp post-boot configuration:

1. verify DKMS driver build and MES/MEC firmware information;
2. load amdgpu with the approved recovery and HWS-hang parameters;
3. perform one ROCm enumeration and verify the four-GPU topology;
4. persist the five approved HSA runtime exports;
5. disable automatic NUMA balancing;
6. run 11 approved internal performance scripts; and
7. write three approved ddvs regmi register values on xcd*.

Do not apply the sequence to heliosr. Do not add driver flags, URLs, scripts,
or register values not explicitly documented below.

## Mandatory preflight

Connect only after the OS has finished booting. Before host setup, run:

~~~bash
hostname -s
sudo -n true
dkms status
command -v curl python3 ddvs
~~~

Proceed only when the hostname begins heliosp-, ctheliosp-, or ct-heliosp-,
and passwordless sudo works. The KFD/render-node checks happen after the driver
is loaded in Phase A.

### MES safety guard

A host already reporting a MES remove-queue event is not safe for this write
sequence. On d07-2, the observed hang path was:

~~~text
mes_v12_1_submit_pkt_and_poll_completion
mes_v12_1_remove_hw_queue
remove_queue_mes_on_reset_option
~~~

It left the machine pingable but SSH extremely slow. Stop and report this
condition unless the administrator explicitly tells you to override the guard.

## Apply in this exact order

### Phase A — host setup

~~~bash
# 1. Record installed DKMS state and the MES/MEC FW view
dkms status
sudo cat /sys/kernel/debug/dri/1/amdgpu_firmware_info || true

# 2. Driver build rule
# For amdgpu build >= 2351230, use the standard command below.
# For a lower build, STOP and use the corresponding command from:
# https://amd.atlassian.net/wiki/spaces/AMDGPU/pages/1498351269

# 3. Load the driver with approved recovery / hang settings
sudo modprobe amdgpu gpu_recovery=0 halt_if_hws_hang=1

# 4. Functional driver verification; perform this required enumeration once
/opt/rocm/bin/rocm-smi || rocm-smi
ls -l /dev/kfd
ls /dev/dri/renderD* | wc -l       # required: 8 (4 GPUs)

# 5. Persist HSA runtime configuration for new login shells
sudo tee /etc/profile.d/amdgpu-hsa.sh >/dev/null <<'EOF'
export HSA_ENABLE_SDMA=1
export HSA_USE_SVM=1
export HSA_XNACK=1
export LOADER_ENABLE_TRAMPOLINE=1
export AMD_COMGR_HOTSWAP_ENTRY_TRAMPOLINES=0
EOF
~~~

The driver-build threshold refers to the numeric build embedded in DKMS output.
For example, amdgpu/7.1.1-2389086.el9 has build 2389086 and uses the standard
modprobe command. Do not force the standard command for an older build without
explicit instruction.

### Phase B — platform performance configuration

~~~bash
# 6. Disable automatic NUMA balancing
sudo sh -c 'echo 0 > /proc/sys/kernel/numa_balancing'

# 7. Check MES guard immediately before the stateful perf writes
sudo dmesg | grep -Eia 'MES.*remove.?queue' || true

# 8. UMC / HBM / latency platform settings
curl -fsSL http://dcgpuval-storage.amd.com/users/jelui/mi45x_scripts/set_dram_settings.py | sudo python3
curl -fsSL http://dcgpuval-storage.amd.com/users/kstraube/set_tdc_limits_mi450.py | sudo python3
curl -fsSL http://dcgpuval-storage.amd.com/users/jelui/mi45x_scripts/disable_gcea_link_mgr.py | sudo python3
curl -fsSL http://dcgpuval-storage.amd.com/users/jelui/mi45x_scripts/set_cp_hpd_enable_offload_check.py | sudo python3
curl -fsSL http://dcgpuval-storage.amd.com/users/muku/MI450x_ScaleUp_PerfScripts/MI450_disTxIdle_may13.py | sudo python3
curl -fsSL http://dcgpuval-storage.amd.com/users/harnsing_pharaoh/kll_optimization/kll_optimization_mi450.py | sudo python3
curl -fsSL http://dcgpuval-storage.amd.com/users/tifyeung/debug_scripts/MI450_DF_DisSDPdis.py | sudo python3
curl -fsSL http://dcgpuval-storage.amd.com/users/jelui/mi45x_scripts/disable_mgcg_override.py | sudo python3
curl -fsSL http://dcgpuval-storage.amd.com/users/abalam/MI45X/scripts/df_mi450_sec_lvl.py | sudo python3
curl -sSL http://dcgpuval-storage.amd.com/users/muku/MI450x_ScaleUp_PerfScripts/ifoe_moderationTO.py | sudo python3 - 20
curl -sSL http://dcgpuval-storage.amd.com/users/tifyeung/debug_scripts/df_ucakecomp_dis.py | sudo python3

# 9. Quote xcd* so ddvs, not the shell, consumes it
sudo ddvs regmi write TCP_RQID_HASH_CNTL.WAVE_ID_LEFT_MASK 'xcd*' 0x0
sudo ddvs regmi write TCP_RQID_HASH_CNTL.SIMD_ID_MASK 'xcd*' 0x0
sudo ddvs regmi write GFX_ICG_TCP_CTRL2 'xcd*' 0x2
~~~

Do not replace internal URLs, reorder these scripts, or invent alternate
register values without a new administrator instruction.

## Purpose of each item

| action | purpose |
|---|---|
| NUMA balancing = 0 | remove automatic NUMA-balancing interference |
| set_dram_settings.py | UMC settings and all-bank-refresh behavior |
| set_tdc_limits_mi450.py | HBM rail TDC limits; FWDEV-194594 and FWDEV-194592 |
| disable_gcea_link_mgr.py | HBM unloaded-latency tuning |
| set_cp_hpd_enable_offload_check.py | kernel-launch latency tuning |
| MI450_disTxIdle_may13.py | TxIdle disable for kernel-launch latency |
| kll_optimization_mi450.py | KLL chicken-bit configuration |
| MI450_DF_DisSDPdis.py | 50 us issue fix |
| disable_mgcg_override.py | enable GFX MGCG |
| df_mi450_sec_lvl.py | Stream Write and OAI BW GEMM tuning |
| ifoe_moderationTO.py with arg 20 | RCCL tuning |
| df_ucakecomp_dis.py | UCAKE compression support |
| three ddvs writes | TCP request-ID hashing and GFX ICG configuration |

## Post-apply verification

Phase A requires exactly one ROCm enumeration to validate the newly loaded
driver and four-GPU topology. Do not add repeated rocm-smi calls after that
required check unless the administrator separately requests functional GPU
validation. After all writes, validate:

~~~bash
test -e /dev/kfd && echo KFD-present
ls /dev/dri/renderD* | wc -l          # required: 8
cat /proc/sys/kernel/numa_balancing   # required: 0
cat /etc/profile.d/amdgpu-hsa.sh
sudo dmesg | grep -Eia 'MES.*remove.?queue' || true
~~~

Report, per named host:

- DKMS full version and parsed build, MES/MEC FW output, and modprobe result;
- first ROCm enumeration result, KFD state, and render-node count;
- HSA profile persistence result;
- MES guard result immediately before perf writes;
- success or failure of every curl/Python command and every ddvs write;
- numa_balancing post-value; and
- any newly observed MES signature.

Successful scripts do not independently prove a host is healthy. The persistent
cluster monitor owns health classification.
