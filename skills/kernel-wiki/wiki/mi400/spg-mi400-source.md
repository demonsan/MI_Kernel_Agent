---
{
  "id": "spg-mi400",
  "title": "Source: MI400 Shader Programming Guide",
  "type": "source",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "source",
    "spg",
    "isa",
    "shader",
    "tdm"
  ],
  "ip_blocks": [],
  "sources": [],
  "related": [
    "mi400-sources-registry"
  ],
  "source_kind": "vendor-doc",
  "source_locator": "MI400_Shader_Programming.pdf",
  "source_version": "10-July-2026, Brian Emberling"
}
---

# Source: MI400 Shader Programming Guide

- **Kind**: `vendor-doc` (AMD Internal Use Only)
- **Locator**: `MI400_Shader_Programming.pdf`
- **Version**: 10-July-2026, Brian Emberling
- **Scope**: MI450-B0/XCD-ML and MI430/XCD-HPC
- **Key sections**: §1.4.2 (cache hierarchy), §3.3.4 (LDS), §4.9.9 (async direct-copy), §4.10 (TDM), §5 (performance)

## Document Identity — VERIFIED 2026-09-09 (task `spg-performance-opus`)

| Field | Value |
|-------|-------|
| **SHA-256** | `fcfcdb92beda8854b398b1d54c62625f1d8d40d9c8bcc887fae1c771b2d1c0fc` |
| Size | 3,863,139 bytes |
| PDF title | MI400 Shader Programming Guide |
| Author / Creator field | `DO NOT DISTRIBUTE -- Send comments to: Brian Emberling` |
| Producer | Asciidoctor PDF 2.3.24 (Prawn 2.4.0), PDF 1.4 |
| creationDate | `D:20260710145319-07'00'` → **10-Jul-2026** (matches `source_version`) |
| modDate | `D:20260630142338-07'00'` → 30-Jun-2026 |
| **Build tag** (last page) | **`main:1d601ac1`** |
| Declared scope (printed p. ii) | *"This document covers both MI450/XCD-ML and MI430/XCD-HPC."* |

> `modDate` **precedes** `creationDate` in the metadata. Treat 10-Jul-2026 as the render date
> and `main:1d601ac1` as the authoritative content revision. Neither value was "corrected".

## Page Numbering — physical vs. printed (REQUIRED for every citation)

| Quantity | Value |
|----------|-------|
| **Physical PDF pages** | **348** |
| Roman frontmatter | physical **1–9** = printed **i–ix** |
| Numbered body | physical **10–348** = printed **1–339** |
| **Mapping rule** | **`printed = physical − 9`** (body only) |

Verified **twice independently**:
1. Embedded PDF page labels — `startpage 0..8 → 'i'..'ix'`, `startpage 9 → '1'`, … `startpage 347 → '339'`.
2. Rendered page-footer text — e.g. physical page 11 reads `2 of 339`.

> **The printed body pagination (through 339) is NOT the physical page count (348).**
> All citations in this pack are written `§section, printed P (physical P+9)`.

## Structure

255 TOC entries across **13 top-level chapters**. Full inventory with per-section coverage
status: `tasks/spg-performance-opus/COVERAGE_INVENTORY.md` and `coverage_table.md`.

| Ch | Title | Printed pp | Physical pp | Pages |
|----|-------|-----------|-------------|-------|
| 1 | Introduction | 1–22 | 10–31 | 22 |
| 2 | Shader Concepts | 23–26 | 32–35 | 4 |
| 3 | Wave State | 27–54 | 36–63 | 28 |
| 4 | Shader Instruction Set | 55–211 | 64–220 | 157 |
| **5** | **Shader Performance** | **212–240** | **221–249** | **29** |
| 6 | Traps and Exceptions | 241–273 | 250–282 | 33 |
| 7 | Debugging and Host Communication | 274–286 | 283–295 | 13 |
| 8 | Performance Profiling | 287 | 296 | 1 |
| 9 | Programming Examples | 288–289 | 297–298 | 2 |
| 10 | Error Correction Codes (ECC) | 290–291 | 299–300 | 2 |
| 11 | Microcode Formats | 292–339 | 301–348 | 48 |

## Source-Stated Limits on Its Own Authority

- **§5 preamble (printed 212)**: *"Performance metrics in this chapter are **estimates and are
  not guaranteed** to be maintained in any specific scenario."* — everything derived from
  Chapter 5 inherits this hedge.
- **§5 preamble (printed 212)**: *"**MI400 does not support wave64** so ignore any comments
  about wave64 operation in this or subsequent chapters."* — wave64 columns that remain in
  §5.7.9 tables are **inherited text**.
- **§5.7.9 (printed 238)**: latency data is *"approximate and may vary slightly between chips in
  a family"*; contains an unresolved TODO — *"MI400's WGP layout has different latencies for
  near and far SIMDs (likely 2 clk diff). **Test & document this.**"*
- **§8 (printed 287)**: **this document is NOT a PMC-binding source.** The counter list is
  deferred to `GFX12_SH_perfcounter_users_guide.docx`, which is **not** among the available
  sources. No event name or selector may be derived from the SPG.

## Documents Cited by the SPG but NOT Available

`GFX12_data_dependency.docx` (ch. 3, "Specific Additional Waits") ·
`MI400_SH_Xnack_Replay.docx` (§2.1) ·
`MI400 VALU co-issue and co-exection.docx` (**export restricted**) ·
`MI400_SH_Features.docx` (fuse-affected VALU instruction list) ·
`mi400_tensor_dma.docx`, `mi400_tx_api.xlsx`, `TDM_Requirements_Spec.docx` ·
`GFX12_SH_perfcounter_users_guide.docx` · `GFX12_threadtrace_users_guide.docx`

## Extraction Provenance

PyMuPDF 1.28.2 (`C:\Python314\python.exe`), local only. Text: `get_text("text")`, 825,712 chars.
Page images: `get_pixmap(dpi=170)` rendered under the private pack. No external/cloud OCR or
upload service was used. Artifacts: `tasks/spg-performance-opus/extract/` and `images/`.