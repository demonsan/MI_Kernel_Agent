# Helpers

Offline analysis of rocprofv3 CSV output. Stdlib Python 3.10+; no GPU, no
network. `HELPERS` below is this directory. Full reference:
[04-helpers-and-outputs](../reference/04-helpers-and-outputs.md).

| File | Purpose |
|---|---|
| `rocprof_io.py` | Read `*_kernel_trace.csv`, `*_counter_collection.csv`, `*_agent_info.csv` by header name; one `Dispatch` per (pass, dispatch id); passes never merged; rocpd `.db` output refused with a hint |
| `wiki_bridge.py` | Find kernel-wiki; pick `data/<arch>_bottleneck_pmc.json` from `Gfx_Target_Version`; runtime variables with provenance; safe formula evaluator with explicit statuses |
| `analyze_run.py` | Per kernel: dispatches, profiled durations, launch geometry, every kernel-wiki metric (stats + status + verdict), bottleneck evidence, A/B compare |
| `make_report.py` | `REPORT.md` skeleton: setup, headline table with verdicts, not-computed metrics, assumptions, TODO blocks for the diagnosis |

```bash
python3 "$HELPERS/analyze_run.py" --run-dir "$PROFILE_RUN_DIR" \
    --capture "$PROFILE_RUN_DIR/reports/base" --tag base \
    --capture "$PROFILE_RUN_DIR/reports/opt"  --tag opt  [--kernel REGEX] [--compare-by rank]
python3 "$HELPERS/make_report.py" --run-dir "$PROFILE_RUN_DIR"
```

kernel-wiki is found from `--kernel-wiki`, `KERNEL_WIKI_ROOT`, a sibling
`skills/kernel-wiki`, or `~/.claude/skills/kernel-wiki`.

Metric statuses: `ok`, `missing` (input not in that pass), `cross-pass` (inputs
only in different passes — not spliced), `not-evaluable` (prose, placeholder,
counter list, or `reduce(X, max)` that an aggregated CSV cannot recover),
`undefined` (division by zero). None of them is ever reported as 0.
