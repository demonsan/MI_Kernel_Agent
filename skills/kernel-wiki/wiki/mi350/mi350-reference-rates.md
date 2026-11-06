---
{
  "id": "mi350-reference-rates",
  "title": "MI350 / gfx950 reference rates for estimates — partition numbers plus one-node measurements (2026-11-06); unmeasured rows unknown",
  "type": "technique",
  "arch": "mi350",
  "classification": "private",
  "confidence": "experimental",
  "tags": [
    "mi350",
    "gfx950",
    "cdna4",
    "method",
    "reference-rates",
    "estimate",
    "bound",
    "bandwidth",
    "throughput",
    "latency",
    "lds",
    "hbm",
    "microbenchmark",
    "bytes-in-flight",
    "cache-knee",
    "measured",
    "issue-rate",
    "transcendental",
    "per-cu-bandwidth",
    "参考速率"
  ],
  "ip_blocks": [
    "CU",
    "SIMD",
    "LDS",
    "TCP",
    "TCC",
    "EA"
  ],
  "sources": [
    "mi350-architecture",
    "cdna4-isa",
    "mi350-perfmon",
    "mi350-rocm-pmc-reference"
  ],
  "related": [
    "mi350-arch-topology",
    "mi350-arch-compute-mfma",
    "mi350-arch-lds",
    "mi350-arch-vector-l1",
    "mi350-arch-l2-paths",
    "mi350-arch-registers-occupancy",
    "mi350-isa-waitcnt-hazards",
    "mi350-pmc-units-normalization",
    "mi350-bottleneck-triage",
    "mi350-bottleneck-pipeline-stalls",
    "mi350-bottleneck-memory-bound",
    "mi350-bottleneck-compute-bound",
    "mi350-bottleneck-register-pressure",
    "mi350-method-estimate-worksheet",
    "mi350-method-wait-vs-contention",
    "common-method-estimate-before-implementing"
  ]
}
---

# MI350 / gfx950 reference rates

