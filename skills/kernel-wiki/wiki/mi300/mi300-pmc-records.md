---
{
  "id": "mi300-pmc-records",
  "title": "MI300 PMC 事件、流量公式与采样约束",
  "type": "counter",
  "arch": "mi300",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "PMC",
    "perfmon",
    "unbound",
    "metrics",
    "bytes",
    "计数器"
  ],
  "ip_blocks": [
    "GRBM",
    "SQ",
    "TA",
    "TCP",
    "TCC",
    "SPI"
  ],
  "sources": [
    "mi300-bandwidth-source"
  ],
  "related": [
    "mi300-level-counters",
    "mi300-pattern-bandwidth-diagnosis",
    "mi300-corrections-ledger"
  ]
}
---

# MI300 PMC 事件、流量公式与采样约束

## 状态：文档事件已转录，运行时绑定未验证

BW P27 Table12有66行、64个不同事件名（SQ_WAIT_INST_VMEM与TCP_TCC_READ_REQ各重复一行）；P28 Table13有42个metric。机器可读原始记录：

- [events.json](../../references/mi300-sources/mi300-bandwidth/events.json)：逐行保留source_event_name、原unit/definition；**event_name=null、selector=null、binding_status=unbound、programming_verified=false**。
- [metrics.json](../../references/mi300-sources/mi300-bandwidth/metrics.json)：原公式字符串，不是可执行rule pack。
- [Table12图](../../references/mi300-sources/mi300-bandwidth/pages/page-027.png)、[Table13图](../../references/mi300-sources/mi300-bandwidth/pages/page-028.png)。

**不把这些行装进现有MI400 data/pmc.json，不生成rocprof配置，不复用gfx1250 config.yaml。** 先在目标GPU/ROCm版本枚举事件并保存实际加载的定义和programming信息；文档名存在不代表当前驱动可采样。

## 按诊断边界检索

| 边界 | 源事件例 | 应回答的问题 |
|---|---|---|
| 时钟 | GRBM_GUI_ACTIVE；P28 GRBM_GUI_COUNT | busy和wall clock是否同范围 |
| SQ→TA | SQ_VMEM_TA_{CMD,ADDR,DATA}_FIFO_FULL | 哪个输入路径回压 |
| wave行为 | SQ_WAVES、SQ_WAVE_CYCLES、SQ_WAIT_ANY、SQ_WAIT_INST_* | 并发wave寿命/等待，不是独占墙钟 |
| TCP入口 | TCP_TCP_TA_ADDR_STALL_CYCLES | 下游汇总回压 |
| TCP内部 | TCP_ALLOC_STALL_CYCLES、TCP_TAGRAM0_REQ…3_REQ、TCP_RFIFO_STALL_CYCLES | 容量、miss分布、请求队列 |
| 翻译 | TCP_UTCL1_REQUEST、TRANSLATION_HIT/MISS、STALL_LFIFO_NOT_RES | 翻译吞吐/延迟 |
| TCP→TCC | TCP_TCC_READ_REQ、WRITE_REQ、ATOMIC_REQ | cache界面流量，不直接等于有效数据 |
| TCC | TCC_READ/WRITE/ATOMIC、HIT/MISS、TAG_STALL | cache/仲裁/SoC回压 |
| TCC→EA | TCC_EA0_RDREQ、RDREQ_32B、TCC_BUBBLE、WRREQ、WRREQ_64B | SoC界面字节构成 |
| SPI | SPI_RA_*_FULL_CSN | 资源分配失败/饱和的正确实例单位 |

大括号写法仅为人工分组，不是可执行counter名称。

## “BW”可能只是Bytes

Table13的TCP_TCC_RD_BW、TCP_TCC_WR_BW、TCC_EA_RDREQ_BW、TCC_EA_WRREQ_BW单位都是**Bytes**，没有除时间。

按**该表对事件口径的假设**，令R=TCC_EA0_RDREQ，R32=TCC_EA0_RDREQ_32B，B=TCC_BUBBLE，W=TCC_EA0_WRREQ，W64=TCC_EA0_WRREQ_64B：

    R64 = R - R32 - B
    read_bytes  = 32*R32 + 64*R64 + 128*B
    write_bytes = 32*(W-W64) + 64*W64
    GB_per_s = (read_bytes + write_bytes) / elapsed_seconds / 1e9

这几式必须先验证B与R的重叠/计数规则；源的latency分母另写R+B，存在冲突，详见勘误。负的R64是契约不满足/数据不同步/语义错误的信号，不截成0掩盖。

TCP侧原式：read_bytes=128×TCP_TCC_READ_REQ +64×TCP_TCC_ATOMIC_WITH_RET_REQ；write_bytes=64×TCP_TCC_WRITE_REQ +64×TCP_TCC_ATOMIC_WITHOUT_RET_REQ。后两个名字只在metric表出现，不意味着已在Table12或runtime证实可采。

## 强制检查

1. 同一GPU、XCD/partition、instance集合、pass、kernel execution窗口；不同pass不是同时观测。
2. 时钟单位：SQ若为quad-cycle，要按该事件定义换成cycle；不能给所有SQ事件统一乘4。
3. 多实例bytes可sum；cycle分母通常不能同样sum后又除CU数。sum(level)/sum(events)是加权latency，不是各实例latency的简单平均。
4. SQ_WAIT_*、wave cycles以及SPI的SIMD/CU累计值可重叠，不能加成kernel time。
5. missing≠0；未收集与已定义但缺失不同；分母0返回不可计算。
6. TCC→EA还包含system/XGMI；仅在证明流量目标后解释为HBM。

本批只提供知识检索。仓库analyzer的现有MI400规则**不因此获得MI300支持**；使用capture_check仍需适合目标架构的capture契约、counter绑定和rule pack。
