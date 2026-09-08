# AGENTS.md — mi-kernel-wiki for Coding Agents

## What mi-kernel-wiki is

A KernelWiki-inspired knowledge organization framework specialized for
AMD GPU architecture, PMC (Performance Monitoring Counter) diagnostics,
and TDM (Tensor Data Mover) kernel analysis.

It is a **local filesystem skill**, not a service or webapp.
Everything runs through Python stdlib scripts from the skill root.

## How to use this skill

### 1. Search for knowledge

```bash
python scripts/query.py "<natural language query>" --json --limit 5
```

This returns matching pages with metadata. Default scope is `public`
only. Use `--include-private` (requires `MI_KERNEL_KB_ROOT`) to
include private knowledge.

### 2. Retrieve a page

```bash
python scripts/get_page.py <page-id> --json
```

Returns full page content including body markdown.

### 3. Plan PMC sampling

```bash
python scripts/pmc_plan.py "<diagnostic hypothesis>" --json
```

Returns a conceptual plan with passes, counter budgets, and binding
status. **Always check `refused_configs`** — if `true`, unbound
counters were requested and no rocprof config can be emitted.

### 4. Validate before answering

Always check the confidence level of information you relay:

- `source-reported` → attributed to a vendor document or spec
- `cross-checked` → confirmed by multiple sources
- `inferred` → derived from indirect evidence
- `experimental` → observed in controlled experiment
- `measured` → benchmarked with specific env/dtype/shape/metric

**Never claim `measured` confidence** unless the page includes
explicit benchmark fields.

### 5. No fabrication

- If `event_name: null` or `binding_status: unbound`, **do not**
  invent an event name or selector.
- If `selector: null`, do not guess the encoding.
- If a coverage family exists but is unbound, say so — do not claim
  it is available in rocprof.
- DEMO-IP is synthetic. Do not reference it as if it were real hardware.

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

All wiki pages use **JSON between `---` fences**:

```markdown
---
{
  "id": "page-id",
  "title": "Page Title",
  "type": "hardware",
  "classification": "public",
  "confidence": "source-reported",
  "tags": ["tag1", "tag2"],
  "ip_blocks": ["IP-NAME"],
  "sources": ["source-id"],
  "related": ["other-page-id"]
}
---

# Page Title

Body content...
```

Frontmatter is parsed with `json.loads` — no PyYAML. Use JSON syntax
(double-quoted strings, `true`/`false`/`null`, no trailing commas).

## Path safety

All file access goes through `safe_resolve(root, relative)` which
rejects path traversal and symlink escapes. When loading pages by
path, the path must stay within the skill root.

## Public vs. Private

- **Public repo** (this directory): synthetic DEMO data only. Safe to
  share, commit, and install anywhere.
- **Private pack** (`MI_KERNEL_KB_ROOT`): real internal knowledge.
  Never installed into aiter, never committed to the public repo.

Private results are prominently marked `[PRIVATE]` in output and
always include their source locators.

## Commands reference

| Script | Quick Usage |
|--------|------------|
| `query.py` | `python scripts/query.py "keywords" --ip IP --json` |
| `get_page.py` | `python scripts/get_page.py PAGE_ID --follow-sources` |
| `pmc_plan.py` | `python scripts/pmc_plan.py "objective" --json` |
| `validate.py` | `python scripts/validate.py` |
| `build_indices.py` | `python scripts/build_indices.py` |
| `repo_status.py` | `python scripts/repo_status.py --json` |
| `install.py` | `python scripts/install.py --aiter-root PATH --dry-run` |