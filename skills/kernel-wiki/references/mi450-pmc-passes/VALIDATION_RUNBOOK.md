# MI450 / gfx1250 — stage-0 PMC validation runbook

Purpose: turn `data/mi450_bottleneck_pmc.json` from **`unvalidated` everywhere** into a map whose
metric formulas, units and pass grouping carry evidence from an actual MI450.

Read first: [`skills/mi450-pmc-collect/SKILL.md`](../../../mi450-pmc-collect/SKILL.md). Three
prerequisites there fail **silently** — counters read exactly `0`, or no CSV is written, and
rocprofv3 still exits `0`. Every "the counter is broken" conclusion in this runbook is wrong until
those three are proven green.

> **Scope rule.** Everything you conclude here is scoped to *that node, that ROCm/rocprofv3 build,
> that partition mode*. Write the scope into the checkpoint. A verdict without its scope is not a
> verdict.

---

## 0. What is and is not already established

| | Status |
|---|---|
| Counter names, blocks, event numbers, derived expressions | **source-reported** — every name in the map was resolved against the bundled gfx1250 `config.yaml` at build time; a name absent from it is a build error |
| Bottleneck → metric mapping | **inferred** — analytical, not measured |
| rocprofv3 resolution, pass grouping, units, magnitudes, instance normalisation | **NOT VERIFIED** — this is what the runbook closes |
| Candidate levers on each bottleneck page | **hypotheses** — no gfx1250 equivalent of the GEAK gfx950 cards exists |

Do not quote a number from this map in a report until the corresponding lane below is green.

---

## 0.5 Gate G-stepping — A0 or B0, established before anything is compiled

**Do this first.** MI450 A0 and B0 are different ISAs, not different speeds of one ISA, and the
default tooling output does not tell you which you have.

```sh
for n in /sys/devices/virtual/kfd/kfd/topology/nodes/*/properties; do
  gfx=$(awk '/^gfx_target_version/{print $2}' "$n")
  cap=$(awk '/^capability /{print $2}' "$n")
  [ "$gfx" = "0" ] && continue            # CPU node
  echo "$n gfx=$gfx asic_rev=$(( (cap >> 22) & 0xf ))"
done
```

