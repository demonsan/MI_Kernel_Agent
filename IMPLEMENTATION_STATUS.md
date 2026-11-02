# Implementation status

Repository-level state. Component-level detail lives with each component.

**Not verified in this document**: no hardware benchmark, no CI run, and no
claim that a component behaves as designed beyond the tests named below.

## By component

| Component | State | Evidence |
|---|---|---|
| `skills/kernel-wiki` | Working | Local test suite; corpus validation; corrections ledger active |
| `skills/mi450-pmc-collect` | Working | Used in real captures; silent failure modes documented in the skill |
| `skills/mi450-att-collect` | Working | Same |
| `skills/mi450-pm-capture` | Working | Same |
| `skills/mi450-clock-control` | Working | Same; written clock is not the achieved clock |
| `skills/heliosr-config` | Present | Not inventoried here |
| `skills/heliosr-1p4g-config` | Present | Not inventoried here |
| `skills/heliosp-perf-apply` | Present | Not inventoried here |
| `skills/mi355-profiling` | Derived, unverified here | Written for gfx950 over a vendored public source at a pinned commit; `source-reported` confidence, no local measurement |
| `skills/rocprof-report` | Proposed (not admitted) | Helpers unit-tested on synthetic captures and run on internal gfx950 rocprofv3 captures; no GPU collection done with it yet; `improvements/proposals/rocprof-report-skill.md` |
| `skills/session-collect` | Working | Tested against a live roster of four members including a replaced pair |
| `workflow/pr-review` | Working, with known limitations | `workflow/pr-review/docs/known-limitations.md` |
| `agent/` | Defined, not installed | Design only; creates no agents, jobs, leases, or approvals |
| `evaluation/cases/` | Cases written | `evaluation/cases/kernel-team.md` |
| `evaluation/baselines/`, `evaluation/runs/` | Reserved, empty | — |
| `improvements/` | Reserved, empty | — |
| `evidence/` | Reserved, empty | — |

## What the reserved directories are missing

The improvement loop is described in [docs/rsi-loop.md](docs/rsi-loop.md)
and implemented for exactly one layer: the knowledge base corrects itself
through its corrections ledger. The other layers have no equivalent.

`agent/` now holds the task loop, roles, policies, and method, and
`evaluation/cases/` holds written cases. What is still missing is the
measurement half: no baseline is frozen, no run is recorded, so "the agent
improved" remains an assertion.

Concretely, today there is nowhere to record that:

- a collection skill produced a capture that silently lost a counter,
- a workflow produced a result that could not be reviewed,
- a stopping policy fired after the budget was already spent.

Each of those is evidence that the agent should change, and each is
currently lost when the run that found it ends.

## Known limitations

- **Advisory, not enforced.** Write permissions, GPU exclusivity, budget
  caps, and approval checks require runtime, scheduler, OS lock, hook, or CI
  implementation. None is verified here.
- **`workflow/pr-review`**: budget is not enforced, human answers are not
  persisted, resume is incomplete, and cross-round isolation is not
  enforced. These are recorded in the workflow's own limitations document
  and are inherited by anything built on it.
- **Knowledge coverage is uneven across architecture families**, and a page
  that exists is not a page that has been independently reviewed. The
  confidence label, not the existence of the page, is the claim.
- **No agent-level evaluation exists**, so "the agent improved" is currently
  an assertion rather than a measurement.
- **`AGENTS.md` does not reach a separate task workspace.** An agent started
  from another checkout reads none of these invariants.

## Version drift to watch

Older prompt examples have drifted from current wrapper interfaces. Read the
current skill and the actual script help before execution rather than
copying an example. Where a wrapper warns and continues on a condition a new
flow needs to treat as fatal, the flow implements the check itself and does
not claim the wrapper already does.
