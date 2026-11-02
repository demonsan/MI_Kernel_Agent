#!/usr/bin/env python3
"""make_report.py — write REPORT.md skeleton for a profiling run from analyze_run.py output.

    python3 make_report.py --run-dir RUN [--tag t1 --tag t2] [--kernel REGEX] [--force]

Fills what the data can fill — setup facts, capture files and passes, the headline
table with each formula's kernel-wiki verdict, the metrics that could not be
computed and why, assumptions — and leaves explicit TODO blocks for the
diagnosis, which the agent writes from the evidence (reference/05, 06, 07).
Never overwrites an existing REPORT.md unless --force.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_run import HEADLINE, fmt  # noqa: E402

VERDICT_NOTE = {
    "formula-ok": "formula validated on hardware by kernel-wiki",
    "reference-only": "GC-side proxy; confirm with a timing A/B before claiming",
    "untestable-here": "not validated where kernel-wiki calibrated",
    "open": "formula still open in kernel-wiki; do not use alone",
    "formula-wrong": "kernel-wiki marks this formula WRONG; do not use",
    "unvalidated": "never replayed on hardware (MI450 today)",
}


def load(run: Path, tags):
    files = sorted((run / "analysis").glob("metrics_*.json"))
    data = {}
    for f in files:
        d = json.loads(f.read_text(encoding="utf-8"))
        if not tags or d["tag"] in tags:
            data[d["tag"]] = d
    if not data:
        raise SystemExit(f"no analysis/metrics_<tag>.json under {run}; run analyze_run.py first")
    return data


def build(run: Path, data: dict, kernel_rx: str | None) -> str:
    tags = list(data)
    first = data[tags[0]]
    rx = re.compile(kernel_rx) if kernel_rx else None
    kernels = [k for k in first["kernels"].values() if rx is None or rx.search(k["kernel"]) or rx.search(k["display_name"])]
    kernels.sort(key=lambda k: -((k.get("duration_ns_profiled") or {}).get("median") or 0))
    main = kernels[0] if kernels else None
    agent = (main or {}).get("agent") or {}
    L = []
    title = main["display_name"] if main else "<kernel>"
    L += [f"# `{title}` profiling report", "",
          f"**Kernel:** `{main['kernel'] if main else '<mangled name>'}`",
          f"**Target GPU:** {agent.get('Name', '?')} ({agent.get('Product_Name', '?')}), {fmt(agent.get('Cu_Count'))} CUs visible, "
          f"{fmt(agent.get('Num_Xcc'))} XCD(s), max engine clock {fmt(agent.get('Max_Engine_Clk_Fcompute'))} MHz — from agent_info.csv",
          "**rocprofv3 / ROCm:** TODO(`rocprofv3 --version`, ROCm release) — required",
          "**Clock / power state:** TODO(how clocks were set; never change global clocks without authorization)",
          "**Build:** TODO(compiler, flags, code-object hash of the binary that was profiled)",
          f"**Analysis date:** {dt.date.today().isoformat()}",
          f"**Run directory:** `{run}`", "", "---", "",
          "## 0. Profiling setup", "",
          "- Target: TODO(real code with a small driver, or a standalone harness — and why)",
          "- Workload: TODO(exact shapes / dtypes; why they are representative)",
          "- Dispatch paths covered: TODO(each grid/template variant profiled separately)",
          "- Node exclusivity: TODO(how the node was confirmed free; one profiler session per node)", ""]
    for tag, d in data.items():
        L.append(f"### Capture `{tag}`")
        L.append(f"- root: `{d['capture']}`")
        L.append(f"- {d['arch_note']}")
        for k in d["kernels"].values():
            if main is None or k["kernel"] == main["kernel"]:
                L.append(f"- passes: " + "; ".join(f"`{p}` ({k['dispatches_per_pass'][p]} dispatches: {', '.join(k['counters_by_pass'].get(p, [])) or 'trace only'})" for p in k["passes"]))
        for w in d.get("warnings", [])[:5]:
            L.append(f"- warning: {w}")
        L.append("")
    L += ["Commands (fill in the exact ones you ran):", "", "    rocprofv3 --kernel-trace --output-format csv -d $PROFILE_RUN_DIR/reports/<tag>/trace -- <cmd>",
          "    rocprofv3 -i $PROFILE_RUN_DIR/reports/<tag>/pmc.txt --output-format csv -d $PROFILE_RUN_DIR/reports/<tag> -- <cmd>",
          "    python3 <skill>/helpers/analyze_run.py --run-dir $PROFILE_RUN_DIR --capture $PROFILE_RUN_DIR/reports/<tag> --tag <tag>", "",
          "---", "", "## 1. Headline numbers", "",
          "> Counter-derived values come from PROFILED dispatches (one pass each, never spliced). Durations here are diagnostic, not performance results.", ""]
    head = "| Metric | " + " | ".join(f"`{t}`" for t in tags) + " | Unit | kernel-wiki verdict |"
    L += [head, "|---|" + "---:|" * len(tags) + "---|---|"]
    ids = [i for i in ((main or {}).get("headline") or HEADLINE) if main and i in main["metrics"]]
    for mid in ids:
        cells = []
        for t in tags:
            k = data[t]["kernels"].get(main["kernel"]) if main else None
            m = (k or {}).get("metrics", {}).get(mid)
            cells.append(fmt(m["stats"]["median"]) if m and m.get("stats") else f"({m['status']})" if m else "n/a")
        m0 = main["metrics"][mid]
        L.append(f"| `{mid}` | " + " | ".join(cells) + f" | {m0['unit'] or ''} | {m0['verdict']} |")
    if main:
        g = main["geometry"]
        L += ["", f"Launch geometry: grid {g.get('Grid_Size_XYZ', g.get('Grid_Size'))}, workgroup {g.get('Workgroup_Size_XYZ', g.get('Workgroup_Size'))}, "
                  f"VGPR_Count {g.get('VGPR_Count')}, Accum_VGPR_Count {g.get('Accum_VGPR_Count')}, SGPR {g.get('SGPR_Count')}, "
                  f"static LDS {g.get('LDS_Block_Size')} B, scratch {g.get('Scratch_Size')} B; derived {main['derived_geometry']}."]
    L += ["", "**One-line read:** TODO — name the 2-4 metric values (with units and verdicts) that decide the bottleneck.", "",
          "---", "", "## 2. Per-dimension analysis", "",
          "> Walk all six dimensions of reference/05-analysis-dimensions.md. Cite values from analysis/summary_<tag>.txt and bottlenecks_<tag>.md.", ""]
    for sec in ["2.1 Launch geometry, occupancy and CU fill", "2.2 Workgroup balance and tail (needs ATT / s_memtime for a timeline)",
                "2.3 Instruction mix and stalls (SQ counters; ATT-first per agent/method/att-first-diagnosis.md)",
                "2.4 Matrix cores (MFMA/WMMA) utilization and dtype path", "2.5 Memory hierarchy (vL1D/TCP, L2/TCC, fabric/HBM, LDS)",
                "2.6 Dispatch timeline and launch overhead (kernel trace across dispatches)", "2.7 Other findings"]:
        L += [f"### {sec}", "TODO", ""]
    L += ["---", "", "## 3. Summary diagnosis", "", "| Factor | " + " | ".join(f"`{t}`" for t in tags) + " | Impact |",
          "|---|" + "---|" * len(tags) + "---|", "| TODO | | |", "", "---", "",
          "## 4. Optimization directions (ranked by evidence × expected impact)", "",
          "### Priority 1 — TODO", "", "- Evidence: TODO(metric = value [verdict], ATT/PC observation, wiki page id + confidence)",
          "- Matching kernel-wiki bottleneck / technique card: TODO(`bottleneck_pmc.py <id>`; the card's measured effect and its scope)",
          "- Expected effect and falsifier: TODO", "- Effort: TODO", "", "(Stop at 3-5 priorities.)", "", "---", "",
          "## 5. Confidence & caveats", ""]
    if main:
        weak = [(mid, m) for mid, m in main["metrics"].items() if m.get("stats") and m["verdict"] not in ("formula-ok",)]
        if weak:
            L.append("Values whose formula kernel-wiki has NOT validated (do not rest a conclusion on them alone):")
            L += [f"- `{mid}` = {fmt(m['stats']['median'])} {m['unit'] or ''} — {m['verdict']}: {VERDICT_NOTE.get(m['verdict'], '')}" for mid, m in weak]
            L.append("")
        gaps = [(mid, m) for mid, m in main["metrics"].items() if not m.get("stats")]
        if gaps:
            L.append("Metrics not computed (missing is not zero):")
            L += [f"- `{mid}` — {m['status']}: {m['detail'][:200]}" for mid, m in gaps]
            L.append("")
        assumptions = sorted({a for m in main["metrics"].values() for a in m.get("assumptions", [])})
        prov = main.get("runtime_var_sources", {})
        if assumptions or prov:
            L.append("Assumptions and variable sources:")
            L += [f"- {a}" for a in assumptions] + [f"- `{k}`: {v}" for k, v in prov.items()]
            L.append("")
    L += ["- Profiled durations are not performance results; performance claims need the unprofiled A/A–A/B protocol.",
          "- What I'm sure about: TODO", "- What I'm unsure about and what would resolve it: TODO", "", "---", "",
          "## 6. Reproduction", "", "    TODO(one block: build, collect, analyze_run.py, make_report.py)", ""]
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--tag", action="append")
    ap.add_argument("--kernel")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)
    run = Path(args.run_dir)
    out = run / "REPORT.md"
    if out.exists() and not args.force:
        raise SystemExit(f"{out} exists; pass --force to overwrite (or write the new run into a new directory)")
    out.write_text(build(run, load(run, args.tag), args.kernel), encoding="utf-8")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
