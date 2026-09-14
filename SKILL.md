---
{
  "name": "mi-kernel-wiki",
  "description": "AMD GPU architecture, PMC diagnostics, and TDM (Tensor Data Mover) kernel performance analysis through structured progressive retrieval with evidence grading. Covers GPU IP blocks, memory hierarchy, SIMD execution, profiling counters, and optimization patterns. No hardware execution by default — query, retrieve, analyze, plan. Exact command examples from skill root.",
  "trigger": "User asks about AMD GPU architecture, Performance Monitoring Counters (PMC), Tensor Data Mover (TDM), kernel optimization, microarchitecture analysis, profiling strategy, memory hierarchy, cache behavior, wavefront execution, or related GPU diagnostic topics."
}
---

# mi-kernel-wiki

GPU architecture and PMC diagnostics knowledge framework for coding agents.

**Version**: v0.1  
**Inspired by**: [mit-han-lab/KernelWiki](https://github.com/mit-han-lab/KernelWiki) organizational concept  
**License**: MIT  
**Project**: [MI_Kernel_Agent](https://github.com/demonsan/MI_Kernel_Agent.git)

## Overview

mi-kernel-wiki is a KernelWiki-like knowledge organization system
specialized for GPU architecture and PMC diagnostics. It is designed
as an **external coding-agent skill** installable into aiter/ROCm
environments.

### What this skill provides

1. **Progressive Retrieval**: Start with `query.py` for broad topics,
   narrow with `get_page.py` for specific pages, `pmc_plan.py` for
   diagnostic planning.
2. **Citations & Evidence**: Every page has a confidence level
   (`source-reported`, `cross-checked`, `inferred`, `experimental`,
   `measured`). Source references are tracked.
3. **No Fabrication**: Counters and events with unknown rocprof
   bindings are explicitly marked `unbound`; `pmc_plan.py` **refuses**
   to generate executable rocprof configs from unbound coverage families.
4. **No Hardware Execution by Default**: This is a knowledge system,
   not a profiler.

## Quick Start

All commands run from the skill root (this directory).

### Search the wiki

```bash
python scripts/query.py "L1 cache bandwidth" --json
python scripts/query.py "" --type counter --json
python scripts/query.py "divergence" --ip DEMO-IP
```

### Get a specific page

```bash
python scripts/get_page.py demo-pmc-basics
python scripts/get_page.py demo-pmc-basics --follow-sources
```

### Plan PMC collection

```bash
python scripts/pmc_plan.py "L1 hit rate under TDM contention" --json
```

### Analyze a capture (observability matrix first)

```bash
# what can this capture support? (no metrics computed)
python scripts/capture_check.py --capture <capture-dir-or-json> --json

# full analysis: verdicts, then only licensed metrics; refusals are results
python scripts/analyze.py --capture <capture-dir-or-json> --json

# with a private rule pack (explicit opt-in, like --include-private)
python scripts/analyze.py --capture <dir> --rules /path/to/rules --json
```

The analyzer runs the observability matrix BEFORE any metric. A refused
computation produces a structured refusal (what is observable, what is
missing and of which kind, what would close it, explicit no-conclusion) —
never a hedged estimate and never a silent omission. Default scope is the
public demo rule pack (synthetic DEMO-IP); private rule packs require an
explicit `--rules` path.

### Validate the corpus

```bash
python scripts/validate.py
```

## Skill Workflow

When a user asks about GPU architecture or PMC diagnostics:

1. **Query** the corpus for relevant pages:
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

4. **Check confidence**: Always report the confidence level of
   information. `source-reported` = from vendor docs, `measured` =
   actually benchmarked. Never claim `measured` confidence without
   explicit `env`, `dtype`, `shape`, `metric`, `value`, `source`.

5. **Warn on unbound counters**: If `pmc_plan.py` returns
   `"refused_configs": true`, tell the user that no executable
   rocprof configuration can be produced from the current data.

## Public vs. Private Knowledge

This repository is **internal-only**. It holds two bodies of knowledge
side by side in a single working tree:

| | Location | Contents |
|---|---|---|
| Public demo | `wiki/`, `data/`, `queries/`, `data/analyzer_rules/demo/` | synthetic DEMO-IP data, safe to install into aiter |
| Private knowledge | `knowledge-private/` | real internal knowledge: `wiki/`, `rules/`, `data/`, `queries/`, `sources/` |

All DEMO-IP identifiers, capacities, PMC blocks, and event names in the
public corpus are fabricated for demonstration.

### The opt-in boundary

Co-location is safe because the boundary is enforced in code, not by
directory separation:

- `knowledge-private/` is a **reserved private area**
  (`lib/wiki_core.PRIVATE_AREA_NAMES`). Everything under it is private
  content by path.
- **Default scope is public-only.** `query.py`, `get_page.py`,
  `validate.py`, `build_indices.py` and `repo_status.py` return and emit
  zero private pages unless you opt in.
- **Opt-in is explicit**: `--include-private` for the wiki CLIs, an
  explicit `--rules PATH` for private analyzer rule packs. There is no
  implicit mode.
- **Discovery is not access.** The in-repo pack is auto-discovered, so
  `--include-private` works with no environment variable set. Merely
  setting `MI_KERNEL_KB_ROOT` never pulls private content into a result.
- `scripts/install.py` **denies** the private area three times over
  (static allowlist check, per-entry check, source-path check), so it can
  never be copied into aiter.

```bash
# public-only (default) — zero private pages
python scripts/query.py "cache bandwidth" --json

# explicit opt-in — in-repo pack, no env var needed
python scripts/query.py "cache bandwidth" --include-private --json

# explicit opt-in against a pack elsewhere (still supported)
export MI_KERNEL_KB_ROOT=/path/to/other/pack
python scripts/query.py "..." --include-private
```

Private results are marked `[PRIVATE]` and carry their source locators.

### Private root resolution order

`--private-root PATH` → `MI_KERNEL_KB_ROOT` → in-repo
`knowledge-private/`. All three require `--include-private`.

### What is and is not version-controlled

Committed: `knowledge-private/{wiki,rules,data,queries,sources}`,
`knowledge-private/README.md`, `knowledge-private/quality_check.ps1`.

Never committed (see `.gitignore`): `tasks/` and bulk capture/analysis
artifacts (`*.tar.gz`, `*.zip`, `*.rocpd`, `*.sqtt`, `*.log`, …).

### Remote policy

**Internal-only.** The public GitHub origin has been removed. Do not add a
public remote to this repository; it now contains private knowledge in
tracked files.

## Key Design Constraints

- **Frontmatter is JSON**: Between `---` fences, use JSON object
  syntax (double-quoted strings, `true`/`false`/`null`). Parsed with
  `json.loads` — no PyYAML dependency.
- **Stdlib-only**: Python >=3.10, zero PyPI dependencies.
- **No network calls**: Everything is local filesystem.
- **Path safety**: All file access gated against traversal/symlink
  escapes.

## Available Scripts

| Script | Purpose |
|--------|---------|
| `scripts/query.py` | Natural-language search |
| `scripts/get_page.py` | Retrieve page by ID or path |
| `scripts/pmc_plan.py` | Conceptual PMC sampling plan |
| `scripts/analyze.py` | Capture analysis: observability matrix first, refusal as a first-class result |
| `scripts/capture_check.py` | Validate a capture; show what it can support |
| `scripts/validate.py` | Validate corpus integrity |
| `scripts/build_indices.py` | Build search indices |
| `scripts/repo_status.py` | Report repo health |
| `scripts/install.py` | Install into aiter |

## Installation into aiter

```bash
python scripts/install.py --aiter-root /path/to/aiter --dry-run
python scripts/install.py --aiter-root /path/to/aiter
```

Installs to `<aiter>/.claude/skills/mi-kernel-wiki/`. Does not modify
existing skills or aiter operators.

## Important Caveats

- **DEMO-IP is not real hardware**: All public demo data is synthetic.
- **Coverage family ≠ rocprof event**: A counter family may exist in
  documentation without a known rocprof event name or selector.
- **`event_name: null` means unknown**: Do not fabricate event names.
- **Confidence is not benchmark evidence**: See schema for benchmark
  claim requirements.
- **This is an agent skill, not an operator plugin**: It does not
  import aiter or torch. It is a filesystem-level integration for
  coding agents.