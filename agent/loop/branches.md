# Lead-owned branch ledger — DRAFT

Planner checkpoints answer **which goal and short-term state matter now**. The
Lead's private, versioned `records/branch-ledger.md` answers **which independent
explorations, child jobs and downstream dependencies are pending or complete**.
They are separate authorities: Planner owns `records/goal.md`,
`records/checkpoints.md` and checkpoint evidence records; Lead owns the branch
ledger and task DAG. Each dispatching teammate owns the signed result for its
own branch at `records/branches/<branch-id>.md`. A task-board card is scheduling
state, not a substitute for these records.

At dispatch, the Lead records the stable branch ID, parent task/experiment,
dependencies, dispatching teammate, child/job ID, approved checkpoint ID and
exact index revision/hash, inputs, write scope, expected checks and budget.
On every handoff it records the branch outcome and evidence path/hash, the
Lead's next decision and any downstream task IDs. Preserve failed, cancelled
and superseded branches rather than deleting history.

A teammate may hand over **one** independently settled branch before its
other children finish. Once the Lead checks the signed branch record and
actual job state, it can schedule work depending only on that branch. The
teammate continues to own its other children. `ready-for-downstream` is
not independent correctness certification, a winning kernel or completion
of the parent task. Cross-branch rankings, phase gates and final reports
wait for every *relevant* branch to settle or be explicitly cancelled with
the effect on the claim recorded.

The ledger points **to** the Planner's exact checkpoint revision. Planner may
cite settled branch evidence in an `Attempted`/`Effect` entry, but does not
mirror the live child-job roster. After checkpoint revision the Lead examines
all open branches: keep only those still in scope with a written rationale;
otherwise pause, cancel or supersede them. Never silently relabel evidence
from a previous goal as evidence for the new one.

At every continuation round or resume, reconcile goal, checkpoint, branch
ledger, task-board hints, actual worktrees, live jobs and resource ownership
before new dispatch. If the record is missing, stale or contradicted by a
running child, **stop new work and investigate**. This document is a process
contract, not an installed hook, resource lock or automatic resume mechanism.
