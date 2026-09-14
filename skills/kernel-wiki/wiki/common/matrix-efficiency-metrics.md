---
{
  "id": "matrix-efficiency-metrics",
  "title": "Matrix Computation Efficiency Metrics (Compute-Bound Analysis)",
  "type": "technique",
  "arch": "common",
  "classification": "private",
  "confidence": "inferred",
  "tags": [
    "methodology",
    "matrix",
    "wmma",
    "efficiency",
    "compute-bound",
    "mainloop",
    "denominator",
    "anti-pattern",
    "claim-strength",
    "wmma",
    "mfma"
  ],
  "ip_blocks": [
    "SQ",
    "SIMD"
  ],
  "sources": [
    "mi400-sources-registry"
  ],
  "related": [
    "mi400-trace-att-sqtt",
    "mi400-attribution-rules",
    "mi400-event-wmma-cycles",
    "mi400-instruction-throughput",
    "mi400-valu-coexec",
    "mi400-technique-pmc-strategy",
    "mi400-corrections-ledger"
  ]
}
---

# Matrix Computation Efficiency Metrics (Compute-Bound Analysis)

## Metric Hierarchy

Three levels with different denominators:

1. Kernel-level matrix fraction = total_matrix_cycles / kernel_total_cycles —
   includes prologue, epilogue, non-loop work
2. Mainloop (steady-state loop) matrix fraction =
   matrix_cycles_per_iteration / loop_cycle_per_iteration — the primary
   optimization target
3. Per-tile-iteration matrix fraction =
   matrix_cycles_per_tile / tile_iteration_cycles — finest granularity

DO NOT mix denominators. Compute-bound optimization targets mainloop or
tile-iteration metrics.

## Computation

Per-iteration matrix time =
(matrix_instruction_count_per_iteration * base_duration_per_instruction)

Measured iteration period = total_mainloop_cycles / iteration_count

Matrix efficiency = per_iteration_matrix_time / measured_iteration_period

Report DISTRIBUTION (median, percentiles), not just mean. A small number of
anomalous iterations can distort the mean.

## Chain Continuity Principle (General)

- Isolated/singleton matrix instructions contribute disproportionately to
  pipeline idle vs long continuous chains
- Optimization direction: lengthen matrix instruction chains to reduce pipeline
  restart gaps
- This is a compute-bound optimization principle, not a specific kernel finding

## What This Metric IS

- A measure of how continuously the matrix pipeline is fed
- The primary compute-bound optimization target

## What This Metric IS NOT

- A measure of overall GPU utilization (other SIMDs, other waves may be working)
- A measure of memory efficiency (separate analysis needed)
- Valid when denominator is artificially reduced (deleting necessary work) or
  numerator inflated (adding useless matrix instructions)

## Anti-Patterns

- Shrinking denominator by deleting prologue/epilogue: does not actually improve
  throughput
- Adding useless matrix instructions to inflate numerator: wastes power, does
  not improve useful work
- Reporting only the "best iteration": cherry-picking

## Related Pages

- mi400-trace-att-sqtt, mi400-attribution-rules, mi400-event-wmma-cycles,
  mi400-instruction-throughput, mi400-valu-coexec
