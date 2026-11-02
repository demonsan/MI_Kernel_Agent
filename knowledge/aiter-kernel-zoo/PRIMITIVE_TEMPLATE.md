# Opus kernel optimization primitive — template (NOT an admitted result)

> Duplicate this template under an approved **private** corpus path. Until the specified tests and independent review are complete, status remains `candidate`; do not copy an untested claim into kernel-wiki.

- **Primitive ID / status / owner:** `<family>-<arch>-<lever>` / `candidate | verified-positive | verified-negative | inconclusive | compiled-no-op | invalid` / `<named owner>`
- **AITER source and PRs:** `[exact implementation path + HEAD/commit + source-origin PR + relevant change PR]`; source PR ≠ performance proof.
- **Target arch / stepping:** `gfx950 | gfx1250`; for gfx1250 specify A0/B0 and actual installed compiler target; include exact SKU, compiler/ROCm, physical GPU, benchmark scope.
- **Operation + semantic domain:** math/reference and immutable acceptance, dtype/accumulation, shape/stride/layout, scaling, masking/tail, aliasing, scratch, dispatch and output; source of test oracle.
- **When to consider:** exact symptom, hypothesis, target PMC names with **validated binding/units/window**, predicted direction and competing explanations. No universal transfer between gfx950 and gfx1250.
- **One controlled A→B transformation:** precise Opus source edit, affected template instantiation, targeted instruction or memory path, any *uncontrolled* concurrent differences explicitly listed.
- **Compiled effect predicted before measurement:** A/B source/header/flags SHA, `.s`/encoded disassembly SHA, binary/code-object SHA, kernel symbol and actual dispatched path; expected MFMA/WMMA/TDM/load/cache/wait/barrier change; expected VGPR/AGPR/SGPR/LDS/spill delta. Link the `asm_effect_check.py` JSON contract/result and (gfx1250) independent encoded-disassembly errata report. `emitted` is not `executed`.
- **Independent correctness:** verifier name/model, frozen suite revision/coverage, failure/unknown and numerical/tail/memory-sync risks. Candidate owner cannot certify itself.
- **Unprofiled A/A and paired A/B:** same physical GPU/environment, fixed protocol, repetitions and dispersion/noise band, candidate-baseline delta with held-out winner rerun; failed/contaminated measurements stay invalid, not negative.
- **PMC / trace (optional):** capture observability and raw hash, counter availability/meaning, observed delta versus prediction, limitations including cross-pass/non-coincident views; profiler timing is not the ranking metric.
- **Scoped result:** `verified-positive | verified-negative | inconclusive | compiled-no-op | invalid`, reviewer and Lead signature, **why** status follows from *correctness + ASM effect + valid timing + PMC*; where expected lever does NOT help or no-op; what evidence could overturn it.
- **Zoo admission:** exact Opus source/binary and tests, supported arch×shape/dtype matrix, code owner, collector provenance/retention, human approval if needed; `candidate` is not an installed agent instruction.

The first task is **not** “write one Opus file for every CSV/header/wrapper.” It is to identify one logical kernel × exact arch × semantic variant whose functionality is not already supplied by an Opus family, then build and evaluate a concrete port or an A/B modification of the existing Opus implementation. Use the [curated map](<operators.md>) and [complete per-source index](<index.md>) only for discovery.
