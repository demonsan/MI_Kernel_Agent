# CLAUDE.md — mi-kernel-agent

This is the repo-facing agent instruction file for the `mi-kernel-agent`
repository (kda workflow-repository layout). It describes how to use the
kernel-wiki knowledge skill and the MI450 profiling skills.

**Repository: INTERNAL-ONLY.** Remote `srdc` only
(`srdcws008:git/mi-kernel-agent.git`). Do not add a public remote.

## What this repo is

A kda-style workflow-repository containing:
- **kernel-wiki** — a knowledge skill with 47 internal MI400-family wiki pages
- **Four profiling skills** — PMC, ATT, PM capture, and clock control for MI450/gfx1250

Implementation work happens in a separate task workspace. Skills are linked
into `~/.claude/skills/` for use by coding agents.

## Quick start

```bash
# Link the knowledge skill
python skills/kernel-wiki/scripts/install.py --target ~/.claude/skills/kernel-wiki --dry-run
python skills/kernel-wiki/scripts/install.py --target ~/.claude/skills/kernel-wiki

# Profiling skills are used directly from the repo — they contain bash
# scripts and binaries that run on the target machine.
```

## Key scripts (run from skills/kernel-wiki/)

| Script | Purpose |
|--------|---------|
| `query.py "query" --arch mi400 --json` | Search wiki by architecture |
| `get_page.py <page-id> --json` | Retrieve a specific wiki page |
| `pmc_plan.py "hypothesis" --json` | Plan PMC collection conceptually |
| `capture_check.py --capture <dir> --json` | **Run FIRST** — what can this capture support? |
| `analyze.py --capture <dir> --json` | Analyze only after capture_check clears |
| `validate.py` | Validate corpus, references, arch integrity |
| `build_indices.py` | Rebuild search indices |
| `repo_status.py` | Report page counts, arch breakdown |
| `install.py --target <path>` | Install skill to ~/.claude/skills/ |

## Arch partition

- `wiki/mi400/` — MI400-family (MI450/MI430, gfx1250, CDNA4): 46 pages
- `wiki/common/` — arch-neutral methodology: 1 page (matrix-efficiency-metrics)

Use `--arch mi400` or `--arch common` with `query.py`. Every page carries
an `arch` frontmatter field.

## Event definitions

The canonical counter definition file is:
`skills/mi450-pmc-collect/counters/config.yaml` (SHA-256
`8C40FC64ECB0B2A9709ADAAD696DFCF03E429776F069BAB352501AFDC2D18870`,
1,497,370 bytes, 45,543 lines, gfx1250).

It is NOT necessarily the file loaded at runtime by any given profiler
invocation — unless a capture archives its own `config.yaml`,
programming-verified remains false.

## Profiling skill silent failure modes

- **PMC**: VMP must be pre-armed (check with `vmp_setup.sh --check`).
  Counter definitions are gfx1250-specific — wrong GPU = silent nonsense.
- **ATT**: `--kernel-iteration-range` AND `--kernel-include-regex` are
  mandatory. Without both, rocprofv3 traces everything and produces nothing.
- **PM**: AGT daemon is single-instance. Second invocation blocks forever.
  Idle baseline is mandatory — idle is ~45% of loaded power.
- **Clock control**: The written clock is not the achieved clock.
  Verify with `rocm-smi --showclocks`.

## Hard analysis constraints (from docs/agent-flow.md)

These are NOT style advice. They are guardrails:

- Count ≠ time; instruction share ≠ time share ≠ pipe busy share
- Different passes are not simultaneous; same dispatch index ≠ same execution
- Missing ≠ zero; "defined but not collected" is a distinct third state
- max/max ratios may use different instances
- A name containing "BW" or "Utilization" does not determine the unit
- A local stall counter ≠ an end-to-end bottleneck
- Correlation does not establish causation

## Rules for agents

1. **capture_check.py first** — never compute a metric before checking
   what the capture can support
2. **Refusal is a result** — report what is missing, why, and what would close
   the gap. Do not give a hedge estimate.
3. **No fabrication** — `event_name: null` means unknown. Do not invent.
4. **Confidence on every claim** — `source-reported`, `cross-checked`,
   `inferred`, `experimental`, or `measured` from the wiki page.
5. **Raw data stays in tasks/** — captures, CSVs, per-dispatch values never
   go into wiki pages. `tasks/` is `.gitignore`d.
6. **Internal-only** — do not push anywhere public. Do not install to
   public paths. `install.py` enforces this.

## Test suite

```bash
python -m pytest skills/kernel-wiki/tests/ -q
```
Currently 284 passed, 3 skipped (Windows reparse-point tests).