#!/usr/bin/env python3
"""Sample GPU clocks and power from sysfs at millisecond granularity.

`rocm-smi` costs ~200 ms per invocation, which is longer than a probe dispatch --
it cannot see what the clock does during a kernel, and on short runs it returns no
sample at all. Reading the sysfs nodes directly costs tens of microseconds, so a
1 ms period is comfortable and the trace resolves the ramp, not just the average.

Which node is which, on gfx1250:

  hwmon/freq1_input   sclk, in Hz, the real measured shader clock
  hwmon/freq2_input   mclk, in Hz
  hwmon/power1_input  socket power, in microwatts
  pp_dpm_fclk         fabric clock; the DPM TABLE ITSELF IS DYNAMIC here -- at idle
                      it lists 1000/1950 and under load a third entry appears and
                      is starred (e.g. 1347). This is what rocm-smi reports as
                      fclk, and it is not available from hwmon.
  pp_dpm_socclk       fixed at 1350 on this part

pp_dpm_sclk is NOT usable as a clock reading: it lists DPM levels (500/2356/2400)
and the star marks a level, not the ~1300-2300 MHz the chip actually runs at.

Usage:
    clk_trace.py --duration 5 --period 1 --csv trace.csv
    clk_trace.py --wait-pid 12345 --summary
"""
import argparse
import os
import re
import sys
import time

BASE = "/sys/class/drm/card0/device"


def find_hwmon(base=BASE):
    d = os.path.join(base, "hwmon")
    for name in sorted(os.listdir(d)):
        p = os.path.join(d, name)
        if os.path.exists(os.path.join(p, "freq1_input")):
            return p
    raise SystemExit(f"no hwmon with freq1_input under {d}")


class Sampler:
    """Holds the files open, so a sample is a seek plus a read."""

    STAR = re.compile(rb"^\s*\d+:\s*(\d+)Mhz\s*\*", re.M)

    def __init__(self, base=BASE):
        hw = find_hwmon(base)
        self.f_sclk  = open(os.path.join(hw, "freq1_input"), "rb")
        self.f_mclk  = open(os.path.join(hw, "freq2_input"), "rb")
        self.f_power = open(os.path.join(hw, "power1_input"), "rb")
        self.f_fclk  = open(os.path.join(base, "pp_dpm_fclk"), "rb")

    # A read can fail transiently while the GPU is busy -- power1_input in
    # particular returns OSError(errno 0) under load. One lost sample out of a
    # thousand does not matter, so it is dropped (-1) rather than fatal; the
    # medians ignore negatives.
    def _int(self, f):
        try:
            f.seek(0)
            return int(f.read().strip())
        except (ValueError, OSError):
            return -1

    def _starred(self, f):
        try:
            f.seek(0)
            m = self.STAR.search(f.read())
        except OSError:
            return -1
        return int(m.group(1)) if m else -1

    def sample(self):
        # MHz, MHz, MHz, watts; -1 for a read that failed this tick
        sclk = self._int(self.f_sclk)
        mclk = self._int(self.f_mclk)
        pwr  = self._int(self.f_power)
        return (sclk // 1000000 if sclk >= 0 else -1,
                mclk // 1000000 if mclk >= 0 else -1,
                self._starred(self.f_fclk),
                pwr / 1.0e6 if pwr >= 0 else -1.0)


def median(xs):
    xs = sorted(x for x in xs if x >= 0)
    return xs[len(xs) // 2] if xs else float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--period", type=float, default=1.0, help="sample period in ms")
    ap.add_argument("--duration", type=float, default=0.0, help="seconds; 0 = until --wait-pid exits")
    ap.add_argument("--wait-pid", type=int, default=0, help="sample while this pid is alive")
    ap.add_argument("--settle", type=float, default=0.0,
                    help="seconds to drop from the start, so the ramp is excluded")
    ap.add_argument("--csv", help="write the full trace here")
    ap.add_argument("--summary", action="store_true", help="print medians only")
    args = ap.parse_args()

    s = Sampler()
    period = args.period / 1000.0
    rows = []
    t0 = time.perf_counter()

    def running():
        if args.wait_pid:
            try:
                os.kill(args.wait_pid, 0)
            except OSError:
                return False
        if args.duration:
            return time.perf_counter() - t0 < args.duration
        return bool(args.wait_pid)

    wall0 = time.time() - (time.perf_counter() - t0)
    nxt = t0
    while running():
        rows.append((time.perf_counter() - t0,) + s.sample())
        nxt += period
        d = nxt - time.perf_counter()
        if d > 0:
            time.sleep(d)
        else:
            nxt = time.perf_counter()   # fell behind; resync rather than spin

    if args.csv:
        # Absolute wall-clock time as well as the relative one, so a trace can be
        # aligned against an AGT PM log (which timestamps in local wall time).
        with open(args.csv, "w") as f:
            f.write("t_s,wall_s,sclk_mhz,mclk_mhz,fclk_mhz,power_w\n")
            for r in rows:
                f.write("%.6f,%.6f,%d,%d,%d,%.1f\n" % ((r[0], wall0 + r[0]) + r[1:]))

    kept = [r for r in rows if r[0] >= args.settle]
    if not kept:
        print("no samples", file=sys.stderr)
        return 1
    print("n=%d sclk=%.0f mclk=%.0f fclk=%.0f power=%.0fW" % (
        len(kept), median([r[1] for r in kept]), median([r[2] for r in kept]),
        median([r[3] for r in kept]), median([r[4] for r in kept])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
