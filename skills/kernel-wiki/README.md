# kernel-wiki

The knowledge component of the kernel agent: architecture pages, counter
semantics, optimization patterns, and the methodology that governs how a
claim earns its confidence label.

This is one skill among several. The repository it lives in is not a wiki —
see the [repository README](../../README.md).

## MI300 / MI350 documentation pack

Start with [MI300 Wiki](wiki/mi300/mi300-index.md) and
[MI350 / CDNA4 supplement](wiki/mi350/mi350-index.md).
The four PDFs in the supplied `mi355/` corpus have page-aligned text and full-page
image evidence; technical diagrams, tables and screenshots have explicit visual
review records. See the [source and coverage guide](references/mi300-sources/README.md).
MI350 facts are isolated from MI300; no new hardware capture or profiler binding
is claimed. Existing MI450 collection skills and MI400 analyzer rules retain their
original scope.

## Arch partition

Pages live under `wiki/<arch>/`, with `wiki/common/` for architecture-neutral
methodology. Every page declares its family in frontmatter; `--arch` scopes a
query to one partition so a page written for one family is never silently
applied to another.

## Performance method pages

[Estimate before implementing](wiki/common/common-method-estimate-before-implementing.md),
[fair variant comparison](wiki/common/common-method-fair-variant-comparison.md) and
[fix ladder](wiki/common/common-method-fix-ladder.md) are arch-neutral; each arch adds
`<arch>-reference-rates`, `-method-estimate-worksheet`, `-method-wait-vs-contention` and
`-method-isa-codegen-checklist` (mi350, mi400). All are `experimental`: a method distilled from an
external review, not validated on our hardware; unknown rates stay unknown.

## Why this skill carries a corrections ledger

`wiki/mi400/mi400-corrections-ledger.md` records what the knowledge base got
wrong, who found it, and how it resolved. It is not an errata appendix — it
is the mechanism by which review results re-enter the knowledge the agent
runs on. See [the improvement loop](../../docs/rsi-loop.md).

## Commands

Run from this directory.

| Script | Purpose |
|---|---|
| `scripts/query.py "query" --arch mi400 --json` | Search by architecture |
| `scripts/get_page.py <page-id> --json` | Retrieve a page |
| `scripts/pmc_plan.py "hypothesis" --json` | Plan counter collection |
| `scripts/capture_check.py --capture <dir> --json` | **Run first** — what can this capture support? |
| `scripts/analyze.py --capture <dir> --json` | Analyze, only after capture_check clears |
| `scripts/validate.py` | Validate corpus, references, arch integrity |
| `scripts/build_indices.py` | Rebuild search indices |
| `scripts/install.py --target <path>` | Install into a skill directory |
