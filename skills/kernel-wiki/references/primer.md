# kernel-wiki Primer

## What is kernel-wiki?

A knowledge organization framework for AMD GPU architecture and PMC
(Performance Monitoring Counter) diagnostics. It is a **kda-style skill**:
link it into `~/.claude/skills/` and use it from a separate task workspace.

**All content is internal-only.** There is no public subset.

## Quick Start

### Link the skill

```bash
python skills/kernel-wiki/scripts/install.py --target ~/.claude/skills/kernel-wiki --dry-run
python skills/kernel-wiki/scripts/install.py --target ~/.claude/skills/kernel-wiki
```

The installer copies all skill files and writes a receipt. It refuses paths
that look like public/published locations.

### Query the wiki

```bash
# All pages (internal-only)
python scripts/query.py "L1 cache bandwidth" --json

# Scoped by architecture
python scripts/query.py "bank conflicts" --arch mi400 --json

# Arch-neutral methodology only
python scripts/query.py "" --arch common --json --all
```

### Get a specific page

```bash
python scripts/get_page.py mi400-pmc-records
python scripts/get_page.py mi400-pmc-records --follow-sources
```

### Validate the corpus

```bash
python scripts/validate.py
```

### PMC planning

```bash
python scripts/pmc_plan.py "L1 hit rate under TDM contention" --json
```

## Key Design Principles

1. **Stdlib-only**: Python >=3.10, no PyPI dependencies. Frontmatter
   parsed via `json.loads` instead of PyYAML.
2. **Internal-only**: All 47 wiki pages are internal knowledge. No
   public/private boundary — there is no public subset.
3. **No hardware execution by default**: This is a knowledge retrieval
   system. `pmc_plan.py` returns conceptual sampling plans but refuses
   to emit executable rocprof configs from unbound counters.
4. **Arch partition**: Pages under `wiki/mi400/` and `wiki/common/` with
   `--arch` filter. Every page's `arch` field must match its directory.
5. **Confidence, not benchmarks**: Every page has a confidence level.
   Benchmark claims require explicit `env`, `dtype`, `shape`, `metric`,
   `value`, and `source` fields.
6. **Path safety**: All file access is gated against traversal and
   symlink escapes.
7. **No network calls**: Everything is local filesystem.

## Profiling Skills

This repository also includes four profiling skills used directly
(not installed into `~/.claude/skills/`):

| Skill | Purpose |
|-------|---------|
| `skills/mi450-pmc-collect/` | PMC counter collection on MI450/gfx1250 |
| `skills/mi450-att-collect/` | ATT/SQTT instruction trace |
| `skills/mi450-pm-capture/` | Power, frequency, thermal telemetry via AGT |
| `skills/mi450-clock-control/` | Fixed-clock experiments (lock GFXCLK/GL2CLK/FCLK) |

See `docs/agent-flow.md` for the full closed-loop workflow.