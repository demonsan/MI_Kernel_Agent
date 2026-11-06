---
{
  "id": "mi400-reference-rates",
  "title": "MI400 / MI450 (gfx1250) reference rates for estimates — partition numbers plus B0 microbenchmarks measured on d01-3 (2026-11-06); every other row unknown",
  "type": "technique",
  "arch": "mi400",
  "classification": "private",
  "confidence": "experimental",
  "tags": [
    "mi400",
    "mi450",
    "gfx1250",
    "method",
    "reference-rates",
    "estimate",
    "bound",
    "repeat-rate",
    "throughput",
    "latency",
    "lds",
    "hbm",
    "microbenchmark",
    "bytes-in-flight",
    "cache-knee",
    "measured",
    "b0",
    "bank-conflict",
    "per-wgp",
    "issue-rate",
    "shader-clock",
    "segment-conflict",
    "lds-segment",
    "tdm",
    "tensor-load",
    "async-lds",
    "port-contention",
    "lds-pipe",
    "simd-pinning",
    "参考速率"
  ],
  "ip_blocks": [
    "SP",
    "SQ",
    "LDS",
    "TA",
    "TD",
    "TCP",
    "GL1C",
    "GL2C",
    "EA"
  ],
  "sources": [
    "spg-mi400",
    "perfmon-mi400",
    "glxss-mi400",
    "mi450-pmc-reference"
  ],
  "related": [
    "mi400-instruction-throughput",
    "mi400-instruction-latency",
    "mi400-occupancy-resources",
    "mi400-dependency-counters",
    "mi400-soc-topology",
    "mi400-lds-gl0",
    "mi400-pattern-gl2-hbm-remote",
    "mi400-tdm-sync",
    "mi400-tdm-programming",
    "mi400-pattern-lds-conflicts",
    "mi400-valu-performance-classes",
    "mi450-pmc-measured-validation",
    "mi450-bottleneck-pipeline-stalls",
    "mi450-isa-a0-errata",
    "mi400-method-estimate-worksheet",
    "common-method-estimate-before-implementing"
  ]
}
---

# MI400 / MI450 (gfx1250) reference rates

> **Provenance and status.** The *list of rates an estimate needs* comes from a method distilled
> from an external review of a public CUDA performance playbook (`common-method-estimate-before-implementing`);
> that list is **NOT validated on our hardware** and **none of that source's numbers are used**.
> Every number below is either copied from an mi400-partition page with its id and grade, or was
> measured on **one B0 node (d01-3) on 2026-11-06** — those rows cite *§ Measured 2026-11-06 on
> d01-3* or its same-day follow-ups *§ Follow-up 2026-11-06b*, *§ Follow-up 2026-11-06c* (LDS
> segments, TDM / async contention) and *§ Follow-up 2026-11-06d* (the two LDS pipes separated from
> the segments by SIMD pinning; end of page) and are valid only for that scope; every other row is
> `unknown — to be measured`. Grades: **SR** = source-reported (SPG/Perfmon/GLXSS; the SPG calls
> its rate and latency tables *ideal-case* and *approximate*), **M** = measured in this repo on the
> scope stated on the cited page or section (host/epoch/stepping), **INF** = inferred arithmetic on
> the cited page. A0 rows and B0 rows are never converted into each other. Use the
> **MI450 / XCD-ML** columns; MI430 values are not substitutes. Wave32 only.
> Confidence of this page: `experimental`.

**Re-measure when a decision depends on one.** SR rows are vendor ideal-case estimates; if a design
is kept or dropped because of a row, measure that row on the target node first (protocol below).

Aliases: reference rates · reference numbers · rate table · peak rates · latency table ·
bytes in flight · cache knee · microbenchmark protocol · 参考速率 · 参考数值 ·
`python scripts/query.py --tag method --arch mi400`

## Configuration and clocks

| Quantity | Value | Grade | Page |
|---|---|---|---|
| Active WGPs / SIMDs per socket | 256 WGP (16 active of 17 per SE) / 1024 SIMD32; normalise by active | SR + INF | [topology](mi400-soc-topology.md) |
| SIMDs per WGP; VMEM/LDS pipes per WGP | 4; 2 (one per SIMD pair). **Which pair, measured on B0:** the pipes follow the `HW_ID1` SIMD-id **parity** — {0,2} share one pipe, {1,3} the other (= SPG `SIMD_ID[0]` "CU within WGP"); {0,1} / {2,3} is **not** a pipe boundary | SR + M (B0, d01-3, 2026-11-06d) | topology; § Follow-up 2026-11-06d |
| Wave slots per SIMD | 16 in the topology table; the SPG text is ambiguous (0..9 vs 0..15, C2) | SR, conflicting | topology, [occupancy](mi400-occupancy-resources.md) |
| VGPRs per SIMD; allocation | 1024 (128 KB); 64 blocks of 16 | SR | occupancy |
| `WAVE_CYCLES / (waves × kernel_ns)` | 2.395 / 2.383 / 2.409 at 1/2/4 waves per WG — read on the page as ≈ shader clock in GHz | M (A0, 2026-09-30) + INF | [pipeline-stalls](mi450-bottleneck-pipeline-stalls.md) |
| Achieved shader clock on B0 under load | **2.316 GHz** (per-wave 2.312–2.319, 5 reps) with `v_fma_f32` on all 8192 waves; 2.315 with `v_exp_f32`; 2.341 (2.317–2.384) with `v_fma_f64`; 2.400 for a single wave on an otherwise idle (by lock) device. Nominal 2400 MHz (kfd `max_engine_clk_fcompute`, HIP `clockRate`). Derived as Δ`s_get_shader_cycles_u64` / Δ`REALTIME` (100 MHz) per wave; clocks not touched | M (B0, d01-3, 2026-11-06, shared node) + INF | § Measured 2026-11-06 on d01-3 |
| Shader clock under WMMA load (B0) | `v_wmma_f32_16x16x32_f16` on all SIMDs: **2.17 GHz** [2.166–2.177] at 1 wave/SIMD (256 WG × 128 threads, the ubench 03 shape); 2.135 [2.134–2.136] (3 independent accumulators) and 2.223 [2.222–2.224] (dependent chain) at 8 waves/SIMD; 2.142 / 2.226 at 16 waves/SIMD. One WGP alone: 2.40. Same derivation as above; per-rep medians over waves, 5 reps | M (B0, d01-3, follow-up) | § Follow-up 2026-11-06b |
| Shader clock under memory-bound load (B0) | **not a constant**: per-launch medians 0.97–2.25 GHz across the HBM runs (read / write / copy, 8–16 GiB), drifting within a ~1 s locked run (e.g. 1.99 → 0.98 GHz over the size curve) with no matching bandwidth change; it fell to 0.95–0.99 GHz only at the end of the longest run, where the 16 GiB read also dropped to 18.2–18.7 TB/s. 1 WGP reading alone: 2.40. Mechanism (power management) not identified; clocks not touched | M (B0, d01-3, follow-up) | § Follow-up 2026-11-06b |

## Issue and compute (per SIMD, ideal case)

