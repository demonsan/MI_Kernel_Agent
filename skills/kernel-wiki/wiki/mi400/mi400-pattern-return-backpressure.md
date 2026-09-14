---
{
  "id": "mi400-pattern-return-backpressure",
  "title": "Pattern: Return Data Backpressure and GL1/GLARB Saturation",
  "type": "pattern",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "pattern",
    "backpressure",
    "return",
    "gl1",
    "glarb",
    "out-of-buffer",
    "credit",
    "arbitration"
  ],
  "ip_blocks": [
    "GL1C",
    "GLARBA",
    "GLARBC",
    "GL2R"
  ],
  "sources": [
    "perfmon-mi400",
    "glxss-mi400"
  ],
  "related": [
    "mi400-gl1a-gl1c",
    "mi400-glarb",
    "mi400-pmc-records",
    "mi400-pattern-gl1-hotspots",
    "mi400-pattern-gl2-hbm-remote",
    "mi400-technique-pmc-strategy"
  ]
}
---

# Pattern: Return Data Backpressure and GL1/GLARB Saturation

## The Return Path is Separate

GLXSS P16 shows the return data path as **distinct from the request path**:

- **Request / Source Write Data forward**: `GLARB → GL2R → GL2A → GL2C → EA`
- **Return Data backward**: `GL2C → GL2R → GLARB` — **bypasses GL2A** on the return

The return path carries data back from GL2C to GLARB to GL1C. Return arbitration at GL1 includes:
- Cache arbiters, masks, rate limiting
- Client arbitration, second-chance arbitration
- Output arbitration, Ask/Go grant control

Data return can bottleneck AFTER GL2 data is available — return bandwidth is not the same as request bandwidth.

*Evidence: GLXSS P14–P16 (prior-session visual).*

**Correction**: The return data arrow in P16 flows GL2C→GL2R→GLARB. Do NOT reverse this to describe read returns as going through GL2A. The diagram-visible path bypasses GL2A on return.

## Symptom → Diagnosis

```
High memory latency but GL2 hit rate is reasonable
├─ GL1 unicast out-of-buffer high?
│   └─ Return buffer pressure: too many outstanding requests relative to return capacity
├─ GL1↔GLARB interface stall high?
│   └─ GLARB or GL2 return-side credit/backpressure
├─ GLARB↔GL2 interface stall high + GL2C pipeline stall?
│   └─ GL2C internal pipeline pressure, not GL1 buffer sizing
├─ GL0 LFIFO stall high?
│   └─ Downstream backpressure propagating up to WGP level
└─ All return-path indicators clean but latency still high?
    └─ Check EA target distribution — may be remote/fabric latency, not return path
```

## PMC Observables

| Counter Family | What It Tells You |
|----------------|-------------------|
| GL1C unicast out-of-buffer | Return buffer pressure — return data cannot drain |
| GL1C unicast stall | Tracker pipeline stall |
| GL1↔GLARB interface stall | GLARB return credit or backpressure |
| GLARB↔GL2 interface stall | GL2C/EA return backpressure on XCD side |
| GL0 LFIFO stall | Propagated backpressure visible at WGP (LFIFO = outstanding miss queue) |
| GL2C pipeline stall/triage | Internal GL2C return path stall |

*Evidence: Perfmon P14, P17, P21, P24. All event selectors are unbound.*

## The Backpressure Cascade

Backpressure propagates upstream through the memory hierarchy:

```
EA/fabric stall
  → GL2C pipeline stall / LFIFO (512 entries)
    → GL2R → GLARB return interface stall
      → GL1C return buffer pressure → out-of-buffer
        → GL1↔GLARB interface stall
          → GL0 LFIFO stall (640 entries)
            → GL0 capacity stall
              → SP→GL0 bus stall → SQ VMEM issue stall
```

A GF0 LFIFO stall can have its root cause anywhere downstream: GL1 buffer, GLARB arbitration, GL2C pipeline, EA fabric. Always trace the chain.

## Mitigation

1. **Reduce outstanding requests**: Limit TDM pipeline depth or async copy count.
2. **Pipeline prefetch better**: Spread loads over time rather than bursting.
3. **Check GL2 hit rate**: If GL2 miss is high, return data must come from HBM (longer latency, more pipeline occupancy).
4. **Check EA target**: Remote/Host/PCIe targets have higher latency than HBM, extending return pipeline occupancy.
5. **Channel distribution**: Imbalanced GL1 channels cause some trackers to overflow while others are idle.

## Cross-links
- GL1: see `mi400-gl1a-gl1c`
- GLARB: see `mi400-glarb`
- GL2/EA: see `mi400-gl2-ea`
- GL1 hotspot pattern: see `mi400-pattern-gl1-hotspots`
- PMC strategy: see `mi400-technique-pmc-strategy`