# Vendored runtime — `skills/mi450-spm-capture/scripts/vendor/spm_runtime.tar.gz`

Bulk artifact is **not** committed; this manifest is the record that points at it.

| field | value |
|---|---|
| artifact | `spm_runtime.tar.gz` (rocprofiler-sdk install tree: `bin/`, `lib/`, `share/`) |
| sha256 | `49E125D5856F3D623F8CD7C4FB2E38F2A7B1828EC723CAE86F7D582373F57D52` (revision 2) |
| size | 18,881,928 bytes (18.0 MiB) — revision 2, full install prefix |
| location (canonical) | `skills/mi450-spm-capture/scripts/vendor/spm_runtime.tar.gz` (private repo working tree) |
| location (node, transient) | `/tmp/spmbuild/install` on `heliosr-1b114-d01-3` — **wiped by reboot**, treat as cache |
| retention | keep in the repo while the skill ships this build; rebuild instead of extending |
| backup owner | Lead (blyu) + private project storage |

## Provenance

| field | value |
|---|---|
| source | `https://github.com/ROCm/rocm-systems` branch `develop` |
| commit | `1a56f98199aea6f82418c4ab28bf89fa1705434e` |
| project version | 1.5.0 |
| build type | Release, Ninja |
| configure flags | `-DCMAKE_BUILD_TYPE=Release -DROCPROFILER_BUILD_AQLPROFILE=ON -DROCPROFILER_BUILD_TESTS=OFF -DROCPROFILER_BUILD_SAMPLES=OFF -DROCPROFILER_BUILD_BENCHMARK=OFF` |
| `CMAKE_PREFIX_PATH` | `<rocm-image>/_rocm_sdk_devel;/opt/rocm` (ROCm 10.1/10.2 userspace) |
| base environment | `rocm/fw-bringup-mlperf:gfx1250-atom-20261016` container, host ROCm 10.2.0 |
| sparse checkout | `projects/rocprofiler-sdk projects/aqlprofile projects/rocprofiler-register shared` |
| built on | `heliosr-1b114-d01-3`, 2026-10-29 |
| libs | `librocprofiler-sdk.so.1.5.0` (16 MB), `-rocpd`, `-attach`, `-rocattach`, `-roctx` |

## Why this build is required

The release profiler on gfx1250 reports **0 SPM counters** (`rocprofv3 --list-avail --spm` →
"No spm counters supported"), while this develop build reports **208**. The difference is
`-DROCPROFILER_BUILD_AQLPROFILE=ON` + the vendored aqlprofile, which knows `MI450_GPU_ID`.

## Rebuild

```bash
skills/mi450-spm-capture/scripts/build_runtime.sh --target <dir>
# or from an existing checkout:  scripts/install.sh --runtime-from <existing install>
```

Rebuilding produces a functionally equivalent tree but **not necessarily a byte-identical tarball**
(build paths/timestamps differ). Record the new sha256 here if the vendored artifact is replaced.

## Verification performed with this artifact

* `rocprofv3 --version` → 1.5.0, git_revision `1a56f98…`
* `rocprofv3-avail list --spm` → 208 counters for gfx1250
* end-to-end skill validation on d01-3: Gate-G0 rc=3 (correct zero-state detection at the time),
  PMC path 4/4 non-zero, offline `GL2C_EARdLatency` derivation, interval plot


## Dependency / aqlprofile audit (2026-10-30, d01-3)

**No external aqlprofile is required — it is statically linked into the vendored SDK library.**

Evidence:

| check | result |
|---|---|
| `readelf -d lib/librocprofiler-sdk.so.1.5.0` `NEEDED` | `libamd_comgr.so.3, libdw.so.1, libdrm.so.2, libdrm_amdgpu.so.1, libstdc++, libm, libgcc_s, libc, ld-linux` — **no aqlprofile entry** |
| `nm -DC lib/librocprofiler-sdk.so.1.5.0` | defines **26** `aqlprofile_*` symbols (`aqlprofile_att_*`, …) |
| `strings` for `aqlprofile*.so` | none |
| `LD_DEBUG=files rocprofv3-avail list --spm` | 69 libraries opened, **0** aqlprofile loads |
| isolated run with `/opt/rocm/lib` removed from `LD_LIBRARY_PATH` | `rocprofv3 --version` OK, **208** SPM counters listed, SPM run rc=0 |

Therefore the vendored tarball is complete for the profiler itself; a system
`libhsa-amd-aqlprofile64.so` must **not** be injected (the release copy does not know gfx1250).

