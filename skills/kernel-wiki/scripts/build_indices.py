#!/usr/bin/env python3
"""
build_indices.py — Build/rebuild search indices for the wiki corpus.

Usage:
    python scripts/build_indices.py [--repo-root PATH]

Output:
    data/search_index.json  (root-relative portable paths)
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
    load_pack, _is_symlink_or_reparse,
)


def _guard_output_path(out_path: Path) -> None:
    if out_path.exists():
        if _is_symlink_or_reparse(out_path):
            raise ValueError(
                f"Output path is a symlink/reparse point (refusing to overwrite): {out_path}"
            )
    for parent in out_path.parents:
        if _is_symlink_or_reparse(parent):
            raise ValueError(
                f"Parent component of output path is symlink/reparse: {parent}"
            )


def build_and_save_index(root: Path):
    """Build index from a single pack root and save to its data dir."""
    pack = load_pack(root)

    root_resolved = root.resolve()
    entries = []
    for page in pack.pages.values():
        try:
            rel = Path(page.file_path).resolve().relative_to(root_resolved)
            file_rel = str(rel).replace("\\", "/")
        except ValueError:
            file_rel = page.file_path.replace("\\", "/")

        entries.append({
            "id": page.id,
            "title": page.title,
            "type": page.type,
            "classification": page.classification,
            "confidence": page.confidence,
            "tags": page.tags,
            "ip_blocks": page.ip_blocks,
            "arch": page.arch,
            "file_path": file_rel,
        })

    out_dir = root / "data"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "search_index.json"

    _guard_output_path(out_path)

    out_path.write_text(
        json.dumps({
            "schema_version": 1,
            "pack_id": pack.manifest.pack_id,
            "classification": pack.manifest.classification,
            "pages": entries,
        }, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Index written: {out_path} ({len(entries)} pages)")


def main():
    from lib.wiki_core import use_utf8_stdio
    use_utf8_stdio()
    parser = argparse.ArgumentParser(description="Build search indices for kernel-wiki")
    parser.add_argument("--repo-root", default=None, help="Skill root")
    parser.add_argument("--private-root", default=None, help="(legacy, ignored)")
    args = parser.parse_args()

    skill_root = Path(args.repo_root) if args.repo_root else _SKILL_ROOT

    if not skill_root.is_dir():
        print(f"Error: root not found: {skill_root}", file=sys.stderr)
        sys.exit(1)

    try:
        build_and_save_index(skill_root)
    except Exception as e:
        print(f"Error building index: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()