#!/usr/bin/env python3
"""
get_page.py — Retrieve a specific wiki page by ID or file path.

Usage:
    python scripts/get_page.py PAGE_ID [options]
    python scripts/get_page.py --path PATH [options]

Options:
    --path PATH            Look up by file path instead of ID
    --follow-sources       Also print referenced source pages
    --no-body              Suppress markdown body (metadata only)
    --json                 Output as JSON
    --repo-root PATH       Path to skill root

All content is internal-only. Pages are in wiki/<arch>/ subdirectories.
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
    load_page, load_pages_from_wiki, safe_resolve, Page,
    load_pack,
)


def find_page_by_id(page_id: str, skill_root: Path) -> Page | None:
    """Find a page by ID in the wiki/<arch>/ tree."""
    wiki_dir = skill_root / "wiki"
    if wiki_dir.is_dir():
        for page in load_pages_from_wiki(wiki_dir):
            if page.id == page_id:
                return page
    return None


def find_pages_by_ids(page_ids: list[str], skill_root: Path) -> list[Page]:
    """Find multiple pages by their IDs."""
    result = []
    wiki_dir = skill_root / "wiki"
    if wiki_dir.is_dir():
        for page in load_pages_from_wiki(wiki_dir):
            if page.id in page_ids:
                result.append(page)
    return result


def main():
    from lib.wiki_core import use_utf8_stdio
    use_utf8_stdio()
    parser = argparse.ArgumentParser(
        description="Retrieve a wiki page by ID or path",
    )
    parser.add_argument("page_id", nargs="?", default=None, help="Page ID to retrieve")
    parser.add_argument("--path", default=None, help="File path to load instead of ID lookup")
    parser.add_argument("--follow-sources", action="store_true",
                        help="Also print referenced source pages")
    parser.add_argument("--no-body", action="store_true", help="Suppress body; metadata only")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Output as JSON")
    # Legacy flags
    parser.add_argument("--include-private", action="store_true", help="(legacy, no-op)")
    parser.add_argument("--private-root", default=None, help="(legacy, no-op)")
    parser.add_argument("--repo-root", default=None, help="Path to skill root")

    args = parser.parse_args()

    if not args.page_id and not args.path:
        parser.error("Either PAGE_ID or --path is required")

    skill_root = Path(args.repo_root) if args.repo_root else _SKILL_ROOT

    if args.path:
        try:
            safe_path = safe_resolve(skill_root, args.path)
        except ValueError as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)
        page = load_page(str(safe_path))
    else:
        page = find_page_by_id(args.page_id, skill_root)
        if page is None:
            print(f"Page not found: {args.page_id}", file=sys.stderr)
            sys.exit(1)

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
            "arch": page.arch,
            "file_path": page.file_path,
        }
        if page.source_kind:
            output["source_kind"] = page.source_kind
        if page.source_locator:
            output["source_locator"] = page.source_locator
        if page.source_version:
            output["source_version"] = page.source_version
        if not args.no_body:
            output["body"] = page.body

        if args.follow_sources and page.sources:
            source_pages = []
            for source_id in page.sources:
                src_page = find_page_by_id(source_id, skill_root)
                if src_page:
                    src_entry = {
                        "id": src_page.id,
                        "title": src_page.title,
                        "type": src_page.type,
                        "classification": src_page.classification,
                        "arch": src_page.arch,
                        "source_kind": src_page.source_kind,
                        "source_locator": src_page.source_locator,
                        "source_version": src_page.source_version,
                    }
                    if not args.no_body:
                        src_entry["body_preview"] = src_page.body[:500]
                    source_pages.append(src_entry)
                else:
                    source_pages.append({"id": source_id, "error": "not found"})
            output["referenced_sources"] = source_pages

        print(json.dumps(output, indent=2, ensure_ascii=False))
        return

    # Human-readable output
    arch_tag = f" [{page.arch}]" if page.arch else ""
    print(f"# {page.title}{arch_tag}")
    print(f"id: {page.id}  type: {page.type}  classification: {page.classification}")
    print(f"confidence: {page.confidence}")
    print(f"tags: {', '.join(page.tags)}")
    print(f"ip_blocks: {', '.join(page.ip_blocks)}")
    print(f"sources: {', '.join(page.sources)}")
    print(f"related: {', '.join(page.related)}")
    print(f"arch: {page.arch}")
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
            src_page = find_page_by_id(source_id, skill_root)
            if src_page:
                print(f"\n### Source: {src_page.title}")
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