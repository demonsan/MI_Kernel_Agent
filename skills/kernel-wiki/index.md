# kernel-wiki Index

132 pages across four arch partitions. Per-arch entry points carry the detail;
this index routes and inventories.

## Entry Points

- [mi300-index](wiki/mi300/mi300-index.md) — MI300 总入口（19 页）
- [mi350-index](wiki/mi350/mi350-index.md) — MI350/CDNA4 独立分区（37 页）
- [mi350-bottleneck-triage](wiki/mi350/mi350-bottleneck-triage.md) — MI350/gfx950 瓶颈分诊与 pass 目录
- [mi450-bottleneck-triage](wiki/mi400/mi450-bottleneck-triage.md) — MI450/gfx1250 瓶颈分诊与 pass 目录
- [mi300-sources-registry](wiki/mi300/mi300-sources-registry.md) — MI300/MI350 PDF 来源注册表
- [mi400-sources-registry](wiki/mi400/mi400-sources-registry.md) — MI400 来源注册表
- Performance method (experimental; distilled from an external review, not validated on our hardware): [estimate before implementing](wiki/common/common-method-estimate-before-implementing.md) · [fair variant comparison](wiki/common/common-method-fair-variant-comparison.md) · [fix ladder](wiki/common/common-method-fix-ladder.md); per arch `<arch>-reference-rates`, `<arch>-method-estimate-worksheet`, `<arch>-method-wait-vs-contention`, `<arch>-method-isa-codegen-checklist` (query with `--arch`)

## Pages by Partition

### wiki/mi300/ (19 pages)

- Hardware: [mi300-bandwidth-roofline](wiki/mi300/mi300-bandwidth-roofline.md) · [mi300-cpc-spi](wiki/mi300/mi300-cpc-spi.md) · [mi300-cu-vmem](wiki/mi300/mi300-cu-vmem.md) · [mi300-gl2-fabric](wiki/mi300/mi300-gl2-fabric.md) · [mi300-occupancy-resources](wiki/mi300/mi300-occupancy-resources.md) · [mi300-soc-topology](wiki/mi300/mi300-soc-topology.md) · [mi300-tcp-cache](wiki/mi300/mi300-tcp-cache.md) · [mi300-tcp-swizzle](wiki/mi300/mi300-tcp-swizzle.md) · [mi300-utcl-translation](wiki/mi300/mi300-utcl-translation.md)
- Counter: [mi300-level-counters](wiki/mi300/mi300-level-counters.md) · [mi300-pmc-records](wiki/mi300/mi300-pmc-records.md)
- Instruction: [mi300-cache-policy](wiki/mi300/mi300-cache-policy.md) · [mi300-ta-coalescing](wiki/mi300/mi300-ta-coalescing.md)
- Pattern: [mi300-pattern-bandwidth-diagnosis](wiki/mi300/mi300-pattern-bandwidth-diagnosis.md)
- Technique: [mi300-corrections-ledger](wiki/mi300/mi300-corrections-ledger.md) · [mi300-index](wiki/mi300/mi300-index.md) · [mi300-visual-atlas](wiki/mi300/mi300-visual-atlas.md)
- Source: [mi300-bandwidth-source](wiki/mi300/mi300-bandwidth-source.md) · [mi300-sources-registry](wiki/mi300/mi300-sources-registry.md)

### wiki/mi350/ (41 pages)

