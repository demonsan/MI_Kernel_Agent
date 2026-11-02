---
{
  "id": "mi350-isa-instruction-index",
  "title": "MI350 / CDNA4 ISA：指令类别、章节与 opcode 检索索引",
  "type": "instruction",
  "arch": "mi350",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "mi350",
    "cdna4",
    "isa",
    "opcode",
    "encoding",
    "index",
    "salu",
    "valu",
    "vop3p",
    "retrieval"
  ],
  "ip_blocks": [
    "SALU",
    "VALU",
    "SMEM",
    "VMEM",
    "LDS",
    "Matrix Core"
  ],
  "sources": [
    "cdna4-isa"
  ],
  "related": [
    "cdna4-isa",
    "mi300-index",
    "mi350-isa-wave64-state",
    "mi350-isa-register-resources",
    "mi350-isa-mfma-layouts",
    "mi350-isa-low-precision-sparse",
    "mi350-isa-memory-ordering",
    "mi350-isa-lds-permutation",
    "mi350-isa-waitcnt-hazards"
  ]
}
---

# CDNA4 ISA 指令与章节检索

本索引对应[CDNA4 ISA 2025-08-05](cdna4-isa-source.md)，用于MI350分区。它保留608页原始指令参考的入口，不把大量opcode伪代码重复抄成wiki。所有页号为**物理PDF页**；正文印刷页+8。

## 1. 按问题进入语义章节

| 原始章节 | 物理页 | 本库阅读入口 |
|---|---|---|
| Preface / conventions | 9–10 | [来源身份/范围](cdna4-isa-source.md) |
| 1 Introduction | 11–12 | [wave64/state](mi350-isa-wave64-state.md)；Figure1遗留MI300标签须注意 |
| 2 Program Organization | 13–15 | [wave64/state](mi350-isa-wave64-state.md)、[register/resources](mi350-isa-register-resources.md) |
| 3 Kernel State | 16–25 | [EXEC/VCC/PC/异常](mi350-isa-wave64-state.md)、[资源分配](mi350-isa-register-resources.md) |
| 4 Program Flow Control | 26–31 | [分歧控制](mi350-isa-wave64-state.md)、[waitcnt/hazard](mi350-isa-waitcnt-hazards.md) |
| 5 Scalar ALU Operations | 32–38 | 下文SALU类别、[源页p32](../../references/mi300-sources/cdna4-isa/page-032.txt) |
| 6 Vector ALU Operations | 39–48 | 下文VALU修饰、[源页p39](../../references/mi300-sources/cdna4-isa/page-039.txt) |
| 7 Matrix Arithmetic Instructions | 49–77 | [MFMA布局](mi350-isa-mfma-layouts.md)、[低精度/稀疏](mi350-isa-low-precision-sparse.md) |
| 8 Scalar Memory Operations | 78–81 | [SMEM寻址/ordering](mi350-isa-memory-ordering.md) |
| 9 Vector Memory Operations | 82–97 | [buffer/cache/atomic](mi350-isa-memory-ordering.md) |
| 10 Flat Memory Instructions | 98–102 | [flat/global/scratch](mi350-isa-memory-ordering.md) |
| 11 Data Share Operations | 103–107 | [LDS/permutation/transpose](mi350-isa-lds-permutation.md) |
| 12 Instructions | 108–565 | 下一表的逐opcode参考 |
| 13 Microcode Formats | 566–608 | 编码位域/枚举检索，不能代替语义章节 |

## 2. SALU / VALU / Packed / Matrix 并非同一执行类

### SALU

§5 p32–38：SALU每wave一个值，主要32bit整数、32/64bit按位与控制流；不能直接把VGPR或LDS当SALU源。SOP1/2/K/C/P分别编码一源、两源、带立即数、比较、控制类；具体opcode可能有特殊隐含源/目的。

![SALU五种编码，物理p32](../../references/mi300-sources/cdna4-isa/pages/page-032.png)

