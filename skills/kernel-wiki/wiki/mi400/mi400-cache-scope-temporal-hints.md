---
{
  "id": "mi400-cache-scope-temporal-hints",
  "title": "MI400 Cache SCOPE, Temporal Hints and Non-Volatile Access — Performance Semantics",
  "type": "hardware",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "cache",
    "scope",
    "temporal-hint",
    "non-volatile",
    "write-ack",
    "prefetch",
    "coherence",
    "invalidate",
    "writeback"
  ],
  "ip_blocks": [
    "TCP",
    "GL0",
    "GL1C",
    "GL2C",
    "SQC",
    "UTCL0",
    "UTCL1"
  ],
  "sources": [
    "spg-mi400"
  ],
  "related": [
    "spg-performance-index",
    "mi400-scalar-pipeline",
    "mi400-memory-ordering-barriers",
    "mi400-async-multicast-paths",
    "mi400-lds-gl0",
    "mi400-pattern-translation",
    "mi400-corrections-ledger",
    "spg-mi400"
  ]
}
---

# MI400 Cache SCOPE, Temporal Hints and Non-Volatile Access

Created in **Batch 2** from SPG **§4.2.1** (printed 60–63 / physical 69–72) and **§4.2.2**
(printed 64 / physical 73), both marked `NOT-REVIEWED` after Batch 1.

These two sections were classified **RELEVANT-PERF** in the Batch-2 triage because they
contain the only SPG statements that tie an *ISA-encodable bit* to a *cache-hierarchy
traversal cost*.

**Confidence: `source-reported`.** Chapter 4 does not inherit the §5 estimate hedge, but
nothing here is measured.

---

## 1. The SCOPE field — where an operation is allowed to complete

> "Scalar and Vector memory instructions contain two fields that control **cache scope**
> (which level of cache to hold the data), and a **temporal-hint** to suggest how soon data
> might be reused."
> "The ISA `SCOPE` bits correspond to the 4 cache levels and indicates whether a given cache
> can do an operation **locally** or whether it needs to **forward the operation to a next
> level** in the cache hierarchy to complete the operation at the desired scope (coherence
> domain)."
> — §4.2.1, printed 60 (physical 69)

| # | Name | Meaning (verbatim) |
|---|---|---|
| 0 | `WGP` | "WGP (Work-group) Scope — coherent among all VMEM threads in a WGP (work-group)" |
| 1 | `SE` | "Shader Engine — coherent among all clients (threads) sharing a SE-cache" |
| 2 | `DEV` | "Device — coherent among all threads on the same device" |
| 3 | `SYS` | "System" |

### 1.1 The forwarding rule — the performance core of §4.2.1

> "At each level of the cache hierarchy:
> • **If the ISA.scope <= Cache-scope**
>   ◦ Reads can **hit into the cache**
>   ◦ Writes into the cache and **transaction is acknowledged from this level of cache**
>   ◦ Read-modify-write operations can occur **locally in this cache**"
> — §4.2.1, printed 60

**Restated as a cost model, using only the source's own words**: `SCOPE` selects the
*shallowest* cache level allowed to acknowledge. A larger `SCOPE` forces the request further
down the hierarchy before it can be acknowledged. **The source states the traversal, not its
cost in cycles. No latency number for any scope is given anywhere in §4.2.1, and none is
supplied here.**

### 1.2 The one explicit performance statement in §4.2.1 (verbatim)

> "…be returned early (as soon as the write to the CU$/WGP$ occurs, but before the next level
> cache acknowledges). **This can improve performance of spill/fill which does not need to be
> device-level coherent.** When `SCOPE==Device` (if the SE is not configured to be a device)
> or `SCOPE==System`, the write goes to the **DF** and write-ack propagates back from there."
> — §4.2.1, printed 61–62 (physical 70–71)

| Write scope | Where the ack comes from | Stated effect |
|---|---|---|
| ≤ WGP / SE (as configured) | **CU$/WGP$**, early | "can improve performance of spill/fill" |
| `DEV` (when SE ≠ device) or `SYS` | **DF** (Data Fabric) | ack propagates back from DF |

