# Improvement ledger

Admissions, rejections, deferrals, and later overturns (see [docs/rsi-loop.md](../docs/rsi-loop.md)).
One entry per proposal; later evidence appends to the same entry.

## 2026-09-30 — negative-claims-carry-scope — PART A PROPOSED, PARTS B/C APPLIED

- **Proposal:** [proposals/negative-claims-carry-scope.md](proposals/negative-claims-carry-scope.md)
- **Split status, on purpose:**
  - **Part A — `AGENTS.md` invariant: PROPOSED, NOT APPLIED.** `docs/rsi-loop.md`: invariants
    "change by human decision, not by a run concluding they were inconvenient". The run that
    would benefit from the rule does not get to install it.
  - **Part B — `skills/kernel-wiki/SKILL.md`: APPLIED.** Source checklist (6 entries) + a
    "searching the literal term is not a search" table. Names the non-obvious trap: in the
    Perfmon deck, P16/P18/P19/P20/P22/P23/P25/P26 are **image-only and extract as empty text**,
    and carry definitions that change how numbers are computed.
  - **Part C — `scripts/bottleneck_pmc.py --check`: APPLIED.** `check_absence_claims()` rejects
    an `open_questions` / `closed_questions` / `collection_notes` entry that asserts the material
    lacks something without naming what was searched.
- **Motivating evidence:** session `mi450-pmc-map` — four claims of absence, all false:
  (1) `un-xacked` "unresolved" — defined in SPG §4.10.8; (2) **"没有找到可引用的权威数值"** for the
  per-block budget — it is `data/pmc.json` / Perfmon P11, and disabling the budget check on that
  basis shipped **4 passes over real hardware slot limits** (`mem-dram`: 5 `GCEA_SE` slots vs
  budget 2); (3) "commit latency 无对应" — `SPI_PERF_CSN_WAVE_IN_FLIGHT ÷ SPI_PERF_CSN_WAVE`;
  (4) "Wave Divergence 无对应" — `SP_PERF_SEL_VALU_EXEC_MASK_CHANGE`.
  Root cause: `AGENTS.md` requires scope for **positive** claims (*Evidence carries its scope*)
  but not for negative ones, and *Refusal is a result* reads as licensing them. The three-state
  distinction needed already exists one bullet earlier, for captures ("defined but not collected").
- **Evaluation (criteria chosen before results):**
  1. Motivating cases must fail the check — **pass**: all four re-injected as test fixtures and
     rejected (`test_absence_claim_requires_searched_scope` group, 9 subtests).
  2. Unaffected case: MI350 untouched — **pass**: `mi350-bottleneck-*`, `queries/by-bottleneck.md`
     and mi350 pass files byte-identical to the pre-refactor baseline; mi350 `--check` clean.
  3. False-positive control: absence *with* a searched-list must pass, and mechanism statements
     ("不存在同 pass 互斥问题") must not be flagged — **pass**. The first draft of the rule failed
     this: it matched any 不存在 and flagged a mechanism sentence. Narrowed to require a corpus
     noun (config/SPG/Perfmon/wiki/…) near the negation.
  4. Next-session behaviour — **open**. Cannot be evaluated by the session that authored it
     (*implementation does not certify itself*).
- **Known limit:** the check enforces record-keeping, not searching. `已查：wiki` passes while
  nothing was searched. Same class as the citation-theatre risk in `role-kernel-wiki-query`;
  only review closes it.
- **Status:** Parts B/C applied with evaluation 1–3 passing; **Part A awaiting human decision**;
  evaluation 4 open.

## 2026-09-29 — role-kernel-wiki-query — ADMITTED (human decision)

- **Proposal:** [proposals/role-kernel-wiki-query.md](proposals/role-kernel-wiki-query.md)
- **Change:** kernel-wiki retrieval made an explicit, gated capability of every role —
  `agent/roles/contracts.md` §2 (row duties + Architect "不得做") and new §2.1;
  `agent/loop/task-loop.md` §Dependencies (role × phase × command × gate table);
  `prompts/kernel-team-launch.md` §4 (per-role retrieval sentences + all-roles rule).
- **Motivating evidence:** run `stage0-pmc-calib-20260928` — planner and architect outputs cited zero wiki pages
  (role text and lead prompts never required it).
- **Evaluation (planned criterion 1, same run, after the lead required it as LEAD_DECISIONS D7):**
  - Architect found **28 CONFLICT rows**; **11** changed the design or its text (e.g. L1 FP8-format classifier, L2 LDS M64q model
    + guards, L4 VALU-SGPR→VMEM wait states, L5 XCC chunk measurement and wave-mover exclusion, L6 MALL arm choice,
    L8 cross-pass/clock-domain fixes); the other 17 were kept and given explicit closing rules (`L*.wiki.*`)
    (count from `stage0_work/design/stage0_design.md` §7).
  - Captures then closed wiki claims in both directions, e.g. refuted: LDS "64 banks" behaviour (M32h measured),
    VGPR granule 16 (8 measured), `SQ_BUSY_CU_CYCLES` "QCycles each CU" (Σ-over-SIMD), MFMA Tab.4.3 flat F8F6F4 cycles
    (fp4/fp6 = ½), SPI FULL "SIMDs/CUs" units; confirmed: MOPS = ops/512, MFMA BUSY in cycles, combined VGPR+AGPR pool,
    TG_CHUNK_SIZE = 1, GATE_EN1 free-running; open: `hbm_read_bw` "HBM only" (K3), TCP instance count.
  - Criterion 2 (next run grep for basis sections) and criterion 3 (fresh reviewer samples 5 basis rows) are
    **not yet done** — admission is by human decision before them; they remain the follow-up check.
