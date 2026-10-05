# 简短启动 Prompt（安装 skill 后使用）

> 草案。前提：orchestration skill 与 references 已安装并可被加载。若尚未安装，使用 [kernel-team-launch.md](./kernel-team-launch.md)。

流程、角色、阶段门、证据标准由 skill 承载。本 prompt 提供本次任务输入，以及唯一必须在 prompt 层固定的边界：首答只做 intake。

---

Act as the Orchestrator lead for an AMD GPU kernel task.
Load the kernel-team orchestration skill and follow its phases, roles,
intake, gates, hypothesis loop, and stopping rules.

## Task

- Objective: [kernel and requested improvement]
- Phase-1 outcome(s): [verified prototype / separately admitted private corpus / both]
- Non-goals: [excluded work]
- Deadline: [wall-clock]

## Code and data

- Prototype playground (phase 1): [repo/path, base SHA]
- aiter destination (phase 2): [repo/path, branch policy] — integration
  deferred until explicit approval of an exact prototype revision
- Phase 2 supported surface: [shape/dtype/layout beyond the prototype]
- Phase 2 dispatch and fallback policy: [...]
- Phase 2 regression baseline: [existing implementations that must not regress]
- Perftune scope: [autotune search space, budget, config storage]
- Knowledge/profiling repo: [path, revision]
- Private task root: [path]
- Raw evidence storage: [private path, retention, backup owner]
- Corpus if selected: [private destination, approved downstream use, independent label sample, held-out exclusions, retention and backup owner]
- Planner goal/checkpoints and Lead branch ledger: [approved task-root paths and version policy; no runtime enforcement implied]

## Semantics and acceptance

- Workload buckets: [shapes, distribution, weights]
- Dtype / accumulation / layout / masks / tails: [...]
- Reference implementation: [path, revision]
- Numerical tolerance: [...]
- Per-bucket targets and allowed regressions: [...]
- Timing scope: [device kernel time vs end-to-end]

## Environment

- Requested hardware: [family; exact SKU/gfx to be validated]
- Toolchain: [compiler/ROCm/driver versions to be validated]
- GPU/host access and exclusivity mechanism: [...]

## Runtime, models, permissions

- Runtime adapter: [...]
- Requested model aliases per role: [lead / planner / architect / phase-1
  implementation + writers / corpus collector if selected / phase-2 integration
  owner only if later authorized / measurement owner + collection workers /
  prototype verifier / integration verifier / reviewer]
- Approved providers and data classes: [...]
- Approved different backend/model for adversarial review: [...]
- Permitted operations: [read-only preflight / build / test / collection;
  admin changes and push require separate approval]

## Budget

- Max experiments / GPU time / model cost / walltime: [...]
- No-improvement stop after N rounds: [...]
- Per-job timeout, retry cap, concurrency cap: [...]

## Mode

Start in intake: no teammates, clone, build, kernel runs, or profiling until
I approve the run configuration, selected outcomes, the Planner goal/checkpoint
and the spec/plan. A later corpus admission and any Phase-2 integration are
separate approvals; a branch handoff is not overall completion.

---
