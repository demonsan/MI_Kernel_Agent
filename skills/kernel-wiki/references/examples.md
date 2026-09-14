# Usage Examples

All examples use real internal MI400-family wiki pages.

## Example: Search by IP block

```bash
python scripts/query.py "cache" --ip SQ --limit 5
```

Output (JSON):
```json
[
  {
    "id": "mi400-cache-scope-temporal-hints",
    "title": "Cache Scope and Temporal Hints on gfx1250",
    "type": "hardware",
    "classification": "private",
    "confidence": "source-reported",
    "arch": "mi400",
    "tags": ["cache", "scope", "temporal", "gfx1250"],
    "ip_blocks": ["GL1C", "GL1A", "GL2C"]
  }
]
```

## Example: Query by architecture

```bash
# MI400-family pages only
python scripts/query.py "matrix" --arch mi400 --json --limit 5

# Arch-neutral methodology
python scripts/query.py "" --arch common --all --json
```

## Example: PMC planning with unbound counters

```bash
python scripts/pmc_plan.py "cache hit analysis" --json
```

Output:
```json
{
  "objective": "cache hit analysis",
  "passes": [...],
  "refused_configs": true,
  "plan_only": true,
  "executable": false,
  "note": "PMC plan is CONCEPTUAL only. V0.1 NEVER emits executable rocprof configurations."
}
```

**Key behaviors:**
- `plan_only` is always `true` in v0.1
- `executable` is always `false`
- `refused_configs` is always `true` (even for bound counters)
- Coverage families appear as groups with `required_slots: null`

## Example: Validate corpus

```bash
python scripts/validate.py
# Checks: frontmatter schema, unique IDs, source/related link validity,
# arch partition integrity, counter block references, rule pack validation.
```

## Example: Install as kda skill

```bash
python scripts/install.py --target ~/.claude/skills/kernel-wiki --dry-run
# Shows what would be installed without touching the filesystem.
```

The installer copies ALL skill files (internal-only knowledge). It refuses
paths that contain `/public/`, `/release/`, `/published/`, or `/open/`.

## Example: Build indices

```bash
python scripts/build_indices.py
# Rebuilds search_index.json from the current wiki pages.
```

## Example: Capture analysis

```bash
# Step 1: Check what the capture can support (run FIRST)
python scripts/capture_check.py --capture <dir-or-json> --json

# Step 2: Analyze only metrics that pass the observability matrix
python scripts/analyze.py --capture <dir-or-json> --json
```

Refusals ARE results — the output states what is missing, why, and
what would close the gap. Never give a hedge estimate for a refused metric.