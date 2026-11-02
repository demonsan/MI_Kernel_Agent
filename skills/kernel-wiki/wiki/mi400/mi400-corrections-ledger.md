---
{
  "id": "mi400-corrections-ledger",
  "title": "Corrections Ledger — Verified Corrections Against Primary Source Documents",
  "type": "technique",
  "arch": "mi400",
  "classification": "private",
  "confidence": "cross-checked",
  "tags": [
    "corrections",
    "ledger",
    "errata",
    "version-conflicts",
    "uncertainty"
  ],
  "ip_blocks": [],
  "sources": [
    "spg-mi400",
    "glxss-mi400",
    "perfmon-mi400"
  ],
  "related": [
    "mi400-sources-registry",
    "mi400-tdm-sync",
    "mi400-tdm-programming",
    "mi400-lds-gl0",
    "mi400-gl1a-gl1c",
    "mi400-glarb",
    "mi400-gl2-ea",
    "spg-performance-index",
    "mi400-dependency-counters",
    "mi400-async-multicast-paths",
    "mi400-occupancy-resources",
    "mi400-instruction-throughput",
    "mi400-instruction-latency",
    "mi400-valu-coexec",
    "spg-mi400",
    "mi400-ecc-reliability",
    "mi400-valu-performance-classes",
    "mi400-wmma-hazards",
    "mi400-scalar-pipeline",
    "mi400-cache-scope-temporal-hints",
    "mi400-gpr-banking",
    "mi400-technique-pmc-strategy",
    "mi400-event-xdlmacc",
    "mi400-event-wmma-cycles",
    "mi400-event-lds-bank-conflict",
    "mi400-event-gl1c-multicast-unicast",
    "mi400-event-accum-prev-level",
    "mi400-attribution-rules",
    "mi400-trace-att-sqtt",
    "matrix-efficiency-metrics",
    "mi400-pattern-gl2-hbm-remote"
  ]
}
---

# Corrections Ledger

This page records corrections verified against primary source documents. All entries reference specific source line/page locators. This is the canonical corrections record for the private knowledge pack; it supersedes any contradictory claims in MEMORY.md or other working notes.

## 1. TDM Counter Limits (SPG §4.10.8 p207)

**SPG lines ~9032–9044 EXPLICITLY specify**:

| Limit | Value | Counter | Scope |
|-------|-------|---------|-------|
| Issue to XACK | 3/wave | TENSOR_WAVE_CNT (2-bit) | Per wave |
| Issue to XACK | 6/SIMD | TENSOR_SIMD_CNT (3-bit, max value 6) | Per SIMD |
| Issue to COMPLETION | 63 | TENSORcnt (6-bit) | Per wave |

**Correction**: These are NOT "merely measured claims." They are explicit hardware limits specified in the authoritative Shader Programming Guide. Never conflate XACK with completed LDS visibility — XACK means the descriptor slot is freed; data is in LDS only after tensor_done/TENSORcnt decrement.

**Counter register summary encoding**: TENSOR_WAVE_CNT uses 2-bit encoding (not a 6-bit counter), TENSOR_SIMD_CNT uses 3-bit encoding (max value 6, not a general-purpose counter). Only TENSORcnt is 6-bit.

## 2. TDM Direct-Copy Compliance Conditions (SPG §4.10.2 pp200–201)

**SPG lines ~8742–8753 explicitly list**:

1. The fetch is 128 B or 256 B AND Global Address at least 128 B aligned
2. The **first tile dimension is exactly 128 B, OR greater than or equal to 256 B**
3. LDS address is at least 4 B aligned
4. Padding interval must be ≥128 B; for best performance should be 128 B granular

**Correction**: The first-tile-dimension condition is NOT "any size ≥128 B." The spec explicitly says "128 B, or greater than or equal to 256 B." This means dimensions of 129–255 B are NOT direct-copy compliant. Compliant ≠ guaranteed optimized path (§4.9.9 states: "Due to limitations on the number of outstanding direct copies operations that may be in-flight in the WGP-cache, a direct-copy compliant operation may or may not follow the optimized path").

## 3. TDM EXEC and Lane Semantics (SPG §4.10)

**Correction**: EXEC is IGNORED for TDM, including `EXEC==0`. No per-lane VGPR data transfer. D# descriptor is 2 SGPR groups for ≤2D or 4 groups for ≤5D. Do not claim per-lane VGPR address generation.

## 4. TDM Ordering and Completion (SPG §4.10.8)

**Correction**: Same-wave TDM ops complete in order with each other. Cross-wave TDM ops and TDM vs. other memory classes are UNORDERED. TENSORcnt is distinct from ASYNCcnt (different counters, different wait instructions). Need BOTH producer completion (TENSORcnt==0 for that op) AND consumer done with prior data before reusing LDS ring slots.

## 5. LDS Allocation Granularity

**Versioned conflict**: Perfmon P10 lists LDS granularity as 1 KB. SPG §3.3.4 (MI450-B0 spec, 10-July-2026) lists 2 KB blocks. Prefer SPG for MI450-B0 stepping; flag versioned conflict. The 384 KB combined SRAM is partitioned in 64 KB chunks between LDS and WGP$.

## 6. GLXSS P16 Return Data Flow

**Correction**: The return data arrow in P16 flows `GL2C → GL2R → GLARB`, bypassing GL2A. Do NOT reverse the "Data" arrow to describe read returns as going through GL2A. The request path (`GLARB→GL2R→GL2A→GL2C`) and return path (`GL2C→GL2R→GLARB`) are diagram-visible separate routes. This does NOT claim absence of control arbitration — credit/free flows also exist.

## 7. GL1C Counter Budget

**Correction**: GL1C has FOUR perf counters TOTAL per stated block instance, NOT 4 unicast + 4 multicast. The tracker distinction (unicast vs. multicast) is in event selection, not separate counter budgets. Perfmon P11 lists "GL1C: 4."

## 8. GLXSS Channel Count Scope

**Correction**: GLXSS P7 "17 TCP + 17 SQC ⇒ 2 × 12 GL1C" conflicts with Perfmon P4 "12 GL1/SE." Both original phrasings retained; counting scope unresolved. Do NOT call it "resolved" by reconciling with GL2 96/AID counts alone.

## 9. GL2A Hash / NPS

**Correction**: GLXSS P17 NPS1 and NPS2 merged table cells use hash[12:11]. NPS4 uses high channel bit range-select plus low hash. NPS8 has HBM range mapping as shown. The 72 GB HBM partition figures are example partition selection — do not treat as universal software-visible allocations.

## 10. LPDDR

**Correction**: The LPDDR diagram in GLXSS slides does NOT prove on-package LPDDR exists in this GPU.

## 11. GL1→EA Link Width (GLXSS P7)

**Correction**: PPT label "GL1→EA 64B" may be typo vs. topology (GL1 does not reach EA directly); preserve label and flag. Do NOT claim a direct GL1→EA bypass path exists.

## 12. TCP/GL1C Capacity

**Correction**: GLXSS P7 shows TCP/WGP$ = 256 KB, 64 sets, 32 ways, 128 B cache line. Perfmon GL0 and LDS capacities are different partitions of the same 384 KB WGP combined SRAM — they may not represent independent fixed universal capacities. Do NOT claim a universal fixed 256 KB TCP/WGP$ across all configurations; the 384 KB total SRAM is partitioned with at least 64 KB for WGP$ and up to 320 KB for LDS, in 64 KB chunks.

## 13. GL2 Capacity and Physical Ownership

**Correction**: GLXSS cites "96 channels shared between 4 XCDs" and 192 MB/package; Perfmon says 96 GL2C/AID. Do not collapse physical ownership/locality into a single uniform-cache assumption. The mapping between GL2C channels and HBM stacks is not specified in available sources.

## 14. Image-Only PMC Event Tables

**Correction**: Perfmon P16, P18, P19, P20, P22, P23, P25, P26 have event tables that are image-only in the extracted text. Absence of event names in extracted text does NOT prove the original PDF has none. For currently captured families, `event_name` and `selector` remain `null` with `binding_status: unbound`. Actual event binding requires the MI400 perfmon event list / register spec.

## 15. GLXSS Link Widths Are NOT Bandwidth

**Correction**: PPT labels bandwidth in bytes (B), no per-cycle unit or frequency stated. Do NOT turn these interface widths into GB/s or cache-beat assumptions without explicit frequency/cycle data.

## 16. GL1 Scope Ambiguity

**Correction**: GLXSS P7 "17 TCP + 17 SQC => 2 x 12 GL1C" conflicts with Perfmon P4 "12 GL1/SE." Both original phrasings retained; counting scope unresolved. Do NOT call it "resolved" by reconciling with GL2 96/AID counts alone. This is a scope/document ambiguity, not a counting error.

## 17. TDM XACK and Completion (SPG section 4.10.8 p207)

**Correction**: The 3/wave to XACK and 6/SIMD to XACK limits are source-reported from SPG, not measured. The 63-to-completion (TENSORcnt) limit is from the same authoritative source. Do NOT characterize these as "measured" or "microbenchmark-derived" — they are explicit hardware limits in the SPG. Local measurement would only serve as implementation confirmation.

## 18. GL2 Return Data Flow (GLXSS P16)

**Correction**: The return data arrow in P16 flows GL2C->GL2R->GLARB, bypassing GL2A. The request/source write data forward path is GLARB->GL2R->GL2A->GL2C. These are diagram-visible separate routes. Do NOT reverse the return arrow through GL2A. Credit/free control flows exist alongside both paths.

---

# Additions from task `spg-performance-opus` (2026-09-09)

All items below were **re-derived from the SPG in this pass**, not copied from prior notes.
Citations use `§section, printed P (physical P+9)`. Full record:
`tasks/spg-performance-opus/SEMANTIC_VERIFICATION.md`.

## 19. SPG Page Numbering — physical 348 vs printed 339

The PDF has **348 physical pages**: physical 1–9 are roman frontmatter (printed i–ix), physical
10–348 are printed body pages 1–339. **`printed = physical − 9`.** Verified twice (embedded PDF
page labels; page-footer text `2 of 339` on physical 11). **Do not conflate the printed body
pagination with the physical page count.** SHA-256 `fcfcdb92…b2d1c0fc`, build tag
`main:1d601ac1`. See `spg-mi400`.

## 20. TDM Does NOT Use XCNT — the XACK stage is unobservable

> *"Note that Tensor ops (include load & store) **do not increment XCNT**, and XACK/xnack-error
> from TDM **does not decrement XCNT**."* — §4.10.1, printed 199 (physical 208)

**Correction/addition**: items 1 and 17 correctly record the 3/wave and 6/SIMD **issue-to-XACK**
limits, but the pack did not record that **software has no wait instruction for that stage**.
`S_WAIT_XCNT` covers ordinary VMEM translation only. Only `S_WAIT_TENSORCNT` (issue-to-
completion, capacity 63) is exposed. Do **not** suggest `S_WAIT_XCNT` as a way to observe TDM
pressure.

**Corroboration that XACK is translation, not data**: `XCNT` is defined as counting instructions
*"issued but have not yet **translated addresses** (responded with XACK or XNACK)"* (§3.1
Table 10, printed 28), and the `Global → s_wait_xcnt` latency row is annotated **"hit UTC-L0"**
(§5.7.9, printed 240 — IMAGE-VERIFIED). XACK ≈46–55 cycles vs data ≈68 cycles.

## 21. TDM and Async Direct-Copy Front-Ends Are DISTINCT — page corrected

`mi400-tdm-sync`'s comparison table previously read *"Direct-copy: Same conditions as async"*.
**That row has been corrected in this pass.**

| | TDM (§4.10.2, printed 201–202) | Async (§4.9.9.1, printed 194) |
|---|---|---|
| Rule type | **tile-dimension** | **per-lane chunks across all lanes** |
| Shape condition | **first tile dim = 128 B, or ≥256 B** | none |
| Size condition | fetch is **128 B or 256 B** | *"128B or more aligned chunks"* |
| LDS alignment | **≥4 byte** | not separately stated |
| Padding | interval **≥128 B**, best 128 B granular | n/a |

Only the **back-end** WGP$ bypass is shared. Item 2 stands and is reinforced; item on
"backend cache-bypass shared but NOT identical front-end" is now quantified.
IMAGE-VERIFIED on printed 202.

**Mechanism for why the back end is shared** (§4.10.1, printed 199): *"The TDM breaks down
tensor load/store into a series of `GLOBAL_LOAD_ASYNC_TO_LDS`, `CLUSTER_LOAD_ASYNC` or
`GLOBAL_STORE_ASYNC_FROM_LDS` **behind the scenes**."*

## 22. Non-Cluster Multicast: TDM and ISA Behave DIFFERENTLY (safety-critical)

| Path | Outside a cluster |
|------|-------------------|
| ISA `CLUSTER_LOAD_*` | *"downgraded to global loads"* — **SAFE** (§4.9.8, printed 192) |
| **TDM** `D#.workgroup_mask != 0` | *"**MI450/MI430 did not implement the logic** to force waves not in a cluster to downgrade these … so they **may cause a hang or data corruption**. Arcadia may fix this GL1…TBD."* (§4.10, printed 198) |

**Correction**: do **not** generalize the safe ISA downgrade to the TDM path. Table 80
(printed 204): `Workgroup_mask` *"must be zero when not in a cluster."* Guard on
`IB_STS2.clusterID >= 1`. A third behaviour exists: cluster **barrier** instructions become NOP
outside a cluster (§2.3, printed 24).

## 23. Multicast Amplification Is Capped at 5× by GL1 Merge Width

> *"**MI400's GL1 can merge at most 5 requests together into a data return**, so this can
> achieve **at most 5× data return amplification**."* — §4.9.8, printed 192 (physical 201)

Also: *"**Multicast loads bypass (force-miss) the WGP$ regardless of SCOPE/Temporal bits.**"*
And waves must supply the **same M0** value or *"the loads may not be combined"*.
A 16-workgroup cluster **cannot** obtain 16× amplification from one multicast.

## 24. LDS Bank/Segment Structure Quantified

§4.7.1, printed 160 (physical 169): **64 banks × 4 bytes** (64 SRAMs of 256×32), **6 segments**,
total 384 kB, and `ADDR[18:0] = { Segment[2:0], SRAM_address[7:0], Bank[5:0], ByteInBank[1:0] }`.

**⇒ Bank index is `ADDR[7:2]`; the bank set repeats every 256 bytes.**
**⇒ 384 kB / 6 segments = 64 kB per segment = exactly the stated partition chunk**, so
`MI400_LDS_SEGMENT_CONFLICT` refers to these 6 physical rows.

Item 5's two granularities are now both grounded: **2 KB** = per-workgroup *allocation* block
(§3.3.4); **64 kB** = *partition/segment* chunk. The Perfmon-P10-vs-SPG 1 KB/2 KB conflict
**remains unresolved**.

## 25. LDS Float-Atomic Cliff Is Structural, Not a Conflict

§5.7.6, printed 236 (physical 245): LDS has **1 atomic unit per CU** for **F32 Add**,
**PK_ADD_F16/BF16** and **F64 Add**, versus **32** for Int32 and **16** for Int64/F64-Cmp-Min-Max.
Each unit is a 3-cycle pipeline accepting one lane per 3 cycles ⇒ `DS_ADD_F32` repeat rate
**96**. The source states these were measured *"with every thread using a **different** dword
address"* — i.e. **conflict-free**.

**Correction to diagnostic reasoning**: a slow LDS float-atomic kernel with a **flat**
`MI400_LDS_BANK_CONFLICT` is **not** a layout problem. Padding will not fix it.

## 26. SGPRs Are Fixed — Not an Occupancy Lever

§3.3.1.1, printed 30 (physical 39): *"**Every wave is allocated a fixed number of SGPRs**"* —
106 normal + VCC + **16 TTMP**; physically allocated as `128 × WaveID`. Confirmed by §3.1
Table 10 (printed 27).

**Correction**: reducing scalar register usage does **not** improve occupancy on MI400.
`mi400-pattern-occupancy`'s "register-limited" branch is **VGPR-only**. VGPRs allocate in
**16-VGPR blocks** from a pool of **64 blocks** per SIMD (§3.3.2.1, printed 32–33).

## 27. Waves per SIMD Is NOT Unambiguously Stated (blocks absolute occupancy claims)

§5.2.3, printed 215 (physical 224) says `wave_slot_number` is *"a constant **0..9**"* while the
**adjacent pseudocode** loops *"For waves N = **0..15**"*.

**Correction**: **do not quote an absolute maximum waves/SIMD** from the SPG. Any occupancy
table derived from the 64-block VGPR pool must be labelled **inference** and capped by this
unresolved limit. The source's own stated VALU-saturation target is **5 waves** for a dependent
`V_FMA_F32` chain (§5.7.5.1, printed 236).

## 28. Chapter 5 Values Are Vendor ESTIMATES, and §5.7.9 Is Self-Flagged as Unreliable

§5 preamble (printed 212): *"Performance metrics in this chapter are **estimates and are not
guaranteed** to be maintained in any specific scenario."*
§5.7.9 (printed 238): latency data *"is approximate and may vary slightly between chips"*;
*"It is **borderline-impossible to get right**"*; and an unresolved TODO — *"MI400's WGP layout
has different latencies for near and far SIMDs (**likely 2 clk diff**). **Test & document this.**"*

**Correction**: no §5 number may be presented as a guarantee or as a measurement. There is a
documented ±~2 cycle SIMD-position uncertainty on every latency figure.

## 29. MI400 Is Wave32-Only — Wave64 Table Columns Are Inherited Text

§5 preamble (printed 212): *"**MI400 does not support wave64** so ignore any comments about
wave64 operation in this or subsequent chapters."*
**Yet §5.7.9's latency table retains a fully populated "Wave64 waitstates" column**
(IMAGE-VERIFIED, printed 239). **Correction**: those values are inherited, not MI400 facts.
Likewise §9.2's waterfall example uses `S_MOV_B64 …, EXEC` — wave64-shaped code in a
wave32-only part.

