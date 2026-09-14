---
{
  "id": "mi400-trace-att-sqtt",
  "title": "Instruction Trace (ATT/SQTT) Semantics for gfx12/MI400",
  "type": "technique",
  "arch": "mi400",
  "classification": "private",
  "confidence": "experimental",
  "tags": [
    "trace",
    "att",
    "sqtt",
    "instruction-trace",
    "latency",
    "stall",
    "hitcount",
    "occupancy",
    "methodology",
    "claim-strength",
    "gfx12",
    "gfx1250"
  ],
  "ip_blocks": [
    "SQ",
    "SIMD",
    "SPI"
  ],
  "sources": [
    "mi400-sources-registry"
  ],
  "related": [
    "mi400-event-wmma-cycles",
    "mi400-event-xdlmacc",
    "mi400-attribution-rules",
    "mi400-instruction-throughput",
    "matrix-efficiency-metrics",
    "mi400-technique-pmc-strategy",
    "mi400-occupancy-resources",
    "mi400-corrections-ledger"
  ]
}
---

# Instruction Trace (ATT/SQTT) Semantics for gfx12/MI400

## Tool and Coverage

- Tool: AMD ATT (SQTT instruction trace), version 3.1.0, gfxip 12
- Coverage: per-SE, per-CU, per-SIMD, per-slot, per-wave — always a subset
- CRITICAL RULE: single-wave or single-slot observations cannot be generalized
  to full GPU utilization without independent occupancy evidence

## Field Semantics

### Latency, Stall, Idle, Hitcount

- Latency = INCLUSIVE of Stall (Latency >= Stall always;
  Latency != active + Stall + Idle)
- Hitcount = execution count (sum of per-wave executions), NOT sampling hit
  count
- Per-execution base duration = (Latency - Stall) / Hitcount
- This is constant per-opcode on gfx12 (verified; recorded)
- Idle semantics uncertain — do not use in primary analysis; treat as
  supplementary only

### Interpreting Stall for Saturated Pipeline Instructions

- For instructions that issue at a fixed cadence (e.g., WMMA at 8 cycles):
  stall > 0 does NOT necessarily mean wasted time
- If the measured matrix-pipe gap before a stall>0 execution is zero, the stall
  is pipeline saturation back-pressure, not recoverable idle
- Only stall cycles preceding executions with measurable matrix-pipe gaps
  represent recoverable idle
- Rule: check the pipeline gap before the instruction, not just the stall field

### What Trace Can and Cannot Answer

- CAN: when each instruction executed, its duration and stall, wave timeline,
  instruction mix, per-wave execution counts
- CANNOT: why a stall occurred (data dependency, resource conflict, barrier,
  etc.) — needs PMC or controlled experiment
- CANNOT: memory subsystem state, cache contents, HBM bandwidth — needs PMC
- CANNOT: occupancy beyond observed waves — needs occupancy trace or PMC

## Common Pitfalls

- Do NOT sum Latency across waves and divide by wall time to get utilization
  (Latency includes stall; waves overlap; scope incomplete)
- Do NOT divide PMC counter values by trace-derived instruction counts across
  different runs
- Do NOT treat stall=0 as "no bottleneck" — it only means no SQ-level issue
  stall; pipeline may still be busy

## Related Pages

- mi400-event-wmma-cycles, mi400-event-xdlmacc, mi400-attribution-rules,
  mi400-instruction-throughput, mi400-matrix-efficiency-metrics,
  mi400-technique-pmc-strategy, mi400-occupancy-resources,
  mi400-corrections-ledger
