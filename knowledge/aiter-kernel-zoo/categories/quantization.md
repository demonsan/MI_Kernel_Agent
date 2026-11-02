# quantization — source-level candidates by architecture

Pinned ROCm/aiter `475cf0f607d71010a02288094f20e97254d7d2d2`. [Back to overview](<../index.md>). Listed architecture is only an explicit path tag or unresolved. PR links come from the local file Git history.

## gfx1250 (1)

| Backend | File / role | Origin PR | Latest touching PR |
|---|---|---|---|
| Gluon | [source](<../../../../aiter/aiter/ops/triton/_gluon_kernels/gfx1250/quant/fused_mxfp4_quant.py>) `aiter/ops/triton/_gluon_kernels/gfx1250/quant/fused_mxfp4_quant.py` (implementation-candidate) | [#3093](https://github.com/ROCm/aiter/pull/3093) | [#5572](https://github.com/ROCm/aiter/pull/5572) |

## unresolved (20)

| Backend | File / role | Origin PR | Latest touching PR |
|---|---|---|---|
| FlyDSL | [source](<../../../../aiter/aiter/ops/flydsl/kernels/quant_utils.py>) `aiter/ops/flydsl/kernels/quant_utils.py` (implementation-candidate) | [#3212](https://github.com/ROCm/aiter/pull/3212) | [#5176](https://github.com/ROCm/aiter/pull/5176) |
| HIP/C++ | [source](<../../../../aiter/csrc/kernels/dsv4_dequant_gather_k.cu>) `csrc/kernels/dsv4_dequant_gather_k.cu` (implementation-candidate) | [#5680](https://github.com/ROCm/aiter/pull/5680) | [#5680](https://github.com/ROCm/aiter/pull/5680) |
| HIP/C++ | [source](<../../../../aiter/csrc/kernels/quant_kernels.cu>) `csrc/kernels/quant_kernels.cu` (implementation-candidate) | [#62](https://github.com/ROCm/aiter/pull/62) | [#5631](https://github.com/ROCm/aiter/pull/5631) |
| HIP/C++ | [source](<../../../../aiter/csrc/kernels/quant_mxfp4.cu>) `csrc/kernels/quant_mxfp4.cu` (implementation-candidate) | [#2976](https://github.com/ROCm/aiter/pull/2976) | [#4958](https://github.com/ROCm/aiter/pull/4958) |
| Python-dispatch | [source](<../../../../aiter/aiter/ops/quant.py>) `aiter/ops/quant.py` (public-dispatch) | [#72](https://github.com/ROCm/aiter/pull/72) | [#5300](https://github.com/ROCm/aiter/pull/5300) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/_triton_kernels/quant/fast_transpose.py>) `aiter/ops/triton/_triton_kernels/quant/fast_transpose.py` (implementation-candidate) | [#4978](https://github.com/ROCm/aiter/pull/4978) | [#5538](https://github.com/ROCm/aiter/pull/5538) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/_triton_kernels/quant/fused_fp8_quant.py>) `aiter/ops/triton/_triton_kernels/quant/fused_fp8_quant.py` (implementation-candidate) | [#1638](https://github.com/ROCm/aiter/pull/1638) | [#5100](https://github.com/ROCm/aiter/pull/5100) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/_triton_kernels/quant/fused_mxfp4_quant.py>) `aiter/ops/triton/_triton_kernels/quant/fused_mxfp4_quant.py` (implementation-candidate) | [#1638](https://github.com/ROCm/aiter/pull/1638) | [#5572](https://github.com/ROCm/aiter/pull/5572) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/_triton_kernels/quant/fused_mxfp8_quant.py>) `aiter/ops/triton/_triton_kernels/quant/fused_mxfp8_quant.py` (implementation-candidate) | [#3292](https://github.com/ROCm/aiter/pull/3292) | [#5703](https://github.com/ROCm/aiter/pull/5703) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/_triton_kernels/quant/quant.py>) `aiter/ops/triton/_triton_kernels/quant/quant.py` (implementation-candidate) | [#1638](https://github.com/ROCm/aiter/pull/1638) | [#5834](https://github.com/ROCm/aiter/pull/5834) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/_triton_kernels/quant/quant_fp8_blockwise.py>) `aiter/ops/triton/_triton_kernels/quant/quant_fp8_blockwise.py` (implementation-candidate) | [#4978](https://github.com/ROCm/aiter/pull/4978) | [#5177](https://github.com/ROCm/aiter/pull/5177) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/_triton_kernels/quant/quant_mxfp8.py>) `aiter/ops/triton/_triton_kernels/quant/quant_mxfp8.py` (implementation-candidate) | [#4978](https://github.com/ROCm/aiter/pull/4978) | [#5203](https://github.com/ROCm/aiter/pull/5203) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/quant/fast_transpose.py>) `aiter/ops/triton/quant/fast_transpose.py` (python-kernel-or-dispatch) | [#4978](https://github.com/ROCm/aiter/pull/4978) | [#5538](https://github.com/ROCm/aiter/pull/5538) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/quant/fused_fp8_quant.py>) `aiter/ops/triton/quant/fused_fp8_quant.py` (python-kernel-or-dispatch) | [#1638](https://github.com/ROCm/aiter/pull/1638) | [#5545](https://github.com/ROCm/aiter/pull/5545) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/quant/fused_mxfp4_quant.py>) `aiter/ops/triton/quant/fused_mxfp4_quant.py` (python-kernel-or-dispatch) | [#1638](https://github.com/ROCm/aiter/pull/1638) | [#5545](https://github.com/ROCm/aiter/pull/5545) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/quant/fused_mxfp8_quant.py>) `aiter/ops/triton/quant/fused_mxfp8_quant.py` (python-kernel-or-dispatch) | [#3292](https://github.com/ROCm/aiter/pull/3292) | [#4403](https://github.com/ROCm/aiter/pull/4403) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/quant/mxfp6_fmha_pack.py>) `aiter/ops/triton/quant/mxfp6_fmha_pack.py` (python-kernel-or-dispatch) | [#4627](https://github.com/ROCm/aiter/pull/4627) | [#5100](https://github.com/ROCm/aiter/pull/5100) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/quant/quant.py>) `aiter/ops/triton/quant/quant.py` (python-kernel-or-dispatch) | [#1638](https://github.com/ROCm/aiter/pull/1638) | [#5548](https://github.com/ROCm/aiter/pull/5548) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/quant/quant_fp8_blockwise.py>) `aiter/ops/triton/quant/quant_fp8_blockwise.py` (python-kernel-or-dispatch) | [#5177](https://github.com/ROCm/aiter/pull/5177) | [#5177](https://github.com/ROCm/aiter/pull/5177) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/quant/quant_mxfp8.py>) `aiter/ops/triton/quant/quant_mxfp8.py` (python-kernel-or-dispatch) | [#4978](https://github.com/ROCm/aiter/pull/4978) | [#5545](https://github.com/ROCm/aiter/pull/5545) |
