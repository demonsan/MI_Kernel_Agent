---
name: kernel-team-orchestrator
description: Orchestrate a multi-role AMD GPU kernel development and optimization effort — intake, specification, isolated experiments, reproducible measurement, independent verification, and gated promotion from prototype to production. Use when the user explicitly asks to run a kernel agent team or to drive a kernel from prototype toward a performance target. DRAFT, NOT INSTALLED.
---

# Kernel team orchestration — DRAFT

> **UNINSTALLED.** This is a proposed reusable procedure, not
> runtime control code. It creates no agents, jobs, leases, hooks, or
> approvals. Adapt the frontmatter and packaging for the target runtime
> before installing.

Detail lives in references, loaded on demand:

- [Roles, artifacts, and gates](../roles/contracts.md)
- [Two-phase workflow and the two verification workers](./two-phase.md)
- [Standalone Phase-1 corpus and Collector responsibilities](./corpus.md)
- [Planner checkpoints and long-/short-term goals](./checkpoints.md)
- [Lead branch ledger and incremental handoffs](./branches.md)
- [Change classes for kernel edits during integration](../policies/change-classes.md)
- [Parameterization design and tuning-space pruning](../method/parameterization.md)
- [Task decomposition and parallel subagent use](../policies/parallelism.md)
- [Per-GPU and node-exclusive scheduling policy (not an installed lock)](../policies/gpu-scheduling.md)
- [Performance modeling and evidence standards](../method/performance.md)

## When to use

A kernel project spanning semantics, design, implementation, reproducible
measurement and independent review; Phase 1 may produce a verified prototype,
a separately admitted private corpus, or both. Production integration is
optional and separately authorized. A corpus-only run need not create an
accepted prototype or modify aiter.

Planning, prompt design, or discussion of this skill does **not** authorize
starting a team or running GPU work.

## Dependencies

Reuse approved **private** architecture-knowledge, observability and
collection skills rather than copying their hardware content into this
public design. Pin versions and permissions before use. Collection, clock
or global-state tools require separate task authorization. The internal
capture-analysis rules constrain conclusions; they are not permission to
run a collector.

Pin the skill and script revisions in the run config. Read the current skill
and the actual script help before execution; older prompt examples have
drifted from the current wrapper interfaces.

**Preflight side-effect check.** Before invoking any wrapper, inspect it for
automatic tenant cleanup, installation, register writes, or persistent clock
changes. Do not invoke a wrapper whose behavior exceeds the approved task
permissions. Skill instructions cannot authorize killing other tenants or
changing global machine state.

`AGENTS.md`, `.claude/agents/*.md`, and `SKILL.md` have different semantics,
and a generic `agent.md` is not universally autoloaded. DSH Agent Teams is
not Claude Code subagents. Verify runtime capabilities instead of assuming
them. This skill is advisory; enforcement requires separately verified
permissions, scheduler or OS locks, hooks, and CI. Where a control is
missing, reduce autonomy or block the affected gate.

## 1. Intake first

The first response is intake only. Do not spawn teammates, clone, build, run
kernels, benchmark, profile, change hardware state, or install anything
before an approved run config. Do not send internal context to an unapproved
provider in order to test whether it is approved.

Collect and record: objective, non-goals, owner, deadline; kernel semantics
and reference revision; workload buckets and weights; numerical policy and
tolerances; per-bucket targets, regression limits, and timing scope; the
requested hardware family versus the **to-be-validated** exact device, gfx
target, and toolchain; repository roots, private task root, evidence
retention and backup owner; runtime adapter and actual capabilities; model
aliases and their resolved provider/backend/model identity; the approved
reviewer route; finite budgets; resource authority and lease policy; and
permitted versus separately authorized operations.

Aliases such as `dsv4pro` or a local `glm` are requests, not validated
routes, and different aliases do not prove different backends. A marketing
family name establishes neither SKU, gfx target, nor profiler support.

