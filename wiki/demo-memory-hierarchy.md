---
{
  "id": "demo-memory-hierarchy",
  "title": "Memory Hierarchy (DEMO)",
  "type": "hardware",
  "classification": "public",
  "confidence": "source-reported",
  "tags": ["memory", "cache", "L1", "L2", "HBM", "LDS"],
  "ip_blocks": ["DEMO-IP"],
  "sources": ["demo-ref-card"],
  "related": ["demo-gpu-overview", "demo-compute-unit", "demo-l1-cache"]
}
---

# Memory Hierarchy (DEMO)

**Synthetic demo content.** No real hardware specifications.

## Memory Spaces

### Global Memory (HBM)
- Largest capacity, highest latency
- Coherent across all CUs
- Accessed via L2 cache
- Optimal for coalesced access patterns

### L2 Cache
- Shared across all shader engines
- Read-only and read-write caching
- Typically partitioned into slices

### L1 Cache
- Per-CU or shared across a shader array
- Lower latency than L2
- May be configurable between cache and direct-mapped modes

### Local Data Share (LDS)
- Explicitly managed scratchpad per CU
- Lowest latency on-chip storage
- Shared within a workgroup
- Banked structure: bank conflicts possible when multiple lanes access
  the same bank

### Vector General Purpose Registers (VGPR)
- Private per-wave
- Fastest access, no arbitration
- High VGPR usage reduces occupancy

### Scalar Registers (SGPR)
- Shared across lanes in a wavefront
- Used for uniform values, control flow, addressing

## Access Pattern Guidance

- **Coalescing**: Adjacent threads should access adjacent addresses
- **Bank Conflicts**: Pad LDS arrays to avoid powers-of-2 stride
- **Prefetching**: Software pipelining can hide global memory latency
- **Occupancy**: Balance VGPR usage against wavefront occupancy

## References

- demo-ref-card: Synthetic reference card for DEMO-IP