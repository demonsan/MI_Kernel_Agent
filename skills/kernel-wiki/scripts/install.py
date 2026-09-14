#!/usr/bin/env python3
"""
install.py — Install kernel-wiki as a coding-agent skill.

Installs to: ~/.claude/skills/kernel-wiki/  (kda pattern)

Usage:
    python scripts/install.py [--target PATH] [--dry-run]
    python scripts/install.py --uninstall [--target PATH] [--dry-run]

Safety:
    - All skill files are copied. This is INTERNAL-ONLY knowledge.
    - REFUSES any nonempty existing destination WITHOUT receipt.
    - REFUSES symlink/junction on destination or receipt.
    - --dry-run exercises SAME preflight checks, no writes.
    - Uninstall strictly validates receipt.
    - Preflight ALL checks before any deletion.

INTERNAL-ONLY: The installed tree and its SKILL.md state this is
internal-only. The installer refuses a destination path that looks like
a public/published location (e.g. paths containing /public/, /release/,
or /published/).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path
from typing import Any

_SCRIPT_DIR = Path(__file__).resolve().parent
_SKILL_ROOT = _SCRIPT_DIR.parent
sys.path.insert(0, str(_SKILL_ROOT))

from lib.wiki_core import safe_resolve, _is_symlink_or_reparse

# Default install target follows the kda pattern: ~/.claude/skills/kernel-wiki/
DEFAULT_TARGET = Path.home() / ".claude" / "skills" / "kernel-wiki"

# Public-path indicators — refuse destinations matching these patterns
PUBLIC_PATH_INDICATORS = ["/public/", "/release/", "/published/", "/open/"]


def _looks_public(dest: Path) -> bool:
    """Heuristic check: does the destination path suggest a public location?"""
    p = str(dest.resolve()).replace("\\", "/").lower()
    return any(indicator in p for indicator in PUBLIC_PATH_INDICATORS)


def sha256_hex(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def write_receipt(dest_root: Path, files: dict[str, str]):
    receipt_dir = dest_root / ".kernel-wiki"
    receipt_dir.mkdir(parents=True, exist_ok=True)
    receipt_path = receipt_dir / "install_receipt.json"
    payload = {
        "version": "0.2",
        "schema": 1,
        "root": str(dest_root.resolve()),
        "id": "kernel-wiki",
        "files": files,
    }
    receipt_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def read_receipt(dest_root: Path) -> dict[str, Any] | None:
    receipt_path = dest_root / ".kernel-wiki" / "install_receipt.json"
    if not receipt_path.is_file():
        return None
    if _is_symlink_or_reparse(receipt_path):
        raise ValueError(f"Receipt path is a symlink/reparse point: {receipt_path}")
    data = json.loads(receipt_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Receipt is not a JSON object")
    if data.get("id") not in ("kernel-wiki", "mi-kernel-wiki"):
        raise ValueError(f"Receipt id mismatch: {data.get('id')}")
    files = data.get("files", {})
    if not isinstance(files, dict):
        raise ValueError("Receipt files is not a dict")
    for rel_path, file_hash in files.items():
        if not isinstance(rel_path, str) or not rel_path:
            raise ValueError(f"Invalid receipt file entry: {rel_path!r}")
        if not isinstance(file_hash, str) or len(file_hash) != 64:
            raise ValueError(f"Invalid receipt hash for {rel_path!r}")
        clean = rel_path.replace("\\", "/")
        if clean.startswith("/") or ".." in clean:
            raise ValueError(f"Path traversal in receipt: {rel_path!r}")
    return files


def collect_files(skill_root: Path) -> dict[str, str]:
    """Collect all files under the skill root (relative_path -> source_abs)."""
    files: dict[str, str] = {}
    for f in skill_root.rglob("*"):
        if not f.is_file():
            continue
        if ".git" in f.parts:
            continue
        if "__pycache__" in f.parts:
            continue
        if _is_symlink_or_reparse(f):
            raise ValueError(f"Source is symlink/reparse: {f}")
        try:
            rel = str(f.relative_to(skill_root)).replace("\\", "/")
        except ValueError:
            continue
        files[rel] = str(f)
    return files


def install(skill_root: Path, dest_root: Path, dry_run: bool = False) -> tuple[bool, list[str]]:
    log: list[str] = []

    if not skill_root.is_dir():
        return False, [f"Skill root not found: {skill_root}"]
    if _is_symlink_or_reparse(skill_root):
        return False, [f"Skill root is symlink/reparse: {skill_root}"]

    if _looks_public(dest_root):
        return False, [
            f"ERROR: Destination path {dest_root} looks like a public/published location. "
            f"kernel-wiki is internal-only and must not be installed there."
        ]

    if _is_symlink_or_reparse(dest_root):
        return False, [f"ERROR: Destination is symlink/reparse: {dest_root}"]

    # Check existing destination
    if dest_root.exists():
        try:
            receipt = read_receipt(dest_root)
        except ValueError as e:
            return False, [f"ERROR: Invalid receipt: {e}"]
        if receipt:
            log.append(f"Found existing installation with receipt ({len(receipt)} files)")
            all_ok = True
            for rel_path, expected_hash in receipt.items():
                fpath = dest_root / rel_path
                if not fpath.is_file():
                    log.append(f"  Missing file: {rel_path}")
                    all_ok = False
                    continue
                try:
                    actual = sha256_hex(fpath)
                    if actual != expected_hash:
                        log.append(f"  Modified file: {rel_path}")
                        all_ok = False
                except OSError:
                    log.append(f"  Cannot read: {rel_path}")
                    all_ok = False

            for f in dest_root.rglob("*"):
                if f.is_file() and ".kernel-wiki" not in f.parts:
                    rel = str(f.relative_to(dest_root)).replace("\\", "/")
                    if rel not in receipt:
                        log.append(f"  Unknown file: {rel}")
                        all_ok = False
            if all_ok:
                log.append("Existing installation is intact - no-op.")
                return True, log
            else:
                return False, log + [
                    "ERROR: Existing installation has been modified. Uninstall first or remove manually."
                ]
        else:
            return False, [
                f"ERROR: Destination exists without kernel-wiki receipt: {dest_root}. "
                f"Refusing to overwrite. Remove {dest_root} manually or use --uninstall."
            ]

    # Collect files
    try:
        files_to_install = collect_files(skill_root)
    except ValueError as e:
        return False, [f"ERROR: {e}"]

    log.append(f"Preparing to install {len(files_to_install)} files to {dest_root}")
    log.append("INTERNAL-ONLY: The installed skill contains internal knowledge.")

    if dry_run:
        log.append("--- DRY RUN - no filesystem changes ---")
        log.append("Would create: " + str(dest_root))
        for rel_path in sorted(files_to_install)[:20]:
            log.append(f"  Would copy: {rel_path}")
        if len(files_to_install) > 20:
            log.append(f"  ... and {len(files_to_install) - 20} more files")
        log.append(f"Would write receipt with {len(files_to_install)} entries")
        return True, log

    try:
        dest_root.mkdir(parents=True, exist_ok=True)

        hashes: dict[str, str] = {}
        for rel_path, src in sorted(files_to_install.items()):
            dest = dest_root / rel_path
            dest.parent.mkdir(parents=True, exist_ok=True)
            safe_dest = safe_resolve(str(dest_root), rel_path)
            shutil.copy2(src, str(safe_dest))
            h = sha256_hex(safe_dest)
            hashes[rel_path] = h

        write_receipt(dest_root, hashes)
        log.append(f"Installed {len(hashes)} files to: {dest_root}")
    except (OSError, ValueError, shutil.Error) as e:
        log.append(f"ERROR during installation: {e}")
        return False, log

    return True, log


def uninstall(dest_root: Path, dry_run: bool = False) -> tuple[bool, list[str]]:
    log: list[str] = []

    if not dest_root.exists():
        log.append(f"Skill directory not found: {dest_root}")
        return True, log

    if _is_symlink_or_reparse(dest_root):
        return False, [f"ERROR: Destination is symlink/reparse: {dest_root}"]

    try:
        receipt = read_receipt(dest_root)
    except ValueError as e:
        return False, [f"ERROR: Invalid receipt: {e}"]

    if not receipt:
        return False, [
            f"No receipt found at {dest_root}. Refusing to uninstall. "
            f"Remove {dest_root} manually if you are sure."
        ]

    log.append(f"Receipt found: {len(receipt)} files tracked")

    for rel_path in receipt:
        clean = rel_path.replace("\\", "/")
        if clean.startswith("/") or ".." in clean:
            return False, [f"ERROR: Path traversal in receipt: {rel_path!r}"]

    removable: list[str] = []
    refused: list[str] = []

    for rel_path, expected_hash in receipt.items():
        try:
            fpath = safe_resolve(str(dest_root), rel_path)
        except ValueError:
            return False, [f"ERROR: Receipt entry {rel_path!r} escapes destination."]
        if not fpath.is_file():
            continue
        if _is_symlink_or_reparse(fpath):
            return False, [f"ERROR: Receipt file is symlink/reparse: {rel_path}."]
        actual_hash = sha256_hex(fpath)
        if actual_hash == expected_hash:
            removable.append(rel_path)
        else:
            refused.append(rel_path)

    if refused:
        return False, log + [
            "ERROR: Some files have been modified:",
            *[f"  - {r}" for r in refused],
            "ZERO files were removed."
        ]

    extra_files = []
    for f in dest_root.rglob("*"):
        if f.is_file() and ".kernel-wiki" not in f.parts:
            rel = str(f.relative_to(dest_root)).replace("\\", "/")
            if rel not in receipt:
                extra_files.append(rel)

    if dry_run:
        log.append("--- DRY RUN ---")
        if removable:
            log.append("Would remove:")
            for r in removable:
                log.append(f"  - {r}")
        return True, log

    for rel_path in removable:
        (dest_root / rel_path).unlink()
        log.append(f"  Removed: {rel_path}")

    for rel_path in sorted(removable, key=len, reverse=True):
        parent = (dest_root / rel_path).parent
        try:
            if parent != dest_root and not any(parent.iterdir()):
                parent.rmdir()
        except OSError:
            pass

    receipt_path = dest_root / ".kernel-wiki" / "install_receipt.json"
    if receipt_path.is_file():
        receipt_path.unlink()
    try:
        (dest_root / ".kernel-wiki").rmdir()
    except OSError:
        pass
    try:
        if dest_root.exists() and not extra_files and not any(dest_root.rglob("*")):
            dest_root.rmdir()
    except OSError:
        pass

    log.append(f"Uninstall complete. Removed {len(removable)} files.")
    return True, log


def main():
    from lib.wiki_core import use_utf8_stdio
    use_utf8_stdio()
    parser = argparse.ArgumentParser(
        description="Install kernel-wiki as agent skill",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--target", default=str(DEFAULT_TARGET),
                        help=f"Destination directory (default: {DEFAULT_TARGET})")
    parser.add_argument("--dry-run", action="store_true", help="Preview only")
    parser.add_argument("--uninstall", action="store_true", help="Uninstall")
    parser.add_argument("--repo-root", default=None, help="Skill root")
    # Legacy flags
    parser.add_argument("--aiter-root", default=None, help="(legacy) Ignored; use --target")

    args = parser.parse_args()

    skill_root = Path(args.repo_root) if args.repo_root else _SKILL_ROOT
    dest_root = Path(args.target)

    if args.uninstall:
        success, log = uninstall(dest_root, dry_run=args.dry_run)
    else:
        success, log = install(skill_root, dest_root, dry_run=args.dry_run)

    for line in log:
        print(line)

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()