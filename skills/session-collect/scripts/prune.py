#!/usr/bin/env python3
"""Preview or explicitly prune redundant Implementor-derived checkpoint logs.

Only the parsed `output` JSONL may be unlinked; original DSH logs, compressed
`raw_output`, prompts, sources, build logs and manifests are never targets.
This is an opt-in, single-owner private-task helper, not an installed hook or
a proof of human identity/job liveness. No recursive or glob deletion.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
from pathlib import Path

SHA = re.compile(r"^[a-f0-9]{64}$")
ID = re.compile(r"^[A-Za-z0-9_-]{1,128}$")


def safe_relative(value):
    return (isinstance(value, str) and value and not value.startswith(("/", "\\"))
            and "\\" not in value and ":" not in value
            and all(part not in ("", ".", "..") for part in value.split("/")))


def file_sha(path):
    digest, size = hashlib.sha256(), 0
    with path.open("rb") as fh:
        while block := fh.read(1024 * 1024):
            digest.update(block)
            size += len(block)
    return size, digest.hexdigest()


def checked_file(root: Path, rel: str):
    if not safe_relative(rel):
        raise ValueError(f"unsafe relative path: {rel!r}")
    path = root / rel
    physical = path.resolve(strict=True)
    if physical == root or root not in physical.parents or physical != path.absolute():
        raise ValueError(f"path escapes task root or uses a symlink: {rel}")
    metadata = path.lstat()
    if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
        raise ValueError(f"not a plain single-link file: {rel}")
    return path


def digest_json(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False).encode("utf-8")).hexdigest()


def build_plan(receipt, capture, lead, lookup, policy_text, *, capture_path, receipt_sha):
    """Pure policy check. `lookup(rel)` returns (size, sha256) for plain files.

    Caller must independently confirm actual DSH child jobs are settled and
    retention/backup authority is valid; metadata cannot authenticate them.
    """
    if not isinstance(receipt, dict) or receipt.get("format") != 1 or receipt.get("status") != "PROCESSED":
        raise ValueError("Collector receipt must be format 1 and PROCESSED")
    checkpoint = receipt.get("checkpoint")
    if not ID.fullmatch(str(checkpoint or "")) or capture.get("checkpoint") != checkpoint:
        raise ValueError("checkpoint mismatch")
    if not isinstance(receipt.get("processedIterationIds"), list) or not receipt["processedIterationIds"]:
        raise ValueError("processed iteration inventory is required")
    if len(set(receipt["processedIterationIds"])) != len(receipt["processedIterationIds"]):
        raise ValueError("duplicate iteration ID in processed inventory")
    if not ID.fullmatch(str(receipt.get("collectorSessionId") or "")):
        raise ValueError("Collector session ID is required")
    if any(not ID.fullmatch(str(item)) for item in receipt["processedIterationIds"]):
        raise ValueError("unsafe iteration ID")
    if receipt.get("referencesRepointed") is not True:
        raise ValueError("active downstream references have not been repointed")
    if (lead.get("format") != 1 or lead.get("checkpoint") != checkpoint
        or lead.get("permission") != "PRUNE_DERIVED_ONLY"
        or lead.get("allTargetJobsTerminal") is not True
        or lead.get("referencesRepointed") is not True
        or lead.get("processedIterationIds") != receipt["processedIterationIds"]
        or lead.get("captureManifestSha256") != receipt.get("captureManifest", {}).get("sha256")
        or lead.get("corpusManifestSha256") != receipt.get("corpusManifest", {}).get("sha256")):
        raise ValueError("Lead ACK does not bind this completed checkpoint/corpus")
    sessions = lead.get("implementorSessionIds")
    if not isinstance(sessions, list) or not sessions or len(set(sessions)) != len(sessions) \
            or any(not ID.fullmatch(str(s)) for s in sessions):
        raise ValueError("Lead ACK must name distinct exact Implementor sessions")
    if (not isinstance(policy_text, str)
        or f"Derived log cleanup: APPROVED checkpoint={checkpoint}" not in policy_text.splitlines()
        or not any(line.startswith("Raw retention owner: ") for line in policy_text.splitlines())
        or not any(line.startswith("Raw backup location: ") for line in policy_text.splitlines())):
        raise ValueError("approved run config lacks checkpoint cleanup, raw retention owner or backup location")
    if capture.get("mode") not in ("team", "explicit") or capture.get("capture_state") not in ("SNAPSHOT_READY", "INCOMPLETE_PREFIX"):
        raise ValueError("capture not complete enough for per-member pruning")
    base = capture_path.removesuffix("/manifest.json")
    if base == capture_path or not base.startswith("logs/session-collect/"):
        raise ValueError("capture manifest is not under private session-collect logs")
    members = capture.get("members", [])
    if not isinstance(members, list) or any(not isinstance(member, dict) for member in members):
        raise ValueError("capture roster is malformed")
    roster = {(member.get("role"), member.get("session_id")): member for member in members}
    if len(roster) != len(members):
        raise ValueError("capture roster repeats a role/session identity")
    targets, seen = [], set()
    entries = receipt.get("entries")
    if not isinstance(entries, list) or not entries:
        raise ValueError("no exact intermediate files proposed for cleanup")
    for proposed in entries:
        if not isinstance(proposed, dict):
            raise ValueError("invalid proposed file")
        sid, role = proposed.get("session_id"), proposed.get("role")
        if sid not in sessions or not ID.fullmatch(str(role or "")):
            raise ValueError("target is not a Lead-confirmed Implementor session")
        member = roster.get((role, sid))
        if not member or member.get("status") != "ok" or member.get("live_capture") is not False \
                or member.get("unparsable_lines") != 0 or member.get("decompress") not in ("complete", "none"):
            raise ValueError("targeted session is missing, live or unparsable")
        raw_rel, derived_rel = member.get("raw_output"), member.get("output")
        expected_view = f"{role}/{sid.removeprefix('session-')}.jsonl"
        if (not safe_relative(raw_rel) or not safe_relative(derived_rel)
            or derived_rel != expected_view or raw_rel == derived_rel
            or member.get("output_kind") != "derived-jsonl-not-byte-exact"
            or proposed.get("kind") != "derived-jsonl"
            or proposed.get("path") != f"{base}/{derived_rel}"):
            raise ValueError("only the manifest's exact derived JSONL is eligible")
        target = proposed["path"]
        if target in seen:
            raise ValueError("duplicate cleanup target")
        seen.add(target)
        raw = f"{base}/{raw_rel}"
        if not SHA.fullmatch(str(member.get("raw_sha256", ""))) or not isinstance(member.get("raw_bytes"), int):
            raise ValueError("canonical raw log lacks hash/size")
        if lookup(raw) != (member["raw_bytes"], member["raw_sha256"]):
            raise ValueError("canonical raw bytes missing or changed")
        expected = (proposed.get("bytes"), proposed.get("sha256"))
        if not isinstance(expected[0], int) or expected[0] < 0 or not SHA.fullmatch(str(expected[1] or "")):
            raise ValueError("derived target has no valid size/SHA-256")
        if lookup(target) != expected:
            raise ValueError("derived target changed since Collector receipt")
        targets.append({"path": target, "bytes": expected[0], "sha256": expected[1],
                        "retainedRaw": raw, "rawSha256": member["raw_sha256"],
                        "rawBytes": member["raw_bytes"],
                        "sessionId": sid, "role": role})
    return {"format": 1, "checkpoint": checkpoint, "receiptSha256": receipt_sha,
            "captureSha256": receipt["captureManifest"]["sha256"],
            "corpusSha256": receipt["corpusManifest"]["sha256"],
            "files": targets, "reclaimBytes": sum(item["bytes"] for item in targets)}


def execute_plan(plan, plan_sha, lookup, unlink, append):
    """Apply an already-validated exact plan with injectable IO for CPU tests.

    Caller owns the exclusive task-root lock and fsynced append-only audit.
    On any exception there is no COMPLETE marker; do not auto-retry a deletion.
    """
    append({"status": "STARTED", "planSha256": plan_sha,
            "checkpoint": plan["checkpoint"]})
    for item in plan["files"]:
        if lookup(item["path"]) != (item["bytes"], item["sha256"]):
            raise ValueError(f"target changed before deletion: {item['path']}")
        if lookup(item["retainedRaw"]) != (item["rawBytes"], item["rawSha256"]):
            raise ValueError("canonical raw bytes changed; stop deleting")
        append({"status": "DELETING", **item})
        unlink(item["path"])
        append({"status": "DELETED", **item})
    append({"status": "COMPLETE", "files": len(plan["files"]),
            "bytes": plan["reclaimBytes"]})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-root", required=True, help="approved absolute private task root")
    parser.add_argument("--receipt", required=True, help="Collector-owned private relative receipt JSON")
    parser.add_argument("--apply", action="store_true", help="delete only exact derived JSONL paths after dry-run")
    parser.add_argument("--expect-plan-sha", help="SHA-256 printed by the previous dry-run")
    parser.add_argument("--audit", help="new private relative JSONL tombstone path (required with --apply)")
    args = parser.parse_args()
    root = Path(args.task_root)
    if not root.is_absolute() or not root.is_dir():
        parser.error("task root must be an existing approved absolute directory")
    root = root.resolve(strict=True)
    if not safe_relative(args.receipt) or not args.receipt.startswith("records/corpus/prune/"):
        parser.error("receipt must be under records/corpus/prune/ within task root")
    if args.apply and (not SHA.fullmatch(str(args.expect_plan_sha or "")) or not args.audit):
        parser.error("--apply requires --expect-plan-sha and --audit")
    if not args.apply and (args.expect_plan_sha or args.audit):
        parser.error("dry-run takes no apply-only arguments")

    def load_item(item, label):
        if not isinstance(item, dict) or not safe_relative(item.get("path")) or not SHA.fullmatch(str(item.get("sha256", ""))):
            raise ValueError(f"{label} missing path/SHA")
        path = checked_file(root, item["path"])
        size, actual = file_sha(path)
        if actual != item["sha256"]:
            raise ValueError(f"{label} bytes changed: {item['path']}")
        if size > 2_000_000:
            raise ValueError(f"{label} too large")
        return path.read_text("utf-8")

    try:
        receipt_path = checked_file(root, args.receipt)
        if receipt_path.stat().st_size > 2_000_000:
            raise ValueError("receipt too large")
        receipt_bytes = receipt_path.read_bytes()
        receipt = json.loads(receipt_bytes)
        checkpoint = receipt.get("checkpoint") if isinstance(receipt, dict) else None
        if not ID.fullmatch(str(checkpoint or "")):
            raise ValueError("invalid receipt checkpoint")
        ack_item = receipt.get("leadAck")
        corpus_item = receipt.get("corpusManifest")
        if not isinstance(ack_item, dict) or not isinstance(corpus_item, dict):
            raise ValueError("Lead ACK and corpus manifest must be pinned file objects")
        ack_path = ack_item.get("path")
        if not isinstance(ack_path, str) or not ack_path.startswith(f"records/corpus/prune/{checkpoint}/"):
            raise ValueError("Lead ACK must be in the same checkpoint prune records")
        if corpus_item.get("path") != "records/corpus/manifest.md":
            raise ValueError("frozen corpus manifest must be its canonical private path")
        capture_text = load_item(receipt.get("captureManifest"), "capture manifest")
        capture = json.loads(capture_text)
        lead = json.loads(load_item(receipt.get("leadAck"), "Lead ACK"))
        corpus_text = load_item(receipt.get("corpusManifest"), "frozen corpus manifest")
        policy = load_item(receipt.get("storagePolicy"), "approved run config")
        if receipt["storagePolicy"]["path"] != "records/run-config.md":
            raise ValueError("cleanup policy must be bound to run-config.md")
        capture_path = receipt["captureManifest"]["path"]
        if not safe_relative(capture_path) or not capture_path.startswith("logs/session-collect/"):
            raise ValueError("capture path outside private session collection")
        def lookup(rel):
            return file_sha(checked_file(root, rel))
        plan = build_plan(receipt, capture, lead, lookup, policy,
                          capture_path=capture_path,
                          receipt_sha=hashlib.sha256(receipt_bytes).hexdigest())
        for target in plan["files"]:
            if target["path"] in corpus_text:
                raise ValueError(f"frozen corpus manifest still references derived file: {target['path']}")
        plan_sha = digest_json(plan)
        if not args.apply:
            print(json.dumps({"action": "DRY_RUN", "planSha256": plan_sha,
                              **plan}, ensure_ascii=False))
            return 0
        if args.expect_plan_sha != plan_sha:
            raise ValueError("plan changed after dry-run; no files deleted")
        if not safe_relative(args.audit) or not args.audit.startswith(f"records/corpus/prune/{plan['checkpoint']}/audits/"):
            raise ValueError("audit output must be under this checkpoint's prune/audits/")
        audit_path = root / args.audit
        parent = audit_path.parent.resolve(strict=True)
        if (parent == root or root not in parent.parents
            or parent != audit_path.parent.absolute() or audit_path.exists()):
            raise ValueError("audit directory unsafe/symlinked or audit file already exists")
        with audit_path.open("x", encoding="utf-8") as audit:
            def append(event):
                audit.write(json.dumps(event, ensure_ascii=False) + "\n")
                audit.flush()
                os.fsync(audit.fileno())
            execute_plan(plan, plan_sha, lookup,
                         lambda rel: checked_file(root, rel).unlink(), append)
        print(json.dumps({"action": "APPLIED", "audit": args.audit,
                          "planSha256": plan_sha, "files": len(plan["files"]),
                          "bytes": plan["reclaimBytes"]}))
        return 0
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as error:
        parser.exit(1, f"prune refused: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
