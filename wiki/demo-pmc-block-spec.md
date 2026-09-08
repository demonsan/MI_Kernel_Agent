---
{
  "id": "demo-pmc-block-spec",
  "title": "PMC Block Specification (DEMO)",
  "type": "counter",
  "classification": "public",
  "confidence": "source-reported",
  "tags": ["pmc", "counters", "block", "register-budget"],
  "ip_blocks": ["DEMO-IP"],
  "sources": ["demo-ref-card"],
  "related": ["demo-pmc-basics", "demo-tdm-overview"]
}
---

# PMC Block Specification (DEMO)

**Synthetic demo content.** All block names, budgets, and event counts
are fabricated. No real MI-series PMC blocks are described.

## PMC Block Overview (DEMO)

| Block ID | Logical IP | Register Budget | Coverage Families | Bound Events |
|----------|-----------|----------------|-------------------|--------------|
| DEMO-SQ | DEMO-IP Compute | 16 | 32 | 8 |
| DEMO-SQ-TDM | DEMO-IP Compute | 4 | 4 | 0 (Tensor DMA coverage families, all unbound) |
| DEMO-L1 | DEMO-IP Cache | 8 | 16 | 4 |
| DEMO-L2 | DEMO-IP Cache | 8 | 16 | 6 |
| DEMO-MEM | DEMO-IP Memory | 4 | 8 | 4 |
| DEMO-TA | DEMO-IP Texture | 8 | 16 | 6 |

*All values are DEMO placeholders. Real hardware differs significantly.*

## Block: DEMO-SQ (Shader Queue)

- **Logical IP**: DEMO-IP Compute
- **Register Budget**: 16 counters
- **Coverage Families** (partial list):
  - `DEMO_SQ_WAVE_ISSUE`: Wavefront issue rate
  - `DEMO_SQ_VALU_STALL`: VALU stall cycles
  - `DEMO_SQ_SALU_STALL`: SALU stall cycles
  - `DEMO_SQ_MEM_STALL`: Memory wait stalls
- **Bound Events** (partial list):
  - `DEMO_SQ_WAVES`: Active wavefronts (selector: 0x01)
  - `DEMO_SQ_INSTS_VALU`: VALU instructions issued (selector: 0x02)

## Block: DEMO-SQ-TDM (Tensor Data Mover)

- **Logical IP**: DEMO-IP Compute
- **Register Budget**: 4 counters
- **Coverage Families**:
  - `DEMO_TDM_DIVERGENCE`: Tile DMA issue tracking (synthetic)
  - `DEMO_TDM_SERIALIZE`: Tile DMA stall cycles (synthetic)
  - `DEMO_TDM_RECONVERGE`: Tile DMA completion tracking (synthetic)
- **Bound Events**: **None currently bound** (all selectors null)
  - This is a key example: a coverage family exists but no rocprof
    event binding is known.

## Understanding Register Budgets

The register budget is the number of simultaneous counter
configurations possible in one profiling pass. Events from the same
block compete for this budget. A sampling plan must allocate events
across multiple passes if the desired set exceeds the budget.

## Null Binding Pattern

When `event_name: null` or `selector: null`:
- The event is **not** available in rocprof
- `pmc_plan.py` will refuse to generate rocprof configs
- The event may still be useful for conceptual analysis
- Binding status may change with future driver/ROCm releases

## References

- demo-ref-card: Synthetic reference card for DEMO-IP