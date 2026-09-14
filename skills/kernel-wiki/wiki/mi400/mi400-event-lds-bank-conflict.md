---
{
  "id": "mi400-event-lds-bank-conflict",
  "title": "Event: TX_PERF_SEL_VMW_LDS_BANK_CONFLICT (TCP event 132, gfx1250)",
  "type": "counter",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "pmc",
    "event",
    "counter-semantics",
    "tcp",
    "lds",
    "bank-conflict",
    "cycles",
    "stall",
    "emulated",
    "gfx1250"
  ],
  "ip_blocks": [
    "TCP",
    "LDS",
    "GL0"
  ],
  "sources": [
    "mi400-sources-registry",
    "spg-mi400"
  ],
  "source_kind": "counter-definition-file",
  "source_locator": "mi_automation/meta/asic/MI450/pmc_config/counter_defs.yaml",
  "related": [
    "mi400-event-xdlmacc",
    "mi400-event-wmma-cycles",
    "mi400-attribution-rules",
    "mi400-technique-pmc-strategy",
    "mi400-pattern-lds-conflicts",
    "mi400-lds-gl0",
    "mi400-occupancy-resources",
    "mi400-instruction-throughput",
    "mi400-pmc-records",
    "mi400-corrections-ledger"
  ]
}
---

# Event: `TX_PERF_SEL_VMW_LDS_BANK_CONFLICT`

## 0. Catalog ID vs hardware event name

The KB catalog ID `MI400_LDS_BANK_CONFLICT` (in `data/pmc.json`, coverage family
`LDS`, `desired_metric_units: events`) is an **internal identifier** and is
`binding_status: unbound`, with `event_name = null` and `raw_units = null`.

`TX_PERF_SEL_VMW_LDS_BANK_CONFLICT` is a **hardware event name** in the `TCP`
block. **This page does not bind the catalog ID to the event name.** Note in
particular that the catalog record's `desired_metric_units` is `events`, whereas
this hardware event's unit is **cycles** — which is exactly the kind of mismatch
that makes an unconsidered binding wrong. `data/pmc.json` is unchanged
(SHA-256 `1EFD3E69FDD621BA43A08DBA84B1FDE179713EFA30F18BA248316773EE651601`).

## 1. Identity

| Field | Value |
|---|---|
| Hardware event name | `TX_PERF_SEL_VMW_LDS_BANK_CONFLICT` |
| Physical block | **`TCP`** (not `LDS`, not `SQ`) |
| Selector (event number) | **132** |
| Select register | `TCP_PERFCOUNTER0_SELECT` |
| Target architecture | `gfx1250` |
| Subsystem (workbook) | `TEX` |
| Tags | **`{emulated, C1}`** |

## 2. Verbatim source definition

From `mi_automation/meta/asic/MI450/pmc_config/counter_defs.yaml` (now also at
`skills/mi450-pmc-collect/counters/config.yaml`, same SHA-256),
**lines 17115–17123**, quoted byte-for-byte:

```yaml
  - name: TX_PERF_SEL_VMW_LDS_BANK_CONFLICT
    properties: []
    description: Number of cycles LDS0+LDS1 is stalled by conflicting bank addresses.
      {emulated, C1}
    definitions:
    - architectures:
      - gfx1250
      block: TCP
      event: 132
```

**Source file provenance**

| Field | Value |
|---|---|
| Path | `mi_automation/meta/asic/MI450/pmc_config/counter_defs.yaml` |
| SHA-256 | `8C40FC64ECB0B2A9709ADAAD696DFCF03E429776F069BAB352501AFDC2D18870` |
| Total lines | 45 543 |
| Lines quoted | 17115–17123 |
| In-repo copy | `skills/mi450-pmc-collect/counters/config.yaml` — same SHA-256, byte-for-byte identical. The `mi_automation/…` path above records where this file was obtained at provenance time; the in-repo copy makes it clone-resolvable. |

### 2.1 The per-row siblings

Lines 17124–17141 define the two per-row decompositions:

```yaml
  - name: TX_PERF_SEL_VMW_LDS_BANK_CONFLICT_ROW0
    properties: []
    description: Number of cycles LDS0 is stalled by conflicting bank addresses. {emulated,
      C1}
    definitions:
    - architectures:
      - gfx1250
      block: TCP
      event: 133
  - name: TX_PERF_SEL_VMW_LDS_BANK_CONFLICT_ROW1
    properties: []
    description: Number of cycles LDS1 is stalled by conflicting bank addresses. {emulated,
      C1}
    definitions:
    - architectures:
      - gfx1250
      block: TCP
      event: 134
```

