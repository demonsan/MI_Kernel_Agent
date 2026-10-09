---
{
  "id": "mi400-gl1a-gl1c",
  "title": "GL1A and GL1C — Request Arbitration, Unicast/Multicast Tracking, and Channel Hash",
  "type": "hardware",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "gl1a",
    "gl1c",
    "arbitration",
    "unicast",
    "multicast",
    "tracker",
    "channel-hash",
    "gl1",
    "xcd"
  ],
  "ip_blocks": [
    "GL1A",
    "GL1C"
  ],
  "sources": [
    "spg-mi400",
    "perfmon-mi400",
    "glxss-mi400"
  ],
  "related": [
    "mi400-sources-registry",
    "mi400-lds-gl0",
    "mi400-glarb",
    "mi400-tdm-programming",
    "mi400-tdm-sync",
    "mi400-pmc-records",
    "mi400-pattern-gl1-hotspots",
    "mi400-pattern-multicast",
    "mi400-pattern-return-backpressure",
    "mi400-event-gl1c-multicast-unicast",
    "mi400-attribution-rules",
    "mi400-async-multicast-paths",
    "mi400-memory-ordering-barriers",
    "mi400-corrections-ledger"
  ]
}
---

# GL1A and GL1C — Request Arbitration, Unicast/Multicast Tracking, and Channel Hash

## Architecture Role

- Each cache subsystem handles 34 clients: 17 TCP + 17 SQC, across 2 × 12 GL1C.
- GLARB sees one CH (channel) + twelve GL1C clients.
- GL1A: Request FIFO, decode, burst detection, free control, request arbitration, and grant.
- GL1C: Request and return paths linking TCP/SQC clients to GL1A; unicast tracker (270 buffers) and multicast tracker (4 × 96 buffers).
- Return arbitration: cache arbiters, masks, rate limiting, client arbitration, second-chance arbitration, output arbitration, Ask/Go grant control.
- Data return can bottleneck after GL2 data is available (return arbitration is its own path, not the same as request arbitration).

*Evidence: GLXSS P7, P8, P10–P15 (prior-session visual); Perfmon P14, P21.*

**Correction on GLXSS client count**: The "17 TCP + 17 SQC ⇒ 2 × 12 GL1C" claim from GLXSS P7 conflicts with Perfmon P4 listing 12 GL1/SE. Both phrasings retained; counting scope unresolved. Do not claim it's "resolved" by reconciling with GL2 96/AID counts.

## Perfmon Counter Budget

| IP | HW Counter Registers |
|----|---------------------|
| GL1A | 4 |
| GL1C | 4 |

*Evidence: Perfmon P11. Both are "new in MI430."*

**Important correction**: GL1C has FOUR perf counters TOTAL per stated block instance, NOT 4 unicast + 4 multicast. The tracker (unicast/multicast) distinction is in event selection, not separate counter budgets.

## GL1 Physical-Address Channel Hash

The GL1 hash determines which of the 12 GL1C channels a request targets:

```
input: PA[51:8]; xbit0=14, xbit1=20, xbit2=26
HashPA[13:8] = PA[13:8] XOR PA[19:14] XOR PA[25:20] XOR PA[31:26]
HPA[51:8] = {PA[51:14], HashPA[13:8]}
mod3 = HPA[51:10] % 3
Gray_vs_Black = HPA[8]
GL1 channel ID = {mod3, HPA[9:8]}
```

When `channel_hash_enable == 0`, P12 explicitly states `HPA[8]=PA[8]`. Do not infer unshown disable behavior for every hash bit.

*Evidence: GLXSS P12 (prior-session visual).*

### Stride Implications (from Address 0 Examples)

| Stride | Channel Distribution |
|--------|---------------------|
| 128 B | Each channel appears twice in sequence |
| 256 B | 0–11 round-robin |
| 512 B | Only 0,2,4,6,8,10 appear |
| 1 KB | Initially concentrates on 0,4,8 before hash state changes |
| 2/4 KB | More distributed but not trivial round-robin |

*Evidence: GLXSS P13 (prior-session visual).*

For regular TDM tiles, global row pitch, origin, and workgroup base control this distribution. **LDS padding does NOT solve GL1 channel hotspot** — it affects only LDS destination layout.

## Per-IP Observable Coverage

### GL1A Arbiter
| Metric | Use |
|--------|-----|
| Arbiter utilization | Request path busyness |
| Arbitration latency | Time to grant |
| Arbitration stalls | Contention among TCP/SQC/TDM clients |

*Channel hash and CTA phase assignment can matter for arbiter balance.*

### GL1C Unicast Tracker
| Metric | Use |
|--------|-----|
| Utilization | Tracker occupancy |
| Request count | Traffic volume |
| Load/Store/Atomic breakdown | Request mix |
| Bandwidth | Data throughput |
| Load/Store latency | Response time |
| Stalls | Tracker pipeline stalls |
| Out-of-buffer | Return buffer pressure — signals GL1 saturation |
| Arb → GL1/Multicast interaction | Arbitration-to-tracker handoff |

*Evidence: Perfmon P14, P21.*

