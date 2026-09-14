---
{
  "id": "mi400-pattern-gl2-hbm-remote",
  "title": "Pattern: GL2 Cache, HBM Bandwidth, and Remote Target Diagnosis",
  "type": "pattern",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "pattern",
    "gl2",
    "hbm",
    "remote",
    "fabric",
    "ea",
    "bandwidth",
    "nps",
    "miss",
    "cache"
  ],
  "ip_blocks": [
    "GL2C",
    "EA",
    "GL2A"
  ],
  "sources": [
    "perfmon-mi400",
    "glxss-mi400"
  ],
  "related": [
    "mi400-gl2-ea",
    "mi400-soc-topology",
    "mi400-pmc-records",
    "mi400-pattern-return-backpressure",
    "mi400-technique-pmc-strategy",
    "mi400-cache-scope-temporal-hints",
    "mi400-async-multicast-paths",
    "mi400-attribution-rules",
    "mi400-corrections-ledger"
  ]
}
---

# Pattern: GL2 Cache, HBM Bandwidth, and Remote Target Diagnosis

## Decision Tree — CANDIDATE INTERPRETATIONS ONLY

> **Read this before the tree.** Every leaf below is a **candidate
> interpretation requiring additional evidence**, not a conclusion. A counter
> pattern narrows the hypothesis space; it does not identify a bottleneck.
> Naming a dominant bottleneck requires **isolation + accounting + ruled-out
> alternatives** — all three — per `mi400-attribution-rules` §4. None of the
> counter families below supplies any of the three on its own, and **all 74
> catalog records remain unbound**, so none of these observables is even
> available as a programmed selector today.

```
Low memory bandwidth / high latency  (a SYMPTOM, not a diagnosis)
├─ GL2C hit rate low?
│   ├─ GL2 miss high + EA DRAM BW high?
│   │   └─ CANDIDATE: DRAM-side traffic is a contributor.
│   │      Requires before concluding: an achieved-vs-attainable bandwidth
│   │      comparison against a cited ceiling; confirmation that the kernel is
│   │      not simultaneously limited by issue, latency-hiding or occupancy;
│   │      a controlled variation of footprint or reuse.
│   │      NOT reportable from this leaf alone: "the kernel is memory-bandwidth-bound".
│   ├─ GL2 miss high + EA DRAM BW low + GL2/EA stall high?
│   │   └─ CANDIDATE: a GL2 channel / NPS / fabric / IO-GMI / target-routing
│   │      effect rather than raw HBM bandwidth. Requires channel-distribution
│   │      evidence and the actual NPS mode before it is more than a candidate.
│   └─ EA per-target shows Host/PCIe/remote instead of expected HBM?
│       └─ CANDIDATE: a non-HBM target is being exercised. See "HBM vs Remote
│          Target" below for the possible causes — the counter does not choose
│          among them.
├─ GL2C hit rate high + EA DRAM BW low?
│   └─ CANDIDATE: the working set is largely GL2-resident. This is consistent
│      with good reuse; it does not establish that memory is not a limiter,
│      because a high hit rate can coexist with a latency- or throughput-bound
│      cache path.
├─ GL2A stall high?
│   └─ CANDIDATE: contention ahead of the cache channels. Multi-XCD sharing is
│      one possible source among several.
├─ GL2C pipeline stall/triage high?
│   └─ CANDIDATE: a GL2C-internal resource (pipeline, LFIFO, tag lookup) is
│      recording stall cycles. Report those cycles in their native unit
│      (`mi400-attribution-rules` §2); do not convert them to time lost.
└─ GL2 hit rate OK + EA BW OK but latency still high?
    └─ CANDIDATE: return-path backpressure. Check GL1/GLARB
       (see `mi400-pattern-return-backpressure`).
```

**Standing rules for every leaf.**

1. A stall counter is a **Recorded Local Stall** in its native unit — never a
   wall-time loss and never a percentage of a metric from another block.