- Hardware: [mi350-arch-compute-mfma](wiki/mi350/mi350-arch-compute-mfma.md) · [mi350-arch-cp-spi](wiki/mi350/mi350-arch-cp-spi.md) · [mi350-arch-l2-paths](wiki/mi350/mi350-arch-l2-paths.md) · [mi350-arch-lds](wiki/mi350/mi350-arch-lds.md) · [mi350-arch-memory-coherency-translation](wiki/mi350/mi350-arch-memory-coherency-translation.md) · [mi350-arch-registers-occupancy](wiki/mi350/mi350-arch-registers-occupancy.md) · [mi350-arch-topology](wiki/mi350/mi350-arch-topology.md) · [mi350-arch-vector-l1](wiki/mi350/mi350-arch-vector-l1.md) · [mi350-isa-register-resources](wiki/mi350/mi350-isa-register-resources.md) · [mi350-isa-wave64-state](wiki/mi350/mi350-isa-wave64-state.md)
- Counter: [mi350-pmc-compute-mfma](wiki/mi350/mi350-pmc-compute-mfma.md) · [mi350-pmc-families](wiki/mi350/mi350-pmc-families.md) · [mi350-pmc-memory-latency-tlb](wiki/mi350/mi350-pmc-memory-latency-tlb.md)
- Instruction: [mi350-isa-instruction-index](wiki/mi350/mi350-isa-instruction-index.md) · [mi350-isa-lds-permutation](wiki/mi350/mi350-isa-lds-permutation.md) · [mi350-isa-low-precision-sparse](wiki/mi350/mi350-isa-low-precision-sparse.md) · [mi350-isa-memory-ordering](wiki/mi350/mi350-isa-memory-ordering.md) · [mi350-isa-mfma-layouts](wiki/mi350/mi350-isa-mfma-layouts.md) · [mi350-isa-waitcnt-hazards](wiki/mi350/mi350-isa-waitcnt-hazards.md)
- Pattern: [mi350-arch-performance-patterns](wiki/mi350/mi350-arch-performance-patterns.md) · [mi350-bottleneck-compute-bound](wiki/mi350/mi350-bottleneck-compute-bound.md) · [mi350-bottleneck-dtype-emulation](wiki/mi350/mi350-bottleneck-dtype-emulation.md) · [mi350-bottleneck-launch-bound](wiki/mi350/mi350-bottleneck-launch-bound.md) · [mi350-bottleneck-low-cu-utilization](wiki/mi350/mi350-bottleneck-low-cu-utilization.md) · [mi350-bottleneck-memory-bound](wiki/mi350/mi350-bottleneck-memory-bound.md) · [mi350-bottleneck-moe-load-imbalance](wiki/mi350/mi350-bottleneck-moe-load-imbalance.md) · [mi350-bottleneck-pipeline-stalls](wiki/mi350/mi350-bottleneck-pipeline-stalls.md) · [mi350-bottleneck-register-pressure](wiki/mi350/mi350-bottleneck-register-pressure.md) · [mi350-bottleneck-tail-effect](wiki/mi350/mi350-bottleneck-tail-effect.md)
- Method (experimental): [mi350-reference-rates](wiki/mi350/mi350-reference-rates.md) · [mi350-method-estimate-worksheet](wiki/mi350/mi350-method-estimate-worksheet.md) · [mi350-method-wait-vs-contention](wiki/mi350/mi350-method-wait-vs-contention.md) · [mi350-method-isa-codegen-checklist](wiki/mi350/mi350-method-isa-codegen-checklist.md)
- Technique: [mi350-bottleneck-triage](wiki/mi350/mi350-bottleneck-triage.md) · [mi350-index](wiki/mi350/mi350-index.md) · [mi350-pmc-units-normalization](wiki/mi350/mi350-pmc-units-normalization.md) · [mi350-pmc-workflow](wiki/mi350/mi350-pmc-workflow.md)
- Source: [cdna4-isa](wiki/mi350/cdna4-isa-source.md) · [mi350-architecture](wiki/mi350/mi350-architecture-source.md) · [mi350-perfmon](wiki/mi350/mi350-perfmon-source.md) · [mi350-rocm-pmc-reference](wiki/mi350/mi350-rocm-pmc-reference-source.md)

### wiki/mi400/ (66 pages)

