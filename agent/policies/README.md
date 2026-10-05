# agent/policies/

What bounds a run.

| File | Holds |
|---|---|
| [`change-classes.md`](change-classes.md) | Which kernel edits are self-serve, which need both verifiers, which return for re-approval |
| [`parallelism.md`](parallelism.md) | Independent CPU work, per-branch handoff, bounded fan-out |
| [`gpu-scheduling.md`](gpu-scheduling.md) | Per-device versus node-scoped GPU jobs and the supervised-serial fallback; policy only |

Stopping rules and budget caps currently live with the loop in
[`../loop/task-loop.md`](../loop/task-loop.md). They belong here once there is
more than one consumer of them.
