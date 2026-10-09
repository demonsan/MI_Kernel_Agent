---
{
  "id": "mi300-bandwidth-source",
  "title": "MI300 GPU Memory Bandwidth — 来源与阅读边界",
  "type": "source",
  "arch": "mi300",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "source",
    "bandwidth",
    "CDNA3",
    "GFX9"
  ],
  "ip_blocks": [],
  "sources": [],
  "related": [
    "mi300-index",
    "mi300-corrections-ledger",
    "mi300-visual-atlas"
  ],
  "source_kind": "white-paper",
  "source_locator": "references/mi300-sources/mi300-bandwidth/document.json",
  "source_version": "June 2024; supplied author version; 30 pages"
}
---

# MI300 GPU Memory Bandwidth — 来源与阅读边界

## 文档身份

- 文件：用户提供的 `mi355/mi300_gpu_bandwidth.pdf`；标题 **AMD Instinct™ MI300 GPU Memory Bandwidth**。
- 作者：Xiaomin Lu（P1 正文；PDF author 元数据为空）。日期：June 2024；30 页，物理页码与印刷页码一致。
- SHA-256：`02e985b67ca032c9826bfde6b01146a359db3a5bd08b1c74885a79ca406979e7`；741,765 bytes。
- P1 写明作者版本、personal use / not for redistribution。全部衍生内容留在本内部仓库，不对外发布。DOI `10.1145/nnnnnnn.nnnnnnn` 是占位符，不当作有效出版标识。
- [全文文本](../../references/mi300-sources/mi300-bandwidth/text.txt)、[逐页元数据与文本](../../references/mi300-sources/mi300-bandwidth/document.json)、[图片核读记录](../../references/mi300-sources/mi300-bandwidth/visual-review.json)。

## 范围不是型号等价关系

P1 称基于 GFX9 的方法可用于 MI200、MI300、MI308、MI350，需调整 silicon-specific 参数。P2 又将“MI300”宽泛定义为包含 MI350 的 family。**wiki 不把这个文内简称当作这些型号参数相同的证据**：MI300 主体以 MI300A/X 的明确条目及 MI300 带宽模型为依据；MI308 标明列名；MI350 资料独立放在 `wiki/mi350/`。

## 章节检索

| 物理页 | 内容 | wiki |
|---|---|---|
| P1–6 | 范围、架构 Fig.1、参数 Table1–3、理论带宽 | [拓扑](mi300-soc-topology.md)、[roofline](mi300-bandwidth-roofline.md) |
| P7–10 | CPC/SPI、资源、CU、Little 定律 | [dispatch](mi300-cpc-spi.md)、[occupancy](mi300-occupancy-resources.md)、[VMEM](mi300-cu-vmem.md) |
| P10–12 | TA coalescing、trace Fig.6–7、指令粒度表 | [TA](mi300-ta-coalescing.md) |
| P12–17 | TCP policy、hash、UTCL1、FIFO | [TCP](mi300-tcp-cache.md)、[swizzle](mi300-tcp-swizzle.md)、[translation](mi300-utcl-translation.md) |
| P17–19 | GL2、partition-dependent policy、仲裁效率 | [GL2](mi300-gl2-fabric.md)、[cache policy](mi300-cache-policy.md) |
| P19–25 | perfmon 方法、诊断树、资源截图 | [诊断](mi300-pattern-bandwidth-diagnosis.md) |
| P26–30 | Fig.11、Table12–14、level/多实例计数 | [PMC](mi300-pmc-records.md)、[level](mi300-level-counters.md) |

## 证据规则

整份文字已提取；11 幅编号图和14张编号表所在的21个页面已经逐图/逐表目视核对，说明见 [图像图谱](mi300-visual-atlas.md)。公式、表格和截图保留原图，不把文本提取误排当作真实表格。**原文也会出错**，见 [勘误](mi300-corrections-ledger.md)。本批没有运行硬件，不含本次实测吞吐、延迟或已验证 profiler selector。
