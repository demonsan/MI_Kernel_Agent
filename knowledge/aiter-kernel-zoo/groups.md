# AITER source-family groups — directory-level reading map

Pinned `ROCm/aiter` `475cf0f607d71010a02288094f20e97254d7d2d2`. **Groups are directories/stems, not one-for-one kernel symbols.** Arch values are explicit path tags only; unresolved means inspect dispatch/build guards. [All per-file entries](<index.md>).

## attention (105 groups)

| Source-family key | Files | Explicit arch tags (not GPU validation) | Representative source | PR at file origin |
|---|---:|---|---|---|
| `aiter/ops/attention` | 1 | unresolved | [source](<../../../aiter/aiter/ops/attention.py>) `attention.py` | [#72](https://github.com/ROCm/aiter/pull/72) |
| `aiter/ops/chunk_gated_delta_rule_fwd_h` | 1 | unresolved | [source](<../../../aiter/aiter/ops/chunk_gated_delta_rule_fwd_h.py>) `chunk_gated_delta_rule_fwd_h.py` | [#2774](https://github.com/ROCm/aiter/pull/2774) |
| `aiter/ops/flydsl/fmha_bwd_gfx942` | 1 | gfx942 | [source](<../../../aiter/aiter/ops/flydsl/fmha_bwd_gfx942.py>) `fmha_bwd_gfx942.py` | [#4875](https://github.com/ROCm/aiter/pull/4875) |
| `aiter/ops/flydsl/fmha_kernels` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/fmha_kernels.py>) `fmha_kernels.py` | [#2969](https://github.com/ROCm/aiter/pull/2969) |
| `aiter/ops/flydsl/fp8_mqa_logits_kernels` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/fp8_mqa_logits_kernels.py>) `fp8_mqa_logits_kernels.py` | [#4538](https://github.com/ROCm/aiter/pull/4538) |
| `aiter/ops/flydsl/hstu_attention` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/hstu_attention.py>) `hstu_attention.py` | [#4885](https://github.com/ROCm/aiter/pull/4885) |
| `aiter/ops/flydsl/kernels/flash_attn_func_fp8_gfx950.py` | 1 | gfx950 | [source](<../../../aiter/aiter/ops/flydsl/kernels/flash_attn_func_fp8_gfx950.py>) `flash_attn_func_fp8_gfx950.py` | [#5326](https://github.com/ROCm/aiter/pull/5326) |
| `aiter/ops/flydsl/kernels/flash_attn_func_gfx1201.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/flash_attn_func_gfx1201.py>) `flash_attn_func_gfx1201.py` | [#2969](https://github.com/ROCm/aiter/pull/2969) |
| `aiter/ops/flydsl/kernels/fmha_bwd_gfx942` | 1 | gfx942 | [source](<../../../aiter/aiter/ops/flydsl/kernels/fmha_bwd_gfx942/fmha_bwd_core.py>) `fmha_bwd_core.py` | [#4875](https://github.com/ROCm/aiter/pull/4875) |
| `aiter/ops/flydsl/kernels/fmha_gfx1250` | 2 | gfx1250 | [source](<../../../aiter/aiter/ops/flydsl/kernels/fmha_gfx1250/fmha_b16_buffer_managers.py>) `fmha_b16_buffer_managers.py` | [#5168](https://github.com/ROCm/aiter/pull/5168) |
| `aiter/ops/flydsl/kernels/fmha_gfx950` | 7 | gfx950 | [source](<../../../aiter/aiter/ops/flydsl/kernels/fmha_gfx950/op_lds.py>) `op_lds.py` | [#5326](https://github.com/ROCm/aiter/pull/5326) |
| `aiter/ops/flydsl/kernels/fused_compress_attn.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/fused_compress_attn.py>) `fused_compress_attn.py` | [#3357](https://github.com/ROCm/aiter/pull/3357) |
| `aiter/ops/flydsl/kernels/fused_compress_attn_common.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/fused_compress_attn_common.py>) `fused_compress_attn_common.py` | [#3541](https://github.com/ROCm/aiter/pull/3541) |
| `aiter/ops/flydsl/kernels/fused_compress_attn_gfx1250.py` | 1 | gfx1250 | [source](<../../../aiter/aiter/ops/flydsl/kernels/fused_compress_attn_gfx1250.py>) `fused_compress_attn_gfx1250.py` | [#3804](https://github.com/ROCm/aiter/pull/3804) |
| `aiter/ops/flydsl/kernels/fused_compress_attn_hca.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/fused_compress_attn_hca.py>) `fused_compress_attn_hca.py` | [#3357](https://github.com/ROCm/aiter/pull/3357) |
| `aiter/ops/flydsl/kernels/fused_compress_attn_hca_gfx1250.py` | 1 | gfx1250 | [source](<../../../aiter/aiter/ops/flydsl/kernels/fused_compress_attn_hca_gfx1250.py>) `fused_compress_attn_hca_gfx1250.py` | [#3804](https://github.com/ROCm/aiter/pull/3804) |
| `aiter/ops/flydsl/kernels/gdr_common.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/gdr_common.py>) `gdr_common.py` | [#5476](https://github.com/ROCm/aiter/pull/5476) |
| `aiter/ops/flydsl/kernels/gdr_decode.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/gdr_decode.py>) `gdr_decode.py` | [#2682](https://github.com/ROCm/aiter/pull/2682) |
| `aiter/ops/flydsl/kernels/gdr_prefill` | 2 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/gdr_prefill/gdn_prepare.py>) `gdn_prepare.py` | [#5116](https://github.com/ROCm/aiter/pull/5116) |
| `aiter/ops/flydsl/kernels/hstu` | 4 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/hstu/hstu_attention_bwd.py>) `hstu_attention_bwd.py` | [#4885](https://github.com/ROCm/aiter/pull/4885) |
| `aiter/ops/flydsl/kernels/mla_gfx1250` | 3 | gfx1250 | [source](<../../../aiter/aiter/ops/flydsl/kernels/mla_gfx1250/mla_common.py>) `mla_common.py` | [#4862](https://github.com/ROCm/aiter/pull/4862) |
| `aiter/ops/flydsl/kernels/mla_reduce.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/mla_reduce.py>) `mla_reduce.py` | [#3901](https://github.com/ROCm/aiter/pull/3901) |
| `aiter/ops/flydsl/kernels/mqa_logits` | 4 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/mqa_logits/fp8_mqa_logits.py>) `fp8_mqa_logits.py` | [#4609](https://github.com/ROCm/aiter/pull/4609) |
| `aiter/ops/flydsl/kernels/pa_decode_kernel.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/pa_decode_kernel.py>) `pa_decode_kernel.py` | [#4332](https://github.com/ROCm/aiter/pull/4332) |
| `aiter/ops/flydsl/kernels/pa_decode_plan.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/pa_decode_plan.py>) `pa_decode_plan.py` | [#4332](https://github.com/ROCm/aiter/pull/4332) |
| `aiter/ops/flydsl/kernels/pa_decode_reduce.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/pa_decode_reduce.py>) `pa_decode_reduce.py` | [#4332](https://github.com/ROCm/aiter/pull/4332) |
| `aiter/ops/flydsl/linear_attention_kernels` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/linear_attention_kernels.py>) `linear_attention_kernels.py` | [#2682](https://github.com/ROCm/aiter/pull/2682) |
| `aiter/ops/flydsl/linear_attention_prefill_kernels` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/linear_attention_prefill_kernels.py>) `linear_attention_prefill_kernels.py` | [#2854](https://github.com/ROCm/aiter/pull/2854) |
| `aiter/ops/flydsl/mla_kernels` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/mla_kernels.py>) `mla_kernels.py` | [#4862](https://github.com/ROCm/aiter/pull/4862) |
| `aiter/ops/flydsl/mla_reduce_kernels` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/mla_reduce_kernels.py>) `mla_reduce_kernels.py` | [#3901](https://github.com/ROCm/aiter/pull/3901) |
| `aiter/ops/flydsl/pa_decode` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/pa_decode.py>) `pa_decode.py` | [#4332](https://github.com/ROCm/aiter/pull/4332) |
| `aiter/ops/fused_split_gdr_update` | 1 | unresolved | [source](<../../../aiter/aiter/ops/fused_split_gdr_update.py>) `fused_split_gdr_update.py` | [#2326](https://github.com/ROCm/aiter/pull/2326) |
| `aiter/ops/gdr_decode_packed_bf16` | 1 | unresolved | [source](<../../../aiter/aiter/ops/gdr_decode_packed_bf16.py>) `gdr_decode_packed_bf16.py` | [#4491](https://github.com/ROCm/aiter/pull/4491) |
| `aiter/ops/mha` | 1 | unresolved | [source](<../../../aiter/aiter/ops/mha.py>) `mha.py` | [#127](https://github.com/ROCm/aiter/pull/127) |
| `aiter/ops/mha_v4` | 1 | unresolved | [source](<../../../aiter/aiter/ops/mha_v4.py>) `mha_v4.py` | [#4627](https://github.com/ROCm/aiter/pull/4627) |
| `aiter/ops/mha_v4_quant` | 1 | unresolved | [source](<../../../aiter/aiter/ops/mha_v4_quant.py>) `mha_v4_quant.py` | [#5335](https://github.com/ROCm/aiter/pull/5335) |
| `aiter/ops/mla_sparse_prefill` | 1 | unresolved | [source](<../../../aiter/aiter/ops/mla_sparse_prefill.py>) `mla_sparse_prefill.py` | [#4926](https://github.com/ROCm/aiter/pull/4926) |
| `aiter/ops/msa_attention` | 1 | unresolved | [source](<../../../aiter/aiter/ops/msa_attention.py>) `msa_attention.py` | [#4787](https://github.com/ROCm/aiter/pull/4787) |
| `aiter/ops/opus/pa_mqa_logits_mxfp4` | 1 | unresolved | [source](<../../../aiter/aiter/ops/opus/pa_mqa_logits_mxfp4.py>) `pa_mqa_logits_mxfp4.py` | [#5656](https://github.com/ROCm/aiter/pull/5656) |
| `aiter/ops/pa_sparse_prefill_opus` | 1 | unresolved | [source](<../../../aiter/aiter/ops/pa_sparse_prefill_opus.py>) `pa_sparse_prefill_opus.py` | [#3225](https://github.com/ROCm/aiter/pull/3225) |
| `aiter/ops/triton/_gluon_kernels/gfx1250/attention` | 8 | gfx1250 | [source](<../../../aiter/aiter/ops/triton/_gluon_kernels/gfx1250/attention/mla.py>) `mla.py` | [#2888](https://github.com/ROCm/aiter/pull/2888) |
| `aiter/ops/triton/_gluon_kernels/gfx950/attention` | 7 | gfx950 | [source](<../../../aiter/aiter/ops/triton/_gluon_kernels/gfx950/attention/mha.py>) `mha.py` | [#4147](https://github.com/ROCm/aiter/pull/4147) |
| `aiter/ops/triton/_gluon_kernels/gfx950/chunk_delta_attn` | 2 | gfx950 | [source](<../../../aiter/aiter/ops/triton/_gluon_kernels/gfx950/chunk_delta_attn/flash_kda_k1.py>) `flash_kda_k1.py` | [#5436](https://github.com/ROCm/aiter/pull/5436) |
| `aiter/ops/triton/_gluon_kernels/gfx950/gated_delta_net` | 1 | gfx950 | [source](<../../../aiter/aiter/ops/triton/_gluon_kernels/gfx950/gated_delta_net/fused_gdn_prefill_qkvz.py>) `fused_gdn_prefill_qkvz.py` | [#5606](https://github.com/ROCm/aiter/pull/5606) |
| `aiter/ops/triton/_triton_kernels/attention` | 24 | unresolved | [source](<../../../aiter/aiter/ops/triton/_triton_kernels/attention/mha.py>) `mha.py` | [#1638](https://github.com/ROCm/aiter/pull/1638) |
| `aiter/ops/triton/_triton_kernels/chunk_delta_attn` | 11 | unresolved | [source](<../../../aiter/aiter/ops/triton/_triton_kernels/chunk_delta_attn/gate.py>) `gate.py` | [#4568](https://github.com/ROCm/aiter/pull/4568) |
| `aiter/ops/triton/_triton_kernels/flash_attn_triton_amd` | 7 | unresolved | [source](<../../../aiter/aiter/ops/triton/_triton_kernels/flash_attn_triton_amd/bwd.py>) `bwd.py` | [#1065](https://github.com/ROCm/aiter/pull/1065) |
| `aiter/ops/triton/_triton_kernels/fusions` | 1 | unresolved | [source](<../../../aiter/aiter/ops/triton/_triton_kernels/fusions/attn_res.py>) `attn_res.py` | [#4572](https://github.com/ROCm/aiter/pull/4572) |
| `aiter/ops/triton/_triton_kernels/gated_delta_rule` | 22 | unresolved | [source](<../../../aiter/aiter/ops/triton/_triton_kernels/gated_delta_rule/utils/op.py>) `op.py` | [#1594](https://github.com/ROCm/aiter/pull/1594) |
| `aiter/ops/triton/_triton_kernels/quant` | 1 | unresolved | [source](<../../../aiter/aiter/ops/triton/_triton_kernels/quant/sage_attention_quant.py>) `sage_attention_quant.py` | [#2240](https://github.com/ROCm/aiter/pull/2240) |
| `aiter/ops/triton/attention` | 30 | unresolved | [source](<../../../aiter/aiter/ops/triton/attention/kda.py>) `kda.py` | [#4584](https://github.com/ROCm/aiter/pull/4584) |
| `aiter/ops/triton/fusions` | 1 | unresolved | [source](<../../../aiter/aiter/ops/triton/fusions/attn_res.py>) `attn_res.py` | [#4572](https://github.com/ROCm/aiter/pull/4572) |
| `aiter/ops/triton/gated_delta_net` | 7 | unresolved | [source](<../../../aiter/aiter/ops/triton/gated_delta_net/fused_kda_decode.py>) `fused_kda_decode.py` | [#4712](https://github.com/ROCm/aiter/pull/4712) |
| `aiter/ops/triton/gluon` | 3 | unresolved | [source](<../../../aiter/aiter/ops/triton/gluon/mla_gluon.py>) `mla_gluon.py` | [#3833](https://github.com/ROCm/aiter/pull/3833) |
| `aiter/ops/triton/kimi_delta_attn` | 1 | unresolved | [source](<../../../aiter/aiter/ops/triton/kimi_delta_attn/chunk_delta_attn.py>) `chunk_delta_attn.py` | [#4568](https://github.com/ROCm/aiter/pull/4568) |
| `aiter/ops/triton/quant` | 1 | unresolved | [source](<../../../aiter/aiter/ops/triton/quant/sage_attention_quant_wrappers.py>) `sage_attention_quant_wrappers.py` | [#2240](https://github.com/ROCm/aiter/pull/2240) |
| `aiter/ops/triton/utils` | 2 | unresolved | [source](<../../../aiter/aiter/ops/triton/utils/unified_attention_utils.py>) `unified_attention_utils.py` | [#5088](https://github.com/ROCm/aiter/pull/5088) |
| `aiter/ops/vsa_sparse_attention` | 1 | unresolved | [source](<../../../aiter/aiter/ops/vsa_sparse_attention.py>) `vsa_sparse_attention.py` | [#4373](https://github.com/ROCm/aiter/pull/4373) |
| `csrc/cpp_itfs/mha_bwd.cu` | 1 | unresolved | [source](<../../../aiter/csrc/cpp_itfs/mha_bwd.cu>) `mha_bwd.cu` | [#1826](https://github.com/ROCm/aiter/pull/1826) |
| `csrc/cpp_itfs/mha_fwd.cu` | 1 | unresolved | [source](<../../../aiter/csrc/cpp_itfs/mha_fwd.cu>) `mha_fwd.cu` | [#1826](https://github.com/ROCm/aiter/pull/1826) |
| `csrc/cpp_itfs/mha_fwd_batch_prefill.cu` | 1 | unresolved | [source](<../../../aiter/csrc/cpp_itfs/mha_fwd_batch_prefill.cu>) `mha_fwd_batch_prefill.cu` | [#1826](https://github.com/ROCm/aiter/pull/1826) |
| `csrc/cpp_itfs/mha_fwd_split.cu` | 1 | unresolved | [source](<../../../aiter/csrc/cpp_itfs/mha_fwd_split.cu>) `mha_fwd_split.cu` | [#1826](https://github.com/ROCm/aiter/pull/1826) |
| `csrc/kernels/chunk_gated_delta_rule_fwd_h` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/chunk_gated_delta_rule_fwd_h.cu>) `chunk_gated_delta_rule_fwd_h.cu` | [#2774](https://github.com/ROCm/aiter/pull/2774) |
| `csrc/kernels/fused_split_gdr_update` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/fused_split_gdr_update.cu>) `fused_split_gdr_update.cu` | [#2326](https://github.com/ROCm/aiter/pull/2326) |
| `csrc/kernels/gdr_decode_packed_bf16` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/gdr_decode_packed_bf16.cu>) `gdr_decode_packed_bf16.cu` | [#4491](https://github.com/ROCm/aiter/pull/4491) |
| `csrc/kernels/mha_common` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/mha_common.cu>) `mha_common.cu` | [#263](https://github.com/ROCm/aiter/pull/263) |
| `csrc/kernels/mha_native` | 13 | unresolved | [source](<../../../aiter/csrc/kernels/mha_native/mha_fwd_native_splitkv.cu>) `mha_fwd_native_splitkv.cu` | [#3581](https://github.com/ROCm/aiter/pull/3581) |
| `csrc/kernels/mha_v4_quant` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/mha_v4_quant.cu>) `mha_v4_quant.cu` | [#4627](https://github.com/ROCm/aiter/pull/4627) |
| `csrc/kernels/mla` | 26 | unresolved | [source](<../../../aiter/csrc/kernels/mla/reduce.cu>) `reduce.cu` | [#1233](https://github.com/ROCm/aiter/pull/1233) |
| `csrc/kernels/opus_mqa_logits` | 6 | gfx1250, gfx950, unresolved | [source](<../../../aiter/csrc/kernels/opus_mqa_logits/pa_mqa_logits_mxfp4/pa_mqa_logits_mxfp4_pybind.cu>) `pa_mqa_logits_mxfp4_pybind.cu` | [#5761](https://github.com/ROCm/aiter/pull/5761) |
| `csrc/kernels/sparse_attn` | 6 | unresolved | [source](<../../../aiter/csrc/kernels/sparse_attn/msa/pa_sparse_block_topk.cu>) `pa_sparse_block_topk.cu` | [#4787](https://github.com/ROCm/aiter/pull/4787) |
| `csrc/py_itfs_ck/mha_batch_prefill_kernels.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_ck/mha_batch_prefill_kernels.cu>) `mha_batch_prefill_kernels.cu` | [#357](https://github.com/ROCm/aiter/pull/357) |
| `csrc/py_itfs_ck/mha_bwd_kernels.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_ck/mha_bwd_kernels.cu>) `mha_bwd_kernels.cu` | [#127](https://github.com/ROCm/aiter/pull/127) |
| `csrc/py_itfs_ck/mha_fwd_kernels.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_ck/mha_fwd_kernels.cu>) `mha_fwd_kernels.cu` | [#127](https://github.com/ROCm/aiter/pull/127) |
| `csrc/py_itfs_ck/mha_varlen_bwd_kernels.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_ck/mha_varlen_bwd_kernels.cu>) `mha_varlen_bwd_kernels.cu` | [#127](https://github.com/ROCm/aiter/pull/127) |
| `csrc/py_itfs_ck/mha_varlen_fwd_kernels.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_ck/mha_varlen_fwd_kernels.cu>) `mha_varlen_fwd_kernels.cu` | [#127](https://github.com/ROCm/aiter/pull/127) |
| `csrc/py_itfs_cu/fmha_fwd_bf16_opus_kernels.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/fmha_fwd_bf16_opus_kernels.cu>) `fmha_fwd_bf16_opus_kernels.cu` | [#4205](https://github.com/ROCm/aiter/pull/4205) |
| `csrc/py_itfs_cu/mla_v4_prefill_opus_kernels.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/mla_v4_prefill_opus_kernels.cu>) `mla_v4_prefill_opus_kernels.cu` | [#5228](https://github.com/ROCm/aiter/pull/5228) |
| `csrc/pybind/mha_batch_prefill_pybind.cu` | 1 | unresolved | [source](<../../../aiter/csrc/pybind/mha_batch_prefill_pybind.cu>) `mha_batch_prefill_pybind.cu` | [#357](https://github.com/ROCm/aiter/pull/357) |
| `csrc/pybind/mha_bwd_asm_pybind.cu` | 1 | unresolved | [source](<../../../aiter/csrc/pybind/mha_bwd_asm_pybind.cu>) `mha_bwd_asm_pybind.cu` | [#178](https://github.com/ROCm/aiter/pull/178) |
| `csrc/pybind/mha_bwd_pybind.cu` | 1 | unresolved | [source](<../../../aiter/csrc/pybind/mha_bwd_pybind.cu>) `mha_bwd_pybind.cu` | [#127](https://github.com/ROCm/aiter/pull/127) |
| `csrc/pybind/mha_fwd_asm_pybind.cu` | 1 | unresolved | [source](<../../../aiter/csrc/pybind/mha_fwd_asm_pybind.cu>) `mha_fwd_asm_pybind.cu` | [#436](https://github.com/ROCm/aiter/pull/436) |
| `csrc/pybind/mha_fwd_native_splitkv_pybind.cu` | 1 | unresolved | [source](<../../../aiter/csrc/pybind/mha_fwd_native_splitkv_pybind.cu>) `mha_fwd_native_splitkv_pybind.cu` | [#3581](https://github.com/ROCm/aiter/pull/3581) |
| `csrc/pybind/mha_fwd_pybind.cu` | 1 | unresolved | [source](<../../../aiter/csrc/pybind/mha_fwd_pybind.cu>) `mha_fwd_pybind.cu` | [#127](https://github.com/ROCm/aiter/pull/127) |
| `csrc/pybind/mha_v4_fwd_pybind.cu` | 1 | unresolved | [source](<../../../aiter/csrc/pybind/mha_v4_fwd_pybind.cu>) `mha_v4_fwd_pybind.cu` | [#4627](https://github.com/ROCm/aiter/pull/4627) |
| `csrc/pybind/mha_v4_quant_pybind.cu` | 1 | unresolved | [source](<../../../aiter/csrc/pybind/mha_v4_quant_pybind.cu>) `mha_v4_quant_pybind.cu` | [#5312](https://github.com/ROCm/aiter/pull/5312) |
| `csrc/pybind/mha_varlen_bwd_asm_pybind.cu` | 1 | unresolved | [source](<../../../aiter/csrc/pybind/mha_varlen_bwd_asm_pybind.cu>) `mha_varlen_bwd_asm_pybind.cu` | [#248](https://github.com/ROCm/aiter/pull/248) |
| `csrc/pybind/mha_varlen_bwd_pybind.cu` | 1 | unresolved | [source](<../../../aiter/csrc/pybind/mha_varlen_bwd_pybind.cu>) `mha_varlen_bwd_pybind.cu` | [#127](https://github.com/ROCm/aiter/pull/127) |
| `csrc/pybind/mha_varlen_fwd_asm_pybind.cu` | 1 | unresolved | [source](<../../../aiter/csrc/pybind/mha_varlen_fwd_asm_pybind.cu>) `mha_varlen_fwd_asm_pybind.cu` | [#870](https://github.com/ROCm/aiter/pull/870) |
| `csrc/pybind/mha_varlen_fwd_pybind.cu` | 1 | unresolved | [source](<../../../aiter/csrc/pybind/mha_varlen_fwd_pybind.cu>) `mha_varlen_fwd_pybind.cu` | [#127](https://github.com/ROCm/aiter/pull/127) |
| `csrc/pybind/mla_hk_v32_pybind.cu` | 1 | unresolved | [source](<../../../aiter/csrc/pybind/mla_hk_v32_pybind.cu>) `mla_hk_v32_pybind.cu` | [#3459](https://github.com/ROCm/aiter/pull/3459) |
| `csrc/pybind/mla_hk_v40_pybind.cu` | 1 | unresolved | [source](<../../../aiter/csrc/pybind/mla_hk_v40_pybind.cu>) `mla_hk_v40_pybind.cu` | [#3459](https://github.com/ROCm/aiter/pull/3459) |
| `csrc/pybind/mla_metadata_pybind.cu` | 1 | unresolved | [source](<../../../aiter/csrc/pybind/mla_metadata_pybind.cu>) `mla_metadata_pybind.cu` | [#1233](https://github.com/ROCm/aiter/pull/1233) |
| `csrc/pybind/mla_reduce_pybind.cu` | 1 | unresolved | [source](<../../../aiter/csrc/pybind/mla_reduce_pybind.cu>) `mla_reduce_pybind.cu` | [#1233](https://github.com/ROCm/aiter/pull/1233) |
| `csrc/pybind/mla_v4_prefill_opus_pybind.cu` | 1 | unresolved | [source](<../../../aiter/csrc/pybind/mla_v4_prefill_opus_pybind.cu>) `mla_v4_prefill_opus_pybind.cu` | [#5228](https://github.com/ROCm/aiter/pull/5228) |
| `hsa/fmha_fwd_bf16` | 1 | gfx1250 | [source](<../../../aiter/hsa/gfx1250/fmha_fwd_bf16/fmha_fwd_bf16.csv>) `fmha_fwd_bf16.csv` | [#3039](https://github.com/ROCm/aiter/pull/3039) |
| `hsa/fmha_fwd_bf16_varlen` | 1 | gfx1250 | [source](<../../../aiter/hsa/gfx1250/fmha_fwd_bf16_varlen/fmha_fwd_bf16_varlen.csv>) `fmha_fwd_bf16_varlen.csv` | [#3039](https://github.com/ROCm/aiter/pull/3039) |
| `hsa/fmha_fwd_mxfp8` | 1 | gfx1250 | [source](<../../../aiter/hsa/gfx1250/fmha_fwd_mxfp8/fmha_fwd_mxfp8.csv>) `fmha_fwd_mxfp8.csv` | [#4004](https://github.com/ROCm/aiter/pull/4004) |
| `hsa/fmha_v3_bwd` | 11 | gfx1250, gfx942, gfx950 | [source](<../../../aiter/hsa/gfx942/fmha_v3_bwd/fmha_bwd_odo.csv>) `fmha_bwd_odo.csv` | [#1573](https://github.com/ROCm/aiter/pull/1573) |
| `hsa/fmha_v3_fwd` | 2 | gfx942, gfx950 | [source](<../../../aiter/hsa/gfx942/fmha_v3_fwd/fmha_fwd.csv>) `fmha_fwd.csv` | [#1719](https://github.com/ROCm/aiter/pull/1719) |
| `hsa/fmha_v4_fwd` | 2 | gfx942, gfx950 | [source](<../../../aiter/hsa/gfx942/fmha_v4_fwd/fmha_v4_fwd.csv>) `fmha_v4_fwd.csv` | [#4627](https://github.com/ROCm/aiter/pull/4627) |
| `hsa/mla` | 3 | gfx1250, gfx942, gfx950 | [source](<../../../aiter/hsa/gfx942/mla/mla_asm.csv>) `mla_asm.csv` | [#1857](https://github.com/ROCm/aiter/pull/1857) |
| `hsa/mla_v4` | 2 | gfx1250, gfx950 | [source](<../../../aiter/hsa/gfx950/mla_v4/mla_v4_asm.csv>) `mla_v4_asm.csv` | [#3112](https://github.com/ROCm/aiter/pull/3112) |
| `hsa/pa` | 2 | gfx942, gfx950 | [source](<../../../aiter/hsa/gfx942/pa/pa_asm.csv>) `pa_asm.csv` | [#553](https://github.com/ROCm/aiter/pull/553) |
| `hsa/pa_decode_bf16` | 1 | gfx1250 | [source](<../../../aiter/hsa/gfx1250/pa_decode_bf16/pa_decode_bf16.csv>) `pa_decode_bf16.csv` | [#3543](https://github.com/ROCm/aiter/pull/3543) |

## gemm (107 groups)

| Source-family key | Files | Explicit arch tags (not GPU validation) | Representative source | PR at file origin |
|---|---:|---|---|---|
| `aiter/ops/batched_gemm_op_a8w8` | 1 | unresolved | [source](<../../../aiter/aiter/ops/batched_gemm_op_a8w8.py>) `batched_gemm_op_a8w8.py` | [#172](https://github.com/ROCm/aiter/pull/172) |
| `aiter/ops/batched_gemm_op_bf16` | 1 | unresolved | [source](<../../../aiter/aiter/ops/batched_gemm_op_bf16.py>) `batched_gemm_op_bf16.py` | [#186](https://github.com/ROCm/aiter/pull/186) |
| `aiter/ops/deepgemm` | 1 | unresolved | [source](<../../../aiter/aiter/ops/deepgemm.py>) `deepgemm.py` | [#1265](https://github.com/ROCm/aiter/pull/1265) |
| `aiter/ops/flydsl/batched_gemm_a8w8` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/batched_gemm_a8w8.py>) `batched_gemm_a8w8.py` | [#5896](https://github.com/ROCm/aiter/pull/5896) |
| `aiter/ops/flydsl/batched_gemm_a8w8_gfx1250` | 1 | gfx1250 | [source](<../../../aiter/aiter/ops/flydsl/batched_gemm_a8w8_gfx1250.py>) `batched_gemm_a8w8_gfx1250.py` | [#5041](https://github.com/ROCm/aiter/pull/5041) |
| `aiter/ops/flydsl/batched_gemm_a8w8_gfx950` | 1 | gfx950 | [source](<../../../aiter/aiter/ops/flydsl/batched_gemm_a8w8_gfx950.py>) `batched_gemm_a8w8_gfx950.py` | [#5896](https://github.com/ROCm/aiter/pull/5896) |
| `aiter/ops/flydsl/batched_gemm_mxfp4` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/batched_gemm_mxfp4.py>) `batched_gemm_mxfp4.py` | [#4394](https://github.com/ROCm/aiter/pull/4394) |
| `aiter/ops/flydsl/bpreshuffle_gemm_gfx1250` | 1 | gfx1250 | [source](<../../../aiter/aiter/ops/flydsl/bpreshuffle_gemm_gfx1250.py>) `bpreshuffle_gemm_gfx1250.py` | [#3106](https://github.com/ROCm/aiter/pull/3106) |
| `aiter/ops/flydsl/gemm_a16w16_gfx1250` | 1 | gfx1250 | [source](<../../../aiter/aiter/ops/flydsl/gemm_a16w16_gfx1250.py>) `gemm_a16w16_gfx1250.py` | [#2725](https://github.com/ROCm/aiter/pull/2725) |
| `aiter/ops/flydsl/gemm_a16w16_policy` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/gemm_a16w16_policy.py>) `gemm_a16w16_policy.py` | [#5145](https://github.com/ROCm/aiter/pull/5145) |
| `aiter/ops/flydsl/gemm_a8w8_bpreshuffle_8wave` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/gemm_a8w8_bpreshuffle_8wave.py>) `gemm_a8w8_bpreshuffle_8wave.py` | [#4714](https://github.com/ROCm/aiter/pull/4714) |
| `aiter/ops/flydsl/gemm_kernels` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/gemm_kernels.py>) `gemm_kernels.py` | [#2536](https://github.com/ROCm/aiter/pull/2536) |
| `aiter/ops/flydsl/gemm_tune` | 3 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/gemm_tune/flydsl_gemm_a8w8_bpreshuffle_common.py>) `flydsl_gemm_a8w8_bpreshuffle_common.py` | [#2546](https://github.com/ROCm/aiter/pull/2546) |
| `aiter/ops/flydsl/grouped_gemm_mxfp4` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/grouped_gemm_mxfp4.py>) `grouped_gemm_mxfp4.py` | [#4730](https://github.com/ROCm/aiter/pull/4730) |
| `aiter/ops/flydsl/kernels/bmm_a8w8_mxscale_gfx950.py` | 1 | gfx950 | [source](<../../../aiter/aiter/ops/flydsl/kernels/bmm_a8w8_mxscale_gfx950.py>) `bmm_a8w8_mxscale_gfx950.py` | [#5896](https://github.com/ROCm/aiter/pull/5896) |
| `aiter/ops/flydsl/kernels/gather_gemm_8wave.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/gather_gemm_8wave.py>) `gather_gemm_8wave.py` | [#5207](https://github.com/ROCm/aiter/pull/5207) |
| `aiter/ops/flydsl/kernels/gemm_a16w16_gfx950.py` | 1 | gfx950 | [source](<../../../aiter/aiter/ops/flydsl/kernels/gemm_a16w16_gfx950.py>) `gemm_a16w16_gfx950.py` | [#5145](https://github.com/ROCm/aiter/pull/5145) |
| `aiter/ops/flydsl/kernels/gemm_a16w16_gfx950_utils.py` | 1 | gfx950 | [source](<../../../aiter/aiter/ops/flydsl/kernels/gemm_a16w16_gfx950_utils.py>) `gemm_a16w16_gfx950_utils.py` | [#5145](https://github.com/ROCm/aiter/pull/5145) |
| `aiter/ops/flydsl/kernels/gemm_a16w16_kernel_gfx1250.py` | 1 | gfx1250 | [source](<../../../aiter/aiter/ops/flydsl/kernels/gemm_a16w16_kernel_gfx1250.py>) `gemm_a16w16_kernel_gfx1250.py` | [#2725](https://github.com/ROCm/aiter/pull/2725) |
| `aiter/ops/flydsl/kernels/gemm_a8w8_256x256_gfx1250.py` | 1 | gfx1250 | [source](<../../../aiter/aiter/ops/flydsl/kernels/gemm_a8w8_256x256_gfx1250.py>) `gemm_a8w8_256x256_gfx1250.py` | [#4849](https://github.com/ROCm/aiter/pull/4849) |
| `aiter/ops/flydsl/kernels/gemm_a8w8_8wave.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/gemm_a8w8_8wave.py>) `gemm_a8w8_8wave.py` | [#4714](https://github.com/ROCm/aiter/pull/4714) |
| `aiter/ops/flydsl/kernels/gemm_a8w8_gfx1250.py` | 1 | gfx1250 | [source](<../../../aiter/aiter/ops/flydsl/kernels/gemm_a8w8_gfx1250.py>) `gemm_a8w8_gfx1250.py` | [#4527](https://github.com/ROCm/aiter/pull/4527) |
| `aiter/ops/flydsl/kernels/gemm_a8w8_splitk_reduce_gfx1250.py` | 1 | gfx1250 | [source](<../../../aiter/aiter/ops/flydsl/kernels/gemm_a8w8_splitk_reduce_gfx1250.py>) `gemm_a8w8_splitk_reduce_gfx1250.py` | [#4849](https://github.com/ROCm/aiter/pull/4849) |
| `aiter/ops/flydsl/kernels/gemm_common_gfx1250.py` | 1 | gfx1250 | [source](<../../../aiter/aiter/ops/flydsl/kernels/gemm_common_gfx1250.py>) `gemm_common_gfx1250.py` | [#3106](https://github.com/ROCm/aiter/pull/3106) |
| `aiter/ops/flydsl/kernels/mxfp4_gemm1.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/mxfp4_gemm1.py>) `mxfp4_gemm1.py` | [#3832](https://github.com/ROCm/aiter/pull/3832) |
| `aiter/ops/flydsl/kernels/mxfp4_gemm2.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/mxfp4_gemm2.py>) `mxfp4_gemm2.py` | [#3832](https://github.com/ROCm/aiter/pull/3832) |
| `aiter/ops/flydsl/kernels/mxfp4_gemm_common.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/mxfp4_gemm_common.py>) `mxfp4_gemm_common.py` | [#3832](https://github.com/ROCm/aiter/pull/3832) |
| `aiter/ops/flydsl/kernels/mxfp4_preshuffle_batched_gemm_gfx1250_tdm.py` | 1 | gfx1250 | [source](<../../../aiter/aiter/ops/flydsl/kernels/mxfp4_preshuffle_batched_gemm_gfx1250_tdm.py>) `mxfp4_preshuffle_batched_gemm_gfx1250_tdm.py` | [#4626](https://github.com/ROCm/aiter/pull/4626) |
| `aiter/ops/flydsl/kernels/preshuffle_gemm.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/preshuffle_gemm.py>) `preshuffle_gemm.py` | [#2546](https://github.com/ROCm/aiter/pull/2546) |
| `aiter/ops/flydsl/mxfp4_gemm1_kernels` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/mxfp4_gemm1_kernels.py>) `mxfp4_gemm1_kernels.py` | [#3832](https://github.com/ROCm/aiter/pull/3832) |
| `aiter/ops/flydsl/mxfp4_gemm2_kernels` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/mxfp4_gemm2_kernels.py>) `mxfp4_gemm2_kernels.py` | [#3832](https://github.com/ROCm/aiter/pull/3832) |
| `aiter/ops/flydsl/mxfp8_128_bpreshuffle_gemm_gfx1250` | 1 | gfx1250 | [source](<../../../aiter/aiter/ops/flydsl/mxfp8_128_bpreshuffle_gemm_gfx1250.py>) `mxfp8_128_bpreshuffle_gemm_gfx1250.py` | [#4527](https://github.com/ROCm/aiter/pull/4527) |
| `aiter/ops/fused_norm_quant_gemm` | 1 | unresolved | [source](<../../../aiter/aiter/ops/fused_norm_quant_gemm.py>) `fused_norm_quant_gemm.py` | [#4978](https://github.com/ROCm/aiter/pull/4978) |
| `aiter/ops/gemm_op_a16w16` | 1 | unresolved | [source](<../../../aiter/aiter/ops/gemm_op_a16w16.py>) `gemm_op_a16w16.py` | [#1048](https://github.com/ROCm/aiter/pull/1048) |
| `aiter/ops/gemm_op_a4w4` | 1 | unresolved | [source](<../../../aiter/aiter/ops/gemm_op_a4w4.py>) `gemm_op_a4w4.py` | [#439](https://github.com/ROCm/aiter/pull/439) |
| `aiter/ops/gemm_op_a4w6` | 1 | unresolved | [source](<../../../aiter/aiter/ops/gemm_op_a4w6.py>) `gemm_op_a4w6.py` | [#5587](https://github.com/ROCm/aiter/pull/5587) |
| `aiter/ops/gemm_op_a6w4` | 1 | unresolved | [source](<../../../aiter/aiter/ops/gemm_op_a6w4.py>) `gemm_op_a6w4.py` | [#5587](https://github.com/ROCm/aiter/pull/5587) |
| `aiter/ops/gemm_op_a6w6` | 1 | unresolved | [source](<../../../aiter/aiter/ops/gemm_op_a6w6.py>) `gemm_op_a6w6.py` | [#4859](https://github.com/ROCm/aiter/pull/4859) |
| `aiter/ops/gemm_op_a8w4` | 1 | unresolved | [source](<../../../aiter/aiter/ops/gemm_op_a8w4.py>) `gemm_op_a8w4.py` | [#3998](https://github.com/ROCm/aiter/pull/3998) |
| `aiter/ops/gemm_op_a8w8` | 1 | unresolved | [source](<../../../aiter/aiter/ops/gemm_op_a8w8.py>) `gemm_op_a8w8.py` | [#72](https://github.com/ROCm/aiter/pull/72) |
| `aiter/ops/gemm_op_common` | 1 | unresolved | [source](<../../../aiter/aiter/ops/gemm_op_common.py>) `gemm_op_common.py` | [#741](https://github.com/ROCm/aiter/pull/741) |
| `aiter/ops/gemm_op_mixed_mxfp` | 1 | unresolved | [source](<../../../aiter/aiter/ops/gemm_op_mixed_mxfp.py>) `gemm_op_mixed_mxfp.py` | [#5587](https://github.com/ROCm/aiter/pull/5587) |
| `aiter/ops/mxfp8fp4gemm_common` | 1 | unresolved | [source](<../../../aiter/aiter/ops/mxfp8fp4gemm_common.py>) `mxfp8fp4gemm_common.py` | [#5699](https://github.com/ROCm/aiter/pull/5699) |
| `aiter/ops/opus/gemm_op_a16w16` | 1 | unresolved | [source](<../../../aiter/aiter/ops/opus/gemm_op_a16w16.py>) `gemm_op_a16w16.py` | [#2945](https://github.com/ROCm/aiter/pull/2945) |
| `aiter/ops/opus/gemm_op_a8w8` | 1 | unresolved | [source](<../../../aiter/aiter/ops/opus/gemm_op_a8w8.py>) `gemm_op_a8w8.py` | [#4204](https://github.com/ROCm/aiter/pull/4204) |
| `aiter/ops/triton/_gluon_kernels/gfx1250/gemm` | 6 | gfx1250 | [source](<../../../aiter/aiter/ops/triton/_gluon_kernels/gfx1250/gemm/basic/gemm_mxfp4.py>) `gemm_mxfp4.py` | [#3359](https://github.com/ROCm/aiter/pull/3359) |
| `aiter/ops/triton/_gluon_kernels/gfx950/gemm` | 3 | gfx950 | [source](<../../../aiter/aiter/ops/triton/_gluon_kernels/gfx950/gemm/basic/gemm_a8w8.py>) `gemm_a8w8.py` | [#4866](https://github.com/ROCm/aiter/pull/4866) |
| `aiter/ops/triton/_triton_kernels` | 1 | unresolved | [source](<../../../aiter/aiter/ops/triton/_triton_kernels/gmm.py>) `gmm.py` | [#1072](https://github.com/ROCm/aiter/pull/1072) |
| `aiter/ops/triton/_triton_kernels/fusions` | 1 | unresolved | [source](<../../../aiter/aiter/ops/triton/_triton_kernels/fusions/fused_bmm_rope_kv_cache.py>) `fused_bmm_rope_kv_cache.py` | [#1847](https://github.com/ROCm/aiter/pull/1847) |
| `aiter/ops/triton/_triton_kernels/gemm` | 26 | unresolved | [source](<../../../aiter/aiter/ops/triton/_triton_kernels/gemm/basic/gemm_a8w8.py>) `gemm_a8w8.py` | [#1638](https://github.com/ROCm/aiter/pull/1638) |
| `aiter/ops/triton/fusions` | 1 | unresolved | [source](<../../../aiter/aiter/ops/triton/fusions/fused_bmm_rope_kv_cache.py>) `fused_bmm_rope_kv_cache.py` | [#1847](https://github.com/ROCm/aiter/pull/1847) |
| `aiter/ops/triton/gemm` | 29 | unresolved | [source](<../../../aiter/aiter/ops/triton/gemm/basic/gemm_a8w8.py>) `gemm_a8w8.py` | [#1638](https://github.com/ROCm/aiter/pull/1638) |
| `aiter/ops/triton/gmm` | 1 | unresolved | [source](<../../../aiter/aiter/ops/triton/gmm.py>) `gmm.py` | [#1072](https://github.com/ROCm/aiter/pull/1072) |
| `aiter/ops/triton/utils` | 3 | unresolved | [source](<../../../aiter/aiter/ops/triton/utils/gmm_common.py>) `gmm_common.py` | [#1072](https://github.com/ROCm/aiter/pull/1072) |
| `csrc/ck_batched_gemm_a8w8/batched_gemm_a8w8.cu` | 1 | unresolved | [source](<../../../aiter/csrc/ck_batched_gemm_a8w8/batched_gemm_a8w8.cu>) `batched_gemm_a8w8.cu` | [#172](https://github.com/ROCm/aiter/pull/172) |
| `csrc/ck_batched_gemm_a8w8/batched_gemm_a8w8_tune.cu` | 1 | unresolved | [source](<../../../aiter/csrc/ck_batched_gemm_a8w8/batched_gemm_a8w8_tune.cu>) `batched_gemm_a8w8_tune.cu` | [#172](https://github.com/ROCm/aiter/pull/172) |
| `csrc/ck_batched_gemm_a8w8/include` | 2 | unresolved | [source](<../../../aiter/csrc/ck_batched_gemm_a8w8/include/batched_gemm_a8w8.h>) `batched_gemm_a8w8.h` | [#172](https://github.com/ROCm/aiter/pull/172) |
| `csrc/ck_batched_gemm_bf16/batched_gemm_bf16.cu` | 1 | unresolved | [source](<../../../aiter/csrc/ck_batched_gemm_bf16/batched_gemm_bf16.cu>) `batched_gemm_bf16.cu` | [#186](https://github.com/ROCm/aiter/pull/186) |
| `csrc/ck_batched_gemm_bf16/batched_gemm_bf16_tune.cu` | 1 | unresolved | [source](<../../../aiter/csrc/ck_batched_gemm_bf16/batched_gemm_bf16_tune.cu>) `batched_gemm_bf16_tune.cu` | [#186](https://github.com/ROCm/aiter/pull/186) |
| `csrc/ck_batched_gemm_bf16/include` | 2 | unresolved | [source](<../../../aiter/csrc/ck_batched_gemm_bf16/include/batched_gemm_bf16.h>) `batched_gemm_bf16.h` | [#186](https://github.com/ROCm/aiter/pull/186) |
| `csrc/ck_deepgemm/deepgemm.cu` | 1 | unresolved | [source](<../../../aiter/csrc/ck_deepgemm/deepgemm.cu>) `deepgemm.cu` | [#1265](https://github.com/ROCm/aiter/pull/1265) |
| `csrc/ck_deepgemm/include` | 2 | unresolved | [source](<../../../aiter/csrc/ck_deepgemm/include/deepgemm.h>) `deepgemm.h` | [#1265](https://github.com/ROCm/aiter/pull/1265) |
| `csrc/ck_gemm_a4w4_blockscale/gemm_a4w4_blockscale.cu` | 1 | unresolved | [source](<../../../aiter/csrc/ck_gemm_a4w4_blockscale/gemm_a4w4_blockscale.cu>) `gemm_a4w4_blockscale.cu` | [#528](https://github.com/ROCm/aiter/pull/528) |
| `csrc/ck_gemm_a4w4_blockscale/gemm_a4w4_blockscale_tune.cu` | 1 | unresolved | [source](<../../../aiter/csrc/ck_gemm_a4w4_blockscale/gemm_a4w4_blockscale_tune.cu>) `gemm_a4w4_blockscale_tune.cu` | [#528](https://github.com/ROCm/aiter/pull/528) |
| `csrc/ck_gemm_a4w4_blockscale/include` | 2 | unresolved | [source](<../../../aiter/csrc/ck_gemm_a4w4_blockscale/include/gemm_a4w4_blockscale.h>) `gemm_a4w4_blockscale.h` | [#528](https://github.com/ROCm/aiter/pull/528) |
| `csrc/ck_gemm_a8w8/gemm_a8w8.cu` | 1 | unresolved | [source](<../../../aiter/csrc/ck_gemm_a8w8/gemm_a8w8.cu>) `gemm_a8w8.cu` | — (commit `e799d84e24`; no PR in subject) |
| `csrc/ck_gemm_a8w8/gemm_a8w8_tune.cu` | 1 | unresolved | [source](<../../../aiter/csrc/ck_gemm_a8w8/gemm_a8w8_tune.cu>) `gemm_a8w8_tune.cu` | [#25](https://github.com/ROCm/aiter/pull/25) |
| `csrc/ck_gemm_a8w8/include` | 2 | unresolved | [source](<../../../aiter/csrc/ck_gemm_a8w8/include/gemm_a8w8.h>) `gemm_a8w8.h` | [#25](https://github.com/ROCm/aiter/pull/25) |
| `csrc/ck_gemm_a8w8_blockscale/gemm_a8w8_blockscale.cu` | 1 | unresolved | [source](<../../../aiter/csrc/ck_gemm_a8w8_blockscale/gemm_a8w8_blockscale.cu>) `gemm_a8w8_blockscale.cu` | [#156](https://github.com/ROCm/aiter/pull/156) |
| `csrc/ck_gemm_a8w8_blockscale/gemm_a8w8_blockscale_cktile.cu` | 1 | unresolved | [source](<../../../aiter/csrc/ck_gemm_a8w8_blockscale/gemm_a8w8_blockscale_cktile.cu>) `gemm_a8w8_blockscale_cktile.cu` | [#1596](https://github.com/ROCm/aiter/pull/1596) |
| `csrc/ck_gemm_a8w8_blockscale/gemm_a8w8_blockscale_cktile_tune.cu` | 1 | unresolved | [source](<../../../aiter/csrc/ck_gemm_a8w8_blockscale/gemm_a8w8_blockscale_cktile_tune.cu>) `gemm_a8w8_blockscale_cktile_tune.cu` | [#1596](https://github.com/ROCm/aiter/pull/1596) |
| `csrc/ck_gemm_a8w8_blockscale/gemm_a8w8_blockscale_lookup_bf16.cu` | 1 | unresolved | [source](<../../../aiter/csrc/ck_gemm_a8w8_blockscale/gemm_a8w8_blockscale_lookup_bf16.cu>) `gemm_a8w8_blockscale_lookup_bf16.cu` | [#3323](https://github.com/ROCm/aiter/pull/3323) |
| `csrc/ck_gemm_a8w8_blockscale/gemm_a8w8_blockscale_lookup_fp16.cu` | 1 | unresolved | [source](<../../../aiter/csrc/ck_gemm_a8w8_blockscale/gemm_a8w8_blockscale_lookup_fp16.cu>) `gemm_a8w8_blockscale_lookup_fp16.cu` | [#3323](https://github.com/ROCm/aiter/pull/3323) |
| `csrc/ck_gemm_a8w8_blockscale/gemm_a8w8_blockscale_tune.cu` | 1 | unresolved | [source](<../../../aiter/csrc/ck_gemm_a8w8_blockscale/gemm_a8w8_blockscale_tune.cu>) `gemm_a8w8_blockscale_tune.cu` | [#156](https://github.com/ROCm/aiter/pull/156) |
| `csrc/ck_gemm_a8w8_blockscale/include` | 5 | unresolved | [source](<../../../aiter/csrc/ck_gemm_a8w8_blockscale/include/gemm_a8w8_blockscale.h>) `gemm_a8w8_blockscale.h` | [#156](https://github.com/ROCm/aiter/pull/156) |
| `csrc/ck_gemm_a8w8_blockscale_bpreshuffle/gemm_a8w8_blockscale_bpreshuffle.cu` | 1 | unresolved | [source](<../../../aiter/csrc/ck_gemm_a8w8_blockscale_bpreshuffle/gemm_a8w8_blockscale_bpreshuffle.cu>) `gemm_a8w8_blockscale_bpreshuffle.cu` | [#955](https://github.com/ROCm/aiter/pull/955) |
| `csrc/ck_gemm_a8w8_blockscale_bpreshuffle/gemm_a8w8_blockscale_bpreshuffle_tune.cu` | 1 | unresolved | [source](<../../../aiter/csrc/ck_gemm_a8w8_blockscale_bpreshuffle/gemm_a8w8_blockscale_bpreshuffle_tune.cu>) `gemm_a8w8_blockscale_bpreshuffle_tune.cu` | [#955](https://github.com/ROCm/aiter/pull/955) |
| `csrc/ck_gemm_a8w8_blockscale_bpreshuffle/include` | 2 | unresolved | [source](<../../../aiter/csrc/ck_gemm_a8w8_blockscale_bpreshuffle/include/gemm_a8w8_blockscale_bpreshuffle.h>) `gemm_a8w8_blockscale_bpreshuffle.h` | [#955](https://github.com/ROCm/aiter/pull/955) |
| `csrc/ck_gemm_a8w8_bpreshuffle/gemm_a8w8_bpreshuffle.cu` | 1 | unresolved | [source](<../../../aiter/csrc/ck_gemm_a8w8_bpreshuffle/gemm_a8w8_bpreshuffle.cu>) `gemm_a8w8_bpreshuffle.cu` | [#513](https://github.com/ROCm/aiter/pull/513) |
| `csrc/ck_gemm_a8w8_bpreshuffle/gemm_a8w8_bpreshuffle_tune.cu` | 1 | unresolved | [source](<../../../aiter/csrc/ck_gemm_a8w8_bpreshuffle/gemm_a8w8_bpreshuffle_tune.cu>) `gemm_a8w8_bpreshuffle_tune.cu` | [#513](https://github.com/ROCm/aiter/pull/513) |
| `csrc/ck_gemm_a8w8_bpreshuffle/include` | 2 | unresolved | [source](<../../../aiter/csrc/ck_gemm_a8w8_bpreshuffle/include/gemm_a8w8_bpreshuffle.h>) `gemm_a8w8_bpreshuffle.h` | [#513](https://github.com/ROCm/aiter/pull/513) |
| `csrc/kernels/fused_norm_quant_gemm` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/fused_norm_quant_gemm.cu>) `fused_norm_quant_gemm.cu` | [#4978](https://github.com/ROCm/aiter/pull/4978) |
| `csrc/kernels/quant_mxfp4_gemm` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/quant_mxfp4_gemm.cu>) `quant_mxfp4_gemm.cu` | [#5587](https://github.com/ROCm/aiter/pull/5587) |
| `csrc/kernels/quant_mxfp6_gemm` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/quant_mxfp6_gemm.cu>) `quant_mxfp6_gemm.cu` | [#4859](https://github.com/ROCm/aiter/pull/4859) |
| `csrc/kernels/solver` | 2 | unresolved | [source](<../../../aiter/csrc/kernels/solver/sytrd_kernels.cu>) `sytrd_kernels.cu` | [#944](https://github.com/ROCm/aiter/pull/944) |
| `csrc/opus_gemm/gfx1250` | 11 | gfx1250 | [source](<../../../aiter/csrc/opus_gemm/include/gfx1250/splitk_reduce_gfx1250.cuh>) `splitk_reduce_gfx1250.cuh` | [#3517](https://github.com/ROCm/aiter/pull/3517) |
| `csrc/opus_gemm/gfx942` | 14 | gfx942 | [source](<../../../aiter/csrc/opus_gemm/include/gfx942/opus_gemm_arch_gfx942.cuh>) `opus_gemm_arch_gfx942.cuh` | [#3491](https://github.com/ROCm/aiter/pull/3491) |
| `csrc/opus_gemm/gfx950` | 18 | gfx950 | [source](<../../../aiter/csrc/opus_gemm/include/gfx950/splitk_reduce_gfx950.cuh>) `splitk_reduce_gfx950.cuh` | [#2945](https://github.com/ROCm/aiter/pull/2945) |
| `csrc/opus_gemm/shared` | 7 | unresolved | [source](<../../../aiter/csrc/opus_gemm/opus_bmm.cu>) `opus_bmm.cu` | [#4320](https://github.com/ROCm/aiter/pull/4320) |
| `csrc/py_itfs_cu/asm_f4gemm.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/asm_f4gemm.cu>) `asm_f4gemm.cu` | [#4037](https://github.com/ROCm/aiter/pull/4037) |
| `csrc/py_itfs_cu/asm_gemm_a16w16.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/asm_gemm_a16w16.cu>) `asm_gemm_a16w16.cu` | [#1048](https://github.com/ROCm/aiter/pull/1048) |
| `csrc/py_itfs_cu/asm_gemm_a4w4.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/asm_gemm_a4w4.cu>) `asm_gemm_a4w4.cu` | [#530](https://github.com/ROCm/aiter/pull/530) |
| `csrc/py_itfs_cu/asm_gemm_a4w6.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/asm_gemm_a4w6.cu>) `asm_gemm_a4w6.cu` | [#5587](https://github.com/ROCm/aiter/pull/5587) |
| `csrc/py_itfs_cu/asm_gemm_a6w4.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/asm_gemm_a6w4.cu>) `asm_gemm_a6w4.cu` | [#5587](https://github.com/ROCm/aiter/pull/5587) |
| `csrc/py_itfs_cu/asm_gemm_a6w6.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/asm_gemm_a6w6.cu>) `asm_gemm_a6w6.cu` | [#4859](https://github.com/ROCm/aiter/pull/4859) |
| `csrc/py_itfs_cu/asm_gemm_a8w8.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/asm_gemm_a8w8.cu>) `asm_gemm_a8w8.cu` | [#530](https://github.com/ROCm/aiter/pull/530) |
| `csrc/py_itfs_cu/asm_mxfp8fp4gemm.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/asm_mxfp8fp4gemm.cu>) `asm_mxfp8fp4gemm.cu` | [#4037](https://github.com/ROCm/aiter/pull/4037) |
| `csrc/py_itfs_cu/gemm_common.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/gemm_common.cu>) `gemm_common.cu` | [#741](https://github.com/ROCm/aiter/pull/741) |
| `csrc/pybind/opus_gemm_pybind.cu` | 1 | unresolved | [source](<../../../aiter/csrc/pybind/opus_gemm_pybind.cu>) `opus_gemm_pybind.cu` | [#2945](https://github.com/ROCm/aiter/pull/2945) |
| `hsa/bf16gemm` | 2 | gfx942, gfx950 | [source](<../../../aiter/hsa/gfx942/bf16gemm/bf16gemm_fp32bf16.csv>) `bf16gemm_fp32bf16.csv` | [#1439](https://github.com/ROCm/aiter/pull/1439) |
| `hsa/f4f6gemm` | 1 | gfx950 | [source](<../../../aiter/hsa/gfx950/f4f6gemm/f4f6gemm_bf16_per1x32Fp4Fp6.csv>) `f4f6gemm_bf16_per1x32Fp4Fp6.csv` | [#5587](https://github.com/ROCm/aiter/pull/5587) |
| `hsa/f4gemm` | 3 | gfx1250, gfx942, gfx950 | [source](<../../../aiter/hsa/gfx1250/f4gemm/f4gemm.csv>) `f4gemm.csv` | [#3996](https://github.com/ROCm/aiter/pull/3996) |
| `hsa/f6f4gemm` | 1 | gfx950 | [source](<../../../aiter/hsa/gfx950/f6f4gemm/f6f4gemm_bf16_per1x32Fp6Fp4.csv>) `f6f4gemm_bf16_per1x32Fp6Fp4.csv` | [#5587](https://github.com/ROCm/aiter/pull/5587) |
| `hsa/f6gemm` | 1 | gfx950 | [source](<../../../aiter/hsa/gfx950/f6gemm/f6gemm_bf16_per1x32Fp6.csv>) `f6gemm_bf16_per1x32Fp6.csv` | [#4859](https://github.com/ROCm/aiter/pull/4859) |
| `hsa/fp8gemm_blockscale` | 2 | gfx942, gfx950 | [source](<../../../aiter/hsa/gfx942/fp8gemm_blockscale/fp8gemm_bf16_blockscale.csv>) `fp8gemm_bf16_blockscale.csv` | [#1504](https://github.com/ROCm/aiter/pull/1504) |
| `hsa/i8gemm` | 2 | gfx942, gfx950 | [source](<../../../aiter/hsa/gfx942/i8gemm/i8gemm_bf16_perTokenI8.csv>) `i8gemm_bf16_perTokenI8.csv` | [#1161](https://github.com/ROCm/aiter/pull/1161) |
| `hsa/mxfp8fp4gemm` | 1 | gfx1250 | [source](<../../../aiter/hsa/gfx1250/mxfp8fp4gemm/mxfp8fp4gemm.csv>) `mxfp8fp4gemm.csv` | [#3998](https://github.com/ROCm/aiter/pull/3998) |

## moe (68 groups)

| Source-family key | Files | Explicit arch tags (not GPU validation) | Representative source | PR at file origin |
|---|---:|---|---|---|
| `aiter/ops/comm_fused_moe_runtime` | 1 | unresolved | [source](<../../../aiter/aiter/ops/comm_fused_moe_runtime.py>) `comm_fused_moe_runtime.py` | [#4985](https://github.com/ROCm/aiter/pull/4985) |
| `aiter/ops/flydsl/comm_fused_moe_host` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/comm_fused_moe_host.py>) `comm_fused_moe_host.py` | [#4985](https://github.com/ROCm/aiter/pull/4985) |
| `aiter/ops/flydsl/fused_moe_gfx942` | 1 | gfx942 | [source](<../../../aiter/aiter/ops/flydsl/fused_moe_gfx942.py>) `fused_moe_gfx942.py` | [#3987](https://github.com/ROCm/aiter/pull/3987) |
| `aiter/ops/flydsl/grouped_moe_gfx1250` | 1 | gfx1250 | [source](<../../../aiter/aiter/ops/flydsl/grouped_moe_gfx1250.py>) `grouped_moe_gfx1250.py` | [#3460](https://github.com/ROCm/aiter/pull/3460) |
| `aiter/ops/flydsl/kernels/comm_fused_moe` | 6 | gfx950 | [source](<../../../aiter/aiter/ops/flydsl/kernels/comm_fused_moe/gfx950/a8w4/atomic.py>) `atomic.py` | [#4985](https://github.com/ROCm/aiter/pull/4985) |
| `aiter/ops/flydsl/kernels/mega_moe` | 11 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/mega_moe/gemm1.py>) `gemm1.py` | [#4439](https://github.com/ROCm/aiter/pull/4439) |
| `aiter/ops/flydsl/kernels/mega_moe_gfx1250` | 9 | gfx1250 | [source](<../../../aiter/aiter/ops/flydsl/kernels/mega_moe_gfx1250/types.py>) `types.py` | [#4785](https://github.com/ROCm/aiter/pull/4785) |
| `aiter/ops/flydsl/kernels/mixed_moe_gemm_2stage.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/mixed_moe_gemm_2stage.py>) `mixed_moe_gemm_2stage.py` | [#2113](https://github.com/ROCm/aiter/pull/2113) |
| `aiter/ops/flydsl/kernels/mixed_moe_gemm_2stage_common.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/mixed_moe_gemm_2stage_common.py>) `mixed_moe_gemm_2stage_common.py` | [#4269](https://github.com/ROCm/aiter/pull/4269) |
| `aiter/ops/flydsl/kernels/moe_2stage_a16wmix` | 3 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/moe_2stage_a16wmix/gemm1.py>) `gemm1.py` | [#4502](https://github.com/ROCm/aiter/pull/4502) |
| `aiter/ops/flydsl/kernels/moe_contiguous_psum.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/moe_contiguous_psum.py>) `moe_contiguous_psum.py` | [#3460](https://github.com/ROCm/aiter/pull/3460) |
| `aiter/ops/flydsl/kernels/moe_fused_route_quant_scatter.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/moe_fused_route_quant_scatter.py>) `moe_fused_route_quant_scatter.py` | [#3851](https://github.com/ROCm/aiter/pull/3851) |
| `aiter/ops/flydsl/kernels/moe_g2l_lut.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/moe_g2l_lut.py>) `moe_g2l_lut.py` | [#4394](https://github.com/ROCm/aiter/pull/4394) |
| `aiter/ops/flydsl/kernels/moe_gather_reduce.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/moe_gather_reduce.py>) `moe_gather_reduce.py` | [#3460](https://github.com/ROCm/aiter/pull/3460) |
| `aiter/ops/flydsl/kernels/moe_gemm_2stage_gfx942.py` | 1 | gfx942 | [source](<../../../aiter/aiter/ops/flydsl/kernels/moe_gemm_2stage_gfx942.py>) `moe_gemm_2stage_gfx942.py` | [#3987](https://github.com/ROCm/aiter/pull/3987) |
| `aiter/ops/flydsl/kernels/moe_gemm_2stage_gfx942_utils.py` | 1 | gfx942 | [source](<../../../aiter/aiter/ops/flydsl/kernels/moe_gemm_2stage_gfx942_utils.py>) `moe_gemm_2stage_gfx942_utils.py` | [#3987](https://github.com/ROCm/aiter/pull/3987) |
| `aiter/ops/flydsl/kernels/moe_reduce.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/moe_reduce.py>) `moe_reduce.py` | [#4596](https://github.com/ROCm/aiter/pull/4596) |
| `aiter/ops/flydsl/kernels/moe_route_maps.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/moe_route_maps.py>) `moe_route_maps.py` | [#3460](https://github.com/ROCm/aiter/pull/3460) |
| `aiter/ops/flydsl/kernels/moe_scatter_copy_preshuffle_scale.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/moe_scatter_copy_preshuffle_scale.py>) `moe_scatter_copy_preshuffle_scale.py` | [#3460](https://github.com/ROCm/aiter/pull/3460) |
| `aiter/ops/flydsl/kernels/moe_scatter_copy_token.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/moe_scatter_copy_token.py>) `moe_scatter_copy_token.py` | [#3460](https://github.com/ROCm/aiter/pull/3460) |
| `aiter/ops/flydsl/kernels/moe_sorting_kernel.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/moe_sorting_kernel.py>) `moe_sorting_kernel.py` | [#3266](https://github.com/ROCm/aiter/pull/3266) |
| `aiter/ops/flydsl/kernels/mxmoe_dispatcher.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/mxmoe_dispatcher.py>) `mxmoe_dispatcher.py` | [#4179](https://github.com/ROCm/aiter/pull/4179) |
| `aiter/ops/flydsl/kernels/mxmoe_gemm_v2.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/mxmoe_gemm_v2.py>) `mxmoe_gemm_v2.py` | [#4179](https://github.com/ROCm/aiter/pull/4179) |
| `aiter/ops/flydsl/moe_common` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/moe_common.py>) `moe_common.py` | [#2951](https://github.com/ROCm/aiter/pull/2951) |
| `aiter/ops/flydsl/moe_kernels` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/moe_kernels.py>) `moe_kernels.py` | [#2113](https://github.com/ROCm/aiter/pull/2113) |
| `aiter/ops/flydsl/moe_sorting` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/moe_sorting.py>) `moe_sorting.py` | [#3266](https://github.com/ROCm/aiter/pull/3266) |
| `aiter/ops/moe_mxfp4_aux` | 1 | unresolved | [source](<../../../aiter/aiter/ops/moe_mxfp4_aux.py>) `moe_mxfp4_aux.py` | [#3832](https://github.com/ROCm/aiter/pull/3832) |
| `aiter/ops/moe_op` | 1 | unresolved | [source](<../../../aiter/aiter/ops/moe_op.py>) `moe_op.py` | [#72](https://github.com/ROCm/aiter/pull/72) |
| `aiter/ops/moe_sorting` | 1 | unresolved | [source](<../../../aiter/aiter/ops/moe_sorting.py>) `moe_sorting.py` | [#72](https://github.com/ROCm/aiter/pull/72) |
| `aiter/ops/moe_sorting_opus` | 1 | unresolved | [source](<../../../aiter/aiter/ops/moe_sorting_opus.py>) `moe_sorting_opus.py` | [#2077](https://github.com/ROCm/aiter/pull/2077) |
| `aiter/ops/opus/moe_stage1_a8w4` | 1 | unresolved | [source](<../../../aiter/aiter/ops/opus/moe_stage1_a8w4.py>) `moe_stage1_a8w4.py` | [#4464](https://github.com/ROCm/aiter/pull/4464) |
| `aiter/ops/opus/moe_stage2_a8w4` | 1 | unresolved | [source](<../../../aiter/aiter/ops/opus/moe_stage2_a8w4.py>) `moe_stage2_a8w4.py` | [#3856](https://github.com/ROCm/aiter/pull/3856) |
| `aiter/ops/triton/_gluon_kernels/gfx1250/moe` | 4 | gfx1250 | [source](<../../../aiter/aiter/ops/triton/_gluon_kernels/gfx1250/moe/reduce.py>) `reduce.py` | [#3970](https://github.com/ROCm/aiter/pull/3970) |
| `aiter/ops/triton/_gluon_kernels/gfx942/moe` | 1 | gfx942 | [source](<../../../aiter/aiter/ops/triton/_gluon_kernels/gfx942/moe/moe_op_gemm_int8_smoothquant.py>) `moe_op_gemm_int8_smoothquant.py` | [#2441](https://github.com/ROCm/aiter/pull/2441) |
| `aiter/ops/triton/_gluon_kernels/gfx950/moe` | 1 | gfx950 | [source](<../../../aiter/aiter/ops/triton/_gluon_kernels/gfx950/moe/moe_op_gemm_a16w4.py>) `moe_op_gemm_a16w4.py` | [#5355](https://github.com/ROCm/aiter/pull/5355) |
| `aiter/ops/triton/_triton_kernels/moe` | 16 | unresolved | [source](<../../../aiter/aiter/ops/triton/_triton_kernels/moe/reduce.py>) `reduce.py` | [#2583](https://github.com/ROCm/aiter/pull/2583) |
| `aiter/ops/triton/moe` | 16 | unresolved | [source](<../../../aiter/aiter/ops/triton/moe/reduce.py>) `reduce.py` | [#2583](https://github.com/ROCm/aiter/pull/2583) |
| `aiter/ops/triton/utils` | 3 | unresolved | [source](<../../../aiter/aiter/ops/triton/utils/moe_common.py>) `moe_common.py` | [#512](https://github.com/ROCm/aiter/pull/512) |
| `csrc/ck_gemm_moe_2stages_codegen/gemm_moe_ck2stages.cu` | 1 | unresolved | [source](<../../../aiter/csrc/ck_gemm_moe_2stages_codegen/gemm_moe_ck2stages.cu>) `gemm_moe_ck2stages.cu` | [#531](https://github.com/ROCm/aiter/pull/531) |
| `csrc/ck_gemm_moe_2stages_codegen/gemm_moe_ck2stages.h` | 1 | unresolved | [source](<../../../aiter/csrc/ck_gemm_moe_2stages_codegen/gemm_moe_ck2stages.h>) `gemm_moe_ck2stages.h` | [#531](https://github.com/ROCm/aiter/pull/531) |
| `csrc/ck_gemm_moe_2stages_codegen/gemm_moe_ck2stages_common.cuh` | 1 | unresolved | [source](<../../../aiter/csrc/ck_gemm_moe_2stages_codegen/gemm_moe_ck2stages_common.cuh>) `gemm_moe_ck2stages_common.cuh` | [#531](https://github.com/ROCm/aiter/pull/531) |
| `csrc/ck_gemm_moe_2stages_codegen/gemm_moe_ck2stages_common_blockscale.cuh` | 1 | unresolved | [source](<../../../aiter/csrc/ck_gemm_moe_2stages_codegen/gemm_moe_ck2stages_common_blockscale.cuh>) `gemm_moe_ck2stages_common_blockscale.cuh` | [#531](https://github.com/ROCm/aiter/pull/531) |
| `csrc/ck_gemm_moe_2stages_codegen/gemm_moe_ck2stages_common_mxfp4.cuh` | 1 | unresolved | [source](<../../../aiter/csrc/ck_gemm_moe_2stages_codegen/gemm_moe_ck2stages_common_mxfp4.cuh>) `gemm_moe_ck2stages_common_mxfp4.cuh` | [#580](https://github.com/ROCm/aiter/pull/580) |
| `csrc/ck_gemm_moe_2stages_codegen/gemm_moe_ck2stages_common_mxfp4_bns.cuh` | 1 | unresolved | [source](<../../../aiter/csrc/ck_gemm_moe_2stages_codegen/gemm_moe_ck2stages_common_mxfp4_bns.cuh>) `gemm_moe_ck2stages_common_mxfp4_bns.cuh` | [#1266](https://github.com/ROCm/aiter/pull/1266) |
| `csrc/ck_tile_gemm_moe_2stages/include` | 2 | unresolved | [source](<../../../aiter/csrc/ck_tile_gemm_moe_2stages/include/moe_cktile2stages.h>) `moe_cktile2stages.h` | [#1341](https://github.com/ROCm/aiter/pull/1341) |
| `csrc/ck_tile_gemm_moe_2stages/moe_cktile2stages.cu` | 1 | unresolved | [source](<../../../aiter/csrc/ck_tile_gemm_moe_2stages/moe_cktile2stages.cu>) `moe_cktile2stages.cu` | [#1341](https://github.com/ROCm/aiter/pull/1341) |
| `csrc/kernels/moe_align_block_size_kernels` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/moe_align_block_size_kernels.cu>) `moe_align_block_size_kernels.cu` | — (commit `fcb6484f81`; no PR in subject) |
| `csrc/kernels/moe_fused_gate` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/moe_fused_gate.cu>) `moe_fused_gate.cu` | [#700](https://github.com/ROCm/aiter/pull/700) |
| `csrc/kernels/mxfp4_moe` | 7 | unresolved | [source](<../../../aiter/csrc/kernels/mxfp4_moe/moe_mxfp4_aux.cu>) `moe_mxfp4_aux.cu` | [#3832](https://github.com/ROCm/aiter/pull/3832) |
| `csrc/opus_moe` | 19 | gfx950, unresolved | [source](<../../../aiter/csrc/opus_moe/opus_moe.cu>) `opus_moe.cu` | [#3856](https://github.com/ROCm/aiter/pull/3856) |
| `csrc/py_itfs_ck/moe_ck_2stages_gemm_impl` | 40 | unresolved | [source](<../../../aiter/csrc/py_itfs_ck/moe_ck_2stages_gemm_impl/moe_ck_gemm1_instance_pertoken_b16.cu>) `moe_ck_gemm1_instance_pertoken_b16.cu` | [#228](https://github.com/ROCm/aiter/pull/228) |
| `csrc/py_itfs_ck/moe_ck_2stages_kernel.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_ck/moe_ck_2stages_kernel.cu>) `moe_ck_2stages_kernel.cu` | [#95](https://github.com/ROCm/aiter/pull/95) |
| `csrc/py_itfs_ck/moe_sorting_kernels.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_ck/moe_sorting_kernels.cu>) `moe_sorting_kernels.cu` | — (commit `ad7ee1fb89`; no PR in subject) |
| `csrc/py_itfs_cu/asm_fmoe.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/asm_fmoe.cu>) `asm_fmoe.cu` | [#530](https://github.com/ROCm/aiter/pull/530) |
| `csrc/py_itfs_cu/asm_moe_2stage.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/asm_moe_2stage.cu>) `asm_moe_2stage.cu` | [#530](https://github.com/ROCm/aiter/pull/530) |
| `csrc/py_itfs_cu/moe_sorting_opus_kernels.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/moe_sorting_opus_kernels.cu>) `moe_sorting_opus_kernels.cu` | [#2077](https://github.com/ROCm/aiter/pull/2077) |
| `csrc/pybind/moe_ck_2stages_pybind.cu` | 1 | unresolved | [source](<../../../aiter/csrc/pybind/moe_ck_2stages_pybind.cu>) `moe_ck_2stages_pybind.cu` | [#95](https://github.com/ROCm/aiter/pull/95) |
| `csrc/pybind/moe_ck_pybind.cu` | 1 | unresolved | [source](<../../../aiter/csrc/pybind/moe_ck_pybind.cu>) `moe_ck_pybind.cu` | [#62](https://github.com/ROCm/aiter/pull/62) |
| `csrc/pybind/moe_cktile_2stages_pybind.cu` | 1 | unresolved | [source](<../../../aiter/csrc/pybind/moe_cktile_2stages_pybind.cu>) `moe_cktile_2stages_pybind.cu` | [#1341](https://github.com/ROCm/aiter/pull/1341) |
| `csrc/pybind/moe_mxfp4_aux_pybind.cu` | 1 | unresolved | [source](<../../../aiter/csrc/pybind/moe_mxfp4_aux_pybind.cu>) `moe_mxfp4_aux_pybind.cu` | [#3832](https://github.com/ROCm/aiter/pull/3832) |
| `csrc/pybind/moe_op_pybind.cu` | 1 | unresolved | [source](<../../../aiter/csrc/pybind/moe_op_pybind.cu>) `moe_op_pybind.cu` | — (commit `fcb6484f81`; no PR in subject) |
| `csrc/pybind/moe_sorting_opus_pybind.cu` | 1 | unresolved | [source](<../../../aiter/csrc/pybind/moe_sorting_opus_pybind.cu>) `moe_sorting_opus_pybind.cu` | [#2077](https://github.com/ROCm/aiter/pull/2077) |
| `csrc/pybind/moe_sorting_pybind.cu` | 1 | unresolved | [source](<../../../aiter/csrc/pybind/moe_sorting_pybind.cu>) `moe_sorting_pybind.cu` | — (commit `fcb6484f81`; no PR in subject) |
| `csrc/pybind/moe_topk_ck_pybind.cu` | 1 | unresolved | [source](<../../../aiter/csrc/pybind/moe_topk_ck_pybind.cu>) `moe_topk_ck_pybind.cu` | [#3893](https://github.com/ROCm/aiter/pull/3893) |
| `csrc/pybind/moe_topk_pybind.cu` | 1 | unresolved | [source](<../../../aiter/csrc/pybind/moe_topk_pybind.cu>) `moe_topk_pybind.cu` | [#1251](https://github.com/ROCm/aiter/pull/1251) |
| `csrc/pybind/opus_moe_pybind.cu` | 1 | unresolved | [source](<../../../aiter/csrc/pybind/opus_moe_pybind.cu>) `opus_moe_pybind.cu` | [#3856](https://github.com/ROCm/aiter/pull/3856) |
| `hsa/fmoe` | 63 | gfx942, gfx950 | [source](<../../../aiter/hsa/gfx942/fmoe/gelu/fmoe_bf16_noquant_g1u0_gelu.csv>) `fmoe_bf16_noquant_g1u0_gelu.csv` | [#702](https://github.com/ROCm/aiter/pull/702) |
| `hsa/fmoe_2stages` | 8 | gfx942, gfx950 | [source](<../../../aiter/hsa/gfx942/fmoe_2stages/fmoe_stage1_bf16_pertokenFp8_g1u1.csv>) `fmoe_stage1_bf16_pertokenFp8_g1u1.csv` | [#332](https://github.com/ROCm/aiter/pull/332) |

## normalization (17 groups)

| Source-family key | Files | Explicit arch tags (not GPU validation) | Representative source | PR at file origin |
|---|---:|---|---|---|
| `aiter/ops/fused_qk_rmsnorm_group_quant` | 1 | unresolved | [source](<../../../aiter/aiter/ops/fused_qk_rmsnorm_group_quant.py>) `fused_qk_rmsnorm_group_quant.py` | [#2527](https://github.com/ROCm/aiter/pull/2527) |
| `aiter/ops/gated_rmsnorm_fp8_group_quant` | 1 | unresolved | [source](<../../../aiter/aiter/ops/gated_rmsnorm_fp8_group_quant.py>) `gated_rmsnorm_fp8_group_quant.py` | [#2499](https://github.com/ROCm/aiter/pull/2499) |
| `aiter/ops/gated_rmsnorm_fp8_per_token_quant` | 1 | unresolved | [source](<../../../aiter/aiter/ops/gated_rmsnorm_fp8_per_token_quant.py>) `gated_rmsnorm_fp8_per_token_quant.py` | [#3844](https://github.com/ROCm/aiter/pull/3844) |
| `aiter/ops/groupnorm` | 1 | unresolved | [source](<../../../aiter/aiter/ops/groupnorm.py>) `groupnorm.py` | [#1742](https://github.com/ROCm/aiter/pull/1742) |
| `aiter/ops/norm` | 1 | unresolved | [source](<../../../aiter/aiter/ops/norm.py>) `norm.py` | [#72](https://github.com/ROCm/aiter/pull/72) |
| `aiter/ops/rmsnorm` | 1 | unresolved | [source](<../../../aiter/aiter/ops/rmsnorm.py>) `rmsnorm.py` | [#72](https://github.com/ROCm/aiter/pull/72) |
| `aiter/ops/triton/_gluon_kernels/gfx1250/norm` | 2 | gfx1250 | [source](<../../../aiter/aiter/ops/triton/_gluon_kernels/gfx1250/norm/fused_rmsnorm_add.py>) `fused_rmsnorm_add.py` | [#3444](https://github.com/ROCm/aiter/pull/3444) |
| `aiter/ops/triton/_triton_kernels/fusions` | 2 | unresolved | [source](<../../../aiter/aiter/ops/triton/_triton_kernels/fusions/fused_rmsnorm_indexed_adaln.py>) `fused_rmsnorm_indexed_adaln.py` | [#4659](https://github.com/ROCm/aiter/pull/4659) |
| `aiter/ops/triton/_triton_kernels/normalization` | 4 | unresolved | [source](<../../../aiter/aiter/ops/triton/_triton_kernels/normalization/norm.py>) `norm.py` | [#1638](https://github.com/ROCm/aiter/pull/1638) |
| `aiter/ops/triton/fusions` | 2 | unresolved | [source](<../../../aiter/aiter/ops/triton/fusions/fused_rmsnorm_indexed_adaln.py>) `fused_rmsnorm_indexed_adaln.py` | [#4659](https://github.com/ROCm/aiter/pull/4659) |
| `aiter/ops/triton/normalization` | 4 | unresolved | [source](<../../../aiter/aiter/ops/triton/normalization/norm.py>) `norm.py` | [#1638](https://github.com/ROCm/aiter/pull/1638) |
| `aiter/ops/triton/utils` | 1 | unresolved | [source](<../../../aiter/aiter/ops/triton/utils/normalization_config_utils.py>) `normalization_config_utils.py` | [#5305](https://github.com/ROCm/aiter/pull/5305) |
| `csrc/kernels/fused_qk_rmsnorm_group_quant` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/fused_qk_rmsnorm_group_quant.cu>) `fused_qk_rmsnorm_group_quant.cu` | [#2527](https://github.com/ROCm/aiter/pull/2527) |
| `csrc/kernels/gated_rmsnorm_quant_kernels` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/gated_rmsnorm_quant_kernels.cu>) `gated_rmsnorm_quant_kernels.cu` | [#2499](https://github.com/ROCm/aiter/pull/2499) |
| `csrc/kernels/groupnorm` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/groupnorm.cu>) `groupnorm.cu` | [#1742](https://github.com/ROCm/aiter/pull/1742) |
| `csrc/kernels/rmsnorm` | 6 | unresolved | [source](<../../../aiter/csrc/kernels/rmsnorm/rmsnorm_opus_quant.cu>) `rmsnorm_opus_quant.cu` | [#4059](https://github.com/ROCm/aiter/pull/4059) |
| `csrc/kernels/rmsnorm_quant_kernels` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/rmsnorm_quant_kernels.cu>) `rmsnorm_quant_kernels.cu` | [#1907](https://github.com/ROCm/aiter/pull/1907) |

## quantization (8 groups)

| Source-family key | Files | Explicit arch tags (not GPU validation) | Representative source | PR at file origin |
|---|---:|---|---|---|
| `aiter/ops/flydsl/kernels/quant_utils.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/quant_utils.py>) `quant_utils.py` | [#3212](https://github.com/ROCm/aiter/pull/3212) |
| `aiter/ops/quant` | 1 | unresolved | [source](<../../../aiter/aiter/ops/quant.py>) `quant.py` | [#72](https://github.com/ROCm/aiter/pull/72) |
| `aiter/ops/triton/_gluon_kernels/gfx1250/quant` | 1 | gfx1250 | [source](<../../../aiter/aiter/ops/triton/_gluon_kernels/gfx1250/quant/fused_mxfp4_quant.py>) `fused_mxfp4_quant.py` | [#3093](https://github.com/ROCm/aiter/pull/3093) |
| `aiter/ops/triton/_triton_kernels/quant` | 7 | unresolved | [source](<../../../aiter/aiter/ops/triton/_triton_kernels/quant/quant.py>) `quant.py` | [#1638](https://github.com/ROCm/aiter/pull/1638) |
| `aiter/ops/triton/quant` | 8 | unresolved | [source](<../../../aiter/aiter/ops/triton/quant/quant.py>) `quant.py` | [#1638](https://github.com/ROCm/aiter/pull/1638) |
| `csrc/kernels/dsv4_dequant_gather_k` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/dsv4_dequant_gather_k.cu>) `dsv4_dequant_gather_k.cu` | [#5680](https://github.com/ROCm/aiter/pull/5680) |
| `csrc/kernels/quant_kernels` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/quant_kernels.cu>) `quant_kernels.cu` | [#62](https://github.com/ROCm/aiter/pull/62) |
| `csrc/kernels/quant_mxfp4` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/quant_mxfp4.cu>) `quant_mxfp4.cu` | [#2976](https://github.com/ROCm/aiter/pull/2976) |

## communication (11 groups)

| Source-family key | Files | Explicit arch tags (not GPU validation) | Representative source | PR at file origin |
|---|---:|---|---|---|
| `aiter/ops/communication` | 1 | unresolved | [source](<../../../aiter/aiter/ops/communication.py>) `communication.py` | [#72](https://github.com/ROCm/aiter/pull/72) |
| `aiter/ops/custom_all_reduce` | 1 | unresolved | [source](<../../../aiter/aiter/ops/custom_all_reduce.py>) `custom_all_reduce.py` | [#72](https://github.com/ROCm/aiter/pull/72) |
| `aiter/ops/flydsl/kernels/communication_ops_utils.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/communication_ops_utils.py>) `communication_ops_utils.py` | [#3924](https://github.com/ROCm/aiter/pull/3924) |
| `aiter/ops/flydsl/kernels/quick_allreduce_int4.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/quick_allreduce_int4.py>) `quick_allreduce_int4.py` | [#4970](https://github.com/ROCm/aiter/pull/4970) |
| `aiter/ops/flydsl/quick_allreduce_int4` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/quick_allreduce_int4.py>) `quick_allreduce_int4.py` | [#4970](https://github.com/ROCm/aiter/pull/4970) |
| `aiter/ops/flydsl/quick_allreduce_int4_ipc` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/quick_allreduce_int4_ipc.py>) `quick_allreduce_int4_ipc.py` | [#4970](https://github.com/ROCm/aiter/pull/4970) |
| `aiter/ops/quick_all_reduce` | 1 | unresolved | [source](<../../../aiter/aiter/ops/quick_all_reduce.py>) `quick_all_reduce.py` | [#801](https://github.com/ROCm/aiter/pull/801) |
| `aiter/ops/triton/comms` | 4 | unresolved | [source](<../../../aiter/aiter/ops/triton/comms/iris.py>) `iris.py` | [#1464](https://github.com/ROCm/aiter/pull/1464) |
| `csrc/kernels/custom_all_reduce` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/custom_all_reduce.cu>) `custom_all_reduce.cu` | — (commit `fcb6484f81`; no PR in subject) |
| `csrc/kernels/custom_all_reduce_gfx1250` | 1 | gfx1250 | [source](<../../../aiter/csrc/kernels/custom_all_reduce_gfx1250.cu>) `custom_all_reduce_gfx1250.cu` | [#4153](https://github.com/ROCm/aiter/pull/4153) |
| `csrc/kernels/quick_all_reduce` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/quick_all_reduce.cu>) `quick_all_reduce.cu` | [#801](https://github.com/ROCm/aiter/pull/801) |

## sampling-topk (16 groups)

| Source-family key | Files | Explicit arch tags (not GPU validation) | Representative source | PR at file origin |
|---|---:|---|---|---|
| `aiter/ops/flydsl/kernels/topk` | 6 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/topk/topk_per_row_argmax.py>) `topk_per_row_argmax.py` | [#5363](https://github.com/ROCm/aiter/pull/5363) |
| `aiter/ops/flydsl/topk` | 3 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/topk/topk_per_row.py>) `topk_per_row.py` | [#5363](https://github.com/ROCm/aiter/pull/5363) |
| `aiter/ops/sample` | 1 | unresolved | [source](<../../../aiter/aiter/ops/sample.py>) `sample.py` | [#1117](https://github.com/ROCm/aiter/pull/1117) |
| `aiter/ops/topk` | 1 | unresolved | [source](<../../../aiter/aiter/ops/topk.py>) `topk.py` | [#163](https://github.com/ROCm/aiter/pull/163) |
| `aiter/ops/topk_plain` | 1 | unresolved | [source](<../../../aiter/aiter/ops/topk_plain.py>) `topk_plain.py` | [#1344](https://github.com/ROCm/aiter/pull/1344) |
| `aiter/ops/topk_select` | 1 | unresolved | [source](<../../../aiter/aiter/ops/topk_select.py>) `topk_select.py` | [#5499](https://github.com/ROCm/aiter/pull/5499) |
| `aiter/ops/triton/_triton_kernels` | 1 | unresolved | [source](<../../../aiter/aiter/ops/triton/_triton_kernels/topk.py>) `topk.py` | [#939](https://github.com/ROCm/aiter/pull/939) |
| `aiter/ops/triton/topk` | 1 | unresolved | [source](<../../../aiter/aiter/ops/triton/topk.py>) `topk.py` | [#458](https://github.com/ROCm/aiter/pull/458) |
| `csrc/kernels/sample_kernels` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/sample_kernels.cu>) `sample_kernels.cu` | [#1117](https://github.com/ROCm/aiter/pull/1117) |
| `csrc/kernels/topk_gating` | 3 | unresolved | [source](<../../../aiter/csrc/kernels/topk_gating/topk_sigmoid.cu>) `topk_sigmoid.cu` | [#4460](https://github.com/ROCm/aiter/pull/4460) |
| `csrc/kernels/topk_gating_kernels` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/topk_gating_kernels.cu>) `topk_gating_kernels.cu` | [#3067](https://github.com/ROCm/aiter/pull/3067) |
| `csrc/kernels/topk_per_row_kernels` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/topk_per_row_kernels.cu>) `topk_per_row_kernels.cu` | [#1262](https://github.com/ROCm/aiter/pull/1262) |
| `csrc/kernels/topk_plain_kernels` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/topk_plain_kernels.cu>) `topk_plain_kernels.cu` | [#1344](https://github.com/ROCm/aiter/pull/1344) |
| `csrc/kernels/topk_softmax_kernels` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/topk_softmax_kernels.cu>) `topk_softmax_kernels.cu` | — (commit `fcb6484f81`; no PR in subject) |
| `csrc/kernels/topk_softmax_kernels_group` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/topk_softmax_kernels_group.cu>) `topk_softmax_kernels_group.cu` | [#163](https://github.com/ROCm/aiter/pull/163) |
| `hsa/topksoftmax` | 2 | gfx942, gfx950 | [source](<../../../aiter/hsa/gfx942/topksoftmax/topksoftmax.csv>) `topksoftmax.csv` | [#1887](https://github.com/ROCm/aiter/pull/1887) |

## rope-position (6 groups)

| Source-family key | Files | Explicit arch tags (not GPU validation) | Representative source | PR at file origin |
|---|---:|---|---|---|
| `aiter/ops/pos_encoding` | 1 | unresolved | [source](<../../../aiter/aiter/ops/pos_encoding.py>) `pos_encoding.py` | [#72](https://github.com/ROCm/aiter/pull/72) |
| `aiter/ops/rope` | 1 | unresolved | [source](<../../../aiter/aiter/ops/rope.py>) `rope.py` | [#121](https://github.com/ROCm/aiter/pull/121) |
| `aiter/ops/triton/_triton_kernels/rope` | 5 | unresolved | [source](<../../../aiter/aiter/ops/triton/_triton_kernels/rope/rope.py>) `rope.py` | [#1638](https://github.com/ROCm/aiter/pull/1638) |
| `aiter/ops/triton/rope` | 5 | unresolved | [source](<../../../aiter/aiter/ops/triton/rope/rope.py>) `rope.py` | [#1638](https://github.com/ROCm/aiter/pull/1638) |
| `csrc/kernels/pos_encoding_kernels` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/pos_encoding_kernels.cu>) `pos_encoding_kernels.cu` | — (commit `fcb6484f81`; no PR in subject) |
| `csrc/kernels/rope` | 17 | unresolved | [source](<../../../aiter/csrc/kernels/rope/general_1c_2d_bwd_kernels.cu>) `general_1c_2d_bwd_kernels.cu` | [#2534](https://github.com/ROCm/aiter/pull/2534) |

## convolution (6 groups)

| Source-family key | Files | Explicit arch tags (not GPU validation) | Representative source | PR at file origin |
|---|---:|---|---|---|
| `aiter/ops/flydsl/conv3d_policy` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/conv3d_policy.py>) `conv3d_policy.py` | [#5370](https://github.com/ROCm/aiter/pull/5370) |
| `aiter/ops/flydsl/conv_kernels` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/conv_kernels.py>) `conv_kernels.py` | [#5370](https://github.com/ROCm/aiter/pull/5370) |
| `aiter/ops/flydsl/kernels/conv` | 4 | gfx950, unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/conv/conv3d_im2col.py>) `conv3d_im2col.py` | [#5370](https://github.com/ROCm/aiter/pull/5370) |
| `aiter/ops/triton/_triton_kernels/conv` | 7 | unresolved | [source](<../../../aiter/aiter/ops/triton/_triton_kernels/conv/conv_1x1.py>) `conv_1x1.py` | [#2886](https://github.com/ROCm/aiter/pull/2886) |
| `aiter/ops/triton/conv` | 6 | unresolved | [source](<../../../aiter/aiter/ops/triton/conv/_utils.py>) `_utils.py` | [#2886](https://github.com/ROCm/aiter/pull/2886) |
| `aiter/ops/triton/utils` | 1 | unresolved | [source](<../../../aiter/aiter/ops/triton/utils/conv_config_utils.py>) `conv_config_utils.py` | [#2886](https://github.com/ROCm/aiter/pull/2886) |

## fusion-activation (16 groups)

| Source-family key | Files | Explicit arch tags (not GPU validation) | Representative source | PR at file origin |
|---|---:|---|---|---|
| `aiter/ops/activation` | 1 | unresolved | [source](<../../../aiter/aiter/ops/activation.py>) `activation.py` | [#72](https://github.com/ROCm/aiter/pull/72) |
| `aiter/ops/fused_qk_norm_mrope_cache_quant` | 1 | unresolved | [source](<../../../aiter/aiter/ops/fused_qk_norm_mrope_cache_quant.py>) `fused_qk_norm_mrope_cache_quant.py` | [#1551](https://github.com/ROCm/aiter/pull/1551) |
| `aiter/ops/fused_qk_norm_rope_cache_quant` | 1 | unresolved | [source](<../../../aiter/aiter/ops/fused_qk_norm_rope_cache_quant.py>) `fused_qk_norm_rope_cache_quant.py` | [#1650](https://github.com/ROCm/aiter/pull/1650) |
| `aiter/ops/fused_qknorm_idxrqknorm` | 1 | unresolved | [source](<../../../aiter/aiter/ops/fused_qknorm_idxrqknorm.py>) `fused_qknorm_idxrqknorm.py` | [#3754](https://github.com/ROCm/aiter/pull/3754) |
| `aiter/ops/triton/_gluon_kernels/gfx1250/fusions` | 2 | gfx1250 | [source](<../../../aiter/aiter/ops/triton/_gluon_kernels/gfx1250/fusions/fused_kv_cache.py>) `fused_kv_cache.py` | [#2888](https://github.com/ROCm/aiter/pull/2888) |
| `aiter/ops/triton/_triton_kernels` | 1 | unresolved | [source](<../../../aiter/aiter/ops/triton/_triton_kernels/activation.py>) `activation.py` | [#939](https://github.com/ROCm/aiter/pull/939) |
| `aiter/ops/triton/_triton_kernels/fusions` | 9 | unresolved | [source](<../../../aiter/aiter/ops/triton/_triton_kernels/fusions/mhc.py>) `mhc.py` | [#2646](https://github.com/ROCm/aiter/pull/2646) |
| `aiter/ops/triton/activation` | 1 | unresolved | [source](<../../../aiter/aiter/ops/triton/activation.py>) `activation.py` | [#471](https://github.com/ROCm/aiter/pull/471) |
| `aiter/ops/triton/fusions` | 9 | unresolved | [source](<../../../aiter/aiter/ops/triton/fusions/mhc.py>) `mhc.py` | [#2646](https://github.com/ROCm/aiter/pull/2646) |
| `csrc/kernels/activation_kernels` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/activation_kernels.cu>) `activation_kernels.cu` | — (commit `fcb6484f81`; no PR in subject) |
| `csrc/kernels/fused_ar_mhc_post` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/fused_ar_mhc_post.cu>) `fused_ar_mhc_post.cu` | [#3791](https://github.com/ROCm/aiter/pull/3791) |
| `csrc/kernels/fused_kernels` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/fused_kernels.cu>) `fused_kernels.cu` | — (commit `fcb6484f81`; no PR in subject) |
| `csrc/kernels/fused_qk_norm` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/fused_qk_norm.cu>) `fused_qk_norm.cu` | [#2442](https://github.com/ROCm/aiter/pull/2442) |
| `csrc/kernels/fused_qk_norm_mrope_cache_quant` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/fused_qk_norm_mrope_cache_quant.cu>) `fused_qk_norm_mrope_cache_quant.cu` | [#1551](https://github.com/ROCm/aiter/pull/1551) |
| `csrc/kernels/fused_qk_norm_rope_cache_quant` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/fused_qk_norm_rope_cache_quant.cu>) `fused_qk_norm_rope_cache_quant.cu` | [#1650](https://github.com/ROCm/aiter/pull/1650) |
| `csrc/kernels/fused_qknorm_idxrqknorm` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/fused_qknorm_idxrqknorm.cu>) `fused_qknorm_idxrqknorm.cu` | [#3754](https://github.com/ROCm/aiter/pull/3754) |

## cache-layout (7 groups)

| Source-family key | Files | Explicit arch tags (not GPU validation) | Representative source | PR at file origin |
|---|---:|---|---|---|
| `aiter/ops/cache` | 1 | unresolved | [source](<../../../aiter/aiter/ops/cache.py>) `cache.py` | [#72](https://github.com/ROCm/aiter/pull/72) |
| `aiter/ops/flydsl/kernels/layout_utils.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/layout_utils.py>) `layout_utils.py` | [#2390](https://github.com/ROCm/aiter/pull/2390) |
| `aiter/ops/flydsl/kernels/mhc_res_layout.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/mhc_res_layout.py>) `mhc_res_layout.py` | [#5412](https://github.com/ROCm/aiter/pull/5412) |
| `aiter/ops/trans_ragged_layout` | 1 | unresolved | [source](<../../../aiter/aiter/ops/trans_ragged_layout.py>) `trans_ragged_layout.py` | [#357](https://github.com/ROCm/aiter/pull/357) |
| `aiter/ops/triton/_triton_kernels` | 1 | unresolved | [source](<../../../aiter/aiter/ops/triton/_triton_kernels/kv_cache.py>) `kv_cache.py` | [#2492](https://github.com/ROCm/aiter/pull/2492) |
| `aiter/ops/triton/kv_cache` | 1 | unresolved | [source](<../../../aiter/aiter/ops/triton/kv_cache.py>) `kv_cache.py` | [#2492](https://github.com/ROCm/aiter/pull/2492) |
| `csrc/kernels/cache_kernels` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/cache_kernels.cu>) `cache_kernels.cu` | — (commit `fcb6484f81`; no PR in subject) |

## other-kernel (79 groups)

| Source-family key | Files | Explicit arch tags (not GPU validation) | Representative source | PR at file origin |
|---|---:|---|---|---|
| `aiter/ops/aiter_operator` | 1 | unresolved | [source](<../../../aiter/aiter/ops/aiter_operator.py>) `aiter_operator.py` | [#72](https://github.com/ROCm/aiter/pull/72) |
| `aiter/ops/causal_conv1d_fwd_split_qkv` | 1 | unresolved | [source](<../../../aiter/aiter/ops/causal_conv1d_fwd_split_qkv.py>) `causal_conv1d_fwd_split_qkv.py` | [#3803](https://github.com/ROCm/aiter/pull/3803) |
| `aiter/ops/causal_conv1d_update` | 1 | unresolved | [source](<../../../aiter/aiter/ops/causal_conv1d_update.py>) `causal_conv1d_update.py` | [#3803](https://github.com/ROCm/aiter/pull/3803) |
| `aiter/ops/custom` | 1 | unresolved | [source](<../../../aiter/aiter/ops/custom.py>) `custom.py` | [#72](https://github.com/ROCm/aiter/pull/72) |
| `aiter/ops/enum` | 1 | unresolved | [source](<../../../aiter/aiter/ops/enum.py>) `enum.py` | [#228](https://github.com/ROCm/aiter/pull/228) |
| `aiter/ops/flydsl/causal_conv1d_flydsl` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/causal_conv1d_flydsl.py>) `causal_conv1d_flydsl.py` | [#3803](https://github.com/ROCm/aiter/pull/3803) |
| `aiter/ops/flydsl/causal_conv1d_update_kernels` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/causal_conv1d_update_kernels.py>) `causal_conv1d_update_kernels.py` | [#4907](https://github.com/ROCm/aiter/pull/4907) |
| `aiter/ops/flydsl/dcp_topk_merge` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/dcp_topk_merge.py>) `dcp_topk_merge.py` | [#5123](https://github.com/ROCm/aiter/pull/5123) |
| `aiter/ops/flydsl/fhmoe` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/fhmoe.py>) `fhmoe.py` | [#4269](https://github.com/ROCm/aiter/pull/4269) |
| `aiter/ops/flydsl/gather_kv_b_proj` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/gather_kv_b_proj.py>) `gather_kv_b_proj.py` | [#5207](https://github.com/ROCm/aiter/pull/5207) |
| `aiter/ops/flydsl/kernels/act.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/act.py>) `act.py` | [#4502](https://github.com/ROCm/aiter/pull/4502) |
| `aiter/ops/flydsl/kernels/buffer_ops.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/buffer_ops.py>) `buffer_ops.py` | [#4402](https://github.com/ROCm/aiter/pull/4402) |
| `aiter/ops/flydsl/kernels/causal_conv1d_update.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/causal_conv1d_update.py>) `causal_conv1d_update.py` | [#4907](https://github.com/ROCm/aiter/pull/4907) |
| `aiter/ops/flydsl/kernels/dcp_topk_merge.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/dcp_topk_merge.py>) `dcp_topk_merge.py` | [#5123](https://github.com/ROCm/aiter/pull/5123) |
| `aiter/ops/flydsl/kernels/dpp_utils.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/dpp_utils.py>) `dpp_utils.py` | [#3832](https://github.com/ROCm/aiter/pull/3832) |
| `aiter/ops/flydsl/kernels/fhmoe.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/fhmoe.py>) `fhmoe.py` | [#4269](https://github.com/ROCm/aiter/pull/4269) |
| `aiter/ops/flydsl/kernels/flydsl_dispatch_combine_intranode_kernel.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/flydsl_dispatch_combine_intranode_kernel.py>) `flydsl_dispatch_combine_intranode_kernel.py` | [#3924](https://github.com/ROCm/aiter/pull/3924) |
| `aiter/ops/flydsl/kernels/flydsl_dispatch_combine_intranode_op.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/flydsl_dispatch_combine_intranode_op.py>) `flydsl_dispatch_combine_intranode_op.py` | [#3924](https://github.com/ROCm/aiter/pull/3924) |
| `aiter/ops/flydsl/kernels/gfx1250_cluster.py` | 1 | gfx1250 | [source](<../../../aiter/aiter/ops/flydsl/kernels/gfx1250_cluster.py>) `gfx1250_cluster.py` | [#4402](https://github.com/ROCm/aiter/pull/4402) |
| `aiter/ops/flydsl/kernels/kernels_common.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/kernels_common.py>) `kernels_common.py` | [#2390](https://github.com/ROCm/aiter/pull/2390) |
| `aiter/ops/flydsl/kernels/mfma_epilogues.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/mfma_epilogues.py>) `mfma_epilogues.py` | [#2113](https://github.com/ROCm/aiter/pull/2113) |
| `aiter/ops/flydsl/kernels/mfma_preshuffle_pipeline.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/mfma_preshuffle_pipeline.py>) `mfma_preshuffle_pipeline.py` | [#2113](https://github.com/ROCm/aiter/pull/2113) |
| `aiter/ops/flydsl/kernels/mxfp4_preshuffle_gfx1250_tdm.py` | 1 | gfx1250 | [source](<../../../aiter/aiter/ops/flydsl/kernels/mxfp4_preshuffle_gfx1250_tdm.py>) `mxfp4_preshuffle_gfx1250_tdm.py` | [#4394](https://github.com/ROCm/aiter/pull/4394) |
| `aiter/ops/flydsl/kernels/qk_norm_rope_quant.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/qk_norm_rope_quant.py>) `qk_norm_rope_quant.py` | [#3320](https://github.com/ROCm/aiter/pull/3320) |
| `aiter/ops/flydsl/kernels/silu_and_mul_fq.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/silu_and_mul_fq.py>) `silu_and_mul_fq.py` | [#2581](https://github.com/ROCm/aiter/pull/2581) |
| `aiter/ops/flydsl/kernels/splitk_epilogue.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/splitk_epilogue.py>) `splitk_epilogue.py` | [#5007](https://github.com/ROCm/aiter/pull/5007) |
| `aiter/ops/flydsl/kernels/splitk_fused_epilogue_gfx1250.py` | 1 | gfx1250 | [source](<../../../aiter/aiter/ops/flydsl/kernels/splitk_fused_epilogue_gfx1250.py>) `splitk_fused_epilogue_gfx1250.py` | [#5406](https://github.com/ROCm/aiter/pull/5406) |
| `aiter/ops/flydsl/kernels/swiglu_and_mul.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/swiglu_and_mul.py>) `swiglu_and_mul.py` | [#2863](https://github.com/ROCm/aiter/pull/2863) |
| `aiter/ops/flydsl/kernels/tdm_ops_gfx1250.py` | 1 | gfx1250 | [source](<../../../aiter/aiter/ops/flydsl/kernels/tdm_ops_gfx1250.py>) `tdm_ops_gfx1250.py` | [#4849](https://github.com/ROCm/aiter/pull/4849) |
| `aiter/ops/flydsl/kernels/tensor_shim.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/tensor_shim.py>) `tensor_shim.py` | [#2536](https://github.com/ROCm/aiter/pull/2536) |
| `aiter/ops/flydsl/kernels/utils.py` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/kernels/utils.py>) `utils.py` | [#4332](https://github.com/ROCm/aiter/pull/4332) |
| `aiter/ops/flydsl/mxfp4_kname` | 1 | unresolved | [source](<../../../aiter/aiter/ops/flydsl/mxfp4_kname.py>) `mxfp4_kname.py` | [#3832](https://github.com/ROCm/aiter/pull/3832) |
| `aiter/ops/gradlib` | 1 | unresolved | [source](<../../../aiter/aiter/ops/gradlib.py>) `gradlib.py` | [#194](https://github.com/ROCm/aiter/pull/194) |
| `aiter/ops/inverse_rope_group_quant` | 1 | unresolved | [source](<../../../aiter/aiter/ops/inverse_rope_group_quant.py>) `inverse_rope_group_quant.py` | [#4428](https://github.com/ROCm/aiter/pull/4428) |
| `aiter/ops/mhc` | 1 | unresolved | [source](<../../../aiter/aiter/ops/mhc.py>) `mhc.py` | [#2136](https://github.com/ROCm/aiter/pull/2136) |
| `aiter/ops/msa_block_select` | 1 | unresolved | [source](<../../../aiter/aiter/ops/msa_block_select.py>) `msa_block_select.py` | [#4787](https://github.com/ROCm/aiter/pull/4787) |
| `aiter/ops/opus/_arch` | 1 | unresolved | [source](<../../../aiter/aiter/ops/opus/_arch.py>) `_arch.py` | [#2945](https://github.com/ROCm/aiter/pull/2945) |
| `aiter/ops/opus/dispatch` | 1 | unresolved | [source](<../../../aiter/aiter/ops/opus/dispatch.py>) `dispatch.py` | [#4961](https://github.com/ROCm/aiter/pull/4961) |
| `aiter/ops/opus/launch_plan` | 1 | unresolved | [source](<../../../aiter/aiter/ops/opus/launch_plan.py>) `launch_plan.py` | [#4961](https://github.com/ROCm/aiter/pull/4961) |
| `aiter/ops/opus/policy` | 1 | unresolved | [source](<../../../aiter/aiter/ops/opus/policy.py>) `policy.py` | [#4961](https://github.com/ROCm/aiter/pull/4961) |
| `aiter/ops/prefill_batch_metadata` | 1 | unresolved | [source](<../../../aiter/aiter/ops/prefill_batch_metadata.py>) `prefill_batch_metadata.py` | [#4532](https://github.com/ROCm/aiter/pull/4532) |
| `aiter/ops/sampling` | 1 | unresolved | [source](<../../../aiter/aiter/ops/sampling.py>) `sampling.py` | [#727](https://github.com/ROCm/aiter/pull/727) |
| `aiter/ops/shuffle` | 1 | unresolved | [source](<../../../aiter/aiter/ops/shuffle.py>) `shuffle.py` | [#72](https://github.com/ROCm/aiter/pull/72) |
| `aiter/ops/triton/_gluon_kernels/common` | 1 | unresolved | [source](<../../../aiter/aiter/ops/triton/_gluon_kernels/common/utils.py>) `utils.py` | [#4584](https://github.com/ROCm/aiter/pull/4584) |
| `aiter/ops/triton/_triton_kernels` | 3 | unresolved | [source](<../../../aiter/aiter/ops/triton/_triton_kernels/softmax.py>) `softmax.py` | [#939](https://github.com/ROCm/aiter/pull/939) |
| `aiter/ops/triton/_triton_kernels/common` | 2 | unresolved | [source](<../../../aiter/aiter/ops/triton/_triton_kernels/common/segment_tile.py>) `segment_tile.py` | [#5177](https://github.com/ROCm/aiter/pull/5177) |
| `aiter/ops/triton/cross_entropy` | 1 | unresolved | [source](<../../../aiter/aiter/ops/triton/cross_entropy.py>) `cross_entropy.py` | [#4978](https://github.com/ROCm/aiter/pull/4978) |
| `aiter/ops/triton/gather_kv_b_proj` | 1 | unresolved | [source](<../../../aiter/aiter/ops/triton/gather_kv_b_proj.py>) `gather_kv_b_proj.py` | [#1411](https://github.com/ROCm/aiter/pull/1411) |
| `aiter/ops/triton/softmax` | 1 | unresolved | [source](<../../../aiter/aiter/ops/triton/softmax.py>) `softmax.py` | [#605](https://github.com/ROCm/aiter/pull/605) |
| `aiter/ops/triton/utils` | 18 | unresolved | [source](<../../../aiter/aiter/ops/triton/utils/types.py>) `types.py` | [#512](https://github.com/ROCm/aiter/pull/512) |
| `csrc/include/ck_tile` | 1 | unresolved | [source](<../../../aiter/csrc/include/ck_tile/vec_convert.h>) `vec_convert.h` | [#437](https://github.com/ROCm/aiter/pull/437) |
| `csrc/include/ck_tile_shim.h` | 1 | unresolved | [source](<../../../aiter/csrc/include/ck_tile_shim.h>) `ck_tile_shim.h` | [#2250](https://github.com/ROCm/aiter/pull/2250) |
| `csrc/kernels/binary_operator` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/binary_operator.cu>) `binary_operator.cu` | [#108](https://github.com/ROCm/aiter/pull/108) |
| `csrc/kernels/causal_conv1d_fwd_split_qkv` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/causal_conv1d_fwd_split_qkv.cu>) `causal_conv1d_fwd_split_qkv.cu` | [#3803](https://github.com/ROCm/aiter/pull/3803) |
| `csrc/kernels/causal_conv1d_update` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/causal_conv1d_update.cu>) `causal_conv1d_update.cu` | [#2084](https://github.com/ROCm/aiter/pull/2084) |
| `csrc/kernels/custom_kernels` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/custom_kernels.cu>) `custom_kernels.cu` | — (commit `fcb6484f81`; no PR in subject) |
| `csrc/kernels/dsv4_rotate_quant` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/dsv4_rotate_quant.cu>) `dsv4_rotate_quant.cu` | [#3035](https://github.com/ROCm/aiter/pull/3035) |
| `csrc/kernels/inverse_rope_group_quant` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/inverse_rope_group_quant.cu>) `inverse_rope_group_quant.cu` | [#4428](https://github.com/ROCm/aiter/pull/4428) |
| `csrc/kernels/mhc_kernels` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/mhc_kernels.cu>) `mhc_kernels.cu` | [#2136](https://github.com/ROCm/aiter/pull/2136) |
| `csrc/kernels/unary_operator` | 1 | unresolved | [source](<../../../aiter/csrc/kernels/unary_operator.cu>) `unary_operator.cu` | [#108](https://github.com/ROCm/aiter/pull/108) |
| `csrc/py_itfs_cu/asm_a8w8_blockscale_bpreshuffle.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/asm_a8w8_blockscale_bpreshuffle.cu>) `asm_a8w8_blockscale_bpreshuffle.cu` | [#1504](https://github.com/ROCm/aiter/pull/1504) |
| `csrc/py_itfs_cu/asm_flatmm_a8w8_blockscale.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/asm_flatmm_a8w8_blockscale.cu>) `asm_flatmm_a8w8_blockscale.cu` | [#530](https://github.com/ROCm/aiter/pull/530) |
| `csrc/py_itfs_cu/asm_fmha_fwd_mxfp8.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/asm_fmha_fwd_mxfp8.cu>) `asm_fmha_fwd_mxfp8.cu` | [#4004](https://github.com/ROCm/aiter/pull/4004) |
| `csrc/py_itfs_cu/asm_fmha_fwd_with_sink.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/asm_fmha_fwd_with_sink.cu>) `asm_fmha_fwd_with_sink.cu` | [#3039](https://github.com/ROCm/aiter/pull/3039) |
| `csrc/py_itfs_cu/asm_fmha_fwd_with_sink_varlen.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/asm_fmha_fwd_with_sink_varlen.cu>) `asm_fmha_fwd_with_sink_varlen.cu` | [#3039](https://github.com/ROCm/aiter/pull/3039) |
| `csrc/py_itfs_cu/asm_mha_bwd.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/asm_mha_bwd.cu>) `asm_mha_bwd.cu` | [#530](https://github.com/ROCm/aiter/pull/530) |
| `csrc/py_itfs_cu/asm_mha_fwd.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/asm_mha_fwd.cu>) `asm_mha_fwd.cu` | [#530](https://github.com/ROCm/aiter/pull/530) |
| `csrc/py_itfs_cu/asm_mha_v4_fwd.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/asm_mha_v4_fwd.cu>) `asm_mha_v4_fwd.cu` | [#4627](https://github.com/ROCm/aiter/pull/4627) |
| `csrc/py_itfs_cu/asm_mha_varlen_bwd.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/asm_mha_varlen_bwd.cu>) `asm_mha_varlen_bwd.cu` | [#530](https://github.com/ROCm/aiter/pull/530) |
| `csrc/py_itfs_cu/asm_mha_varlen_fwd.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/asm_mha_varlen_fwd.cu>) `asm_mha_varlen_fwd.cu` | [#870](https://github.com/ROCm/aiter/pull/870) |
| `csrc/py_itfs_cu/asm_mla.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/asm_mla.cu>) `asm_mla.cu` | [#530](https://github.com/ROCm/aiter/pull/530) |
| `csrc/py_itfs_cu/asm_mla_sparse_prefill.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/asm_mla_sparse_prefill.cu>) `asm_mla_sparse_prefill.cu` | [#4926](https://github.com/ROCm/aiter/pull/4926) |
| `csrc/py_itfs_cu/asm_mla_v4.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/asm_mla_v4.cu>) `asm_mla_v4.cu` | [#3112](https://github.com/ROCm/aiter/pull/3112) |
| `csrc/py_itfs_cu/asm_pa.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/asm_pa.cu>) `asm_pa.cu` | [#530](https://github.com/ROCm/aiter/pull/530) |
| `csrc/py_itfs_cu/asm_pa_decode_bf16.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/asm_pa_decode_bf16.cu>) `asm_pa_decode_bf16.cu` | [#3543](https://github.com/ROCm/aiter/pull/3543) |
| `csrc/py_itfs_cu/asm_topk_per_row_decode.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/asm_topk_per_row_decode.cu>) `asm_topk_per_row_decode.cu` | [#1662](https://github.com/ROCm/aiter/pull/1662) |
| `csrc/py_itfs_cu/asm_topk_per_row_prefill.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/asm_topk_per_row_prefill.cu>) `asm_topk_per_row_prefill.cu` | [#1755](https://github.com/ROCm/aiter/pull/1755) |
| `csrc/py_itfs_cu/asm_topksoftmax.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/asm_topksoftmax.cu>) `asm_topksoftmax.cu` | [#1008](https://github.com/ROCm/aiter/pull/1008) |
| `csrc/py_itfs_cu/custom.cu` | 1 | unresolved | [source](<../../../aiter/csrc/py_itfs_cu/custom.cu>) `custom.cu` | — (commit `fcb6484f81`; no PR in subject) |
