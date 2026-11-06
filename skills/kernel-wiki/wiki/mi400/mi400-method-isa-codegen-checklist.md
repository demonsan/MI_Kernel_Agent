---
{
  "id": "mi400-method-isa-codegen-checklist",
  "title": "MI400 / MI450 (gfx1250) method: ISA and code-object checklist before trusting a variant",
  "type": "technique",
  "arch": "mi400",
  "classification": "private",
  "confidence": "experimental",
  "tags": [
    "mi400",
    "mi450",
    "gfx1250",
    "method",
    "isa",
    "codegen",
    "vgpr",
    "vgpr-msb",
    "sgpr",
    "scratch",
    "spill",
    "lds",
    "occupancy",
    "s_wait",
    "exec",
    "v_cndmask",
    "branch",
    "coalescing",
    "errata",
    "代码生成"
  ],
  "ip_blocks": [
    "SQ",
    "SP",
    "LDS",
    "TA",
    "TCP"
  ],
  "sources": [
    "spg-mi400",
    "mi450-pmc-reference",
    "perfmon-mi400"
  ],
  "related": [
    "mi400-occupancy-resources",
    "mi400-gpr-banking",
    "mi400-dependency-counters",
    "mi400-instruction-latency",
    "mi400-instruction-throughput",
    "mi400-issue-arbitration",
    "mi400-scalar-pipeline",
    "mi400-lds-gl0",
    "mi400-wmma-hazards",
    "mi450-isa-a0-errata",
    "mi450-bottleneck-register-pressure",
    "mi450-bottleneck-triage",
    "mi400-method-wait-vs-contention",
    "common-method-fix-ladder"
  ]
}
---

# MI400 / MI450 (gfx1250): ISA and code-object checklist

> **Provenance and status.** The checklist shape is a method distilled from an external review of a
> public CUDA performance playbook (locator on `common-method-fix-ladder`); **NOT validated on our
> hardware**. Every gfx1250 fact is cited to an mi400-partition page (mostly SPG source-reported
> values — vendor estimates, not measurements). Where the corpus or the repository skills do not
> say how to obtain an item, the "how" is **unknown**. Wave32 only. Confidence `experimental`.

Aliases: ISA codegen checklist · codegen check · ISA dump review · disassembly checklist ·
spill check · resource usage · `python scripts/query.py --tag method --arch mi400`

## How to get the artifacts (only what is documented locally)

| Artifact | How (documented) | Where |
|---|---|---|
| Disassembly with encodings | `llvm-objdump -d --mcpu=gfx1250-strict <code-object> > kernel.dis` (A0); keep raw encodings — the errata scanner reads them | [A0 errata](mi450-isa-a0-errata.md) |
| Errata gate | `python scripts/check_gfx1250_errata.py kernel.dis --stepping a0 [--lds-bytes N] [--json]` | A0 errata |
| Build target | `gfx1250` (B0) or `gfx1250-strict` (A0); one recorded release toolchain did **not** expose `-strict`, so builds used `gfx1250` and the disassembly gate became the only defence | A0 errata; `skills/rocprof-report/reference/02-target-and-build.md` |
| Code object that actually ran | ATT code-object dumps `<pid>_gfx1250_code_object_id_*.out` | `skills/mi450-att-collect/SKILL.md` |
| VGPR / SGPR / LDS / scratch per dispatch | kernel-trace columns `VGPR_Count`, `SGPR_Count`, `LDS_Block_Size`, `Scratch_Size` — **column semantics on MI450 not confirmed**; do not carry another target's folding rule | [triage](mi450-bottleneck-triage.md) (collection notes) |
| Resource counts read from code-object metadata | **unknown** — no command is documented in the corpus or skills | — |

Hash the disassembly with the binary; a rebuild is a new identity.

## Checklist

