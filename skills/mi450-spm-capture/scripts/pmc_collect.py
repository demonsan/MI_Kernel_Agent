#!/usr/bin/env python3
"""pmc_collect.py — exact per-dispatch PMC collection (the companion to SPM).

Why this exists: on gfx1250 the SPM path can be unusable (VMP unarmed, or the GPU stuck in the
SPM zero-state) while `--pmc` dispatch counting still works. PMC also gives *exact* per-launch
numbers (identical counters, no sampling), which is what you want for ratios such as latency
(LEVEL/REQ) or bytes (REQ x 32B).

Hardware limits: only a few counters fit in one pass. This tool groups adaptively:
start with N counters, split the group in half whenever the toolchain refuses it.

Usage
  pmc_collect.py --app "./app --iters 1" [--counters all|raw|safe|FILE|C1,C2]
                 [--workdir DIR] [--group 4] [--launch-mark opus] [--out DIR]
"""
import argparse
import csv
import glob
import os
import shlex
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.dirname(HERE)
COUNTERS = os.path.join(HOME, "counters")


def read_list(path):
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.split("#")[0].strip()
            if line:
                out.append(line)
    return out


def counter_list(spec):
    presets = {
        "all": os.path.join(COUNTERS, "spm_supported_208.txt"),
        "raw": os.path.join(COUNTERS, "raw_catalogue_290.txt"),
        "safe": os.path.join(COUNTERS, "spm_supported_162_no_aigc.txt"),
    }
    if spec in presets:
        return read_list(presets[spec])
    if os.path.isfile(spec):
        return read_list(spec)
    return [c.strip() for c in spec.split(",") if c.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--app", required=True)
    ap.add_argument("--counters", default="raw")
    ap.add_argument("--workdir", default=os.environ.get("SPD_WORK", os.path.expanduser("~/spm-capture-work")))
    ap.add_argument("--group", type=int, default=4, help="counters per pass (split on refusal)")
    ap.add_argument("--launch-mark", default="", help="substring of the kernel name to keep")
    ap.add_argument("--timeout", type=int, default=240)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()

    names = counter_list(a.counters)
    if a.limit:
        names = names[: a.limit]
    out = os.path.join(a.workdir, "pmc")
    os.makedirs(out, exist_ok=True)
    for f in glob.glob(os.path.join(out, "*")):
        os.remove(f)
    app = shlex.split(a.app)
    env = dict(os.environ)
    ok, failed = [], []

    def run(tag, group):
        cmd = (["rocprofv3", "--pmc"] + group + ["--output-format", "csv",
               "-o", os.path.join(out, tag), "--"] + app)
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=a.timeout)
            return p.returncode
        except subprocess.TimeoutExpired:
            return 124

    def collect(tag, group):
        rc = run(tag, group)
        if rc == 0:
            ok.append(tag)
            print("  OK   %-8s n=%d" % (tag, len(group)), flush=True)
            return
        if len(group) == 1:
            failed.append(group[0])
            print("  FAIL %-8s %s" % (tag, group[0]), flush=True)
            return
        h = (len(group) + 1) // 2
        print("  split %-7s n=%d" % (tag, len(group)), flush=True)
        collect(tag + "a", group[:h])
        collect(tag + "b", group[h:])

    print("counters=%d  group=%d  app=%s" % (len(names), a.group, " ".join(app)))
    for i in range(0, len(names), a.group):
        collect("g%03d" % i, names[i:i + a.group])

    agg = {}
    for tag in ok:
        f = os.path.join(out, tag + "_counter_collection.csv")
        if not os.path.exists(f):
            continue
        with open(f) as fh:
            for row in csv.DictReader(fh):
                if a.launch_mark and a.launch_mark not in row.get("Kernel_Name", ""):
                    continue
                c = row.get("Counter_Name")
                try:
                    v = float(row.get("Counter_Value", 0) or 0)
                except ValueError:
                    continue
                agg[c] = max(agg.get(c, 0.0), v)
    csv_path = os.path.join(a.workdir, "pmc_values.csv")
    with open(csv_path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["counter", "pmc_value"])
        for c in sorted(agg):
            w.writerow([c, int(agg[c])])
    print("\ncollected=%d nonzero=%d failed=%d" %
          (len(agg), sum(1 for v in agg.values() if v), len(failed)))
    print("wrote", csv_path)
    if failed:
        print("refused:", ", ".join(failed[:20]))


if __name__ == "__main__":
    main()