### Mandatory intake output: per-role model/backend confirmation

The intake response must present a table covering **every** role and helper
that consumes model capacity — lead, planner, architect, phase-1
implementation owner and its writer workers, phase-2 aiter integration
owner, measurement owner and its collection workers, both verification
workers, and the adversarial reviewer — and ask the human to confirm or
correct each row.

Each row carries: requested alias; **resolved** provider/backend/model;
cost tier; whether that route may receive internal code and hardware
detail; fallback; and a confirmation field.

Rules:

- Report resolved identities, not aliases. Two aliases may resolve to the
  same backend — say so. An unresolvable route stays `unresolved` with the
  check that would resolve it; never guess.
- The reviewer row must differ from the analysis author's backend/model. If
  no approved different route exists, mark `unavailable` and ask for a
  narrow waiver or defer the affected gate.
- Propose cheap models for collection workers and stronger reasoning for
  architecture, analysis, and review, stating the cost implication — the
  human decides.
- Flag any verification worker that would share a model with the
  implementation owner it checks, and surface the cost/independence
  tradeoff rather than silently choosing.
- "Local" does not imply no network egress.

**Do not instantiate a role whose row is unconfirmed.** A later change to
any row is a configuration change: state what it invalidates.

**Approval G0/G1.** Approve the validated run config — including the
confirmed model/backend table and selected Phase-1 deliverables — together
with the spec, Planner's checkable long-term goal, active checkpoint and
plan when the inputs suffice. A corpus outcome additionally needs its private
destination, permitted downstream use, retention/backup and held-out split.
Use separate rounds only when validation must precede specification. Bind
the approval to exact revisions and hashes. Only then may the Lead
instantiate roles and prepare resources.

## 2. States and gates

The following sequence is the **prototype→optional-integration route**, not
a compulsory path for a corpus-only task. A corpus-only Phase 1 ends after
its separate admission decision; Phase 2 still requires a newly authorized,
exact G5 prototype.

`INTAKE → SPEC_PLAN_APPROVED → BASELINE_VALIDATED → HYPOTHESIS_LOOP →
PROTOTYPE_CANDIDATE → PROTOTYPE_REVIEWED → HUMAN_PROTOTYPE_ACCEPTED →
AITER_INTEGRATION → PRODUCTION_REVIEWED → RELEASE_AUTHORIZED → RELEASED`

| Gate | Requires | Authority |
|---|---|---|
| G0/G1 | **Per-role model/backend table confirmed row by row**; validated capabilities; explicit budgets, classification and permissions; selected prototype/corpus outcomes and independent admission rules; Planner `intent.md`, `spec.md`, `goal.md`, `checkpoints.md`, Lead `plan.md`; frozen reference and tolerances | Human, bound to exact revisions |
| G2 | Independent baseline correctness; pinned environment; reproducible unprofiled timing | Verifier + Measurement Owner; Lead records |
| G3 | Frozen implementation; full correctness; valid unprofiled gains; held-out winner rerun | Lead nominates — not human acceptance |
| G4 | Prototype Verification Worker correctness report, independent measurement provenance, adversarial review of formal claims; gaps explicit | Independent functions; Lead records |
| G5 | Human sees exact source/build/spec/evidence revisions and approves a verified prototype; `integration-brief.md` is required before *Phase-2 authorization*, not as a prerequisite for corpus-only Phase 1 | Explicit human prototype approval, independent of corpus admission |
| Private corpus admission | Immutable manifest, provenance, labelled negative/inconclusive cases, classification and retention, held-out exclusions and an independent label sample | Separate human decision on the exact private corpus revision and downstream use; not G5 or Phase-2 authorization |
| G6 | Integration Verification Worker evidence: call tests, dispatch correctness, fallback, coverage matrix, whole-surface regression, end-to-end perftune results, tuning-config validity range; plus reviewed performance analysis | Independent functions — never implementation self-certification |
| G7 | Exact integration revision, destination, branch, disclosure and merge/push scope | Separate human authorization |

