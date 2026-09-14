---
{
  "id": "spg-performance-index",
  "title": "SPG Performance Topics — Private Entry Index",
  "type": "technique",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "index",
    "entry",
    "spg",
    "performance",
    "navigation",
    "shader",
    "occupancy",
    "latency",
    "throughput",
    "tdm",
    "cross-index"
  ],
  "ip_blocks": [
    "SQ",
    "SQG",
    "SPI",
    "SP",
    "LDS",
    "TDM",
    "TCP",
    "GL0"
  ],
  "sources": [
    "spg-mi400"
  ],
  "related": [
    "mi400-sources-registry",
    "mi400-issue-arbitration",
    "mi400-gpr-banking",
    "mi400-dependency-counters",
    "mi400-valu-coexec",
    "mi400-instruction-throughput",
    "mi400-instruction-latency",
    "mi400-occupancy-resources",
    "mi400-memory-ordering-barriers",
    "mi400-async-multicast-paths",
    "mi400-pattern-spg-stalls",
    "mi400-tdm-programming",
    "mi400-tdm-sync",
    "mi400-corrections-ledger",
    "mi400-technique-pmc-strategy",
    "mi400-pmc-records",
    "mi400-ecc-reliability",
    "mi400-valu-performance-classes",
    "mi400-scalar-pipeline",
    "mi400-cache-scope-temporal-hints",
    "mi400-wmma-hazards",
    "mi400-event-xdlmacc",
    "mi400-event-wmma-cycles",
    "mi400-event-lds-bank-conflict",
    "mi400-event-gl1c-multicast-unicast",
    "mi400-event-accum-prev-level",
    "mi400-attribution-rules",
    "mi400-trace-att-sqtt",
    "matrix-efficiency-metrics"
  ]
}
---

# SPG Performance Topics — Private Entry Index

Entry point for MI400 Shader Programming Guide performance material.
**Private pack only** — this page is not part of the public corpus and is not
referenced from public `queries/`.

## Source and page-number convention

| Field | Value |
|-------|-------|
| Source page | `spg-mi400` |
| Locator | `MI400_Shader_Programming.pdf` |
| SHA-256 | `fcfcdb92beda8854b398b1d54c62625f1d8d40d9c8bcc887fae1c771b2d1c0fc` |
| Build tag | `main:1d601ac1` |
| Physical PDF pages | **348** |
| Printed body pages | **1–339** (physical 10–348) |
| Frontmatter | printed **i–ix** = physical 1–9 |
| Mapping | `printed = physical − 9` |

Every citation on every page below is written as
**`§section, printed P (physical P+9)`**. Do not conflate the two numbers.

> **Source-wide hedge (§5 preamble, printed 212 / physical 221)**, quoted verbatim:
> *"Performance metrics in this chapter are estimates and are not guaranteed to be maintained
> in any specific scenario. Performance tuning advice may benefit certain use cases and not
> benefit others."*
> Everything derived from Chapter 5 inherits this hedge. All such values are
> **source-reported vendor estimates**, never measurements.

> **MI400 is wave32-only.** §5 preamble, printed 212: *"MI400 does not support wave64 so
> ignore any comments about wave64 operation in this or subsequent chapters."* Wave64 columns
> that still appear in §5.7.9 tables are **inherited text**, not MI400 facts.

## Reading chain (instruction → resource → stall → PMC → hypothesis → experiment → source)

```
mi400-instruction-throughput   (what rate is achievable)
        │
        ├─→ mi400-valu-coexec         (VALU/WMMA pipes, co-execution, derate fuses)
        ├─→ mi400-gpr-banking         (VGPR/SGPR banks, source cache — why you miss the rate)
        └─→ mi400-occupancy-resources (VGPR/SGPR/LDS/waveslot/barrier budgets — how much
                                       independent work exists to hide the latency)
                    │
                    ▼
mi400-instruction-latency      (how long the dependent gap actually is)
                    │
                    ▼
mi400-dependency-counters      (which counter stalls you, and why it is NOT a PMC)
                    │
                    ├─→ mi400-memory-ordering-barriers  (cross-wave/class ordering, barriers)
                    └─→ mi400-async-multicast-paths     (async/cluster/direct-copy data paths)
                    │
                    ▼
mi400-pattern-spg-stalls       (symptom → hypothesis → controlled experiment)
                    │
                    ▼
mi400-pmc-records  +  mi400-technique-pmc-strategy   (observable PMC families — ALL unbound)
                    │
                    ▼
spg-mi400                      (primary source)
```

