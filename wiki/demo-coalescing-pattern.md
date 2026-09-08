---
{
  "id": "demo-coalescing-pattern",
  "title": "Memory Coalescing Pattern (DEMO)",
  "type": "pattern",
  "classification": "public",
  "confidence": "source-reported",
  "tags": ["coalescing", "memory", "bandwidth", "optimization", "pattern"],
  "ip_blocks": ["DEMO-IP"],
  "sources": ["demo-ref-card"],
  "related": ["demo-memory-hierarchy", "demo-l1-cache"]
}
---

# Memory Coalescing Pattern (DEMO)

**Synthetic demo content.** Generic optimization guidance.

## What is Coalescing?

Memory coalescing is the hardware's ability to combine multiple
lane-level memory requests into a single cache line access when
adjacent threads access adjacent addresses.

## Coalescing Rules (Conceptual)

1. **Adjacency**: Threads `tid` should access address `base + tid *
   element_size` for optimal coalescing.
2. **Alignment**: The base address should be aligned to the cache line
   size.
3. **Contiguity**: All active lanes in a wavefront should participate
   in the access (no gaps).

## Coalescing Examples

### Optimal (coalesced)
```cpp
float x = buffer[global_id];  // Adjacent threads → adjacent elements
```

### Suboptimal (strided)
```cpp
float x = buffer[global_id * STRIDE];  // Stride > 1 wastes bandwidth
```

### Poor (random)
```cpp
float x = buffer[indices[global_id]];  // Gather: may need separate lines
```

## Detection

- Low L1 hit rate despite regular access pattern
- Achieved bandwidth far below theoretical peak
- High `fetch_size` relative to `element_size` usage

## Mitigations

1. **AoS → SoA conversion**: Swap struct-of-arrays to array-of-structs
   so adjacent threads access adjacent fields.
2. **Padding**: Add padding to stride to realign access.
3. **Shared memory transposition**: Load strided into LDS, then
   access coalesced from LDS.
4. **Wave-level permutation**: Use `ds_swizzle` or shuffle to reorder
   data between lanes before memory access.

## Coalescing and Cache Line Size

Cache line size determines the granularity of coalescing. If
`element_size * wavefront_width == cache_line_size`, a single
memory transaction fetches exactly what the wavefront needs.

## References

- demo-ref-card: Synthetic reference card for DEMO-IP