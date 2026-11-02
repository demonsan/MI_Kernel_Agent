# Proposal: a negative claim carries its scope

- **Status:** **proposed** (2026-09-30). Part A (`AGENTS.md`) requires a **human decision** —
  `docs/rsi-loop.md` states invariants "change by human decision, not by a run concluding they were
  inconvenient", so it is written here and **not applied**. Parts B and C are applied and evaluated
  below (skill text + mechanical check are not invariants).
- **Scope:** `AGENTS.md` (invariants list) — proposed only;
  `skills/kernel-wiki/SKILL.md` (source checklist) — applied;
  `skills/kernel-wiki/scripts/bottleneck_pmc.py` (`--check`) — applied.

## What is wrong now, with the evidence

Across one session building the MI450 PMC map, the same failure occurred **four times**: a literal
term was searched, not found, and reported as *absent from the material*. Each time the fact was in
the corpus.

| # | Claim made | What was actually there | Why the search missed it |
|---|---|---|---|
| 1 | "`un-xacked` 未确认" — listed as an unresolved term | SPG §4.10.8 (printed 207) defines it exactly: *"from the time the instruction is issued until **XACK**"*, plus a second limit (issue-to-completion 63) the slide omitted | Searched the derived wiki pages; **never opened the SPG PDF** |
| 2 | "**没有找到可引用的权威数值，因此不编造**" — block budget declared unavailable, so `enforce_block_budget` was turned **off** | `data/pmc.json` held the full table; Perfmon **P11** is its IMAGE-VERIFIED source (13 rows, exact match) | Same: derived pages searched, primary sources not |
| 3 | "WG/Cluster/GOG commit latency — config 无对应，真实能力缺口" | `SPI_PERF_CSN_WAVE_IN_FLIGHT` ÷ `SPI_PERF_CSN_WAVE`; vendor text: *"waves in flight **from ra_alloc to wavedone**"* | Searched the literal string `CommitLatency`. A **latency is encoded as a level counter**, never named "latency" |
| 4 | "Wave Divergence — config 无对应派生指标，只能间接近似" | `SP_PERF_SEL_VALU_EXEC_MASK_CHANGE`, vendor text *"EXEC change happens"* | Searched `Divergence`. **Divergence is encoded as EXEC-mask change** |

**Consequence of #2 is measurable, not hypothetical.** With the budget check disabled, the map
shipped **4 passes that exceed real hardware slot limits** — `mem-dram` used 5 `GCEA_SE` slots
against a budget of 2. Those groups could not have been collected in one replay. Turning the check
on immediately surfaced all four.

### The root cause is a gap in an existing invariant, not a missing rule

`AGENTS.md` already says:

> **Refusal is a result.** Report what is missing, why, and what would close the gap, rather than
> producing a hedged estimate.

Claim #2 was written to *satisfy* this rule — "因此不编造" reads as discipline. It was in fact an
**unverified negative claim** dressed as a refusal. The invariant set requires evidence for positive
claims (*Evidence carries its scope*) but is silent on negative ones.

The needed distinction already exists one bullet earlier, for captures:

> **Check a capture before computing from it.** Missing data and uncomputable metrics stay explicit.
> Missing is not zero, and "defined but not collected" is a distinct third state.

The same three states apply to retrieval, and all four failures collapsed the third into the second:

| capture side | retrieval side |
|---|---|
| exists | found |
| missing | searched, genuinely absent |
| **defined but not collected** | **not searched / searched under the wrong name** ← all four |

## Change

### Part A — `AGENTS.md`, after *Refusal is a result* (**proposed, not applied**)

> - **A negative claim carries its scope.** "X does not exist" names the sources searched and the
>   terms used. Not-found and not-looked-for are different states — the same distinction as
>   "missing" vs "defined but not collected" above. When a concept may be encoded under another
>   name — a latency as a level counter, a window violation as a timeout, divergence as an
>   EXEC-mask change — searching the literal term is not a search.

Rationale for wording: the three examples are the actual failures, so the rule carries its own
counter-examples rather than an abstraction.

### Part B — `skills/kernel-wiki/SKILL.md` (**applied**)

A source checklist that must be exhausted before reporting absence, with the non-obvious entry made
explicit: **image-only pages extract as empty text and must be read as images.** P16, P19, P22 and
P26 each carry definitions that change how numbers are computed, and all four are text-empty.

### Part C — `bottleneck_pmc.py --check` (**applied**)

Mechanical enforcement: any `open_questions` entry asserting absence (`没有` / `未找到` / `无对应` /
`不存在` / `查不到` / `no such` / `not available`) must also carry an evidence marker
(`已查：` / `searched:`) naming what was searched. Otherwise `--check` fails.