## 30. Stepping-Specific Removals and Inherited Text in §4.10

- *"**TENSOR_STOP and TENSOR_SAVE no longer exist in MI450.** Ignore any references to them in
  this chapter."* (§4.10.1, printed 199) — **yet the §4.10.1 tracking table still lists
  `tensor_save`/`tensor_stop` rows, and §3.2.2.1 (printed 29) still says "Includes: TENSOR_STOP
  and TENSOR_SAVE."** Inherited historical text.
- *"MI450 does not suppport context save and restore for TDM."* (verbatim incl. typo, §4.10.5,
  printed 206) — the surrounding CWSR procedure is therefore aspirational for MI450.
- Reduced-rate VALU fuses *"**do not exist in MI450 (XCD-ML)**, but **do exist in MI430
  (XCD-HPC)**"* (§5.6, printed 227).

**Correction**: do not promote removed-instruction text or MI430-only fuse behaviour to current
MI450 silicon fact.

## 31. Source-Internal Inconsistencies — PRESERVED, NOT "FIXED"

| # | Conflict | Location (printed) |
|---|----------|--------------------|
| C1 | `VM_VSRC` counter is 4 bits but its `S_WAIT_ALU` **wait field is only 3 bits** (7 = "don't wait") | §4.3.7.4, 91 |
| C2 | Wave slots `0..9` vs `0..15` (see item 27) | §5.2.3, 215 |
| C3 | §5.6 fuse table heading says **MI430**, body says *"only for MI450/XCD-ML"*, caption says **MI430** | §5.6, 228 |
| C4 | VALU table column header reads **`MI430/XCD-HPCGP`** (typo) — IMAGE-VERIFIED as printed | §5.7.5, 233–234 |
| C5 | Row *"Global **store** → `s_wait_loadcnt`"* (300 cycles) names the load counter for a store | §5.7.9, 240 |
| C6 | Cluster barrier: WGP0 ~30, WGP8 **81**, note *"add 7 cycles/WGP"* ⇒ 30+56 = **86 ≠ 81**; note attached to the wrong row | §5.7.9, 240 |
| C7 | `S_INCPERFLVL`/`S_DECPERFLVL` vs `S_INCPERFLEVEL`/`S_DECPERFLEVEL` | §5.1 (213) vs §8.1 (287) |
| C8 | *"When **disable_perf==0**, no wave-specific events are counted"* — reads inverted | §8, 287 |
| C9 | D# Group 0 lists `125:121 (5) reserved` **and** `121 (1) reserved` — overlapping bit | Table 79, 203 |
| C10 | §4.10.2 pseudocode uses `D#.data_size` **un-decoded** in `Maddr` and mixes `tensor_dim0_stride` with `tile_dim1_stride` | §4.10.2, 201 |
| C11 | *"two VALU instructions per cycle per SIMD32 … from different waves"* (§5.7.5, 233) vs *"**Currently no chips support co-issue**"* (§5.6, 229) | §5.7.5 vs §5.6 |
| C12 | §5.7.9.1 says **7** VA writes to SGPRs in flight; §5.3.1.3 gives `VA_SDST` max **15** | 240 vs 217 |
| C13 | MI430 co-exec footnote reads `1x1x6x128_F8F6F4` — almost certainly `16x16x128` | §5.3.5.2.2, 224 |
| C14 | §5.7.6 attributes LDS *"continuous rates"* needing 2 waves to the size of **`KMcnt`** (the scalar/message counter) | §5.7.6, 236 |
| C15 | §5.6 fuse table `op*bits/clk` does not equal `OPS/clk × #bits` for WMMA F6, F8-block-scale and F4 | §5.6, 228 |

## 32. D# `data_size` Is an ENCODED Field

Table 80 (printed 204 / physical 213): `data_size` is **2 bits** — `0: 1 byte, 1: 2 byte,
2: 4 byte, 3: 8 byte`. The §4.10.2 pseudocode decodes it: `dataSize = (1 << D#.data_size)`.
**Never treat the encoded field value as a byte count.** (See C10 — the same pseudocode also
uses it un-decoded in one place.)

Also reconfirmed in this pass: `global_addr` is **57 bits, bits 120:64**, and is the
*"Global address of **tile start** in memory, in bytes"* — **not** the tensor base (Table 79,
printed 203; §4.10.2 field table, printed 200).

## 33. Unsafe / Deprecated Code Present in the Source — Do Not Extract as Guidance

- **§9.1 (printed 288)** presents a **deliberately broken** cache-invalidation sequence before
  giving the fix. The broken form must never be extracted as a recommended pattern.
- **§9.1 and §5.x** use `S_WAITCNT`, which §4.3.7 Table 35 marks **DEPRECATED** —
  *"maintained only for interim backward compatibility and will be removed in the near future."*
- **§9.2** waterfall example uses wave64-shaped `S_MOV_B64 …, EXEC` (see item 29).
- **§4.3.7.4** `SCHED_MODE=1` (full expert mode) is source-discouraged: *"considered
  **experimental and should not be used**. It is not well tested and is quite complex to use."*
- **§5.3.5.2.2**: *"The VALU **cannot detect hazards** between co-executing XDL instructions and
  core/side/trans ops"* — a **silent-wrong-answer** class of bug requiring software `V_NOP`
  padding.

## 34. SPG Is NOT a PMC-Binding Source (reinforces item 14)

§8, printed 287 (physical 296): the full performance-counter list is deferred to
`GFX12_SH_perfcounter_users_guide.docx`, which is **not** among the available sources.

**Correction**: this is positive evidence that the **SPG** cannot supply event names or
selectors — it is **not** evidence that named events do not exist. All 13 PMC blocks / 74
coverage records remain `binding_status: unbound` with `event_name`, `selector`, `raw_units`,
`normalization` and `aggregation_scope` = `null`. **No binding was derived in this pass from any
ISA mnemonic or from any dependency/completion counter name** (`TENSORcnt`, `ASYNCcnt`,
`LOADcnt`, `XCNT`, `VA_VDST`, `VM_VSRC`, `SA_SDST`, …). See `mi400-dependency-counters` §0.

§8 also documents a **stochastic performance sampling** feature (selects one wave per SIMD at a
programmable interval; records PC, attempted instruction type, and **why it did not issue**) and
**thread trace** (limited to **one WGP per SE** for instruction execution). **Neither has an
available binding or enable sequence**, so neither can be planned as a PMC pass.

---

## 35. Phase 2 independent re-verification — findings (2026-09-09)

An independent Phase 2 reviewer re-derived the primary-source facts **without relying on Phase 1
conclusions**, and re-checked every load-bearing quantitative claim against
`MI400_Shader_Programming.pdf` directly.

**Re-confirmed independently** (all verbatim from the PDF text layer):
- 348 physical pages, SHA-256 `fcfcdb92…b2d1c0fc`; embedded page labels give physical 1–9 = `i`–`ix`
  and physical 348 = `339`. **`printed = physical − 9` re-derived from a third method** (page
  labels) and cross-checked against the footer `207 of 339` on physical 216.
- TDM counters (§4.10.8, printed 207): `TENSORcnt` per-wave **6-bit**, `TENSOR_WAVE_CNT` per-wave
  **2-bit**, `TENSOR_SIMD_CNT` per-SIMD **3-bit (max 6)**; *"limit of at most 3 tensor ops in
  flight … each SIMD is limited to 6"*, *"issue-to-completion limit is 63"*.
- *"Tensor ops … **do not increment XCNT**, and XACK/xnack-error from TDM **does not decrement
  XCNT**"* (§4.10.1, printed 199) — item 20 stands.
- *"the first tile dimension is 128B, or greater than or equal to 256B"* (§4.10.2, printed 202)
  and *"128B or more aligned chunks across all lanes"* (§4.9.9.1, printed 194) — item 21 stands;
  the 129–255 B dead zone is real.
- *"MI450/MI430 did not implement the logic to force waves not in a cluster to downgrade … may
  cause a hang or data corruption"* (§4.10, printed 198) — item 22 stands.
- *"MI400's GL1 can merge at most 5 requests together into a data return"* (printed 192) — item 23.
- LDS: *"64 banks, each of which is 4-bytes wide"*, *"6 rows … called 'segments' for a total of
  384kB"*, `ADDR[18:0] = { Segment[2:0], SRAM_address[7:0], Bank[5:0], ByteInBank[1:0] }`
  (printed 160) → `Bank = ADDR[7:2]` confirmed. **Partition granularity 64 kB chunks** vs
  **allocation granularity 2048 B blocks** (printed 36) are correctly kept distinct — item 24/5.
- `DS_ADD_F32` repeat rate **96**, **1** F32-Add atomic unit per CU, *"1/96 rate (32 lanes take 96
  cycles)"* (printed 236) — item 25 stands, and this page is now **image-verified**.
- *"All waves are allocated 106 SGPRs + 16 TTMPs"* (printed 27) — item 26 stands.
- *"MI400 operates only in WGP-mode"* (printed 36) — confirmed.

**Defects found and fixed in Phase 2**:
1. `mi400-instruction-throughput` §4 quoted §5.7.6 as *"limited to **one** SIMD-pair"*. The source
   prints *"limited to **once** SIMD-pair"*. Inside a block marked **verbatim** this silently
   normalised a source typo, contrary to this pack's own preserve-as-printed rule. **Fixed** —
   now rendered `once [sic]` with a note.
2. `COVERAGE_INVENTORY.md` stated *"4 were read with Opus image input"* while
   `PENDING_VISUAL_REVIEW.md` itemised **8** confirmed rows. Stale count. **Fixed** (now 8 for
   Phase 1 + 1 added in Phase 2 = 9).
3. Two `visual-review: pending` flags on printed 236 were **resolved** by Phase 2 image input
   rather than left open; the transcription was found correct cell-for-cell and re-flagged
   `IMAGE-VERIFIED`.

**No quantitative claim was found to be wrong.** 92 `printed N (physical M)` citation pairs across
all 34 private pages were machine-checked; **0 mismatches**. No correction in this ledger was
weakened or reversed.

---

## 36. C1–C15 per-item status table (Batch 2, 2026-09-09)

Item 31 above **lists** the fifteen source-internal inconsistencies. This section **tracks**
them: for each item it records both conflicting passages with exact locators, the scope each
side applies to, the interpretation this pack adopts, and whether the item is **resolved**
(the pack adopts one side with a documented rationale) or **unresolved** (both sides remain
equally plausible from the source alone).

**Standing rules that constrain every resolution below** — restated because they were the
main risk in this pass:

> **R1. Non-cluster multicast behaviour is per-path and must NOT be generalised.**
> The TDM cluster-load hazard (§4.10, printed 198) and the ISA `CLUSTER_LOAD_*` downgrade
> (§4.9.8, printed 192) are **two different behaviours of two different paths**. Neither may
> be extended to "all `CLUSTER_*` instructions" or to "TDM in general". See item 22 and D1 in
> `SEMANTIC_VERIFICATION.md`.
>
> **R2. ISA dependency counters are NEVER mapped to PMC events.**
> `TENSORcnt`, `ASYNCcnt`, `LOADcnt`, `STOREcnt`, `DScnt`, `KMcnt`, `XCNT`, `VA_VDST`,
> `VM_VSRC`, `SA_SDST`, `VA_SDST`, `VA_SSRC`, `VA_VCC`, `SA_EXEC`, `VA_EXEC`, `SA_M0` and
> `TENSOR_WAVE_CNT`/`TENSOR_SIMD_CNT` are **wave-private scoreboard state**. No resolution
> below creates, renames or binds a PMC event. All 13 blocks / 74 records remain `unbound`.

### Legend

| Status | Meaning |
|---|---|
| **RESOLVED** | The pack adopts one reading; the rationale is recorded and the losing reading is preserved, not deleted. |
| **UNRESOLVED** | Both readings remain plausible from the source. The pack **makes no claim that depends on the difference**, and says so on the affected page. |
| **PARTIAL-RESOLVED** | *(class introduced in Batch 3; see §40.6.)* New evidence eliminated at least one candidate explanation and constrained the remainder, but the source still supports more than one reading. The pack adopts the **conservative** side. **Not** a synonym for RESOLVED. |

### Status table