| Quantity | Value | Grade | Page |
|---|---|---|---|
| Issue per SIMD per cycle | 1 VALU; 1 SALU **or** SMEM; 1 VMEM (TA or LDS) but the bus is shared by 2 SIMDs ⇒ one per cycle per SIMD pair; 1 branch/message | SR | [throughput](mi400-instruction-throughput.md) |
| VALU normal / packed / VOPD repeat (indep / dep) | 1 / 5 | SR | throughput |
| Transcendental F16/F32 repeat (indep / dep) | 2 / 8 | SR | throughput |
| FP64 VALU repeat on MI450 | 32 / 37 (MI430 differs) | SR | throughput |
| Int32 mul/mad repeat on MI450 | 4 / 8 | SR | throughput |
| VALU writing SGPRs | about 50% of peak (SP→SQ SGPR FIFO) | SR | throughput |
| Waves to fill a dependent FMA chain | 5 per SIMD (design expectation, "should be able to") | SR | throughput |
| WMMA repeat on MI450 (examples) | F16 16x16x32 = 8; FP8/BF8 16x16x64 = 4; FP8/BF8 16x16x128 = 8; F8F6F4 16x16x128 FP4-only = 4, any FP6/FP8 = 8; IU8 16x16x64 = 16; F32 16x16x4 = 16; F64 WMMA n/a | SR | throughput |
| Pipe membership (TRANS / both pipes / no co-execution) | table on its own page | SR | [VALU classes](mi400-valu-performance-classes.md) |
| Measured repeat, one wave32, cycles per instruction, dependent / independent (8 chains) | `v_exp_f32` 8.01 / 2.04; `v_sqrt_f32` 8.01 / 2.04; `v_fma_f64` 37.0 / 32.0; `v_mul_lo_u32` 8.01 / 4.08 (5 reps, spread ≤ 0.01). Dependent values and trans/FP64/Int32 match the SR rows. **Caveat:** the independent `v_exp_f32`/`v_sqrt_f32` values come from the same compiler-generated executable (`rr_issue`) whose independent FP32 FMA rate disagrees with an instruction-identical hand-written replica (cause unresolved; the FP32 FMA rows are deliberately not recorded in this wiki, see § Scope decision) — treat the independent trans values as kernel-specific until re-measured with explicit asm | M (B0, d01-3) | § Measured 2026-11-06 on d01-3 |
| Measured VALU throughput, all SIMDs | `v_exp_f32` 2.01 cycles per wave-instruction per SIMD (same `rr_issue` caveat as the row above); `v_fma_f64` 32.3 (event time ÷ 1024 SIMDs ÷ measured clock) | M + INF (B0, d01-3) | § Measured 2026-11-06 on d01-3 |
| WMMA throughput (ubench 03, B0 list enabled) | F16/BF16 16x16x32 4.39 PFLOPS; FP8/BF8 16x16x64 16.15; FP8/BF8 16x16x128 15.97–15.99; F8F6F4 FP4 16x16x128 30.69, FP8 15.69; F32 16x16x4 0.295; IU8 16x16x64 4.60 (POPS); implied repeat 1.07–1.31 × the SR column at 2.40 GHz — per-instruction table below; at the clock measured later under F16 WMMA load (2.17 GHz) the F16 16x16x32 repeat implied by 4.39 PFLOPS is **8.3**, not 8.8–9.3 | M (B0, d01-3) + INF | § Measured 2026-11-06 on d01-3; clock: § Follow-up 2026-11-06b |
| WMMA issue vs waves per SIMD, `v_wmma_f32_16x16x32_f16` (explicit asm, one WGP) | 1 wave: 8.22–8.24 cycles per instruction for a **dependent** accumulator chain and for 3 independent accumulators alike (no extra dependent latency visible); ≥ 2 waves/SIMD: **8.03** cycles per instruction per SIMD (0.1246 instr/clk) = the SR repeat 8. All SIMDs, 1 wave/SIMD: 2.65 × 10¹¹ wave-instructions/s = 4.34 PFLOPS at 2.17 GHz (agrees with ubench 03's 4.39) | M (B0, d01-3, follow-up) | § Follow-up 2026-11-06b |

## Latency (wave32 wait states, ideal case; ±~2 cycles near/far SIMD per the source's own TODO)

| Quantity | Value | Grade | Page |
|---|---|---|---|
| Global load → `XCNT` (UTC-L0 hit) | 46 (store 55) | SR | [latency](mi400-instruction-latency.md) |
| Global load → `LOADcnt` (VMEM-cache hit) | 68 | SR | latency |
| Global store commit (write-through) | ~300 (the row names `loadcnt`, C5) | SR | latency |
| Workgroup barrier signal → wait | ~11; cluster ~30 (WGP0) … 81 (WGP8) — not a linear model (C6) | SR | latency |
| SALU → SMEM; dependent `S_LOAD_B32` | ~8; ~29 | SR | latency, throughput |
| Branch not taken / taken (IS hit) / taken (IS miss) | 3 / 9+ / 24 | SR | throughput |
| `VALU ⇒ VGPR ⇒ VMEM` | 16 wait states, any VGPR | SR | latency |
| LDS dependent repeat | `DS_LOAD_B32/B64` ~52; `B96/B128` ~58; `DS_STORE_B32` 52 | SR | throughput |
| L2 / HBM load latency in cycles (single-lane pointer chase, 256 B node stride, random single cycle; per hop includes one dependent `v_lshl_add_u64` and loop SALU) | plain `global_load_b32`: **101–105** cycles (42–44 ns) for 4–128 KiB; **322–343** (134–143 ns) for 160 KiB–64 MiB; **849–860** (354–358 ns) for 256 MiB–2 GiB (128 MiB transitional, median 778). `global_load_b32 … scope:SCOPE_DEV`: 319–347 from 4 KiB to 64 MiB, then the same ~850. Ranges are over per-footprint medians of 5 reps; ≥256 MiB includes whatever translation misses a random 256 B walk causes | M (B0, d01-3) | § Measured 2026-11-06 on d01-3 |
| LDS pointer chase | 71.3–73.3 cycles per hop (`ds_load_b32` + `s_wait_dscnt 0` + loop), 1–64 KiB | M (B0, d01-3) | § Measured 2026-11-06 on d01-3 |
| Workgroup barrier, one WG in a loop (`s_barrier_signal -1` / `s_barrier_wait -1` + loop SALU) | 21.1 (2 waves) / 30.1 (8 waves) / 58.1 (32 waves) cycles per iteration | M (B0, d01-3) | § Measured 2026-11-06 on d01-3 |

## LDS and VMEM buses

| Quantity | Value | Grade | Page |
|---|---|---|---|
| LDS banks; bank index | 64 × 4 B; `ADDR[7:2]` (256 B stride = one bank) | SR + INF | [LDS/GL0](mi400-lds-gl0.md) |
| LDS + WGP$ pool; LDS max; allocation | 384 KB in 64 KB segments; ≤320 KB; 2 KB blocks (1 KB conflict) | SR | occupancy |
| LDS independent repeat | `DS_LOAD_B32/B64` 1, `B96/B128` 2; `DS_STORE_B32` 1, `B64` 2, `B96/B128` 3 | SR | throughput |
| **LDS bandwidth per WGP, conflict-free, all waves in ONE 64 KB segment** (one WGP, 32 waves = 8/SIMD; B/clk = bytes ÷ shader cycles; the 2026-11-06b kernels used one 64 KB allocation, i.e. one segment — **not the WGP peak**, see the segment rows below) | `ds_load_b32` **126** B/clk (≈ 1 wave-instruction per clock per WGP), `ds_load_b64` **252**, `ds_load_b128` **255** (1 per 2 clocks); `ds_store_b32` 117, `_b64` 222, `_b128` 253. All 256 WGPs at once: 125.6 / 251.1 / 255.1 and 113.1 / 220.8 / 250.2 per WGP — no device-level limit below the per-WGP one. ≈ 256 B/clk/WGP peak needs ≥ 64-bit per lane. Issue side: `ds_load_b128` reaches the peak from 2 waves/SIMD (0.125 instr/clk/SIMD); 1 wave/SIMD 0.119; one wave alone (16 loads per wait) 5.8 cycles per instruction = 88 B/clk. **2026-11-06d:** for loads this one-segment ceiling coincides with the **one-pipe** ceiling (one pipe alone, any number of segments: b32 128.0, b64/b128 256.1), so these numbers cannot tell the two apart; for stores they differ (one pipe: st128 170.9; both pipes in one segment: 240–253) — pipe rows below | M (B0, d01-3, follow-up), 5 reps, spread ≤ 1.5% | § Follow-up 2026-11-06b; § Follow-up 2026-11-06d |
| **LDS bank-conflict cost** (one WGP, 8 waves/SIMD, lane address = lane × stride) | cycles per wave-instruction per WGP = the largest number of 4-byte accesses that fall into one of the 64 banks, minimum 1 for b32/b64 and 2 for b128. Measured B/clk: b32 stride 4/8/12/260 B → 126; 16 → 64; 32 → 32; 64 → 16; 128 → 8; 256 → **4** (32-way). b64 stride 8/24/264 → 252; 16 → 128; 32 → 64; 64 → 32; 128 → 16; 256 → 8. b128 stride 16/48/272 → 255; 32 → 128; 64 → 64; 128 → 32; 256 → 16. Stores follow the same pattern. One wave alone pays the same serialization on top of its latency (b32 stride 256: 35.7 vs 4.6 cycles per instruction). **Holds when all lanes and waves stay in one 64 KB segment** — the segment term is in the next rows. **Per pipe (2026-11-06d, pinned):** with only one pipe active (8 waves on each of SIMD {0,2} or {1,3}) the same table holds exactly (b32 stride 4/8/16/32/64/128/256 B → 1/1/2/4/8/16/32 cycles per wave-instruction; b128 16…256 → 2…32; st32 4/64/256 → 1.5/8/32), in 1 or 2 segments alike — i.e. the cost is per pipe; with both pipes active it halves only when each pipe works in its own segment | M (B0, d01-3, follow-up; per-pipe 2026-11-06d) + INF (the model) | § Follow-up 2026-11-06b; § Follow-up 2026-11-06d |
| **LDS segment geometry** (one 320 KB WG per WGP, dynamic LDS) | the five windows [64K·i, 64K·(i+1)) of the allocation, i = 0…4, each behave as one segment: a 32-way same-bank pattern whose lanes sit in two groups 8–56 KB apart costs 32 cycles per instruction in every window, and 16 as soon as the two groups straddle any 64 KB multiple (base 32 KB: +24 KB → 32, +32 KB → 16; base 56 KB, +16 KB → 16). No finer interleave seen; 128 KB and 160 KB allocations show the same 64 KB windows. Matches the SPG address split `{Segment[2:0] = ADDR[18:16], SRAM_address[7:0], Bank[5:0], Byte[1:0]}` (64 KB per segment) for allocations starting at logical 0 | M (B0, d01-3, 2026-11-06c) + SR (address split, [LDS/GL0](mi400-lds-gl0.md)) | § Follow-up 2026-11-06c |
| **LDS segment parallelism — WGP peak is 2 × the one-segment rate** | waves of the two SIMD-parity groups (HW_ID1 SIMD id {0,2} vs {1,3}) hitting **different** 64 KB segments run concurrently: conflict-free `ds_load_b128` **511.5** B/clk/WGP at 2 waves/SIMD, 502.7–506 at 8 (vs 255.5–256 in one segment); `ds_load_b64` 465 (vs 252); `ds_load_b32` 232 (vs 126); all 256 WGPs at once: b128 506.2 B/clk/WGP (≈ 257 TB/s device-wide by event time vs 141.6 in one segment), b32 234.2. Grouping by {0,1} vs {2,3} instead gives only 273–426 (b128); two different bank halves inside one segment give nothing (b32 stays 126). Stores gain less: `ds_store_b128` 243–256 → 330, `ds_store_b32` 117–127 → 157 (at 1 wave/SIMD st32 drops 98.6 → 82.4). One wave/SIMD: b128 251 → 352. More than two segments add nothing beyond 2×. **Re-read after pinning (2026-11-06d): the 2× is two LDS pipes working at once, which they can only do on different segments.** The SIMD-parity groups ARE the pipes (now M, was INF): one pipe never exceeds its 256 B/clk (b128) however many segments its waves use, and every cross-parity SIMD pair gives 512.1 when each pipe has its own segment. The {0,1}|{2,3} figure (273–426) is not a third behaviour: that grouping puts both pipes into both segments, so they collide in time (pinned: 333–356 with rank-interleaved segments, 454 with {0,1} in one and {2,3} in the other at 8 waves/SIMD). The st128 330 → 341.4 and st32 157 → 170.7 two-segment values are 2 × the per-pipe store cap | M (B0, d01-3, 2026-11-06c; pipe identity 2026-11-06d), 5 reps, spread ≤ 1% unless stated | § Follow-up 2026-11-06c; § Follow-up 2026-11-06d |
| **LDS pipe / segment cost model** (loads; INF from the rows above and the pinned rows below; revised 2026-11-06d) | **two limits, both binding:** (1) each of the two LDS pipes (pipe = SIMD-id parity) serves at most one load instruction-slot per clock — bank model of the row above, max 4-byte accesses per bank, ≥ 1, ≥ 2 for b128 — whatever the segments; (2) a 64 KB segment serves at most one pipe per clock. ⇒ cycles per wave-instruction per WGP ≈ bank-cycles ÷ 2 when the two pipes' hot data sit in **different** segments, ÷ 1 when they share a segment or when only one pipe has work. Same-bank lanes in different segments do **not** shorten one instruction (one wave: 35.7 cycles either way; one pipe with 16 waves: 32 either way, 2026-11-06d) but let the two pipes overlap: 32-way b32 32 → 16 cycles, b128 32 → 16, st32 32 → 16.3–17.0. Lanes spread over 4 groups in 2 segments interleaved (0,0,1,1…) reach only 21.7 [19.5–22.8] — the overlap depends on lane order. *Earlier wording (2026-11-06c), superseded only in naming:* "one segment serves one instruction-slot per clock; the two SIMD-parity groups overlap only on different segments" — correct, but it did not state the per-pipe cap, which run c could not see because it never ran one pipe alone | M + INF (B0, d01-3, 2026-11-06c/d) | § Follow-up 2026-11-06c; § Follow-up 2026-11-06d |
| **LDS pipe limits (SIMD-pinned)** (one WGP, waves kept only on chosen SIMD ids, 8 waves per active SIMD, conflict-free, 16 B per lane unless b32/b64) | **one pipe** (SIMD ids {0,2} or {1,3}; a single SIMD gives the same) caps at `ds_load_b32` **128.0**, `_b64` **256.1**, `_b128` **256.1**, `ds_store_b32` **85.4**, `_b64` **128.1**, `_b128` **170.9** B/clk/WGP — identical with the pipe's waves in 1, 2 or 4 segments (ranges ≤ 0.1%): per pipe b32/b64 loads 1 wave-instruction per clock, b128 1 per 2; stores b32 1 per 1.5, b64 1 per 2, b128 1 per 3 clocks. One SIMD alone already reaches its pipe's cap (b128 256.0 at 8 waves, 254.0 at 4, 168.0 at 2, 84.0 at 1). **Both pipes** (any cross-parity pair {0,1}, {2,3}, {0,3}, {1,2}, or all four SIMDs) in **one** segment: loads stay at one pipe's worth (b128 256.1, b32 128.0); stores b128 253.0, b32 124.7 (all four SIMDs: 240.4 / 118.1), i.e. above one pipe — a shared one-segment write rate near 256 B/clk. Each pipe in its **own** segment: b128 **512.1**, b64 506.8–510.4, b32 253.1–255.2, st128 **341.4**, st64 256.0, st32 170.7 = 2 × the pipe caps. Both pipes over the same 2 segments (wave-rank interleaved) b128 333–356, over 4 segments 405–425 (run-to-run ±15% at 4 waves/SIMD) | M (B0, d01-3, 2026-11-06d), 5 reps, 2 independent runs agree within 3% | § Follow-up 2026-11-06d |
| **Pipe imbalance cost** (same wave count, all on one pipe vs balanced) | 16 waves on {0,2} (8 each) vs 4 on each SIMD: `ds_load_b128` 256.1 vs **512.0** when the balanced layout gives each pipe its own segment (−50%), 256.1 vs 256.1 when all data are in one segment (no loss: the segment is then the limit); `ds_load_b32` 128.0 vs 254.5; `ds_store_b128` 170.9 vs 341.4 (two segments) and vs 241.2 (one segment, −29%). All 256 WGPs at once give the same per-WGP values (pipe {0,2} only: b128 256.3, st128 171.1; both pipes in two segments: 512.2, st128 341.6; b32 254.4) — no device-level limit below the per-WGP one | M (B0, d01-3, 2026-11-06d) | § Follow-up 2026-11-06d |
| LDS float-add atomics | 1 unit per CU, `DS_ADD_F32` repeat 96 (32 units for Int32) | SR | throughput |
| Shader→TA/LDS bus | one instruction per cycle per SIMD pair; 32 lanes × 64-bit address, or 2 DWORDs of data per lane, per cycle; LDS 32-bit address + 32-bit data per cycle | SR | throughput |
| Return bus TD/LDS → VGPR | 64 DWORDs per cycle | SR | throughput |
| ASYNC load/store | 16 threads per cycle per SIMD pair | SR | throughput |
| **TDM `tensor_load_to_lds` rate into LDS** (2-D tile, 4 B elements, global source L2-resident, no padding, workgroup_mask 0; B/clk per WGP) | one producer wave sustains ≈ one TDM op per **186–204 cycles** at depth ≥ 2 (`s_wait_tensorcnt 1/2` before each issue), nearly independent of tile size ⇒ bandwidth ∝ tile bytes: depth 1 / 2 / 3 = 2 KB 5.7 / 11.1 / 11.0; 4 KB 10.7 / 21.6 / 21.5; 8 KB 20.7 / 39.3 / **41.8**; 16 KB 36.8 / 71.3 / **80.3** (1 KB rows: 80.9; 128 B or 64 B rows with 8 KB: 40.5 / 42.3). Waves add: 2 × 8 KB 83.2–83.7, 2 × 16 KB 158.6–161.1, 3 × 16 KB 237.8, **4 × 16 KB 251.8** [251.6–251.8] (≈ 604 GB/s at 2.40 GHz), 2 × 32 KB (depth 2) 242.2 — a per-WGP ceiling near 250 B/clk. Same vs different destination segment for 2 or 4 concurrent TDM streams: no difference (83.7 vs 83.2; 85.4 vs 87.2; 158.6 vs 161.1). All 256 WGPs (16–32 MiB source in L2): 1 wave × 8 KB 22.5 TB/s (40.7 B/clk/WGP at 2.21 GHz), 2 waves 36.0, 4 × 4 KB 36.3, **4 × 16 KB 45.7 TB/s** (89.4 B/clk/WGP at 2.06 GHz). Every rep verified word-by-word against the source. **Codegen-dependent (2026-11-06d):** the per-stream values above (≈ 190 cycles per op) belong to run c's compiled issue loop (descriptor group 0 built with VALU + `v_readfirstlane`, four wait/issue pairs back-to-back). The same loop with the descriptor built in SGPR arithmetic between the waits gives, in the same lock window and same config file, 8 KB depth 3 **61.1** [60.1–62.1] vs 41.9 [41.6–43.1], 16 KB **108.8** [103.9–111.7] vs 81.6 (≈ 134 cycles per op); the unchanged run-c binary re-run today gives 41.6 [40.9–42.2] with or without 31 idle waves in the WG (WG size is not the cause). Mechanism not identified — measure TDM throughput with the production kernel's own issue code. The ≈ 250 B/clk/WGP ceiling does not depend on it (4 × 16 KB 251.8 again; 8 × 8 KB 246.8–248.0) | M (B0, d01-3, 2026-11-06c; codegen A/B 2026-11-06d), 5 reps | § Follow-up 2026-11-06c; § Follow-up 2026-11-06d |
| **Async `global_load_async_to_lds_b128` rate** (16 instr = 8 KB per batch, `s_wait_asynccnt` 0/16/32 for depth 1/2/3) | one wave 18.8 (depth 1) / 50.2 (depth 3) B/clk/WGP; 2 waves 100.4; 4 waves 200.9; all 256 WGPs × 4 waves 37.5 TB/s (72.6 B/clk/WGP at 2.08 GHz); same vs different segment for 2 waves: 100.4 / 100.4. **Pipe placement (2026-11-06d, pinned, producers only):** 2 waves 100.4–101.7 in any placement; 4 waves **169.6–170.5 all on one pipe** vs 200.8–203.3 spread over both (−16%), 163.7 all on one SIMD (two waves 49.1, two 32.7); 8 waves 244.2–245.8 on one pipe vs 255.7 spread (−4%). Rates unchanged by the TDM codegen variant (50.9 vs 50.2 per wave) | M (B0, d01-3, 2026-11-06c/d) | § Follow-up 2026-11-06c; § Follow-up 2026-11-06d |
| **TDM / async vs `ds_load` / `ds_store` contention** (same WGP) | `ds_load` is **not** slowed by TDM in any placement tested — same segment, other segment, or readers spread over two segments at 511 B/clk (510.7 with TDM vs 511.9 without); the TDM side loses 5–23% instead, growing with reader waves per SIMD (same for both segments). **Async b128 differs:** 2 async waves leave one-segment readers alone (254.8 vs 255.9) but cut two-segment readers 505.9 → 385.7 (−24%) whichever segment they target (async itself 100.4 → 90.7). `ds_store` **is** slowed when TDM writes the **same segment** (b128 writers 255.9 → 219.6 with 1 TDM stream, → 187.6 with 2; writers + TDM ≈ 254–256 B/clk, i.e. a shared one-segment write budget) but only by 1.6–2.4% when TDM writes another segment; async: 255.9 → 157.8 same vs 209.6 other. With mixed load/store waves the cost follows the **producer wave's SIMD-parity group**, not the segment: producer on the store group → stores −14% (≈ the TDM rate), TDM −12%; producer on the load group → loads unaffected, TDM −31%. Table in § Follow-up 2026-11-06c. *Superseded in part by the pinned row below (kept as observed):* run c pinned neither the producer nor the workers to a pipe (workers spread over all four SIMDs, i.e. both pipes; placement recorded per rep), so its "same-segment write budget" mixes two effects that the pinned run separates — writers on the **producer's pipe** lose ~18% in any segment, writers on the **other pipe** lose ~14% only in the TDM's segment; and its "async cuts two-segment readers whichever segment" is a **pipe** effect (the readers on the async waves' pipe lose, the other pipe does not) | M (B0, d01-3, 2026-11-06c) + INF (budgets) | § Follow-up 2026-11-06c |
| **TDM / async vs `ds_*` by pipe (SIMD-pinned)** (one WGP; 1 TDM producer, 8 KB tiles, depth 3, ring 3 in segment 0, SGPR-codegen loop alone 58.5–61.7 B/clk; or 2 async waves, 8 KB batches, depth 3, alone 100.4–101.7; workers = 4 waves on each SIMD of one SIMD pair; "same/other" = workers in the ring's segment or in segment 2) | **TDM pinned to SIMD p touches only pipe p mod 2**, identically for p = 0…3: `ds_load_b128` readers on the producer's pipe 255.9 → 254.4 and TDM → 47.2–48.9 (−20%); readers on the other pipe 255.9, TDM 58.4–61.2 (unchanged); same and other segment alike. `ds_store_b128` writers on the producer's pipe 170.6 → 139.6–140.0 (−18%) in **either** segment, TDM 44.5–45.1 (−25%); writers on the other pipe 170.6 → 146.2–146.3 (−14%) only in the TDM's segment, 170.6 in another, TDM unchanged. Readers on both pipes at half load in one segment (pair {0,1} or {2,3}): readers 255.9, TDM 38.0–39.3 (−35%) for either segment — not explained. Workers on all four SIMDs with each pipe in its own segment: readers 511.8 → 510.3, TDM 47.3–49.1; writers 341.2 → 309.7–310.8, the whole loss on the producer's pipe (≈ 170 → 140). **Async b128 consumes its own pipe:** 2 async waves on {0,2} cut {0,2} readers 255.9 → 167.1 (−35%; async → 71.2) and writers 170.6 → 104.7 (−39%; async 97.5); workers on {1,3} untouched (255.9 / 170.6; async 101.7); one async wave per pipe: one-pipe readers 196.2; two-segment readers on both pipes 511.8 → 423 with both async waves on one pipe (the loss on that pipe only), 397–398 with one per pipe | M (B0, d01-3, 2026-11-06d), 5 reps, every ring verified word-by-word | § Follow-up 2026-11-06d |
| **TDM / async in flight vs pipe placement** (producers only, one WGP, depth 3, ring 3; tests the "64 direct-copy requests per pipe" credit of [LDS conflict](mi450-bottleneck-lds-conflict.md)) | TDM 4 × 16 KB: 242.5–242.6 all on one pipe vs **251.8** spread (also 2 + 2 on a cross pair), 239.5–239.9 all on one SIMD; 8 × 8 KB: 246.8–248.0 in every placement ⇒ the ≈ 250 B/clk/WGP TDM ceiling is not a per-pipe limit. TDM 4 × 8 KB: 212.4–218.0 on one pipe vs 172.4–176.9 spread (both runs), but 166.2 vs 167.6 with the run-c codegen — a codegen × placement interaction, not a pipe limit. Async: see the async row (4 waves −16% on one pipe). Whether the per-pipe deficit is a request credit or queueing cannot be told from timing: credit **neither confirmed nor excluded** | M + INF (B0, d01-3, 2026-11-06d) | § Follow-up 2026-11-06d |
| Scalar data cache return | 16 B per cycle to each SIMD | SR | throughput |
| Store issue | +1 clock per DWORD of data per work-item, in addition to addresses | SR | throughput |
| Coalescing | 4 probes over partitions; >1 address per partition ⇒ multi-cycle; partition mapping not stated | SR | throughput |

## Caches, memory, in-flight limits

| Quantity | Value | Grade | Page |
|---|---|---|---|
| GL2 line / per-channel capacity | 256 B / 1 MB; channel count scope conflicts (96 per AID vs per 4 XCD) | SR | [GL2/HBM](mi400-pattern-gl2-hbm-remote.md) |
| Interface widths | GL1→TCP read 256 B; TCP→GL1 write 128 B; GL2→GL1 read 128 B; GL1→GL2 write 128 B; EA→GL2 read 64 B — widths, no frequency, not GB/s | SR | topology |
| HBM | 12-stack HBM4 — **no bandwidth figure in the corpus** | SR (config only) | topology |
| **Achievable HBM read / write bandwidth** — **CONFIRMED** by the follow-up | **random data, 8 GiB, default loads: read 19.39 TB/s** [19.34–19.41] (16 GiB: 19.48 [19.43–19.67]); non-temporal read 19.47 (16 GiB 19.78); **write 18.97** [18.93–18.98] (16 GiB 18.99; NT 19.08 / 19.21); **copy 17.61** [17.50–17.70] counting read + write bytes (NT 17.49 / 17.53). hipEvents, host wall clock around a hipGraph of 10 launches, and the in-kernel `REALTIME` pair agree within 1.4% on every rep; every 16 B element read exactly once per launch (per-launch 64-bit checksums 50/50 equal to host-computed sums; write/copy destinations read back equal); rotating windows of a 32 GiB pool; 1 visible device, same with `HIP_VISIBLE_DEVICES=0 ROCR_VISIBLE_DEVICES=0`. **Data-dependent:** all-zero or all-one data reads 20.05–20.18 (NT 20.29–20.34), i.e. 3.5–4% faster than random data; alternating 0x55/0xAA 19.84, sequential integers 19.93, ub02-style floats 19.42. Launch shape: no shape exceeds 19.7 on random data (best 1024 WG × 256 threads × 8 loads 19.62). *Earlier observation, kept:* read 19.6 TB/s (4 GiB, median; 17.1–19.9; 2 GiB 19.2), write 18.9 (4 GiB; 18.2–19.1), copy 17.8 (17.8–17.9), ubench 02 (non-temporal, chunked) 3 GB read 20.1, memcpy 15.7 (read + write bytes) — the `rr_bw` read used `hipMemset(0)` buffers (zero data, the +3.5–4% case above) and ubench 02 non-temporal loads on low-entropy floats; both within 4% of the random-data value. HIP reports `memoryClockRate` 1.9 GHz and `memoryBusWidth` 24576 bit (kfd `mem_clk_max` 1900, `width` 24576), but no transfers-per-clock factor is in the corpus, so **no peak/nameplate is derived** (the measured rate would need ≥ 3.3 transfers per reported clock). Decimal TB/s | M (B0, d01-3, shared node) | § Measured 2026-11-06 on d01-3; § Follow-up 2026-11-06b |
| **Global read bandwidth per WGP** (one workgroup reading its own 32 MiB chunk from HBM, random data, rotating, clock 2.40 GHz) | 1 WG × 1024 threads × 8 × 16 B loads in flight: **88.6 GB/s** [87.9–89.5] (≈ 37 B per shader clock); × 16 loads 85.3, × 4 loads 81.7; 512 threads 62–74; 256 threads × 4 / 8 / 16 loads 34.8 / 56.2 / 82.4 — a per-WG ceiling of ~82–89 GB/s that more bytes in flight (64 → 256 KiB per WG) does not raise. Scaling with 1024-thread WGs (GB/s): 1 → 88.6, 2 → 175, 4 → 343, 8 → 680, 16 → 1342, 32 → 2598, 64 → 4970 (77.7 per WGP), 128 → 9254 (72.3), 256 → 16 187 (63.2), 512 → 16 416, 1024 → 16 271; 256-thread WGs reach 17 875 at 1024 WGs. This contiguous-chunk-per-WG pattern stays below the grid-stride 19.4 TB/s | M (B0, d01-3, follow-up) | § Follow-up 2026-11-06b |
| Global load, cache-hit issue rate (`global_load_b128`, each WG re-reading 8 KiB) | one WGP: 0.137 instr/clk/SIMD for one wave alone (70 B/clk), **0.121** at 2 waves/SIMD (247 B/clk/WGP), 0.111 at 8 (227 B/clk/WGP); all 256 WGPs at 8 waves/SIMD: 200 B/clk/WGP | M (B0, d01-3, follow-up) | § Follow-up 2026-11-06b |
| In-flight per wave | `LOADcnt` / `STOREcnt` / `DScnt` / `ASYNCcnt` / `TENSORcnt` / `XCNT` 6 bit; `KMcnt` 5 bit; TDM 3 per wave and 6 per SIMD to XACK | SR | [dependency counters](mi400-dependency-counters.md), [TDM sync](mi400-tdm-sync.md) |
| Bytes in flight per wave (upper bound) | ≤ 63 outstanding loads × bytes per load instruction — an instruction-count ceiling, not an achieved value | INF | dependency counters |
| **Bytes in flight to reach ~90% of achievable HBM** | **≈16 MiB device-wide** with ≥4096 waves (stated derivation: waves × loads issued before the first wait × bytes per load instruction): 4096 × 8 × 512 B → 18.2 TB/s; 8192 × 4 × 512 B → 18.5; 16384 × 2 × 512 B → 18.3; 8192 × 16 × 128 B → 18.3 (90% of 19.6 = 17.6). With ≥ 4096 waves, 8 MiB → 13.3–14.6 TB/s and 4 MiB → 7.8–8.5; fewer waves need more: 2048 waves × 16 × 512 B (16 MiB) only 16.2, 8 MiB with ≤ 2048 waves 7.1–12.0. Little's law: 16 MiB / 18.3 TB/s ≈ 0.92 µs, ≈ 2.6 × the unloaded chase latency | M + INF (B0, d01-3) | § Measured 2026-11-06 on d01-3 |
| Pointer-chase wait per hop vs footprint (WGP chase, H16384, L1 pass) | 4 KiB 298.2 · 128 KiB 324 · 16 MiB 774.1 · 256 MiB 815.8 · 2 GiB 819.9 (as recorded, "WAIT/H"); a separate L2 pass must not be pooled | M (one host/epoch; relative ordering within the cohort only; no ns or tier landing proof) | [measured validation](mi450-pmc-measured-validation.md) |
| **Cache knee** (A0 cohort above) | lies somewhere between the 128 KiB and 16 MiB points above; finer location on that A0 cohort still **unknown** | M (bracket only, A0) | measured validation |
| **Cache knee (B0, d01-3, timer-based chase)** | plain loads: knee between **128 KiB and 160 KiB** (103 → 333 cycles), then flat 322–343 cycles to 64 MiB (no step at the HIP-reported `l2CacheSize` 4 MiB), second knee **64 MiB → 256 MiB** (343 → 853). Read bandwidth plateaus (rotating-offset read): 63–65 TB/s ≤ 16 MiB, 39–40 TB/s 32–64 MiB, 27 TB/s 128 MiB, 25 TB/s 256 MiB, 22 TB/s 512 MiB, 19.3–19.9 TB/s ≥ 1 GiB. Not comparable with the A0 `WAIT/H` cohort (different method, stepping, host) | M (B0, d01-3) | § Measured 2026-11-06 on d01-3 |
| EA write request size | ~128 B logical per request in one coalesced scope (P2 only) — **not** a universal write packet or HBM unit | M (scoped) | measured validation |
| **Store sector / partial-write rule** | **No 32 B-sector fast path observed.** Every tested pattern that leaves holes inside a 256 B span (4 B per 8…256 B, 16 B per 32…256 B, 32 B per 64…256 B, 64 B per 128…256 B, 128 B per 256…512 B) runs at a footprint-equivalent 4.7–9.2 TB/s: time tracks the touched span, not the bytes written (one 4 / 16 / 32 B store per 256 B costs 27.9 / 27.8 / 28.5 ps per store vs ≈ 14 ps per fully written 256 B). Fully covered writes: 16 B/lane 17.6–17.7 TB/s, 32 B/lane 18.8, 64 B/lane 18.0; but 4 B/lane contiguous 8.8 and 128 B/lane contiguous (8 × `b128` per lane) 9.5. Crossing a 32 B boundary (16 B store at offset 8 vs 24) changed nothing (8.77 vs 8.74). Mechanism (read-modify-write vs request granularity) not identified; the GL2→EA byte models remain counter × 32 request-side, not closed to HBM bytes | M (B0, d01-3) + INF reading | § Measured 2026-11-06 on d01-3; [memory-bound](mi450-bottleneck-memory-bound.md) |
| Global atomics, no return (`global_atomic_add_u32` / `_f32 scope:SCOPE_DEV`, ubench 05) | 620–680 G atomic ops/s device-wide (medians; 2.48–2.71 TB/s of 4 B operands) for 64 MiB–1.5 GB buffers; int ≈ float; 1…512 threads per address changes it by < 9%; 1.5 MB buffer: medians 129–140 G ops/s (≈ 3 µs per launch, launch-bound) | M (B0, d01-3) | § Measured 2026-11-06 on d01-3 |

## Launch and dispatch

| Quantity | Value | Grade | Page |
|---|---|---|---|
| `<<<1,1>>>` null kernel, back-to-back, one stream | 2.79 µs per launch (CPU timer; 2.76–2.80), 2.87 µs (event timer) | M (B0, d01-3) | § Measured 2026-11-06 on d01-3 |
| Kernel with one global store | 3.34 µs (CPU), 3.40 µs (event) | M (B0, d01-3) | same |
| `hipGraphLaunch` of 1 / 10 / 100 null kernels | 8.45 / 13.31 / 114.2 µs per graph launch (CPU timer; event 8.43 / 13.15 / 114.2) | M (B0, d01-3) | same |

## Microbenchmark protocol (design; the M rows dated 2026-11-06 ran a subset of it — see the next section)

Measure only under repository rules: gpu-lock held, approved commands, no clock/register/profiling
global-state change without authorization, stepping (A0/B0) and toolchain recorded, binary hash per
kernel, untraced timing separate from counter passes (`mi450-pmc-collect`, `-g` per group).

| Rate | Kernel shape | Report |
|---|---|---|
| Issue rate per pipe | unrolled independent streams per pipe; waves/SIMD swept across 16-VGPR block boundaries | instructions/cycle/SIMD vs waves; compare with the SR repeat table |
| Transcendental | independent vs dependent chains | repeat intervals vs SR 2/8 |
| LDS read / write per WGP | conflict-free `DS_LOAD/STORE_B32…B128`, then 256 B-stride conflicts | B/cycle per pipe and per WGP |
| Global read / write per WGP and per device | read-only, write-only, copy; grid from 1 WGP to all active WGPs | device plateau = achievable HBM |
| Bytes in flight to ~90% of achievable HBM | sweep waves × outstanding loads × width (bounded by `LOADcnt` 63) | bandwidth vs bytes in flight |
| Store sector rule | 4…256 B contiguous writes, aligned and misaligned | effective write GB/s; cross-check the EA write byte models |
| Cache knee | extend the existing pointer-chase cohort with footprints between 128 KiB and 16 MiB | per-hop wait vs footprint on one host/epoch |

Rules for every row: inspect the disassembly first — a synthetic FMA loop has already been folded to
a single instruction once ([A0 errata](mi450-isa-a0-errata.md)); prove the kernel ran; keep raw logs
as evidence with hashes; a measured value replaces an `unknown` row **only for the stepping,
toolchain, host and clock state it was measured on**.

## Measured 2026-11-06 on d01-3

**Scope — every M row dated 2026-11-06 holds only for this.** Host `heliosr-1b114-d01-3`, one
gfx1250 agent (PCI `0001:01:00.0`, device id `0x75c1`, PCI revision `0x00`, VBIOS
`113-M4500001-001`, kfd `fw_version` 2460, amdgpu 7.1.0.31300009, Linux 6.14.0-37). **Stepping
recorded as B0:** kfd `capability` bits 25:22 = **1** (the [A0 errata](mi450-isa-a0-errata.md)
§4.1 test reads 0 as A0), rocminfo `ASIC Revision: 1(0x1)`, and rocminfo prints `gfx1250` both by
default and with `HSA_DISABLE_GFX12_STRICT=0` (no `-strict`). Toolchain `/opt/rocm` →
`/opt/rocm-rc8` 10.2.0, HIP 7.17.26405, AMD clang 24.0.0git (`c7ceccf9a578`), host build with
`hipcc --offload-arch=gfx1250 -O3` (ubench binaries with their upstream flags). HIP reports 256 CUs,
1024 SIMDs (kfd), 8 XCCs, `l2CacheSize` 4 MiB, 432 GiB HBM. Performance level `auto`; no clock,
power, register, firmware or profiling state was touched, and no profiler of any kind ran.

**Concurrency.** Shared node: 7–8 other tenants' containers were up for every run (load average
6.2–8.3, list recorded per run). Every GPU run went through the node's `gpu-lock` (advisory flock;
it serialises only cooperating users), with `timeout 120` inside the lock: 20 locked runs, 318 s
held in total (five 56 s runs are the upstream ubench 02 sweep, mostly host-side init), one 5.4 s
wait. Other tenants' GPU activity outside the lock cannot be excluded.

