"""Collect DSH session logs per role at a checkpoint boundary.

Finds the Team Lead, reads the authoritative roster from the Lead's own event
log, copies every member's event log out per role, and writes a manifest.
Bytes are never rendered for a model to read: the caller gets the manifest,
not the transcript.

usage:
  python collect.py [--checkpoint ID]            # whole team, discovered
  python collect.py --lead SESSION_ID            # name the Lead explicitly
  python collect.py --member ROLE=SESSION_ID ... # explicit members only
  python collect.py --role implementer ...       # team discovery, keep only these roles
  python collect.py --list

Discovery needs no roster input. The Lead's log records every member ever
admitted, as team/member events carrying the member's session id, name,
route, and supersession; each teammate's log header names its parent
session. So any member of the team can find the Lead and the full roster
from its own session id. list_agents output is not used: from 0.1.7 it no
longer carries session ids.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

LOG_RE = re.compile(r"session(?:\.v(\d+))?\.jsonl(\.zstd)?")
SAFE_PART = re.compile(r"^[A-Za-z0-9_-]{1,128}$")
RECENT_WRITE_S = 120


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
    raise SystemExit("no zstd backend: need Python 3.14+ (compression.zstd), or install zstandard / pyzstd")


def bare(session_id: str) -> str:
    return session_id.removeprefix("session-")


def sessions_root() -> Path:
    home = os.environ.get("DSH_HOME") or str(Path.home() / ".dsh")
    root = Path(home) / "sessions"
    if not root.is_dir():
        raise SystemExit(f"session store not found: {root} (set DSH_HOME)")
    return root


def workspace_slug(workspace: Path) -> str:
    """The session store groups sessions by a slug derived from the workspace path."""
    return "--" + str(workspace.resolve()).replace(":", "").replace("\\", "-").replace("/", "-").strip("-") + "--"


def default_out(workspace: Path, label: str) -> Path:
    """Collections land in the workspace's own log tree, beside the run they describe."""
    return workspace / "logs" / "session-collect" / (label or time.strftime("%Y%m%dT%H%M%S"))


def find_session(root: Path, session_id: str) -> Path | None:
    """Sessions are grouped by workspace slug, and directories may or may not
    carry the `session-` prefix, so match on the bare id across slugs."""
    sid = bare(session_id)
    matches = []
    for slug in root.iterdir():
        if not slug.is_dir():
            continue
        for d in slug.iterdir():
            if d.is_dir() and bare(d.name) == sid:
                matches.append(d)
    if len(matches) > 1:
        raise SystemExit(f"session ID {session_id} resolves to multiple workspaces; specify the authoritative full identity")
    return matches[0] if matches else None


def log_file(session_dir: Path) -> tuple[Path, int] | None:
    """The newest-format log in a session directory, and its format version.

    A session migrated to a newer format keeps its older file beside the new
    one. Reading a fixed name returns the pre-migration snapshot without any
    error, so pick the highest version present instead.
    """
    best: tuple[int, Path] | None = None
    for f in session_dir.iterdir():
        m = LOG_RE.fullmatch(f.name)
        if not m or not f.is_file():
            continue
        v = int(m.group(1) or 0)
        if best is None or v > best[0]:
            best = (v, f)
    return (best[1], best[0]) if best else None


def read_text(path: Path, decompress, *, captured: bytes | None = None,
              before=None, after=None) -> tuple[str, dict]:
    before = before or path.stat()
    raw = captured if captured is not None else path.read_bytes()
    after = after or path.stat()
    note = {"bytes": len(raw), "grew_while_reading": after.st_size != before.st_size, "mtime": after.st_mtime}
    if path.suffix == ".zstd":
        try:
            text = decompress(raw).decode("utf-8", errors="replace")
            note["decompress"] = "complete"
        except Exception as exc:  # truncated or mid-write frame
            note["decompress"] = f"partial: {type(exc).__name__}"
            text = ""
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
    return text, note


def parse(text: str) -> tuple[list[dict], int]:
    events, bad = [], 0
    for line in text.splitlines():
        if not line.strip():
            continue
        try:
            events.append(json.loads(line))
        except Exception:
            bad += 1
    return events, bad


def header(root: Path, session_id: str, decompress) -> dict:
    """The first event of a session's newest log: its identity and parent."""
    d = find_session(root, session_id)
    if d is None:
        return {}
    lf = log_file(d)
    if lf is None:
        return {}
    text, _ = read_text(lf[0], decompress)
    for line in text.splitlines():
        if line.strip():
            try:
                return json.loads(line)
            except Exception:
                return {}
    return {}


def resolve_lead(root: Path, start: str, decompress) -> str:
    """Walk parentSession links up to the root session, which is the Team Lead."""
    current, seen = start, set()
    while current and bare(current) not in seen:
        seen.add(bare(current))
        parent = header(root, current, decompress).get("parentSession")
        if not parent:
            return current
        current = parent
    return current


