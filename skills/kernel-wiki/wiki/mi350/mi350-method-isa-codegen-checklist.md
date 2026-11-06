---
{
  "id": "mi350-method-isa-codegen-checklist",
  "title": "MI350 / gfx950 method: ISA and code-object checklist before trusting a variant",
  "type": "technique",
  "arch": "mi350",
  "classification": "private",
  "confidence": "experimental",
  "tags": [
    "mi350",
    "gfx950",
    "cdna4",
    "method",
    "isa",
    "codegen",
    "vgpr",
    "agpr",
    "sgpr",
    "scratch",
    "spill",
    "lds",
    "occupancy",
    "waitcnt",
    "exec",
    "v_cndmask",
    "branch",
    "access-width",
    "代码生成"
  ],
  "ip_blocks": [
    "SQ",
    "SIMD",
    "LDS",
    "VMEM"
  ],
  "sources": [
    "cdna4-isa",
    "mi350-architecture",
    "mi350-rocm-pmc-reference"
  ],
  "related": [
    "mi350-isa-register-resources",
    "mi350-arch-registers-occupancy",
    "mi350-bottleneck-register-pressure",
    "mi350-bottleneck-triage",
    "mi350-isa-waitcnt-hazards",
    "mi350-isa-wave64-state",
    "mi350-isa-mfma-layouts",
    "mi350-isa-instruction-index",
    "mi350-arch-lds",
    "mi350-arch-vector-l1",
    "mi350-method-wait-vs-contention",
    "common-method-fix-ladder"
  ]
}
---

# MI350 / gfx950: ISA and code-object checklist

> **Provenance and status.** The checklist *shape* is a method distilled from an external review
> of a public CUDA performance playbook (see `common-method-fix-ladder` for the locator) and is
> **NOT validated on our hardware**. Every gfx950 fact below is cited to an mi350 page; where the
> corpus or the repository skills do not say how to obtain an item, the "how" is marked
> **unknown**. Confidence `experimental`.

Aliases: ISA codegen checklist · codegen check · ISA dump review · disassembly checklist ·
spill check · resource usage · `python scripts/query.py --tag method --arch mi350`

## How to get the artifacts (only what is documented locally)

| Artifact | How (documented) | Where it is documented |
|---|---|---|
| Emitted assembly | `hipcc … --offload-arch=gfx950 -save-temps` → `<name>-hip-amdgcn-amd-amdhsa-gfx950.s`; one temps dir per build | `skills/rocprof-report/reference/02-target-and-build.md` |
| Disassembly of a shipped library | `llvm-objcopy -O binary --only-section=.hip_fatbin` → `clang-offload-bundler -unbundle … --gfx950` → `llvm-objdump -d` on the unbundled code object (tool under `/opt/rocm-<ver>/llvm/bin/`) | same reference |
| Kernel symbol | `rocprofv3 --kernel-trace` `Kernel_Name`, or `llvm-readelf -sW <code-object>` | same reference |
| VGPR / AGPR / SGPR / LDS / scratch per dispatch | rocprofv3 1.1.0 kernel-trace columns `VGPR_Count`, `Accum_VGPR_Count`, `SGPR_Count`, `LDS_Block_Size`, `Scratch_Size` — with the gfx950 folding rules below | [triage](mi350-bottleneck-triage.md) (collection notes), [register-pressure](mi350-bottleneck-register-pressure.md) |
| Compiler occupancy prediction | the compiler's "Occupancy [waves/SIMD]" remark (a predicted upper bound) | [register-pressure](mi350-bottleneck-register-pressure.md) |
| Code-object metadata fields (e.g. `.vgpr_count`) read directly | **Worked 2026-11-06** (mi355-gpu-53, module `rocm/7.0.2`, tools in `$ROCM_PATH/llvm/bin`): from a built executable `llvm-objcopy --dump-section=.hip_fatbin=x.fatbin <exe>` → `clang-offload-bundler --list --type=o --input=x.fatbin` (lists `hipv4-amdgcn-amd-amdhsa--gfx950`) → `clang-offload-bundler --unbundle --type=o --input=x.fatbin --targets=hipv4-amdgcn-amd-amdhsa--gfx950 --output=x.co` → `llvm-readelf --notes x.co`, which prints per kernel `.name`, `.vgpr_count`, `.agpr_count`, `.sgpr_count`, `.vgpr_spill_count`, `.sgpr_spill_count`, `.group_segment_fixed_size` (static LDS only), `.private_segment_fixed_size` (scratch bytes/lane). From source: `hipcc --offload-arch=gfx950 --offload-device-only --no-gpu-bundle-output -o x.co src.cpp`, then the same `llvm-readelf --notes`; or compile with `-Rpass-analysis=kernel-resource-usage` (remarks: TotalSGPRs, VGPRs, AGPRs, ScratchSize, Occupancy, spills — agreed with the notes on the kernel checked). `roc-obj` failed on that node (Perl `File::Which` missing). On rocprofv3 1.0.0 the trace showed `VGPR_Count` = align8(`.vgpr_count`) ÷ 2 and `SGPR_Count` = align16(`.sgpr_count`) for 4 kernels (e.g. 34 → 20, 6 → 4; 18 → 32, 8 → 16); the recorded "×2" relation holds only for multiples of 8. Evidence outside Git: `_perf_ref/mi355/20261106/raw/p17_coobj_commands.txt` | register-pressure; this row |

