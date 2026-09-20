# evidence/sft-runs/

SFT extraction intermediate results. Each subdirectory is one extraction
run, containing samples that passed quality gates, dead ends for RL
negatives, rejected samples, and pending samples awaiting OPUS verification.

**Bulk evidence — do not commit.** Record hash, location, and retention
in the run's `collector_meta.json`; keep the artifacts in storage.

## Structure

```
sft-runs/
└── <run_id>/
    ├── sft-collect-status.txt      # dual-model progress report
    └── sft_collected/
        ├── samples/                # positive samples (passed all gates)
        ├── dead_ends/              # RL negatives
        ├── rejected/               # failed quality gates
        ├── pending/                # awaiting OPUS compiler verification
        ├── artifacts/              # OPUS parent/candidate source files
        ├── manifest.jsonl          # append-only index (each entry has SHA256)
        └── collector_meta.json     # run metadata
```

## Producing these

- **Automatic**: online middleware → `process_buffer()` after session end
- **Manual**: `session-collect` → `sft-offline` extraction

See [`skills/sft-online/`](../../skills/sft-online/SKILL.md) and
[`skills/sft-offline/`](../../skills/sft-offline/SKILL.md).

## Consuming these

ETL merge produces final training datasets (run separately):

```bash
python -m sft_collector etl \
  --run-dirs evidence/sft-runs/run-* \
  --output-dir /path/to/final_dataset \
  --model-split
```
