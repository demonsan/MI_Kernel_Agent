#!/usr/bin/env python3
"""spm_instance_filter.py — extract per-instance / per-SIMD series from an SPM rocpd DB.

SPM cannot be told *at capture time* to sample one SIMD: a pass samples every instance of the
counter (on gfx1250 that is 288 instances for SQ counters). But the DB keeps one row per instance,
and `rocpd_info_pmc` carries the hardware coordinates, so the selection happens offline:

    xcc            0..7    (8 XCDs)
    shader_engine  0..1
    shader_array   0..1
    wgp            0..8    (workgroup processors / CUs per shader array)

    => 8 x 2 x 2 x 9 = 288 instances;  (xcc, se, sa) gives 32 SIMD groups of 9 instances each.

Counters outside the SQ family (GL2C/GL2A/TX...) have empty coordinates — their instances are L2
slices / channels, not SIMD-scoped, and the tool says so instead of inventing a mapping.

Usage
  # what instances / coordinates does this counter have?
  spm_instance_filter.py --db runs/066_SQ_CYCLES_results.db --list
  # one SIMD (sum over its 9 WGPs), all samples
  spm_instance_filter.py --db runs/066_SQ_CYCLES_results.db --simd 0,0,0 --out simd.csv
  # one exact instance
  spm_instance_filter.py --db runs/066_SQ_CYCLES_results.db --instance 0,0,1153 --out inst.csv
  # every SIMD as a column
  spm_instance_filter.py --db runs/066_SQ_CYCLES_results.db --split-simd --out per_simd.csv
"""
import argparse
import csv
import glob
import sqlite3
import sys

COORDS = ("xcc", "shader_engine", "shader_array", "wgp")


def open_db(path):
    con = sqlite3.connect(path)
    cur = con.cursor()
    tabs = [r[0] for r in cur.execute("select name from sqlite_master where type='table'")]
    ev = [t for t in tabs if t.startswith("rocpd_pmc_event")][0]
    info = [t for t in tabs if "info_pmc" in t][0]
    return con, cur, ev, info


def instances(cur, ev, info):
    used = [r[0] for r in cur.execute("select distinct pmc_id from %s" % ev)]
    if not used:
        return [], {}
    q = "select id,name,%s,block from %s where id in (%s)" % (
        ",".join(COORDS), info, ",".join("?" * len(used)))
    rows = list(cur.execute(q, used))
    meta = {}
    for r in rows:
        meta[r[0]] = dict(name=r[1], coords=tuple(r[2:6]), block=r[6])
    return used, meta


def series(cur, ev, ids):
    if not ids:
        return {}
    q = ("select sample_id, sum(value) from %s where pmc_id in (%s) "
         "group by sample_id order by sample_id" % (ev, ",".join("?" * len(ids))))
    return {s: v for s, v in cur.execute(q, ids)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True, help="*_results.db from one SPM pass")
    ap.add_argument("--list", action="store_true", help="show coordinates / instance counts")
    ap.add_argument("--simd", help="xcc,shader_engine,shader_array (sums its 9 WGPs)")
    ap.add_argument("--instance", help="xcc,shader_engine,shader_array,wgp")
    ap.add_argument("--split-simd", action="store_true", help="one output column per SIMD group")
    ap.add_argument("--out", help="output CSV")
    a = ap.parse_args()
    if not (a.list or a.simd or a.instance or a.split_simd):
        ap.error("give one of --list / --simd / --instance / --split-simd")

    con, cur, ev, info = open_db(a.db)
    used, meta = instances(cur, ev, info)
    counter = next(iter({m["name"] for m in meta.values()}), "?")
    blocks = sorted({m["block"] for m in meta.values()})
    print("db      : %s" % a.db)
    print("counter : %s (block %s)" % (counter, ",".join(blocks)))
    print("instances: %d" % len(used))

    if a.list:
        # classify instance semantics: are the per-instance values independent or replicated?
        totals = []
        for pid in used:
            s = cur.execute("select coalesce(sum(value),0) from %s where pmc_id=?" % ev,
                            (pid,)).fetchone()[0]
            totals.append(float(s))
        distinct = len({round(v, 3) for v in totals})
        zeros = sum(1 for v in totals if v == 0)
        print("  instance value totals: distinct=%d  zero-instances=%d" % (distinct, zeros))
        if len(totals) > 1 and distinct == 1:
            print("  CLASS: REPLICATED — every instance carries the same value (block-level counter "
                  "broadcast). Per-instance / per-slice breakdown is NOT available; take ONE "
                  "instance, do not sum.")
        elif len(totals) > 1 and distinct <= max(2, len(totals) // 20):
            print("  CLASS: MOSTLY REPLICATED — a handful of distinct values; treat as block-level.")
        elif len(totals) > 1:
            srt = sorted(v for v in totals if v)
            spread = (max(srt) - min(srt)) / (sum(srt) / len(srt)) if srt else 0.0
            print("  CLASS: INDEPENDENT — %d distinct values, relative spread %.3f; per-instance "
                  "analysis is meaningful." % (distinct, spread))
        for i, key in enumerate(COORDS):
            vals = sorted({m["coords"][i] for m in meta.values()})
            print("  %-14s %d distinct: %s" % (key, len(vals), vals[:12]))
        groups = {}
        for m in meta.values():
            groups.setdefault(m["coords"][:3], []).append(m["coords"])
        print("  SIMD groups (xcc,se,sa): %d, instances/group: %s"
              % (len(groups), sorted({len(v) for v in groups.values()})))
        if all(m["coords"][0] is None for m in meta.values()):
            print("  NOTE: this counter has no hardware coordinates — its instances are "
                  "L2 slices / channels, not SIMD-scoped. Per-SIMD selection is not meaningful.")
        return 0

    if a.simd:
        want = tuple(int(x) for x in a.simd.split(","))
        ids = [i for i, m in meta.items() if m["coords"][:3] == want]
        label = "simd_%s" % "_".join(map(str, want))
        print("selected: %d instances (wgp summed)" % len(ids))
        data = series(cur, ev, ids)
        with open(a.out, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["sample_id", label])
            for s, v in data.items():
                w.writerow([s, v])
        print("wrote %s (%d samples)" % (a.out, len(data)))
        return 0

    if a.instance:
        want = tuple(int(x.strip()) for x in a.instance.split(","))
        ids = [i for i, m in meta.items() if m["coords"] == want]
        if not ids:
            print("no instance with coords %s" % (want,), file=sys.stderr)
            return 1
        data = series(cur, ev, ids)
        with open(a.out, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["sample_id", "value"])
            for s, v in data.items():
                w.writerow([s, v])
        print("wrote %s (%d samples)" % (a.out, len(data)))
        return 0

    # split per SIMD group
    groups = {}
    for pid, m in meta.items():
        groups.setdefault(m["coords"][:3], []).append(pid)
    keys = sorted(groups, key=lambda k: tuple(-1 if v is None else v for v in k))
    cols = {}
    for k in keys:
        cols["simd_%s" % "_".join(str(v) for v in k)] = series(cur, ev, groups[k])
    sids = sorted({s for c in cols.values() for s in c})
    with open(a.out, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["sample_id"] + list(cols))
        for s in sids:
            w.writerow([s] + [cols[c].get(s, 0) for c in cols])
    print("wrote %s (%d samples x %d SIMD groups)" % (a.out, len(sids), len(cols)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
