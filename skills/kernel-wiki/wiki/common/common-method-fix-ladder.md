---
{
  "id": "common-method-fix-ladder",
  "title": "Method: Fix Ladder When the ISA Is Wrong — Source Restructure, Helper/Intrinsic, Single-Instruction Inline Asm",
  "type": "technique",
  "arch": "common",
  "classification": "private",
  "confidence": "experimental",
  "tags": [
    "methodology",
    "method",
    "codegen",
    "isa",
    "inline-asm",
    "intrinsic",
    "restructure",
    "undefined-behaviour",
    "compiler",
    "fix-ladder",
    "代码生成"
  ],
  "ip_blocks": [],
  "sources": [],
  "related": [
    "common-method-estimate-before-implementing",
    "common-method-fair-variant-comparison"
  ],
  "source_kind": "other",
  "source_locator": "https://github.com/sgl-project/sglang/blob/main/.agents/skills/add-jit-kernel/performance-cuda.md",
  "source_version": "main branch as fetched 2026-11-05; external review, method only, no numbers imported"
}
---

# Method: Fix Ladder When the ISA Is Wrong

> **Provenance and status.** Arch-neutral method distilled (paraphrased) from an external review
> of a public CUDA JIT-kernel performance playbook (`source_locator`). **Not validated on our
> hardware or toolchain.** Compiler behaviours stated by that source for its own toolchain are
> **not** imported as facts about the AMD compilers; where they matter they are listed below as
> things to check. Confidence `experimental`.

## When to use

The ISA dump of the exact binary contradicts the design: a spill, a narrower access than intended,
a load not hoisted, a branch where a select was meant, a lane loop around a single-wave operation,
a wait placed too early. The per-arch checklist that finds these is
`<arch>-method-isa-codegen-checklist` (retrieve with `--arch <arch>`).

## The ladder — stop at the first rung that works

| Rung | Action | Typical levers |
|---|---|---|
| 1 | **Restructure the source** | compile-time constants for tile sizes and trip counts (lets loops unroll); no-alias qualifiers on pointers; integer type and width choice; a manual hoist of loads across data-dependent loops (a compiler will not hoist a load above a dynamic branch it cannot prove safe); select the *operand* not the *result* for short conditionals (`f(c ? a : b)` stays branch-free, `c ? f(a) : b` may branch); explicit multiple accumulators when accumulation order matters |
| 2 | **Library helper, DSL primitive or compiler intrinsic/builtin** | a header-library helper, a framework primitive (Triton/CK/aiter), a documented builtin for the instruction |
| 3 | **Single-instruction inline asm** | only after reading the arch's ISA manual pages for that exact instruction: encoding, operand alignment, the wait counters it increments, and any software-required wait states / hazards around it |

Rules:

- **One rung, one change, then re-read the ISA and re-measure** under the fair-comparison protocol
  ([fair comparison](common-method-fair-variant-comparison.md)). A rung that does not change the
  ISA did nothing, whatever the source looks like.
- **Never rely on undefined behaviour.** Documented out-of-range behaviour (e.g. an out-of-range
  read returning zero) is a description of the hardware, not permission to drop a bounds check.
- **Inline asm hides the instruction from the compiler's scheduling.** Whether the compiler still
  inserts required waits/NOPs around an inline-asm block is **unknown in this corpus** — verify in
  the ISA dump that every software-required wait around the asm is present.
- Keep the higher rungs' code paths alive as ablations so a regression can be bisected to a
  mechanism.

## Compiler behaviours to check, not assume

| Question | Status in this corpus |
|---|---|
| Does the compiler reorder floating-point accumulation? | **unknown** — read the ISA order; write accumulators explicitly if the order matters |
| Is FMA contraction on by default for the build flags used? | **unknown** — check the flags and the ISA (`fma` vs separate `mul`/`add`) |
| Does making trip counts/tile sizes compile-time constants unroll the loop? | method expectation only — confirm in the ISA |
| Can a synthetic loop be folded away? | yes, it has happened on one target in this repo (see that arch's errata page); always confirm instruction counts in the ISA before trusting a microbenchmark |
| Does a bitwise match against a reference need the same approximate operators? | method expectation only — match the operators the reference actually lowers to, and confirm |

## Related

[Estimate before implementing](common-method-estimate-before-implementing.md) ·
[Fair variant comparison](common-method-fair-variant-comparison.md)
