---
{
  "id": "mi350-pmc-memory-latency-tlb",
  "title": "MI350内存、缓存、延迟与UTCL1事件语义",
  "type": "counter",
  "arch": "mi350",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "mi350",
    "pmc",
    "memory",
    "cache",
    "latency",
    "tlb",
    "utcl1",
    "tcp",
    "tcc",
    "traffic"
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
    "EA"
  ],
  "sources": [
    "mi350-perfmon"
  ],
  "related": [
    "mi300-index",
    "mi350-perfmon",
    "mi350-pmc-families",
    "mi350-pmc-units-normalization",
    "mi350-pmc-compute-mfma",
    "mi350-pmc-workflow"
  ]
}
---

# MI350内存、缓存、延迟与UTCL1事件语义

> 本页按[MI350规范](mi350-perfmon-source.md)的端点和Definition解释，事实为 `source-reported`。诊断与公式建议均标 **inferred**。source event name可见不等于rocprof可用；binding/selector **UNVERIFIED**（指本页 PDF 源事件名；rocprofiler-compute gfx950 瓶颈映射的绑定已在 MI355X 验证一次，见[瓶颈分诊](mi350-bottleneck-triage.md)，scope 限该节点与工具链），本文不输出配置、不声称实测。

## 1. 先固定观察面：同一次访存可有多种计数

| 观察面 | 代表事件及原义 | 来源 |
|---|---|---|
| SQ发射 | `SQ_INSTS_VMEM_RD/WR`（包括FLAT）、`SQ_INSTS_SMEM`、`SQ_INSTS_LDS_*`计issued instructions | [P8 表1](../../references/mi300-sources/mi350-perfmon/pages/page-008.png) |
| TA处理 | `TA_TOTAL_WAVEFRONTS`计TA处理的instructions；buffer/flat读写、coalescing、read-to-LDS分项 | [P12 表9](../../references/mi300-sources/mi350-perfmon/pages/page-012.png)、[P13](../../references/mi300-sources/mi350-perfmon/pages/page-013.png) |
| TD处理/返回 | `TD_LOAD_WAVEFRONT`的定义含load/store/atomic；`TD_WRITE_ACKT_WAVEFRONT`计store返回SQ的ACK | [P13 表10](../../references/mi300-sources/mi350-perfmon/pages/page-013.png) |
| TCP接收TA请求 | `TCP_TOTAL_ACCESSES`、`TCP_TOTAL_READ/WRITE/ATOMIC_WITH_RET/ATOMIC_WITHOUT_RET` | [P13 表11 ID170–174](../../references/mi300-sources/mi350-perfmon/pages/page-013.png) |
| TCP处理指令 | `TCP_TA_TCP_STATE_READ`定义为TCP处理的memory-access instructions，不能按READ字样当纯read流量 | [P13 ID168](../../references/mi300-sources/mi350-perfmon/pages/page-013.png) |
| TCP cache-line访问 | `TCP_TOTAL_CACHE_ACCESSES`与`TCP_CACHE_MISS`；另有tagram0–3发出的L2 requests | [P14 ID179–184](../../references/mi300-sources/mi350-perfmon/pages/page-014.png) |
| TCP向TCC请求 | `TCP_TCC_READ_REQ/WRITE_REQ`、两种atomic，以及NC/UC/CC/RW策略分类 | [P14 ID188–203](../../references/mi300-sources/mi350-perfmon/pages/page-014.png) |
| TCC各client请求与32B流量 | `TCC_REQ`从all clients接收requests；`TCC_*_SECTORS`按32-byte单位计traffic | [P15 表14](../../references/mi300-sources/mi350-perfmon/pages/page-015.png) |
| TCC↔EA/目的地 | EA请求尺寸、DRAM/GMI/IO读写/atomic流量、credit stall、inflight累积 | [P16 表14续](../../references/mi300-sources/mi350-perfmon/pages/page-016.png) |

**inferred：** 这些量不是互斥账本。一个instruction可形成多个request/cache-line accesses，也可经coalescing改变数量。跨层直接相减，或将TCP和TCC流量相加称“内存总流量”，没有充分语义依据；`WAVEFRONTS`在TA/TD表中也不表示新dispatch wave数。

## 2. SQ/SQC指令与标量cache：端点不可换

[物理P11 表6](../../references/mi300-sources/mi350-perfmon/pages/page-011.png)将以下项分开：