## Page directory

### Execution microarchitecture
| Page | Covers | SPG sections (printed pp) |
|------|--------|---------------------------|
| `mi400-issue-arbitration` | Per-SIMD instruction arbiter, issue classes, internal ops, clauses, wave priority, co-issue, instruction fetch/prefetch/preload, EXEC==0 skipping, branches | §5.1 (212–213), §5.2 (213–215), §5.3.3 (220–221), §5.3.7 (226), §5.4–5.5 (226–227), §5.7.1–5.7.2 (231–232), §3.2.2.1 (29), §2.5 (26) |
| `mi400-gpr-banking` | VGPR 4-bank/2-sub-bank layout, SGPR 8-bank layout, 4-entry source cache with 3 read ports, read/write priority order, forwarding, invalidation | §5.3.2 (219–220), §5.7.9.1 (240) |
| `mi400-valu-coexec` | Main/trans/XDL pipelines, depth and waitstates, VOPD dual-issue, co-execution `I`/`X` slots, WMMA hazard rule, VGPR power/write reduction, reduced-rate fuses | §5.3.5 (221–224), §5.6 (227–229), §5.7.5 (233–235), §4.3.7.1 (86) |

### Rates and timing
| Page | Covers | SPG sections (printed pp) |
|------|--------|---------------------------|
| `mi400-instruction-throughput` | Repeat-rate tables (SALU/SMEM, VALU/WMMA, LDS, buffer/global), VMEM bus rates, coalescing to 4 probes, LDS atomic unit counts, message-bus limits | §5.3.6 (224–226), §5.7.4–5.7.8 (232–238) |
| `mi400-instruction-latency` | Waitstate/latency table by wait-counter, SALU 2-stage forwarding, SALU→SMEM ~8-cycle gap, barrier latencies, memory latency rows, sources of variability | §5.3.4 (221), §5.7.9 (238–240) |

### Residency and parallelism
| Page | Covers | SPG sections (printed pp) |
|------|--------|---------------------------|
| `mi400-occupancy-resources` | SGPR fixed 106+16, VGPR 16-block granularity / 1024 per SIMD / 64-block pool, LDS 2 KB alloc granularity vs 64 KB partition chunk, 384 kB pooled SRAM, 64 banks × 4 B × 6 segments, WGP 32-workgroup and 1024-work-item limits, cluster ≤16 WGs, named-barrier pool 64/WGP, SPI create/end rates | §2.2–2.3 (23–25), §3.3.1–3.3.4 (30–37), §4.7.1 (160), §5.7.3 (232) |

### Data paths, ordering and synchronization
| Page | Covers | SPG sections (printed pp) |
|------|--------|---------------------------|
| `mi400-dependency-counters` | Memory dependency counters (LOADcnt/STOREcnt/DScnt/KMcnt/ASYNCcnt/TENSORcnt/XCNT), ALU dependency counters, per-instruction-class conservative wait table, expert SCHED_MODE, **and the rigorous PMC distinction** | §3.1 (27–28), §4.3.7.2 (86–90), §4.3.7.4 (90–92), §5.3.1 (216–219), §6.9 (253–266, targeted) |
| `mi400-memory-ordering-barriers` | Per-type in-order / cross-type out-of-order model, Flat dual-counter split, workgroup vs cluster vs named barriers, barrier IDs, split barrier, producer/consumer reuse rules | §2.4 (25–26), §4.3.6 (75–79), §4.3.7.2 (86–90), §5.7.9 (240) |
| `mi400-async-multicast-paths` | `GLOBAL_*_ASYNC_*_LDS`, `CLUSTER_LOAD*`, multicast mask/timeout, GL1 5-way merge cap, direct-copy conditions (async vs TDM), prefetch scope semantics, block VGPR load/store | §4.9.6–4.9.9 (190–195), §4.10.2 (200–202), §2.4 (25) |

### Diagnosis
| Page | Covers |
|------|--------|
| `mi400-pattern-spg-stalls` | Symptom → candidate cause → PMC family → controlled experiment, for SPG-documented stall mechanisms |