| # | Check | gfx1250 fact to check against | Source page |
|---|---|---|---|
| 1 | **No spills, no scratch** | spill traffic is mixed with ordinary global traffic in PMC — confirm from the ISA and `Scratch_Size` (MI450 semantics unconfirmed) | [register-pressure](mi450-bottleneck-register-pressure.md) |
| 2 | **VGPR budget** | allocation in **16-VGPR blocks** out of 64 per SIMD (1024 VGPRs/SIMD); crossing a block boundary costs a whole block; up to 1024 VGPRs/wave for compute; V0–V255 direct, higher via VGPR-MSB (`S_SET_VGPR_MSB` has no extra delay, `S_SETREG MODE` does); some operands (VADDR3-4, RSRC) must be in VGPR 0–255 | [occupancy resources](mi400-occupancy-resources.md), [GPR banking](mi400-gpr-banking.md) |
| 3 | **No separate accumulator pool** | VGPR-MSB indexing *replaces* the earlier accumulation-VGPR scheme on this family; there is no AGPR budget to trade | occupancy resources |
| 4 | **SGPR** | fixed per wave (106 + 16 TTMP): **not** an occupancy lever; check only alignment (even for 64-bit, quad for >64-bit/SMEM data) | occupancy resources |
| 5 | **LDS bytes** | per-workgroup allocation in 2 KB blocks (a 1 KB figure conflicts; a third granularity appears in `LDS_ALLOC`), up to 320 KB depending on the LDS/WGP$ partition (64 KB chunks of a 384 KB pool) | occupancy resources, [LDS/GL0](mi400-lds-gl0.md) |
| 6 | **Occupancy** | waves/SIMD ≤ `floor(64 / ceil(VGPRs/16))` (inferred), capped by a wave-slot limit that is ambiguous in the source (10 vs 16, C2); source design target 5 waves/SIMD for dependent VALU chains; whether more waves fill a dependent chain on B0 is not recorded (FP32 FMA measurements left out, see [reference rates](mi400-reference-rates.md)) | occupancy resources, [throughput](mi400-instruction-throughput.md), [reference rates](mi400-reference-rates.md) |
| 7 | **Global/buffer access width and coalescing** | single-cycle iff the 32 addresses fall at most one per partition across the 4 probes (partition→address mapping **not stated** — do not infer it); 1 cycle per VGPR address component; stores add 1 clock per DWORD of data; a SOFFSET bank conflict doubles issue to 2 cycles | throughput |
| 8 | **LDS width and pitch vs banks** | 64 banks × 4 B, bank = `ADDR[7:2]`, a 256 B stride puts all lanes in one bank; check padding against **both** producer and consumer; `DS_LOAD_B96/B128` independent repeat 2 vs 1 for B32/B64; `DS_ADD_F32` has one unit per CU (repeat 96). **Segments (B0 d01-3, measured 2026-11-06c):** the allocation's 64 KB windows are LDS segments; waves of the two SIMD-parity groups only overlap on different segments (b128 peak 256 → 511 B/clk/WGP), so check which 64 KB window each wave group's hot buffer lands in, and keep TDM/async destination rings out of the segment that `ds_store`s hit; give a TDM ring at least as many slots as TDM ops in flight per wave (two in-flight ops of one wave to the same bytes are not ordered). **Pipes (measured 2026-11-06d):** the two parity groups are the two LDS pipes, each capped at one load instruction-slot per clock (b128 256 B/clk, st128 171) — so also check that LDS-heavy waves exist on **both** SIMD parities (a role split by wave index can land all LDS work on one pipe; `HW_ID1[9:8]` tells), that each pipe's hot buffer sits in its own 64 KB window, and that TDM / async producer waves are not on the parity of the busiest `ds_store` / `ds_load` waves. For TDM throughput, inspect the issue loop: the same semantics compiled two ways gave 42 vs 61 B/clk per 8 KB stream | LDS/GL0, throughput, [reference rates](mi400-reference-rates.md) § Follow-up 2026-11-06c, § Follow-up 2026-11-06d |
| 9 | **Wait placement** | per-type counters (`LOADcnt`, `STOREcnt`, `DScnt`, `KMcnt`, `XCNT`, `ASYNCcnt`, `TENSORcnt`); `S_WAITCNT` (no suffix) is deprecated and acts like `S_WAIT_IDLE`; `S_WAIT_*CNT N` also waits `XCNT N`; partial `KMcnt` waits on SMEM are incorrect (only `0`); `S_WAIT_XCNT` cannot observe TDM | [dependency counters](mi400-dependency-counters.md) |
| 10 | **Loads hoisted ahead of use** | dependent `S_LOAD_B32` repeat ~29 and SALU→SMEM ~8 cycles (no forwarding): hoist and batch scalar loads; `VALU ⇒ VGPR ⇒ VMEM` costs 16 wait states for **any** VGPR — group memory instructions rather than interleaving them with dependent VALU; a load must not be hoisted above a dynamic branch by the compiler (check) | [instruction latency](mi400-instruction-latency.md), throughput, [scalar pipeline](mi400-scalar-pipeline.md) |
| 11 | **Branch vs select for short conditionals** | `V_CMP`/carry-out → `v_cndmask`/carry-in is a 0-wait-state fast-forward; `V_CMPX` → any VALU is 0; SALU writing EXEC adds 1 cycle and invalidates the VALU source cache; branch not taken 3, taken 9+ (IS hit) or 24 (IS miss); EXEC==0 skipping is opportunistic (never for WMMA or TDM) and the doc recommends `CBRANCH` for more than a few instructions | instruction latency, [issue arbitration](mi400-issue-arbitration.md) |
| 12 | **No lane loop around single-wave work** | `TENSOR_*` (TDM) ops ignore EXEC — a lane predicate does not make them single-lane, so a waterfall loop around one would re-issue it (inferred from the EXEC rule); `VALU ⇒ EXEC ⇒ v_readfirstlane` costs 16 wait states and `READLANE/READFIRSTLANE` act as EXEC changes (+1) — check that wave-uniform work is scalar and outside any lane loop | dependency counters, instruction latency |
| 13 | **Accumulation order / FMA contraction** | whether the gfx1250 compiler reorders FP accumulation or contracts mul+add: **unknown**; WMMA dependent-chain rules are in [WMMA hazards](mi400-wmma-hazards.md) | WMMA hazards |
| 14 | **Compile-time tile/trip counts; nothing folded** | one recorded case: a serial FMA chain of 4096 iterations was algebraically folded to one `v_fma_f32` — count the instructions per iteration before trusting any loop | A0 errata |
| 15 | **A0 errata** | run the errata scanner; static scanning cannot check run-time rules (EXEC≠0 inside clauses, descriptor fields) | A0 errata |

## Output

Per frozen candidate: hashes, the scanner output, and this table with ✅/❌/unknown plus the ISA
lines that prove each verdict. A failed row goes to `common-method-fix-ladder`.

## Gaps

- Reading VGPR/SGPR/LDS/scratch from the code object without a profiler run: **unknown**
  (searched: this partition's register-pressure/triage/A0-errata pages,
  `skills/rocprof-report/reference/{02,03,05,09}`, `skills/mi450-att-collect/SKILL.md`).
- Kernel-trace column semantics on MI450: **unconfirmed** (triage collection notes; validation
  runbook item `M6-trace`).