**Timer and clock.** In-kernel `s_get_shader_cycles_u64` (`clock64()`) and
`s_sendmsg_rtn_b64 MSG_RTN_GET_REALTIME` (`wall_clock64()`, 100 MHz per
`hipDeviceAttributeWallClockRate`), both read by the measuring lane around the timed loop. One wave
gives 2.400 GHz = the nominal maximum, so the cycle counter is read as shader clock (INF); "cycles"
on this page are those counts. Bandwidth, launch and WMMA rows use HIP events or the CPU clock.

**Method per row** (sources and binaries in the evidence pack; disassembly inspected first —
a `v_mul_lo_u32` chain was folded to one multiply and the first chase compiled to SMEM; both fixed
with empty `asm volatile` operand barriers before any run):

| Row | Program | Shape |
|---|---|---|
| HBM / size sweep | `rr_bw size` | 1024 WG × 256 threads, 8 × 16 B loads issued before the first wait, grid-stride over power-of-two buffers 1 MiB–4 GiB; launch moves ≥ 1 GiB; 5 reps of 3–5 launches |
| Cache knee in bandwidth | `rr_bw size readrot` | as above plus a per-step pseudo-random 256-element offset, so a WG does not re-read its own few KiB (plain `read` at ≤ 16 MiB reports ~73 TB/s from re-reads) |
| Bytes in flight | `rr_bw bif` | read-only, 2 GiB, WGs 16…2048 × 256 threads, `b32` × 1/4/16 and `b128` × 1/2/4/8/16 loads per step (verified issued before the first `s_wait_loadcnt`) |
| Store rule | `rr_bw store` / `store2` | 1 GiB footprint, W bytes per lane at stride S and offset O, 2048 WG × 256 threads |
| Latency, knee | `rr_lat ld|dev|lds` | one lane, 65 536 timed hops after a full warm pass (≤ 64 MiB) or 4096 hops; 36 footprints 4 KiB–2 GiB |
| Issue, clock, barrier | `rr_issue` | 32 × CH unrolled ops per iteration; 1 wave, or 1024 WG × 256 threads for the device rows; barrier loop of 10 000 |
| Launch | ubench 01 `kernel_launch.cpp` | N = 2000, warmup 100, 5 process repeats |
| WMMA | ubench 03 `matrix_core_bench.py`, `GFX1250_B0=1` | upstream generator run compile-only by a driver; each instruction binary run once per pass, 5 passes; 256 WG × 128 threads, 320 KB LDS (1 wave per SIMD) |
| Atomics | ubench 05 `atomic_perf.cpp` | upstream default sweep, 5 process repeats |