**Actionable and low-risk**: scratch spill/fill traffic is private to the wave and does not
need device coherence. Encoding it at the narrowest legal scope lets the write-ack return
from the WGP$ instead of the DF. This is the source's own recommended use.

### 1.3 WB / INV behaviour by scope

From the §4.2.1 acquire/release rules and the accompanying scope table:

> "• Else If **WB** op and `ISA.SCOPE <= CACHE_SCOPE` ◦ **NOP** – no flush is required, wb op
>   is not forwarded to next level of hierarchy"
> "• Else If **INV** op and `ISA.SCOPE <= CACHE_SCOPE` ◦ **NOP** – no invalidate is required"

| ISA scope | CU$ / WGP$ action |
|---|---|
| `0-WGP` | **NOP** |
| `1-SE` | `wb` / `wbinv` / `inv` |
| `2-DEV` | `wb` / `wbinv` / `inv` |
| `3-SYS` | `wb` / `wbinv` / `inv` |

> "**Scopes 1, 2 and 3: The CU$ is not implemented as write-back, so the 'WB' aspect is really
> NOP for CU-cache.**" (stated twice on the page — IMAGE-VERIFICATION not required, the
> repetition is in the text layer)
> "**WB/INV with scope==0: SQ sends these to TEX, and in TEX they have no effect (but still
> return 'done').**"
> — §4.2.1, printed 63–64 (physical 72–73). *(Locator widened in Phase 2 review: the "CU$ is not implemented as write-back" sentence is on printed 63; the "WB/INV with scope==0" sentence is on printed 64.)*

**Performance consequence**: a `scope==0` WB/INV is **not free**. It is still issued to TEX
and still returns "done", i.e. it costs an issue slot and a dependency-counter round trip
(`GLOBAL_INV` increments `LOADcnt`; `GLOBAL_WB`/`WBINV` increment `STOREcnt` — see
`mi400-dependency-counters`) while having **no cache effect at all**. Emitting
scope-0 cache maintenance is pure overhead.

### 1.4 Atomic allocate-on-miss at intermediate scope

> "• `CACHE_SCOPE = 1` // the cache is less than the scope of the op
> For the above case the cache at `CACHE_SCOPE == 1` **can allocate a cache block on a miss and
> initialize it to the source operand of the atomic op** (instead of forwarding). For
> subsequent add atomic operations it …"
> — §4.2.1, printed 63 (physical 72). *(Corrected in Phase 2 review from "printed 62".)*

An intermediate cache may **absorb** a stream of atomics locally rather than forwarding each
one. This is the mechanism by which same-address atomic contention can be cheaper than the
naive "every atomic goes to GL2" model. **The source describes the capability, not its rate,
and gives no aggregation window.** Not quantified here.

---

## 2. Temporal hints (`TH`) and prefetch semantics

### 2.1 Speculative versus non-speculative prefetch (verbatim)

> "**Speculative Prefetch**: the address is **not known to be valid**. It first attempts to
> translate the address from logical to physical (UTC-L0). **If this translation fails, the
> request is silently dropped with no errors reported to the wave or host, and no data
> prefetch occurs, and the translation request is not forwarded to the UTC-L1.** If the
> address translation succeeds, data is prefetched into the cache (again, with no errors
> reported)."
>
> "**Non-Speculative Prefetch**: the address **is known to be valid** by the user. It first
> attempts to translate the address from logical to physical (UTC-L0). **If this translation
> fails, it requests to the UTC-L1 and L2, and can even attempt a page-table walk.** If that
> succeeds, it goes on to prefetch data. **If the page-table walk returns an error, the host is
> notified of the error** but the wave does not receive an error."
> — §4.2.1, printed 62 (physical 71). *(Narrowed in Phase 2 review from "printed 62–63": both paragraphs are wholly on printed 62.)*

| Mode | UTC-L0 miss behaviour | Cost profile | Risk |
|---|---|---|---|
| **Speculative** | silently dropped, **not forwarded to UTC-L1** | cheap; bounded by UTC-L0 | prefetch simply does not happen |
| **Non-speculative** | escalates to UTC-L1, L2, **page-table walk** | expensive; unbounded | **host notified on error** |