### Pre-existing pages supplemented by this pass
`mi400-tdm-sync` · `mi400-tdm-programming` · `mi400-lds-gl0` · `mi400-pattern-lds-conflicts` ·
`mi400-pattern-occupancy` · `mi400-technique-pmc-strategy` · `mi400-corrections-ledger` ·
`spg-mi400`

## Cross-index — by IP block

| IP | Pages |
|----|-------|
| SQ / SQG | `mi400-issue-arbitration`, `mi400-dependency-counters`, `mi400-instruction-latency`, `mi400-sq-sqg` |
| SP (VALU/SALU) | `mi400-valu-coexec`, `mi400-gpr-banking`, `mi400-instruction-throughput` |
| SPI | `mi400-occupancy-resources`, `mi400-cpc-spi` |
| LDS / GL0 | `mi400-occupancy-resources`, `mi400-instruction-throughput`, `mi400-lds-gl0`, `mi400-pattern-lds-conflicts` |
| TCP / WGP$ | `mi400-async-multicast-paths`, `mi400-occupancy-resources` |
| GL1A / GL1C | `mi400-async-multicast-paths`, `mi400-gl1a-gl1c`, `mi400-pattern-multicast` |
| TDM | `mi400-tdm-programming`, `mi400-tdm-sync`, `mi400-async-multicast-paths` |
| UTCL0 / UTCL1 | `mi400-dependency-counters` (XCNT/XACK), `mi400-pattern-translation` |

## Cross-index — by technique

| Technique | Pages |
|-----------|-------|
| Increase ILP / hide dependent latency | `mi400-instruction-latency`, `mi400-valu-coexec`, `mi400-issue-arbitration` |
| Increase occupancy / TLP | `mi400-occupancy-resources`, `mi400-pattern-occupancy` |
| Reduce GPR bank conflicts | `mi400-gpr-banking` |
| Overlap data movement with math | `mi400-async-multicast-paths`, `mi400-tdm-sync`, `mi400-memory-ordering-barriers` |
| Reduce LDS bank conflicts | `mi400-occupancy-resources`, `mi400-pattern-lds-conflicts` |
| Reduce synchronization cost | `mi400-memory-ordering-barriers` |
| Profiling strategy | `mi400-technique-pmc-strategy`, `mi400-pmc-records` |

## Cross-index — by symptom

| Symptom | Start here |
|---------|-----------|
| Low IPC, VALU pipe not saturated | `mi400-instruction-latency` → `mi400-valu-coexec` |
| Low IPC, few resident waves | `mi400-occupancy-resources` |
| Rate below table value with high occupancy | `mi400-gpr-banking` (bank/port conflict) |
| Long unexplained gap after a scalar op | `mi400-instruction-latency` (SALU→SMEM ≈8 cycles) |
| `S_WAIT_*CNT` dominating wave time | `mi400-dependency-counters` |
| Barrier cost dominating | `mi400-memory-ordering-barriers` |
| Async/TDM copy not overlapping math | `mi400-async-multicast-paths`, `mi400-tdm-sync` |
| Multicast amplification below expectation | `mi400-async-multicast-paths` (GL1 5-request merge cap) |
| FP64 far slower than expected | `mi400-instruction-throughput` (MI450 FP64 repeat rate 32) |
| Hang / corruption using cluster loads | `mi400-async-multicast-paths` (**D1 hazard**) |

## Cross-index — by source section

See `tasks/spg-performance-opus/COVERAGE_INVENTORY.md` for the full 255-entry
section→status→page mapping, and `coverage_table.md` for the complete table.

## PMC safeguard (applies to every page in this index)

- Catalog IDs such as `MI400_SQ_IPC` are **internal KB identifiers**, not hardware event names.
- **All 13 PMC blocks / 74 coverage records remain `binding_status: unbound`**, with
  `event_name`, `selector`, `raw_units`, `normalization` and `aggregation_scope` = `null`.
- **No PMC binding was derived from any ISA mnemonic or from any completion-counter name**
  encountered in the SPG. `TENSORcnt`, `ASYNCcnt`, `XCNT`, `VA_VDST` etc. are wave-private
  architectural counters — see `mi400-dependency-counters`.
- SPG §8 (printed 287 / physical 296) states the counter list lives in a **separate**
  document not among the available sources. That is evidence the SPG is not a binding source;
  it is **not** evidence that named events do not exist.
