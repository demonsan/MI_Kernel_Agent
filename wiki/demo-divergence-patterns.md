---
{
  "id": "demo-divergence-patterns",
  "title": "SIMD Divergence Patterns (DEMO)",
  "type": "pattern",
  "classification": "public",
  "confidence": "source-reported",
  "tags": ["divergence", "simd", "branch", "optimization", "wavefront"],
  "ip_blocks": ["DEMO-IP"],
  "sources": ["demo-ref-card"],
  "related": ["demo-tdm-overview", "demo-instruction-basics"]
}
---

# SIMD Divergence Patterns (DEMO)

**Synthetic demo content.** Optimization guidance is generic and not
tied to any specific hardware.

## Common Divergence Patterns

### 1. Data-Dependent Branching

```cpp
// Divergent: each lane may take different path
if (data[tid] > threshold) {
    result[tid] = expensive_op(data[tid]);
} else {
    result[tid] = cheap_op(data[tid]);
}
```

**Mitigation**: Sort/predicate data to group similar paths, or use
predicated execution (`select`/`blend` instead of branch).

### 2. Variable-Length Loops

```cpp
// Divergent: different lane counts
for (int i = 0; i < counts[tid]; i++) {
    accumulate[tid] += input[tid][i];
}
```

**Mitigation**: Pad to uniform length, use wave-level reduction instead.

### 3. Switch-Case with Non-Uniform Keys

```cpp
switch (op_code[tid]) {
    case 0: /* ... */ break;
    case 1: /* ... */ break;
    // many cases
}
```

**Mitigation**: Group work by operation type across workgroups.

### 4. Early Exit

```cpp
if (mask[tid] == 0) return;  // Some lanes exit early
// Rest proceed
```

**Mitigation**: Use predication or restructure to avoid early divergence.

## Detection Strategies

1. **Static Analysis**: Review kernel source for branch instructions
   that depend on `tid`-derived values.
2. **Occupancy Analysis**: Low occupancy may indicate register pressure
   from divergent paths.
3. **Profiling Counters** (conceptual): Where bound events exist,
   divergence-related counters can quantify overhead.
4. **Comparative Profiling**: Run kernels with synthetic uniform vs.
   random inputs to isolate divergence effects.

## Performance Impact

Divergence cost depends on:
- **Divergence width**: How many distinct paths are active
- **Divergence depth**: How long the divergent sections are
- **Reconvergence frequency**: How often lanes rejoin
- **Resource pressure**: Divergent paths may use different resources

## References

- demo-ref-card: Synthetic reference card for DEMO-IP