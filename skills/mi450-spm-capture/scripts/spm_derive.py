#!/usr/bin/env python3
"""spm_derive.py — compute DERIVED metrics offline from SPM raw counter databases.

On MI450 the profiler exposes only raw counters through `--spm`; derived metrics exist as
expressions in the counter database (counters/derived_gfx1250.yaml).  This tool evaluates
those expressions on the raw per-sample values collected by spm_collect.py.

Supported expression forms (the ones the database actually uses):
    reduce(COUNTER, sum) / reduce(COUNTER2, sum)
    reduce(accumulate(COUNTER, HIGH_RES), sum) / reduce(COUNTER2, sum)
    reduce(COUNTER, max) / reduce(COUNTER2, max)
COUNTER names are the spec names (e.g. GL2C_PERF_SEL_EA_RDREQ); the toolchain names used by
rocprofv3 drop the `_PERF_SEL_` token, and that mapping is applied automatically.

Examples
  # vendor latency metric, per interval, from raw SPM DBs
  spm_derive.py --dir RUNS_DIR --metric GL2C_EARdLatency --interval 300 --out lat.csv

  # explicit pair (level counter / request counter)
  spm_derive.py --dir RUNS_DIR --pair GL2C_EA_RDREQ_LEVEL GL2C_EA_RDREQ --interval 300

Output: CSV (sample_id,value,unit) + a short statistics block.
"""
import argparse
import csv
import glob
import os
import re
import sqlite3
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.dirname(HERE)
DERIVED = os.path.join(HOME, "counters", "derived_gfx1250.yaml")


# ------------------------------------------------------------------ DB access
def load_series(db_paths):
    """{counter_name: {sample_id: {pmc_id: value}}}"""
    out = {}
    for db in db_paths:
        try:
            con = sqlite3.connect(db)
            cur = con.cursor()
            t = [r[0] for r in cur.execute("select name from sqlite_master where type='table'")]
            ev = [x for x in t if x.startswith("rocpd_pmc_event")]
            info = [x for x in t if "info_pmc" in x]
            if not ev or not info:
                con.close()
                continue
            ev, info = ev[0], info[0]
            names = {r[0]: r[1] for r in cur.execute("select id,name from %s" % info)}
            for pid, sid, val in cur.execute(
                    "select pmc_id, sample_id, value from %s" % ev):
                nm = names.get(pid)
                if not nm or nm.startswith("KFD_"):
                    continue
                out.setdefault(nm, {}).setdefault(sid, {})[pid] = float(val)
            con.close()
        except Exception:
            continue
    return out


def device_reduce(per_sample, how):
    """{sample: {pmc_id: v}} -> {sample: reduced value} (sum or max over instances)."""
    red = {}
    for sid, inst in per_sample.items():
        vals = list(inst.values())
        if not vals:
            continue
        red[sid] = sum(vals) if how == "sum" else max(vals)
    return red


def toolchain_name(spec):
    return spec.replace("PERF_SEL_", "")


# ------------------------------------------------------------------ expressions
TOKEN = re.compile(r"reduce\(\s*(?:accumulate\(\s*)?([A-Za-z0-9_]+)\s*(?:,\s*HIGH_RES\s*)?\)?"
                   r"\s*,\s*(sum|max)\s*\)")


def load_derived(path=DERIVED):
    d = {}
    if not os.path.isfile(path):
        return d
    for line in open(path, encoding="utf-8"):
        line = line.split("#")[0].strip()
        if not line or ":" not in line:
            continue
        name, expr = line.split(":", 1)
        d[name.strip()] = expr.strip()
    return d


def resolve_counter(series, spec_or_name):
    """Find a collected counter by spec name or toolchain name."""
    for cand in (spec_or_name, toolchain_name(spec_or_name)):
        if cand in series:
            return cand
    for k in series:
        if k.upper() == toolchain_name(spec_or_name).upper():
            return k
    return None