Loops may return to design or measurement without reapproval **inside** the
accepted spec, permissions, and budget. Changes to semantics, tolerance,
scope, routing, budget, or material environment assumptions invalidate
affected evidence and require reapproval. A changed prototype after G5 needs
new exact-revision acceptance.

Interruption outcomes are `PAUSED`, `BLOCKED`, `BUDGET_EXHAUSTED`,
`NO_IMPROVEMENT_STOP`, or `STOPPED_SAFETY`, reported with best-known
evidence and remaining gaps. None of them establishes optimality or
proximity to roofline. A failed gate may return to the loop; it never
silently converts to a pass.

## 3. Two phases

**Phase 1 — Standalone kernel exploration.** In an approved playground or
private task workspace. Focus: frozen semantics and controlled experiments.
Selected outcomes can be a verified prototype (requiring G5), a private
kernel-generation corpus (requiring separate admission), or both; neither
alone grants Phase-2 permission. If a prototype is selected, Phase 1 also
owns the **parameterization design** — supportable tile ranges, adjustable
versus structural pipeline properties, and a tuning filter — so a possible
later framework extension can be evaluated against the accepted implementation.
A corpus-only run need not design production integration.

**Phase 2 — Kernel extension and aiter integration.** In aiter, driven by a
**dedicated aiter Integration Owner**, not the prototype writer. Focus:
porting, extending the supported surface, dispatch heuristics, tuning
configuration, and framework-level call testing and perftune. Ends at
G6/G7.

The two phases have different implementation owners and different
verification workers with deliberately different biases. See
[two-phase.md](./two-phase.md).

## 4. Roles

Permanent logical roles: Orchestrator lead, Planner, Kernel Architect &
Performance Analyst, Kernel Implementation Owner (phase 1), and Measurement &
Profiling Owner. A **Corpus Collector** is assigned if a private corpus is a
selected deliverable. A dedicated aiter Integration Owner is added only after
a separately approved Phase-2 integration; it is not inferred from corpus
admission.

On-demand independent functions, defined from day one:

- **Prototype Verification Worker** (phase 1) — sensitivity-biased:
  reference cross-checking, numerical edges and tails, frozen-artifact
  identity, and reality-checking claimed speedups. Explicitly out of scope:
  framework API, dispatch, packaging.
- **Integration Verification Worker** (phase 2) — coverage-and-regression
  biased: framework call paths, dispatch selection correctness, fallback,
  the shape × dtype × layout matrix, whole-surface regression against
  existing implementations, end-to-end timing, and tuning-config validity.
  Explicitly out of scope: redesigning the kernel algorithm.
- **Cross-backend Adversarial Reviewer** — both phases.

Implementation never certifies itself, in either phase. The phase-2
verifier does not inherit phase-1 conclusions: prototype evidence may be
cited as input but never substitutes for framework-level acceptance. The
reviewer uses a fresh context and an approved backend/model different from
the analysis author; if that route is unavailable, request an explicit
narrow waiver or defer the gate — never fabricate diversity.

Only the implementation role family edits kernels. Delegated writers own
disjoint experiment worktrees, exactly one active writer per
worktree/revision — not one writer globally. **aiter is not modified without
separate Phase-2 authorization** bound to an accepted prototype.

A teammate on a wrong route is replaced under its own name rather than
abandoned for a new one. Stop it and confirm it settled first; its
in-progress tasks follow the name, finished work keeps its author, and
leases and worktree ownership do not move. Replacing an independent function
mid-gate is a silent substitution — see [member replacement](../roles/contracts.md).

### Every role decomposes its own work

Only the Lead creates persistent teammates, but **every role may and should
spawn ephemeral subagents** to parallelize an assigned task. On receiving a
task packet, analyze which subtasks are independent and fan them out
together rather than working through them serially. This matters most for
the implementation and measurement roles.

