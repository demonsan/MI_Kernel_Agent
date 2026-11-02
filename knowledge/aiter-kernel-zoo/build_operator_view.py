#!/usr/bin/env python3
"""Render a human-reviewed starter map on top of the complete candidate list.
Rows here cite existing paths only; they make no claims of GPU verification.
"""
from __future__ import annotations
import csv
from pathlib import Path

# (family, specific operator/variant, architecture, exact tracked source path,
#  source-evidence label, current Opus state)
ROWS = [
    ('GEMM/BMM', 'BF16 A16W16 exact kid', 'gfx942', 'csrc/opus_gemm/include/gfx942/a16w16/opus_gemm_pipeline_a16w16_kbuf1.cuh', 'arch-specific Opus pipeline + family README; shared launcher is opus_gemm.cu', 'existing Opus'),
    ('GEMM/BMM', 'BF16 A16W16 exact kid', 'gfx950', 'csrc/opus_gemm/include/gfx950/opus_gemm_pipeline_a16w16_gfx950.cuh', 'arch-specific Opus pipeline + family README; shared launcher is opus_gemm.cu', 'existing Opus'),
    ('GEMM/BMM', 'BF16 A16W16 exact kid', 'gfx1250', 'csrc/opus_gemm/include/gfx1250/opus_gemm_pipeline_a16w16_4wave_compute_gfx1250.cuh', 'arch-specific Opus pipeline + family README; shared launcher is opus_gemm.cu', 'existing Opus'),
    ('GEMM/BMM', 'E8M0 MXFP8 BMM', 'gfx950', 'csrc/opus_gemm/include/gfx950/opus_bmm_pipeline_a8w8_mxscale_gfx950.cuh', 'arch-specific Opus pipeline + family README; launcher is opus_bmm.cu', 'existing Opus'),
    ('GEMM/BMM', 'E8M0 MXFP8 BMM FlyDSL', 'gfx950', 'aiter/ops/flydsl/kernels/bmm_a8w8_mxscale_gfx950.py', 'explicit source path; PR diff separately sampled', 'port candidate; not implemented here'),
    ('GEMM/BMM', 'A8W8 matrix GEMM FlyDSL', 'gfx1250', 'aiter/ops/flydsl/kernels/gemm_a8w8_gfx1250.py', 'explicit source path', 'port candidate; check existing Opus API first'),
    ('GEMM/BMM', 'A8W8 blockscale router', 'gfx950', 'aiter/ops/gemm_op_a8w8.py', 'wrapper explicit gfx950 branch', 'existing route; compare semantics'),
    ('GEMM/BMM', 'A8W8 blockscale router', 'gfx1250', 'aiter/ops/gemm_op_a8w8.py', 'wrapper explicit gfx1250 branch', 'existing route; compare semantics'),
    ('GEMM/BMM', 'A4W4 F4GEMM ASM', 'gfx1250', 'hsa/gfx1250/f4gemm/f4gemm.csv', 'architecture-specific ASM registry + wrapper gate', 'port candidate; source/ABI audit first'),
    ('GEMM/BMM', 'BF16 GEMM ASM', 'gfx950', 'hsa/gfx950/bf16gemm/bf16gemm_fp32bf16.csv', 'architecture-specific ASM registry', 'port candidate; check existing Opus first'),
    ('Attention', 'FMHA FP8 forward FlyDSL', 'gfx950', 'aiter/ops/flydsl/kernels/fmha_gfx950/flash_attn_fp8_gfx950.py', 'source runtime gfx950 guard', 'port candidate; semantics not frozen'),
    ('Attention', 'FMHA BF16 forward Opus', 'gfx950', 'csrc/py_itfs_cu/fmha_fwd_bf16_opus_kernels.cu', 'source gfx950 entry comment', 'existing Opus'),
    ('Attention', 'FMHA backward FlyDSL', 'gfx942', 'aiter/ops/flydsl/kernels/fmha_bwd_gfx942/fmha_bwd_core.py', 'explicit source path', 'port candidate; not implemented here'),
    ('Attention', 'FMHA BF16 forward ASM', 'gfx1250', 'hsa/gfx1250/fmha_fwd_bf16/fmha_fwd_bf16.csv', 'architecture-specific ASM registry', 'port candidate; compare Opus coverage'),
    ('Attention', 'FMHA FP8 forward ASM', 'gfx1250', 'hsa/gfx1250/fmha_fwd_mxfp8/fmha_fwd_mxfp8.csv', 'architecture-specific ASM registry', 'port candidate; not implemented here'),
    ('Attention', 'MLA decode Opus/CO', 'gfx950', 'csrc/kernels/mla/opus_mla_decode_fwd.cu', 'PR #5651: opt-in page_size=1, prebuilt CO; wrapper/dispatch source is not the compiled device body', 'existing Opus/CO; source availability gap'),
    ('Attention', 'MLA v4 sparse prefill Opus', 'gfx950', 'aiter/ops/pa_sparse_prefill_opus.py', 'wrapper explicitly routes gfx950 JIT', 'existing Opus'),
    ('Attention', 'MLA v4 sparse prefill Opus', 'gfx1250', 'aiter/ops/pa_sparse_prefill_opus.py', 'wrapper explicitly routes gfx1250 prebuilt CO', 'existing Opus/CO'),
    ('Attention', 'MLA decode ASM', 'gfx1250', 'hsa/gfx1250/mla/mla_asm.csv', 'architecture-specific ASM registry', 'port candidate; compare existing Opus/CO'),
    ('Attention', 'Paged decode ASM BF16', 'gfx1250', 'hsa/gfx1250/pa_decode_bf16/pa_decode_bf16.csv', 'architecture-specific ASM registry', 'port candidate; not implemented here'),
    ('Attention', 'Paged decode FlyDSL FP8', 'gfx950', 'aiter/ops/flydsl/pa_decode.py', 'wrapper explicitly routes gfx942/gfx950', 'port candidate; not implemented here'),
    ('Attention', 'Paged decode FlyDSL FP8', 'gfx942', 'aiter/ops/flydsl/pa_decode.py', 'wrapper explicitly routes gfx942/gfx950', 'port candidate; not implemented here'),
    ('Attention', 'Sparse attention backward Gluon', 'gfx950', 'aiter/ops/triton/_gluon_kernels/gfx950/attention/sparse_attention_dsv4_bwd.py', 'explicit source path', 'port candidate; not implemented here'),
    ('Attention', 'Paged MQA logits MXFP4 Opus', 'gfx950', 'csrc/kernels/opus_mqa_logits/pa_mqa_logits_mxfp4/pa_mqa_logits_mxfp4_kernels.cu', 'PR unifies gfx950/1250 variants', 'existing Opus'),
    ('Attention', 'Paged MQA logits MXFP4 Opus', 'gfx1250', 'csrc/kernels/opus_mqa_logits/pa_mqa_logits_mxfp4/pa_mqa_logits_mxfp4_kernels.cu', 'PR unifies gfx950/1250 variants', 'existing Opus'),
    ('MoE/TopK', 'MegaMoE stage 2 FlyDSL/TDM', 'gfx1250', 'aiter/ops/flydsl/kernels/mega_moe_gfx1250/mega_moe.py', 'source gfx1250 host pipeline + arch-specific kernels', 'port candidate; split component scope'),
    ('MoE/TopK', 'MoE TDM dispatch', 'gfx1250', 'aiter/ops/flydsl/kernels/mega_moe_gfx1250/dispatch_tdm.py', 'explicit source path', 'port candidate; not implemented here'),
    ('MoE/TopK', 'Opus MoE family launcher', 'unresolved', 'csrc/opus_moe/opus_moe.cu', 'family launcher; per-arch dispatch pending review', 'existing Opus family; per-arch audit pending'),
    ('MoE/TopK', 'TopK softmax gating HIP', 'unresolved', 'csrc/kernels/topk_gating/topk_softmax.cu', 'source path only; runtime routing not reviewed', 'port candidate; not implemented here'),
    ('Norm/Quant', 'RMSNorm Opus', 'unresolved', 'csrc/kernels/rmsnorm/rmsnorm_opus_norm_entry.cu', 'source path; per-arch dispatch pending review', 'existing Opus family; per-arch audit pending'),
    ('Norm/Quant', 'fused RMSNorm+add Gluon', 'gfx1250', 'aiter/ops/triton/_gluon_kernels/gfx1250/norm/fused_rmsnorm_add.py', 'explicit source path', 'port candidate; check existing Opus family'),
    ('Norm/Quant', 'MXFP4 quantization HIP', 'unresolved', 'csrc/kernels/quant_mxfp4.cu', 'source path only; runtime routing not reviewed', 'port candidate; not implemented here'),
    ('RoPE/Convolution', 'RoPE cached forward HIP', 'unresolved', 'csrc/kernels/rope/general_1c_cached_fwd_kernels.cu', 'source path only; runtime routing not reviewed', 'port candidate; not implemented here'),
    ('RoPE/Convolution', 'Conv3D implicit GEMM FlyDSL', 'gfx950', 'aiter/ops/flydsl/kernels/conv/conv3d_implicit_gfx950.py', 'explicit source path', 'port candidate; not implemented here'),
    ('Communication', 'custom all-reduce HIP', 'gfx1250', 'csrc/kernels/custom_all_reduce_gfx1250.cu', 'explicit source path', 'port candidate; multi-GPU scope'),
    ('Communication', 'quick all-reduce HIP', 'unresolved', 'csrc/kernels/quick_all_reduce.cu', 'source path only; multi-GPU arch pending', 'port candidate; multi-GPU scope'),
]


