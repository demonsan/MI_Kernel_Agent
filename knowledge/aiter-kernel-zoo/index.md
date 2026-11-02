# AITER kernel source inventory — pinned snapshot

Local upstream: `ROCm/aiter` commit `475cf0f607d71010a02288094f20e97254d7d2d2`. Generated from 5455 tracked paths and local file Git history.

> **Scope:** These are **source candidates / dispatch adapters / ASM registry CSVs**, not GPU entry-point symbols or proven runtime coverage. A source grouped as `unresolved` has no arch in its *path*; it is **not** an absence claim for gfx950/gfx1250. A path containing gfx950 only proves the source is labelled for that target, not that it compiled, launched or passed. Origin PR = earliest file-addition commit with a PR number in its subject (when history exists); latest PR = most recent touching commit bearing a PR number. Both link to the upstream pull request and are **provenance**, not an endorsement of all code in the file. The `arch_text_hints` CSV field contains literal gfx tokens from source, including possibly comments/negative guards, and is NOT support evidence. No inferred PR numbers. Former/renamed files outside HEAD and embedded binary `.co` objects are not individual rows. The [machine-readable source table](<sources.csv>) gives exact path, SHA, evidence level and unresolved entries.

## Coverage

| Class | Candidate files |
|---|---:|
| attention | 296 |
| gemm | 234 |
| moe | 261 |
| normalization | 31 |
| quantization | 21 |
| communication | 14 |
| sampling-topk | 26 |
| rope-position | 30 |
| convolution | 20 |
| fusion-activation | 33 |
| cache-layout | 7 |
| other-kernel | 99 |

Total: **1072** candidate paths; explicit gfx942/gfx950/gfx1250 path tags: gfx942=66, gfx950=122, gfx1250=78; unresolved path architecture=806.

## Browse by operator and architecture

For each family × arch group below, PRs are taken from the representative path’s actual local git history. Explore the complete table before selecting a source: one family contains many distinct subkernels and backends.

### attention