Hash the `.s`/disassembly together with the binary; a rebuild is a new identity.

## Checklist

| # | Check | gfx950 fact to check against | Source page |
|---|---|---|---|
| 1 | **No spills, no scratch** | `Scratch_Size` is bytes per lane; `> 0` means spills/private memory; confirm spills in the ISA | register-pressure, triage |
| 2 | **VGPR + AGPR budget** | Arch VGPR and AGPR share one pool: ≤512 per wave, ≤256 each, granule 8; waves/SIMD = `min(8, floor(512 / align8(align4(ArchVGPR) + AGPR)))`; the rocprofv3 1.1.0 trace reports the pool **halved** (use `2 × (VGPR_Count + Accum_VGPR_Count)`); 64-bit operands need even-aligned VGPRs | register-pressure, [ISA resources](mi350-isa-register-resources.md) |
| 3 | **SGPR budget** | a separate limit (16–102 per wave in units of 16); the formula in #2 does not cover it; stage-0 observed residency 6 at 108 SGPRs where the remark said 7 | register-pressure, ISA resources |
| 4 | **LDS bytes** | per-CU 160 KB (a 126 KB value conflicts in one table), allocation in 1280 B blocks, 1280 B aligned; `LDS_Block_Size` in the trace is **static LDS only** (dynamic LDS comes from launch args / code object) | [LDS](mi350-arch-lds.md), ISA resources, triage |
| 5 | **Occupancy** | capacity 8 wave slots/SIMD, 32/CU; the remark is an upper bound; actual residency needs `SQ_LEVEL_WAVES_ACCUM`/`GRBM_GUI_ACTIVE` or ATT | [registers/occupancy](mi350-arch-registers-occupancy.md), register-pressure |
| 6 | **Global/buffer access width as designed** | read the `global_load_*`/`buffer_load_*` dword width in the ISA; the `coalescing` metric is exact only for dword accesses (width-blind otherwise) | [memory-bound](mi350-bottleneck-memory-bound.md) |
| 7 | **Direct global→LDS path engaged when intended** | `GLOBAL_LOAD_LDS_DWORD{,X2,X3,X4}` / `BUFFER_LOAD_DWORD* … LDS=1` in the ISA; counter check `lds_dma_waves` (buffer **and** flat terms) | LDS, memory-bound |
| 8 | **LDS access width and pitch vs banks** | 64 banks × 4 B; conflict-free cost differs per width (rd32 2, rd64 2, rd128 4, wr32 2, wr64 4, wr128 8 cycles; "human-confirmed design property"); write bandwidth is not doubled (64/85/102 B/cycle/CU for dword×1/2/4); check the padding against **both** the producer's and the consumer's pattern; no bank-index function is published, so do not derive a stride rule beyond what the pages state | [pipeline-stalls](mi350-bottleneck-pipeline-stalls.md), LDS |
| 9 | **`s_waitcnt` placement** | VM_CNT (6 bit) and LGKM_CNT (4 bit); waits are "≤ threshold"; FLAT increments both and needs zero targets; SMEM may return out of order (zero target); `S_BARRIER` does not drain memory counters — wait first. The compiler may degrade waits to `vmcnt(0)`: only the ISA/ATT shows it | [waitcnt/hazards](mi350-isa-waitcnt-hazards.md), pipeline-stalls |
| 10 | **Loads hoisted ahead of use, but not above a dynamic branch** | check the distance between each load and its first wait/consumer in the hot loop; a manual hoist across a data-dependent loop is a source change (fix ladder rung 1). GEAK note: a prefetch/hoist that leaves the ISA byte-identical measured ~1.00× | pipeline-stalls |
| 11 | **Branch vs select for short conditionals** | EXEC does not affect SALU/branches; with EXEC = 0 the hardware **still issues** vector instructions (the doc recommends `S_CBRANCH`/VSKIP); VCC is an implicit scalar source and consumes the per-instruction SGPR-source limit (relevant for `v_cndmask`); software wait states after VALU writes of VCC/EXEC are in the hazard table | [wave64 state](mi350-isa-wave64-state.md), [instruction index](mi350-isa-instruction-index.md), waitcnt/hazards |
| 12 | **No EXEC-mask lane loop around single-wave work** | MFMA/SMFMAC ignore per-lane EXEC (all lanes execute), so an EXEC tail mask is not matrix padding; a waterfall loop around a wave-uniform operation multiplies its cost — check that wave-uniform work is not inside such a loop. Branch/divergence cost numbers for gfx950: **unknown** in the corpus | [MFMA layouts](mi350-isa-mfma-layouts.md), wave64 state |
| 13 | **Accumulation order / FMA contraction** | MFMA accumulator chains and C/D register groups are in the layouts page; whether the gfx950 compiler reorders FP accumulation or contracts mul+add by default: **unknown** — read the ISA | MFMA layouts |
| 14 | **MFMA hazards and opcode choice** | Required Waits are per producer/consumer condition, not one latency; classical fp8_fp8 opcodes reach only half the f8f6f4 peak (stage-0) | waitcnt/hazards, [compute-bound](mi350-bottleneck-compute-bound.md) |
| 15 | **Compile-time tile/trip counts** | confirm the hot loop is unrolled as designed (instruction count per iteration) | method (no gfx950-specific page) |

