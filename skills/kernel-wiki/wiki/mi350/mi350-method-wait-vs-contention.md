---
{
  "id": "mi350-method-wait-vs-contention",
  "title": "MI350 / gfx950 method: separating waiting from contention with the counters this partition already has",
  "type": "technique",
  "arch": "mi350",
  "classification": "private",
  "confidence": "experimental",
  "tags": [
    "mi350",
    "gfx950",
    "cdna4",
    "method",
    "stall",
    "latency-bound",
    "waiting",
    "contention",
    "occupancy",
    "waitcnt",
    "fifo-full",
    "bank-conflict",
    "pmc",
    "等待vs竞争",
    "延迟受限"
  ],
  "ip_blocks": [
    "SQ",
    "LDS",
    "TA",
    "TCP",
    "TCC"
  ],
  "sources": [
    "mi350-rocm-pmc-reference",
    "mi350-perfmon",
    "cdna4-isa"
  ],
  "related": [
    "mi350-bottleneck-pipeline-stalls",
    "mi350-bottleneck-memory-bound",
    "mi350-bottleneck-register-pressure",
    "mi350-bottleneck-triage",
    "mi350-pmc-units-normalization",
    "mi350-pmc-memory-latency-tlb",
    "mi350-pmc-compute-mfma",
    "mi350-isa-waitcnt-hazards",
    "mi350-reference-rates",
    "mi350-method-isa-codegen-checklist",
    "common-method-estimate-before-implementing"
  ]
}
---

# MI350 / gfx950: waiting vs contention

> **Provenance and status.** The rule below is an arch-neutral method distilled from an external
> review of a public CUDA performance playbook (see `common-method-estimate-before-implementing`
> for the source locator). **It is NOT validated on our hardware.** This page only *maps* it onto
> counters and ISA facts that the mi350 partition already documents; every signal keeps the
> evidence grade and binding status of the page it comes from. No threshold is introduced.
> Confidence `experimental`.

## The rule

A stalled wave is either **waiting** (a dependency, a long-latency operation, a barrier) or
**contending** (a queue, port, bank, FIFO or arbiter is full). **More concurrency** — more resident
waves, more independent work per wave, more bytes in flight — **hides waiting and worsens
contention.** The test is therefore an A/B on concurrency, read with signals from both columns.

## Symptom → signal map (gfx950)

