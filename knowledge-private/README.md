# MI Kernel Knowledge — Private Pack v0.1

**Classification**: PRIVATE — AMD Confidential / Internal Only / NDA  
**Pack ID**: `mi-kernel-wiki-private`  
**Date**: 2026-09-08  

## Overview

This is the private knowledge pack for MI400/MI450 GPU architecture, PMC diagnostics, and TDM kernel performance analysis. It complements the public `mi-kernel-wiki` framework in `MI_Kernel_Agent`.

**Do not copy, commit, or share this pack in the public repository or any external service.**

## Contents

### Wiki Pages (34)

> **Count history**: the table below previously read "19" while `data/manifest.json` listed 23.
> As of 2026-09-09 the manifest lists **34** pages / 4 source IDs. The manifest is authoritative;
> run `python <public-repo>/scripts/validate.py --include-private --private-root <this dir>` to
> confirm.

#### Added 2026-09-09 by task `spg-performance-opus` (11 new pages)

| Page | Type | Topic | Primary SPG sections (printed pp) |
|------|------|-------|-----------------------------------|
| `spg-performance-index` | technique | **Entry index** for SPG performance topics + cross-indices by IP / technique / symptom / source | — |
| `mi400-issue-arbitration` | hardware | Per-SIMD issue classes, wave priority, clauses, co-issue, fetch/prefetch/preload, branches, EXEC==0 skipping | §5.1–5.2, §5.3.3, §5.3.7, §5.4–5.5, §5.7.1–5.7.2, §3.2.2.1, §2.5 |
| `mi400-gpr-banking` | hardware | VGPR 4-bank / SGPR 8-bank layout, 4-entry 3-port source cache, forwarding, invalidation | §5.3.2, §5.7.9.1, §5.7.4 |
| `mi400-dependency-counters` | hardware | Memory + ALU dependency counters, conservative wait table, expert `SCHED_MODE`, **and the rigorous PMC distinction** | §3.1, §4.3.7.2, §4.3.7.4, §5.3.1 |
| `mi400-valu-coexec` | instruction | VALU pipelines, co-issue vs co-execution, **co-exec cycle grids (image-verified)**, XDL software hazard, rate fuses | §5.3.5, §5.6, §5.7.5, §4.3.7.1 |
| `mi400-instruction-throughput` | instruction | Repeat-rate tables (SALU/SMEM, VALU/WMMA, LDS), bus limits, 4-probe coalescing, LDS atomic units | §5.3.6, §5.7.4–5.7.8 |
| `mi400-instruction-latency` | instruction | Waitstate/latency table by wait-counter, barrier and memory latencies, variability sources | §5.3.4, §5.7.9 |
| `mi400-occupancy-resources` | hardware | SGPR/VGPR/LDS budgets and granularities, WGP/cluster/barrier limits, LDS bank+segment structure | §2.2–2.3, §3.3, §4.7.1, §5.7.3 |
| `mi400-memory-ordering-barriers` | technique | Ordering model, Flat dual-counter split, barrier hierarchy, producer/consumer + ring-slot rules | §2.4, §4.3.6, §4.3.7.2, §5.7.9 |
| `mi400-async-multicast-paths` | technique | Async global↔LDS, cluster multicast (**5× GL1 merge cap**), direct copy, prefetch, block/transpose loads | §4.9.6–4.9.10, §4.10.2 |
| `mi400-pattern-spg-stalls` | pattern | 16-symptom triage table → mechanism → PMC family → experiment design | Chapter 5 + §9 |

Task artifacts (brief, full-document coverage inventory, semantic verification, pending-visual
review, framework proposals, extraction scripts, page images):
`tasks/spg-performance-opus/`

#### Pre-existing pages

