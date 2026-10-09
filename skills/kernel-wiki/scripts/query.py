#!/usr/bin/env python3
"""
query.py — Query against the kernel-wiki corpus.

Usage:
    python scripts/query.py [QUERY] [options]

Options:
    --ip IP_BLOCK          Filter by IP block (case-insensitive EXACT match)
    --symptom SYMPTOM      Search for symptom keywords in body/title
    --type TYPE            Filter by page type
    --tag TAG              Filter by exact tag
    --arch ARCH            Filter by arch (mi300, mi350, mi400, common)
    --limit N              Maximum results (default: 20, must be positive)
    --all                  Include ALL pages even with empty query
    --json                 Output as JSON
    --paths-only           Output only file paths
    --repo-root PATH       Path to the kernel-wiki skill root

All content is internal-only. Use --arch to scope by architecture.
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
    build_index_from_pack, Page,
)


def auto_skill_root() -> Path:
    return _SKILL_ROOT


def main():
    from lib.wiki_core import use_utf8_stdio
    use_utf8_stdio()
    parser = argparse.ArgumentParser(
        description="Query the kernel-wiki corpus",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("query", nargs="?", default="", help="Query phrase or keywords")
    parser.add_argument("--ip", default=None, help="Filter by IP block (exact match)")
    parser.add_argument("--symptom", default=None, help="Search symptom in body/title")
    parser.add_argument("--type", dest="page_type", default=None, help="Filter by page type")
    parser.add_argument("--tag", default=None, help="Filter by exact tag")
    parser.add_argument("--arch", default=None, help="Filter by arch (mi300, mi350, mi400, common)")
    parser.add_argument("--limit", type=int, default=20, help="Max results (positive int)")
    parser.add_argument("--all", action="store_true", dest="show_all",
                        help="Include all pages even with empty query")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Output as JSON")
    parser.add_argument("--paths-only", action="store_true", help="Output only file paths")
    # Legacy flags accepted but no-ops
    parser.add_argument("--include-private", action="store_true", help="(legacy, no-op)")
    parser.add_argument("--private-root", default=None, help="(legacy, no-op)")
    parser.add_argument("--repo-root", default=None, help="Path to skill root")

    args = parser.parse_args()

    if args.limit < 1:
        print("Error: --limit must be a positive integer", file=sys.stderr)
        sys.exit(1)

    skill_root = Path(args.repo_root) if args.repo_root else auto_skill_root()
    if not skill_root.is_dir():
        print(f"Error: skill root not found: {skill_root}", file=sys.stderr)
        sys.exit(1)

    classification = None  # Return all pages by default (internal-only)

    query_text = args.query
    has_filters = bool(args.ip or args.symptom or args.page_type or args.tag or args.arch)
    if not query_text and not has_filters:
        if args.show_all:
            pass
        else:
            if args.as_json:
                print(json.dumps([], indent=2, ensure_ascii=False))
                return
            print("No results found.")
            return

    try:
        idx = build_index_from_pack(skill_root)
    except ValueError as e:
        print(f"Error loading index: {e}", file=sys.stderr)
        sys.exit(1)

    results = idx.search(
        query=query_text,
        ip=args.ip,
        symptom=args.symptom,
        page_type=args.page_type,
        tag=args.tag,
        arch=args.arch,
        classification=classification,
        limit=args.limit,
        show_all=args.show_all,
    )

    if args.paths_only:
        for p in results:
            print(p.file_path)
        return

    if args.as_json:
        output = []
        for p in results:
            d = {
                "id": p.id,
                "title": p.title,
                "type": p.type,
                "classification": p.classification,
                "confidence": p.confidence,
                "tags": p.tags,
                "ip_blocks": p.ip_blocks,
                "sources": p.sources,
                "related": p.related,
                "arch": p.arch,
                "file_path": p.file_path,
            }
            output.append(d)
        print(json.dumps(output, indent=2, ensure_ascii=False))
        return

    if not results:
        print("No results found.")
        return

    for p in results:
        arch_tag = f" [{p.arch}]" if p.arch else ""
        print(f"## {p.title}{arch_tag}")
        print(f"   id: {p.id}")
        print(f"   type: {p.type}  confidence: {p.confidence}")
        print(f"   tags: {', '.join(p.tags)}")
        print(f"   ip_blocks: {', '.join(p.ip_blocks)}")
        print(f"   file: {p.file_path}")
        if p.source_locator:
            print(f"   locator: {p.source_locator}")
        print()


if __name__ == "__main__":
    main()