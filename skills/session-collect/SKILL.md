---
name: session-collect
description: Copy each team member's session log out per role at a checkpoint boundary, with a manifest recording which dumps were taken live. Use when a run needs its trajectories preserved for later analysis or training. Loads on demand; it is not a default skill for any role.
---

# Skill: session-collect

> INTERNAL-ONLY. Collects existing logs; it does not intercept, and it adds
> nothing to the agent loop.

## When to use

At a checkpoint boundary, when the run's trajectories should be preserved
with role attribution and a frozen boundary — for later review, or as input
to an offline training pipeline.

**Do not load this by default in every role.** Nothing in a kernel task needs
it, and a role that reads collection instructions can decide to act on them.
Whoever is asked to collect loads it then.

## The one rule

**Run the script. Never read the logs and re-emit them.**

A trajectory paraphrased or truncated by a model in the middle is worse than
no trajectory, because it still looks usable. The script writes the files;
you report the manifest it printed. Megabytes of log never enter a context.

## Usage

```bash
# What sessions exist
python scripts/collect.py --list

# Collect the whole team — no roster input needed
python scripts/collect.py --checkpoint <id>

# From outside DSH, name the Lead
python scripts/collect.py --lead <lead-session-id> --checkpoint <id>

# Only specific members (skips team discovery)
python scripts/collect.py --member planner=<session-id> --member lead=<session-id>

# Team discovery, keeping only some roles (repeatable, exact roster name)
python scripts/collect.py --checkpoint <id> --role implementer --role implementer-demos
```

`--role` filters **after** the roster is read from the Lead's log, so the
selection is a subset of the Team's own record rather than a hand-written
list, and every superseded session of a kept role is still collected. Add
`--role lead` to keep the Lead's log too. The manifest records
`role_filter`; a name that matches no roster member is reported on stderr,
not silently ignored. It cannot be combined with `--member`.

**The default collects the whole team, and that is the mode to use.** The
script finds the Team Lead by following each session's `parentSession` link
up from `DSH_SESSION_ID`, so it works the same whether the Lead or a
dedicated collector teammate runs it. It then reads the roster from the
Lead's own log — the `team/member` events record every member ever admitted,
with its session id, route, and supersession. Replaced teammates are included:
a superseded teammate did work, and its log is the only record of it.

**Do not build the roster from `list_agents`.** From 0.1.7 it no longer returns
session ids, so its output cannot locate a log. An earlier version of this
skill took `list_agents` output as input and would now collect nobody.

`--member` exists for collecting a subset on purpose. It skips discovery, so
the manifest adds a completeness hint that team mode does not need. A **Team
roster contains persistent teammates, not automatically every ephemeral
subagent**: for complete kernel-optimization prompts, first use whole-Team
mode, then explicitly collect each child session ID recorded in the
Implementor iteration manifest after that child settles. Use a **separate,
uniquely named private `--out` directory** for the child collection; do not
replace the full-Team manifest with a filtered/explicit one. Supply the **full** child session ID, not an 8-character prefix or a job ID;
collection now rejects missing/ambiguous session resolution rather than
silently taking another member's prompt. If the child session ID or raw log is
unavailable, mark that iteration incomplete rather than claiming complete
trajectories.

## Output

Collections land in the workspace's own log tree, beside the run they
describe:

```
<workspace>/logs/session-collect/<checkpoint>/
  manifest.json
  <role>/<full-session-id>-<sha-prefix>-session.vN.jsonl.zstd  # exact original bytes, or uncompressed original filename
  <role>/<full-session-id>.jsonl                       # derived convenience view, NOT byte-identical
```

`--workspace` overrides the root (default: current directory); `--out`
overrides the whole path. For Implementor prompt/log archiving, **pass an
approved private task-root `--out` explicitly**; do not rely on the knowledge
repository's current directory as the default. Collected logs can include
internal prompts, source or data classifications — enforce permitted access,
retention and backup. **Bulk evidence is not a Git artifact; never commit it.**

**One directory per role, one derived view per full session ID, and
content-addressed raw snapshots per session.** A replaced teammate keeps
its predecessor's name, so a file keyed by role alone drops one of the two
silently. Repeated live/final captures of the same session yield distinct raw
hash names rather than silently overwriting the original captured bytes. This was found by running the collector against a roster that had
one — not by reasoning about it.

## Reading the manifest