- A coverage family is **not** guaranteed to cost exactly one hardware counter register, and
  a per-block register budget alone does **not** guarantee a valid profiling pass.

## Unresolved questions carried by this index

1. Waves per SIMD is not unambiguously stated in §5.2.3 (`0..9` vs `0..15` — see C2 in
   `tasks/spg-performance-opus/SEMANTIC_VERIFICATION.md`). **No occupancy claim depends on it.**
2. Chip attribution of the §5.6 fuse table (MI430 vs MI450 headings conflict — C3).
3. Stepping applies to §5.3.5.2.2 only ("MI450-B0"); all other §5 data is **stepping-unknown**.
4. Which TCP/GL1 client port TDM uses — not stated in SPG.
5. LDS allocation granularity 2 KB (SPG §3.3.4) vs 1 KB (Perfmon P10) — versioned conflict retained.
   **Batch 2 update**: SPG §3.4.10 `LDS_ALLOC` also says **1024 bytes**, making this a
   *source-internal* conflict (C23). Still retained, still not resolved.
6. ~~Chapter 10 (ECC) is referenced by §5.7.5 as affecting VALU behaviour but was **not read**
   in this pass.~~ **CLOSED in Batch 2** — Chapter 10 read and IMAGE-VERIFIED; see
   `mi400-ecc-reliability`.

---

# BATCH 2 ADDITIONS (2026-09-09)

## New pages (5)

| Page | Type | Covers | SPG sections (printed pp) |
|------|------|--------|---------------------------|
| `mi400-ecc-reliability` | hardware | ECC performance impact (**VALU half rate for ≤16-bit writes**), resource/data-path associations, poison signalling (**NOT PMC**), diagnostic guidance, MI450-vs-MI430 attribution gap | **Ch. 10** (290–291) — IMAGE-VERIFIED |
| `mi400-valu-performance-classes` | instruction | **Table 85** in full: `TRANS32`/`TRANS64`/"Both pipes" classes, `(ncx)` no-co-execution list, 64-bit int/float class membership, co-exec slot table | §5.7.5 Table 85 (234–235) — IMAGE-VERIFIED |
| `mi400-scalar-pipeline` | hardware | SALU float **4** vs integer **2** cycles, `S_ADD_U64`/`S_SUB_U64` 2 cy, `S_MUL` 5 cy, `KMcnt` +1/+2 arithmetic, clause arbiter lock (2–63), scalar prefetch (first-wave, 1–32×128 B, no `KMcnt`/`XCNT`), `SCALE_OFFSET` half rate, in-shader `TIME`/`REALTIME` | §3.4.13 (49) · §4.4.4 (101) · §4.4.8 (104) · §4.5.1–4.5.3 (107–111) · §4.5.6 (112–113) |
| `mi400-cache-scope-temporal-hints` | hardware | `SCOPE` forwarding/ack rule, early write-ack for spill/fill, WB/INV NOP matrix, speculative vs non-speculative prefetch, CU-scope exception, `NV` bit as a performance optimisation | §4.2.1 (60–63) · §4.2.2 (64) |
| `mi400-wmma-hazards` | instruction | MI450 and MI430 `V_NOP` hazard tables in full, co-exec-disabled relief, `V_WMMA_LD_SCALE` counter-vs-trace divergence, SRC2 `0x100` stall erratum | §4.6.12 / §4.6.12.1 (144–150) — IMAGE-VERIFIED |

## Updated pages (10)

`mi400-gpr-banking` (**`VGPR_OFF` matrix image-verified & published**; §1.5.1 8-RAM view;
VOPD bank rules; 4-vs-8-bank reconciliation) ·
`mi400-issue-arbitration` (§1.5 front-end capacities; `VMEMarb`; 2-scalar-value limit; DPP) ·
`mi400-dependency-counters` (full `SCHED_MODE` incl. `DISABLE_XDL_ARB_STALL`; `KMcnt` arithmetic) ·
`mi400-occupancy-resources` (C23 third LDS granularity; `WGP_ID` distance-from-SPI; VGPR placement limits) ·
`mi400-technique-pmc-strategy` (C8 polarity resolved; `SCALAR_PREFETCH_EN` breaks SMEM LEVEL counters; snapshot payload structure; **8 new confirmed gaps**) ·
`mi400-instruction-throughput` · `mi400-valu-coexec` (both: visual-pending flags cleared, ECC and Table 85 cross-links) ·
`mi400-corrections-ledger` (**C1–C15 per-item status table**; new C16–C23) ·
`spg-performance-index` (this page) · `mi400-pmc-records` unchanged.