**WMMA per instruction** (TFLOPS/TOPS, median of 5 [min–max]; implied cycles per instruction per
SIMD = SIMDs × clock × FLOP per instruction ÷ rate, shown for 2.316 and 2.400 GHz because the clock
under WMMA load was not measured):

| Instruction | Rate | Implied cycles | SR repeat |
|---|---|---|---|
| `v_wmma_f32_16x16x4_f32` | 294.8 [294.4–295.4] | 16.5–17.1 | 16 |
| `v_wmma_f32_16x16x32_f16` / `_bf16` / `v_wmma_f16_16x16x32_f16` | 4390 / 4395 / 4339 [4322–4405] | 8.8–9.3 | 8 |
| `v_wmma_f32_16x16x64_{fp8,bf8}_{fp8,bf8}` (4 variants) | 16 150 [16 140–16 150] | 4.8–5.0 | 4 |
| `v_wmma_i32_16x16x64_iu8` | 4602 [4596–4611] | 16.9–17.5 | 16 |
| `v_wmma_scale_f32_16x16x128_f8f6f4` FP4 × FP4 / FP8 × FP8 | 30 690 [30 690–30 700] / 15 690 [15 620–15 770] | 5.1–5.3 / 9.9–10.3 | 4 / 8 |
| `v_wmma_f32_16x16x128_fp8_fp8` / `_bf8_bf8` (B0-only list) | 15 970 / 15 990 [15 970–15 990] | 9.7–10.1 | 8 |
| `v_wmma_scale_f32_32x16x128_f4` (B0-only list) | 33 060 [33 060–33 070] | 9.4–9.7 | — |

