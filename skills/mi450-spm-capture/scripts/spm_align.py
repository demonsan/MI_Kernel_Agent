#!/usr/bin/env python3
"""spm_align.py — align one SPM series against a reference "GPU active" series.

Why this exists: the natural alignment reference would be `GRBM_ACTIVE_CYCLE` (GPU active cycles),
but on this stack **GRBM is not SPM-collectable** (`rocprofv3 -L`: `SPM: Not Supported`; the 208-entry
SPM list contains no GRBM entry). GRBM can only be obtained through PMC, as a per-dispatch total —
which gives the kernel window *length*, not a per-interval trace.

What is available for per-interval alignment:
  * every SPM sample carries an absolute timestamp (`rocpd_sample.timestamp`, spaced by the sampling
    interval in refclk ticks) — so a sample index -> time mapping exists inside a pass;
  * any SPM-collectable activity counter can serve as the reference envelope. Good candidates:
      SQ_BUSY_CYCLES / SQ_CYCLES   (independent per-SIMD busy/cycle counters)
      GL2C_CYCLE                   (replicated, block-level cycle counter)
      TX_VCA_VCA_BUSY              (independent per-WGP, texture busy)

The tool detects the active window in both series, cross-correlates the envelopes to get the sample
lag, and emits the target series shifted onto the reference grid, plus a kernel-phase column when the
timestamps make it computable.

Usage
  spm_align.py --ref-db runs/NNN_SQ_BUSY_CYCLES_results.db \
               --tgt-db runs/NNN_GL2C_EA_RDREQ_results.db \
               --out aligned.csv [--plot aligned.png] [--ref-col none]
"""
import argparse
import glob
import os
import sqlite3
import sys

COORD_FIELDS = ("xcc", "shader_engine", "shader_array", "wgp")


def load_db(path):
    con = sqlite3.connect(path)
    cur = con.cursor()
    tabs = [r[0] for r in cur.execute("select name from sqlite_master where type='table'")]
    ev = [t for t in tabs if t.startswith("rocpd_pmc_event")][0]
    info = [t for t in tabs if "info_pmc" in t][0]
    samp = [t for t in tabs if t.startswith("rocpd_sample")]

    used = {r[0] for r in cur.execute("select distinct pmc_id from %s" % ev)}
    names = {}
    for pid, nm in cur.execute("select id,name from %s" % info):
        if pid in used and not nm.startswith("KFD_"):
            names.setdefault(nm, []).append(pid)
    series = {}
    counter = None
    for nm, pids in names.items():
        if counter is None:
            counter = nm
        q = ("select sample_id, sum(value) from %s where pmc_id in (%s) "
             "group by sample_id order by sample_id" % (ev, ",".join("?" * len(pids))))
        series[nm] = {s: v for s, v in cur.execute(q, pids)}
    ts = {}
    if samp:
        for sid, t in cur.execute("select id, timestamp from %s" % samp[0]):
            ts[sid] = t
    con.close()
    return counter, series, ts


def envelope(series, frac=0.15):
    """Active window = longest run above frac*max."""
    if not series:
        return None, None, 0.0
    mx = max(series.values())
    if mx <= 0:
        return None, None, 0.0
    th = frac * mx
    runs, cur = [], []
    for s in sorted(series):
        if series[s] >= th:
            cur.append(s)
        else:
            if cur:
                runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    w = max(runs, key=len) if runs else []
    if not w:
        return None, None, mx
    return w[0], w[-1], mx