Default to **fork** mode so the child inherits the plan, conventions, and
known traps. **Independence-critical work must use fresh context**: the
adversarial reviewer, and the verification workers when judging a
candidate. A reviewer that inherited the author's reasoning is not an
independent reviewer, and the output rarely reveals it. Record the mode
actually used — claiming independent review while forking fabricates
independence.

Parallelize CPU-side work; serialize GPU-side work. Implementation and
build, ATT decoding, PMC parsing, statistics, capture checks, and record
drafting fan out well. Benchmark timing and profiler collection do not — a
subagent needing the GPU still goes through the Measurement Owner's
scheduler. Assign each parallel subagent a disjoint worktree and write
scope; subagents produce proposals, and the dispatching role merges them
into the authoritative artifact with attribution. Cap fan-out, track job
ids, start independent work in one batch, and collect every relevant result
before a **cross-branch conclusion**. A teammate may hand off a settled
branch immediately, so its dependent checks can start without waiting for
unrelated sibling branches. The Lead reconciles the signed branch record
with live jobs and the Planner's checkpoint before authorizing downstream
work; it records that handoff in the [branch ledger](./branches.md).

See [parallel execution](../policies/parallelism.md).

`eta` is a reserved, undefined extension slot. Do not guess its meaning or
instantiate it.

See [team contracts](../roles/contracts.md) for ownership tables,
task-packet fields, and artifact layout.

## 5. Baseline and isolation

Validate baseline correctness independently. Pin source and base SHA,
compiler and flags, dependencies, device identity, runtime and driver, cache
policy, achieved clocks, and workload seed. Record what was not observable.

Each candidate gets its own worktree, private build/tmp/cache/output
namespace, and one named writer. Freeze source, build inputs, and
code-object hashes before measurement; an edit starts a new revision.
Prevent shared home or JIT caches from silently reusing another experiment's
binary.

**Worktrees do not isolate GPUs, clocks, global AGT/VMP, shared home, or JIT
caches.** Source work may parallelize within budget; benchmark, profiling,
and verifier GPU jobs on the same GPU serialize, and PM/clock/AGT work may
need a host-scoped lease.

A lease ledger is documentation, not a lock. Real execution needs a
scheduler or OS lock honored across submitters, with owner tokens,
heartbeat, timeout, and recovery. Expiry is not proof a job died; verify
ownership and never steal an active lease. Without enforceable coordination,
use one supervised serial owner and no parallel GPU jobs. Busy, unreachable,
and unknown are distinct — unknown is not idle.

## 6. Bounded hypothesis loop (phase 1)

After G2, iterate without asking about routine in-scope steps:

1. **Select** the next budgeted hypothesis by expected information gain,
   known negatives, and resource cost; reserve verification and rerun budget.
2. **Design**: hypothesis → predicted signal → controlled test → observation
   plan → alternatives → confidence → next discriminating test. Batch
   low-risk speculative ideas; review every formal report and promoted claim.
3. **Implement** only the assigned change in the isolated worktree. Record
   invariants, tail handling, memory-safety risks, and hashes. Writers never
   edit the frozen reference, tolerances, or verifier tests.
4. **Check correctness** before any performance ranking; run the full
   approved suite after meaningful changes. GPU correctness uses the same
   scheduler as performance work.
5. **Measure normally** with the approved unprofiled protocol: explicit
   warmup, repetitions, timing method, ordering, cache state, and thermal
   policy. Report central tendency plus dispersion and all exclusions — not
   the minimum observed time. Compare only valid same-environment baselines.
6. **Diagnose only if needed**: request the narrowest ATT/PMC/PM capture
   that discriminates the remaining hypotheses. Budget replays, overhead,
   and storage. Never rank gains using profiled times.
7. **Check the capture** before computing metrics. Refused, missing,
   unobserved, and unknown-semantics are reportable gaps, not zero. Archive
   the runtime metric configuration actually loaded.
