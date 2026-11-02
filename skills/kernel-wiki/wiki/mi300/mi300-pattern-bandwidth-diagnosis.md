---
{
  "id": "mi300-pattern-bandwidth-diagnosis",
  "title": "MI300 带宽诊断：从图像流程到可检验假设",
  "type": "pattern",
  "arch": "mi300",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "bandwidth",
    "diagnosis",
    "hotspot",
    "latency",
    "backpressure",
    "带宽瓶颈"
  ],
  "ip_blocks": [
    "SQ",
    "TA",
    "TCP",
    "UTCL1",
    "TCC",
    "EA",
    "SPI"
  ],
  "sources": [
    "mi300-bandwidth-source"
  ],
  "related": [
    "mi300-bandwidth-roofline",
    "mi300-ta-coalescing",
    "mi300-tcp-swizzle",
    "mi300-pmc-records",
    "mi300-occupancy-resources"
  ]
}
---

# MI300 带宽诊断：从图像流程到可检验假设

## Fig.9 原图与解释

BW §4.2 P20–25。图是排查启发式，不是从某一个counter自动证明根因的决策器。

![带宽诊断树](../../references/mi300-sources/mi300-bandwidth/pages/page-021.png)

图片自上而下：Workload BW Measurement→High EA→L2 backpressure（右侧SoC Tuning）→High TCR→TCP backpressure；右支检查L2 channel hotspotting、L2 hit low、Write Traffic，最终可走到L2 Arb候选。主干继续vL1D hit low、NT设置、TA→VMEM与TC→TA回压、vL1D set-full、tagram hotspotting；另一支看UTCL1 stall与UTCL2 latency。底部候选是Workload、TCP capacity、UTCL2、L2 Arb。图中若干箭头无Yes/No标签，因此本页不伪造严格布尔分支。

## 实际使用顺序（基于源的inferred工作流）

| 步骤 | 联合证据 | 后续实验 / 反证 |
|---|---|---|
| 0. 固定测量契约 | dtype/shape、实际clock、partition、GPU/CU启用数、pass/instance | 缺失先补，不跨pass做瞬时相关 |
| 1. 确认roofline与流量目标 | 有效bytes、EA bytes、kernel elapsed | cache/remote traffic导致EA与HBM不同；算术强度也要同边界 |
| 2. 排查SoC/GL2 | EA回压、TAG_STALL、read/write量、per-channel分布 | 低HBM带宽时仍可能是GL2仲裁/热点，不能称HBM饱和 |
| 3. TCP入口与容量 | TCR→TCP stall、set-full、LFIFO/RFIFO、tagram miss分布 | 缺少某个stall不等于0，也不能完全排除GL2 |
| 4. 翻译 | UTCL1 hit/miss、inflight/NOT_RES/serialization、UTCL2延迟 | 高hit rate仍可能吞吐不足；变更layout与访问粒度 |
| 5. TA/VMEM | coalescing、SQ→TA cmd/addr/data stall、反汇编 | 同bytes比较x2/x4，核对寄存器/边界代价 |
| 6. 前端资源与wave活动 | VGPR+accumVGPR、LDS、SPI full、wave life/occupancy | 改workgroup/tile/迭代次数，区分短wave供给和资源限制 |

## 文档阈值不是判决规则

源P21/22用约10% stall提示潜在瓶颈，80%外部BW联合tag stall提示带宽受限；P23用hot/cold tagram miss >5提示热点。它们都是**source heuristic**，没有在本批硬件验证，不作为analyzer通用threshold。

特别注意：

- 非temporal降低“重复命中”但可缩短cache line生命周期；低hit不必然是坏事。
- 顺序dwordx4每cycle读64B、相邻两cycle覆盖同128B line，可自然造成约50% TCP hit；不能把它全理解为算法数据重用（P23）。
- issue count share≠time share≠pipe busy share；wave等待互相重叠。
- 一处回压可能是下游原因沿链路传播的结果，不是该处的根因。

## 输出结论模板

“观察到[指标+作用域+单位+pass]；支持[候选机制]，仍不能排除[替代解释]；下一步以[只改变一个因素的实验]检查[预测]。”记录missing项；没有本次采集时只给方法，不生成实际kernel诊断。
