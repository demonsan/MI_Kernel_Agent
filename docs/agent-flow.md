# Agent Flow — AMD Kernel Optimization Workflow

This document describes the AMD GPU kernel optimization workflow as implemented
through the kernel-wiki toolchain. It is the canonical workflow documentation
for agents using these skills.

## The optimization cycle

```
1. QUERY   → Search the wiki for relevant architecture/pattern/counter pages
2. RETRIEVE → Read specific pages for detail: block specs, event semantics, attribution rules
3. PLAN    → Design a PMC collection strategy to test a diagnostic hypothesis
4. COLLECT → Run PMC counters (mi450-pmc-collect) and/or ATT trace (mi450-att-collect)
5. ANALYZE → Run the analyzer: observability matrix first, metrics second
6. REPORT  → Output structured results following the attribution rules
```

## 1. Query the knowledge base

```bash
python scripts/query.py "<natural language question>" --json --limit 10
python scripts/query.py "bank conflicts" --arch mi400 --type counter --json
```

## 2. Retrieve pages

```bash
python scripts/get_page.py <page-id> --json --follow-sources
```

## 3. Plan PMC collection

```bash
python scripts/pmc_plan.py "<hypothesis>" --json
```

Check `refused_configs: true` — if set, no executable rocprof config exists.

## 4. Collect data

For counter collection:
```bash
# See skills/mi450-pmc-collect/SKILL.md
```

For instruction trace:
```bash
# See skills/mi450-att-collect/SKILL.md
```

## 5. Analyze the capture

```bash
python scripts/capture_check.py --capture <dir> --json
python scripts/analyze.py --capture <dir> --json
```

The analyzer runs the observability matrix FIRST, then computes only
licensed metrics. Refusals are structured results, not errors.

## 6. Attribute findings

Follow the attribution rules (`wiki/mi400/mi400-attribution-rules.md`):
- Rule 1: Static Resource Bounds — deterministic ceilings, not measurements
- Rule 2: Recorded Local Stalls — raw counter values, not wall-time loss
- Rule 3: Frequency Limit Sources — which limiter, not why
- Rule 4: End-to-End Dominant Bottleneck — requires isolation, accounting, ruled-out alternatives
- Rule 5: Insufficient Evidence — the honest output when preconditions are not met

## Confidence must be stated

Every claim carries a confidence level from the wiki page that sourced it.
Never upgrade a claim's confidence level. `measured` requires explicit
benchmark fields (env, dtype, shape, metric, value, source).