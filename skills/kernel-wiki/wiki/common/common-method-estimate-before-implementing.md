---
{
  "id": "common-method-estimate-before-implementing",
  "title": "Method: Estimate Before Implementing — Bucket Classification, Critical Path vs Resource Bound, Crossover Rules",
  "type": "technique",
  "arch": "common",
  "classification": "private",
  "confidence": "experimental",
  "tags": [
    "methodology",
    "method",
    "estimate",
    "bound",
    "lower-bound",
    "latency-bound",
    "throughput-bound",
    "critical-path",
    "littles-law",
    "bytes-in-flight",
    "drop-by-bound",
    "bound-check",
    "crossover",
    "shape-bucket",
    "worksheet",
    "预估",
    "瓶颈上界"
  ],
  "ip_blocks": [],
  "sources": [],
  "related": [
    "common-method-fair-variant-comparison",
    "common-method-fix-ladder",
    "matrix-efficiency-metrics"
  ],
  "source_kind": "other",
  "source_locator": "https://github.com/sgl-project/sglang/blob/main/.agents/skills/add-jit-kernel/performance-cuda.md",
  "source_version": "main branch as fetched 2026-11-05; external review, method only, no numbers imported"
}
---

# Method: Estimate Before Implementing

> **Provenance and status.** Arch-neutral *method* distilled (paraphrased, not quoted) from an
> external review of a public CUDA JIT-kernel performance playbook (`source_locator` above).
> **It has NOT been validated on our hardware** and carries **no numbers**: every rate, latency
> or capacity used in an estimate must come from the pinned architecture's own pages — by
> convention `<arch>-reference-rates` and `<arch>-method-estimate-worksheet`, retrieved with
> `scripts/query.py ... --arch <arch>` — or from the run's own measurement artifacts.
> A number from another architecture or another vendor is not an input. Unknown stays unknown.
> Confidence `experimental`: the procedure is a working method, not a measured result.

## Rule 0 — measurement decides

An estimate steers *which* design to write and *what* to look at next. It never accepts or
rejects a change. Acceptance is decided by measured time under the run's frozen protocol, read
together with counters and the emitted ISA ([fair comparison](common-method-fair-variant-comparison.md)).
"Faster" and "no gain" are claims that need a measurement behind them; an estimate or a code
reading is not one.

## Step 1 — list and classify every shape bucket

List every bucket the kernel serves, **including padded sizes** (graph-capture batch padding,
alignment padding, split-K remainders). Classify each:

| Class | When | What decides time |
|---|---|---|
| **latency** | less than one resident wave of workgroups over the device, or only a few workgroups per compute unit | the dependent chain (critical path) |
| **throughput** | several waves, or a persistent kernel | the most loaded resource |
| **mixed** | prologue/epilogue chain comparable to the steady state | both terms; keep both |
| **unknown** | residency or a rate is unknown | say which input is missing |

"One resident wave" = compute units × workgroups resident per unit. Take residency from the
compiler's resource report / occupancy evidence for the exact binary, not from dividing totals;
the pinned arch's codegen checklist (`<arch>-method-isa-codegen-checklist`) says where those
numbers come from and which are unknown.

## Step 2a — latency-class estimate

1. **Count dependent memory round trips on the critical path** (read an index, then gather;
   read a table, then the data it points to). `T_chain ≈ Σ round_trips × latency(level hit) +
   dependent compute + synchronisation hops + launch/prologue`. The goal is **fewer round trips,
   not fewer bytes**.
2. **Little's law**: `bytes_in_flight = bandwidth × latency`. A single compute unit can keep only
   a bounded amount in flight (outstanding-request counters, FIFOs). Hence a small problem can
   run faster when **split across more workgroups**, even though the work is unchanged.
3. **Issue independent loads early** (weights, constants, descriptors) before the dependent chain
   starts, and use **wide accesses** so that many narrow requests do not fill the memory queues.
4. **Store drain**: a large output written by few compute units adds a drain time
   `≈ output_bytes / (units_writing × per-unit store rate)` after the last store is issued.

## Step 2b — throughput-class estimate

For each resource `r`: `T_r = work_r / rate_r`, both **per device and per compute unit**
(an imbalanced grid can be bound per unit while the device total looks idle). The largest term
is the bound. Typical resource rows (instantiate only those the arch page has a rate for):

