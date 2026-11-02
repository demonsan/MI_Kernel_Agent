# MI450 PMC counter-list files (generated from `data/mi450_bottleneck_pmc.json`)

Input for `mi450-pmc-collect/scripts/pmc_run.sh -c <file>`. One `pmc:` line = one counter group. Files carry no comments because the rocprofv3 text parser is not verified to accept them.

Runtime binding: PARTIALLY MEASURED: selected named raw events and explicit frozen passes were collected on MI450B0/gfx1250/wave32/HIP7.16 in accepted E8/E12/E13; original246 targets245collected/179response/66scoped-zero/MSG1blocked. See wiki/mi400/mi450-pmc-measured-validation.md and stage0_pmc_atlas/design/PMCAB/PMC_VALIDATION_STATUS.md. General units/physicalinstance/selector-registercoordinates and this entire generatedmap/formulapasses are not certified.

- Grouping here is NOT verified. rocprofv3 re-splits groups to fit hardware slots; the real replay count is whatever `-g` reports.
- Three prerequisites fail SILENTLY (counters read 0, or no CSV at all): VMP registers armed, `ROCPROFILER_METRICS_PATH` pointing at the bundled `config.yaml`, and the ROCm SDK on `LD_LIBRARY_PATH`. Validate with `counters/sanity_pmc.txt` first.
- Use `-g` for any multi-process workload: the one-shot form deadlocks in `waitpid()`.
- A counter name absent from the bundled `config.yaml` resolves to nothing and rocprofv3 still exits 0. Always confirm a CSV exists and has rows.

Validation procedure for this map: `VALIDATION_RUNBOOK.md` in this directory.

| file | passes |
|---|---|
| `compute.txt` | 3 |
| `memory.txt` | 25 |
| `multicast.txt` | 4 |
| `occupancy.txt` | 7 |
| `pipeline.txt` | 9 |
| `scalar.txt` | 1 |
| `tdm.txt` | 2 |
| `translation.txt` | 1 |
| `triage.txt` | 3 |
| `bottleneck-low-occupancy.txt` | 7 |
| `bottleneck-tail-effect.txt` | 4 |
| `bottleneck-memory-bound.txt` | 16 |
| `bottleneck-compute-bound.txt` | 6 |
| `bottleneck-pipeline-stalls.txt` | 5 |
| `bottleneck-register-pressure.txt` | 5 |
| `bottleneck-launch-bound.txt` | 6 |
| `bottleneck-lds-conflict.txt` | 11 |
| `bottleneck-tdm-async.txt` | 6 |
| `bottleneck-multicast-cluster.txt` | 7 |
| `bottleneck-translation-tlb.txt` | 4 |
| `bottleneck-scalar-ifetch.txt` | 4 |
