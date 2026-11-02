# 04 — Helpers and their outputs

The helpers turn a rocprofv3 **CSV** capture into evidence files. They do not
diagnose: they compute what kernel-wiki defines, say why anything else could
not be computed, and carry kernel-wiki's verdict on every formula. Diagnosis
is yours ([05](05-analysis-dimensions.md), [06](06-diagnosis-playbook.md)).

| Helper | Role |
|---|---|
| [rocprof_io.py](../helpers/rocprof_io.py) | read `*_kernel_trace.csv`, `*_counter_collection.csv`, `*_agent_info.csv` by header name |
| [wiki_bridge.py](../helpers/wiki_bridge.py) | locate kernel-wiki, pick the arch data file, bind runtime variables, evaluate formulas |
| [analyze_run.py](../helpers/analyze_run.py) | capture(s) → `analysis/summary_*`, `metrics_*`, `bottlenecks_*`, `compare_*` |
| [make_report.py](../helpers/make_report.py) | `analysis/metrics_*.json` → `REPORT.md` skeleton ([07](07-report-template.md)) |

Python ≥ 3.10, stdlib only, no GPU, no network. All helpers are read-only on
the capture; they write only under `--run-dir`.

---

## 1. Before the helpers: is the capture usable?

The helpers refuse silently-wrong input, but they do not replace an
observability check. In order:

1. **Look at the tree.** One directory per pass (`pmc_1/`, `pmc_2/`, …) plus
   `*_agent_info.csv`. A tree that holds only `*.db` is rocpd SQLite output;
   `rocprof_io` refuses it with a hint (re-collect with
   `--output-format csv`, or convert first).
2. **kernel-wiki capture check** (no metrics computed; refusal is a result):

   ```bash
   cd skills/kernel-wiki
   python scripts/capture_check.py --capture <capture-dir> --json
   ```

   The default rule pack is `rules/` = `mi400-analyzer-rules` (gfx1250 signal
   ids). On a gfx950 capture it still validates the files and lists the
   unknowns register, but its question verdicts (`Q01…`) are about MI400
   signals — read them as "what this rule pack can answer", not as a gfx950
   verdict.
3. **analyze_run.py** (below). Read its console warnings before any number.

---

## 2. `analyze_run.py`

```bash
# Linux
python3 skills/rocprof-report/helpers/analyze_run.py \
    --run-dir "$PROFILE_RUN_DIR" \
    --capture "$PROFILE_RUN_DIR/reports/base" --tag base \
    --capture "$PROFILE_RUN_DIR/reports/cand" --tag cand \
    [--kernel REGEX] [--arch mi350|mi450] [--var se_per_gpu=32] \
    [--kernel-wiki PATH] [--compare-by name|rank]
```

```powershell
# Windows (from the MI_Kernel_Agent root)
$env:PYTHONIOENCODING = "utf-8"
python -B skills/rocprof-report/helpers/analyze_run.py --run-dir $env:TEMP\rr-doc `
    --capture evidence/runs/<run>/.../out --tag c01
