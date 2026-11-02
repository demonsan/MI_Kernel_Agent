# Measurement protocol (MI450 / gfx1250)

## 1. Before touching the GPU

| step | command | pass condition |
|---|---|---|
| identity | `spd_gpu_identity` (env.sh) | `gfx_target_version=120500`; record `asic_rev` (0=A0, 1=B0) |
| runtime | `rocprofv3 --version` | develop build (1.5.x); record git revision |
| VMP | `scripts/vmp_setup.sh --check` | `check: 8/8 armed` |
| SPM sanity | `scripts/gate_check.sh` | exit 0 (a one-counter pass produced non-zero samples) |
| exclusivity | `gpu-lock` skill | you hold the lock for the whole pass |

`rocminfo`'s "ASIC Revision" field is **not** a reliable stepping indicator. Read
`gfx_target_version` and `capability` bits 25:22 from `/sys/devices/virtual/kfd/kfd/topology/`.

A0 vs B0 matters for *kernel* binaries (`--offload-arch=gfx1250` vs `gfx1250-strict`) and for some
counter semantics; never compare A/B results across steppings.

## 2. Choosing the collection mode

| question | mode | why |
|---|---|---|
| "where does time go over the kernel's life", tail effects, occupancy waves | **SPM** (`spm_collect.py`) | time-resolved samples, device-wide |
| exact per-launch counts, ratios (latency = LEVEL/REQ, bytes = REQ×32), cache hit rates | **PMC** (`pmc_collect.py`) | exact, no sampling |
| absolute latency of a cache level | **PMC** preferred, SPM for shape | SPM LEVEL samples are instantaneous; PMC LEVEL is a cycle accumulator |
| counters that never appear in `--spm` (GRBM, GRBMA/GRBMH, many GL2C/TCP) | **PMC** | not SPM-advertised |

Both can be collected in one campaign; they are independent mechanisms.

## 3. SPM rules

1. **one counter per pass** — multi-counter passes write all-zero DBs on this stack.
2. pass `--spm-sample-interval-unit` explicitly (`refclk_cycles` recommended for cross-node
   comparability); omitting it aborts with `Invalid input parameter`.
3. keep `--timeout` short (≤60 s) and `ulimit -f` bounded: a hung session can write unbounded output.
4. treat an all-zero pass as a **health signal**, not a result: re-run the gate.
5. `--spm-sample-interval 300 refclk` ≈ 3 µs; for kernels shorter than a few µs increase the work
   (more iterations) so several samples land inside the kernel.

## 4. PMC rules

1. counters fit only a few per pass; the collector groups adaptively (start 4, split on refusal).
2. for **per-launch** numbers, run the application with no warmup and exactly one launch.
3. total counters = sum over dispatches; filter with `--launch-mark` to one kernel if the app launches
   helper kernels (memsets, copies).
4. ratios are only safe when numerator and denominator share the same instance reduction and the same
   launch scope.

## 4.5 Instances: independent vs replicated (check before summing)

| class | measured on gfx1250 | consequence |
|---|---|---|
| independent (`SQ_CYCLES`, `TX_VCA_VCA_BUSY`) | 180 / 254 distinct totals over 288 slots | per-instance and per-SIMD analysis valid; summing gives the device level |
| replicated (`GL2C_EA_RDREQ`, `GL2C_EA_WRREQ`) | **1** distinct total over 104 slots | block-level broadcast: take one instance; summing over-instances inflates by 104 |
| mostly replicated (`TX_VMW_REQ`) | 7 distinct totals over 288 slots | treat as block-level |

`spm_instance_filter.py --list` reports the class. Ratios are safe under replication; absolute
counts are not.

## 5. Derived metrics offline

Expressions live in `counters/derived_gfx1250.yaml` (3.4k entries, extracted from the canonical DB).
The ones that matter most:

```
GL2C_EARdLatency      = reduce(GL2C_PERF_SEL_EA_RDREQ_LEVEL,sum)/reduce(GL2C_PERF_SEL_EA_RDREQ,sum)
GL2C_EAWrLatency      = reduce(GL2C_PERF_SEL_EA_WRREQ_LEVEL,sum)/reduce(GL2C_PERF_SEL_EA_WRREQ,sum)
GL2C_EAAtomicLatency  = reduce(GL2C_PERF_SEL_EA_ATOMIC_LEVEL,sum)/reduce(GL2C_PERF_SEL_EA_ATOMIC,sum)
CHC_GL2ReadLatency    = reduce(CHC_PERF_SEL_GL2_REQ_READ_LEVEL,sum)/reduce(CHC_PERF_SEL_REQ_READ,sum)
VMemLoadLatency       = reduce(accumulate(SQ_PERF_SEL_INST_LEVEL_TEX_LOAD,HIGH_RES),sum)/reduce(SQ_PERF_SEL_INSTS_TEX_LOAD,sum)
```

* `reduce(...,sum|max)` reduces over **instances**; `spm_derive.py` does this per sample.
* SPM per-interval latency needs the interval factor: `interval_cycles × LEVEL/REQ`
  (`--accumulate-interval`). PMC ratios are already cycles.
* `accumulate(...,HIGH_RES)` (SQ instruction-level families) cannot be reconstructed from raw SPM
  samples without `ACCUM_PREV`; mark those metrics approximate.

### Known magnitude reference (MI450 B0, one launch, 4096x4096x8192 bf16 GEMM)

| metric | PMC (exact) | SPM offline |
|---|---|---|
| `GL2C_EARdLatency` | 403.7 cycles (168 ns @2.4 GHz) | ~300 cycles (125 ns), window-scaling caveat |
| `GL2C_EAWrLatency` | 296.7 cycles (124 ns) | ~283 cycles (118 ns) |

The SPM/PMC discrepancy is expected: instantaneous levels vs cycle accumulators, plus level/request
counters coming from different passes.

## 6. Reporting template

```
node / GPU stepping / ROCm / profiler git rev / VMP state / gpu-lock
kernel + full launch config + data types
collection mode + counter list + interval + number of launches
result table  + which numbers are exact (PMC) vs sampled (SPM)
scope limits and anything "defined but not collected"
```