## Reading-chain additions

```
mi400-instruction-throughput
        ├─→ mi400-valu-performance-classes  (WHICH instruction is in which rate row)
        ├─→ mi400-ecc-reliability           (why ≤16-bit writes miss the table rate)
        ├─→ mi400-scalar-pipeline           (the scalar side of the same question)
        └─→ mi400-wmma-hazards              (the V_NOP distance a WMMA consumer must respect)

mi400-memory-ordering-barriers
        └─→ mi400-cache-scope-temporal-hints (which cache level may acknowledge, and NV lines)
```

## Cross-index additions — by IP block

| IP | Additional pages |
|----|------------------|
| SP (VALU) | `mi400-valu-performance-classes`, `mi400-wmma-hazards`, `mi400-ecc-reliability` |
| SQ / SQC | `mi400-scalar-pipeline`, `mi400-cache-scope-temporal-hints` |
| TCP / GL0 / GL1C / GL2C | `mi400-cache-scope-temporal-hints` |
| LDS | `mi400-ecc-reliability` (16-bit LDS stores are **not** slowed) |
| RLC / SQG | `mi400-ecc-reliability` (poison-error message path) |
| UTCL0 / UTCL1 | `mi400-cache-scope-temporal-hints` (speculative prefetch drop) |

## Cross-index additions — by symptom

| Symptom | Start here |
|---------|-----------|
| FP16/FP8 VALU epilogue at ~half expected rate | `mi400-ecc-reliability` §1.1 — **after** ruling out `mi400-gpr-banking` and `mi400-instruction-latency` |
| WMMA sequence far slower than its repeat rate | `mi400-wmma-hazards` (V_NOP distance) then `mi400-valu-coexec` §15 |
| VOPD giving no speed-up | `mi400-gpr-banking` §12.1 — a bank conflict silently multi-cycles it |
| Scalar loads serialising the wave | `mi400-scalar-pipeline` §2.1 — `KMcnt` admits **no partial wait** |
| Other waves starved during a scalar burst | `mi400-scalar-pipeline` §3 — `S_CLAUSE` locks the arbiter for up to 63 instructions |
| Prefetch appears to do nothing | `mi400-cache-scope-temporal-hints` §2.1 — speculative prefetch is silently dropped on UTC-L0 miss |
| Process terminated near a prefetch | `mi400-scalar-pipeline` §4.5 / `mi400-cache-scope-temporal-hints` §2.2 |
| Counter and thread-trace instruction counts disagree | `mi400-wmma-hazards` §4.3 — `V_WMMA_LD_SCALE` |
| SMEM level counter never returns to zero | `mi400-technique-pmc-strategy` §B — `MODE.SCALAR_PREFETCH_EN` |
| Kernel >256 VGPRs breaks TDM or buffer ops | `mi400-gpr-banking` §14.1 — `VADDR3-4` / `RSRC` are **VGPRs 0-255 only** |

## PMC status after Batch 2 — unchanged

**13 blocks · 74 counters · 74 unbound · 0 bound · 0 derived metrics.**
A read-only audit (`tasks/spg-performance-opus/PMC_AUDIT.md`) confirmed this and corrected one
field-semantics ambiguity **without deleting any value and without creating any binding**.

---

# BATCH 3 — FINAL WRAP-UP INDEX (2026-09-09)

**No new wiki page was created in Batch 3.** The batch closed visual-verification obligations,
scoped two open questions, and produced task-level documentation. Where to find each result:

## Where the Batch 3 results live

