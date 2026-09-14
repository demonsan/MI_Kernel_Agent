---
{
  "id": "glxss-mi400",
  "title": "Source: MI400 GLXSS Architecture Presentation",
  "type": "source",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "source",
    "glxss",
    "architecture",
    "die",
    "cache",
    "hash"
  ],
  "ip_blocks": [],
  "sources": [],
  "related": [
    "mi400-sources-registry"
  ],
  "source_kind": "presentation",
  "source_locator": "glxss 1.pptx",
  "source_version": "Unknown; slide deck"
}
---

# Source: MI400 GLXSS Architecture Presentation

- **Kind**: `presentation` (AMD Confidential — Distribution Under NDA Only)
- **Locator**: `glxss 1.pptx`
- **Version**: Unknown; slide deck
- **Key slides**: P3 (die), P4 (config), P5 (compute), P7 (cache), P8 (GL1 buffer), P10–P11 (GL1A), P12 (hash), P13 (stride examples), P14–P15 (return arbitration), P16 (GLARB→GL2→EA flows), P17 (NPS hash), P18 (fabric targets)
- **Visual inspection evidence (prior parent session)**: P3, P4, P5, P7, P8, P10, P11, P12, P13, P14, P15, P16, P17, P18 were inspected visually as slide PNGs. Specific findings:
  - P16: GLXSS P16 return data flows GL2C→GL2R→GLARB bypassing GL2A; request forward path is GLARB→GL2R→GL2A→GL2C. These are diagram-visible separate routes.
  - P7: "17 TCP + 17 SQC ⇒ 2×12 GL1C" client count; link widths (256B/128B/64B)
  - P12: GL1 PA hash with channel_hash_enable
  - P13: Stride address-0 examples (128B/256B/512B/1KB/2KB/4KB)
  - P17: GL2A hash and NPS modes (NPS1/NPS2 use hash[12:11]; NPS4/NPS8 as shown)
- **Caveat**: Facts marked as prior-session visual evidence; not independently verified in this session. Do NOT treat as text-extracted confirmation.