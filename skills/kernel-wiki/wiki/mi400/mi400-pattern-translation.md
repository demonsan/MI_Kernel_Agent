---
{
  "id": "mi400-pattern-translation",
  "title": "Pattern: Address Translation Pressure and TLB Miss Diagnosis",
  "type": "pattern",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "pattern",
    "translation",
    "tlb",
    "utcl0",
    "utcl1",
    "miss",
    "latency",
    "page"
  ],
  "ip_blocks": [
    "UTCL0",
    "UTCL1"
  ],
  "sources": [
    "perfmon-mi400"
  ],
  "related": [
    "mi400-lds-gl0",
    "mi400-pmc-records",
    "mi400-pattern-lds-conflicts",
    "mi400-technique-pmc-strategy"
  ]
}
---

# Pattern: Address Translation Pressure and TLB Miss Diagnosis

## Symptom → Diagnosis

```
High memory access latency but GL1/GL2 cache metrics look reasonable
├─ UTCL0 hit rate low?
│   └─ TLB miss pressure: working set exceeds UTCL0 TLB capacity
├─ UTCL0 duplicate miss high?
│   └─ Repeated TLB misses to same pages — thrashing
├─ UTCL0→UTCL1 latency high?
│   └─ UTCL1 TLB walk or page-table walk dominating
├─ UTCL0 permission miss?
│   └─ Access-right issues — check page table configuration
├─ UTCL0→UTCL1 request count high + GL0→UTCL0 latency high?
│   └─ Translation latency visibly adds to memory access time
└─ UTCL0 miss rate OK but memory latency still high?
    └─ Translation is not the bottleneck — check cache/memory path
```

## Translation Hierarchy

MI400 uses a two-level TLB hierarchy:

1. **UTCL0** (per WGP): Level-0 translation cache. Shared 8-counter block with GL0/LDS. Misses go to UTCL1.
2. **UTCL1** (level unclear — possibly per SE or shared): Level-1 translation cache. 4 dedicated counters. Misses here go to page-table walk.

*Evidence: Perfmon P7, P11, P17.*

## When Translation Matters for TDM Kernels

TDM generates memory requests from a D# descriptor with uniform global addresses. Translation is triggered per-page (4 KB, 2 MB, or 1 GB depending on page size):

- **Large contiguous tensors**: Few page boundaries → low translation pressure.
- **Strided/scattered access** (gather mode, large strides across dimensions): Many page crossings → higher TLB pressure.
- **Small page size (4 KB) + large tensor**: Many TLB entries needed.

## Mitigation

1. **Use larger page sizes** (2 MB huge pages, 1 GB giant pages) for tensor data — reduces TLB entry count.
2. **Align tensor base to page boundary** to avoid unnecessary page crossings.
3. **Avoid gather/scatter with row indices that span many pages** when translation is identified as bottleneck.
4. **UTCL0 is shared with GL0 cache counters** (8 total). When profiling translation, be selective about which GL0/LDS events are collected simultaneously.

## PMC Budget Constraint

UTCL0 shares its 8 counter registers with GL0, LDS, and Addresser/DMA. UTCL1 has 4 dedicated counters. This means you cannot simultaneously collect all GL0 + LDS + UTCL0 + Addresser events in one pass — rotate across passes.

## Cross-links
- LDS/GL0/UTCL0 hardware: see `mi400-lds-gl0`
- PMC strategy (rotating passes): see `mi400-technique-pmc-strategy`
- PMC records: see `mi400-pmc-records`