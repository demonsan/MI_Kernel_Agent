# Agent Flow — AMD Kernel Optimization Workflow

This is the canonical AMD GPU kernel optimization workflow for coding agents
using the kernel-wiki toolchain and MI450 profiling skills. It is a closed loop
that starts with a diagnostic hypothesis and ends with attributed evidence —
every step was empirically validated on MI450/gfx1250 hardware.

## The closed-loop workflow

```
1. COLLECT  → Choose the right profiling skill for the target quantity
2. CHECK    → capture_check.py BEFORE any metric: "what can this capture support?"
3. ANALYZE  → analyze.py: observability matrix first, metrics second; refusal IS a result
4. QUERY    → kernel-wiki for hardware semantics, attribution rules, known traps
5. SETTLE   → conclusions into wiki with provenance; raw data stays in task dirs, NOT in wiki
```

Do NOT skip step 2. The project's most expensive mistakes came from computing
metrics first and discovering the data could not support the conclusion after.

---

## Step 1 — Collect: pick the right skill

Every profiling skill has silent failure modes. Know them before you launch.

### PMC counters → `skills/mi450-pmc-collect/`

```
scripts/pmc_run.sh <counter-list.txt>
```

**Two silent failure points:**

1. **VMP must be pre-armed.** `scripts/vmp_setup.sh --check` reports the
   hardware-level VMP arming state. Counter select registers written without
   VMP armed read as programmable but produce zeros. A rocprofv3 run that
   terminates cleanly with a CSV does NOT confirm VMP was armed — check before.

2. **Counter definition path is gfx1250-specific.** The definitions at
   `skills/mi450-pmc-collect/counters/config.yaml` (SHA-256
   `8C40FC64ECB0B2A9709ADAAD696DFCF03E429776F069BAB352501AFDC2D18870`)
   are for gfx1250 only. Event selectors, block names, and budgets are
   per-ASIC. Running the same counter list on a different GPU produces CSV
   output with nonsense values — no error, no warning, just wrong data.

Pipeline validation (before a large counter list):
```bash
# Run sanity counters first — all must produce non-zero, sensible values
scripts/pmc_run.sh counters/sanity_pmc.txt
```

**The GPU idle gate** (`GPU_GATE=1`): opt-in, three-state. When the gate
trips, the profiler is never launched. States: `idle` (proceed), `busy`
(skip), `unreachable` (the check itself failed — DO NOT treat as idle).

### Instruction trace → `skills/mi450-att-collect/`

```
scripts/att_run.sh -k <kernel-name> -i <start>-<end> --kernel-include-regex <pattern>
```

**Both flags are mandatory, not optional.** Without them rocprofv3 traces
every kernel on the GPU and produces no output for the target application
— silent, no error. `--kernel-iteration-range` (`-i`) scopes dispatch
indices; `--kernel-include-regex` filters kernels by name.

```
# Example: trace dispatch indices 50-400 of GEMM kernels only
scripts/att_run.sh -k gemm -i 50-400 --kernel-include-regex ".*gemm.*"
```

Trace output is per-SIMD on ONE shader engine. DPM throttling that only
shows under aggregate load across the full GPU does not appear in an ATT
trace. Cross-check with PM capture when power limits are in play.

### Power/frequency/thermal → `skills/mi450-pm-capture/`

```
scripts/pm_capture.sh <tag>
```

AGT's PM unified log is the only view of per-rail power and per-limiter
state on MI450. The AGT daemon is single-instance: a second AGT invocation
on the same host blocks forever in `futex_wait` with no log and no error.

**Every state must span several sample periods.** A phase shorter than ~10
sample periods cannot be separated from the adjacent phase. Size each
dispatch ≥10 ms and iterate for seconds. Include a 1-second quiet region
before and after every workload.

**Idle baseline is mandatory.** Idle power is ~45% of the loaded figure
on this part. Without a valid idle baseline, every increment is meaningless.

### Fixed clock → `skills/mi450-clock-control/`

Use when DPM feedback must be removed from a measurement. Forces GFXCLK,
GL2CLK, and FCLK to fixed values via AGT SMC messages.

**The clock written is not the clock the part settles at.** Verify with
`rocm-smi --showclocks` or the PM capture trace. If the achieved frequency
differs from the target by more than 0.05 V for voltage, treat the state
as bad.

---

## Step 2 — Check: answer "what can this capture support?" FIRST

```bash
python skills/kernel-wiki/scripts/capture_check.py --capture <dir-or-json> --json
```

`capture_check.py` produces an observability matrix: which signals are
present, which are missing, what preconditions hold, and which metrics
are computable. It computes **no** metrics.

The output classifies every potential claim into one of:

| Category | Meaning |
|----------|---------|
| **Observable** | Signal present, preconditions met, metric computable |
| **Missing** | Signal not collected in this capture |
| **Refused** | Signal present but precondition or guardrail blocks computation |
| **Unknown semantics** | Signal present but unit/aggregation/increment semantics unestablished |

A refusal IS a result — it tells the user "this capture cannot answer
that question, and here is exactly why." Never give a hedge estimate
for a refused metric.

---

## Step 3 — Analyze: only what's licensed

```bash
python skills/kernel-wiki/scripts/analyze.py --capture <dir-or-json> --json
```

