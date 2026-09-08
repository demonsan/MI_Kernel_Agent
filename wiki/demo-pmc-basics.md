---
{
  "id": "demo-pmc-basics",
  "title": "PMC Basics (DEMO)",
  "type": "counter",
  "classification": "public",
  "confidence": "source-reported",
  "tags": ["pmc", "profiling", "counters", "rocprof"],
  "ip_blocks": ["DEMO-IP"],
  "sources": ["demo-ref-card"],
  "related": ["demo-pmc-block-spec", "demo-tdm-overview"]
}
---

# PMC Basics (DEMO)

**Synthetic demo content.** No real counter values, event names, or
hardware specifications. All PMC entries are fabricated fixtures.

## What are Performance Monitoring Counters?

Performance Monitoring Counters (PMCs) are hardware registers that
count microarchitectural events. They are the primary mechanism for
observing GPU kernel performance without simulation.

## PMC Architecture (Conceptual)

A GPU provides:
- A fixed set of counter registers (the "budget")
- A larger set of observable events
- Events must be "bound" to counter registers during a profiling pass

### Coverage Family vs. Bound Event

- **Coverage Family**: A logical grouping of related events that a
  counter block *can* observe. Does NOT imply a rocprof event name
  or selector exists.
- **Bound Event**: A specific event that has a known rocprof-compatible
  event name and selector.
- **Derived Metric**: Computed from one or more counter values (e.g.,
  ratio, bandwidth).

### Important Distinctions

1. A coverage family record does **not** automatically mean you can
   count that event in rocprof.
2. `event_name: null` means the rocprof binding is unknown.
3. `selector: null` means the selector encoding is unknown.
4. `units: null` means the raw count semantics are unknown.

## Using PMCs

### In rocprof (Conceptual)

```bash
# Conceptual example only - not executable with DEMO data
rocprof --hip-trace --hsa-trace ./my_kernel
```

### PMC Planning

Use `pmc_plan.py` to design conceptual sampling passes:
```bash
python scripts/pmc_plan.py "L1 hit rate analysis"
```

The planner returns:
- Required counter blocks and events
- Binding status warnings
- Pass breakdown with hypotheses
- **Refusal** to produce rocprof configs from unbound families

## References

- demo-ref-card: Synthetic reference card for DEMO-IP