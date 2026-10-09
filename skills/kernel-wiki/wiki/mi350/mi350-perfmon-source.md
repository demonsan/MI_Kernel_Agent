---
{
  "id": "mi350-perfmon",
  "title": "MI350 性能监控规范：来源、覆盖与勘误",
  "type": "source",
  "arch": "mi350",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "source",
    "mi350",
    "perfmon",
    "pmc",
    "vendor-doc",
    "visual-review"
  ],
  "ip_blocks": [
    "SQ",
    "SQC",
    "LDS",
    "TA",
    "TD",
    "TCP",
    "UTCL1",
    "TCA",
    "TCC",
    "SPI",
    "CPC",
    "GRBM"
  ],
  "sources": [],
  "related": [
    "mi300-index",
    "mi350-pmc-families",
    "mi350-pmc-units-normalization",
    "mi350-pmc-compute-mfma",
    "mi350-pmc-memory-latency-tlb",
    "mi350-pmc-workflow"
  ],
  "source_kind": "vendor-doc",
  "source_locator": "references/mi300-sources/mi350-perfmon/document.json",
  "source_version": "Version 0.2；封面印 January 21, 2024（年份存在冲突，未订正）"
}
---

# MI350 性能监控规范：来源、覆盖与勘误

> **内部资料，禁止对外发布。** 本组页面仅解释 MI350 源文；不把 MI300 或 MI400 的事件、selector、实例数、带宽上限迁入。本文没有执行硬件采集，也没有验证 rocprof 绑定。

## 来源身份

| 字段 | 本地证据 |
|---|---|
| 原文件 | `MI350_perfmon_spec.pdf` |
| 文档标题 | Machine Instinct™ MI350 Performance Monitoring: Events and Metrics |
| 作者 | Xiaomin Lu |
| 版本 | Version 0.2，封面写 January 21, 2024 |
| 页数 | 32 个物理 PDF 页面；封面无印刷页码，其后印刷页 1–31 |
| SHA-256 | `fa8cf99963424f0946bb01d696fdfc4aac6f4a360c674c87f381cff016b39b90` |
| 可移植定位 | [document.json](../../references/mi300-sources/mi350-perfmon/document.json) |
| 全文与视觉审阅记录 | [text.txt](../../references/mi300-sources/mi350-perfmon/text.txt)；[visual-review.json](../../references/mi300-sources/mi350-perfmon/visual-review.json) |

封面视觉可见 **AMD Official Use Only - AMD Internal Distribution Only**，故本 wiki 的 `classification` 保持 `private`。P7 表示这些事件获准用于 ROCProf 集成、描述改写自硬件 RDL；这不是当前 profiler 已实现、已加载相应定义、已正确编程的证据。来源：[物理 P1 封面](../../references/mi300-sources/mi350-perfmon/pages/page-001.png)、[物理 P7 Introduction](../../references/mi300-sources/mi350-perfmon/pages/page-007.png)。

### 日期冲突，不替源文改年份

- [物理 P6 修订表](../../references/mi300-sources/mi350-perfmon/pages/page-006.png)：v0.1 = Sep 22, 2024；v0.2 = Jan 21, 2024。这与修订顺序不一致。
- 封面同样写 2024；本地 PDF metadata 的 creationDate/modDate 是 **2025-01-21**（见 document.json）。
- **inferred：** metadata 支持“可能是年份笔误”的假设，但不构成厂商勘误。此处不擅自把文档版本日期改成 2025。

## 页码和图像覆盖

本组引用的 **Pnn 一律是物理 PDF 页码**。P2–P32 的印刷页码 = 物理页码 − 1。例如 Figure 1 在物理 P26、印刷 P25；不能照目录数字直接引用物理页。

已读取全部 32 页文本，并用 `read_image` 实际打开全部 32 张完整页面 PNG。表格大量由文字和矢量线绘制；不能把 PDF 的 image occurrence 数当作技术图片数。每页的 AMD 标志、封面背景/水印是装饰，不计作技术图。本轮未新增高分辨率细节图。审阅结果单独存于 visual-review.json；生成的 document.json 内初始 `visual_review: pending` 未被改写。

| 物理页面 | 实质内容与视觉检查重点 | 专题入口 |
|---|---|---|
| P1–P7 | 封面/许可/目录/历史/引言；P6 日期表与内部标识 | 本页 |
| P8–P12 | 表1–8：指令、wave、LDS、ops、流水线、SQC、level、CU活动；P12开始表9 | [计算与MFMA](mi350-pmc-compute-mfma.md)、[单位与归一化](mi350-pmc-units-normalization.md) |
| P12–P16 | 表9–14：TA/TD/TCP、UTCL1、TCA、TCC；跨页单位、响应范围 | [内存、延迟与TLB](mi350-pmc-memory-latency-tlb.md) |
| P17–P20 | 表15–17：SPI pipe/queue/资源、CPC、GRBM | [计数器族](mi350-pmc-families.md)、[工作流](mi350-pmc-workflow.md) |
| P21–P24 | 表18–22：MI350增强名单；仅ID/Block/Event三列 | [计数器族与缺口](mi350-pmc-families.md) |
| P25–P28 | 附录分隔页、Figure 1、积分与派生公式、参考资料 | [Level积分公式](mi350-pmc-units-normalization.md) |
| P29–P32 | Glossary；文本漏掉的GB/GiB/MB/MiB指数公式已目视核对 | [单位与归一化](mi350-pmc-units-normalization.md) |

