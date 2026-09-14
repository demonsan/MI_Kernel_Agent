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
only. Use `--include-private` to include private knowledge; it resolves
the in-repo `knowledge-private/` pack automatically, so no environment
variable is needed (`--private-root` / `MI_KERNEL_KB_ROOT` still
override it).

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

### 4. Analyze a capture

```bash
# what can this capture support? (no metrics computed)
python scripts/capture_check.py --capture <capture-dir-or-json> [--json]

# full analysis: verdicts first, then only licensed metrics
python scripts/analyze.py --capture <capture-dir-or-json> [--rules PATH] [--json]
```

The analyzer (`lib/analyzer/`) runs the observability matrix BEFORE any
metric: every question in the loaded rule pack gets a verdict
(`answerable`, `not-computable`, `not-collected`, ...), and metrics are
computed only for answerable/partially-answerable questions. A refused
computation is a structured result — what is observable, what is missing
and of which kind, what would close it — never a hedged estimate.

- `--capture` accepts a normalized capture JSON or a raw capture
  directory (counter-collection CSV trees, instruction-trace CSV/JSON,
  power-telemetry CSV — ingested automatically).
- Default rules are the public demo pack (synthetic DEMO-IP). Private
  rule packs require an explicit `--rules PATH` (same opt-in discipline
  as `--include-private`).
- Exit codes: 0 ran (refusals in output are results, not errors);
  1 usage; 2 internal bug; 3 capture invalid; 4 rule pack invalid;
  5 `--strict` with a triggered guardrail; 6 `--emit-config` refused.
- Unknown and zero are distinct throughout; a missing field is never 0.

### 5. Validate before answering

Always check the confidence level of information you relay:

- `source-reported` → attributed to a vendor document or spec
- `cross-checked` → confirmed by multiple sources
- `inferred` → derived from indirect evidence
- `experimental` → observed in controlled experiment
- `measured` → benchmarked with specific env/dtype/shape/metric

**Never claim `measured` confidence** unless the page includes
explicit benchmark fields.

### 6. No fabrication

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

## Public vs. Private — single repo, opt-in boundary

This repository is **internal-only**. Public demo knowledge and private
internal knowledge live in the same working tree:

- **Public demo surface** (`wiki/`, `data/`, `queries/`,
  `data/analyzer_rules/demo/`): synthetic DEMO data only. This is the
  only thing `install.py` will ever copy into aiter.
- **Private area** (`knowledge-private/`): real internal knowledge —
  `wiki/`, `rules/`, `data/`, `queries/`, `sources/`. Version-controlled
  here, never installed, never published.

The safeguard is **not** directory separation. It is:

1. `knowledge-private/` is a reserved private area
   (`lib/wiki_core.PRIVATE_AREA_NAMES`); `is_private_path()` is the one
   predicate every publication path consults.
2. **Default scope is public-only.** Without opt-in, `query.py`,
   `get_page.py`, `validate.py`, `build_indices.py` and `repo_status.py`
   return/emit zero private pages.
3. **Opt-in is explicit**: `--include-private`, or an explicit
   `--rules PATH` for a private analyzer rule pack.
4. **Discovery ≠ access.** The in-repo pack is found automatically, so
   `--include-private` needs no environment variable. Setting
   `MI_KERNEL_KB_ROOT` alone never returns private content.
5. `install.py` denies the private area statically and at runtime.

Private root resolution when opted in: `--private-root` →
`MI_KERNEL_KB_ROOT` → in-repo `knowledge-private/`.

Private results are prominently marked `[PRIVATE]` in output and
always include their source locators.

**Remote policy: internal-only.** The public GitHub origin was removed.
Do not add a public remote, and do not push this repo anywhere public —
tracked files now contain private knowledge. `tasks/` and bulk
capture/analysis artifacts are `.gitignore`d and must stay uncommitted.

## Commands reference

| Script | Quick Usage |
|--------|------------|
| `query.py` | `python scripts/query.py "keywords" --ip IP --json` |
| `get_page.py` | `python scripts/get_page.py PAGE_ID --follow-sources` |
| `pmc_plan.py` | `python scripts/pmc_plan.py "objective" --json` |
| `analyze.py` | `python scripts/analyze.py --capture PATH --rules PATH --json` |
| `capture_check.py` | `python scripts/capture_check.py --capture PATH --json` |
| `validate.py` | `python scripts/validate.py` |
| `build_indices.py` | `python scripts/build_indices.py` |
| `repo_status.py` | `python scripts/repo_status.py --json` |
| `install.py` | `python scripts/install.py --aiter-root PATH --dry-run` |