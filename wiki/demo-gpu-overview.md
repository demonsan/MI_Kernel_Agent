---
{
  "id": "demo-gpu-overview",
  "title": "GPU Architecture Overview (DEMO)",
  "type": "hardware",
  "classification": "public",
  "confidence": "source-reported",
  "tags": ["gpu", "architecture", "overview", "compute-units"],
  "ip_blocks": ["DEMO-IP"],
  "sources": ["demo-ref-card"],
  "related": ["demo-memory-hierarchy", "demo-compute-unit", "demo-pmc-basics"]
}
---

# GPU Architecture Overview (DEMO)

**This is synthetic demo content.** All IP block names, capacities, and
specifics are fabricated for demonstration. No real hardware details
are included.

## High-Level Organization

A GPU is organized as a hierarchy of compute units (CUs) sharing
on-chip resources:

- **Shader Engine (SE)**: Top-level partition with dedicated rasterizer
  and geometry pipeline. Multiple SEs per GPU.
- **Shader Array (SA)**: Within each SE, groups of CUs sharing a
  local L1 cache and scalar L1.
- **Compute Unit (CU)**: The fundamental programmable unit containing
  SIMD units, scalar unit, register files, and local data share.

## Memory Hierarchy (Conceptual)

| Level | Typical Size | Latency | Shared By |
|-------|-------------|---------|-----------|
| VGPR | 256-512 KB/CU | ~0 cycles | Single wave |
| LDS | 64-128 KB/CU | ~0-4 cycles | CU workgroups |
| L1 | 16-32 KB/CU | ~50 cycles | CU |
| L2 | 1-8 MB | ~200 cycles | All CUs |
| HBM | 16-128 GB | ~500 cycles | GPU |

*Note: All numbers are illustrative DEMO values only. No real MI-series
capacities are represented.*

## Key Terminology

- **Wavefront/Warp**: A group of threads (typically 32 or 64) executing
  in lockstep on a SIMD unit.
- **Workgroup/Thread Block**: A group of wavefronts sharing LDS.
- **Occupancy**: The ratio of active wavefronts to the maximum supported
  by the hardware. Limited by VGPR usage, LDS usage, and hardware
  wavefront slots.

## References

- demo-ref-card: Synthetic reference card for DEMO-IP