- `SQ_IFETCH`：**measured from SQ** 的instruction-fetch requests。
- `SQC_ICACHE_REQ`：**measured from SQC** 的instruction-fetch requests；另列icache hits/misses。
- `SQC_DCACHE_REQ`：scalar-data-cache lookups；`SQ_INSTS_SMEM_NORM`：**normalized scalar-data-cache requests, used for SMEM latency measurement**。
- `SQC_DCACHE_REQ_READ_1/2/4/8/16`：dword×1/2/4/8/16 requests；DW在[P30](../../references/mi300-sources/mi350-perfmon/pages/page-030.png)定义为32-bit。
- `SQC_TC_REQ`及`SQC_TC_INST_REQ`、DATA_READ/WRITE/ATOMIC_REQ：instruction/constant cache向L2发出的请求分项。
- `SQC_DCACHE_INPUT_VALID_READYB`：SQ→scalar data cache被stall的cycles；`SQC_TC_STALL`：SQC→L2请求被stall的cycles。

**源内矛盾：** `SQC_DCACHE_MISSES`（ID104）的Definition原样是“# of scalar data cache lookup **hits**”，与名字冲突；相邻`SQC_DCACHE_HITS`也写hits。图像确认不是抽取错行。不擅自纠正为misses，也不据此发布“已验证dcache miss率”。

**inferred：** 即使IFETCH或SMEM最终目标相关，SQ入口、SQC lookup和L2请求发生数仍不能互换。尤其不能用普通`SQ_INSTS_SMEM`或`SQC_DCACHE_REQ`无条件替代专用于latency的NORM项。SQC duplicate misses增强项见[P23表20](../../references/mi300-sources/mi350-perfmon/pages/page-023.png)，仅列名称而未给duplicate抑制/计数语义，不能猜它与misses的加减关系。

## 3. TA/TD/TCP局部阻塞表达的是方向

### TA / TD

- TA busy为`TA_TA_BUSY`；buffer accesses cycles、coalesced read/write cycles分别列出。`TA_ADDR_STALLED_BY_TC_CYCLES`与`TA_DATA_STALLED_BY_TC_CYCLES`表示地址/数据总线被TCP阻塞；`TA_ADDR_STALLED_BY_TD_CYCLES`表示被TD阻塞。[P12表9](../../references/mi300-sources/mi350-perfmon/pages/page-012.png)
- `TA_BUFFER_READ_LDS_WAVEFRONTS`、`TA_FLAT_READ_LDS_WAVEFRONTS`是destined for LDS的read instructions；不是LDS执行次数或LDS端实际字节量。[P13表9续](../../references/mi300-sources/mi350-perfmon/pages/page-013.png)
- `TD_TD_BUSY`包括processing **或 waiting for data**；`TD_TC_STALL`是等待TC data；`TD_SPI_STALL`因SPI访问VGPR而stall。[P13表10](../../references/mi300-sources/mi350-perfmon/pages/page-013.png)

### TCP

[P13表11](../../references/mi300-sources/mi350-perfmon/pages/page-013.png)定义：

| 事件 | 原定义中的局部条件 |
|---|---|
| `TCP_GATE_EN1` / `TCP_GATE_EN2` | free-running cycles / TCP处理pending requests的cycles |
| `TCP_TD_TCP_STALL_CYCLES` / `TCP_TCR_TCP_STALL_CYCLES` | TCP被TD / TCR阻塞 |
| `TCP_READ_TAGCONFLICT_STALL_CYCLES`、WRITE、ATOMIC对应项 | tagram相应操作因conflict停顿 |
| `TCP_LFIFO_STALL_CYCLES` | latency FIFO full |
| `TCP_RFIFO_STALL_CYCLES` | TCP→TCC请求被Request FIFO阻塞 |
| `TCP_TCR_RDRET_STALL` | cache writes被TCR read return阻塞 |
| `TCP_PENDING_STALL_CYCLES` | tagram等待TCC数据而stall |

**inferred：** 可以据这些谓词提出“TCP内部缓冲/返回路径存在压力”的假设，但一个满FIFO事件既可能是下游慢的结果，也可能是突发供给的结果。局部stall不证明整个kernel在该block耗时相同比例，也不证明端到端瓶颈。busy可能含等待，不能直接称有效数据搬运利用率。

## 4. 延迟：完成什么、包含哪些请求，必须保留

