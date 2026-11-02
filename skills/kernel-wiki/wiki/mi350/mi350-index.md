---
{
  "id": "mi350-index",
  "title": "MI350 补充 Wiki — 架构、Perfmon 与 CDNA4 ISA",
  "type": "technique",
  "arch": "mi350",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "mi350",
    "cdna4",
    "index",
    "ISA",
    "perfmon"
  ],
  "ip_blocks": [],
  "sources": [
    "mi350-architecture",
    "mi350-perfmon",
    "cdna4-isa"
  ],
  "related": [
    "mi300-index",
    "mi300-sources-registry"
  ]
}
---

# MI350 补充 Wiki — 架构、Perfmon 与 CDNA4 ISA

## 与 MI300 主区的关系

这是 `mi355/` 中三份MI350/CDNA4资料的独立分区，供 [MI300总入口](../mi300/mi300-index.md) 交叉检索。**分区名是知识组织标签，不抹平文档内部代际/版本冲突**。MI350 arch把它叫CDNA3.5/GFX9.5，ISA手册叫CDNA4；没有用本批资料证明所有MI350/MI355 SKU参数完全一致。

[Omniperf 2.0.1 性能模型对照](../common/omniperf-201-mi300-mi350-comparison.md)补充与旧 MI50/MI100/MI2XX 模型的差异、旧工具指标的适用范围及 wiki 尚未证明的计数语义。它不是 MI350 已验证的 rocprof 指标列表。

## GFXIP Architecture v1.0

[来源/冲突登记](mi350-architecture-source.md) · [拓扑与代际](mi350-arch-topology.md) · [CP/SPI](mi350-arch-cp-spi.md) · [Compute/MFMA](mi350-arch-compute-mfma.md) · [Registers/Occupancy](mi350-arch-registers-occupancy.md) · [LDS](mi350-arch-lds.md) · [Vector L1](mi350-arch-vector-l1.md) · [L2 paths](mi350-arch-l2-paths.md) · [Memory/Coherency/Translation](mi350-arch-memory-coherency-translation.md) · [Performance patterns](mi350-arch-performance-patterns.md)

此源是相对MI300的增量概述，含拓扑、SGPR/LDS参数、公式缺项等冲突；不能把有争议的数字变成统一产品规格。

## Performance Monitoring Events and Metrics

[来源/修订日期问题](mi350-perfmon-source.md) · [Counter families](mi350-pmc-families.md) · [Units/Normalization](mi350-pmc-units-normalization.md) · [Compute/MFMA](mi350-pmc-compute-mfma.md) · [Memory/Latency/TLB](mi350-pmc-memory-latency-tlb.md) · [Workflow](mi350-pmc-workflow.md)

**瓶颈 → PMC → gfx950 手段**（来源为 ROCm 公开文档与 rocprofiler-compute gfx950 配置，不是本 PDF）：[分诊与 pass 目录](mi350-bottleneck-triage.md) · [来源登记](mi350-rocm-pmc-reference-source.md) · `python scripts/bottleneck_pmc.py --list`

LDS bandwidth的bytes/64、MFMA的ops/512、TCC32B单位和cycle/quad-cycle要分别解码；列名不是单位。事件清单行号不是selector，approved for integration也不是runtime binding proof。

## CDNA4 Instruction Set Architecture（5-August-2025）

[来源与视觉覆盖](cdna4-isa-source.md) · [Wave64/State](mi350-isa-wave64-state.md) · [Register resources](mi350-isa-register-resources.md) · [Instruction/chapter index](mi350-isa-instruction-index.md) · [MFMA layouts](mi350-isa-mfma-layouts.md) · [Low precision/Sparse](mi350-isa-low-precision-sparse.md) · [Memory ordering](mi350-isa-memory-ordering.md) · [LDS/Permutation](mi350-isa-lds-permutation.md) · [Waitcnt/Hazards](mi350-isa-waitcnt-hazards.md)

完整608页原文保留，wiki重点提炼跨指令规则、operand/lane布局与关键hazard；没有逐条审计数百页opcode的所有语义或验证机器码（已查范围：物理 p9–107 完整阅读，p108–565 建索引并重点读取 barrier/waitcnt/permutation，p566–608 读格式定义，见 [ISA来源](cdna4-isa-source.md)）。图片中残留“MI300 Series Processor”只记为来源冲突，不视为CDNA4=MI300。

## 跨来源差异不能静默合并

| 项目 | 不同来源给出的内容 | 使用方式 |
|---|---|---|
| MI350 LDS | 2024带宽文档的MI350列128KB；架构v1.0主要160KB但bank depth512；CDNA4 ISA为64banks×640DWORD=160KiB | 按各来源/修订分别陈述，不能反向“修复”原图或套给MI300 |
| B6 transpose load名称 | 架构v1.0列DS_READ_B128_TR_B6；CDNA4 ISA列DS_READ_B96_TR_B6并写3个VGPR | 实现前按目标ISA/汇编器验证，不默认两名称为alias |
| VGPR分配粒度 | MI300带宽表写16；MI350架构对照表写8且称两代相同；CDNA4 ISA写8并存在某寄存器字段以4计数 | 单独保留文档/字段上下文；不把MI350表值无条件覆盖MI300 |

这些是来源间核对发现的差异，不等于已取得厂商勘误或完成硬件验证。

## 检索与证据

    python scripts/query.py "MFMA" --arch mi350 --json
    python scripts/get_page.py mi350-arch-vector-l1 --follow-sources

[架构图像台账](../../references/mi300-sources/mi350-architecture/visual-review.json) · [Perfmon图像台账](../../references/mi300-sources/mi350-perfmon/visual-review.json) · [ISA图像台账](../../references/mi300-sources/cdna4-isa/visual-review.json)。三份PDF来源本身不附GPU采集，本分区也没有新增analyzer rule pack。rocprofv3 绑定与 pass 分组已在 MI355X 验证一次（见[瓶颈分诊](mi350-bottleneck-triage.md)，stage0-pmc-calib-20260928，rocprofv3 1.1.0，scope 仅限该节点与工具链）；其他节点/工具链的 counter programming 状态仍需按目标机器重验。
