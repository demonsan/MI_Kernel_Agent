---
{
  "id": "mi400-method-estimate-worksheet",
  "title": "MI400 / MI450 (gfx1250) method: estimate worksheet instantiated with this partition's resource list",
  "type": "technique",
  "arch": "mi400",
  "classification": "private",
  "confidence": "experimental",
  "tags": [
    "mi400",
    "mi450",
    "gfx1250",
    "method",
    "estimate",
    "worksheet",
    "bound",
    "latency-bound",
    "throughput-bound",
    "littles-law",
    "wmma",
    "tdm",
    "预估"
  ],
  "ip_blocks": [
    "SP",
    "SQ",
    "LDS",
    "TCP",
    "GL2C"
  ],
  "sources": [
    "spg-mi400",
    "mi450-pmc-reference"
  ],
  "related": [
    "mi400-reference-rates",
    "mi400-method-wait-vs-contention",
    "mi400-method-isa-codegen-checklist",
    "mi400-occupancy-resources",
    "mi400-instruction-throughput",
    "mi400-instruction-latency",
    "mi400-tdm-sync",
    "mi450-bottleneck-tail-effect",
    "common-method-estimate-before-implementing"
  ]
}
---

# MI400 / MI450 (gfx1250): estimate worksheet

> **Provenance and status.** Instantiates the arch-neutral worksheet of
> `common-method-estimate-before-implementing` (a method distilled from an external review,
> **NOT validated on our hardware**) with the gfx1250 resource list. Rates are references to rows
> of [reference rates](mi400-reference-rates.md); `unknown` there is `unknown` here. Repeat rates
> are SPG ideal-case estimates, per SIMD, wave32. Confidence `experimental`.

## Residency

- Waves/SIMD from VGPRs: `floor(64 / ceil(VGPRs / 16))` (inferred), capped by the ambiguous
  wave-slot limit (C2) — [occupancy resources](mi400-occupancy-resources.md). SGPRs do not limit.
- Workgroups per WGP also limited by LDS (2 KB blocks, ≤320 KB), barriers and the 32-WG limit —
  occupancy resources.
- One resident wave = active WGPs × workgroups/WGP (normalise by **active** WGPs);
  last-wave behaviour: [tail effect](mi450-bottleneck-tail-effect.md).

## Resource rows (throughput class)

| Resource `r` | work_r | rate_r (reference-rates row) | Note |
|---|---|---|---|
| WMMA | instructions by opcode/dtype | MI450 repeat column (e.g. F16 16x16x32 = 8 cycles per SIMD) | `T = Σ n_i × repeat_i / (SIMDs used × f_clk)`; `f_clk` B0 on one node (d01-3, 2026-11-06): 2.316 GHz under all-SIMD FP32 VALU load, **2.13–2.23 GHz under F16 16x16x32 WMMA load** (2.17 at 1 wave/SIMD); F16 16x16x32 measured at 8.03 cycles per SIMD from 2 waves/SIMD (= the repeat; 1 wave 8.2). Other WMMA types: clock under their load not measured — the ubench rates imply 1.07–1.31 × the repeats at 2.40 GHz |
| VALU | instructions by class | 1 (normal), 2 (trans), 4 (Int32 mul), 32 (FP64 on MI450) | VALU writing SGPRs ~½ rate. Measured B0 FP32 FMA issue rates are not recorded (see [reference rates](mi400-reference-rates.md) § Scope decision): use the source-reported repeats and say so in `bound_basis`. |
| VMEM issue | instructions × issue cycles | 1/cycle per SIMD **pair**; +1 per VGPR address component; +1 per DWORD of store data | coalescing multi-cycle if >1 address per partition. B0 d01-3: `global_load_b128` cache hit 227–247 B/clk per WGP (one WGP), 200 B/clk per WGP with all WGPs |
| LDS | instructions by width | independent repeat rows; per SIMD pair; WGP-mode may limit to one pair at a time | add conflict serialization. B0 d01-3 measured per WGP **with all traffic in one 64 KB segment**: b32 ≈ 1 wave-instruction/clk (126 B/clk), b64 252 B/clk, b128 255 B/clk (1 per 2 clk), stores 117 / 222 / 253; conflict cost = max 4-byte accesses per bank per instruction (≥ 1; ≥ 2 for b128) — 256 B stride b32 = 32×. **Segment term (2026-11-06c):** when the two SIMD-parity groups ({0,2} / {1,3} by HW_ID1 SIMD id) address different 64 KB segments of the allocation, both run in the same clock — b128 up to 511 B/clk/WGP, b64 465, b32 232, conflicted patterns 2× faster; stores gain less (st128 → 330). Use the one-segment rate unless the layout puts the two groups' hot data in different 64 KB windows. **Per pipe (2026-11-06d, pinned): the parity groups are the two LDS pipes**; budget each pipe separately — per pipe b32/b64 loads 1 wave-instruction/clk (128 / 256 B/clk), b128 1 per 2 clk (256), stores b32 1 per 1.5, b64 1 per 2, b128 1 per 3 clk (85 / 128 / 171 B/clk), plus conflict serialization; the WGP gets 2 × that only if both pipes (both SIMD parities) have LDS work **and** their hot data sit in different 64 KB segments, else the WGP total is one pipe's worth for loads (stores in one shared segment ≈ 240–253 B/clk). LDS work on one parity only = half the WGP peak, whatever the layout |
| Return bus | bytes | 64 DWORDs/cycle per bus | |
| ASYNC copy | threads | 16 threads/cycle per SIMD pair | B0 d01-3 (L2-resident source): `global_load_async_to_lds_b128` 50 B/clk per wave at 3 batches of 8 KB in flight, 4 waves 201 B/clk/WGP, 37.5 TB/s all WGPs; cuts two-segment `ds_load` readers by ~24%. Pinned (2026-11-06d): the cost is on the async waves' own pipe (2 async waves take ~35% of that pipe's `ds_load` and ~39% of its `ds_store` bandwidth, nothing from the other pipe); 4 async waves on one pipe deliver 170 vs 201 B/clk spread |
| TDM (L2 → LDS) | tiles | B0 d01-3 (2026-11-06c): ≈ 1 `tensor_load_to_lds` per ~190 cycles per wave at depth ≥ 2, nearly independent of tile size ⇒ 8 KB tiles 42 B/clk per wave, 16 KB 80; ≈ 250 B/clk/WGP ceiling (4 waves × 16 KB); 45.7 TB/s all WGPs (4 × 16 KB) | not HBM-sourced. TDM does not slow `ds_load`; it shares a segment's write budget with `ds_store` (same-segment writers −14% per 8 KB-tile stream) — [reference rates](mi400-reference-rates.md) § Follow-up 2026-11-06c. **2026-11-06d:** the per-wave rate depends on the compiled issue loop (same semantics: 8 KB 42 vs 61 B/clk, 16 KB 82 vs 109) — take it from the production kernel's own code, not from this row; the WGP ceiling (≈ 250) does not. The `ds_store` cost lands on the producer wave's pipe (writers there −18% in any segment; other-pipe writers −14% only in the TDM's segment) — § Follow-up 2026-11-06d |
| Scalar data | bytes | 16 B/cycle per SIMD | |
| HBM / GL2 | bytes | B0 d01-3 (2026-11-06, verified by a same-day follow-up): HBM read **19.4 TB/s** for random data (8 GiB; 19.5–19.8 at 16 GiB / non-temporal; zero-filled data 20.0–20.2, the earlier 19.6 was zero-filled), write 19.0, copy 17.6 (read + write bytes); ≈ 16 MiB in flight for ~90% | one node, shared; re-measure on the target node when a decision depends on it; data content moves it by up to 4% |
| Global read per WGP | bytes per WG | B0 d01-3: ~82–89 GB/s per workgroup (≈ 37 B/clk at 2.40 GHz) whatever the bytes in flight beyond ~64 KiB; ≈ 63 GB/s per WGP when all 256 read contiguous chunks | inferred: a read stream spread over fewer than 19.4 TB/s ÷ 89 GB/s ≈ 218 WGPs cannot reach the HBM rate (per-WGP rate falls further as more WGPs share HBM) |
| LDS float-add atomics | lanes | 1 unit per CU, 3 cycles per lane | |

