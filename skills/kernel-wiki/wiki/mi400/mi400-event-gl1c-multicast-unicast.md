---
{
  "id": "mi400-event-gl1c-multicast-unicast",
  "title": "Events: GL1C_PERF_SEL_REQ_MULTICAST_256B and GL1C_PERF_SEL_REQ_UNICAST_128B (GL1C events 40 / 41, gfx1250)",
  "type": "counter",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "pmc",
    "event",
    "counter-semantics",
    "gl1c",
    "multicast",
    "unicast",
    "request-size",
    "logical-size",
    "cross-pass",
    "gfx1250"
  ],
  "ip_blocks": [
    "GL1C",
    "GL1A"
  ],
  "sources": [
    "mi400-sources-registry",
    "perfmon-mi400"
  ],
  "source_kind": "counter-definition-file",
  "source_locator": "mi_automation/meta/asic/MI450/pmc_config/counter_defs.yaml",
  "related": [
    "mi400-event-lds-bank-conflict",
    "mi400-attribution-rules",
    "mi400-technique-pmc-strategy",
    "mi400-gl1a-gl1c",
    "mi400-pattern-multicast",
    "mi400-pattern-gl1-hotspots",
    "mi400-async-multicast-paths",
    "mi400-pattern-gl2-hbm-remote",
    "mi400-pmc-records",
    "mi400-corrections-ledger"
  ]
}
---

# Events: `GL1C_PERF_SEL_REQ_MULTICAST_256B` / `GL1C_PERF_SEL_REQ_UNICAST_128B`

## 0. Catalog ID vs hardware event name

`data/pmc.json` carries the catalog IDs `MI400_GL1C_MULTICAST_BW`,
`MI400_GL1C_UNICAST_BW`, `MI400_GL1C_UNICAST_UTIL`,
`MI400_GL1C_MULTICAST_TIMEOUT`, `MI400_GL1C_MULTICAST_LATE_ARRIVAL` and
`MI400_GL1C_UNICAST_OUT_OF_BUF` — **6 coverage records against a 4-register
budget**, all `binding_status: unbound`, `event_name = null`.

`GL1C_PERF_SEL_REQ_MULTICAST_256B` and `GL1C_PERF_SEL_REQ_UNICAST_128B` are
**hardware event names**. **This page creates no binding.** In particular the
`*_BW` catalog IDs desire **bytes**, while these events count **requests** —
see §4. `data/pmc.json` SHA-256 is unchanged:
`1EFD3E69FDD621BA43A08DBA84B1FDE179713EFA30F18BA248316773EE651601`.

## D165 scoped measurement update

[Measured validation](mi450-pmc-measured-validation.md) links admitted safe Opus cluster experiments with actual full participant/payload and current host/epoch/config evidence. Logical multicast/unicast request fields respond to declared dose/mask/region patterns; e.g. D132 primary dose1/4/16 request counts tracked1/4/16, while D153 full/pair-mask request populations differed without a recorded downgrade. These measured responses do not certify physical byte transport, consumer amplification, unique selector wiring or every tracker mechanism; old raw-zero/timeout anomalies remain scoped historical records. No unsafe non-cluster mask test was used.

## 1. Identity

| Field | `..._REQ_MULTICAST_256B` | `..._REQ_UNICAST_128B` |
|---|---|---|
| Physical block | `GL1C` | `GL1C` |
| Selector (event number) | **40** | **41** |
| Select register | `GL1C_PERFCOUNTER0_SELECT` | `GL1C_PERFCOUNTER0_SELECT` |
| Target architecture | `gfx1250` | `gfx1250` |
| Subsystem / Block (workbook) | `CMM` / `GL1` | `CMM` / `GL1` |
| Determinism tag | *(none in the definition)* | *(none in the definition)* |

## 2. Verbatim source definitions

From `mi_automation/meta/asic/MI450/pmc_config/counter_defs.yaml` (now also at
`skills/mi450-pmc-collect/counters/config.yaml`, same SHA-256),
**lines 5236–5265**, quoted byte-for-byte — the full four-event family, because
the two named events cannot be read correctly in isolation from their siblings:

```yaml
  - name: GL1C_PERF_SEL_REQ_MULTICAST_128B
    properties: []
    description: Number of multicast requests with logical size 128B
    definitions:
    - architectures:
      - gfx1250
      block: GL1C
      event: 39
  - name: GL1C_PERF_SEL_REQ_MULTICAST_256B
    properties: []
    description: Number of multicast requests with logical size 256B
    definitions:
    - architectures:
      - gfx1250
      block: GL1C
      event: 40
  - name: GL1C_PERF_SEL_REQ_UNICAST_128B
    properties: []
    description: Number of unicast requests with logical size 128B
    definitions:
    - architectures:
      - gfx1250
      block: GL1C
      event: 41
  - name: GL1C_PERF_SEL_REQ_UNICAST_256B
    properties: []
    description: Number of unicast requests with logical size 256B
    definitions:
    - architectures:
      - gfx1250
      block: GL1C
      event: 42
```

**Source file provenance**

