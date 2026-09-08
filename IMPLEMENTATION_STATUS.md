# IMPLEMENTATION STATUS — mi-kernel-wiki v0.1

**Date**: 2026-09-08 (final verification cycle)
**Status**: All 161 tests pass (160 pass, 1 symlink skip on Windows); all E2E tests pass with private pack; no hardware execution
**Public**: This document contains only public-safe information

## Fixed in this cycle

All issues from the quality review have been addressed and verified by targeted regression tests:

### 1. Metadata validation (lib/wiki_core.py load_page)
- All 9 required frontmatter keys (id, title, type, classification, confidence, tags, ip_blocks, sources, related) are now enforced; absence raises ValueError
- List-type fields (tags, ip_blocks, sources, related) validated as JSON arrays of strings
- String-type fields validated as strings
- Optional fields (architectures, steppings, notes, performance_claims) preserved rather than discarded
- Boolean True no longer passes for any int field

### 2. Manifest schema validation (lib/wiki_core.py load_manifest)
- `type(x) is int` used (not `isinstance`) so bool True/False reject
- Required keys enforced: schema_version, pack_id, classification, pages, sources
- Missing keys raise ValueError

### 3. Pack loading (lib/wiki_core.py load_pack)
- Source references must target `type="source"` pages (hardware pages rejected as sources)
- manifest.sources must match actual source-type page IDs exactly
- Duplicate values in manifest.sources rejected
- `confidence="cross-checked"` requires >=2 distinct source refs
- page_dir/data_dir escape containment (../, absolute, drive-relative) rejected before reading
- PMC data validated inline during load_pack (record_kind, unique IDs, source_refs resolution)

### 4. Path safety
- `_validate_dir_path` rejects absolute, ../ traversal, and drive-relative directories before any read
- Output path guard in build_indices.py: rejects symlink/reparse on output and all parent components
- TOCTOU limitation documented (no protection against hostile concurrent FS mutations)

### 5. build_indices.py
- Output path (search_index.json) guarded against pre-existing symlink
- All generated file_paths are root-relative portable (not absolute machine paths)

### 6. PMC data validation
- `record_kind` field required on all blocks, counters, and derived metrics
- Counter IDs validated unique across all blocks (cross-block duplicate detection)
- source_refs resolved to actual source-type pages
- raw_units and aggregation data types validated
- block `record_kind` validated against RECORD_KINDS enum
- Derived metric IDs validated unique

### 7. KernelWiki query indices
- `queries/by-ip.md` — pages grouped by IP block
- `queries/by-symptom.md` — pages grouped by symptom/pattern domain
- `queries/by-technique.md` — techniques, instructions, integrations
- `queries/by-source.md` — source reference pages with layout documentation
- All links use root-relative portable paths

### 8. v0.1 plan_only / executable / refused_configs
- `plan_only` always `true`, `executable` always `false`, `refused_configs` always `true`
- Groups (not "passes") output; `required_slots: null` for coverage families
- Source names and displayed PMC units do NOT imply raw hardware units

### 9. Documentation
- Removed false performance claims from README and references/examples.md
- `sources/` directory documented as unused; actual layout uses source-type pages in `wiki/`
- index.md fixed: TDM is Tensor Data Mover, updated examples to show valid CLI behavior
- Release allowlist includes LICENSE and query indices

### 10. CI
- GitHub Actions workflow: `.github/workflows/ci.yml`
- Windows + Linux, Python 3.10 + 3.14
- Runs unit tests, regression tests, validate, build_indices, repo_status
- `PYTHONDONTWRITEBYTECODE=1` set

## Test Counts

- **41 regression tests** (targeted at exact issues): 40 pass, 1 skipped (symlink requires admin on Windows)
- **82 unit tests** (test_wiki_core.py): 82 pass
- **38 E2E tests** (test_e2e_cli.py): 38 pass (all pass with MI_KERNEL_KB_ROOT set)
- **Total: 161 tests, 160 pass, 1 skipped**

## Verified Behaviors

1. **load_page**: missing classification → ValueError; tags=int → ValueError; ip_blocks=string → ValueError
2. **load_manifest**: schema_version: true → ValueError; missing pack_id → ValueError
3. **load_pack**: source ref to hardware page → ValueError; duplicate manifest.sources → ValueError
4. **load_pack**: cross-checked with 1 source → ValueError; page_dir="../other" → ValueError
5. **build_indices**: search_index.json symlink → output guard; file_paths are relative
6. **PMC**: duplicate counter IDs across blocks caught by _validate_pmc_inline
7. **PMC**: missing record_kind → ValueError
8. **pmc_plan**: plan_only=true, executable=false, refused_configs=true (always)
9. **search_index.json**: all file_paths are root-relative portable

## Known Limitations (v0.1)

- Framework-only: No hardware benchmarks; not yet installed in real aiter checkout
- Feature branch published to GitHub; main branch not merged; private knowledge excluded
- No executable configs: v0.1 NEVER emits rocprof configs (plan_only=true, executable=false)
- Lexical search only: No embeddings/semantic search
- Full rebuild indexing: No incremental updates
- TOCTOU: Path safety does not protect against concurrent hostile FS mutations
- Nested wiki tree: Flat wiki/ directory only; nested structure deferred

## Delivery

- **Feature branch**: `feature/mi-kernel-wiki-bootstrap`
- **GitHub branch URL**: <https://github.com/demonsan/MI_Kernel_Agent/tree/feature/mi-kernel-wiki-bootstrap>
- **Status**: Published; not merged to main; private knowledge excluded
- **Validation**: Local tests 160 pass, 1 skip (symlink on Windows); no CI run claims

## Private Pack

Separate local pack verified later. Private pack not inventoried in this public document.

## Commands Reference

```bash
# Run all tests
python -m unittest discover tests -v

# Run regression tests
python -m unittest tests.test_regression -v

# Validate
python scripts/validate.py --json

# Build indices
python scripts/build_indices.py

# CI
python scripts/validate.py && python -m unittest discover tests -v
```