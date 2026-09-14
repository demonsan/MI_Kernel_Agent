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

**Version**: v0.2
**Inspired by**: [mit-han-lab/KernelWiki](https://github.com/mit-han-lab/KernelWiki)
**Layout**: NVlabs/kda workflow-repository shape

## Overview

kernel-wiki is a KernelWiki-like knowledge organization system
specialized for GPU architecture and PMC diagnostics. It is designed
as an **external coding-agent skill** installable via `~/.claude/skills/`.

### What this skill provides

1. **Progressive Retrieval**: `query.py` → `get_page.py` → `pmc_plan.py`
2. **Citations & Evidence**: Every page has a confidence level
3. **No Fabrication**: Counters with unknown rocprof bindings marked `unbound`
4. **Arch Partition**: Pages under `wiki/mi400/` and `wiki/common/` with `--arch` filter
5. **No Hardware Execution by Default**: Knowledge system, not a profiler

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

### Validate the corpus

```bash
python scripts/validate.py
```

## Arch Partition

Wiki pages are partitioned by architecture under `wiki/<arch>/`:

| Directory | Content |
|-----------|---------|
| `wiki/mi400/` | MI400-family: MI450, MI430, gfx1250, CDNA4 |
| `wiki/common/` | Arch-neutral methodology: matrix efficiency metrics |

Each page carries an `arch` frontmatter field. Use `--arch mi400` to
scope queries, plans, and analysis. Future arches get sibling directories.

## Skill Workflow

1. **Query** the corpus:
   ```bash
   python scripts/query.py "<user's question>" --limit 5 --json
   ```
2. **Retrieve** the most relevant page:
   ```bash
   python scripts/get_page.py <page-id>
   ```
3. **Plan** PMC collection if appropriate:
   ```bash
   python scripts/pmc_plan.py "<hypothesis>" --json
   ```
4. **Check confidence**: Always report the confidence level.
5. **Warn on unbound counters**: If `refused_configs: true`, no executable config exists.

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
paths that look like public/published locations.

## Remote Policy

**Internal-only.** Do not add a public remote to this repository.
It contains internal knowledge about MI400-family architectures.
`tasks/` and bulk capture artifacts are `.gitignore`d.

## Important Caveats

- **Coverage family ≠ rocprof event**: A counter family may exist in
  documentation without a known rocprof event name or selector.
- **`event_name: null` means unknown**: Do not fabricate event names.
- **Confidence is not benchmark evidence**: See schema for benchmark claim requirements.
- **This is an agent skill, not an operator plugin**: Filesystem-level integration for coding agents.