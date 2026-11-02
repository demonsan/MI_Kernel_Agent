# sampling-topk — source-level candidates by architecture

Pinned ROCm/aiter `475cf0f607d71010a02288094f20e97254d7d2d2`. [Back to overview](<../index.md>). Listed architecture is only an explicit path tag or unresolved. PR links come from the local file Git history.

## gfx942 (1)

| Backend | File / role | Origin PR | Latest touching PR |
|---|---|---|---|
| ASM-registry | [source](<../../../../aiter/hsa/gfx942/topksoftmax/topksoftmax.csv>) `hsa/gfx942/topksoftmax/topksoftmax.csv` (asm-config) | [#1887](https://github.com/ROCm/aiter/pull/1887) | [#4454](https://github.com/ROCm/aiter/pull/4454) |

## gfx950 (1)

| Backend | File / role | Origin PR | Latest touching PR |
|---|---|---|---|
| ASM-registry | [source](<../../../../aiter/hsa/gfx950/topksoftmax/topksoftmax.csv>) `hsa/gfx950/topksoftmax/topksoftmax.csv` (asm-config) | [#1887](https://github.com/ROCm/aiter/pull/1887) | [#4454](https://github.com/ROCm/aiter/pull/4454) |

## unresolved (24)

| Backend | File / role | Origin PR | Latest touching PR |
|---|---|---|---|
| FlyDSL | [source](<../../../../aiter/aiter/ops/flydsl/kernels/topk/radix_topk_one_block.py>) `aiter/ops/flydsl/kernels/topk/radix_topk_one_block.py` (implementation-candidate) | [#5363](https://github.com/ROCm/aiter/pull/5363) | [#5363](https://github.com/ROCm/aiter/pull/5363) |
| FlyDSL | [source](<../../../../aiter/aiter/ops/flydsl/kernels/topk/topk_per_row_argmax.py>) `aiter/ops/flydsl/kernels/topk/topk_per_row_argmax.py` (implementation-candidate) | [#5363](https://github.com/ROCm/aiter/pull/5363) | [#5703](https://github.com/ROCm/aiter/pull/5703) |
| FlyDSL | [source](<../../../../aiter/aiter/ops/flydsl/kernels/topk/topk_per_row_decode.py>) `aiter/ops/flydsl/kernels/topk/topk_per_row_decode.py` (implementation-candidate) | [#5363](https://github.com/ROCm/aiter/pull/5363) | [#5363](https://github.com/ROCm/aiter/pull/5363) |
| FlyDSL | [source](<../../../../aiter/aiter/ops/flydsl/kernels/topk/topk_per_row_decode_persistent.py>) `aiter/ops/flydsl/kernels/topk/topk_per_row_decode_persistent.py` (implementation-candidate) | [#5363](https://github.com/ROCm/aiter/pull/5363) | [#5363](https://github.com/ROCm/aiter/pull/5363) |
| FlyDSL | [source](<../../../../aiter/aiter/ops/flydsl/kernels/topk/topk_per_row_radix_stream.py>) `aiter/ops/flydsl/kernels/topk/topk_per_row_radix_stream.py` (implementation-candidate) | [#5363](https://github.com/ROCm/aiter/pull/5363) | [#5363](https://github.com/ROCm/aiter/pull/5363) |
| FlyDSL | [source](<../../../../aiter/aiter/ops/flydsl/kernels/topk/topk_per_row_small_k.py>) `aiter/ops/flydsl/kernels/topk/topk_per_row_small_k.py` (implementation-candidate) | [#5363](https://github.com/ROCm/aiter/pull/5363) | [#5363](https://github.com/ROCm/aiter/pull/5363) |
| FlyDSL | [source](<../../../../aiter/aiter/ops/flydsl/topk/topk_per_row.py>) `aiter/ops/flydsl/topk/topk_per_row.py` (python-kernel-or-dispatch) | [#5363](https://github.com/ROCm/aiter/pull/5363) | [#5363](https://github.com/ROCm/aiter/pull/5363) |
| FlyDSL | [source](<../../../../aiter/aiter/ops/flydsl/topk/topk_per_row_argmax.py>) `aiter/ops/flydsl/topk/topk_per_row_argmax.py` (python-kernel-or-dispatch) | [#5363](https://github.com/ROCm/aiter/pull/5363) | [#5703](https://github.com/ROCm/aiter/pull/5703) |
| FlyDSL | [source](<../../../../aiter/aiter/ops/flydsl/topk/topk_per_row_small_k.py>) `aiter/ops/flydsl/topk/topk_per_row_small_k.py` (python-kernel-or-dispatch) | [#5363](https://github.com/ROCm/aiter/pull/5363) | [#5363](https://github.com/ROCm/aiter/pull/5363) |
| HIP/C++ | [source](<../../../../aiter/csrc/kernels/sample_kernels.cu>) `csrc/kernels/sample_kernels.cu` (implementation-candidate) | [#1117](https://github.com/ROCm/aiter/pull/1117) | [#4594](https://github.com/ROCm/aiter/pull/4594) |
| HIP/C++ | [source](<../../../../aiter/csrc/kernels/topk_gating/topk_sigmoid.cu>) `csrc/kernels/topk_gating/topk_sigmoid.cu` (implementation-candidate) | [#4460](https://github.com/ROCm/aiter/pull/4460) | [#4958](https://github.com/ROCm/aiter/pull/4958) |
| HIP/C++ | [source](<../../../../aiter/csrc/kernels/topk_gating/topk_softmax.cu>) `csrc/kernels/topk_gating/topk_softmax.cu` (implementation-candidate) | [#4460](https://github.com/ROCm/aiter/pull/4460) | [#4958](https://github.com/ROCm/aiter/pull/4958) |
| HIP/C++ | [source](<../../../../aiter/csrc/kernels/topk_gating/topk_sqrtsoftplus.cu>) `csrc/kernels/topk_gating/topk_sqrtsoftplus.cu` (implementation-candidate) | [#4460](https://github.com/ROCm/aiter/pull/4460) | [#4958](https://github.com/ROCm/aiter/pull/4958) |
| HIP/C++ | [source](<../../../../aiter/csrc/kernels/topk_gating_kernels.cu>) `csrc/kernels/topk_gating_kernels.cu` (implementation-candidate) | [#3067](https://github.com/ROCm/aiter/pull/3067) | [#4958](https://github.com/ROCm/aiter/pull/4958) |
| HIP/C++ | [source](<../../../../aiter/csrc/kernels/topk_per_row_kernels.cu>) `csrc/kernels/topk_per_row_kernels.cu` (implementation-candidate) | [#1262](https://github.com/ROCm/aiter/pull/1262) | [#5123](https://github.com/ROCm/aiter/pull/5123) |
| HIP/C++ | [source](<../../../../aiter/csrc/kernels/topk_plain_kernels.cu>) `csrc/kernels/topk_plain_kernels.cu` (implementation-candidate) | [#1344](https://github.com/ROCm/aiter/pull/1344) | [#4725](https://github.com/ROCm/aiter/pull/4725) |
| HIP/C++ | [source](<../../../../aiter/csrc/kernels/topk_softmax_kernels.cu>) `csrc/kernels/topk_softmax_kernels.cu` (implementation-candidate) | — (commit `fcb6484f81`; no PR in subject) | [#5255](https://github.com/ROCm/aiter/pull/5255) |
| HIP/C++ | [source](<../../../../aiter/csrc/kernels/topk_softmax_kernels_group.cu>) `csrc/kernels/topk_softmax_kernels_group.cu` (implementation-candidate) | [#163](https://github.com/ROCm/aiter/pull/163) | [#5726](https://github.com/ROCm/aiter/pull/5726) |
| Python-dispatch | [source](<../../../../aiter/aiter/ops/sample.py>) `aiter/ops/sample.py` (public-dispatch) | [#1117](https://github.com/ROCm/aiter/pull/1117) | [#4569](https://github.com/ROCm/aiter/pull/4569) |
| Python-dispatch | [source](<../../../../aiter/aiter/ops/topk.py>) `aiter/ops/topk.py` (public-dispatch) | [#163](https://github.com/ROCm/aiter/pull/163) | [#5430](https://github.com/ROCm/aiter/pull/5430) |
| Python-dispatch | [source](<../../../../aiter/aiter/ops/topk_plain.py>) `aiter/ops/topk_plain.py` (public-dispatch) | [#1344](https://github.com/ROCm/aiter/pull/1344) | [#5499](https://github.com/ROCm/aiter/pull/5499) |
| Python-dispatch | [source](<../../../../aiter/aiter/ops/topk_select.py>) `aiter/ops/topk_select.py` (public-dispatch) | [#5499](https://github.com/ROCm/aiter/pull/5499) | [#5363](https://github.com/ROCm/aiter/pull/5363) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/_triton_kernels/topk.py>) `aiter/ops/triton/_triton_kernels/topk.py` (implementation-candidate) | [#939](https://github.com/ROCm/aiter/pull/939) | [#4403](https://github.com/ROCm/aiter/pull/4403) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/topk.py>) `aiter/ops/triton/topk.py` (python-kernel-or-dispatch) | [#458](https://github.com/ROCm/aiter/pull/458) | [#5545](https://github.com/ROCm/aiter/pull/5545) |
