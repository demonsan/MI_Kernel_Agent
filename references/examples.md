# Usage Examples

All examples use synthetic public demo data. No real hardware
capacities, counters, or event identifiers are included.

## Example: Search by IP block

```bash
python scripts/query.py "cache" --ip DEMO-IP --limit 5
```

Output:
```json
[
  {
    "id": "demo-l1-cache",
    "title": "L1 Cache Architecture (DEMO)",
    "type": "hardware",
    "classification": "public",
    "confidence": "source-reported",
    "tags": ["cache", "L1", "memory"],
    "ip_blocks": ["DEMO-IP"],
    "sources": ["demo-ref-card"],
    "related": ["demo-memory-hierarchy"]
  }
]
```

## Example: PMC planning with unbound counters

```bash
python scripts/pmc_plan.py "cache hit analysis"
```

Output:
```json
{
  "objective": "cache hit analysis",
  "passes": [
    {
      "pass": 1,
      "group_kind": "coverage-family-group",
      "record_kind": "coverage-family",
      "hypothesis": "...",
      "budget_available": 8,
      "required_slots": null,
      "schedulability": "unknown",
      "plan_only": true,
      "executable": false,
      "counters_needed": [
        {
          "id": "DEMO_L1_HITS",
          "record_kind": "bound-event",
          "binding_status": "bound",
          "catalog_id_note": "This ID is a catalog record ID, NOT a rocprof event name"
        }
      ],
      "warnings": [
        "DEMO_L1_HITS: marked bound but v0.1 does not emit executable configs"
      ]
    }
  ],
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
- Source names and displayed PMC units do NOT imply raw hardware units

## Example: Validate corpus

```bash
python scripts/validate.py
# Checks: frontmatter schema, unique IDs, source/related link validity,
# source classification, counter block references, public release gate.
```

## Example: Install (dry-run)

```bash
python scripts/install.py --aiter-root /tmp/mock-aiter --dry-run
# Shows what would be installed without touching the filesystem.
```

## Example: Private pack with public fallback

```bash
# Default: public-only, zero private pages
python scripts/query.py "register pressure"

# Opt in: the in-repo knowledge-private/ pack is auto-discovered,
# so no environment variable is needed
python scripts/query.py "register pressure" --include-private

# Override the pack location if it lives elsewhere (opt-in still required)
export MI_KERNEL_KB_ROOT=/path/to/other/pack
python scripts/query.py "register pressure" --include-private

# Private results are prominently labeled [PRIVATE] with source locators
```

## Example: Build indices

```bash
python scripts/build_indices.py
# Regenerates search indices. Private pack indices written to private pack.
```