# agent/

The agent itself: how a task runs, who does what, what bounds it, and how
its work is judged.

This directory was assembled from the kernel-team design package, which
previously sat under `docs/` as a self-contained bundle. It was never
documentation about the agent — it was the agent's definition, filed in the
wrong place.

| Path | Holds |
|---|---|
| [`loop/`](loop/README.md) | How one kernel task runs, start to promotion |
| [`roles/`](roles/README.md) | Who owns what, and what each may not do |
| [`policies/`](policies/README.md) | What bounds a run: approval classes, fan-out, isolation |
| [`method/`](method/README.md) | How results are judged: measurement protocol, design space |
| [`runtime/`](runtime/README.md) | Opt-in continuity guard prototype for a dedicated approved task; not installed |

The loop that drives a single kernel task lives here. The loop that changes
the agent itself lives in [`improvements/`](../improvements/README.md) and is
described in [docs/rsi-loop.md](../docs/rsi-loop.md).

## Status

Design, not runtime. The [Planner checkpoint](loop/checkpoints.md),
[Lead branch ledger](loop/branches.md) and [private corpus](loop/corpus.md)
contracts are documented, **not installed**. The optional
[continuity guard](runtime/README.md) provides a CPU-tested project-local
prototype, not an enabled hook, GPU lease or human approval mechanism. It
has not been validated against a live Web session. Internal wiki sources
and real run evidence are not published.

Related paths: launch prompts in [`prompts/`](../prompts/), evaluation cases
in [`evaluation/cases/`](../evaluation/cases/).
