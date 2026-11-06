---
{
  "name": "kernel-wiki",
  "description": "AMD GPU architecture, PMC diagnostics, and TDM (Tensor Data Mover) kernel performance analysis through structured progressive retrieval with evidence grading. Covers separately scoped MI300, MI350 and MI400-family GPU IP blocks, memory hierarchy, SIMD execution, profiling counters, and optimization patterns. No hardware execution by default. INTERNAL-ONLY knowledge.",
  "trigger": "User asks about AMD GPU architecture, Performance Monitoring Counters (PMC), Tensor Data Mover (TDM), kernel optimization, microarchitecture analysis, profiling strategy, memory hierarchy, cache behavior, wavefront execution, or related GPU diagnostic topics. Also when the user mentions MI300, MI350, MI355, MI400, MI450, MI430, gfx1250, CDNA4, or specific AMD GPU block names; preserve per-source generation boundaries."
}
---

# kernel-wiki

GPU architecture and PMC diagnostics knowledge framework for coding agents.

**INTERNAL-ONLY.** This skill contains internal knowledge about MI400-family
architectures. Do not publish, distribute, or install to public locations.

**Layout**: NVlabs/kda workflow-repository shape
**Version**: v0.2

## Overview

kernel-wiki is a knowledge organization framework specialized for GPU
architecture and PMC diagnostics. It is a **kda-style skill**: link it
into `~/.claude/skills/kernel-wiki/` and use it from a separate task
workspace. Profiling skills (PMC, ATT, PM capture, clock control) are
used directly from this repository.

### What this skill provides

1. **Progressive Retrieval**: `query.py` → `get_page.py` → `pmc_plan.py`
2. **Citations & Evidence**: Every page has a confidence level
3. **No Fabrication**: Counters with unknown rocprof bindings marked `unbound`
4. **Arch Partition**: `wiki/mi300/`, `wiki/mi350/`, `wiki/mi400/`, `wiki/common/` with `--arch` filter
5. **Capture Analysis**: Observability matrix first, metrics second — refusal is a result

## MI300 / MI350 source pack

Start at [MI300 index](wiki/mi300/mi300-index.md) or [MI350 supplement](wiki/mi350/mi350-index.md).
Four local PDFs (722 physical pages) have text plus rendered visual evidence; see
[coverage and extraction](references/mi300-sources/README.md). MI350/CDNA4 facts
are not MI300 facts. Source counter names remain unbound; this addition does not
extend existing MI450 capture skills or MI400 analyzer rules to these GPUs.
Normal retrieval uses stdlib; optional PDF extraction requires PyMuPDF.

## Quick Start

All commands run from the skill root (this directory).

### Search the wiki

```bash
python scripts/query.py "L1 cache bandwidth" --json
python scripts/query.py "divergence" --arch mi400 --json
python scripts/query.py "" --arch common --json --all
```

### Get a specific page

```bash
python scripts/get_page.py mi400-pmc-records
python scripts/get_page.py mi400-pmc-records --follow-sources
```

### Plan PMC collection

```bash
python scripts/pmc_plan.py "L1 hit rate under TDM contention" --json
```

### MI350 / gfx950 bottleneck → PMC → technique

Which counters to collect for a suspected bottleneck, the formulas that read
them, the rocprofv3 pass grouping, and the gfx950 levers GEAK measured:

```bash
python scripts/bottleneck_pmc.py --list
python scripts/bottleneck_pmc.py "尾部效应" --json          # id / alias / KernelWiki pattern / symptom text
python scripts/bottleneck_pmc.py --triage --json           # T1 triage passes + decision rules
python scripts/bottleneck_pmc.py --emit-pmc memory-bound > pmc.txt   # rocprofv3 -i input
python scripts/bottleneck_pmc.py --counter TCC_EA0_RDREQ_DRAM_sum --json
python scripts/bottleneck_pmc.py --check-avail avail.txt   # avail.txt = `rocprofv3 -L` on the MI355X
```

Browse: [queries/by-bottleneck.md](queries/by-bottleneck.md) ·
[triage page](wiki/mi350/mi350-bottleneck-triage.md). Source of truth is
`data/mi350_bottleneck_pmc.json`; pages, the query index and
`references/mi350-pmc-passes/*.txt` are rendered from it
(`--render`, verified by `--check`). Counter names come from rocprofiler-compute's
gfx950 definitions; the bottleneck→metric→technique mapping is `inferred`.
The runtime binding was verified once on MI355X job 7272 (rocprofv3 1.1.0,
ROCm 7.2.4, run stage0-pmc-calib-20260928 rounds 1-2) — scope: that node and
toolchain. On any other node or toolchain, re-run `rocprofv3 -L` and
`--check-avail` first.

