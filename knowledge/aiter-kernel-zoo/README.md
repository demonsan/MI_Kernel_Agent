# AITER kernel inventory → future Opus kernel zoo

**INTERNAL-ONLY.** This is a source inventory pinned to local `ROCm/aiter` commit `475cf0f607d71010a02288094f20e97254d7d2d2`; local source links assume `aiter/` is a sibling checkout of `MI_Kernel_Agent/` in the same workspace. It is **not** a claim that 1,072 different GPU entry points exist or that ports have been tested. No aiter source was edited, no compiler modified, and no GPU test was run for this inventory.

## Entry points

- [Curated kernel × architecture map](<operators.md>) — 36 representative rows over 32 distinct source paths; explicit arch/dispatch evidence, exact source PR links, and whether an Opus family already exists.
- [All operator-family indexes](<index.md>) — 1,072 tracked source candidates in 12 categories, split by architecture evidence.
- [Kernel source-family grouping](<groups.md>) — directory/stem-level operator reading map with pinned source PR; not one row per GPU symbol.
- [Full per-source table](<sources.csv>) — path, backend, family, arch evidence, introduction PR+commit and most recent PR-bearing touching commit+commit.
- [Arch review queue](<arch-review.md>) — 235 path-unresolved sources with literal gfx942/gfx950/gfx1250 tokens; **text hints only**, not runtime support.
- [Per-file family pages](<categories/attention.md>) — every candidate has clickable local source and PR links; follow the overview for the other categories.
- [Primitive card template](<PRIMITIVE_TEMPLATE.md>) — future PMC → one-knob Opus edit → compiled ASM → independent correctness/A/A/A/B evidence.
- [Inventory generator](<build_inventory.py>) and [curated view generator](<build_operator_view.py>) — repeat on a new pinned aiter commit and review changed rows before admission.

**How PR links are derived:** The local aiter Git history determines file-introduction commits and last touching commits with a PR number in the *subject* `(#NNNN)`. The PR URL is `https://github.com/ROCm/aiter/pull/NNNN`. These are provenance links, **not proof** that the pull request introduced all behaviour in today's file or that it passed on a particular GPU; read the exact diff before assigning semantic ownership. Rename/move history without `--follow`, squash changes, and no-PR subjects remain explicit limitations. Path-only architecture tags mean *candidate for that arch*, not verified runtime dispatch. The 806 `unresolved` rows are not an unsupported claim; inspect Python route and compile guards per operator. The selected [gfx950 MXFP8 BMM PR #5896](https://github.com/ROCm/aiter/pull/5896) was independently checked online, but the full set of historical PRs was not individually fetched.

**Backend boundary:** This checkout already has many Opus kernels, for example [exact-kid A16W16 gfx942/gfx950/gfx1250 and gfx950 MXFP8 BMM](<../../../aiter/aiter/ops/opus/README.md#L113-L124>). Inventory a public operator and all implementations (Triton/Gluon, FlyDSL, CK, ASM, HIP, Opus) before planning a port. An ASM CSV is a registry pointer, not source code. An `entry-dispatch` file is not a GPU kernel. Future work is **one validated Opus implementation per actual semantic variant × architecture**, not one mechanical rewrite per CSV, header or Python dispatcher.

## Primitive admission — what the future agent can reuse

For each selected variant, make an Opus A-without/B-with experiment with frozen semantics/fixture, a predeclared PMC hypothesis and a one-knob code transformation. Record the **actual emitted ASM**, binary identity, correctness, per-case A/A and unprofiled paired timing, matched PMC, architecture, counterexamples, and a Lead-signed scoped label. A negative result or compiler-lowered no-op is just as useful when labelled honestly. The [Implementor diagnostic method](<../../agent/method/asm-diagnostics.md>) separates gfx950 MFMA/wave64 from gfx1250 WMMA/TDM/wave32/A0-B0 stepping; no compiler changes or generic TIRx/PTX assumption are needed.

The Collector maintains a private technique-to-implementation index and raw evidence pointers following the [corpus contract](<../../agent/loop/corpus.md>). Only independent correctness/evidence review and the approved admission process may promote a port into an agent-facing **kernel zoo**. The present file list is an **input to that process**, not the zoo itself.

## Rebuild after aiter HEAD changes

Regenerate **only after** checking the new source revision and reviewing the diff. From a PowerShell terminal in the workspace root, create temporary exports from the local aiter checkout (`git log` is read-only):

```powershell
$here = (Get-Location).Path
$index = Join-Path $here 'MI_Kernel_Agent/knowledge/aiter-kernel-zoo'
git -C aiter rev-parse HEAD
git -C aiter ls-files -- csrc aiter/ops hsa | Out-File (Join-Path $index '.tracked-paths.tmp') -Encoding utf8
git -C aiter log --format='__COMMIT__%H`t%s' --name-status --no-renames -- csrc aiter/ops hsa | Out-File (Join-Path $index '.all-history.tmp') -Encoding utf8
python -B (Join-Path $index 'build_inventory.py') aiter $index (Join-Path $index '.tracked-paths.tmp') (Join-Path $index '.all-history.tmp') (git -C aiter rev-parse HEAD)
python -B (Join-Path $index 'build_operator_view.py')
python -B (Join-Path $index 'check_inventory.py')
Remove-Item (Join-Path $index '.tracked-paths.tmp'), (Join-Path $index '.all-history.tmp')
```

The curated `build_operator_view.py` rows must still be **reviewed manually** after regeneration: a moved/removed kernel, changed dispatch, new architecture or semantic split is not something Git history can certify automatically. Do not treat the generated `.csv` as an acceptance report.

## Coverage limitations / next inventory pass

1. The generated table covers tracked `.py`, `.cu`, `.hip`, selected headers and arch-scoped ASM CSVs under `aiter/ops`, `csrc` and `hsa`. It deliberately excludes embedded `.co` binaries, dynamically downloaded third-party dependencies, removed files and generated symbols. Some helpers and tuning front doors remain in the candidate table and are tagged by `kind` rather than being called distinct kernel instances.
2. Top-level source paths without an explicit gfx tag may contain multiple backends and arch-dependent routing. Promote arch labels only after reading Python dispatch, C++ registration, compile flags and exact candidate tests. The curated map demonstrates this for [Opus sparse prefill](<../../../aiter/aiter/ops/pa_sparse_prefill_opus.py#L11-L54>) and [A8W8 MXFP8 router](<../../../aiter/aiter/ops/gemm_op_a8w8.py#L1131-L1210>).
3. Review every candidate kernel entry against real dispatch and public API before asserting *all* aiter kernels are covered. Record files and search aliases before saying one arch has no implementation. PR title/history alone never proves support.
4. The current [stage-1 corpus](<../../evidence/runs/stage1-mxfp8-tech-ab-20260929/corpus/index.md>) has concrete A/B cases and negative findings, but its source/labels are case-scoped and cannot be silently generalized to a different kernel family or to gfx1250.
