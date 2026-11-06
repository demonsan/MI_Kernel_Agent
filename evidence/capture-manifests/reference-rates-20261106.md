# Reference-rate microbenchmark runs — MI450 (gfx1250) and MI355 (gfx950), 2026-11-06

Bulk artifacts are **not** committed; this manifest is the record that points at them. They back the
measured (`M`) rows of `skills/kernel-wiki/wiki/mi400/mi400-reference-rates.md` and
`skills/kernel-wiki/wiki/mi350/mi350-reference-rates.md` (and the rows of the method pages that cite them).

Authorisation: the human (blyu) approved, in chat on 2026-11-06, ubench-based MI450 tests on `d01-3`
**without any profiler**, and MI355 tests on one idle GPU of `mi355-gpu-53` (Slurm JobID 9381) with
rocprofiler allowed. Runs were executed by delegated agents under that scope.

## Artifacts

| run | contents | files / size | MANIFEST sha256 (file list with per-file hashes) | pack |
|---|---|---|---|---|
| MI450 run a | raw outputs, run contexts, summaries, binaries' hashes | 275 files, 3.0 MiB | `f603930fe3df45e054463178754d51d54d0ed9393c844e1a7ab030527924a763` (`MANIFEST.sha256`, 30,849 B) | `ref_rates_20261106.tgz` `ae32a5a4ec7ec636aa138e26acfd7d0245e954690bf080f1b1c99a6f1d9be112` (314,529 B) |
| MI450 run b (HBM verification + per-WG/LDS/issue/clock rows) | raw outputs, RUNLOG, summaries | 189 files, 7.8 MiB | `7bb85efe3312249cf90676f9286a6086cb2dd59dfc436c35f01c704b7f6db27e` (20,177 B) | `ref_rates_20261106b.tgz` `7333fc1ee9910ce7f4d99f45170a9eb5c6d7eccc09a59355810ef590f5c34fdf` (743,248 B) |
| MI450 run c (LDS segment geometry/conflicts; TDM `tensor_load_to_lds` and async global→LDS vs `ds_load`/`ds_store` contention; no profiler) | raw outputs, RUNLOG, summaries, sources, binaries + `.s`/`.dis` | 130 files in the manifest (131 incl. it), 3.9 MiB | `fa5559de440f341bfc876328a7f38493df4dda8163666dc8df465c42247e366e` (`MANIFEST.sha256`, 12,563 B) | `ref_rates_20261106c.tgz` `71d92ca79d81826bb57c1b696161610841edff7083f488657ea10e447abd922d` (453,735 B) |
| MI450 run d (the two LDS pipes vs 64 KB segments: SIMD-pinned `ds_*` bandwidth, bank conflicts per pipe, pipe imbalance, pinned TDM / async producers vs pinned workers, producer placement; TDM codegen A/B; no profiler) | raw outputs, RUNLOG, summaries, sources + generators, binaries (v1, v2, codegen variant, run-c control copy) + `.s`/`.dis`/opcounts | 140 files in the manifest (141 incl. it), 8.2 MiB | `2aa135d792624259f4b90c727c49978419257804211ba2d5cc2edad9739a5048` (`MANIFEST.sha256`, 14,192 B) | `ref_rates_20261106d.tgz` `763234838b32cf6831d415843e70f26bde7967dc47deffa887e37cde43b23376` (922,527 B) |
| MI355 run a | raw outputs, RUNLOG, binaries, ISA, counters | 240 files, 4.7 MiB | `fb7f2963f1cdfc2864799f245e279435fac4d40a61b3b26431c0384b260199be` (23,939 B) | — |
| MI355 run b (issue rates, per-CU bandwidth, PC-sampling/ATT experiments) | raw outputs, RUNLOG, binaries, ISA | 228 files, 12.2 MiB | `f951cd4d0d9f5e4b830966d5e6bbc39c756ed9b3b2767c774b2e6d93ab0a8e23` (24,362 B) | — |

Benchmark sources (hashes in `SHA256SUMS`): `_perf_ref/mi450/src/` and `_perf_ref/mi355/src/`.
Upstream suite used as a base: `fw-bringup/ubench` (workspace checkout, not vendored here).

## Locations and retention

