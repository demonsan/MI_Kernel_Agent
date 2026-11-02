---
{
  "id": "cdna4-isa",
  "title": "来源：CDNA4 Instruction Set Architecture（MI350 分区）",
  "type": "source",
  "arch": "mi350",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "cdna4",
    "mi350",
    "isa",
    "source",
    "wave64",
    "mfma",
    "visual-review"
  ],
  "ip_blocks": [],
  "sources": [],
  "related": [
    "mi300-index",
    "mi350-isa-instruction-index",
    "mi350-isa-mfma-layouts",
    "mi350-isa-low-precision-sparse"
  ],
  "source_kind": "vendor-doc",
  "source_locator": "references/mi300-sources/cdna4-isa/document.json",
  "source_version": "5-August-2025",
  "source_title": "CDNA4 Instruction Set Architecture: Reference Guide"
}
---

# CDNA4 ISA 来源与覆盖边界

## 身份、分页与内部使用

- PDF 精确标题（metadata）：**CDNA4 Instruction Set Architecture: Reference Guide**；封面题名分两行，日期 **5-August-2025**（物理 p1）。未发现独立数字版本号，不另造“v1.0”。
- 文件：`amd-instinct-cdna4-instruction-set-architecture.pdf`，本地输入位于工作区 `mi355/`。原始输入以文件名记录，检索定位使用技能内的document.json，不嵌入作者机器绝对路径。
- SHA-256：`c459fb8db759006da52df57b5d7b913686ed7a68b52dc76e3f557f553a5d667f`；4,596,505 bytes；**608 个物理 PDF 页**。见[提取元数据](../../references/mi300-sources/cdna4-isa/document.json)。
- 物理 p1–8 为封面、协议及罗马页码目录；**正文物理 p9–608 = 印刷 p1–600**。本组页面所有“p”均指**物理 PDF 页**；正文换算为 `physical = printed + 8`。
- metadata creationDate 为 2025-08-06，modDate 为 2025-04-10；不能以两者覆盖封面 2025-08-05 日期。版权页标 2024 也不是本文版本日期。
- 仅内部知识库使用，classification 固定 private。本来源是 **CDNA4**；按本次资料组织归入 **MI350**，**不是 MI300 ISA**。正文未建立 gfx 数字标识，故不补写任何 gfx 编号。即使提取资产共用 `mi300-sources` 目录，也不改变架构归属。

## 如何保留完整指令参考

这不是将 608 页缩成一张“性能表”。保留完整[逐页/全文文本](../../references/mi300-sources/cdna4-isa/text.txt)和[元数据/目录/页索引](../../references/mi300-sources/cdna4-isa/document.json)，每条指令的原文、伪代码、opcode 与字段仍可回溯。

1. 先查[指令类别与章节检索索引](mi350-isa-instruction-index.md)。
2. 在 `page-NNN.txt` 查助记符（包括跨页续段），再打开同号整页 PNG 核验表格/位图。
3. 第12章给操作语义，第13章给字段/枚举，第3–11章给跨指令规则。单看opcode名字或通用字段枚举不足以证明组合合法。
4. 本轮**完整阅读语义主干 p9–107**；p108–565 建立类别检索并重点读取 barrier/waitcnt、permutation 等条目，**没有逐条审计数百页 opcode 伪代码**。p566–608 阅读格式定义、保留枚举索引，不声称所有编码均经过汇编器或硬件验证。

## 视觉覆盖（已打开图片，不等同于生成图片）

[visual-review.json](../../references/mi300-sources/cdna4-isa/visual-review.json) 逐页记录实际看到的图表、关系及局限。已查看 **43 个物理页**，全部 **6/6 编号 Figure**；另含 MFMA dense、F64、FP4/6/8、BF16/I8、block-scale、sparse index 布局，软件 hazard 表和关键 encoding 图。

