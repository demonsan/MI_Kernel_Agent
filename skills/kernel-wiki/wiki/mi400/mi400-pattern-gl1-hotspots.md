---
{
  "id": "mi400-pattern-gl1-hotspots",
  "title": "Pattern: GL1 Channel Hotspots and Hash Distribution",
  "type": "pattern",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "pattern",
    "gl1",
    "channel",
    "hash",
    "hotspot",
    "stride",
    "tdm",
    "cta",
    "phase"
  ],
  "ip_blocks": [
    "GL1A",
    "GL1C"
  ],
  "sources": [
    "perfmon-mi400",
    "glxss-mi400"
  ],
  "related": [
    "mi400-gl1a-gl1c",
    "mi400-tdm-programming",
    "mi400-pmc-records",
    "mi400-pattern-gl2-hbm-remote",
    "mi400-technique-pmc-strategy"
  ]
}
---

# Pattern: GL1 Channel Hotspots and Hash Distribution

## Symptom → Diagnosis

```
High GL1 out-of-buffer + high GL1 unicast tracker latency
├─ Check GL1A arbitration stall
│   └─ High? → Request contention concentrating on few channels
├─ Check GL1 unicast bandwidth per channel
│   └─ Imbalanced? → GL1 channel hash problem from address distribution
├─ Check GL1↔GLARB interface stall
│   └─ High? → Downstream GLARB/GL2 backpressure — not GL1 hash
└─ Check GL1 out-of-buffer
    └─ High? → Return buffer pressure — GL1 saturation (unicast tracker full)
```

## GL1 Channel Hash (from GLXSS P12)

```
input: PA[51:8]; xbit0=14, xbit1=20, xbit2=26
HashPA[13:8] = PA[13:8] XOR PA[19:14] XOR PA[25:20] XOR PA[31:26]
HPA[51:8] = {PA[51:14], HashPA[13:8]}
mod3 = HPA[51:10] % 3
Gray_vs_Black = HPA[8]
GL1 channel ID = {mod3, HPA[9:8]}
```

The hash distributes requests across 12 GL1C channels (0–11). Key property: it XORs address bits at offsets 14, 20, 26 to create the hash portion, then uses mod-3 and two address bits.

*Evidence: GLXSS P12 (prior-session visual).*

## Stride Sensitivity

Regular stride patterns produce non-uniform channel distributions:

| Global Stride | Channel Behavior |
|---------------|-----------------|
| 128 B | Each channel appears twice in sequence (ch0,ch0,ch1,ch1,…) |
| 256 B | 0–11 round-robin (even) |
| 512 B | Only even channels (0,2,4,6,8,10) appear — **hotspot risk** |
| 1 KB | Initially concentrates on 0,4,8 before hash changes |
| 2/4 KB | More distributed but not trivial round-robin |

*Evidence: GLXSS P13 (prior-session visual).*

## TDM Interaction

For regular TDM tiles:
- **Global row pitch** and **global_addr origin** control the hash distribution of TDM loads.
- **Workgroup base address** (different CTA origins) shifts the hash.
- **CTA phase** (which workgroup in a cluster) further distributes.
- **LDS padding does NOT solve GL1 channel hotspot** — padding only affects LDS destination layout.

## Mitigation

1. **Global pitch adjustment**: Change global tensor row pitch to avoid 512 B or other hotspot strides. Target 256 B or varied distribution.
2. **CTA origin offset**: Different workgroups at different base addresses naturally spread hash. Ensure workgroup count is sufficient.
3. **Channel hash disable**: Investigate whether `channel_hash_enable` can be disabled for specific access patterns. When disabled, `HPA[8]=PA[8]` (explicitly stated in P12) — do NOT infer behavior for other hash bits.
4. **Prefetch pipelining**: Issue TDM loads early to overlap channel queuing with compute. Reduce pressure peaks.
5. **Workgroup count / launch config**: Fewer, larger workgroups concentrate traffic; more, smaller ones spread it.

## PMC Observables

| Counter Family | What It Tells You |
|----------------|-------------------|
| GL1A arbiter utilization | Aggregate request pressure |
| GL1A arbitration stall | Contention hotness |
| GL1C unicast tracker utilization | Per-channel load |
| GL1C unicast out-of-buffer | Saturation |
| GL1↔GLARB interface stall | Downstream congestion (not GL1 hash) |

*Evidence: Perfmon P14, P21. All event selectors are unbound — no rocprof encodings available from Perfmon deck.*

## Cross-links
- GL1 hardware + full hash details: see `mi400-gl1a-gl1c`
- TDM programming: see `mi400-tdm-programming`
- GL2/HBM diagnosis: see `mi400-pattern-gl2-hbm-remote`
- Return backpressure: see `mi400-pattern-return-backpressure`