#!/usr/bin/env python3
"""
install.py — Install mi-kernel-wiki as a coding-agent skill into aiter.

Installs to: <aiter-root>/.claude/skills/mi-kernel-wiki/

Usage:
    python scripts/install.py --aiter-root PATH [--dry-run]
    python scripts/install.py --aiter-root PATH --uninstall [--dry-run]

Safety:
    - Only PUBLIC allowlisted files are copied.
    - NEVER copies private packs, local config, .git, secrets, caches.
    - The in-repo private knowledge area (knowledge-private/) is explicitly
      DENIED: at import time against the allowlist, again per-entry during
      collection, and again when resolving source paths.
    - REFUSES invalid aiter target (not just warning).
    - REFUSES any nonempty existing destination WITHOUT receipt.
    - REFUSES source paths outside repo.
    - REFUSES symlink/junction on aiter .claude/skills, destination, or receipt.
    - --dry-run exercises SAME preflight checks, no writes.
    - Stage install in validated target parent after checks.
    - Uninstall strictly validates receipt fields, rejects traversal/abs path.
    - Preflight ALL checks before any deletion; fail with ZERO mutation.
    - No auto-update in v0.1.
    - Include LICENSE in source allowlist.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

_SCRIPT_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _SCRIPT_DIR.parent
sys.path.insert(0, str(_REPO_ROOT))

from lib.wiki_core import (
    check_public_release, safe_resolve, _is_symlink_or_reparse,
    PRIVATE_AREA_NAMES, is_private_path, private_area_roots,
)

# -- Release denylist: paths that may NEVER be distributed ------------
#
# The private knowledge pack now lives INSIDE this repo (see
# PRIVATE_AREA_NAMES). Containment is only as good as the deny rule that
# backs it, so the private area is denied three times over:
#   1. statically, at import time, against the allowlist itself;
#   2. per-entry, while collecting files to install;
#   3. by refusing to even stat a source path inside a private area.
RELEASE_DENY_PREFIXES: tuple[str, ...] = tuple(
    f"{name}/" for name in PRIVATE_AREA_NAMES
)


def is_denied_release_path(rel_path: str) -> bool:
    """True when *rel_path* is inside a reserved private area (never installable)."""
    clean = rel_path.replace("\\", "/").lstrip("./")
    if clean in PRIVATE_AREA_NAMES:
        return True
    return any(clean.startswith(prefix) for prefix in RELEASE_DENY_PREFIXES)

# -- Release manifest: only these files are distributed --------------

RELEASE_ALLOWLIST = [
    # Root skill files
    "SKILL.md",
    "README.md",
    "AGENTS.md",
    "index.md",
    "LICENSE",

    # Reference docs
    "references/schema.md",
    "references/primer.md",
    "references/examples.md",
    "references/aiter-integration.md",

    # Analyzer contracts (vendor-neutral)
    "references/analyzer/CAPTURE_CONTRACT.md",
    "references/analyzer/capture.schema.json",
    "references/analyzer/TIME_ATTRIBUTION_MODEL.md",
    "references/analyzer/UNIT_CONVERSION_RULES.md",
    "references/analyzer/OBSERVABILITY_MATRIX.md",
    "references/analyzer/observability.schema.json",
    "references/analyzer/OPTIMIZATION_TARGETS.md",
    "references/analyzer/rulepack.schema.json",
    "references/analyzer/ENGINE_INTERFACE.md",

    # Public wiki pages
    "wiki/demo-gpu-overview.md",
    "wiki/demo-memory-hierarchy.md",
    "wiki/demo-compute-unit.md",
    "wiki/demo-pmc-basics.md",
    "wiki/demo-pmc-block-spec.md",
    "wiki/demo-tdm-overview.md",
    "wiki/demo-divergence-patterns.md",
    "wiki/demo-instruction-basics.md",
    "wiki/demo-l1-cache.md",
    "wiki/demo-l2-cache.md",
    "wiki/demo-coalescing-pattern.md",
    "wiki/demo-ref-card.md",
    "wiki/demo-aiter-integration.md",

    # Data files
    "data/manifest.json",
    "data/pmc.json",

    # Analyzer demo rule pack (public, synthetic DEMO-IP data)
    "data/analyzer_rules/demo/manifest.json",
    "data/analyzer_rules/demo/signals.json",
    "data/analyzer_rules/demo/metrics.json",
    "data/analyzer_rules/demo/questions.json",
    "data/analyzer_rules/demo/guardrails.json",

    # Query indices (generated markdown)
    "queries/by-ip.md",
    "queries/by-symptom.md",
    "queries/by-technique.md",
    "queries/by-source.md",

    # Scripts
    "scripts/query.py",
    "scripts/get_page.py",
    "scripts/pmc_plan.py",
    "scripts/validate.py",
    "scripts/build_indices.py",
    "scripts/repo_status.py",
    "scripts/install.py",
    "scripts/analyze.py",
    "scripts/capture_check.py",

    # Library
    "lib/__init__.py",
    "lib/wiki_core.py",

    # Analyzer engine (vendor-neutral; rule packs are DATA)
    "lib/analyzer/__init__.py",
    "lib/analyzer/model.py",
    "lib/analyzer/schema.py",
    "lib/analyzer/capture_io.py",
    "lib/analyzer/rulepack.py",
    "lib/analyzer/scope.py",
    "lib/analyzer/convert.py",
    "lib/analyzer/guardrails.py",
    "lib/analyzer/observability.py",
    "lib/analyzer/metrics.py",
    "lib/analyzer/targets.py",
    "lib/analyzer/report.py",
    "lib/analyzer/ingest.py",

    # NOTE: tests/ is deliberately NOT distributed. The suites are internal
    # artifacts: tests/test_analyzer_cli.py carries a denylist of internal
    # device codenames (used to assert their ABSENCE from the engine), and
    # shipping that list would publish the very strings it exists to guard.
    # Tests are run from this repo, never from an installed skill.
]

# Validate the allowlist itself: no traversal, no absolute paths, no forbidden patterns
for _rel in RELEASE_ALLOWLIST:
    _clean = _rel.replace("\\", "/")
    if _clean.startswith("/") or ".." in _clean:
        raise SystemExit(f"FATAL: Invalid allowlist entry: {_rel}")
    if _clean.lower().endswith(('.pdf', '.pptx', '.docx', '.xlsx', '.doc', '.ppt', '.xls')):
        raise SystemExit(f"FATAL: Forbidden file type in allowlist: {_rel}")
    if is_denied_release_path(_clean):
        raise SystemExit(
            f"FATAL: Private-area path in RELEASE_ALLOWLIST: {_rel}. "
            f"Files under {PRIVATE_AREA_NAMES} are never distributed."
        )


def sha256_hex(path: Path) -> str:
    """Compute SHA-256 hex digest of a file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def write_receipt(dest_root: Path, files: dict[str, str]):
    """Write installation receipt: {relative_path: sha256}."""
    receipt_dir = dest_root / ".mi-kernel-wiki"
    receipt_dir.mkdir(parents=True, exist_ok=True)
    receipt_path = receipt_dir / "install_receipt.json"
    payload = {
        "version": "0.1",
        "schema": 1,
        "root": str(dest_root.resolve()),
        "id": "mi-kernel-wiki",
        "files": files,
    }
    receipt_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def read_receipt(dest_root: Path) -> dict[str, Any] | None:
    """Read installation receipt if it exists, validate schema."""
    receipt_path = dest_root / ".mi-kernel-wiki" / "install_receipt.json"
    if not receipt_path.is_file():
        return None
    if _is_symlink_or_reparse(receipt_path):
        raise ValueError(f"Receipt path is a symlink/reparse point: {receipt_path}")
    data = json.loads(receipt_path.read_text(encoding="utf-8"))
    # Validate receipt schema
    if not isinstance(data, dict):
        raise ValueError("Receipt is not a JSON object")
    if data.get("version") != "0.1":
        raise ValueError(f"Unknown receipt version: {data.get('version')}")
    if data.get("schema") != 1:
        raise ValueError(f"Unknown receipt schema: {data.get('schema')}")
    if data.get("id") != "mi-kernel-wiki":
        raise ValueError(f"Receipt id mismatch: {data.get('id')}")
    files = data.get("files", {})
    if not isinstance(files, dict):
        raise ValueError("Receipt files is not a dict")
    # Validate all file entries
    for rel_path, file_hash in files.items():
        if not isinstance(rel_path, str) or not rel_path:
            raise ValueError(f"Invalid receipt file entry: {rel_path!r}")
        if not isinstance(file_hash, str) or len(file_hash) != 64:
            raise ValueError(f"Invalid receipt hash for {rel_path!r}")
        # No traversal, no absolute paths in receipt
        clean = rel_path.replace("\\", "/")
        if clean.startswith("/") or ".." in clean:
            raise ValueError(f"Path traversal in receipt: {rel_path!r}")
    return files


