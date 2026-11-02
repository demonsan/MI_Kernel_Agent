# Replay identity and the ATT-first workflow

This document replaces the earlier, stricter "determinism contract". The requirement is now:

> **The AQL packet the CP decodes must carry the same input.** Window alignment across passes is
> explicitly **not** required, and repeat/window checks are **not** part of the workflow.

## 1. What must be identical (the CP-side input)

For each launch, the command processor receives an AQL packet. The parts a profiler can observe:

| part of the packet | how it is verified here |
|---|---|
| kernel code | `.co` SHA-256 (`aql_identity_check.py --co`), kernel symbol metadata (kernarg segment size, LDS/VGPR/SGPR) |
| dispatch geometry | grid \((x,y,z)\), workgroup \((x,y,z)\), LDS block size, dispatch order/count |
| kernel sequence | the ordered list of dispatch names (filterable with `--kernel-regex`) |
| kernel arguments | **not exposed by rocprofv3** (`rocpd_arg` stays empty, no `--kernel-args`) → the application must prove it (`--verify`, printed checksum, fixed input files) |
| input data | application contract: generate once from a fixed pattern/seed, upload once, reuse the device pointers |

`scripts/aql_identity_check.py` runs the app N times with `--kernel-trace` and compares the
observable signature:

```bash
python3 scripts/aql_identity_check.py \
    --app "./my_app --iters 1 --warmup 0 --flush-mb 192" \
    --runs 2 --kernel-regex opus_gemm --co /path/kernel.co
# verdict: AQL-SIGNATURE IDENTICAL | DIFFER (field-level) | UNKNOWN
```

It states the argument-value limitation in its own output instead of implying the args were compared.

## 2. What is no longer required

Because SPM runs **one counter per pass**, level and request counters inevitably come from separate
passes. The workflow therefore **does not** require:

* window alignment between passes (the SPM sample phase is free-running and not controllable),
* repeatability checks (`spm_repeat_check.py` remains available as an *optional diagnostic*),
* per-sample pairing between counters collected in different passes.

What to do instead, when you want a latency or a rate:

1. **prefer PMC** (`--pmc`): both counters in one dispatch → the ratio is exact and window-free;
2. for an SPM-only shape, read the interval series as **shape**, take the **magnitude** from PMC;
3. `spm_repeat_check.py` is there if someone questions a specific number — it classifies counters as
   `deterministic` / `quantized` / `stable` / `noisy` rather than demanding bit-equality.

## 2.5 Aligning passes without GRBM

`GRBM_ACTIVE_CYCLE` cannot be the alignment reference on this stack: GRBM has `SPM: Not Supported`
in `rocprofv3 -L` and no GRBM name exists in the 208-entry SPM list (PMC-only). `--spm` and
`--kernel-trace` also cannot share one invocation (rc=2).

Use `scripts/spm_align.py` instead: pick an SPM-collectable activity counter as the reference
(`SQ_BUSY_CYCLES`, `GL2C_CYCLE`, `TX_VCA_VCA_BUSY`), detect the active windows, recover the lag by
cross-correlation, and convert window lengths to µs with the per-sample timestamps
(`rocpd_sample.timestamp`). If a PMC GRBM number is available for the same launch, use it only to
calibrate the window length; it is not a sampled trace.

## 3. ATT first, then SPM (default workflow)

For any SPM campaign, capture an **ATT/SQTT trace first**. It gives an independent instruction-level
timeline of the same kernel, so the later SPM interval series can be read against something real
instead of raw sample indices.

```bash
# 1) ATT (delegated to the mi450-att-collect skill: it owns the decoder + decode pitfalls)
bash scripts/att_first.sh \
     --app "./my_app --iters 1 --warmup 0 --flush-mb 192" \
     --kernel opus_gemm \
     --out "$SPD_WORK/att"
# -> raw *.att, decoded ui_output_*/ JSON tree, summary CSVs

# 2) SPM sweep (one counter per pass)
bash scripts/spm_collect.py --app "./my_app --iters 1 --warmup 0 --flush-mb 192" \
     --counters safe --workdir "$SPD_WORK"

# 3) read the SPM series against the ATT timeline by PHASE (startup / steady loop / drain),
#    not by exact timestamps — the two paths have independent windows.
```

Notes:

* ATT does **not** need VMP arming or `ROCPROFILER_METRICS_PATH`; it does need the trace decoder,
  which the ATT skill bundles (`bin/att-decode`, `bin/librocprof-trace-decoder.so`).
* ATT collection and the SPM zero-state are independent: ATT can succeed while SPM reads zero
  (observed on d01-3), which is a useful discriminator when debugging.
* If the ATT skill is absent, `att_first.sh` exits **3** and prints the raw `rocprofv3 --att` command.

## 4. Evidence: both paths on d01-3

| item | result |
|---|---|
| ATT collection (opus_gemm, 1 dispatch) | **OK** — raw `.att`, `ui_output_*` JSON tree, `*-att-decoder-summary.csv` |
| `aql_identity_check` (2 runs, replay_opus) | see `aql_identity.md` in the run workdir |
| PMC exact GL2 latency (same dispatch) | 403.7 cycles read / 296.7 cycles write |
| SPM GL2 series (one counter per pass) | shape only; 125 ns vs 168 ns is the documented window/phase effect, not a second measurement of latency |