位图中SOP2有SSRC0/SSRC1及SDST，SOPC比较不带普通SDST，SOPP用SIMM16。SCC的意义不能统一为carry：有符号加减是overflow，比较为真假，逻辑为结果非零，move往往不改SCC（p34–36）。literal是附加DWORD，不等于inline constant编码。

### VALU

§6 p39–47：VOP1/2/C为紧凑32bit格式，VOP3A/B为64bit，后者扩充输入/修饰或scalar目的。VOPC默认比较写VCC，VOP3比较可选SGPR；CMPX还写EXEC。source0可表达一般源编码，VOP2的另一源字段是VGPR，不应假定两者完全对称。

[位图p39](../../references/mi300-sources/cdna4-isa/pages/page-039.png)可见VOP3A的ABS/OPSEL位置在VOP3B变成SDST；[p40](../../references/mi300-sources/cdna4-isa/pages/page-040.png)中VOP3P-MAI进一步复用这些位置为矩阵控制。

p40限制每指令最多一个SGPR源（同值可复用）；VCC作为隐含源占scalar source限制，ADDC/SUBB/CNDMASK不能再随意加入另一个SGPR/literal。VOP3 literal资格在p39与后续generic枚举呈现不同层次，**枚举中出现255并不保证该opcode可用literal**。

浮点NEG/ABS、OMOD与CLAMP作用不同。p41指出output modifiers在output denorm允许或IEEE mode开启时可能被忽略；p45的V_DOT2不采用普通denorm/round modes。不能把“所有F32都遵循MODE”当无例外规则。

### Packed与Matrix

VOP3P packed math通常在一个DWORD的高低16bit独立计算；有各自OPSEL/NEG字段，去掉普通ABS/OMOD。V_MAD_MIX虽用VOP3P，却不是两个独立packed运算（p47）。packed32变体处理一对DWORD，要求even VGPR。矩阵MAI则依wave级固定lane布局；VOP3P编码共同点不代表与packed math相同的数据通路或hazard。

## 3. 第12章：按家族定位具体指令

下表给**起始页**，相邻小节可能共页；不要机械截断最后一页的续段。

| 小节 | 家族 | 原文起点 |
|---|---|---|
| 12.1 | SOP2 | [p108](../../references/mi300-sources/cdna4-isa/page-108.txt) |
| 12.2 | SOPK | [p121](../../references/mi300-sources/cdna4-isa/page-121.txt) |
| 12.3 | SOP1 | [p127](../../references/mi300-sources/cdna4-isa/page-127.txt) |
| 12.4 | SOPC | [p145](../../references/mi300-sources/cdna4-isa/page-145.txt) |
| 12.5 | SOPP；send message见p158 | [p150](../../references/mi300-sources/cdna4-isa/page-150.txt) |
| 12.6 | SMEM | [p158](../../references/mi300-sources/cdna4-isa/page-158.txt) |
| 12.7 | VOP2；VOP3 encoding变体在p199 | [p181](../../references/mi300-sources/cdna4-isa/page-181.txt) |
| 12.8 | VOP1；VOP3 encoding变体在p228 | [p199](../../references/mi300-sources/cdna4-isa/page-199.txt) |
| 12.9 | VOPC；VOP3A encoding变体在p276 | [p228](../../references/mi300-sources/cdna4-isa/page-228.txt) |
| 12.10 | VOP3P / matrix family | [p276](../../references/mi300-sources/cdna4-isa/page-276.txt) |
| 12.11 | VOP3A & VOP3B | [p318](../../references/mi300-sources/cdna4-isa/page-318.txt) |
| 12.12 | LDS | [p465](../../references/mi300-sources/cdna4-isa/page-465.txt) |
| 12.13 | MUBUF | [p503](../../references/mi300-sources/cdna4-isa/page-503.txt) |
| 12.14 | MTBUF | [p523](../../references/mi300-sources/cdna4-isa/page-523.txt) |
| 12.15.1 | FLAT | [p528](../../references/mi300-sources/cdna4-isa/page-528.txt) |
| 12.15.2 | SCRATCH | [p543](../../references/mi300-sources/cdna4-isa/page-543.txt) |
| 12.15.3 | GLOBAL | [p549](../../references/mi300-sources/cdna4-isa/page-549.txt) |
| 12.16 | DPP / SDWA限制 | [p564](../../references/mi300-sources/cdna4-isa/page-564.txt)、[p565](../../references/mi300-sources/cdna4-isa/page-565.txt) |