Event 132 is `LDS0+LDS1`; events 133 and 134 are `LDS0` and `LDS1` separately.
**Adding 132 to 133 and 134 double-counts.** Collecting 133 and 134 together is
the way to see per-row imbalance.

A distinct, adjacent event exists at line 17142,
`TX_PERF_SEL_VMW_LDS_ADDR_CONFLICT` — **address** conflict, not **bank**
conflict. Do not substitute one for the other.

### 2.2 A derived metric in the same file references this event

Line 21265:

```
expression: reduce(TX_PERF_SEL_VMW_LDS_BANK_CONFLICT,max)/reduce(TX_PERF_SEL_VMW_VMW_BUSY,max)
```

Note the denominator is a **busy-cycle** counter, not an instruction count.
Recorded as a fact about the definition file; the `max` reduction makes it a
different quantity from an instance-summed ratio.

## 3. Classification label — workbook Master List

Row **6696** of 7 302 (`sheet_master_list.json`):

| Column | Value |
|---|---|
| `Subsystem` | `TEX` |
| `Block` | `TCP` |
| `Register` | `TCP_PERFCOUNTER0_SELECT` |
| `Num` | `132` |
| `Event` | `TX_PERF_SEL_VMW_LDS_BANK_CONFLICT` |
| `Architected` | `0` |
| `Validated` | **`Yes`** |
| `Disclosure` | **`PUBLIC`** |
| `Public Perfmon Candidates` | `PUBLIC` |
| `IP Arch Signoff & Date` | `Jeffrey Allan 12/12/25` |

Rows 6697 and 6698 carry the same metadata for `_ROW0` (132→133) and `_ROW1`
(134). Descriptions in the workbook are byte-identical to `counter_defs.yaml`,
so the two locators are **not independent evidence**.

## 4. Unit — the critical fact on this page

| Aspect | Value | Basis |
|---|---|---|
| Unit | **CYCLES** | **Confirmed** by the source text: *"Number of **cycles** LDS0+LDS1 is **stalled**"* |
| Not | conflicts | It does not count conflict *events* |
| Not | instructions | It does not count LDS instructions |
| Not | a percentage | It is an absolute cycle count with no denominator |
| Not | wall time | It is cycles in the TCP clock domain |

> **The unit is cycles. This event is NOT "conflict percentage of LDS
> instructions" and must never be reported as one.**

### 4.1 The specific arithmetic error this page exists to prevent

```
WRONG:  conflict_rate = TX_PERF_SEL_VMW_LDS_BANK_CONFLICT / <LDS instruction count>
```

That expression divides **cycles** by **instructions**. The unit of the result is
**cycles-per-instruction** — a *dimensionally legal* quantity, and a meaningful
one when correctly constructed: the average stall-cycle cost per LDS
instruction. The error is not in the dimensions. The error is in what the number
is then called.

- **It is NOT a "percentage of LDS instructions that conflicted."** That claim
  requires a *dimensionless fraction* with a bounded numerator. A single LDS
  instruction can contribute **many** stall cycles, so this quotient is **not
  bounded by 1** and cannot be presented as a percentage or a share.

A cycles-per-instruction cost metric is dimensionally valid. Its numerator and
denominator must be attributable to the same workload scope, with compatible
instance aggregation, and with collection windows or cross-run correspondence
explicitly justified. The cycles and instructions are different kinds of
quantities; a literal set-inclusion relation between them is not required.
Different physical counter blocks do not by themselves invalidate a ratio, but
their mapping cannot be assumed. Unless the cross-block aggregation and (for a
multi-pass capture) the cross-replay correspondence are established, the
numerical quotient can be calculated but is not a validated per-instruction
stall-cost metric.

A stall-time fraction is a different metric: cycles divided by relevant cycles.
Matching units alone is insufficient. A common clock basis, compatible time
window and instance aggregation, and a justified numerator/denominator
relationship without duplicate or overlapping counting are required. The
source-defined `reduce(...,max)/reduce(...,max)` formula in §2.2 is recorded as
a definition, not certified as computable from instance-summed exported
aggregates. Do not substitute a cycle denominator into the cost-per-instruction
metric and treat the two outputs as equivalent.

> **Missing-denominator rule.** If no `TCP` cycle-domain denominator (busy-cycle
> or total-cycle counter) is collected **in the same group**, any stall-fraction
> claim is an insufficient-evidence output, and the missing event name and block
> must be named explicitly. See `mi400-attribution-rules` §6.4.

