# mi-kernel-wiki Primer

## What is mi-kernel-wiki?

A KernelWiki-inspired knowledge organization framework for GPU
architecture and PMC (Performance Monitoring Counter) diagnostics.
Designed as an external coding-agent skill installable into ROCm/aiter
environments.

Inspired by the organizational concept of [mit-han-lab/KernelWiki](https://github.com/mit-han-lab/KernelWiki)
but written as original code and content — this is not a fork.

## Quick Start

### Install into aiter

```bash
python scripts/install.py --aiter-root /path/to/aiter --dry-run
python scripts/install.py --aiter-root /path/to/aiter
```

Installs to `<aiter>/.claude/skills/mi-kernel-wiki/`. Does not modify
existing skills or aiter operators.

### Query the wiki

```bash
# Public-only search (default)
python scripts/query.py "L1 cache bandwidth" --type hardware

# Include private knowledge pack
python scripts/query.py "TDM stalls" --ip DEMO-IP --include-private
# Or via environment variable:
# MI_KERNEL_KB_ROOT=/path/to/private python scripts/query.py "TDM stalls"
```

### Get a specific page

```bash
python scripts/get_page.py demo-pmc-basics
python scripts/get_page.py demo-pmc-basics --follow-sources
```

### Validate the corpus

```bash
python scripts/validate.py
```

### PMC planning

```bash
python scripts/pmc_plan.py "L1 hit rate under TDM contention"
```

## Key Design Principles

1. **Stdlib-only**: Python >=3.10, no PyPI dependencies. Frontmatter
   parsed via `json.loads` instead of PyYAML.
2. **Public/private split**: Public repo contains only synthetic demo
   data. Real internal knowledge lives in a separate private pack,
   enabled via `--include-private` or `MI_KERNEL_KB_ROOT`.
3. **No hardware execution**: This is a knowledge retrieval system, not
   a profiling tool. `pmc_plan.py` returns conceptual sampling plans
   but refuses to emit executable rocprof configs from unbound counters.
4. **Confidence, not benchmarks**: Every page has a confidence level.
   Benchmark claims require explicit `env`, `dtype`, `shape`, `metric`,
   `value`, and `source` fields.
5. **Path safety**: All file access is gated against traversal and
   symlink escapes.
6. **No network calls**: Everything is local filesystem.