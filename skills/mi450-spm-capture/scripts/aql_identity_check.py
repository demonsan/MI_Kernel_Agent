#!/usr/bin/env python3
"""aql_identity_check.py — verify that repeated replays hand the CP the same AQL packet input.

What is checkable from outside the driver, per dispatch:
  * kernel code identity      — code-object hash (--co) and the kernel symbol metadata
                                (kernarg segment size, group/private segment size, sgpr/vgpr count)
  * launch geometry           — grid and workgroup dimensions, LDS block size, dispatch count/order
  * kernel name sequence      — the exact sequence of dispatches (excluding noise kernels on request)

What is NOT exposed by rocprofv3 for AQL packets:
  * the kerarg *values* (rocpd_arg stays empty; there is no --kernel-args option).
    => argument-content identity must be proven by the application itself (e.g. a `--verify`
       mode, an output checksum, or a fixed input file). This tool states that explicitly instead
       of pretending the values were compared.

Usage
  aql_identity_check.py --app "./app --iters 1" [--runs 2] [--kernel-regex opus_gemm]
                        [--co /path/kernel.co] [--workdir DIR]

Verdict: AQL-SIGNATURE IDENTICAL | DIFFER (with the differing field) | UNKNOWN (no dispatches)
"""
import argparse
import csv
import glob
import hashlib
import os
import shlex
import subprocess
import sys


def run_trace(app, outdir, tag, timeout):
    os.makedirs(outdir, exist_ok=True)
    out = os.path.join(outdir, tag)
    cmd = ["rocprofv3", "--kernel-trace", "--output-format", "csv", "-o", out, "--"] + app
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return 124, None
    f = out + "_kernel_trace.csv"
    return p.returncode, (f if os.path.exists(f) else None)


def signature(csv_path, kernel_regex):
    rows = []
    with open(csv_path, newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("Kind") != "KERNEL_DISPATCH":
                continue
            name = r.get("Kernel_Name", "")
            if kernel_regex and kernel_regex not in name:
                continue
            rows.append({
                "kernel": name,
                "grid": (r.get("Grid_Size_X"), r.get("Grid_Size_Y"), r.get("Grid_Size_Z")),
                "block": (r.get("Workgroup_Size_X"), r.get("Workgroup_Size_Y"),
                          r.get("Workgroup_Size_Z")),
                "lds": r.get("LDS_Block_Size"),
                "vgpr": r.get("VGPR_Count"),
                "sgpr": r.get("SGPR_Count"),
            })
    return rows


def co_hash(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--app", required=True)
    ap.add_argument("--runs", type=int, default=2)
    ap.add_argument("--kernel-regex", default="", help="only compare dispatches matching this substring")
    ap.add_argument("--co", default="", help="kernel code object, hashed for code identity")
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("--workdir", default=os.environ.get("SPD_WORK",
                                                        os.path.expanduser("~/spm-capture-work")))
    a = ap.parse_args()

    app = shlex.split(a.app)
    outdir = os.path.join(a.workdir, "aql")
    for f in glob.glob(os.path.join(outdir, "*")):
        os.remove(f)

    print("app   :", " ".join(app))
    print("filter:", a.kernel_regex or "<all dispatches>")
    if a.co:
        if not os.path.exists(a.co):
            raise SystemExit("code object not found: %s" % a.co)
        print("co    : %s sha256=%s" % (a.co, co_hash(a.co)[:16] + "…"))
    else:
        print("co    : <not given> — kernel code identity unverified (pass --co)")

    sigs = []
    for i in range(a.runs):
        tag = "run%02d" % i
        rc, f = run_trace(app, outdir, tag, a.timeout)
        rows = signature(f, a.kernel_regex) if f else []
        sigs.append(rows)
        print("  %s rc=%s matching_dispatches=%d" % (tag, rc, len(rows)), flush=True)

    lines = ["# AQL packet input identity", "",
             "- app: `%s`" % " ".join(app),
             "- filter: `%s`" % (a.kernel_regex or "<all>"),
             "- runs: %d" % a.runs,
             "- code object: `%s`" % (("%s sha256=%s" % (a.co, co_hash(a.co))) if a.co
                                      else "<not given — unverified>"),
             ""]

    if not any(sigs):
        lines += ["**verdict: UNKNOWN — no matching dispatches were traced.**", ""]
        print("\n".join(lines))
        return 1

    base = sigs[0]
    lines += ["| # | kernel | grid | block | lds | vgpr | sgpr |", "|---|---|---|---|---|---|---|"]
    for r in base:
        lines.append("| | %s | %s | %s | %s | %s | %s |" %
                     (r["kernel"], r["grid"], r["block"], r["lds"], r["vgpr"], r["sgpr"]))
    lines.append("")

    diffs = []
    for i, s in enumerate(sigs[1:], 1):
        if len(s) != len(base):
            diffs.append("run%02d: dispatch count %d != %d" % (i, len(s), len(base)))
            continue
        for j, (x, y) in enumerate(zip(base, s)):
            for k in ("kernel", "grid", "block", "lds", "vgpr", "sgpr"):
                if x[k] != y[k]:
                    diffs.append("run%02d dispatch %d field %s: %r != %r" % (i, j, k, x[k], y[k]))

    if diffs:
        lines += ["**verdict: DIFFER**", ""] + ["- " + d for d in diffs] + [""]
        rc = 1
    else:
        lines += ["**verdict: AQL-SIGNATURE IDENTICAL** across %d runs "
                  "(%d matching dispatches each: same kernel, same grid/block, same LDS/VGPR/SGPR)."
                  % (a.runs, len(base)), "",
                  "Units: rocprofv3 reports grid sizes in **work-items** and block sizes in "
                  "work-items per workgroup (e.g. grid (2048,16,1) x block (128,1,1) = 32768 threads).", ""]
        rc = 0

    lines += [
        "Note: the kerarg **values** are not exposed by rocprofv3 (the `rocpd_arg` table stays "
        "empty). Argument-content identity must come from the application: a `--verify` mode, a "
        "printed output checksum, or fixed input files. This tool verifies kernel identity plus "
        "launch geometry, and says so rather than implying it compared the args.", ""]

    md = os.path.join(a.workdir, "aql_identity.md")
    with open(md, "w") as fh:
        fh.write("\n".join(lines))
    print("\n".join(lines))
    print("\nwrote", md)
    return rc


if __name__ == "__main__":
    sys.exit(main())

