# Provenance

| | |
|---|---|
| Upstream | https://github.com/AMD-AGI/GEAK |
| Path | `perf_knowledge/profiling/` |
| Commit | `61222ab0e64859c9b47c7c0ca2275ecba375cb38` |
| Commit date | 2026-08-26 |
| Repository visibility | public |
| License | Apache-2.0 |
| Vendored | 10 documents, verbatim |

## What was changed

Content is unmodified. Two mechanical edits were applied:

1. A provenance banner inserted after each document's frontmatter.
2. Links leaving `profiling/` rewritten to the upstream repository at this
   exact commit. They pointed at sibling directories (`../hardware/`,
   `../operators/`, `../backends/`, `../expert_skills/`) that are not
   vendored here, so left alone they would have been dead links. Thirty-one
   were rewritten across nine files.

`README.md` is stored as `references/index.md` so it does not shadow this
skill's own entry point. Links between vendored documents remain relative
and resolve locally.

## Why this skill may be published

The other skills in this repository carry internal knowledge. This one does
not: its source is a public repository under Apache-2.0, citing public ROCm
documentation. Nothing internal was added — no host names, no internal
artefact fingerprints, no unreleased-part detail beyond what upstream
already states publicly.

## Refreshing

Re-fetch the directory at a newer commit, re-apply the two mechanical edits,
and update the commit and date above. Do not patch the vendored files in
place: a locally edited copy still claims a commit it no longer matches.
