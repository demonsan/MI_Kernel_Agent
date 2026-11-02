#!/usr/bin/env python3
"""analyze_run.py — rocprofv3 CSV capture(s) -> per-kernel evidence files for a profiling run.

    python3 analyze_run.py --run-dir RUN \
        --capture RUN/reports/<tag1> --tag <tag1> [--capture RUN/reports/<tag2> --tag <tag2>] \
        [--kernel REGEX] [--arch mi350|mi450] [--var se_per_gpu=32] [--kernel-wiki PATH]

Writes under RUN/analysis/:
    summary_<tag>.txt        headline per kernel: dispatches, durations, launch geometry, key metrics
    metrics_<tag>.json       every kernel-wiki metric per kernel: value stats + status + verdict
    bottlenecks_<tag>.md     per kernel-wiki bottleneck: its metrics, confirm/refute text, blind spots, levers
    compare_<a>_vs_<b>.txt   side-by-side for every later tag against the first

Rules this script keeps (MI Kernel Agent invariants):
  * A metric is computed only from ONE dispatch of ONE pass. Counters from another
    pass (another replay) are never spliced in; such metrics are reported `cross-pass`.
  * Missing is not zero: a metric that cannot be computed says why.
  * Durations here come from profiled runs: diagnostic only, never a performance number.
    Performance claims need the unprofiled timing protocol.
  * kernel-wiki's verdict on each formula is carried into every output.

Stdlib only; no GPU.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rocprof_io import load_capture, short_name  # noqa: E402
from wiki_bridge import (evaluate_metric, gfx_from_version, kernel_wiki_root,  # noqa: E402
                         load_arch_data, runtime_vars)

HEADLINE = ["kernel_ns", "cu_util", "se_util", "wave_occupancy", "occ_limit_regs", "wave_quantization",
            "mfma_util", "ipc", "valu_non_mfma_per_mfma", "cvt_per_mfma", "l2_hit", "vl1d_hit_approx",
            "coalescing", "lds_bank_conflict_rate", "l2_fabric_read_bw", "hbm_read_bw", "wave_dep_wait"]


def headline_ids(data, limit=18):
    """Headline metrics for this arch: kernel_ns, then each kernel-wiki bottleneck's primary metrics."""
    if not data:
        return []
    known = {m["id"] for m in data.get("metrics", [])}
    order = ["kernel_ns"] + [i for b in data.get("bottlenecks", []) for i in b.get("primary_metrics", [])]
    order += [i for i in HEADLINE]
    out = []
    for i in order:
        if i in known and i not in out:
            out.append(i)
    return out[:limit]
VERDICT_TAG = {"formula-ok": "ok", "reference-only": "ref-only", "untestable-here": "untestable",
               "open": "OPEN", "formula-wrong": "WRONG", "unvalidated": "UNVALIDATED"}


def stats(values):
    vals = [v for v in values if isinstance(v, (int, float)) and not math.isnan(v)]
    if not vals:
        return None
    return {"n": len(vals), "median": statistics.median(vals), "min": min(vals), "max": max(vals),
            "cv_pct": (100 * statistics.pstdev(vals) / statistics.mean(vals)) if len(vals) > 1 and statistics.mean(vals) else 0.0}


def fmt(v):
    if v is None:
        return "-"
    if isinstance(v, int) or (isinstance(v, float) and v.is_integer() and abs(v) < 1e15):
        return f"{int(v):,}"
    return f"{v:,.4g}" if abs(v) < 1e6 else f"{v:,.4e}"


def parse_vars(items):
    out = {}
    for item in items or []:
        k, _, v = item.partition("=")
        try:
            out[k.strip()] = float(v) if "." in v else int(v)
        except ValueError:
            raise SystemExit(f"--var {item!r}: value must be numeric")
    return out


