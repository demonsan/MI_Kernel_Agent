# AGENTS.md — kernel-wiki for Coding Agents

## What kernel-wiki is

A KernelWiki-inspired knowledge organization framework specialized for
AMD GPU architecture, PMC (Performance Monitoring Counter) diagnostics,
and TDM (Tensor Data Mover) kernel analysis.

It is a **local filesystem skill**, not a service or webapp.
Everything runs through Python stdlib scripts from the skill root.

**This repository is INTERNAL-ONLY.** The public GitHub origin has been
removed. All content is internal knowledge. Do not add a public remote.

## How to use this skill

### 1. Search for knowledge

```bash
python scripts/query.py "<natural language query>" --json --limit 5
```

Filter by architecture:
```bash
python scripts/query.py "cache bandwidth" --arch mi400 --json
```

The `--arch` filter scopes to pages under `wiki/<arch>/` (e.g. `mi400`,
`common` for arch-neutral methodology). Omit `--arch` to see everything.

### 2. Retrieve a page

```bash
python scripts/get_page.py <page-id> --json
```

### 3. Plan PMC sampling

```bash
python scripts/pmc_plan.py "<diagnostic hypothesis>" --json
```

**Always check `refused_configs`** — if `true`, unbound counters were
requested and no rocprof config can be emitted.

### 4. Analyze a capture

```bash
python scripts/capture_check.py --capture <capture-dir-or-json> [--json]
python scripts/analyze.py --capture <capture-dir-or-json> [--rules PATH] [--json]
```

The analyzer runs the observability matrix BEFORE any metric.
Exit codes: 0 ok, 1 usage, 2 internal, 3 capture invalid, 4 rule pack
invalid, 5 --strict guardrail, 6 --emit-config refused.

### 5. Validate before answering

Confidence levels:
- `source-reported` → from vendor document or spec
- `cross-checked` → confirmed by multiple sources
- `inferred` → derived from indirect evidence
- `experimental` → observed in controlled experiment
- `measured` → benchmarked with specific env/dtype/shape/metric

### 6. No fabrication

- If `event_name: null` or `binding_status: unbound`, do NOT invent an event name.
- If `selector: null`, do not guess the encoding.

## Repository layout (kda-style)

```
├── CLAUDE.md              ← repo-facing agent instructions (kda entry point)
├── AGENTS.md              ← identical copy for tooling compatibility
├── README.md, LICENSE, .gitignore
├── docs/                  ← workflow documentation
│   └── agent-flow.md
├── prompts/               ← starter prompt templates
├── skills/
│   ├── kernel-wiki/       ← THE knowledge skill
│   │   ├── SKILL.md
│   │   ├── lib/           (wiki_core.py, analyzer/)
│   │   ├── scripts/       (query.py, get_page.py, pmc_plan.py, ...)
│   │   ├── wiki/mi400/    ← MI400-family architecture pages
│   │   ├── wiki/common/   ← arch-neutral methodology pages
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

## Arch partition

Wiki pages live under `wiki/<arch>/`:
- `wiki/mi400/` — MI400-family (MI450/MI430, gfx1250, CDNA4) pages
- `wiki/common/` — genuinely arch-neutral methodology

Every page carries an `arch` frontmatter field matching its directory.
Use `--arch mi400` or `--arch common` with `query.py`.

## Page types

| Type | What it covers |
|------|---------------|
| `hardware` | GPU IP blocks, microarchitecture, memory hierarchy |
| `instruction` | ISA instructions, encodings, throughput, latency |
| `counter` | PMC descriptions, block budgets, binding status |
| `pattern` | Kernel optimization patterns, memory access strategies |
| `technique` | Profiling, debugging, performance analysis |
| `integration` | Framework integration guides |
| `source` | Source document metadata |

## Frontmatter format

JSON between `---` fences:

```markdown
---
{
  "id": "page-id",
  "title": "Page Title",
  "type": "hardware",
  "classification": "internal",
  "confidence": "source-reported",
  "arch": "mi400",
  "tags": ["tag1", "tag2"],
  "ip_blocks": ["IP-NAME"],
  "sources": ["source-id"],
  "related": ["other-page-id"]
}
---
```

## Path safety

All file access through `safe_resolve(root, relative)` — rejects traversal
and symlink escapes.

## Installation

Install as a kda-style skill:
```bash
python scripts/install.py --target ~/.claude/skills/kernel-wiki --dry-run
python scripts/install.py --target ~/.claude/skills/kernel-wiki
```

The installer copies ALL skill files (internal-only knowledge) and writes
a receipt for safe uninstall. It refuses paths that look like public
locations.

## Remote policy

**Internal-only.** Do not add a public remote. Do not push anywhere public.
This repository contains internal knowledge. `tasks/` and bulk capture
artifacts are `.gitignore`d.

## Commands reference

| Script | Quick Usage |
|--------|------------|
| `query.py` | `python scripts/query.py "keywords" --arch mi400 --json` |
| `get_page.py` | `python scripts/get_page.py PAGE_ID --follow-sources` |
| `pmc_plan.py` | `python scripts/pmc_plan.py "objective" --json` |
| `analyze.py` | `python scripts/analyze.py --capture PATH --rules PATH --json` |
| `capture_check.py` | `python scripts/capture_check.py --capture PATH --json` |
| `validate.py` | `python scripts/validate.py` |
| `build_indices.py` | `python scripts/build_indices.py` |
| `repo_status.py` | `python scripts/repo_status.py --json` |
| `install.py` | `python scripts/install.py --target ~/.claude/skills/kernel-wiki --dry-run` |