| Page | Type | IP Blocks Covered |
|------|------|-------------------|
| `mi400-sources-registry` | source | — (provenance) |
| `mi400-soc-topology` | hardware | XCD, AID, MID, WGP, XCC, SE, SA |
| `mi400-cpc-spi` | hardware | CPC, SPI |
| `mi400-sq-sqg` | hardware | SQ, SQG |
| `mi400-lds-gl0` | hardware | LDS, GL0, UTCL0, UTCL1, Addresser, DMA |
| `mi400-gl1a-gl1c` | hardware | GL1A, GL1C |
| `mi400-glarb` | hardware | GLARBA, GLARBC |
| `mi400-gl2-ea` | hardware | GL2R, GL2A, GL2C, EA |
| `mi400-tdm-programming` | technique | TDM, TCP, GL1A, GL1C, GLARB |
| `mi400-tdm-sync` | technique | TDM, SQ |
| `mi400-pattern-occupancy` | pattern | SPI, SQ, LDS |
| `mi400-pattern-lds-conflicts` | pattern | LDS, TDM, Addresser |
| `mi400-pattern-gl1-hotspots` | pattern | GL1A, GL1C |
| `mi400-pattern-return-backpressure` | pattern | GL1C, GLARBA, GLARBC, GL2R |
| `mi400-pattern-translation` | pattern | UTCL0, UTCL1 |
| `mi400-pattern-gl2-hbm-remote` | pattern | GL2C, EA, GL2A |
| `mi400-pattern-multicast` | pattern | GL1C, TDM |
| `mi400-technique-pmc-strategy` | technique | All 13 IP blocks |
| `mi400-corrections-ledger` | technique | — (verification) |

### Data Files

- `data/manifest.json` — Pack manifest (**34 pages, 4 source IDs** as of 2026-09-09)
- `data/pmc.json` — **13 PMC blocks, 74 counter coverage records, 0 derived metrics**
  (unchanged in count by the 2026-09-09 task; **10 record descriptions were supplemented with
  SPG architectural context and provenance — no binding was added or altered**)
- `data/search_index.json` — **STALE**: not regenerated on 2026-09-09. See "Known stale
  artifacts" below.

### Sources Referenced

- `spg-mi400` — MI400 Shader Programming Guide (10-Jul-2026)
  - SHA-256 `fcfcdb92beda8854b398b1d54c62625f1d8d40d9c8bcc887fae1c771b2d1c0fc`, build `main:1d601ac1`
  - **348 physical PDF pages; printed body 1–339; frontmatter physical 1–9 = printed i–ix;
    `printed = physical − 9`.** Do not conflate the two.
- `glxss-mi400` — MI400 GLXSS Architecture Presentation
- `perfmon-mi400` — MI400 Performance Architecture and Perfmon Events (Aug 2026)

## Known stale artifacts (as of 2026-09-09)

- `data/search_index.json` does **not** include the 11 pages added on 2026-09-09.
  `build_indices.py` was **deliberately not run**, because it writes into the **public** repo
  tree by default and this task was constrained not to alter published code. To refresh:
  ```
  python <public-repo>/scripts/build_indices.py --private-root <this dir>
  # then, in <public-repo>:  git status && git diff --stat
  # accept ONLY if the public diff is empty and no private content appears in public data/
  ```
  Rationale recorded in `tasks/spg-performance-opus/FRAMEWORK_PROPOSALS.md` §P5.
- The public repo `MI_Kernel_Agent` was **not modified** by the 2026-09-09 task.

## PMC Binding Status

**ALL 13 PMC blocks and all 74 coverage records remain `binding_status: unbound`**, with
`event_name`, `selector`, `raw_units`, `normalization` and `aggregation_scope` = `null`.
The currently reviewed/extracted Perfmon catalog does not include rocprof event names or
selector encodings.

**Reinforced 2026-09-09 from the SPG itself**: SPG Chapter 8 (printed 287 / physical 296)
defers the full performance-counter list to `GFX12_SH_perfcounter_users_guide.docx`, which is
**not** among the available sources. **⇒ The SPG is not a PMC-binding source.** That is positive
evidence about the SPG; it is **not** evidence that named events do not exist.

**No PMC binding was derived from any ISA mnemonic or from any dependency/completion counter
name.** `TENSORcnt`, `ASYNCcnt`, `LOADcnt`, `STOREcnt`, `DScnt`, `KMcnt`, `XCNT`, `VA_VDST`,
`VM_VSRC`, `SA_SDST` etc. are **wave-private architectural counters**, not Perfmon sampling
registers — see `mi400-dependency-counters` §0.

