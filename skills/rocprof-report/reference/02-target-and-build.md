# Profile target and build provenance

A profile is only as good as the answer to "which code, compiled how, ran
here?". This page covers choosing what to run under rocprofv3, recording the
build, finding the kernel's name and getting its ISA.

---

## Two kinds of target

| | A. Real code + small driver | B. Standalone HIP harness |
|---|---|---|
| What | the library/binary under test, unchanged, called from a few-line driver (or the existing benchmark binary) | a small `.cpp`/`.hip` with the kernel, explicit instantiations and a minimal `main()` |
| Use when | the kernel's behaviour depends on its real dispatch path, launch parameters or preceding kernels; the code is a Triton/CK/aiter build you should not re-host | you iterate on the kernel source, need exact control of inputs, or the real binary does minutes of setup per run |
| Risk | the profiled path differs from the one you think (fallback, other tile) | the harness differs from production (flags, launch bounds, data) |
| Must prove | engagement: your symbol appears in the T0 kernel trace ([engagement_verification](../../mi355-profiling/references/engagement_verification.md)) | same source/flags/target as production, or the difference stated in `REPORT.md` |

Whichever you choose, the source you ran goes into `$PROFILE_RUN_DIR/harness/`
(or, for real code, a pointer plus revision and hash).

### Driver for real code

Warm the call once (JIT, autotune, allocations), then make the dispatch you want
to profile, then exit. Keep the input generator deterministic (fixed seed) and
shaped like a real workload bucket.

### Harness contents

1. The kernel source, verbatim, plus the headers it needs.
2. **Explicit template instantiations** for every variant you will profile.
   In this repository's gfx950 builds a templated kernel without an explicit
   device-side instantiation failed at run time with "Cannot find Symbol"
   ([C0-env](../../../evidence/runs/stage1-mxfp8-tech-ab-20260929/checkpoints/C0-env.md)).
3. Input construction for one workload bucket (random-but-valid, or loaded real data
   when the kernel has data-dependent branches).
4. `main()`: parse shape args, allocate, launch warm-up dispatches, launch the
   profiled dispatch(es), synchronize, exit 0.

Leave out: correctness checking (a separate, independent gate in this repo),
framework imports, and timing loops intended as measurements — profiled timing is
not a measurement anyway.

**Profile the binary itself, not a shell loop around it.** A rocprofv3 session
wrapping a bash loop of launches never exited in this repo's bring-up and the
container had to be killed ([C0-env](../../../evidence/runs/stage1-mxfp8-tech-ab-20260929/checkpoints/C0-env.md)).
Multi-process workloads have a separate hazard on MI450 (replay deadlock in
`waitpid()`; [mi450-pmc-collect](../../mi450-pmc-collect/SKILL.md)).

---

## Build record

Record into `harness/build.sh` + `harness/BUILD.md`:

| Field | Example (from a recorded gfx950 build in this repo) |
|---|---|
| compiler + version, container image digest | HIP 7.2.x, `rocm/atom-dev@sha256:…` |
| full command and flags | `hipcc -x hip k.cpp --offload-arch=gfx950 -std=c++17 -O3 -save-temps -o k` |
| target | `--offload-arch=gfx950`; gfx1250: `gfx1250` (B0) or `gfx1250-strict` (A0) |
| source/header SHA-256 | every file compiled |
| binary / `.so` / code-object SHA-256 | the exact file rocprofv3 ran |
| kernel symbol(s) | mangled and demangled |
| emitted `.s` path + hash | see ISA below |

Examples: [M08 BUILD.md](../../../evidence/runs/stage1-mxfp8-tech-ab-20260929/corpus/M08/iterations/m08ub/src/BUILD.md),
[C01 demo_implementation](../../../evidence/runs/stage1-mxfp8-tech-ab-20260929/corpus/C01/demo_implementation.md).
gfx1250 target names and stepping detection: [mi450 data collection_notes](../../kernel-wiki/data/mi450_bottleneck_pmc.json),
[asm-diagnostics](../../../agent/method/asm-diagnostics.md) (a document naming
`gfx1250-strict` does not prove the installed compiler accepts it).

Any rebuild is a new identity: earlier PMC, ATT and timing bindings do not carry
over ([asm-diagnostics](../../../agent/method/asm-diagnostics.md)).

---

## Kernel names

The kernel trace's `Kernel_Name` column holds the **mangled** symbol for HIP
kernels, e.g. `_Z8s1_c01_kILi0EEvPKDB8_S2_PKhS4_Pfiiiiiiiii` in this repo's
captures. Ways to get the name:

1. **Run T0 once** (`rocprofv3 --kernel-trace --stats -- ./app`) and read the
   `Kernel_Name` column — the most direct ([engagement_verification](../../mi355-profiling/references/engagement_verification.md)).
