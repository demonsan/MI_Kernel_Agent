---
name: mi450-clock-control
description: Lock or unlock GFXCLK, GL2CLK, FCLK and VDDX voltage on MI450/gfx1250 via AGT SMC messages, for controlled power and frequency experiments. Use when pinning a clock to isolate its effect, when removing DPM feedback from a measurement, or when the user mentions agt.py, ppa-bb, setting gfx/gl2/fclk frequency, or forcing GPU voltage.
disable-model-invocation: true
---

# MI450 clock and voltage control

Pin a clock so it stops being a dependent variable. Useful when DPM's response would
otherwise confound a measurement — e.g. proving that power is clock-independent, or
separating FCLK's contribution to bandwidth from GL2CLK's.

**Use SMC messages only. Never use AGT's native `-eng=` / `-fclk=` options** (see
[Do not use](#do-not-use)).

## Prerequisites

- `agt_internal` (tested with 4.1.159.0). Available at `/tmp/agt159/agt_internal`, or
  extract from `/opt/amd-apps/agt_internal/AGT_Internal_*.tar.gz`.
- Passwordless sudo.
- Device index is `gpu_number * 5`. Single-GPU host → `-i=0`.

## Message map

Every force has a paired unforce. **Both halves are mandatory** — an unpaired force
survives driver reload attempts and `rocm-smi --setperflevel`.

| target | force | unforce |
|---|---|---|
| GFXCLK | `0x1D` | `0x1E` |
| GL2CLK | `0x1F` | `0x20` |
| FCLK | `0x21` | `0x22` |
| VDDX (per AID) | `0x40` | `0x41` |
| fclk knee voltage | `0xCA` | `0xCB` |
| gl2 knee voltage | `0xCC` | `0xCD` |
| gfx knee voltage | `0xCE` | `0xCF` |

## Set a clock

Frequency is passed in hex. Valid range **500–2700 MHz**.

```sh
AGT=/tmp/agt159/agt_internal
sudo $AGT -smcmsgsend=0x1D,$(printf 0x%x 1200),0x0 -i=0     # GFXCLK -> 1200
sudo $AGT -smcmsgsend=0x21,$(printf 0x%x 1500),0x0 -i=0     # FCLK   -> 1500
sudo $AGT -smcmsgsend=0x1F,$(printf 0x%x 1000),0x0 -i=0     # GL2CLK -> 1000
```

**Verify the response.** The command is only successful if stdout contains
`SMC message ... successfully sent`; the FW echoes the argument back:

```
SMC message 0x1d successfully sent. FW response is : 0x4b0 0x0 .
```

Anything else means it did not take. Do not proceed on an unverified force.

## Release

```sh
sudo $AGT -i=0 -smcmsgsend=0x1E,0x0,0x0     # GFXCLK
sudo $AGT -i=0 -smcmsgsend=0x22,0x0,0x0     # FCLK
sudo $AGT -i=0 -smcmsgsend=0x20,0x0,0x0     # GL2CLK
```

Then confirm the clock returned to its DPM-controlled value (see [Read back](#read-back)).

## Set VDDX voltage

Range 0.5–1.35 V. The encoding is `hex(int((V - 0.245) * 200))`, and the third argument
selects the AID — **send both to cover the whole board**:

```sh
V=0.9; VH=$(printf 0x%x $(python3 -c "print(int(($V-0.245)*200))"))
sudo $AGT -smcmsgsend=0x40,$VH,0x0 -i=0     # AID0
sudo $AGT -smcmsgsend=0x40,$VH,0x1 -i=0     # AID1
```

Release with `0x41,<aid>,0x0` for each AID, plus the three knee-point unsets
(`0xCB`, `0xCD`, `0xCF`).

Voltage has a read-back check that frequency does not: `sudo $AGT -i=0 -vddgfx`. If it
differs from the target by more than 0.05 V, treat the state as bad.

## Read back

```sh
sudo $AGT -i=0 -clkstatus       # all clock domains
sudo $AGT -i=0 -fclk            # FCLK per AID
sudo $AGT -i=0 -ppdpmstatus     # DPM on/off and levels per domain
sudo $AGT -i=0 -vctfstatus      # voltage / current / thermal / fan
```

GFXCLK is not in `-clkstatus`; read it from sysfs instead:

```sh
cat /sys/class/drm/card0/device/hwmon/hwmon*/freq1_input   # Hz, the effective clock
```

Note `pp_dpm_sclk` is **not** a clock reading — it lists DPM levels and the star marks a
level, not the frequency actually running.

## For a bandwidth or power experiment, GFXCLK alone is not enough

Force GFXCLK and leave the fabric on DPM, and any load that spends power gets a second,
hidden path to the result: the SMU answers the power draw by dropping FCLK and GL2CLK,
and bandwidth follows the fabric. Measured on a TDM read probe at a forced 1002 MHz, with
compute-only burner waves added alongside the producers:

| | GFXCLK forced only | GFXCLK + FCLK + GL2CLK forced |
|---|--:|--:|
| FCLK under load | 1900 → 1420 MHz | pinned 1400 |
| bandwidth cost of the burner | −12% | **−1%** |

About 80% of the apparent interference was the downclock, not the load. Bandwidth tracked
FCLK at ~6.1 GB/s per MHz. Two further details from the same runs:

- FCLK and GL2CLK start at different values (1900 / 2400) and are then pinned to *the
  same* value under power pressure — one decision moves both, so force both.
- HBM's own MCLK never moved (1900 throughout). The fabric is what responds.

Forcing the fabric down also frees real power headroom: `PPT_0` came off its 2500 W cap
to ~2100 W, which is what makes power an independent variable instead of a constant.

## Workflow

```
- [ ] Read and record the baseline (clkstatus + sysfs sclk + FCLK/GL2CLK)
- [ ] Force, and confirm "successfully sent" in the output
- [ ] Read back — the clock must actually be at the target
- [ ] Run the measurement
- [ ] Unforce, and confirm "successfully sent"
- [ ] Read back — the clock must be at the baseline again
```

Never leave a session with a clock forced. On a shared machine this silently corrupts
everyone else's measurements.

## Safety

**Forcing a clock ABOVE what PPT would allow defeats the power cap.** The force wins over
the limiter, so the part draws whatever that frequency costs. Verified behaviour: at 50%
toggle data the SMU naturally settles GFXCLK at ~780 MHz against the 2500 W cap; forcing
600 MHz is safe (below the natural point, PPT never needs to intervene), while forcing
2400 MHz leaves the package pinned with no way to shed power.

**Force below the natural operating point, not above**, unless overrunning the cap is
itself the experiment.

Reference safe combination, from ppa-bb's own diags init: gfx 500 / fclk 1000 /
gl2 1000 / vddx 0.9 V, applied in that order.

## Do not use

`agt_internal -eng=<MHz>` and `-fclk=<MHz>` are AGT's native clock options. `-eng` writes
a DFLL override that sits **below** DPM: it cannot be cleared by `-ppdpmrestore`,
`-pprestore`, `rocm-smi --setperflevel`, or by `-eng` at another value, and it disables
PPT's control of GFXCLK entirely — the part will run a fixed clock under full load with
the power cap unenforced. There is no paired unforce. Recovery requires a GPU reset or
driver reload.

ppa-bb never uses these options. Neither should you.

## Verified

The following were confirmed on gfx1250 (device `0x75c1`, SMC FW 02.125.09.00), each a
full force → read back → unforce → read back round trip:

| | forced | restored |
|---|--:|--:|
| FCLK (`0x21`/`0x22`) | 1913 → 1503 MHz | 1917 MHz |
| GFXCLK (`0x1D`/`0x1E`) | 2357 → 1204 MHz | 2357 MHz |
| GFXCLK under load | held at 605 MHz for the whole run | 2357 MHz |

Also established: **FCLK and GL2CLK are independent** — forcing FCLK to 1500 left GL2CLK
at 2370 with its target still 2400. They only appear coupled because DPM lowers both
under power pressure.

## Source

Mechanism reverse-engineered from `ppa-bb/mi4xx/automation/agt.py` (`set_freq`,
`unforce_freq`, `set_voltage`, `unforce_vddx_volt`, `initialize_diags_safe_state`). The
equivalent wrapper invocations are:

```sh
python3 agt.py --freq 1000 --clk gfx      # or gl2, fclk
python3 agt.py --freq 0    --clk gfx      # unforce (also unforces VDDX)
python3 agt.py --vddxvoltage 0.8
```

Use the wrapper if ppa-bb is checked out; the raw messages above are for when it is not.
Note `agt.py` sets `self.reboot = True` on any force failure — the authors also treat a
failed force as unrecoverable without a reboot.
