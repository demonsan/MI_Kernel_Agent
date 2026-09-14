# kernel-wiki

> GPU Architecture & PMC Diagnostics Knowledge Framework | v0.2
> Layout: NVlabs/kda workflow-repository shape
>
> **INTERNAL-ONLY.** Working tree contains internal MI400-family knowledge.
> Do not push anywhere public.
> (Internal remote at `srdcws008:git/mi-kernel-agent.git`)

## Overview

kernel-wiki is a knowledge organization framework for GPU architecture
and PMC (Performance Monitoring Counter) diagnostics. It is a **kda-style
workflow repository**: the knowledge skill links into `~/.claude/skills/`,
and implementation work (profiling, analysis, captures) happens in a
separate task workspace. Profiling skills (PMC, ATT, PM, clock control)
are used directly from this repository — they contain bash scripts and
binaries that run on the target MI450/gfx1250 machine.

### Features

- **Progressive Retrieval**: `query.py` → `get_page.py` → `pmc_plan.py`
- **Evidence Grading**: source-reported, cross-checked, inferred, experimental, measured
- **Refusal over Fabrication**: Unbound counters explicitly marked `unbound`
- **Arch Partition**: Pages under `wiki/mi400/` and `wiki/common/` with `--arch` filter
- **Stdlib-only Python**: Python >=3.10, zero PyPI dependencies

## Quick Start

```bash
# Search
python scripts/query.py "L1 cache bandwidth" --json

# Scoped by architecture
python scripts/query.py "divergence" --arch mi400 --json

# View a page
python scripts/get_page.py mi400-pmc-records

# PMC diagnostic planning
python scripts/pmc_plan.py "L1 hit rate analysis" --json

# Validate corpus
python scripts/validate.py

# Install as kda skill
python scripts/install.py --target ~/.claude/skills/kernel-wiki --dry-run
```

## Repository Layout (kda-style)

```
├── AGENTS.md, CLAUDE.md   ← agent instructions
├── README.md, LICENSE
├── docs/                  ← workflow docs
├── prompts/               ← starter prompt templates
├── skills/
│   ├── kernel-wiki/       ← THE knowledge skill (47 pages)
│   │   ├── SKILL.md
│   │   ├── lib/           (wiki_core.py, analyzer/)
│   │   ├── scripts/       (query.py, get_page.py, ...)
│   │   ├── wiki/mi400/    ← MI400-family pages (46)
│   │   ├── wiki/common/   ← arch-neutral methodology (1)
│   │   ├── data/          (manifest.json, pmc.json)
│   │   ├── queries/       (by-ip.md, by-symptom.md, ...)
│   │   ├── rules/         (analyzer rule pack)
│   │   ├── references/    (schema.md, analyzer contracts)
│   │   └── tests/
│   ├── mi450-pmc-collect/ ← PMC counter collection
│   ├── mi450-att-collect/ ← ATT/SQTT instruction trace
│   ├── mi450-clock-control/ ← Clock/voltage control via AGT
│   └── mi450-pm-capture/  ← PM telemetry capture
```

## Arch Partition

| Directory | Content | Pages |
|-----------|---------|-------|
| `skills/kernel-wiki/wiki/mi400/` | MI450/MI430, gfx1250, CDNA4 | 46 |
| `skills/kernel-wiki/wiki/common/` | Arch-neutral methodology | 1 |

The one common page is `matrix-efficiency-metrics` — matrix computation
efficiency methodology with no arch-specific constants, selectors, or
block names. All other pages carry MI400-specific hardware details.

Use `--arch mi400` or `--arch common` with `query.py`. Future arches
(MI500, etc.) get sibling `wiki/<arch>/` directories.

## Important Caveats

- **Coverage family ≠ rocprof event**: Documentation counters may not bind to rocprof events
- **`event_name: null` means unknown**: Do not fabricate event names
- **Confidence ≠ benchmark evidence**: `measured` requires explicit benchmark fields
- **Agent skill, not operator plugin**: Filesystem-level integration only

## Remote Policy

**Internal-only.** `srdcws008:git/mi-kernel-agent.git`.
Do not add a public remote. Do not push anywhere public.
This repository contains internal MI400-family knowledge.

## License

MIT License. See [LICENSE](LICENSE).