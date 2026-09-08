---
{
  "id": "demo-tdm-overview",
  "title": "Tensor Data Mover Overview (DEMO)",
  "type": "technique",
  "classification": "public",
  "confidence": "source-reported",
  "tags": ["tdm", "tensor", "dma", "tile", "async", "diagnosis"],
  "ip_blocks": ["DEMO-IP"],
  "sources": ["demo-ref-card"],
  "related": ["demo-pmc-basics", "demo-pmc-block-spec", "demo-divergence-patterns"]
}
---

# Tensor Data Mover Overview (DEMO)

**Synthetic demo content.** No real TDM hardware is described.
TDM stands for Tensor Data Mover — a conceptual DMA engine that
moves structured tensor tiles between global memory and local
storage.

## What is TDM?

Tensor Data Mover (TDM) is a conceptual asynchronous DMA facility
for moving multi-dimensional tensor tiles between global memory
(HBM) and on-chip storage (LDS/L1). It operates on structured
descriptors that define tile shape, strides, and addressing — no
per-lane VGPR data transfer.

This is distinct from temporal divergence monitoring (SIMD branch
tracking). TDM here refers to data movement, not wavefront
divergence analysis.

## Why TDM Matters

Structured DMA offloads data movement from the shader core:

- **Bulk transfer**: Move entire tiles without per-element
  instruction overhead
- **Asynchronous**: Overlap data movement with computation
- **Padding support**: Hardware padding for LDS bank-conflict
  mitigation and transpose optimization
- **Multicast**: Broadcast to multiple destinations in cluster mode

## TDM Counter Concepts (DEMO)

| Concept | Description |
|---------|-------------|
| Issue Count | Number of TDM tile operations issued |
| Completion Count | Number of TDM operations finished |
| In-Flight Ops | Outstanding TDM operations not yet complete |
| Stall Cycles | Cycles TDM pipeline is stalled |

All TDM counter families in the public demo data have `"binding_status":
"unbound"` — meaning no rocprof event selectors are known. TDM diagnosis
is conceptual; measurement requires hardware-specific calibration.

## Diagnostic Workflow (Conceptual)

1. Identify kernels that could benefit from structured DMA offload.
2. Review kernel data movement patterns for tile-shaped transfers.
3. Use `pmc_plan.py` with symptom "tile" or "dma" to map suspected
   issues to counter families.
4. If bound events exist, profile with rocprof.
5. If only unbound families, document findings for future binding work.

## References

- demo-ref-card: Synthetic reference card for DEMO-IP