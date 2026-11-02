---
{
  "id": "mi350-arch-cp-spi",
  "title": "MI350 CP/SPI：Prewalk Fast Skip、资源分配与 Wave 启动",
  "type": "hardware",
  "arch": "mi350",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "CP",
    "SPI",
    "dispatch",
    "fast-skip",
    "wave-launch",
    "occupancy"
  ],
  "ip_blocks": [
    "CP",
    "ADC",
    "CPC",
    "SPI",
    "SQ"
  ],
  "sources": [
    "mi350-architecture"
  ],
  "related": [
    "mi350-architecture",
    "mi300-index",
    "mi350-arch-registers-occupancy",
    "mi350-arch-performance-patterns",
    "mi350-arch-topology"
  ]
}
---

# MI350 CP/SPI：Prewalk Fast Skip、资源分配与 Wave 启动

本页为source-reported的架构控制链路，非launch实测。物理PDF页码均指本地v1.0文档。

## CP的TG派发与SPI的wave派发不是同一速率

在MI300 multi-XCC场景，prewalker每cycle只能跳过1个invalid TG，ADC不能持续做到每XCC每cycle向SPI发送1 TG；原文以短kernel（例如out-of-box Babel Stream）说明CP可能成为限制因素。MI350 fast skip允许每cycle跳过 `NUM_XCC × TG_CHUNK_SIZE` 个TG，使ADC能够达到 **1 TG/cycle/XCC** 的发送能力。该能力不是每cycle启动一个完整wave的保证。[§2.1.1，物理15](../../references/mi300-sources/mi350-architecture/pages/page-015.png)

fast skip默认开启；`CP_CPC_DEBUG.CPC_SKIP_CHUNK_GROUP_DISABLE = 1`禁用。本文只记录文档语义，不给未经核对地址的寄存器写入命令。表2.1把增量标为MI350.gfx.079 / GFXIPARCH-1583，并提及SPX模式的短kernel占用率改善；multi-XCC叙述与SPX用字均保留，不扩成全部partition模式的保证。[物理16](../../references/mi300-sources/mi350-architecture/pages/page-016.png)

## SPI图的空间与箭头解释

![图3.1：SPI微架构，物理18](../../references/mi300-sources/mi350-architecture/pages/page-018.png)

[同页200dpi细节](../../references/mi300-sources/mi350-architecture/pages/page-018-detail-200dpi.png)

- 大框SPI右侧接CP（SR/CPC）、另一SE的SPI以及GRBM；上方是SQ与含SIMD0–3的CU，不是四个CU。
- Wave Controllers在框内右下，经双向粗箭头与Resource Allocation交互；Resource Allocation向上连接Shader Initialization（VGPR、SGPR）及Wave Launch / Wave Buffer / Export Arb。资源分配不是派发后的旁路统计，而是进入wave启动前的必要步骤。
- 右侧`CPC_SPI_csdata(0-7)`箭头进SPI；`SPI_CPC_tgalloc(0-7)`及`SPI_CPC_(eos,partial)(0-7)`返回CP。图中上下文/保存路径与普通TG输入分开画出，不把所有箭头当成用户数据总线。
- `SPI_SPI_tgbaton(0-7)`及scratch_dealloc路径连至其他SE的SPI，是跨SPI协调；上行`SPI_SQ_cmd/sdata`到SQ、`SPI_SP_vdata(0,1)`到SIMD，体现控制和寄存器初始化数据分离。方向只说明图示连接，不给出未标注的延迟。

上述箭头直接核对图3.1；微架构正文说明该SPI结构与MI300相同。[物理17–18](../../references/mi300-sources/mi350-architecture/pages/page-018.png)

## 队列、顺序与资源条件

每SPI与CP之间有 **4 hardware pipes × 8 queues/pipe = 32 hardware queues/SPI**。Wave controller从队列接收workgroup，解卷为wavefront并发往对应SE内的CU。两个关键顺序条件是：

1. workgroup赢得资源分配前不能unroll；
2. 前一个workgroup的第一个wave未派发前，后一个workgroup的waves不派发到关联SE。

为保持跨SPI workgroup顺序，SPI之间有专用握手接口。资源管理须等workgroup请求的资源全都可用。[§3.1，物理17](../../references/mi300-sources/mi350-architecture/pages/page-017.png)

| SPI管理资源 | Scope（按表3.1） | MI350 Size | 分配粒度 |
|---|---|---:|---:|
| VGPR | SIMD | 512 | 8 VGPR |
| SGPR | SIMD（存在范围冲突） | 112 | 16 |
| Wave slots | SIMD | 8 | 1 |
| LDS | CU | 160KB | 1280 bytes |
| Barrier | CU | 16 | 1 |
| Bulky flag | CU | 1 | 1 |
| Scratch | ACE pipe | allocated（未给固定容量） | 1（单位未展开） |

[表3.1，物理18](../../references/mi300-sources/mi350-architecture/pages/page-018.png)、[续表物理19](../../references/mi300-sources/mi350-architecture/pages/page-019.png)。**SGPR=112不是可直接使用的整个SIMD寄存器总量**：表4.5另列1024/SIMD与128/wave，详见[寄存器与驻留页](mi350-arch-registers-occupancy.md)。容量/粒度字段不能混当cycle数。

MI350 LDS相对MI300从64KB增至160KB，粒度512→1280 bytes；正文说明这是为了维持相同数量的tracking entries。Barrier和bulky资源没有因LDS容量增加而翻倍。[物理18–19](../../references/mi300-sources/mi350-architecture/pages/page-019.png)

## 初始化端口与启动上限

SPI–SH有 **2条各64-byte的VGPR写总线**，以及 **1条16-byte的SGPR写总线**。一个wave启动需要初始化1个含thread index的VGPR及其已分配SGPR。对 **SGPR分配量≤16** 的wave，文档给出peak **1 wavefront / 4 cycles**。这是SPI–SH启动接口语境的峰值；文档未承诺所有CU同时各自达到此速率，也未给SGPR>16时的完整公式。[物理19](../../references/mi300-sources/mi350-architecture/pages/page-019.png)

**inferred：**fast skip消除一部分前端TG供给空泡，但无法消除LDS/VGPR不足、barrier耗尽或初始化端口造成的后续限制。对短kernel应区分TG到达率、等待分配时间和wave启动率，不把低CU忙率直接归咎于HBM。

## 其余代际差异与边界

- SPI支持4 SE/XCC、9 CU/SE、每SQC最多2 CU；与总览表2 SE/XCD有源内冲突，不能同时成立。[物理19](../../references/mi300-sources/mi350-architecture/pages/page-019.png)
- GWS函数和GDS block被删除；**这不意味着LDS被删除**。[物理19](../../references/mi300-sources/mi350-architecture/pages/page-019.png)
- CPDMA为RLC restore读取memory→register时的FED处理：置`CP_DMA_PFP_CONTROL.RLC_DMA_ERROR`、阻止poison data进入GRBM，RLC FW轮询并触发IHC中断。[表2.1，物理16](../../references/mi300-sources/mi350-architecture/pages/page-016.png)
- 新增per-pipe/per-queue wave occupancy及跨CS-pipe聚合perfmon；事件清单不能替代绑定验证。[表3.2，物理19–20](../../references/mi300-sources/mi350-architecture/pages/page-020.png)

来源：[mi350-architecture](mi350-architecture-source.md)；总入口：[mi300-index](../mi300/mi300-index.md)。