Two further safeguards restated: a coverage family is **not** guaranteed to consume exactly one
hardware counter register, and a per-block register budget alone does **not** guarantee a
schedulable profiling pass (e.g. MI400-SPI: 6 registers vs 12 coverage records; GL1C: 4
registers vs 6 records).

### Coverage gaps confirmed in the 2026-09-09 review

No coverage family in the reviewed material observes: **GPR bank / source-cache port
conflicts** · **barrier latency or arrival skew** · **LDS atomic-unit occupancy** (distinct
from bank conflicts) · **VMEM coalescing probe count** · **waitstate counts**.
**These are gaps in the reviewed extraction, not proof of absence. No record was fabricated.** Image-table verification is pending for P16/P18/P19/P20/P22/P23/P25/P26. The deck describes coverage families (what each IP block's counters can observe) but specific event-selector register values are absent in the available text extraction — this does NOT assert absence in the original Perfmon deck.

Missing bindings require the MI400 perfmon event list / register spec (not included in available sources).

### Image-Only Event Tables

The following Perfmon slides have image-only event tables not extractable from text conversion. Event names may exist in the original PPTX but are currently captured as `null`:

| Slide | Topic |
|-------|-------|
| P16 | FLOP/IOP event table |
| P18 | GL0/LDS Bandwidth |
| P19 | LDS Bank Conflict |
| P20 | GL0-GL1 Interface |
| P22 | GL1 Multicast |
| P23 | GL1 Bandwidth |
| P25 | GL2 Request and Bandwidth |
| P26 | GL2-SoC Bandwidth |

## Remaining Uncertainty

1. **Exact event selector IDs/encodings**: Not provided by Perfmon deck.
2. **TDM source-port identity**: Which TCP/GL1 client path TDM uses not specified.
3. **Cache-policy-specific fill/bypass**: TDM behavior at WGP$, GL1, GL2 not fully specified.
4. **Full physical address map**: GL2C↔HBM stack/home routing and cross-AID behavior.
5. **GL2_CAC, MCA, GRBMA, PMR** block names lack formal software semantics.
6. **LDS granularity**: SPG (2KB) vs. Perfmon (1KB) — versioned conflict retained.
7. **GL1C "17 TCP + 17 SQC ⇒ 2×12 GL1C"** vs. Perfmon "12 GL1/SE" — scope unresolved.
8. **Runtime NPS configuration**: Actual HBM/LPDDR partition layout is target-system specific.

## Corrections Applied

Key corrections verified against primary documents and preserved across all pages:
- TDM counters: 3/wave to XACK, 6/SIMD to XACK, 63 to completion (SPG section 4.10.8 p207) — source-reported, not measured
- Direct-copy: first tile dim exactly 128B or >=256B, not any size >=128B (SPG section 4.10.2)
- GL1C counter budget: 4 total, not 4+4 (Perfmon P11)
- GLXSS P16 return data: GL2C->GL2R->GLARB bypasses GL2A
- LDS granularity: 2KB blocks (SPG section 3.3.4) vs. 1KB (Perfmon P10); 384KB combined SRAM partitioned in 64KB chunks, WGP$ >=64KB — not fixed 256KB universal
- EXEC ignored for TDM; no per-lane VGPR
- GL1 scope ambiguity: "17 TCP + 17 SQC => 2x12 GL1C" vs "12 GL1/SE" — unresolved
- TDM and non-TDM async have distinct front-end conditions; backend cache-bypass shared but NOT identical front-end
- global_addr is tile START address, not tensor base
- GL2 source write data forward path: GLARB->GL2R->GL2A->GL2C; return path: GL2C->GL2R->GLARB (bypasses GL2A)

### Added 2026-09-09 (task `spg-performance-opus`, items 19–34 in the ledger)

- **SPG pagination**: 348 physical pages vs 339 printed body pages; `printed = physical − 9`
- **TDM does NOT use `XCNT`** — the issue-to-XACK stage is enforced by hardware but is
  **unobservable and unwaitable** by software; only `S_WAIT_TENSORCNT` (completion) is exposed
- **TDM and async direct-copy front-ends are DISTINCT** — `mi400-tdm-sync`'s comparison row was
  **corrected** in this pass (it previously said "same conditions as async")
- **Non-cluster multicast**: ISA `CLUSTER_LOAD_*` downgrades **safely**; **TDM** cluster load
  **may hang or corrupt data** on MI450/MI430 (downgrade logic not implemented)
- **Multicast amplification capped at 5×** by the GL1 request-merge width
- **LDS structure quantified**: 64 banks × 4 B, 6 segments, `Bank = ADDR[7:2]`,
  64 kB/segment = the partition chunk
- **LDS float-atomic cliff is structural**: 1 atomic unit/CU for F32-Add / PK_ADD_F16 / F64-Add
  ⇒ `DS_ADD_F32` repeat rate 96 **at conflict-free addresses**
- **SGPRs are fixed (106 + 16 TTMP)** — not an occupancy lever on MI400
- **Waves/SIMD is NOT unambiguously stated** (`0..9` vs `0..15`) — blocks absolute occupancy claims
- **Chapter 5 values are vendor estimates**; §5.7.9 is self-flagged unreliable with an open
  near/far-SIMD TODO
- **MI400 is wave32-only** — Wave64 table columns are inherited text
- **15 source-internal inconsistencies (C1–C15) catalogued and preserved, not "fixed"**

Full ledger: see `mi400-corrections-ledger`.

## Using the Private Pack

The private pack is used with command-line tools from the public `MI_Kernel_Agent` repository. The private pack does NOT automatically become visible — you must explicitly pass `--include-private` and `--private-root` (or set the environment variable).

```bash
# Set environment variable (once per session)
$env:MI_KERNEL_KB_ROOT = "C:\Users\blyu\Documents\Workspace\MI_Kernel_Knowledge_Private"

# Or: use --private-root on every command

# Search with private content
python <public-repo>/scripts/query.py "TDM occupancy" --include-private --private-root C:\Users\blyu\Documents\Workspace\MI_Kernel_Knowledge_Private --json

# Get a private page
python <public-repo>/scripts/get_page.py mi400-tdm-sync --include-private --private-root C:\Users\blyu\Documents\Workspace\MI_Kernel_Knowledge_Private

# PMC plan (will show refusal for unbound counters)
python <public-repo>/scripts/pmc_plan.py "LDS bank conflict" --json --include-private --private-root C:\Users\blyu\Documents\Workspace\MI_Kernel_Knowledge_Private

# Validate private pack
python <public-repo>/scripts/validate.py --include-private --private-root C:\Users\blyu\Documents\Workspace\MI_Kernel_Knowledge_Private

# Build indices including private pack
python <public-repo>/scripts/build_indices.py --private-root C:\Users\blyu\Documents\Workspace\MI_Kernel_Knowledge_Private

# Local quality check (run from private pack root)
pwsh -File quality_check.ps1
```

**Important**: `<public-repo>` is the path to `MI_Kernel_Agent` (e.g. `C:\Users\blyu\Documents\Workspace\MI_Kernel_Agent`). The environment variable `MI_KERNEL_KB_ROOT` does NOT automatically opt in the private pack — `--include-private` is always required.

## Cross-Link Structure

IP hardware → PMC record → Symptom pattern → Technique → Source:
```
mi400-cpc-spi ───┐
mi400-sq-sqg ────┤
mi400-lds-gl0 ───┤
mi400-gl1a-gl1c ─┤──→ mi400-pmc-records ──→ pattern pages ──→ mi400-technique-pmc-strategy
mi400-glarb ─────┤         │
mi400-gl2-ea ────┘         │
mi400-tdm-programming ─────┤
mi400-tdm-sync ────────────┘
```

All pages reference `mi400-sources-registry` for provenance.
All corrections verified in `mi400-corrections-ledger`.