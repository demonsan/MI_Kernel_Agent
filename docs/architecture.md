# Architecture

An agent that improves GPU kernels, and revises itself from the evidence its
runs produce.

The kernel work is the visible half. The half that determines whether the
agent is still useful in six months is the other one: what happens to the
knowledge, the skills, and the workflows after a run finds that one of them
was wrong.

## Two loops, different admission rules

**The task loop** takes a kernel objective and produces a faster kernel with
evidence that it is still correct. It runs many times a day.

**The improvement loop** takes evidence a task run produced and changes the
agent. It runs rarely, and it is deliberately not automatic.

The asymmetry is intentional. A task-loop mistake costs one experiment. An
improvement-loop mistake is inherited by every run afterwards, silently,
because the agent's own reasoning is now built on it. So a change to the
agent is admitted the same way a kernel change is — against a frozen
baseline, reviewed by something that did not author it — and the record of
what was admitted survives the run that proposed it.

See [the improvement loop](rsi-loop.md) for what can change and what
evidence each kind of change requires.

## Layers

| Layer | Holds | Path | Changes when |
|---|---|---|---|
| Agent | Task loop, policies, roles | `agent/` | Process changes |
| Knowledge | Architecture pages, counter semantics, patterns, methodology | `skills/kernel-wiki/` | Hardware understanding changes |
| Capability | Counter collection, instruction trace, telemetry, clock control | `skills/mi450-*`, `skills/helios*` | Tool interfaces change |
| Workflow | Multi-step automations with their own provenance | `workflow/` | An automation changes |
| Evidence | Run and capture records | `evidence/` | Every run |
| Evaluation | Whether the agent is improving | `evaluation/` | A change is proposed |
| Improvement | Proposals and the admission record | `improvements/` | The agent changes |
| Instructions | Invariants and entry points | `AGENTS.md` | Rarely |
| Enforcement | Write permissions, GPU exclusivity, budgets, approvals | runtime, scheduler, hooks, CI | Deployment changes |

The last row is the one that decides whether any of the others mean
anything. Instructions and skills are advisory: they shape behavior but
cannot prevent it. Exclusive device access, write scoping, budget caps, and
approval checks are real only when a scheduler, an OS lock, a hook, or CI
enforces them. Where such a control is absent, the correct response is to
reduce autonomy or block the affected step — not to assume the instruction
was followed.

## Knowledge

Pages are partitioned by architecture family, with a separate partition for
architecture-neutral methodology. Every page declares its family in
frontmatter, and a query can be scoped to one partition, so a page written
for one family is never silently applied to another.

Each page carries a type and a confidence label:

| Label | Means |
|---|---|
| `source-reported` | Stated by a vendor document or specification |
| `cross-checked` | Confirmed by more than one source |
| `inferred` | Derived from indirect evidence |
| `experimental` | Observed in a controlled experiment |
| `measured` | Benchmarked with a stated environment, dtype, shape, and metric |

The label travels with the claim. A `measured` number without its
environment is not a `measured` number, and an `inferred` claim promoted to
`source-reported` by repetition is a defect — which is exactly the class of
defect the corrections ledger exists to catch.

## Evidence rules

Three rules do most of the work, and all three are refusals.

**Check what a capture can support before computing from it.** The
observability check runs before any metric. A counter that was defined but
not collected is a third state, distinct from present and from zero.

**Missing is not zero.** Unbound counters, unobserved events, and unknown
semantics are reported as gaps, never defaulted.

**Refusal is a result.** When the evidence cannot answer the question, the
answer is what is missing, why, and what would close the gap. A hedge is
indistinguishable from a measurement once it is quoted downstream.

## Analysis constraints

Guardrails, not style preferences. Each names a specific way a
plausible-looking conclusion turns out to be unsupported. The full list lives in the internal `docs/agent-flow.md`; the shape of them:

- Counts are not time; instruction share is not time share is not pipe-busy share.
- Different collection passes are not simultaneous.
- A ratio of two maxima may combine different hardware instances.
- A metric name containing "bandwidth" or "utilization" does not establish its unit.
- A local stall counter is not an end-to-end bottleneck.
- Correlation does not establish causation.

## Multi-role runs

Larger efforts split into two phases with different owners and deliberately
different verification biases: prototype optimization judged on sensitivity,
then integration judged on coverage and regression. Phase boundaries are
approval gates bound to exact revisions and hashes rather than to
conversation state.

Two properties keep the gates meaningful. Implementation never certifies
itself. And independent review runs in a fresh context on a different model
route, because a reviewer that inherited the author's reasoning is not
independent and nothing in the output reveals it.

Definition in [../agent/](../agent/README.md); the reasoning behind it in
[design-notes/kernel-team-v2.zh-CN.md](design-notes/kernel-team-v2.zh-CN.md).

## What exists today

| Component | State |
|---|---|
| Knowledge base and its corrections ledger | Working |
| Collection and control skills | Working |
| `workflow/pr-review` with cost and provenance tracking | Working |
| Multi-role orchestration design (`agent/`) | Defined, not installed |
| `agent/`, `evaluation/`, `improvements/`, `evidence/` | Reserved, empty |

The reserved directories carry a README stating their contract and nothing
else. They exist so the shape is visible before the content is, and so a
later addition lands somewhere already agreed rather than wherever the
author happened to be.