**Bandwidth vs buffer size** (TB/s, median of 5; `read` = plain grid-stride, `readrot` = rotating
offset, `copy` counts read + write bytes):

| Buffer | 1–8 MiB | 16 MiB | 32 MiB | 64 MiB | 128 MiB | 256 MiB | 512 MiB | 1 GiB | 2 GiB | 4 GiB |
|---|---|---|---|---|---|---|---|---|---|---|
| read | 73.3–73.5 | 71.2 | 40.2 | 39.3 | 38.3 | 21.3 | 18.8 | 19.0 | 19.2 | 19.6 |
| readrot | 64.3–65.1 | 63.0 | 39.7 | 39.1 | 27.4 | 25.0 | 21.8 | 19.3 | 19.4 | 19.9 |
| write | 13.8–17.0 | 17.5 | 18.6 | 18.6 | 18.6 | 18.6 | 18.6 | 18.2 | 18.9 | 18.9 |
| copy | 23.3–33.4 | 35.1 | 35.2 | 35.0 | 24.3 | 18.1 | 17.6 | 17.5 | 17.8 | 17.8 |

**Latency vs footprint, plain loads** (cycles per hop, median of 5): 4 KiB 101.0 · 8 KiB 104.1 ·
16 KiB 105.2 · 32 KiB 103.1 · 64 KiB 103.0 · 96 KiB 105.3 · 128 KiB 102.9 · **160 KiB 333.1** ·
192 KiB 326.7 · 256 KiB 323.4 · 320 KiB 332.3 · 384 KiB 322.3 · 512 KiB 335.8 · 640 KiB 329.5 ·
768 KiB 324.5 · 1 MiB 336.4 · 1.25 MiB 327.9 · 1.5 MiB 324.8 · 2 MiB 334.3 · 2.5 MiB 323.5 ·
3 MiB 333.4 · 4 MiB 330.5 · 5 MiB 323.6 · 6 MiB 333.6 · 8 MiB 328.5 · 10 MiB 321.6 · 12 MiB 335.5 ·
16 MiB 324.6 · 24 MiB 334.6 · 32 MiB 329.5 · 64 MiB 342.5 · **128 MiB 778.3** · 256 MiB 852.6 ·
512 MiB 852.8 · 1 GiB 860.0 · 2 GiB 852.0. Single reps at 128 MiB, 256 MiB and 1 GiB came in at
348 / 518 / 428 (likely a chain segment overlapping the previous rep's; medians are used). The
`SCOPE_DEV` series is flat 319–347 from 4 KiB, i.e. the 101–105 level is a per-WGP cache hit that
device-scope loads skip (INF); which structure serves the 330-cycle level up to 64 MiB is not
identified by this test.

**Not measured in this pass** (as of this section): LDS bandwidth per WGP and bank-conflict cost;
global bandwidth per WGP (1 WGP → all sweep); issue rate vs waves/SIMD; clock under WMMA or memory
load — all measured the same day in *§ Follow-up 2026-11-06b*, which also lists what is still
unknown. Any A0 counterpart of these rows (this node is B0) remains unmeasured. Translation effects
are folded into the ≥ 256 MiB latencies, not separated.

**Surprises.** Versus `fw-bringup/ubench/README.md` (2026-03-23, a different gfx1250 host whose
stepping and clock that README does not record): launch 2.8 µs vs 11.0 µs, `hipGraph` 1 × null
8.4 µs vs 107 µs, WMMA F16 4.39 vs 2.38–2.43 PFLOPS and FP8 K=64 16.15 vs 7.9–10.5 PFLOPS, ubench 02
read 20.1 vs 4.3–4.6 TB/s. Not a regression or speed-up claim — the hosts are not comparable. 

**Scope decision (2026-11-06, human).** FP32 FMA issue-rate rows are intentionally **not** recorded in this
page: two kernels with the same instruction stream disagreed (2.07 vs 1.10 cycles per FMA) and the cause is
unresolved, so any single number would mislead an estimate. The raw data stay in the private evidence
runs (`_perf_ref/mi450/20261106*`, registered in `evidence/capture-manifests/reference-rates-20261106.md`).
The independent `v_exp_f32` / `v_sqrt_f32` values above come from the same executable and carry that caveat;
the shader-clock row only uses FP32 FMA as its load, not as a rate claim.

**Evidence (private, out of Git).** Raw outputs, per-run context (`out/L*/ctx.txt`: uptime,
container names, lock queue, lock times, binary hashes before/after), sources and binaries:
`_perf_ref/mi450/20261106/` (`MANIFEST.sha256` sha256 `f603930fe3df45e0…`; pack
`ref_rates_20261106.tgz` sha256 `ae32a5a4ec7ec636…`), sources `_perf_ref/mi450/src/`
(`SHA256SUMS`), median/min/max tables `_perf_ref/mi450/summaries_20261106/` (`SHA256SUMS`). Binary sha256 prefixes: `rr_bw` `febd1a1b08d7` (size, bif, store) and
`0d249a58757c` (store2), `rr_lat` `d2f2893d1ef0`, `rr_issue` `4c9ed60973c2`, `rr_devinfo`
`0bb878359bc7`, ubench 01 `ad58ea40c370`, 02 `02eafe0ed4ee`, 05 `65242dedf6cc`.

## Follow-up 2026-11-06b on d01-3 (HBM verification, LDS, per-WGP, issue, clocks)

**Scope — every row citing this section holds only for this.** Same host, agent and B0 stepping as
the previous section (identity re-read: PCI `0001:01:00.0`, 256 CUs, `gfx_target_version` 120500,
kfd `simd_count` 1024), same toolchain (`/opt/rocm-rc8` 10.2.0, `hipcc -std=c++17 -O3
--offload-arch=gfx1250`), 2026-11-06 04:27–04:43 UTC. Shared node: 8–9 other tenants' containers up
for every run (names per run in the evidence), load average 5.4–10.2; every GPU run through
`gpu-lock` with `timeout 120` inside: 17 GPU runs, **38.5 s held in total, 0 s waited**, lock queue
empty before and after each. No profiler of any kind, no rocm-smi, no clock/power/register change.
Performance level `auto`; the shader clock moved by itself (rows above).

**Programs** (disassembly of every code object inspected before running; hot loops counted):

| Program | What | Shape |
|---|---|---|
| `hbmv verify` | read / NT read / write / NT write / copy / NT copy; zero-filled vs random window | 8 and 16 GiB windows of a 32 GiB pool (16 GiB destination), 1024 WG × 256 threads, 8 × `global_load_b128` per lane in one clause before the first wait; 5 reps × 10 launches, each timed three ways |
| `hbmv curve` / `shape` / `pattern` | size curve (same window vs rotating), 11 launch shapes, 6 data patterns | 16 MiB–16 GiB; 128…524 288 WGs; 8 GiB |
| `hbmv wgp`, `wgp2` | per-WG chunked read (each WG its own 32 MiB, ≤ 8 MiB at 1024 WGs) | 1…1024 WGs × 256/512/1024 threads × 4/8/16 loads |
| `rr_p2 issue` | explicit-asm loops on named VGPRs (v24–v63 clobbered, 64 VGPRs/wave), 64 (or 63/256/1024) ops per body | one WG of 32…1024 threads (= 1…8 waves/SIMD on one WGP), or 256/512 WGs × 1024 |
| `rr_p2 lds` | `ds_load/store_b32/b64/b128`, lane address = lane × stride, 16 per `s_wait_dscnt` | one WGP × 1024 or 32 threads; 256 WGs × 1024 |

Timers: hipEvents around N back-to-back launches; host `steady_clock` around one `hipGraphLaunch`
of the same N launches + `hipStreamSynchronize`; in-kernel `REALTIME` (100 MHz) read by thread 0 of
every WG at start and after a final barrier, launch time = max(end) − min(start). Shader clock =
Δ`s_get_shader_cycles_u64` ÷ Δ`REALTIME` per WG/wave. Placement within one WGP read from
`s_getreg_b32 hwreg(HW_REG_WAVE_HW_ID1)` (SIMD id; device-wide placement is not decodable from it —
no XCC field — so device-wide rates use event time ÷ 1024 SIMDs).

**Verdict on the 2026-11-06 HBM numbers: CONFIRMED** (within 4%, refined for data content).

| Check | Evidence (GB/s, median [min–max], 5 reps × 10 launches unless noted) |
|---|---|
| (a) three timers, 8 GiB random read | events 19 393 [19 343–19 412] · graph wall clock 19 364 [19 334–19 384] · in-kernel 19 488 [19 371–19 577]; largest per-rep disagreement between timers 1.4% over all verify runs (8 / 16 GiB, both visibility settings) |
| (b) byte count | 50/50 per-launch checksums equal to the host sums for every job; write / NT write / copy / NT copy destinations read back equal (8 and 16 GiB); each 16 B element touched once per launch, rotating windows (≥ 2 per pool) so no window is re-read by the next launch |
| (b) size curve, in-kernel (same window / rotating) | 16 MiB 10 107 / 6 933 · 64 MiB 21 509 / 12 955 · 128 MiB **25 253** / 15 287 · 256 MiB 18 211 / 17 152 · 512 MiB 18 355 / 18 345 · 1 GiB 19 052 / 18 988 · 4 GiB 19 384 / 19 362 · 8 GiB 19 563 / 19 684 · 16 GiB 19 310 / 18 447 (clock 0.97 GHz at that point). Re-reading one window inflates ≤ 128 MiB (cache); rotation removes it; flat from ≥ 1 GiB. Below 1 GiB event and graph rates include the gaps between short launches (up to 142% from in-kernel), so only in-kernel values are quoted there |
| (b) NT vs default | read 19 471 vs 19 393 (8 GiB), 19 779 vs 19 479 (16 GiB); write 19 076 vs 18 966; copy 17 486 vs 17 607 |
| (b) data content (8 GiB, one window, default / NT) | random 19 345 [19 288–19 398] n=10 / 19 669 · zero 20 050 / 20 344 · ones 20 089 / 20 288 · 0x55/0xAA 19 835 / 20 153 · sequential index 19 934 / 20 187 · ub02-style floats 19 422 / 19 857 |
| (c) write, copy | write 18 966 [18 926–18 977], copy 17 607 [17 505–17 697] (read + write bytes); 16 GiB: 18 991, 17 516 |
| (d) devices seen | `hipGetDeviceCount` = 1; with `HIP_VISIBLE_DEVICES=0 ROCR_VISIBLE_DEVICES=0`: read 19 386, write 18 961, copy 17 616 (same as unset) |
| (d) launch shape (8 GiB, random) | WG × threads × loads: 128 × 256 × 8 → 6 102 · 256 × 256 × 8 → 11 783 · 512 × 256 × 8 → 19 011 · **1024 × 256 × 8 → 19 619** · 2048 × 256 × 8 → 18 208 · 4096 × 256 × 4 → 18 915 · 16 384 × 256 × 2 → 16 808 · 256 × 1024 × 8 → 19 068 · 1024 × 1024 × 4 → 19 050 · 1024 × 256 × 1 → 8 659 · 524 288 × 256 × 4 (one pass, no grid-stride) → 13 007; none above 19.7 TB/s |

Revised wording, not value: the achievable read rate is **19.4 TB/s for random data** (8 GiB,
default loads; 19.5–19.8 at 16 GiB / non-temporal), the earlier 19.6 TB/s (zero-filled) and
ubench 02's 20.1 TB/s sit inside the measured data-content range (19.3–20.4). A HBM nameplate is
still absent from the corpus.

**Still unknown after this pass** (and why): HBM bytes at the controller (needs counters; the
authorisation excluded profilers), so read-modify-write or compression mechanisms behind the
data-content effect are not identified; FP32 FMA issue rates (deliberately not recorded here, see § Scope decision); device-wide
per-SIMD wave placement (HW_ID1 has no XCC field); issue rates above 8 waves/SIMD on one WGP (one
WG holds at most 32 waves; 16/SIMD only device-wide); WMMA shapes other than F16 16x16x32 in the
issue sweep and the clock under other WMMA types; LDS atomics, `ds_load_b96`, and
transpose/`ds_*_tr` loads; per-WGP write bandwidth; what governs the shader-clock drift; any A0
counterpart.

**Evidence (private, out of Git).** `_perf_ref/mi450/20261106b/`: `RUNLOG.md` (every locked run:
command, binary, load, lock wait/held, incidents), `ref_rates_20261106b/` (remote tree: `src/`,
`bin/` incl. `*.dis` disassembly and kept older binaries, `out/<tag>/` raw CSVs + `ctx.txt` with
containers, uptime, lock queue, binary hashes before and after), `summaries/` (median [min–max]
tables), `MANIFEST.sha256` (sha256 `7bb85efe3312249c…`), pack `ref_rates_20261106b.tgz` (sha256
`7333fc1ee9910ce7…`); remote copy `/home/blyu/ref_rates_20261106b/`. Binary sha256 prefixes:
`hbmv` `dbdef0904cfe` (verify, curve), `ed6ae180ce90` (shape, pattern, wgp), `14c580dec4ab` (wgp2);
`rr_p2` `99ccc217a45e` (issue, lds), `90db88f3f63b` (s_delay_alu / SGPR), `5ea656a5e168` (loop
length + the earlier `rr_issue` A/B), `ab61e6ed89b7` (replica), `5cee36d1281e` (alignment / data).

## Follow-up 2026-11-06c on d01-3 (LDS segments; TDM / async vs LDS port contention)

**Scope — every row citing this section holds only for this.** Same host, agent and B0 stepping
(kfd node: gfx_target_version 120500, device_id 0x75c1, simd_count 1024, capability bits 25:22 = 1,
`lds_size_in_kb` 320), same toolchain (`/opt/rocm-rc8` 10.2.0, AMD clang `c7ceccf9a578`,
`hipcc -std=c++17 -O3 --offload-arch=gfx1250`), 2026-11-06 08:03–08:12 UTC. Grade **M**. Shared node:
7 other tenants' containers up for every run, load average 5.7–21.8 (other tenants); every GPU run
through `gpu-lock` with `timeout 120` inside: 9 runs, **3.4 s held, 0 s waited**, lock queue empty
before and after each. No profiler of any kind, no rocm-smi, no clock/power/register change; the
`lds_segment_conflict` counter was therefore not read — everything below is timing. Per-WGP rates use
one workgroup per WGP holding a 320 KB dynamic LDS allocation (dynamic offset 0 = start of the
allocation); B/clk = bytes ÷ Δ`s_get_shader_cycles_u64` of the slowest wave of the role; device-wide
rates use 256 such WGs. Median of 5 reps, ranges in the evidence.

**Method.** `seg.exe`: explicit-asm loops of 64 `ds_load/store_b32/b64/b128` per body (16 per
`s_wait_dscnt 0`, instruction offsets k·256 B = bank-neutral), per-lane address
`base + goff[group] + (lane % k)·kstride + (lane / k)·lstride`, wave groups chosen from the SIMD id
in `HW_ID1[9:8]` (4 × 8 waves verified per run). `tdm.exe`: waves 0…P−1 issue
`tensor_load_to_lds` (or 16 × `global_load_async_to_lds_b128` per 8 KB batch) into a ring of LDS
slots with `s_wait_tensorcnt DEPTH−1` before each issue (DEPTH ≤ 3 = the per-wave XACK limit); the
other waves run the `ds_*` loops; every wave runs for 10⁶ shader cycles after a common barrier, so
both sides overlap by construction and each side's rate is measured over its own window. The D#
(groups 0/1, 2-D tile, 4 B elements, `workgroup_mask` 0, no padding, `global_addr` = tile start,
tensor dims = tile dims) follows SPG §4.10.4 Tables 79/80, which agree bit-for-bit with the installed
`ck_tile/core/arch/amd_tdm_descriptor.hpp`; the compiler's `__builtin_amdgcn_tensor_load_to_lds`
emitted the two-group form. A one-wave sanity run (1, 8, 8 KB at LDS 200 KB, 16 KB tiles + one async
batch) matched the source exactly and left the rest of LDS untouched before any timed run; after every
timed rep all rings were copied out and compared word-by-word with the tile the last issue into each
slot must have delivered (0 mismatches in every reported row). Disassembly of every kernel inspected
first (64 DS ops per body; TDM loop = `s_wait_tensorcnt` + `tensor_load_to_lds` × 4 per time check,
descriptor group 1 loop-invariant in SGPRs). Source of the TDM / async copies: a 64–128 KB per-WG
region re-read in a loop (L2-resident; 16–32 MiB for 256 WGs) — so these are **L2→LDS** rates, not HBM.

**Controlled:** tile size (2–32 KB), row width (64 B–1 KB, 256 B-aligned global addresses, i.e. the
SPG direct-copy conditions hold for ≥ 128 B rows), pipeline depth 1–3 per wave and 1–4 producer waves
(within 3 per wave / 6 per SIMD: every recorded placement had at most one producer per SIMD), destination
segment, reader/writer wave count (1, 2, 4, 7 per SIMD), reader segment, source footprint (64 vs
256 KB: same rate). **Not controlled:** wave-to-SIMD placement (hardware choice; recorded per rep and
used to explain the bimodal rows below), global-path effects at HBM scale, clock (2.40 GHz on one
WGP, 2.04–2.22 GHz device-wide, not touched), other tenants outside the lock.

**Segment verdict: a segment effect exists.** Geometry, parallelism and cost model are in the LDS rows
above. In short: 64 KB contiguous windows of the allocation are the segments; the two SIMD-parity
groups of a WGP can be served in the same clock only on different segments, so the conflict-free WGP
peak is ≈ 512 B/clk (b128), not 256, and a conflicted pattern overlaps 2× across segments.

**TDM vs LDS contention, one WGP** (TDM: 8 KB tiles, depth 3, ring in segment S = [0, 64 KB); readers
/ writers: conflict-free, 16 B per lane unless b32; "same" = workers in S, "other" = workers in
[128 KB, 192 KB); B/clk per WGP, worker waves = 4 / 8 / 16 / 28; TDM alone 41.8 (1 stream) / 83.7
(2 streams)):

| Workers | No TDM | 1 TDM, same seg: workers / TDM | 1 TDM, other seg | 2 TDM, same seg | 2 TDM, other seg |
|---|---|---|---|---|---|
| `ds_load_b128` | 239.1 / 255.9 / 255.9 / 256.0 | 245.1 / 255.9 / 255.9 / 256.0 — TDM 39.1 / 33.1 / 32.3 / 32.6 | 246.9 / 255.9 / 255.9 / 256.0 — TDM 39.9 / 33.2 / 32.5 / 32.4 | 240.5 / 255.9 / 255.9 / 256.0 — TDM 80.1 / 66.6 / 65.5 / 64.9 | 240.8 / 255.9 / 255.9 / 256.0 — TDM 79.9 / 66.4 / 65.7 / 65.5 |
| `ds_load_b32` | 84.9 / 128.0 / 128.0 / 128.0 | 89.0 / 127.9 / 128.0 / 128.0 — TDM 41.2 / 39.8 / 37.8 / 38.3 | 89.3 / 128.0 / 128.0 / 128.0 — TDM 41.5 / 39.3 / 38.0 / 37.6 | 88.0 / 127.8 / 127.9 / 127.9 — TDM 83.4 / 78.6 / 75.1 / 75.5 | 87.9 / 127.8 / 127.9 / 127.9 — TDM 84.0 / 79.1 / 75.4 / 76.0 |
| `ds_store_b128` | 244.5 / 255.9 / 240.9 / 240.4 | **208.1 / 219.6 / 213.5 / 212.9** — TDM 37.5 / 34.9 / 33.8 / 33.9 | 241.7 / 251.7 / 239.6 / 238.8 — TDM 38.4 / 35.3 / 34.9 / 34.4 | **180.8 / 187.6 / 185.2 / 184.3** — TDM 69.6 / 66.5 / 64.8 / 65.6 | 241.1 / 249.8 / 234.9 / 234.1 — TDM 76.0 / 70.0 / 69.1 / 68.8 |

Readers / writers spread over two segments by SIMD parity (8 / 28 worker waves; TDM in S; workers in
S + T or in two other segments T + U — the two placements gave the same numbers):

| Workers | No TDM | 1 TDM: workers / TDM | 2 TDM: workers / TDM | 2 async waves: workers / async |
|---|---|---|---|---|
| `ds_load_b128` | 505.9 / 511.9 | 504.3 / 510.7 — 39.4 / 38.5 | 506.1 / 508.6 — 78.1 / 76.3 | **385.7 / 396.3** — 90.7 / 83.1 |
| `ds_store_b128` | 341.2 / 341.2 | 315.8 / 315.8 — 37.0 / 37.0 | 290.3 / 287.0 — 72.6 / 73.4 | — |

Mixed workers (even SIMD ids `ds_load_b128`, odd SIMD ids `ds_store_b128`): no TDM, one segment
255.9 (8 waves) / 359.2 (28 waves); two segments 423.5 / 426.4. With one TDM stream the result is
bimodal by the producer's SIMD parity (reps split 2:3 / 3:2): producer on an odd (store) SIMD →
workers 220–225 B/clk, TDM 36–37; on an even (load) SIMD → workers 255.9, TDM 28.3–29.0 (8 worker
waves; with 28: 282–285 vs 318–359) — the same whether the workers share the TDM segment or not. Async b128 (2 waves) vs one-segment `ds_store_b128`:
writers 157.8 (same segment) vs 209.6 (other), async 80.0 / 89.5 (alone 100.4). All 256 WGPs, 28
`ds_load_b128` waves + 1 TDM stream: readers 256.0 in every placement, TDM 32.2–32.3 (same as one WGP).

**Reading (INF).** TDM writes and `ds_load` reads do not compete for a segment at these rates; TDM
writes do share (i) a segment's write budget with `ds_store` (writers + TDM ≈ 256 B/clk in one
segment) and (ii) the LDS port of the producer wave's SIMD-parity group; the TDM side's own loss with
busy readers is the same for both segments, so it is not a segment conflict (issue-side or port-side;
not separated). Async loads, unlike TDM, consume reader bandwidth once readers run at the
two-segment peak.

