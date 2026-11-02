# MI350 PMC pass files (generated from `data/mi350_bottleneck_pmc.json`)

`rocprofv3 --kernel-trace -E extra_counters.yaml -i <file> ...` input. One `pmc:` line = one replay. Files carry no comments because the rocprofv3 text parser is not verified to accept them.

Runtime binding: verified on MI355X job 7272, rocprofv3 1.1.0, ROCm 7.2.4 container, run stage0-pmc-calib-20260928 rounds 1-2 (70/70 map counters captured in round 1; SQ_VALU_MFMA_COEXEC_CYCLES and SQ_INSTS_FLAT_FLATSEG in round 2). Scope: that node and toolchain; re-run `rocprofv3 -L` and --check-avail elsewhere.

- `extra_counters.yaml` must be passed with `-E` whenever a pass lists a `*_ACCUM` counter; without it rocprofv3 1.1.0 silently drops the name.
- Run one rocprofv3 session per node; concurrent sessions (even on different GPUs) corrupt counters.
- On another node or toolchain: `rocprofv3 -L > avail.txt` and `python scripts/bottleneck_pmc.py --check-avail avail.txt` first.

| file | passes |
|---|---|
| `compute.txt` | 2 |
| `memory.txt` | 7 |
| `occupancy.txt` | 2 |
| `pipeline.txt` | 3 |
| `triage.txt` | 3 |
| `bottleneck-low-cu-utilization.txt` | 5 |
| `bottleneck-tail-effect.txt` | 4 |
| `bottleneck-memory-bound.txt` | 10 |
| `bottleneck-moe-load-imbalance.txt` | 4 |
| `bottleneck-compute-bound.txt` | 5 |
| `bottleneck-pipeline-stalls.txt` | 7 |
| `bottleneck-register-pressure.txt` | 5 |
| `bottleneck-dtype-emulation.txt` | 5 |
| `extra_counters.yaml` | — (`-E` counter definitions) |
