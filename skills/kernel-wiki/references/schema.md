# Schema Reference

## kernel-wiki v0.2

### Frontmatter Format

All wiki pages use JSON frontmatter delimited by `---` fences.
The block between `---` fences must be a valid JSON object (parsed with
`json.loads` — stdlib-only, no PyYAML dependency).

**Example:**
```markdown
---
{
  "id": "mi400-gpr-banking",
  "title": "GPR Banking, Source Cache and Data Forwarding",
  "type": "hardware",
  "classification": "internal",
  "confidence": "source-reported",
  "arch": "mi400",
  "tags": ["vgpr", "sgpr", "gfx1250"],
  "ip_blocks": ["SIMD", "GPR"],
  "sources": ["mi400-sources-registry"],
  "related": ["mi400-occupancy-resources"]
}
---
```

### Page Fields

| Field            | Required | Type            | Description |
|------------------|----------|-----------------|-------------|
| `id`             | Yes      | string          | Unique page identifier (kebab-case). Convention: `source`-type pages drop the `-source` suffix — the file is `<id>-source.md` while the id omits it (e.g. `mi350-perfmon-source.md` → id `mi350-perfmon`). All other types use id = filename |
| `title`          | Yes      | string          | Human-readable title |
| `type`           | Yes      | string          | One of: `hardware`, `instruction`, `counter`, `pattern`, `technique`, `integration`, `source` |
| `classification` | No       | string          | `internal` (default) |
| `confidence`     | No       | string          | `source-reported` (default), `cross-checked`, `inferred`, `experimental`, `measured` |
| `arch`           | Yes      | string          | `mi300`, `mi350`, `mi400` or `common` — must match the file's directory under `wiki/<arch>/` |
| `tags`           | No       | array of string | Free-form tags for search/discovery |
| `ip_blocks`      | No       | array of string | Associated IP blocks (e.g., `SQ`, `TCP`, `GL1C`) |
| `sources`        | No       | array of string | Source reference IDs |
| `related`        | No       | array of string | Related page IDs |

### Page Types

- **hardware** — GPU IP blocks, microarchitecture, memory hierarchy, interconnects
- **instruction** — ISA instructions, encodings, throughput, latency
- **counter** — PMC (Performance Monitoring Counter) descriptions, block budgets, binding status
- **pattern** — Kernel optimization patterns, memory access patterns, wave-level strategies
- **technique** — Profiling, debugging, and performance analysis techniques
- **integration** — Framework integration guides
- **source** — Source document metadata pages

### Confidence Levels

| Level              | Meaning |
|--------------------|---------|
| `source-reported`  | Value copied directly from an authoritative source (vendor manual, ISA doc, counter definition) |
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
| `classification` | `internal` |
| `kind`           | One of: `register-spec`, `isa-manual`, `vendor-doc`, `kernel-source`, `profiler-output`, `benchmark-log`, `white-paper`, `presentation`, `internal-memo`, `other` |
| `locator`        | File path or URL |
| `version`        | Version/date string |

### Manifest

`data/manifest.json`:
```json
{
  "schema_version": 1,
  "pack_id": "mi-kernel-wiki-private",
  "classification": "private",
  "page_dir": "wiki",
  "data_dir": "data",
  "pages": ["mi400-attribution-rules", "..."],
  "sources": ["mi400-sources-registry", "spg-mi400", "perfmon-mi400", "att-trace-3.1"]
}
```

### Arch Partition

Pages are partitioned by architecture under `wiki/<arch>/`:
- `wiki/mi300/` — MI300 source-based architecture and bandwidth
- `wiki/mi350/` — MI350 GFXIP/perfmon and CDNA4 ISA supplement (not MI300 parameters)
- `wiki/mi400/` — existing MI400-family (MI450, MI430, gfx1250)
- `wiki/common/` — arch-neutral methodology (no arch-specific constants, selectors, or block names)

Every page carries an `arch` frontmatter field that must match its directory.
The `--arch` filter on `query.py` scopes results by this field.

### Path Safety

All file access goes through `safe_resolve(root, relative)` which rejects:
- Path traversal (e.g., `../../etc/passwd`)
- Symlink escapes (symlinks that resolve outside the root)