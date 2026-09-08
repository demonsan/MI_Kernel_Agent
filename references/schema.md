# Schema Reference

## mi-kernel-wiki v0.1

### Frontmatter Format

All wiki pages use YAML frontmatter delimited by `---` fences. Unlike
standard YAML, **mi-kernel-wiki parses frontmatter with `json.loads`**:
the block between `---` fences must be a valid JSON object.

**Why JSON instead of YAML?** To eliminate the PyYAML dependency and
stay stdlib-only. The JSON object subset (double-quoted strings,
`true`/`false`/`null`, no trailing commas) is sufficient for structured
metadata and avoids the parsing ambiguities of full YAML.

**Example:**
```markdown
---
{
  "id": "demo-gpu-overview",
  "title": "GPU Architecture Overview",
  "type": "hardware",
  "classification": "public",
  "confidence": "source-reported",
  "tags": ["gpu", "architecture", "overview"],
  "ip_blocks": ["DEMO-IP"],
  "sources": ["demo-ref-card"],
  "related": ["demo-pmc-basics"]
}
---

# GPU Architecture Overview

Body content in Markdown...
```

### Page Fields

| Field            | Required | Type            | Description |
|------------------|----------|-----------------|-------------|
| `id`             | Yes      | string          | Unique page identifier (kebab-case) |
| `title`          | Yes      | string          | Human-readable title |
| `type`           | Yes      | string          | One of: `hardware`, `instruction`, `counter`, `pattern`, `technique`, `integration`, `source` |
| `classification` | No       | string          | `public` (default) or `private` |
| `confidence`     | No       | string          | `source-reported` (default), `cross-checked`, `inferred`, `experimental`, `measured` |
| `tags`           | No       | array of string | Free-form tags for search/discovery |
| `ip_blocks`      | No       | array of string | Associated IP blocks (e.g., `DEMO-IP`, `GFX-COMPUTE`) |
| `sources`        | No       | array of string | Source reference IDs |
| `related`        | No       | array of string | Related page IDs |

### Page Types

- **hardware** — GPU IP blocks, microarchitecture, memory hierarchy, interconnects
- **instruction** — ISA instructions, encodings, throughput, latency
- **counter** — PMC (Performance Monitoring Counter) descriptions, block budgets, binding status
- **pattern** — Kernel optimization patterns, memory access patterns, wave-level strategies
- **technique** — Profiling, debugging, and performance analysis techniques
- **integration** — Framework integration guides (e.g., ROCm/aiter)
- **source** — Source document metadata pages

### Confidence Levels

| Level              | Meaning |
|--------------------|---------|
| `source-reported`  | Value copied directly from an authoritative source (vendor manual, ISA doc) |
| `cross-checked`    | Confirmed by at least two independent sources |
| `inferred`         | Derived from indirect evidence or reasoning |
| `experimental`     | Observed in a controlled experiment |
| `measured`         | Quantified by benchmark with instrumented measurement |

A claim's confidence is **not** benchmark evidence. Benchmark claims require:
`env`, `dtype`, `shape`, `metric`, `value`, `source`.

### Source References

Source references are tracked as separate `source`-type pages with:

| Field            | Description |
|------------------|-------------|
| `id`             | Unique source identifier |
| `classification` | `public` or `private` |
| `kind`           | One of: `register-spec`, `isa-manual`, `vendor-doc`, `kernel-source`, `profiler-output`, `benchmark-log`, `white-paper`, `presentation`, `internal-memo`, `other` |
| `locator`        | File path or URL |
| `version`        | Version/date string |

### Manifest

`data/manifest.json`:
```json
{
  "schema_version": 1,
  "pack_id": "mi-kernel-wiki-public",
  "classification": "public",
  "page_dir": "wiki",
  "source_dir": "sources",
  "data_dir": "data",
  "pages": ["page-id-1", "page-id-2"],
  "sources": ["source-id-1"]
}
```

### Path Safety

All file access goes through `safe_resolve(root, relative)` which rejects:
- Path traversal (e.g., `../../etc/passwd`)
- Symlink escapes (symlinks that resolve outside the root)