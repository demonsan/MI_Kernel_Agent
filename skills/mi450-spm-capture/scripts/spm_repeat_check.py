#!/usr/bin/env python3
"""spm_repeat_check.py — measure whether a profiling pass is reproducible.

The question this answers: "if I replay the same launch and profile it again, do I get the same
numbers in the same places?"  There are three different things that can differ, and they need
different verdicts:

  * INPUT / DISPATCH state  — must be identical; it is the application's contract (fixed pointers,
    inputs generated once, fixed launch config). The skill can only verify it, not create it.
  * AGGREGATE counter value — deterministic counters reproduce bit-exactly; cycle/stall counters
    vary by ~1-2 % on a shared GPU.
  * SAMPLE WINDOW / phase   — SPM sampling is free-running: the position of the kernel inside the
    sampled series drifts between passes even for an identical launch. This tool measures that
    drift (lag between activity windows) so per-interval comparisons can be judged instead of
    silently assumed aligned.

Usage
  spm_repeat_check.py --app "./app --iters 1" --counter GL2C_EA_RDREQ --runs 3
  spm_repeat_check.py --app "./app --iters 1" --mode pmc --counters SQ_WAVES,SQ_ITEMS,GRBM_COUNT
"""
import argparse
import csv
import glob
import os
import shlex
import sqlite3
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.dirname(HERE)


# ------------------------------------------------------------------ collection
def run_spm(counter, app, outdir, tag, interval, unit, timeout):
    cmd = ["rocprofv3", "--spm-beta-enabled", "--spm", counter,
           "--spm-sample-interval", str(interval),
           "--spm-sample-interval-unit", unit,
           "--output-format", "rocpd", "-o", os.path.join(outdir, tag), "--"] + app
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                           env=dict(os.environ, ROCPROFILER_SPM_BETA_ENABLED="ON"))
        return p.returncode
    except subprocess.TimeoutExpired:
        return 124


def run_pmc(counters, app, outdir, tag, timeout):
    cmd = ["rocprofv3", "--pmc"] + counters + \
          ["--output-format", "csv", "-o", os.path.join(outdir, tag), "--"] + app
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode
    except subprocess.TimeoutExpired:
        return 124


def spm_series(db):
    """{sample_id: device-wide sum over instances}"""
    con = sqlite3.connect(db)
    cur = con.cursor()
    t = [r[0] for r in cur.execute("select name from sqlite_master where type='table'")]
    ev = [x for x in t if x.startswith("rocpd_pmc_event")][0]
    out = {}
    for sid, val in cur.execute("select sample_id, value from %s" % ev):
        out[sid] = out.get(sid, 0.0) + float(val)
    con.close()
    return dict(sorted(out.items()))


def pmc_values(outdir, tag):
    f = os.path.join(outdir, tag + "_counter_collection.csv")
    out = {}
    if not os.path.exists(f):
        return out
    with open(f) as fh:
        for row in csv.DictReader(fh):
            c = row.get("Counter_Name")
            try:
                v = float(row.get("Counter_Value", 0) or 0)
            except ValueError:
                continue
            out[c] = max(out.get(c, 0.0), v)
    return out


# ------------------------------------------------------------------ comparison
def window(series):
    nz = [s for s, v in series.items() if v]
    return (min(nz), max(nz)) if nz else (None, None)


def best_lag(a, b, max_lag=200):
    """Lag (in samples) that best aligns the two series inside their overlap."""
    ka, kb = set(a), set(b)
    common = sorted(ka & kb)
    if not common:
        return 0, 0.0
    best, best_c = 0, -2.0
    for lag in range(-max_lag, max_lag + 1):
        xs, ys = [], []
        for s in common:
            t = s + lag
            if t in b:
                xs.append(a[s])
                ys.append(b[t])
        if len(xs) < 10:
            continue
        mx = sum(xs) / len(xs)
        my = sum(ys) / len(ys)
        num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
        da = sum((x - mx) ** 2 for x in xs) ** 0.5
        db = sum((y - my) ** 2 for y in ys) ** 0.5
        c = num / (da * db) if da and db else 0.0
        if c > best_c:
            best, best_c = lag, c
    return best, best_c


