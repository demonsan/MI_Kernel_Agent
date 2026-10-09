---
{
  "id": "mi350-pmc-compute-mfma",
  "title": "MI350计算、MFMA、wave与流水线活动计数",
  "type": "counter",
  "arch": "mi350",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "mi350",
    "pmc",
    "compute",
    "mfma",
    "valu",
    "instruction-mix",
    "wave",
    "occupancy"
  ],
  "ip_blocks": [
    "SQ",
    "SQC",
    "LDS",
    "SPI"
  ],
  "sources": [
    "mi350-perfmon"
  ],
  "related": [
    "mi300-index",
    "mi350-perfmon",
    "mi350-pmc-families",
    "mi350-pmc-units-normalization",
    "mi350-pmc-memory-latency-tlb",
    "mi350-pmc-workflow"
  ]
}
---

# MI350计算、MFMA、wave与流水线活动计数

> 来源为[MI350 Performance Monitoring规范](mi350-perfmon-source.md)。下列“定义”是 `source-reported`；诊断方法和代数解释标 **inferred**。所有事件只是source-reported名称，rocprof binding/selector **UNVERIFIED**，无硬件测量、无可执行配置。（rocprofiler-compute gfx950 瓶颈映射走另一来源，绑定已在 MI355X 验证一次，见[瓶颈分诊](mi350-bottleneck-triage.md)，scope 限该节点与工具链。）

## 1. 指令数、操作数、busy周期是三条不同证据链

| 要回答的问题 | 源事件 | 源定义与不能忽略的边界 |
|---|---|---|
| 发出了多少指令？ | `SQ_INSTS`、`SQ_INSTS_VALU`、`SQ_INSTS_VALU_MFMA` | issued instructions，不是源文确认的retired指令，也不是操作数 |
| 哪种MFMA数据类型？ | `SQ_INSTS_VALU_MFMA_I8`、`..._F6F4`、`..._F8`、`..._F16`、`..._BF16`、`..._F32`、`..._XF32`、`..._F64` | 按数据类型统计MFMA instruction数量 |
| 执行了多少矩阵算术操作？ | `SQ_INSTS_VALU_MFMA_MOPS_*` | matrix math operations（add或mul各计一次）performed/512；I8为IOPs，其余本表类型为FLOPs |
| MFMA ALU忙了多久？ | `SQ_VALU_MFMA_BUSY_CYCLES` | MFMA ALU busy cycles |
| MFMA忙时有无普通VALU发射？ | `SQ_VALU_MFMA_COEXEC_CYCLES` | MFMA VALU busy **且** normal VALU instruction issued 的cycles |

指令族来源：[物理P8 表1 ID1–26](../../references/mi300-sources/mi350-perfmon/pages/page-008.png)；运算族：[物理P10 表4](../../references/mi300-sources/mi350-perfmon/pages/page-010.png)；busy/coexec：[物理P11 表5 ID94–95](../../references/mi300-sources/mi350-perfmon/pages/page-011.png)。

**inferred：** 三者不可互相替代。多条指令可具有不同matrix shape或执行长度；“MFMA指令占比高”不自动等于“MFMA时间占比高”，busy高也不自动证明达到峰值ops/s。本文没有逐opcode每条操作数、峰值吞吐、sparsity约定、mask/padding处理细节，因此不从指令数猜FLOPs，也不生成硬件效率百分比。

### 普通VALU操作量另算

P10还给出 `SQ_INSTS_VALU_FLOPS_FP16`、`..._FP32`、`..._FP64`、对应 `..._TRANS` 和 `SQ_INSTS_VALU_IOPS`，定义为vector operations，而**没有写除512**。P8的 `SQ_INSTS_VALU_ADD_F16/F32/F64`、MUL/FMA/TRANS等则是instructions。两组只因都含 `VALU` 不能合用同一缩放因子。

**inferred：** 仅当运行时输出确认为未预缩放原值，矩阵运算量才按 `512×MOPS` 解释；add和mul计数约定已在定义中，不能额外无条件乘2。要把不同dtype的ops相加，应声明是操作总数而非相同成本/峰值归一化；未确认TRANS与其他分类的包含关系时也不要相加冒充独立分项。