def main():
    root = Path(__file__).parent
    with (root / 'sources.csv').open(encoding='utf-8', newline='') as f:
        sources = {row['path']: row for row in csv.DictReader(f)}
    pinned = {row['pinned_head'] for row in sources.values()}
    if len(pinned) != 1 or len(next(iter(pinned))) != 40:
        raise RuntimeError('source inventory must have one full-length pinned commit')
    revision = next(iter(pinned))
    lines = ['# Kernel-family × architecture reading map', '',
             f'Pinned to ROCm/aiter `{revision}`. '
             '[All indexed paths](<index.md>) · [Machine-readable source table](<sources.csv>).', '',
             '**This is a curated route map, not all 1,072 paths individually validated.** '
             'Only explicit path, inspected wrapper, or documented Opus family evidence is used for arch labels. '
             '`unresolved` is a required follow-up, not unsupported. PR links come from the exact tracked file’s local introduction/last-touch commits, '
             'not from a guessed kernel name. A kernel exposed through multiple backends receives separate rows. '
             'Listed Opus code is already present and must not be blindly rewritten; no tests were run on GPU in this inventory.', '']
    group = None
    for family, operator, arch, path, evidence, opus_state in ROWS:
        if path not in sources:
            raise RuntimeError(f'curated source missing in pinned inventory: {path}')
        row = sources[path]
        if family != group:
            group = family
            lines += [f'## {family}', '', '| Variant | Arch | Source/backend | Source PR → latest touching PR | Arch/dispatch evidence | Opus status |',
                      '|---|---|---|---|---|---|']
        links = []
        for label in ('origin', 'latest'):
            n = row[f'{label}_pr']
            links.append(f'[#{n}](<https://github.com/ROCm/aiter/pull/{n}>)' if n else 'no PR in file history')
        lines.append(f'| {operator} | `{arch}` | [{row["backend"]}: {Path(path).name}](<../../../aiter/{path}>) | '
                     f'{links[0]} → {links[1]} | {evidence} | {opus_state} |')
    lines += ['', '## Promotion to a real Opus primitive', '',
              'Do **not** treat a port as admitted because a file has an arch tag or a PR link. For each kernel × arch × semantic variant, '
              'freeze reference/fixture/ABI/precision/layout/shape, build the Opus source, compare emitted ASM to the predicted mechanism, '
              'run arch-specific diagnostics and independent correctness, then same-environment A/A/A/B and valid PMC/time. '
              'Record failures, no-op lowering and negative results. The Collector indexes the exact admitted source/binary and A/B label; '
              'the Lead signs scope, while a fresh verifier checks claims. gfx950 MFMA/wave64 and gfx1250 WMMA/wave32/stepping must never share unverified rules.',
              '']
    (root / 'operators.md').write_text('\n'.join(lines), encoding='utf-8')
    print(f'curated {len(ROWS)} kernel/arch rows; {len(set(r[3] for r in ROWS))} distinct source paths')


if __name__ == '__main__':
    main()