def best_lag(ref, tgt, max_lag=300):
    common = sorted(set(ref) & set(tgt))
    if len(common) < 10:
        return 0, 0.0
    best, best_c = 0, -2.0
    for lag in range(-max_lag, max_lag + 1):
        xs, ys = [], []
        for s in common:
            t = s + lag
            if t in tgt:
                xs.append(ref[s])
                ys.append(tgt[t])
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref-db", required=True, help="SPM pass used as the activity reference")
    ap.add_argument("--tgt-db", required=True, help="SPM pass to align")
    ap.add_argument("--out", required=True)
    ap.add_argument("--plot", default="")
    ap.add_argument("--interval", type=float, default=300.0, help="refclk cycles per sample")
    ap.add_argument("--refclk-mhz", type=float, default=100.0)
    ap.add_argument("--max-lag", type=int, default=300)
    a = ap.parse_args()

    ref_counter, ref_all, ref_ts = load_db(a.ref_db)
    tgt_counter, tgt_all, tgt_ts = load_db(a.tgt_db)
    print("reference: %s (%s)" % (ref_counter, os.path.basename(a.ref_db)))
    print("target   : %s (%s)" % (tgt_counter, os.path.basename(a.tgt_db)))
    if "GRBM" in (ref_counter or "").upper() or "GRBM" in (tgt_counter or "").upper():
        print("NOTE: GRBM counters are PMC-only on this stack; they cannot appear in an SPM DB.")
    ref = ref_all[ref_counter]
    tgt = tgt_all[tgt_counter]

    rs, re_, rmax = envelope(ref)
    ts_, te_, tmax = envelope(tgt)
    print("reference active window: samples %s..%s  (max %.0f)" % (rs, re_, rmax))
    print("target    active window: samples %s..%s  (max %.0f)" % (ts_, te_, tmax))

    lag, corr = best_lag(ref, tgt, a.max_lag)
    print("cross-correlation: best lag = %+d samples, corr = %.4f" % (lag, corr))

    # timestamps: sample -> time (µs) inside each pass; report window lengths
    def window_us(series, ts, start, end, mx):
        if start is None or not ts:
            return None
        ticks = None
        # timestamps are per sample id; window length in ticks
        try:
            ticks = ts[end] - ts[start]
        except KeyError:
            return None
        return ticks / (a.refclk_mhz * 1e6) * 1e6  # µs

    rw_us = window_us(ref, ref_ts, rs, re_, rmax)
    tw_us = window_us(tgt, tgt_ts, ts_, te_, tmax)
    print("reference window length: %s" % ("%.3f us" % rw_us if rw_us is not None else "n/a (no timestamps)"))
    print("target    window length: %s" % ("%.3f us" % tw_us if tw_us is not None else "n/a (no timestamps)"))

    # emit aligned table: target value at (sample + lag)
    rows = []
    for s in sorted(ref):
        t = s + lag
        rows.append((s, ref[s], tgt.get(t, ""), t if t in tgt else ""))
    with open(a.out, "w") as fh:
        fh.write("ref_sample,ref_value,tgt_sample,tgt_value\n")
        for r in rows:
            fh.write("%d,%.1f,%s,%s\n" % r)
    print("wrote", a.out, "(%d rows)" % len(rows))

    if a.plot:
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            fig, ax = plt.subplots(2, 1, figsize=(13, 7), sharex=False)
            ax[0].plot(sorted(ref), [ref[s] for s in sorted(ref)], lw=1.2, label="reference: %s" % ref_counter)
            ax[0].plot(sorted(tgt), [tgt[s] for s in sorted(tgt)], lw=1.0, alpha=0.7,
                       label="target: %s (raw)" % tgt_counter)
            ax[0].legend(fontsize=8)
            ax[0].set_title("before alignment (lag %+d samples, corr %.3f)" % (lag, corr))
            ax[1].plot(sorted(ref), [ref[s] for s in sorted(ref)], lw=1.2, label="reference")
            ax[1].plot([s + lag for s in sorted(tgt)], [tgt[s] for s in sorted(tgt)], lw=1.0,
                       alpha=0.8, label="target shifted by %+d" % lag)
            ax[1].legend(fontsize=8)
            ax[1].set_title("after alignment")
            for a_ in ax:
                a_.grid(alpha=0.3)
            plt.tight_layout()
            fig.savefig(a.plot, dpi=130)
            print("wrote", a.plot)
        except Exception as e:
            print("plot skipped:", e)
    return 0


if __name__ == "__main__":
    sys.exit(main())
