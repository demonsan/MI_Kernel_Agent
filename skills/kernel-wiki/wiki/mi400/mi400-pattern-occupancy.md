---
{
  "id": "mi400-pattern-occupancy",
  "title": "Pattern: Occupancy and LDS Staging Ring Diagnosis",
  "type": "pattern",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "pattern",
    "occupancy",
    "lds",
    "residency",
    "staging",
    "ring",
    "tdm",
    "spi",
    "vgpr",
    "wave"
  ],
  "ip_blocks": [
    "SPI",
    "SQ",
    "LDS"
  ],
  "sources": [
    "perfmon-mi400",
    "spg-mi400"
  ],
  "related": [
    "mi400-cpc-spi",
    "mi400-sq-sqg",
    "mi400-lds-gl0",
    "mi400-tdm-programming",
    "mi400-tdm-sync",
    "mi400-pmc-records",
    "mi400-technique-pmc-strategy",
    "spg-performance-index",
    "mi400-occupancy-resources",
    "mi400-pattern-spg-stalls",
    "mi400-instruction-latency"
  ]
}
---

# Pattern: Occupancy and LDS Staging Ring Diagnosis

## Symptom → Cause Decision Tree

```
Low kernel performance / low achieved bandwidth
├─ Low active WGP (SQ counter)?
│   └─ Check SPI resource tracking:
│       ├─ High % LDS full? → LDS staging ring too large for residency
│       ├─ High % VGPR pressure? → Register-limited kernel
│       ├─ High % wave_limit / % tg_limit? → Architectural limit hit
│       ├─ High % Barrier? → Barrier resource exhaustion
│       ├─ High % Bulky? → Bulky-wave limitation
│       └─ High WG commit latency? → CP/SPI front-end bottleneck
└─ High active WGP but low IPC? → Check instruction mix and memory stalls
```

## Primary Diagnosis: LDS Footprint vs. Residency

For TDM kernels with staging rings:

1. **Measure occupancy**: SPI `% waveslot full` and SQ active WGPs.
2. **Measure resource limits**: SPI `% LDS full`, `% VGPR pressure`, `% wave_limit`.
3. **Interpretation**:
   - **High `% LDS full` + low active WGP**: LDS tile/ring footprint limits residency. Increasing TDM pipeline depth (more outstanding loads) can reduce latency hiding overall. Try shrinking LDS staging ring or using smaller tiles.
   - **High VGPR pressure + low active WGP**: Register-limited, not HBM-limited. Reduce per-wave VGPR usage or use smaller workgroups.
   - **High `% wave_limit`**: Wave-slot limit hit. More waves cannot be launched. Check if workgroup count exceeds SE capacity.
   - **High `% tg_limit`**: Threadgroup limit. Reduce workgroup count or restructure dispatch.

4. **Cross-validate with LDS**: Check LDS bank/segment conflicts (Perfmon P17/P19). If TDM consumer is slow despite TENSORcnt==0, the issue may be LDS layout, not HBM bandwidth.

## Register-Limited Kernel

- Observe: Low active WGP + high `% VGPR pressure` + reasonable LDS/BW.
- Action: Reduce per-wave VGPR usage (fewer live variables, smaller unroll) or launch fewer waves per WGP.
- Cross-check: SQ VGPR init cycles (SPI counter) to confirm VGPR init overhead is not contributing.

## Front-End Bottleneck

- Observe: Low active WGP + low `% LDS full` + low VGPR pressure + high WG commit latency.
- Action: CP/SPI front-end cannot feed SEs. Check CPC-SPI interface stalls.

## PMC Pass Assignment

This pattern maps to **Pass A (dispatch/compute)** in the rotating PMC collection strategy:
- CPC: workgroup dispatch, CPC-SPI interface stalls
- SPI: occupancy pressure, resource limits, WG commit latency
- SQ: active WGPs, IPC, FLOP/IOP
- SQG: wave dependency wait, wave occupancy

See `mi400-technique-pmc-strategy` for full pass layout.

## Resource Quantities from the SPG — ADDED 2026-09-09 (task `spg-performance-opus`)