2. **From the code object**: `llvm-readelf -sW <code-object>`
   ([mi450-att-collect](../../mi450-att-collect/SKILL.md)).
3. **Demangle** with `llvm-cxxfilt` or `c++filt`; the helpers do this when either
   is on `PATH` and match `--kernel` against both forms ([rocprof_io.py](../helpers/rocprof_io.py)).

For rocprofv3's own filter (`--kernel-include-regex`, [03](03-collection.md#kernel-filtering)),
pick a regex fragment unique to your symbol — for templated kernels the mangled
template arguments (`ILi0EE`) distinguish instances. Whether rocprofv3 matches the
mangled or demangled name is **unverified here**: test the regex on a T0 run first
and confirm the filtered capture contains exactly the dispatches you expect.

---

## Getting the ISA

What the compiler emitted decides what PMC and ATT can mean; this repo requires
the emitted ISA and code-object identity before measurement
([asm-diagnostics](../../../agent/method/asm-diagnostics.md)).

| Method | Locally confirmed in | Caveat |
|---|---|---|
| `hipcc … -save-temps` → `<name>-hip-amdgcn-amd-amdhsa-gfx950.s` | [M08 BUILD.md](../../../evidence/runs/stage1-mxfp8-tech-ab-20260929/corpus/M08/iterations/m08ub/src/BUILD.md), [C0-env](../../../evidence/runs/stage1-mxfp8-tech-ab-20260929/checkpoints/C0-env.md) | copy that exact file; a `*gfx950*.s` glob picked a stale/host file, and a shared temps directory let one arm's build overwrite the other's `.s` ([provenance](../../../evidence/runs/stage1-mxfp8-tech-ab-20260929/corpus/provenance.md)). Use one temps dir per build. |
| Disassemble the shipped code object: `llvm-objcopy -O binary --only-section=.hip_fatbin lib.so fb.bin`, `clang-offload-bundler -unbundle -type=o -targets=hip-amdgcn-amd-amdhsa--gfx950 -input=fb.bin -output=co.out`, then `llvm-objdump -d` on `co.out` | [verify_report_l150c](../../../evidence/runs/stage1-mxfp8-tech-ab-20260929/corpus/shared/verify_report_l150c_so_level.md) | `llvm-objdump` was under `/opt/rocm-<ver>/llvm/bin/`, not on `PATH`; run on the host `.so` it disassembled x86 code and produced nonsense — unbundle first |
| gfx1250: `llvm-objdump -d --mcpu=gfx1250-strict <code-object>` then `check_gfx1250_errata.py` | [mi450-isa-a0-errata](../../kernel-wiki/wiki/mi400/mi450-isa-a0-errata.md) | keep encodings; the errata scanner reads them |
| ATT code-object dumps (`<pid>_gfx1250_code_object_id_*.out`) | [mi450-att-collect](../../mi450-att-collect/SKILL.md) | the code object that actually ran |
| `roc-obj` | — | **unverified here**; not used in any local source |

Hash the `.s` / disassembly with the binary. The ISA ties PMC to mechanisms: an
MFMA count, `s_waitcnt` placement, spills (`Scratch_Size` > 0 in the trace) and
LDS instruction forms are what the diagnosis will point at.

---

## One dispatch path per run

Host-side dispatch may choose a different kernel, tile or grid by shape. Profile
each **active** path under its own tag; never let two paths share one capture's
statistics. The helper reports `geometry varies across dispatches (N variants)`
when one kernel name launched with different geometry — split those
([analyze_run.py](../helpers/analyze_run.py)).

## Representative dispatches

- **Warm-up before the profiled dispatches.** Cold runs measure clock ramp and
  cache fill ([benchmarking_methodology](../../mi355-profiling/references/benchmarking_methodology.md)).
  On MI450, `--kernel-iteration-range` (runbook `-n`) counts dispatches *matching
  the regex, warm-up included*, `1` being the first — choose a later index for
  steady state ([mi450-att-collect](../../mi450-att-collect/SKILL.md)).
- **Enough dispatches per pass** to see dispersion: the helpers report median,
  min, max and CV per metric per pass. Kernels shorter than ~1 ms can give
  inaccurate occupancy; repeat the dispatch or check with ATT
  ([mi350 collection_notes](../../kernel-wiki/data/mi350_bottleneck_pmc.json)).
- **Filter to the kernel** so other kernels do not dilute the capture or
  lengthen replay ([03](03-collection.md#kernel-filtering)).
- **Same binary** that the timing protocol measures; if it differs, say so.

## Sanity run without the profiler

Before adding rocprofv3, run the target once plainly and confirm it launches,
completes and selects the intended path. Profiler failures are much harder to
read than a plain HIP error.