def detect_aiter(aiter_root: Path) -> bool:
    """
    Detect aiter installation without importing torch or aiter.
    Checks: aiter_root/setup.py exists AND aiter_root/aiter/ directory exists.
    """
    if not aiter_root.is_dir():
        return False
    setup_py = aiter_root / "setup.py"
    aiter_dir = aiter_root / "aiter"
    return setup_py.is_file() and aiter_dir.is_dir()


def _validate_source_paths(repo_root: Path) -> None:
    """Ensure all source paths are within the repo root and outside private areas."""
    for rel_path in RELEASE_ALLOWLIST:
        src = repo_root / rel_path
        try:
            src.resolve().relative_to(repo_root.resolve())
        except ValueError:
            raise ValueError(f"Source path outside repo: {rel_path} -> {src.resolve()}")
        if is_denied_release_path(rel_path) or is_private_path(repo_root, src):
            raise ValueError(
                f"Source path inside private area (never installable): {rel_path}"
            )


def install(
    repo_root: Path,
    aiter_root: Path,
    dry_run: bool = False,
) -> tuple[bool, list[str]]:
    """
    Install public allowlisted files to aiter skill directory.

    Returns (success, log_messages).
    """
    log: list[str] = []

    # Verify repo root
    if not repo_root.is_dir():
        return False, [f"Repo root not found: {repo_root}"]
    if _is_symlink_or_reparse(repo_root):
        return False, [f"Repo root is symlink/reparse: {repo_root}"]

    # Verify aiter — REFUSE invalid target
    if not detect_aiter(aiter_root):
        return False, [
            f"ERROR: {aiter_root} does not appear to be an aiter root "
            f"(setup.py + aiter/ not found). Refusing to install."
        ]
    if _is_symlink_or_reparse(aiter_root):
        return False, [f"aiter root is symlink/reparse: {aiter_root}"]

    # Verify source paths are within repo
    try:
        _validate_source_paths(repo_root)
    except ValueError as e:
        return False, [f"ERROR: {e}"]

    # Check public release gate
    passed, gate_errors = check_public_release(repo_root)
    if not passed:
        log.append("ERROR: Public release gate failed:")
        log.extend(f"  - {e}" for e in gate_errors)
        return False, log
    log.append("[OK] Public release gate passed")

    # Report (do not install) any in-repo private area, so the exclusion is visible.
    for area in private_area_roots(repo_root):
        log.append(
            f"[OK] Private area excluded from release: {area.name}/ "
            f"(denied by RELEASE_DENY_PREFIXES)"
        )

    # Build skill destination
    skills_dir = aiter_root / ".claude" / "skills"
    dest_root = skills_dir / "mi-kernel-wiki"

    # Check for symlink/junction on .claude/skills/destination or receipt
    for check_path in (skills_dir, dest_root):
        if check_path.exists() and _is_symlink_or_reparse(check_path):
            return False, [
                f"ERROR: Destination path is symlink/reparse: {check_path}"
            ]

    # Check existing destination
    if dest_root.exists():
        receipt = read_receipt(dest_root)
        if receipt:
            log.append(f"Found existing installation with receipt ({len(receipt)} files)")
            # Verify all hashes match and no unknown files present
            all_ok = True
            for rel_path, expected_hash in receipt.items():
                fpath = dest_root / rel_path
                if not fpath.is_file():
                    log.append(f"  Missing file from receipt: {rel_path}")
                    all_ok = False
                    continue
                try:
                    actual = sha256_hex(fpath)
                    if actual != expected_hash:
                        log.append(f"  Modified file: {rel_path}")
                        all_ok = False
                except OSError:
                    log.append(f"  Cannot read file: {rel_path}")
                    all_ok = False

            # Check for unknown files
            for f in dest_root.rglob("*"):
                if f.is_file() and ".mi-kernel-wiki" not in f.parts:
                    rel = str(f.relative_to(dest_root)).replace("\\", "/")
                    if rel not in receipt:
                        log.append(f"  Unknown file: {rel}")
                        all_ok = False

            if all_ok:
                log.append("Existing installation is intact — no-op.")
                return True, log
            else:
                return False, log + [
                    "ERROR: Existing installation has been modified or has extra files. "
                    "Uninstall first or remove the destination manually."
                ]
        else:
            return False, [
                f"ERROR: Destination exists without mi-kernel-wiki receipt: {dest_root}. "
                f"Refusing to overwrite non-mi-kernel-wiki content. "
                f"Remove {dest_root} manually or use --uninstall if this was a prior install."
            ]

    # Collect files to install
    files_to_install: dict[str, str] = {}  # relative_path -> source_abs
    missing_files: list[str] = []

    for rel_path in RELEASE_ALLOWLIST:
        src = repo_root / rel_path
        # Hard deny: never copy anything out of a reserved private area.
        if is_denied_release_path(rel_path) or is_private_path(repo_root, src):
            log.append(f"ERROR: Private-area path in allowlist: {rel_path}")
            return False, log
        if not src.is_file():
            missing_files.append(rel_path)
            continue
        if _is_symlink_or_reparse(src):
            log.append(f"ERROR: Source is symlink/reparse: {rel_path}")
            return False, log

        # Verify file classification (quick check)
        if rel_path.endswith(".md") and "wiki" in rel_path:
            content = src.read_text(encoding="utf-8")
            if '"classification": "private"' in content or (
                '"classification":"private"' in content
            ):
                log.append(f"ERROR: Private page in allowlist: {rel_path}")
                return False, log

        files_to_install[rel_path] = str(src)

    if missing_files:
        # Check if any missing file is critical (not optional)
        critical_missing = [m for m in missing_files
                          if not m.startswith("tests/")]
        if critical_missing:
            log.append(f"ERROR: Missing required files: {critical_missing}")
            return False, log
        log.append(f"Note: {len(missing_files)} optional files not found")

    log.append(f"Preparing to install {len(files_to_install)} files to {dest_root}")

    if dry_run:
        log.append("--- DRY RUN — no filesystem changes ---")
        log.append("Would create: " + str(dest_root))
        for rel_path, src in sorted(files_to_install.items()):
            log.append(f"  Would copy: {rel_path} -> {dest_root / rel_path}")
        log.append(f"Would write receipt with {len(files_to_install)} entries")
        return True, log

    # Stage install — validate parent directory
    skills_dir.mkdir(parents=True, exist_ok=True)
    if _is_symlink_or_reparse(skills_dir):
        return False, [f"ERROR: skills directory is symlink/reparse after creation: {skills_dir}"]

    # Perform installation
    try:
        dest_root.mkdir(parents=True, exist_ok=True)

        hashes: dict[str, str] = {}
        for rel_path, src in sorted(files_to_install.items()):
            dest = dest_root / rel_path
            dest.parent.mkdir(parents=True, exist_ok=True)

            # Safety: dest must be within dest_root
            safe_dest = safe_resolve(str(dest_root), rel_path)

            # Copy file
            shutil.copy2(src, str(safe_dest))
            h = sha256_hex(safe_dest)
            hashes[rel_path] = h
            log.append(f"  Installed: {rel_path}")

        # Write receipt
        write_receipt(dest_root, hashes)
        log.append(f"Receipt written: {len(hashes)} file hashes recorded")
        log.append(f"Installed to: {dest_root}")

    except (OSError, ValueError, shutil.Error) as e:
        log.append(f"ERROR during installation: {e}")
        return False, log

    return True, log


