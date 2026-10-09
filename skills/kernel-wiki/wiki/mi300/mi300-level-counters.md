---
{
  "id": "mi300-level-counters",
  "title": "MI300 level counters：面积、延迟与并发数",
  "type": "counter",
  "arch": "mi300",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "level-counter",
    "accumulator",
    "latency",
    "occupancy",
    "SQ_ACCUM_PREV_HIRES"
  ],
  "ip_blocks": [
    "SQ",
    "TCC",
    "SPI"
  ],
  "sources": [
    "mi300-bandwidth-source"
  ],
  "related": [
    "mi300-pmc-records",
    "mi300-occupancy-resources",
    "mi300-corrections-ledger"
  ]
}
---

# MI300 level counters：面积、延迟与并发数

## Fig.11 图片中的关键关系

BW Appendix C P26、28–29。

![level(t)是竖线切中过的并发事件数](../../references/mi300-sources/mi300-bandwidth/pages/page-026.png)

图横轴为time，五条蓝色横条各代表一个事件生命周期。时刻t的竖线穿过Event1、Event2、Event4，因而**L(t)=3**；Event3尚未开始，Event5更晚开始。横条相互重叠意味着累计event-time可大于kernel wall time；“3”不是延迟，也不是三个完成事件。

## 原文与量纲修正必须区分

源先定义I(T)=∫₀ᵀL(t)dt，随后P29却写average life=L(T)/N、occupancy=L(T)/T。按数学量纲，正确分子应为**积分I(T)**而不是某时刻的level L(T)。这是明确标注的 **inferred修正**，不是静默转抄原公式：

    average_latency_cycles = accumulated_event_cycles / completed_event_count
    average_occupancy       = accumulated_event_cycles / elapsed_cycles

需保证窗口边界没有遗漏inflight请求，或正确处理跨窗口事件；分子/分母必须属于同一对象集合。平均occupancy再除实例数才是per-instance，不能不加scope就称per-CU。

## Source pairs（概念，不是可执行配置）

Table14 P29：

| 目标 | occurrence counter | level source |
|---|---|---|
| instruction fetch | SQ_IFETCH | SQ_IFETCH_LEVEL |
| VMEM | SQ_INSTS_VMEM | sq_insts_level_vmem（表中拼写） |
| SMEM | sq_insts_smem_norm | sq_insts_level_smem |
| LDS | sq_insts_lds | sq_insts_level_lds |
| wave life | sq_waves | sq_level_waves |

原文反复要求level与对应accumulator**成对配置**。P28区分SQ_ACCUM_PREV_HIRES（每cycle累加）和SQ_ACCUM_PREV（每第四cycle）；P29示例却叫SQ_ACCUM_HIRES，未说明与前者的alias关系。保留来源名字，不编造selector、counter槽位、配对编码。

P29公式图片清楚显示instrFetchLatency=SQ_ACCUM_HIRES / SQ_IFETCH，文本提取丢失了分数线。原图：[P29](../../references/mi300-sources/mi300-bandwidth/pages/page-029.png)。

## 不可直接执行的源metric

- P28 SQ_WAVE_LIFE=4×SQ_WAVE_CYCLES是累计wave-cycle换算，未除SQ_WAVES；不能直接当平均wave lifespan。
- SQ_VMEM_LATENCY=SQ_INST_LEVEL_VMEM/SQ_INSTS_VMEM中的分子若只是level寄存器而非配对累积值，不具备event-cycle单位。
- TCC_EA0_*REQ_LEVEL需确认是已累计level还是瞬时level，以及read分母按requests还是beats。

没有编程验证与采集窗口契约，宁可报告无法计算，不给伪精确latency。
