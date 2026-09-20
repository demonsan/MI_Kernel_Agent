# SFT Data Collection for Dual-Model Kernel Agent Training

From agent session trajectories, extract SFT data for two Qwen3-30B-A3B
(MoE, 3B active params) models:
- **Coder** — OPUS kernel code writing, per GPU architecture (gfx950/gfx942)
- **Agent** — analysis reasoning + concept understanding

Core idea: distill high-quality trajectories from a strong model into
lightweight specialists for kernel optimization.

## Two models, what they learn

### Coder — OPUS kernel writing + tool output interpretation

**Code writing (opus_kernel)**:
- Write correct, high-performance OPUS kernels given a contract (operator,
  dtype, layout) and hardware constraints (gfx950/MI355X, gfx942/MI308)
- Understand parent-to-candidate iterative optimization
- Five task types: cold start, profile guided, direction conditioned,
  error recovery, regression balance
- Code must pass independent compilation and correctness verification

**Tool output interpretation** (tool calling is handled by harness skills;
the model learns to interpret output):
- Compile errors (opus-compile stderr) — locate and fix code issues
- Correctness test failures (opus-test output) — analyze mismatch and adjust
- Profiler data (rocprof counters) — identify bottlenecks and guide optimization

**Cross-training data**:
- Small amount of concept_snapshot for GPU architecture knowledge

### Agent — analysis reasoning + concept understanding

**Analysis reasoning (analysis_trajectory)**:
- Read ISA docs, profile data, baselines and make correct judgments
- Know which tools to invoke (read/grep/rocprof) and in what order
- Distinguish effective exploration from dead ends (golden path vs dead end)
- Produce quality analysis deliverables

**Concept understanding (concept_snapshot)**:
- GPU architecture knowledge (cache hierarchy, MFMA instructions, LDS,
  occupancy, etc.)
- Teach concepts not facts — MoE 3B active params has limited capacity,
  teach principles and frameworks

**Cross-training data**:
- Small amount of opus_kernel for code context

## Data targets

| Model | Type | GPU Arch | Target |
|-------|------|----------|--------|
| Coder | `opus_kernel` | gfx950 | 1000 |
| Coder | `opus_kernel` | gfx942 | 1000 |
| Coder | `concept_snapshot` (cross) | — | 50 |
| Agent | `analysis_trajectory` | — | 500 |
| Agent | `concept_snapshot` | — | 800 |
| Agent | `opus_kernel` (cross) | — | 30 |
| **Total** | | | **3380** |

## Two collection paths

| Path | When | How |
|------|------|-----|
| **Online** (automatic) | During agent loop | Middleware buffers events, `process_buffer()` after session ends |
| **Offline** (manual/batch) | After runs complete | `session-collect` copies logs, then `sft_collector offline` extracts |

Skills: [`skills/sft-online/`](../skills/sft-online/SKILL.md),
[`skills/sft-offline/`](../skills/sft-offline/SKILL.md).

## Data output

Intermediate extraction results land in `evidence/sft-runs/`:

```
evidence/sft-runs/<run_id>/
├── sft-collect-status.txt
└── sft_collected/
    ├── samples/
    ├── dead_ends/
    ├── rejected/
    ├── pending/
    ├── artifacts/
    ├── manifest.jsonl
    └── collector_meta.json
```

Final training datasets are produced by ETL merge, **run separately**
(e.g., on a training server):

```bash
python -m sft_collector etl \
  --run-dirs evidence/sft-runs/run-* \
  --output-dir /path/to/final_dataset \
  --model-split
```

## Quick start

```bash
# Offline: extract from collected session logs
python -m sft_collector offline \
  --trajectory-dir ../evidence/session-logs/<checkpoint>/ \
  --run-dir ../evidence/sft-runs/run-001 \
  --preset dual-model \
  --skip-verify

# Check progress
cat ../evidence/sft-runs/run-001/sft-collect-status.txt

# Verify pending samples (needs OPUS compiler + GPU)
python -m sft_collector verify \
  --run-dir ../evidence/sft-runs/run-001 \
  --workspace-dir /path/to/opus/workspace
```

## Code structure

```
training/sft_collector/
├── core/           # Shared (schema, context, golden path, verify, quota, writer)
├── offline/        # Offline pipeline (trajectory parser, state reconstructor, offline agent)
├── online/         # Online pipeline (event interceptor, buffer-only middleware)
├── etl/            # Post-processing (merge, dedup, split, model-split output)
└── cli.py          # CLI entry point
```
