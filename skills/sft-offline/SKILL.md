---
name: sft-offline
description: Extract SFT training data from saved agent session trajectories for dual-model training (Coder + Agent). Use after session-collect has copied logs, or against any directory of .jsonl trajectory files. Loads on demand; not a default skill.
---

# Skill: Offline SFT Data Extraction

Extract SFT training data from saved agent trajectories, for two models:
- **Coder** — `opus_kernel` samples (per GPU architecture gfx950/gfx942)
- **Agent** — `analysis_trajectory` + `concept_snapshot` samples

This is batch processing of historical trajectories: read logs, reconstruct
file state and context, extract three sample types.

## When to use

After `session-collect` has copied session logs to
`evidence/session-logs/<checkpoint>/`, or against any directory of `.jsonl`
trajectory files. Also processes `online_buffer_*.jsonl` files produced by
the online middleware.

**Do not load this by default.** Load it when a batch extraction is needed.

## Prerequisites

```bash
# Confirm sft_collector is importable
python -c "from sft_collector.offline.offline_agent import OfflineAgent; print('OK')"

# Check trajectory files
ls <trajectory_dir>/*.jsonl | wc -l

# Check OPUS compiler (optional — without it, OPUS samples go to pending/)
opus-compile --version 2>/dev/null && echo "compiler OK" || echo "compiler unavailable"
```

## Three sample types

### Coder model data

**OPUS Kernel (opus_kernel)** — primary:
- Reconstruct shadow copy from file read/write events, generate parent-to-candidate diff
- GPU architecture (gfx950/gfx942) auto-detected from harness config or ISA content
- Includes tool usage trajectory: read/write source, compiler invocation, test runs, profiler output
- **Must pass independent verify**: compile + correctness test in isolated workspace
- No compiler = sample goes to `pending/`, no downgrade

**Concept Snapshot (concept_snapshot)** — cross-training (small amount):
- Help Coder understand GPU architecture knowledge

### Agent model data

**Analysis Trajectory (analysis_trajectory)** — primary:
- Extract golden path from segments split by `present()` events
- Golden Path Engine's 5 heuristic rules classify golden vs dead end
- Golden steps become SFT positives (multi-turn messages format)
- Dead ends become RL negatives (saved to `dead_ends/`)

**Concept Snapshot (concept_snapshot)** — primary:
- Auto-extract concept frameworks from reasoning blocks
- Paragraphs with 2+ independent concept definitions
- Exclude paragraphs with unlabeled precise values (hex, bit positions)
- Auto-infer corresponding user question

**OPUS Kernel (opus_kernel)** — cross-training (small amount):
- Help Agent understand code context

## Usage

Dual-model mode (recommended):
```bash
python -m sft_collector offline \
  --trajectory-dir ../evidence/session-logs/<checkpoint>/ \
  --run-dir ../evidence/sft-runs/<run_id> \
  --preset dual-model \
  --workspace-dir <workspace_dir>
```

Custom targets:
```bash
python -m sft_collector offline \
  --trajectory-dir <trajectory_dir> \
  --run-dir ../evidence/sft-runs/<run_id> \
  --preset dual-model \
  --cap-opus-gfx950 500 --cap-opus-gfx942 500 \
  --cap-analysis 200 --cap-concept 400
```

Quick test (skip OPUS verify):
```bash
python -m sft_collector offline \
  --trajectory-dir <trajectory_dir> \
  --run-dir ../evidence/sft-runs/<run_id> \
  --preset dual-model \
  --skip-verify -v
```

## Checking results

```bash
# Dual-model collection progress
cat ../evidence/sft-runs/<run_id>/sft-collect-status.txt

# Sample counts
echo "=== Samples ===" && ls ../evidence/sft-runs/<run_id>/sft_collected/samples/ | wc -l
echo "=== Dead Ends ===" && ls ../evidence/sft-runs/<run_id>/sft_collected/dead_ends/ | wc -l
echo "=== Pending ===" && ls ../evidence/sft-runs/<run_id>/sft_collected/pending/ | wc -l
```

## Verify pending samples

When OPUS compiler becomes available:
```bash
python -m sft_collector verify \
  --run-dir ../evidence/sft-runs/<run_id> \
  --workspace-dir <workspace_dir>
```

## ETL merge (multiple runs)

Run separately, output anywhere:
```bash
python -m sft_collector etl \
  --run-dirs ../evidence/sft-runs/run-* \
  --output-dir /path/to/final_dataset \
  --model-split
```

## Quality gates

| Gate | Rule |
|------|------|
| Common | reasoning >= 100 chars, output >= 200 chars |
| analysis_trajectory | golden path >= 2 tool calls, deliverable non-empty |
| opus_kernel | independent verify pass, contract complete, parent_source non-empty, cheating checks pass |
| concept_snapshot | >= 2 independent concepts, no unlabeled precise values, text similarity < 0.8 |

## Constraints

1. **Direction causality**: `direction_created_at` must precede agent's first action
2. **Error-recovery parent**: parent_source points to failed version, not original
3. **Five task types**: cannot be reclassified after the fact; read from Orchestrator config
4. **Independent verify hard gate**: no compiler = no positive sample, only pending
5. **GPU architecture auto-detection**: Coder model quota counts per gfx950/gfx942

## Code location

```
training/sft_collector/
├── core/           # Shared (schema, context, golden path, verify, quota, writer)
├── offline/        # Offline pipeline (trajectory parser, state reconstructor, offline agent)
├── online/         # Online pipeline (event interceptor, buffer-only middleware)
├── etl/            # Post-processing (merge, dedup, split, model-split output)
└── cli.py          # CLI entry point
```
