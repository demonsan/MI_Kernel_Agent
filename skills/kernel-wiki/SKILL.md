---
{
  "name": "kernel-wiki",
  "description": "AMD GPU architecture, PMC diagnostics, and TDM (Tensor Data Mover) kernel performance analysis through structured progressive retrieval with evidence grading. Covers MI400-family GPU IP blocks, memory hierarchy, SIMD execution, profiling counters, and optimization patterns. No hardware execution by default. INTERNAL-ONLY knowledge.",
  "trigger": "User asks about AMD GPU architecture, Performance Monitoring Counters (PMC), Tensor Data Mover (TDM), kernel optimization, microarchitecture analysis, profiling strategy, memory hierarchy, cache behavior, wavefront execution, or related GPU diagnostic topics. Also when the user mentions MI400, MI450, MI430, gfx1250, CDNA4, or specific AMD GPU block names."
}
---

# kernel-wiki

GPU architecture and PMC diagnostics knowledge framework for coding agents.

**INTERNAL-ONLY.** This skill contains internal knowledge about MI400-family
architectures. Do not publish, distribute, or install to public locations.

**Layout**: NVlabs/kda workflow-repository shape
**Version**: v0.2

## Overview

kernel-wiki is a knowledge organization framework specialized for GPU
architecture and PMC diagnostics. It is a **kda-style skill**: link it
into `~/.claude/skills/kernel-wiki/` and use it from a separate task
workspace. Profiling skills (PMC, ATT, PM capture, clock control) are
used directly from this repository.

### What this skill provides

1. **Progressive Retrieval**: `query.py` → `get_page.py` → `pmc_plan.py`
2. **Citations & Evidence**: Every page has a confidence level
3. **No Fabrication**: Counters with unknown rocprof bindings marked `unbound`
4. **Arch Partition**: Pages under `wiki/mi400/` and `wiki/common/` with `--arch` filter
5. **Capture Analysis**: Observability matrix first, metrics second — refusal is a result

## Quick Start

All commands run from the skill root (this directory).

### Search the wiki

```bash
python scripts/query.py "L1 cache bandwidth" --json
python scripts/query.py "divergence" --arch mi400 --json
python scripts/query.py "" --arch common --json --all
```

### Get a specific page

```bash
python scripts/get_page.py mi400-pmc-records
python scripts/get_page.py mi400-pmc-records --follow-sources
```

### Plan PMC collection

```bash
python scripts/pmc_plan.py "L1 hit rate under TDM contention" --json
```

### Analyze a capture

```bash
python scripts/capture_check.py --capture <capture-dir-or-json> --json
python scripts/analyze.py --capture <capture-dir-or-json> --json
```

**Run capture_check.py FIRST.** It produces the observability matrix
without computing any metrics. A refusal is a first-class result —
report what is missing, why, and what would close the gap.

### Validate the corpus

```bash
python scripts/validate.py
```

## Arch Partition

Wiki pages are partitioned by architecture under `wiki/<arch>/`:

| Directory | Content |
|-----------|---------|
| `wiki/mi400/` | MI400-family: MI450, MI430, gfx1250, CDNA4 (46 pages) |
| `wiki/common/` | Arch-neutral methodology: matrix efficiency metrics (1 page) |

Each page carries an `arch` frontmatter field matching its directory.
Use `--arch mi400` or `--arch common` with `query.py`.

## Event Definitions

The canonical counter definition file is:
**`skills/mi450-pmc-collect/counters/config.yaml`**

SHA-256: `8C40FC64ECB0B2A9709ADAAD696DFCF03E429776F069BAB352501AFDC2D18870`
Size: 1,497,370 bytes, 45,543 lines, gfx1250

Every event wiki page quotes the definition verbatim with line numbers.
The definition file IS the authority — wiki pages interpret it; they do
not replace it. It is NOT necessarily the file loaded at runtime by any
given profiler invocation; unless a capture archives its own `config.yaml`,
programming-verified remains false.

## Skill Workflow

1. **Query** the corpus:
   ```bash
   python scripts/query.py "<user's question>" --arch mi400 --limit 5 --json
   ```
2. **Retrieve** the relevant page:
   ```bash
   python scripts/get_page.py <page-id> --json
   ```
3. **Plan** PMC collection if appropriate:
   ```bash
   python scripts/pmc_plan.py "<hypothesis>" --json
   ```
4. **Check** capture before analysis:
   ```bash
   python scripts/capture_check.py --capture <dir> --json
   ```
5. **Analyze** only if check clears:
   ```bash
   python scripts/analyze.py --capture <dir> --rules <dir> --json
   ```
6. **Check confidence**: Always report the confidence level.

## Key Design Constraints

- **Frontmatter is JSON**: Parsed with `json.loads` — no PyYAML
- **Stdlib-only**: Python >=3.10, zero PyPI dependencies
- **No network calls**: Everything is local filesystem
- **Path safety**: All file access gated against traversal/symlink escapes

## Available Scripts

| Script | Purpose |
|--------|---------|
| `scripts/query.py` | Natural-language search with --arch filter |
| `scripts/get_page.py` | Retrieve page by ID or path |
| `scripts/pmc_plan.py` | Conceptual PMC sampling plan |
| `scripts/analyze.py` | Capture analysis: observability matrix first |
| `scripts/capture_check.py` | Validate a capture; show what it can support |
| `scripts/validate.py` | Validate corpus integrity |
| `scripts/build_indices.py` | Build search indices |
| `scripts/repo_status.py` | Report repo health |
| `scripts/install.py` | Install to ~/.claude/skills/ |

## Installation (kda pattern)

```bash
python scripts/install.py --target ~/.claude/skills/kernel-wiki --dry-run
python scripts/install.py --target ~/.claude/skills/kernel-wiki
```

The installer copies ALL skill files and writes a receipt. It refuses
paths that look like public/published locations (`/public/`, `/release/`,
`/published/`, `/open/`).

Profiling skills (`mi450-pmc-collect`, `mi450-att-collect`,
`mi450-clock-control`, `mi450-pm-capture`) are NOT installed — they
contain bash scripts and binaries for the target machine and are used
directly from the repository.

## Remote Policy

**Internal-only.** Remote `srdc` only (`srdcws008:git/mi-kernel-agent.git`).
Do not add a public remote. `tasks/` and bulk capture artifacts are
`.gitignore`d.

## Important Caveats

- **Coverage family ≠ rocprof event**: A counter family may exist in
  documentation without a known rocprof event name or selector.
- **`event_name: null` means unknown**: Do not fabricate event names.
- **Confidence is not benchmark evidence**: See schema for benchmark
  claim requirements.
- **capture_check.py before metrics**: Always check what a capture can
  support before computing anything. Refusals are structured results.