| # | Passage A (locator) | Passage B (locator) | Scope each side applies to | Interpretation adopted by this pack | Status |
|---|---|---|---|---|---|
| **C1** | §5.3.1.3 ALU dependency counter table lists `VM_VSRC` **Max 15** — printed 217 (physical 226) | §4.3.7.2 memory counter table gives `VM_VSRC` **Size 4 bits**; §4.3.7.4 adds *"the `VM_VSRC` counter is **4 bits**, but the **wait field** for `VM_VSRC` is only **3 bits**"* — printed 88, 91 (physical 97, 100) | Both describe the **same** counter. A is the *counter maximum*; B is the *counter width* and, separately, the **`S_WAIT_ALU` immediate-field width**. | **Not a numeric conflict.** 4 bits ⇒ max 15, so A and B agree. The real, load-bearing fact is the **third** value: the wait field is **3 bits**, so a wave can only *express* a wait of 0–7 (7 = "don't wait") against a counter that can reach 15. **Adopted: counter max 15, counter width 4 bits, wait-field width 3 bits — three distinct numbers, all recorded.** `mi400-dependency-counters` carries all three. | **RESOLVED** |
| **C2** | §5.2.3: *"`wave_slot_number` is a constant **0..9**"* — printed 215 (physical 224) | §5.2.3 adjacent pseudocode: *"For waves N = **0..15**"* — printed 215 | Same section, same page, same feature (random wave priority). One is a field range, the other a loop bound. | **No reconciliation is possible from this page alone**, and waves-per-SIMD is not stated elsewhere in the SPG. **Adopted: no absolute waves-per-SIMD figure is claimed anywhere in this pack.** `mi400-occupancy-resources` and `mi400-pattern-occupancy` express occupancy only in *relative* terms (the source's own "5 waves/SIMD" target) and explicitly flag C2. **Every absolute occupancy claim is suppressed.** | **UNRESOLVED** |
| **C3** | §5.6 heading: *"**MI430** XCD-ML Calculation for fuses"*; table caption: *"**MI430** Calculation for FUSES"* — printed 228 (physical 237) | §5.6 body sentence immediately following the heading: *"This table is only for **MI450/XCD-ML**"* — printed 228 | The **same fuse table**. Note the heading itself is internally contradictory: it pairs chip name **MI430** with die name **XCD-ML**, and §1/§5.6 elsewhere bind XCD-ML→MI450 and XCD-HPC→MI430. | The heading is **internally inconsistent** (MI430 + XCD-ML), the body is **not**. But §5.6 also states the fuses *"do not exist in MI450 (XCD-ML), but do exist in MI430 (XCD-HPC)"* (printed 227) — which contradicts the body's "only for MI450/XCD-ML". **Two of the three statements point to MI430; one points to MI450, and the die-name pairing is broken in the heading.** **Adopted: chip attribution of the §5.6 fuse table is NOT determined.** `mi400-valu-coexec` §4.3 publishes the table with an explicit "chip attribution ambiguous (C3)" banner and makes **no** MI450-vs-MI430 fuse claim. | **UNRESOLVED** |
| **C4** | §5.7.5 repeat-rate table dependent-column header: *"**MI430/XCD-HPCGP** Dependent"* — printed 233–234 (physical 242–243), **IMAGE-VERIFIED** | Adjacent independent-column header: *"MI430/XCD-HPC Independent"* — printed 233–234, **IMAGE-VERIFIED** | Two adjacent columns of one table, both labelled for the **same** chip. | "HPCGP" appears nowhere else in the document; "XCD-HPC" appears throughout. **Adopted: `HPCGP` is a typographical error for `HPC`; both columns describe MI430/XCD-HPC.** Rationale: a two-column-wide die name that occurs exactly once, adjacent to the correct spelling, in a table whose row semantics require a matched independent/dependent pair. The header is **preserved as printed** in `mi400-instruction-throughput` with a `[sic]` note. | **RESOLVED** |
| **C5** | §5.7.9 latency table row: *"Global **store** → `s_wait_loadcnt`"*, 300 cycles — printed 240 (physical 249), **IMAGE-VERIFIED** | §4.3.7.2: stores increment **`STOREcnt`**, not `LOADcnt`; `LOADcnt` covers *"image/buffer/flat/scratch/global **loads**, atomic-with-return, `GLOBAL_INV`"* — printed 86–88 (physical 95–97) | A is one row of a latency table; B is the architectural counter definition. | The counter definition in §4.3.7.2 is **normative**; a table row label is not. **Adopted: the row's label is an error; the 300-cycle figure is retained for a global store, and the correct wait counter for a global store is `STOREcnt`.** `mi400-instruction-latency` prints the row verbatim **and** carries the correction inline. **The 300-cycle value itself is NOT altered** — only the counter name is corrected, and only in commentary. | **RESOLVED** |
| **C6** | §5.7.9: cluster-barrier latency **WGP0 ≈ 30**, **WGP8 = 81** — printed 240, **IMAGE-VERIFIED** | §5.7.9 note attached to the **WGP8** row: *"for WGP0. add 7 cycles/WGP"* — printed 240, **IMAGE-VERIFIED** | Same two-row table plus one footnote. Arithmetic: 30 + 7×8 = **86 ≠ 81**. Implied slope from the data: (81−30)/8 = **6.375** cycles/WGP. | Three quantities are mutually inconsistent and **any two could be the correct pair**. The note is also attached to the wrong row (it says "for WGP0" but sits on WGP8). **Adopted: the two measured endpoints (≈30 and 81) are published; the "+7 cycles/WGP" interpolation rule is NOT used, and no cluster-barrier latency is claimed for WGP1–WGP7.** `mi400-instruction-latency` and `mi400-memory-ordering-barriers` both carry the endpoints only. | **UNRESOLVED** |
| **C7** | §5.1: `S_INCPERFLVL` / `S_DECPERFLVL` — printed 213 (physical 222) | §8.1: `S_INCPERFLEVEL` / `S_DECPERFLEVEL` — printed 287 (physical 296) | Two chapters naming what is evidently the same instruction pair. | **Adopted: the pack does not assert a canonical spelling.** Both are recorded, each with its own locator, in `mi400-issue-arbitration` and `mi400-technique-pmc-strategy`. **No code, no macro and no profiler configuration is emitted that depends on either spelling** — which is the only way this ambiguity could cause harm. | **UNRESOLVED** |
| **C8** | §8: *"When **`disable_perf==0`**, no wave-specific events are counted for this wave"* — printed 287 (physical 296) | §3.4.3 MODE register: *"`DISABLE_PERF` bit 27 — **1 = temporarily disable performance counting for this wave**"* — printed 40 (physical 49). §3.4.2 `STATE_PRIV` bit 19: *"Performance counters are **enabled** for this wave"* (`PERF_EN`). §3.5.2: `DISABLE_PERF` initialised *"from SPI register: `SPI_SHADER_PGM_RSRC1.disable_perf`"* — printed 50–51 | A is §8's prose; B is the register-field definition in three places found in **Batch 2** (§3.4.2, §3.4.3, §3.5.2 were `NOT-REVIEWED` in Batch 1, which is why this could not be resolved before). | **NEWLY RESOLVED IN BATCH 2.** Three independent register definitions agree that **`DISABLE_PERF == 1` disables counting**, so `disable_perf == 0` **enables** it. §8's sentence is therefore **inverted**. **Adopted: `DISABLE_PERF=1` ⇒ counting off; `DISABLE_PERF=0` ⇒ counting on.** Recorded in `mi400-technique-pmc-strategy`. **This changes no PMC binding** — it is a mode-bit polarity, not an event. | **RESOLVED** |
| **C9** | Table 79 (D# Group 0) lists `125:121 (5 bits) reserved` — printed 203 (physical 212) | The same table also lists `121 (1 bit) reserved` — printed 203 | One bit-field table; bit 121 is assigned twice. | Both entries say **reserved**, so the overlap has **no semantic consequence**: bit 121 is reserved either way. **Adopted: bit 121 is reserved. The overlap is a table-authoring artifact with no behavioural impact.** `mi400-tdm-programming` records the field map with the note. Visual confirmation of Table 79 remains pending but **cannot change the conclusion**, because both candidate readings agree. | **RESOLVED** |
| **C10** | §4.10.2 pseudocode uses `D#.data_size` **un-decoded** inside the `Maddr` expression, and mixes `tensor_dim0_stride` with `tile_dim1_stride` — printed 201 (physical 210) | The same §4.10.2 pseudocode elsewhere decodes it: `dataSize = (1 << D#.data_size)`; Table 80 defines `data_size` as a **2-bit encoded field** (`0:1B, 1:2B, 2:4B, 3:8B`) — printed 201, 204 (physical 210, 213). Prose defines strides as `tensor_dim[0-3]_stride`. | Both inside §4.10.2 / Table 80; one is normative field definition, the other is illustrative pseudocode. | The **field definition is normative**; pseudocode is not. Treating the encoded value as a byte count would give 0/1/2/3 bytes instead of 1/2/4/8 — an obvious impossibility for `data_size==0`. **Adopted: `dataSize = 1 << D#.data_size` always. The `Maddr` pseudocode is erroneous as printed.** Recorded in item 32 and in `mi400-tdm-programming`. The stride-name mixing is likewise treated as a pseudocode typo; the **prose** names (`tensor_dim[0-3]_stride`) are authoritative. | **RESOLVED** |
| **C11** | §5.7.5: *"two VALU instructions per cycle per SIMD32 … from different waves"* — printed 233 (physical 242) | §5.6: *"**Currently no chips support co-issue**"* — printed 229 (physical 238) | A describes an architectural *capability* of the SIMD32; B describes *product availability*. **These are different kinds of statement.** | The two are reconcilable if A is read as architectural capability and B as the shipped configuration — but **the source never says so**, and A is written in the present indicative. **Adopted: the pack claims NO co-issue throughput anywhere.** `mi400-issue-arbitration` §co-issue records both sentences side by side and states that co-issue **must not be assumed available**. Every throughput figure in `mi400-instruction-throughput` is single-issue. **Note the distinction from co-*execution*, which IS supported and IS published** (§5.3.5.2.2, image-verified) — co-issue ≠ co-execution, and conflating them is the trap here. | **UNRESOLVED** |
| **C12** | §5.7.9.1: **7** VA writes to SGPRs may be in flight — printed 240 (physical 249) | §5.3.1.3 counter table: `VA_SDST` max **15**, `VA_SSRC` max **7** — printed 217 (physical 226) | A is prose about a structural limit; B is the dependency-counter maximum table. | `VA_SDST` (**VALU writes to SGPR destination**) semantically matches the prose "VA writes to SGPRs", giving 15; but the prose's number **7** matches `VA_SSRC`. **The prose could be describing a queue depth that is not either counter.** **Adopted: neither value is asserted as "the" limit on in-flight VALU→SGPR writes.** `mi400-gpr-banking` §10.6 and `mi400-dependency-counters` record both with the ambiguity flagged. Related and **separately** established: §5.7.5 states VALU-writes-to-SGPR throughput is limited by the SP→SQ SGPR FIFO to *"about 50% peak rate"* — a **third** statement, which is the one actually used for guidance because it is unambiguous. | **UNRESOLVED** |
| **C13** | MI430 co-execution footnote: *"`*`: MI430: **1x1x6x128_F8F6F4**, F4, and Int8 take 32 cycles"* — §5.3.5.2.2, printed 224 (physical 233), **IMAGE-VERIFIED** | Every other occurrence of this instruction family in the document is `16x16x128_F8F6F4` (e.g. §5.7.5 printed 234; §4.6.12 printed 148–150, **IMAGE-VERIFIED in Batch 2**) | A is one footnote; B is the consistent naming across three separate sections. | `1x1x6x128` is not a legal WMMA shape anywhere in the ISA. Batch 2's image verification of §4.6.12 adds a **third** independent confirmation of `16x16x128`. **Adopted: `1x1x6x128` is a typo for `16x16x128`. Preserved as printed in `mi400-valu-coexec` with the correction noted alongside.** | **RESOLVED** |
| **C14** | §5.7.6 attributes LDS *"continuous rates"* requiring 2 waves to the size of **`KMcnt`** — printed **237** (physical **246**), in §5.7.6's trailing notes immediately before the §5.7.7 heading (§5.7.6 spans printed 236–237; Table 86 itself is on printed 236), **IMAGE-VERIFIED** | §4.3.7.2 / §3.1 Table 10: `KMcnt` is the **scalar-constant-cache and `S_SENDMSG`** counter (5 bits); LDS instructions are covered by **`DScnt`** — printed 86–88, 27–28 | A is a §5.7.6 explanatory sentence about LDS throughput; B is the normative counter definition. | `KMcnt` has **no architectural relationship to LDS**. The sentence is about sustaining LDS rates across waves, for which the relevant counter is `DScnt`. **Adopted: the `KMcnt` attribution in §5.7.6 is an error; it does not create any `KMcnt`↔LDS relationship.** `mi400-instruction-throughput` §4 publishes the Table 86 LDS rates (image-verified) and the "needs 2 waves" observation **without** attributing it to `KMcnt`. **Under R2, no counter was renamed or re-bound — only the prose attribution is rejected.** | **RESOLVED** |
| **C15** | §5.6 fuse table `op*bits/clk` column — printed 228 (physical 237), **IMAGE-VERIFIED** | The same table's `OPS-clk-wgp` × `#bits` columns — printed 228, **IMAGE-VERIFIED** | One 9-column table; the product column disagrees with the two factor columns for **WMMA F6, F8-block-scale and F4**. | **Two separate questions, deliberately not conflated. (a) TRANSCRIPTION — SETTLED.** Printed 228 was IMAGE-VERIFIED in Batch 3 (§40): the table is 9×9, no merged/blank/illegible cells, and **every cell matches the text-layer transcription exactly, including all three anomalous values**. The "linearization artifact" branch is **eliminated**. **(b) SOURCE CONTRADICTION — PARTIAL-RESOLVED.** The mismatch is real in the source and is a uniform **×4** on all three rows. The source's own *"choose the setting with the lower TOPS\*Bits/clock"* rule, on the same page, is consistent with the **printed** product column and is contradicted by the recomputed products — so the printed column is retained and **which factor column is misprinted remains undetermined**. **Conservative Reading B adopted; no derated rate is claimed for F6/F8-block-scale/F4.** Detail: §40.1–§40.2 and `mi400-valu-coexec` §4.3.1, §18. | **(a) IMAGE-VERIFIED · (b) PARTIAL-RESOLVED** |

### Summary

| Status | Count | Items |
|---|---|---|
| **RESOLVED** | **8** | C1, C4, C5, C8, C9, C10, C13, C14 |
| **PARTIAL-RESOLVED** | **1** | **C15** — *(a)* transcription **IMAGE-VERIFIED** · *(b)* source contradiction **PARTIAL-RESOLVED** |
| **UNRESOLVED** | **6** | C2, C3, C6, C7, C11, C12 |
| Total | **15** | |

> **Batch-4 review note (2026-09-09).** This summary previously read **UNRESOLVED 7**, including
> **C15** — which contradicted the C15 row directly above it (rewritten to the (a)/(b) split in
> Batch 4) and §40.6's Batch-3 summary. C15 moved `UNRESOLVED → PARTIAL-RESOLVED` in **Batch 3**;
> the §36 summary had not been advanced with it. Corrected here. **No item's substance changed** —
> only this stale count. Same defect class as §42.3.x (a rewritten row whose summary was left
> behind); logged as **§42.3.10** below.

**Every UNRESOLVED item is neutralised the same way**: the pack makes no claim that depends on
the difference, and the affected page states the ambiguity explicitly. No unresolved item is
silently resolved by picking the more convenient reading.

**Batch-2 movement**: **C8 moved UNRESOLVED → RESOLVED** on new evidence (§3.4.2, §3.4.3 and
§3.5.2, all read for the first time in Batch 2). **C13 was strengthened** by a third
independent confirmation from the image-verified §4.6.12 tables. **No item moved in the other
direction, and no previously recorded conclusion was weakened or reversed.**

---

## 37. New source-internal inconsistencies found in Batch 2 (C16–C23)

| # | Conflict | Location (printed) | Status | Effect on the pack |
|---|---|---|---|---|
| **C16** | Chapter 10 names **MI450** as having ECC (*"MI450 has ECC protection on: SGPRs, VGPRs, LDS, and cache data"*) but then states every rule conditionally (*"devices with ECC"*, *"chips with ECC present"*). **Whether MI430/XCD-HPC has ECC is never stated.** | Ch. 10 preamble + §10.1–§10.1.6, 290–291 | **UNRESOLVED** | `mi400-ecc-reliability` applies the half-rate rule to **MI450 only** and explicitly declines to extend it to MI430. |
| **C17** | `TRIG_PREOP_F64` appears **twice** in Table 85: in the `F64 trans` column (as `TRIG_PREOP_F64`) and in the `64bit integer ops` column (as `V_TRIG_PREOP_F64 (ncx)`). One instruction, two performance classes. | Table 85, 235 (**IMAGE-VERIFIED**) | **UNRESOLVED** | `mi400-valu-performance-classes` records both placements as printed and asserts **no single class** for this instruction. |
| **C18** | Table 85 renders **eight** `64bit integer ops` entries and **one** `32bit integer mul/mad` entry — **nine in total** — in **red on a pale highlight**, with **no legend**. The repeat-rate table on printed 233–234 uses red for MI450-specific values, but that legend is never stated for Table 85. | Table 85, 235 (**IMAGE-VERIFIED**) | **UNRESOLVED** | The highlight is recorded as an **observation with no assigned meaning**. Transferring the other table's legend would be an inference. |
| **C19** | §4.5.6 states the **documented intent** of prefetch (probe only, no page-table walk, no host error) and then states that **hardware does the opposite** (*"treat prefetches exactly like demand-fetches"*, host notified, *"will likely cause the process to be terminated"*). | §4.5.6, 112 | **RESOLVED** — implementation wins | `mi400-scalar-pipeline` §4.5 documents the **implementation** behaviour as authoritative and flags prefetching of possibly-unmapped addresses as a **correctness hazard**, not just a perf note. |
| **C20** | §3.4.13 says `REALTIME` is *"typically **100MHz**"* and then *"typically **27MHz** in discrete GPUs and **100MHz** in APUs"*. For a discrete MI400 part the two disagree. | §3.4.13, 49 | **UNRESOLVED** | `mi400-scalar-pipeline` §5.2 adopts **no** frequency and states that wall-clock conversion of `REALTIME` deltas is unsafe from this source alone. |
| **C21** | §4.2.1 states *"prefetches to CU-scope are treated as **non-speculative**"* and gives the reason as an **acknowledged implementation shortfall** (*"we did not have time to fix the problem of TCP having to deallocate the CL…"*), contradicting the speculative/non-speculative model presented on the same page. | §4.2.1, 62–63 | **RESOLVED** — stated exception stands | `mi400-cache-scope-temporal-hints` §2.2 records CU-scope prefetch as **always non-speculative on MI450**, with the fault exposure that implies. |
| **C22** | The MI450 WMMA hazard table has an *"If co-exec is disabled"* relief clause on **every** row. The MI430 table has **no such column at all**. Whether MI430 offers equivalent relief is not stated. | §4.6.12.1, 148–150 (**IMAGE-VERIFIED**) | **UNRESOLVED** | `mi400-wmma-hazards` §2.1 records the absence as an absence and claims **no** MI430 relief. |
| **C23** | **LDS allocation granularity, third value.** §3.4.10 `LDS_ALLOC` states *"Amount of LDS space assigned to this wave, in units of **1024 bytes** (LDS is allocated in blocks of **1024 bytes**)"*, while §3.3.4 states the per-workgroup allocation block is **2048 bytes**. | §3.4.10 (43–46) vs §3.3.4 (36) | **UNRESOLVED — but see below** | See item 38. |

## 38. C23 — the LDS-granularity conflict is now **source-internal**, not cross-source

Ledger item 5 previously recorded a **cross-source** conflict: SPG §3.3.4 said **2 KB** while
Perfmon P10 said **1 KB**, and the pack retained both as a versioned conflict.

**Batch 2 changes the shape of this item.** §3.4.10 — read for the first time in Batch 2 —
states **1024 bytes**, *inside the SPG itself*:

> "Amount of LDS space assigned to this wave, in units of **1024 bytes** (LDS is allocated in
> blocks of **1024 bytes**): `[0-1024kB)`.
> See `//gfxip/gfx12/doc/architecture/subsystem/SH/GFX12_SH_perfcounter_users_guide.docx`"
> — §3.4.10 `LDS_ALLOC`, printed 43–46 (physical 52–55)

versus

> "…allocated in blocks of **2048 bytes**" — §3.3.4, printed 36 (physical 45)

**What this does and does not change:**

- It **removes the "one source says X, the other says Y" framing.** The SPG contradicts
  itself, so the Perfmon P10 figure of 1 KB is **corroborated by a second SPG section** rather
  than being an outlier.
- A plausible reconciliation exists — §3.3.4 may describe the **per-workgroup** allocation
  quantum while §3.4.10 describes the **`LDS_ALLOC` register's encoding unit** — and the two
  need not be the same quantity. **But the source states neither as such**, and §3.4.10's
  parenthetical *"(LDS is allocated in blocks of 1024 bytes)"* asserts an allocation rule, not
  merely a register unit.
- **Adopted, unchanged from Batch 1: no single LDS allocation granularity is claimed.**
  `mi400-occupancy-resources` and `mi400-lds-gl0` continue to carry **both** values with their
  locators, and **no occupancy arithmetic in this pack divides by an LDS granularity.**

**Ledger item 5 is therefore not withdrawn and not resolved — it is re-characterised**, and
the third data point is recorded. This is exactly the case the pack's preserve-both rule
exists for.

---

## 39. Phase 2 independent re-verification of **Batch 2** — findings (2026-09-09)

A second independent Opus reviewer re-derived every Batch-2 load-bearing fact directly from
`MI400_Shader_Programming.pdf` **without relying on Batch-2 Phase-1 conclusions**, re-read the
rendered PNGs with image input, and re-ran every validator.

**Re-confirmed independently — no substantive claim was found to be wrong:**

- **Chapter 10 (ECC)**, physical 299–300: **every** quotation on `mi400-ecc-reliability` matches
  the PDF text layer **verbatim**, including the `V_MOV_PRSV_B32` mechanism, the §10.1.1
  "may be slower" vs §10.1.6 "runs at" hedge asymmetry, the LDS no-slowdown exception, and the
  "Change from MI300" block (including the verbatim `Mi400` capitalisation). Chapter 10 ends at
  physical 300 (Chapter 11 begins at 301). **No quantitative ECC penalty exists in the source,
  and none is present on the page.** No ECC signal is bound to, or described as, a PMC event.
- The two ECC cross-references check out: the §5.7.5 pointer *"See Error Correction Codes (ECC)
  for differences in behavior when ECC is present and enabled."* is on printed 235, and the
  `V_WMMA_LD_SCALE` performance-counting contrast (*"Hardware will performance-count this as one
  instruction (simply not count the LD_SCALE)…"*) is on printed 159.
- **Table 85** (printed 235): re-read at 300 dpi. The two-grid structure is confirmed, including
  the two-level Grid A header and the fact that Grid B's **3rd and 4th headers are both literally
  `64bit float ops`**. All five Grid A columns, all four Grid B columns, both footnotes and the
  co-execution slot table match the transcription **cell for cell**.
- **`VGPR_OFF` matrix** (printed 35): re-read at 300 dpi. **All 10 rows × 7 columns match
  exactly.** The blank-vs-dash determination is **confirmed correct**: every non-populated cell
  holds an explicit `-`; there are no blank cells. The `bits 9-10` (prose) vs `[9:0] = {MSBs[1:0],
  ISA[7:0]}` (encoding block, implying bits 8–9) conflict is **real** and correctly left unadopted.
- **Triage**: 11 of the 70 entries were re-classified from source across all four classes
  (§1.4.2, §3.4.3, §3.4.4, §3.4.7, §3.5.1, §4.4.4, §4.4.8, §4.5.3, §4.6.1, §4.6.5, §4.6.7).
  **Every classification was correct**, and every `RELEVANT-PERF` quotation was located verbatim.
  `DEFERRED-LOW` for §4.6.7 Packed Math was specifically checked and is right — that span contains
  **no rate figure**.
- **R1/R2 hold.** Non-cluster multicast is not generalised across paths, and `pmc.json` was
  machine-checked: **13 blocks / 74 counters / 0 bound / 0 non-null `event_name` / 0 non-null
  `selector` / 0 ISA counter names used as event names.**
- Both passages of **C1–C15** spot-checks (C4, C6, C8, C13, C14) exist at their stated locators.
  The **C8** resolution is sound: §3.4.3 (`DISABLE_PERF 27 — 1 = temporarily disable performance
  counting`), §3.4.2 and §3.5.2 jointly invert §8's `disable_perf==0` sentence, and the change is
  a **mode-bit polarity only — no PMC binding was created.**

**Defects found and fixed in this Phase 2 pass** (all are counting/citation precision; **no
quantitative hardware value and no interpretation changed**):

| # | Defect | Fix |
|---|---|---|
| **D1** | `mi400-valu-performance-classes` §3 said *"Nine entries in Grid B's `64bit integer ops` column and one in `32bit integer mul/mad ops"* = 10, contradicting its own correct 9-name list. PDF span-colour extraction gives exactly **9** red spans (1 in `32bit integer mul/mad`, 8 in `64bit integer ops`). | Reworded to **eight + one = nine**. |
| **D2** | Same page §2.4 labelled column 4 *"(11 entries)"* while correctly listing **12**. | Corrected to **12 entries**. |
| **D3** | Same page §2.4 cross-check said *"Columns 3+4 (24 instructions)"*; 13 + 12 = **25**. | Corrected to **25 instructions**. |
| **D4** | This ledger's **C18** carried the same *"nine + one"* miscount as D1. | Corrected to **eight + one = nine**. |
| **D5** | `mi400-scalar-pipeline` attributed the verbatim SALU-float latency quote to *printed 104 (physical 113)*; the paragraph is on **printed 105 (physical 114)** (§4.4.8 *opens* on 104). | Citation corrected in the quote attribution and both rate-table rows. |
| **D6** | This ledger's **C14** cited the `KMcnt`↔LDS sentence at *printed 236 (physical 245)*; it is on **printed 237 (physical 246)**, in §5.7.6's trailing notes. | Citation corrected; §5.7.6's true span (236–237) recorded. |
| **D7** | `mi400-instruction-throughput` §4.2 quoted the same trailing notes under a *printed 236* heading, and dropped the trailing `(latency)` from one "verbatim" quote. | Precise locator added; `(latency)` restored. |

**Nothing was weakened or reversed.** No page lost a fact, no `UNRESOLVED` item was silently
resolved, no counter was bound, and `MI_Kernel_Agent` remained byte-for-byte untouched
(`git status --porcelain` empty before and after).

---

## 40. Batch 3 (final wrap-up) — §5.6 fuse table IMAGE-VERIFIED; C15 status change (2026-09-09)

Printed **228** (physical **237**) was rendered locally at **300 dpi in three overlapping bands**
and read with image input. The page footer reads **`228 of 339`**, re-confirming
`printed = physical − 9` for a **third** time in this task.

### 40.1 The fuse rate table, transcribed cell-by-cell from the image

Table caption as printed: **`MI430` Calculation for FUSES** — the token `MI430` is rendered on a
**yellow highlight**; the rest of the caption is not. *(Recorded as an observation; the source
supplies no legend for the highlight and **no meaning is assigned to it**. Compare C18, where the
same discipline was applied to Table 85's unlegended red.)*

Column headers, exactly as printed (8 columns; the last four are the fuse-code columns):

`(unlabelled op column)` · `OPS / clk / wgp` · `#bits` · `op*bits/clk per wgp` · `Fuse used` ·
`0` · `1` · `2` · `3`

| Op | OPS/clk/wgp | #bits | op*bits/clk per wgp | Fuse used | 0 | 1 | 2 | 3 | product check |
|---|---|---|---|---|---|---|---|---|---|
| Vector F64 | 512 | 64 | 32768 | Rate64 | 1 | 2 | 4 | 8 | 512×64 = 32768 ✔ |
| Vector Int64 | 512 | 64 | 32768 | Rate64 | 1 | 2 | 4 | 8 | ✔ |
| WMMA F64 | 512 | 64 | 32768 | Rate64 | 1 | 2 | 4 | 8 | ✔ |
| WMMA F16 | 4096 | 16 | 65536 | Rate | 1 | 2 | 4 | 8 | ✔ |
| WMMA I8 | 4096 | 8 | 32768 | Rate | 1 | 2 | 4 | 8 | ✔ |
| WMMA F8 – non-block-scale | 8192 | 8 | 65536 | Rate | 1 | 2 | 4 | 8 | ✔ |
| **WMMA F8 – block-scale only** | 8192 | 8 | **262144** | Rate | 1 | 2 | 4 | 8 | 8192×8 = 65536 ✘ (**×4**) |
| **WMMA F6** | 8192 | 6 | **196608** | Rate | 1 | 2 | 4 | 8 | 8192×6 = 49152 ✘ (**×4**) |
| **WMMA F4** | 16384 | 4 | **262144** | Rate | 1 | 2 | 4 | 8 | 16384×4 = 65536 ✘ (**×4**) |

**No merged cells exist anywhere in this table.** Every cell is singly-occupied; the fuse-code
columns `0/1/2/3` carry the identical sequence `1 / 2 / 4 / 8` on **all nine** rows. The Batch-1
text-layer transcription published in `mi400-valu-coexec` §4.3 is **correct cell-for-cell** —
including the three anomalous values. **No cell was ambiguous or unreadable.**

### 40.2 C15 — status changes **UNRESOLVED → PARTIAL-RESOLVED**

**What the image settles (new, load-bearing):**

1. **The arithmetic mismatch is REAL IN THE SOURCE, not a linearization artifact.** This was the
   explicit either/or recorded in the Batch-2 C15 entry; the image eliminates the artifact branch.
2. **The mismatch is a uniform factor of exactly ×4 on all three anomalous rows** — never ×2,
   ×3 or an irregular value. Equivalently, the printed `op*bits/clk` equals
   `OPS/clk × (4 × #bits)` for `F8 – block-scale only`, `F6` and `F4`, and equals
   `OPS/clk × #bits` for the other six rows.
3. **The source's own reconciliation rule exists and is on the same page**, immediately below
   the table (printed 228, IMAGE-VERIFIED, verbatim):
   > "**WMMA F8F6F4 rate rules:**
   > ◦ if any input is FP8: use the WMMA-F8 rate - WMMA on F8 runs slower than F4 or F6 (same on gfx13)
   > ◦ else if any input is FP6, use the WMMA-F6 rate - because F6 and F4 same perf, but F6 is more bits
   > ◦ else use the WMMA-F4 rate This assumes F4 and F6 are the same performance. **The actual rule
   > is: chose the setting that has the lower TOPS\*Bits/clock.**"

**What the reconciliation rule implies — and its limit.** The rule selects a rate by comparing
`TOPS*Bits/clock`, i.e. the `op*bits/clk` column. Evaluating it **as printed** reproduces the
prose ordering: `WMMA F8 – non-block-scale` (65536) is the lowest of the F8/F6/F4 family, matching
*"WMMA on F8 runs slower than F4 or F6"*, and `F6` (196608) < `F4` (262144), matching *"else if any
input is FP6, use the WMMA-F6 rate"*. Evaluating it on the **recomputed products** inverts the
first comparison — `F6` would become 49152, i.e. **lower** than F8-non-block-scale's 65536, which
**contradicts the prose**. So the printed product column is the one the source's own rule is
consistent with.

**Why this is PARTIAL and not RESOLVED.** The above shows that the `op*bits/clk` column is
self-consistent with the prose, but it does **not** identify which factor column is misprinted, and
the source states no ×4 multiplier anywhere. Two readings survive, and the source does not choose:

| Reading | Content | Consequence |
|---|---|---|
| **A — product column authoritative** | `op*bits/clk` as printed is correct; the `OPS/clk/wgp` cells for those three rows are understated by ×4 (i.e. should read 32768, 32768, 65536) | Higher throughput for F8-block-scale / F6 / F4 |
| **B — factor columns authoritative** | `OPS/clk/wgp` and `#bits` are correct; the three `op*bits/clk` cells are overstated by ×4 | Lower throughput for those rows |

**Adopted (conservative, lower-throughput): Reading B for any rate claim.** Concretely:
**no per-WGP throughput above `OPS/clk × #bits` is claimed for `WMMA F8 – block-scale only`,
`WMMA F6` or `WMMA F4`** — that is, at most 65536 / 49152 / 65536 op·bits/clk/WGP respectively.
**Reading A is preserved, not deleted.** In practice this costs the pack nothing, because
**no page derives a FLOP/TOPS rate from this table at all** — the table's published purpose is the
*slow-down factor* columns (`1 / 2 / 4 / 8`), which are unambiguous, uniform and unaffected by the
anomaly. `mi400-valu-coexec` §4.3 records both readings and the adopted position.

**Additional independent confirmation that the fuse-code columns are right**: printed 229 defines
`CC_GC_SHADER_RATE_CONFIG` bits `1:0 RATE` and `3:2 RATE64` — **2-bit fields, four codes** — which
exactly matches the four columns `0/1/2/3`, and the `Fuse used` column's split (`Rate64` on the
three 64-bit rows, `Rate` on the six others) matches *"RATE64 – slow-down factor for FP64
operations – vector and DGEMM"* / *"RATE – slow-down factor for all arithmetic operations except
FP64"*.

### 40.3 C3 (fuse-table chip attribution) — re-examined against the image, **still UNRESOLVED**

All three conflicting tokens were confirmed verbatim on printed 228, plus the §5.6 opening on
printed 227:

| # | Text, verbatim | Where |
|---|---|---|
| 1 | *"These fuses **do not exist in MI450 (XCD-ML)**, but **do exist in MI430 (XCD-HPC)**."* | §5.6 opening, printed 227 |
| 2 | Section heading: *"**MI430 XCD-ML** Calculation for fuses. Rates are per-WGP"* | printed 228 (**IMAGE-VERIFIED**) |
| 3 | *"This table is only for **MI450/XCD-ML** – it's likely that **MI430/XCD-HPC** will require some changes and may even require a new pair of fuse bits to separately control FMA_F64 and WMMA_F64 rates."* | printed 228 (**IMAGE-VERIFIED**) |
| 4 | Table caption: *"**MI430** Calculation for FUSES"* (`MI430` on a yellow highlight) | printed 228 (**IMAGE-VERIFIED**) |

The image **adds** two facts and **removes** none: the heading really does pair the chip name
**MI430** with the die name **XCD-ML** (which §1/§5.6 bind to MI450), and the caption's `MI430`
carries an **unlegended yellow highlight**. Sentence 3 also newly establishes that the *author
expects MI430 to differ* — which is difficult to reconcile with sentence 1's claim that the fuses
exist **only** on MI430.

**Adopted, unchanged: the chip attribution of the §5.6 fuse table is NOT determined.**
`mi400-valu-coexec` §4.3 keeps its attribution banner and asserts no MI450-vs-MI430 fuse claim.
**Image verification was necessary but not sufficient here** — this is a semantic contradiction in
the prose, not a legibility problem, so no rendering could have resolved it.

### 40.4 New inconsistency **C24** — the fuse table omits three of its own defined categories

The bullet list on printed 228–229 defines **seven** fuse categories: `Vector F64`, `Vector F32`,
`Vector F16`, `Vector Int32 + SAD`, `Vector Int64`, `WMMA`, plus the F8F6F4 sub-rules. The table
above it has rows for **only** `Vector F64` and `Vector Int64` on the vector side — there is
**no `Vector F32`, no `Vector F16` and no `Vector Int32 + SAD` row**, despite the table's footnote
explicitly discussing F32 (*"This chip does not have different fuse handling for FMA_F32 single or
dual issue (GFX13 has this)."*).

| # | Conflict | Location (printed) | Status | Effect on the pack |
|---|---|---|---|---|
| **C24** | §5.6 defines 7 fuse categories in prose but the fuse rate table enumerates only 9 rows covering `Vector F64`, `Vector Int64` and 7 WMMA rows — `Vector F32`, `Vector F16` and `Vector Int32 + SAD` have **no row**, hence **no published `OPS/clk/wgp`, `#bits` or `op*bits/clk` value**. | §5.6, 228 (**IMAGE-VERIFIED**) | **UNRESOLVED** | **No fuse-table rate is claimed for `Vector F32`, `Vector F16` or `Vector Int32 + SAD`.** The absence is recorded as an absence. It is **not** inferred that these categories are unfused — printed 229's *"RATE – slow-down factor for all arithmetic operations except FP64"* implies they **are** governed by `Rate`, but their per-WGP op counts are simply not printed. |

### 40.5 C16 (ECC chip attribution) — one new data point, **status unchanged (UNRESOLVED)**

A doc-wide scan was run for any line containing both `MI430` and an ECC/poison/FUE term:
**zero matches in all 348 physical pages.** Chapter 10 itself contains **no occurrence of the
string `MI430`**. Separately, §1.1's change list (printed **1**) states, at generation level and
with **no chip qualifier at all**:

> "ECC is always on (no mode to turn it off), and like MI300, ECC affects shader programming"

This is a **generation-level** statement about MI400 that neither names MI450 nor excludes MI430,
whereas Chapter 10's protection list names **MI450** specifically. **The two are compatible and
neither resolves the other.** **Adopted, unchanged: the source names only MI450 in an ECC
protection context; MI430/XCD-HPC ECC presence is neither affirmed nor denied**, and the
§10.1.6 half-rate rule is still **not** extended to MI430.

### 40.6 Updated inconsistency summary after Batch 3

| Status | Count | Items |
|---|---|---|
| **RESOLVED** | **8** | C1, C4, C5, C8, C9, C10, C13, C14 |
| **PARTIAL-RESOLVED** | **1** | **C15** (new class introduced in Batch 3 — see the legend note below) |
| **UNRESOLVED** | **6** | C2, C3, C6, C7, C11, C12 |
| C16–C24 (Batch 2/3 additions) | **9** | C19, C21 resolved; C16, C17, C18, C20, C22, C23, **C24** unresolved |

> **Legend addition — `PARTIAL-RESOLVED`**: new evidence removed at least one candidate
> explanation and constrained the remainder, but the source still supports more than one reading.
> The pack adopts the **conservative** side, preserves the other, and states the ambiguity on the
> affected page. It is **not** a synonym for RESOLVED and must not be reported as one.

**Batch-3 movement**: **C15 UNRESOLVED → PARTIAL-RESOLVED** (image verification eliminated the
"linearization artifact" hypothesis and surfaced the source's own `lower TOPS*Bits/clock`
selection rule). **C3, C16 re-examined against new image evidence and deliberately left
UNRESOLVED.** **C24 added.** **No item moved from RESOLVED to a weaker status, and no prior
conclusion was reversed.**

### 40.7 Batch 3 additional source facts recorded (not conflicts)

- **§4.10 tail, printed 208, verbatim**: *"Tensor (TDM) ops go through the **VMEM-ARB (TX) FIFO**,
  and this means they **can get stalled behind other VMEM ops**. SQ should not attempt to issue a
  tensor op to VMEMARB if that wave and SIMD do not have enough free descriptor slots."* and
  *"The TDM allows **misaligned accesses**, but performance is likely better when addresses are
  aligned to larger amounts."* This is a **TDM↔VMEM head-of-line-blocking** statement; it does
  **not** identify the TCP/GL1 client port TDM uses (still unknown — carried forward).
- **§1.4 Figure 1 and §1.4.2 Figure 2 are now IMAGE-VERIFIED** (printed 16 and 17). Figure 2
  shows **two TDM blocks per WGP**, one per SIMD-pair, corroborating §1.5's *"TDM per SIMD-pair"*
  from a second, independent representation, and shows **UTC-L0 attached to the LDS/WGP$ unit**.
  Figure 2 carries the source's own caveat *"The actual number of GPRs may differ from what is
  shown in the image below"*, so its `SGPR 128×32` / `VGPR 1024×32` labels are **not** adopted as
  capacity facts.

---

## 41. Batch 3 **Phase 2 independent review** — defects found and fixed (2026-09-09)

An independent reviewer re-verified the Batch-3 deliverables **without trusting the Batch-3
report**: the §5.6 fuse table was re-read from the rendered images and its arithmetic
recomputed from scratch, the ECC scans were re-run against the extract, every external-document
citation was re-resolved to a printed page via the `<<<PAGE>>>` markers, and all coverage
totals were re-added. **Seven defects were found and fixed. None invalidated a published
technical fact**; all were counting, locator or wording errors, plus one missing piece of
evidence. The two headline conclusions (**C15 PARTIAL-RESOLVED**, **C3 UNRESOLVED**) were
independently confirmed as correctly stated.

| # | Defect | Location | Severity | Fix |
|---|---|---|---|---|
| **41.1** | **Coverage breakdown did not sum to its own stated total.** `READ-TARGETED` 60 + `NON-PERF / DEFERRED` 126 + the others summed to **265**, while the same row asserted **255** — the total was asserted, not computed. Two compounding errors: `NON-PERF` 126 was built as `78 + 37 + 11`, **double-counting the 11 `DEFERRED-LOW`** entries that occupy their own row (the 70 ex-`NOT-REVIEWED` entries split **disjointly** 19 + 1 + 2 + 11 + 37); and the **8 Chapter-10 TOC entries** that `COVERAGE_INVENTORY.md` explicitly moves `NON-PERF → READ-TARGETED` were neither subtracted from the former nor added to the latter. | `COVERAGE_INVENTORY.md`, `TRIAGE_BATCH2.md`, `FINAL_PERFORMANCE_PASS_REPORT.md`, `PROGRESS_LOG.md` | **Material (arithmetic)** | Corrected to `READ-TARGETED` **69** (39 + 22 + 8) and `NON-PERF / DEFERRED` **107** (78 − 8 + 37) for Batch 3, and **67 / 107** for Batch 2. Both columns now sum to **255** ✓, as does the Batch-1 baseline. **No entry's classification changed and no published fact depended on these totals.** |
| **41.2** | External-sources matrix understated **its own** content: *"36 distinct citation lines … 26 unique documents"*, and pointed at §4 for the list. | `REQUIRED_EXTERNAL_SOURCES.md` §0 | Moderate | Corrected to **37 non-URL citation lines / 33 unique documents** (§1 enumerates 12, §3 enumerates 22, sharing `mi400_tx_api.xlsx`), pointer corrected to **§1 and §3**, and the scan scope restated as the **339 marked printed pages**. Re-verified: **no cited document was missed and none was invented.** |
| **41.3** | `TH[2:0]` → GL2 **prefetch-code table** located on *"printed 63 (physical 72)"*. It is on **printed 62 (physical 71)** (extract lines 4177–4204, between the printed-62 and printed-63 page markers); printed 63 holds Tables 21–22 on RMW-atomic/store TH policies. | `REQUIRED_EXTERNAL_SOURCES.md` §1 row 4 | Moderate (locator) | Page corrected. |
| **41.4** | `MI400_SH_Xnack_Replay.docx` citation labelled **§6.9**. The citation sits in **§5.3.1.3** (Instruction Dependency Counters); the SPG's actual §6.9 XNACK chapter is on printed 253 and cites nothing. The **printed page (219) was always correct.** | `REQUIRED_EXTERNAL_SOURCES.md` §1 row 11 | Minor (locator) | Section label corrected. |
| **41.5** | *"Printed 63 was deliberately never transcribed"* — over-broad **and** mis-paged: `mi400-cache-scope-temporal-hints` **does** quote printed 62–64 prose. What is actually withheld is only the **`TH[2:0]` → GL2 encoding table**, which is on printed **62**. | `REQUIRED_EXTERNAL_SOURCES.md` §1 row 4 and §2.4 | Moderate | Restated: only the encoding table is withheld. **The `TH` code values remain unpublished — the withholding policy itself is unchanged and was correctly executed.** |
| **41.6** | **Four citation-locator errors** in a published wiki page, from a systematic printed-62/63 swap: the atomic allocate-on-miss quote (actually **63**, cited 62); the CU-scope-exception quote and the L2-prefetch-table reference (actually **62**, cited 63); and the WB/INV block, whose second sentence is on **64** (cited 63 only). | `mi400-cache-scope-temporal-hints` §§1.3, 1.4, 2.1–2.3 | **Material (provenance)** | All four locators corrected against the page markers. **The quoted text itself was verbatim-correct in every case** — only the page attributions were wrong. |
| **41.7** | ECC scan **S1** reported *"the only matches document-wide are the Chapter 11 TOC lines for `11.3.6. VOP3P` / `11.3.7. VOP3PX2`"*. Imprecise twice: those TOC lines do **not** satisfy S1's own ECC page filter, and **240 lines document-wide** contain these tokens once the filter is dropped. | `mi400-ecc-reliability` §6A.1 | Minor (wording) | Restated. Re-running S1 gives **zero matching pages** — *stronger* than claimed: **no page containing `ECC` contains `V_PK`, `VOP3P` or `packed`.** The conclusion is unchanged. |

### 41.8 Independently confirmed as correct (no change required)

- **Fuse-table transcription**: all **9 rows × 9 columns** re-read from the 300 dpi renders and
  matched **cell-for-cell**; footer `228 of 339` re-confirms `printed = physical − 9`.
- **C15 arithmetic**: recomputed independently — 6 rows reconcile exactly, and
  `WMMA F8 – block-scale only`, `WMMA F6`, `WMMA F4` each mismatch by **precisely ×4**.
- **C15 reasoning**: the discriminating evidence is correctly identified. Note the
  *"lower TOPS\*Bits/clock"* tie-break between F6 and F4 **does not by itself discriminate** —
  the uniform ×4 preserves their ordering, so it selects F6 under **both** readings. The claim
  survives because of the **separate** prose *"WMMA on F8 runs slower than F4 or F6"*, which
  holds on the printed column (65536 < 196608) and **fails** on the recomputed one
  (65536 > 49152). §4.3.1 of `mi400-valu-coexec` states this correctly.
- **C3**: the four-way chip-attribution contradiction is real and verbatim on the rendered page;
  **no rendering could resolve it**. Correctly left **UNRESOLVED**.
- **ECC scoping**: Chapter 10 contains **zero** occurrences of `V_PK`/`VOP3P`/`packed` and
  **zero** occurrences of `MI430`; only **MI450** is named in an ECC context; zero
  `MI430`+ECC/poison/FUE lines document-wide. The "neither affirmed nor denied" position is
  accurate to source.
- **External citations**: the printed pages for the five highest-impact documents (287/45, 290,
  217/43/240, 60, 229) all resolve exactly as claimed.
- **GFX12 scoping caveat**: present, explicit and correctly scoped — the matrix does **not**
  claim that one SH-scoped document licenses binding all 13 IP blocks.
- **`NEEDS-VISUAL` 3 → 0**: not a contradiction. **3** entries were ever classified
  `NEEDS-VISUAL`; §4.6.12 closed in Batch 2, leaving **2 open** at the Batch-2 boundary — which
  is what the coverage table's "2" records. Batch-2 work was **not** redone (render timestamps
  confirm no printed-148/149/150 re-render occurred in Batch 3).
- **Page-count agreement**: `wiki` = `manifest` = `search_index` = **39**, verified as
  **identical sets**, not merely equal counts; every `file_path` exists on disk.
- **Non-claims**: independently re-checked — 0 counters bound, 0 measurements, no `TH` code
  value, no derated throughput, no MI430 ECC claim, no packed-op ECC claim. **All hold.**

---

## 42. Wiki Evidence Revision — PMC event semantics, attribution rules, stale-content fixes (2026-09-10)

A revision pass that **edited wiki pages** rather than producing another report.
It brought verified PMC event semantics and strict attribution rules into the
searchable knowledge base, and repaired six stale or incorrect passages on four
pre-existing pages.

**Canonical anchors re-verified after all edits:**

| Anchor | Value | Status |
|---|---|---|
| `data/pmc.json` SHA-256 | `1EFD3E69FDD621BA43A08DBA84B1FDE179713EFA30F18BA248316773EE651601` | **UNCHANGED** |
| `counter_defs.yaml` SHA-256 | `8C40FC64ECB0B2A9709ADAAD696DFCF03E429776F069BAB352501AFDC2D18870` | read-only |
| PMC binding state | **13 blocks / 74 coverage records / 0 bound** | **UNCHANGED** |

> **No counter was bound.** Documenting a hardware event name, its selector and its
> verbatim definition is **not** the same act as binding a `data/pmc.json` catalog ID.
> Every new page states this explicitly in its §0.

### 42.1 New pages (6)

| Page | Type | What it fixes / adds |
|---|---|---|
| `mi400-event-xdlmacc` | counter | `SQ_PERF_SEL_INSTS_VALU_XDLMACC`, SQ event **144**, unit **instructions** (confirmed from definition text). Records that it counts **instructions, not cycles**, and that it names an **execution resource, not an opcode** — so it does **not** restrict to a single WMMA opcode |
| `mi400-event-wmma-cycles` | counter | `SQ_PERF_SEL_INST_CYCLES_VALU_WMMA`, SQ event **359**, unit **cycles**, tag `{emulated}`. *(The cross-pass-counter-ratio framing recorded here is superseded for the repeat-rate question by §43 C32, which records a direct trace measurement.)* |
| `mi400-event-lds-bank-conflict` | counter | `TX_PERF_SEL_VMW_LDS_BANK_CONFLICT`, **TCP** event **132**, unit **CYCLES**. States the forbidden formula explicitly |
| `mi400-event-gl1c-multicast-unicast` | counter | GL1C events **40** / **41**; **logical request-size** events, not physical HBM bytes; when programmed in different groups they are **different passes** |
| `mi400-event-accum-prev-level` | counter | SQ events **1** / **6**; the slot-adjacency pairing rule; the five-way ambiguity of `LEVEL_WAVES = 0` |
| `mi400-attribution-rules` | technique | Five permitted output categories with preconditions, computation, reportable / non-reportable conclusions, and insufficient-evidence templates |

Plus the machine-readable sidecar **`data/event_semantics.json`** (7 event records),
carrying the same content in structured form with an explicit `non_claims` block.

### 42.2 Substantive semantic facts newly recorded (C25–C29)

| # | Item | Status |
|---|---|---|
| **C25** | **`SQ_PERF_SEL_INSTS_VALU_XDLMACC` counts INSTRUCTIONS, not cycles**, and names the xdl-macc **execution resource**, not an opcode. Any claim that it equals a count of one specific WMMA opcode is an **added assumption**. Definition verbatim, `counter_defs.yaml` **13711–13718**: *"Number of instructions issued that execute on the xdl-macc. {deterministic}"* | **RECORDED** |
| **C26** | **`TX_PERF_SEL_VMW_LDS_BANK_CONFLICT` unit is CYCLES, not conflict events and not a percentage.** Dividing it by an LDS instruction count gives cycles-per-instruction — a dimensionally legal ratio, but it is NOT a conflict-instruction percentage and the quotient is not bounded by 1. Such a ratio is additionally unvalidated whenever it is cross-block or cross-pass. Definition verbatim, **17115–17123**: *"Number of cycles LDS0+LDS1 is stalled by conflicting bank addresses. {emulated, C1}"* | **RECORDED** |
| **C27** | **GL1C events 40 and 41 count LOGICAL request-size events, not physical HBM bytes.** When they sit in different groups, no multicast/unicast share is computable. Neither byte formula (lines 20656 / 20663) is evaluable unless `MULTICAST_128B` (39) and `UNICAST_256B` (42) are also collected in the same group | **RECORDED** |
| **C28** | **`SQ_PERF_SEL_LEVEL_WAVES = 0` does not mean occupancy is 0.** At least five explanations survive (saturated `ACCUM_PREV`; genuinely zero waves; empty/misaligned window; driver read-path clamp; broken slot adjacency), plus a sixth (never armed) that VMP non-verifiability leaves open. The only supportable conclusion is **"occupancy is unmeasurable from this capture"** | **RECORDED** |
| **C29** | **`SQ_PERF_SEL_ACCUM_PREV` is slot-relative, not event-relative**, and its value is unreadable without naming counter N−1. The same event name yields entirely different quantities in different groups — zero, an unsaturated integral, or a saturated ceiling — purely because the preceding slot differs. Corollary (§43 C33): saturation is **slot-local** | **RECORDED** |

**Also carried forward, unchanged in substance**: a `(2^32−1) × instance_count`
saturation value **selects a family of models, not a unique one**; the "proves three
things at once" phrasing remains withdrawn.

### 42.3 Defects fixed in pre-existing pages (9)

| # | Page / locator | Defect | Severity | Fix |
|---|---|---|---|---|
| **42.3.1** | `mi400-pattern-gl2-hbm-remote`, former line 109 | **`nv=1` was described as "cache bypass"**. It is not. **`NV` = NON-VOLATILE.** Per SPG §4.2.2 (published as `mi400-cache-scope-temporal-hints` §3), the `ISA.NV` / `TAG.NV` mechanism makes lines **survive** fine-grain WB/INV — *"they only impact cache blocks with `TAG.NV == 0`"*. **`NV` is not a cache-bypass mechanism**, and calling it the *opposite* of a bypass generalises beyond what the source supports: `NV` and bypass are **different dimensions** — `NV` controls **WB/INV retention semantics**, bypass controls **whether a cache allocates on miss**. They are not mutual opposites and they are not the same thing. The source's own framing is *"'Volatile' is the safer mode; non-volatile is a performance optimization."* | **Material (semantics)** | Replaced with a correction block naming the real mechanisms: **`SCOPE`** (which cache level may complete an operation), **`TH[2:0]` temporal hints**, and the **direct-copy** paths. The `NV` demotion trap (an `NV=0` request hitting an `NV=1` line is a **Miss**, and the line is permanently recorded `NV=0`) is stated, with the rule *mark an allocation `NV` uniformly across the whole dispatch, or not at all*. **The withheld `TH[2:0]` → GL2 encoding table remains unpublished; no code value was disclosed.** |
| **42.3.2** | `mi400-pattern-gl2-hbm-remote`, former lines 25–41 | Decision tree asserted an **unconditional bottleneck** — *"HBM/DRAM bandwidth dominates → kernel is memory-bandwidth-bound"* — from two counter families, with no isolation, no accounting and no ruled-out alternatives | **Material (claim strength)** | Every leaf downgraded to a **candidate interpretation requiring additional evidence**, each with the specific evidence needed. A standing preamble points at `mi400-attribution-rules` §4 and states the three-part requirement. Three standing rules added (native-unit stalls; cross-pass caution; "not X" is not established by "Y is high") |
| **42.3.3** | `mi400-pattern-gl2-hbm-remote`, former line 89 | *"the kernel is accessing wrong NUMA node or page migration placed data remotely"* — a conclusion presented as an observation, and only two candidate causes | **Moderate** | Replaced with **"possible causes include"** and six enumerated candidates (allocation policy; page migration; intentional remote/host residency; NPS partition mismatch; fine-grained coherent semantics; counter-attribution effect), plus the discriminating evidence required. Explicit: *"'Data placement is wrong' is a conclusion, not an observation."* |
| **42.3.4** | `mi400-gl1a-gl1c`, former lines 128–130 | *"High multicast timeout/late arrival → Cluster participants not synchronized. **Insert barriers before multicast loads.**"* — prescriptive advice from a single counter, and **barriers change program semantics** | **Material (unsafe advice)** | Section rebuilt as a candidate-cause / verification-step table (4 observations × 3–5 candidate causes each). The barrier advice is **withdrawn** with four stated reasons: semantic change; own cost against barrier latency and the named-barrier pool; may not address the cause at all; can serialize the very overlap being optimized. The unresolved **multicast-timeout-vs-zero-multicast-request anomaly** is attached as a live reason not to act on a timeout count alone |
| **42.3.5** | `mi400-instruction-throughput` §3.2 (+ §12 table, §14 item 2) | Still carried *"`visual-review: pending` — **CONTENT DELIBERATELY NOT PUBLISHED**"* for Table 85 — **stale**. Table 85 was resolved in Batch 2/3 (printed 235 rendered at 300 dpi in three bands, read cell-by-cell, no ambiguous cells) and published as `mi400-valu-performance-classes` | **Moderate (stale)** | Replaced with a **flag-cleared** block cross-referencing `mi400-valu-performance-classes`, retaining verbatim the two facts most needed alongside the rate tables (the `ncx` list and the "Both pipes" definition). §12 evidence table now reads **"NONE remaining"**; §14 item 2 struck through and marked **CLOSED**. This also removes the internal contradiction with the page's own closing line *"This page carries no `visual-review: pending` flag anywhere"* |
| **42.3.6** | `mi400-occupancy-resources` §2.2 (+ §12 table) | Still carried *"`visual-review: pending` — the `VGPR_OFF` encoding matrix … **not reproduced here**"* — **stale**. Resolved in Batch 3 with **all 70 cells IMAGE-VERIFIED** | **Moderate (stale)** | Replaced with a **flag-cleared** block cross-referencing **`mi400-gpr-banking` §14**, including §14.1's `VADDR3-4` / `RSRC` = VGPRs 0-255 constraint. §12 evidence table now reads **"NONE remaining"** and gains a **"Static bound, not measurement"** row stating that every occupancy ceiling on that page is a static resource bound |
| **42.3.7** | `mi400-gl2-ea`, "Tuning Interpretation / Decision Tree" | **Found during gate verification, not in the original defect list.** The same defective table existed in a second location: a **"Diagnosis"** column whose first row read *"HBM/DRAM bandwidth dominates — kernel is memory-bandwidth-bound"* and whose third row read *"Data placement wrong"*. Correcting `mi400-pattern-gl2-hbm-remote` alone would have left its twin contradicting it | **Material (claim strength)** | Column renamed **"Candidate interpretation"**, a third **"Additional evidence required"** column added, and the same three standing rules attached. Points at `mi400-pattern-gl2-hbm-remote` for the six enumerated non-HBM-target causes |
| **42.3.8** | `mi400-valu-coexec` §3.2 | **Found in PHASE 2 independent review.** The §3.2 co-execution slot table still carried an **active** *"`visual-review: pending` — this short table was **not** image-verified (printed 235)"* blockquote. **Stale, and self-contradictory within the same page**: §11's evidence table already read *"**NONE.** ~~§3.2 slot-count table (printed 235)~~ cleared in Batch 2"*, §12 read *"**No table on this page carries a `visual-pending` flag any longer**"*, and §14 explicitly cleared the flag with all six rows re-read cell-by-cell at 300 dpi. This is the **same defect class** as 42.3.5/42.3.6 in a third page that Phase 1 did not sweep | **Moderate (stale)** | Blockquote replaced with a **flag-cleared** block cross-referencing **§14** of the same page, stating that all six rows and both column headers match exactly and that **no value changed, only the flag**. The §5.3.1.x cross-check sentence is retained verbatim |
| **42.3.9** | `mi400-dependency-counters` §10 (evidence table) and §11 (confidence) | **Found in PHASE 2 independent review.** Both still asserted that the **§3 counter table** was visual-review pending — §10: *"§3 counter table and §3.3 wait table (column association unverified)"*; §11: *"§3 and §3.3 tables are **not** image-verified"*. **Stale for §3**: §16 (Batch 3) cleared that flag and confirmed the `Name`↔`Max` association on **all 9 rows**, and §3 itself already carried a *"flag is CLEARED — IMAGE-VERIFIED"* block | **Moderate (stale)** | §10 row now records **§3 CLEARED** (with the §16 cross-reference) while keeping **§3.3 STILL PENDING**, and §11 rewritten to the same split. **§3.3 remains genuinely pending and was deliberately not cleared**: §16 rendered only printed **217**, whereas §3.3 condenses printed **217–219**, so its column association is still unverified. *(Batch 4 superseded this residual: §3.3 was IMAGE-VERIFIED on printed **218–219** and cleared — see that page's §17. The "217–219" span cited here was itself imprecise; the wait table is printed **218–219** only.)* |
| **42.3.10** | `mi400-corrections-ledger` §36 summary table + §36 legend | **Found in the Batch-4 PHASE 2 independent review.** The §36 summary still read **UNRESOLVED 7 … C15**, contradicting (i) the **C15 row directly above it in the same table**, rewritten in Batch 4 to the explicit (a)/(b) split, and (ii) **§40.6**, which recorded `C15 UNRESOLVED → PARTIAL-RESOLVED` back in **Batch 3**. The §36 legend also defined only RESOLVED/UNRESOLVED, so the status cell `(a) IMAGE-VERIFIED · (b) PARTIAL-RESOLVED` had **no legend entry**. **Same defect class as 42.3.5/42.3.6/42.3.8** — a row advanced while its summary was left behind — this time inside the ledger itself | **Moderate (stale)** | Summary rebuilt as **RESOLVED 8 · PARTIAL-RESOLVED 1 (C15) · UNRESOLVED 6**, matching §40.6 exactly; `PARTIAL-RESOLVED` added to the §36 legend pointing at §40.6. An inline Batch-4 note records what changed. **No item's substance changed — only the stale count.** |

### 42.4 One statistic corrected against a mechanical re-extraction

A limiter claim had been reported as *"`PPT_0` is the **sole** binding GFXCLK limiter in
**100 %** of samples"*. A mechanical argmin census that distinguishes **strict sole
minimum** from **tied at minimum** showed a materially different picture: a substantial
minority of samples were **tied**, not sole, and the tied rows clustered at the **start
and end** of each session (ramp and drain).

> **CORRECTED CONCLUSION.** "At the minimum" and "strictly the sole minimum" are
> **different statistics**. A flat "100 % sole" erases the tied rows and the ramp/drain
> structure they reveal.
>
> **CORRECT RULE.** Any frequency-limiter claim must (a) enumerate the exported limiter
> field set, (b) scope the window, and (c) report **sole**, **tied** and **not-at-minimum**
> counts separately.
>
> **SOURCE.** `mi400-attribution-rules` §3, which makes sole-vs-tied separation a
> precondition of any limiter claim.

**No numeric value in any prior document was wrong; the label on one of them was.**

### 42.5 What this pass explicitly did NOT do

- **No counter bound.** 13 blocks / 74 records / **0 bound**, unchanged. `data/pmc.json`
  SHA-256 unchanged and byte-identical.
- **No capture data modified.** The archive and every capture file are read-only; the
  extraction script re-hashed 108 inputs before and after and reported them unchanged.
- **No public-framework file touched.** `MI_Kernel_Agent` is unmodified.
- **No measurement claimed in this pass.** No page gained `measured` confidence here.
  (§43 later upgrades one opcode's repeat rate to `measured` on trace evidence.)
- **No bottleneck concluded** — when many factors co-vary between two configurations and
  none is isolated, no dominant bottleneck may be named.
- **No withheld content published.** The `TH[2:0]` → GL2 encoding table remains unpublished.
- **No prior conclusion reversed.** C1–C24 statuses are untouched.
- **No numeric value changed** anywhere in the pack.

### 42.6 Cross-reference obligations discharged

`mi400-pmc-records`, `spg-performance-index`, `mi400-pattern-gl2-hbm-remote`,
`mi400-gl1a-gl1c`, `mi400-instruction-throughput`, `mi400-occupancy-resources` and
`mi400-gl2-ea` all gained
`related` entries pointing at the new event, attribution and case-study pages, so the search
index and the `queries/by-*` indices resolve them. **Every exact hardware event name
documented here is now literally searchable under `wiki/`.**

### 42.7 Consistency pass — inference-rule synchronization (C30, C31)

**Wording/interpretation only. No new research, no new measurement, no new hardware
claim, no binding change, no raw value changed.** The two rules below were already
corrected on `mi400-event-lds-bank-conflict`; this pass propagates them to every
**currently effective** statement of the same claim elsewhere in the pack, because a
corrected rule left standing in another paragraph of the same knowledge chain is still
an effective wrong claim.

| # | Item | Status |
|---|---|---|
| **C30** | **A cross-pass counter quotient is not a measured hardware repeat rate.** A ratio of a WMMA-work-cycle aggregate to an XDLMACC instruction-class aggregate is arithmetic on two counts; the catalog defines *work sent* and *resource-class instructions*, and neither times back-to-back issue intervals. When such a quotient happens to match a specification repeat-rate row, that is **consistency with a cited reference**, not proof of a measurement. The phrasings *"a measured repeat rate"* and *"the two agree in kind as well as number"* remain **SUPERSEDED** for counter-derived quotients. **Source-stated repeat-rate tables in `mi400-valu-coexec` §10, `mi400-pattern-spg-stalls` §5 and `mi400-instruction-throughput` remain source facts.** *(Scope note: C30 governs counter ratios only. A repeat rate obtained by direct instruction-trace timestamp measurement is a different instrument — see §43 C32.)* | **RECORDED (scoped by C32)** |
| **C31** | **A matching `gNN` group label is not a matching run.** Two configurations whose counters carry the same group label are still separate executions, processes and time windows. The phrasing *"same-pass … carries no cross-pass risk"* is **SUPERSEDED**. Such readings may be compared **descriptively** with scopes stated; they are not a simultaneously paired ratio and do not isolate a cause. Related: **cycles ÷ instructions is dimensionally legal as a properly scoped cost** and simply cannot be called a conflict-instruction percentage — **there is no blanket ban on division** — and a *missing validated denominator and collection semantics* is distinct from the arithmetic being impossible. | **RECORDED** |

**Pages and sidecar synchronized in this pass**: `mi400-event-wmma-cycles`,
`mi400-attribution-rules` (§2 insufficient-evidence template, §2.1, §2.3, decision
procedure, pre-publication checklist), `spg-performance-index` (event-semantics and
symptom cross-indices), this ledger (§42.1 row, §42.7), and
`data/event_semantics.json`. Historical audit artefacts under `tasks/` retain their
original wording as dated records and are **superseded** by C30/C31 where they conflict.

## 43. Wiki generalization pass — case content retired, trace measurement recorded

A cleanup and generalization pass. **Every capture-specific value, configuration
name, hostname, archive name, group label and CSV line number was removed from
`wiki/`**; the corresponding material lives on in the private task directories.
Wiki pages now state **reusable rules only**.

### 43.1 Retired page

The single-capture PMC case-study page was **deleted**. Its capture-bound
sections (Capture Identity, Kernel Configuration, Key Observations, What Cannot
Be Determined, Static Resource Bounds) were preserved verbatim in a
`MIGRATED_FROM_WIKI.md` inside the originating private task directory before
deletion.
Its general rules were migrated into `mi400-attribution-rules`,
`mi400-trace-att-sqtt`, `matrix-efficiency-metrics`,
`mi400-technique-pmc-strategy` and this ledger.

### 43.2 New rules recorded (C32–C36)

| # | Item | Status |
|---|---|---|
| **C32** | **BF16 WMMA repeat rate on gfx1250 is 8 cycles — trace-measured.** *Instruction-trace (ATT/SQTT) timestamp measurement yields a per-execution base duration of `(Latency − Stall) / Hitcount` that is constant per opcode on gfx12; for the BF16 WMMA 16x16x32 opcode on gfx1250 that value is **8 cycles**.* **CORRECTED CONCLUSION**: the earlier caveat that the 8-cycle figure *"could only be treated as a cross-pass counter ratio and never called a measurement"* is **SUPERSEDED** — not because the counter ratio got stronger, but because a different instrument (the trace) measured the quantity directly. **CORRECT RULE**: repeat rate obtained from trace timestamps is a measurement; repeat rate inferred from a counter quotient is not (C30 still governs the latter). The SPG spec row is **F16**; the measurement confirms **BF16** at the same value — two separate facts about two data-type rows. **Repeat rate is not latency**, which was not measured. `mi400-event-wmma-cycles` confidence upgraded `source-reported` → `measured` for this opcode, with provenance *"measured via instruction trace; full provenance in private task records"*. | **RECORDED** |
| **C33** | **`ACCUM_PREV` saturation is SLOT-LOCAL.** *Saturation of `SQ_PERF_SEL_ACCUM_PREV` affects **only** the level counter in the adjacent slot. Other level counters in different slots, and non-level counters in any slot, are unaffected.* **CORRECTED CONCLUSION**: any statement implying that all level counters in a capture are compromised by one saturated accumulator is **withdrawn**, as is any count of "affected groups". **CORRECT RULE**: determine per pair — is `ACCUM_PREV` in the adjacent slot N+1 for the level counter at slot N, and has its value reached `(2^32 − 1) × instance_count`? **SOURCE**: `mi400-event-accum-prev-level` §7.2, following from the slot-relative definition (*"For counter N, increment by the value of counter N-1"*). | **RECORDED** |
| **C34** | **`WAIT_BARRIER` (SQ:39) and `INST_BARRIER_STALL` (SQ:329) are the same physical signal.** *The two selectors have been observed to produce bit-identical values.* **CORRECT RULE**: do not treat them as independent evidence; do not add or subtract them; do not interpret either as "per-wave barrier time" — the signal is a **SIMD-level gate**. Program one and spend the freed select register on a same-group cycle-domain denominator. **SOURCE**: `mi400-pmc-records`, "Aliased selectors". | **RECORDED** |
| **C35** | **Four standing attribution rules added.** *(a) **Positive control**: a counter reading 0 is a valid negative only if another counter in the same block, group and pass reads non-zero. (b) **High traffic ≠ bottleneck**: volume on a data path is not evidence that a consumer waited on it; prefetch/TDM/async-copy can hide it entirely, so high memory traffic and compute-bound are not contradictory. (c) **Cross-run boundary**: trace-vs-PMC comparisons across runs are valid qualitatively, never arithmetically. (d) **Missing denominator**: absent a same-group cycle-domain denominator, a percentage claim is insufficient-evidence and must name the specific missing event and block.* **SOURCE**: `mi400-attribution-rules` §6. | **RECORDED** |
| **C36** | **Trace field semantics recorded, with their limits.** *Latency is **inclusive** of Stall (`Latency ≥ Stall`; `Latency ≠ active + Stall + Idle`). Hitcount is an **execution count**, not a sampling hit count. Idle semantics are uncertain and must not carry a primary analysis. For a fixed-cadence pipe, `stall > 0` does not by itself mean wasted time — if the matrix-pipe gap before the execution is zero the stall is saturation back-pressure, not recoverable idle.* **CORRECT RULE**: check the pipeline gap before the instruction, not just the stall field; and never generalize single-wave or single-slot trace coverage to whole-GPU utilization without independent occupancy evidence. **SOURCE**: `mi400-trace-att-sqtt`. | **RECORDED** |

### 43.3 Collection-design guidance added

`mi400-technique-pmc-strategy` gained ratio-design principles (numerator and
denominator must share group, block and scope), window awareness (the PMC
counting window exceeds the dispatch, so any PMC-derived fraction is a
**diluted lower bound**), and a minimum-viable-group checklist.

### 43.4 What this pass explicitly did NOT do

- **No counter bound.** `data/pmc.json` untouched; 13 blocks / 74 records / 0 bound.
- **No capture data modified.** The capture archive and all task data are read-only.
- **No public-framework file touched.**
- **No source fact rewritten.** SPG repeat-rate tables and every verbatim definition
  are unchanged.
- **No new hardware claim beyond C32**, which rests on trace measurement whose full
  provenance stays in the private task records.

## 44. Dynamic VGPR read as a per-wave ceiling — it is a different feature, and MI450 lacks it (2026-09-30)

| Field | Content |
|---|---|
| **What the wiki asserted** | `mi400-occupancy-resources` §"Two hard constraints": *"a kernel may use up to 1024 VGPRs via `S_SET_VGPR_MSB`, **or** Dynamic VGPR allocation (≤256/wave), **but not both**"* — called a *"genuine occupancy fork"*. Unresolved question 7 was marked *"partly answered — Dynamic VGPR's ceiling is now known (256 per wave)"*. The stepping table read `Dynamic VGPR (≤256/wave) \| mentioned; MI450-specific support **not stated**`. |
| **What contradicts it** | SPG **§1.1.1.1, printed 3** (physical 12), in the list of Navi4 features MI400 drops: *"• **Dynamic VGPRs are not supported**: `https://ontrack-internal.amd.com/browse/DEGFXMI400-6784`"*. |
| **Two errors, compounding** | (1) *"not stated"* was wrong — the SPG states it plainly, on a page the earlier pass did not open. (2) **"Dynamic VGPR" was misread as "the per-wave VGPR ceiling".** It is SPI's ability to give **different waves in one workgroup different VGPR counts**; the 256 is that feature's own cap, inherited from Navi4. |
| **Why the misreading was easy** | §3.3.2.3 printed 34 puts both numbers in one sentence, belonging to different mechanisms: *"Compute waves (wave32) may be allocated **up to 1024 VGPRs**. (Graphics waves are limited to 256 VGPRs), and **Dynamic-VGPR can still use at most 256 VGPRs per wave**."* The AMD-only note on printed 35 (*"Does not work with Dynamic VGPR Allocation"*) is **inherited Navi4 text** — same class as the wave64 text §5 tells the reader to ignore. |
| **Correct statement** | `S_SET_VGPR_MSB` + VGPR-indexing raises **one wave's** addressable range to **1024** (replacing MI300's ACCUM_OFFSET) and **is supported**. Dynamic VGPR **is not supported on MI450**. There is no fork: one branch does not exist. Every wave in a workgroup gets the **same** allocation, which may be up to 1024. |
| **Claims invalidated** | The "occupancy fork" row and paragraph (rewritten with the correction inline); unresolved question 7 (**closed as "feature absent"**, not "partly answered"); the stepping-table row. |
| **Also corrected downstream** | `data/mi450_bottleneck_pmc.json` `runtime_variables.vgpr_per_simd` conflated two quantities that share the value 1024: the **per-SIMD physical pool** and the **per-wave addressable ceiling**. A wave using all 1024 occupies the SIMD alone. Allocation granularity added: 64 blocks, **8 wave32 VGPRs per block** on a 1024-VGPR part (§3.3.2.1 printed 33). The `register-pressure` bottleneck page gained the consequence: there is **no "give some waves fewer VGPRs to fit more"** path on MI450. |
| **Sources searched** | SPG full text for `dynamic.{0,25}VGPR` / `VGPR.{0,25}dynamic` / `S_ALLOC_VGPR` / `VGPR_ALLOC` / `dealloc` (6 hits, each read in context); §1.1.1.1 printed 2–4 removal/addition lists read in full; §3.3.2.1 printed 32–33; §3.3.2.3 printed 34–35; §3.4.10 `GPR_ALLOC` printed 45. |
| **Found by** | Corpus sweep for negative claims (`skills/kernel-wiki/scripts/bottleneck_pmc.py` `check_absence_claims` + a full-corpus scan), then human correction of the reviewer's own misreading of what Dynamic VGPR is. |
| **Status** | **Resolved.** |

> **Method note.** The sweep that surfaced this flagged the *wording* (`not stated`) but could not
> have caught the second error: the page had **read** the right sentence and split it wrong. A
> mechanical check tests whether a search was recorded, not whether it was understood.

## 45. First on-machine capture — `BUSY_CYCLES` domain, `WAVE_CYCLES` unit, VMP prerequisite (2026-09-30)

**Run:** `ctheliosr-rck-g02-g21-10.rck.dcgpu`, gfx1250 **A0**, ROCm 20260810 / clang 23.0.0git,
rocprofv3 1.3.5, single GPU (`HIP_VISIBLE_DEVICES=0`), **VMP armed**.
Kernel: serial dependent FMA chain via inline asm — **4096 VALU/wave, known analytically**.
waves/WG swept 1 / 2 / 4 with per-wave work held constant (durations 36.3 / 35.7 / 37.1 µs,
ratio 1.000 / 0.986 / 1.023 ⇒ the waves genuinely ran in parallel on 1/2/4 SIMDs).

| w/WG | `INSTS_VALU` | ratio | `BUSY_CYCLES` | ratio | `WAVE_CYCLES` | ratio |
|---|---|---|---|---|---|---|
| 1 | 4,101 | 1.000 | 2,552,698 | 1.000 | 86,821 | 1.000 |
| 2 | 8,202 | **2.000** | 2,670,848 | **1.046** | 170,337 | **1.962** |
| 4 | 16,404 | **4.000** | 2,961,827 | **1.160** | 357,472 | **4.117** |

Ground truth holds: `INSTS_VALU` 16,404 vs analytic 4 × 4096 = 16,384 (**ratio 1.001**; the
extra ~20 are prologue/epilogue).

| Field | Content |
|---|---|
| **What the wiki asserted** | `SQ_PERF_SEL_BUSY_CYCLES` is **per-SQ (one per SIMD)** — repo-judged from Perfmon P15's `SQ/SIMD0..3` diagram, with the stated risk "if it is per-WGP, occupancy ratios are off by 4×". |
| **What contradicts it** | **Neither branch is right.** Per-SQ summation ⇒ 1:2:4. Flat SE-level "any SQ busy" ⇒ 1:1:1. Measured **1 : 1.046 : 1.160**. |
| **Correct statement** | Approximately SE-level, but **grows ~16% with SIMD occupancy**. Worse than the 4× that was feared: **not a constant factor removable after the fact, but a drift that depends on waves/WG**. Metrics dividing a per-SQ numerator by it (`issue_stall_*`, `wmma_pipe_util`, `vmem_arb_full`) are comparable **only between runs with the same waves/WG**. |
| **Confirmed, not refuted** | `SQ_PERF_SEL_WAVE_CYCLES` is a **wave·cycle** quantity: `WAVE_CYCLES / (waves × kernel_ns)` = **2.395 / 2.383 / 2.409** across the three points (≈ shader clock in GHz). The caveat added earlier from vendor text (*"Incremented by number of living (valid) waves each cycle"*) is now **measured**, not inferred. |
| **New hazard** | **Without VMP arming, whole counter blocks read exactly `0`, with no error.** `INSTS_VALU`, `INST_CYCLES_VALU`, `WAVE_CYCLES`, `SQG_PERF_SEL_CYCLES` were all 0 while `WAVES`, `BUSY_CYCLES`, `GRBM_GUI_ACTIVE` carried plausible values — **a zero is indistinguishable from a measurement**. Arming (no umr present): as root write `0x400` to `0x3B120 + xcd*0x40000` for 8 XCDs via debugfs `amdgpu_regs`. ⚠ Arming **also changes `BUSY_CYCLES` itself** (same w=4: 1,100,897 → 2,961,827, 2.7×) ⇒ pre/post-arm data must never be mixed. |
| **Toolchain finding** | **`gfx1250-strict` does not exist in this ROCm** (`unsupported HIP gpu architecture`; `--print-supported-cpus` lists only gfx1250 / gfx1251 / gfx12-5-generic). Upstream LLVM has `FeatureGFX1250_STRICT`; this release does not expose it. Recorded on `mi450-isa-a0-errata` — **"in the source" ≠ "on this machine"**. |
| **Method finding** | The first kernel's serial FMA chain was **algebraically folded** by the compiler (4096 iterations → **one** `v_fma_f32`); `#pragma clang loop unroll(disable)` stops unrolling, not constant folding. Without reading the disassembly, the "analytic ground truth" would have been fiction. Fixed with an inline-asm barrier. |
| **Operational finding** | rocprofv3 succeeds singly but **hangs from the 3rd consecutive invocation** (exit 137 under `timeout -s KILL`; plain `timeout` cannot kill it — SIGTERM is ignored inside `waitpid()`). `pkill -9 -f rocprofv3` before each call. **No MES/ring hang signature at any point**; GPUs idle and clean at handback. |
| **Claims invalidated** | The per-SQ judgement in `mi450_bottleneck_pmc.json` (`SQ_VS_SQG`) and the open question framing the choice as per-SQ vs per-WGP. Both replaced. |
| **Status** | **Resolved** for the unit/domain questions. The *cause* of the 16% drift stays open — needs waves/WG = 3 and a cross-WGP sweep to separate. |

> **Why this run mattered more than its size.** Two of the four findings are not about a
> counter's value but about **whether a number means anything at all**: an unarmed VMP yields
> zeros that look like data, and a folded loop yields a ground truth that was never computed.
> Both would have passed every mechanical check in this repo.

## 46. "CU" is two sizes, and `SQ_BUSY_CYCLES` is per-WGP ×256 (2026-10-01, B0)

**Run:** `heliosp-1b114-d07-2.mnb.dcgpu`, gfx1250 **B0**, ROCm 20260240 / HIP 7.16.26351,
rocprofv3, VMP armed via **umr v1.0.11** (`-vmp 0` required; this host's debugfs `amdgpu_regs`
is read-only, so the A0 host's write path does not transfer).

### 46a. The CU/WGP hierarchy, corrected by the human

```
SIMD → CU (2 SIMD) → WGP (2 CU = 4 SIMD) → SA (8 WGP) → SE (2 SA = 16 WGP)
     → XCD (2 SE = 32 WGP) → AID (4 XCD = 128 WGP) → socket (2 AID = 256 WGP)
```
⇒ **256 WGP / 512 CU / 1024 SIMD per socket.**

| Field | Content |
|---|---|
| **What the wiki asserted** | Entry 44-era text on `mi400-soc-topology`: *"The `SIMD_ID` bitfield comment in SPG §3.4.10 (`[0] = CU within WGP`) is **legacy naming** — it labels a position bit inside the WGP and does not imply a separate cache scope."* |
| **What contradicts it** | On MI400 a **CU is a SIMD pair = half a WGP**. The bitfield is literally accurate: `SIMD_ID[0]` selects the CU within the WGP, `SIMD_ID[1]` the SIMD within the CU (2 × 2 = 4). |
| **How the error was made** | Earlier in the same session the reviewer inferred "1 WGP = 2 CUs, each with its own VMEM pipe ⇒ **two cache boundaries**". The human rebutted **only the cache-scope half**. The reviewer then retracted the *whole* inference and wrote the CU off as legacy naming — **treating a partial rebuttal as a total one**. The CU half was right all along. |
| **What this explains** | Perfmon P7's pairing (`SIMD0+SIMD1 → TXA0`, `SIMD2+SIMD3 → TXA1`) is not arbitrary: **the pipe boundary is the CU boundary**. Each CU owns an Addresser/DMA, CL Coalesce and LFIFO(640); the two converge on one Tag Lookup, one Cache RAM, one LDS. It also explains the per-pipe direct-copy quota being shared by exactly 2 SIMDs (= 1 CU), and `waveid & 1` selecting the pipe. |
| **"CU" is overloaded, both uses valid** | MI300-era rows (`34 physical / 32 enabled CUs per XCC`) use CU = **WGP**; the MI400 SPG uses CU = **SIMD pair**. Reading the former with the latter's meaning yields 17 WGP/XCD, contradicting the required 32 — a terminology clash, not a source defect. **Recorded as an overload rather than resolved in favour of one side.** |

### 46b. `SQ_PERF_SEL_BUSY_CYCLES` quantified

Three experiments, each with analytic ground truth (`INSTS_VALU` = waves × 4096, measured
ratio **1.0015** at every point):

| Swept | `BUSY_CYCLES` response |
|---|---|
| waves/WG 1 → 4 (1 → 4 SIMD busy) | **1 : 1.002 : 1.007** |
| workgroups 1 → 256 (1 → 256 WGP busy) | **1 : 1.02** |
| **duration** (iters 1k/4k/16k, occupancy fixed) | **linear**; increment method gives N = 251.2 / 251.6 |

Least squares: **`BUSY_CYCLES` = 251.55 × kernel_cycles + 3.58e6**, three-point fit ±0.09%.
**251.55 ≈ 256 = active WGPs per socket** (1.7% low; WGPs do not start/stop in lockstep).

| Field | Content |
|---|---|
| **Correct statement** | One instance **per WGP**, already summed over all 256; **idle WGPs count too**. It measures elapsed time × instance count, not occupancy. |
| **Vendor text is misleading** | *"Clock cycles while any SQs in **SE** reporting busy"*. Taken literally that implies 16 instances; the data says ~256. **Reading the word "SE" at face value is wrong by 16×.** |
| **Consequence** | A per-SIMD numerator ÷ this ≈ true fraction / 256. `issue_stall_*`, `wmma_pipe_util`, `vmem_arb_full` are **not** "stall fractions". Use `WAVE_CYCLES` (wave·cycle, independently confirmed three times) or `kernel_cycles × active WGPs`. |
| **Method note** | The first two sweeps changed **occupancy** — the one variable this counter ignores. Three sessions of occupancy sweeps could not have identified it. Only sweeping **duration** did. *When a counter will not move, change what it is made of, not more of what it ignores.* |
| **Supersedes** | Ledger 45's "per-SQ, drifts 16% with occupancy" (taken on an A0 card already corrupted by an out-of-bounds kernel) **and** this session's intermediate "it is SE level" (the vendor's word, adopted without checking the magnitude — the arithmetic `BUSY/kernel_cycles = 292.6` matches neither 16 nor 1024). |

### 46c. Also measured

- **Noise floor** (5 identical launches): `INSTS_VALU` and `WAVES` **CV = 0.000%**;
  `WAVE_CYCLES` **1.79%**; `BUSY_CYCLES` **2.45%**; duration **3.26%**.
  ⇒ an A/B effect must exceed ~5% (2σ) on cycle-type counters to be readable.
- **`WAVES` misreports intermittently.** One of five identical launches reported **16,672**
  waves instead of 256 (`Grid_Size` unchanged at 8192); an A2 point reported 1,552. The
  counter carries `{emulated}`. **Anything dividing by `WAVES` must cross-check against launch
  parameters.**
- **`gfx1250-strict` is absent on the B0 host too** — so its absence is a ROCm-version fact,
  not a stepping fact.
- **rocprofv3 stability differs sharply by host**: 11 consecutive collections succeeded here;
  the A0 host hung after 2–3.

## Cross-links
- Source registry: see `mi400-sources-registry`
- SPG performance entry index: see `spg-performance-index`
- **PMC event semantics: see `mi400-event-xdlmacc`, `mi400-event-wmma-cycles`, `mi400-event-lds-bank-conflict`, `mi400-event-gl1c-multicast-unicast`, `mi400-event-accum-prev-level`**
- **Attribution rules: see `mi400-attribution-rules`**
- **Instruction-trace semantics: see `mi400-trace-att-sqtt`**
- **Matrix efficiency metrics: see `matrix-efficiency-metrics`**
- **`SCOPE` / `TH` / `NV` semantics (the C42.3.1 correction): see `mi400-cache-scope-temporal-hints`**
- Dependency vs PMC distinction: see `mi400-dependency-counters`
- Async/multicast/direct-copy: see `mi400-async-multicast-paths`
- Residency resources: see `mi400-occupancy-resources`
- TDM sync (counter semantics): see `mi400-tdm-sync`
- TDM programming: see `mi400-tdm-programming`
- LDS/GL0 (granularity): see `mi400-lds-gl0`
- GL1A/GL1C (counter budget): see `mi400-gl1a-gl1c`
- GLARB (return flow): see `mi400-glarb`
- GL2/EA (NPS, capacity): see `mi400-gl2-ea`
## 47. D165 measured PMC validation and bounded corrections (2026-10-08)

**Status: applied/evaluation in progress; independent implementer2 review pending, not self-admitted.** HumanD165 requestedCPUonly/no corpus/no GPU. [Proposal](<../../../../improvements/proposals/2026-10-08-pmc-measured-validation.md>) and [new measuredpage](mi450-pmc-measured-validation.md) record exactscope/evidencepaths+SHA. Existing entries46a–c andallolder paragraphs above are preservedbyte-for-byte; this newentry supersedes overbroadphysicalinstance/noisethreshold conclusions without rewriting their historical records.

|Audit ID / prior assertion|Contradicting or limiting evidence|Found by|Resolution|
|---|---|---|---|
|W01 / **All 74 counters are `binding_status: unbound`.** The currently reviewed/extracted Perfmon catalog does not include event selectors or rocprof event names. Image-table verification is pending for slides P16, P18, P19, P20, P22, P23, P25, P26 — the original PPTX may contain event names not captured in text conversion. Actual eve… (fullpre-editquoteinaudit)|perfmon_spec/WIKI_VS_SPEC.md D93 alreadyimageverifiedbudget/Table3; REV11_FINAL_VERIFICATION.json has1762actualPMC/SHAchecks; latest245/246tested.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|OUTDATED — Keep74catalogIDsunbound; distinguishcatalogmappingfromhardwareeventruntimevalidation. Image-onlysourceconversionisnotastill-pendingclaimforalllaterreviews.|
|W02 / archived the profiler's runtime `config.yaml`, and VMP arming is unverifiable|E13/preflight_E13.log andvmp_arm_E13.log showrawIDLE/VMP0→8/MES0; e6_hooklogs+final_state_E13.log bindcurrentboot.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|OUTDATED — HardwareeventinstrumentstatewasrecordedinacceptedE8/E12/E13. Fullperinstance/select-registerbindingstillopen; archivingconfigalonecannotproveallprogrammedslots.|
|W03 / - **Reading**: they are **different selectors targeting the same physical|D93§3recordsidenticalWAIT_BARRIER/INST_BARRIER_STALL; equalitydoesnotidentifyphysicalwire. E12 SALU W1/W4ISSUE=PIPE35506/39455.33 butW8ISSUE~1.287MvsPIPE47160.33.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|OVERSTATED — Identicalcapturedvaluesareacorrelation/possiblealias,notphysical-wireproof; avoidadd/subtractasindependentcorroborationuntilwiring/isolationverified.|
|W04 / - **runtime_binding**：NOT VERIFIED. No MI450 PMC run backs this map. Counter definitions exist in the bundled config, but resolution by rocprofv3, pass grouping, instance/normalisation semantics, units and magnitudes are all unconfirmed. Validate with the stage-0 runbook before quoting any number.|PMCAB_LATEST.md245tested/179response/66scopedzero/MSGblocked; REV11 eightfamilies1876cases.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|OUTDATED — Raweventsubsetandexplicitpassgroupsnowmeasured; generatedbottleneckformulas/productionoptimizationclaimsnotallvalidated. Linktomeasuredvalidationpageandexactscope.|
|W05 / 1. **分母是否可靠** —— 实测：`BUSY_CYCLES` = 251.55 × kernel周期（每 WGP 一实例，空闲 WGP 也计数）⇒ per-SIMD 分子除以它 ≈ 真实占比/256，且随占用漂移；`WAVE_CYCLES` 是真正的 wave·cycle 分母（三次独立验证）；`VMW_BUSY` 是整个 TCP，LDS 比值会被无关 VMEM 流量稀释。|E13 G1/BUSYchangeswithR/fullmatchedcontrols; D160_BOUND_READINESS.md leavesinstancebindingopen. Historical251.55fitwithoutinstanceIDsdoesnotprove256physicalinstances/idlecounting.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|OVERSTATED — Keep251.55historicalempiricalfitasthatworkloadonly; do notderivephysicalinstancecount,universal/256utilizationorassertWAVE_CYCLESfixforallunits.|
|W06 / > **效应量门槛**：噪声底实测 CV —— 指令计数 0.000%、`WAVE_CYCLES` 1.79%、`BUSY_CYCLES` 2.45%、kernel 时长 3.26% ⇒ **周期类指标的 A/B 差值需 > 5%（约 2σ）才可读**；指令计数类可单次比较。|E12/E13ownAApercohort,maxdescriptive/notCI; IFETCHtargetW8~80vscontrol1;sparseEA32controlalso>0.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|OVERSTATED — Noportable5%or2sigmafloor; reportn3range/SD+ownAAatfixedpass/shape/host, do nottransfernoise/cohortorduration.|
|W07 / - **rocprofv3 连续调用会卡死**（实测）：单次 100% 成功，连跑 3 次以上全部超时（exit 137）。必须**每次调用前 `pkill -9 -f rocprofv3`**，且用 `timeout -s KILL`——普通 `timeout` 发 SIGTERM，它卡在 `waitpid()` 不响应。加 `sleep` 无效。|E12/E13thousandsofserialPMCcallscompletedwithstrictown-token/starttimecleanup; AGENTS.md forbidsforeigntermination.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|WRONG — Retainhistoricalwaitpidfailurewithscope; no broadpkillbyname. UseauthorizedownedPG/PIDtokenbirthboundedcleanupandstop-on-timeout.|
|W08 / - **`TX_PERF_SEL_*`（block TCP）每 WGP 一个实例，已跨两条 pipe 聚合**（本仓库确认）。带 `_ROW0/_ROW1` 后缀的是分 pipe 变体；无后缀者为合计，不要再乘 2。|configTX_VMW_LFIFO_STALLdescriptionRow0; perfmon_spec.utf8.txt2320–2326Row0/ROW1; LDS_BANK_CONFLICTsaysLDS0+LDS1.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|WRONG — Readperselectorfullqualification; unsuffixedmayRow0orsum, suffixisnotgenericreducer. ReturnedinstanceIDs/pipebindingremainunverified.|
|W09 / - **P7 的 `SIMD0..3` 与 `HW_ID1.SIMD_ID` 的值不等同**（本仓库确认）⇒ **不能靠读 `HW_ID1` 反推 pipe**。pipe 判定只能用 `waveid & 1`（SPI 轮转派发：wave0→SIMD0, wave1→SIMD2, wave2→SIMD1, wave3→SIMD3, …；P7 显示 SIMD0+SIMD1→TXA0、SIMD2+SIMD3→TXA1）。|Spec1770–1772pairsSIMD0+2vs1+3; D126_R7 actualendpointmetadata/all4SIMD/WGmapping verifiedperscope, notuniversalWGit parity→physicalrow.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|OVERSTATED — PA/SIMDnumbering/WGwaveidordinalandprofilerrowIDsareseparate; useactualendpointmapping+samepasswitness, no universalparityrule.|
|W10 / / `wmma_flop_mix` WMMA FLOP 的数据类型构成 / `SQ_PERF_SEL_VALU_WMMA_FLOP_{FP4,FP6,FP8,BF16,FP16,FP32,FP64,I4,I8} 各自的值（并列比较，不求和）`<br>⚠ ⚠**这些不是 FLOP 数，是 issue-cycle 数**。Perfmon P16（IMAGE-VERIFIED）逐行原文：*"only report **1 per issue cycle**"*，每种精度对应一个固定的 Ops/SIMD32 常数：FP32→128、FP64→64、FP16/BF16→2048、FP8→4096、I8→4096、FP6→8192、FP4→8192、I4→8192… (fullpre-editquoteinaudit)|SPGA0F8/F4half-performanceisthroughputfact, notcounter-weightdefinition. E13fourtypesexactweightsFP32128/FP16BF162048/FP84096 inmeasuredB0scope.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|OVERSTATED — Do nothalveFLOPweightfromhalfthroughputalone; A0weightneedsseparatecountingverification. ReportonlymeasuredspecificnativeB0shapes.|
|W11 / / `hbm_rd_bytes` GL2→EA DRAM 读字节 / `reduce(GL2C_PERF_SEL_EA_RDREQ_DRAM,sum)*32`<br>⚠ 字节总量，除以 kernel_ns 得带宽。是 GL2→EA 的请求侧，不是 DRAM 控制器计数。 / bytes / 是 / ⏳ unvalidated（未上机） / gfx1250-config:GL2C_EAHBMRdBW /|D160G2_DRAM×32read/logical1.192..1.198, RWread0.785..0.815, write1.4374..1.4378; ratiosdoNOTequatephysicalHBMformula.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|OVERSTATED — Keepvendor×32expressionasrequest-sidebyte-model; logicalbytes/bus/HBMdifferent, no universalachieved-HBMBWclaimuntilpacketunit/timewindowcalibrated.|
|W12 / / 加预取（“Prefetch more data”） / 预取把 miss 延迟挪到计算之前；CU-scoped 与 GL2-scoped 落点不同。 / **先确认预取真的发出**：prefetch_cu_scoped / prefetch_gl2_scoped 由 0 变非零。再看 vmem_load_lat 下降、gl2_hit 上升。若两个 prefetch 计数器都不动，说明改写没生效——不要继续调深度。⚠ 预取过量会挤占 GL0/GL1 容量：同时观察 gl0_capacity_stall 与 gl1_back_pressure，两者上升即说明已经过头。 /|ScopedzeroinsyntheticfixtureswithvalidISA/payloadisnotabsence; ASYNCrequest16384/directMAX0; noisolatedprefetchproofinthiscountertest.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|OVERSTATED — No change in namedprefetchcountermeansnotconfirmedbythisobservable; checkISA/targetset/driver/asyncpayloadbeforedecidingcodehadnoeffect.|
|W13 / / `async_inflight_max` async direct-copy 因撞在飞上限而降级的次数 / `TX_PERF_SEL_VCA_ASYNC_DIRECT_MAX_INFLIGHT`<br>⚠ ⚠**名字会误导——它不是“最大在飞数”，而是“因撞上限而降级”的事件计数**。厂商原文：*"Async request cycle supported direct copy but was **handled as indirect due to hitting the direct inflight limit**"* ⇒ 每次直拷被迫降级就 +1。**值为 0 表示没撞到上限（好事），不是“没有在飞请求”**；按“最大在飞数”解读会把好结… (fullpre-editquoteinaudit)|E12_ASYNC_LOAD_WAVEFRONT16384/LDSLOAD16384, DIRECT_REQUEST/MAX0inallW1/4/8D1/8/32; validownedpayload.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|OVERSTATED — 0 onlymeansnorecordedlimit-demotioninthatvalidscope; directpathmaynotbeactive/predicateunreached. Notinflight0andnotautomaticallygood.|
|W14 / - **否定 / 转向**：这些计数器仍然是 0 → 改写没有生效，先解决“路径没走上”，不要继续调参数。|E12_ASYNCactualglobal_load_async_to_lds_b128/fullwordCKPASS, namedDIRECTcounters0; E12_TDM16384instruction/waitpositive/FIFO0.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|WRONG — 0cannotrefutefunctionalpathalone; combineactualISA/source/fullcopyCKanddirecttargetavailability/predicate. Noautomaticfallthroughconclusion.|
|W15 / / `gl0_gl1_rd_bw` GL0→GL1 读字节 / `reduce(TX_PERF_SEL_VMW_GL1_REQ_READ_64B,sum)*64 + reduce(TX_PERF_SEL_VMW_GL1_REQ_READ_128B,sum)*128`<br>⚠ 是字节总量不是 GB/s：要除以 kernel_ns 才是带宽。低到底噪(~2e3)说明走了直通 LDS 路径而没经 WGP cache。 / bytes / 是 / ⏳ unvalidated（未上机） / gfx1250-config:GL0_GL1ReadBandwidth /|E12ASYNC READ_REQ~98560/genericMISS147968/direct0; no portable2e3noise-floor; namedbytepathzeroisnotuniversalproof.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|OVERSTATED — Lowcounteriscompatiblenotexclusivepathproof; useownscopebaselineandfullasyncoutputs, no importednoise floor.|
|W16 / / `multicast_downgrade` multicast→unicast 降级率 / `reduce(GL1C_PERF_SEL_REQ_MULTICAST_DOWNGRADE,sum)/reduce(GL1C_PERF_SEL_BUSY,max)`<br>⚠ 降级说明 multicast 没吃到：要么 cluster 没组成，要么 workgroup_mask 用法不对。注意 §4.10：workgroup_mask≠0 在非 cluster 场景下在 MI450/MI430 上会挂或损坏数据。 / ratio / 是 / ⏳ unvalidated（未上机） / gfx1250-config:GL1CMulticastToUnicastD… (fullpre-editquoteinaudit)|D132/D153 exactregisteredcapacity/fullmemberoutputsverified; D153MASKpairMC24Nvsfull12NandDOWNGRADE0; otherresourcecausesnotexcluded.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|OVERSTATED — Downgradeclasscounterdoesnotuniquelyidentifybadcluster/mask; keepstrictsafeclusterproofandrequest/timeout/resourcecorroboration. No unsafeoutclusterprobe.|
|W17 / - **否定 / 转向**：multicast_rd_bytes 已占主导 → multicast 已生效，瓶颈在别处。|D153fullMC/UCsameNcountspositive; bothlogicalrequestcategoriescountnotconsumers/trafficbytes. AllEARLY/TRACKER/DOWNGRADE0.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|OVERSTATED — PositiveMCrequestconfirmsscopedroutingonly; notfullbenefit/nobottleneck. Useexactbytes/payload/membership/timingandcache-returnscope.|
|W18 / / Per-instance register width = 32 bits / **CONSISTENT-WITH-MODEL** — **no register spec, no counter-definition field and no architectural constant in any available source states the PMC counter width** /|D93 Table1verified #64-bitPerfmon (SQ8) vs16/32-bitSPMseparate; definitiondoesnotproveobservedACCUMsoftwareclampwidth.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|OUTDATED — SpecTable1states64-bitperfmonregistercount; observed32-bitceilingsnotphysicalwidthcertificate—couldbehighresmode/profiler/clamp/aggregation. DistinguishnormalPMC/SPM/recordwidth.|
|W19 / / `programming-verified` / **false** — no rocprofv3 `config.yaml` has been archived alongside a capture of these events; **slot adjacency is therefore unverified**, which is a specific and material gap for this pair; VMP arming unverified /|E13RAW22SPECGOhashes/vmprecords; successfulDERIVED2 all19PMCtarget=wavecycles+1, oldAPPENDmissing19.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|OUTDATED — Keepoldcapturerefusalhistorical; newSHA-boundconfigs+instrumentstateexist. Rawpairslotprogrammingnotdirectlyproven; derivedintegrationvalidatedonlysinglewave.|
|W20 / - **Instances are summed** by typical collection paths before the value reaches|E13INSTANCEID/physicalmappingopen; G1 WMMAcyclesweightsFP3216perop/FP16BF16FP8 8peropwithvec32exact—empiricalrecordreductionnotfullinstanceproof.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|OVERSTATED — RecordactualSDKreducerandeventshape; do notassertallSQcountersalwayssummedorinferphysicalinstanceIDs. Work-sentcyclecountnotwalltime/latency.|
|W21 / / `lds_access_lat` LDS 访问延迟 / `reduce(SQ_PERF_SEL_INST_LEVEL_LDS,sum)/reduce(SQ_PERF_SEL_INSTS_LDS,sum)`<br>⚠ ⚠ 分子 `{level}` 是**在飞指令数逐周期累加**，分母是**指令条数** ⇒ 商为“平均在飞延迟”。该式成立的前提是**窗口内进出平衡**；若 kernel 结束时仍有在飞指令，尾部会被截断、延迟被低估。 / cycles / 是 / ⏳ unvalidated（未上机） / gfx1250-config:LDSAccessLatency /|D93§5.4specrequiresAccum(INST_LEVEL_LDS); E13RAWLEVEL0vsderivedwavelevel=WAVE_CYCLES+1 demonstratesrawlevelnotautomaticallyintegrated.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|WRONG — RawSQlevelrequiresvalidatedaccumulate/slotroute; vendorrawLEVEL/INSTratioisuncalibratedwithoutintegration. Do notdoubleaccumulateGL1/EAalreadycyclesinflight.|
|W22 / / `wave_life` wave 平均存活周期 / `reduce(SQ_PERF_SEL_WAVE_CYCLES,max)/reduce(SQ_PERF_SEL_WAVES,max)`<br>⚠ 分母 `SQ_PERF_SEL_WAVE_CYCLES` 是 **wave·cycle（wave 数 × 周期）**，不是单纯的周期数 —— 厂商原文 *"Incremented by **number of living (valid) waves each cycle**"*，**已实测确认**（2026-09-30，gfx1250 A0）：waves/WG = 1/2/4 时 `WAVE_CYCLES / (waves × kernel_ns)` … (fullpre-editquoteinaudit)|DisplayedformulaWAVE_CYCLES/WAVES: WAVE_CYCLESisthenumerator; configWAVES4vswave-cycle14; units differ.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|WRONG — Correctnounnumerator,retainwave·cycle/waveformulaandclock/scopequalifications; notfixedconstantconversionoruniversalbusydenominator.|
|W23 / / 检查 barrier 使用：barrier 槽位也会限制驻留 / SPI 的 barrier 资源独立于 VGPR/LDS，可能先耗尽。 / ra_barrier_full > 0 即坐实；去掉不必要的 barrier 后该值下降。 /|RawpositiveRArecordonlylocalstalls/alloccondition; attributionrulesrequireisolation/accounting/alternatives; noproductionkernelbarriercausalitytested.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|OVERSTATED — Positivebarrierallocsignalrecordslocalresourcepressure,notsoleend-to-endbottleneck; verifylegalbarrierlifetimes/resourcevariation+timing.|
|W24 / > remain unbound**, so none of these observables is available as a programmed selector today.|245of246hardwaretargetscollectedwhile74conceptcatalogrecords remainunbound. Thesearedifferentnamespaces.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|OUTDATED — Catalogunbounddoesnotmeanconfighardwareeventsunavailable. Linkseparatemeasuredsubset; instance/unit/physicalattributionstillopen.|
|W25 / - **High GLARB bandwidth + low GL2 utilization** → Efficient aggregation; GL2 path is the bottleneck.|Hightraffic+lowutilisnotexclusivecausality; G2HBMformulaunverified, GL1/TCP/GLARBlevelsnotuniversalunits.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|OVERSTATED — Candidatecontributoronly; physicalaggregation/bottleneckneedsisolation+timing+ruled-outalternatives.|
|W26 / / UTCL1 / 4 / /|D93§1.3Table1noUTCL1row; mayhaveindependentpackingassumptionbutnotthisspecbudgetproof.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|OVERSTATED — MarkUTCL1budgetnotstatedinthisspecTable1, distinguishcatalog/profilertoolspecificclaimedlimit; do notlabelsourceverified4.|
|W27 / - GLARBA: request BW, arbitration efficiency|D93§6.12GLARBArequestarb/inflightcyclefields; byte-sizefieldsinGLARBC; specGLARBCreadbucketandE12ARB3burst0/portcountspositive.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|WRONG — GLARBArequestarbitration/inflightcycles; requestbyte-modelinGLARBCandnotabsoluteBWunitcert.|
|W28 / > the same block, same group, same pass reads non-zero — proving the counter|Positivecompanionblockshowsactivitynotparticulartargetselectorprogramming; DERIVEDledgerok/companionWAVES1buttargetmissing, rawLEVEL0whilederivedsuccess.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|OVERSTATED — Sameblockpositivecontrolisnecessarycorroborationnotselector/unitproof; targetexistence/fullcounterset/rawconfigidentitystillrequired.|
|W29 / / `wmma_flop_mix` WMMA FLOP 的数据类型构成 / `SQ_PERF_SEL_VALU_WMMA_FLOP_{FP4,FP6,FP8,BF16,FP16,FP32,FP64,I4,I8} 各自的值（并列比较，不求和）`<br>⚠ ⚠**这些不是 FLOP 数，是 issue-cycle 数**。Perfmon P16（IMAGE-VERIFIED）逐行原文：*"only report **1 per issue cycle**"*，每种精度对应一个固定的 Ops/SIMD32 常数：FP32→128、FP64→64、FP16/BF16→2048、FP8→4096、I8→4096、FP6→8192、FP4→8192、I4→8192… (fullpre-editquoteinaudit)|E13fourdtype everyprimarysample raw×128/2048/4096=2MNK×Nops; vec32=Nops/control0.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|CONSISTENT-but-now-measured — Addexactmeasurednative16x16xK/wave32/FP32accweights+code/SOCO/hostepochsha; no broadenedA0/anyshape.|
|W30 / / Unit / **requests** / **Confirmed**: *"**Number of** multicast/unicast **requests**"* /|D132p1/4/16 MC128/256counts1/4/16; D153N/gapmergecountsandpair24N/full12N, 37584memberrecords.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|CONSISTENT-but-now-measured — Addlimitedmeasuredlogicalrequestresponse withcurrentSSA/input/identity, keepnon-HBM/non-consumercountqualification.|
|W31 / / **Bank index** / **`ADDR[7:2]`** /|D126R7fullactualendpointchecks showload/RAWfields differperROW; physicalbankbitssourceconfirmednotnumercalunitcertificate.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|CONSISTENT-but-now-measured — Keep64bankssourcefact; addmeasuredRAWvsbankconflict/membershipscope anddo notassignprofilerROWfromWGparity.|
|W32 / - **否定 / 转向**：icache_hit 接近 1 → 取指不是问题。|E12IFETCHlargefootprint actualrequeststallW872.67/80.67vscontrol2.67/1; misses/wait/inputstallpatternsco-vary, buthitratioalonecannotexcludefetch/arb/routingissue.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|OVERSTATED — Highmeasuredhitratiosdoesnotexcludeifetch/arb/localstall; useWAIT_IFETCH/actualcodefootprint/currenttargetset/owncontrols.|
|W33 / > **证据状态**：计数器名与表达式为 **source-reported**，逐个核对自本仓库随 `mi450-pmc-collect` 技能分发的 gfx1250 计数器定义（`skills/mi450-pmc-collect/counters/config.yaml`，5768 条全部 gfx1250）；凡该文件中不存在的名字一律不写入本表。瓶颈→指标的映射是分析结论（**inferred**）。**本表尚未在 MI450 上跑过**：每个指标的 stage-0 结论均为 `unvalidated`，pass 分组、单位、量级、实例归一化全部未验证。下方“候选手段”是机制假设，不是实测结论，**不得当作已验证的优化建议引用**。采集前必须先做 … (fullpre-editquoteinaudit)|All13mi450-bottleneckpages sharebanner; E8/E12/E13syntheticPMCsubsetvalidated. Formula/real-kerneloptimizationnotallmeasured.|Architect CPUaudit / priorD93speccomparison; independentreviewpending|OUTDATED — ReplaceglobalnoMI450runswithpartialevent-calibrationstatus; keepuntestedformulasunvalidatedandproductiontechniqueshypotheses.|

### D165 admissions / preserved gaps

- Original246targets245collected/179response/66scopedzero/MSG1blocked; not5768definitionsallmeasured. All74conceptcatalogIDsremainunbound; namedruntimeeventsseparate.
- NativeWMMAtypedweight128/2048/4096exactperprimarysampleinE13B0shape; sourceA0halfthroughputnotproofweight÷2. Memoryrequest/logical~128B empirical, DRAM×32physicalHBMnotcertified; samewindowlatencyrelativeonly.
- RAWLEVEL0notoccupancy0; oldAPPEND19PMCtargetmissingNOT_ADMITTED/not0; NEWcombined-dirDERIVED2singlewaveintegral=WAVE_CYCLES+1. Noarbitrarymultiwave/slot/instancecert.
- No-suffixTCPmayRow0ortotaldependingselector; no universalWGwaveparity→physicalROW. Equalcountervaluesfit/correlationnotphysicalwire; historical251.55fitdoesnotunique256instanceproof; source64-bitperfmonvsSPMwidthdistinct.
- Positivecompanionmandatorycorroborationbutnotcompletecounterset/selectorproof. Ownn3/AAremaincohort-specific; noportable5%2sigma threshold orsingle-countskip rule.
- Prohibitedgeneralpkillremovedfromcurrentguidance; historicalwaitpidfailuresretained, authorizedstrictown-PIDtoken/starttimeboundedcleanuponly. NoGPU/commit/pushinD165.
- [CompleteD165audit](<../../../../../stage0_pmc_atlas/design/PMCAB/D165_WIKI_AUDIT.md>), [status](<../../../../../stage0_pmc_atlas/design/PMCAB/PMC_VALIDATION_STATUS.md>) and [frozenbefore](<../../../../../stage0_pmc_atlas/design/PMCAB/D165_WIKI_BEFORE/SNAPSHOT.json>) carrydelta/evidence; unrelatedoccupancy/topologypagesunchanged.
