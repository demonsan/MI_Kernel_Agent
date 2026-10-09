---
{
  "id": "mi350-isa-lds-permutation",
  "title": "MI350 / CDNA4 ISA：LDS、跨 lane 置换与矩阵转置 load",
  "type": "instruction",
  "arch": "mi350",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "mi350",
    "cdna4",
    "lds",
    "ds",
    "permutation",
    "dpp",
    "transpose",
    "bank-conflict"
  ],
  "ip_blocks": [
    "LDS",
    "SIMD",
    "VALU"
  ],
  "sources": [
    "cdna4-isa"
  ],
  "related": [
    "cdna4-isa",
    "mi300-index",
    "mi350-isa-memory-ordering",
    "mi350-isa-mfma-layouts",
    "mi350-isa-waitcnt-hazards"
  ]
}
---

# CDNA4：LDS、置换与转置load

依据[CDNA4 ISA](cdna4-isa-source.md)第11章p103–107及第12/13章相关条目。本页讨论wave64，不采用MI400 LDS/WMMA/TDM结构。

## 共享语义与bank

![Figure6，物理p103](../../references/mi300-sources/cdna4-isa/pages/page-103.png)

Figure6画出两个workgroup，各自LDS与每work-item private memory；两个group共同连接global/constant memory，host memory位于另一框。它表达**共享作用域**，不是允许一个group直接访问另一个group的LDS。

§11.1 p103写160kB/CU、64banks、640DWORD/bank、32bit宽，DWORD连续落入banks。同bank并发请求可被串行化，影响有效带宽。正文还说wave读分四周期waterfall及可并发32个32bit访问，这些与bank数是不同描述，不能简单乘64得出“每周期每wave64访问”的实测吞吐。文档的“约一个数量级更快”及p104“2到64 cycles”是来源概述，不是本文benchmark。

inferred：padding/swizzle应基于实际每轮访问的bank分布和指令宽度验证；仅看到LDS指令多，不能断言bank conflict或端到端瓶颈。

[p104数据流图](../../references/mi300-sources/cdna4-isa/pages/page-104.png)画global→L2→L1→work-item，以及work-item↔LDS；正文另补buffer直接load-to-LDS，不在图里画出。**不能以图未画一条路径为证据否定direct load**。

## LDS地址与原子

§11.3 p105–106：单地址形式组合OFFSET1:OFFSET0为16bit立即偏移；双地址READ2/WRITE2/WREXCHG2各用独立offset，并按数据宽度缩放（ADJ=4或8），ST64还有对应倍数。M0必须初始化；不希望额外clamp时文档给0xFFFFFFFF，仍受硬件allocated region约束。

普通DS read/write、read2/write2与atomic的操作数/返回数据不同，atomic可返回pre-op值。返回何时可消费由LGKM wait管理，不由“LDS很快”代替。p106先称ADDR/offset是byte，atomic段又称ADDR为DWORD；本页不将任意一条单位写成全DS通用规则，实际代码应查具体opcode的CalcDsAddr定义。

## 置换不等于写LDS scratchpad

| 指令/机制 | source-reported语义 | 物理页 |
|---|---|---|
| DS_PERMUTE_B32 | forward/scatter：每lane指定目的lane；不访问LDS memory，可以无LDS allocation使用 | p482–483 |
| DS_BPERMUTE_B32 | backward/gather：每lane指定来源lane，可多个lane取同一来源；同样不访问LDS memory | p483–484 |
| DS_SWIZZLE_B32 | immediate控制4lane完全置换、32lane AND/OR/XOR映射，另有FFT/rotate模式；不读写DS banks | p480–482 |
| DPP | 附在VOP1/2/C后的第二DWORD，修改跨lane源选择，不是独立LDS读写 | p599–600 |
| V_PERMLANE16/32_SWAP_B32 | 两个VGPR之间交换16lane row或32lane半wave片段；源/目的均被改写 | p226–227 |