**Correctness observation (benchmark design, recorded because it matters for ring buffers).** With a
ring of 2 slots and depth 3 (ops *i* and *i*+2 of one wave in flight to the same LDS bytes), 256 WGPs
× 4 producers × 16 KB tiles left 7–8% of the words different from the tile of the last issue
(579 904 and 656 832 of 8 388 608, two runs); ring 3 / depth 3 and ring 2 / depth 2 verified 0 bad
words (62.9 M and 41.9 M words); the same ring-2 / depth-3 configs on one WGP verified clean. Do not
rely on issue order for the final contents of LDS bytes targeted by two in-flight TDM ops of the same
wave; wait (`s_wait_tensorcnt`) before reusing a slot — consistent with
[TDM sync](mi400-tdm-sync.md) step 5 and the SPG note that async LDS writes may land out of order.
No hang, no driver message; the failed config's rates are not used.

**Still unknown after this pass** (and why): the physical segment of an allocation that does not
start at a 64 KB boundary (several small WGs per WGP — the base is not observable from the shader);
whether the SIMD-parity groups are literally the two LDS pipes (inferred here; **measured in § Follow-up
2026-11-06d: they are**); the
`lds_segment_conflict` / bank-conflict counter values (no profiler allowed); TDM from HBM-resident
sources, `tensor_store_from_lds`, padding, iterate, gather and cluster (`workgroup_mask` ≠ 0) modes;
the read+write same-segment model (255.9 vs 359.2 B/clk at 2 vs 7 waves per SIMD is not explained);
`ds_load_b96`, LDS atomics and transpose loads; the per-WGP TDM ceiling above 4 producer waves; any
A0 counterpart.

