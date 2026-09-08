---
{
  "id": "demo-compute-unit",
  "title": "Compute Unit Architecture (DEMO)",
  "type": "hardware",
  "classification": "public",
  "confidence": "source-reported",
  "tags": ["CU", "SIMD", "wavefront", "scheduler", "compute"],
  "ip_blocks": ["DEMO-IP"],
  "sources": ["demo-ref-card"],
  "related": ["demo-gpu-overview", "demo-memory-hierarchy", "demo-instruction-basics"]
}
---

# Compute Unit Architecture (DEMO)

**Synthetic demo content.** No real hardware specifications.

## CU Components

A Compute Unit (CU) contains:

- **SIMD Units**: Vector ALUs executing wavefront instructions. Typically
  4 SIMD units per CU.
- **Scalar Unit (SALU)**: Handles scalar operations (branches, address
  calculations, uniform values).
- **Vector Register File (VGPR)**: Storage for vector register values
  across all waves assigned to the CU.
- **Scalar Register File (SGPR)**: Storage for scalar register values.
- **Local Data Share (LDS)**: Shared memory for workgroup cooperation.
- **Instruction Buffer**: Holds decoded instructions for wavefronts.
- **Wavefront Scheduler**: Selects ready wavefronts for issue.

## Wavefront Execution Model

A wavefront consists of 32 or 64 threads executing in lockstep on a
SIMD unit. The scheduler cycles through available wavefronts, issuing
one instruction per wavefront per cycle when operands are ready.

### Occupancy Factors

1. **VGPR Limit**: Each CU has a fixed VGPR pool. A kernel using many
   VGPRs per wavefront limits the number of concurrent wavefronts.
2. **LDS Limit**: LDS is partitioned among workgroups. Large LDS
   allocations reduce the number of concurrent workgroups.
3. **Hardware Wavefront Slots**: The CU has a fixed maximum number of
   wavefront slots (typically 32-40).

### Instruction Issue

- One instruction per SIMD per cycle (peak)
- Dependent instructions stall until operands are ready
- Memory instructions have variable latency
- Wavefront switching hides latency: while one wave waits on memory,
  another can issue

## Key Performance Considerations

- **Occupancy**: Higher occupancy helps hide latency but is not always
  optimal. Register spilling to memory is worse than lower occupancy.
- **Divergence**: Branches where not all lanes take the same path
  serialize execution.
- **Bank Conflicts**: LDS bank conflicts serialize access.
- **Instruction Mix**: Balance between compute, memory, and control
  flow instructions.

## References

- demo-ref-card: Synthetic reference card for DEMO-IP