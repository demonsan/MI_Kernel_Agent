# Prompt Templates

Starter prompt templates for coding agents using kernel-wiki and the
MI450 profiling skills.

## Basic flow

See [basic-flow.md](basic-flow.md) for the standard optimization workflow prompt.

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