def uninstall(
    aiter_root: Path,
    dry_run: bool = False,
) -> tuple[bool, list[str]]:
    """
    Uninstall mi-kernel-wiki from aiter.

    Preflight ALL checks before any deletion. If modified/missing ownership/
    extra files → fail with ZERO mutation.
    """
    log: list[str] = []
    dest_root = aiter_root / ".claude" / "skills" / "mi-kernel-wiki"

    if not dest_root.exists():
        log.append(f"Skill directory not found: {dest_root}")
        log.append("Nothing to uninstall.")
        return True, log

    if _is_symlink_or_reparse(dest_root):
        return False, [
            f"ERROR: Skill directory is symlink/reparse: {dest_root}. "
            f"Refusing to uninstall."
        ]

    # Read and validate receipt
    try:
        receipt = read_receipt(dest_root)
    except ValueError as e:
        return False, [
            f"ERROR: Invalid receipt at {dest_root}: {e}. Refusing to uninstall."
        ]

    if not receipt:
        return False, [
            f"No installation receipt found at {dest_root}. "
            f"Refusing to uninstall: cannot verify file ownership. "
            f"Remove {dest_root} manually if you are sure."
        ]

    log.append(f"Receipt found: {len(receipt)} files tracked")

    # Validate receipt entries: no traversal, no symlinks
    for rel_path in receipt:
        clean = rel_path.replace("\\", "/")
        if clean.startswith("/") or ".." in clean:
            return False, [
                f"ERROR: Path traversal in receipt entry: {rel_path!r}. "
                f"Refusing to uninstall — receipt may be compromised."
            ]

    # Preflight: check ALL receipt entries before any deletion
    removable: list[str] = []
    refused: list[str] = []
    missing: list[str] = []

    for rel_path, expected_hash in receipt.items():
        # safe_resolve ensures within dest_root
        try:
            fpath = safe_resolve(str(dest_root), rel_path)
        except ValueError:
            return False, [
                f"ERROR: Receipt entry {rel_path!r} escapes destination. "
                f"Refusing to uninstall."
            ]
        if not fpath.is_file():
            missing.append(rel_path)
            continue
        if _is_symlink_or_reparse(fpath):
            return False, [
                f"ERROR: Receipt file is symlink/reparse: {rel_path}. "
                f"Refusing to uninstall."
            ]
        actual_hash = sha256_hex(fpath)
        if actual_hash == expected_hash:
            removable.append(rel_path)
        else:
            refused.append(rel_path)

    log.append(f"  Removable (unchanged): {len(removable)}")
    log.append(f"  Refused (modified): {len(refused)}")
    log.append(f"  Missing: {len(missing)}")

    # Check for user-added files (not in receipt)
    extra_files = []
    for f in dest_root.rglob("*"):
        if f.is_file() and ".mi-kernel-wiki" not in f.parts:
            rel = str(f.relative_to(dest_root)).replace("\\", "/")
            if rel not in receipt:
                extra_files.append(rel)

    if extra_files:
        log.append(f"  User-added (would be left): {len(extra_files)}")
        for ef in extra_files:
            log.append(f"    - {ef}")

    if refused:
        return False, log + [
            "ERROR: Some files have been modified since installation:",
            *[f"  - {r}" for r in refused],
            "These files will NOT be removed. Review them manually or reinstall.",
            "ZERO files were removed."
        ]

    if dry_run:
        log.append("--- DRY RUN — no filesystem changes ---")
        if removable:
            log.append("Would remove:")
            for r in removable:
                log.append(f"  - {r}")
        return len(refused) == 0, log

    # ALL CHECKS PASSED — now perform deletions
    for rel_path in removable:
        fpath = dest_root / rel_path
        fpath.unlink()
        log.append(f"  Removed: {rel_path}")

    # Try to remove empty directories (only directories we know about)
    for rel_path in sorted(removable, key=len, reverse=True):
        parent = (dest_root / rel_path).parent
        try:
            if parent != dest_root and not any(parent.iterdir()):
                parent.rmdir()
        except OSError:
            pass

    # Remove receipt
    receipt_path = dest_root / ".mi-kernel-wiki" / "install_receipt.json"
    if receipt_path.is_file():
        receipt_path.unlink()
    receipt_dir = dest_root / ".mi-kernel-wiki"
    try:
        receipt_dir.rmdir()
    except OSError:
        pass

    # Remove dest_root if empty (and not containing extra files)
    try:
        if dest_root.exists() and not extra_files and not any(dest_root.rglob("*")):
            dest_root.rmdir()
    except OSError:
        pass

    log.append(f"Uninstall complete. Removed {len(removable)} files.")
    return True, log


def main():
    parser = argparse.ArgumentParser(
        description="Install mi-kernel-wiki into aiter as agent skill",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--aiter-root", required=True,
                        help="Path to aiter root directory")
    parser.add_argument("--dry-run", action="store_true",
                        help="Preview only; no filesystem changes")
    parser.add_argument("--uninstall", action="store_true",
                        help="Uninstall instead of install")
    parser.add_argument("--repo-root", default=None,
                        help="Path to mi-kernel-wiki repo root")
    args = parser.parse_args()

    repo_root = Path(args.repo_root) if args.repo_root else _REPO_ROOT
    aiter_root = Path(args.aiter_root)

    if args.uninstall:
        success, log = uninstall(aiter_root, dry_run=args.dry_run)
    else:
        success, log = install(repo_root, aiter_root, dry_run=args.dry_run)

    for line in log:
        print(line)

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()