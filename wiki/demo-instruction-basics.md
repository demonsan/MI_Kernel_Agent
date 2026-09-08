---
{
  "id": "demo-instruction-basics",
  "title": "GPU Instruction Set Basics (DEMO)",
  "type": "instruction",
  "classification": "public",
  "confidence": "source-reported",
  "tags": ["isa", "instructions", "valu", "salu", "memory"],
  "ip_blocks": ["DEMO-IP"],
  "sources": ["demo-ref-card"],
  "related": ["demo-compute-unit", "demo-divergence-patterns"]
}
---

# GPU Instruction Set Basics (DEMO)

**Synthetic demo content.** No real ISA encodings or latencies.

## Instruction Categories

### Vector ALU (VALU) Instructions
- Operate on per-lane vector registers (VGPRs)
- Examples: `v_add`, `v_mul`, `v_fma`, `v_cmp`
- Most arithmetic belongs here
- Throughput: typically 1 per SIMD per cycle per basic op

### Scalar ALU (SALU) Instructions
- Operate on scalar registers (SGPRs), shared across lanes
- Examples: `s_add`, `s_branch`, `s_load`
- Used for addressing, loop counters, control flow
- Throughput: 1 per CU per cycle

### Vector Memory Instructions
- Global memory loads/stores (coalesced across lanes)
- Buffer and image operations
- Latency: 100s of cycles (cached) to 1000s (HBM)

### LDS Instructions
- Shared memory load/store within a workgroup
- Low latency (~0-4 cycles without bank conflicts)
- Bank conflict serialization may increase latency

### Data Share Instructions
- Inter-workgroup communication primitives
- Atomics, barriers, fences

## Instruction Throughput Model (Conceptual)

Understanding instruction throughput is critical for kernel
optimization:

- **Issue Rate**: How many instructions of each type issue per cycle
- **Latency**: How many cycles until result is available
- **Throughput = Issue Rate / Latency** for sustained workloads

When latency exceeds issue rate, wavefront occupancy hides the gap.

## Key Resources

- **VGPR file**: Limited number of registers per wavefront
- **SGPR file**: Limited number of scalar registers
- **LDS**: Per-CU pool, partitioned among workgroups
- **Instruction cache**: I-cache capacity and associativity

## References

- demo-ref-card: Synthetic reference card for DEMO-IP