DS permute地址是 `(lane_id*4)` 加上偏移的byte形式，source/destination选择按 `((ADDR+OFFSET)/4)%64`（p482–484）。EXEC同时约束读/写；gather选到disabled source返回0。forward多个source指向同一destination时，p483伪代码说明最高编号source胜出；不要将这种冲突当原子累加。

源给出的简化四lane示例（**用于解释，不是wave4硬件**）：data={A,B,C,D}、addr={0,0,12,4}、EXEC全开时，PERMUTE结果{B,D,0,C}，BPERMUTE结果{A,A,D,B}（p483–484）。inferred：先明确是在“发送到哪里”还是“从哪里读取”，能避免将scatter与gather置换方向写反。

DS_SWIZZLE的32lane基本形式保留lane bit5，故在wave64内两个32lane组分别映射，不能假定它是任意64lane shuffle（p481–482）。

## DPP视觉字段与适用范围

![DPP第二DWORD，物理p599](../../references/mi300-sources/cdna4-isa/pages/page-599.png)

位条将ROW_MASK、BANK_MASK、modifier、BC、DPP_CTRL和真实SRC0并列。两个mask只控制**目的VGPR写lane**，不限制source fetch；DPP的“bank”不是VGPR物理bank，原文明确提醒。row是16lane分组。

[p600表94](../../references/mi300-sources/cdna4-isa/pages/page-600.png)分别列quad permutation、row shift/rotate/mirror、wave shift/rotate、row broadcast。64bit输入仅允许DPP_ROW*。第12.16 p564–565另列不能用DPP/SDWA的opcode，不能仅因generic encoding枚举含DPP就判某opcode合法。

PERMLANE交换会同时改写两个向量寄存器，不是只产生普通vdst；p226–227建议其用于BFP转换，并要求ABS/NEG/OMOD清零。相关VGPR/EXEC hazard见[等待页](mi350-isa-waitcnt-hazards.md)。

## Matrix transpose load：一条指令不覆盖整个矩阵

![§11.4转置load表，物理p106](../../references/mi300-sources/cdna4-isa/pages/page-106.png)

§11.4明确这些指令在LDS→VGPR时进行矩阵转置，用于column-major A或row-major B；**两条指令使用不同LDS地址及VGPR目的**覆盖互补K部分，执行前EXEC应为全1。

| 指令 | 每条结果 | 文档列出的第一条覆盖K集合 |
|---|---|---|
| DS_READ_B64_TR_B16 | 2 VGPR，16bit元素 | K0–3与8–11；下一条补4–7与12–15 |
| DS_READ_B64_TR_B8 | 2 VGPR，8bit元素 | K0–7、16–23、32–39、48–55 |
| DS_READ_B64_TR_B4 | 2 VGPR，4bit元素 | K0–15与32–47 |
| DS_READ_B96_TR_B6 | 3 VGPR，6bit元素 | K0–15与32–47；见[p107续表](../../references/mi300-sources/cdna4-isa/pages/page-107.png) |

LDS地址按数据大小对齐；一般≥64bit DS操作用even VGPR，**B96_TR_B6明确例外**。两条load产出的pack顺序还需匹配具体MFMA A/B布局，不应理解为通用二维transpose API。p106–107是概要表，未提供所有实际matrix坐标到byte地址的完整工作示例；这是尚待具体opcode/目标工具链验证的覆盖边界。

inferred流水线检查：load-to-LDS的memory地址与LDS目的→所需wait与workgroup barrier→DS transpose的两次互补读取→LGKM完成→MFMA寄存器布局/对齐→矩阵hazard。任何一步省略都不能靠“都在同一CU”证明安全。

[来源](cdna4-isa-source.md) · [MI300资料总入口](../mi300/mi300-index.md) · [MFMA布局](mi350-isa-mfma-layouts.md) · [memory](mi350-isa-memory-ordering.md)
