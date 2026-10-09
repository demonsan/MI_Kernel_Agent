---
{
  "id": "mi350-isa-wave64-state",
  "title": "MI350 / CDNA4 ISA：wave64、程序状态与控制流",
  "type": "hardware",
  "arch": "mi350",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "mi350",
    "cdna4",
    "wave64",
    "exec",
    "vcc",
    "program-state",
    "divergence"
  ],
  "ip_blocks": [
    "CU",
    "SALU",
    "VALU"
  ],
  "sources": [
    "cdna4-isa"
  ],
  "related": [
    "cdna4-isa",
    "mi300-index",
    "mi350-isa-register-resources",
    "mi350-isa-waitcnt-hazards",
    "mi350-isa-instruction-index"
  ]
}
---

# MI350 / CDNA4：wave64 与程序状态

> 本页仅整理[CDNA4 ISA 2025-08-05](cdna4-isa-source.md)。MI350是本库分区；不是MI300 ISA，也不采用MI400 wave32规则。以下p均为物理PDF页（正文印刷页+8）。

## 执行层级与掩码

§1.1–2（p12–13）将一个wavefront定义为 **64个work-item**。dispatch生成1D/2D/3D网格，再组成wavefront；每work-item有自己的VGPR数据和地址。SALU每wave操作一个共享值，负责分支、循环及控制流；VALU/VMEM操作各lane的数据。

| 状态 | 作用与边界 | 来源 |
|---|---|---|
| PC（48bit） | byte地址；wave创建时指向首条指令；GET/SET/SWAP PC经偶对齐SGPR pair传递 | §3.1–3.2，p16–17 |
| EXEC（64bit） | 一bit一lane；影响一般VALU、VMEM、LDS，**不影响SALU和branch** | §3.3，p17 |
| EXECZ | EXEC全零的汇总状态，可作跳过空路径的分支条件 | p17 |
| VCC（64bit）、VCCZ | compare/carry结果与全零摘要；VCC不等于EXEC | §3.9，p21–22 |
| SCC | scalar比较、carry/overflow、逻辑非零状态，随opcode而异 | §3.8、5.3，p21、34 |
| MODE / STATUS | MODE可由scalar操作设置舍入、denorm等；STATUS主要只读，部分特权例外 | §3.4–3.5，p17–19 |

普通vector compare按 `VCC[n] = EXEC[n] & test[n]` 产生完整掩码，不是只更新启用lane。V_CMPX可同时写compare目的和EXEC（p22、41）。**矩阵MFMA/SMFMAC是重要例外**：其规则表写明强制所有lane执行，不能将一般EXEC规则直接用于矩阵尾块（p52、58、70；见[矩阵页](mi350-isa-mfma-layouts.md)）。

§3.3明确：EXEC=0时硬件仍发射指令，**不会自动消除issue带宽开销**；文档建议CBRANCH或VSKIP。inferred：掩码全零不代表这段代码对调度“免费”；但是否值得插入分支需具体kernel分析，本文没有实测结论。

## 视觉核验：Figure1 不等于产品拓扑

![Figure1，物理p11](../../references/mi300-sources/cdna4-isa/pages/page-011.png)

图中从Host CPU/System Memory经MMIO和command processors到dispatch processor，再到CU中的VGPR/VALU、SGPR/SALU、PC、LDS；instruction/constant cache与memory controller也画出连接。**视觉才暴露的遗留标签**：整个处理器框仍写“MI300 Series Processor”。前言p9却明确CDNA4。因此本图只解释host/kernel的概念关系，不据此搬运MI300硬件数量，也不把CDNA4文档改称MI300。

## Branch、FORK/JOIN 与workgroup

- 分支目标相对“branch之后那条指令的PC”；S_GETPC/S_SWAPPC也相对next instruction；S_TRAP保存自己PC（§3.2 p17）。不要把S_TRAP保存地址与普通branch基准混用。
- S_CBRANCH的条件来自SCC、VCCZ/VCCNZ、EXECZ/EXECNZ等；S_CALL_B64保存返回地址并做相对跳转（§4.2 p26–27）。
- 同一workgroup可含最多 **16 waves / 1024 work-items**，可用LDS共享并以S_BARRIER同步；已S_ENDPGM的wave不再阻止存活wave的barrier（§4.3 p27）。这是**workgroup上限**，不是每CU或SIMD最大驻留wave数。

![Figure3，物理p30](../../references/mi300-sources/cdna4-isa/pages/page-030.png)

Figure3的紫色边框上部FORK先保存EXEC（SGPR pair）与CSP，下部JOIN后恢复EXEC，多条分支边汇到同一JOIN。图旁说明每控制流块保存状态用三SGPR；同页另有六深、每项128bit的控制栈。两者不是同一个“三寄存器硬件栈”。正文先处理active lane较少的分支，使每次分裂后至多剩一半，解释wave64下 `log2(64)=6` 深度（p30–31）。该方法针对复杂不可约控制流，文档建议普通路径优先用S_CBRANCH（p29）。

## 初始状态、异常与调试边界

§3.13 p24–25：compute wave启动时VGPR0装入workgroup内坐标，位布局 `{2'b00, Z[9:0], Y[9:0], X[9:0]}`；SGPR依配置装user data、workgroup IDs等。不能假定所有VGPR/TTMP都已清零；表8明确仅某些TTMP初始化。

§3.10–3.12 p22–24：

- TTMP写受privilege约束；TRAP_EN=0时不进入trap handler，S_TRAP转为NOP。
- exception状态sticky累积，不等于异常总会触发trap。
- memory violation可由LDS/VMEM对齐、非法flat aperture或只读地址写入引发；memory violation **不精确**，报告时PC可能已前进多条指令，保存PC不能直接定位faulting memory op。
- HW_ID/XCC_ID用于当前执行位置诊断；文档警告这些值可能在wave生命周期变化，不能用作稳定语义身份。

## 使用检查表（inferred）

1. 判定一段代码是wave共享控制还是per-lane数据操作。
2. 跟踪EXEC/VCC的不同生存期，尤其是SAVEEXEC、CMPX与恢复路径。
3. 对矩阵操作单独验证full-wave及输入填充，不能用普通masked load的结果直接假定矩阵尾块安全。
4. 要保护内存操作时在barrier前处理waitcnt；barrier不是自动memory drain，见[等待/屏障](mi350-isa-waitcnt-hazards.md)。

[来源/矛盾账本](cdna4-isa-source.md) · [MI300资料总入口](../mi300/mi300-index.md) · [寄存器资源](mi350-isa-register-resources.md)
