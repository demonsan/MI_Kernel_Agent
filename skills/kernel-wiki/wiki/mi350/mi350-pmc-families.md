---
{
  "id": "mi350-pmc-families",
  "title": "MI350 PMC计数器族、事件目录与未验证绑定",
  "type": "counter",
  "arch": "mi350",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "mi350",
    "pmc",
    "counter-family",
    "event-name",
    "unverified-binding",
    "coverage"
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
  "sources": [
    "mi350-perfmon"
  ],
  "related": [
    "mi300-index",
    "mi350-perfmon",
    "mi350-pmc-units-normalization",
    "mi350-pmc-compute-mfma",
    "mi350-pmc-memory-latency-tlb",
    "mi350-pmc-workflow"
  ]
}
---

# MI350 PMC计数器族、事件目录与未验证绑定

> 本页按 MI350 原规范组织事件，证据为 `source-reported`。下列名称是 **source event names**，不是本环境已验证的 rocprof binding。selector、运行时定义、实例布局均 **UNVERIFIED**；不生成配置。（另一来源的 rocprofiler-compute gfx950 计数器名已在 MI355X 验证一次，见[瓶颈分诊](mi350-bottleneck-triage.md)，scope 限该节点与工具链；本页 PDF 源事件名不在其列。）

来源：[MI350规范登记与勘误](mi350-perfmon-source.md)。本页不是 `data/pmc.json` 的扩展，也不使用 MI400/gfx1250 counter config。源章节将 TA/TD/TCP/UTCL1 放在“GL1”下，将 TCA/TCC 放在“GL2”下；[P30术语表](../../references/mi300-sources/mi350-perfmon/pages/page-030.png)称 TCP 为 vector L1、TCC 为 L2。此处保留该源命名，不据相似名字推导 MI400 的缓存拓扑。

## 1. 正文事件族：表1–17、源行ID 1–400

下表中的 ID 仅用于原文定位；**不能作为 selector 编码**。Unit要结合Definition，尤其 `#` 可能是指令、请求、wave或累积inflight，绝非一种可互换的单位。

