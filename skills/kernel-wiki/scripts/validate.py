#!/usr/bin/env python3
"""
validate.py — Validate the kernel-wiki corpus.

Checks:
    - Frontmatter JSON validity
    - Schema compliance (required fields, controlled vocab, types)
    - Unique page IDs
    - Source and related link validity (references exist)
    - Counter block reference integrity
    - Null binding awareness
    - Manifest/pack integrity
    - Arch partition integrity (page arch matches directory)
    - Cross-checked requires >=2 distinct sources
    - measured requires performance_claims
    - Analyzer rule packs (load-time invariants)

Usage:
    python scripts/validate.py [--repo-root PATH] [--json]

Exit code: 0 on clean validation, 1 on errors.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
_SKILL_ROOT = _SCRIPT_DIR.parent
sys.path.insert(0, str(_SKILL_ROOT))

from lib.wiki_core import (
    load_page, load_pages_from_wiki, load_manifest,
    safe_resolve, CLASSIFICATIONS,
    CONFIDENCE_VALUES, PAGE_TYPES, BINDING_STATUSES,
    is_safe_id, KNOWN_ARCHES, _infer_arch_from_path,
)


_MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


def _iter_markdown_files(skill_root: Path):
    """Markdown files whose body links are validated: wiki pages, root docs, queries."""
    wiki_dir = skill_root / "wiki"
    if wiki_dir.is_dir():
        yield from sorted(wiki_dir.rglob("*.md"))
    for name in ("index.md", "README.md", "SKILL.md"):
        p = skill_root / name
        if p.is_file():
            yield p
    queries_dir = skill_root / "queries"
    if queries_dir.is_dir():
        yield from sorted(queries_dir.glob("*.md"))


def _markdown_links(md_file: Path):
    """Yield (lineno, link-target) for each relative .md link in the file body."""
    try:
        lines = md_file.read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for lineno, line in enumerate(lines, 1):
        for m in _MD_LINK_RE.finditer(line):
            target = m.group(1).split("#")[0]
            if not target or re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target):
                continue  # external URL or anchor-only
            if target.endswith(".md"):
                yield lineno, target


def validate_corpus(skill_root: Path) -> tuple[bool, list[str]]:
    """Validate the entire corpus. Returns (passed, errors)."""
    errors: list[str] = []
    all_pages: dict[str, object] = {}
    page_ids: set[str] = set()
    source_ids: set[str] = set()

    wiki_dir = skill_root / "wiki"
    if not wiki_dir.is_dir():
        errors.append(f"wiki directory not found: {wiki_dir}")
        return (False, errors)

    try:
        pages = load_pages_from_wiki(wiki_dir)
    except Exception as e:
        errors.append(f"Failed to load pages from {wiki_dir}: {e}")
        return (False, errors)

    for page in pages:
        if not is_safe_id(page.id):
            errors.append(f"{page.file_path}: unsafe page ID {page.id!r}")
            continue

        if page.id in page_ids:
            errors.append(f"Duplicate page ID {page.id!r}: {page.file_path}")
            continue
        page_ids.add(page.id)
        all_pages[page.id] = page

        for err in page.validate():
            errors.append(f"{page.file_path}: {err}")

        # Arch partition integrity: page arch must match directory
        inferred = _infer_arch_from_path(page.file_path, wiki_dir)
        if inferred and page.arch != inferred:
            errors.append(
                f"{page.file_path}: arch field={page.arch!r} but file is under wiki/{inferred}/"
            )

        if page.type == "source":
            source_ids.add(page.id)

        if page.confidence == "cross-checked":
            if len(page.sources) < 2:
                errors.append(
                    f"{page.file_path}: confidence='cross-checked' requires "
                    f">=2 distinct source references, got {len(page.sources)}"
                )

    # Validate manifest
    manifest_path = skill_root / "data" / "manifest.json"
    if not manifest_path.is_file():
        errors.append("manifest.json not found")
    else:
        try:
            manifest = load_manifest(skill_root)
            for err in manifest.validate():
                errors.append(f"manifest.json: {err}")
            for pid in manifest.pages:
                if pid not in page_ids:
                    errors.append(f"manifest.json: page {pid!r} not found")
            for sid in manifest.sources:
                if sid not in page_ids:
                    errors.append(f"manifest.json: source {sid!r} not found")
            for pid in page_ids:
                if pid not in set(manifest.pages):
                    page = all_pages[pid]
                    errors.append(f"{page.file_path}: page {pid!r} not listed in manifest")
        except Exception as e:
            errors.append(f"manifest.json: {e}")

    # Cross-reference validation
    for page in all_pages.values():
        for src_id in page.sources:
            if src_id not in page_ids:
                errors.append(f"{page.file_path}: source reference {src_id!r} not found")
            elif src_id not in source_ids:
                errors.append(f"{page.file_path}: source reference {src_id!r} targets non-source page")
        for rel_id in page.related:
            if rel_id not in page_ids:
                errors.append(f"{page.file_path}: related page {rel_id!r} not found")

    # Body-link validation: frontmatter ids are checked above; markdown body
    # links were not, and a full sweep of the corpus found them broken in
    # generated navigation files. Resolve every [text](path.md) link against
    # the filesystem. External URLs are skipped.
    for md_file in _iter_markdown_files(skill_root):
        for lineno, target in _markdown_links(md_file):
            resolved = (md_file.parent / target).resolve()
            if not resolved.is_file():
                errors.append(
                    f"{md_file}:{lineno}: broken body link -> {target}"
                )

    # Validate PMC data
    pmc_path = skill_root / "data" / "pmc.json"
    if pmc_path.is_file():
        try:
            pmc_data = json.loads(pmc_path.read_text(encoding="utf-8"))
            _validate_pmc(pmc_data, errors, str(pmc_path), all_pages)
        except Exception as e:
            errors.append(f"pmc.json: {e}")

    # Validate analyzer rule pack
    rules_dir = skill_root / "rules"
    if rules_dir.is_dir():
        try:
            from lib.analyzer.model import RulePackInvalid
            from lib.analyzer.rulepack import load_rulepack
            try:
                load_rulepack(rules_dir)
            except RulePackInvalid as e:
                errors.append(f"rule pack: {e}")
            except Exception as e:
                errors.append(f"rule pack: unexpected failure: {e}")
        except ImportError as e:
            errors.append(f"analyzer import failed: {e}")

    return (len(errors) == 0, errors)


def _validate_pmc(pmc_data: dict, errors: list[str], source_path: str,
                  all_pages: dict[str, object]):
    """Validate pmc.json structure."""
    if "blocks" not in pmc_data:
        errors.append(f"{source_path}: missing 'blocks' key")
        return

    counter_ids: set[str] = set()
    block_ids: set[str] = set()

    for block in pmc_data.get("blocks", []):
        bid = block.get("id", "?")
        if bid in block_ids:
            errors.append(f"{source_path}: duplicate block id {bid!r}")
        block_ids.add(bid)

        budget = block.get("register_budget")
        if budget is not None and not isinstance(budget, int):
            errors.append(f"{source_path}: block {bid}: register_budget must be int")
        if budget is not None and budget < 0:
            errors.append(f"{source_path}: block {bid}: register_budget must be non-negative")

        block_binding = block.get("binding_status", "unknown")
        if block_binding not in BINDING_STATUSES:
            errors.append(f"{source_path}: block {bid}: invalid binding_status {block_binding!r}")

        for ctr in block.get("counters", []):
            cid = ctr.get("id", "?")
            if cid in counter_ids:
                errors.append(f"{source_path}: duplicate counter id {cid!r}")
            counter_ids.add(cid)

            binding = ctr.get("binding_status", "unknown")
            if binding == "unbound":
                if ctr.get("event_name") is not None:
                    errors.append(f"{source_path}: counter {cid!r}: binding_status=unbound but event_name is not null")
                if ctr.get("selector") is not None:
                    errors.append(f"{source_path}: counter {cid!r}: binding_status=unbound but selector is not null")
            elif binding == "bound":
                if ctr.get("event_name") is None:
                    errors.append(f"{source_path}: counter {cid!r}: binding_status=bound but event_name is null")
                if ctr.get("selector") is None:
                    errors.append(f"{source_path}: counter {cid!r}: binding_status=bound but selector is null")

            if binding not in BINDING_STATUSES:
                errors.append(f"{source_path}: counter {cid!r}: invalid binding_status {binding!r}")

            for src_ref in ctr.get("source_refs", []):
                if src_ref not in all_pages:
                    errors.append(f"{source_path}: counter {cid!r}: source_ref {src_ref!r} not found")

    dm_ids: set[str] = set()
    for dm in pmc_data.get("derived_metrics", []):
        dmid = dm.get("id", "?")
        if dmid in dm_ids:
            errors.append(f"{source_path}: duplicate derived metric id {dmid!r}")
        dm_ids.add(dmid)

        for cr in dm.get("counters_required", []):
            if cr not in counter_ids:
                errors.append(f"{source_path}: derived metric {dmid!r}: references unknown counter {cr!r}")


def main():
    from lib.wiki_core import use_utf8_stdio
    use_utf8_stdio()
    parser = argparse.ArgumentParser(description="Validate kernel-wiki corpus")
    parser.add_argument("--repo-root", default=None, help="Skill root")
    parser.add_argument("--include-private", action="store_true", help="(legacy, no-op)")
    parser.add_argument("--private-root", default=None, help="(legacy, no-op)")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Output results as JSON")

    args = parser.parse_args()

    skill_root = Path(args.repo_root) if args.repo_root else _SKILL_ROOT

    passed, errors = validate_corpus(skill_root)

    if args.as_json:
        print(json.dumps({
            "passed": passed,
            "error_count": len(errors),
            "errors": errors,
        }, indent=2, ensure_ascii=False))
    else:
        if passed:
            print("[OK] Validation passed: no errors found.")
        else:
            print(f"[FAIL] Validation failed: {len(errors)} error(s):")
            for err in errors:
                print(f"  - {err}")

    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()