Binding: signals marked **[map]** are in the rocprofiler-compute gfx950 bottleneck map whose
rocprofv3 binding was verified once on one MI355X node/toolchain (scope in
[triage](mi350-bottleneck-triage.md)); signals marked **[pdf]** are perfmon-PDF event names whose
rocprof binding is **UNVERIFIED** in general ([memory/latency/TLB](mi350-pmc-memory-latency-tlb.md)).
**Obs** marks what controlled kernels showed on 2026-11-06 (one MI355X, rocprofv3 1.0.0 / ROCm 7.0.2
module; evidence and scope in [Controlled-kernel observations](#controlled-kernel-observations-2026-11-06-mi355-gpu-53)).

### Waiting side

| Signal | Source page | Caveat that must travel with it |
|---|---|---|
| `wave_dep_wait` = `SQ_WAIT_ANY / SQ_WAVE_CYCLES` **[map]** | [pipeline-stalls](mi350-bottleneck-pipeline-stalls.md) | the PDF definition is *"waiting for **anything**"* ([compute/MFMA](mi350-pmc-compute-mfma.md)), so the map's name "dependency wait" is narrower than the counter; Qcycles ([units](mi350-pmc-units-normalization.md)); stage-0 verdict **untestable-here** — no calibrated band. **Obs:** absorbs every `s_waitcnt` wait kind alike — 91–99 % of `SQ_WAVE_CYCLES` on vmcnt chases, 92 % on an LDS (lgkmcnt) chase, 91 % on an SMEM (lgkmcnt) chase; also 50 % on a barrier loop, 16 % on a dependent-VALU chain |
| `vmem_latency` = `SQ_INST_LEVEL_VMEM_ACCUM / SQ_INSTS_VMEM` **[map]** | pipeline-stalls, [memory-bound](mi350-bottleneck-memory-bound.md) | untestable-here; needs `-E extra_counters.yaml`; a level/occurrence quotient, an average not a distribution. **Obs:** 116.5 on an L1-hit chase (kernel average ≈145 cycles/hop incl. the cold first pass) and 836.7 on a cold chase (≈860 cycles/hop): tracks per-instruction latency in cycles, slightly short |
| `lds_latency` = `SQ_INST_LEVEL_LDS_ACCUM / SQ_INSTS_LDS` **[map]** | pipeline-stalls | formula-ok; `SQ_INSTS_LDS` excludes flat-to-LDS on the stage-0 toolchain. **Obs:** 39.5 on a dependent `ds_read_b32` chase whose kernel-average hop is 58.6 cycles (in-kernel timer 55.5): reads ≈67 % of the hop time |
| `fabric_read_latency` = `TCC_EA0_RDREQ_LEVEL / TCC_EA0_RDREQ` **[map]** | memory-bound | reference-only GC-side proxy; A/B direction only |
| `l1_pending_stall` = `TCP_PENDING_STALL_CYCLES / TCP_GATE_EN1` **[map]** | memory-bound | tagram waiting for L2 data: *waiting at L1*, but the cause may be contention further down — pair with the L2 rows below. **Obs:** `TCP_PENDING_STALL_CYCLES` (and `TD_TC_STALL`) are larger on a single-wave, latency-bound cold chase (7.5e8 / 7.7e8) than on a bandwidth-bound read stream (1.1e8 / 1.2e8): a waiting-side signal, not contention evidence on its own |
| `s_waitcnt` placement in the ISA | [waitcnt/hazards](mi350-isa-waitcnt-hazards.md) | which counter (VM_CNT / LGKM_CNT) and how early; PMC cannot say which wait a wave sat on. **Obs (run b):** rocprofv3 stochastic PC sampling can — each sample names the instruction (`s_waitcnt vmcnt(0)` vs `s_waitcnt lgkmcnt(0)`) and the not-issued reason `WAITCNT`; see [Separating vmcnt from lgkmcnt waits](#separating-vmcnt-from-lgkmcnt-waits-2026-11-06-run-b) |

### Contention side

| Signal | Source page | Caveat |
|---|---|---|
| `wave_issue_wait` = `SQ_WAIT_INST_ANY / SQ_WAVE_CYCLES` **[map]** | pipeline-stalls | *"waiting for any instruction **issue**"*; untestable-here. It does not by itself separate arbitration loss from instruction-buffer readiness. **Obs:** small on the single-wave dependent chases (LDS and SMEM ≈0, cold vmem 0.9 %, L1-hit vmem 5.8 %); 30 % on a barrier loop, 54 % on a bandwidth-bound read, 57 % / 77 % on LDS-bandwidth / LDS-bank-conflict kernels (there equal to `SQ_WAIT_INST_LDS` from a separate pass within 0.03 %) |
| `lds_bank_conflict_rate` **[map]** | pipeline-stalls | formula-ok after the round-2 correction; compare within one access width; 0/0 ⇒ NA. **Obs:** `SQ_LDS_BANK_CONFLICT` 0 on conflict-free streams and chase, 0.97 × `SQ_LDS_IDX_ACTIVE` on a 64-way conflict kernel |
| `lds_fifo_full` (`SQ_LDS_CMD_FIFO_FULL`, `SQ_LDS_DATA_FIFO_FULL`) **[map]** | pipeline-stalls | A/B delta only; nondeterministic, unwindowed. **Obs:** `SQ_LDS_CMD_FIFO_FULL` 1.6e8 on a conflict-free `ds_read_b128` stream and 4.6e8 on the conflict kernel, 0 on the chase; `SQ_LDS_DATA_FIFO_FULL` 0 everywhere |
| `vmem_ta_fifo_full` (`SQ_VMEM_TA_ADDR_FIFO_FULL`, `SQ_VMEM_TA_CMD_FIFO_FULL`) **[map]** | pipeline-stalls | A/B delta only — the "too many narrow memory instructions" signal. **Obs:** 0 on every kernel tested, including a bandwidth-bound 16 B-per-lane read and stores; narrow (4 B) streams were not profiled — inconclusive |
| `hbm_read_stall`, `fabric_read_stall` (EA credit stalls / `TCC_BUSY`) **[map]** | memory-bound | reference-only GC-side proxy |
| `TA_ADDR/DATA_STALLED_BY_TC_CYCLES`, `TCP_TCR_TCP_STALL_CYCLES`, `TCP_READ_TAGCONFLICT_STALL_CYCLES`, `TCP_LFIFO_STALL_CYCLES`, `TCP_RFIFO_STALL_CYCLES`, `TCC_TAG_STALL`, `TCC_IB_STALL`, `TOO_MANY_EA_WRREQS` **[pdf]** | [memory/latency/TLB](mi350-pmc-memory-latency-tlb.md) | binding UNVERIFIED in general; a full FIFO can be a downstream-slow effect *or* a burst effect — local stall ≠ end-to-end bottleneck. **Obs (rocprofv3 1.0.0, `_sum` forms):** all listed by `rocprofv3 -L` and collected; `TA_ADDR_STALLED_BY_TC_CYCLES`, `TCP_TCR_TCP_STALL_CYCLES`, `TCP_UTCL1_STALL_INFLIGHT_MAX`, `TCC_EA0_RDREQ_DRAM_CREDIT_STALL` were non-zero only on the bandwidth-bound read (0 on all chases); `TCC_TAG_STALL` ≥ 214× and `TCC_IB_STALL` ≥ 47× higher there than on any chase; `TCP_READ_TAGCONFLICT_STALL_CYCLES`, `TCP_LFIFO_STALL_CYCLES` 0 everywhere; `TCC_TOO_MANY_EA_WRREQS_STALL` 0 on stores — so the read-side events do increment under bandwidth contention as assumed, but `TD_TC_STALL` is a waiting signal (row above) |
| UTCL1 stall family **[pdf]** | memory/latency/TLB | separate miss waiting (`..._STALL_LFIFO_NO_RES`) from queue saturation (`..._STALL_INFLIGHT_MAX`, `..._OUT_OF_CREDITS`); categories may overlap |

### The concurrency knob itself

| Signal | Source page |
|---|---|
| `occ_limit_regs` (trace feed ×2 on rocprofv3 1.1.0), `scratch_spill` **[map]** | [register-pressure](mi350-bottleneck-register-pressure.md) |
| `wave_occupancy` (`SQ_LEVEL_WAVES_ACCUM` / `GRBM_GUI_ACTIVE`) **[map]** | register-pressure, triage |
| compiler "Occupancy [waves/SIMD]" remark = predicted upper bound, not measured residency (stage-0: remark 7, measured 6 at 108 SGPRs) | register-pressure |

## Procedure

1. Pick one bucket; freeze the binary. Measure under the fair protocol
   (`common-method-fair-variant-comparison`).
2. Make **one** concurrency change (waves per SIMD via register/LDS budget, or independent loads
   issued earlier / deeper pipeline). Confirm in the ISA that only that changed
   ([codegen checklist](mi350-method-isa-codegen-checklist.md)).
3. Collect the pipeline-stalls passes and the memory-bound passes in the **same** binary/bucket;
   compare A/B deltas, never absolute shares (no calibrated band exists — stage-0 found one wave
   does not saturate a SIMD on VALU, ACTIVE/WAVE 0.66–0.73).
4. Read:
   - time ↓, waiting-side shares ↓, contention-side unchanged ⇒ it was **waiting**; more concurrency is the lever.
   - time flat/↑, contention-side ↑ ⇒ **contention**; reduce pressure (wider accesses, fewer requests, padding/swizzle for banks, less depth).
   - both move ⇒ mixed; report both, no single verdict.
5. Record the verdict with the counters' binding status and the stage-0 grade of each formula.

## Gaps — unknown, and what would close them

| Gap | Searched | What would close it |
|---|---|---|
| Per-instruction stall reason (which `s_waitcnt`/barrier a wave sits on) | mi350 pipeline-stalls page ("PMC 看不到的") | **closed for rocprofv3 1.0.0 (ROCm 7.0.2) on mi355-gpu-53 (run b):** stochastic PC sampling (`--pc-sampling-beta-enabled --pc-sampling-method stochastic --pc-sampling-unit cycles`) returns instruction text + not-issued reason per sample; ATT (`--att` with `librocprof-trace-decoder` 0.2.2 from a ROCm 10.1.0 install) returns every instruction of the traced wave with its stall cycles, but its PC→instruction mapping failed for hot loops (stats CSV hit count 0), so attribution needs the ISA order. Both shown below |
| A counter that splits waiting on VM_CNT from waiting on LGKM_CNT | mi350 wiki pages; `references/mi300-sources/mi350-perfmon/text.txt` (terms `SQ_WAIT`, `WAIT_INST`); 2026-11-06: full `rocprofv3 -L` of the target node (687 counters; terms `WAIT`, `WAITCNT`, `VMCNT`, `VM_CNT`, `LGKM`, `EXPCNT`) — only `SQ_WAIT_ANY`, `SQ_WAIT_INST_ANY`, `SQ_WAIT_INST_LDS` exist; run b also read `SQ_ACTIVE_INST_{VMEM,LDS,SCA,ANY}`, `SQ_INST_CYCLES_{VMEM_RD,SMEM}`, `SQ_IFETCH`, `SQ_INST_LEVEL_{VMEM,LDS,SMEM}` on controlled kernels | **no counter separates them (still open as a counter).** Run b: a *proxy* works for serial single-wave chains — `SQ_INST_LEVEL_<kind>_ACCUM` ÷ a per-kind coefficient reproduces the split within 1–2 points and sums to `SQ_WAIT_ANY`×4 within 0.4 %, but over-counts by 24 % when two kinds are in flight together and is not valid with several instructions in flight per wave. **Per-wait attribution is available outside PMC:** stochastic PC sampling and ATT both reproduce the known split (table below) |
| Semantics of `SQ_WAIT_INST_LDS` (collected in pass `pipe-lds`) on gfx950 | mi350 wiki pages; mi350 perfmon text (absent from the definition tables); 2026-11-06 `rocprofv3 -L` on the target node | **closed for rocprofv3 1.0.0 on that node:** `-L` says *"wave-cycles spent waiting for LDS instruction **issue**. In units of 4 cycles. (per-simd, nondeterministic)"*; measured 0 on an LDS data-wait chase and 57–77 % of wave-cycles on LDS-bandwidth / bank-conflict kernels ⇒ an LDS **contention (issue)** signal, not waiting for LDS data. Re-check on other toolchains |
| Calibrated "high/low" bands for any wait share | stage-0 verdicts on the pipeline-stalls page | partly: the controlled-kernel shares in the section below are reference points (one kernel each), not bands |
| Bytes in flight per CU (Little's-law input) | mi350 PMC pages | none bound; `SQ_INST_LEVEL_VMEM` counts instructions not bytes. Measured by the protocol instead: ≥ 90 % of achievable HBM read from 8–16 KiB/CU issued (2–4 MiB/device), see [reference rates](mi350-reference-rates.md) |

## Controlled-kernel observations (2026-11-06, mi355-gpu-53)

**Scope.** One MI355X (`gfx950`, HIP device at PCI `0000:15:00.0`) on node `mi355-gpu-53`, module
`rocm/7.0.2`, **rocprofv3 1.0.0**, clocks not controlled (≈2.4 GHz measured), one rocprofv3 session per
pass, values summed over all XCC/SE instances, second dispatch of each kernel. Kernels: own HIP
microbenchmark `rr_ctr` (inline asm fixes the opcode stream; ISA checked). Raw CSVs, the
kernel × counter matrix and the run log are outside Git in the workspace `_perf_ref/mi355/20261106/`
(`raw/prof/`, `raw/ctr_matrix.txt`, `RUNLOG.md`, sha256 in `MANIFEST.sha256`). These are
observations on one toolchain, not a binding verification for others.

| Kernel (known behaviour) | `SQ_WAIT_ANY` | `SQ_WAIT_INST_ANY` | `SQ_WAIT_INST_LDS` | Other |
|---|---:|---:|---:|---|
| 256 × 1 wave, dependent `v_fma_f32` chain, no memory | 16 % | 12 % | 0 | `SQ_ACTIVE_INST_VALU` = `SQ_INSTS_VALU` (one quad-cycle per instruction), 0.70 of `SQ_WAVE_CYCLES` |
| 256 × 1 wave, `ds_read_b32` chase + `s_waitcnt lgkmcnt(0)` | 92 % | ≈0 | 0 | `SQ_INSTS_LDS` = 256 × 20 016 exactly |
| 256 × 1 wave, `s_load_dwordx2` chase + `s_waitcnt lgkmcnt(0)` | 91 % | 0 | 0 | `SQ_INSTS_SMEM` = 256 × 20 001; level ÷ count = 68.2 (the `-L` text says loads count ×2 → 34.1 vs 48.1 cycles/hop) |
| 256 × 1 wave, `global_load_dwordx2` chase + `s_waitcnt vmcnt(0)`, 8 KiB (L1 hits) | 91 % | 5.8 % | 0 | `TCP_PENDING_STALL_CYCLES` 1.2e7, `TD_TC_STALL` 4.2e7 |
| same, 1 MiB chain (each line first-touched in the dispatch; ran at ≈860 cycles/hop, i.e. beyond-L2) | 99 % | 0.9 % | 0 | `TCP_PENDING_STALL_CYCLES` 7.5e8, `TD_TC_STALL` 7.7e8; TA/TCR/UTCL1/TCC-credit stalls 0 |
| 256 × 16 waves, `s_barrier` loop only | 50 % | 30 % | 0 | `s_barrier` is not in `SQ_INSTS_SALU`/`_BRANCH`; it appears in `SQ_ACTIVE_INST_MISC` (8.2e7 ≈ 4096 waves × 20 000) |
| 256 × 16 waves, conflict-free `ds_read_b128` stream | 31 % | 57 % | 57 % | `SQ_LDS_CMD_FIFO_FULL` 1.6e8, `SQ_LDS_BANK_CONFLICT` 0 |
| 256 × 16 waves, `ds_read_b32`, 64 lanes on one bank | 22 % | 77 % | 77 % | `SQ_LDS_BANK_CONFLICT` = 0.97 × `SQ_LDS_IDX_ACTIVE`, CMD FIFO full 4.6e8 |
| 2048 × 4 waves, 16 B-per-lane read stream over 1 GiB (bandwidth-bound) | 45 % | 54 % | 0 | `TA_ADDR_STALLED_BY_TC` 5.7e7, `TCP_TCR_TCP_STALL` 1.9e7, `TCP_UTCL1_STALL_INFLIGHT_MAX` 6.4e7, `TCC_EA0_RDREQ_DRAM_CREDIT_STALL` 9.4e6 (all 0 on the chases); `SQ_VMEM_TA_*_FIFO_FULL` 0 |

Percentages are of `SQ_WAVE_CYCLES` from the same pass (`SQ_WAIT_INST_LDS` from its own pass).
Units checked: `SQ_WAVE_CYCLES` and `SQ_WAIT_*` are quad-cycles (the LDS-chase kernel's
`SQ_WAVE_CYCLES` × 4 ÷ 256 waves ≈ its duration × 2.4 GHz); `SQ_BUSY_CYCLES` ÷ 32 SE and
`GRBM_GUI_ACTIVE` ÷ 8 XCC are cycles. Collection limit seen: three TA counters in one pass were
rejected (`error code 38: Request exceeds the capabilities of the hardware to collect`, after which
rocprofv3 hung in its signal handler until killed); 2 TA + 1 TD, 3 TCP, 4 TCC and 8 SQ counters
per pass were accepted.

Reading for the rule above: on this toolchain, data waits of every kind (vmcnt, lgkmcnt-LDS,
lgkmcnt-SMEM) are in `SQ_WAIT_ANY`; issue blocking (LDS pipe full, bank conflicts, memory pipe
back-pressure, barrier) is in `SQ_WAIT_INST_ANY`, with the LDS part in `SQ_WAIT_INST_LDS`.
`TCP_PENDING_STALL_CYCLES` / `TD_TC_STALL` belong on the waiting side; `TA_ADDR_STALLED_BY_TC`,
`TCP_TCR_TCP_STALL`, `TCP_UTCL1_STALL_INFLIGHT_MAX` and `TCC_EA0_RDREQ_DRAM_CREDIT_STALL` on the
contention side. The method itself (concurrency A/B) is still not validated.

## Separating vmcnt from lgkmcnt waits (2026-11-06, run b)

**Scope.** Same node, device (PCI `0000:15:00.0`), module `rocm/7.0.2` and rocprofv3 1.0.0 as above;
2026-11-06 04:29–04:32 UTC; one rocprofv3 session per pass, all 8 GPUs idle at every gate, clocks not
controlled; shared node (other sessions' Slurm steps present, one of them running thread trace without the
advisory lock — never concurrently with these passes as far as the gate could see). Kernels: own `rr2ctr`
(256 workgroups × 1 wave, one wave per CU by 96 KiB LDS; inline asm; 20 000 hops, ATT 2 000; second
dispatch analysed). Ground truth = in-kernel `s_memtime` cycles per hop of the pure chases: VM
(`global_load_dwordx2` chase, 256 KiB chain) **250.7**, LDS (`ds_read_b32`) **56.0**, SMEM
(`s_load_dwordx2`) **49.6**; the serial mixes take 307.9 (VM + LDS) and 300.5 (VM + SMEM) cycles per pair
= the sums, so their wait split is 81.7 : 18.3 and 83.5 : 16.5. Evidence (CSVs, ATT JSON, summaries,
`RUNLOG.md`, `MANIFEST.sha256`): workspace `_perf_ref/mi355/20261106b/` (not in Git).

| Kernel | `SQ_WAIT_ANY` % of `SQ_WAVE_CYCLES` | `LEVEL_VMEM` ÷ 4·`WAIT_ANY` | `LEVEL_LDS` ÷ 4·`WAIT_ANY` | `LEVEL_SMEM` ÷ 4·`WAIT_ANY` | PC sampling: share of samples on `s_waitcnt vmcnt(0)` / `lgkmcnt(0)` with reason `WAITCNT` (2 dispatches) | ATT: stall cycles on the vmcnt / lgkmcnt waits (one wave, ISA order) |
|---|---:|---:|---:|---:|---|---|
| VM chase | 94.0 | 0.951 | 0.000 | 0.001 | 93.2 / 0 %, 91.1 / 0 % | 190 / 0 per hop |
| LDS chase | 87.8 | 0.012 | 0.780 | 0.002 | 0 / 81.0 %, 0 / 80.9 % | 0 / 45 per hop |
| SMEM chase | 85.9 | 0.001 | 0.000 | 1.578 | 0 / 76.7 %, 0 / 74.1 % | 0 / 41 per hop |
| VM + LDS serial | 92.9 | 0.781 | 0.138 | 0.000 | 71.2 / 15.4 %, 70.1 / 16.5 % → **82 : 18** | 188 / 44 → **81 : 19** |
| VM + SMEM serial | 92.7 | 0.802 | 0.000 | 0.241 | 71.9 / 15.3 %, 72.5 / 15.4 % → **82.5 : 17.5** | 192 / 40 → **83 : 17** |
| VM ‖ LDS overlapped (both issued, `lgkmcnt(0)` then `vmcnt(0)`) | 92.4 | 0.967 | 0.171 | 0.000 | 68.0 / 21.0 %, 65.5 / 21.4 % → 76 : 24 | 139 / 48 → 74 : 26 |
| dependent `v_fma_f32` only | 32.9 | ≈0 | 0 | 0.016 | no `WAITCNT` samples (issued / no-instruction / `ARBITER_WIN_EX_STALL`) | — |

Readings, all for rocprofv3 1.0.0 on this node:

- **Units.** `SQ_INST_LEVEL_<kind>_ACCUM` accumulates **cycles** × in-flight instructions (VM chase:
  1.146e9 ÷ 5.12e6 instructions = 224 cycles ≈ the 250.7-cycle hop), `SQ_WAIT_ANY` is in quad-cycles (×4
  ≈ the kernel's wave-cycles); `SQ_INST_LEVEL_SMEM` counts a load twice (the `-L` text says ×2), hence 1.578.
- **Counter proxy.** With per-kind coefficients from the pure chases (VM 0.951, LDS 0.780, SMEM 1.578),
  `LEVEL_VMEM/0.951 + LEVEL_LDS/0.780 + LEVEL_SMEM/1.578` equals `4 × SQ_WAIT_ANY` within 0.1 % (VM + LDS)
  and 0.4 % (VM + SMEM) and splits it 82.3 : 17.7 and 84.7 : 15.3 (truth 81.7 : 18.3, 83.5 : 16.5). It
  **over-counts by 24 %** in the overlapped kernel (both kinds in flight during one wait) — a sum above
  `4 × SQ_WAIT_ANY` flags overlap, it does not resolve it — and is not valid when a wave keeps several
  instructions of one kind in flight (the level then counts each). Coefficients are from one-wave chases
  on this node only.
- **PC sampling** (`--pc-sampling-beta-enabled --pc-sampling-method stochastic --pc-sampling-unit cycles
  --pc-sampling-interval 262144`, 351–4174 samples per dispatch) attributes waiting directly to the
  `s_waitcnt` instruction and its counter; the split matches the ground truth within ≈1 point. Sampling
  slowed the kernels (VM chase 307–366 vs 250.7 cycles/hop): use its shares, not its durations.
- **ATT** (`--att --att-target-cu 1 --att-simd-select 0xF`, decoder from `/shared/apps/ubuntu/opt/rocm-10.1.0/lib`)
  gives every instruction of the traced wave with type (SMEM 1, SALU 2, VMEM 4, LDS 5, VALU 6, branch 7,
  `s_waitcnt`/`s_nop` 9 — numbering read off these kernels), stall and duration in cycles (wave duration
  ÷ hops = 210 cycles vs 217.9 in-kernel in that pass). The decoder's PC mapping failed for the loops, so
  each wait was assigned by its position in the known ISA; with that, the split matches as well.
- Other counters on the same kernels: `SQ_ACTIVE_INST_VMEM` stayed 0 for `global_load_*` (count FLAT-encoded
  global loads elsewhere — `SQ_ACTIVE_INST_FLAT` was not collected); `SQ_INST_CYCLES_VMEM_RD` and
  `SQ_INST_CYCLES_SMEM` equal the instruction counts (one quad-cycle per instruction). None of them
  carries wait time.

**Verdict.** On gfx950 with rocprofv3 1.0.0 there is still **no PMC counter that splits vmcnt waits from
lgkmcnt waits**; use stochastic PC sampling (or ATT) when the split matters. The level-counter proxy is a
cross-check for serial, single-in-flight code only.