8. **Analyze and review**: scoped observations, alternatives, confidence
   labels; independent challenge of formal claims.
9. **Decide and persist**: keep, reject, retest, or promote; charge budget;
   update manifest, best-known, and negative results. Preserve failed
   hypotheses and invalid runs.

Alongside the loop, the Architect produces the **parameterization design**:
tunable axes and their ranges, structural invariants, analytic feasibility
constraints (capacity, divisibility, alignment, occupancy), the extension
envelope, and the tuning filter. Sample the envelope corners — smallest and
largest tile plus representative mid-points — and verify they compile, run,
and are correct, even without full optimization. **An unvalidated envelope
corner is not evidence**; mark such ranges "analytically feasible only" in
the brief rather than presenting them as supported.

Design the tuning filter in layers, cheapest first: static feasibility
(zero GPU and compile cost, removes most of the space), dominance pruning,
analytic ranking reusing the roofline model as a prior, shape-bucket to
config-family mapping, then staged multi-fidelity measurement. Staged
elimination is irreversible, so set a minimum-repetition floor and compare
on dispersion rather than single timings. Record what was pruned and why —
the filter is a hypothesis about where the optimum lies, and it must be
auditable and periodically sampled to confirm it is not silently capping
achievable performance. Analytic rankings are predictions, never reported
as measurements.

Stop at the first applicable cap — experiments, GPU time, model cost,
walltime, retries, no-improvement N — or at a safety blocker or an
uncertainty that cannot be resolved within the remaining budget. Do not
extend budget by relabeling retries or spawning more workers. Track jobs,
avoid duplicating running work, collect terminal outputs, and release
resources only after owned jobs settle.

See [performance method](../method/performance.md) for roofline
definitions, measurement protocol, and the diagnostic evidence rules.

## 7. Independent Phase-1 exits

[Corpus admission](./corpus.md) and prototype acceptance are separate
decisions on different evidence. If only a private corpus was selected,
Phase 1 may finish on an independently sampled, human-admitted collection
of honestly labelled positive, negative or inconclusive attempts — even
without a faster kernel. That result is not a performance success or
permission to integrate. If both outcomes were selected, both need their
own approvals or the human must revise scope.

For a selected prototype, build a prototype packet linking the frozen spec, source/build/code-object
hashes, Prototype Verification Worker correctness evidence, unprofiled
measurement with held-out winner reruns, reviewed analysis, remaining risks,
and budget consumed. Attach `integration-brief.md` stating explicitly which
shape/dtype combinations were covered and **which were not**.

G4 review is not human acceptance; request G5 approval of the **exact**
prototype. Before any aiter work, separately request Phase-2 authorization
for the exact G5 revision, destination, branch and integration scope. No
accepted prototype means no Phase-2 integration; a corpus admission cannot
substitute for it.

## 8. Phase 2: extension, integration, perftune

The aiter Integration Owner works only on the approved aiter branch and
records every delta from the accepted prototype with its rationale. Work
covers porting into aiter's structure and build system, extending the
supported shape/dtype/layout surface, implementing or wiring dispatch
heuristics, providing fallback paths, and running autotune to produce
tuning configurations.

Extending the supported surface will require editing the kernel — new tiles,
template parameters, specialized branches. This is expected, and it is
governed by change classes rather than by a blanket prohibition:

- **Class A** — new instantiations through the already-verified path.
  Integration Owner proceeds; evidence is correctness and performance for
  the new instances.
- **Class B** — new structural branches or tail handling for shapes the
  prototype never covered. Requires an Architect design note and **both**
  verification workers: the prototype worker for numerical correctness of
  the new branch, the integration worker for coverage and regression.
- **Class C** — any change to the shared algorithm, schedule, accumulation
  order, or synchronization. Returns to phase 1 for a new G5.

