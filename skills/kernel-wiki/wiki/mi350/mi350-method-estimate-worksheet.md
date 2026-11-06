---
{
  "id": "mi350-method-estimate-worksheet",
  "title": "MI350 / gfx950 method: estimate worksheet instantiated with this partition's resource list",
  "type": "technique",
  "arch": "mi350",
  "classification": "private",
  "confidence": "experimental",
  "tags": [
    "mi350",
    "gfx950",
    "cdna4",
    "method",
    "estimate",
    "worksheet",
    "bound",
    "latency-bound",
    "throughput-bound",
    "littles-law",
    "roofline",
    "预估"
  ],
  "ip_blocks": [
    "CU",
    "SIMD",
    "LDS",
    "TCP",
    "TCC"
  ],
  "sources": [
    "mi350-architecture",
    "cdna4-isa"
  ],
  "related": [
    "mi350-reference-rates",
    "mi350-method-wait-vs-contention",
    "mi350-method-isa-codegen-checklist",
    "mi350-bottleneck-triage",
    "mi350-bottleneck-tail-effect",
    "mi350-arch-registers-occupancy",
    "common-method-estimate-before-implementing"
  ]
}
---

# MI350 / gfx950: estimate worksheet

> **Provenance and status.** Instantiates the arch-neutral worksheet of
> `common-method-estimate-before-implementing` (a method distilled from an external review,
> **NOT validated on our hardware**) with the gfx950 resource list. Rates are **references to rows
> of [reference rates](mi350-reference-rates.md)**, not copies; a row that is `unknown` there is
> `unknown` here. Confidence `experimental`.

## Residency (needed for the latency/throughput split)

- Waves/SIMD from registers: `min(8, floor(512 / align8(align4(ArchVGPR) + AGPR)))`, SGPR checked
  separately — [register-pressure](mi350-bottleneck-register-pressure.md) (formula-ok, stage-0).
- Workgroups per CU also limited by LDS (160 KB, 1280 B blocks) and barriers —
  [registers/occupancy](mi350-arch-registers-occupancy.md).
- One resident wave of workgroups = CUs visible × workgroups/CU; last-wave fill =
  `wave_quantization` on the [tail-effect](mi350-bottleneck-tail-effect.md) page (its LDS input
  verdict is still open there).

## Resource rows (throughput class)

| Resource `r` | work_r | rate_r (row in reference rates) | Note |
|---|---|---|---|
| Matrix core | FLOP by dtype and opcode family | Matrix rows; halve for older shapes (INF) | per CU × CUs visible × achieved clock ("Achieved shader clock under load" row, M, node-specific) |
| Vector ALU | FLOP / instructions | "VALU issue vs resident waves" row (M; by opcode and waves/SIMD) | the measured rate depends on residency, not on dependency chains inside one wave — use the row for the kernel's waves/SIMD |
| Scalar ALU / SMEM / VMEM issue | instructions | "SALU / SMEM / VMEM issue rate" rows (M) | per CU, measured with all CUs active |
| Transcendental | op count | "Transcendental repeat rate (measured)" row (M; F32 and F16) | the 8 execution cycles of the SR row is not the repeat rate |
| LDS read / write | bytes by width | 256 B/cycle/CU read; 64/85/102 write (SR); "LDS throughput achieved" row (M) | add conflict cost per width |
| vL1D | bytes | 64 B/cycle per client interface (SR); "Per-CU read from vL1D / from L2" row (M) | |
| L2 | bytes | 2048 / 1024 B/cycle aggregate (per XCD) | B/cycle only — clock domain **unknown** |
| HBM | bytes | "Achievable HBM read / write bandwidth" row and "Per-CU HBM read limit" / "Device read / write vs number of active CUs" rows (M) | with few active CUs the per-CU limit, not `hbm_peak`, bounds the time (INF): `T_hbm = max(bytes / hbm_peak, bytes_per_CU / per_CU_limit)` |
| Stores | bytes, sector alignment | "Store sector / partial-write rule" row (M) | |

## Critical-path rows (latency class)

| Item | Value | Status |
|---|---|---|
| Global load latency per level | "Global load latency" row of reference rates | M (one node; pointer chase) |
| LDS latency | "LDS latency" row | M |
| Barrier hop | "Barrier cost" row | M |
| MFMA dependent chain | per producer/consumer Required Waits table | SR, conditional — [waitcnt/hazards](mi350-isa-waitcnt-hazards.md) |
| In-flight ceiling per wave | VM_CNT 6 bit | SR (instructions, not bytes) |

## Worked shape of a gfx950 record (no numbers filled)

```text
arch: mi350 (gfx950)      binary: <sha256>     bucket: <shape incl. padding>
class: <latency|throughput|mixed|unknown>   residency: <waves/SIMD from occ_limit_regs; WG/CU>
T_matrix = FLOP / (CUs × 8192 × f_clk)          # rate row: Matrix F8; f_clk from the achieved-clock row (M) only on that node
T_hbm    = max(bytes / hbm_peak, bytes_per_CU / per_CU_limit)   # rows: achievable HBM, per-CU HBM read limit (M)
T_lds    = bytes_read / (CUs × 256 × f_clk) + bytes_written / (CUs × w(width) × f_clk)
bound_ns = max(...) | null      bound_basis = [mi350-reference-rates rows ...]
unknown_reason = "<rows that are unknown, or M rows from another node/toolchain/clock state>"
```

Where `f_clk` or `hbm_peak` is not measured for the node at hand, per-cycle terms can still be
**compared with each other** (which resource dominates, in cycles) — that ranking is useful for
drop-by-bound between designs on the same node — but `bound_ns` stays null. The M rows of the reference
page hold only for their node, toolchain and clock state.