## Output

Record per frozen candidate: the hashes, the table above with ✅/❌/unknown per row and the ISA
line numbers that prove each verdict. A codegen claim without the ISA line is not a claim. If a
row fails, go to the fix ladder (`common-method-fix-ladder`).

## Gaps

- How to read code-object metadata directly (VGPR/SGPR/LDS/scratch) without a profiler run:
  **closed 2026-11-06** for ROCm 7.0.2 — `llvm-readelf --notes` on the unbundled code object, or the
  `-Rpass-analysis=kernel-resource-usage` remark (commands in the artifacts table above). Dynamic LDS
  is a launch argument and is not in the code object. Re-check the commands on other ROCm versions.
- VALU, SALU, SMEM and VMEM issue rates for gfx950: not in the vendor-derived mi350 pages (searched
  mi350-isa-*, mi350-arch-*), but **measured 2026-11-06 (grade M, one MI355X, PCI `0000:15:00.0` on
  mi355-gpu-53, ROCm 7.0.2, clocks not controlled, shared node)** — see the issue rows of
  [reference rates](mi350-reference-rates.md): e.g. `v_fma_f32` 0.452 and `v_pk_fma_f32` 0.242
  instructions/cycle/SIMD at 8 waves/SIMD, one VALU instruction per ≈5.1–5.3 cycles for a single wave
  (dependent or not), all F32/F16 transcendentals one per 8.08 cycles per SIMD, ≈1 SALU/cycle/CU,
  `global_load_dword` ≈0.24 and `s_load_dword` ≈0.65 instructions/cycle/CU. Use them to check whether a
  hot loop's instruction mix (row 15) is issue-bound before reading counters.
- Branch-taken / not-taken costs for gfx950: **not found** in the mi350 pages (searched mi350-isa-*,
  mi350-arch-*) and not measured; measure if a decision depends on them.