| Architecture (path evidence) | Source candidates | Representative kernel source | Origin PR | Latest PR |
|---|---:|---|---|---|
| `gfx1250` | 25 | [source](<../../../aiter/aiter/ops/flydsl/kernels/mla_gfx1250/mla_common.py>) `mla_common.py` (FlyDSL, implementation-candidate) | [#4862](https://github.com/ROCm/aiter/pull/4862) | [#4862](https://github.com/ROCm/aiter/pull/4862) |
| `gfx942` | 10 | [source](<../../../aiter/aiter/ops/flydsl/fmha_bwd_gfx942.py>) `fmha_bwd_gfx942.py` (FlyDSL, python-kernel-or-dispatch) | [#4875](https://github.com/ROCm/aiter/pull/4875) | [#4875](https://github.com/ROCm/aiter/pull/4875) |
| `gfx950` | 28 | [source](<../../../aiter/aiter/ops/flydsl/kernels/fmha_gfx950/op_lds.py>) `op_lds.py` (FlyDSL, implementation-candidate) | [#5326](https://github.com/ROCm/aiter/pull/5326) | [#5476](https://github.com/ROCm/aiter/pull/5476) |
| `unresolved` | 233 | [source](<../../../aiter/csrc/kernels/mha_common.cu>) `mha_common.cu` (HIP/C++, implementation-candidate) | [#263](https://github.com/ROCm/aiter/pull/263) | [#263](https://github.com/ROCm/aiter/pull/263) |

### gemm

| Architecture (path evidence) | Source candidates | Representative kernel source | Origin PR | Latest PR |
|---|---:|---|---|---|
| `gfx1250` | 29 | [source](<../../../aiter/aiter/ops/flydsl/gemm_a16w16_gfx1250.py>) `gemm_a16w16_gfx1250.py` (FlyDSL, python-kernel-or-dispatch) | [#2725](https://github.com/ROCm/aiter/pull/2725) | [#5430](https://github.com/ROCm/aiter/pull/5430) |
| `gfx942` | 18 | [source](<../../../aiter/csrc/opus_gemm/include/gfx942/opus_gemm_arch_gfx942.cuh>) `opus_gemm_arch_gfx942.cuh` (Opus, kernel-template-or-helper) | [#3491](https://github.com/ROCm/aiter/pull/3491) | [#4961](https://github.com/ROCm/aiter/pull/4961) |
| `gfx950` | 32 | [source](<../../../aiter/aiter/ops/flydsl/batched_gemm_a8w8_gfx950.py>) `batched_gemm_a8w8_gfx950.py` (FlyDSL, python-kernel-or-dispatch) | [#5896](https://github.com/ROCm/aiter/pull/5896) | [#5896](https://github.com/ROCm/aiter/pull/5896) |
| `unresolved` | 155 | [source](<../../../aiter/aiter/ops/triton/gmm.py>) `gmm.py` (Triton, python-kernel-or-dispatch) | [#1072](https://github.com/ROCm/aiter/pull/1072) | [#4403](https://github.com/ROCm/aiter/pull/4403) |

### moe

| Architecture (path evidence) | Source candidates | Representative kernel source | Origin PR | Latest PR |
|---|---:|---|---|---|
| `gfx1250` | 14 | [source](<../../../aiter/aiter/ops/flydsl/grouped_moe_gfx1250.py>) `grouped_moe_gfx1250.py` (FlyDSL, python-kernel-or-dispatch) | [#3460](https://github.com/ROCm/aiter/pull/3460) | [#5814](https://github.com/ROCm/aiter/pull/5814) |
| `gfx942` | 37 | [source](<../../../aiter/aiter/ops/flydsl/fused_moe_gfx942.py>) `fused_moe_gfx942.py` (FlyDSL, python-kernel-or-dispatch) | [#3987](https://github.com/ROCm/aiter/pull/3987) | [#3987](https://github.com/ROCm/aiter/pull/3987) |
| `gfx950` | 59 | [source](<../../../aiter/aiter/ops/flydsl/kernels/comm_fused_moe/gfx950/a8w4/atomic.py>) `atomic.py` (FlyDSL, implementation-candidate) | [#4985](https://github.com/ROCm/aiter/pull/4985) | [#4985](https://github.com/ROCm/aiter/pull/4985) |
| `unresolved` | 151 | [source](<../../../aiter/csrc/opus_moe/opus_moe.cu>) `opus_moe.cu` (Opus, implementation-candidate) | [#3856](https://github.com/ROCm/aiter/pull/3856) | [#4723](https://github.com/ROCm/aiter/pull/4723) |

### normalization

| Architecture (path evidence) | Source candidates | Representative kernel source | Origin PR | Latest PR |
|---|---:|---|---|---|
| `gfx1250` | 2 | [source](<../../../aiter/aiter/ops/triton/_gluon_kernels/gfx1250/norm/fused_rmsnorm_add.py>) `fused_rmsnorm_add.py` (Gluon, implementation-candidate) | [#3444](https://github.com/ROCm/aiter/pull/3444) | [#3444](https://github.com/ROCm/aiter/pull/3444) |
| `unresolved` | 29 | [source](<../../../aiter/csrc/kernels/groupnorm.cu>) `groupnorm.cu` (HIP/C++, implementation-candidate) | [#1742](https://github.com/ROCm/aiter/pull/1742) | [#3875](https://github.com/ROCm/aiter/pull/3875) |

### quantization

| Architecture (path evidence) | Source candidates | Representative kernel source | Origin PR | Latest PR |
|---|---:|---|---|---|
| `gfx1250` | 1 | [source](<../../../aiter/aiter/ops/triton/_gluon_kernels/gfx1250/quant/fused_mxfp4_quant.py>) `fused_mxfp4_quant.py` (Gluon, implementation-candidate) | [#3093](https://github.com/ROCm/aiter/pull/3093) | [#5572](https://github.com/ROCm/aiter/pull/5572) |
| `unresolved` | 20 | [source](<../../../aiter/csrc/kernels/quant_mxfp4.cu>) `quant_mxfp4.cu` (HIP/C++, implementation-candidate) | [#2976](https://github.com/ROCm/aiter/pull/2976) | [#4958](https://github.com/ROCm/aiter/pull/4958) |

### communication

| Architecture (path evidence) | Source candidates | Representative kernel source | Origin PR | Latest PR |
|---|---:|---|---|---|
| `gfx1250` | 1 | [source](<../../../aiter/csrc/kernels/custom_all_reduce_gfx1250.cu>) `custom_all_reduce_gfx1250.cu` (HIP/C++, implementation-candidate) | [#4153](https://github.com/ROCm/aiter/pull/4153) | [#4233](https://github.com/ROCm/aiter/pull/4233) |
| `unresolved` | 13 | [source](<../../../aiter/aiter/ops/triton/comms/iris.py>) `iris.py` (Triton, python-kernel-or-dispatch) | [#1464](https://github.com/ROCm/aiter/pull/1464) | [#5545](https://github.com/ROCm/aiter/pull/5545) |

### sampling-topk

| Architecture (path evidence) | Source candidates | Representative kernel source | Origin PR | Latest PR |
|---|---:|---|---|---|
| `gfx942` | 1 | [source](<../../../aiter/hsa/gfx942/topksoftmax/topksoftmax.csv>) `topksoftmax.csv` (ASM-registry, asm-config) | [#1887](https://github.com/ROCm/aiter/pull/1887) | [#4454](https://github.com/ROCm/aiter/pull/4454) |
| `gfx950` | 1 | [source](<../../../aiter/hsa/gfx950/topksoftmax/topksoftmax.csv>) `topksoftmax.csv` (ASM-registry, asm-config) | [#1887](https://github.com/ROCm/aiter/pull/1887) | [#4454](https://github.com/ROCm/aiter/pull/4454) |
| `unresolved` | 24 | [source](<../../../aiter/aiter/ops/triton/topk.py>) `topk.py` (Triton, python-kernel-or-dispatch) | [#458](https://github.com/ROCm/aiter/pull/458) | [#5545](https://github.com/ROCm/aiter/pull/5545) |

### rope-position

| Architecture (path evidence) | Source candidates | Representative kernel source | Origin PR | Latest PR |
|---|---:|---|---|---|
| `unresolved` | 30 | [source](<../../../aiter/aiter/ops/triton/rope/rope.py>) `rope.py` (Triton, python-kernel-or-dispatch) | [#1638](https://github.com/ROCm/aiter/pull/1638) | [#5314](https://github.com/ROCm/aiter/pull/5314) |

### convolution

| Architecture (path evidence) | Source candidates | Representative kernel source | Origin PR | Latest PR |
|---|---:|---|---|---|
| `gfx950` | 2 | [source](<../../../aiter/aiter/ops/flydsl/kernels/conv/conv3d_gfx950_utils.py>) `conv3d_gfx950_utils.py` (FlyDSL, implementation-candidate) | [#5370](https://github.com/ROCm/aiter/pull/5370) | [#5370](https://github.com/ROCm/aiter/pull/5370) |
| `unresolved` | 18 | [source](<../../../aiter/aiter/ops/triton/conv/_utils.py>) `_utils.py` (Triton, python-kernel-or-dispatch) | [#2886](https://github.com/ROCm/aiter/pull/2886) | [#4869](https://github.com/ROCm/aiter/pull/4869) |

### fusion-activation

| Architecture (path evidence) | Source candidates | Representative kernel source | Origin PR | Latest PR |
|---|---:|---|---|---|
| `gfx1250` | 2 | [source](<../../../aiter/aiter/ops/triton/_gluon_kernels/gfx1250/fusions/fused_kv_cache.py>) `fused_kv_cache.py` (Gluon, implementation-candidate) | [#2888](https://github.com/ROCm/aiter/pull/2888) | [#4403](https://github.com/ROCm/aiter/pull/4403) |
| `unresolved` | 31 | [source](<../../../aiter/csrc/kernels/fused_qk_norm.cu>) `fused_qk_norm.cu` (HIP/C++, implementation-candidate) | [#2442](https://github.com/ROCm/aiter/pull/2442) | [#4958](https://github.com/ROCm/aiter/pull/4958) |

### cache-layout

| Architecture (path evidence) | Source candidates | Representative kernel source | Origin PR | Latest PR |
|---|---:|---|---|---|
| `unresolved` | 7 | [source](<../../../aiter/aiter/ops/triton/kv_cache.py>) `kv_cache.py` (Triton, python-kernel-or-dispatch) | [#2492](https://github.com/ROCm/aiter/pull/2492) | [#5545](https://github.com/ROCm/aiter/pull/5545) |

### other-kernel

| Architecture (path evidence) | Source candidates | Representative kernel source | Origin PR | Latest PR |
|---|---:|---|---|---|
| `gfx1250` | 4 | [source](<../../../aiter/aiter/ops/flydsl/kernels/gfx1250_cluster.py>) `gfx1250_cluster.py` (FlyDSL, implementation-candidate) | [#4402](https://github.com/ROCm/aiter/pull/4402) | [#4849](https://github.com/ROCm/aiter/pull/4849) |
| `unresolved` | 95 | [source](<../../../aiter/aiter/ops/opus/_arch.py>) `_arch.py` (Opus, python-kernel-or-dispatch) | [#2945](https://github.com/ROCm/aiter/pull/2945) | [#4961](https://github.com/ROCm/aiter/pull/4961) |

## Per-source architecture and PR pages

Every indexed candidate is listed in its operator page with the path-level architecture evidence, backend, origin/last-touch PR and commit. These pages are for discovery, not proof of runtime dispatch or readiness for Opus porting.

- [attention (296 sources)](<categories/attention.md>)
- [gemm (234 sources)](<categories/gemm.md>)
- [moe (261 sources)](<categories/moe.md>)
- [normalization (31 sources)](<categories/normalization.md>)
- [quantization (21 sources)](<categories/quantization.md>)
- [communication (14 sources)](<categories/communication.md>)
- [sampling-topk (26 sources)](<categories/sampling-topk.md>)
- [rope-position (30 sources)](<categories/rope-position.md>)
- [convolution (20 sources)](<categories/convolution.md>)
- [fusion-activation (33 sources)](<categories/fusion-activation.md>)
- [cache-layout (7 sources)](<categories/cache-layout.md>)
- [other-kernel (99 sources)](<categories/other-kernel.md>)

- [Directory/stem-level kernel source groups (not GPU symbols)](<groups.md>)
- [Path-unresolved files containing gfx tokens — review queue, NOT support evidence](<arch-review.md>)

## How to interpret this first pass

- **Architecture refinement is mandatory.** Inspect public Python routing, build target guards, architecture-specific `csrc/` sources and ASM CSV before producing a kernel × arch porting card. Explicit path names are strong *inventory* hints, not device tests.
- **Do not infer a missing kernel from no literal name.** A concept can hide under a wrapper or a different backend. Record the exact paths, aliases, search terms and Git range before claiming it absent.
- **PRs are historical links, not performance evidence.** Some touching PRs are fixes or refactors. Check their diff, exact source revision, and tests before calling a feature “introduced” or “optimized” by that PR.
- **Potential duplicates are separate**: Triton/Gluon, FlyDSL, CK, ASM, HIP and Opus implementations may expose one public API with different semantic support. Do not count every header/dispatcher as one distinct implemented GPU kernel.
- **No Opus rewrite is implied here.** Before porting, build an exact feature matrix (dtype, shape, stride, layout, masking, semantics, arch/stepping, source PR and tests). Each Opus port is a new versioned candidate, not an automatically portable translation.
