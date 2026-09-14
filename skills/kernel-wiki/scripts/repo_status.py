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
_SKILL_ROOT = _SCRIPT_DIR.parent
sys.path.insert(0, str(_SKILL_ROOT))

from lib.wiki_core import (
    load_manifest, load_pages_from_wiki,
)


def count_pages_by_type_and_arch(root: Path) -> tuple[dict[str, int], dict[str, int]]:
    """Count pages by type and by arch."""
    type_counts: dict[str, int] = {}
    arch_counts: dict[str, int] = {}
    wiki_dir = root / "wiki"
    if wiki_dir.is_dir():
        for page in load_pages_from_wiki(wiki_dir):
            t = page.type
            type_counts[t] = type_counts.get(t, 0) + 1
            a = page.arch or "(none)"
            arch_counts[a] = arch_counts.get(a, 0) + 1
    return type_counts, arch_counts


def count_files_by_extension(root: Path) -> dict[str, int]:
    """Count files excluding .git."""
    counts: dict[str, int] = {}
    for f in root.rglob("*"):
        if not f.is_file() or ".git" in f.parts:
            continue
        ext = f.suffix or "(none)"
        counts[ext] = counts.get(ext, 0) + 1
    return counts


def main():
    from lib.wiki_core import use_utf8_stdio
    use_utf8_stdio()
    parser = argparse.ArgumentParser(description="Report kernel-wiki repo status")
    parser.add_argument("--repo-root", default=None, help="Skill root")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Output as JSON")
    args = parser.parse_args()

    root = Path(args.repo_root) if args.repo_root else _SKILL_ROOT

    if not root.is_dir():
        print(f"Error: root not found: {root}", file=sys.stderr)
        sys.exit(1)

    manifest = None
    try:
        manifest = load_manifest(root)
    except FileNotFoundError:
        pass

    type_counts, arch_counts = count_pages_by_type_and_arch(root)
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
            "pages_by_type": type_counts,
            "pages_by_arch": arch_counts,
            "files_by_extension": file_counts,
        }
        print(json.dumps(output, indent=2, ensure_ascii=False))
    else:
        print(f"Repo root: {root.resolve()}")
        if manifest:
            print(f"Pack: {manifest.pack_id} ({manifest.classification})")
            print(f"  Pages in manifest: {len(manifest.pages)}")
            print(f"  Sources in manifest: {len(manifest.sources)}")
        print(f"\nPages by type:")
        for t, c in sorted(type_counts.items()):
            print(f"  {t}: {c}")
        print(f"Total pages: {sum(type_counts.values())}")
        print(f"\nPages by arch:")
        for a, c in sorted(arch_counts.items()):
            print(f"  {a}: {c}")
        print(f"\nFiles by extension:")
        for ext, c in sorted(file_counts.items()):
            print(f"  {ext}: {c}")
        print(f"Total files: {sum(file_counts.values())}")


if __name__ == "__main__":
    main()