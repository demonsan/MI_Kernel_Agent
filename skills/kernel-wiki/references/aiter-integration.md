# Skill Linking Guide (kda pattern)

## Overview

kernel-wiki is a kda-style workflow-repository skill. Installation means
linking the skill directory into `~/.claude/skills/`:

```bash
python skills/kernel-wiki/scripts/install.py --target ~/.claude/skills/kernel-wiki --dry-run
python skills/kernel-wiki/scripts/install.py --target ~/.claude/skills/kernel-wiki
```

## What gets installed

The entire `skills/kernel-wiki/` tree is copied to the target:

```
~/.claude/skills/kernel-wiki/
  SKILL.md
  lib/
    wiki_core.py
    analyzer/
  scripts/
    query.py
    get_page.py
    pmc_plan.py
    capture_check.py
    analyze.py
    validate.py
    build_indices.py
    repo_status.py
    install.py
  wiki/
    mi400/           (46 pages)
    common/           (1 page)
  data/
    manifest.json
    search_index.json
    pmc.json
    event_semantics.json
  queries/
    by-ip.md
    by-symptom.md
    by-technique.md
    by-source.md
  rules/
    signals.json
    metrics.json
    questions.json
    guardrails.json
    manifest.json
  references/
    schema.md
    primer.md
    examples.md
    skill-linking.md  ← this file
    analyzer/
```

## What is NEVER installed

- `.git/` directory
- `tests/` directory
- Secret or credential files

## Uninstallation

```bash
python scripts/install.py --target ~/.claude/skills/kernel-wiki --uninstall
```

Only removes files whose content hashes match the installation receipt.
Modified or user-added files are left untouched.

## Using the skill after linking

The skill is available at `~/.claude/skills/kernel-wiki/SKILL.md`.
All scripts work from the installed root:

```bash
cd ~/.claude/skills/kernel-wiki
python scripts/query.py "L1 cache bandwidth" --arch mi400 --json
```

## Profiling skills are NOT installed

The four profiling skills (`mi450-pmc-collect`, `mi450-att-collect`,
`mi450-clock-control`, `mi450-pm-capture`) contain bash scripts and
binaries that run on the target MI450/gfx1250 machine. They are used
directly from the repository — never installed to `~/.claude/skills/`.

## Public path refusal

`install.py` refuses destinations that look like public/published
locations. The check matches paths containing:
- `/public/`
- `/release/`
- `/published/`
- `/open/`

This is intentional: the knowledge is internal-only.