def evaluate(expr, series):
    """Evaluate a simple reduce()/reduce() expression. Returns {sample: value}."""
    parts = TOKEN.findall(expr)
    if len(parts) < 2:
        raise SystemExit("unsupported expression (need two reduce() terms): %s" % expr)
    (num_spec, num_how), (den_spec, den_how) = parts[0], parts[1]
    num_nm, den_nm = resolve_counter(series, num_spec), resolve_counter(series, den_spec)
    if not num_nm or not den_nm:
        raise SystemExit("counters not found in the data: %s / %s (have: %s)"
                         % (num_spec, den_spec, ", ".join(sorted(series)[:8]) + " ..."))
    num = device_reduce(series[num_nm], num_how)
    den = device_reduce(series[den_nm], den_how)
    out = {}
    for sid in sorted(set(num) & set(den)):
        if den[sid]:
            out[sid] = num[sid] / den[sid]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="spm_collect.py workdir (contains runs/)")
    ap.add_argument("--metric", help="derived metric name from counters/derived_gfx1250.yaml")
    ap.add_argument("--pair", nargs=2, metavar=("LEVEL", "REQ"), help="explicit level/request pair")
    ap.add_argument("--interval", type=float, default=300.0,
                    help="SPM sample interval in cycles (needed for latency in cycles)")
    ap.add_argument("--unit", default="cycles", choices=["cycles", "ns"])
    ap.add_argument("--ghz", type=float, default=2.4, help="engine clock for ns conversion")
    ap.add_argument("--accumulate-interval", action="store_true",
                    help="multiply the ratio by --interval (SPM samples are instantaneous levels)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    dbs = sorted(glob.glob(os.path.join(a.dir, "runs", "*_results.db"))) or \
        sorted(glob.glob(os.path.join(a.dir, "*_results.db")))
    if not dbs:
        raise SystemExit("no *_results.db under %s (run spm_collect.py first)" % a.dir)
    print("dbs: %d" % len(dbs))
    series = load_series(dbs)
    print("counters with data: %d" % len(series))

    if a.metric:
        dv = load_derived()
        if a.metric not in dv:
            raise SystemExit("metric %r not in %s (%d metrics)" % (a.metric, DERIVED, len(dv)))
        expr = dv[a.metric]
        print("expr :", expr)
        vals = evaluate(expr, series)
        legend = a.metric
    elif a.pair:
        lvl = resolve_counter(series, a.pair[0])
        req = resolve_counter(series, a.pair[1])
        if not lvl or not req:
            raise SystemExit("pair not found: %s / %s" % (a.pair[0], a.pair[1]))
        l = device_reduce(series[lvl], "sum")
        r = device_reduce(series[req], "sum")
        vals = {s: l[s] / r[s] for s in sorted(set(l) & set(r)) if r[s]}
        legend = "%s / %s" % (lvl, req)
    else:
        raise SystemExit("give --metric or --pair")

    if a.accumulate_interval:
        vals = {s: v * a.interval for s, v in vals.items()}
    if a.unit == "ns":
        vals = {s: v / a.ghz for s, v in vals.items()}

    sids = sorted(vals)
    arr = [vals[s] for s in sids]
    with open(a.out, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["sample_id", "value", "unit", "metric"])
        for s in sids:
            w.writerow([s, round(vals[s], 6), a.unit, legend])
    if arr:
        print("\nmetric %s (%s)" % (legend, a.unit))
        print("  intervals=%d  min=%.3f  p10=%.3f  median=%.3f  mean=%.3f  p90=%.3f  max=%.3f"
              % (len(arr), min(arr), sorted(arr)[int(0.1 * len(arr))],
                 statistics.median(arr), statistics.fmean(arr),
                 sorted(arr)[int(0.9 * len(arr))], max(arr)))
        print("  aggregate sum(numerator)/sum(denominator) equivalent = %.3f" % statistics.fmean(arr))
    print("\nwrote", a.out)


if __name__ == "__main__":
    main()