## 2. 流水线活动：Qcycles不能与普通cycles混用

| 源事件 | 原单位 | 原定义要点 |
|---|---|---|
| `SQ_WAVE_CYCLES` | Qcycles | waves在CU上停留的quad-cycles |
| `SQ_WAIT_ANY` | Qcycles | waiting for anything |
| `SQ_WAIT_INST_ANY` | Qcycles | waiting for any instruction issue |
| `SQ_ACTIVE_INST_ANY` | Qcycles | each wave正在处理instruction |
| `SQ_ACTIVE_INST_VALU2` | Qcycles | 两个VALU instructions issued |
| `SQ_ACTIVE_INST_VMEM / LDS / VALU` | Qcycles | SQ instruction arbiter处理相应instruction |
| `SQ_ACTIVE_INST_SCA` | Qcycles | arbiter处理SALU或SMEM |
| `SQ_ACTIVE_INST_EXP_GDS / MISC / FLAT` | Qcycles | 分别EXPORT/GDS、BRANCH/SENDMSG、FLAT |
| `SQ_INST_CYCLES_VMEM_WR / RD` | Qcycles | 发送VMEM地址与命令数据所需quad-cycles，不是等待完整内存返回的总延迟 |
| `SQ_INST_CYCLES_SMEM` | Qcycles | 执行scalar memory reads所需quad-cycles |
| `SQ_INST_CYCLES_SALU` | Qcycles | 执行non-memory-read scalar operations所需quad-cycles |
| `SQ_VALU_MFMA_BUSY_CYCLES / COEXEC_CYCLES` | cycles | MFMA忙/与normal VALU issued重合条件 |
| `SQ_THREAD_CYCLES_VALU` | Cycles | VALU使用量乘active threads，具有线程加权 |

来源：[物理P10 表5](../../references/mi300-sources/mi350-perfmon/pages/page-010.png)、[物理P11 续表](../../references/mi300-sources/mi350-perfmon/pages/page-011.png)。

**inferred：**

- `SQ_ACTIVE_INST_VALU2`与MFMA coexec不是同一谓词：前者写“两条VALU发射”，后者写“MFMA busy时普通VALU发射”，单位也不同。不能以一者代替另一者，更不能把二者相加当双发射周期。
- 同scope同窗口、同实例和普通cycle域成立时，`COEXEC/BUSY`可作为“MFMA忙周期内出现普通VALU发射的比例”候选。它不是普通VALU全部执行时间的覆盖率，也不是speedup。
- wait/active项的名称不足以证明互斥分区。未验证前，不声称 `WAIT_ANY+ACTIVE_INST_ANY=WAVE_CYCLES`，不把局部等待比例当kernel wall-time损失。
- `SQ_THREAD_CYCLES_VALU`不能直接除 `SQ_CYCLES` 就称lane利用率；必须先获得对应VALU活动分母、最大lane数量、实例聚合和active-thread计数规则。当前不提供未经证实的公式。

## 3. Wave入口统计不等于动态分支发散

[物理P9 表2](../../references/mi300-sources/mi350-perfmon/pages/page-009.png)定义：

- `SQ_WAVES`：送往SQ的waves。
- `SQ_WAVES_EQ_64`：恰64 active threads的waves。
- `SQ_WAVES_LT_64 / LT_48 / LT_32 / LT_16`：少于相应active-thread阈值的waves。
- `SQ_ITEMS`：送往SQ的valid threads。
- `SQ_WAVES_SAVED`：context-saved waves；`SQ_WAVES_RESTORED`：恢复后送往SQ的waves。

**inferred：** LT16 ⊆ LT32 ⊆ LT48 ⊆ LT64，这是累计阈值而非四个互斥直方图桶。若实例、窗口、线程口径一致，`LT64−LT48`可表示48–63 active threads范围，`LT48−LT32`表示32–47，`LT32−LT16`表示16–31；不要把四个LT计数直接相加。`SQ_ITEMS/SQ_WAVES`最多是该入口口径下的平均valid threads/wave，不是运行中EXEC mask的时间平均，也不是完整控制流divergence指标。context save/restore对重复计数的影响需另核实。

## 4. CU busy、wave lifetime与occupancy