### Performance method pages (experimental)

Before writing a variant: estimate its bound, then check codegen and compare fairly.
Arch-neutral: `common-method-estimate-before-implementing`, `common-method-fair-variant-comparison`,
`common-method-fix-ladder`. Per arch (`--arch mi350` / `--arch mi400` only; never cross-read):
`<arch>-reference-rates`, `<arch>-method-estimate-worksheet`, `<arch>-method-wait-vs-contention`,
`<arch>-method-isa-codegen-checklist`. Method distilled from an external review, **not validated on
our hardware**; rate tables carry only numbers already in the arch's pages — the rest is `unknown`.

### Analyze a capture

```bash
python scripts/capture_check.py --capture <capture-dir-or-json> --json
python scripts/analyze.py --capture <capture-dir-or-json> --json
```

**Run capture_check.py FIRST.** It produces the observability matrix
without computing any metrics. A refusal is a first-class result —
report what is missing, why, and what would close the gap.

### Validate the corpus

```bash
python scripts/validate.py
```

## Arch Partition

Wiki pages are partitioned by architecture under `wiki/<arch>/`:

| Directory | Content |
|-----------|---------|
| `wiki/mi300/` | MI300 source-based architecture, bandwidth, figures and diagnostics (19 pages) |
| `wiki/mi350/` | MI350 GFXIP/perfmon and CDNA4 ISA, separately scoped supplement (41 pages) |
| `wiki/mi400/` | Existing MI400-family: MI450, MI430, gfx1250 (66 pages) |
| `wiki/common/` | Arch-neutral methodology and cross-generation comparisons (6 pages) |

Each page carries an `arch` frontmatter field matching its directory.
Use `--arch mi300`, `--arch mi350`, `--arch mi400` or `--arch common` with `query.py`.

## Event Definitions

The canonical counter definition file is:
**`skills/mi450-pmc-collect/counters/config.yaml`**

SHA-256: `8C40FC64ECB0B2A9709ADAAD696DFCF03E429776F069BAB352501AFDC2D18870`
Size: 1,497,370 bytes, 45,543 lines, gfx1250

Every event wiki page quotes the definition verbatim with line numbers.
The definition file IS the authority — wiki pages interpret it; they do
not replace it. It is NOT necessarily the file loaded at runtime by any
given profiler invocation; unless a capture archives its own `config.yaml`,
programming-verified remains false.

## Skill Workflow

1. **Query** the corpus:
   ```bash
   python scripts/query.py "<user's question>" --arch mi400 --limit 5 --json
   ```
2. **Retrieve** the relevant page:
   ```bash
   python scripts/get_page.py <page-id> --json
   ```
3. **Plan** PMC collection if appropriate:
   ```bash
   python scripts/pmc_plan.py "<hypothesis>" --json
   ```
4. **Check** capture before analysis:
   ```bash
   python scripts/capture_check.py --capture <dir> --json
   ```
5. **Analyze** only if check clears:
   ```bash
   python scripts/analyze.py --capture <dir> --rules <dir> --json
   ```
6. **Check confidence**: Always report the confidence level.

## Before reporting that something is NOT in the material

A negative claim is a claim. "X does not exist" is built on by everything downstream, and it
fails silently — nobody re-checks an absence. Exhaust this list first, and record which entries
were searched:

| # | Source | Why it is missed |
|---|---|---|
| 1 | `wiki/<arch>/*.md` | Derived pages. May be incomplete or stale — **finding nothing here proves nothing** |
| 2 | `data/pmc.json` | Spec-side counters (MI400 Perfmon). Naming differs from the toolchain side |
| 3 | `skills/mi450-pmc-collect/counters/config.yaml` | Toolchain side, 5768 gfx1250 entries. `description` fields carry semantics the derived metric names do not |
| 4 | **Primary PDF text** (SPG, Perfmon) | The wiki quotes selectively; the PDF often has the qualifier that changes the meaning |
| 5 | **Primary PDF _images_** | ⚠ **Image-only pages extract as empty text.** In the Perfmon deck, P16 / P18 / P19 / P20 / P22 / P23 / P25 / P26 are image-only, and they contain definitions that change how numbers are computed |
| 6 | LLVM public source (`AMDGPU.td`, `GCNProcessors.td`) | Subtarget features are machine-readable facts about the same hardware |

### Searching the literal term is not a search

A concept is usually stored under its **mechanism**, not its name:

| Looking for | Actually stored as |
|---|---|
| a latency | a **level counter** ÷ a request count (`..._IN_FLIGHT` / `..._LEVEL`) |
| "commit latency" | `SPI_PERF_CSN_WAVE_IN_FLIGHT` — *"waves in flight from ra_alloc to wavedone"* |
| wave divergence | `SP_PERF_SEL_VALU_EXEC_MASK_CHANGE` — an **EXEC-mask change** |
| a missed window | a **timeout** (`..._TIMEOUT0..3`), not the word "late" |
| in-flight limits | the ack edge (`XACK`), not the word "outstanding" |

Ask what the hardware would *count* to make the thing observable, then search for that.

### Before compressing a vendor description into a short name

Three sweeps over the MI450 map found **28 metrics whose display name asserted more than the
vendor description supported**. None was a retrieval failure — every description was already
in a file that had been parsed. The meaning was lost while summarising.

**The qualifier is almost always in the second half of the sentence**, which is exactly what
gets cut by truncation and by a short name.

| Vendor text | Dropped qualifier | Resulting error |
|---|---|---|
| WGPs which have at least one valid wave, *"**regardless of whether that wave is doing anything**"* | regardless | "active WGPs" read as utilisation |
| VALU instructions issued *"**excluding skipped instructions**"* | excluding | denominator silently excluded the numerator |
| *"Number of cycles **with a request pending**"* | pending | "busy" read as doing work |
| *"handled as indirect **due to hitting the direct inflight limit**"* | due to | "max in-flight" — 0 read as bad, when 0 is good |
| *"the **TCP** has work in its pipeline"* | TCP (not LDS) | LDS ratios divided by a TCP-wide denominator |

**Rule: before naming, scan the description for these words and account for each one.**

```
excluding · including · regardless · except · unless · only · but · rather than
does not · may be more than · falls short of · approximately · post-<something>
per-simd · per-bank · per-vec32 · normalized · pending · emulated
not windowed · unwindowed · nondeterministic
```

Each marks a condition that a short name will drop. If the name cannot carry it, the metric
needs a `caveat` that does — see the **语义断言汇总** section of `mi450-pmc-reference-source`,
which collects them for review.

This is mechanically checkable and worth doing before reading: grep the descriptions of a
metric's raw counters for the list above, and only the flagged ones need careful reading. On
the MI450 map that split 63 unreviewed metrics into 29 needing review and 34 provably plain.

`bottleneck_pmc.py --check` enforces the record-keeping half of this: an `open_questions` entry
asserting absence must carry `已查：<sources>` / `searched: <sources>`. It cannot check that the
search was real — that is what review is for.

## Key Design Constraints

- **Frontmatter is JSON**: Parsed with `json.loads` — no PyYAML
- **Stdlib-only**: Python >=3.10, zero PyPI dependencies
- **No network calls**: Everything is local filesystem
- **Path safety**: All file access gated against traversal/symlink escapes

## Available Scripts

| Script | Purpose |
|--------|---------|
| `scripts/query.py` | Natural-language search with --arch filter |
| `scripts/get_page.py` | Retrieve page by ID or path |
| `scripts/pmc_plan.py` | Conceptual PMC sampling plan |
| `scripts/bottleneck_pmc.py` | MI350 bottleneck → PMC passes / metrics / gfx950 techniques; `--render`, `--check` |
| `scripts/analyze.py` | Capture analysis: observability matrix first |
| `scripts/capture_check.py` | Validate a capture; show what it can support |
| `scripts/validate.py` | Validate corpus integrity |
| `scripts/build_indices.py` | Build search indices |
| `scripts/repo_status.py` | Report repo health |
| `scripts/install.py` | Install to ~/.claude/skills/ |

## Installation (kda pattern)

```bash
python scripts/install.py --target ~/.claude/skills/kernel-wiki --dry-run
python scripts/install.py --target ~/.claude/skills/kernel-wiki
```

The installer copies ALL skill files and writes a receipt. It refuses
paths that look like public/published locations (`/public/`, `/release/`,
`/published/`, `/open/`).

Profiling skills (`mi450-pmc-collect`, `mi450-att-collect`,
`mi450-clock-control`, `mi450-pm-capture`) are NOT installed — they
contain bash scripts and binaries for the target machine and are used
directly from the repository.

## Remote Policy

**Internal-only.** Remote `srdc` only (`srdcws008:git/mi-kernel-agent.git`).
Do not add a public remote. `tasks/` and bulk capture artifacts are
`.gitignore`d.

## Important Caveats

- **Coverage family ≠ rocprof event**: A counter family may exist in
  documentation without a known rocprof event name or selector.
- **`event_name: null` means unknown**: Do not fabricate event names.
- **Confidence is not benchmark evidence**: See schema for benchmark
  claim requirements.
- **capture_check.py before metrics**: Always check what a capture can
  support before computing anything. Refusals are structured results.