## Critical-path rows (latency class)

| Item | Value (SR, ideal) | Note |
|---|---|---|
| Global load, translation hit | 46 to `XCNT`, 68 to `LOADcnt` (cache hit) | B0 d01-3 pointer chase (2026-11-06): ~103 cycles ≤ 128 KiB, ~330 to 64 MiB, ~850 ≥ 256 MiB per hop; A0 miss latencies still **unknown** |
| Store commit | ~300 | before buffer reuse or kernel end; consider early VGPR deallocation (occupancy resources) |
| LDS dependent | ~52–58 | |
| Scalar load dependent | ~29 | hoist and batch |
| Workgroup barrier | ~11 | cluster 30…81, not linear |
| Software wait states | 16 (`VALU ⇒ VGPR ⇒ VMEM`, any VGPR), 8 (SALU → SMEM) | per transition on the critical path |
| TDM in flight | 3 per wave, 6 per SIMD to XACK | pipeline depth term `S·B/L` uses these; B0 d01-3: depth 1 → 2 doubles one wave's TDM rate, 2 → 3 changes it by −1% to +13% (more for bigger tiles; L2-resident source); never let two in-flight TDM ops of one wave target the same LDS bytes (ring slots ≥ depth) — the last-issued data is not guaranteed to win |

## Worked shape of a gfx1250 record (no numbers filled)

```text
arch: mi400 (gfx1250, stepping A0|B0)   binary: <sha256>   bucket: <shape incl. padding>
class: <latency|throughput|mixed|unknown>   residency: <waves/SIMD; WG/WGP>
T_wmma  = Σ n_i × repeat_i / (SIMDs × f_clk)        # B0 d01-3: f_clk 2.13–2.23 GHz under F16 WMMA load; other types → cycles or a 2.13–2.40 GHz bracket
T_chain = hops × (68 + …) + barriers × 11 + …        # cycles, ideal-case SR
T_hbm   = bytes / achievable_hbm                       # B0 d01-3: 19.4 TB/s read (random data), 19.0 write, 17.6 copy; A0 unknown
bound_ns = max(...) | null     bound_basis = [mi400-reference-rates rows ...]
unknown_reason = "<what is still unknown for this stepping/node, e.g. clock under WMMA load>"
```

Per-cycle terms can be ranked against each other for drop-by-bound between designs on the same
part, but `bound_ns` stays null until a clock for that stepping is measured (B0: measured on one node only,
see reference rates § Measured 2026-11-06 on d01-3; A0: not measured).