[物理P12 表7–8](../../references/mi300-sources/mi350-perfmon/pages/page-012.png)给出：

| 事件 | 原义 |
|---|---|
| `SQ_CYCLES` | free-running SQ cycles |
| `SQ_BUSY_CYCLES` | SQ执行waves时busy cycles |
| `SQ_BUSY_CU_CYCLES` | **each CU** busy的QCycles |
| `SQ_LEVEL_WAVES` | inflight waves的level |
| `SQ_ACCUM_PREV_HIRES` | 配对level，每cycle累积 |
| `SQ_ACCUM_PREV` | 配对level，每4cycles累积 |

[物理P26 Figure 1](../../references/mi300-sources/mi350-perfmon/pages/page-026.png)把level解释为某瞬间并发发生数，并以积分面积派生平均生命周期/并发；文中wave并发例子的空间范围写 **Shader Engine**。下一页[P27](../../references/mi300-sources/mi350-perfmon/pages/page-027.png)的分子符号L(T)与前页I(T)冲突，完整保留和解释见[单位与归一化](mi350-pmc-units-normalization.md)。

**inferred：** `SQ_BUSY_CU_CYCLES`乘4仍是CU加权busy计数，不自动变成全GPU elapsed cycles。若要报告每CU occupancy、理论occupancy百分比、active CU比例，还缺少实例映射、有效CU数、槽位上限及同窗口分母，不能从这份PDF补出MI350的固定硬件数量。

## 5. 访存指令分类的重叠与LDS活动

[P8表1](../../references/mi300-sources/mi350-perfmon/pages/page-008.png)明确 `SQ_INSTS_VMEM_RD`与WR包含FLAT，并另列 `SQ_INSTS_FLAT`、`SQ_INSTS_FLAT_FLATSEG`、`SQ_INSTS_FLAT_NO_LDS`；LDS又有load/store/atomic分项。**inferred：** 把VMEM、FLAT、LDS等全加起来可能重复统计；不能直接构造互斥instruction mix饼图。

[P9表3](../../references/mi300-sources/mi350-perfmon/pages/page-009.png)还区分：

- `SQ_LDS_BANK_CONFLICT`、`SQ_LDS_ADDR_CONFLICT`：因bank/address冲突被stall的 **cycles**，不是冲突次数。
- `SQ_LDS_UNALIGNED_STALL`：处理flat unaligned load/store导致stall的cycles。
- `SQ_LDS_MEM_VIOLATIONS`：出现LDS memory violation的 **threads**。
- `SQ_LDS_ATOMIC_RETURN`、`SQ_LDS_IDX_ACTIVE`：atomic return / indexed operations的cycles。

这些行为不能从 `SQ_INSTS_LDS` 的指令数量推回时间；LDS BANDWIDTH的bytes/64缩放也不能给stall次数作归一化分母。

## 6. 计算诊断最小证据组合（inferred，非配置）

1. **先区分运算量与时间。** 记录MFMA dtype MOPS、issued MFMA instructions和elapsed time各自口径，而非用其中一个替代另外两个。
2. **检查发射与忙碌。** 对照MFMA busy/coexec与VALU2，但保留cycle/Qcycle单位和不同谓词；缺少同实例配对则不算比值。
3. **检查是否有工作可执行。** 看wave入口量、level/accumulator和SPI资源指标；低busy不能单独证明计算管线峰值低。
4. **再问为何停顿。** 将VMEM/LDS/SMEM相关等待与[内存路径事件](mi350-pmc-memory-latency-tlb.md)结合，保持局部端点；不得由一个stall计数推出全kernel瓶颈。
5. **验证增强项。** [P23表20](../../references/mi300-sources/mi350-perfmon/pages/page-023.png)仅为部分SQ FIFO full/duplicate miss项列名称，不能借其他架构定义补成已知周期或事件次数。

## 导航

[来源](mi350-perfmon-source.md) · [事件族](mi350-pmc-families.md) · [单位/Level公式](mi350-pmc-units-normalization.md) · [内存/延迟/TLB](mi350-pmc-memory-latency-tlb.md) · [工作流](mi350-pmc-workflow.md) · [MI300资料总索引](../mi300/mi300-index.md)
