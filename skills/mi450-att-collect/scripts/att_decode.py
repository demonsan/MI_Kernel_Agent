#!/usr/bin/env python3
"""Decode raw rocprofv3 ATT (.att) traces into the UI JSON + summary CSVs.

Standalone port of mi_automation/lib/att-decode.py with no repo-local imports.
For every ``*.att`` under ``-folder`` it runs the bundled trace decoder, which
emits (in its CWD) the ``ui_output_*/`` JSON tree, ``realtime.csv`` and
``decoded_instructions.csv``. We aggregate those into:

  <folder>/<label>-att-decoder-summary.csv    per-file wave start/end, duration,
                                              kernel ns, mean gfx freq
  <folder>/<label>-att-realtime-summary.csv   shader_clock vs realtime_clock

and move the decoder's stray CWD files next to the trace. The per-wave JSON the
UI/loader actually reads lands in ``<att dir>/ui_output_agent_*_dispatch_*/``.

The decoder is `bin/att-decode <librocprof-trace-decoder.so> <att_file>`; both
are bundled in the skill's bin/. Override with ATT_DECODER / ATT_DECODER_LIB.
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd

_SKILL = Path(__file__).resolve().parent.parent
_DECODER = os.environ.get("ATT_DECODER", str(_SKILL / "bin" / "att-decode"))
_DECODER_LIB = os.environ.get(
    "ATT_DECODER_LIB", str(_SKILL / "bin" / "librocprof-trace-decoder.so")
)


def main() -> int:
    ap = argparse.ArgumentParser(description="Decode rocprofv3 ATT traces")
    ap.add_argument("-folder", required=True, help="tt/ folder holding *.att")
    ap.add_argument("-label", default="att", help="prefix for summary filenames")
    ap.add_argument(
        "-decode_instructions",
        default="",
        help="non-empty to also emit att-decoded-instructions.csv",
    )
    args = ap.parse_known_args()[0]

    folder = args.folder
    folder_abs = str(Path(folder).resolve())
    label = args.label
    decode = f"{_DECODER} {_DECODER_LIB} "

    att_files = glob.glob(folder + "/**/*.att", recursive=True)
    if not att_files:
        print(f"[att_decode] no *.att under {folder}", file=sys.stderr)
        return 2

    rows, realtime_all, decoded_all = [], [], []
    for att in att_files:
        # The decoder writes ui_output_*/, realtime.csv, decoded_instructions.csv
        # into CWD and prints one summary line: first_wave_start,last_end,duration
        # Run IN the trace folder: the decoder drops realtime.csv /
        # decoded_instructions.csv into its CWD, and in a container the CWD is
        # usually the image WORKDIR, which is often not writable by us.
        proc = subprocess.run(
            decode + att + " | tail -n 1",
            capture_output=True,
            text=True,
            shell=True,
            cwd=folder_abs,
        )
        di_path = Path(folder_abs) / "decoded_instructions.csv"
        if args.decode_instructions and di_path.exists():
            di = pd.read_csv(di_path)
            di["file"] = att
            decoded_all.append(di)

        # A decoder that failed leaves no realtime.csv; report it instead of
        # dying with a bare FileNotFoundError halfway through a batch.
        rt_path = Path(folder_abs) / "realtime.csv"
        if not rt_path.exists():
            print(
                f"[att_decode] no realtime.csv for {att}; skipping "
                f"(decoder stdout={proc.stdout.strip()[:200]!r} "
                f"stderr={proc.stderr.strip()[:200]!r})",
                file=sys.stderr,
            )
            continue
        rt = pd.read_csv(rt_path)
        rt.columns = ["shader_clock", "realtime_clock"]
        rt["file"] = att
        rt["shader_clock_delta"] = rt["shader_clock"].diff()
        rt["realtime_clock_delta"] = rt["realtime_clock"].diff()
        rt["gfx frequency"] = (
            rt["shader_clock_delta"] / rt["realtime_clock_delta"] * 100
        )
        realtime_all.append(rt)

        rt_min = rt["realtime_clock"].min()
        rt_max = rt["realtime_clock"].max()
        shader_delta = rt["shader_clock"].max() - rt["shader_clock"].min()
        kernel_ns = (rt_max - rt_min) * 10
        mean_freq = shader_delta / (rt_max - rt_min) * 100
        row = [str(folder), att, rt_min, rt_max, kernel_ns, mean_freq]
        row.extend(proc.stdout.strip().split(","))
        rows.append(row)

    if not rows:
        print("[att_decode] no trace decoded successfully", file=sys.stderr)
        return 3

    dec_summary = f"{folder}/{label}-att-decoder-summary.csv"
    rt_summary = f"{folder}/{label}-att-realtime-summary.csv"
    df = pd.DataFrame(rows)
    df.columns = [
        "iteration", "att-file", "realtimeMin", "realtimeMax",
        "kernelDurationNs", "meanGfxFreq",
        "first_wave_start", "last wave end", "duration",
    ]
    df.to_csv(dec_summary)
    pd.concat(realtime_all).to_csv(rt_summary)
    print(f"[att_decode] decoder summary: {dec_summary}")
    print(f"[att_decode] realtime summary: {rt_summary}")

    if args.decode_instructions and decoded_all:
        di = pd.concat(decoded_all)
        di.columns = ["category", "address", "time", "stall", "duration", "file"]
        di.to_csv(f"{folder}/att-decoded-instructions.csv")

    # Keep the decoder's CWD scratch files with the trace artifacts.
    for name in ("realtime.csv", "decoded_instructions.csv", "decode_instructions.csv"):
        src = Path(name)
        if src.exists():
            shutil.move(str(src), str(Path(folder) / src.name))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
