---
{
  "id": "demo-l2-cache",
  "title": "L2 Cache Architecture (DEMO)",
  "type": "hardware",
  "classification": "public",
  "confidence": "source-reported",
  "tags": ["cache", "L2", "memory", "bandwidth"],
  "ip_blocks": ["DEMO-IP"],
  "sources": ["demo-ref-card"],
  "related": ["demo-memory-hierarchy", "demo-l1-cache"]
}
---

# L2 Cache Architecture (DEMO)

**Synthetic demo content.** Cache sizes and policies are fabricated.

## L2 Cache Organization (DEMO)

- **Size**: DEMO 1-8 MB total (partitioned across slices)
- **Line Size**: DEMO 128 bytes
- **Associativity**: DEMO 16-way set-associative
- **Policy**: DEMO Write-back with allocate-on-write
- **Sharing**: All CUs, all shader engines

## L2 Slices

The L2 is partitioned into slices for bandwidth scaling:
- Each slice serves a subset of the address space
- Hashing function maps addresses to slices
- Balanced access across slices maximizes bandwidth

## L2 Performance Characteristics

- **Hit Latency**: DEMO ~200 cycles
- **Bandwidth**: DEMO 256-1024 bytes/cycle aggregate
- **Coherency**: L2 maintains coherence across all CUs

## Optimization Considerations

- **L2 Bypass**: Some instructions may hint at L2 bypass for
  streaming data
- **Non-temporal Hints**: Avoid polluting L2 for one-time data
- **Tiling**: Keep working sets within L2 capacity
- **Atomic Operations**: Atomics resolve at L2; throughput limited
  by L2 atomic bandwidth

## L2 PMC Counters (DEMO)

See `demo-pmc-block-spec` for the DEMO-L2 counter block. Coverage
families include:
- `DEMO_L2_HIT`: L2 cache hits
- `DEMO_L2_MISS`: L2 cache misses (go to HBM)
- `DEMO_L2_WRITEBACK`: L2 writebacks to HBM
- `DEMO_L2_ATOMIC`: L2 atomic operations

## References

- demo-ref-card: Synthetic reference card for DEMO-IP