The analyzer applies the observability matrix, then the rule pack, then
computes only metrics whose preconditions are satisfied. Guardrails may
force-label or refuse specific conversions.

Exit codes:
- 0: ok (refusals are NOT errors)
- 3: capture invalid (schema/contract)
- 4: rule pack invalid
- 5: --strict guardrail triggered
- 6: --emit-config refused

Output structure for a refused metric:
```
metric_id: "xxx"
computable_status: "not-computable-in-v0.1"
not_computable_reason: "<specific gap>"
missing_items: ["<signal-id>", "<precondition>"]
how_to_fix: ["collect <event> in same group", "archive config.yaml"]
```

---

## Step 4 — Query: hardware semantics from the wiki

```bash
python skills/kernel-wiki/scripts/query.py "<question>" --arch mi400 --json --limit 10
```

For event semantics, the **canonical definition file** is:
```
skills/mi450-pmc-collect/counters/config.yaml
```
(SHA-256 `8C40FC64ECB0B2A9709ADAAD696DFCF03E429776F069BAB352501AFDC2D18870`)

Every wiki event page quotes the definition verbatim with line numbers.
The definition file IS the authority — wiki pages interpret it; they do
not replace it.

Confidence levels to relay:
- `source-reported` → from vendor document or spec
- `cross-checked` → confirmed by multiple independent sources
- `inferred` → derived from indirect evidence
- `experimental` → observed in controlled experiment
- `measured` → benchmarked with specific env/dtype/shape/metric

---

## Step 5 — Settle: wiki for conclusions, task dirs for data

**What goes into wiki:**
- A new counter-event page with verbatim definition, unit, increment
  semantics, and known-zero explanations
- A correction to an existing page, cross-referenced in the ledger
- A new pattern or technique page with the measured value, env, method,
  and scope

**What stays in task directories (tasks/):**
- Raw capture archives (CSV, .att, .sqlite, .log)
- Per-dispatch counter values with dispersion figures
- Capture-specific hostnames, paths, group labels, or process IDs
- Intermediate analysis artifacts

`tasks/` is `.gitignore`d by design — it is NOT backed up in the
knowledge repository.

---

## Hard analysis constraints

These are NOT style suggestions. They are guardrails that exist because
each one was violated at least once in this project's history and produced
a false conclusion that required a correction ledger entry.

### Counting and time

- **Count ≠ time.** A counter that counts instructions, requests, or events
  does not measure wall time, cycles, or occupancy.
- **Instruction share ≠ time share ≠ pipe busy share.** Three different
  denominators; three different quantities. A kernel that is "90% matrix
  instructions by count" has an unknown matrix time share.

### Sampling windows

- **Different passes are not simultaneous.** In a serial multi-pass PMC
  capture, each group is a separate replay. A ratio of signals from
  different groups is cross-pass; the two numbers were never observed
  together.
- **Same dispatch index ≠ same execution.** Dispatch index 42 in pass A
  and dispatch index 42 in pass B are two independent executions of the
  workload. Identical indices do not establish temporal correspondence.

### Missing vs zero

- **Missing ≠ zero.** A signal that was not collected is NOT equivalent
  to zero — it is absent. "Collected and reads zero" is a finding;
  "not collected" is a gap.
- **"Defined but not collected" is a distinct third state.** The
  counter exists in the definition file and the block budget, but no
  selector was programmed for it in this capture. It is neither zero
  nor missing from the hardware — it is **unobserved**.

### Aggregation traps

- **max/max ratios may use different instances.** When both numerator
  and denominator use `max` reduction, the two maxima may come from
  different hardware instances. The quotient is not the same quantity
  as an instance-summed ratio.
- **Configuration dimension ≠ active instance count.** A block may have
  N instances in the hardware configuration but fewer actually clocked
  or powered. The configuration register count is not the instance count.

### Naming does not establish meaning

- **A name containing "BW" or "Utilization" does not determine the unit.**
  Go back to the counter definition, the formula, the numerator total,
  and the window denominator. The name is a label, not evidence.
- **"Multicast" in an event name means the request path at collection
  point, not the delivery mechanism downstream.** A GL1C multicast
  request count does not measure DRAM multicast behavior.

### Stalls and bottlenecks

- **A local stall counter ≠ an end-to-end bottleneck.** A non-zero
  `TX_PERF_SEL_VMW_LDS_BANK_CONFLICT` proves stall cycles existed in
  TCP. It does not prove those cycles were not hidden by other waves,
  does not rank them against other stalls, and does not establish them
  as the dominant limiter.
- **Correlation does not establish causation.** Two counters moving in
  the same direction across builds is a co-variation observation, not
  a causal chain. Co-variation survives one factor changing at a time;
  multiple simultaneous changes break the chain.

---

## Installation

```bash
# Link skills into ~/.claude/skills/ (kda pattern)
python skills/kernel-wiki/scripts/install.py --target ~/.claude/skills/kernel-wiki --dry-run
python skills/kernel-wiki/scripts/install.py --target ~/.claude/skills/kernel-wiki

# Profiling skills are used directly from the repository — they contain
# binaries and bash scripts that run on the target machine.
```

## Remote policy

**Internal-only.** `srdc` remote only (`srdcws008:git/mi-kernel-agent.git`).
No public remote. Do not add one. `tasks/` and bulk capture artifacts are
`.gitignore`d.