This is the part expected to actually work. The repo's own architecture doc says instructions are
**advisory** — "they shape behavior but cannot prevent it". Rules 1 and 2 were in force during all
four failures.

## What it would invalidate if admitted

- Nothing in the knowledge base: no hardware claim changes.
- Existing `open_questions` entries in `data/mi450_bottleneck_pmc.json` that assert absence without a
  searched-list become **check failures** until annotated. This session's entries were updated in the
  same change; that is the intended migration cost.
- Part A, if admitted, applies to every future refusal in this repo, including ones that would
  previously have passed review by looking disciplined.

## Evaluation (chosen before the result)

1. **Motivating case.** Re-inject the four claims as `open_questions` entries without a searched-list;
   `--check` must fail on each. → *Result below.*
2. **Unaffected case (the one that is usually skipped).** The MI350 map must be untouched: all
   rendered `mi350-bottleneck-*` outputs byte-identical to the pre-change baseline, and
   `--check` (mi350) still clean. A negative-claim rule that silently rewrites an unrelated arch's
   outputs is a failed fix. → *Result below.*
3. **False-positive check.** An `open_questions` entry that states absence *with* a searched-list must
   pass. Otherwise the rule forces removing honest unknowns. → *Result below.*
4. **Follow-up, open:** next session that reports "not in the material" — did it name sources, and was
   the claim later overturned? Rules 1–2 cannot be evaluated inside the session that wrote them
   (implementation does not certify itself); Part C can.

### Results

| Criterion | Result |
|---|---|
| 1 — motivating case fails the check | **Pass.** All four re-injected claims rejected by `--check`; see `tests/test_bottleneck_pmc.py::test_absence_claim_requires_searched_scope`. |
| 2 — MI350 unaffected | **Pass.** `mi350-bottleneck-*`, `queries/by-bottleneck.md` and the mi350 pass files byte-identical to the pre-refactor baseline; `--check` (mi350) clean. |
| 3 — annotated absence passes | **Pass.** Entries carrying `已查：` accepted. |
| 4 — next-session behaviour | **Open.** Cannot be evaluated by the session that authored it. |

## Correction 2026-09-30 — the "frozen baseline" was not frozen

Criterion 2 of the evaluation above ("MI350 outputs byte-identical to the pre-change baseline")
was reported as **pass** many times in that session. It was not a valid check.

`git show HEAD:skills/kernel-wiki/queries/by-bottleneck.md` returns the hash of an **empty
file** (`e3b0c442...`): the mi350 rendered outputs and the query indices are **untracked**
(`git status` shows `?? skills/kernel-wiki/wiki/mi350/`). The hashes being compared against were
**recorded from this session's own first render**, not from a committed reference.

So the check demonstrated only that repeated renders agree with each other — which they do:
three consecutive `--render` runs give identical hashes, and `--check` (mi350) stays clean.
It could not have detected a change introduced *before* those hashes were first taken.

This is the same failure the proposal is about, one level up: **a comparison whose reference
was never established is not a comparison**, exactly as an absence whose search was never
performed is not an absence. The rule in `AGENTS.md` names sources for a negative claim; a
regression baseline needs the same treatment — it must name what it is frozen *against*.

**What is actually known:** the mi350 render is deterministic and internally consistent, and no
mi450 content leaked into it (grep for `mi450|gfx1250|VMP` in the mi350 outputs: no matches).
**What is not known:** whether the mi350 output today is byte-identical to what it was before
this session. That cannot be recovered, because no commit records it.

**Follow-up (open):** commit the generated mi350 outputs, or record their hashes in a tracked
file, so a future "unaffected case" check has a real reference.

## Frozen baseline

`AGENTS.md`, `skills/kernel-wiki/SKILL.md`, `skills/kernel-wiki/scripts/bottleneck_pmc.py`,
and the rendered `wiki/mi350/mi350-bottleneck-*.md` as of the start of session
`mi450-pmc-map` (2026-09-30), with the MI350 output hashes recorded in that session.

## Cost and risk

- **Annotation theatre:** an entry could carry `已查：wiki` and pass while nothing was really
  searched. The check cannot detect this; it only makes the omission visible to a reviewer. Same
  mitigation as the citation-theatre risk in `role-kernel-wiki-query`.
- **Over-triggering:** the keyword list may catch sentences that describe absence without claiming
  it. Mitigated by requiring the marker anywhere in the same entry, not a fixed position.
- Part A costs nothing mechanically and cannot be enforced by anything in this repo — which is the
  argument for Part C existing at all.