- Hardware: [mi400-cache-scope-temporal-hints](wiki/mi400/mi400-cache-scope-temporal-hints.md) · [mi400-cpc-spi](wiki/mi400/mi400-cpc-spi.md) · [mi400-dependency-counters](wiki/mi400/mi400-dependency-counters.md) · [mi400-ecc-reliability](wiki/mi400/mi400-ecc-reliability.md) · [mi400-gl1a-gl1c](wiki/mi400/mi400-gl1a-gl1c.md) · [mi400-gl2-ea](wiki/mi400/mi400-gl2-ea.md) · [mi400-glarb](wiki/mi400/mi400-glarb.md) · [mi400-gpr-banking](wiki/mi400/mi400-gpr-banking.md) · [mi400-issue-arbitration](wiki/mi400/mi400-issue-arbitration.md) · [mi400-lds-gl0](wiki/mi400/mi400-lds-gl0.md) · [mi400-occupancy-resources](wiki/mi400/mi400-occupancy-resources.md) · [mi400-scalar-pipeline](wiki/mi400/mi400-scalar-pipeline.md) · [mi400-soc-topology](wiki/mi400/mi400-soc-topology.md) · [mi400-sq-sqg](wiki/mi400/mi400-sq-sqg.md)
- Counter: [mi400-event-accum-prev-level](wiki/mi400/mi400-event-accum-prev-level.md) · [mi400-event-gl1c-multicast-unicast](wiki/mi400/mi400-event-gl1c-multicast-unicast.md) · [mi400-event-lds-bank-conflict](wiki/mi400/mi400-event-lds-bank-conflict.md) · [mi400-event-wmma-cycles](wiki/mi400/mi400-event-wmma-cycles.md) · [mi400-event-xdlmacc](wiki/mi400/mi400-event-xdlmacc.md) · [mi400-pmc-records](wiki/mi400/mi400-pmc-records.md)
- Instruction: [mi400-instruction-latency](wiki/mi400/mi400-instruction-latency.md) · [mi400-instruction-throughput](wiki/mi400/mi400-instruction-throughput.md) · [mi400-valu-coexec](wiki/mi400/mi400-valu-coexec.md) · [mi400-valu-performance-classes](wiki/mi400/mi400-valu-performance-classes.md) · [mi400-wmma-hazards](wiki/mi400/mi400-wmma-hazards.md) · [mi450-isa-a0-errata](wiki/mi400/mi450-isa-a0-errata.md)
- Pattern: [mi400-pattern-gl1-hotspots](wiki/mi400/mi400-pattern-gl1-hotspots.md) · [mi400-pattern-gl2-hbm-remote](wiki/mi400/mi400-pattern-gl2-hbm-remote.md) · [mi400-pattern-lds-conflicts](wiki/mi400/mi400-pattern-lds-conflicts.md) · [mi400-pattern-multicast](wiki/mi400/mi400-pattern-multicast.md) · [mi400-pattern-occupancy](wiki/mi400/mi400-pattern-occupancy.md) · [mi400-pattern-return-backpressure](wiki/mi400/mi400-pattern-return-backpressure.md) · [mi400-pattern-spg-stalls](wiki/mi400/mi400-pattern-spg-stalls.md) · [mi400-pattern-translation](wiki/mi400/mi400-pattern-translation.md) · [mi450-bottleneck-compute-bound](wiki/mi400/mi450-bottleneck-compute-bound.md) · [mi450-bottleneck-launch-bound](wiki/mi400/mi450-bottleneck-launch-bound.md) · [mi450-bottleneck-lds-conflict](wiki/mi400/mi450-bottleneck-lds-conflict.md) · [mi450-bottleneck-low-occupancy](wiki/mi400/mi450-bottleneck-low-occupancy.md) · [mi450-bottleneck-memory-bound](wiki/mi400/mi450-bottleneck-memory-bound.md) · [mi450-bottleneck-multicast-cluster](wiki/mi400/mi450-bottleneck-multicast-cluster.md) · [mi450-bottleneck-pipeline-stalls](wiki/mi400/mi450-bottleneck-pipeline-stalls.md) · [mi450-bottleneck-register-pressure](wiki/mi400/mi450-bottleneck-register-pressure.md) · [mi450-bottleneck-scalar-ifetch](wiki/mi400/mi450-bottleneck-scalar-ifetch.md) · [mi450-bottleneck-tail-effect](wiki/mi400/mi450-bottleneck-tail-effect.md) · [mi450-bottleneck-tdm-async](wiki/mi400/mi450-bottleneck-tdm-async.md) · [mi450-bottleneck-translation-tlb](wiki/mi400/mi450-bottleneck-translation-tlb.md)
- Method (experimental): [mi400-reference-rates](wiki/mi400/mi400-reference-rates.md) · [mi400-method-estimate-worksheet](wiki/mi400/mi400-method-estimate-worksheet.md) · [mi400-method-wait-vs-contention](wiki/mi400/mi400-method-wait-vs-contention.md) · [mi400-method-isa-codegen-checklist](wiki/mi400/mi400-method-isa-codegen-checklist.md)
- Technique: [mi400-async-multicast-paths](wiki/mi400/mi400-async-multicast-paths.md) · [mi400-attribution-rules](wiki/mi400/mi400-attribution-rules.md) · [mi400-corrections-ledger](wiki/mi400/mi400-corrections-ledger.md) · [mi400-memory-ordering-barriers](wiki/mi400/mi400-memory-ordering-barriers.md) · [mi400-tdm-programming](wiki/mi400/mi400-tdm-programming.md) · [mi400-tdm-sync](wiki/mi400/mi400-tdm-sync.md) · [mi400-technique-pmc-strategy](wiki/mi400/mi400-technique-pmc-strategy.md) · [mi400-trace-att-sqtt](wiki/mi400/mi400-trace-att-sqtt.md) · [mi450-bottleneck-triage](wiki/mi400/mi450-bottleneck-triage.md) · [spg-performance-index](wiki/mi400/spg-performance-index.md)
- Source: [glxss-mi400](wiki/mi400/glxss-mi400-source.md) · [mi400-sources-registry](wiki/mi400/mi400-sources-registry.md) · [mi450-pmc-reference](wiki/mi400/mi450-pmc-reference-source.md) · [perfmon-mi400](wiki/mi400/perfmon-mi400-source.md) · [spg-mi400](wiki/mi400/spg-mi400-source.md)

