---
{
  "id": "mi350-arch-registers-occupancy",
  "title": "MI350 寄存器与驻留：VGPR、SGPR、Wave Slot 的范围边界",
  "type": "hardware",
  "arch": "mi350",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "VGPR",
    "SGPR",
    "register-file",
    "occupancy",
    "wave64",
    "resource-allocation"
  ],
  "ip_blocks": [
    "SIMD",
    "CU",
    "SPI",
    "SQ"
  ],
  "sources": [
    "mi350-architecture"
  ],
  "related": [
    "mi350-architecture",
    "mi300-index",
    "mi350-arch-cp-spi",
    "mi350-arch-compute-mfma",
    "mi350-arch-lds"
  ]
}
---

# MI350 寄存器与驻留：VGPR、SGPR、Wave Slot 的范围边界

## 基本执行单元

表1.1列MI350X每CU四个SIMD，每SIMD16 lanes、4-phase，Wave64；每CU32 wave slots。表3.1进一步列每SIMD8 wave slots、分配粒度1。这些是**容量**而不是持续活跃wave数、每cycle发射数或wave执行时间。[物理11](../../references/mi300-sources/mi350-architecture/pages/page-011.png)、[物理18](../../references/mi300-sources/mi350-architecture/pages/page-018.png)

MI350与MI300的VGPR/SGPR配置被§4.1.2明确说为相同；算力增强没有伴随本表寄存器容量扩大。[物理24](../../references/mi300-sources/mi350-architecture/pages/page-024.png)

## VGPR：来源值与范围

| 参数 | MI350X（MI300X相同） | Scope / 单位 |
|---|---:|---|
| VGPR memory | 128KB | per SIMD |
| VGPR memory | 512KB | per CU |
| VGPR数量 | 512 | per SIMD |
| Allocation granularity | 8 | VGPR |
| Bank width | 32 | DWord |
| Bank depth | 128 | 原表未另写单位 |

[表4.5，物理24–25](../../references/mi300-sources/mi350-architecture/pages/page-025.png)。原文KB与二进制组织的单位问题见来源页，本表不静默改写单位。Bank width/depth没有伴随bank选择函数、每bank端口数或冲突时序；不能从这两行推断任意寄存器编号组合的冲突开销。

**inferred、仅作资源上界示意：**若每wave要求v个VGPR且按8个粒度向上取整，可写

`v_alloc = 8 × ceil(v / 8)`

`waves_VGPR_upper ≤ min(8, floor(512 / v_alloc))`（per SIMD）

这里8来自wave-slot容量，512来自表3.1/4.5。例：v=64时此简化上界8 waves/SIMD；v=65时向上取72，算术上界7。**这不是驱动occupancy公式或实测**：还未结合workgroup分配、编译器真实资源记账、LDS、barrier、SGPR等约束，不可直接乘CU数承诺全芯片驻留。

## SGPR：不能强行合并的两张表

| 位置 | 源文值 |
|---|---|
| 表4.5，物理25 | SGPRs/SIMD = 8KB；数量1024/SIMD；128/wave |
| 同表wave内分类 | Normal102、Special6、Hidden4、TTMP16 |
| 表3.1，物理18 | SGPR Scope=SIMD、Size=112、Granularity=16 |

原图：[物理25](../../references/mi300-sources/mi350-architecture/pages/page-025.png)、[物理18](../../references/mi300-sources/mi350-architecture/pages/page-018.png)。

- inferred算术：102+6+4=112，102+6+4+16=128。这提示112可能与不含TTMP的wave资源有关，但**不能据巧合把原表Scope无声改成wave**。
- inferred算术：1024个32-bit量对应4096 bytes，而表列8KB/SIMD；来源未解释，不能猜是双份存储、ECC、读端口复制或印刷错误。
- 因此不使用“112/SIMD”或“8KB/4B”来计算精确SGPR驻留上限；需要SQ/SPI完整规范或实际编译资源报告来补齐。

## 其他共享资源对驻留的限制

SPI要求workgroup的请求资源全部可用才派发。LDS以CU为范围，160KB容量、1280-byte粒度；barrier为16/CU，bulky flag为1/CU；scratch为ACE-pipe范围且表只写allocated。[§3.1、表3.1，物理17–19](../../references/mi300-sources/mi350-architecture/pages/page-019.png)

**inferred：**LDS容量增加并不使wave slots增加；更大的tile或更多staging buffers可以耗尽LDS，即便单wave的VGPR较少。反之，过多VGPR可能先限制驻留，使空余LDS不能转为更多wave。资源“范围”必须统一后才能讨论哪个约束最紧：per-wave请求、per-SIMD寄存器、per-CU LDS、per-ACE-pipe scratch不能直接相加。

## 初始化速度不等于静态容量

SPI–SH使用2×64B VGPR写总线与1×16B SGPR写总线；每wave初始化1 VGPR与已分配SGPR，在≤16 SGPR条件下文档给1 wave/4 cycles峰值。[物理19](../../references/mi300-sources/mi350-architecture/pages/page-019.png) 这说明即使有足够可用寄存器，也仍有启动带宽条件；反之，静态32 slots/CU不表示启动必需32×4 cycles，因为实际跨CU调度未由该单一数字规定。

## 使用护栏

1. occupancy是可驻留/实际驻留/活跃wave的哪一种，必须说清；本来源的资源容量不自动等于profiler测量。
2. 指令周期表不等于同一wave独立发射间隔；32 slots不能直接换算计算峰值。
3. 本来源没有寄存器lane映射、bank conflict罚时及完整分配算法；不从MI400页搬用这些规则。

来源：[mi350-architecture](mi350-architecture-source.md)；总入口：[mi300-index](../mi300/mi300-index.md)。
