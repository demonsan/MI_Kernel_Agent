# Checkpoints and the run goal

How a long task keeps its direction, and how a round that starts cold finds
out what has already been tried.

## The mechanism this compensates for

A same-session goal re-injects exactly three things at the start of every
continuation round:

```
Objective: <the objective string>
Round: <n>/<max>
Continue working toward the objective in this same session. Treat the current
workspace, tool results, and durable session state as authoritative; inspect
them instead of assuming earlier narration is still current.
```

**The goal is an anchor, not a memory.** It restates the destination every
round, which is what stops the direction drifting. It carries no record of
what was attempted or what happened, so a round that starts after compaction
knows where it is going and nothing about where it has been.

That gap is why long runs re-try an approach that already failed, or abandon
one that was working. The round prompt names the fix itself: durable state is
authoritative, narration is not. Checkpoint records are that durable state.

Capacity is not the constraint. The round limit defaults to **256** and is
raisable by editing the goal; hitting it blocks with `round-limit` rather than
failing, and raising the cap re-arms the same goal. The objective string has
no length limit — but it is the anchor, edited rarely and read every round.
Do not accumulate state in it.

## The Planner owns the decomposition

Before the loop starts, the Planner produces:

**One goal statement for the Lead.** A single sentence naming the finish
condition in terms that can be checked, not pursued: a bucket target met with
correctness evidence, not "make the kernel faster". This is what the Lead
passes to the goal, and it is what every round will see.

**A checkpoint list.** Each checkpoint is a state the run can be in that is
independently meaningful — a baseline established, a hypothesis falsified, a
candidate passing correctness — not a task someone performs. A checkpoint
that cannot be true or false is a step, not a checkpoint.

Checkpoints are ordered but not a schedule. The loop may reach them out of
order, skip one that a finding made irrelevant, or add one; each of those is
recorded as a revision to the list with its reason.

## The record

One record per checkpoint, written when the checkpoint is reached, at
`evidence/runs/<run-id>/checkpoints/<checkpoint-id>.md`.

| Field | Holds |
|---|---|
| Checkpoint | Which one, and whether it is met, abandoned, or revised |
| Attempted | Each approach tried, as a claim that can be checked |
| Effect | What each attempt produced — the number, the failure, the contradiction |
| Ruled out | What this checkpoint establishes is **not** worth retrying, and why |
| Evidence | Revisions, hashes, and record paths; never a summary standing in for them |
| Next | The single most informative next action, and what would change it |

**The `Ruled out` field is the one that prevents the loop.** A record that
only says what succeeded lets a later round re-derive a dead end at full
cost. An attempt that failed is a result, and it is cheaper to write down
than to repeat.

**`Attempted` and `Effect` stay paired.** An attempt without its effect is
narration; an effect without its attempt cannot be acted on.

## Signalling on a checkpoint

Reaching a checkpoint is the natural boundary for anything that wants a
consistent slice of the run — recording trajectories for training is the
current candidate, described in
[../../improvements/sft-collection.md](../../improvements/sft-collection.md).
The signal carries the checkpoint id and nothing else; whatever consumes it
reads the record and the logs itself rather than being handed their contents.

## Reading them

A round that resumes reads the checkpoint list and the records before acting,
for the reason the round prompt gives: earlier narration in the conversation
may have been compacted away, while these files are current. Reconcile them
against the actual workspace, jobs, and leases — a record saying a checkpoint
was met is a claim about the past, and the artifacts it names either exist or
do not.

## Where this stops

Checkpoint records describe **one run**. Evidence that the agent itself
should change — a skill that lost a counter, a policy that fired too late —
belongs in [the improvement loop](../../docs/rsi-loop.md), because a record
that ends with the run cannot improve anything after it.
