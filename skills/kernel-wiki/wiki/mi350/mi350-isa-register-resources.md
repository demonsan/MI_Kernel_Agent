---
{
  "id": "mi350-isa-register-resources",
  "title": "MI350 / CDNA4 ISA：寄存器、LDS 分配与 occupancy 边界",
  "type": "hardware",
  "arch": "mi350",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "mi350",
    "cdna4",
    "sgpr",
    "vgpr",
    "accvgpr",
    "occupancy",
    "lds",
    "alignment"
  ],
  "ip_blocks": [
    "CU",
    "SIMD",
    "LDS"
  ],
  "sources": [
    "cdna4-isa"
  ],
  "related": [
    "cdna4-isa",
    "mi300-index",
    "mi350-isa-wave64-state",
    "mi350-isa-mfma-layouts",
    "mi350-isa-lds-permutation"
  ]
}
---

# MI350 / CDNA4：寄存器与资源约束

本页依据[CDNA4 ISA](cdna4-isa-source.md) §3、5、7；p为物理PDF页。**资源的架构可寻址范围、wave分配粒度、物理总量、occupancy不是同一概念**。本文不导入MI400的VGPR banking/驻留表。

## 来源直接给出的资源

| 资源 | source-reported | 精确位置 |
|---|---|---|
| Arch VGPR | V0–V255，每lane 32bit | 表2 p16 |
| AccVGPR | AV0–AV255，每lane 32bit，矩阵累加寄存器池 | 表2 p16、§7 p49 |
| VGPR总分配 | wave最多512总VGPR，两个类型各至多256；少于512时两类数目不必相等 | §3.6.4 p20–21 |
| VGPR分配粒度 | 8 DWORD；64bit ALU/memory操作要求偶对齐VGPR | p20–21 |
| SGPR分配 | §3.6.2写16–102，以16 DWORD为单位，逻辑0–101 | p20；须保留下文矛盾 |
| SGPR对齐 | 64bit值及PC用even pair；SMEM返回≥4 DWORD的data-GPR为4对齐 | p20、p81 |
| LDS | 每CU 160kB，64 banks × 640 DWORD/bank × 4B；单workgroup可请求160kB | §2.2.1 p14、§11.1 p103 |
| LDS分配 | per-workgroup（无workgroup时per-wave），连续1280B块、1280B对齐，无wrap | §3.6.5 p21 |

inferred：64×640×4=163,840B，即160KiB；正文使用“160kB”。此处仅解释单位，不另造产品LDS容量。

## Figure2：看清层级，不从图框数推occupancy

![Figure2，物理p14](../../references/mi300-sources/cdna4-isa/pages/page-014.png)

图中memory-side cache经crossbar连接L2，L2下方crossbar连接CU。每CU框包含自己的Texture R/W L1和160kB LDS，框内画多个SIMD/VGPR/VALU与SGPR/SALU。它支持“CU共享LDS、各lane有向量寄存器”的层级解释。示意标签中的SGPR 800×32、VGPR 512×32及SIMD0…3不是完整的分配/保留/调度公式；本页不据它们给出最大resident waves。

## 必须区别的别名与编码

表13/23（p33、41–42）把通用SGPR编码0–101、FLAT_SCRATCH102/103、XNACK104/105、VCC106/107、TTMP108–123、M0=124、EXEC126/127列开。

但表2 p16把SGPR写为S0–S103；§3.6.2 p20又称VCC在最高两SGPR（106/107），同段以“若分配16，通常两枚用作VCC”举例；p22再次称VCC为最高两用户SGPR。**本来源内部未充分澄清逻辑分配与固定别名的关系**，不能写成“102个通用+再自由用所有特殊寄存器”。VCC作为源还占用每指令scalar source限制（p22、40）。

表21 p38的GPR_ALLOC编码以4 VGPR为单位（0→4,1→8），与§3.6.4的8 DWORD分配粒度并列；表22 LDS_ALLOC为64 DWORD单位，而p92另说某LDSbase/size为32 DWORD单位。这些是不同上下文的字段描述且可能有遗留差异，不应拿其中任一单位替换p21的1280B实际分配说明。

## Matrix operand footprint与对齐

§7.1 p50：A/B输入与C/D可由Arch或Acc池提供，ACC[0]/ACC[1]控制A/B，ACC_CD控制C/D；SMFMAC的SRC2是稀疏索引，有不同规则，见[低精度/稀疏](mi350-isa-low-precision-sparse.md)。矩阵寄存器组连续，文本给出“首寄存器按操作数所需寄存器数对齐”的强要求（4个输入用4–7，不用5–8）。p52/p58规则表又只写even alignment；不能把后者视为自动取消前者，尤其F6六寄存器情形需目标工具链核验。

F8F6F4输入每矩阵、每lane使用F8=8、F6=6、F4=4个VGPR；16×16输出C/D用4个F32寄存器，32×32输出用16个（p58）。这说明降低输入位宽不等于同比降低累加器资源；参见[MFMA布局](mi350-isa-mfma-layouts.md)。

## 越界不等于安全访问

§3.6.1 p19–20、§6.2.3 p42：普通ALU越界源常读取SGPR0/VGPR0的**值**，不是常数零；越界目的不写结果或使操作nullify，具体因指令类不同。Memory/LDS source越界可能undefined；多目的操作任一目标越界可能整体不写。普通SALU目的越界也不表示SCC/EXEC副作用全部消失（p34）。

LDS限制到 `min(allocated_size, M0_limit)`；越界read返回0、write丢弃，有写宽度/size对齐前提（p20–21）。这是行为描述，**不是允许依靠越界替代边界检查**。

## Occupancy能说什么，不能说什么

source-reported：workgroup最多16waves/1024 work-items（p27），LDS/两类VGPR/SGPR都分配给wave或group。本文没有完整、无歧义的每SIMD驻留槽数/分配保留/全CU寄存器预算公式。

inferred检查顺序：

1. 从实际编译结果获取SGPR、Arch VGPR、AccVGPR和LDS申请量，按目标ABI/编译器验证粒度。
2. 保留矩阵C/D寄存器组与load-buffer活跃区间；区分A/B重用及独立累加器。
3. 资源变少仅意味着一个限制可能放松，不证明occupancy上升，更不证明性能上升。
4. 没有目标设备、编译器版本与测量，不输出“某kernel能驻留N waves”或瓶颈结论。

[来源与矛盾](cdna4-isa-source.md) · [MI300资料总入口](../mi300/mi300-index.md) · [LDS/置换](mi350-isa-lds-permutation.md)