| 编号图 | 物理页 / 原图 | 分析落点与限制 |
|---|---|---|
| Figure 1 CDNA generation block diagram | [p11](../../references/mi300-sources/cdna4-isa/pages/page-011.png) | [wave/state](mi350-isa-wave64-state.md)；**图内仍写 MI300 Series Processor**，仅作继承概念图 |
| Figure 2 shared memory hierarchy | [p14](../../references/mi300-sources/cdna4-isa/pages/page-014.png) | [register/resources](mi350-isa-register-resources.md)；跨层连接，不据图框计数推产品规模 |
| Figure 3 complex control flow | [p30](../../references/mi300-sources/cdna4-isa/pages/page-030.png) | [wave/state](mi350-isa-wave64-state.md)；EXEC/CSP保存与JOIN恢复 |
| Figure 4 linear buffer address | [p87](../../references/mi300-sources/cdna4-isa/pages/page-087.png) | [memory](mi350-isa-memory-ordering.md)；base、scalar offset、buffer offset 分开 |
| Figure 5 buffer swizzling | [p89](../../references/mi300-sources/cdna4-isa/pages/page-089.png) | [memory](mi350-isa-memory-ordering.md)；24B record / 8 indices 重排 |
| Figure 6 memory configuration | [p103](../../references/mi300-sources/cdna4-isa/pages/page-103.png) | [LDS](mi350-isa-lds-permutation.md)；workgroup/私有/global作用域概念 |

已查看页：11, 14, 28–30, 32, 39–40, 50–55, 58–61, 63–65, 70–77, 83, 87, 89, 92–93, 103–104, 106–107, 153, 594–595, 599–600。未列页的图片**没有声称视觉审查**；并非每一张编码重复图、opcode表都打开。未做额外高dpi渲染；现有整页图足以识别本次关系，未解读不清的小字为确定机器码。

## 必须保留的来源矛盾 / 待核实项

| 位置 | 观察到的不一致 | 本知识库处理 |
|---|---|---|
| p11 Figure1 vs p1/p9 | 图框“MI300 Series Processor”，封面/前言CDNA4 | 不建立MI300与CDNA4等价关系 |
| p16、20、22、33 | S0–S103总表，0–101通用操作数，VCC106/107及“最高两个用户SGPR”并存 | 区分编码别名与资源分配；不给无依据occupancy上限 |
| p20–21、38、92 | VGPR分配8 DWORD vs GPR_ALLOC的4粒度；LDS分配1280B vs不同寄存器单位；M0图15:0 vs正文17:0 | 保留各自上下文，不混用单位 |
| p51–52 vs p68 | MFMA通用表“denorm忽略MODE、exception不支持”；§7.4另说F32输入遵循MODE及DGEMM支持exception | 以类型细分说明，显式标冲突，不静默取一条 |
| p56–60 | 通用连续K_L输入公式 vs FP8专用表非连续K块；F6“item4在35:30”与6bit递增算术不一致 | [布局页](mi350-isa-mfma-layouts.md)只给适用示例；FP8以专用表作为核验入口 |
| p64 | scale首段前缀0xD3AC vs字段表0xCC35 | 不生成机器码；须原厂勘误/目标汇编器交叉核验 |
| p65、71、73 | BF6最小denorm 0.0675、Vn[19:19]、byte写16:8等可疑单元格 | 不复制为规范数值或自动“修正” |
| p70 vs p72 | 较大K BF16索引“两组8bit”摘要 vs布局每组16bit | 按具体opcode与逐位表核查 |
| p75–77 | 多个wait数共享合并单元格；p76 required6 vs注释only1 software wait | 不猜pass映射，不编造完整latency表 |
| p78 vs p575 | SMEM OFFSET“unsigned”概述 vsS_LOAD/STORE允许signed立即数 | 保留opcode限定，不推广为所有SMEM都可signed |
| p108 vs p567 | 双类型后缀“首个为目的”vs“最后为结果”相反 | 查第12章具体语义/伪代码，不按一条命名规则自动转换 |
| p594/p596 | ENCODING位范围与常量位数不吻合 | 回看图与字段，未给自动编码器背书 |

这是单一文档来源，confidence 为 source-reported，不是 measured。正文明确标记的工程推演才是 inferred；没有本机GPU测量、没有导入MI400的wave32/WMMA/TDM。

## 入口

[MI300资料总入口（跨代导航，非架构合并）](../mi300/mi300-index.md) · [指令检索](mi350-isa-instruction-index.md) · [矩阵布局](mi350-isa-mfma-layouts.md) · [低精度与稀疏](mi350-isa-low-precision-sparse.md) · [等待与hazard](mi350-isa-waitcnt-hazards.md)