| Field | Value |
|---|---|
| Path | `mi_automation/meta/asic/MI450/pmc_config/counter_defs.yaml` |
| SHA-256 | `8C40FC64ECB0B2A9709ADAAD696DFCF03E429776F069BAB352501AFDC2D18870` |
| Total lines | 45 543 |
| Lines quoted | 5236–5265 (target events at 5244–5251 and 5252–5259) |
| In-repo copy | `skills/mi450-pmc-collect/counters/config.yaml` — same SHA-256, byte-for-byte identical. The `mi_automation/…` path above records where this file was obtained at provenance time; the in-repo copy makes it clone-resolvable. |

### 2.1 The file's own byte formula — and its scope

`counter_defs.yaml` lines 20656 and 20663/20684 declare:

```
expression: reduce(GL1C_PERF_SEL_REQ_UNICAST_128B,sum)*128 + reduce(GL1C_PERF_SEL_REQ_UNICAST_256B,sum)*256
expression: reduce(GL1C_PERF_SEL_REQ_MULTICAST_128B,sum)*128 + reduce(GL1C_PERF_SEL_REQ_MULTICAST_256B,sum)*256
```

Three things follow, and all three matter.

1. The multiplier is the **logical request size named in the event**, so the
   file itself treats the "256B"/"128B" in the name as the byte weight.
2. Each formula needs **both** members of its pair. A byte figure computed from
   `MULTICAST_256B` alone silently assumes `MULTICAST_128B == 0`. If the
   companion event is not collected, that assumption is untested and the byte
   figure must not be published.
3. The resulting quantity is **GL1C-side logical request bytes**. It is not HBM
   traffic, not DRAM bytes, and not bytes delivered — see §5.

## 3. Classification labels — workbook Master List

| | `..._MULTICAST_256B` | `..._UNICAST_128B` |
|---|---|---|
| Row | **1980** of 7 302 | **1981** of 7 302 |
| `Subsystem` | `CMM` | `CMM` |
| `Block` | `GL1` | `GL1` |
| `Register` | `GL1C_PERFCOUNTER0_SELECT` | `GL1C_PERFCOUNTER0_SELECT` |
| `Num` | `40` | `41` |
| `Architected` | `0` | `0` |
| `Validated` | **`Yes`** | **`Yes`** |
| `Disclosure` | **`PUBLIC`** | **`PUBLIC`** |
| `Public Perfmon Candidates` | `PUBLIC` | `PUBLIC` |
| `IP Arch Signoff & Date` | *(none)* | *(none)* |

Both are `Validated = Yes` / `Disclosure = PUBLIC`, but **neither carries an IP
Arch signoff**, unlike the SQ and TCP events documented in the sibling pages.
Descriptions are byte-identical to `counter_defs.yaml` — **not independent
evidence**.

## 4. Unit

| Aspect | Value | Basis |
|---|---|---|
| Unit | **requests** | **Confirmed**: *"**Number of** multicast/unicast **requests**"* |
| Qualifier | **with logical size 256B / 128B** | Stated in the definition |
| Not | bytes | Bytes require the §2.1 formula **and** its whole pair |
| Not | cache lines | No line-fill semantics are stated |
| Not | HBM bytes | Wrong level of the hierarchy entirely — see §5 |

## 5. Increment semantics — LOGICAL request-size events

> **These count LOGICAL request-size events, not physical HBM bytes.**

- The counter increments **once per request** whose *logical* size falls in the
  named bucket. "Logical size" is the definition's own word.
- **Multicast vs unicast** is a property of the **request path at GL1C**, not of
  the DRAM transaction that may eventually result.
- **Nothing downstream is implied.** A multicast request may hit in GL1C, hit in
  GL2, or miss to HBM. The counter is blind to which.
- **Amplification is not visible here.** How many consumers a multicast request
  serves is not counted by this event. See `mi400-async-multicast-paths` for the
  documented GL1 5-request merge cap, which is a *source-reported architectural
  limit*, not something these counters measure.
- **Byte accounting must not cross levels.** Comparing a GL1C logical-request
  byte figure against an EA/DRAM byte figure compares two different points in
  the memory hierarchy and will differ by cache hits, by write-allocate policy,
  and by request granularity. Any such comparison must be declared as a
  cross-level model, not a consistency check.
- **No determinism tag** appears in either definition. Neither `{deterministic}`
  nor `{emulated}` is asserted, so **neither may be assumed.** In practice these
  request counters are observed to be materially noisier across dispatches than
  the CV = 0 % SQ instruction counters, so always report dispersion alongside
  any value.

## 6. THE SAMPLING-WINDOW TRAP — different groups, different passes

> **`GL1C_PERF_SEL_REQ_MULTICAST_256B` (selector 40) and
> `GL1C_PERF_SEL_REQ_UNICAST_128B` (selector 41) are frequently placed in
> DIFFERENT counter groups, hence different profiler passes. When they are, they
> are NOT from the same sampling window.**

In a serial multi-pass capture each group is a separate replay of the workload.
Consequences when the pair is split across groups:

1. **Any multicast : unicast ratio, share, or percentage is cross-pass**
   (`same_pass: false`). The two numbers were never observed simultaneously.
