---
{
  "id": "mi400-glarb",
  "title": "GLARB — XCD-Side Aggregation and Arbitration (GLARBA/GLARBC)",
  "type": "hardware",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "glarb",
    "glarba",
    "glarbc",
    "arbitration",
    "xcd",
    "aggregation",
    "gl2r"
  ],
  "ip_blocks": [
    "GLARBA",
    "GLARBC"
  ],
  "sources": [
    "perfmon-mi400",
    "glxss-mi400"
  ],
  "related": [
    "mi400-sources-registry",
    "mi400-gl1a-gl1c",
    "mi400-gl2-ea",
    "mi400-soc-topology",
    "mi400-pmc-records",
    "mi400-pattern-return-backpressure"
  ]
}
---

# GLARB — XCD-Side Aggregation and Arbitration

## Architecture Role

- GLARB resides on the **XCD** side (not AID).
- Aggregates GL1C/CH traffic before it crosses to GL2R/GL2A on the AID.
- Has **24 buffers per XCC** for latency hiding.
- The documents do NOT expand the formal names or precise functional split of the GLARBA and GLARBC sub-blocks. Do not call GLARBC a cache without separate design documentation.

*Evidence: Perfmon P4, P14; GLXSS P16 (prior-session visual).*

## Data Flow

GLXSS P16 shows:

**Request / Source Write Data forward path**:  
`GLARB → GL2R → GL2A → GL2C → EA`

**Return Data path**:  
`GL2C → GL2R → GLARB` (bypasses GL2A on return — note the "Data" arrow in P16's return path does NOT go through GL2A)

**Credit / Free flows**: Separate control paths between GLARB↔GL2R and GL2R↔GL2A.

*Evidence: GLXSS P16 (prior-session visual). Do NOT reverse the return data arrow to describe read returns as going through GL2A — the diagram shows GL2C→GL2R→GLARB bypass. This is diagram-visible, not a claim no control arbitration exists anywhere.*

## Perfmon Counter Budget

| IP | HW Counter Registers |
|----|---------------------|
| GLARBA | 4 (new in MI430) |
| GLARBC | 4 (new in MI430) |

*Evidence: Perfmon P11.*

## Per-IP Observable Coverage

### GLARB (combined A/C)
| Metric | Use |
|--------|-----|
| Request bandwidth | Aggregated GL1→GL2 traffic |
| Arbitration efficiency | Whether GL1 traffic is balanced/effectively arbitrated |

*Evidence: Perfmon P14.*

### GLARB↔GL2 Interface
| Metric | Use |
|--------|-----|
| Interface bandwidth | Cross-XCD-to-AID traffic |
| Request latency | GL2 response time |
| Interface stalls | GL2A/GL2C/EA backpressure vs. GLARB local contention |

*Evidence: Perfmon P14.*

## Tuning Interpretation

- **High GLARB↔GL2 interface stall + GLARB arbitration stall** → Downstream GL2A/GL2C/EA backpressure. Check GL2/EA counters.
- **High GLARB request traffic + low reported GL2 utilization** → a candidate contributor only; neither efficient physical aggregation nor an exclusive GL2 bottleneck follows without matched units/windows, controlled timing and ruled-out alternatives. See [measured validation](mi450-pmc-measured-validation.md).
- **GLARB arbitration inefficiency + imbalanced GL1 channels** → GL1 hash distribution or CTA phase causing concentration. See `mi400-gl1a-gl1c` for GL1 channel hash.

## Uncertainty

- The precise split between GLARBA (address?) and GLARBC (cache-control? credit?) is not documented in available source materials. Do not invent distinct roles.
- Formal sub-block names are not expanded in Perfmon or GLXSS.
- GL2_CAC, MCA, GRBMA blocks shown near GL2C in P16 lack formal names/software semantics in available sources.

## Cross-links
- GL1 request path: see `mi400-gl1a-gl1c`
- GL2/EA cache and fabric: see `mi400-gl2-ea`
- Return backpressure pattern: see `mi400-pattern-return-backpressure`