**This is the single most important operational distinction in §4.2.1.** A speculative
prefetch on a cold TLB entry does nothing at all — which is precisely the case where you
wanted it most. Conversely a non-speculative prefetch on a bad address is a
process-visible fault path.

### 2.2 The CU-scope exception (verbatim, including its own justification)

> "**Prefetches to CU-scope are treated as non-speculative**, as are loads, stores and atomics.
> This 'CU scope is non-speculative' is because **we did not have time to fix the problem of
> TCP having to deallocate the CL if the prefetch was dropped on UTCL0 miss** (it was high
> scope to do for MI450 from VMEM). For GL2, it does not allocate a CL in the first place so
> it was easier for VMEM."
> — §4.2.1, printed 62 (physical 71). *("it was high scope to do" is verbatim.)* *(Page corrected in Phase 2 review from "printed 63".)*

**You cannot get speculative-prefetch semantics at CU scope on MI450.** Requesting a
CU-scope prefetch of an address you are not certain is mapped exposes you to the
non-speculative fault path described above. This is an acknowledged
implementation shortfall, not a design intent — recorded as **C21** in
`mi400-corrections-ledger`.

### 2.3 L2 prefetch

> "**L2 Prefetch (`GLOBAL_PREFETCH_B8` with `SCOPE > CU`)**" with a `TH[2:0]` → "Meaning of TH
> with Prefetch" → "TH code sent to GL2" mapping table.
> — §4.2.1, printed 62 (physical 71). *(Corrected in Phase 2 review from "printed 63".)*

**The `TH[2:0]` → GL2-code mapping table is NOT transcribed here.** It is a 3-column table
whose row/column association was **not** visually confirmed, and a mis-assigned temporal hint
would be a substantive error.

