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

## Status

Not integrated. No plugin exists in this repository or in the harness, and
nothing in an agent run is currently recorded for training.