```

| Option | Meaning |
|---|---|
| `--run-dir` | outputs go to `<run-dir>/analysis/` (created) |
| `--capture` | a rocprofv3 output directory; repeatable |
| `--tag` | one per `--capture`, same order (default: capture dir name) |
| `--kernel` | regex matched against the mangled **or** demangled name |
| `--arch` | kernel-wiki arch id; default comes from `agent_info` `Gfx_Target_Version` |
| `--var k=v` | override / add a runtime variable (numeric); recorded as "user override" |
| `--kernel-wiki` | kernel-wiki root; else `KERNEL_WIKI_ROOT`, else sibling `skills/kernel-wiki`, else `~/.claude/skills/kernel-wiki` |
| `--compare-by` | pair kernels across tags by identical name (default) or by duration rank (renamed variants — check the pairs) |

### What it does

1. **Loads** every pass. A pass id is the `pmc_N` directory name, or the
   relative sub-directory path when there is no `pmc_N`. Passes are never
   merged: dispatch 7 in `pmc_1` and dispatch 7 in `pmc_2` are different
   executions.
2. **Maps agents.** Kernel-trace `Agent_Id` "Agent N" ↔ `agent_info` row with
   `Node_Id` N (GPU rows only). Several GPUs in `agent_info` is normal (one row
   per visible device); the dispatch's own agent is used.
3. **Picks the arch.** `Gfx_Target_Version` 90500 → `gfx950` →
   `data/mi350_bottleneck_pmc.json`; 120500 → `gfx1250` →
   `data/mi450_bottleneck_pmc.json`. No match → **no metrics are computed**
   (`arch_note` says so); formulas are never borrowed across generations.
4. **Binds runtime variables** from `agent_info` with provenance:

   | Variable | Column | Note |
   |---|---|---|
   | `cu_per_gpu` | `Cu_Count` | visible CUs — partition-dependent |
   | `num_xcd` | `Num_Xcc` | |
   | `se_per_gpu` | `Num_Shader_Banks` | **assumed** = rocminfo "Shader Engines"; override with `--var` |
   | `wave_size`, `simd_per_cu`, `max_waves_per_simd`, `max_waves_per_cu`, `lds_kb_per_cu` | `Wave_Front_Size`, `Simd_Per_Cu`, … | |
   | `max_sclk` | `Max_Engine_Clk_Fcompute` | maximum clock in MHz, not the clock during the run |

   `X_PER_XCD` names (e.g. `GRBM_GUI_ACTIVE_PER_XCD`) are evaluated as
   `X / num_xcd`, per kernel-wiki `runtime_variables`, and the assumption is
   recorded on the metric.
5. **Evaluates every kernel-wiki metric per dispatch, per pass**, then pools
   the `ok` values into stats. Formula notes after the expression (two spaces,
   `;`, ` — `) are stripped before evaluation.
6. **Derives geometry** from the most common geometry across dispatches:
   `workgroups = ceil(Grid_Size / Workgroup_Size)`,
   `waves_per_workgroup = ceil(Workgroup_Size / wave_size)`, `total_waves`,
   `workgroups_per_cu = workgroups / cu_per_gpu`. If geometry differs across
   dispatches the summary says how many variants exist — profile each path
   separately.

### Outputs (`<run-dir>/analysis/`)

| File | Content | Use it for |
|---|---|---|
| `summary_<tag>.txt` | per kernel (longest first): dispatches & passes, profiled duration stats, geometry, derived geometry, runtime vars, headline metric table with verdict/status | the first read; headline table in REPORT §1 |
| `metrics_<tag>.json` | every metric per kernel with stats, per-pass detail, status, verdict, assumptions, caveat | citing exact values; programmatic follow-up |
| `bottlenecks_<tag>.md` | per kernel × kernel-wiki bottleneck: primary/secondary metric values with verdicts, confirm / refute / pmc_blind text, pass ids, levers with their kernel-wiki verdicts | walking [06](06-diagnosis-playbook.md) |
| `compare_<a>_vs_<b>.txt` | for every later tag vs the first: profiled-duration ratio, geometry changes, metric medians and ratios | A/B **mechanism** evidence (not a timing A/B) |

Genuine excerpt (`summary_c01.txt`, gfx950 capture from
`evidence/runs/stage1-mxfp8-tech-ab-20260929/…/C01/…/out`, three passes):

```text
## _Z8s1_c01_kILi0EEvPKDB8_S2_PKhS4_Pfiiiiiiiii
dispatches 288 over passes pmc_1, pmc_2, pmc_3
profiled duration ns: median 1.3999e+06  min 1,386,492  max 1,687,252  cv 2.1%  n 288
geometry: Accum_VGPR_Count=0, Grid_Size=16384, Grid_Size_XYZ=[1024, 16, 1], LDS_Block_Size=0, SGPR_Count=48, Scratch_Size=28, VGPR_Count=64, Workgroup_Size=64, Workgroup_Size_XYZ=[64, 1, 1]
derived: workgroups=256, waves_per_workgroup=1, total_waves=256, workgroups_per_cu=1
runtime vars: cu_per_gpu=256, num_xcd=8, se_per_gpu=32, wave_size=64, simd_per_cu=4, max_waves_per_simd=8, max_waves_per_cu=32, lds_kb_per_cu=160, max_sclk=2,400

  metric                               median          min          max    n  unit       formula-verdict / status
  kernel_ns                        1.3999e+06    1,386,492    1,687,252  288  ns         ok
  cu_util                               24.57        23.21        24.68   96  %          ok
  wave_quantization                         -                                 fraction   OPEN / not-evaluable: formula is not an arithmetic expression (invalid syntax)
  vl1d_hit_approx                           -                                 %          ok / missing: needs TCP_TCC_READ_REQ_sum, TCP_TCC_WRITE_REQ_sum, TCP_TOTAL_CACHE_ACCESSES_sum
  hbm_read_bw                               -                                 GB/s       ref-only / missing: needs TCC_EA0_RDREQ_DRAM_32B_sum
  metrics computed 16/48 (missing 27, ok 16, not-evaluable 5); full list in metrics_c01.json
