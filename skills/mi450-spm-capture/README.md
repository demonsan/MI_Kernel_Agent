# mi450-spm-capture

Portable **SPM (streaming performance monitor) capture** for AMD **MI450 / gfx1250**, packaged as a
skill and self-contained: a vendored profiler runtime, the counter lists, the VMP gate, the sweeps,
and the offline derived-metric/plot tooling all live in this directory.

## Layout

```
mi450-spm-capture/
├── SKILL.md                        agent instructions (frontmatter + workflow)
├── counters/
│   ├── spm_supported_208.txt            SPM-collectable counters, gfx1250 (develop build)
│   ├── spm_supported_162_no_aigc.txt    same minus GL2C/GL2A (conservative preset)
│   ├── raw_catalogue_290.txt            every raw PMC the toolchain knows (PMC path)
│   ├── rocprofv3_L_gfx1250.txt          `rocprofv3 -L` dump the lists were built from
│   ├── derived_gfx1250.yaml             3,464 derived-metric expressions (all latencies)
│   └── config_gfx1250.yaml              canonical counter DB (gfx1250, 5768 definitions)
├── scripts/
│   ├── env.sh              portable env detection (ROCm tree, runtime, GPU identity)
│   ├── deps_check.sh       dependency audit (proves aqlprofile is static, finds missing ROCm libs)
│   ├── install.sh          deploy payload + unpack runtime + compile sanity workload
│   ├── build_runtime.sh    build rocprofiler-sdk from rocm-systems@develop (verified recipe)
│   ├── vmp_setup.sh        check/arm VMP on every XCD (host, sudo, shared GPU state)
│   ├── gate_check.sh       Gate G0: identity, runtime, VMP 8/8, SPM non-zero sanity
│   ├── spm_collect.py      SPM sweep, one counter per pass, resumable, zero-state abort
│   ├── pmc_collect.py      exact per-dispatch PMC (works when SPM is unavailable)
│   ├── spm_derive.py       offline derived metrics (latency = LEVEL/REQ, rates, bytes)
│   ├── spm_plot.py         interval line charts
│   ├── spm_repeat_check.py OPTIONAL diagnostic: counter reproducibility classes
│   ├── aql_identity_check.py  verify the CP-side AQL packet input matches across replays
│   ├── spm_instance_filter.py offline per-instance / per-SIMD series from an SPM DB
│   ├── spm_align.py        align SPM passes on an activity envelope (GRBM is PMC-only)
│   ├── att_first.sh        capture ATT trace first (delegates to mi450-att-collect)
│   ├── sanity_app.cpp      minimal streaming workload for the gate
│   └── vendor/spm_runtime.tar.gz   vendored rocprofiler-sdk develop build (see evidence manifest)
├── runtime/                populated by install.sh from the vendor tarball; a full install prefix:
│                           bin/ lib/ libexec/ share/ include/ (counter database lives in share/)
└── docs/
    ├── PROTOCOL.md         measurement protocol and scope rules
    ├── DETERMINISM.md      AQL-packet identity, ATT-first workflow, what is not required
    ├── PITFALLS.md         every failure mode hit in practice, with the fix
    └── RECOVERY.md         SPM zero-state / wedged-GPU recovery
```

## Why a vendored runtime

On ROCm 10.1/10.2 release binaries, `rocprofv3` reports **0 SPM counters** for gfx1250. A build from
`ROCm/rocm-systems@develop` with `-DROCPROFILER_BUILD_AQLPROFILE=ON` (vendored aqlprofile that knows
`MI450_GPU_ID`) exposes **208**. `scripts/vendor/spm_runtime.tar.gz` is that build:

| provenance | value |
|---|---|
| source | `ROCm/rocm-systems` branch `develop`, commit `1a56f98199aea6f82418c4ab28bf89fa1705434e` |
| configure | `-DCMAKE_BUILD_TYPE=Release -DROCPROFILER_BUILD_AQLPROFILE=ON -DROCPROFILER_BUILD_TESTS=OFF` |
| contents | full install prefix: `bin/ lib/ libexec/ share/ include/` (1,119 files) |
| sha256 | `49e125d5856f3d623f8cd7c4fb2e38f2a7b1828ec723cae86f7d582373f57d52` |
| rebuild | `bash scripts/build_runtime.sh --target <dir>`, or `install.sh --runtime-from <existing install>` |

The authoring repository keeps the full artifact record under `evidence/capture-manifests/`.

## Why VMP matters

If the VMP registers are not armed, the whole `TX_*` family (and much of GL2/TX) silently reads 0 while
`rocprofv3` still exits 0. `gate_check.sh` refuses to proceed unless `vmp_setup.sh --check` reports
**8/8 armed** (checked on the host — inside a container attest with `SPD_VMP_STATE=armed`) and a
one-counter SPM pass produces non-zero samples.

## Quick start

```bash
# where the profiler will run (host or ROCm container)
# (invoke with `bash`: exec bits are not preserved when the skill is copied through archives)
bash scripts/install.sh --target "$HOME/spm-skill"     # unpacks the vendored runtime
source "$HOME/spm-skill/scripts/env.sh"

# host: verify VMP once (needs sudo + umr)
sudo "$HOME/spm-skill/scripts/vmp_setup.sh" --check     # expect "check: 8/8 armed"

# container: attest and run the gate
SPD_VMP_STATE=armed "$HOME/spm-skill/scripts/gate_check.sh"

"$HOME/spm-skill/scripts/spm_collect.py" --app "./my_app --iters 1" \
        --counters safe --workdir "$SPD_WORK"
"$HOME/spm-skill/scripts/spm_derive.py" --dir "$SPD_WORK" \
        --metric GL2C_EARdLatency --interval 300 --accumulate-interval --unit ns --out lat.csv
"$HOME/spm-skill/scripts/spm_plot.py" --csv lat.csv --out lat.png
```

Serialise every GPU-touching step with the **gpu-lock** skill on shared hosts.

