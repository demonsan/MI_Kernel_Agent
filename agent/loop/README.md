# agent/loop/

How one kernel task runs.

| File | Holds |
|---|---|
| [`task-loop.md`](task-loop.md) | Intake, gates, baseline, the bounded hypothesis loop, promotion, resume |
| [`two-phase.md`](two-phase.md) | The prototype/integration split and the two verification biases |
| [`checkpoints.md`](checkpoints.md) | Checkpoint decomposition, the run goal, and the per-checkpoint state record |

The gate sequence and the state chain are defined in `task-loop.md`; every
other file in `agent/` refers to them rather than restating them.
