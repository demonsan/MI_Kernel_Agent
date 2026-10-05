# agent/loop/

How one kernel task runs.

| File | Holds |
|---|---|
| [`task-loop.md`](task-loop.md) | Intake, gates, baseline, the bounded hypothesis loop, promotion, resume |
| [`two-phase.md`](two-phase.md) | The prototype/integration split and the two verification biases |
| [`checkpoints.md`](checkpoints.md) | Planner-owned long/short goals, active checkpoint and its versioned evidence record |
| [`branches.md`](branches.md) | Lead-owned independent branch DAG and early handoffs |
| [`corpus.md`](corpus.md) | Independently admitted private Phase-1 corpus and conditional optimization cards |

The gate sequence and the state chain are defined in `task-loop.md`; every
other file in `agent/` refers to them rather than restating them.
