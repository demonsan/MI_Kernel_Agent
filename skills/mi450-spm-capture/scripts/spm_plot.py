#!/usr/bin/env python3
"""spm_plot.py — interval line charts for SPM series / derived metrics.

Input is either
  * the CSV produced by spm_derive.py (columns: sample_id,value,unit,metric), or
  * a spm_collect.py workdir, in which case every counter that has data is plotted.

Usage
  spm_plot.py --csv lat.csv --out chart.png --title "..."
  spm_plot.py --dir WORKDIR --out chart.png [--counters A,B,C] [--interval 300]
"""
import argparse
import glob
import os
import sqlite3
import statistics
import sys

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
except Exception:
    print("matplotlib is required:  python3 -m pip install matplotlib", file=sys.stderr)
    raise


def read_csv(path):
    import csv
    xs, ys = [], []
    unit, metric = "", ""
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            try:
                xs.append(int(r["sample_id"]))
                ys.append(float(r["value"]))
            except (KeyError, ValueError):
                continue
            unit = r.get("unit", unit)
            metric = r.get("metric", metric)
    return xs, ys, unit, metric


def read_run(run_dir, wanted=None):
    """{counter: {sample: reduced value}}"""
    out = {}
    for db in glob.glob(os.path.join(run_dir, "*_results.db")):
        try:
            con = sqlite3.connect(db)
            cur = con.cursor()
            t = [r[0] for r in cur.execute("select name from sqlite_master where type='table'")]
            ev = [x for x in t if x.startswith("rocpd_pmc_event")]
            info = [x for x in t if "info_pmc" in x]
            if not ev or not info:
                con.close()
                continue
            names = {r[0]: r[1] for r in cur.execute("select id,name from %s" % info[0])}
            for pid, sid, val in cur.execute("select pmc_id, sample_id, value from %s" % ev[0]):
                nm = names.get(pid)
                if not nm or nm.startswith("KFD_"):
                    continue
                if wanted and nm not in wanted:
                    continue
                d = out.setdefault(nm, {})
                d[sid] = d.get(sid, 0.0) + float(val)
            con.close()
        except Exception:
            continue
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv")
    ap.add_argument("--dir", help="spm_collect workdir")
    ap.add_argument("--counters", help="comma list (when --dir)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", default="SPM per-interval series")
    ap.add_argument("--interval", type=float, default=300.0, help="cycles per sample (x-axis note)")
    ap.add_argument("--clip-percentile", type=float, default=99.0)
    a = ap.parse_args()

    fig, ax = plt.subplots(figsize=(14, 6.5))
    if a.csv:
        xs, ys, unit, metric = read_csv(a.csv)
        if not xs:
            raise SystemExit("no rows in %s" % a.csv)
        ax.plot(xs, ys, lw=1.3, label="%s [%s]" % (metric or "value", unit or "?"))
        if len(ys) > 4:
            ax.axhline(statistics.median(ys), ls=":", lw=1.1,
                       label="median %.3f" % statistics.median(ys))
            hi = sorted(ys)[int(a.clip_percentile / 100.0 * (len(ys) - 1))] * 1.3
            if hi > 0:
                ax.set_ylim(0 if min(ys) >= 0 else None, hi)
        ax.set_xlabel("SPM sample index (1 sample = %g cycles)" % a.interval)
        ax.set_ylabel(unit or "value")
    else:
        if not a.dir:
            raise SystemExit("give --csv or --dir")
        run_dir = os.path.join(a.dir, "runs")
        if not os.path.isdir(run_dir):
            run_dir = a.dir
        wanted = set(c.strip() for c in a.counters.split(",")) if a.counters else None
        data = read_run(run_dir, wanted)
        if not data:
            raise SystemExit("no counters with data in %s" % run_dir)
        unit = ""
        for nm in sorted(data, key=lambda k: -max(data[k].values()))[:6]:
            xs = sorted(data[nm])
            ys = [data[nm][x] for x in xs]
            mx = max(ys) or 1.0
            ax.plot(xs, [y / mx for y in ys], lw=1.1, label="%s (norm, max=%.3g)" % (nm, mx))
        ax.set_xlabel("SPM sample index (1 sample = %g cycles)" % a.interval)
        ax.set_ylabel("normalised value")
    ax.set_title(a.title, fontsize=11)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, loc="best")
    plt.tight_layout()
    fig.savefig(a.out, dpi=130)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