### What the target machine must still provide (ROCm userspace)

| library | provided by | needed by |
|---|---|---|
| `libamd_comgr.so.3` | ROCm comgr | `librocprofiler-sdk.so` |
| `libhsa-runtime64.so.1` | ROCm HSA runtime | SDK / app |
| `librocprofiler-register.so.0` | rocprofiler-register (ROCm) | roctx / kokkosp tool libs |
| `librocprof-trace-decoder.so.0.2` | ROCm (optional) | PC-sampling trace decoding |
| `libdw`, `libelf`, `libdrm`, `libdrm_amdgpu`, `libsqlite3`, `libz` | system packages | symbolisation / rocpd / device queries |

With the runtime + `_rocm_sdk_devel/lib` on `LD_LIBRARY_PATH`, `ldd` reports **no missing libraries**
on the 20261016 image and `rocprofv3-avail list --spm` lists **208** counters.
The skill ships `scripts/deps_check.sh` to re-verify this on any other machine (and `install.sh` runs it).

## Tarball revision 2 (2026-10-30) — complete install prefix

The first tarball packed only `bin lib share` and therefore **omitted `libexec/` (2 tools) and
`include/` (129 headers)**. Revision 2 packs the whole install prefix:

| field | value |
|---|---|
| sha256 | `49e125d5856f3d623f8cd7c4fb2e38f2a7b1828ec723cae86f7d582373f57d52` |
| size | 18,881,928 bytes (18.0 MiB) |
| paths | `bin/ lib/ libexec/ share/ include/` (1,119 files) |

### Everything built from source in this session (all included)

| artifact | where | notes |
|---|---|---|
| `bin/rocprofv3`, `rocprofv3-avail`, `rocprof-attach`, `rocpd`, `rocpd2csv/otf2/pftrace/summary` | `bin/` | python/C++ tools from rocprofiler-sdk 1.5.0 |
| `librocprofiler-sdk.so.1.5.0` | `lib/` | core; contains **statically linked aqlprofile** |
| `librocprofiler-sdk-rocpd.so.1.5.0`, `-attach`, `-rocattach`, `-roctx` | `lib/` | SDK components |
| `lib/rocprofiler-sdk/librocprofiler-sdk-tool.so.1.5.0`, `-tool-kokkosp`, `librocprofv3-list-avail.so` | `lib/rocprofiler-sdk/` | counter/SPM/PMC engine + `-L` listing backend |
| `lib/rocprofiler-sdk/libgotcha.so.3.0.0` | `lib/rocprofiler-sdk/` | built dependency (function interception) |
| `lib/python3.12/site-packages/{rocpd,roctx}/libpy*.so` | `lib/` | pybind11 bindings |
| `libexec/rocprofiler-sdk/rocprofv3-doctor`, `rocprofiler-sdk-launch-compiler` | `libexec/` | built tools (were missing in revision 1) |
| `share/rocprofiler-sdk/config.yaml`, `derived_counters.xml`, `basic_counters.xml`, `setup-env.sh`, `requirements.txt` | `share/` | **counter database + derived expressions** |
| `include/rocprofiler-sdk*` (129 headers) | `include/` | built headers (were missing in revision 1) |
| vendored **aqlprofile** (`build/lib/librocprofiler-sdk-aqlprofile.a`) | static, linked into `librocprofiler-sdk.so` | not installed as a separate file by design |
| built deps **OTF2**, **absl**, **fmt** | static, linked into the SDK/rocpd libs | OTF2 used by `rocpd2otf2` |

### Not built here (provided by the host ROCm userspace — detected by `deps_check.sh`)

`libamd_comgr.so.3` (comgr), `libhsa-runtime64.so.1` (HSA runtime),
`librocprofiler-register.so.0` (rocprofiler-register), `librocprof-trace-decoder.so.0.2`
(optional, PC sampling), plus system `libdw/libelf/libdrm/libdrm_amdgpu/libsqlite3/libz`.

### Relocatability

The wrappers compute `ROCM_DIR` from `realpath(__file__)`, so the tree can be installed anywhere;
the C++ side otherwise falls back to the build prefix for `config.yaml`, therefore the skill's
`env.sh` always exports `ROCPROFILER_METRICS_PATH=<runtime>/share/rocprofiler-sdk` (plus `PYTHONPATH`
for the bundled python bindings). Verified by installing to a fresh prefix and listing 208 SPM
counters with no reference to the build prefix.