| Field | Means |
|---|---|
| `capture_state` / `live_capture_count` | `IN_PROGRESS` while writing; `INCOMPLETE_PREFIX` if a roster member is missing/live/unparsable; `SNAPSHOT_READY` when listed sessions are captured without those gaps (**neither** certifies unlisted child/corpus completeness); count of live prefixes |
| `mode` | `team` (roster from the Lead's records) or `explicit` (`--member`) |
| `lead` | The Lead session the roster was read from |
| `members_collected` | Members whose logs were written |
| `events` | Events written |
| `log_version` | Format version of the source file copied — the newest present |
| `raw_output` / `raw_sha256` / `raw_bytes` | Hash-verified exact original session file bytes for a content-addressed snapshot; **use these for raw prompt/log retention**, not the derived JSONL |
| `output` / `output_kind` | Parsed and reserialized JSONL convenience index, **not** byte-identical to the original and may omit an unparsable live tail |
| `superseded_by` | Set on a replaced teammate: the session that took its name |
| `live_capture` | The log may still have been growing when it was read |
| `live_reasons` | Which signals fired: `collector-own-session`, `written-recently`, `file-grew`, `partial-decompress` |
| `decompress` | `complete`, or how many bytes were salvaged from a truncated frame |
| `unparsable_lines` | Lines that failed to parse, usually a partial tail; nonzero marks `live_capture`/incomplete rather than suppressing the original bytes |
| `uncollected_count` | Explicit mode only: other sessions in this workspace written since the oldest collected log |

`uncollected_count` appears only when members were named by hand. In team
mode the roster is the Team's own record and is authoritative; a time-window
guess there reported 111 "uncollected" sessions against a complete six-member
roster, because one member was old enough to widen the window. It is a hint
for explicit mode, not a completeness check.

**Each session is read at its newest log format.** A session migrated to a
newer format keeps its older file beside the new one — `session.v3.jsonl.zstd`
next to `session.v4.jsonl.zstd`. Reading a fixed file name returns the
pre-migration snapshot with no error. The manifest records which version was
read; older sessions legitimately have only v3.

**A live capture is not invalid — it is incomplete, and says so.** The
collector's own session is always live: it is writing the run that collects
it. Treat a live dump as a prefix of the eventual log, and re-collect after
the member settles if completeness matters. Supply a NEW private `--out`
directory for every later capture of the same checkpoint; the script refuses
to overwrite an existing `manifest.json`. Existing raw snapshots and old
completeness claims remain attributable, never silently rewritten.

Detection combines signals deliberately. A single stat comparison misses a
member that simply did not write during the microseconds the file was read —
observed while testing this skill, where the collector's own running session
reported itself idle. `written-recently` (modified within two minutes) stands
in for member status, which the Team's durable records do not carry.

## Optional checkpoint-local pruning of expired intermediate views

After the Collector has **processed** one Implementor checkpoint and frozen
its corpus/iteration inventory, it may reclaim parsed `output` JSONL files;
`raw_output` originals remain. This is a separate action, never part of the
capture command. The private run config must include exact lines
`Derived log cleanup: APPROVED checkpoint=<id>`,
`Raw retention owner: <owner>`, `Raw backup location: <location>`. Collector
writes an immutable receipt under `records/corpus/prune/<id>/`, naming its
`collectorSessionId`, `processedIterationIds`, `referencesRepointed: true`,
`status: PROCESSED`, `{path,sha256}` for the session capture,
`records/corpus/manifest.md`, `records/run-config.md` and a **same-checkpoint**
Lead ACK under `records/corpus/prune/<id>/`, and an `entries` list of exact `kind:
"derived-jsonl"`, `role`, `session_id`, `path`, `bytes`, `sha256` targets.
Lead ACK is a separate format-1 JSON with matching checkpoint, capture/corpus
SHA and iteration IDs, `permission: "PRUNE_DERIVED_ONLY"`,
`allTargetJobsTerminal: true`, `referencesRepointed: true`, and a list of
`implementorSessionIds`. Lead must verify these statements against actual
jobs and refs; file hashes cannot prove human identity or job liveness.

```text
python scripts/prune.py --task-root <approved-absolute-private-task-root> --receipt records/corpus/prune/<id>/<receipt-id>.json
# Inspect the DRY_RUN exact paths, byte count, retained raw paths and planSha256.
python scripts/prune.py --task-root <same-root> --receipt <same-relative-receipt> --apply --expect-plan-sha <exact-dry-run-hash> --audit records/corpus/prune/<id>/audits/<new-audit-id>.jsonl
```

The audit parent is prepared in the private task root, the audit file must
**not** exist. STARTED, each per-file DELETING/DELETED tombstone and COMPLETE
are fsynced in order; interruption leaves a partial audit needing manual
reconciliation, never silent success.
Neither mode accepts globs or recursive paths. `prune.py` rechecks raw and
derived byte sizes/SHA immediately before every unlink, rejects symlinks,
hardlinks, stale receipts, live/unparsable targets and paths outside the task
root. It **never** targets source DSH logs, compressed `raw_output`, raw
Implementor prompt/kernel source/build/child logs, Evidence Owner traces or
frozen manifests. Deleting a unique raw copy requires a different approved
retention/backup operation; `PROCESSED` alone does not authorize it. See the
[corpus lifecycle](../../agent/loop/corpus.md).

## Requirements

Python with a zstd backend: 3.14+ provides `compression.zstd` in the
standard library; otherwise `zstandard` or `pyzstd`. The script reports
which backend it used and exits with an actionable message if none is found.

Session store location comes from `DSH_HOME`, defaulting to `~/.dsh`.
Sessions are grouped by workspace, so the script scans workspaces for the id
rather than assuming which one a member belongs to.

## What this does not do

**This is indexing, not rescue.** The logs persist whether or not this runs.
What it adds is role attribution, a checkpoint boundary, and a copy outside
the harness store.

It performs no filtering, no extraction, and no quality gating, and it is not
built against any particular consumer. The output is the event log as it was
written, split by role; whatever later reads it decides what to keep.
