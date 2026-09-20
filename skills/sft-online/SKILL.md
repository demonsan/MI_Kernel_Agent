---
name: sft-online
description: Attach a buffer-only middleware to the agent harness that records session events in real-time for SFT extraction. Zero overhead during the agent loop; all processing deferred to session end. Use when runs should automatically produce SFT data without manual session-collect + sft-offline steps.
---

# Skill: Online SFT Data Collection (Buffer-Only Middleware)

Mount a middleware on the kernel agent loop that records events to an
in-memory buffer. The agent is completely unaware — no tool call quota,
token budget, or attention is consumed.

Recorded data is ultimately used to train two models:
- **Coder** — OPUS kernel writing (gfx950/gfx942 separately)
- **Agent** — analysis reasoning + concept understanding

**Key principle: online only records, it does not process.**

All heavy processing (golden path, concept extraction, quality gates,
independent verify, disk writes) is deferred to after the agent loop ends.

## When to use

When you want SFT data collection to happen automatically after each agent
run, without manual `session-collect` + `sft-offline` steps.

**This is the automated alternative to the manual path.** Both produce the
same output in `evidence/sft-runs/`.

## Architecture

```
Agent Loop (runs normally, unaware)
  ├── tool calls, reasoning, present(), file writes
  │
  │  [event stream]
  ▼
SFT Collector Middleware (buffer-only)
  ├── Event Interceptor → routes events (try/except wrapped)
  └── Memory buffer → list.append(), nothing else
        │
        │  [session ends]
        ▼
  online_buffer_<timestamp>.jsonl  ← best-effort dump
        │
        │  [explicit call after agent loop]
        ▼
  Offline Pipeline (golden path / quality gate / verify / write)
  → counts against dual-model quota
```

## Safety guarantees

| Guarantee | Implementation |
|-----------|---------------|
| Does not block agent loop | All callbacks only do `list.append`, microsecond-level |
| Exceptions do not propagate | Interceptor + middleware each handler has independent `try/except` |
| Memory is bounded | Tool output/reasoning <= 50KB; source files <= 512KB; total events <= 100,000 |
| No data transformation | No JSON parsing, no time parsing, no core module calls |
| Flush does not affect continuation | session_end flush is best-effort, failure silently ignored |
| Does not call verify | Compilation/testing/benchmarking all deferred to `process_buffer()` |
| Thread-safe | `threading.Lock` protects buffer access and flush |

## Integration via cordis.patch.yml

The simplest integration is a post-session hook in `cordis.patch.yml`
(placed at the repository root):

```yaml
hooks:
  post-session:
    command: >-
      python -m sft_collector offline
      --trajectory-dir ${DSH_SESSION_LOG_DIR}
      --run-dir ./evidence/sft-runs/${DSH_RUN_ID:-auto-$(date +%s)}
      --preset dual-model
      --skip-verify
```

This tells the harness to run the offline pipeline automatically after
each session ends.

## Programmatic integration

```python
from sft_collector.online.middleware import SFTCollectorMiddleware

config = {
    "run_id": "online-run-001",
    "collection_mode": "direction_conditioned",
    "workspace_dir": "/path/to/workspace",
    "contract": {
        "operator": "flash_attention_fwd",
        "language": "opus",
        "language_version": "0.1.0",
        "backend_version": "rocm-6.2",
    },
    "architecture": {
        "target_gpu": "gfx950",   # important: determines Coder per-arch quota
        "gpu_sku": "MI355X",
    },
}

middleware = SFTCollectorMiddleware(
    run_dir="./evidence/sft-runs/online-run-001",
    config=config,
)
middleware.attach(harness)

# ========================================
# Agent loop runs normally — middleware only buffers
# ========================================
harness.run()

# Agent loop finished — now do heavy processing
result = middleware.process_buffer(skip_verify=False)
print(result)
# {"analysis": 5, "opus": 3, "concept": 2, "dead_end": 1, "rejected": 0}
```

## Event recording rules

| Event | Buffer record | Truncation |
|-------|--------------|------------|
| `tool_call(*)` | name + arguments | args string values <= 50KB |
| `tool_result(*)` | content | <= 50KB |
| `reasoning(*)` | text | <= 50KB |
| `inbox(*)` | sender + text | <= 50KB |
| `file_read(*.opus)` | path + content | <= 512KB |
| `file_write(*.opus)` | path + content | <= 512KB |
| `present(*)` | deliverable | <= 50KB |
| `session_start` | config | — |
| `session_end` | — | — |

All events carry a `timestamp` field (`time.time()` float).

## Relationship with offline pipeline

Online middleware output is a JSONL file compatible with the offline
pipeline's input. They are producer-consumer:

```
Online Middleware  →  online_buffer_*.jsonl  →  Offline Pipeline  →  samples/
                                                    ↓
                                              dual-model quota
                                              (coder: per-arch, agent: per-type)
```

| Dimension | Online Middleware | Offline Pipeline |
|-----------|------------------|------------------|
| When | During agent loop | After agent loop |
| What | Pure buffer (list.append) | Full processing (golden path, verify, ...) |
| Resource | Microsecond CPU + bounded memory | Can use full CPU/GPU |
| Failure impact | Zero — exceptions swallowed | Only affects data collection |
| Output | `online_buffer_*.jsonl` | `samples/`, `dead_ends/`, `rejected/` |

## Verifying integration

```bash
# After agent loop, check buffer file
ls evidence/sft-runs/<run_id>/sft_collected/online_buffer_*.jsonl

# Event count
wc -l evidence/sft-runs/<run_id>/sft_collected/online_buffer_*.jsonl

# Collection progress (after process_buffer)
cat evidence/sft-runs/<run_id>/sft-collect-status.txt
```

## Code location

```
training/sft_collector/
├── online/
│   ├── event_interceptor.py   # Event interception routing (all try/except)
│   └── middleware.py           # Buffer-only middleware + thread-safe flush
├── core/                       # Shared components (called only at process_buffer time)
├── offline/                    # Processing pipeline
├── etl/                        # Post-processing (supports --model-split)
└── cli.py
```