- **Unaffected-case check:** none run (text-only change to role contracts/prompts); no code or skill behaviour changed.
- **Status:** admitted; follow-up evaluations 2–3 open.
- **Correction 2026-09-29 (human review):** two "refuted" examples above are withdrawn — LDS "64 banks" was **not**
  refuted (CDNA4 ISA p.103: 64 banks; the stride curve was over-read into a bank count), and "SPI FULL units" /
  SGPR-budget reasoning mixed SGPR with VGPR/AGPR. See `stage0_work/ERRATA_round1.md`. The motivating finding stands;
  the lesson added: roles must check the ISA text itself for hardware facts, and a "refuted" claim needs the same
  scrutiny as a confirmation.

## 2026-09-29 — role-fork-liveness — ADMITTED (human decision)

- **Proposal:** [proposals/role-fork-liveness.md](proposals/role-fork-liveness.md)
- **Change:** `agent/policies/parallelism.md` §5 liveness rule (first artifact ≤ 10 min, update ≤ 15 min, owner
  takes over on miss; no fan-out of single complex source/eval lanes; route change after two teammate failures is a
  human decision recorded as a lead decision; write early) and §8 anti-pattern. Layered onto the human's uncommitted
  rewrite of the same file (branch-handoff model), without changing it.
- **Motivating evidence:** run `stage0-pmc-calib-20260928` — Kimi-K3 forks stalled silently (round 1: 4 L4 + 1 L1;
  round 2: all implementation and parsing forks); route replacements D15–D17.
- **Evaluation:** next team run (stage 1): stalls detected by the rule vs. found late by the lead; time stall→recovery.
  Pass if no stall stays undetected > 15 min. **Open.**
- **Status:** admitted; evaluation open.

## 2026-09-29 — mi350-bottleneck-pmc-stage0-feedback — ADMITTED (human decision), application in progress

- **Proposal:** [proposals/mi350-bottleneck-pmc-stage0-feedback.md](proposals/mi350-bottleneck-pmc-stage0-feedback.md)
  (A1, A3–A18; A2 withdrawn; section C wiki corrections are not applied by this change).
- **Applied by:** a fresh subagent (lead-dispatched); record of what changed:
  `proposals/mi350-bottleneck-pmc-stage0-feedback.applied.md`.
- **Evaluation:** `bottleneck_pmc.py --check` + tests pass; formula-changed metrics re-evaluate formula-ok on the
  stage-0 package; independent fresh review of the diff. **Pending.**

## 2026-10-08 — pmc-measured-validation — APPLIED, INDEPENDENT REVIEW PENDING

- **Proposal:** [2026-10-08-pmc-measured-validation](<proposals/2026-10-08-pmc-measured-validation.md>).
- **Motivation:** D165 CPU-only audit of current PMC knowledge against accepted E8/E12/E13 and D93 spec. Original246targets245collected/179response/66scoped-zero/MSG1blocked; not all definitions/real-kernel formulas validated.
- **Change:** one measured-validation page; bounded corrections in source data/MI450 renderer and affected wiki pages; prior corrections-ledger bytes preserved as prefix, occupancy/topology untouched. No catalog binding, canonicalconfig, frozenruntimebaseline, capture, hardwaretasks, corpus, commit/push.
- **Evaluation:** structural validate/build_indices + MI450data/render check and exact evidence provenance/delta checks; independent implementer2 review requested. Results and any fix will append, not erase prior failure/status.
- **Status:** candidate applied; not self-admitted while independentreviewpending.
- **Independent review (2026-10-08, implementer2, did not author the change):** first pass ACCEPT-WITH-FIXES (37/37 cited file hashes, 30 after-edit hashes, 41 numbers spot-checked against raw evidence, all 33 old-text quotes verbatim, 6 WRONG items re-read and supported, the 4 pre-modified pages only added to). Two precision fixes on the new page: F1 `EA_WRREQ` bytes/request range is pass P2 only; F2 DEV latency figures are pass L1 only (L2 listed separately, not pooled). Both fixed and verified CLOSED → final verdict **ACCEPT**. Review: `stage0_pmc_atlas/design/PMCAB/D165_WIKI_REVIEW.md` (sha 93fa6d72…); final delta `D165_WIKI_DELTA.diff` sha a243e96f…; new page `mi450-pmc-measured-validation.md` sha 50dbfa19…; `validate.py` PASS.
- **Decision (2026-10-08): ADMITTED (human-directed).** The human asked to check the kernel wiki for errors and add the current PMC test information (stage0-pmc-atlas Lead decision D165); admitted by the Lead after independent ACCEPT. Not committed or pushed — that remains a human action. Scope of every admitted statement: MI450 gfx1250 wave32, HIP 7.16, hosts b8-2 / d01-3 / d07-2, epochs E8–E13, canonical config 8c40fc64…; no counter unit, instance binding or real-kernel result is certified by this change.
