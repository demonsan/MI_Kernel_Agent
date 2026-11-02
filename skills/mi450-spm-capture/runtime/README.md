# runtime/

Populated by `scripts/install.sh`, which unpacks the vendored profiler build
`scripts/vendor/spm_runtime.tar.gz` here. Resulting layout is a complete install prefix:

```
runtime/
├── bin/       rocprofv3, rocprofv3-avail, rocpd*, rocprof-attach
├── lib/       librocprofiler-sdk*.so, lib/rocprofiler-sdk/*, python bindings
├── libexec/   rocprofv3-doctor, rocprofiler-sdk-launch-compiler
├── share/     rocprofiler-sdk/{config.yaml,derived_counters.xml,basic_counters.xml}
└── include/   rocprofiler-sdk headers
```

Relative to the skill root, `env.sh` derives every path from `$SPD_HOME`, so the skill works
from any directory. The aqlprofile code is statically linked into `librocprofiler-sdk.so`;
no external aqlprofile is used.
