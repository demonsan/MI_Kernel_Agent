#!/usr/bin/env python3
"""
validate.py — Validate the mi-kernel-wiki corpus.

Checks:
    - Frontmatter JSON validity
    - Schema compliance (required fields, controlled vocab, types)
    - Unique page IDs (within and across packs)
    - Source and related link validity (references exist)
    - Source classification consistency
    - Counter block reference integrity
    - Null binding awareness
    - Public release gate
    - Manifest/pack integrity
    - Cross-checked requires >=2 distinct sources
    - measured requires performance_claims
    - Analyzer rule packs (load-time invariants, including the D2 invariant:
      a question's default_reason_id must not duplicate a verdict_rule reason)

Usage:
    python scripts/validate.py [--repo-root PATH] [--include-private]
                               [--private-root PATH] [--json]

Exit code: 0 on clean validation, 1 on errors.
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
    load_page, load_pages_from_dir, load_manifest,
    check_public_release, safe_resolve, CLASSIFICATIONS,
    CONFIDENCE_VALUES, PAGE_TYPES, BINDING_STATUSES,
    validate_roots, is_safe_id, is_private_path, resolve_private_root,
)


def validate_corpus(
    public_root: Path,
    private_root: Path | None = None,
) -> tuple[bool, list[str]]:
    """Validate the entire corpus. Returns (passed, errors)."""
    errors: list[str] = []
    all_pages: dict[str, object] = {}    # id -> Page
    page_ids: set[str] = set()
    source_ids: set[str] = set()

    # Validate roots
    try:
        validate_roots(public_root, private_root)
    except ValueError as e:
        errors.append(f"Root validation: {e}")
        return (False, errors)

    # Collect pages
    roots: list[tuple[str, Path]] = [("public", public_root)]
    if private_root:
        roots.append(("private", private_root))

    for label, root in roots:
        wiki_dir = root / "wiki"
        if not wiki_dir.is_dir():
            errors.append(f"{label}: wiki directory not found: {wiki_dir}")
            continue
        try:
            pages = load_pages_from_dir(wiki_dir)
        except Exception as e:
            errors.append(f"{label}: failed to load pages from {wiki_dir}: {e}")
            continue

        for page in pages:
            # Validate safe ID
            if not is_safe_id(page.id):
                errors.append(
                    f"{page.file_path}: unsafe page ID {page.id!r}"
                )
                continue

            # Duplicate ID check (within and across packs)
            if page.id in page_ids:
                errors.append(
                    f"Duplicate page ID {page.id!r}: "
                    f"{page.file_path} vs {all_pages[page.id].file_path}"
                )
                continue
            page_ids.add(page.id)
            all_pages[page.id] = page

            # Schema validation
            for err in page.validate():
                errors.append(f"{page.file_path}: {err}")

            # Classification must match pack classification
            expected_class = "public" if label == "public" else "private"
            if page.classification != expected_class:
                errors.append(
                    f"{page.file_path}: classification {page.classification!r} "
                    f"does not match {label} pack"
                )

            # Track source-type pages
            if page.type == "source":
                source_ids.add(page.id)

            # cross-checked confidence: require >=2 distinct sources
            if page.confidence == "cross-checked":
                if len(page.sources) < 2:
                    errors.append(
                        f"{page.file_path}: confidence='cross-checked' requires "
                        f">=2 distinct source references, got {len(page.sources)}"
                    )

    # Validate manifests
    all_manifest_pages: set[str] = set()
    for label, root in roots:
        manifest_path = root / "data" / "manifest.json"
        if not manifest_path.is_file():
            errors.append(f"{label}: manifest.json not found")
            continue
        try:
            manifest = load_manifest(root)
            for err in manifest.validate():
                errors.append(f"{label} manifest.json: {err}")
            if manifest.classification != label:
                errors.append(
                    f"{label} manifest.json: classification {manifest.classification!r} "
                    f"does not match pack role"
                )
            for pid in manifest.pages:
                if pid not in page_ids:
                    errors.append(f"{label} manifest.json: page {pid!r} not found")
                all_manifest_pages.add(pid)
            for sid in manifest.sources:
                if sid not in page_ids:
                    errors.append(f"{label} manifest.json: source {sid!r} not found")
        except Exception as e:
            errors.append(f"{label} manifest.json: {e}")

    # Check for pages not in any manifest
    for pid in page_ids:
        if pid not in all_manifest_pages:
            page = all_pages[pid]
            errors.append(
                f"{page.file_path}: page {pid!r} not listed in any manifest"
            )

    # Cross-reference validation
    for page in all_pages.values():
        # Source references
        for src_id in page.sources:
            if src_id not in page_ids:
                errors.append(
                    f"{page.file_path}: source reference {src_id!r} "
                    f"not found"
                )
            elif src_id not in source_ids:
                errors.append(
                    f"{page.file_path}: source reference {src_id!r} "
                    f"targets non-source page"
                )

        # Related page references
        for rel_id in page.related:
            if rel_id not in page_ids:
                errors.append(
                    f"{page.file_path}: related page {rel_id!r} not found"
                )

    # Validate PMC data
    for label, root in roots:
        pmc_path = root / "data" / "pmc.json"
        if pmc_path.is_file():
            try:
                pmc_data = json.loads(pmc_path.read_text(encoding="utf-8"))
                _validate_pmc(pmc_data, errors, str(pmc_path), all_pages)
            except Exception as e:
                errors.append(f"{label} pmc.json: {e}")

    # Validate analyzer rule packs (rulepack.py load-time invariants,
    # including the D2 default_reason_id/verdict_rule collision invariant)
    try:
        from lib.analyzer.model import RulePackInvalid
        from lib.analyzer.rulepack import load_rulepack
    except ImportError as e:
        errors.append(f"analyzer import failed: {e}")
    else:
        pack_roots: list[tuple[str, Path]] = [
            ("public", public_root / "data" / "analyzer_rules" / "demo"),
        ]
        if private_root is not None:
            pack_roots.append(("private", private_root / "rules"))
        for label, proot in pack_roots:
            if not proot.is_dir():
                errors.append(f"{label} rule pack not found: {proot}")
                continue
            try:
                load_rulepack(proot)
            except RulePackInvalid as e:
                errors.append(f"{label} rule pack: {e}")
            except Exception as e:
                errors.append(f"{label} rule pack: unexpected failure: {e}")

    # Detect cross-pack duplicate IDs (already caught above, but be explicit)
    if private_root:
        pub_ids = {p.id for p in [pg for pg in all_pages.values()
                   if pg.classification == "public"]}
        priv_ids = {p.id for p in [pg for pg in all_pages.values()
                     if pg.classification == "private"]}
        collisions = pub_ids & priv_ids
        for cid in collisions:
            errors.append(
                f"Cross-pack ID collision: {cid!r} exists in both public and private packs"
            )

    # Publication boundary: with no explicit private root, the validated
    # corpus must contain ZERO private pages and must not have reached into
    # a reserved private area.
    if private_root is None:
        for pid, page in all_pages.items():
            if page.classification == "private":
                errors.append(
                    f"{page.file_path}: private page reached a default "
                    f"(public-only) validation run"
                )
            elif is_private_path(public_root, page.file_path):
                errors.append(
                    f"{page.file_path}: page {pid!r} lies inside a private area "
                    f"but was loaded by a public-only validation run"
                )

    # Public release gate
    passed, gate_errors = check_public_release(public_root)
    errors.extend(gate_errors)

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

            # Null binding awareness
            binding = ctr.get("binding_status", "unknown")
            if binding == "unbound":
                if ctr.get("event_name") is not None:
                    errors.append(
                        f"{source_path}: counter {cid!r}: "
                        f"binding_status=unbound but event_name is not null"
                    )
                if ctr.get("selector") is not None:
                    errors.append(
                        f"{source_path}: counter {cid!r}: "
                        f"binding_status=unbound but selector is not null"
                    )
            elif binding == "bound":
                if ctr.get("event_name") is None:
                    errors.append(
                        f"{source_path}: counter {cid!r}: "
                        f"binding_status=bound but event_name is null"
                    )
                if ctr.get("selector") is None:
                    errors.append(
                        f"{source_path}: counter {cid!r}: "
                        f"binding_status=bound but selector is null"
                    )

            if binding not in BINDING_STATUSES:
                errors.append(f"{source_path}: counter {cid!r}: invalid binding_status {binding!r}")

            # Source refs must reference actual source pages
            for src_ref in ctr.get("source_refs", []):
                if src_ref not in all_pages:
                    errors.append(
                        f"{source_path}: counter {cid!r}: source_ref {src_ref!r} not found"
                    )

    # Check derived metrics reference valid counters
    dm_ids: set[str] = set()
    for dm in pmc_data.get("derived_metrics", []):
        dmid = dm.get("id", "?")
        if dmid in dm_ids:
            errors.append(f"{source_path}: duplicate derived metric id {dmid!r}")
        dm_ids.add(dmid)

        for cr in dm.get("counters_required", []):
            if cr not in counter_ids:
                errors.append(
                    f"{source_path}: derived metric {dmid!r}: "
                    f"references unknown counter {cr!r}"
                )


def main():
    parser = argparse.ArgumentParser(description="Validate mi-kernel-wiki corpus")
    parser.add_argument("--repo-root", default=None, help="Public repo root")
    parser.add_argument("--include-private", action="store_true",
                        help="Include private pack in validation")
    parser.add_argument("--private-root", default=None,
                        help="Private knowledge pack root")
    parser.add_argument("--json", action="store_true", dest="as_json",
                        help="Output results as JSON")

    args = parser.parse_args()

    public_root = Path(args.repo_root) if args.repo_root else _REPO_ROOT

    private_root = None
    if args.include_private:
        priv = resolve_private_root(public_root, args.private_root, opted_in=True)
        if priv:
            private_root = Path(priv)
    else:
        if args.private_root:
            print(
                "Error: --private-root requires --include-private to opt in",
                file=sys.stderr,
            )
            sys.exit(1)

    passed, errors = validate_corpus(public_root, private_root)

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