This pattern previously described *which* SPI resource families to inspect. The SPG supplies the
**actual budgets** behind them (full treatment: `mi400-occupancy-resources`):

| Resource | Value | Citation (printed / physical) |
|----------|-------|-------------------------------|
| **SGPRs** | **FIXED at 106 + 16 TTMP per wave** — **not an occupancy lever** | §3.3.1.1, 30 / 39 |
| VGPR allocation granularity | **16 VGPRs** per block, **64 blocks** per SIMD | §3.3.2.1, 32–33 / 41–42 |
| VGPRs per SIMD (MI450) | **1024** | §3.3.2.3, 33 / 42 |
| LDS allocation block | **2048 bytes** | §3.3.4, 36 / 45 |
| LDS ↔ WGP$ partition chunk | **64 kB** (= one of 6 segments) | §3.3.4, 36 / 45; §4.7.1, 160 / 169 |
| Combined WGP SRAM | **384 kB**; LDS 0–320 kB; WGP$ **≥64 kB** | §3.3.4; §4.7.1 |
| Workgroups per WGP | **32** — **single-wave WGs do not count** | §2.2, 24 / 33 |
| Work-items per workgroup | **1024** | §2.2, 24 / 33 |
| Named barriers | **16 per WG**, pool of **64 per WGP** | §4.3.6.2, 76 / 85 |
| Workgroups per cluster | **≤16**, each on a **separate WGP**, same SE | §2.3, 24 / 33 |
| Wave create rate | **1 per cycle per SE**; **1 workgroup per 2 cycles** | §5.7.3, 232 / 241 |
| Wave end rate | **1 per cycle per SE**, message-bus tuned to ~70% (1-SA) / ~92% (2-SA) | §5.7.3, 232 / 241 |

### Two corrections to the mental model

1. **Reducing SGPR usage does nothing for occupancy on MI400** — the allocation is fixed.
   The decision tree's "register-limited" branch is **VGPR-only**.
2. **Single-wave workgroups are doubly free**: *"Work-groups consisting of a single wave **do
   not count against the limit of 32**. They **do not allocate a barrier resource**, and barrier
   ops are treated as `S_NOP`."* (§2.2). This escapes both the 32-WG limit and the 64-barrier
   pool.

### Occupancy target from the source

§5.7.5.1 (printed 236 / physical 245): *"**5 different waves** issuing dependent `V_FMA_F32`
with appropriate use of `S_DELAY_ALU` should be able to keep the VALU **100% busy**."*
⇒ **5 waves/SIMD is the source's own VALU-saturation target** for a dependent FMA chain — which
needs ≤12 VGPR blocks (≈192 VGPRs). Chasing occupancy far beyond this has no stated VALU benefit.

### Open ambiguity that caps any absolute occupancy claim

**C2**: §5.2.3 (printed 215) says `wave_slot_number` is *"a constant **0..9**"* while the
adjacent pseudocode loops *"For waves N = **0..15**"*. **The hard wave-slot limit per SIMD is
not unambiguously stated in the SPG.** Do not quote an absolute maximum waves/SIMD.
`MI400_SPI_RESOURCE_WAVESLOT_FULL` is the family that would resolve it — but it is `unbound`.

### VGPR deallocation as an occupancy technique

§3.3.2.1 (printed 32 / physical 41): a wave may deallocate **all** its VGPRs via `S_SENDMSG`
(after which it may only terminate). *"This can be useful if a wave has issued stores to memory
and is waiting for the write-confirms before terminating. **Releasing the VGPRs while waiting
may allow a new wave to allocate them and start earlier.**"*
Given a store-commit latency of ~**300** cycles (§5.7.9, printed 240), this converts a long
tail into occupancy. See `mi400-pattern-spg-stalls` S12.

## Cross-links
- Full residency-resource treatment: see `mi400-occupancy-resources`
- SPG stall triage: see `mi400-pattern-spg-stalls`
- SPI counters: see `mi400-cpc-spi` and `mi400-pmc-records`
- TDM staging: see `mi400-tdm-programming`
- LDS conflict diagnosis: see `mi400-pattern-lds-conflicts`
- PMC collection strategy: see `mi400-technique-pmc-strategy`