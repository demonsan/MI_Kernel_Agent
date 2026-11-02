---
{
  "id": "mi300-index",
  "title": "MI300 Wiki — 架构、带宽、图像证据与 MI350 对照",
  "type": "technique",
  "arch": "mi300",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "mi300",
    "index",
    "bandwidth",
    "architecture",
    "图片",
    "wiki"
  ],
  "ip_blocks": [],
  "sources": [
    "mi300-bandwidth-source",
    "mi350-architecture",
    "mi350-perfmon",
    "cdna4-isa"
  ],
  "related": [
    "mi300-sources-registry",
    "mi300-corrections-ledger",
    "mi300-visual-atlas",
    "mi350-index"
  ]
}
---

# MI300 Wiki — 架构、带宽、图像证据与 MI350 对照

## 从这里开始

本知识包解析用户提供的 `mi355/` 四份PDF，沿用MI400 wiki的 **JSON frontmatter、hardware/instruction/counter/pattern/source分类、来源页、证据等级、交叉链接与CLI检索**。内容用中文解释并保留英文IP/事件/助记符以便搜索。

**不是把MI400文章换型号。** MI300主区基于 `mi300_gpu_bandwidth.pdf`；另三份属于MI350/CDNA4，放在独立 `wiki/mi350/`。共享方法不代表共享硬件数值，尤其不把wave32、TDM、WMMA、gfx1250 counter绑定迁到这里。

### 必读边界

- [来源注册表](mi300-sources-registry.md)：四份文件、版本、页码和代际差异。
- [来源冲突/勘误](mi300-corrections-ledger.md)：不能直接套用的数字/公式。
- [图片解析图谱](mi300-visual-atlas.md)：MI300的11幅图、14张表，含trace/资源截图的可检索解读。
- [Omniperf 2.0.1 性能模型对照](../common/omniperf-201-mi300-mi350-comparison.md)：旧 MI50/MI100/MI2XX 页面与 MI300/MI350 独立资料逐项对照；**不可直接移植旧缓存行、LDS、PMC 指标**。
- [证据目录与解析方法](../../references/mi300-sources/README.md)：722页完整文字与整页图像、逐页审核状态。

## MI300 主知识导航

| 主题 | 页面 | 典型问题 |
|---|---|---|
| 来源 | [Bandwidth原文](mi300-bandwidth-source.md) | 哪份文档、哪个版本、哪一页？ |
| 拓扑 | [SoC / CU / Cache](mi300-soc-topology.md) | AID/XCD/SE/CU各在哪一层？ |
| Roofline | [分层理论带宽](mi300-bandwidth-roofline.md) | 64B/cycle与5.12TB/s怎样区分？ |
| 前端 | [CPC / SPI](mi300-cpc-spi.md) | 小workgroup和短wave为何限速？ |
| 资源 | [Occupancy](mi300-occupancy-resources.md) | Arch+AccumVGPR与LDS怎样共同限制驻留？ |
| 执行 | [CU / SQ / VMEM](mi300-cu-vmem.md) | issue rate、wave life与内存并发是什么关系？ |
| 指令粒度 | [TA coalescing](mi300-ta-coalescing.md) | x2为何32B/cycle、x4为何可达64？ |
| L1 | [TCP / LFIFO](mi300-tcp-cache.md) | 704 entries能隐藏多少请求？ |
| 地址布局 | [Tagram swizzle](mi300-tcp-swizzle.md) | stride如何导致cache-set热点？ |
| 翻译 | [UTCL1 / UTCL2](mi300-utcl-translation.md) | TLB高命中为何仍有回压？ |
| L2/Fabric | [GL2 / TCC / EA](mi300-gl2-fabric.md) | 仲裁效率、返回路径与HBM如何区分？ |
| 缓存策略 | [Policy / scope / partition](mi300-cache-policy.md) | Temporal/NT与CPX/SPX怎样改变行为？ |
| 计数器 | [PMC记录与流量公式](mi300-pmc-records.md) | 名字带BW为什么单位是Bytes？ |
| 积分测量 | [Level counters](mi300-level-counters.md) | 瞬时level、累计面积、平均latency怎样换算？ |
| 优化模式 | [带宽诊断](mi300-pattern-bandwidth-diagnosis.md) | 如何沿回压链找到可验证的优化假设？ |

## MI350 / CDNA4 补充区（不可当MI300事实）

[MI350导航](../mi350/mi350-index.md) · [GFXIP架构来源](../mi350/mi350-architecture-source.md) · [Perfmon来源](../mi350/mi350-perfmon-source.md) · [CDNA4 ISA来源](../mi350/cdna4-isa-source.md)

架构文档内部称MI350为CDNA3.5/GFX9.5；独立ISA封面称CDNA4，图中又残留“MI300 Series Processor”。按来源保留名称、版本与冲突，**不以单一图内标签证明型号等价**。

## 检索示例

以下在 `MI_Kernel_Agent/skills/kernel-wiki/` 执行：

    python scripts/query.py "bandwidth" --arch mi300 --json
    python scripts/query.py "coalescing" --arch mi300 --json
    python scripts/query.py "MFMA" --arch mi350 --json
    python scripts/get_page.py mi300-ta-coalescing --follow-sources
    python scripts/validate.py
    python scripts/audit_mi300_sources.py

`query.py` 搜索wiki概念页，不等于全文检索608页ISA的全部opcode。查完整原文从各source的 `page-index.md`、`text.txt` 和同号PNG进入。

构建校验与覆盖明细见 [验收记录](../../references/mi300-sources/VALIDATION.md)。

## 能做与不能做

本次交付是**可检索文档知识库**；四份PDF的摄取本身没有运行GPU测试（例外：[MI350 瓶颈分诊](../mi350/mi350-bottleneck-triage.md)所用的 rocprofv3 绑定与 pass 分组来自 stage0-pmc-calib-20260928，MI355X job 7272，scope 仅限该节点与工具链）。未提供MI300完整ISA/Shader Programming Guide，所以没有伪造完整opcode、MFMA latency、hazard或selector表。原图保留全部页面，但只有审阅台账列明的页面声称经过视觉核读。现有MI450 profiling脚本和MI400 analyzer rule pack仍然保持原作用域；新wiki不自动赋予其MI300/MI350采集/分析支持。