2. A cache hit rate and a bandwidth figure from **different profiling passes**
   are cross-pass and were never observed together.
3. "Not X" is not established by "Y is high". Ruling out an alternative requires
   evidence about that alternative.

## GL2 Cache Facts

| Property | Value |
|----------|-------|
| Channels per AID | 96 |
| Sets per channel | 256 |
| Ways per set | 16 |
| Cache line | 256 B |
| Capacity per channel | 1 MB |
| Package total | 192 MB (cited) |
| LFIFO size | 512 entries |

*Evidence: GLXSS P7, Perfmon P4, P9.*

**Uncertainty**: GLXSS says 96 channels/4 XCD; Perfmon says 96 GL2C/AID. Do not collapse into uniform-cache assumption.

## GL2A Hash / NPS Impact

GL2A hash (`chHash[12:11]`) plus NPS mode determines channel routing:

- **NPS1**: hash[12:11] → 4-way mapping.
- **NPS2**: hash[12:11] merged cells.
- **NPS4**: High channel bit range-select + low hash.
- **NPS8**: HBM range mapping as shown in GLXSS P17.

*Evidence: GLXSS P17 (prior-session visual). NPS configuration is runtime/system-specific; do not assume universal partition layout.*

If GL2 channels are imbalanced, check:
1. NPS configuration matches data layout intent.
2. Global address distribution (tensor base, stride, CTA base).
3. Whether hash disable options exist (when disabled, `chHash[12:11] = PA[12:11]`).

## HBM vs. Remote Target

EA per-target bandwidth categories (Perfmon P12):

| Target | Typical Latency | Bandwidth Characteristic |
|--------|----------------|-------------------------|
| HBM | Lowest | Highest BW, local |
| Host CPU | High | PCIe/IF limited |
| PCIe | High | Device-to-host |
| Remote Node | Very high | XGMI/UALink across sockets |
| Remote Memory in Node | Very high | Remote HBM access |

**Non-HBM target observed**: If EA per-target BW shows Host/PCIe/Remote instead
of the expected HBM, **possible causes include** — and the counter does not
choose among them:

1. Allocation policy placed the buffer on a non-local target (NUMA binding,
   allocation flags, or the allocator's default).
2. Page migration moved pages away from the local device after allocation.
3. The access is *intentionally* remote or host-resident by design (staging
   buffer, host-visible output, peer-to-peer exchange).
4. The addresses fall outside the expected partition under the active NPS mode,
   so routing sends them to a different target than intended.
5. Fine-grained / coherent memory semantics force traffic past HBM.
6. A counter-attribution effect: the per-target breakdown is itself an unbound
   coverage family, so the target labelling is **desired**, not verified.

**To discriminate**, additional evidence is required: the allocation call and
its flags, the NUMA/partition topology in force, the NPS mode, and a
same-pass per-target breakdown. **"Data placement is wrong" is a conclusion, not
an observation**, and must not be emitted from the counter pattern alone.

## PMC Observables

| Counter Family | What It Tells You |
|----------------|-------------------|
| GL2A arbitration latency/stall | Multi-XCD contention |
| GL2C hit/miss | Cache effectiveness |
| GL2C pipeline stall/triage | Internal GL2C resource pressure |
| GL2↔EA DRAM BW | HBM bandwidth utilization |
| EA–DF BW per target | Where data is going (HBM vs. remote) |
| IO/GMI/DRAM stall | Target-type stall breakdown |

*Evidence: Perfmon P14, P24–P26. P25 and P26 are image-only. All event selectors are unbound.*

## Candidate Mitigations

Each entry is an experiment to run **against a candidate interpretation**, not a
prescription that follows from a counter reading.

1. **DRAM traffic is a candidate contributor**: reduce data footprint, improve
   cache reuse, raise arithmetic intensity — then re-measure end-to-end and
   check whether the delta matches the predicted traffic reduction.
2. **GL2 channel imbalance is a candidate**: review NPS mode against data
   layout intent, and the global address distribution (tensor base, stride, CTA
   base). Verify with a channel-distribution measurement, not by assumption.
3. **A non-HBM target is being exercised**: see the discrimination list above
   before changing anything.
4. **GL2A contention is a candidate**: examine workgroup distribution across
   XCCs. Multi-XCC sharing is one possible source, not the only one.
5. **GL2C pipeline stall cycles are recorded**: examine temporal locality.
   **Streaming/non-temporal data is expressed through the `SCOPE` and
   temporal-hint (`TH`) fields, and through the direct-copy paths** — see the
   correction immediately below.

### Correction — `NV` is NOT a cache-bypass control

> **`NV` means NON-VOLATILE. `nv=1` is not a cache bypass and never was.**
> An earlier revision of this page recommended "cache bypass (`nv=1`) for
> streaming data". That was wrong on the semantics of the bit.

What `NV` actually is, per `mi400-cache-scope-temporal-hints` §3 (SPG §4.2.2):

- There is an **`ISA.NV` bit** on the request and a **cache `TAG.NV`** bit on the
  line. `NV` marks data as *non-volatile* — data the program asserts will not be
  changed by another agent.
- Its effect is on **fine-grain acquire/release (WB/INV) operations**:
  *"they only impact cache blocks with `TAG.NV == 0`."* Marking data `NV`
  therefore lets it **survive** invalidations — **`NV` is not a cache-bypass
  mechanism**, and calling it the *opposite* of a bypass generalises beyond what
  the source supports. `NV` and bypass are **different dimensions**: `NV`
  controls **WB/INV retention semantics**; bypass controls **whether a cache
  allocates on miss**. They are not mutual opposites and they are not the same
  thing.
- The source's own framing: *"'Volatile' is the safer mode; non-volatile is a
  **performance optimization**."*
- There is a **trap**: an `NV=0` request hitting an `NV=1` line is reported as a
  **Miss**, and *"if the same address is referenced as NV=1 and as NV=0, the
  cache records it as NV=0."* Mixing NV and non-NV access to the same address
  converts hits into misses and permanently demotes the line. **Mark an
  allocation `NV` uniformly across the whole dispatch, or not at all.**

**Where to look instead for streaming / bypass-like behaviour:**

| Intent | Correct mechanism | Reference |
|---|---|---|
| Control which cache level may complete an operation | **`SCOPE`** field and its forwarding rule | `mi400-cache-scope-temporal-hints` §1, §1.1 |
| Express temporal locality / streaming intent | **`TH[2:0]` temporal hints**, incl. the L2 prefetch codes | `mi400-cache-scope-temporal-hints` §2, §2.3 |
| Move data without polluting the normal path | **direct-copy** conditions (async front-end vs TDM front-end — **two different rule sets, do not merge**) | `mi400-async-multicast-paths` §2, §2.1–2.3 |
| Mark data as surviving WB/INV | `NV` — a **retention** optimization, not a bypass | `mi400-cache-scope-temporal-hints` §3 |

**Note on withheld content**: the `TH[2:0]` → GL2 encoding table (printed 62)
is deliberately not published in this pack. The `TH` **code values** remain
unpublished; the mechanism is described in prose on the referenced page.

## Cross-links
- GL2/EA hardware: see `mi400-gl2-ea`
- Return backpressure: see `mi400-pattern-return-backpressure`
- PMC strategy: see `mi400-technique-pmc-strategy`
- SoC topology: see `mi400-soc-topology`
- **`SCOPE` / `TH` / `NV` semantics: see `mi400-cache-scope-temporal-hints`**
- **Direct-copy and async paths: see `mi400-async-multicast-paths`**
- **Claim-strength discipline for every leaf above: see `mi400-attribution-rules`**
- Claim phrasing and the high-traffic-is-not-a-bottleneck rule: see `mi400-attribution-rules` §6.2