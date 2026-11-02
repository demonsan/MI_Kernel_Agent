# convolution — source-level candidates by architecture

Pinned ROCm/aiter `475cf0f607d71010a02288094f20e97254d7d2d2`. [Back to overview](<../index.md>). Listed architecture is only an explicit path tag or unresolved. PR links come from the local file Git history.

## gfx950 (2)

| Backend | File / role | Origin PR | Latest touching PR |
|---|---|---|---|
| FlyDSL | [source](<../../../../aiter/aiter/ops/flydsl/kernels/conv/conv3d_gfx950_utils.py>) `aiter/ops/flydsl/kernels/conv/conv3d_gfx950_utils.py` (implementation-candidate) | [#5370](https://github.com/ROCm/aiter/pull/5370) | [#5370](https://github.com/ROCm/aiter/pull/5370) |
| FlyDSL | [source](<../../../../aiter/aiter/ops/flydsl/kernels/conv/conv3d_implicit_gfx950.py>) `aiter/ops/flydsl/kernels/conv/conv3d_implicit_gfx950.py` (implementation-candidate) | [#5370](https://github.com/ROCm/aiter/pull/5370) | [#5370](https://github.com/ROCm/aiter/pull/5370) |

## unresolved (18)

| Backend | File / role | Origin PR | Latest touching PR |
|---|---|---|---|
| FlyDSL | [source](<../../../../aiter/aiter/ops/flydsl/conv3d_policy.py>) `aiter/ops/flydsl/conv3d_policy.py` (python-kernel-or-dispatch) | [#5370](https://github.com/ROCm/aiter/pull/5370) | [#5370](https://github.com/ROCm/aiter/pull/5370) |
| FlyDSL | [source](<../../../../aiter/aiter/ops/flydsl/conv_kernels.py>) `aiter/ops/flydsl/conv_kernels.py` (python-kernel-or-dispatch) | [#5370](https://github.com/ROCm/aiter/pull/5370) | [#5370](https://github.com/ROCm/aiter/pull/5370) |
| FlyDSL | [source](<../../../../aiter/aiter/ops/flydsl/kernels/conv/conv3d_im2col.py>) `aiter/ops/flydsl/kernels/conv/conv3d_im2col.py` (implementation-candidate) | [#5370](https://github.com/ROCm/aiter/pull/5370) | [#5370](https://github.com/ROCm/aiter/pull/5370) |
| FlyDSL | [source](<../../../../aiter/aiter/ops/flydsl/kernels/conv/conv3d_transpose.py>) `aiter/ops/flydsl/kernels/conv/conv3d_transpose.py` (implementation-candidate) | [#5370](https://github.com/ROCm/aiter/pull/5370) | [#5370](https://github.com/ROCm/aiter/pull/5370) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/_triton_kernels/conv/causal_conv1d.py>) `aiter/ops/triton/_triton_kernels/conv/causal_conv1d.py` (implementation-candidate) | [#3048](https://github.com/ROCm/aiter/pull/3048) | [#5095](https://github.com/ROCm/aiter/pull/5095) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/_triton_kernels/conv/causal_conv1d_update_single_token.py>) `aiter/ops/triton/_triton_kernels/conv/causal_conv1d_update_single_token.py` (implementation-candidate) | [#3048](https://github.com/ROCm/aiter/pull/3048) | [#5095](https://github.com/ROCm/aiter/pull/5095) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/_triton_kernels/conv/conv_1x1.py>) `aiter/ops/triton/_triton_kernels/conv/conv_1x1.py` (implementation-candidate) | [#2886](https://github.com/ROCm/aiter/pull/2886) | [#5382](https://github.com/ROCm/aiter/pull/5382) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/_triton_kernels/conv/conv_3x3.py>) `aiter/ops/triton/_triton_kernels/conv/conv_3x3.py` (implementation-candidate) | [#2886](https://github.com/ROCm/aiter/pull/2886) | [#5382](https://github.com/ROCm/aiter/pull/5382) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/_triton_kernels/conv/conv_3x3_winograd_f4x3.py>) `aiter/ops/triton/_triton_kernels/conv/conv_3x3_winograd_f4x3.py` (implementation-candidate) | [#2886](https://github.com/ROCm/aiter/pull/2886) | [#5382](https://github.com/ROCm/aiter/pull/5382) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/_triton_kernels/conv/conv_general.py>) `aiter/ops/triton/_triton_kernels/conv/conv_general.py` (implementation-candidate) | [#2886](https://github.com/ROCm/aiter/pull/2886) | [#5382](https://github.com/ROCm/aiter/pull/5382) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/_triton_kernels/conv/nchw_to_cblocked.py>) `aiter/ops/triton/_triton_kernels/conv/nchw_to_cblocked.py` (implementation-candidate) | [#4869](https://github.com/ROCm/aiter/pull/4869) | [#4869](https://github.com/ROCm/aiter/pull/4869) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/conv/_launch.py>) `aiter/ops/triton/conv/_launch.py` (python-kernel-or-dispatch) | [#2886](https://github.com/ROCm/aiter/pull/2886) | [#4869](https://github.com/ROCm/aiter/pull/4869) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/conv/_prepack.py>) `aiter/ops/triton/conv/_prepack.py` (python-kernel-or-dispatch) | [#2886](https://github.com/ROCm/aiter/pull/2886) | [#4869](https://github.com/ROCm/aiter/pull/4869) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/conv/_utils.py>) `aiter/ops/triton/conv/_utils.py` (python-kernel-or-dispatch) | [#2886](https://github.com/ROCm/aiter/pull/2886) | [#4869](https://github.com/ROCm/aiter/pull/4869) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/conv/causal_conv1d.py>) `aiter/ops/triton/conv/causal_conv1d.py` (python-kernel-or-dispatch) | [#3048](https://github.com/ROCm/aiter/pull/3048) | [#4907](https://github.com/ROCm/aiter/pull/4907) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/conv/causal_conv1d_update_single_token.py>) `aiter/ops/triton/conv/causal_conv1d_update_single_token.py` (python-kernel-or-dispatch) | [#3048](https://github.com/ROCm/aiter/pull/3048) | [#3048](https://github.com/ROCm/aiter/pull/3048) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/conv/conv2d.py>) `aiter/ops/triton/conv/conv2d.py` (python-kernel-or-dispatch) | [#2886](https://github.com/ROCm/aiter/pull/2886) | [#4869](https://github.com/ROCm/aiter/pull/4869) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/utils/conv_config_utils.py>) `aiter/ops/triton/utils/conv_config_utils.py` (python-kernel-or-dispatch) | [#2886](https://github.com/ROCm/aiter/pull/2886) | [#5061](https://github.com/ROCm/aiter/pull/5061) |
