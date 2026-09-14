#!/usr/bin/env python3
"""
get_page.py — Retrieve a specific wiki page by ID or file path.

Usage:
    python scripts/get_page.py PAGE_ID [options]
    python scripts/get_page.py --path PATH [options]

Options:
    --path PATH            Look up by file path instead of ID
    --follow-sources       Also print referenced source pages (works with --json)
    --no-body              Suppress markdown body (metadata only)
    --json                 Output as JSON
    --include-private      Include private pack in search
    --private-root PATH    Path to private knowledge pack root
    --repo-root PATH       Path to public repo root

Environment:
    MI_KERNEL_KB_ROOT      Path to private knowledge pack root.
                           Env alone does NOT load private; requires --include-private.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _SCRIPT_DIR.parent
sys.path.insert(0, str(_REPO_ROOT))

from lib.wiki_core import (
    load_page, load_pages_from_dir, safe_resolve, Page,
    validate_roots, build_index_from_dirs, load_pack,
    is_private_path, resolve_private_root,
)


def find_page_by_id(
    page_id: str,
    public_root: Path,
    private_root: Path | None = None,
) -> Page | None:
    """Find a page by ID across public and optional private packs."""
    for root in ([public_root] + ([private_root] if private_root else [])):
        wiki_dir = root / "wiki"
        if wiki_dir.is_dir():
            for page in load_pages_from_dir(wiki_dir):
                if page.id == page_id:
                    return page
    return None


def main():
    parser = argparse.ArgumentParser(
        description="Retrieve a wiki page by ID or path",
    )
    parser.add_argument("page_id", nargs="?", default=None,
                        help="Page ID to retrieve")
    parser.add_argument("--path", default=None,
                        help="File path to load instead of ID lookup")
    parser.add_argument("--follow-sources", action="store_true",
                        help="Also print referenced source pages")
    parser.add_argument("--no-body", action="store_true",
                        help="Suppress body; metadata only")
    parser.add_argument("--json", action="store_true", dest="as_json",
                        help="Output as JSON")
    parser.add_argument("--include-private", action="store_true",
                        help="Include private knowledge pack")
    parser.add_argument("--private-root", default=None,
                        help="Path to private knowledge pack root")
    parser.add_argument("--repo-root", default=None,
                        help="Path to public repo root")

    args = parser.parse_args()

    if not args.page_id and not args.path:
        parser.error("Either PAGE_ID or --path is required")

    public_root = Path(args.repo_root) if args.repo_root else _REPO_ROOT

    private_root = None
    if args.include_private:
        priv = resolve_private_root(public_root, args.private_root, opted_in=True)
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
        if args.private_root:
            print(
                "Error: --private-root requires --include-private to opt in",
                file=sys.stderr,
            )
            sys.exit(1)

    # Validate roots are disjoint
    try:
        validate_roots(public_root, private_root)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    # Load page
    if args.path:
        # --path must be a relative path within the public root
        # Absolute path rejected unless in valid root
        safe_path = safe_resolve(public_root, args.path)
        # A path under the in-repo private area resolves INSIDE the public
        # root, so containment alone would let it through. Gate it on the
        # private-area predicate before the page is ever read.
        if is_private_path(public_root, safe_path) and not args.include_private:
            print(
                "Error: page is in the private knowledge area but "
                "--include-private not set. Use --include-private to access "
                "private pages.",
                file=sys.stderr,
            )
            sys.exit(1)
        page = load_page(str(safe_path))
        # Never return a private-classified page without opt-in, wherever it lives.
        if page.classification == "private" and not args.include_private:
            print(
                "Error: page is classified private but --include-private not set.",
                file=sys.stderr,
            )
            sys.exit(1)
        # Verify the page is actually within a valid root
        page_path = Path(page.file_path)
        is_private = is_private_path(public_root, page_path)
        try:
            page_path.relative_to(public_root)
        except ValueError:
            if private_root:
                try:
                    page_path.relative_to(private_root)
                    is_private = True
                    # But private pages via --path without --include-private?
                    if not args.include_private:
                        print(
                            "Error: page is in private pack but --include-private not set. "
                            "Use --include-private to access private pages.",
                            file=sys.stderr,
                        )
                        sys.exit(1)
                except ValueError:
                    print(
                        f"Error: page path {page.file_path} is not within "
                        f"public or private root", file=sys.stderr,
                    )
                    sys.exit(1)
    else:
        # Check for duplicate IDs across packs
        public_pages = {}
        wiki_dir = public_root / "wiki"
        if wiki_dir.is_dir():
            for p in load_pages_from_dir(wiki_dir):
                if p.id == args.page_id:
                    public_pages[p.id] = p

        private_pages = {}
        if private_root:
            priv_dir = private_root / "wiki"
            if priv_dir.is_dir():
                for p in load_pages_from_dir(priv_dir):
                    if p.id == args.page_id:
                        private_pages[p.id] = p

        # If ID exists in both packs, that's a collision error
        if public_pages and private_pages:
            print(
                f"Error: page ID {args.page_id!r} exists in both public and private packs. "
                f"This is a collision that must be resolved.",
                file=sys.stderr,
            )
            sys.exit(1)

        page = public_pages.get(args.page_id) or private_pages.get(args.page_id)
        if page is None:
            print(f"Page not found: {args.page_id}", file=sys.stderr)
            sys.exit(1)

    private_marker = " [PRIVATE]" if page.classification == "private" else ""

    if args.as_json:
        output = {
            "id": page.id,
            "title": page.title,
            "type": page.type,
            "classification": page.classification,
            "confidence": page.confidence,
            "tags": page.tags,
            "ip_blocks": page.ip_blocks,
            "sources": page.sources,
            "related": page.related,
            "file_path": page.file_path,
        }
        if page.source_kind:
            output["source_kind"] = page.source_kind
        if page.source_locator:
            output["source_locator"] = page.source_locator
        if page.source_version:
            output["source_version"] = page.source_version
        if page.classification == "private":
            output["classification_marker"] = "[PRIVATE]"
        if not args.no_body:
            output["body"] = page.body

        # --follow-sources WITH --json
        if args.follow_sources and page.sources:
            source_pages = []
            for source_id in page.sources:
                src_page = find_page_by_id(source_id, public_root, private_root)
                if src_page:
                    src_entry = {
                        "id": src_page.id,
                        "title": src_page.title,
                        "type": src_page.type,
                        "classification": src_page.classification,
                        "source_kind": src_page.source_kind,
                        "source_locator": src_page.source_locator,
                        "source_version": src_page.source_version,
                    }
                    if src_page.classification == "private":
                        src_entry["classification_marker"] = "[PRIVATE]"
                    if not args.no_body:
                        src_entry["body_preview"] = src_page.body[:500]
                    source_pages.append(src_entry)
                else:
                    source_pages.append({"id": source_id, "error": "not found"})
            output["referenced_sources"] = source_pages

        print(json.dumps(output, indent=2, ensure_ascii=False))
        return

    # Human-readable output
    print(f"# {page.title}{private_marker}")
    print(f"id: {page.id}  type: {page.type}  classification: {page.classification}")
    print(f"confidence: {page.confidence}")
    print(f"tags: {', '.join(page.tags)}")
    print(f"ip_blocks: {', '.join(page.ip_blocks)}")
    print(f"sources: {', '.join(page.sources)}")
    print(f"related: {', '.join(page.related)}")
    print(f"file: {page.file_path}")
    if page.source_locator:
        print(f"source_locator: {page.source_locator}")
    if page.source_version:
        print(f"source_version: {page.source_version}")
    print()

    if not args.no_body:
        print(page.body)
        print()

    if args.follow_sources and page.sources:
        print("--- Referenced Sources ---")
        for source_id in page.sources:
            src_page = find_page_by_id(source_id, public_root, private_root)
            if src_page:
                src_marker = " [PRIVATE]" if src_page.classification == "private" else ""
                print(f"\n### Source: {src_page.title}{src_marker}")
                print(f"id: {src_page.id}  type: {src_page.type}")
                if src_page.source_kind:
                    print(f"kind: {src_page.source_kind}")
                if src_page.source_locator:
                    print(f"locator: {src_page.source_locator}")
                if src_page.source_version:
                    print(f"version: {src_page.source_version}")
                if not args.no_body:
                    print(src_page.body[:500])
            else:
                print(f"\n### Source: {source_id} (not found)")


if __name__ == "__main__":
    main()