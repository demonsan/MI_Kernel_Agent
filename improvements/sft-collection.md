# Online SFT collection

Recording agent runs as training data. Upstream document:
[amd-rl-runbook/agent-dev/skill-online-sft-collection.md](https://github.com/xysheng-AMD/amd-rl-runbook/blob/main/agent-dev/skill-online-sft-collection.md).

## This is not a skill, and must not be loaded as one

The upstream file is named like a skill, but it states its own requirement
plainly:

> 以 **middleware** 形式挂载……**Agent 完全无感知——不占用 tool call 配额、token 预算或注意力。**

> 你是谁：你是 **Harness 基础设施层的 middleware 配置 agent**。

It addresses an infrastructure configurator, not a kernel role. Loading it
into every teammate's context would break the property it exists to have —
the agent must not know it is being recorded, because an agent that knows
will act on it. The concrete failure is a kernel role reading integration
instructions and going off to attach middleware instead of doing kernel work.

Making it a plugin is therefore not a token optimization. It is the only form
that preserves the design. The token saving — roughly 4.8 KB of context per
teammate, multiplied by the roster, for a document no role may act on — is a
side effect.

## Why it belongs here

Recording runs to train on them is the improvement loop with a different
admission path. The corrections ledger revises knowledge through review; SFT
collection revises the model through training. Both take evidence a run
produced and change the agent with it, which is why the same caution applies:
a trajectory admitted as training data is inherited by every later run, and
the admission gates live offline for exactly that reason.

See [the improvement loop](../docs/rsi-loop.md).

## Runtime support

The upstream implementation targets a Python harness and needs one of
`harness.on_event`, `harness.register_hook`, or `harness.add_middleware`.
It cannot be dropped into a TypeScript harness; a port must emit the **same
JSONL schema**, because that file is the contract with the offline pipeline.

A DSH plugin is feasible. Its session event stream carries what the recorder
wants, subscribed once per session rather than per role:

| Upstream event | DSH event | Note |
|---|---|---|
| `tool_call` | `tool/call` | `{ turn, step, callId, name, arguments }` |
| `tool_result` | `tool/result` | |
| `reasoning` | `assistant/attempt` | Reasoning arrives in the attempt's stream records |
| `inbox` | `agent/inbox/spliced` | |
| `present` | `deliverables/presented` | |
| `session_end` | `session/end-seed` | |
| `file_read` / `file_write` | — | **Derived**, not native: filter `tool/call` by tool name and path |

Two differences worth deciding on rather than discovering later.

**File events are derived.** DSH has no first-class file event; reads and
writes appear as tool calls. A port reconstructs them by filtering on tool
name and path suffix, so the filter is part of the port, not of the schema.

**DSH emits compaction events the upstream schema has no slot for** —
`compaction/start`, `compaction/prune`, `compaction/summary`. For training data
this is not noise: it records what context was dropped before a decision was
made, which is otherwise invisible in the trajectory and changes how a later
reader should interpret it. Extending the schema is a decision for whoever
owns the offline pipeline.


## A collector teammate, instead of a plugin

A dedicated teammate that dumps every member's session log when the Planner
reaches a checkpoint, saving one file per role. Unlike the middleware, this
needs nothing added to the harness, which is why it is the approach that can
start today.

### Verified, not assumed

Session logs already persist per member, side by side, addressable by the id
`list_agents` returns:

```
$DSH_HOME/sessions/<workspace-slug>/<session-uuid>/session.v3.jsonl.zstd
```

Checked on this machine: the workspace slug is derived from the workspace
path, the per-session directory is the bare uuid, and a teammate created
during an earlier session appears there beside the lead's own log.

**The existing dump tool no longer runs against this harness.**
`workflow/pr-review/tools/dump_subagent_log.py` requires `DSH_SESSION_JSONL` and exits
without it. That variable is not exported by the current build and does not
appear anywhere in its source; `DSH_SESSION_ID` and `DSH_HOME` are. The tool
also opens `session.jsonl.zstd` while the current file is `session.v3.jsonl.zstd`.
Both need fixing before that tool is reused or copied.

### The collector must not be the pipe

**The teammate triggers a script; it does not read and re-emit the log.** For
training data, fidelity is the entire value — a trajectory paraphrased or
truncated by an intermediate model is worse than no trajectory, because it
looks usable. Routing megabytes of log through a model's context also costs
per dump what a file copy costs once.

So the role is: receive the checkpoint signal, call the dump script once,
report the manifest it wrote. The model handles a signal and a summary; the
bytes never enter its context.

### What it captures, and what it does not

**This is indexing, not rescue.** The logs persist whether or not anything
dumps them. What the collector adds is role attribution, checkpoint
boundaries, and a copy outside the harness's own storage. Stating that
plainly matters, because a collector justified as preventing data loss will
be trusted to have prevented data loss.

**A running member's log is being appended to.** Reading a live
zstd stream can fail or lose its tail. Either dump only settled members —
`list_agents` reports status — or tolerate a truncated tail and record which
dumps were taken live. Silently producing a short file is the failure mode
to avoid.

**One roster slot, permanently.** Members cannot be deleted, so a collector
costs a slot for the life of the team. Acceptable for one; worth knowing
before adding a second instrumentation role.

### Relation to the middleware

These are not competing designs for the same thing. The middleware records
in-loop and needs harness support; the collector copies after the fact and
needs none. For SFT data the collector is sufficient, because the persisted
log is a superset of what the upstream buffer captures — it also carries the
compaction events the upstream schema has no slot for.

Either way the offline pipeline is the consumer, so whichever runs must emit
its JSONL schema rather than a convenient one.
## Status

The capture action exists as a skill: [`skills/session-collect`](../skills/session-collect/SKILL.md),
tested against a live roster. A dedicated collector teammate is optional and
none is created by default — see the role contract in
[`agent/roles/contracts.md`](../agent/roles/contracts.md).

No plugin exists, nothing is wired to the offline pipeline, and no run is
recorded for training. The dump tool that would have been the starting point
is broken against the current harness in the two ways recorded above.

Two defects surfaced by running the collector rather than by reasoning about
it. Keying output files by role alone silently dropped one of two members
sharing a name after a replacement. And a single stat comparison reported the
collector's own running session as idle, so live detection now combines
member status, self-identity, file growth, and decompression completeness.
