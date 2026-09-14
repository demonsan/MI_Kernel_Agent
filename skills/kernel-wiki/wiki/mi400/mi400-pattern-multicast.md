---
{
  "id": "mi400-pattern-multicast",
  "title": "Pattern: Cluster Multicast Load Coalescing and Synchronization",
  "type": "pattern",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "pattern",
    "multicast",
    "cluster",
    "tdm",
    "gl1c",
    "coalescing",
    "timeout",
    "late-arrival"
  ],
  "ip_blocks": [
    "GL1C",
    "TDM"
  ],
  "sources": [
    "perfmon-mi400",
    "spg-mi400",
    "glxss-mi400"
  ],
  "related": [
    "mi400-gl1a-gl1c",
    "mi400-tdm-programming",
    "mi400-pmc-records",
    "mi400-pattern-return-backpressure",
    "mi400-technique-pmc-strategy"
  ]
}
---

# Pattern: Cluster Multicast Load Coalescing and Synchronization

## What Multicast Does

When TDM D#.workgroup_mask is non-zero and the instruction is `TENSOR_LOAD_TO_LDS`:
- TDM uses `CLUSTER_LOAD_ASYNC` ops instead of `GLOBAL_LOAD_ASYNC`.
- Multiple workgroups in the same cluster can share one memory read, broadcasting the returned data to all requesters' LDS.
- GL1 multicast tracker handles the coalescing, timeout management, and data fan-out.

## Critical Safety Rule

**D#.workgroup_mask MUST be zero when not in a cluster.** MI450/MI430 do **NOT** downgrade non-cluster multicast use — misuse can **hang or corrupt data**. This is a hard requirement, not a performance hint.

*Evidence: SPG §4.10.3.*

## Symptom → Diagnosis

```
Multicast TDM loads used but performance not improved
├─ GL1 multicast timeout high?
│   └─ Participants did not join in time — cluster workgroups not synchronized
├─ GL1 multicast late arrival high?
│   └─ Some participants joined after data already returned → multicast degraded to unicast-like
├─ GL1 multicast early exit low + BW low?
│   └─ Multicast is working but few participants → low coalescing benefit
├─ GL1 multicast BW per transaction size (128B/256B)?
│   └─ Verify TDM tile dimensions produce 128B or 256B transactions for coalescing
└─ GL1 unicast out-of-buffer concurrent with multicast?
    └─ Return buffer pressure from multicast fan-out
```

## Coalescing Requirements

For effective multicast:
1. **Workgroups must be in the same cluster** (1 SE, up to 15 clusters/SE).
2. **D#.workgroup_mask must include all participating workgroups**.
3. **Workgroups must issue the multicast TDM load at approximately the same time** — barriers before multicast loads are typical.
4. **Tile dimensions should align to 128 B or 256 B** for optimal transaction granularity.
5. **Global address must be the same** across workgroups for the same data — coalescing happens on identical addresses.

## PMC Observables

From GL1C multicast tracker (4 counter registers shared with unicast):

| Counter Family | What It Tells You |
|----------------|-------------------|
| Multicast transactions (128 B/256 B) | Volume of multicast requests |
| Multicast bandwidth | Data throughput |
| Multicast latency | Response time for multicast data |
| Multicast timeout | Participants did not arrive before data returned |
| Multicast Early Exit | Some participants finished early (good — means some got data fast) |
| Multicast Late Arrival | Participants joined after data returned (bad — ineffective multicast) |

*Evidence: Perfmon P21. P22 (Multicast) is image-only — no event selectors.*

## D# Early Timeout

D#.early_timeout flag (bit 21 in Group 1): "Multicast timeout flag appended to Workgroup_mask when sending to GL1. This flag is used to indicate to GL1 that it should timeout immediately and return data to all requesters that have sent a request as soon as the data returns from the GL2."

- Setting `early_timeout=1` trades off coalescing completeness for lower latency.
- Use when participants are loosely synchronized and waiting for stragglers would hurt more than missing coalescing.

*Evidence: SPG §4.10.4 p203.*

## Mitigation

1. **Synchronize before multicast loads**: Insert named barriers to ensure all cluster workgroups reach the TDM issue point together.
2. **Tune early_timeout**: If timeout is high, enable early timeout to accept partial coalescing.
3. **Verify cluster topology**: Ensure workgroups are actually in the same SE cluster (check dispatch configuration).
4. **Check global address uniformity**: Coalescing requires same global address; different workgroups loading different tensor slices do NOT coalesce (that's the point — they load different data). Multicast is for loading the SAME data into multiple workgroups' LDS.
5. **LDS ring slot coordination**: After multicast loads complete, all workgroups must coordinate before reusing LDS slots (producer completion AND consumer done).

## Cross-links
- TDM programming (D# workgroup_mask): see `mi400-tdm-programming`
- GL1 hardware: see `mi400-gl1a-gl1c`
- TDM sync (completion/ordering): see `mi400-tdm-sync`
- PMC strategy: see `mi400-technique-pmc-strategy`