Classification follows measured impact on the accepted set, not the
author's intent. After every change, recompile the accepted instantiations
and compare: byte-identical code objects confirm the existing path is
untouched; identical outputs with performance inside the noise band are
acceptable with a recorded rationale; **any movement of accepted-bucket
performance outside the noise band is treated as Class C** — this is how
register-pressure and occupancy coupling from added template parameters is
caught. Re-run accepted-bucket correctness and performance regardless of
class.

Before separate Phase-2 authorization, the integration brief carries the
parameterization design and validated extension envelope — which tile and template axes may move, within
which bounds, which parts are structural invariants, and the validation tier
of each range. Extensions inside the validated envelope are pre-authorized;
extensions outside it need explicit approval even when they look like "just
another tile". Frequent Class B work signals a gap in the phase-1
parameterization design and should be reported back, not normalized.

Perftune applies the phase-1 tuning filter rather than inventing new pruning
ad hoc, and respects three joint budgets: compile time and binary size
(driven by instantiation count) and tuning GPU time. Cap the instantiation
count, not just the number of tuning runs. If an aiter-side skill already
covers compile-time and integration optimization, pin its revision and
verify its interface before relying on it. When the measured optimum falls
outside the filter's predicted region, report it to the Architect for filter
revision instead of quietly widening the search.

Treat dispatch heuristics as new code requiring correctness tests, not just
performance tests. Treat each tuning configuration as bound to its
generation environment — record SKU, compiler, runtime, and workload
distribution, plus the conditions that invalidate it. A tuning-config change
that selects a different instantiation changes the executed path and needs
matching evidence.

The Integration Verification Worker then establishes G6 evidence: framework
call-path tests, dispatch selection correctness in both directions,
fallback behavior, the coverage matrix, whole-surface regression against
existing implementations, end-to-end timing that includes launch and
dispatch overhead, and tuning-config validity. Anything the integration
brief marked "not covered" must gain its own evidence here.

If phase 2 finds that the kernel algorithm or the frozen semantics must
change, return to phase 1 as a new experiment and a new G5 approval. Do not
silently rewrite an accepted prototype.

A small defect fix on the shared path takes a fast track instead of a full
phase-1 cycle: re-verify every accepted bucket and append an amendment to
the G5 approval record stating what changed and what it invalidates.

Publication, push, or merge requires G7 authorization for the exact
revision, destination, and disclosure scope. A playground URL and a
prototype approval do not authorize it. Never publish internal wiki content,
binaries, or traces.

A new compiler, runtime, or workload invalidates affected comparisons and
opens a rebenchmark or new-intent cycle. Feed incident findings into a new
intent, not silently into an approved historical artifact.

## 9. Resume and reporting

On resume, read the Planner's long-term goal, active short-term checkpoint
index and evidence record, the Lead's [branch ledger](./branches.md),
versioned intent, spec, plan, config, approvals, experiment manifest,
best-known index, task packets, and **actual** live job and resource state.
Verify hashes and environment freshness; reconcile task-board hints with
artifacts, and collect or explicitly cancel outstanding owned work. Neither
a compacted chat summary nor a task-board status alone is authoritative. Do not duplicate jobs and do not infer an approval. **Resume rather
than restarting intake when a valid approval already exists.** A stale
baseline returns to validation. Identify which phase the run is in, and
whether a valid G5 approval binds the exact prototype currently in aiter.

When a tool call fails, distinguish argument-validation errors, permission
denials, and genuine execution failures. Correct an invalid call once rather
than repeating it, and if the operation remains impossible, state plainly
what was not completed and offer a viable alternative delivery.

Report: current state and stop reason; accepted scope; completed and failed
experiment IDs; best valid results per bucket with dispersion; correctness
and review disposition; actual model identities and any waivers; theoretical
versus empirical limits; evidence paths and hashes; unresolved gaps; total
cost and GPU time; outstanding jobs and resources; and the next authorized
action or the exact human decision needed. Say explicitly what was not run,
not observed, not reviewed, or not approved.