```

The verdict column is kernel-wiki's verdict on the **formula**
(`ok` = `formula-ok`), not a judgement of the value. Note `n 288` for
`kernel_ns` (trace timestamps exist in all three passes) versus `n 96` for
`cu_util` (its counters were only in `pmc_1`).

### `metrics_<tag>.json` schema

```text
{ tag, capture, arch_note, files[], warnings[],
  kernels: { <mangled name>: {
    kernel, display_name, dispatches, passes[], dispatches_per_pass{pass: n},
    duration_ns_profiled: {n, median, min, max, cv_pct} | null,
    geometry{Grid_Size, Grid_Size_XYZ, Workgroup_Size, Workgroup_Size_XYZ, VGPR_Count,
             Accum_VGPR_Count, SGPR_Count, LDS_Block_Size, Scratch_Size},
    geometry_variants,
    derived_geometry{workgroups, waves_per_workgroup, total_waves, workgroups_per_cu},
    runtime_vars{...}, runtime_var_sources{var: provenance},
    agent{Node_Id, Name, Gfx_Target_Version, Cu_Count, Num_Xcc, Product_Name, Max_Engine_Clk_Fcompute},
    counters_by_pass{pass: [counter names]},
    metrics: { <metric id>: {
      name, unit, verdict, status, detail,
      stats{n, median, min, max, cv_pct} | null,
      per_pass{pass: {ok, of, stats, missing[]}},
      assumptions[], caveat } } } } }
