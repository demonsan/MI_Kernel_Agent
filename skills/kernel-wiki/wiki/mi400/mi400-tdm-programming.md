---
{
  "id": "mi400-tdm-programming",
  "title": "TDM Programming — Addressing, Direct-Copy Compliance, and Descriptor D#",
  "type": "technique",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "tdm",
    "tensor",
    "dma",
    "descriptor",
    "direct-copy",
    "addressing",
    "padding",
    "multicast",
    "lds",
    "global"
  ],
  "ip_blocks": [
    "TDM",
    "TCP",
    "GL1A",
    "GL1C",
    "GLARB"
  ],
  "sources": [
    "spg-mi400",
    "perfmon-mi400",
    "glxss-mi400"
  ],
  "related": [
    "mi400-tdm-sync",
    "mi400-lds-gl0",
    "mi400-gl1a-gl1c",
    "mi400-pmc-records",
    "mi400-pattern-multicast",
    "mi400-pattern-lds-conflicts",
    "mi400-technique-pmc-strategy",
    "mi400-corrections-ledger"
  ]
}
---

# TDM Programming — Addressing, Direct-Copy Compliance, and Descriptor D#

## Operations

`TENSOR_LOAD_TO_LDS` and `TENSOR_STORE_FROM_LDS` move a tile of up to 5-D tensor data between global memory and LDS.

Uses VIMAGE/VGLOBAL encoding but **no per-lane VGPR data transfer**. **EXEC is ignored**, including `EXEC==0`. One instruction initiates a complete tile move.

*Evidence: SPG §4.10 pp198–207.*

## D# Descriptor Layout

