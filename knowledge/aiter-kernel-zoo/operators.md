# Kernel-family × architecture reading map

Pinned to ROCm/aiter `475cf0f607d71010a02288094f20e97254d7d2d2`. [All indexed paths](<index.md>) · [Machine-readable source table](<sources.csv>).

**This is a curated route map, not all 1,072 paths individually validated.** Only explicit path, inspected wrapper, or documented Opus family evidence is used for arch labels. `unresolved` is a required follow-up, not unsupported. PR links come from the exact tracked file’s local introduction/last-touch commits, not from a guessed kernel name. A kernel exposed through multiple backends receives separate rows. Listed Opus code is already present and must not be blindly rewritten; no tests were run on GPU in this inventory.

## GEMM/BMM

| Variant | Arch | Source/backend | Source PR → latest touching PR | Arch/dispatch evidence | Opus status |
|---|---|---|---|---|---|
| BF16 A16W16 exact kid | `gfx942` | [Opus: opus_gemm_pipeline_a16w16_kbuf1.cuh](<../../../aiter/csrc/opus_gemm/include/gfx942/a16w16/opus_gemm_pipeline_a16w16_kbuf1.cuh>) | [#4204](<https://github.com/ROCm/aiter/pull/4204>) → [#4961](<https://github.com/ROCm/aiter/pull/4961>) | arch-specific Opus pipeline + family README; shared launcher is opus_gemm.cu | existing Opus |
| BF16 A16W16 exact kid | `gfx950` | [Opus: opus_gemm_pipeline_a16w16_gfx950.cuh](<../../../aiter/csrc/opus_gemm/include/gfx950/opus_gemm_pipeline_a16w16_gfx950.cuh>) | [#2945](<https://github.com/ROCm/aiter/pull/2945>) → [#3648](<https://github.com/ROCm/aiter/pull/3648>) | arch-specific Opus pipeline + family README; shared launcher is opus_gemm.cu | existing Opus |
| BF16 A16W16 exact kid | `gfx1250` | [Opus: opus_gemm_pipeline_a16w16_4wave_compute_gfx1250.cuh](<../../../aiter/csrc/opus_gemm/include/gfx1250/opus_gemm_pipeline_a16w16_4wave_compute_gfx1250.cuh>) | [#4903](<https://github.com/ROCm/aiter/pull/4903>) → [#4903](<https://github.com/ROCm/aiter/pull/4903>) | arch-specific Opus pipeline + family README; shared launcher is opus_gemm.cu | existing Opus |
| E8M0 MXFP8 BMM | `gfx950` | [Opus: opus_bmm_pipeline_a8w8_mxscale_gfx950.cuh](<../../../aiter/csrc/opus_gemm/include/gfx950/opus_bmm_pipeline_a8w8_mxscale_gfx950.cuh>) | [#4320](<https://github.com/ROCm/aiter/pull/4320>) → [#4961](<https://github.com/ROCm/aiter/pull/4961>) | arch-specific Opus pipeline + family README; launcher is opus_bmm.cu | existing Opus |
| E8M0 MXFP8 BMM FlyDSL | `gfx950` | [FlyDSL: bmm_a8w8_mxscale_gfx950.py](<../../../aiter/aiter/ops/flydsl/kernels/bmm_a8w8_mxscale_gfx950.py>) | [#5896](<https://github.com/ROCm/aiter/pull/5896>) → [#5896](<https://github.com/ROCm/aiter/pull/5896>) | explicit source path; PR diff separately sampled | port candidate; not implemented here |
| A8W8 matrix GEMM FlyDSL | `gfx1250` | [FlyDSL: gemm_a8w8_gfx1250.py](<../../../aiter/aiter/ops/flydsl/kernels/gemm_a8w8_gfx1250.py>) | [#4527](<https://github.com/ROCm/aiter/pull/4527>) → [#5406](<https://github.com/ROCm/aiter/pull/5406>) | explicit source path | port candidate; check existing Opus API first |
| A8W8 blockscale router | `gfx950` | [Python-dispatch: gemm_op_a8w8.py](<../../../aiter/aiter/ops/gemm_op_a8w8.py>) | [#72](<https://github.com/ROCm/aiter/pull/72>) → [#5896](<https://github.com/ROCm/aiter/pull/5896>) | wrapper explicit gfx950 branch | existing route; compare semantics |
| A8W8 blockscale router | `gfx1250` | [Python-dispatch: gemm_op_a8w8.py](<../../../aiter/aiter/ops/gemm_op_a8w8.py>) | [#72](<https://github.com/ROCm/aiter/pull/72>) → [#5896](<https://github.com/ROCm/aiter/pull/5896>) | wrapper explicit gfx1250 branch | existing route; compare semantics |
| A4W4 F4GEMM ASM | `gfx1250` | [ASM-registry: f4gemm.csv](<../../../aiter/hsa/gfx1250/f4gemm/f4gemm.csv>) | [#3996](<https://github.com/ROCm/aiter/pull/3996>) → [#4748](<https://github.com/ROCm/aiter/pull/4748>) | architecture-specific ASM registry + wrapper gate | port candidate; source/ABI audit first |
| BF16 GEMM ASM | `gfx950` | [ASM-registry: bf16gemm_fp32bf16.csv](<../../../aiter/hsa/gfx950/bf16gemm/bf16gemm_fp32bf16.csv>) | [#1439](<https://github.com/ROCm/aiter/pull/1439>) → [#1708](<https://github.com/ROCm/aiter/pull/1708>) | architecture-specific ASM registry | port candidate; check existing Opus first |
## Attention

| Variant | Arch | Source/backend | Source PR → latest touching PR | Arch/dispatch evidence | Opus status |
|---|---|---|---|---|---|
| FMHA FP8 forward FlyDSL | `gfx950` | [FlyDSL: flash_attn_fp8_gfx950.py](<../../../aiter/aiter/ops/flydsl/kernels/fmha_gfx950/flash_attn_fp8_gfx950.py>) | [#5326](<https://github.com/ROCm/aiter/pull/5326>) → [#5476](<https://github.com/ROCm/aiter/pull/5476>) | source runtime gfx950 guard | port candidate; semantics not frozen |
| FMHA BF16 forward Opus | `gfx950` | [Opus: fmha_fwd_bf16_opus_kernels.cu](<../../../aiter/csrc/py_itfs_cu/fmha_fwd_bf16_opus_kernels.cu>) | [#4205](<https://github.com/ROCm/aiter/pull/4205>) → [#4874](<https://github.com/ROCm/aiter/pull/4874>) | source gfx950 entry comment | existing Opus |
| FMHA backward FlyDSL | `gfx942` | [FlyDSL: fmha_bwd_core.py](<../../../aiter/aiter/ops/flydsl/kernels/fmha_bwd_gfx942/fmha_bwd_core.py>) | [#4875](<https://github.com/ROCm/aiter/pull/4875>) → [#4875](<https://github.com/ROCm/aiter/pull/4875>) | explicit source path | port candidate; not implemented here |
| FMHA BF16 forward ASM | `gfx1250` | [ASM-registry: fmha_fwd_bf16.csv](<../../../aiter/hsa/gfx1250/fmha_fwd_bf16/fmha_fwd_bf16.csv>) | [#3039](<https://github.com/ROCm/aiter/pull/3039>) → [#3957](<https://github.com/ROCm/aiter/pull/3957>) | architecture-specific ASM registry | port candidate; compare Opus coverage |
| FMHA FP8 forward ASM | `gfx1250` | [ASM-registry: fmha_fwd_mxfp8.csv](<../../../aiter/hsa/gfx1250/fmha_fwd_mxfp8/fmha_fwd_mxfp8.csv>) | [#4004](<https://github.com/ROCm/aiter/pull/4004>) → [#4154](<https://github.com/ROCm/aiter/pull/4154>) | architecture-specific ASM registry | port candidate; not implemented here |
| MLA decode Opus/CO | `gfx950` | [Opus: opus_mla_decode_fwd.cu](<../../../aiter/csrc/kernels/mla/opus_mla_decode_fwd.cu>) | [#5651](<https://github.com/ROCm/aiter/pull/5651>) → [#5695](<https://github.com/ROCm/aiter/pull/5695>) | PR #5651: opt-in page_size=1, prebuilt CO; wrapper/dispatch source is not the compiled device body | existing Opus/CO; source availability gap |
| MLA v4 sparse prefill Opus | `gfx950` | [Opus: pa_sparse_prefill_opus.py](<../../../aiter/aiter/ops/pa_sparse_prefill_opus.py>) | [#3225](<https://github.com/ROCm/aiter/pull/3225>) → [#5228](<https://github.com/ROCm/aiter/pull/5228>) | wrapper explicitly routes gfx950 JIT | existing Opus |
| MLA v4 sparse prefill Opus | `gfx1250` | [Opus: pa_sparse_prefill_opus.py](<../../../aiter/aiter/ops/pa_sparse_prefill_opus.py>) | [#3225](<https://github.com/ROCm/aiter/pull/3225>) → [#5228](<https://github.com/ROCm/aiter/pull/5228>) | wrapper explicitly routes gfx1250 prebuilt CO | existing Opus/CO |
| MLA decode ASM | `gfx1250` | [ASM-registry: mla_asm.csv](<../../../aiter/hsa/gfx1250/mla/mla_asm.csv>) | [#3500](<https://github.com/ROCm/aiter/pull/3500>) → [#3955](<https://github.com/ROCm/aiter/pull/3955>) | architecture-specific ASM registry | port candidate; compare existing Opus/CO |
| Paged decode ASM BF16 | `gfx1250` | [ASM-registry: pa_decode_bf16.csv](<../../../aiter/hsa/gfx1250/pa_decode_bf16/pa_decode_bf16.csv>) | [#3543](<https://github.com/ROCm/aiter/pull/3543>) → [#4005](<https://github.com/ROCm/aiter/pull/4005>) | architecture-specific ASM registry | port candidate; not implemented here |
| Paged decode FlyDSL FP8 | `gfx950` | [FlyDSL: pa_decode.py](<../../../aiter/aiter/ops/flydsl/pa_decode.py>) | [#4332](<https://github.com/ROCm/aiter/pull/4332>) → [#4332](<https://github.com/ROCm/aiter/pull/4332>) | wrapper explicitly routes gfx942/gfx950 | port candidate; not implemented here |
| Paged decode FlyDSL FP8 | `gfx942` | [FlyDSL: pa_decode.py](<../../../aiter/aiter/ops/flydsl/pa_decode.py>) | [#4332](<https://github.com/ROCm/aiter/pull/4332>) → [#4332](<https://github.com/ROCm/aiter/pull/4332>) | wrapper explicitly routes gfx942/gfx950 | port candidate; not implemented here |
| Sparse attention backward Gluon | `gfx950` | [Gluon: sparse_attention_dsv4_bwd.py](<../../../aiter/aiter/ops/triton/_gluon_kernels/gfx950/attention/sparse_attention_dsv4_bwd.py>) | [#4766](<https://github.com/ROCm/aiter/pull/4766>) → [#4766](<https://github.com/ROCm/aiter/pull/4766>) | explicit source path | port candidate; not implemented here |
| Paged MQA logits MXFP4 Opus | `gfx950` | [Opus: pa_mqa_logits_mxfp4_kernels.cu](<../../../aiter/csrc/kernels/opus_mqa_logits/pa_mqa_logits_mxfp4/pa_mqa_logits_mxfp4_kernels.cu>) | [#5761](<https://github.com/ROCm/aiter/pull/5761>) → [#5761](<https://github.com/ROCm/aiter/pull/5761>) | PR unifies gfx950/1250 variants | existing Opus |
| Paged MQA logits MXFP4 Opus | `gfx1250` | [Opus: pa_mqa_logits_mxfp4_kernels.cu](<../../../aiter/csrc/kernels/opus_mqa_logits/pa_mqa_logits_mxfp4/pa_mqa_logits_mxfp4_kernels.cu>) | [#5761](<https://github.com/ROCm/aiter/pull/5761>) → [#5761](<https://github.com/ROCm/aiter/pull/5761>) | PR unifies gfx950/1250 variants | existing Opus |
## MoE/TopK

| Variant | Arch | Source/backend | Source PR → latest touching PR | Arch/dispatch evidence | Opus status |
|---|---|---|---|---|---|
| MegaMoE stage 2 FlyDSL/TDM | `gfx1250` | [FlyDSL: mega_moe.py](<../../../aiter/aiter/ops/flydsl/kernels/mega_moe_gfx1250/mega_moe.py>) | [#4785](<https://github.com/ROCm/aiter/pull/4785>) → [#5810](<https://github.com/ROCm/aiter/pull/5810>) | source gfx1250 host pipeline + arch-specific kernels | port candidate; split component scope |
| MoE TDM dispatch | `gfx1250` | [FlyDSL: dispatch_tdm.py](<../../../aiter/aiter/ops/flydsl/kernels/mega_moe_gfx1250/dispatch_tdm.py>) | [#5447](<https://github.com/ROCm/aiter/pull/5447>) → [#5814](<https://github.com/ROCm/aiter/pull/5814>) | explicit source path | port candidate; not implemented here |
| Opus MoE family launcher | `unresolved` | [Opus: opus_moe.cu](<../../../aiter/csrc/opus_moe/opus_moe.cu>) | [#3856](<https://github.com/ROCm/aiter/pull/3856>) → [#4723](<https://github.com/ROCm/aiter/pull/4723>) | family launcher; per-arch dispatch pending review | existing Opus family; per-arch audit pending |
| TopK softmax gating HIP | `unresolved` | [HIP/C++: topk_softmax.cu](<../../../aiter/csrc/kernels/topk_gating/topk_softmax.cu>) | [#4460](<https://github.com/ROCm/aiter/pull/4460>) → [#4958](<https://github.com/ROCm/aiter/pull/4958>) | source path only; runtime routing not reviewed | port candidate; not implemented here |
## Norm/Quant

| Variant | Arch | Source/backend | Source PR → latest touching PR | Arch/dispatch evidence | Opus status |
|---|---|---|---|---|---|
| RMSNorm Opus | `unresolved` | [Opus: rmsnorm_opus_norm_entry.cu](<../../../aiter/csrc/kernels/rmsnorm/rmsnorm_opus_norm_entry.cu>) | [#4059](<https://github.com/ROCm/aiter/pull/4059>) → [#4059](<https://github.com/ROCm/aiter/pull/4059>) | source path; per-arch dispatch pending review | existing Opus family; per-arch audit pending |
| fused RMSNorm+add Gluon | `gfx1250` | [Gluon: fused_rmsnorm_add.py](<../../../aiter/aiter/ops/triton/_gluon_kernels/gfx1250/norm/fused_rmsnorm_add.py>) | [#3444](<https://github.com/ROCm/aiter/pull/3444>) → [#3444](<https://github.com/ROCm/aiter/pull/3444>) | explicit source path | port candidate; check existing Opus family |
| MXFP4 quantization HIP | `unresolved` | [HIP/C++: quant_mxfp4.cu](<../../../aiter/csrc/kernels/quant_mxfp4.cu>) | [#2976](<https://github.com/ROCm/aiter/pull/2976>) → [#4958](<https://github.com/ROCm/aiter/pull/4958>) | source path only; runtime routing not reviewed | port candidate; not implemented here |
## RoPE/Convolution

| Variant | Arch | Source/backend | Source PR → latest touching PR | Arch/dispatch evidence | Opus status |
|---|---|---|---|---|---|
| RoPE cached forward HIP | `unresolved` | [HIP/C++: general_1c_cached_fwd_kernels.cu](<../../../aiter/csrc/kernels/rope/general_1c_cached_fwd_kernels.cu>) | [#2534](<https://github.com/ROCm/aiter/pull/2534>) → [#4654](<https://github.com/ROCm/aiter/pull/4654>) | source path only; runtime routing not reviewed | port candidate; not implemented here |
| Conv3D implicit GEMM FlyDSL | `gfx950` | [FlyDSL: conv3d_implicit_gfx950.py](<../../../aiter/aiter/ops/flydsl/kernels/conv/conv3d_implicit_gfx950.py>) | [#5370](<https://github.com/ROCm/aiter/pull/5370>) → [#5370](<https://github.com/ROCm/aiter/pull/5370>) | explicit source path | port candidate; not implemented here |
## Communication

| Variant | Arch | Source/backend | Source PR → latest touching PR | Arch/dispatch evidence | Opus status |
|---|---|---|---|---|---|
| custom all-reduce HIP | `gfx1250` | [HIP/C++: custom_all_reduce_gfx1250.cu](<../../../aiter/csrc/kernels/custom_all_reduce_gfx1250.cu>) | [#4153](<https://github.com/ROCm/aiter/pull/4153>) → [#4233](<https://github.com/ROCm/aiter/pull/4233>) | explicit source path | port candidate; multi-GPU scope |
| quick all-reduce HIP | `unresolved` | [HIP/C++: quick_all_reduce.cu](<../../../aiter/csrc/kernels/quick_all_reduce.cu>) | [#801](<https://github.com/ROCm/aiter/pull/801>) → [#4421](<https://github.com/ROCm/aiter/pull/4421>) | source path only; multi-GPU arch pending | port candidate; multi-GPU scope |

## Promotion to a real Opus primitive

Do **not** treat a port as admitted because a file has an arch tag or a PR link. For each kernel × arch × semantic variant, freeze reference/fixture/ABI/precision/layout/shape, build the Opus source, compare emitted ASM to the predicted mechanism, run arch-specific diagnostics and independent correctness, then same-environment A/A/A/B and valid PMC/time. Record failures, no-op lowering and negative results. The Collector indexes the exact admitted source/binary and A/B label; the Lead signs scope, while a fresh verifier checks claims. gfx950 MFMA/wave64 and gfx1250 WMMA/wave32/stepping must never share unverified rules.