```

`stats` pools the `ok` values of all passes; `per_pass` shows where they came
from. `cv_pct` is the population CV of those values.

---

## 3. Statuses — and what to do with each

| Status | Meaning | Do this |
|---|---|---|
| `ok` | computed from one dispatch of one pass | cite value **and** verdict; read the `caveat` |
| `missing` | an input counter / trace field / runtime variable was not in any pass that was evaluated | it was **not collected** — not zero. `bottleneck_pmc.py --metric <id>` lists the counters; add them to a pass (`--emit-pmc <bottleneck>`), or `--var` for a variable |
| `cross-pass` | every input exists, but split across different passes | re-collect them in **one** pass; never splice replays |
| `not-evaluable` | formula is prose, a placeholder (`<dtype>`, `sum_e`), a list of raw counters (A/B-delta metric), or needs per-instance data (`reduce(X, max)`) | read the formula with `bottleneck_pmc.py --metric <id>`; compare raw counters directly, or collect the config-defined derived metric (gfx1250) |
| `undefined` | arithmetic undefined, usually a zero denominator in this dispatch | report "NA (denominator 0)"; e.g. `cvt_per_mfma` on a kernel with `SQ_INSTS_MFMA = 0` — read the numerator counter instead |

Precedence when passes disagree: `ok` (any pass) > `undefined` >
`not-evaluable` > `cross-pass` > `missing`.

### Verdict tags (kernel-wiki's, carried through)

| Tag in summary | kernel-wiki verdict | How much weight |
|---|---|---|
| `ok` | `formula-ok` | validated on gfx950 hardware within the scope in `verdict_evidence` / `caveat` |
| `ref-only` | `reference-only` | GC-side proxy; direction in an A/B only; a timing A/B decides |
| `untestable` | `untestable-here` | formula kept, no calibrated band; corroborate (ATT) before use |
| `OPEN` | `open` | do not use alone |
| `WRONG` | `formula-wrong` | do not use |
| `UNVALIDATED` | `unvalidated` | every gfx1250 formula today; never replayed on hardware as a formula |

### Known limits of the current helpers

- **Assumption `reduce(X, sum)` = CSV value.** rocprofv3 aggregates instances
  into one `Counter_Value`; the helper takes that value and records the
  assumption. `reduce(X, max)` cannot be recovered from an aggregate and is
  refused (`not-evaluable`).
- **gfx1250 derived names.** Most mi450 formulas are written on raw
  `*_PERF_SEL_*` names with `reduce(…, max)`, which an aggregated CSV cannot
  evaluate. When the formula cannot be computed and the metric's kernel-wiki
  `counters` field names one vendor-derived metric that is present in the pass
  (e.g. `wmma_pipe_util` ↔ `XDLPipelineUtil`, `wave_wait_cnt` ↔
  `SQWaitCountWavesPct`), the helper reports that value as `ok` and records the
  assumption "value of the vendor-derived metric … as emitted by rocprofv3
  (config expression: …)". The verdict stays `unvalidated`.
- **Headline list per arch.** The summary/REPORT headline is `kernel_ns`
  followed by each kernel-wiki bottleneck's primary metrics for that arch
  (stored as `headline` in `metrics_<tag>.json`); the rest are in the JSON.
- **Prose formulas.** `wave_quantization` (open) and `host_gap`
  (untestable-here) are prose in kernel-wiki → `not-evaluable`; compute the
  last-wave arithmetic yourself ([05 §2](05-analysis-dimensions.md#dimension-2--workgroup-balance--tail)).
- **`scratch_spill`** evaluates `Scratch_Size > 0` → value `1`/`0` (a flag,
  despite the unit "bytes"). Bytes per lane are `geometry.Scratch_Size`.
- **Wiki page line in `bottlenecks_*.md`** prints `get_page.py
  <arch>-bottleneck-<id>` (e.g. `mi350-bottleneck-tail-effect`); the JSON's
  `kernelwiki` field (`pattern-…`) is not a resolvable page id here and is not
  used (table in [06](06-diagnosis-playbook.md)).
- **Profiled durations** pool all passes and include first-dispatch outliers;
  they are diagnostic only (see [05 §6](05-analysis-dimensions.md#dimension-6--dispatch-timeline--launch-overhead)).

---

## 4. `make_report.py`

```bash
python3 skills/rocprof-report/helpers/make_report.py --run-dir "$PROFILE_RUN_DIR" \
    [--tag base --tag cand] [--kernel REGEX] [--force]
