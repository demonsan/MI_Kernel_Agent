---
{
  "id": "demo-aiter-integration",
  "title": "aiter Integration Guide (DEMO)",
  "type": "integration",
  "classification": "public",
  "confidence": "source-reported",
  "tags": ["aiter", "rocprof", "integration", "workflow", "profiling"],
  "ip_blocks": ["DEMO-IP"],
  "sources": ["demo-ref-card"],
  "related": ["demo-pmc-basics", "demo-pmc-block-spec"]
}
---

# aiter Integration Guide (DEMO)

**Synthetic demo content.** This shows the general workflow for
using mi-kernel-wiki with aiter, without real hardware details.

## Installation

```bash
python scripts/install.py --aiter-root /path/to/aiter
```

After installation, the skill is available for the agent at
`.claude/skills/mi-kernel-wiki/SKILL.md`.

## Typical Workflow

1. **Query the wiki** for architecture context:
   ```bash
   python scripts/query.py "L1 bandwidth" --ip DEMO-IP
   ```

2. **Plan PMC collection** for a specific hypothesis:
   ```bash
   python scripts/pmc_plan.py "L1 hit rate under varying occupancy"
   ```

3. **Retrieve counter details**:
   ```bash
   python scripts/get_page.py demo-pmc-block-spec
   ```

4. **Profile with rocprof** (only for bound events):
   ```bash
   # Only if binding_status is "bound"
   rocprof --hsa-trace --hip-trace ./kernel_benchmark
   ```

5. **Analyze results** against wiki reference data:
   ```bash
   python scripts/query.py "L1 miss latency" --type counter
   ```

## Note on Private Knowledge

Real hardware PMC bindings, internal architectural details, and
measured benchmarks live in a separate private knowledge pack,
enabled via `MI_KERNEL_KB_ROOT` or `--include-private`. The public
corpus contains only synthetic DEMO data.

## References

- demo-ref-card: Synthetic reference card for DEMO-IP