> **Provenance and status.** The *list of rates an estimate needs* comes from a method distilled
> from an external review of a public CUDA performance playbook (`common-method-estimate-before-implementing`);
> that list is **NOT validated on our hardware**, and **none of that source's numbers are used**.
> Every number below is either copied from an mi350 page with its page id and evidence grade, or was
> measured on 2026-11-06 on one MI355X (grade **M**, scope in the last section); every other row is
> `unknown — to be measured`. Grades: **SR** = source-reported (vendor document, not measured),
> **M0** = measured in this repo's stage-0 calibration on one MI355X node/toolchain (scope on the
> cited page), **M** = measured 2026-11-06 on `mi355-gpu-53`, one device, ROCm 7.0.2 module, clocks
> not controlled, in two runs on the same device (run a: [Measured 2026-11-06 on mi355-gpu-53](#measured-2026-11-06-on-mi355-gpu-53);
> run b, issue rates / transcendentals / per-CU bandwidth:
> [Measured 2026-11-06, run b](#measured-2026-11-06-run-b-on-mi355-gpu-53)),
> **INF** = inferred arithmetic. Confidence of this page: `experimental`.

**Re-measure when a decision depends on one.** A source-reported value is a design or nameplate
figure; if a design is kept or dropped because of a row, that row must be measured on the target
node first (protocol below), and the measurement cited instead. An **M** value holds for its node,
toolchain and clock state only; it is a single-device, single-session snapshot on a shared machine.

Aliases: reference rates · reference numbers · rate table · peak rates · latency table ·
bytes in flight · cache knee · microbenchmark protocol · 参考速率 · 参考数值 ·
`python scripts/query.py --tag method --arch mi350`

## Configuration and clocks

| Quantity | Value | Grade | Page |
|---|---|---|---|
| Active CUs per package | 256 (8 XCD × 32 active; 36 physical/XCD) — with an in-source topology conflict | SR | [topology](mi350-arch-topology.md) |
| CUs visible to the process | MI355X SPX 256 (CPX fewer — rescale); 256 also reported by HIP/rocminfo on the M node | M0 note, M | [triage](mi350-bottleneck-triage.md) |
| SIMD per CU / lanes / wave | 4 / 16 lanes (4-phase) / Wave64 | SR | topology, [registers/occupancy](mi350-arch-registers-occupancy.md) |
| Wave slots | 8 per SIMD, 32 per CU (capacity, not active waves) | SR | registers/occupancy |
| SCLK | 1700 MHz — a document comparison frequency, **not** a measured or achieved clock | SR | topology |
| Achieved shader clock under load | **2372 MHz** median (2370–2372, n=7): `s_memtime` ÷ `s_memrealtime` (100 MHz reference) over ≈1 s of VALU work on all 256 CUs at 8 waves/SIMD; read-only rocm-smi current SCLK during that run 2342–2400 MHz at 0.6–1.24 kW package power. One wave alone: 2395 MHz (2393–2400). ≈100 ms loads: 2274 MHz (2267–2284). rocprofv3 cross-check `GRBM_GUI_ACTIVE` ÷ 8 XCC ÷ kernel duration ≈ 2.41 GHz on kernels ≥ 0.86 ms (over-reads on short kernels, up to 2.78 GHz at 41 µs). `s_memtime` tracks SCLK (it moves with load); `s_memrealtime` matches the event timer (978 vs 993 ms) | M | this page, last section |

## Issue and compute (per CU per cycle unless stated)

| Quantity | Value | Grade | Page |
|---|---|---|---|
| VALU issue rate per SIMD (wave64, 8 independent chains, 1 workgroup/CU, cycles = `s_memtime`) | at 4 waves/SIMD: `v_fma_f32` 0.406, `v_fmac_f32` 0.427, `v_mul_f32` 0.428, `v_add_u32` 0.426 instr/cycle/SIMD (≈2.4 cycles per wave64 instruction); `v_pk_fma_f32` 0.235, `v_pk_fma_f16` 0.236, `v_fma_f64` 0.236 (≈4.25 cycles). At 1 wave/SIMD: 0.195 (`v_fma_f32`), 0.211 (`v_fmac_f32`). Spread < 0.005 (n=7 repeats × median over 256 CUs) | M (run a) | last sections |
| **VALU issue vs resident waves/SIMD 1 → 8** (run b; residency measured per wave from `HW_ID`; 1, 2, 3, 4, 6, 8 waves on every SIMD) | `v_fma_f32` 0.195, 0.389, 0.388, 0.406, 0.436, **0.452** instr/cycle/SIMD (8 waves: ≈2.2 cycles per wave64 instruction, 231 FLOP/cycle/CU); `v_pk_fma_f32` 0.190, 0.222, 0.230, 0.235, 0.240, **0.242** (248 FLOP/cycle/CU); `v_pk_fma_f16` 0.195, 0.225, 0.232, 0.236, 0.241, **0.243** (249 FLOP/cycle/CU). One wave alone on its CU: 0.174 (`v_fma_f32`), 0.191 (`v_pk_fma_f32`), 0.174 (`v_pk_fma_f16`). **Latency vs throughput regime:** 1, 2, 4 or 8 independent self-dependent chains per wave give identical rates at every residency (spread ≤ 0.13 %, n=7) — a wave issues at most one VALU instruction every ≈5.1–5.3 cycles, so the dependent-issue latency is already hidden inside one wave; the throughput regime needs ≥ 2 waves/SIMD (FP32 FMA) and still gains 11 % from 4 → 8 waves | M (run b) | [run b](#measured-2026-11-06-run-b-on-mi355-gpu-53) |
| **SALU issue rate** (run b; `s_add_u32` or `s_mul_i32`, 64 per loop iteration, 8 independent or 1 dependent SGPR chain — identical) | 0.200 counted SALU instr/cycle per wave alone (one per 5 cycles); per CU 0.400 / 0.800 / 0.880 / 0.903 / 0.915 / 0.928 / **0.935** at 2 / 4 / 8 / 12 / 16 / 24 / 32 waves/CU (spread 0, n=7). The loop adds 4 SALU + 7 `s_nop` per 64 counted: counting the 4 loop SALU the plateau is ≈0.99 SALU/cycle/CU (INF) — about one scalar ALU instruction per cycle per CU, shared by its 4 SIMDs | M (run b) + INF | run b |
| **SMEM issue rate** (run b; `s_load_*` from a 4 KiB scalar-cache-resident buffer, 8 loads then `s_waitcnt lgkmcnt(0)`, all 256 CUs active) | `s_load_dword`: 0.106 instr/cycle for one wave (≈9.4 cycles per load), 0.42 at 4 waves/CU, peak **0.65** at 8 waves/CU, 0.61–0.64 at 12–32 waves/CU (≈2.6 B/cycle/CU); `s_load_dwordx4`: peak 0.62 (≈10 B/cycle/CU); `s_load_dwordx16` (4 per wait): 0.25 instr/cycle/CU at 8–12 waves/CU (16 B/cycle/CU); spread ≤ 0.07 %. Whether the limit is per CU or the shared scalar cache: unknown (not swept with fewer active CUs) | M (run b) | run b |
| **VMEM issue rate** (run b; `global_*` with 8 in flight then `s_waitcnt vmcnt(0)`, loads L1-resident) | `global_load_dword` with one address for all lanes or lane-linear (256 B/instruction): 0.054–0.056 instr/cycle for one wave, plateau **0.234–0.246 instr/cycle/CU** from 8 waves/CU (≈ one per 4.1 cycles; lane-linear = 61–63 B/cycle/CU); `global_load_dwordx4` lane-linear (1 KiB/instruction): **0.0625 instr/cycle/CU = 64 B/cycle/CU** from 2 waves/CU (one wave 0.033); `global_store_dword` lane-linear (own 2 KiB per workgroup): 0.087–0.099 instr/cycle/CU ≈ 25 B/cycle/CU from 4 waves/CU. Spread ≤ 2.9 % (loads), ≤ 7.4 % (stores) | M (run b) | run b |
| Vector FMA FP32 / FP16 / FP64 | 256 / 256 / 128 FLOP/cycle/CU (FP32 note: co-issue) | SR | [compute/MFMA](mi350-arch-compute-mfma.md) |
| Vector FMA achieved | `v_fma_f32` 208, `v_fmac_f32` 219, `v_pk_fma_f32` 240, `v_pk_fma_f16` 242, `v_fma_f64` 121 FLOP/cycle/CU at 4 waves/SIMD — FP32 approaches the SR 256 only with packed `v_pk_fma_f32` (94 %) | M | last section |
| Dependent VALU latency (one chain, 1 wave/CU) | `v_fma_f32` 5.90, `v_pk_fma_f32` 5.13, `v_fma_f64` 5.13, `v_exp_f32`/`v_rcp_f32`/`v_sqrt_f32` 8.88 cycles per dependent instruction (spread < 0.01). Run b: a one-wave stream issues at the same rate with 8 independent chains as with 1 (`v_fma_f32` 5.76 cycles alone on a CU, 5.13 at 1 wave/SIMD; transcendentals 8.75) — these are per-wave issue intervals; a pipeline latency shorter than them is not observable with this method | M | last sections |
| Matrix FP16 / BF16 | 4096 FLOP/cycle/CU — only the new double-K opcodes; older shapes reach about half (INF) | SR + INF | compute/MFMA |
| Matrix F8 / INT8 | 8192 FLOP(IOP)/cycle/CU — same opcode condition; classical fp8_fp8 opcodes reach only half the f8f6f4 peak | SR + M0 | compute/MFMA, [compute-bound](mi350-bottleneck-compute-bound.md) |
| Matrix F6 / F4 | 16384 FLOP/cycle/CU | SR | compute/MFMA |
| DGEMM FP64 | 128 FLOP/cycle/CU | SR | compute/MFMA |
| MFMA achieved (fw-bringup ubench 03, 1 workgroup of 4 waves per CU, all 256 CUs, n=5 medians, TFLOPS) | F16 / BF16 16x16x32 2413 / 2413, 32x32x16 2427 / 2430; I8 16x16x64 4626, 32x32x32 4625; classical fp8_fp8 16x16x32 2418, 32x32x16 2445; scaled f8f6f4 16x16x128 fp8 4802, fp8×fp4 4825, fp6 8396, fp4 8807; 32x32x64 fp8 4826, fp8×fp4 4850, fp6 8659, fp4 8866; F32 16x16x4 156.1, 32x32x2 156.0. Spread within ±1.2 % except fp6/fp4 (up to +2.4 %). Per CU per cycle at ≈2.39 GHz (rocm-smi SCLK in the 100 %-use samples of that run, not per kernel): ≈3944–3971 F16/BF16, ≈7560 I8, ≈7848–7927 scaled fp8, ≈13 700–14 150 fp6, ≈14 390–14 490 fp4, ≈255 F32 | M (+INF per cycle) | last section |
| MFMA execution cycles (examples) | 16x16x32 BF16/F16 = 16; 32x32x16 BF16/F16 = 32; 16x16x128 F8F6F4 = 32 if either operand is F8, else 16 | SR | compute/MFMA |
| Transcendental (F16 and F32 SIN/COS/EXP/RCP/SQRT/RSQ/LOG) | 8 execution cycles — an execution figure, not a measured repeat rate | SR | compute/MFMA |
| Transcendental repeat rate (measured) | `v_exp_f32` / `v_rcp_f32` / `v_sqrt_f32`: 0.122 instr/cycle/SIMD at 4 waves/SIMD = one wave64 instruction per ≈8.2 cycles per SIMD (0.114 at 1 wave/SIMD); dependent 8.88 cycles (run a). **Run b, all 14 of F32 and F16 `v_exp`, `v_rcp`, `v_sqrt`, `v_rsq`, `v_log`, `v_sin`, `v_cos`** (8 independent constant-source ops, n=7, spread 0): identical — 0.1143 instr/cycle/SIMD at 1 wave/SIMD (8.75 cycles), 0.1224 at 4, **0.1237 at 8 waves/SIMD (8.08 cycles per wave64 instruction per SIMD)**; a 1-chain self-dependent stream also 8.75 cycles per op, and 1–8 self-dependent chains of `v_exp_f32`/`v_exp_f16` give the same rate at every residency. No F16 speed-up over F32. F64 transcendentals: unknown — not measured | M | last sections |
| MFMA + VALU co-issue plateau | 16x16 shapes plateau lower than 32x32 (share of BUSY ≈49% vs ≈69%) | M0 | compute-bound |
| One wave per SIMD on VALU | ACTIVE/WAVE 0.66–0.73 — one wave does not saturate a SIMD; M: a dependent `v_fma_f32` chain gives `SQ_ACTIVE_INST_VALU` / `SQ_WAVE_CYCLES` = 0.70 | M0, M | [pipeline-stalls](mi350-bottleneck-pipeline-stalls.md), [wait vs contention](mi350-method-wait-vs-contention.md) |

## LDS

| Quantity | Value | Grade | Page |
|---|---|---|---|
| Capacity / allocation | 160 KB per CU (126 KB conflict in one table); 1280 B blocks | SR | [LDS](mi350-arch-lds.md) |
| Banks | 64 × 4 B | SR | LDS |
| Peak read | 256 B/cycle/CU (128 per SIMD pair) | SR | LDS |
| Peak write, dword×1 / ×2 / ×4 | 64 / 85 / 102 B/cycle/CU (not doubled) | SR | LDS |
| LDS throughput achieved (conflict-free, 16 waves/CU, 8 instr then `s_waitcnt lgkmcnt(0)`) | `ds_read_b128` 247.8, `ds_read_b64` 230.8, `ds_read_b32` 115.4 B/cycle/CU; `ds_write_b32` 62.5, `ds_write_b64` 84.4, `ds_write_b128` 78.0 B/cycle/CU (spread < 1 %, n=7). One wave/CU: 14–55 B/cycle. `ds_write_b128` stays below the SR 102 | M | last section |
| Conflict-free cost per instruction | rd32 2, rd64 2, rd128 4, wr32 2, wr64 4, wr128 8 cycles | design property, human-confirmed in stage-0 | pipeline-stalls |
| Global→LDS (TD→LDS) bus | 128 B | SR | LDS |
| LDS latency | **55.5 cycles** median (55.5–59.5, n=7) = 23.1 ns per dependent `ds_read_b32` + `s_waitcnt lgkmcnt(0)`, one lane, footprint 256 B–32 KiB (no change). Counter view on the same pattern: `lds_latency` = 39.5 vs 58.6 cycles/hop kernel average (reads ≈67 %) | M | last section, [wait vs contention](mi350-method-wait-vs-contention.md) |

## Vector L1, L2, HBM

| Quantity | Value | Grade | Page |
|---|---|---|---|
| vL1D capacity / line | 32 KB / 128 B | SR | [vector L1](mi350-arch-vector-l1.md) |
| Client↔TCP read / write | 64 B/cycle each (per described interface) | SR | vector L1 |
| **Per-CU read from vL1D / from L2** (run b) | one CU's read stream tops out at **64 B/cycle/CU** whether it hits vL1D (16 KiB per CU re-read: 63.9 B/cycle at 8–16 waves, 58.4 at 4 waves × 4 loads) or misses it (64 KiB per CU re-read: 63.2–63.9 B/cycle/CU at 1 and 8 active CUs, 56.0–57.8 at all 256 ≈ 31–34 TB/s aggregate). Counter check (rocprofv3, same kernels): `TCP_TCC_READ_REQ` = 0.50 × `TCP_TOTAL_CACHE_ACCESSES` for the 64 KiB footprint (one L2 request per 128 B line, i.e. every line missed vL1D) and ≈0 for 16 KiB. Matches the SR 64 B/cycle interface; `global_load_dwordx4` issue shows the same 64 B/cycle (issue row above) | M (run b) | run b |
| L2 per XCD / channels / line | 4 MB / 16 / 128 B | SR | [L2 paths](mi350-arch-l2-paths.md) |
| Client→TCC read / write aggregate | 2048 / 1024 B/cycle (16 channels); TCC↔EA 1024 B/cycle each way — no clock domain given, do not convert to TB/s | SR | L2 paths |
| HBM nameplate | 8192 GB/s (table) / 8.0 TB/s (text), 288 GB — nameplate, not achievable | SR | topology |
| **Achievable HBM read / write bandwidth** | read ≈ **7.0 TB/s = 87–88 % of 8.0 TB/s**: ubench 02 (non-temporal loads, 1 workgroup × 1024 lanes per CU) 6953–7042 GB/s median at 0.75–3 GB (n=5, spread ≤ 0.2 %); own non-temporal grid-stride read best 7124 GB/s median (1 GiB, 32 KiB/CU in flight; 6423–7162). Default-policy loads: 6.1–6.4 TB/s. Write ≈ **6.0–6.2 TB/s = 75–78 %**: 16 B stores, 4 waves/CU, 1–4 GiB, 6049–6219 GB/s median (min 5884, max 6365). Copy, read+write bytes counted: 5.4–5.8 TB/s. Buffers ≤ 256 MiB measure higher (7.1–7.4 TB/s at 256 MiB, 10.75 TB/s at 64 MB) because they stay in MALL/L2 — not an HBM figure. Vs size: table in the last section | M | last section; triage asks for `hbm_peak` measured on the box |
| Global load latency (L1 hit / L2 hit / HBM) | one lane, dependent `global_load_dwordx2` + `s_waitcnt vmcnt(0)`, random 128 B lines, `s_memtime` cycles at ≈2.4 GHz: **L1 128.5–132.5** (53.6–55.2 ns, ≤ 24 KiB); **L2 ≈216–222** (≈90–92.5 ns, 40 KiB–4 MiB); **beyond L2, MALL-resident ≈544–553** (≈227–230 ns, 6–256 MiB warmed); **HBM ≈899–905** (≈375–377 ns, never-touched lines in 512 MiB–2 GiB; touching every 4 KiB page first did not change it). Medians of 7 (MALL knee: 3) repeats. The timer's 48-tick empty-region overhead is per run, not per hop | M | last section |
| **Bytes in flight to reach ~90% of achievable HBM** | read stream over 1 GiB, swept waves/CU 1–32 × loads/lane 1–16 × width 4/8/16 B; bytes in flight = CUs × resident waves × 64 × loads × width (issued upper bound). Non-temporal loads: peak 7.12 TB/s at 32 KiB/CU (8 MiB/device); ≥ 90 % (≥ 6.41 TB/s) first at **16 KiB/CU = 4 MiB/device** (6.44–6.55 TB/s). Default loads: peak 6.42 TB/s; ≥ 90 % first at **8 KiB/CU = 2 MiB/device** (5.86 TB/s). More is worse (either load kind): 64 KiB/CU 5.0–6.9 TB/s, ≥ 128 KiB/CU 4.8–6.3 TB/s. Little's law at the non-temporal 90 % point: 4 MiB ÷ 6.5 TB/s ≈ 650 ns effective latency under load (INF; idle chase 375 ns) | M (+INF) | last section |
| **Per-CU HBM read limit vs bytes in flight per CU** (run b; one workgroup per CU, 16 B loads, issued bytes in flight = waves × 64 × loads/lane × 16 B) | one CU alone: 4 KiB → 4.0, 8 KiB → 7.4–7.7, 16 KiB → 12.8–13.9, 32 KiB → 22.6–24.3, 64 KiB → 24.8–25.5, 128 KiB → 25.8 B/cycle/CU (≥ 64 KiB: 59–62 GB/s; median of 7, (max−min)/median ≤ 7.6 %); non-temporal and default loads equal within 2 %; one CU on each of the 8 XCDs gives the same per-CU values (max 26.3). So a CU **cannot pull more than ≈26 B/cycle (≈62 GB/s) from HBM** — 40 % of its 64 B/cycle L2 path — and needs ≥ 32 KiB in flight to get there (Little's law: 32 KiB ÷ 24 B/cycle ≈ 1350 cycles ≈ 560 ns effective, INF) | M (run b) + INF | run b |
| **Device read / write vs number of active CUs** (run b; 1–256 CUs, one workgroup each) | read, non-temporal, 32 KiB/CU in flight: 58 GB/s (1 CU), 452 (8), 904 (16), 1751 (32), 3300 (64), 5899 (128), **7074 [6988–7258] (192)**, 6865 [6544–7174] (256) GB/s — linear (≈24 B/cycle/CU) to 32 CUs, 20 B/cycle/CU at 128, 12.6 at 256: the **HBM limit takes over between 128 and 192 CUs**; default loads 64 KiB/CU: 6205 (192), 6157 (256). Write (16 B stores, 64 KiB/CU in flight): 56.9 B/cycle/CU = 135 GB/s for one CU, linear to 32 CUs (4.2 TB/s), peak 6.17 TB/s at 192 CUs, 4.98 TB/s at 256 — lower than run a's 6.0–6.2 TB/s with 4 waves/CU (over-subscription). Median of 7; (max−min)/median ≤ 9.5 % (largest at 256 CUs and for writes at ≥ 64 CUs) | M (run b) | run b |
| In-flight instruction ceiling per wave | VM_CNT is 6 bit, LGKM_CNT 4 bit (a per-wave counter width, not a bytes figure) | SR | [waitcnt/hazards](mi350-isa-waitcnt-hazards.md) |
| Read request granularity seen at EA | stage-0: `TCC_EA0_RDREQ_32B` never emitted; 128 B requests = lines exactly | M0 | [memory-bound](mi350-bottleneck-memory-bound.md) |
| **Store sector / partial-write rule** | TCC counts traffic in 32 B sectors (a counter unit, SR). M: write time is set by **aligned 64 B blocks**. Patterns that fully cover aligned 64 B blocks cost ∝ bytes written (64 B of every 128 B: 0.150 ms per 1 GiB span vs 0.250 ms dense). Every pattern that leaves an aligned 64 B block partly unwritten (4 B or 16 B per 32 B, a full aligned 32 B sector per 64 B, a misaligned 64 B chunk) costs ≈ 0.49 ms per 1 GiB span = **≈2× writing the whole span densely with the same kernel**, however few bytes it writes (4 B per 32 B writes 1/8 of the bytes). Counters (256 MiB span): partial-sector stores leave TCC as full 64 B EA writes with the same EA request count as dense; a full 32 B sector per 64 B leaves as 32 B EA writes (`TCC_EA0_WRREQ_64B` 0) yet is equally slow; no TCC read-for-fill (`TCC_EA0_RDREQ` ≈ 160). Where the extra time goes (e.g. a memory-side read-modify-write) is not visible in these counters — unknown | SR (unit), M | [units](mi350-pmc-units-normalization.md), last section |
| **Cache knee** (latency vs footprint) | L1 knee between 24 KiB (132 cycles) and 40 KiB (218; 28 KiB 156, 32 KiB 180); L2 knee between 4 MiB (218) and 6 MiB (551); MALL knee between 256 MiB (550) and 384 MiB (897; 288–320 MiB mixed, 620–623 median). Bandwidth-vs-footprint knee: buffers ≤ 256 MiB read 7.1–7.4 TB/s, ≥ 512 MiB 6.1–7.0 TB/s depending on kernel | M | last section |
| Barrier cost | back-to-back `s_barrier`, no other work: 10.5 / 14.5 / 15.1 / 21.1 / 32.0 cycles for 1 / 2 / 4 / 8 / 16 waves per workgroup (1 or 256 workgroups; spread < 0.1 cycle, n=7); a `__syncthreads()` loop (adds `s_waitcnt lgkmcnt(0)` and loop SALU) 40 / 44 / 44 / 56 / 80 | M | last section |
| Launch cost | fw-bringup ubench 01, N=10 000, 5 runs: back-to-back null kernel 1.46 µs per launch (1.44–1.47), one-store kernel 2.34 µs (2.32–2.76); hipGraph launch of a graph of 1 / 10 / 100 null kernels 8.58 / 23.24 / 153.3 µs per graph (8.55–10.70 / 23.13–23.32 / 152.96–154.41) | M | last section |
| Global atomics (`atomicAdd`, fw-bringup ubench 05) | 256 workgroups × 256 lanes, 4 B operands, ≥ 0.5 GB buffers, n=5 medians: int 1541–1590 GB/s of operands ≈ 385–398 G atomics/s for 8–512 lanes per address, 1334–1357 GB/s (≈ 334–339 G/s) with 1 lane per address; float 1251–1289 GB/s ≈ 313–322 G/s, uncontended 1201–1218 GB/s. 1.5 MB buffers are launch-bound (101–705 GB/s) | M | last section |

## Microbenchmark protocol (run 2026-11-06 for the M rows)

Measure only under the repository's rules: GPU lock held, approved commands, no clock/register
changes without authorization, clock state recorded, a frozen binary hash per kernel, untraced
timing passes separate from counter passes.

| Rate | Kernel shape | Report |
|---|---|---|
| Issue rate per pipe (VALU, SALU, VMEM, LDS) | long unrolled independent instruction streams, waves/SIMD swept 1..8 | instructions/cycle/SIMD vs waves |
| Transcendental rate | independent and dependent chains of one transcendental op | repeat interval, dependent interval |
| LDS read / write per CU | conflict-free `ds_read`/`ds_write` at each width; then strided to provoke conflicts | B/cycle/CU per width; cross-check `lds_bank_conflict_rate` |
| Global read / write per CU and per device | streaming copy, read-only, write-only; grid swept from 1 CU to all CUs | B/cycle/CU and GB/s device; the device plateau is `hbm_peak` |
| Bytes in flight for ~90% of achievable HBM | read stream sweeping waves × independent loads × width | bandwidth vs bytes in flight; the knee is the Little's-law input |
| Store sector rule | writes of 4…128 B contiguous per lane-group, aligned and misaligned | effective write GB/s vs bytes written |
| Cache knee | dependent pointer chase over footprints spanning vL1D → L2 → HBM | cycles per hop vs footprint; report the in-kernel timer overhead |

Rules for every row: confirm in the ISA that the loop was not folded or hoisted (instruction count
per iteration matches the design); prove the kernel ran (`rocprofv3 --kernel-trace` symbol, in a
separate pass); report median and spread under the run's protocol; store raw logs as evidence
(hash, location) and cite the artifact here only through the RSI loop. **A measured value replaces
the `unknown` row only for the node, toolchain and clock state it was measured on.**
Run a left SALU/SMEM/VMEM issue rates, VALU above 4 waves/SIMD, the 1 … 256 CU sweep and the
F16/SIN/COS/LOG/RSQ transcendentals open; run b measured them (section below). Still **not measured**:
LDS issue rate vs waves and strided/conflicting LDS widths, F64 transcendentals, co-issue across pipes
(mixed VALU + SALU + VMEM streams), SMEM with fewer active CUs (scalar-cache sharing), branch costs,
store bandwidth per CU from wider/narrower stores, clocks under control.

## Measured 2026-11-06, run b on mi355-gpu-53

**Scope.** Same node, allocation and device as run a: PCI `0000:15:00.0` (HIP/KFD index 3, rocm-smi
`GPU[1]`), `gfx950:sramecc+:xnack-`, 256 CUs; 2026-11-06 04:23–04:32 UTC; module `rocm/7.0.2`, rocprofv3
1.0.0, `hipcc -O3 --offload-arch=gfx950`; clocks/power/determinism **not** controlled (read-only rocm-smi
before/after each run, perf level `auto`). Rates are per `s_memtime` cycle (the shader clock, ≈2.37–2.40 GHz
under load in run a); GB/s from HIP events.

**Shared-machine caveat.** Other sessions had Slurm steps on this node (one of them running thread-trace
profiling without the advisory lock). There is no node-wide GPU lock; runs used the advisory `flock` of
run a and an immediate gate: all 8 GPUs at 0 % use and < 1 GiB VRAM, no KFD process, no profiler process —
satisfied at every gate without waiting. One rocprofv3 session at a time; `ROCR_VISIBLE_DEVICES` limited to
the target from the SALU re-run on (before that the runtime touched the other 7 GPUs at 1 % use).

**Method.** Own HIP benchmarks `rr2` (issue, transcendental, bandwidth modes) and `rr2ctr` (counter
kernels). Every wave records `HW_ID`, `XCC_ID` and its own `s_memtime` start/end; rates are work ÷
(last end − first start) per CU or per SIMD, median over CUs/SIMDs, then median [min–max] over 7 repeats.
Residency is measured, not assumed (waves-per-SIMD histogram printed per point; points whose residency
differed from the configuration are excluded, e.g. `s_load_dwordx16` above 12 waves/CU). Up to 16
waves/CU: one workgroup per CU (96 KiB dynamic LDS); 20–32 waves/CU: two workgroups (72 KiB each).
Loops checked in the ISA (64 asm instructions per iteration; loop overhead 4 SALU + 4 `s_nop` for VALU,
+ 7 `s_nop` for SALU); no spills, no scratch (code-object notes). Sources, binaries (sha256), ISA, raw
outputs, gate logs and `MANIFEST.sha256`: `_perf_ref/mi355/20261106b/` in the workspace (not in Git), see its
`RUNLOG.md` (incl. one invalid first SALU run, discarded).

**VALU, SALU, SMEM, VMEM vs resident waves** (instructions per cycle; median of 7, spread ≤ 0.13 % for VALU,
SALU and SMEM, ≤ 2.9 % VMEM loads, ≤ 7.4 % stores):

| Waves/CU (per SIMD) | `v_fma_f32` /SIMD | `v_pk_fma_f32` /SIMD | `v_pk_fma_f16` /SIMD | transcendental /SIMD | SALU /CU | `s_load_dword` /CU | `global_load_dword` lane-linear /CU | `global_load_dwordx4` /CU |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 (one wave on the CU) | 0.174 | 0.191 | 0.174 | 0.114 | 0.200 | 0.106 | 0.056 | 0.033 |
| 4 (1) | 0.195 | 0.190 | 0.195 | 0.114 | 0.800 | 0.424 | 0.205 | 0.0625 |
| 8 (2) | 0.389 | 0.222 | 0.225 | 0.120 | 0.880 | 0.651 | 0.240 | 0.0625 |
| 12 (3) | 0.388 | 0.230 | 0.232 | 0.122 | 0.903 | 0.618 | 0.238 | 0.0625 |
| 16 (4) | 0.406 | 0.235 | 0.236 | 0.122 | 0.915 | 0.615 | 0.242 | 0.0625 |
| 24 (6) | 0.436 | 0.240 | 0.241 | 0.123 | 0.928 | 0.634 | 0.244 | 0.0625 |
| 32 (8) | 0.452 | 0.242 | 0.243 | 0.124 | 0.935 | 0.639 | 0.246 | 0.0625 |

Transcendental column = `v_exp_f32` and `v_exp_f16` self-dependent chains (all 14 F32/F16 ops measured
equal at 1, 4 and 8 waves/SIMD). The 1/2/4/8-chain variants of every VALU op are equal at every row.

**HBM read per CU vs CUs** (non-temporal 16 B loads, 16 waves × 2 loads = 32 KiB in flight per CU):

| Active CUs | 1 | 2 | 4 | 8 | 16 | 32 | 64 | 128 | 192 | 256 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| GB/s (median of 7) | 58 | 118 | 233 | 452 | 904 | 1751 | 3300 | 5899 | 7074 | 6865 |
| B/cycle per CU | 24.4 | 25.1 | 24.9 | 24.6 | 24.5 | 23.9 | 22.5 | 20.3 | 16.2 | 12.6 |

Workgroups land round-robin on the 8 XCDs (1–8 CUs: one per XCD; recorded per point).

## Measured 2026-11-06 on mi355-gpu-53

**Scope.** Node `mi355-gpu-53` (AAC16, Slurm allocation 9381), one device: HIP index 3 =
PCI `0000:15:00.0` = rocm-smi `GPU[1]`, `gfx950:sramecc+:xnack-`, 256 CUs, rocminfo max clock
2400 MHz, VBIOS `113-M355-01-1K1-030A`, performance level `auto`, power cap 1400 W; 2026-11-06
03:22–03:53 UTC. Toolchain: module `rocm/7.0.2` (HIP 7.0.51831, AMD clang roc-7.0.2, rocprofv3 1.0.0),
`hipcc -O3 --offload-arch=gfx950`. Clocks, power and determinism were **not** controlled — read-only
rocm-smi readouts before/after every run; under load SCLK read 2342–2400 MHz.

**Shared-machine caveat.** The node is shared by other sessions; no node-wide GPU lock exists there.
Runs used an advisory per-node `flock` (coordinates only cooperating sessions) and an immediate idle
gate (target 0 % use, < 1 GiB VRAM, no KFD user). At every gate all 8 GPUs of the node were idle and
other sessions' Slurm steps were on the second node only. One profiler session at a time.

**Sources and evidence.** Own HIP microbenchmarks `rr_lat`, `rr_mem`, `rr_issue`, `rr_ctr`
(sources and sha256 in `_perf_ref/mi355/src` of the workspace, outside this repository) and
fw-bringup ubench 01 / 02 / 03 / 05 built for gfx950. Raw outputs, gate logs, ISA dumps, binaries and a
`MANIFEST.sha256` are in `_perf_ref/mi355/20261106/` (see its `RUNLOG.md`; not copied into Git).
Every loop was checked in the emitted ISA (e.g. 64 `v_pk_fma_f32` per iteration; chase =
`global_load_dwordx2 v[0:1], v[0:1]` + `s_waitcnt vmcnt(0)` ×8). Repeats: 7 per point for the own
benchmarks unless stated, 5 runs for the ubench binaries.

**HBM bandwidth vs buffer size** (GB/s, median of 7; min–max in raw files):

| Buffer | read, default loads, 4 waves/CU | read, non-temporal, 4 waves/CU | ubench 02 read (NT, n=5) | write, 4 waves/CU | copy (r+w), 4 waves/CU |
|---|---:|---:|---:|---:|---:|
| 64 MiB | 6336 | 6002 | 10 750 (63.75 MB) | 5938 | 6875 |
| 256 MiB | 7150 | 6220 | 7442 | 6915 | 5908 |
| 512 MiB | 6157 | 6253 | 7152 | 6172 | 5866 |
| 1 GiB | 6138 | 6335 | 7042 | 6173 | 5701 |
| 2 GiB | 6162 | 6346 | 6990 | 6219 | 5538 |
| 4 GiB | 6070 | 6302 | 6953 (3 GB) | 6049 | 5430 |

The same kernels at 32 waves/CU with 4 × 16 B loads per lane (128 KiB/CU in flight) read only
5.0–5.6 TB/s at ≥ 512 MiB: over-subscription costs bandwidth.

**Latency vs footprint** (`s_memtime` cycles per dependent hop, median; ns from `s_memrealtime`):
4–24 KiB 128.5–132.5 (≈ 54–55 ns) · 28 KiB 156 · 32 KiB 180 · 40 KiB–4 MiB 216–222 (≈ 90–92 ns) ·
6 MiB–256 MiB, fully warmed 544–553 (≈ 227–230 ns) · 288 / 320 MiB 623 / 620 · 384 MiB 897 · 512 MiB
900 · cold lines in 512 MiB, 1 GiB, 2 GiB 901 / 899 / 901 (≈ 375 ns; spread 893–913).

**Store patterns over a 1 GiB span** (ms, median of 7): dense 16 B 0.250 · dense 4 B 0.199 ·
4 B per 32 B 0.488 · 16 B per 32 B 0.487 · 32 B per 64 B 0.491 · 32 B per 64 B at +16 B 0.486 ·
64 B per 128 B 0.150 · 64 B per 128 B at +32 B 0.487 · 128 B per 256 B 0.113 · 256 B per 512 B 0.100 ·
4 / 16 / 32 B per 128 B 0.358 / 0.369 / 0.361.

Counter semantics observed with the same toolchain (wait counters, stall events, unit checks) are
on [wait vs contention](mi350-method-wait-vs-contention.md); the code-object resource command is on
[ISA codegen checklist](mi350-method-isa-codegen-checklist.md).