| 源表 / ID | 范围和代表事件 | 实际观察对象、单位条件 | 物理页 |
|---|---|---|---|
| 表1 / 1–44 | `SQ_INSTS`、`SQ_INSTS_VALU`、各dtype/VMEM/LDS/SALU/SMEM/FLAT等 | issued指令；`SQ_INSTS_VSKIPPED`单列skipped；VMEM读写包括FLAT，分类并不保证互斥 | [P8](../../references/mi300-sources/mi350-perfmon/pages/page-008.png)、[P9](../../references/mi300-sources/mi350-perfmon/pages/page-009.png) |
| 表2 / 45–53 | `SQ_WAVES`、`SQ_ITEMS`、`SQ_WAVES_LT_64`等 | 送到SQ的waves、有效threads及保存/恢复wave；LT阈值嵌套 | [P9](../../references/mi300-sources/mi350-perfmon/pages/page-009.png) |
| 表3 / 54–62 | LDS load/store/atomic BANDWIDTH；`SQ_LDS_BANK_CONFLICT` | traffic为bytes/64；bank/address/unaligned stall为cycles；memory violation为threads | [P9](../../references/mi300-sources/mi350-perfmon/pages/page-009.png) |
| 表4 / 63–77 | `SQ_INSTS_VALU_MFMA_MOPS_*`、`SQ_INSTS_VALU_FLOPS_FP*`、`SQ_INSTS_VALU_IOPS` | MFMA add或mul操作数/512；非矩阵VALU操作数另列 | [P10](../../references/mi300-sources/mi350-perfmon/pages/page-010.png) |
| 表5 / 78–96 | `SQ_WAVE_CYCLES`、wait/active/inst cycles、MFMA busy/coexec | 前组Qcycles；MFMA busy/coexec为cycles；`SQ_THREAD_CYCLES_VALU`具有active-thread加权 | [P10](../../references/mi300-sources/mi350-perfmon/pages/page-010.png)、[P11](../../references/mi300-sources/mi350-perfmon/pages/page-011.png) |
| 表6 / 97–117 | SQ/SQC fetch，icache/dcache req/hit/miss、SQC→L2请求及stall | SQ与SQC端点不同；`SQ_INSTS_SMEM_NORM`明确用于SMEM latency；dcache miss定义存在冲突 | [P11](../../references/mi300-sources/mi350-perfmon/pages/page-011.png) |
| 表7 / 118–124 | `SQ_ACCUM_PREV`、`SQ_ACCUM_PREV_HIRES`、`SQ_LEVEL_WAVES`及IFETCH/VMEM/SMEM/LDS level | level为inflight快照；配对accumulator按每4cycle或每cycle累积 | [P12](../../references/mi300-sources/mi350-perfmon/pages/page-012.png) |
| 表8 / 125–128 | `SQ_CYCLES`、`SQ_BUSY_CYCLES`、`SQ_BUSY_CU_CYCLES`、`SQ_EVENTS` | free-running SQ cycles、执行waves的SQ busy、各CU busy QCycles及events | [P12](../../references/mi300-sources/mi350-perfmon/pages/page-012.png) |
| 表9 / 129–148 | TA busy、buffer/flat/coalescing、TA→TCP/TD stall、read-to-LDS | `WAVEFRONTS`在这里定义为指令数；memory-access及bus-stall为cycles | [P12](../../references/mi300-sources/mi350-perfmon/pages/page-012.png)、[P13](../../references/mi300-sources/mi350-perfmon/pages/page-013.png) |
| 表10 / 149–156 | TD busy、TC/SPI stall、load/store/atomic/coalescable、write ack | busy包含processing **or waiting for data**；LOAD名称对应load/store/atomic指令总范围 | [P13](../../references/mi300-sources/mi350-perfmon/pages/page-013.png) |
| 表11 / 157–203 | TCP gate/busy、FIFO/tag stall、TA输入请求、cache accesses/miss、TCC请求与latency | 区分指令、TA请求、cache-line access、TCC请求及response cycles；NC/UC/CC/RW策略另列 | [P13](../../references/mi300-sources/mi350-perfmon/pages/page-013.png)、[P14](../../references/mi300-sources/mi350-perfmon/pages/page-014.png) |
| 表12 / 204–216 | TCP_UTCL1 request/hit/miss、permission、miss-under-miss、inflight与stall | lookup请求、各局部等待cycles、累积inflight；不要统称“TLB miss penalty” | [P14](../../references/mi300-sources/mi350-perfmon/pages/page-014.png)、[P15](../../references/mi300-sources/mi350-perfmon/pages/page-015.png) |
| 表13 / 217–218 | `TCA_CYCLE`、`TCA_BUSY` | TCC arbiter free-running / processing-request cycles | [P15](../../references/mi300-sources/mi350-perfmon/pages/page-015.png) |
| 表14 / 219–280 | TCC cycles/busy、sectors、cache policy、hit/miss、EA traffic/credits/levels | sectors为32B单位；EA请求与EA流量单位不同；区分DRAM/GMI/IO | [P15](../../references/mi300-sources/mi350-perfmon/pages/page-015.png)、[P16](../../references/mi300-sources/mi350-perfmon/pages/page-016.png) |
| 表15 / 281–361 | SPI CS0–CS3/CSN、资源分配、pipe/queue occupancy、SGPR/VGPR初始化 | cycles、累计SIMDs/CUs、wave occupancy混合；CSN默认pipe0 | [P17](../../references/mi300-sources/mi350-perfmon/pages/page-017.png)、[P18](../../references/mi300-sources/mi350-perfmon/pages/page-018.png)、[P19](../../references/mi300-sources/mi350-perfmon/pages/page-019.png) |
| 表16 / 362–389 | CPC ADC、TC/UTCL2接口、向SPI发送TG、同步FIFO、CANE | cycles与WG/dispatch事件分开；有multi-xcc模式和master-XCD条件 | [P19](../../references/mi300-sources/mi350-perfmon/pages/page-019.png) |
| 表17 / 390–400 | `GRBM_COUNT`、`GRBM_GUI_ACTIVE`及各block busy | free-running GPU cycles与pending-request busy cycles，不是带宽或独立时间片 | [P19](../../references/mi300-sources/mi350-perfmon/pages/page-019.png)、[P20](../../references/mi300-sources/mi350-perfmon/pages/page-020.png) |

## 2. MI350增强名单：不要误读为另一套独立计数器

