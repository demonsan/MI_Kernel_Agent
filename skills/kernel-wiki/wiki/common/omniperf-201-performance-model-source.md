---
{
  "id": "omniperf-201-performance-model-source",
  "title": "Omniperf 2.0.1 Performance Model — 在线来源与代际边界",
  "type": "source",
  "arch": "common",
  "classification": "private",
  "confidence": "source-reported",
  "tags": ["source", "Omniperf", "rocprofiler-compute", "performance-model", "CDNA2"],
  "ip_blocks": [],
  "sources": [],
  "related": ["omniperf-201-mi300-mi350-comparison", "mi300-index", "mi350-index"],
  "source_kind": "vendor-doc",
  "source_locator": "https://rocm.github.io/rocprofiler-compute/performance_model.html",
  "source_version": "Omniperf 2.0.1 documentation; example measurements on MI250 / ROCm 5.6.0 / Omniperf 2.0.0"
}
---

# Omniperf 2.0.1 Performance Model — 在线来源与代际边界

- 原文：[AMD Instinct MI Series Accelerator Performance Model](https://rocm.github.io/rocprofiler-compute/performance_model.html)。用户给出的尾部 `#` 不改变页面主体。页面标题版本为 **Omniperf 2.0.1**；末尾的示例报告明确在 **MI250、ROCm 5.6.0、Omniperf 2.0.0** 上产生，不能写作 MI300/MI350 的实测。
- 原文开头的明确设备范围为 **MI50/GCN、MI100/CDNA、MI250X/MI250/MI210/CDNA2**，以 **MI2XX** 统称后三种；未列 MI300 或 MI350。本地 MI350 架构材料称 CDNA3.5/GFX9.5，另一本 ISA 称 CDNA4；不因本页面分区名称合并这两个标签。架构模型、命令示例和计数器面板描述均须保留旧设备范围。
- 主要章节：Compute Unit（流水线、wave、LDS），Vector L1（TA/UTCL1/TC/TD），L2/TCC 与 fabric，SE 的 scalar/instruction cache 与 SPI，CP，Definitions（normalization、memory spaces/types），以及基于 MI250 的 instruction mix / fabric 实验。
- 页面是 **profiling 工具的派生指标定义和旧型号解释**，不是 MI300/MI350 的事件映射表、运行时 rocprof selector、硬件测量或厂商对新代参数的认证。未保存该网页的不可变快照；如页面以后更新，应重新复核引用版本。
- 对照和可复用的排查约束见[逐项对照](omniperf-201-mi300-mi350-comparison.md)；新代独立来源分别见 [MI300 带宽白皮书](../mi300/mi300-bandwidth-source.md)和 [MI350 Perfmon 规范](../mi350/mi350-perfmon-source.md)。这三个来源**不能合并为一套已校准的 profiler 公式**。

## 源文本中的易错项

- Wavefront Runtime Stats 描述的 Active Cycles 最后一行写“Active Wait Cycles”，与该表此前定义的 Dependency Wait Cycles 不一致；只保留三类时间分析的意图，不把错字当事件名。
- System Speed-of-Light 的 LDS Theoretical Bandwidth 一行把峰值百分比写为 F64 MFMA 峰值；这一单位明显不符，不能据此配置 LDS roofline。
- fabric 写实验把“PCIe writes are non-posted”与“do not require acknowledgement”同时写出，协议用语互相矛盾；不移植为 PCIe 通用语义。原文也警告旧代 L2↔fabric stall 在某些条件下可能少计。

以上是**对原文自洽性的阅读注记**，不是已取得官网勘误或 MI300/MI350 硬件验证。
