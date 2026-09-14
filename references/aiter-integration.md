# aiter Integration Guide

## Overview

mi-kernel-wiki installs as an **agent-skill filesystem integration**
into aiter, not as an operator plugin. It does not import aiter or
torch at runtime and does not modify any existing aiter operators.

## Installation

```bash
# From the mi-kernel-wiki repository root:
python scripts/install.py --aiter-root /path/to/aiter

# Dry-run first to preview:
python scripts/install.py --aiter-root /path/to/aiter --dry-run
```

### What gets installed

Only files from the **public allowlist** are copied:

```
<aiter>/.claude/skills/mi-kernel-wiki/
  SKILL.md
  README.md
  AGENTS.md
  index.md
  references/
    schema.md
    primer.md
    examples.md
    aiter-integration.md
  wiki/
    *.md                 (public pages only)
  data/
    manifest.json
    pmc.json            (public fixture)
  scripts/
    query.py
    get_page.py
    pmc_plan.py
    validate.py
    build_indices.py
    repo_status.py
    install.py
  lib/
    wiki_core.py
```

### What is NEVER copied

- Private-classified pages or sources
- `.git/` directory
- Local configuration files
- Private root paths
- Secret or credential files
- Source documents (PDF, PPTX, etc.)
- Private `MEMORY.md` or similar

## Uninstallation

```bash
python scripts/install.py --aiter-root /path/to/aiter --uninstall
```

Only removes files whose content hashes match the installation receipt.
Modified or user-added files are left untouched.

## Using the skill in aiter

After installation, the agent skill is available at:
```
<aiter>/.claude/skills/mi-kernel-wiki/SKILL.md
```

The skill provides progressive retrieval for AMD GPU architecture,
PMC, and TDM kernel diagnosis queries. See `SKILL.md` for the full
trigger description and workflow.

## Private Knowledge

Private/internal knowledge is NEVER installed into aiter. It now lives
inside this repo at `knowledge-private/`, which is a **reserved private
area**: `install.py` denies it statically (against `RELEASE_ALLOWLIST` at
import time), per allowlist entry during collection, and again when
resolving source paths. Only the public demo surface is copied.

To use private knowledge alongside the public wiki:

```bash
# in-repo pack — no environment variable required
python scripts/query.py "..." --include-private

# or point at a pack elsewhere
export MI_KERNEL_KB_ROOT=/path/to/other/pack
python scripts/query.py "..." --include-private
```

The installer does not read, reference, or copy from `MI_KERNEL_KB_ROOT`
or from `knowledge-private/`.

## Existing aiter skills

mi-kernel-wiki is designed to coexist with existing aiter skills in
`.claude/skills/` (e.g., `aiter-op-test`, `aiter-config-shape`,
`opus-kernel-best-practice`, `validate-kernel-pr`). The installer
never modifies or removes these.