`gfx=120500` is gfx1250; **`asic_rev=0` is A0**. (ASIC revision is `capability` bits 25:22 — the
same computation `clang`'s `offload-arch` performs.)

| | A0 | B0 |
|---|---|---|
| Compile with | `--offload-arch=gfx1250-strict` | `--offload-arch=gfx1250` |
| LLVM feature set | `FeatureISAVersion12_50_STRICT` | `FeatureISAVersion12_50` |

> **`rocminfo` is not a reliable stepping check.** The `-strict` suffix is printed only when
> `HSA_DISABLE_GFX12_STRICT=0` is set (note the double negative: the variable says *DISABLE*, the
> value `0` *enables* the suffix). Without it, an A0 part can report plain `gfx1250`. Use the sysfs
> computation above, not the suffix.

G-stepping is met when all hold:

- [ ] ASIC revision read from sysfs and recorded (not inferred from the rocminfo string)
- [ ] `HSA_DISABLE_GFX12_STRICT` value recorded — it changes reporting, **not** hardware
- [ ] Every binary compiled for the stepping actually present
- [ ] The code-object target embedded in the binary confirmed to match

Consequences for this map on A0 — full detail in [`mi450-isa-a0-errata`](../../wiki/mi400/mi450-isa-a0-errata.md):

| Area | A0 behaviour |
|---|---|
| `valu_core_util` / `valu_side_util` | **Counter bug (Tier A)**: `SQ_PERF_SEL_INST_CYCLES_VALU_SIDE` does not count VOPD/VOPD3, charging them to core-macc instead. The core/side split is not trustworthy on A0 (SPG §1.1.4 #2). **The SPG does not state whether B0 is affected** — do not assume it is fixed there |
| Any A/B where the slower arm gained a `VOP3PX2` instruction | **Tier A**: §1.1.4 #13 — unused bits in the first 2 dwords set to `0..127` make SQ think an SGPR is read and **add real cycles**. This is a genuine slowdown that PMC reports faithfully, with a cause outside your kernel logic. Rule it out before attributing a mechanism |
| `wmma_flop_mix` FP4 term | A0 has no `WMMA…_F4` instruction — the counter is expected to read 0. Zero here does **not** mean the precision failed to land |
| `wmma_pipe_util` | A0 runs WMMA F8/F4 at **half** B0's rate, and F8 keeps a 17-bit intermediate accumulator mantissa (B0: 13). Occupancy and numerics both differ |
| `lds_*` | A0 additionally requires 2-address LDS instructions to be aligned to payload size (`needs-aligned-2addr-lds`) |
| Everything from SPG chapter 5 | *"The performance documented in the performance chapter of this spec is for B0"* — FP64 repeat rates, co-execution grids and latency tables are **unverified on A0** |
| T3 / stochastic sampling | B0 *"hopefully fixes criticial bugs in stochastic performance sampling"* ⇒ A0 sampling is itself suspect |

Before timing anything on A0, clear the two correctness gates that land on the paths under test:

- [ ] **§1.1.4 #1** — if the kernel uses `WMMA_F8F6F4` with scale factors (`VOP3X2`), its clauses
      must be ≥3 instructions, must not end with `ld_scale+wmma_f8f6f4`, and must not run with
      `EXEC==0`. Violating this is **data corruption**, and PMC will not tell you.
- [ ] **§1.1.4 #13** — `VOP3PX2` unused bits must encode "VGPR0", not `0..127`.

Full 13-item classification by collection impact (Tier A–D) and by B0 status:
[`mi450-isa-a0-errata` §2](../../wiki/mi400/mi450-isa-a0-errata.md).

> **Never A/B across steppings.** Different instruction set, different WMMA rates, and at least one
> counter with different semantics. A cross-stepping comparison is not a controlled experiment.

---

## 1. Gate G0 — pipeline is real before anything else

Nothing below is meaningful if collection silently produces zeros.

```sh
S=<repo>/skills/mi450-pmc-collect/scripts
$S/vmp_setup.sh --check            # expect 8/8 armed; exit 1 = not armed, 2 = cannot tell
$S/pmc_run.sh -o /abs/out/g0 -- ./<workload>      # 6-counter sanity list
```

G0 is met only when **all** hold:

- [ ] `vmp_setup.sh --check` reports every XCD armed (exit `0`). Exit `2` means *cannot determine* —
      that is not "armed", and it is the normal result inside a container. Resolve it on the host.
- [ ] `<out>/pmc_*/<host>/<pid>_counter_collection.csv` **exists and has rows**. rocprofv3 exiting
      `0` does not imply output.
- [ ] A counter that needs VMP — `TX_PERF_SEL_VMW_VMW_BUSY` — is **non-zero**. If the whole `TX_*`
      family reads `0`, VMP is not armed; stop and fix, do not record verdicts.
- [ ] `rocminfo` confirms gfx1250 and records the partition mode and visible WGP/CU count.

Record in checkpoint `M0-env`: ROCm version, rocprofv3 version, container image, partition mode,
visible CU/WGP count, `config.yaml` SHA-256, GPU exclusivity (use `--require-idle-gpu`),
**ASIC revision (A0/B0), the `--offload-arch` used, and `HSA_DISABLE_GFX12_STRICT`**.

---

## 2. Lane order

Each lane produces one checkpoint. Lanes are ordered so that later lanes can trust earlier ones.

| Lane | Closes | Depends on |
|---|---|---|
| `M0-env` | environment, exclusivity, arch check | — |
| `M1-group` | does each `pmc:` group survive one replay, or does rocprofv3 re-split it | M0 |
| `M2-unit` | units and magnitudes: are `*BW` counters bytes, do `_LEVEL` quotients behave as latency | M1 |
| `M3-scale` | instance counts and normalisation across XCD/channel; `sum` vs `max` | M2 |
| `M4-triage` | baseline distribution of the three triage groups on real kernels → calibrate thresholds | M2 |
| `M5-formula` | per-metric formula verdicts, lane by lane against provoking microbenchmarks | M3, M4 |
| `M6-trace` | kernel-trace column semantics on MI450 (especially `VGPR_Count`) | M0 |

---

## 3. `M1-group` — pass grouping

The map's grouping is **authored, not measured**: no verified per-block slot budget for gfx1250
was found, so none was invented.

```sh
$S/pmc_run.sh -o /abs/out/m1 -c <repo>/skills/kernel-wiki/references/mi450-pmc-passes/triage.txt -g -- ./<workload>
```

- Count the `[pmc_run] group NNN/TOTAL` lines. If `TOTAL` exceeds the number of `pmc:` lines,
  rocprofv3 re-split a group — that is expected and fine, but it means those counters were **not**
  collected in one replay.
- For every metric marked `same_pass` in the map, confirm numerator and denominator landed in the
  **same** CSV. A ratio assembled across replays is not a ratio.

Verdict to record per group: `single-replay-ok` or `re-split (N groups)`. Write the result into each
pass's `validated_as` field in the data file, then re-render.

> Use `-g` for anything multi-process. The one-shot form hangs in `waitpid()`; in the worst observed
> case it wedged the KFD interface and required a host reboot.

---

## 4. `M2-unit` — units and magnitudes

The single most likely source of a wrong conclusion.

| Claim in the map | How to test |
|---|---|
| `*BW` names (`GL2C_EAHBMRdBW`, `GL0_GL1ReadBandwidth`, …) are **byte totals**, not GB/s | Run a kernel that moves a known number of bytes. Compare the counter to the known byte count. Divide by `Runtime_us` only afterwards. |
| `_LEVEL / request` is a **mean latency in cycles** | Vary latency without varying traffic. Request counts should stay flat while the quotient moves. A traffic change that moves both invalidates the test. |
| `*Rate` / `*Util` names are in **[0,1]**, not percent | Check the observed range on a saturating kernel. If values exceed 1, the denominator scope is wrong — record `formula-wrong`, do not silently rescale. |
| Counters accumulate over the whole dispatch | Run the same kernel with 2× iterations; counters should roughly double, `*Rate` should not. |

A known trap, already measured on this class of part: request counts flat at 0.97× between two
configurations while occupancy rose 2.24× — identical traffic, doubled latency. Reading occupancy as
a count turns a latency regression into an apparent traffic increase.

---

## 5. `M3-scale` — instances and normalisation

`GL2C`, `GL1C`, `TX`, `GCEA_SE` are per-XCD/per-channel instanced. The vendor expressions already
choose `reduce(...,sum)` or `reduce(...,max)`, but **which instances are visible** depends on the
partition mode.

- Establish the instance count per block from the CSV (rows per dispatch per counter).
- Re-run in a second partition mode if one is available, and check whether `sum`-reduced counters
  scale with visible instances while `max`-reduced ones do not.
- Anything you cannot establish stays **unknown**. "Probably 8" is not a result.

---

## 6. `M4-triage` — calibrate the thresholds

The triage rules currently say "high" and "low" with **no numbers**, because none have been measured
on MI450. This lane replaces them.

Run the three triage groups across a deliberately varied kernel set — at minimum one kernel that is
obviously compute-bound, one obviously bandwidth-bound, one obviously occupancy-starved, and one
launch-dominated. Record the observed distribution of each triage metric.

Only then write concrete thresholds back into `triage.rules` in the data file. Until then the rules
are usable **only** as A/B directions on one kernel, not as absolute classifiers.

---

## 7. `M5-formula` — per-metric verdicts

For each metric, the verdict moves from `unvalidated` to one of:

| Verdict | Meaning |
|---|---|
| `formula-ok` | a provoking experiment moved it in the predicted direction and magnitude |
| `formula-wrong` | it did not — record the correction, do not quietly patch the formula |
| `untestable-here` | no way to provoke it on this node/workload; formula retained, explicitly unproven |
| `reference-only` | it reads a proxy, not the thing named |

Provoke deliberately rather than sampling production kernels:

| Metric family | Provoking experiment |
|---|---|
| `lds_bank_conflict*` | same kernel with and without a padded/XOR-swizzled LDS layout |
| `gl2_hit`, `hbm_rd_bytes` | working set that fits GL2 vs one that clearly does not |
| `multicast_*` | same load with and without a correctly formed cluster |
| `tdm_*`, `async_*` | the direct-to-LDS path on vs off — expect `0` → non-zero, the strongest signal in this map |
| `ra_*_full` | raise VGPR, then LDS, then wave slots independently; each should light its own counter |
| `utcl0_*` | small-stride vs page-thrashing stride at equal byte count |
| `fp64_pipe_util` | FP64 vs FP32 variant of one kernel; expect the MI450 FP64 derate to show |

**A metric whose counter is always `0` is not automatically broken** — first prove the path is
actually exercised. For the TDM/async family, `0` is the expected reading when the code did not take
that path, which is exactly what makes those counters useful.

---

## 8. `M6-trace` — kernel-trace columns

The map lists `Start_Timestamp, End_Timestamp, Grid_Size, Workgroup_Size, VGPR_Count, SGPR_Count,
LDS_Block_Size, Scratch_Size` but marks them **unconfirmed on MI450**.

- Print the actual CSV header first; column names differ between rocprofv3 versions.
- **Do not** carry over the gfx950 folding rules. On gfx950, `VGPR_Count` was the combined
  Arch+Acc allocation halved, so occupancy needed `2*(VGPR_Count+Accum_VGPR_Count)`; whether
  anything similar applies on gfx1250 is unverified. Establish it by compiling a kernel with a known
  register count and comparing.
- Check whether `LDS_Block_Size` includes dynamic LDS (it did not on gfx950).

---

## 9. Optimization A/B protocol

PMC explains *mechanism*. It never decides whether something got faster.

1. **Freeze a baseline**: fixed commit, fixed binary, fixed input, fixed clocks-policy, recorded.
2. **Correctness first**: an incorrect kernel has no performance result. Check outputs before timing.
3. **Time it** with `--kernel-trace` only — no PMC in the timing run. Counter replay perturbs
   execution and, critically, **suppresses the power pressure that causes DPM throttling**. Two
   configurations that differ 27% in bandwidth standalone differed under 1% under replay.
4. **Then** collect PMC on both arms, same counter groups, to check the *direction* predicted in the
   bottleneck page's "验证方式" column.
5. Decide:
   - faster **and** PMC moved as predicted → mechanism supported; promote the hypothesis to a
     measured result and write it back with its scope.
   - faster but PMC did **not** move as predicted → you do not yet know why it is faster. Do not
     record the mechanism. Investigate or mark unexplained.
   - not faster → the hypothesis is refuted for this kernel. Record the refutation; negative results
     are what stop the next person repeating it.
6. Capture power/clock behaviour separately with `mi450-pm-capture` when bandwidth or sustained
   throughput is the claim.

Never compare counter values across different counter groups, across replays with different
groupings, or across kernels with different durations without normalising by `Runtime_us`.

---

## 10. Writing results back

Results belong in the data file, not in the rendered pages — the pages are generated.

1. Edit `data/mi450_bottleneck_pmc.json`: per-metric `verdict`, `verdict_evidence`, optional
   `correction`; per-pass `validated_as`; concrete numbers into `triage.rules`; move items from
   `open_questions` to `closed_questions`.
2. Update `evidence_status.runtime_binding` with the node, toolchain and run id.
3. Re-render and re-validate:

```sh
cd skills/kernel-wiki
python scripts/bottleneck_pmc.py --arch mi450 --render
python scripts/bottleneck_pmc.py --arch mi450 --check
python scripts/validate.py
python scripts/build_indices.py
```

4. Record each lane as a checkpoint under
   `evidence/runs/<run-id>/checkpoints/<lane>.md` using the standard fields: *Attempted, Effect,
   Ruled out, Evidence, Next*. Bulk captures stay in private storage — commit the hash, location,
   retention and owner only.

---

## 11. Refusal is a result

If a lane cannot be closed — no exclusive GPU, no way to provoke the counter, an ambiguous reading —
record **what is missing, why, and what would close it**. Do not produce a hedged estimate and do not
upgrade a verdict to make the table look finished. `unvalidated` is an honest state; a fabricated
`formula-ok` is not recoverable by anyone downstream.
