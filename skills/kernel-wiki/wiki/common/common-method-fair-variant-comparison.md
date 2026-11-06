---
{
  "id": "common-method-fair-variant-comparison",
  "title": "Method: Comparing Kernel Variants Fairly — Correctness, What Actually Ran, Interleaved Timing, Whole Chains",
  "type": "technique",
  "arch": "common",
  "classification": "private",
  "confidence": "experimental",
  "tags": [
    "methodology",
    "method",
    "benchmark",
    "a-b-test",
    "fair-comparison",
    "interleaved-timing",
    "perftest",
    "hip-graph",
    "rocprofv3",
    "code-object-hash",
    "engagement",
    "dispatcher",
    "cold-cache",
    "throttling",
    "chained-drift",
    "tolerance",
    "公平对比",
    "计时"
  ],
  "ip_blocks": [],
  "sources": [],
  "related": [
    "common-method-estimate-before-implementing",
    "common-method-fix-ladder"
  ],
  "source_kind": "other",
  "source_locator": "https://github.com/sgl-project/sglang/blob/main/.agents/skills/add-jit-kernel/performance-cuda.md",
  "source_version": "main branch as fetched 2026-11-05; external review, method only, no numbers imported"
}
---

# Method: Comparing Kernel Variants Fairly

> **Provenance and status.** Arch-neutral checklist distilled (paraphrased) from an external
> review of a public CUDA JIT-kernel performance playbook (`source_locator`), with the tooling
> words translated to this repository's AMD stack. **Not validated on our hardware.** It adds no
> numbers and no thresholds. Where this repository already fixes a rule (the frozen measurement
> protocol of a run, the profiling skill of the pinned arch), that rule wins. Confidence
> `experimental`.

## 1. Change one thing, then run a quick round

- **One change per variant.** Two changes in one variant cannot be attributed.
- **Quick round after every change**: correctness check plus timing at a few representative
  buckets (at least one latency-class and one throughput-class bucket when both exist; see
  [estimate](common-method-estimate-before-implementing.md)).
- **Build all variants first**, then time. One build/temps directory per variant: a shared temps
  directory lets one arm's build overwrite the other arm's emitted ISA (a recorded failure in this
  repo; see `skills/rocprof-report/reference/02-target-and-build.md`). A rebuild is a new identity.

## 2. Correctness before speed

- Compare against the production/reference kernel **within a justified tolerance** (write down why
  that tolerance — dtype, accumulation length, reference precision). Bitwise only when bitwise is
  actually required.
- Cover **tails, empty input, length-1, and the largest size** served.
- A quantity fed back into its own input (recurrent state, a cache written then read later) needs
  a **chained-drift test over many steps**, not a single-step comparison.
- A fast-but-wrong variant is reported as wrong, next to its time, so it cannot be ranked.

## 3. Prove what actually ran

| Check | AMD-stack evidence |
|---|---|
| Module / package that was imported | resolved import path of the module (an editable install may point at another checkout) |
| Binary identity | SHA-256 of the `.so` / code object that ran = the frozen identity of the candidate |
| Kernel symbol | the symbol appears in a `rocprofv3 --kernel-trace` run (an engagement proof, done in a separate, non-timed pass) |
| Dispatcher choice | which variant / tile / path the host dispatcher picked **per bucket**; a dispatcher may silently fall back |
| Emitted ISA | the ISA dump hashed with the binary (`<arch>-method-isa-codegen-checklist`) |

## 4. Timing

- **Interleave A and B in the same process and session** (round-robin), same device, same clock
  state. Numbers from different processes, sessions or days are not comparable.
- **Keep profilers out of timing processes** (rocprofv3 counter replay, tracers, PC sampling):
  profile in a separate pass. Profiled durations are not timings.
- **Autotune in a separate process** from the comparison.
- **Cold-cache numbers**: rotate **outputs and workspaces too**, not only inputs. If the harness has
  an argument-rotation option, check from its source what it rotates; if that is not known, say so.
- **Clock throttling**: monitor clocks across the run and reject runs whose clock state drifted
  between arms. Changing clocks is a global-state action that needs authorization (repository
  invariant); monitoring is not.
- **Statistic**: use the run's frozen protocol (median, minimum over interleaved replays, repeat
  count, noise band). The pinned arch's profiling skill documents the rationale; do not switch
  statistics between arms.
- **Whole chains**: when a kernel overlaps with neighbours or replaces several ops, time the real
  producer → kernel → consumer chain against a baseline that **includes every op the new kernel
  replaces**.
- **Realistic inputs** where time depends on values (routing, top-k, variable lengths, sparsity).

### What the repository's frozen basis does and does not see

The repository's frozen performance basis is `aiter.test_common.perftest(testGraph=True)` at a
pinned aiter commit. Per the repo's plugin documentation (`dsh_plugin/README.md`, item 0f, read
2026-11-05), that measurement is the **sum of device-kernel times under HIP-graph replay; it excludes
idle gaps between kernels and host time**. Consequences for fair comparison (inferred from that
definition, not measured here):

1. A change whose benefit is **fewer launches or smaller inter-kernel gaps** (fusing small kernels,
   removing a dispatch) shows only its device-time part under this basis. The gap part needs a
   whole-chain wall-clock or trace measurement, reported separately and labelled.
2. A change that **adds** a kernel is charged its device time but not the gap it introduces.
3. Do not compare a perftest number with a wall-clock number or with a profiled duration.
4. Whether its rotation option rotates outputs/workspaces: **unknown here** (not read from source).

## 5. After timing: bound check

Compare the measured time with the design's estimated bound
([estimate, step 5](common-method-estimate-before-implementing.md)). A large gap is a finding to
explain, not noise to average away.

## 6. Record

Harness and commit, protocol (repeats, statistic, rotation, warm-up), binary/code-object hash,
kernel symbol, dispatcher choice per bucket, clock observations, correctness verdict and tolerance,
and the bound check. A claim without these is not a claim (repository invariant).

## Related

[Estimate before implementing](common-method-estimate-before-implementing.md) ·
[Fix ladder](common-method-fix-ladder.md)