- DRAM/HBM bytes; last-level-cache bytes; L1 / near-cache bytes
- LDS bytes (read and write separately when the arch's rates are asymmetric)
- matrix-core time; vector-ALU time; transcendental time; issue slots per pipe
- store rate; atomic rate; scalar/constant path

**Pipelined producer → consumer**: with `S` stages of `B` bytes and fetch latency `L`, the
sustainable rate is at most `S·B / L`. If that is below the rate the consumer needs, the
pipeline depth — not the consumer — is the bound.

## Step 3 — the bound

`T ≥ max(T_critical_path, max_r T_r)`. The larger term says what to change: **shorten the chain**,
or **cut or spread the work on the bound resource**.

**Partial bounds.** If some terms are unknown, `max(known terms)` is still a valid *lower* bound
**provided each known rate is a true ceiling** (a peak or a measured achievable maximum, not a
typical value). Label it `partial lower bound (known terms only)` and list the unknown terms; never
fill a gap with another architecture's number.

## Step 4 — drop by bound

If a design's bound is already **no better than the measured baseline** (current champion, same
bucket, same protocol), drop it **before writing it**. Record `decision: drop` and the
`drop_reason` (which term, which rate, which page id). A ruled-out route is evidence.

## Step 5 — compare the measurement with the bound (`bound_check`)

After measuring, compute `gap = measured / bound`.

- **Large gap** ⇒ either the kernel does not do what the design says (check the ISA, check which
  variant actually dispatched) or the estimate misses an effect (bank conflicts, tail waves,
  clocks, translation, an unmodelled resource). Find which **before** tuning.
- **Small gap** ⇒ little is left on this design; a further gain needs a different design.

No portable threshold for "large" exists in this corpus; record the ratio and which explanation
was checked, rather than inventing a cutoff.

### Symptom: measured time far above the bound

Check in order: (1) the variant that ran is the one estimated; (2) ISA matches the design
(widths, spills, waits — `<arch>-method-isa-codegen-checklist`); (3) waiting vs contention
(`<arch>-method-wait-vs-contention`); (4) an unmodelled resource or a rate that was a nameplate
peak, not an achievable one.

## Step 6 — cross-workgroup reduction, from lower to higher latency (heuristic)

1. cooperation inside a hardware workgroup **cluster** — only where the pinned arch has one;
   its cost and size limits come from that arch's pages;
2. global atomics, with the last-arriving workgroup doing the final reduction (floating-point
   atomics are **order-nondeterministic**; check the tolerance policy);
3. a separate kernel.

This ordering is the external review's heuristic; treat it as a hypothesis per arch.

## Step 7 — crossover between implementations

When two implementations serve different shape ranges, write each time as a function of the
dispatched dimension `n` (e.g. `T_A(n) = a0 + a1·ceil(n / tile_A) / resident_A`), solve
`T_A(n*) = T_B(n*)`, and dispatch on the derived rule. **A derived rule carries over to shapes that
were not measured; a table of measured thresholds does not.** Validate the model on measured points
on **both** sides of `n*`, and re-derive when a rate input changes.

## Worksheet template

Fill one block per bucket; copy it into the round's records. Field names match the loop's
estimate record (`bound_ns`, `bound_basis`, `unknown_reason`, `drop_reason`, `bound_check`).

```text
kernel / variant id      :
arch (pinned) / binary   :            # code-object hash of the build being estimated
bucket                   :            # shape incl. padding; dispatched dimension n
class                    : latency | throughput | mixed | unknown
residency                : workgroups per unit = ?  (source: compiler report / trace / unknown)
critical path            :
  - round trip k: level=?, count=?, latency=? (page id + grade | unknown)
  - dependent compute    : ?
  - sync hops / launch   : ?
  T_chain                = ?
resource terms           :
  - r=?, work=?, rate=? (page id + grade | measured artifact | unknown), T_r=?
  ...
bound_ns                 : max(...)  | null if a needed term is unknown
partial lower bound      : max(known terms)  (only if every known rate is a ceiling)
bound_basis              : [page ids / artifact hashes]  | "unknown"
unknown_reason           : which inputs are missing and what would measure them
baseline_ns              : measured champion, same bucket, same protocol
decision                 : implement | drop   (drop_reason: ...)
measured_ns              : (after implementation)
bound_check              : gap = measured / bound; explanation checked
```

## Related

[Fair variant comparison](common-method-fair-variant-comparison.md) ·
[Fix ladder](common-method-fix-ladder.md) ·
[Matrix efficiency metrics](matrix-efficiency-metrics.md)
