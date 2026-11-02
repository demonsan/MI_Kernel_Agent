#!/usr/bin/env python3
"""Audit local MI300/MI350 PDF evidence with stdlib only.

--write-index writes portable per-source page indices; it does NOT mark any page
as visually reviewed. Reviews must be authored after actual image inspection.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lib.wiki_core import load_pack, safe_resolve, use_utf8_stdio

EXPECTED = {"mi300-bandwidth": 30, "mi350-architecture": 52,
            "mi350-perfmon": 32, "cdna4-isa": 608}
LINK = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")


def audit(root=ROOT, source_root=None, write_index=False):
    root = Path(root).resolve()
    evidence = safe_resolve(root, "references/mi300-sources")
    errors = []
    summary = []
    pack = load_pack(root)
    for sid, expected_count in EXPECTED.items():
        folder = safe_resolve(root, f"references/mi300-sources/{sid}")
        doc = json.loads((folder / "document.json").read_text(encoding="utf-8"))
        reviews = json.loads((folder / "visual-review.json").read_text(encoding="utf-8"))
        if doc["page_count"] != expected_count:
            errors.append(f"{sid}: unexpected page_count")
        pages = doc["pages"]
        if [p["page"] for p in pages] != list(range(1, expected_count + 1)):
            errors.append(f"{sid}: missing/duplicate page entries")
        seen = set()
        for review in reviews:
            n = review.get("page")
            if not isinstance(n, int) or not 1 <= n <= expected_count or n in seen:
                errors.append(f"{sid}: invalid/duplicate reviewed page {n}")
            seen.add(n)
            for key in ("figures", "observations", "limitations"):
                if not isinstance(review.get(key), list):
                    errors.append(f"{sid} p{n}: review {key} must be an array")
            if not review.get("observations"):
                errors.append(f"{sid} p{n}: review has no observations")
        total_images = 0
        rows = [f"# {sid} — Physical PDF page index", "",
                "INTERNAL-ONLY. Page numbers are 1-based physical PDF pages.",
                "Rendered is not the same as visually reviewed. The review log is authoritative;",
                "document.json contains extraction-time pending flags, not final review status.", "",
                "[Full text](text.txt) · [Document/TOC](document.json) · [Visual review](visual-review.json)", "",
                "| PDF page | Text | Full-page image | Visual review |", "|---:|---|---|---|"]
        for page in pages:
            n = page["page"]
            text_path = folder / f"page-{n:03}.txt"
            if not text_path.is_file() or text_path.read_text(encoding="utf-8") != page["text"]:
                errors.append(f"{sid} p{n}: missing/mismatched text")
            image = page.get("image", "")
            if not image:
                errors.append(f"{sid} p{n}: missing image locator")
                continue
            image_path = safe_resolve(root, str((folder / image).relative_to(root)))
            if not image_path.is_file():
                errors.append(f"{sid} p{n}: missing image")
            else:
                with image_path.open("rb") as handle:
                    if handle.read(8) != b"\x89PNG\r\n\x1a\n":
                        errors.append(f"{sid} p{n}: invalid PNG signature")
                total_images += 1
            status = "reviewed; see log" if n in seen else "rendered only; not visually audited"
            rows.append(f"| {n} | [text](page-{n:03}.txt) | [image]({image}) | {status} |")
        if write_index:
            (folder / "page-index.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
        if source_root is not None:
            pdf = Path(source_root) / doc["filename"]
            if not pdf.is_file() or hashlib.sha256(pdf.read_bytes()).hexdigest() != doc["sha256"]:
                errors.append(f"{sid}: original PDF fingerprint mismatch")
        summary.append({"id": sid, "pages": len(pages), "rendered_pages": total_images,
                        "visually_reviewed_pages": len(seen), "sha256": doc["sha256"]})
    new_pages = [p for p in pack.pages.values() if p.arch in {"mi300", "mi350"}]
    checked_links = 0
    for page in new_pages:
        path = Path(page.file_path)
        text = path.read_text(encoding="utf-8")
        if "\x00" in text:
            errors.append(f"{page.id}: NUL in markdown")
        for raw in LINK.findall(text):
            target = raw.strip().split(' "', 1)[0]
            url = urlsplit(target)
            if url.scheme or url.netloc or not url.path:
                continue
            resolved = (path.parent / unquote(url.path)).resolve()
            try:
                rel = resolved.relative_to(root)
                safe_resolve(root, str(rel))
            except ValueError:
                errors.append(f"{page.id}: link escapes skill root: {target}")
                continue
            if not resolved.is_file():
                errors.append(f"{page.id}: broken local link: {target}")
            checked_links += 1
    events = json.loads((evidence / "mi300-bandwidth/events.json").read_text(encoding="utf-8"))["events"]
    if len(events) != 66 or len({e["source_event_name"] for e in events}) != 64:
        errors.append("MI300 event transcription row count mismatch")
    if any(e.get("event_name") is not None or e.get("selector") is not None
           or e.get("binding_status") != "unbound" or e.get("programming_verified") for e in events):
        errors.append("Unverified MI300 source events must remain unbound")
    metrics = json.loads((evidence / "mi300-bandwidth/metrics.json").read_text(encoding="utf-8"))["metrics"]
    if len(metrics) != 42 or any(m.get("execution_status") != "not-validated" for m in metrics):
        errors.append("MI300 source metrics must remain non-executable")
    return {"ok": not errors, "sources": summary, "new_wiki_pages": len(new_pages),
            "local_links_checked": checked_links, "errors": errors}


def main():
    use_utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, help="Optionally verify original PDF hashes")
    parser.add_argument("--write-index", action="store_true")
    args = parser.parse_args()
    try:
        report = audit(source_root=args.source_root, write_index=args.write_index)
    except (ValueError, OSError, KeyError) as exc:
        print(json.dumps({"ok": False, "errors": [str(exc)]}, ensure_ascii=False))
        return 1
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