**Evidence (private, out of Git).** `_perf_ref/mi450/20261106c/`: `RUNLOG.md` (commands, binaries,
lock wait/held, loads, incidents), `ref_rates_20261106c/` (remote tree: `src/` incl. configs and
generators, `bin/` with `.s`, `.dis`, opcode counts and the kept v1/v2 binaries, `out/<tag>/` raw CSVs
+ `ctx.txt`), `summaries/` (median [min–max] per configuration), `MANIFEST.sha256` (sha256
`fa5559de440f341b…`, 130 files), pack `ref_rates_20261106c.tgz` (sha256 `71d92ca79d81826b…`);
remote copy `/home/blyu/ref_rates_20261106c/`. Binary sha256 prefixes: `seg` `6521b025f394`
(A1–A4), `tdm` `0e54bf2c8fec` (T0–T2), `afa7103ba8d0` (T3, + split workers), `b653605ff673` (T4,
+ mixed workers).

## Follow-up 2026-11-06d on d01-3 (the two LDS pipes separated from the segments)

**Question.** Did the 2026-11-06c segment / TDM contention measurements account for the two LDS (VMEM)
pipes per WGP? **Partly.** Run c grouped waves by the `HW_ID1` SIMD id and found that the parity
grouping {0,2}|{1,3} doubles the rate on two segments while {0,1}|{2,3} does not, and it *inferred*
that the parity groups are the pipes. It never ran one pipe alone, so it could not tell a per-pipe
width limit from a per-segment limit (for loads both are 256 B/clk), and its TDM / async contention
runs pinned neither producers nor workers to a pipe (placement was recorded and explained the bimodal
rows afterwards). This follow-up pins every wave and separates the two.

