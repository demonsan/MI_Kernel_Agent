---
{
  "id": "mi350-arch-topology",
  "title": "MI350 架构总览：封装层级、基线参数与代际增量",
  "type": "hardware",
  "arch": "mi350",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "MI350",
    "topology",
    "CDNA3.5",
    "GFX9.5",
    "generation-delta"
  ],
  "ip_blocks": [
    "AID",
    "XCD",
    "SE",
    "CU",
    "HBM"
  ],
  "sources": [
    "mi350-architecture"
  ],
  "related": [
    "mi350-architecture",
    "mi300-index",
    "mi350-arch-cp-spi",
    "mi350-arch-compute-mfma",
    "mi350-arch-l2-paths"
  ]
}
---

# MI350 架构总览：封装层级、基线参数与代际增量

## 适用范围

本文仅取自本地 v1.0 架构文档；引用一律使用**物理 PDF 页**。文档称 MI350 为 GFX9 家族的 CDNA3.5 / GFX9.5，比较对象为 CDNA3 的 MI300X。它不是MI400资料，也不能证明所有MI350系列SKU均采用本表频率/启用CU数。[物理9](../../references/mi300-sources/mi350-architecture/pages/page-009.png)、[物理10](../../references/mi300-sources/mi350-architecture/pages/page-010.png)

## 层级：正文配置与冲突必须一起读

- 正文：每SoC **4 AIDs**，每AID **2 XCDs**，每XCD **4MB L2**；每XCD **36 physical CUs / 32 active CUs**，每封装 **256 active CUs**。[物理9](../../references/mi300-sources/mi350-architecture/pages/page-009.png)
- SPI增量表：每XCC **4 SE**，每SE **9 CUs**，每SQC最多 **2 CUs**。[表3.2，物理19](../../references/mi300-sources/mi350-architecture/pages/page-019.png)
- 表1.1另列总物理CU **288**，每CU **4 SIMD**，SIMD宽度 **16 lanes（4-phase）**，**Wave64**，**32 wave slots/CU**。[表1.1，物理11](../../references/mi300-sources/mi350-architecture/pages/page-011.png)

**源内冲突：**同一表1.1却写2 AIDs/SoC、4 XCDs/AID、2 SEs/XCD。2×9也不能得到该表36 physical CUs/XCD。因此这里不能把表1.1整个Compute Configuration块作为无矛盾的拓扑。正文4×2与SPI 4×9分开引用；inferred 算术为8 XCD×32 active=256 active、8×36=288 physical，与正文总量相合，不等于独立硬件验证。原文交替使用XCD/XCC，本页保留各处用字，不建立未提供的不同实体映射。

## 图1.1应如何读

![图1.1：物理第10页](../../references/mi300-sources/mi350-architecture/pages/page-010.png)

[200dpi细节图，同一物理第10页](../../references/mi300-sources/mi350-architecture/pages/page-010-detail-200dpi.png)

图中是高密度的**平面布置图**：左右近镜像，中间一条纵向互连/PHY区域，内部重复计算区域呈上下两排、四列的大块分布；上下边缘可辨UMC PHY长条，左右外缘可辨`reuse_wrapper_aid`。与下一节的逻辑层级不同，这张图没有以箭头描述一次访存事务，也没有延迟或总线带宽标注。不能由颜色面积推算算力占比、由位置距离推断跨XCD延迟，或把外缘UMC PHY条块直接计为HBM容量。部分微小文字即使200dpi也不能可靠读出，本文不把每个小格强制绑定到AID/XCD/HBM实例。

## 基线规格与增强

| 参数（保留原单位） | MI300X列 | MI350X列 | 范围 / 来源 |
|---|---:|---:|---|
| Process Size | TSMC N5 | TSMC N3p | 表1.1基线，不解读为每个die统一工艺；物理11 |
| SCLK | 1502 MHz | 1700 MHz | 文档比较频率，非测得时钟；物理11 |
| FCLK / MCLK | 各1200 MHz | 各1600 MHz | 文档比较频率；物理11 |
| Physical / active CU per XCD | 40 / 38 | 36 / 32 | 物理11，39 |
| Active CU per package | 304 | 256 | 物理11 |
| LDS per CU | 64KB | 160KB | 物理12、25–26；注意物理27的126KB冲突 |
| LDS peak read per CU | 128 B/cycle | 256 B/cycle | 物理26，两个SIMD pair聚合 |
| LDS write per CU（dword×1/2/4） | 64 / 85 / 102 B/cycle | 64 / 85 / 102 B/cycle | 未翻倍；物理26 |
| HBM类型 | HBM3Gen1 | HBM3Gen2 | 按源文用字；物理13 |
| HBM容量 | 192GB | 288GB | 基线封装；物理13 |
| Peak Bandwidth | 5120 GB/s | 8192 GB/s | 表1.1；物理13 |

证据：[物理11](../../references/mi300-sources/mi350-architecture/pages/page-011.png)、[物理12](../../references/mi300-sources/mi350-architecture/pages/page-012.png)、[物理13](../../references/mi300-sources/mi350-architecture/pages/page-013.png)、[LDS表物理26](../../references/mi300-sources/mi350-architecture/pages/page-026.png)。物理9将HBM带宽概述为5.1→8.0 TB/s；物理13另有名为DRAM BW的一行，单位是Gbps、数值5.1→8.0，**不可与GB/s列混用**。本页不把三种表述默认为严格等式。

计算增强为：FP16/BF16/F8/INT8矩阵吞吐按每CU提升2×（**限定**：arch物理22原句是"XDL performance doubles for all supported data types"，但该说法比 MI350 自己的 ISA 宽——CDNA4 ISA 表28给出的旧形状周期未变，2×只有新增的双倍K形状 opcode 能达到，见[计算页](mi350-arch-compute-mfma.md)与[来源冲突登记](mi350-architecture-source.md)）；新增FP6/FP4支持；transcendental执行周期降低；TF32支持删除；独立DGEMM pipeline移除，FP64并非完全删除。[物理21–24](../../references/mi300-sources/mi350-architecture/pages/page-022.png) 具体每CU吞吐及FP64例外见[计算页](mi350-arch-compute-mfma.md)。

## 没有随计算翻倍的层级

vL1D/TCP仍为32KB、128B line，client侧读写各64B总线；L2仍为16 channels、4MB/XCD，client侧每通道读128B、写64B，EA侧每通道读写64B。[物理12–13](../../references/mi300-sources/mi350-architecture/pages/page-012.png)、[物理31–32](../../references/mi300-sources/mi350-architecture/pages/page-031.png)、[物理37](../../references/mi300-sources/mi350-architecture/pages/page-037.png)

**inferred：**每CU矩阵吞吐在**使用新增双倍K形状 opcode 时**翻倍（旧形状不翻倍，见[计算页](mi350-arch-compute-mfma.md)）而这些接口不变，可能提高kernel对数据复用的要求；但不同CU启用数量、时钟、数据类型和驻留都影响封装级结果，不能简单把“2×”当成应用加速比。

来源与缺项：[mi350-architecture](mi350-architecture-source.md)；总入口：[mi300-index](../mi300/mi300-index.md)。