精确热点：S_BARRIER与S_WAITCNT [p153](../../references/mi300-sources/cdna4-isa/page-153.txt)；PERMLANE_SWAP [p226](../../references/mi300-sources/cdna4-isa/page-226.txt)–[p227](../../references/mi300-sources/cdna4-isa/page-227.txt)；DS_SWIZZLE [p480](../../references/mi300-sources/cdna4-isa/page-480.txt)–482；DS_PERMUTE/BPERMUTE [p482](../../references/mi300-sources/cdna4-isa/page-482.txt)–484。

## 4. 第13章：编码索引

| 格式 | 物理起点 | 需要同时参考 |
|---|---|---|
| 总格式宽度 / endian | p566 | little-endian；未列位reserved；SCALE128bit扩展另查p64，不能只看普通32/64表 |
| SOP2 / SOPK / SOP1 / SOPC / SOPP | p567 / 569 / 570 / 572 / 574 | 第5章的合法源与SCC语义 |
| SMEM | p574–575 | 第8/9章GLC；signed offset仅部分opcode |
| VOP2 / VOP1 / VOPC | p576 / 578 / 580 | 第6章限制、第12.16限制 |
| VOP3A / VOP3B | p585 / 592 | scalar destination有无、修饰位与opcode |
| VOP3P / MAI | p594 / 595–596 | 第7章广播字段复用、SCALE、sparse SRC2 |
| SDWA / SDWAB / DPP | p598 / 598–599 / 599–600 | [DPP图p599](../../references/mi300-sources/cdna4-isa/pages/page-599.png)、[控制表p600](../../references/mi300-sources/cdna4-isa/pages/page-600.png) |
| DS | p600–602 | ACC字段、第11章地址和M0 |
| MTBUF / MUBUF | p603 / 604 | typed/untyped格式来源不同 |
| FLAT / GLOBAL / SCRATCH | p606 / 607 / 608 | 共同format的SEG不同，合法操作仍按各族 |

完整位表用[全文](../../references/mi300-sources/cdna4-isa/text.txt)检索具体字段，或[document.json](../../references/mi300-sources/cdna4-isa/document.json)读取TOC与逐页索引。所有页都有 `page-NNN.txt` 及 `pages/page-NNN.png`；位图必须看整页图，不以PDF嵌入raster数量判断是否有图。

## 5. 检索时保留的不确定性

- p108双类型后缀说“首项目的、第二项源”；p567却反过来。应查具体指令的操作说明/伪代码，不能由一条后缀规则自动翻译整个ISA。
- opcode表数字是枚举，不是指令cycle。S_WAITCNT条目右边12、S_BARRIER右边10不代表延迟。
- p594/596编码位范围与常量宽度可疑、p64SCALE前缀冲突，源图和字段未做汇编器交叉验证。
- 本索引覆盖所有章和指令家族，但没有声称逐条审查第12章全部伪代码，也没有新造编译器、PMC绑定或性能数据库。
- 视觉审查页清单与未审查边界见[来源coverage](cdna4-isa-source.md)和[审计JSON](../../references/mi300-sources/cdna4-isa/visual-review.json)。

[来源](cdna4-isa-source.md) · [MI300资料总入口（跨代导航）](../mi300/mi300-index.md)