2. **"100 % multicast" and "100 % unicast" are not measured fractions.** No pass
   contains both a numerator and a denominator. They are two separate
   observations placed side by side. This is the missing-denominator rule
   (`mi400-attribution-rules` §6.4): name the missing event and block.
3. **Cross-pass noise applies.** The two replays are different executions with
   independently varying conditions.
4. A **qualitative inversion** (one build multicast-dominant, another
   multicast-zero) can still be robust to cross-pass noise when the gap spans
   orders of magnitude. **The robustness then comes from the magnitude of the
   gap, not from the sampling design**, and must be stated that way.

The fix is a design change, not an analysis change: put all four request-size
events (39–42) in one group. See §9.

## 7. What these events CAN / CANNOT support

### CAN

1. **A count of GL1C requests in the named logical-size bucket.**
2. **A presence/absence determination.** Combo's multicast reading exactly 0 on
   4/4 dispatches is a clean negative for that event in that pass.
3. **A GL1C-side logical byte estimate**, *only* when both members of a pair are
   collected in the same pass and the result is labelled "GL1C logical request
   bytes".
4. **A distributional observation across two builds**, with cross-pass
   provenance stated.
5. **The multicast/unicast and 256 B/128 B labels come from the event names
   themselves**, not from an interpretation of counter semantics. That is a
   genuine strength and should be stated as such.

### CANNOT

1. **Cannot yield HBM or DRAM bytes.** Wrong hierarchy level.
2. **Cannot yield a multicast share/percentage when the pair is split across
   groups.** §6.
3. **Cannot confirm the actual per-request size.** 256 B and 128 B are known
   only from the names; unless a paired byte counter is collected, the physical
   size cannot be cross-checked.
4. **Cannot demonstrate a configurable "mode".** Nothing in the capture shows a
   mode register. A change in access pattern, address alignment or coalescing
   opportunity could shift which request path is exercised with **no
   configuration change at all**. The word "mode" does interpretive work the
   data does not fund.
5. **Cannot attribute a shift to a specific kernel or compiler decision.**
   Without source, disassembly, binary and a GL1/TDM configuration dump in the
   archive, any such attribution is a **CAUSAL-HYPOTHESIS**.
6. **A small non-zero value is not a quantity.** Single-digit raw values with a
   dispersion of tens of percent read as "**noise-level, effectively zero**",
   never as a request count.
7. **Cannot explain a multicast-timeout / multicast-request disagreement.**
   Non-zero `MI400_GL1C_MULTICAST_TIMEOUT` buckets alongside a multicast
   *request* counter reading exactly zero is a known, unresolved pattern: either
   the two cover different paths or one selector is mis-programmed. Whenever it
   appears it **weakens the "zero multicast" reading** and must be reported.

## 8. Runtime status

| Property | Value |
|---|---|
| `programming-verified` | **false** — no rocprofv3 `config.yaml` has been archived alongside a capture of these events; VMP arming unverified. The §7 item 7 timeout disagreement is live evidence that a mis-programming possibility cannot be excluded |
| `observed-in-capture` | **true**, both events |
| `data/pmc.json` binding | **none created** |

### 8.1 Reading observed values

- Report per-dispatch raw values with a median **and** a dispersion figure.
  These counters are not tagged deterministic and are observed to vary between
  dispatches.
- A zero reading is a clean negative only with a same-block, same-group
  positive control (`mi400-attribution-rules` §6.1).
- **Events 39 (`..._MULTICAST_128B`) and 42 (`..._UNICAST_256B`) are commonly
  omitted from a group.** When either is missing, neither byte formula of §2.1
  can be evaluated — say so explicitly rather than substituting a partial sum.

## 9. Collection constraints and windowability

- **GL1C register budget is 4 counters TOTAL** — *not* 4 unicast + 4 multicast.
  See `mi400-gl1a-gl1c` and `mi400-pmc-records`. All four request-size events
  (39–42) can in principle occupy the whole GL1C budget in one pass, which is
  the correct design if byte formulas are wanted.
- **Windowable**; no "Not windowed" marker.
- **To avoid the cross-pass defect**: place events 39, 40, 41, 42 in the
  **same** group. That makes the byte formulas evaluable and the multicast share a real
  same-pass fraction.
- **Instance aggregation** across GL1C instances is done by the collection path;
  the divisor is typically not stated in the profiler output.
- **Do not mix** these GL1C request counters with EA/DRAM byte counters in a
  single "bandwidth" statement without declaring the hierarchy-level change.

## 10. Cross-references

- GL1A/GL1C block and counter budget: `mi400-gl1a-gl1c`
- Multicast diagnosis patterns: `mi400-pattern-multicast`, `mi400-pattern-gl1-hotspots`
- Multicast mask/timeout and the 5-way merge cap: `mi400-async-multicast-paths`
- Downstream GL2/HBM diagnosis: `mi400-pattern-gl2-hbm-remote`
- How to phrase these observations: `mi400-attribution-rules`
- Group and ratio design: `mi400-technique-pmc-strategy`
- Catalog-ID coverage records (all unbound): `mi400-pmc-records`