[物理P14 表11 ID185–191](../../references/mi300-sources/mi350-perfmon/pages/page-014.png)给出：

| 延迟源事件 | Unit | Definition的范围 | 候选分母的约束（inferred） |
|---|---|---|---|
| `TCP_TCP_LATENCY` | Cycles | complete memory-access instructions所需cycles | 候选发生量必须是同TCP instruction完成口径；`TCP_TA_TCP_STATE_READ`虽计处理的instructions，但起止边界仍需验证 |
| `TCP_TCC_READ_REQ_LATENCY` | Cycles | 得到TCC cache-read response的cycles，**包括reads和atomics with return** | 不得遗漏with-return atomic；需核实read与atomic计数是否分离、窗口是否一致 |
| `TCP_TCC_WRITE_REQ_LATENCY` | Cycles | 得到TCC cache-write response的cycles，**包括writes和atomics without return** | 不得遗漏without-return atomic；需核实write/atomic是否有包含关系与响应匹配 |

**inferred：** 这些LATENCY项不是直接给出的平均延迟值。正文没有完整起始/结束握手、并发累积节拍及分母配方；不能把字段的数值原封不动报告为“每次访存延迟”。例如将read latency除以`TCP_TCC_READ_REQ`可能忽略atomic-with-return。只有确认分项互斥且完整时，`READ_REQ + ATOMIC_WITH_RET_REQ`才是可检验的候选发生量；这不是本页批准执行的metric公式。

**测量端点上限：** 源文明确TCP/TCC response边界，不足以证明测得从SQ issue到VGPR可用的端到端load latency，更不是纯DRAM service latency。写response也不能在未核验一致性/确认协议前解释为“数据已持久落入HBM”。

[P24增强表21](../../references/mi300-sources/mi350-perfmon/pages/page-024.png)的`TCP_TCC_WRITE_REQ_HOLE_LATENCY`仅有名称，没有Unit或Definition；禁止按“hole”猜某个时间区间再从write latency中减去。

## 5. UTCL1/TLB：miss、miss-under-miss、等待资源不是同一指标

来源：[物理P14表12](../../references/mi300-sources/mi350-perfmon/pages/page-014.png)、[物理P15续表](../../references/mi300-sources/mi350-perfmon/pages/page-015.png)。

| 源事件 | 原定义 |
|---|---|
| `TCP_UTCL1_REQUEST` | UTCL1 lookup requests |
| `TCP_UTCL1_TRANSLATION_HIT / TRANSLATION_MISS` | lookup hits / misses |
| `TCP_UTCL1_PERMISSION_MISS` | 因permission mismatch的lookup misses |
| `TCP_UTCL1_TRANSLATION_MISS_UNDER_MISS` | lookup misses under miss |
| `TCP_UTCL1_STALL_INFLIGHT_MAX` | 某cacheline达到max inflight requests引起lookup stall cycles |
| `TCP_UTCL1_STALL_LRU_INFLIGHT` | 所有cachelines都被使用引起lookup stall cycles |
| `TCP_UTCL1_STALL_MULTI_MISS` | arbitrated multiple misses引起lookup stall cycles |
| `TCP_UTCL1_LFIFO_FULL` | latency-hiding FIFO满的cycles |
| `TCP_UTCL1_STALL_LFIFO_NO_RES` | no resident pages、等待UTCL2 return时stall cycles |
| `TCP_UTCL1_STALL_UTCL2_REQ_OUT_OF_CREDITS` | UTCL2 backpressure造成stall cycles |
| `TCP_CLIENT_UTCL1_INFLIGHT` | accumulated inflight UTCL1 requests（Unit列为#） |
| `TCP_UTCL1_SERIALIZATION_STALL` | lookup requests serialized的cycles |

**inferred：** miss分类可能有包含关系，不能直接把permission、under-miss与translation miss相加；source未给出完整互斥性证明。`TCP_CLIENT_UTCL1_INFLIGHT`是累积而非瞬时并发，但源表没有其采样间隔和起止端点；不能只看Unit为#就用作普通request count，也不能机械复制SQ的配对规则。

增强表出现`TCP_UTCL1_THRASHING_STALL`（[P23](../../references/mi300-sources/mi350-perfmon/pages/page-023.png)）但没有完整定义；`...LFIFO_NOT_RES`（[P24](../../references/mi300-sources/mi350-perfmon/pages/page-024.png)）与定义章的`...LFIFO_NO_RES`拼写不同。这两处均保留待核，不把它们包装为已经验证的alias。