def team_roster(events: list[dict]) -> list[dict]:
    """Every member ever admitted, at its latest snapshot, in admission order.

    Superseded members are included on purpose: a replaced teammate did work,
    and its log is the only record of it.
    """
    order, latest = [], {}
    for ev in events:
        if ev.get("type") != "team/member":
            continue
        m = (ev.get("data") or {}).get("member") or {}
        mid = m.get("id")
        if not mid:
            continue
        if mid not in latest:
            order.append(mid)
        latest[mid] = m
    return [latest[i] for i in order]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", help="output directory (default: <workspace>/logs/session-collect/<checkpoint>)")
    ap.add_argument("--workspace", help="workspace root (default: current directory)")
    ap.add_argument("--checkpoint", default="", help="checkpoint id recorded in the manifest")
    ap.add_argument("--lead", help="Team Lead session id (default: resolved from DSH_SESSION_ID)")
    ap.add_argument("--member", action="append", default=[], metavar="ROLE=SESSION_ID",
                    help="collect only these members instead of discovering the team")
    ap.add_argument("--role", action="append", default=[], metavar="NAME",
                    help="team mode: keep only roster members with this name (repeatable, exact match). "
                         "Discovery still reads the full roster, so supersession chains stay intact")
    ap.add_argument("--list", action="store_true", help="list discoverable sessions and exit")
    args = ap.parse_args()
    if args.role and args.member:
        ap.error("--role filters team discovery; it cannot be combined with --member")

    root = sessions_root()
    decompress, backend = _decompressor()

    if args.list:
        for slug in sorted(root.iterdir()):
            if not slug.is_dir():
                continue
            for d in sorted(slug.iterdir()):
                lf = log_file(d) if d.is_dir() else None
                if lf:
                    print(f"{d.name}  v{lf[1]}  {lf[0].stat().st_size:>12}  [{slug.name}]")
        return 0

    workspace = Path(args.workspace) if args.workspace else Path.cwd()
    self_id = bare(os.environ.get("DSH_SESSION_ID") or "")

    # (role, session id, recorded route, superseded-by)
    members: list[tuple[str, str, str, str]] = []
    mode = "explicit"
    lead_id = ""
    for spec in args.member:
        role, _, sid = spec.partition("=")
        if not sid:
            ap.error(f"--member expects ROLE=SESSION_ID, got {spec!r}")
        members.append((role, sid, "", ""))

    if not members:
        mode = "team"
        start = args.lead or os.environ.get("DSH_SESSION_ID")
        if not start:
            ap.error("no --member given and no Lead to discover: pass --lead SESSION_ID or run inside DSH")
        lead_id = args.lead or resolve_lead(root, start, decompress)
        d = find_session(root, lead_id)
        lf = log_file(d) if d else None
        if lf is None:
            raise SystemExit(f"Lead session log not found: {lead_id}")
        lead_events, _ = parse(read_text(lf[0], decompress)[0])
        roster = [(m.get("name") or bare(m["id"])[:8], m["id"], m.get("model") or "", m.get("supersededBy") or "")
                  for m in team_roster(lead_events)]
        if not roster:
            print("note: the Lead's log records no team members", file=sys.stderr)
        if args.role:
            # Filter AFTER reading the authoritative roster: the selection is a
            # subset of the Team's own record, not a hand-written list, and every
            # superseded session of a kept role is still included.
            wanted = set(args.role)
            unknown = wanted - {r[0] for r in roster} - {"lead"}
            if unknown:
                print(f"note: no roster member named {sorted(unknown)}", file=sys.stderr)
            if "lead" in wanted:
                members.append(("lead", lead_id, "", ""))
            members.extend(r for r in roster if r[0] in wanted)
        else:
            members.append(("lead", lead_id, "", ""))
            members.extend(roster)

    for role, sid, _, _ in members:
        if not SAFE_PART.fullmatch(role) or not SAFE_PART.fullmatch(bare(sid)):
            raise SystemExit(f"unsafe role/session path component: {role!r} / {sid!r}")
    out = Path(args.out) if args.out else default_out(workspace, args.checkpoint)
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"capture directory is not empty: {out}; choose a new private --out for the next live/final snapshot")
    out.mkdir(parents=True, exist_ok=True)
    # Reserve this capture before copying any raw prompt/log bytes. A crash
    # leaves IN_PROGRESS, never a convincing-but-incomplete final manifest.
    with (out / "manifest.json").open("x", encoding="utf-8") as pending:
        pending.write('{"capture_state":"IN_PROGRESS"}\n')
    manifest = {
        "collected_at": time.time(),
        "checkpoint": args.checkpoint,
        "mode": mode,
        "lead": lead_id,
        "role_filter": sorted(args.role) if args.role else None,
        "zstd_backend": backend,
        "sessions_root": str(root),
        "workspace": str(workspace.resolve()),
        "members_collected": 0,
        "members": [],
    }

    now = time.time()
    for role, sid, route, superseded_by in members:
        entry: dict = {"role": role, "session_id": sid}
        if route:
            entry["model"] = route
        if superseded_by:
            entry["superseded_by"] = superseded_by
        d = find_session(root, sid)
        if d is None:
            entry["status"] = "not-found"
            manifest["members"].append(entry)
            continue
        lf = log_file(d)
        if lf is None:
            entry["status"] = "no-log-file"
            entry["session_dir"] = str(d)
            manifest["members"].append(entry)
            continue
        path, version = lf
        # Preserve the source log's EXACT bytes before any decoding/re-encoding.
        # The convenience JSONL below is derived and cannot serve as the raw
        # training trajectory (it drops malformed tails and normalizes JSON).
        source_before = path.stat()
        source_bytes = path.read_bytes()
        source_after = path.stat()
        raw_sha = hashlib.sha256(source_bytes).hexdigest()
        role_dir = out / role
        role_dir.mkdir(parents=True, exist_ok=True)
        raw_dest = role_dir / f"{bare(sid)}-{raw_sha[:16]}-{path.name}"
        if raw_dest.exists():
            if hashlib.sha256(raw_dest.read_bytes()).hexdigest() != raw_sha:
                raise SystemExit(f"raw log copy mismatch: {raw_dest}")
        else:
            with raw_dest.open("xb") as fh:
                fh.write(source_bytes)
        if hashlib.sha256(raw_dest.read_bytes()).hexdigest() != raw_sha:
            raise SystemExit(f"raw log copy mismatch: {raw_dest}")
        text, note = read_text(path, decompress, captured=source_bytes,
                               before=source_before, after=source_after)
        events, bad = parse(text)
        # One directory per role, one file per session. A replaced teammate
        # keeps its predecessor's name, so keying by role alone drops one.
        dest = role_dir / f"{bare(sid)}.jsonl"
        with dest.open("w", encoding="utf-8") as fh:
            for ev in events:
                fh.write(json.dumps(ev, ensure_ascii=False) + "\n")
        entry.update({
            "status": "ok",
            "source": str(path),
            "log_version": version,
            "raw_output": f"{role}/{raw_dest.name}",
            "raw_sha256": raw_sha,
            "raw_bytes": len(source_bytes),
            "output": f"{role}/{dest.name}",
            "output_kind": "derived-jsonl-not-byte-exact",
            "events": len(events),
            "unparsable_lines": bad,
            **note,
        })
        # A dump taken while the member may still be writing is marked, never
        # silently short. One probe is not enough, so combine the signals.
        reasons = []
        if note.get("grew_while_reading"):
            reasons.append("file-grew")
        if bad:
            reasons.append("unparsable-lines")
        if not str(note.get("decompress", "")).startswith(("complete", "none")):
            reasons.append("partial-decompress")
        if self_id and bare(sid).startswith(self_id[:8]):
            reasons.append("collector-own-session")
        if now - note["mtime"] < RECENT_WRITE_S:
            reasons.append("written-recently")
        entry["live_capture"] = bool(reasons)
        entry["live_reasons"] = reasons
        manifest["members"].append(entry)
        manifest["members_collected"] += 1

    # A hand-written member list produces a complete-looking result, so in
    # explicit mode look for sessions it should plausibly have named. In team
    # mode the roster comes from the Team's own records and is authoritative;
    # a time-window guess there only adds noise, and more as the team ages.
    collected = {bare(e["session_id"])[:8] for e in manifest["members"]}
    floor = min((e.get("mtime", 0) for e in manifest["members"] if e.get("mtime")), default=0)
    slug_dir = root / workspace_slug(workspace)
    others = []
    if mode == "explicit" and slug_dir.is_dir() and floor:
        for d in sorted(slug_dir.iterdir()):
            if not d.is_dir() or bare(d.name)[:8] in collected:
                continue
            lf = log_file(d)
            if lf and lf[0].stat().st_mtime >= floor:
                others.append(d.name)
    if mode == "explicit":
        manifest["uncollected_since_oldest_collected"] = others[:50]
        manifest["uncollected_count"] = len(others)
        manifest["uncollected_note"] = "explicit mode only: sessions in this workspace written since the oldest collected log; heuristic"

    manifest["live_capture_count"] = sum(1 for entry in manifest["members"] if entry.get("live_capture"))
    manifest["capture_state"] = ("INCOMPLETE_PREFIX" if any(
        entry.get("status") != "ok" or entry.get("live_capture") for entry in manifest["members"])
        else "SNAPSHOT_READY")  # neither state certifies unlisted child sessions
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), "utf-8")
    print(json.dumps({
        "out": str(out),
        "mode": mode,
        "lead": lead_id,
        **({"role_filter": manifest["role_filter"]} if args.role else {}),
        "members_collected": manifest["members_collected"],
        **({"uncollected_since_oldest_collected": manifest["uncollected_count"]} if mode == "explicit" else {}),
        "members": [
            {k: e.get(k) for k in ("role", "raw_output", "raw_sha256", "raw_bytes", "output", "output_kind", "log_version", "status", "events", "superseded_by", "live_capture", "live_reasons") if e.get(k) not in (None, "")}
            for e in manifest["members"]
        ],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
