---
{
  "id": "mi350-arch-lds",
  "title": "MI350 LDS：160KB 容量、读写不对称与 Global-to-LDS 路径",
  "type": "hardware",
  "arch": "mi350",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "LDS",
    "bandwidth",
    "bank",
    "global-to-LDS",
    "async-copy",
    "transpose"
  ],
  "ip_blocks": [
    "LDS",
    "SP",
    "SIMD",
    "TD",
    "SPI"
  ],
  "sources": [
    "mi350-architecture"
  ],
  "related": [
    "mi350-architecture",
    "mi300-index",
    "mi350-arch-registers-occupancy",
    "mi350-arch-vector-l1",
    "mi350-arch-performance-patterns"
  ]
}
---

# MI350 LDS：160KB 容量、读写不对称与 Global-to-LDS 路径

## 容量与接口的代际对照

| 参数 | MI300X | MI350X | Scope / 源单位 |
|---|---:|---:|---|
| LDS capacity | 64KB | 160KB | per CU |
| Allocation granularity | 512 | 1280 | bytes，SPI资源分配 |
| Banks | 32 | 64 | per CU表项 |
| Bank width | 1 | 1 | DWord（32 bit） |
| Bank depth | 512 | 512 | 原表值，存在容量不一致 |
| SP–LDS read bus | 64 | 128 | bytes/SP；正文说明per SIMD pair |
| SP–LDS write bus | 64 | 64 | bytes/SP，地址与写数据共享 |
| Max read BW | 128 | 256 | bytes/cycle/CU，两个SIMD pair聚合 |
| Max write BW dword×1 | 64 | 64 | bytes/cycle/CU |
| Max write BW dword×2 | 85 | 85 | bytes/cycle/CU，表的取整值 |
| Max write BW dword×4 | 102 | 102 | bytes/cycle/CU，表的取整值 |

[§4.1.3物理25](../../references/mi300-sources/mi350-architecture/pages/page-025.png)、[表4.6物理26](../../references/mi300-sources/mi350-architecture/pages/page-026.png)、[§4.2.2物理28](../../references/mi300-sources/mi350-architecture/pages/page-028.png)。表4.6的列范围与脚注已视觉核对；写总线64B不是每lane宽度，也不是每wave的总数据量。

**不可隐藏的冲突：**物理27表4.7写126KB，其他章节反复写160KB；这里采用重复出现的160KB作为主要source-reported值，同时保留冲突。inferred：64 banks×512 depth×4B=131,072B，不能独立重建160KB；本来源没有解释额外容量或bank深度，不能自行“修正”为640。KB二进制/十进制亦有文档用法差异。[物理27](../../references/mi300-sources/mi350-architecture/pages/page-027.png)

## 为什么读翻倍、写却不翻倍

两个SIMD pair各有128B/cycle LDS读返回能力，合计256B/cycle/CU。写侧64B总线同时承载read/write地址与write data，故峰值受**总线宽度和地址/数据复用**共同限制。原文给地址传输速率 **16 threads/cycle**：Wave64的dword×1写需 **4 cycles地址 + 4 cycles写数据**，有效 **32B/cycle/SIMD pair**，两组共 **64B/cycle/CU**。[物理25–26](../../references/mi300-sources/mi350-architecture/pages/page-026.png)

inferred、由该描述重建的理想总线模型：若每thread写k个dword，同样地址开销4 cycles、数据约4k cycles，则每pair平均数据率为`64×4k / (4+4k) = 64k/(1+k) B/cycle`。k=1/2/4时，两pair合计64、约85.33、102.4B/cycle，与原表64/85/102相符。此模型只解释源表的总线效率，**不包括bank冲突、仲裁、指令依赖或实际数据布局**；不能当成任意DS写的测量值。

对B128（dword×4）原文明确给 **80% bus efficiency** 与 **102B/cycle/CU**。因此“LDS带宽2×”必须限定为读路径，不能推广为对称读写或每种DS指令都2×。

## 全局内存直接进入LDS：不同于SP写总线

表4.8物理29说明memory-to-LDS传输从32 bit扩展到64 bit，并将 **TD→LDS总线翻倍至128B**。这是TD数据返回到LDS的路径，不能与SP→LDS地址/写数据共享的64B总线合并成一个端口。

| 支持类别 | 源文列出的指令/标志 | 源位置 |
|---|---|---|
| 保留32-bit直接load | GLOBAL_LOAD_LDS_DWORD；BUFFER_LOAD_DWORD with LDS=1 | 表4.7，物理27 |
| 新增64-bit传输 | GLOBAL_LOAD_LDS_DWORDX2；BUFFER_LOAD_DWORDX2 with LDS=1 | 表4.8，物理29 |
| 扩展dword×3、×4 | GLOBAL_LOAD_LDS_DWORDX3/X4；BUFFER_LOAD_DWORDX3/X4 with LDS=1 | 表4.7/4.8，物理27、29 |
| MFMA transpose load | DS_READ_B64_TR_B16/B8/B4；DS_READ_B128_TR_B6 | 表4.7续，物理28 |

证据：[物理27](../../references/mi300-sources/mi350-architecture/pages/page-027.png)、[物理28](../../references/mi300-sources/mi350-architecture/pages/page-028.png)、[物理29](../../references/mi300-sources/mi350-architecture/pages/page-029.png)。表5.3物理35指令拼写较概括，不能据其简写替换这里的ISA名称。

**边界：**来源称asynchronous copy，但没给出完成等待、跨wave可见性、barrier配合、lane-address映射或对齐约束。因而本页不产出可运行的异步copy同步代码，也不把MI400的TDM同步模型移植过来。128B是总线宽度，不是每thread可请求128B。

## 对kernel布局的含义（inferred）

- 更大的LDS可容纳更大的工作集或更深staging，但粒度从512到1280B，资源浪费和workgroup数要按新粒度重算；实际最大可分配值还需软件资源报告确认。
- 读重用密集的tile可能利用更宽读返回；写入同样密集的tile仍面对地址/数据复用，不能仅靠LDS容量增加得到写带宽提升。
- 源文没有bank index函数、不同访问宽度的冲突规则。不要把“64 banks”直接变成所有stride冲突的公式；需地址映射规范或受控实验。
- 对global-to-LDS staging，L1/L2/HBM供给与TD→LDS写入是连续但不同的限制点；一个局部宽度不能证明整条链路速度。

来源：[mi350-architecture](mi350-architecture-source.md)；总入口：[mi300-index](../mi300/mi300-index.md)。