| Result | Page / document | Section |
|---|---|---|
| **§5.6 fuse rate table — IMAGE-VERIFIED, full 9×9 transcription** | `mi400-valu-coexec` | **§4.3** (+ §18) |
| **C15 arithmetic analysis and the adopted conservative reading** | `mi400-valu-coexec` | **§4.3.1**; ledger **§40.2** |
| **C24 — fuse categories with no table row** | `mi400-valu-coexec` | **§4.3.2**; ledger **§40.4** |
| Fuse-category definitions, verbatim | `mi400-valu-coexec` | §4.3.3 |
| How fuses interact with the §5.7.x repeat rates | `mi400-instruction-throughput` | **§20** |
| §5.7.4 SALU/SMEM table — flag cleared | `mi400-instruction-throughput` | §2, §19 |
| §5.3.1.3 counter table — flag cleared | `mi400-dependency-counters` | §3, **§16** |
| **ECC ≤16-bit half-rate vs packed `V_PK_*`/VOP3P — scoped, NOT answered** | `mi400-ecc-reliability` | **§6A.1** |
| **MI430 ECC presence — neither affirmed nor denied** | `mi400-ecc-reliability` | **§6A.2**; ledger §40.5 |
| ECC open-questions register (Q1–Q10) | `mi400-ecc-reliability` | **§6A.3** |
| §1.4 Figure 1 / §1.4.2 Figure 2 — image-verified | `PENDING_VISUAL_REVIEW.md` | Batch 3 table |
| **Every cited-but-unavailable document and what it blocks** | `tasks/spg-performance-opus/REQUIRED_EXTERNAL_SOURCES.md` | **new** |
| Final triage state (all 255 entries terminal) | `tasks/spg-performance-opus/TRIAGE_BATCH2.md` | **§8** |
| Final coverage figures and honesty statement | `tasks/spg-performance-opus/COVERAGE_INVENTORY.md` | Batch 3 section |
| Full three-batch summary | `tasks/spg-performance-opus/FINAL_PERFORMANCE_PASS_REPORT.md` | **new** |

## Cross-index additions — by symptom (Batch 3)

| Symptom | Start here |
|---|---|
| Matrix rate below the §5.7.5 table on an MI430 part | `mi400-valu-coexec` §4 — export-control **fuse derate** is per-instruction-type; check `GC_USER_SHADER_RATE_CONFIG` as well as the boot fuses. **Chip attribution of the fuse table is ambiguous (C3).** |
| Derated math also slowing unrelated moves/compares | It should not — `mi400-valu-coexec` §4.4: the rate limiter is **per type** and `NonMath` is never slowed. Interleaving `NonMath` recovers issue slots. |
| Fuse slow-down appears to be absent | `mi400-valu-coexec` §4.2 — the slow-down logic is **bypassed** when `WAVE_SCHED_MODE.DISABLE_XDL_ARB_STALL == 1` |
| TDM op stalled with no TDM-side pressure | `mi400-corrections-ledger` §40.7 — TDM shares the **VMEM-ARB (TX) FIFO** and *"can get stalled behind other VMEM ops"* (printed 208) |
| Need a PMC event name / selector for anything | `REQUIRED_EXTERNAL_SOURCES.md` §2.1 — **all 74 records are unbound**, and one document would **not** license binding all 13 blocks |

## What Batch 3 explicitly did NOT do (see the Evidence-Revision section below for what changed after it)

- **No new wiki page**, no new page type, no new directory layout.
- **No PMC binding, no counter added, no count changed** — still 13 blocks / 74 counters / 0 bound.
- **No benchmark, no measurement, no GPU access.** No page gained `measured` confidence.
- **No claim that all 339 printed pages were analysed** — see `COVERAGE_INVENTORY.md`.
- **No resolution of C3, C11, C16 or C24 by picking the convenient reading.**

---

# WIKI EVIDENCE REVISION — PMC event semantics + attribution discipline (2026-09-10)

A revision pass that **edited wiki pages** rather than producing another report. It is the
first pass in this pack to document **hardware event names with real selectors**, and the
first to carry a **runtime capture** into the knowledge base.

> **PMC binding state is UNCHANGED: 13 blocks / 74 coverage records / 0 bound.**
> `data/pmc.json` SHA-256 `1EFD3E69FDD621BA43A08DBA84B1FDE179713EFA30F18BA248316773EE651601`,
> byte-identical. Documenting a hardware event name is **not** binding a catalog ID.

## New pages (7)

### Event semantics — `type: counter`