## 6. TCA / TCC / EA：cache流量不等于HBM流量

[P15表13–14](../../references/mi300-sources/mi350-perfmon/pages/page-015.png)定义：

- `TCA_CYCLE`与`TCA_BUSY`观察TCC arbiter free-running / processing-request cycles；`TCC_CYCLE`、`TCC_BUSY`观察TCC自身。
- `TCC_REQ`来自**all clients**，另列streaming/bypass/NC/UC/CC/RW、probe、read/write/atomic。
- `TCC_MISS`明确 **UC reads count as misses**。因此“miss”不等于只由cache容量或工作集造成的失效。
- `TCC_WRITEBACK`计写回main memory的cache lines，定义明确含dirty-line writeback和**uncached write/atomic requests**。不能全部归因于dirty eviction。
- `TCC_READ/WRITE/ATOMIC_SECTORS`为32B单位；`TCC_LATENCY_FIFO_FULL`与`TCC_SRC_FIFO_FULL`是cycles，后者是source write-data FIFO。

[P16续表](../../references/mi300-sources/mi350-perfmon/pages/page-016.png)继续区分：

| 项目 | 关键语义 |
|---|---|
| EA写请求与stall | `TCC_EA0_WRREQ`、`...WRREQ_64B`是请求；WRREQ_STALL及IO/GMI/DRAM credit stall为cycles；TOO_MANY_EA_WRREQS表示达到最大pending写请求 |
| EA读请求 | `TCC_EA0_RDREQ`与32/64/128B尺寸分项为请求数；RD_UNCACHED_32B为32B单位流量 |
| EA在途累积 | `TCC_EA0_WRREQ_LEVEL`、`...ATOMIC_LEVEL`、`...RDREQ_LEVEL`定义为accumulated inflight，不是普通事件次数 |
| TCC内部压力 | `TCC_TAG_STALL`为TCC pipeline stall；`TCC_IB_REQ`为input-buffer请求；`TCC_IB_STALL`为input buffer被TCC pipeline阻塞 |
| 驱逐/写回原因 | NORMAL_WRITEBACK / NORMAL_EVICT与ALL_TC_OP_WB_WRITEBACK / ALL_TC_OP_INV_EVICT区分normal与shader/CP命令引起的行为 |
| DRAM请求 | `TCC_EA0_RDREQ_DRAM`为DRAM读；`...WRREQ_DRAM`含write **or atomic**；WRITE_DRAM和ATOMIC_DRAM另列 |
| 目的地流量 | DRAM/GMI/IO各有读32B流量、写32B流量、atomic32B流量；不要以请求总数代替字节量 |

**inferred：** “EA0”“DRAM”“GMI”“IO”只保留源标签。该表未给出当前GPU分区的所有EA实例，也未提供目的地到本地HBM、远端GPU、host或PCIe的完整映射，不能由这些名字直接生成拓扑归因。若要观察HBM瓶颈，至少需要目的地确认、字节归一化、时间、实例聚合，以及对应硬件上限证据；本页不提供未验证的峰值数值。

## 7. 实用诊断组合（inferred）

- **缓存失效率假设：** 先固定TCP cache-line或TCC request对象，检查UC/bypass/atomic覆盖，再谈hit/miss比率。SQC dcache miss定义冲突未解决时停止该比率。
- **返回路径压力假设：** 同看TCP_TCR_RDRET_STALL、TD等待/写回端与TCC响应范围；不能只见TCP busy高就叫“L1带宽饱和”。
- **翻译压力假设：** 将translation miss、under-miss、LFIFO/inflight/UTCL2-credit等按类别比较，避免把缺页、容量、权限和队列饱和混为一因。
- **下游压力假设：** 按DRAM/GMI/IO目的地、读/写/atomic和credit stall分开；同时保证时间窗口及实例一致，跨pass相关性不是因果结论。

## 导航

[来源与勘误](mi350-perfmon-source.md) · [事件族](mi350-pmc-families.md) · [单位/Level/聚合](mi350-pmc-units-normalization.md) · [计算与MFMA](mi350-pmc-compute-mfma.md) · [工作流](mi350-pmc-workflow.md) · [MI300资料总索引](../mi300/mi300-index.md)
