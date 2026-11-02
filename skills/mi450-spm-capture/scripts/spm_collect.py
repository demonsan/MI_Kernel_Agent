#!/usr/bin/env python3
"""spm_collect.py — collect SPM counters with ONE counter per pass (the safe pattern on MI450).

Why one counter per pass:
  * multi-counter `--spm A B` passes silently write all-zero values on the gfx1250 stack we tested
  * one counter per pass also bounds the damage of a hanging session (per-pass timeout)

Features
  * counter sets: a file (one name per line) or one of the bundled presets
  * resumable: existing DBs with data are skipped
  * hard per-pass timeout, output size cap, zero-streak abort (detects the GPU SPM zero-state)
  * writes runs/<nnn_counter>/{*.db,*.log} + status.txt + spm_values.csv

Usage
  spm_collect.py --app "./app --iters 1" [--counters FILE|all|safe|aigc|C1,C2]
                 [--workdir DIR] [--interval 300] [--unit refclk_cycles]
                 [--timeout 60] [--limit N] [--resume] [--zero-abort 4] [--dry-run]
"""
import argparse
import glob
import os
import re
import shlex
import sqlite3
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.dirname(HERE)
COUNTERS = os.path.join(HOME, "counters")

PRESETS = {
    "all": os.path.join(COUNTERS, "spm_supported_208.txt"),
    "safe": os.path.join(COUNTERS, "spm_supported_162_no_aigc.txt"),
    "raw": os.path.join(COUNTERS, "raw_catalogue_290.txt"),
}


COUNTER_RE = re.compile(r"^[A-Z][A-Z0-9_]{2,}$")


def _validate(token, origin):
    """A counter name must be a single identifier. Reject anything that could smuggle a second
    counter into one --spm argument (whitespace, commas, shell metacharacters)."""
    if not COUNTER_RE.match(token):
        raise SystemExit(
            "invalid counter name %r from %s: expected a single token like SQ_WAVES "
            "(commas/spaces separate counters and are split before reaching rocprofv3)" % (token, origin))
    return token


def counters_from_file(path):
    """One counter per line; commas/whitespace are split, '#' starts a comment, tokens are validated."""
    out = []
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            line = line.split("#")[0].strip()
            if not line:
                continue
            for tok in re.split(r"[,\s]+", line):
                if tok:
                    out.append(_validate(tok, "%s:%d" % (os.path.basename(path), n)))
    return out


def counter_list(spec):
    if spec in PRESETS:
        return counters_from_file(PRESETS[spec])
    if spec == "aigc":
        return [c for c in counters_from_file(PRESETS["all"]) if c.startswith(("GL2C_", "GL2A_"))]
    if os.path.isfile(spec):
        return counters_from_file(spec)
    toks = [t for t in re.split(r"[,\s]+", spec) if t]
    return [_validate(t, "--counters") for t in toks]


def db_stats(db):
    """(rows, nonzero, max) for one rocpd DB."""
    try:
        con = sqlite3.connect(db)
        cur = con.cursor()
        t = [r[0] for r in cur.execute("select name from sqlite_master where type='table'")]
        ev = [x for x in t if x.startswith("rocpd_pmc_event")]
        info = [x for x in t if "info_pmc" in x]
        if not ev:
            return (0, 0, 0.0), {}
        ev = ev[0]
        n, nz, mx = cur.execute(
            "select count(*), sum(case when value!=0 then 1 else 0 end), coalesce(max(value),0) "
            "from %s" % ev).fetchone()
        per = {}
        if info:
            names = {r[0]: r[1] for r in cur.execute("select id,name from %s" % info[0])}
            for pid, nm in names.items():
                if nm.startswith("KFD_"):
                    continue
                s, m, z, c = cur.execute(
                    "select coalesce(sum(value),0),coalesce(max(value),0),"
                    "sum(case when value!=0 then 1 else 0 end),count(*) "
                    "from %s where pmc_id=?" % ev, (pid,)).fetchone()
                per[nm] = (s, m, z, c)
        con.close()
        return (n, nz, mx), per
    except Exception:
        return (0, 0, 0.0), {}