[表18–19，P21](../../references/mi300-sources/mi350-perfmon/pages/page-021.png)从ID1重新编号，仅有 **ID / Block / Event**。后续 [P22](../../references/mi300-sources/mi350-perfmon/pages/page-022.png)、[P23](../../references/mi300-sources/mi350-perfmon/pages/page-023.png)、[P24](../../references/mi300-sources/mi350-perfmon/pages/page-024.png)继续至ID152。

| 增强表 | 增强行ID | 内容重点 |
|---|---|---|
| 表18 CPC | 1–17 | ADC/multi-XCC、TG dispatch、SPI backpressure、sync/CANE |
| 表19 SPI | 18–80 | 四pipe窗口/忙碌/launch，pipe×queue occupancy，VGPR bus初始化 |
| 表20 SQ | 81–103 | F6F4 MFMA/MOPS、VALU2、LDS分项、VALU ops、FIFO full、duplicate miss |
| 表21 TA/TD/TCP | 104–131 | read-to-LDS、TD traffic/ack、TCP FIFO/UTCL1/latency |
| 表22 TCC | 132–152 | sectors、bypass、FIFO、EA尺寸及目的地流量 |

这些清单包含已在第2章定义的名称，也包含第2章未解释的名称。因此“源文称MI350增强项”只说明名单归属，**不证明相对于MI300每一项都新造，也不证明已在任一rocprof版本落地**。

### 仅有名称、尚无完整定义的项

以下名称在增强表可读，但不能靠名字推断 raw unit、counter mode 或测量端点：

- P23 表20：`SQ_LDS_DATA_FIFO_FULL`、`SQ_LDS_CMD_FIFO_FULL`、`SQ_VMEM_TA_ADDR_FIFO_FULL`、`SQ_VMEM_TA_CMD_FIFO_FULL`、`SQ_VMEM_WR_TA_DATA_FIFO_FULL`、`SQC_ICACHE_MISSES_DUPLICATE`、`SQC_DCACHE_MISSES_DUPLICATE`。
- P23 表21：`TD_td_sp_traffic`、`TCP_TCP_TA_ADDR_STALL_CYCLES`、`TCP_TCP_TA_DATA_STALL_CYCLES`、`TCP_UTCL1_THRASHING_STALL`。
- P24 表21：`TCP_TCC_WRITE_REQ_HOLE_LATENCY`。

以上来源均为[物理P23](../../references/mi300-sources/mi350-perfmon/pages/page-023.png)及[物理P24](../../references/mi300-sources/mi350-perfmon/pages/page-024.png)。这里说“仅有名称”指**本次审阅的这份PDF**，不是断言厂商其他regspec不存在定义。

另有两个不自动合并的拼写对：`TD_WRITE_ACKT_WAVEFRONT`（P13）/`TD_write_ack_wavefront`（P23），以及 `TCP_UTCL1_STALL_LFIFO_NO_RES`（P15）/`TCP_UTCL1_STALL_LFIFO_NOT_RES`（P24）。TA的 `TA_BUFFER_ATOMMIC_WAVEFRONTS`（P12）也按源拼写保留，不静默改成“ATOMIC”。

## 3. 事件证据分层

| 状态 | 此处能做的事 | 此处不能做的事 |
|---|---|---|
| 源定义存在 | 按原文记录名称、Unit、Definition、表ID、物理页 | 把表ID当selector，或把局部语义当全GPU聚合 |
| 源名单存在但定义缺失 | 记录name-only与待补证项 | 按“STALL”“LATENCY”猜单位、平均方式或硬件编码 |
| profiler binding **UNVERIFIED** | 提出所需MI350运行时事件清单/配置/版本等证据 | 输出可执行rocprof配置；引用gfx1250配置补洞 |
| 未硬件采集 | 给出带 `inferred` 标签的分析假设和采集要求 | 声称带宽、延迟、占用率已经测得 |

**inferred：** 最稳妥的目录检索顺序是“目标层级→原始量纲→端点/实例→归一化条件”，而非从名字里找BW、MISS、FULL就套百分比。实例数量、同时采样预算、实际selector和聚合映射要由后续MI350绑定证据提供，本源目录不能代替它们。

## 导航

[来源与勘误](mi350-perfmon-source.md) · [单位与派生指标](mi350-pmc-units-normalization.md) · [计算与MFMA](mi350-pmc-compute-mfma.md) · [内存/延迟/TLB](mi350-pmc-memory-latency-tlb.md) · [工作流](mi350-pmc-workflow.md) · [MI300资料总索引](../mi300/mi300-index.md)