### wiki/common/ (6 pages)

- [matrix-efficiency-metrics](wiki/common/matrix-efficiency-metrics.md) — Arch-neutral efficiency metrics
- [omniperf-201-performance-model-source](wiki/common/omniperf-201-performance-model-source.md) — Omniperf 2.0.1 在线来源与代际边界
- [omniperf-201-mi300-mi350-comparison](wiki/common/omniperf-201-mi300-mi350-comparison.md) — 旧性能模型与 MI300/MI350 逐项对照
- [common-method-estimate-before-implementing](wiki/common/common-method-estimate-before-implementing.md) — method: bucket classification, critical path vs resource bound, drop-by-bound, crossover, worksheet
- [common-method-fair-variant-comparison](wiki/common/common-method-fair-variant-comparison.md) — method: correctness, what actually ran, interleaved timing, perftest basis semantics
- [common-method-fix-ladder](wiki/common/common-method-fix-ladder.md) — method: source restructure → helper/intrinsic → single-instruction inline asm

## Data Files

- [data/manifest.json](data/manifest.json) — Pack manifest
- [data/pmc.json](data/pmc.json) — MI400 PMC catalog (74 coverage records, all unbound)
- [data/event_semantics.json](data/event_semantics.json) — Machine-readable event semantics
- [data/search_index.json](data/search_index.json) — Search index (built by `scripts/build_indices.py`)
- [data/mi350_bottleneck_pmc.json](data/mi350_bottleneck_pmc.json) — MI350/gfx950 bottleneck → PMC map (source of truth for `mi350-bottleneck-*` pages, `queries/by-bottleneck.md`, `references/mi350-pmc-passes/`)
- [data/mi450_bottleneck_pmc.json](data/mi450_bottleneck_pmc.json) — MI450/gfx1250 bottleneck → PMC map (source of truth for `mi450-bottleneck-*` pages, `queries/by-bottleneck-mi450.md`, `references/mi450-pmc-passes/`)
- [data/mi450_spec_to_toolchain.json](data/mi450_spec_to_toolchain.json) — MI450 spec ↔ toolchain mapping

## Scripts

- [scripts/query.py](scripts/query.py) — Natural-language query with --arch filter
- [scripts/get_page.py](scripts/get_page.py) — Page retrieval by ID
- [scripts/pmc_plan.py](scripts/pmc_plan.py) — PMC sampling planner
- [scripts/bottleneck_pmc.py](scripts/bottleneck_pmc.py) — Bottleneck → PMC passes / metrics / techniques; `--render`, `--check`, `--arch mi450`
- [scripts/analyze.py](scripts/analyze.py) — Capture analysis (observability matrix first)
- [scripts/capture_check.py](scripts/capture_check.py) — Validate what a capture can support
- [scripts/validate.py](scripts/validate.py) — Corpus validator (frontmatter, links, arch integrity)
- [scripts/build_indices.py](scripts/build_indices.py) — Search index builder
- [scripts/build_query_indices.py](scripts/build_query_indices.py) — Query index builder (`queries/by-*.md`); `--check`
- [scripts/repo_status.py](scripts/repo_status.py) — Repo status reporter
- [scripts/install.py](scripts/install.py) — Install to ~/.claude/skills/

## References

- [references/schema.md](references/schema.md) — Schema reference
- [references/primer.md](references/primer.md) — Getting started
- [references/examples.md](references/examples.md) — Usage examples
- [references/aiter-integration.md](references/aiter-integration.md) — Skill linking (kda pattern)
- [references/mi300-sources/README.md](references/mi300-sources/README.md) — MI300/MI350 PDF 证据库（722 物理页）
- [references/mi350-pmc-passes/README.md](references/mi350-pmc-passes/README.md) — MI350 rocprofv3 pass 输入文件
- [references/mi450-pmc-passes/](references/mi450-pmc-passes/) — MI450 pass 输入文件
- [references/analyzer/](references/analyzer/) — Capture analyzer 契约与 schema

## Query Indices

- [queries/by-ip.md](queries/by-ip.md) — Browse pages by IP block
- [queries/by-symptom.md](queries/by-symptom.md) — Find pages by symptom/pattern domain
- [queries/by-technique.md](queries/by-technique.md) — Techniques, instructions, integrations
- [queries/by-source.md](queries/by-source.md) — Source reference pages
- [queries/by-bottleneck.md](queries/by-bottleneck.md) — MI350/gfx950: symptom → bottleneck page → PMC passes → techniques
- [queries/by-bottleneck-mi450.md](queries/by-bottleneck-mi450.md) — MI450/gfx1250: symptom → bottleneck page → PMC passes → candidate techniques
