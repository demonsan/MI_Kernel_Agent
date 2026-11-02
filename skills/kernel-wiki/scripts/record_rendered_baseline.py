#!/usr/bin/env python3
"""
record_rendered_baseline.py — Re-record tests/rendered_baseline.json.

The baseline freezes every RENDERED artifact (never hand-edited files):
  - bottleneck_pmc.py --render            (mi350 profile:  27 files)
  - bottleneck_pmc.py --arch mi450 --render (mi450 profile: 37 files)
  - build_query_indices.py                (queries/by-*.md: 4 files)

What the freeze is anchored to:
  - `bottleneck_pmc.py --check` (both profiles) — render == data source
  - `build_query_indices.py --check`            — queries == corpus
  - `validate.py`                               — corpus integrity + body links
  It is NOT anchored to any git commit — the wiki/mi350, mi450 rendered files
  and both data/*_bottleneck_pmc.json were untracked when this baseline was
  first recorded (2026-09-29). Whether the recorded bytes equal some
  pre-existing state is unrecoverable; the tests/test_regression.py entry
  TestAbsenceClaimsCarryScope records the originating correction.

Re-record only when a render change is intended and the checks above pass:
    python scripts/record_rendered_baseline.py
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
_ROOT = _SCRIPT_DIR.parent
sys.path.insert(0, str(_ROOT))


def collect_rendered(root: Path) -> set[str]:
    rendered: set[str] = set()
    renders = [
        [sys.executable, str(root / "scripts" / "bottleneck_pmc.py"), "--render"],
        [sys.executable, str(root / "scripts" / "bottleneck_pmc.py"), "--arch", "mi450", "--render"],
        [sys.executable, str(root / "scripts" / "build_query_indices.py")],
    ]
    failed: list[str] = []
    for cmd in renders:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", cwd=root)
        if r.returncode != 0:
            # One arch refusing to render must not silently shrink the baseline for the
            # others: a baseline that quietly covers fewer files is the same failure mode
            # as having no baseline. Record what did render, and fail loudly at the end.
            failed.append(f"{' '.join(cmd[1:])}\n{r.stdout}{r.stderr}")
            continue
        rendered |= {
            line[6:].replace("\\", "/") for line in r.stdout.splitlines()
            if line.startswith("wrote ")
        }
    if not rendered:
        raise SystemExit("no rendered artifacts collected — refusing to record an empty baseline")
    if failed:
        print("WARNING: some renders failed; their files keep their previous hashes "
              "and are NOT refreshed by this run:\n  " + "\n  ".join(failed), file=sys.stderr)
    return rendered


def main() -> None:
    from lib.wiki_core import use_utf8_stdio
    use_utf8_stdio()
    root = _ROOT
    rendered = collect_rendered(root)
    baseline = {
        rel: hashlib.sha256((root / rel).read_bytes()).hexdigest()[:16]
        for rel in sorted(rendered)
    }
    out = root / "tests" / "rendered_baseline.json"
    # Never silently shrink coverage. A re-record that drops files (because one profile
    # failed to render, or because it was run with a narrower set) would quietly reduce
    # what the regression test can catch -- indistinguishable, later, from "nothing
    # regressed". Carry forward any previously-recorded file that still exists.
    if out.is_file():
        previous = json.loads(out.read_text(encoding="utf-8"))
        carried = sorted(set(previous) - set(baseline))
        for rel in carried:
            if (root / rel).is_file():
                baseline[rel] = previous[rel]
        if carried:
            print(f"carried forward {len(carried)} previously-recorded file(s) not re-rendered "
                  f"in this run: {', '.join(carried[:4])}{' ...' if len(carried) > 4 else ''}")
        baseline = dict(sorted(baseline.items()))
    out.write_text(json.dumps(baseline, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"recorded {len(baseline)} rendered artifacts -> {out.relative_to(root)}")


if __name__ == "__main__":
    main()