技术表的连续正文编号是 **1–400**；增强名单另从 **1–152** 编号。两组都有重复事件，而且增强名单中有仅列名称的项。它们是源文表行ID，不是硬件 selector；不得把 400+152 宣称为 552 个独立可采事件。对应：[P8](../../references/mi300-sources/mi350-perfmon/pages/page-008.png)、[P20](../../references/mi300-sources/mi350-perfmon/pages/page-020.png)、[P21](../../references/mi300-sources/mi350-perfmon/pages/page-021.png)、[P24](../../references/mi300-sources/mi350-perfmon/pages/page-024.png)。

## 关键矛盾与解释边界

| 项目 | 原文并列保留 | 处理方式 |
|---|---|---|
| Level公式 | [P26](../../references/mi300-sources/mi350-perfmon/pages/page-026.png)写 `I(T)=∫₀ᵀL(t)dt`；[P27](../../references/mi300-sources/mi350-perfmon/pages/page-027.png)却写 life=`L(T)/N`、occupancy=`L(T)/T` | 不默改；以 `I(T)` 为分子的量纲解释在专题中标 `inferred` |
| Scalar cache miss | [P11 表6 ID104](../../references/mi300-sources/mi350-perfmon/pages/page-011.png)的 `SQC_DCACHE_MISSES` 定义写 lookup **hits** | 名称/定义冲突，不能直接用于已确认的miss率 |
| UTCL1名称 | [P15 ID213](../../references/mi300-sources/mi350-perfmon/pages/page-015.png)写 `TCP_UTCL1_STALL_LFIFO_NO_RES`；[P24 增强ID121](../../references/mi300-sources/mi350-perfmon/pages/page-024.png)写 `..._NOT_RES` | 不自行认定等价或修正为某个profiler名 |
| TD ack名称 | [P13 ID156](../../references/mi300-sources/mi350-perfmon/pages/page-013.png)写 `TD_WRITE_ACKT_WAVEFRONT`；[P23 增强ID106](../../references/mi300-sources/mi350-perfmon/pages/page-023.png)写 `TD_write_ack_wavefront` | 保留大小写和ACKT/ack差异，绑定待核实 |
| 单位列过于粗略 | [P9](../../references/mi300-sources/mi350-perfmon/pages/page-009.png) LDS `Bytes` 实为bytes/64；[P10](../../references/mi300-sources/mi350-perfmon/pages/page-010.png) MFMA `FLOPs/IOPs` 实为ops/512；[P15](../../references/mi300-sources/mi350-perfmon/pages/page-015.png)、[P16](../../references/mi300-sources/mi350-perfmon/pages/page-016.png) 多项 `Bytes` 实为32B单位 | 同时保留Unit和Definition；不按名称或Unit列单独归一化 |
| TD load名称 | [P13 ID152](../../references/mi300-sources/mi350-perfmon/pages/page-013.png) `TD_LOAD_WAVEFRONT` 定义含 load/store/atomic | 按源定义保留范围，不把它当纯load数 |

## 尚未闭合的证据链

1. **事件语义 ≠ profiler绑定。** `SQ_*`、`TCP_*`、`TCC_*` 是源文 Event 字段；当前 MI350 rocprof 名称、selector、编程方式、运行时配置均 **UNVERIFIED**（指本源 PDF 事件名；rocprofiler-compute gfx950 瓶颈映射是另一来源，其绑定已在 MI355X 验证一次，见[瓶颈分诊](mi350-bottleneck-triage.md)，scope 限该节点与工具链）。不输出配置，不改 `data/pmc.json`，不拿 gfx1250 配置充当 MI350 权威。
2. 表18–22中的 FIFO full、duplicate miss、thrashing、hole latency 等部分项仅有名称，没有完整单位和测量端点，详见[计数器族](mi350-pmc-families.md)。
3. 本源没有逐事件给出物理实例数、完整实例归约、溢出/饱和规则、所有计数器槽位预算或时钟跨域换算。不能补入 MI400 资料的数值。
4. [物理 P28 References](../../references/mi300-sources/mi350-perfmon/pages/page-028.png)列出内部 regspec、MI300 TPL、MI350 Mini PRS/SP MAS及计数器表；本轮**没有访问网络或这些共享路径**，不声称完成交叉核验。

## 导航

- [MI300资料总索引（MI350独立分区）](../mi300/mi300-index.md)
- [MI350计数器族与事件状态](mi350-pmc-families.md)
- [单位、归一化与派生指标](mi350-pmc-units-normalization.md)
- [计算、MFMA与wave活动](mi350-pmc-compute-mfma.md)
- [内存、延迟与TLB事件](mi350-pmc-memory-latency-tlb.md)
- [采集规划、聚合与解释边界](mi350-pmc-workflow.md)
