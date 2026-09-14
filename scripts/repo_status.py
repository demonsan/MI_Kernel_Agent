#!/usr/bin/env python3
"""
repo_status.py — Report repository status, file inventory, and health.

Usage:
    python scripts/repo_status.py [--repo-root PATH] [--json]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _SCRIPT_DIR.parent
sys.path.insert(0, str(_REPO_ROOT))

from lib.wiki_core import (
    load_manifest, load_pages_from_dir, is_private_path, private_area_roots,
)


def count_pages_by_type(root: Path) -> dict[str, int]:
    """Count PUBLIC pages only: root/wiki, excluding any private area."""
    counts: dict[str, int] = {}
    wiki_dir = root / "wiki"
    if wiki_dir.is_dir():
        for page in load_pages_from_dir(wiki_dir):
            if is_private_path(root, page.file_path):
                continue
            if page.classification == "private":
                continue
            t = page.type
            counts[t] = counts.get(t, 0) + 1
    return counts


def count_files_by_extension(root: Path) -> dict[str, int]:
    """Count files in the public surface; reserved private areas are excluded."""
    counts: dict[str, int] = {}
    for f in root.rglob("*"):
        if not f.is_file() or ".git" in f.parts:
            continue
        if is_private_path(root, f):
            continue
        ext = f.suffix or "(none)"
        counts[ext] = counts.get(ext, 0) + 1
    return counts


def main():
    parser = argparse.ArgumentParser(
        description="Report mi-kernel-wiki repo status"
    )
    parser.add_argument("--repo-root", default=None, help="Public repo root")
    parser.add_argument("--json", action="store_true", dest="as_json",
                        help="Output as JSON")
    args = parser.parse_args()

    root = Path(args.repo_root) if args.repo_root else _REPO_ROOT

    if not root.is_dir():
        print(f"Error: root not found: {root}", file=sys.stderr)
        sys.exit(1)

    # Load manifest
    manifest = None
    try:
        manifest = load_manifest(root)
    except FileNotFoundError:
        pass

    page_counts = count_pages_by_type(root)
    file_counts = count_files_by_extension(root)

    if args.as_json:
        output = {
            "repo_root": str(root.resolve()),
            "manifest": {
                "pack_id": manifest.pack_id if manifest else None,
                "classification": manifest.classification if manifest else None,
                "page_count": len(manifest.pages) if manifest else 0,
                "source_count": len(manifest.sources) if manifest else 0,
            } if manifest else None,
            "pages_by_type": page_counts,
            "files_by_extension": file_counts,
            "scope": "public-only",
            "private_areas_excluded": [
                a.name for a in private_area_roots(root)
            ],
        }
        print(json.dumps(output, indent=2, ensure_ascii=False))
    else:
        print(f"Repo root: {root.resolve()}")
        excluded = [a.name for a in private_area_roots(root)]
        if excluded:
            print(f"Scope: public-only (excluded private areas: "
                  f"{', '.join(sorted(excluded))})")
        if manifest:
            print(f"Pack: {manifest.pack_id} ({manifest.classification})")
            print(f"  Pages in manifest: {len(manifest.pages)}")
            print(f"  Sources in manifest: {len(manifest.sources)}")
        print(f"\nPages by type:")
        for t, c in sorted(page_counts.items()):
            print(f"  {t}: {c}")
        print(f"Total pages: {sum(page_counts.values())}")
        print(f"\nFiles by extension:")
        for ext, c in sorted(file_counts.items()):
            print(f"  {ext}: {c}")
        print(f"Total files: {sum(file_counts.values())}")


if __name__ == "__main__":
    main()