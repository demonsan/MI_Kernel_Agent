---
{
  "id": "demo-l1-cache",
  "title": "L1 Cache Architecture (DEMO)",
  "type": "hardware",
  "classification": "public",
  "confidence": "source-reported",
  "tags": ["cache", "L1", "memory", "latency"],
  "ip_blocks": ["DEMO-IP"],
  "sources": ["demo-ref-card"],
  "related": ["demo-memory-hierarchy", "demo-l2-cache", "demo-pmc-block-spec"]
}
---

# L1 Cache Architecture (DEMO)

**Synthetic demo content.** Cache sizes, associativity, and policies
are fabricated DEMO values.

## L1 Cache Organization (DEMO)

- **Size**: DEMO: 16-32 KB per CU
- **Line Size**: DEMO: 64 or 128 bytes
- **Associativity**: DEMO: 4-way or 8-way set-associative
- **Policy**: DEMO: Write-through or write-back (configurable)
- **Sharing**: DEMO: Per-CU or shared across shader array

## L1 Cache Modes

### Cache Mode
- L1 acts as a standard cache
- Hardware manages tags, eviction
- Transparent to the kernel

### Direct-Mapped Mode
- L1 bypassed or used as explicitly addressed storage
- Some architectures allow configuring L1/LDS split

## L1 Performance Characteristics

- **Hit Latency**: DEMO ~50 cycles
- **Miss Latency**: Goes to L2 (~200 cycles) or HBM (~500 cycles)
- **Bandwidth**: DEMO 64-128 bytes/cycle per CU

## Optimization Considerations

- **Coalescing**: Adjacent threads accessing adjacent addresses
  maximizes L1 line utilization
- **Reuse**: Temporal locality keeps data in L1
- **Prefetch**: Software prefetch instructions may be available
- **Stride**: Strided access with stride > line size wastes bandwidth

## L1 PMC Counters (DEMO)

See `demo-pmc-block-spec` for the DEMO-L1 counter block. Coverage
families include:
- `DEMO_L1_HIT`: L1 cache hits
- `DEMO_L1_MISS`: L1 cache misses
- `DEMO_L1_WRITEBACK`: L1 writebacks to L2

## References

- demo-ref-card: Synthetic reference card for DEMO-IP