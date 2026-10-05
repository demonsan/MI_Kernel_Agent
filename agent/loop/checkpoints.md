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

## Planner owns the goal and checkpoint state

Before task work starts, the Planner writes versioned, private task records:

- `records/goal.md`: one checkable **long-term finish condition**, bound to
  the approved spec and human decision. Only the Lead sets the runtime goal
  from it. Substantially changing the outcome, scope or acceptance needs new
  approval; the goal is not a history of attempts.
- `records/checkpoints.md`: ordered checkable checkpoints and statuses,
  **exactly one active checkpoint** while work remains (or a terminal reason),
  its one-sentence **short-term goal** and exit criterion, and the active
  record's path/revision/hash. State how that short-term goal advances the
  approved long-term goal. It may point to the stable path of the Lead's
  branch ledger for discovery but does not copy live jobs or their states.

A checkpoint is a meaningful state — baseline established, hypothesis
falsified or candidate passing correctness — not a vague activity. The
Planner creates its active record before the first task packet, with unknown
outcomes explicitly marked `not yet attempted`. At every transition or
result that changes the next decision, it versions the relevant checkpoint
record and index. Reordering, skipping or adding checkpoints requires a
reason and evidence, not a silent change to the approved long-term goal.
The Lead may explicitly perform the Planner function during intake before a
Planner exists, recording that authorship; it cannot self-issue human
approval. Afterwards neither role silently edits the other's artifacts.

## The record

One versioned record per checkpoint, created **on activation** and updated
as evidence arrives, at `evidence/runs/<run-id>/checkpoints/<checkpoint-id>.md`.
These are example paths for a private task root, not files to publish in this
repository. Each update points to actual artifact revisions rather than to
conversation summaries.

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

Reaching a checkpoint is a natural boundary for a consistent slice of the
run. If an approved private corpus is selected, a Collector may invoke an
**internal, separately installed** lossless session-log skill; its raw output
never enters this public repository. The signal carries the checkpoint ID,
not the logs. A consumer reads the approved record and original logs itself
rather than receiving a model-generated synopsis; see [corpus](./corpus.md).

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