| field | value |
|---|---|
| location (canonical, private) | `C:\Users\blyu\Documents\Workspace\_perf_ref\{mi450,mi355}\{20261106,20261106b}\` and `_perf_ref\mi450\20261106c\`, `_perf_ref\mi450\20261106d\` on the lead workstation (outside this repository) |
| location (MI450 node, transient) | `/home/blyu/ref_rates_20261106/`, `/home/blyu/ref_rates_20261106b/`, `/home/blyu/ref_rates_20261106c/` and `/home/blyu/ref_rates_20261106d/` (+ `ref_rates_20261106c.tgz`, `ref_rates_20261106d.tgz`) on `heliosr-1b114-d01-3` (shared host; home disk 88 % used) |
| location (MI355 node, transient) | `/shared/amdgpu/home/blyu_qle/ref_rates_20261106*/` (shared NFS, allocation 9381) |
| retention | keep the workstation copy while any wiki row cites these runs; remote copies are caches and may be deleted |
| backup owner | Lead (blyu); private project storage |

## Scope that every cited number inherits

- MI450: one gfx1250 agent, **B0** (kfd capability bits and ASIC revision 1), ROCm 10.2.0 (`/opt/rocm` → `rocm-rc8`), host build with `hipcc --offload-arch=gfx1250`; no profiler; shared host with 7–10 other tenants' containers; `gpu-lock` is advisory. Clock figures are derived read-only from in-kernel counters; nothing touched clocks, power or registers.
- MI355: one idle gfx950 device (PCI `0000:15:00.0`, HIP index 3, rocm-smi GPU[1]) of `mi355-gpu-53`, ROCm module `rocm/7.0.2`, rocprofv3 1.0.0; no node-wide lock exists, an advisory flock plus an all-GPU idle check gated every run; another session's rocprofv3 `--att` step ran on the node without that lock.
- Values are medians over 5–7 repeats with min/max in the wiki; data-content dependence was found on MI450 (zero-filled data reads ~3.5–4 % faster than random data), see the run-b verdict in the wiki page.

## Open items recorded with the runs

- MI450 `rr_issue` FP32 FMA issue rate (2.07 cycles in the original kernel vs 1.10 for an instruction-identical replica) is **unresolved**; by human decision (2026-11-06) the FP32 FMA rows are **not recorded in the wiki** (the raw data stay in these runs); the independent `v_exp_f32`/`v_sqrt_f32` rows from the same executable carry that caveat.
- MI450 run c (08:03–08:12 UTC, 9 locked runs, 3.4 s held, 0 s waited): TDM D# built from SPG Tables 79/80 = installed `ck_tile/core/arch/amd_tdm_descriptor.hpp`; one benchmark config (ring 2 < depth 3, 256 WGPs) failed its own word-by-word check twice (in-flight same-slot TDM ops not ordered), diagnosed with ring ≥ depth (0 bad words); not a hang, rates of that config unused. Still open from run c: `lds_segment_conflict` counter values (no profiler), segment mapping of allocations not starting at a 64 KB boundary, HBM-sourced TDM, TDM store/padding/iterate/gather/cluster modes, the mixed read+write same-segment model.
- MI450 run d (12:29–12:46 UTC, 7 locked runs, 8.5 s held, 476.8 s waited — max 385.7 s behind another tenant's job; no hang, 0 bad words in every TDM/async row): waves pinned by `HW_ID1[9:8]` (8/SIMD verified every rep). Result: LDS pipe = SIMD-id parity ({0,2} | {1,3}); per-pipe caps independent of segments; WGP 2× needs both pipes on different segments; TDM/async cost lands on the producer's pipe. Two artefacts found and handled: v1 `ghz_med` included idle waves (column unused, v2 fixed); TDM per-stream rate depends on issue-loop codegen (41.9 vs 61.1 B/clk, 8 KB) — run-c TDM per-stream rates are codegen-specific. Still open from run d: physical pipe numbering (TXA0/ROW0 = even or odd; needs counters), mechanism of the codegen effect, the −35% TDM loss with half-loaded readers on both pipes in one segment, credit vs queueing for the async one-pipe deficit.
- Not measured and still `unknown` in the wiki: HBM bytes seen by the controller (needs counters), per-WGP write bandwidth, LDS atomics/b96/transpose loads, A0 values (MI450), F64 transcendentals, cross-pipe co-issue, branch costs, clock-controlled values.
