---
name: mi350-profiling
description: Profiling methodology for MI350X / MI355X (gfx950, CDNA4) and MI300X (gfx942) using rocprofv3, rocprof-compute, and rocprof-sys — tool selection, counters, roofline, trace reading, benchmarking discipline, and engagement proof. Knowledge only; it runs nothing. Use when deciding how to measure a kernel or whether a measurement can be trusted.
---

# Skill: mi350-profiling

> **Public-sourced.** Vendored verbatim from [AMD-AGI/GEAK](https://github.com/AMD-AGI/GEAK)
> at commit `61222ab`, Apache-2.0. See [PROVENANCE.md](PROVENANCE.md).
> Unlike the other skills here, nothing in it is internal.

## What this is

Methodology, not tooling. It carries no scripts and touches no hardware —
the collection skills do that. This answers which measurement to take, and
whether the one you took means anything.

The generations covered are gfx942 (MI300X) and gfx950 (MI350X / MI355X).
MI300 material is kept rather than stripped: most of the MI350 guidance is
written as a contrast against MI300, and the contrast is the content.

## Route by question

| Question | Read |
|---|---|
| Which tool for this? | [tooling_overview.md](references/tooling_overview.md) |
| Compute- or bandwidth-bound? | [rocprof_compute_workflow.md](references/rocprof_compute_workflow.md), [roofline_on_mi.md](references/roofline_on_mi.md) |
| Which counter is pinned? | [rocprofv3_counters.md](references/rocprofv3_counters.md), [reading_a_kernel_bottleneck.md](references/reading_a_kernel_bottleneck.md) |
| Where are the gaps and host stalls? | [trace_analysis.md](references/trace_analysis.md) |
| Is this measurement trustworthy? | [benchmarking_methodology.md](references/benchmarking_methodology.md), [common_pitfalls.md](references/common_pitfalls.md) |
| Is my tuned kernel the one that ran? | [engagement_verification.md](references/engagement_verification.md) |

Full upstream index: [index.md](references/index.md).

## What changes on gfx950

The differences that alter a measurement decision, quoted from the vendored
documents rather than restated:

- **Peaks and ridge points move.** MI355X / MI350X is given as 256 CU / 1024
  matrix cores with HBM3E at 8.0 TB/s and 288 GB, against MI300X's 304 CU and
  HBM3 at 5.325 TB/s. Per-dtype roofs and ridge points differ accordingly —
  see the tables in [roofline_on_mi.md](references/roofline_on_mi.md).
- **TF32 is removed**, and FP6 / FP4 roofs appear.
- **A higher ridge means more kernels land bandwidth-bound**, so cutting
  bytes pays more than it did on MI300X.
- **The counter set is gfx-specific.** A counter present on gfx942 may be
  absent or renamed on gfx950 — enumerate with `-L` rather than assuming.
- **Output directories are SoC-named**, so a workload profiled on one part
  lands beside one profiled on another; the path is not the identity.

## The rule the upstream calls its most important

> a number you cannot reproduce A/B in the same session, with locked clocks
> and a known engagement proof, is not evidence.

This matches the evidence discipline used elsewhere in this repository, and
it is the reason [engagement_verification.md](references/engagement_verification.md)
exists: a tuned kernel that was never dispatched produces a perfectly
reproducible number about the wrong code.

## Boundaries

**Peaks here are datasheet anchors, not measurements.** The upstream says so
directly: build the roof empirically with `--roof-only` and compare against
that, because the empirical roof sits below the datasheet line.

**Nothing here is verified against this repository's own hardware.** It is
recorded at `source-reported` confidence — a vendor-document claim, not a
measurement made here. Treat a number from it as an anchor to be checked,
which is exactly what the roofline workflow tells you to do anyway.

**Refreshing means re-vendoring.** Do not hand-edit the references; upstream
moves, and a locally patched copy silently stops matching the commit it
claims. Re-fetch at a new commit and update [PROVENANCE.md](PROVENANCE.md).
