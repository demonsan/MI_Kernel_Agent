# Proposal: make kernel-wiki retrieval an explicit, evidenced step of each role

- **Status:** **admitted 2026-09-29 by human decision** — applied to `agent/roles/contracts.md` (§2 rows + new §2.1),
  `agent/loop/task-loop.md` (§Dependencies gate table), `prompts/kernel-team-launch.md` (§4). Ledger entry:
  [../ledger.md](../ledger.md). Follow-up evaluations 2–3 remain open.
- **Date:** 2026-09-28
- **Scope:** `agent/roles/contracts.md` §2 (Planner, Architect, Implementation, Measurement rows),
  `agent/loop/task-loop.md` §Dependencies, `prompts/kernel-team-launch.md` (role launch text)

## Motivating evidence

Run `stage0-pmc-calib-20260928` (MI355X gfx950 PMC calibration, job 7272):

- Planner (`stage0_work/plan/`, 9 files, ~205 KB) and Architect (`stage0_work/design/`, 8 lanes) produced
  designs with **zero** `query.py` / `get_page.py` calls and zero `mi350-arch-*` / `mi350-isa-*` /
  `mi350-pmc-*` page citations (grep of both trees, 2026-09-28). Hardware facts came from an external blog,
  micro_arch results and compile probes.
- kernel-wiki already held material the designs needed and did not use:
  - `mi350-arch-lds`: LDS 126 KB vs 160 KB and bank depth 512 vs 640 source conflicts; explicit warning not to turn
    "64 banks" into a conflict formula without an address map or experiment. The L2 design adopted 64 banks from a
    blog (it did build a model-discriminating experiment, but without the wiki's caveats).
  - `mi350-index`: VGPR allocation granularity 8 vs 16 conflict. The L3 design assumed `align8(...)` unflagged.
  - `mi350-pmc-units-normalization`: unresolved Level I(T)/L(T) formula contradiction relevant to L4 latency.
- Root cause is in the process text, not the model:
  - `contracts.md` role rows never name knowledge retrieval as a duty or an artifact field.
  - `task-loop.md` L32 says only "Reuse, do not duplicate: kernel-wiki" — no role, phase, command or output.
  - The only concrete `query.py`/`get_page.py` commands are in `prompts/basic-flow.md` (single-agent, `--arch mi400`),
    which team launches do not load.
  - The lead's own launch prompts for this run repeated the omission.

## Change (proposed diff, not applied)

`agent/roles/contracts.md` §2, append to the "拥有 / 产出" cell:

| Role | Add |
|---|---|
| Planner | **知识检索**：拆解前按目标 arch 查询 kernel-wiki（`query.py --arch <arch>`、`get_page.py`），在 spec/plan 中列出引用页 id + confidence，以及 wiki 标注的来源冲突与未闭合项 |
| Kernel Architect & Performance Analyst | **知识依据**：每份设计含 "kernel-wiki basis" 表（页 id / confidence / 所用结论 / 与设计的关系：一致 · 冲突 · wiki 未覆盖）；冲突项要么改设计，要么写成需由采集闭合的显式关系；inferred 或有来源冲突的 wiki 结论只作输入，不作事实 |
| Kernel Implementation Owner | 用 `*-isa-*` 页核对设计要求的助记符与 waitcnt/hazard 规则，在 implementation 记录中引用；wiki、设计与实际发射 ISA 不一致时，以 ISA 为证据并上报 |
| Measurement & Profiling Owner | 计算任何派生指标前，用 `*-pmc-*`（单位/归一化/窗口）页核对，并在测量记录中引用 |

Add to "不得做" for Architect: **把未经 kernel-wiki 核对的硬件参数写成设计前提**.

`agent/loop/task-loop.md` §Dependencies, replace the kernel-wiki clause with a role × phase × command table
(Planner: intake; Architect: design + analysis; Implementation: before build; Measurement: before metrics),
and state that a design/record without the basis section fails its gate.

`prompts/kernel-team-launch.md`: each role launch paragraph gets the one-line retrieval duty and the arch filter.

## Expected effect

- Known source conflicts in the wiki reach designs as explicit relations instead of silent assumptions.
- Every hardware premise in a design is traceable to a page + confidence or marked "wiki silent" (a gap the
  knowledge loop can fill).

## What it would cost / risk

- Some extra tokens per role. Risk: citation theatre (pages listed but not used) — mitigated by requiring the
  status column and CONFLICT handling, which a reviewer can check.
- Wiki errors propagate faster; mitigated by "inferred / conflicted = input, not fact".

## Evaluation (chosen before results)

1. Within this run (already requested, LEAD_DECISIONS D7): count CONFLICT rows the Architect finds after the
   retrieval pass, and how many change a design or add an expect relation. Zero changes and zero new relations
   would mean the step added little for this task.
2. Next run using the admitted contract: grep role outputs for page citations; a design with hardware premises
   and no basis section = gate failure.
3. Independent check: a fresh reviewer samples 5 basis rows and verifies the cited page says what the row claims.

## Frozen baseline

`agent/roles/contracts.md`, `agent/loop/task-loop.md`, `prompts/kernel-team-launch.md` at commit `d319a5d`
(+ uncommitted working tree as of 2026-09-28).