> **VISUAL-VERIFICATION-PENDING: §4.2.1 `TH[2:0]` → "TH code sent to GL2" prefetch mapping table
> at printed 62 (physical 71).**
> **Status: ACTIVE — but WITHHELD BY DELIBERATE, STANDING DECISION, not backlog.**
> **Load-bearing: NO.** No `TH` code value is published anywhere in this pack, so no conclusion
> on any page depends on it. Rendering it would create a transcription obligation for an encoding
> table whose authority (`ISA Cache Scope Policy Control.docx`) is **unavailable** for
> cross-check. See `PENDING_VISUAL_REVIEW.md` (Batch 3, "WITHHELD — DELIBERATE, PERMANENT for
> this pass") and `REQUIRED_EXTERNAL_SOURCES.md` §1 row 4. **No TH code value is published.**
>
> *Note: the page citation was corrected from printed 63 to printed 62 in Phase 2;
> `PENDING_VISUAL_REVIEW.md` still lists this item under the old "printed 63 / physical 72".*

---

## 3. Non-volatile (`NV`) memory access — §4.2.2

### 3.1 What it is for (verbatim)

> "There are however memory allocations which are **'constant' for the entire duration of a
> shader kernel dispatch** which is generally only appropriate to operate on for
> acquire/release at coarser grain dispatch barrier granularity and **would be undesirable to
> flush from caches at fine-grain acquire/release granularity**. Such memory allocations might
> include thread private memory (not shared w/ other threads), read-only resources, etc.
> **An optimization can be to mark 'constant' data like this as 'NV' (Non-Volatile) in cache
> such that fine-grain acquire/release operations do not flush/inv such lines in the cache.**"
> — §4.2.2, printed 64 (physical 73)

> "**'Volatile' is the safer mode; non-volatile is a performance optimization.**"
> — §4.2.2, printed 64

**This is the source explicitly labelling a bit as a performance feature with a correctness
cost.** It is the cleanest safe/fast trade-off documented in Chapter 4.

### 3.2 The mechanism

> "There is an **ISA.NV bit** to indicate non-volatile memory accesses, and a **cache TAG.NV
> bit** which is the status of an allocated cache block in cache. … Then when fine-grain
> acquire/release ops (WB or INV ops) occur, **they only impact cache blocks with
> `TAG.NV == 0`.** If an implementation doesn't have `TAG.NV`, then all cache blocks are
> treated as `TAG.NV == 0` for those fine-grain acquire/release (WB/INV) operations."
> — §4.2.2, printed 64

Cache behaviour on an address hit (verbatim table, first rows):

| Request NV | Tag NV | Result |
|---|---|---|
| 0 | 0 | **Hit** |
| 0 | 1 | **Miss** — "Requested cache line sets `Tag.NV=0`" |
| 1 | 0 | **Hit** |

> "**If the same address is referenced as NV=1 and as NV=0, the cache records it as NV=0.**"
> — §4.2.2, printed 64

> "• **It isn't safe to re-use an NV=1 allocated line by an NV=0 request** since it may have
>   been missed by an earlier wb/inv op w/ NV=0 so should re-read the line, and then set NV=0
>   for the line.
> • **It is safe to re-use an NV=0 allocated line by an NV=1 request**, but the line remains
>   NV=0.
> This is because **WB/INV ops with NV=0 only touch NV=0 lines, but WB/INV ops with NV=1 touch
> all lines.**"
> — §4.2.2, printed 64

### 3.3 The performance trap in this rule

The `NV=0` request hitting an `NV=1` line is reported as a **Miss** (row 2 of the table
above) even though the address is resident. **Mixing NV and non-NV accesses to the same
address therefore converts hits into misses and demotes the line permanently to `NV=0`,
losing the optimisation for every later reader.** The source states both facts (the forced
miss, and "the cache records it as NV=0") but does not draw the conclusion. Labelled
`inferred`.

**Rule of thumb supported by the source**: mark an allocation `NV` **uniformly across the
whole dispatch, or not at all.** Partial NV marking is worse than none.

### 3.4 Which caches hold clean data

> "The I$, K$ and WGP$ hold **clean data only**." — §4.2.2, printed 64

Consistent with §4.2.1's "the CU$ is not implemented as write-back". **Two sections agree.**

---

## 4. What this page deliberately does **not** claim

- **No latency or bandwidth figure for any scope.** §4.2.1 contains none.
- **No `TH[2:0]` code values.** Pending visual review.
- **No mapping of `SCOPE` onto the GLXSS die topology** (`GLARB`/`GL2R`/`GL2A`). §4.2.1 names
  cache *scopes*, not the GL2 sub-block micro-topology; see `SEMANTIC_VERIFICATION.md` §V8.
- **No PMC binding.** `SCOPE`, `TH` and `NV` are ISA encoding fields, not Perfmon events.
  No counter is named for scope-forwarding, NV demotion or prefetch drops.

---

## 5. Coverage gaps this section confirms

| Gap | Evidence |
|---|---|
| No counter for **prefetch dropped on UTC-L0 miss** | §4.2.1 says the drop is "**silent**, with no errors reported to the wave or host" |
| No counter for **NV→non-NV line demotion** | §4.2.2 describes the demotion; names no observable |
| No counter for **scope-forced forwarding** | §4.2.1 describes the forwarding decision; names no observable |

Added to the confirmed-coverage-gap list in `mi400-technique-pmc-strategy`.
**No records were fabricated to fill them.**

---

## 6. Provenance

| Field | Value |
|---|---|
| Source page | `spg-mi400` |
| Sections | §4.2.1 "Cache Controls: SCOPE and Temporal-Hint" · §4.2.2 "Volatile and Non-Volatile Memory Access" |
| Printed pages | 60–63 · 64 |
| Physical pages | 69–72 · 73 |
| Confidence | `source-reported`, except §3.3 (`inferred`) |
| Visual verification | **not image-verified.** The `TH[2:0]` prefetch table is explicitly **withheld** pending visual review. Everything published above is prose or a 3-column table whose association is unambiguous. |
| Cited-but-unavailable | `//gfxip/gfx12/doc/architecture/system/CacheScopePolicyControl/ISA Cache Scope Policy Control.docx` |
| Measurement claims | **none** |
| PMC bindings derived | **none** |
