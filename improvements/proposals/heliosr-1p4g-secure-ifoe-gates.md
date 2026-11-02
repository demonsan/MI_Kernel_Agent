# Proposal: Helios R 1P4G secure driver and IFOE verification gates

- **Status:** proposed
- **Date:** 2026-09-15
- **Scope:** `skills/heliosr-1p4g-config/`

## Motivating evidence

The supplied Helios R Reboot Handbook specifies two mutually exclusive driver
load paths:

- unsecure: `sudo modprobe amdgpu gpu_recovery=0 halt_if_hws_hang=1`;
- secure (a08-1, c3-1, c3-2): `sudo modprobe amdgpu gpu_recovery=0 ip_block_mask=0xcff`.

It also requires IFOE module confirmation, AFM device phase ACTIVE, UALink
state observation, ubench06, and optional TDM validation. The supplied IFOE
reference shows `ifoe_cmd`, `ifoe_cfg`, and `ifoe` module entries. The
UALink reference shows repeated accelerator order `3 2 1 0`, lane bitmap
values beginning `ff333...`, and `ready` accel states; exact values depend
on setup and must not be hard-coded as pass criteria.

The previous skill did not force the secure/unsecure choice before driver
loading, did not define secure-specific ddvs exclusion, and did not encode the
full stage-by-stage IFOE/AFM/UALink verification sequence.

## Change

Add an interactive `scripts/heliosr_1p4g_config.sh` helper and revise the
skill to require explicit part selection, stage approval, and checks after each
stage. The helper defaults to dry-run. Secure path skips helper-managed ddvs
write/read. The BPC19 script stays an explicitly approved manual/interactive
step because it uses /dev/tty and may itself execute internal ddvs/AGT actions.

## Expected effect

- Prevent accidental use of the unsecure driver command on secure systems.
- Prevent the helper from issuing or verifying ddvs on secure systems.
- Make IFOE, AFM, UALink, ubench06, and TDM evidence explicit.
- Avoid storing credentials in skills or command history.

## Evaluation

1. Static check: dry-run rejects omitted/invalid part type and prints the
   secure/unsecure branch difference.
2. Static check: secure dry-run contains no helper ddvs write/read operation.
3. Static check: all expected IFOE, AFM, UALink, ubench06, and TDM command
   references are present.
4. Deferred live evaluation: run against an administrator-authorized 1P4G host
   after AFM availability is confirmed; record raw verification outputs.

## Frozen baseline

Pre-change skill: `skills/heliosr-1p4g-config/SKILL.md` at the start of this
proposal. No host is currently authorized for live evaluation.