```

Reads `analysis/metrics_*.json`, picks the longest kernel (or `--kernel`),
writes `REPORT.md` with setup facts from `agent_info`, passes and their
counters, the headline table with verdicts, unvalidated values, "Metrics not
computed", assumptions and variable sources — and `TODO` blocks for everything
that needs judgement. It **refuses to overwrite** an existing `REPORT.md`
unless `--force` (prefer a new run directory). Section layout:
[07](07-report-template.md).

---

## 5. Asking kernel-wiki follow-up questions

Run from `skills/kernel-wiki/`. Add `--json` for machine-readable output and
`--arch mi450` to `bottleneck_pmc.py` for gfx1250 (default `mi350`).

| Question | Command |
|---|---|
| Which bottlenecks exist for this arch? | `python scripts/bottleneck_pmc.py --list [--arch mi450]` |
| Everything about one bottleneck (metrics, confirm/refute, blind spots, techniques) | `python scripts/bottleneck_pmc.py memory-bound` (id, alias or symptom text) |
| Formula, counters, same-pass need, verdict, caveat of a metric | `python scripts/bottleneck_pmc.py --metric cu_util` |
| What a counter is and its verdict | `python scripts/bottleneck_pmc.py --counter SQ_INSTS_VALU_CVT` |
| Triage passes and rules | `python scripts/bottleneck_pmc.py --triage` |
| rocprofv3 `-i` input for a bottleneck (triage + its passes) | `python scripts/bottleneck_pmc.py --emit-pmc tail-effect > pmc.txt` |
| Are the planned names available on this node? | `rocprofv3 -L > avail.txt` then `python scripts/bottleneck_pmc.py --check-avail avail.txt` |
| Read the bottleneck page | `python scripts/get_page.py mi350-bottleneck-tail-effect` |
| Search the wiki | `python scripts/query.py "LDS bank conflict" --arch mi350 --limit 5 --json` |
| Conceptual PMC plan for a hypothesis | `python scripts/pmc_plan.py "<hypothesis>" --json` |

`wiki_bridge.wiki_query(wiki, text, arch)` wraps `query.py --json` and
returns `[]` on failure — it never invents a page.

---

## 6. ATT outputs

PMC is per-dispatch aggregate; stall location, per-wave timelines and tails
need ATT ([att-first-diagnosis](../../../agent/method/att-first-diagnosis.md)).

- **Collect / decode**: `skills/mi450-att-collect` (`scripts/att_run.sh`,
  `scripts/att_decode.py -folder <out>/tt -label <label>`). A complete decode
  is a `ui_output_agent_<n>_dispatch_<d>/` directory with `code.json` and at
  least one `se*wv*.json`, plus `<label>-att-decoder-summary.csv`
  (per-file wave start/end, duration) and `<label>-att-realtime-summary.csv`.
  An empty or partial `ui_output_*` tree is a failed capture, not "no stalls".
  The skill's scope statement is MI450/gfx1250; for gfx950 ATT see
  [03-collection](03-collection.md).
- **Interpret**: kernel-wiki's analyzer ingests `ui_output_*` trees:

  ```bash
  cd skills/kernel-wiki
  python scripts/capture_check.py --capture <att-out-dir> --json
  python scripts/analyze.py --capture <att-out-dir> --scope per-wave --explain --output-dir <run>/analysis/att
  ```

  `analyze.py` writes `report.md` and `result.json` only under `--output-dir`.
  Exit 0 means it ran; refusals inside the output are results, not errors.

---

## 7. Programmatic use

```python
import sys
sys.path.insert(0, "skills/rocprof-report/helpers")
from rocprof_io import load_capture, demangle
from wiki_bridge import (kernel_wiki_root, gfx_from_version, load_arch_data,
                         runtime_vars, evaluate_metric)

cap = load_capture("evidence/runs/<run>/.../out")
assert not cap.warnings, cap.warnings                # e.g. rocpd .db only, duplicate counters
d = next(x for x in cap.dispatches(r"kILi0") if x.pass_id == "pmc_1")
agent = cap.gpu_agent(d.agent)                       # "Agent 4" -> Node_Id 4
data = load_arch_data(kernel_wiki_root(), gfx=gfx_from_version(agent["Gfx_Target_Version"]))
rv, prov = runtime_vars(agent, {"se_per_gpu": 32})   # overrides are recorded as such
r = evaluate_metric(data, "cu_util", d, rv)
print(r["status"], r["value"], r["verdict"], r["assumptions"])
```

Genuine output for the first `pmc_1` dispatch of the capture above:

```text
ok 23.214717696004662 formula-ok ['GRBM_GUI_ACTIVE_PER_XCD = GRBM_GUI_ACTIVE / num_xcd (kernel-wiki runtime_variables)']
```

`Dispatch` fields: `pass_id`, `dispatch_id`, `kernel_name`, `agent`,
`start_ns`, `end_ns`, `duration_ns`, `geometry`, `counters` (this pass only),
`sources` (`kernel_trace` / `counter_collection`). Numbers are parsed exactly;
an empty cell is `None`, never `0`. `demangle()` uses `llvm-cxxfilt` or
`c++filt` when on `PATH` and otherwise returns the mangled name unchanged.
