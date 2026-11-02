# Post-compile ASM diagnosis for Opus kernel experiments — DRAFT

This is an **Implementor capability and pre-measurement handoff check**, not a
compiler-modification project. Compile the exact Opus/HIP candidate for its
target architecture, inspect its **emitted device ISA and code-object metadata**,
and compare what the compiler actually emitted with the Architect's
predeclared A/B hypothesis. A source-level template name or inline-asm text
is not proof of an executed instruction. An ASM check does not certify
correctness, performance, or runtime scheduling by itself.

## Each A/B candidate submits an effect contract before compilation

| Item | Required statement |
|---|---|
| Scope | Exact Opus/source/header/flags/compiler/target/stepping, A-without/B-with, workload, legal input domain, frozen baseline/fixture and code-object identity |
| Target lever | **One controlled change** (or explicitly labelled compound change); predicted instruction, dataflow or resource delta and the PMC direction it is intended to affect; what falsifies the hypothesis |
| ASM acceptance | Expected changed and unchanged kernel symbols, opcode counts/forms, load width/cache flags, register usage/spills, LDS size and wait/barrier placement. Specify *which path* should execute, not merely that an opcode occurs somewhere |
| Correctness risk | Tail and masking semantics, producer–consumer readiness, scratch/workspace coverage, output completeness, numerics. Name which concerns need a runtime test rather than claiming static analysis resolved them |
| Provenance | Hash raw `.cu`/headers, the emitted `.s` or disassembly **with encodings where needed**, metadata, binary/code object and exact invocation. Keep source-to-symbol/dispatch identity and old versions |

Implementor checks both arms against this contract **before** requesting GPU
measurement. Report `emitted-and-exercised` (when the execution path is also
independently observed), `emitted-but-unexercised`, `compiled-to-identical/no-op`,
`wrong-lowering`, `compiler/resource-regression`, `not-built`, or `unknown`;
static disassembly alone can establish *emitted*, not *exercised*. A bounded
CPU-only [A/B opcode-effect checker](<asm_effect_check.py>) can apply a
predeclared JSON contract to exact hashed **single-device-function** `.s`
files with `--a A.s --b B.s --contract contract.json --json` (multi-function
input is refused; extract and verify the intended A/B symbol first). Contract
format: `{"format":1,"arch":"gfx950","a_sha256":"...","b_sha256":"...","checks":[{"id":"mfma","prefix":"v_mfma_","direction":"increase"}]}`;
for gfx1250 add `"stepping":"a0"` / `"b0"` / `"unknown"` and use only
this architecture's predicted opcode families. Return `0` predicted opcode delta
observed, `1` absent/no-op, `2` refused invalid input). It compares opcode
counts/identity only: it does **not** verify execution, hazards, resource
usage, latency, PMC, or performance. gfx1250 still requires the separate
stepping-aware encoded-disassembly errata checker. Four in-memory checker
logic tests pass; the CLI file-I/O test was skipped because the Windows file
sandbox denied its temporary directory. If the intervention is optimized
away or changes a second uncontrolled hot-path
mechanism, do not call a slower run a technique-negative or a faster run a
validated primitive. Archive the negative/codegen finding, repair or open a
new versioned experiment. If compilation changes the source/binary identity,
all prior A/A, PMC and timing bindings must be revalidated.

## gfx950 / MI350 (CDNA4, wave64)

- Retrieve `mi350-isa-mfma-layouts`, `mi350-isa-low-precision-sparse`,
  `mi350-isa-waitcnt-hazards`, `mi350-isa-register-resources` and relevant
  LDS/PMC pages with `--arch mi350`; note source conflicts rather than filling
  them with MI450 facts. Expect **MFMA**, wave64 layouts and the exact scale
  lane/group semantics of the chosen instruction. Do not label a vector/WAVE
  variant MFMA just because the kernel name includes it.
- Inspect emitted MFMA shape/count, actual per-K32 scale loads, VGPR versus
  AGPR allocation, SGPR, scratch/private segment and hot-loop spill loads;
  distinguish a compiler-added wait from an Opus-intended overlap. Check
  `s_waitcnt`/`lgkmcnt`/`vmcnt`, LDS producer completion **and** cross-wave
  barriers, source/destination addresses and partial-tile masking. A barrier
  alone does not complete prior memory traffic. Tie every resource statement
  to the exact code object and emitted kernel path.
- A build-failing static gate may enforce a precisely documented source
  property (for example, zero spills in the measured arm, actual WG bound,
  preserved opcode order) only after a positive and a deliberately failing
  negative control show that the checker detects both. External correctness
  and measurement remain separate.

## gfx1250 / MI450 (MI400 family, wave32)

- Query `mi450-isa-a0-errata` and architecture-specific `mi400` WMMA,
  TDM/named-barrier/cluster and memory-ordering pages. Confirm exact SKU,
  A0/B0 stepping and the installed toolchain's actual offload target; a
  source document mentioning `gfx1250-strict` is **not** proof the compiler
  accepts that target. Never reuse gfx950 wave64/MFMA/AGPR/PMC formulas here.
- Inspect generated **WMMA and TDM** opcodes, encoding fields, clause length,
  exec-mask preconditions, named-barrier generations/arrival/consumer order,
  cluster/workgroup mask, LDS and code-object resource limits. Disassemble
  with the encodings retained and run the existing
  `skills/kernel-wiki/scripts/check_gfx1250_errata.py` with the detected
  stepping and observed LDS usage. Resolve every FAIL; record and bound WARN
  and checks that require runtime construction. A clean scanner result does
  not prove data-race freedom or that a barrier was re-used safely.
- Scope predictions/PMC and any lower-level metric to **gfx1250**, not a
  transposed gfx950 counter name. If TDM or multi-wave coordination is
  present, require adversarial tail/late-consumer/repeated-generation tests
  from the independent verifier before promotion.

## Handoff and split ownership

Implementor records the exact command and hashes, machine-readable/scoped
ASM-effect verdict, predicted-vs-observed table, diagnostics not covered,
proposed runtime differentiating test, and reason for each refuted or retained
technique hypothesis. Evidence Owner receives only `FROZEN` candidates (built,
launched and completed on the GPU with the dispatched path confirmed,
ASM/errata reviewed by the Implementor during
[bring-up](../policies/bring-up-and-triage.md) and, once the golden is
established, public golden cases debugged against the current golden
revision; not a correctness claim),
judges correctness by running the hidden gate once on the exact binary to be
timed (a `FAIL` goes back to the Implementor with a public reproducer, not to
Evidence debugging; the Lead triages only what the Implementor cannot fix) and separately records valid unprofiled timing. It chooses the **narrowest validated PMC
capture** after the scoped ATT question, never ranks profiled time. Architect
interprets whether the mechanism supports the hypothesis; one Checkpoint
Reviewer challenges the frozen primary evidence and analysis on a proposed
exit, then Lead records a scoped outcome. Neither reviewer nor Implementor
replaces Evidence Owner's correctness or numeric record.
Collector can then preserve the positive, negative or inconclusive A/B
**as an agent optimization primitive**, linked to its exact arch, code, PMC,
measurement and contraindications. Neither source-only ideas nor ASM-only
changes are `verified-positive` primitives.

This method specifies the capability. The bounded A/B opcode-effect checker
and the gfx1250 errata scanner are existing CPU-side tools; neither is a
general gfx950 hazard/race analyzer or a hardware-free numerical simulator.
No such broader diagnostic, or automatic kernel-zoo admission, is claimed to
be installed.
