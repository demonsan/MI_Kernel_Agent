"""Collect DSH session logs per role at a checkpoint boundary.

Locates each named session under the harness session store, copies its event
log out, and writes a manifest. Bytes are never rendered for a model to read:
the caller gets the manifest, not the transcript.

usage:
  python collect.py --out DIR --member ROLE=SESSION_ID [--member ...]
  python collect.py --out DIR --members-json FILE
  python collect.py --list

FILE for --members-json is what `list_agents` returns, or any JSON list of
objects carrying at least "name" and "id".
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

LOG_NAMES = ("session.v3.jsonl.zstd", "session.v3.jsonl", "session.jsonl.zstd", "session.jsonl")


def _decompressor():
    """Return (decompress_fn, backend) or exit with an actionable message."""
    try:
        from compression import zstd  # Python 3.14+
        return zstd.decompress, "compression.zstd"
    except ImportError:
        pass
    try:
        import zstandard
        return (lambda b: zstandard.ZstdDecompressor().decompressobj().decompress(b)), "zstandard"
    except ImportError:
        pass
    try:
        import pyzstd
        return pyzstd.decompress, "pyzstd"
    except ImportError:
        pass
    raise SystemExit(
        "no zstd backend: need Python 3.14+ (compression.zstd), or install zstandard / pyzstd"
    )


def sessions_root() -> Path:
    home = os.environ.get("DSH_HOME") or str(Path.home() / ".dsh")
    root = Path(home) / "sessions"
    if not root.is_dir():
        raise SystemExit(f"session store not found: {root} (set DSH_HOME)")
    return root


def find_session(root: Path, session_id: str) -> Path | None:
    """Sessions are grouped by workspace slug, so scan slugs for the id."""
    sid = session_id.removeprefix("session-")
    for slug in root.iterdir():
        if not slug.is_dir():
            continue
        for cand in (slug / sid, slug / session_id):
            if cand.is_dir():
                return cand
        for d in slug.iterdir():
            if d.is_dir() and d.name.startswith(sid):
                return d
    return None


def log_file(session_dir: Path) -> Path | None:
    for name in LOG_NAMES:
        p = session_dir / name
        if p.is_file():
            return p
    return None


def read_events(path: Path, decompress) -> tuple[list[dict], dict]:
    """Read events, tolerating a tail still being appended.

    Returns (events, note). `note` records whether the file changed while being
    read and how many lines failed to parse, so a short result is never silently
    passed off as a complete one.
    """
    before = path.stat()
    raw = path.read_bytes()
    after = path.stat()
    note = {
        "bytes": len(raw),
        "grew_while_reading": after.st_size != before.st_size,
        "mtime": after.st_mtime,
    }
    if path.suffix == ".zstd":
        try:
            text = decompress(raw).decode("utf-8", errors="replace")
            note["decompress"] = "complete"
        except Exception as exc:  # truncated or mid-write frame
            note["decompress"] = f"partial: {type(exc).__name__}"
            text = ""
            # salvage whole frames from the front
            for end in range(len(raw), 0, -max(1, len(raw) // 64)):
                try:
                    text = decompress(raw[:end]).decode("utf-8", errors="replace")
                    note["decompress"] = f"salvaged {end}/{len(raw)} bytes"
                    break
                except Exception:
                    continue
    else:
        text = raw.decode("utf-8", errors="replace")
        note["decompress"] = "none"

    events, bad = [], 0
    for line in text.splitlines():
        if not line.strip():
            continue
        try:
            events.append(json.loads(line))
        except Exception:
            bad += 1
    note["events"] = len(events)
    note["unparsable_lines"] = bad
    return events, note


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", help="output directory")
    ap.add_argument("--member", action="append", default=[], metavar="ROLE=SESSION_ID")
    ap.add_argument("--members-json", help="JSON list with name/id fields (list_agents output)")
    ap.add_argument("--checkpoint", default="", help="checkpoint id recorded in the manifest")
    ap.add_argument("--list", action="store_true", help="list discoverable sessions and exit")
    args = ap.parse_args()

    root = sessions_root()
    decompress, backend = _decompressor()

    if args.list:
        for slug in sorted(root.iterdir()):
            if not slug.is_dir():
                continue
            for d in sorted(slug.iterdir()):
                f = log_file(d) if d.is_dir() else None
                if f:
                    print(f"{d.name}  {f.stat().st_size:>12}  {f.name}  [{slug.name}]")
        return 0

    if not args.out:
        ap.error("--out is required unless --list")

    members: list[tuple[str, str, str]] = []
    for spec in args.member:
        role, _, sid = spec.partition("=")
        if not sid:
            ap.error(f"--member expects ROLE=SESSION_ID, got {spec!r}")
        members.append((role, sid, ""))
    if args.members_json:
        for m in json.loads(Path(args.members_json).read_text("utf-8")):
            if m.get("id") and m.get("name"):
                members.append((m["name"], m["id"], str(m.get("status") or "")))
    if not members:
        ap.error("no members given")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    manifest = {
        "collected_at": time.time(),
        "checkpoint": args.checkpoint,
        "zstd_backend": backend,
        "sessions_root": str(root),
        "members": [],
    }

    self_id = (os.environ.get("DSH_SESSION_ID") or "").removeprefix("session-")
    for role, sid, status in members:
        entry: dict = {"role": role, "session_id": sid}
        if status:
            entry["member_status"] = status
        d = find_session(root, sid)
        if d is None:
            entry["status"] = "not-found"
            manifest["members"].append(entry)
            continue
        f = log_file(d)
        if f is None:
            entry["status"] = "no-log-file"
            entry["session_dir"] = str(d)
            manifest["members"].append(entry)
            continue
        events, note = read_events(f, decompress)
        # One directory per role, one file per session. A replaced teammate keeps
        # its predecessor's name, so keying the file by role alone drops one of
        # them silently.
        short = sid.removeprefix("session-")[:8]
        role_dir = out / role
        role_dir.mkdir(parents=True, exist_ok=True)
        dest = role_dir / f"{short}.jsonl"
        with dest.open("w", encoding="utf-8") as fh:
            for ev in events:
                fh.write(json.dumps(ev, ensure_ascii=False) + "\n")
        entry.update({
            "status": "ok",
            "source": str(f),
            "output": f"{role}/{dest.name}",
            **note,
        })
        # A dump taken while the member was still writing is marked, never silently
        # short. One probe is not enough — the file need not grow during the
        # microseconds it is read — so combine every available signal. The
        # collector's own session is live by definition: it is writing this run.
        reasons = []
        if note.get("grew_while_reading"):
            reasons.append("file-grew")
        if not str(note.get("decompress", "")).startswith(("complete", "none")):
            reasons.append("partial-decompress")
        if status == "running":
            reasons.append("member-running")
        if self_id and sid.removeprefix("session-").startswith(self_id[:8]):
            reasons.append("collector-own-session")
        entry["live_capture"] = bool(reasons)
        entry["live_reasons"] = reasons
        manifest["members"].append(entry)

    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), "utf-8")
    print(json.dumps({
        "out": str(out),
        "members": [
            {k: e.get(k) for k in ("role", "output", "status", "events", "live_capture", "live_reasons")}
            for e in manifest["members"]
        ],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
