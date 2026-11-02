#!/usr/bin/env python3
"""Reproduce page-aligned PDF text and visual evidence (requires PyMuPDF).

Run from workspace: python MI_Kernel_Agent/skills/kernel-wiki/scripts/extract_mi300_sources.py --source-root mi355
Normal wiki retrieval remains Python-stdlib only. This optional ingestion tool renders
whole pages, including vector graphics that get_images() alone cannot capture.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import pymupdf as fitz

SOURCES = {
    "mi300-bandwidth": "mi300_gpu_bandwidth.pdf",
    "mi350-architecture": "mi350_gfxip_arch.pdf",
    "mi350-perfmon": "MI350_perfmon_spec.pdf",
    "cdna4-isa": "amd-instinct-cdna4-instruction-set-architecture.pdf",
}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, default=Path(__file__).resolve().parents[1] / "references" / "mi300-sources")
    parser.add_argument("--dpi", type=int, default=130)
    args = parser.parse_args()
    manifest = {"schema_version": 1, "page_numbering": "1-based physical PDF pages", "renderer": "PyMuPDF " + fitz.VersionBind, "dpi": args.dpi, "sources": []}
    for sid, filename in SOURCES.items():
        path = args.source_root / filename
        out = args.output_root / sid
        (out / "pages").mkdir(parents=True, exist_ok=True)
        doc = fitz.open(path)
        source = {"id": sid, "filename": filename, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "bytes": path.stat().st_size, "page_count": len(doc), "metadata": doc.metadata, "toc": doc.get_toc(), "pages": []}
        all_text = []
        for n, page in enumerate(doc, 1):
            text = page.get_text(sort=True)
            all_text.append(f"\n===== PDF PAGE {n} =====\n{text}")
            images = page.get_image_info(hashes=True)
            # Render EVERY page: vector figures and encoding tables may have no
            # embedded bitmap, while logos can make all pages look image-bearing.
            # The separate visual-review.json records actual visual inspection;
            # this extraction-time pending flag is deliberately not an attestation.
            render = True
            row = {"page": n, "text_chars": len(text), "image_occurrences": len(images), "drawing_count": len(page.get_drawings()), "rendered": render, "visual_review": "pending" if render else "not-selected", "text": text}
            (out / f"page-{n:03}.txt").write_text(text, encoding="utf-8")
            if render:
                rel = f"pages/page-{n:03}.png"
                page.get_pixmap(dpi=args.dpi, alpha=False).save(out / rel)
                row["image"] = rel
            source["pages"].append(row)
        (out / "text.txt").write_text("".join(all_text), encoding="utf-8")
        (out / "document.json").write_text(json.dumps(source, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        manifest["sources"].append({k: v for k, v in source.items() if k != "pages"})
        print(sid, "pages", len(doc), "rendered", sum(p["rendered"] for p in source["pages"]), "image-bearing pages", sum(bool(p["image_occurrences"]) for p in source["pages"]), flush=True)
    (args.output_root / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

if __name__ == "__main__":
    main()
