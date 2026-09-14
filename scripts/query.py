#!/usr/bin/env python3
"""
query.py — Query against the mi-kernel-wiki corpus.

Usage:
    python scripts/query.py [QUERY] [options]

    QUERY can be a phrase or set of keywords. If omitted with filters,
    filters still apply. Empty query with --all lists everything.
    Empty query without filters returns [].

Options:
    --ip IP_BLOCK          Filter by IP block (case-insensitive EXACT match)
    --symptom SYMPTOM      Search for symptom keywords in body/title
    --type TYPE            Filter by page type
    --tag TAG              Filter by exact tag
    --limit N              Maximum results (default: 20, must be positive)
    --all                  Include ALL pages even with empty query
    --json                 Output as JSON
    --paths-only           Output only file paths
    --include-private      Include private pack. Resolution order:
                           --private-root > MI_KERNEL_KB_ROOT > in-repo
                           knowledge-private/
    --private-root PATH    Path to private knowledge pack root
    --repo-root PATH       Path to the mi-kernel-wiki repo root

Environment:
    MI_KERNEL_KB_ROOT      Path to private knowledge pack root.
                           Env alone DOES NOT load private; requires --include-private.

Opt-in boundary:
    The private pack now ships inside this repo at knowledge-private/, so it
    is discoverable with no environment variable. Discovery is not access:
    without --include-private the default scope stays public-only and zero
    private pages are returned.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

# Ensure lib/ is on the path
_SCRIPT_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _SCRIPT_DIR.parent
sys.path.insert(0, str(_REPO_ROOT))

from lib.wiki_core import (
    build_index_from_dirs, Page, validate_roots, resolve_private_root,
)


def auto_repo_root() -> Path:
    """Auto-detect repo root from script location."""
    return _REPO_ROOT


def main():
    parser = argparse.ArgumentParser(
        description="Query the mi-kernel-wiki corpus",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "query", nargs="?", default="",
        help="Query phrase or keywords"
    )
    parser.add_argument("--ip", default=None, help="Filter by IP block (exact match)")
    parser.add_argument("--symptom", default=None, help="Search symptom in body/title")
    parser.add_argument("--type", dest="page_type", default=None,
                        help="Filter by page type")
    parser.add_argument("--tag", default=None, help="Filter by exact tag")
    parser.add_argument("--limit", type=int, default=20, help="Max results (positive int)")
    parser.add_argument("--all", action="store_true", dest="show_all",
                        help="Include all pages even with empty query")
    parser.add_argument("--json", action="store_true", dest="as_json",
                        help="Output as JSON")
    parser.add_argument("--paths-only", action="store_true",
                        help="Output only file paths")
    parser.add_argument("--include-private", action="store_true",
                        help="Include private knowledge pack")
    parser.add_argument("--private-root", default=None,
                        help="Path to private knowledge pack root")
    parser.add_argument("--repo-root", default=None,
                        help="Path to public repo root")

    args = parser.parse_args()

    # Validate limit
    if args.limit < 1:
        print("Error: --limit must be a positive integer", file=sys.stderr)
        sys.exit(1)

    # Resolve roots
    public_root = Path(args.repo_root) if args.repo_root else auto_repo_root()
    if not public_root.is_dir():
        print(f"Error: public repo root not found: {public_root}", file=sys.stderr)
        sys.exit(1)

    private_root = None
    if args.include_private:
        priv = resolve_private_root(
            public_root, args.private_root, opted_in=True
        )
        if not priv:
            print(
                "Error: --include-private found no private pack: pass "
                "--private-root, set MI_KERNEL_KB_ROOT, or place the pack in "
                "the in-repo knowledge-private/ directory",
                file=sys.stderr,
            )
            sys.exit(1)
        private_root = Path(priv)
        if not private_root.is_dir():
            print(f"Error: private root not found: {private_root}", file=sys.stderr)
            sys.exit(1)
    else:
        # --private-root without --include-private is an error
        if args.private_root:
            print(
                "Error: --private-root requires --include-private to opt into "
                "loading private data. Set --include-private explicitly.",
                file=sys.stderr,
            )
            sys.exit(1)
        # Neither MI_KERNEL_KB_ROOT nor the in-repo knowledge-private/ pack
        # can pull private content in without --include-private. Discovery is
        # not opt-in; returning private pages is.

    # Validate roots (containment + opt-in model)
    try:
        validate_roots(public_root, private_root)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    # Determine classification filter
    classification = None if args.include_private else "public"

    # Determine if empty query should still search
    query_text = args.query
    if not query_text and not args.ip and not args.symptom and not args.page_type and not args.tag:
        if args.show_all:
            # With --all, use a wildcard concept; we pass query="" but
            # the index needs a way to know to show everything.
            # Use page_type as a wildcard by not setting it
            pass  # Will show all public pages regardless
        else:
            # Empty query, no filters, no --all → return nothing
            if args.as_json:
                print(json.dumps([], indent=2, ensure_ascii=False))
                return
            print("No results found.")
            return

    # Build index and search
    try:
        idx = build_index_from_dirs(public_root, private_root)
    except ValueError as e:
        print(f"Error loading index: {e}", file=sys.stderr)
        sys.exit(1)

    results = idx.search(
        query=query_text,
        ip=args.ip,
        symptom=args.symptom,
        page_type=args.page_type,
        tag=args.tag,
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
                "file_path": p.file_path,
            }
            if p.classification == "private":
                d["classification_marker"] = "[PRIVATE]"
                if p.source_locator:
                    d["source_locator"] = p.source_locator
            output.append(d)
        print(json.dumps(output, indent=2, ensure_ascii=False))
        return

    # Human-readable output
    if not results:
        print("No results found.")
        return

    for p in results:
        private_marker = " [PRIVATE]" if p.classification == "private" else ""
        print(f"## {p.title}{private_marker}")
        print(f"   id: {p.id}")
        print(f"   type: {p.type}  confidence: {p.confidence}")
        print(f"   tags: {', '.join(p.tags)}")
        print(f"   ip_blocks: {', '.join(p.ip_blocks)}")
        print(f"   file: {p.file_path}")
        if p.classification == "private":
            print(f"   sources: {', '.join(p.sources)}")
            if p.source_locator:
                print(f"   locator: {p.source_locator}")
        print()


if __name__ == "__main__":
    main()