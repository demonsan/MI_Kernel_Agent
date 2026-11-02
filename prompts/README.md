# Prompt Templates

Starter prompt templates for coding agents using kernel-wiki and the
MI450 profiling skills.

## Basic flow

See [basic-flow.md](basic-flow.md) for the standard optimization workflow prompt.

## Multi-role team vs single main loop (trial)

| Prompt | Shape |
|---|---|
| [kernel-team-launch.md](kernel-team-launch.md) / [kernel-team-launch-short.md](kernel-team-launch-short.md) | persistent roles (Lead, Planner, Architect, Implementor, Evidence Owner, …) on a DSH Agent Team |
| [kernel-loop-single.md](kernel-loop-single.md) | **trial (2026-10-28):** one main loop with kernel-wiki-first design, a fresh verifier subagent for the hidden gate and timing, disposable workers; marker `MI-SINGLE-LOOP` ([proposal](../improvements/proposals/fold-roles-into-main-loop.md)) |

For DSH, `kernel-wiki`, `rocprof-report` and `mi355-profiling` are linked
into `~/.agents/skills/` so every session can load them with the `skill` tool.

## Skill linking

Install skills into `~/.claude/skills/` (kda pattern):

```bash
python skills/kernel-wiki/scripts/install.py --dry-run
python skills/kernel-wiki/scripts/install.py

# Profiling skills are not installed — they contain bash scripts and
# binaries that run on the target machine. Reference them by path:
# skills/mi450-pmc-collect/
# skills/mi450-att-collect/
# skills/mi450-clock-control/
# skills/mi450-pm-capture/
```