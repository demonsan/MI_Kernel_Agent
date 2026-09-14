# kernel-wiki Index

## Pages by Type

### Hardware (14 pages)
- [mi400-valu-coexec](wiki/mi400/mi400-valu-coexec.md) — VALU Co-execution Pipeline
- [mi400-valu-performance-classes](wiki/mi400/mi400-valu-performance-classes.md) — VALU Performance Classes
- [mi400-instruction-throughput](wiki/mi400/mi400-instruction-throughput.md) — Instruction Throughput Rates
- [mi400-lds-gl0](wiki/mi400/mi400-lds-gl0.md) — LDS and GL0
- [mi400-gl1a-gl1c](wiki/mi400/mi400-gl1a-gl1c.md) — GL1A/GL1C Cache
- [mi400-gl2-gl2c](wiki/mi400/mi400-gl2-gl2c.md) — GL2/GL2C Cache
- [mi400-hbm-ea](wiki/mi400/mi400-hbm-ea.md) — HBM and EA (DRAM)
- [mi400-async-multicast-paths](wiki/mi400/mi400-async-multicast-paths.md) — Async Multicast Paths
- [mi400-sq-sqg](wiki/mi400/mi400-sq-sqg.md) — SQ/SQG
- [mi400-gpr-banking](wiki/mi400/mi400-gpr-banking.md) — GPR Banking
- [mi400-occupancy-resources](wiki/mi400/mi400-occupancy-resources.md) — Occupancy Resources
- [mi400-cache-scope-temporal-hints](wiki/mi400/mi400-cache-scope-temporal-hints.md) — Cache Scope and Temporal Hints
- [mi400-wmma-hazards](wiki/mi400/mi400-wmma-hazards.md) — WMMA Hazards
- [mi400-tcp-tca](wiki/mi400/mi400-tcp-tca.md) — TCP/TCA

### Counter (6 pages)
- [mi400-pmc-records](wiki/mi400/mi400-pmc-records.md) — PMC Records
- [mi400-event-xdlmacc](wiki/mi400/mi400-event-xdlmacc.md) — SQ_PERF_SEL_INSTS_VALU_XDLMACC
- [mi400-event-wmma-cycles](wiki/mi400/mi400-event-wmma-cycles.md) — SQ_PERF_SEL_INST_CYCLES_VALU_WMMA
- [mi400-event-lds-bank-conflict](wiki/mi400/mi400-event-lds-bank-conflict.md) — TX_PERF_SEL_VMW_LDS_BANK_CONFLICT
- [mi400-event-gl1c-multicast-unicast](wiki/mi400/mi400-event-gl1c-multicast-unicast.md) — GL1C_PERF_SEL_REQ_MULTICAST/UNICAST
- [mi400-event-accum-prev-level](wiki/mi400/mi400-event-accum-prev-level.md) — SQ_PERF_SEL_ACCUM_PREV/LEVEL_WAVES

### Instruction (5 pages)
- [mi400-instr-vopd-coissue](wiki/mi400/mi400-instr-vopd-coissue.md)
- [mi400-instr-global-load](wiki/mi400/mi400-instr-global-load.md)
- [mi400-instr-ds-read](wiki/mi400/mi400-instr-ds-read.md)
- [mi400-instr-smem](wiki/mi400/mi400-instr-smem.md)
- [mi400-instr-s-barrier](wiki/mi400/mi400-instr-s-barrier.md)

### Pattern (8 pages)
- [mi400-pattern-occupancy](wiki/mi400/mi400-pattern-occupancy.md)
- [mi400-pattern-lds-conflicts](wiki/mi400/mi400-pattern-lds-conflicts.md)
- [mi400-pattern-multicast](wiki/mi400/mi400-pattern-multicast.md)
- [mi400-pattern-gl1-hotspots](wiki/mi400/mi400-pattern-gl1-hotspots.md)
- [mi400-pattern-gl2-hbm-remote](wiki/mi400/mi400-pattern-gl2-hbm-remote.md)
- [spg-performance-index](wiki/mi400/spg-performance-index.md)
- [mi400-pattern-spg-stalls](wiki/mi400/mi400-pattern-spg-stalls.md)
- [mi400-pattern-valu-utilization](wiki/mi400/mi400-pattern-valu-utilization.md)

### Technique (10 pages)
- [mi400-technique-pmc-strategy](wiki/mi400/mi400-technique-pmc-strategy.md)
- [mi400-attribution-rules](wiki/mi400/mi400-attribution-rules.md)
- [mi400-trace-att-sqtt](wiki/mi400/mi400-trace-att-sqtt.md)
- [mi400-corrections-ledger](wiki/mi400/mi400-corrections-ledger.md)
- [mi400-integration-aiter-ops](wiki/mi400/mi400-integration-aiter-ops.md)
- [mi400-technique-wavefront-diagnostics](wiki/mi400/mi400-technique-wavefront-diagnostics.md)
- [mi400-technique-dual-issue-profiling](wiki/mi400/mi400-technique-dual-issue-profiling.md)
- [mi400-analytics-recipes](wiki/mi400/mi400-analytics-recipes.md)
- [mi400-analytics-dashboard](wiki/mi400/mi400-analytics-dashboard.md)
- [matrix-efficiency-metrics](wiki/common/matrix-efficiency-metrics.md)

### Integration (1 page)
- [mi400-tool-stack](wiki/mi400/mi400-tool-stack.md)

### Source (4 pages)
- [mi400-sources-registry](wiki/mi400/mi400-sources-registry.md)
- [spg-mi400](wiki/mi400/spg-mi400.md)
- [perfmon-mi400](wiki/mi400/perfmon-mi400.md)
- [att-trace-3.1](wiki/mi400/att-trace-3.1.md)

## Data Files

- [data/manifest.json](data/manifest.json) — Pack manifest
- [data/pmc.json](data/pmc.json) — PMC catalog (74 coverage records, all unbound)
- [data/event_semantics.json](data/event_semantics.json) — Machine-readable event semantics
- [data/search_index.json](data/search_index.json) — Search index

## Scripts

- [scripts/query.py](scripts/query.py) — Natural-language query with --arch filter
- [scripts/get_page.py](scripts/get_page.py) — Page retrieval by ID
- [scripts/pmc_plan.py](scripts/pmc_plan.py) — PMC sampling planner
- [scripts/analyze.py](scripts/analyze.py) — Capture analysis (observability matrix first)
- [scripts/capture_check.py](scripts/capture_check.py) — Validate what a capture can support
- [scripts/validate.py](scripts/validate.py) — Corpus validator
- [scripts/build_indices.py](scripts/build_indices.py) — Index builder
- [scripts/repo_status.py](scripts/repo_status.py) — Repo status reporter
- [scripts/install.py](scripts/install.py) — Install to ~/.claude/skills/

## References

- [references/schema.md](references/schema.md) — Schema reference
- [references/primer.md](references/primer.md) — Getting started
- [references/examples.md](references/examples.md) — Usage examples
- [references/skill-linking.md](references/aiter-integration.md) — Skill linking (kda pattern)

## Query Indices

- [queries/by-ip.md](queries/by-ip.md) — Browse pages by IP block
- [queries/by-symptom.md](queries/by-symptom.md) — Find pages by symptom/pattern domain
- [queries/by-technique.md](queries/by-technique.md) — Techniques, instructions, integrations
- [queries/by-source.md](queries/by-source.md) — Source reference pages