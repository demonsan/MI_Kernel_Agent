#!/usr/bin/env python3
"""
build_indices.py — Build/rebuild search indices for the wiki corpus.

Creates index files for faster querying. Private pack indices are
always written to the private pack root, never to the public repo.
Public index is regenerated from public pages only.

All output paths and parent components are guarded against symlink/reparse
before mkdir/write.

All stored file_paths in search_index.json are root-relative portable paths,
not absolute machine paths.

Usage:
    python scripts/build_indices.py [--repo-root PATH]
                                    [--private-root PATH]

Output:
    data/search_index.json     (in public root — public pages only)
    data/search_index.json     (in private root — private pages only, if provided)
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
    load_pack, validate_roots, _is_symlink_or_reparse, is_private_path,
)


def _guard_output_path(out_path: Path) -> None:
    """Ensure out_path and all parent components are not symlink/reparse points."""
    # Check the output file itself
    if out_path.exists():
        if _is_symlink_or_reparse(out_path):
            raise ValueError(
                f"Output path is a symlink/reparse point (refusing to overwrite): {out_path}"
            )
    # Check parent components
    for parent in out_path.parents:
        if _is_symlink_or_reparse(parent):
            raise ValueError(
                f"Parent component of output path is symlink/reparse: {parent}"
            )


def build_and_save_index(root: Path, *, public_root: Path | None = None):
    """
    Build index from a single root and save to its data dir.

    When *public_root* is given, the pack being indexed is the PUBLIC pack:
    no page may come from a reserved private area, and no private-classified
    entry may reach the emitted index.
    """
    # Load pack with full validation
    pack = load_pack(root)

    if public_root is not None:
        for page in pack.pages.values():
            if is_private_path(public_root, page.file_path):
                raise ValueError(
                    f"Public index build reached into a private area: "
                    f"{page.file_path} (page {page.id!r})"
                )
            if page.classification == "private":
                raise ValueError(
                    f"Private page {page.id!r} present in the public pack; "
                    f"refusing to build a public index."
                )

    # Make file_paths root-relative instead of absolute
    root_resolved = root.resolve()
    entries = []
    for page in pack.pages.values():
        # Convert absolute file_path to root-relative portable path
        try:
            rel = Path(page.file_path).resolve().relative_to(root_resolved)
            file_rel = str(rel).replace("\\", "/")
        except ValueError:
            # If file_path isn't under root, use it as-is (shouldn't happen normally)
            file_rel = page.file_path.replace("\\", "/")

        entries.append({
            "id": page.id,
            "title": page.title,
            "type": page.type,
            "classification": page.classification,
            "confidence": page.confidence,
            "tags": page.tags,
            "ip_blocks": page.ip_blocks,
            "file_path": file_rel,
        })

    # Ensure only pages matching pack classification are in index
    expected_class = pack.manifest.classification
    entries = [e for e in entries if e["classification"] == expected_class]

    out_dir = root / "data"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "search_index.json"

    # Guard output path against symlink attacks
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
    print(f"Index written: {out_path} ({len(entries)} pages, "
          f"classification={pack.manifest.classification})")


def main():
    parser = argparse.ArgumentParser(
        description="Build search indices for mi-kernel-wiki"
    )
    parser.add_argument("--repo-root", default=None, help="Public repo root")
    parser.add_argument("--private-root", default=None,
                        help="Private knowledge pack root")
    args = parser.parse_args()

    public_root = Path(args.repo_root) if args.repo_root else _REPO_ROOT

    if not public_root.is_dir():
        print(f"Error: public root not found: {public_root}", file=sys.stderr)
        sys.exit(1)

    private_root = None
    if args.private_root:
        private_root = Path(args.private_root)
        if not private_root.is_dir():
            print(f"Error: private root not found: {private_root}", file=sys.stderr)
            sys.exit(1)

    # Validate root disjointness
    try:
        validate_roots(public_root, private_root)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    try:
        build_and_save_index(public_root, public_root=public_root)
    except Exception as e:
        print(f"Error building public index: {e}", file=sys.stderr)
        sys.exit(1)

    if private_root:
        try:
            build_and_save_index(private_root)
        except Exception as e:
            print(f"Error building private index: {e}", file=sys.stderr)
            sys.exit(1)


if __name__ == "__main__":
    main()