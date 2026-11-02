# communication — source-level candidates by architecture

Pinned ROCm/aiter `475cf0f607d71010a02288094f20e97254d7d2d2`. [Back to overview](<../index.md>). Listed architecture is only an explicit path tag or unresolved. PR links come from the local file Git history.

## gfx1250 (1)

| Backend | File / role | Origin PR | Latest touching PR |
|---|---|---|---|
| HIP/C++ | [source](<../../../../aiter/csrc/kernels/custom_all_reduce_gfx1250.cu>) `csrc/kernels/custom_all_reduce_gfx1250.cu` (implementation-candidate) | [#4153](https://github.com/ROCm/aiter/pull/4153) | [#4233](https://github.com/ROCm/aiter/pull/4233) |

## unresolved (13)

| Backend | File / role | Origin PR | Latest touching PR |
|---|---|---|---|
| FlyDSL | [source](<../../../../aiter/aiter/ops/flydsl/kernels/communication_ops_utils.py>) `aiter/ops/flydsl/kernels/communication_ops_utils.py` (implementation-candidate) | [#3924](https://github.com/ROCm/aiter/pull/3924) | [#5447](https://github.com/ROCm/aiter/pull/5447) |
| FlyDSL | [source](<../../../../aiter/aiter/ops/flydsl/kernels/quick_allreduce_int4.py>) `aiter/ops/flydsl/kernels/quick_allreduce_int4.py` (implementation-candidate) | [#4970](https://github.com/ROCm/aiter/pull/4970) | [#4970](https://github.com/ROCm/aiter/pull/4970) |
| FlyDSL | [source](<../../../../aiter/aiter/ops/flydsl/quick_allreduce_int4.py>) `aiter/ops/flydsl/quick_allreduce_int4.py` (python-kernel-or-dispatch) | [#4970](https://github.com/ROCm/aiter/pull/4970) | [#4970](https://github.com/ROCm/aiter/pull/4970) |
| FlyDSL | [source](<../../../../aiter/aiter/ops/flydsl/quick_allreduce_int4_ipc.py>) `aiter/ops/flydsl/quick_allreduce_int4_ipc.py` (python-kernel-or-dispatch) | [#4970](https://github.com/ROCm/aiter/pull/4970) | [#4970](https://github.com/ROCm/aiter/pull/4970) |
| HIP/C++ | [source](<../../../../aiter/csrc/kernels/custom_all_reduce.cu>) `csrc/kernels/custom_all_reduce.cu` (implementation-candidate) | — (commit `fcb6484f81`; no PR in subject) | [#4621](https://github.com/ROCm/aiter/pull/4621) |
| HIP/C++ | [source](<../../../../aiter/csrc/kernels/quick_all_reduce.cu>) `csrc/kernels/quick_all_reduce.cu` (implementation-candidate) | [#801](https://github.com/ROCm/aiter/pull/801) | [#4421](https://github.com/ROCm/aiter/pull/4421) |
| Python-dispatch | [source](<../../../../aiter/aiter/ops/communication.py>) `aiter/ops/communication.py` (public-dispatch) | [#72](https://github.com/ROCm/aiter/pull/72) | [#4924](https://github.com/ROCm/aiter/pull/4924) |
| Python-dispatch | [source](<../../../../aiter/aiter/ops/custom_all_reduce.py>) `aiter/ops/custom_all_reduce.py` (public-dispatch) | [#72](https://github.com/ROCm/aiter/pull/72) | [#4832](https://github.com/ROCm/aiter/pull/4832) |
| Python-dispatch | [source](<../../../../aiter/aiter/ops/quick_all_reduce.py>) `aiter/ops/quick_all_reduce.py` (public-dispatch) | [#801](https://github.com/ROCm/aiter/pull/801) | [#4421](https://github.com/ROCm/aiter/pull/4421) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/comms/all_gather.py>) `aiter/ops/triton/comms/all_gather.py` (python-kernel-or-dispatch) | [#1464](https://github.com/ROCm/aiter/pull/1464) | [#5545](https://github.com/ROCm/aiter/pull/5545) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/comms/fused/reduce_scatter_rmsnorm_quant_all_gather.py>) `aiter/ops/triton/comms/fused/reduce_scatter_rmsnorm_quant_all_gather.py` (python-kernel-or-dispatch) | [#1464](https://github.com/ROCm/aiter/pull/1464) | [#5545](https://github.com/ROCm/aiter/pull/5545) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/comms/iris.py>) `aiter/ops/triton/comms/iris.py` (python-kernel-or-dispatch) | [#1464](https://github.com/ROCm/aiter/pull/1464) | [#5545](https://github.com/ROCm/aiter/pull/5545) |
| Triton | [source](<../../../../aiter/aiter/ops/triton/comms/reduce_scatter.py>) `aiter/ops/triton/comms/reduce_scatter.py` (python-kernel-or-dispatch) | [#1464](https://github.com/ROCm/aiter/pull/1464) | [#5545](https://github.com/ROCm/aiter/pull/5545) |