def analyze_capture(cap, data, kernel_rx, overrides):
    kernels = defaultdict(list)
    for d in cap.dispatches(kernel_rx):
        kernels[d.kernel_name].append(d)
    out = {}
    for name, ds in kernels.items():
        agent = cap.gpu_agent(ds[0].agent)
        rvars, rprov = runtime_vars(agent, overrides)
        passes = sorted({d.pass_id for d in ds})
        durations = [d.duration_ns for d in ds if "kernel_trace" in d.sources]
        geos = Counter(json.dumps({k: v for k, v in d.geometry.items()}, sort_keys=True) for d in ds)
        geometry = json.loads(geos.most_common(1)[0][0]) if geos else {}
        derived = {}
        ws = rvars.get("wave_size")
        if geometry.get("Grid_Size") and geometry.get("Workgroup_Size"):
            derived["workgroups"] = math.ceil(geometry["Grid_Size"] / geometry["Workgroup_Size"])
            if ws:
                derived["waves_per_workgroup"] = math.ceil(geometry["Workgroup_Size"] / ws)
                derived["total_waves"] = derived["workgroups"] * derived["waves_per_workgroup"]
            if rvars.get("cu_per_gpu"):
                derived["workgroups_per_cu"] = derived["workgroups"] / rvars["cu_per_gpu"]
        counters_by_pass = {p: sorted({c for d in ds if d.pass_id == p for c in d.counters}) for p in passes}
        metrics = {}
        for m in data.get("metrics", []) if data else []:
            per_pass, ok_values, statuses, details = {}, [], Counter(), {}
            assumptions = set()
            for p in passes:
                results = [evaluate_metric(data, m["id"], d, rvars) for d in ds if d.pass_id == p]
                for r in results:
                    statuses[r["status"]] += 1
                    assumptions.update(r["assumptions"])
                    details.setdefault(r["status"], r["detail"])
                vals = [r["value"] for r in results if r["status"] == "ok"]
                ok_values += vals
                missing = sorted({n for r in results if r["status"] == "missing" for n in r.get("missing", [])})
                per_pass[p] = {"ok": len(vals), "of": len(results), "stats": stats(vals), "missing": missing}
            if not ok_values and statuses.get("missing"):
                needed = set().union(*(set(v["missing"]) for v in per_pass.values()))
                elsewhere = {p for p, cs in counters_by_pass.items() if needed & set(cs)}
                all_seen = set().union(*(set(cs) for cs in counters_by_pass.values())) if counters_by_pass else set()
                if needed and needed <= all_seen | set(rvars) and len(elsewhere) > 1:
                    statuses = Counter({"cross-pass": sum(statuses.values())})
                    details["cross-pass"] = (f"needs {', '.join(sorted(needed))}; they were collected in different passes "
                                             f"({', '.join(sorted(elsewhere))}) — different replays are not spliced. "
                                             "Collect them in one pass.")
            # A pass that had every input says more than one that lacked them: undefined / not-evaluable
            # outrank cross-pass, which outranks missing.
            precedence = ["undefined", "not-evaluable", "cross-pass", "missing"]
            status = "ok" if ok_values else next((s for s in precedence if statuses.get(s)), "missing")
            metrics[m["id"]] = {"name": m.get("name"), "unit": m.get("unit"), "verdict": m.get("verdict"),
                                "status": status, "detail": "" if ok_values else details.get(status, ""),
                                "stats": stats(ok_values), "per_pass": per_pass, "assumptions": sorted(assumptions),
                                "caveat": m.get("caveat", "")}
        out[name] = {"kernel": name, "display_name": short_name(name, 120), "dispatches": len(ds), "passes": passes,
                     "dispatches_per_pass": {p: sum(1 for d in ds if d.pass_id == p) for p in passes},
                     "duration_ns_profiled": stats(durations), "geometry": geometry, "geometry_variants": len(geos),
                     "derived_geometry": derived, "runtime_vars": rvars, "runtime_var_sources": rprov,
                     "agent": {k: agent.get(k) for k in ("Node_Id", "Name", "Gfx_Target_Version", "Cu_Count", "Num_Xcc",
                                                         "Product_Name", "Max_Engine_Clk_Fcompute")} if agent else None,
                     "counters_by_pass": counters_by_pass, "headline": headline_ids(data), "metrics": metrics}
    return out