def rel_diff(a, b):
    if a == b:
        return 0.0
    d = max(abs(a), abs(b))
    return abs(a - b) / d if d else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--app", required=True)
    ap.add_argument("--counter", default="GL2C_EA_RDREQ", help="SPM counter (single, per pass)")
    ap.add_argument("--mode", choices=["spm", "pmc"], default="spm")
    ap.add_argument("--counters", default="SQ_WAVES,SQ_ITEMS,GL2C_EA_RDREQ",
                    help="PMC counter list (--mode pmc)")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--interval", type=int, default=300)
    ap.add_argument("--unit", default="refclk_cycles")
    ap.add_argument("--timeout", type=int, default=120)
    ap.add_argument("--workdir", default=os.environ.get("SPD_WORK", os.path.expanduser("~/spm-capture-work")))
    a = ap.parse_args()

    app = shlex.split(a.app)
    outdir = os.path.join(a.workdir, "repeat")
    os.makedirs(outdir, exist_ok=True)
    for f in glob.glob(os.path.join(outdir, "*")):
        os.remove(f)

    print("mode=%s runs=%d counter=%s app=%s" %
          (a.mode, a.runs, a.counter if a.mode == "spm" else a.counters, " ".join(app)))
    results = []
    for i in range(a.runs):
        tag = "run%02d" % i
        if a.mode == "spm":
            rc = run_spm(a.counter, app, outdir, tag, a.interval, a.unit, a.timeout)
            db = os.path.join(outdir, tag + "_results.db")
            data = spm_series(db) if os.path.exists(db) else {}
        else:
            rc = run_pmc([c.strip() for c in a.counters.split(",")], app, outdir, tag, a.timeout)
            data = pmc_values(outdir, tag)
        results.append((tag, rc, data))
        print("  %s rc=%s values=%d" % (tag, rc, len(data)), flush=True)

    # ---------------------------------------------------------------- report
    lines = ["# Reproducibility check", "",
             "- mode: `%s`" % a.mode,
             "- counter(s): `%s`" % (a.counter if a.mode == "spm" else a.counters),
             "- runs: %d, app: `%s`" % (a.runs, " ".join(app)), ""]

    if a.mode == "spm":
        lines += ["| run | samples | nonzero | sum | window |", "|---|---|---|---|---|"]
        series = {}
        for tag, rc, data in results:
            s = sum(data.values()) if data else 0.0
            w = window(data)
            nz = sum(1 for v in data.values() if v)
            lines.append("| %s | %d | %d | %.0f | %s |" % (tag, len(data), nz, s, w))
            series[tag] = (rc, data)
        lines.append("")

        vals = [(t, d) for t, (rc, d) in series.items() if d and sum(d.values()) > 0]
        if len(vals) < 2:
            zero = any(d and not sum(d.values()) for _, (_, d) in series.items())
            verdict = "ZERO-STATE (all samples 0)" if zero else "NO DATA"
            lines += ["**verdict: %s**" % verdict, ""]
            if zero:
                lines.append("The GPU is in the documented SPM zero-state; see docs/RECOVERY.md.")
        else:
            base_t, base = vals[0]
            rows = []
            identical = True
            for t, d in vals[1:]:
                sa, sb = sum(base.values()), sum(d.values())
                lag, corr = best_lag(base, d)
                wa, wb = window(base), window(d)
                same_window = wa == wb
                agg = rel_diff(sa, sb)
                rows.append((base_t, t, sa, sb, agg, lag, corr, wa, wb))
                if agg != 0 or lag != 0 or not same_window:
                    identical = False
            lines += ["| pair | sum_a | sum_b | agg rel diff | best lag | corr | window_a | window_b |",
                      "|---|---|---|---|---|---|---|---|"]
            for r in rows:
                lines.append("| %s vs %s | %.0f | %.0f | %.3g | %+d | %.4f | %s | %s |" % r)
            lines.append("")
            if identical:
                verdict = "BIT-IDENTICAL (aggregate and window agree exactly)"
            elif all(r[4] < 1e-4 and r[5] != 0 for r in rows):
                verdict = ("WINDOW-SHIFTED (aggregate identical, sample phase moves by %s samples) "
                           "-> compare aggregates; for per-interval shape align by burst/lag"
                           % sorted({r[5] for r in rows}))
            elif all(r[4] < 0.02 for r in rows):
                verdict = "AGGREGATE-STABLE (<2%% spread) -> aggregate comparisons OK, per-sample noisy"
            else:
                verdict = "UNSTABLE (>2%% aggregate spread) -> do not compare; check app determinism/lock"
            lines += ["**verdict: %s**" % verdict, ""]
    else:
        names = sorted({c for _, _, d in results for c in d})
        header = ["| counter | %s | spread | class |" % " | ".join(t for t, _, _ in results),
                  "|---|" + "---|" * (a.runs + 2)]
        lines += header
        counts = {"deterministic": 0, "quantized": 0, "stable": 0, "noisy": 0}
        noisy = []
        for c in names:
            vs = [d.get(c, 0.0) for _, _, d in results]
            spread = rel_diff(max(vs), min(vs))
            if spread == 0:
                cls, key = "deterministic", "deterministic"
            elif spread <= 1e-3:
                cls, key = "quantized (<1e-3)", "quantized"
            elif spread <= 0.02:
                cls, key = "stable (<2%)", "stable"
            else:
                cls, key = "noisy (>=2%)", "noisy"
                noisy.append((c, spread))
            counts[key] += 1
            lines.append("| %s | %s | %.3g | %s |" %
                         (c, " | ".join("%.0f" % v for v in vs), spread, cls))
        lines.append("")
        det, qua, sta, noi = (counts["deterministic"], counts["quantized"],
                              counts["stable"], counts["noisy"])
        if noi == 0:
            verdict = "ALL REPRODUCIBLE (%d exact, %d quantized, %d stable)" % (det, qua, sta)
        else:
            verdict = ("MIXED: %d exact, %d quantized, %d stable, %d noisy (%s). "
                       "Cycle/stall counters are expected to vary; compare them as medians over "
                       "repeats, not as exact values."
                       % (det, qua, sta, noi,
                          ", ".join("%s %.3g" % (c, s) for c, s in noisy)))
        lines += ["**verdict: %s**" % verdict, "",
                  "Note: counters like `GRBM_*`, `*_CYCLE`, `*_BUSY` measure time, so they move "
                  "with clocks and with other tenants on a shared GPU. Use `gpu-lock` and compare "
                  "medians; do not require bit-equality from them.", ""]

    md = os.path.join(a.workdir, "repeat_check.md")
    with open(md, "w") as fh:
        fh.write("\n".join(lines))
    print("\n".join(lines))
    print("\nwrote", md)


if __name__ == "__main__":
    main()
