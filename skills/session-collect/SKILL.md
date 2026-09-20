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

# Collect the current roster (list_agents output saved as JSON)
python scripts/collect.py --out <dir> --members-json members.json --checkpoint <id>

# Or name members explicitly
python scripts/collect.py --out <dir> --member lead=<session-id> --member planner=<session-id>
```

`members.json` is what `list_agents` returns. Pass it through unchanged:
the `status` field feeds live-capture detection.

## Output

```
<dir>/
  manifest.json
  <role>/<session-prefix>.jsonl
```

**One directory per role, one file per session.** A replaced teammate keeps
its predecessor's name, so a file keyed by role alone drops one of the two
silently. This was found by running the collector against a roster that had
one — not by reasoning about it.

## Reading the manifest

| Field | Means |
|---|---|
| `events` | Events written |
| `live_capture` | The log was being appended while it was read |
| `live_reasons` | Which signals fired: `member-running`, `collector-own-session`, `file-grew`, `partial-decompress` |
| `decompress` | `complete`, or how many bytes were salvaged from a truncated frame |
| `unparsable_lines` | Lines that failed to parse, usually a partial tail |

**A live capture is not invalid — it is incomplete, and says so.** The
collector's own session is always live: it is writing the run that collects
it. Treat a live dump as a prefix of the eventual log, and re-collect after
the member settles if completeness matters.

Detection combines signals deliberately. A single stat comparison misses a
member that simply did not write during the microseconds the file was read —
observed while testing this skill, where the collector's own running session
reported itself idle.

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

It performs no filtering, no golden-path extraction, and no quality gating.
Those belong to the offline pipeline — see
[improvements/sft-collection.md](../../improvements/sft-collection.md).