| Page | Hardware event | Block / selector | Unit | The fact it exists to protect |
|---|---|---|---|---|
| `mi400-event-xdlmacc` | `SQ_PERF_SEL_INSTS_VALU_XDLMACC` | SQ / **144** | **instructions** | Counts **instructions, not cycles**; names an **execution resource, not an opcode** — it does **not** restrict to a single WMMA opcode |
| `mi400-event-wmma-cycles` | `SQ_PERF_SEL_INST_CYCLES_VALU_WMMA` | SQ / **359** | **cycles** | Counts **cycles, not instructions**; tagged `{emulated}`. The **BF16 WMMA repeat rate of 8 cycles on gfx1250 is trace-measured**; the SPG spec row is F16 at the same value. Repeat rate ≠ latency |
| `mi400-event-lds-bank-conflict` | `TX_PERF_SEL_VMW_LDS_BANK_CONFLICT` | **TCP** / **132** | **CYCLES** | **Not** a "conflict percentage of LDS instructions" — cycles ÷ instructions is a dimensionally legal cost, just not a percentage, and a fraction needs a same-group cycle-domain denominator. A matching group label across two builds is **not** the same run |
| `mi400-event-gl1c-multicast-unicast` | `GL1C_PERF_SEL_REQ_MULTICAST_256B`, `..._REQ_UNICAST_128B` | GL1C / **40**, **41** | **requests** | **Logical** request-size events, **not physical HBM bytes**; when placed in **different groups** they are **different passes** and no share is computable |
| `mi400-event-accum-prev-level` | `SQ_PERF_SEL_ACCUM_PREV`, `SQ_PERF_SEL_LEVEL_WAVES` | SQ / **1**, **6** | inherited / waves | `LEVEL_WAVES` needs the **next slot** to be `ACCUM_PREV`; **`LEVEL_WAVES = 0` does NOT mean occupancy is 0** |

Machine-readable sidecar: **`data/event_semantics.json`** (7 records, with an explicit
`non_claims` block).

### Method — `type: technique`

| Page | Covers |
|---|---|
| `mi400-attribution-rules` | The **five permitted output categories**: Static Resource Bounds · Recorded Local Stalls · Frequency Limit Sources · End-to-End Dominant Bottleneck · Insufficient Evidence. Each with input signals → preconditions → deterministic computation → reportable conclusion → non-reportable conclusion → insufficient-evidence output, plus a decision procedure and a pre-publication checklist |
| `mi400-trace-att-sqtt` | Instruction-trace (ATT/SQTT) field semantics: Latency includes Stall, Hitcount is an execution count, per-execution base duration, how to read stall on a saturated pipeline, and what a trace can and cannot answer |
| `matrix-efficiency-metrics` | The three matrix-efficiency denominators, how to compute and report the distribution, the chain-continuity principle, and the anti-patterns that fake an improvement |

## Reading-chain addition

```
mi400-pmc-records            (KB catalog IDs — ALL 74 unbound)
        │
        ├─→ mi400-event-*            (HARDWARE event names, selectors, verbatim definitions)
        │        │
        │        └─→ data/event_semantics.json   (the same, machine-readable)
        ▼
mi400-attribution-rules      (which of 5 categories a claim may occupy)
        ▼
mi400-trace-att-sqtt         (instruction-trace field semantics and scope limits)
        ▼
mi400-matrix-efficiency-metrics  (compute-bound denominators and anti-patterns)
```

## Cross-index additions — by IP block

| IP | Additional pages |
|----|------------------|
| SQ | `mi400-event-xdlmacc`, `mi400-event-wmma-cycles`, `mi400-event-accum-prev-level` |
| TCP / LDS | `mi400-event-lds-bank-conflict` |
| GL1C | `mi400-event-gl1c-multicast-unicast` |
| All blocks (method) | `mi400-attribution-rules`, `mi400-trace-att-sqtt`, `matrix-efficiency-metrics` |

## Cross-index additions — by symptom