### GL1C Multicast Tracker
| Metric | Use |
|--------|-----|
| Multicast transactions (128 B/256 B) | Multicast request volume |
| Multicast bandwidth | Data throughput |
| Multicast latency | Response time |
| Multicast timeout | Participants did not join in time |
| Multicast Early Exit | Some participants finished early |
| Multicast Late Arrival | Participants joined after data returned |

*Verify cluster/TDM multicast is really coalescing. High timeout/late arrival → participants do not join in time. P22 has image-only event table for multicast.*

### GL1↔GLARB Interface
| Metric | Use |
|--------|-----|
| Interface bandwidth | Read/Write/Atomic |
| Request latency | GLARB response time |
| Interface stalls | GLARB or GL2-side credit/backpressure |

## Tuning Interpretation — CANDIDATE CAUSES, NOT PRESCRIPTIONS

> Each row below lists **candidate causes** and the **verification step** that
> must precede any change. A counter reading narrows hypotheses; it does not
> select a fix. See `mi400-attribution-rules` §4.

| Observation | Candidate causes | Verify before acting |
|---|---|---|
| GL1 out-of-buffer + interface stall | (a) in-flight request count exceeds tracker capacity; (b) downstream (GLARB/GL2) backpressure holding buffers; (c) request distribution concentrating on few channels; (d) prefetch depth issuing ahead of consumption | Read the GLARB/GL2 stall counters in the **same pass** to separate (b) from (a); measure channel distribution before assuming (c) |
| High multicast timeout / late arrival | (a) participants issue their requests too far apart in time; (b) the participating set is larger than the merge window accommodates; (c) divergent control flow delays some participants; (d) the timeout threshold is short relative to the memory latency actually observed; (e) **counter attribution** — see the anomaly note below | Compare against the documented GL1 5-request merge cap (`mi400-async-multicast-paths`); check whether request *counts* and timeout counts are consistent **in the same pass** |
| GL1A arbitration stall + imbalance | (a) CTA phase / channel assignment concentrating traffic; (b) address stride aliasing onto few channels; (c) a genuinely hot data structure | Measure the per-channel distribution; do not infer concentration from an aggregate stall |
| High GL1↔GLARB stall | (a) GLARB backpressure; (b) GL2-side credit exhaustion; (c) EA/DRAM-side backpressure propagating upward | Read GLARB and GL2 counters in the same pass; a GL1-side stall alone cannot locate the origin |

### Correction — "insert barriers before multicast loads" was wrong advice

> An earlier revision of this page advised *"Insert barriers before multicast
> loads"* as the response to high multicast timeout / late arrival. **That
> advice is withdrawn.**

**Why it is wrong.**

1. **Barriers change program semantics.** A barrier is a correctness construct
   with cross-wave ordering effects; inserting one to shape a performance
   counter is a semantic change made for a non-semantic reason. See
   `mi400-memory-ordering-barriers`.
2. **It has its own cost.** Barrier latency and the named-barrier pool are
   finite resources (`mi400-occupancy-resources`); a barrier added to tighten
   multicast arrival may cost more than the timeouts it avoids.
3. **It may not even address the cause.** If timeouts arise from the merge cap,
   from divergent control flow, or from counter mis-attribution, a barrier does
   nothing about them.
4. **It can serialize the very overlap being optimized**, defeating the async /
   multicast data path.

**What to do instead**: treat high timeout/late-arrival counts as a **candidate
observation**, enumerate the causes in the table above, and run the verification
step. If, after verification, participant arrival skew is genuinely the cause,
the remedy space includes restructuring the issue schedule, adjusting the
cluster mapping, or revisiting the timeout configuration — and any barrier
change must be justified on **correctness** grounds and its cost measured.

### Open anomaly bearing on this section

Non-zero `MI400_GL1C_MULTICAST_TIMEOUT` buckets have been observed alongside a
`GL1C_PERF_SEL_REQ_MULTICAST_256B` reading of **exactly zero** across every
dispatch. Either the two cover different paths, or one of the two selectors is
mis-programmed. **This is unresolved** and is a live reason not to act on a
timeout count without corroboration. See `mi400-event-gl1c-multicast-unicast`
§7.

## D165 measured scope update

[Measured validation](mi450-pmc-measured-validation.md) records named GL1C/GL1A request, return and stall responses in full-correctness, safe cluster fixtures. Multicast-request counts are logical route observations, not physical HBM bytes, consumer amplification or proof that no bottleneck remains. EARLY_EXIT/TRACKER_DEPLETS/DOWNGRADE remained scoped-zero in the declared N1/16/64 experiments; this does not prove capability absence or excuse unsafe masks. PA-based source hash examples above are not software VA→physical-channel pinning certificates. GLARBA arbitration/inflight fields and GLARBC request-size byte models must retain their distinct block attribution.

## Cross-links
- TDM multicast: see `mi400-tdm-programming`
- GLARB: see `mi400-glarb`
- GL1 hotspot pattern: see `mi400-pattern-gl1-hotspots`
- Return backpressure pattern: see `mi400-pattern-return-backpressure`
- Multicast pattern: see `mi400-pattern-multicast`