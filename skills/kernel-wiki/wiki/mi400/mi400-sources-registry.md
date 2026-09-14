---
{
  "id": "mi400-sources-registry",
  "title": "MI400 Source Document Registry",
  "type": "source",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "sources",
    "registry",
    "provenance",
    "ndf"
  ],
  "ip_blocks": [],
  "sources": [],
  "source_kind": "internal-memo",
  "source_locator": "mi-kernel-wiki internal registry",
  "source_version": "v0.1",
  "related": [
    "mi400-soc-topology",
    "mi400-cpc-spi",
    "mi400-sq-sqg",
    "mi400-lds-gl0",
    "mi400-gl1a-gl1c",
    "mi400-glarb",
    "mi400-gl2-ea",
    "mi400-tdm-programming",
    "mi400-tdm-sync",
    "mi400-pmc-records",
    "mi400-corrections-ledger"
  ]
}
---

# MI400 Source Document Registry

## Primary Sources

### SPG — MI400 Shader Programming Guide
- **ID**: `spg-mi400`
- **Full title**: MI400 Shader Programming Guide
- **Kind**: `vendor-doc` (AMD Internal Use Only)
- **Locator**: `MI400_Shader_Programming.pdf` (converted text in workspace `mi400_pymupdf_text.txt` for perfmon; MarkItDown spill at `session-72a2ba6aa5d4\7be9841f90ae-mcp__markitdown__convert_to_markdown.txt` for SPG text)
- **Version**: 10-July-2026, author Brian Emberling; covers MI450-B0 / XCD-ML and MI430/XCD-HPC
- **Scope**: ISA instruction set, shader state, WGP microarchitecture, TDM (§4.10 pp198–207), LDS (§3.3.4 pp35–36), async copy (§4.9.9 pp193–195), cache hierarchy (§1.4.2 p17), performance (§5 pp212–238)
- **Page/section locators used**:
  - §1.4.2 p17: Cache system hierarchy, TDM pairing
  - §3.3.4 pp35–36: LDS allocation granularity, partition chunks
  - §4.9.9 pp193–195: Async memory copy, direct-copy conditions for non-TDM
  - §4.10 pp198–207: TDM instructions, D# descriptor, addressing, direct-copy compliance, performance/tracking
  - §4.10.2 pp200–201: Direct-copy compliance conditions
  - §4.10.8 p207: Issue limits (3/wave, 6/SIMD from issue to XACK; 63 TENSORcnt issue-to-completion), counter register summary
  - Lines in MarkItDown dump: `~8742–8753` (direct-copy), `~9032–9044` (counters/limits)

### GLXSS — MI400 GLXSS Architecture Presentation
- **ID**: `glxss-mi400`
- **Full title**: MI450 / MI400 GLXSS Architecture
- **Kind**: `presentation` (AMD Confidential — Distribution Under NDA Only)
- **Locator**: `glxss 1.pptx` (slides extracted as PNGs at `mi400_ppt_slides/slide_###.png`)
- **Version**: Unknown date; slide deck
- **Visual inspection from prior session**: P3 (XCD/AID/MID die), P4 (full config, 12-stack HBM4, 2500W TBP), P5 (XCC compute/WGP/ISA), P7 (cache structure: TCP 256KB/GL1C buffers/GL2C 1MB; link widths), P8 (GL1 buffer diagram), P10–P11 (GL1A request path), P12 (GL1 PA hash), P13 (stride/channel examples), P14–P15 (return arbitration), P16 (GLARB→GL2R→GL2A→GL2C→EA flows, credit/return paths), P17 (GL2A hash / NPS modes), P18 (fabric targets)
- **Visual-only slides**: Prior session inspected P3/4/5/7/8/10/11/12/13/14/15/16/17/18; facts marked as prior-session evidence unless independently verified

### Perfmon — MI400 Performance Architecture and Perfmon Events
- **ID**: `perfmon-mi400`
- **Full title**: MI400 Performance Architecture and Perfmon Events
- **Kind**: `presentation` (AMD Confidential — Distribution Under NDA Only)
- **Locator**: `mi400_perfmon_overview.pdf` (extracted text at `mi400_pymupdf_text.txt`)
- **Version**: August 24, 2026, author Xiaomin Lu
- **Scope**: SoC architecture (P3–P4), WGP/GL0/LDS/GL1/GL2/SPI diagrams (P5–P10), counter register budgets (P11), roofline support (P12), event coverage summaries (P13–P14), per-IP event lists (P15–P27)
- **Page/section locators used**:
  - P4: compute hierarchy, cache counts
  - P5: SE/WGP/SIMD details
  - P7: LDS/GL0 diagram
  - P11: counter register budgets per IP block
  - P13–P14: event coverage summary tables
  - P15: Shader Compute events
  - P16: FLOPs/IOPs (image-only event table — no text event names)
  - P17: GL0/LDS events
  - P18: GL0/LDS Bandwidth (image-only)
  - P19: LDS Bank Conflict (image-only)
  - P20: GL0-GL1 Interface (image-only)
  - P21: GL1 events
  - P22: GL1 Multicast (image-only)
  - P23: GL1 Bandwidth (image-only)
  - P24: GL2 events
  - P25: GL2 Request/Bandwidth (image-only)
  - P26: GL2-SoC Bandwidth (image-only)
  - P27: SPI events
- **Image-only event tables**: P16, P18, P19, P20, P22, P23, P25, P26 — absence of event names in extracted text does NOT prove original PDF has none; for these families, `event_name` and `selector` are set `null` with `binding_status: unbound`

## Evidence Notation Used Throughout Private Pack

| Notation | Meaning |
|----------|---------|
| `SPG §X / pY` | MI400 Shader Programming Guide section/page |
| `GLXSS PZ` | GLXSS presentation slide number |
| `Perfmon PZ` | Perfmon overview slide number |
| `(prior-session visual)` | Fact observed in prior parent session's visual slide inspection; not independently verified in this session |

## Classification
All pages referencing these sources are classified `private`. No MI400/MI450-specific hardware details may appear in the public corpus.