def render_summary(tag, cap_root, arch_note, kernels):
    lines = [f"# rocprof-report summary - tag {tag}", f"capture: {cap_root}", arch_note,
             "Durations below come from PROFILED dispatches: diagnostic only, not a performance measurement.", ""]
    for k in sorted(kernels.values(), key=lambda x: -((x["duration_ns_profiled"] or {}).get("median") or 0)):
        lines.append(f"## {k['display_name']}")
        lines.append(f"dispatches {k['dispatches']} over passes {', '.join(k['passes'])}"
                     + (f"; geometry varies across dispatches ({k['geometry_variants']} variants — profile each path separately)" if k["geometry_variants"] > 1 else ""))
        d = k["duration_ns_profiled"]
        lines.append(f"profiled duration ns: median {fmt(d['median'])}  min {fmt(d['min'])}  max {fmt(d['max'])}  cv {d['cv_pct']:.1f}%  n {d['n']}" if d else "profiled duration: no kernel_trace rows")
        g = k["geometry"]
        lines.append("geometry: " + ", ".join(f"{key}={g[key]}" for key in sorted(g)) if g else "geometry: unknown")
        if k["derived_geometry"]:
            lines.append("derived: " + ", ".join(f"{key}={fmt(v)}" for key, v in k["derived_geometry"].items()))
        if k["runtime_vars"]:
            lines.append("runtime vars: " + ", ".join(f"{key}={fmt(v)}" for key, v in k["runtime_vars"].items()))
        lines.append("")
        lines.append(f"  {'metric':28} {'median':>14} {'min':>12} {'max':>12} {'n':>4}  {'unit':10} formula-verdict / status")
        ids = [i for i in (k.get("headline") or HEADLINE) if i in k["metrics"]] or list(k["metrics"])[:15]
        for mid in ids:
            m = k["metrics"][mid]
            s = m["stats"]
            tag_v = VERDICT_TAG.get(m["verdict"], m["verdict"] or "?")
            if s:
                lines.append(f"  {mid:28} {fmt(s['median']):>14} {fmt(s['min']):>12} {fmt(s['max']):>12} {s['n']:>4}  {(m['unit'] or ''):10} {tag_v}")
            else:
                lines.append(f"  {mid:28} {'-':>14} {'':>12} {'':>12} {'':>4}  {(m['unit'] or ''):10} {tag_v} / {m['status']}: {m['detail'][:90]}")
        ok = sum(1 for m in k["metrics"].values() if m["status"] == "ok")
        by = Counter(m["status"] for m in k["metrics"].values())
        lines.append(f"  metrics computed {ok}/{len(k['metrics'])} ({', '.join(f'{s} {n}' for s, n in by.most_common())}); full list in metrics_{tag}.json")
        lines.append("")
    return "\n".join(lines) + "\n"


def render_bottlenecks(tag, data, kernels):
    status = data.get("evidence_status", "")
    status = "; ".join(f"{k}: {str(v)[:120]}" for k, v in status.items()) if isinstance(status, dict) else str(status)[:240]
    lines = [f"# Bottleneck evidence - tag {tag}", "",
             f"Source of bottleneck definitions, formulas and levers: kernel-wiki `{data.get('_file')}` "
             f"({data.get('arch')}/{data.get('gfx')}).", f"kernel-wiki evidence status: {status}",
             "This file lists evidence; it does not decide. Rank causes yourself and cite the values.", ""]
    triage = data.get("triage") or {}
    if triage.get("rules"):
        lines.append("## Triage rules (kernel-wiki)")
        for r in triage["rules"]:
            lines.append(f"- if {r.get('if')} → **{r.get('then')}**")
        lines.append("")
    for k in kernels.values():
        lines.append(f"## {k['display_name']}")
        for b in data.get("bottlenecks", []):
            lines.append(f"### {b['id']} — {b.get('title', '')}")
            if b.get("symptom"):
                lines.append(f"- symptom: {b['symptom']}")
            for role in ("primary_metrics", "secondary_metrics"):
                for mid in b.get(role, []):
                    m = k["metrics"].get(mid)
                    if not m:
                        lines.append(f"- {role[:-8]} `{mid}`: not defined in this arch's data")
                        continue
                    s = m["stats"]
                    v = f"{fmt(s['median'])} {m['unit'] or ''} (min {fmt(s['min'])}, max {fmt(s['max'])}, n {s['n']})" if s else f"{m['status']}: {m['detail'][:140]}"
                    lines.append(f"- {role[:-8]} `{mid}` [{m['verdict']}]: {v}")
            for key in ("confirm", "refute", "pmc_blind"):
                if b.get(key):
                    lines.append(f"- {key}: {b[key]}")
            if b.get("passes"):
                lines.append(f"- kernel-wiki passes: {', '.join(b['passes'])} (`python scripts/bottleneck_pmc.py --emit-pmc {b['id']}`)")
            for t in b.get("techniques", [])[:6]:
                lines.append(f"  - lever: {t.get('lever')} — {t.get('effect', '')} [{t.get('verdict', '')}]")
            lines.append(f"- wiki page: `python scripts/get_page.py {data.get('arch')}-bottleneck-{b['id']}`")
            lines.append("")
    return "\n".join(lines) + "\n"


def _by_duration(kernels):
    return sorted(kernels, key=lambda n: -((kernels[n].get("duration_ns_profiled") or {}).get("median") or 0))