The Tensor DMA Descriptor (D#) is SGPR state prepared before issue:

| Group | SGPRs | Contents |
|-------|-------|----------|
| Group 0 | 4 SGPRs | `lds_addr` (bytes), `global_addr` (bytes), gather mode/index size |
| Group 1 | 8 SGPRs | workgroup_mask, data_size (1/2/4/8 B), atomic_barrier_enable, iterate_enable, pad_enable/pad_interval/pad_amount, early_timeout, tensor_dim0, tensor_dim1, tile_dim0/1/2, tensor_dim0_stride/1_stride |
| Group 2 | 4 SGPRs | tensor_dim2, tensor_dim3 (or lds_addr_increment if iterate), tensor_dim2_stride (or global_addr_increment if iterate), tile_dim3 (or iterate_count if iterate) |
| Group 3 | 4 SGPRs | tensor_dim3_stride, tensor_dim4, tile_dim4, reserved |

- 2 SGPR groups for ≤2D; 4 groups for ≤5D.
- D# address state must be **uniform**; TDM library code uses `readfirstlane` to force uniformity. Do not form divergent per-lane D# requests.

*Evidence: SPG §4.10.4 pp203–205.*

## Key D# Facts

- **Group 0**: `lds_addr` in bytes; `global_addr` in bytes.
- **Group 1**: workgroup mask, data size, atomic-barrier flag, iterate, padding, early multicast timeout, tensor/tile dimensions and strides.
- **Groups 2/3**: Expand dimensions/strides for 3D–5D and gather/iterate variants.
- **atomic_barrier_enable**: After tensor operation completes, sends `DS_ATOMIC_ASYNC_BARRIER_ARRIVE` to the LDS address `atomic_barrier_address` (64-bit aligned, lower 3 bits zero). Keeps ordering of operations between descriptors of the same wave.
- **workgroup_mask**: Non-zero → TDM uses `CLUSTER_LOAD_ASYNC` instead of `GLOBAL_LOAD_ASYNC` for loads. Must be zero outside a cluster; MI450/MI430 do not downgrade non-cluster use — misuse can **hang or corrupt data**.
- **iterate_enable**: For 2D/3D tensors, iterates using same D# multiple times. `global_addr_increment`, `lds_addr_increment`, `iterate_count` control repeated pulls.
- **Gather mode**: Random index selection from 16-bit (16 indices/instruction) or 32-bit (8 indices/instruction) row indices. Operates on 2D tiles only; supports scatter for stores. Out-of-bounds handling correct only when indices are monotonically non-decreasing.
- **tile_dim0 == 0**: Entire tensor operation skipped but still generates `DS_ATOMIC_ASYNC_BARRIER_ARRIVE` if enabled.
- SQ forces D#.type to 2 ("image"); SH+TX hardware must survive user setting any value.

*Evidence: SPG §4.10.2–4.10.4 pp200–205.*

## LDS Padding

`pad_enable`, `pad_interval`, `pad_amount` alter **memory→LDS destination layout only**. Ignored for LDS→memory.

- `pad_interval` encodes the number of DWORDs stored before padding (0=2 DWORD … 7=256 DWORD).
- `pad_amount` = padding DWORDs to add (0=1 … 127=128 DWORD).
- Both must be zero or both non-zero; other values produce unpredictable results.  
  *(Source: SPG §4.10.2 pp200–201. This is the spec's own statement of required validity; do not infer a permissive rule that contradicts the reference implementation or any code-level assertions.)*
- Padding skips LDS locations (does not write zeros).
- Padding that would be out-of-bounds (beyond allocated LDS for the workgroup) is ignored.
- `tile_dim0` must be a multiple of 4 bytes for padding to work properly.
- Use padding for transpose/bank-conflict mitigation, not for GL1 channel distribution.

*Evidence: SPG §4.10.2 pp200–201; §4.10.4 pp203–205.*

## Direct-Copy Compliance Conditions

TDM MAY generate direct-copy compliant operations (bypassing WGP$ to avoid disturbing cache contents) when ALL of these conditions are met:

1. The fetch is **128 B or 256 B** AND the Global Address is **at least 128 B aligned**
2. The **first tile dimension is exactly 128 B, OR greater than or equal to 256 B**  
   *Correction: NOT any size ≥128 B — the spec explicitly says "128 B, or greater than or equal to 256 B". The 129–255 B range does NOT qualify.*
3. LDS address is at least **4 B aligned**
4. If padding is used, the **padding interval must be ≥128 B**, and for best performance should be **128 B granular**

**D# addressing note**: `global_addr` in D# Group 0 specifies the tile START address (not "tensor base"). Each D# can target different global addresses.

Non-128 B-granular padding leads to some operations as direct copy and some as indirect.

**Important caveats**:
- Compliant ≠ guaranteed optimized path. Due to limitations on outstanding direct-copy operations in-flight in the WGP cache, a direct-copy-compliant operation may or may not follow the optimized path (§4.9.9).
- TDM generally does NOT attempt to optimize fetches by aligning requests beyond these conditions.
- Do NOT claim all TDM loads fill GL0/WGP$, or all bypass it — the cache policy is not fully specified.
- TDM and non-TDM async operations share the same backend direct-copy concept but have distinct front-end conditions. TDM uses descriptor D# addressing with tile semantics while non-TDM async uses per-lane VGPR addressing. The front-end submission paths differ — do NOT claim identical front-end conditions. The backend cache-bypass mechanism (direct-copy path from WGP caches) is shared.

**Correction**: TDM direct-copy conditions (§4.10.2 pp200–201) are NOT identical to non-TDM async direct-copy conditions (§4.9.9 pp193–195). Each has its own front-end conditions adapted to its addressing and issue model. The backend cache-bypass is shared but the qualifying front-end conditions are per-instruction-class.

*Evidence: SPG §4.10.2 pp200–201 lines ~8742–8753; SPG §4.9.9 pp193–195 lines ~8488–8494.*

## Out-of-Range Behavior

- Tile extends beyond tensor → reads return zero; stores to memory are dropped.
- Out-of-range TDM origin can result in zero-extent behavior.
- Async-to-LDS out-of-range LDS writes are dropped.

*Evidence: SPG §4.10.7 p207.*

## Logical TDM Memory Flow

```
Wave issues TENSOR_LOAD_TO_LDS
  → D#-defined TX/TDM address generation + DMA
  → TCP/GL1 request-side client path
  → GL1 hash / GL1A + GL1C
  → GLARB (XCD)
  → GL2R → GL2A channel route → GL2C (AID)
  → EA / Data Fabric / target memory on miss/bypass
  → GL2 return → GLARB → GL1 return arbitration
  → LDS write with optional D# padding
  → Tensor-done / TENSORcnt update
```

This is a **logical synthesis** from SPG TDM semantics, Perfmon P7/P17, and GLXSS P7/P10–P17. It is NOT a claim every TDM request necessarily fills every cache level, nor that TCP source-port assignment/caching behavior is fully specified.

## Cross-links
- TDM synchronization and limits: see `mi400-tdm-sync`
- LDS/GL0 hardware: see `mi400-lds-gl0`
- GL1 channel hash: see `mi400-gl1a-gl1c`
- Multicast pattern: see `mi400-pattern-multicast`
- LDS conflict pattern: see `mi400-pattern-lds-conflicts`
- Corrections ledger: see `mi400-corrections-ledger`