| Symptom | Start here |
|---|---|
| A counter value needs to become a sentence in a report | `mi400-attribution-rules` — pick one of five categories, or emit insufficient-evidence |
| Tempted to divide a bank-conflict counter by an instruction count | `mi400-event-lds-bank-conflict` §4.1 — the unit is **cycles**; the quotient (cycles/instructions) is NOT a conflict-instruction percentage, and is unvalidated whenever it is cross-block or cross-pass |
| A multicast/unicast **share** or **percentage** is wanted | `mi400-event-gl1c-multicast-unicast` §6 — if the pair sits in different passes, no share is computable; name the missing denominator |
| An occupancy counter reads zero | `mi400-event-accum-prev-level` §6 — five explanations survive; report **unmeasurable** |
| A cycles-per-instruction ratio spans two counter groups | `mi400-event-wmma-cycles` §6.5 — label it **cross-pass**, never "two independent passes"; a counter quotient matching a spec number is consistency with that reference, not a measurement. The measured repeat rate comes from the trace (§6.1) |
| Two configurations share a `gNN` group label | `mi400-attribution-rules` §2.3 — separate runs, processes and windows; compare descriptively with scopes stated |
| About to write "the kernel is memory-bandwidth-bound" | `mi400-attribution-rules` §4 — isolation **and** accounting **and** ruled-out alternatives, or demote |
| An LDS/VGPR ceiling is about to be called "measured occupancy" | `mi400-attribution-rules` §1 — say "static resource bound" |
| A limiter is about to be reported as "sole in 100 % of samples" | `mi400-attribution-rules` §3.2 — separate **sole** from **tied** |
| A counter reads 0 and is about to be called a negative result | `mi400-attribution-rules` §6.1 — a positive control in the same block, group and pass is required |
| High memory traffic is about to be called the bottleneck | `mi400-attribution-rules` §6.2 — volume is not waiting |
| Trace numbers are about to be divided by PMC numbers | `mi400-attribution-rules` §6.3 and `mi400-trace-att-sqtt` — cross-run checks are qualitative only |
| A matrix-efficiency percentage is being reported | `matrix-efficiency-metrics` — state which denominator, report the distribution, avoid the anti-patterns |
| Told that some phenomenon "has no observable" | `mi400-attribution-rules` §5.4 — distinguish *not collected* from *not in the catalog* from *not observable by the hardware* |
| Considering `nv=1` for streaming data | **It is not a cache bypass — `NV` = non-volatile.** `mi400-cache-scope-temporal-hints` §3; `mi400-pattern-gl2-hbm-remote` correction block |
| Considering barriers to fix multicast timeouts | **Withdrawn advice.** `mi400-gl1a-gl1c` "Tuning Interpretation" — barriers change program semantics |

## Updated pages (8)

`mi400-pattern-gl2-hbm-remote` (**`nv=1` ≠ cache bypass**; decision tree downgraded to candidate
interpretations; "data placement wrong" → six enumerated possible causes) ·
`mi400-gl2-ea` (the **same** defective decision table, found during gate verification and
corrected in the same way — ledger §42.3.7) ·
`mi400-gl1a-gl1c` (**"insert barriers" advice withdrawn**; candidate-cause/verification table;
multicast-timeout anomaly attached) ·
`mi400-instruction-throughput` (**Table 85 `visual-review` flag cleared** → `mi400-valu-performance-classes`) ·
`mi400-occupancy-resources` (**`VGPR_OFF` `visual-review` flag cleared** → `mi400-gpr-banking` §14;
new "static bound, not measurement" row) ·
`mi400-pmc-records` (new **hardware-event-name** section, kept explicitly separate from the
unbound catalog IDs) ·
`mi400-corrections-ledger` (**§42**, with C25–C29 and the six defect fixes) ·
`spg-performance-index` (this page).

## Two open items carried forward by this pass

1. **The GL1C multicast-timeout anomaly is unresolved**: non-zero
   `MI400_GL1C_MULTICAST_TIMEOUT` buckets have been observed while
   `GL1C_PERF_SEL_REQ_MULTICAST_256B` reads exactly zero. Either they cover different paths
   or one selector is mis-programmed.
2. **`programming-verified` is `false` for every documented hardware event.** No capture has
   archived the profiler's runtime `config.yaml`, and VMP arming is unverifiable without
   host privileges. Until that closes, **no selector-correctness claim may be made.**

## What this pass explicitly did NOT do

- **No counter bound**; `data/pmc.json` byte-unchanged; still 13 blocks / 74 records / 0 bound.
- **No capture data modified** — 108 inputs re-hashed before and after, all unchanged.
- **No public-framework file touched.**
- **No bottleneck concluded** from counter data alone — a bottleneck claim needs isolation,
  accounting and ruled-out alternatives.
- **No withheld content published** — the `TH[2:0]` → GL2 encoding table remains unpublished.
- **No numeric value changed** anywhere in the pack; one statistic's **label** was corrected
  (sole-minimum vs at-minimum), see ledger §42.4.