**Scope — every row citing this section holds only for this.** Same host, agent, B0 stepping,
toolchain and kfd identity as run c (capability bits 25:22 = 1, `/opt/rocm-rc8` 10.2.0, clang
`c7ceccf9a578`, `-O3 --offload-arch=gfx1250`), 2026-11-06 12:29–12:46 UTC. Grade **M**. Shared node
(10 other tenants' containers, load 6.5–12.8); every GPU run through `gpu-lock` with `timeout 120`
inside: 7 runs, **8.5 s held, 476.8 s waited** (max 385.7 s behind another tenant's job). No profiler,
no rocm-smi, no clock/power/register change — timing only; the pipe0/pipe1 and segment counters were
not read. Shader clock 2.40 GHz on one WGP (event time of 10⁶-cycle loops 0.422–0.426 ms).

**Method.** One 1024-thread workgroup (32 waves; the hardware put 8 on each SIMD in every rep and block,
checked) per WGP with the whole 320 KB as dynamic LDS. Each wave reads its SIMD id from `HW_ID1[9:8]`
and takes a rank on that SIMD with an LDS atomic before the timed region; only waves with rank <
W[simd] run (`pin.exe`), or ranks are mapped to TDM / async producers, `ds_*` workers and idle waves
(`tdmp.exe`). Idle waves issue nothing (they end, or wait at the final barrier). Loops, offsets,
time-bounded overlap (10⁶ cycles), D# construction and word-by-word ring verification are unchanged
from run c; ring ≥ depth enforced. Segment of a wave = a table indexed by (SIMD id, rank mod 4).
Disassembly of every kernel inspected (64 DS ops per body; active check is a scalar branch; TDM
group 1 loop-invariant in SGPRs). Two complete independent runs (v1, v2) agree within 3% except the
rank-interleaved and 1-wave-per-SIMD layouts (up to ±17%, timing-dependent collisions).

**Controlled:** wave → SIMD placement (pinned and verified), waves per active SIMD (1, 2, 4, 8), number
and assignment of segments (1, 2, 4; per SIMD, per rank, or both), op width (b32/b64/b128 loads and
stores), bank stride, TDM tile (8/16 KB), depth 3, ring 3, producer count (1–8) and SIMD, worker pipe
and segment, workgroup size (always 32 waves; x2 control shows idle waves do not change the TDM rate),
TDM issue-loop codegen (x3 A/B). **Not controlled:** physical pipe numbering (which of TXA0/TXA1 or
ROW0/ROW1 is even), global-path effects beyond L2-resident sources, clock, other tenants outside the lock.

**E1 — one pipe vs two pipes vs segments** (B/clk per WGP, 8 waves per active SIMD, conflict-free;
"own seg" = each pipe's waves in a different 64 KB segment, "2 seg by rank" = every pipe's waves
alternate over two segments):

| Active SIMD ids | layout | `ds_load_b32` | `ds_load_b128` | `ds_store_b32` | `ds_store_b128` |
|---|---|---|---|---|---|
| {0} (one SIMD) | 1, 2 or 4 segments | 127.2 | 256.0–256.1 | 85.3 | 170.7 |
| {0,2} or {1,3} (one pipe) | 1, 2 (per SIMD or rank) or 4 segments | **128.0** | **256.1–256.2** | **85.4** | **170.9–171.0** |
| {0,1} (both pipes) | 1 segment | 128.0 | 256.1 | 124.7 | 253.0 |
| {0,1} | own seg per pipe | **255.2** | **512.1** | **170.7** | **341.4** |
| {0,1} | 2 seg by rank / 4 seg by rank | 172.4 / 205.4 | 332.6 / 406.9 | 167.3 / 170.6 | 319.6 / 338.2 |
| {2,3}, {0,3}, {1,2} | own seg per pipe | 253.1–254.4 | 512.0–512.1 | 170.7 | 341.5 |
| {0,1,2,3} | 1 seg / by parity / by pair ({0,1} vs {2,3}) | 128.1 / 256.1 / 252.2 | 256.3 / **512.3** / 454.4 | 118.1 / 170.8 / 164.7 | 240.4 / 341.9 / 312.1 |

All cells median of 5 with ranges ≤ 0.6% except the by-rank and by-pair layouts (≤ 2.2%); 1/2/4
waves per SIMD and b64 / st64 in `summaries/e1_pivot_v2.md`. Same per-WGP values with all 256 WGPs
pinned (b128 one pipe 256.3, both pipes on own segments 512.2; st128 171.1 / 341.6).

**E2 — bank conflicts per pipe.** One pipe active: cycles per wave-instruction = max 4-byte accesses
per bank (b32 1…32, b128 2…32), the same in one or two segments; a 32-way pattern whose lanes are
split over two segments stays at 32 cycles. Both pipes: halved (b32 stride 256: 16; b128 stride 16:
1.0; st32 stride 4: 0.75) only when each pipe has its own segment; in one segment unchanged (32 / 2).

**E3 — imbalance.** 16 waves on one pipe vs 4 per SIMD: b128 256.1 vs 512.0 (−50%) on two
segments, no loss in one segment; st128 170.9 vs 341.4 / 241.2 (two / one segment).

**E4 — TDM / async producers pinned** (tables in `summaries/e4_tables_v2.md`): see the two pinned
rows in the LDS table above. In short, a TDM or async producer costs bandwidth **on its own pipe**
(SIMD-id parity of the producer wave), never on the other pipe; the segment matters only for
`ds_store` writers on the other pipe that write the TDM's segment (−14%). TDM barely slows loads
(−0.6%) but itself slows by ~20% next to a busy same-pipe reader; async b128 takes ~35% of its
pipe's load and ~39% of its store bandwidth at 2 waves.

**E5 — verdict: pipe = SIMD-id parity.** SIMD ids 0 and 2 together never exceed one SIMD's 256
B/clk (b128), whatever the segments; 1 and 3 likewise; every one of the four cross-parity pairs
reaches 512 when the two SIMDs work in different segments. A TDM / async producer on SIMD p
interferes only with workers on SIMDs of the same parity, for p = 0, 1, 2, 3. So the {0,2} | {1,3}
grouping is the pipe boundary, consistent with SPG `SIMD_ID[0]` = "CU within WGP" if the pipe is per
CU; the Perfmon P7 drawing "SIMD0+SIMD1 → TXA0, SIMD2+SIMD3 → TXA1" must therefore number SIMDs
differently from `HW_ID1` (or the drawing is schematic). **Still inferred:** the physical identity
(which of TXA0/TXA1, ROW0/ROW1, pipe0/pipe1 counters is the even pipe), whether the pipe is literally
the CU, and the P7 numbering — none is observable from timing.

**Corrections to earlier rows (kept above as observations):** the 2× segment gain is two pipes; the
one-segment load rate is also the one-pipe rate; store two-segment values are 2 × the per-pipe store
cap; run c's TDM per-stream rate is codegen-specific (41.8 vs 61.1 B/clk for 8 KB); run c's TDM /
async contention mixes pipe and segment effects (separated above).

**Still unknown after this pass** (and why): the counter-side view (`lds_bank_conflict_pipe0/1`,
`lds_secondary_port_stall`, `lds_segment_conflict` — no profiler allowed), so the physical pipe
numbering; why the TDM codegen variant changes the per-stream rate; why half-loaded readers on both
pipes in one segment cut TDM by 35% while a fully loaded same-pipe reader set cuts it by 20%; whether
the async one-pipe deficit is the per-pipe 64-request direct-copy credit or queueing; mixed
`ds_load`+`ds_store` per pipe; b96, atomics, transpose loads; A0.

**Evidence (private, out of Git).** `_perf_ref/mi450/20261106d/`: `RUNLOG.md` (commands, binaries,
lock wait/held, containers, loads, incidents), `ref_rates_20261106d/` (remote tree: `src/` incl.
generators and configs, `bin/` with `.s`, `.dis`, opcode counts for v1, v2 and the codegen variant,
`out/<tag>/` raw CSVs + `ctx.txt`), `summaries/` (median [min–max]), `MANIFEST.sha256`, pack
`ref_rates_20261106d.tgz` (sha256 `763234838b32cf68…`); remote copy `/home/blyu/ref_rates_20261106d/`.
Binary sha256 prefixes: `pin` v1 `de8bc0996575`, v2 `8a99b91182b6`; `tdmp` v1 `f84e61a108f5`, v2
`8f07a0e11ca1`, codegen variant `tdmp_vd` `18a79ad3960a`; control = run-c `tdm` `b653605ff673`.