def db_counter_names(db):
    """Counter names instantiated in a rocpd DB (empty if unreadable)."""
    try:
        con = sqlite3.connect(db)
        cur = con.cursor()
        t = [r[0] for r in cur.execute("select name from sqlite_master where type='table'")]
        ev = [x for x in t if x.startswith("rocpd_pmc_event")]
        info = [x for x in t if "info_pmc" in x]
        if not ev or not info:
            con.close()
            return []
        used = {r[0] for r in cur.execute("select distinct pmc_id from %s" % ev[0])}
        names = {r[1] for r in cur.execute("select id,name from %s" % info[0]) if r[0] in used}
        con.close()
        return sorted(n for n in names if not n.startswith("KFD_"))
    except Exception:
        return []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--app", required=True, help="application command line (quoted)")
    ap.add_argument("--counters", default="safe", help="preset | file | comma list")
    ap.add_argument("--workdir", default=os.environ.get("SPD_WORK", os.path.expanduser("~/spm-capture-work")))
    ap.add_argument("--interval", type=int, default=300)
    ap.add_argument("--unit", default="refclk_cycles", choices=["refclk_cycles", "sclk_cycles"])
    ap.add_argument("--timeout", type=int, default=60, help="per-pass hard timeout (s)")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--zero-abort", type=int, default=4, help="abort after N consecutive all-zero passes")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--allow-aigc", action="store_true",
                    help="allow GL2C_/GL2A_ (AIGC block) SPM passes. OFF by default: such a pass "
                         "wedged the GPU and then KFD on a08-1 (2026-11-01) — recovery needed a "
                         "node reboot")
    a = ap.parse_args()

    app = shlex.split(a.app)
    counters = counter_list(a.counters)
    aigc = [c for c in counters if c.startswith(("GL2C_", "GL2A_"))]
    if aigc and not a.allow_aigc:
        print("SKIP: %d AIGC counter(s) excluded (GL2C_/GL2A_): %s"
              % (len(aigc), ", ".join(aigc[:6]) + (" ..." if len(aigc) > 6 else "")))
        print("      An AIGC SPM pass wedged the GPU -> KFD on a08-1 (2026-11-01); use --allow-aigc "
              "only on a machine you are prepared to reboot.")
        counters = [c for c in counters if c not in set(aigc)]
    if not counters:
        raise SystemExit("no counters left to collect (all were AIGC and --allow-aigc was not given)")
    seen = set()
    counters = [c for c in counters if not (c in seen or seen.add(c))]
    if a.limit:
        counters = counters[: a.limit]
    outdir = os.path.join(a.workdir, "runs")
    os.makedirs(outdir, exist_ok=True)
    status_path = os.path.join(a.workdir, "status.txt")
    print("rocprofv3:", subprocess.run(["bash", "-lc", "command -v rocprofv3"],
                                       capture_output=True, text=True).stdout.strip())
    print("app       :", " ".join(app))
    print("counters  : %d (%s)  interval=%d %s  workdir=%s"
          % (len(counters), a.counters, a.interval, a.unit, a.workdir), flush=True)

    env = dict(os.environ)
    env["ROCPROFILER_SPM_BETA_ENABLED"] = "ON"
    status = []
    zero_streak = 0
    ok = nz_ok = 0
    for i, c in enumerate(counters, 1):
        tag = "%03d_%s" % (i, c)
        db = os.path.join(outdir, tag + "_results.db")
        if a.resume and os.path.exists(db):
            (n, nz, mx), _ = db_stats(db)
            if nz:
                ok += 1
                nz_ok += 1
                status.append("OK(resume) %s nz=%d" % (c, nz))
                print("[%d/%d] resume %-40s nz=%d" % (i, len(counters), c, nz), flush=True)
                continue
        if any(ch.isspace() for ch in c) or "," in c:
            raise SystemExit("refusing to run: counter token %r contains whitespace/comma" % c)
        cmd = ["rocprofv3", "--spm-beta-enabled", "--spm", c,
               "--spm-sample-interval", str(a.interval),
               "--spm-sample-interval-unit", a.unit,
               "--output-format", "rocpd", "-o", os.path.join(outdir, tag), "--"] + app
        if a.dry_run:
            print("DRY:", " ".join(cmd))
            continue
        log = os.path.join(outdir, tag + ".log")
        try:
            with open(log, "w") as fh:
                p = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT, env=env,
                                   timeout=a.timeout)
            rc = p.returncode
        except subprocess.TimeoutExpired:
            rc = 124
        (n, nz, mx), _ = db_stats(db) if os.path.exists(db) else ((0, 0, 0.0), {})
        # HARD GUARD: a pass must instantiate exactly one counter (the multi-counter mode is what
        # wedges the SPM subsystem on this stack). Abort the whole sweep if that is ever violated.
        names_in_db = db_counter_names(db) if os.path.exists(db) else []
        if len(names_in_db) > 1:
            print("ABORT: pass %s instantiated %d counters (%s) — this is the multi-counter mode "
                  "that wedges the GPU SPM state." % (tag, len(names_in_db), ", ".join(names_in_db)))
            status.append("ABORT multi-counter %s names=%s" % (c, ",".join(names_in_db)))
            with open(status_path, "w") as fh:
                fh.write("\n".join(status) + "\n")
            sys.exit(4)
        if rc == 0 and nz > 0:
            ok += 1
            nz_ok += 1
            zero_streak = 0
            print("[%d/%d] OK   %-40s rows=%-6d nz=%-6d max=%.0f  counters_in_db=%d"
                  % (i, len(counters), c, n, nz, mx, len(names_in_db)), flush=True)
            status.append("OK %s rows=%d nz=%d max=%.0f" % (c, n, nz, mx))
        elif rc == 0 and n == 0:
            zero_streak += 1
            print("[%d/%d] EMPTY %-39s (no samples)" % (i, len(counters), c), flush=True)
            status.append("EMPTY %s" % c)
        else:
            zero_streak += 1
            print("[%d/%d] ZERO  %-39s rc=%s rows=%d" % (i, len(counters), c, rc, n), flush=True)
            status.append("ZERO %s rc=%s rows=%d" % (c, rc, n))
        if zero_streak >= a.zero_abort:
            print("\nABORT: %d consecutive passes produced no samples." % zero_streak)
            print("This is the documented SPM zero-state: the GPU needs a reset (docs/RECOVERY.md).")
            status.append("ABORT zero-state")
            break

    if a.dry_run:
        print("dry-run: no output written")
        return

    with open(status_path, "w") as fh:
        fh.write("\n".join(status) + "\n")

    # aggregate
    agg = {}
    for db in glob.glob(os.path.join(outdir, "*_results.db")):
        _, per = db_stats(db)
        for nm, v in per.items():
            if nm not in agg or v[0] > agg[nm][0]:
                agg[nm] = v
    csv_path = os.path.join(a.workdir, "spm_values.csv")
    with open(csv_path, "w") as fh:
        fh.write("counter,sum,max,nonzero_samples,total_samples\n")
        for nm in sorted(agg):
            s, m, z, c = agg[nm]
            fh.write("%s,%.0f,%.0f,%d,%d\n" % (nm, s, m, z, c))
    print("\npasses ok=%d nonzero=%d / %d ; only %d counters carry data"
          % (ok, nz_ok, len(counters), sum(1 for v in agg.values() if v[2])))
    print("wrote", csv_path, "and", status_path)


if __name__ == "__main__":
    main()