## 5. Increment semantics

- **Cycle-accumulating stall counter.** It increments per cycle in which the
  LDS0+LDS1 path is stalled by conflicting bank addresses.
- **A stall, not an event.** One conflicting access pattern can hold the stall
  for many cycles; the counter reports the duration, not the incidence.
- **`{emulated}`** — not tagged deterministic. Do not describe it as an exact
  hardware cycle count.
- **`C1`** — a constraint marker carried verbatim from the definition. Its
  meaning is **not defined in any source available to this pack** and is
  recorded, not interpreted. Treat it as a signal that a collection restriction
  may apply and verify against the register spec before designing a pass.
- **Instance aggregation** across TCP instances is performed by the collection
  path; the divisor is not stated in the capture.

## 6. What this event CAN support

1. **A count of stall cycles attributable to LDS bank-address conflicts** in the
   TCP block over the collection window.
2. **A presence/absence determination.** A value of exactly 0 across every
   dispatch is a clean negative: no such stall cycles were recorded.
3. **A descriptive comparison of the same recorded event across
   configurations.** Two configurations collected under the same group **label**
   are still separate executions, processes and time windows. A matching group
   ID establishes a shared collection-group label, not simultaneous collection
   or freedom from run-to-run effects. Raw values may be reported side by side
   with these scopes stated; doing so does not establish an isolated cause of a
   runtime difference.
4. **A per-row imbalance study**, if events 133 and 134 are collected instead.
5. **An input to a Recorded-Local-Stall statement** under
   `mi400-attribution-rules` §2 — reported in its native unit, with no
   conversion to wall-time loss.

## 7. What this event CANNOT support

1. **It cannot yield a conflict percentage of LDS instructions.** See §4.1.
2. **It cannot be converted to wall-time loss.** Stall cycles in one block are
   not automatically lost cycles at the kernel level: they may be fully hidden
   by other waves, by other work in the same wave, or by an unrelated dominant
   stall. Converting a stall-cycle total into microseconds "saved" is an
   end-to-end claim that this counter alone cannot fund.
3. **It cannot rank bottlenecks.** A non-zero value proves stall cycles existed,
   not that they mattered.
4. **A change from a large value to 0 between two builds does not by itself
   explain a performance difference.** Two builds typically differ in many
   factors at once; see `mi400-attribution-rules` §4.
5. **It does not identify the offending access pattern**, the array, the stride,
   or the instruction. No addressing information is carried.
6. **It does not distinguish bank conflict from address conflict** — that is
   `TX_PERF_SEL_VMW_LDS_ADDR_CONFLICT`, a different selector.

## 8. Runtime status

| Property | Value |
|---|---|
| `programming-verified` | **false** — no rocprofv3 `config.yaml` has been archived alongside a capture of this event; VMP arming unverified |
| `observed-in-capture` | **true** |
| `data/pmc.json` binding | **none created** |

### 8.1 Reading observed values

- Report per-dispatch raw values plus a dispersion figure (CV or min/max), never
  a median alone.
- A zero across every dispatch is a genuine zero only if the extraction path
  distinguishes zero from a missing field, **and** a positive control in the same
  block, same group, same pass reads non-zero
  (`mi400-attribution-rules` §6.1).
- Exact repetition across dispatches (CV = 0 %) is consistent with a fully
  deterministic access pattern. Any factorization of the raw value is an
  observation only; **no structural interpretation should be asserted.**

## 9. Collection constraints and windowability

- **Windowable**; no "Not windowed" marker. Contrast TCP event 131,
  *"Count of inflight UTCL0 requests. Not windowed."* (line 17109), which is a
  level-style counter in the same block.
- **`C1` constraint marker** — see §5. Verify against the register spec before
  relying on it in a mixed group.
- **Same-block denominator required for any rate.** Pair with a TCP busy-cycle
  counter **in the same group** if a utilization figure is wanted.
- **Do not sum 132 with 133/134.**
- **Not a `{level}` counter**; no `ACCUM_PREV` pairing.

## 10. Cross-references

- LDS conflict diagnosis pattern: `mi400-pattern-lds-conflicts`
- LDS/GL0 hardware and granularity: `mi400-lds-gl0`, `mi400-occupancy-resources`
- LDS throughput rates: `mi400-instruction-throughput` §4
- How to phrase a stall conclusion: `mi400-attribution-rules` §2
- Ratio and group design: `mi400-technique-pmc-strategy`
- Catalog-ID coverage records (all unbound): `mi400-pmc-records`