def render_compare(a_tag, a, b_tag, b, by="name"):
    lines = [f"# compare {a_tag} vs {b_tag}", "Profiled durations and counter-derived metrics: diagnostic, not a timing A/B.",
             f"kernel pairing: {by}" + (" (i-th longest kernel of A with i-th longest of B - check the pairs make sense)" if by == "rank" else ""), ""]
    if by == "rank":
        pairs = list(zip(_by_duration(a), _by_duration(b)))
    else:
        pairs = [(n, n) for n in a if n in b]
        if not pairs and len(a) == 1 and len(b) == 1:
            pairs = [(next(iter(a)), next(iter(b)))]
    for na, nb in pairs:
        ka, kb = a[na], b[nb]
        lines.append(f"## {ka['display_name']}" + ("" if na == nb else f"  vs  {kb['display_name']}"))
        da, db = ka["duration_ns_profiled"], kb["duration_ns_profiled"]
        if da and db:
            lines.append(f"profiled duration median: {fmt(da['median'])} → {fmt(db['median'])} ns  ({db['median'] / da['median']:.3f}x)")
        for key in sorted(set(ka["geometry"]) | set(kb["geometry"])):
            if ka["geometry"].get(key) != kb["geometry"].get(key):
                lines.append(f"geometry {key}: {ka['geometry'].get(key)} → {kb['geometry'].get(key)}")
        lines.append(f"  {'metric':28} {a_tag[:14]:>14} {b_tag[:14]:>14} {'ratio':>8}  verdict")
        for mid in ka["metrics"]:
            sa, sb = ka["metrics"][mid]["stats"], kb["metrics"].get(mid, {}).get("stats")
            if not sa and not sb:
                continue
            va, vb = (sa or {}).get("median"), (sb or {}).get("median")
            ratio = f"{vb / va:.3f}" if va not in (None, 0) and vb is not None else "—"
            lines.append(f"  {mid:28} {fmt(va):>14} {fmt(vb):>14} {ratio:>8}  {ka['metrics'][mid]['verdict']}")
        lines.append("")
    if not pairs:
        lines.append("No kernel name appears in both captures; pass --kernel to select comparable kernels, "
                     "or --compare-by rank to pair kernels by duration rank.")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--capture", action="append", required=True, help="rocprofv3 output directory (repeatable)")
    ap.add_argument("--tag", action="append", help="tag per --capture, same order")
    ap.add_argument("--kernel", help="regex on mangled or demangled kernel name")
    ap.add_argument("--arch", help="kernel-wiki arch id (mi350, mi450); default: from agent_info Gfx_Target_Version")
    ap.add_argument("--var", action="append", help="override a runtime variable, e.g. se_per_gpu=32")
    ap.add_argument("--kernel-wiki", help="kernel-wiki skill root")
    ap.add_argument("--compare-by", choices=["name", "rank"], default="name",
                    help="pair kernels across tags by identical name (default) or by duration rank (renamed variants)")
    args = ap.parse_args(argv)
    tags = args.tag or [Path(c).name for c in args.capture]
    if len(tags) != len(args.capture):
        ap.error("give one --tag per --capture")
    wiki = kernel_wiki_root(args.kernel_wiki)
    overrides = parse_vars(args.var)
    out_dir = Path(args.run_dir) / "analysis"
    out_dir.mkdir(parents=True, exist_ok=True)
    results = {}
    for cap_path, tag in zip(args.capture, tags):
        cap = load_capture(cap_path)
        agent = cap.gpu_agent()
        gfx = gfx_from_version(agent.get("Gfx_Target_Version")) if agent else None
        data = load_arch_data(wiki, gfx=gfx, arch=args.arch)
        if data is None:
            arch_note = (f"arch: gfx={gfx or 'unknown'} — no kernel-wiki bottleneck data for it; metrics NOT computed "
                         "(pass --arch to choose explicitly; never borrow another generation's formulas).")
        else:
            arch_note = f"arch: {data['arch']}/{data['gfx']} (detected gfx={gfx or 'unknown'}); formulas from kernel-wiki {data['_file']}"
        kernels = analyze_capture(cap, data, args.kernel, overrides)
        results[tag] = kernels
        (out_dir / f"summary_{tag}.txt").write_text(render_summary(tag, cap.root, arch_note, kernels), encoding="utf-8")
        (out_dir / f"metrics_{tag}.json").write_text(json.dumps({"tag": tag, "capture": str(cap.root), "arch_note": arch_note,
                                                                 "files": cap.files, "warnings": cap.warnings, "kernels": kernels},
                                                                indent=1, default=str), encoding="utf-8")
        if data is not None:
            (out_dir / f"bottlenecks_{tag}.md").write_text(render_bottlenecks(tag, data, kernels), encoding="utf-8")
        print(f"[{tag}] {len(kernels)} kernel(s), {sum(k['dispatches'] for k in kernels.values())} dispatch row(s); {arch_note}")
        for w in cap.warnings[:10]:
            print(f"[{tag}] warning: {w}")
    first = tags[0]
    for other in tags[1:]:
        (out_dir / f"compare_{first}_vs_{other}.txt").write_text(render_compare(first, results[first], other, results[other], args.compare_by), encoding="utf-8")
    print(f"wrote {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
