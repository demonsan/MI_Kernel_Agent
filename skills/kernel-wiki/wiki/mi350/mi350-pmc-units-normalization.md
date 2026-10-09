---
{
  "id": "mi350-pmc-units-normalization",
  "title": "MI350 PMC单位、Level累积与派生指标归一化",
  "type": "technique",
  "arch": "mi350",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "mi350",
    "pmc",
    "units",
    "normalization",
    "level-counting",
    "latency",
    "occupancy",
    "derived-metric"
  ],
  "ip_blocks": [
    "SQ",
    "SQC",
    "LDS",
    "TCP",
    "UTCL1",
    "TCC",
    "SPI",
    "GRBM"
  ],
  "sources": [
    "mi350-perfmon"
  ],
  "related": [
    "mi300-index",
    "mi350-perfmon",
    "mi350-pmc-families",
    "mi350-pmc-compute-mfma",
    "mi350-pmc-memory-latency-tlb",
    "mi350-pmc-workflow"
  ]
}
---

# MI350 PMC单位、Level累积与派生指标归一化

> 原始语义来自[MI350规范](mi350-perfmon-source.md)，置信度 `source-reported`。本文给出的代数换算、聚合及保护条件单独标 **inferred**，不是厂商勘误，也不是硬件测量。事件名称与selector的 rocprof binding 均 **UNVERIFIED**（指本页 PDF 源事件名；rocprofiler-compute gfx950 瓶颈映射的绑定已在 MI355X 验证一次，见[瓶颈分诊](mi350-bottleneck-triage.md)，scope 限该节点与工具链）。

## 1. Unit列必须与Definition一起读

| 源事件或族 | Unit列 / Definition的实质含义 | 原页 |
|---|---|---|
| `SQ_INSTS_LDS_LOAD_BANDWIDTH`、`SQ_INSTS_LDS_STORE_BANDWIDTH`、`SQ_INSTS_LDS_ATOMIC_BANDWIDTH` | 列写Bytes，定义为相应LDS traffic的 **bytes divided by 64**；是流量累计，不是每秒速率 | [P9 表3 ID54–56](../../references/mi300-sources/mi350-perfmon/pages/page-009.png) |
| `SQ_INSTS_VALU_MFMA_MOPS_I8`及F6F4/F8/F16/BF16/F32/XF32/F64分项 | Unit分别IOPs/FLOPs，定义为matrix math **operations（add or mul 各计一次）performed divided by 512** | [P10 表4 ID63–70](../../references/mi300-sources/mi350-perfmon/pages/page-010.png) |
| `SQ_INSTS_VALU_FLOPS_FP16/FP32/FP64`、对应TRANS、`SQ_INSTS_VALU_IOPS` | 定义为vector operations数；**没有**沿用MFMA的除512说明 | [P10 表4 ID71–77](../../references/mi300-sources/mi350-perfmon/pages/page-010.png) |
| `TCC_READ_SECTORS`、`TCC_WRITE_SECTORS`、`TCC_ATOMIC_SECTORS` | 列写Bytes，定义为 **32-byte** 单位的traffic | [P15 表14 ID221–223](../../references/mi300-sources/mi350-perfmon/pages/page-015.png) |
| `TCC_EA0_WR_UNCACHED_32B`、`TCC_EA0_RD_UNCACHED_32B` | uncached write/atomic、read traffic，32-byte单位 | [P16 ID243/256](../../references/mi300-sources/mi350-perfmon/pages/page-016.png) |
| `TCC_EA0_RDREQ_DRAM_32B`、GMI/IO读流量及各目的地WRITE/ATOMIC_32B | 目的地分类流量，32-byte单位；目的地分类不是自动的本地/远端映射 | [P16 ID272–280](../../references/mi300-sources/mi350-perfmon/pages/page-016.png) |
| `TCC_EA0_RDREQ_32B`、`..._64B`、`..._128B` | Unit是 **#**，分别计32/64/128-byte **请求数量**；区别于上行的32B流量单位 | [P16 ID253–255](../../references/mi300-sources/mi350-perfmon/pages/page-016.png) |
| `SQ_WAVE_CYCLES`、`SQ_WAIT_*`、`SQ_ACTIVE_INST_*`、`SQ_INST_CYCLES_*` | **Qcycles**；`SQ_BUSY_CU_CYCLES`亦为QCycles | [P10](../../references/mi300-sources/mi350-perfmon/pages/page-010.png)、[P11](../../references/mi300-sources/mi350-perfmon/pages/page-011.png)、[P12](../../references/mi300-sources/mi350-perfmon/pages/page-012.png) |
| `SQ_VALU_MFMA_BUSY_CYCLES`、`SQ_VALU_MFMA_COEXEC_CYCLES` | 普通 **cycles**，不能因为同属SQ就统一乘4 | [P11 ID94–95](../../references/mi300-sources/mi350-perfmon/pages/page-011.png) |
| `SQ_THREAD_CYCLES_VALU` | 列写Cycles，定义带 **number of active threads** 加权，不是单一墙钟周期数 | [P11 ID96](../../references/mi300-sources/mi350-perfmon/pages/page-011.png) |
| SPI RA资源不足 | wave/VGPR/SGPR full为累计 **SIMDs**；LDS/BAR/BULKY full为累计 **CUs**；TMP/RES/TGLIM/WVLIM等是cycles | [P17 表15](../../references/mi300-sources/mi350-perfmon/pages/page-017.png)、[P18](../../references/mi300-sources/mi350-perfmon/pages/page-018.png) |

### 条件式恢复绝对量（inferred）

令 `C` 是**符合上述Definition且未经profiler再次预缩放**的读数，则：

- LDS字节量 = `64 × C_LDS_BANDWIDTH`。
- MFMA操作量 = `512 × C_MFMA_MOPS`；保留整数/浮点和dtype分类。这里 `MOPS` 是matrix math operations（[P29 Glossary](../../references/mi300-sources/mi350-perfmon/pages/page-029.png)），不能因为前缀M就再乘一百万。规范已用add或mul计操作，不应再无条件乘2。
- TCC sector/目的地32B流量 = `32 × C` bytes。
- 若EA读尺寸分项覆盖目标请求且互斥，读请求载荷字节量可写 `32 R32 + 64 R64 + 128 R128`；这是请求尺寸对应的流量解释，不保证等于外部链路线上实际传输字节。
- Qcycles换成cycle-equivalent计数量需乘4，但 **计数空间仍然保持wave/arbiter/CU等原范围**；这一步不能把多wave累积变成kernel elapsed time。QCYCLE在[P30](../../references/mi300-sources/mi350-perfmon/pages/page-030.png)展开为Quad Cycle。

没有运行时定义证据时，不能确定采集工具是否已经乘过64/512/32，故**不能仅凭CSV列名实施上述转换**。更不能从 `BANDWIDTH` 或 `FLOPS` 名称推断读数已经是bytes/s或ops/s。

## 2. Level、accumulator与采样节拍

[物理P12 表7](../../references/mi300-sources/mi350-perfmon/pages/page-012.png)区分两类：

| 事件 | 源定义 |
|---|---|
| `SQ_LEVEL_WAVES` | 采样瞬间inflight waves数量 |
| `SQ_IFETCH_LEVEL` | inflight instruction-cache fetch requests |
| `SQ_INST_LEVEL_VMEM` | inflight VMEM instructions |
| `SQ_INST_LEVEL_SMEM` | inflight scalar-data-cache instructions |
| `SQ_INST_LEVEL_LDS` | inflight LDS instructions |
| `SQ_ACCUM_PREV_HIRES` | 与level配对，每cycle累积 |
| `SQ_ACCUM_PREV` | 与level配对，每4cycles累积一次 |

注意：`TCP_CLIENT_UTCL1_INFLIGHT`（[P15](../../references/mi300-sources/mi350-perfmon/pages/page-015.png)）和 `TCC_EA0_WRREQ_LEVEL / ATOMIC_LEVEL / RDREQ_LEVEL`（[P16](../../references/mi300-sources/mi350-perfmon/pages/page-016.png)）的定义直接说 **accumulated inflight**。不能把所有名字有LEVEL的事件都当SQ式末时刻快照，或一律再配SQ_ACCUM_PREV。

### 必须看图：并发数量不是累计发生数

![MI350物理P26：Figure 1与积分公式](../../references/mi300-sources/mi350-perfmon/pages/page-026.png)

图1中横条Event1–Event5表示不同发生项的持续区间；竖虚线 `t` 与 **Event1、Event2、Event4** 三条相交，因此标 `L(t)=3`。它不是“截至t共发生3项”：图中有开始和结束时间，目标是对每一瞬间的并发数量累积。源文将CU上的wave例子解释为平均wave生命周期及 **Shader Engine上平均active wave数**；这不是自动归一化到每CU的occupancy百分比。

### 原公式矛盾：不静默纠正

**source-reported，物理P26图像：**

```text
I(T) = ∫[0,T] L(t) dt
```

源文称 `T` 为profiling duration，`N` 为total occurrences。然而[物理P27](../../references/mi300-sources/mi350-perfmon/pages/page-027.png)紧接着印：

```text
Average wavefront life      = L(T) / N
Average wavefront occupancy = L(T) / T
```

这是 `I(T)` 与 `L(T)` 的符号冲突。P27脚注还明确“本文默认高分辨率accumulator”；不能把text.txt漏掉的积分公式当成不存在。

**inferred，量纲一致的候选解释（不是原文更正）：** 若 `A=I(T)` 是完整累积的occurrence×cycle面积，则候选平均life为 `A/N`（cycles/occurrence），平均并发为 `A/T_cycles`（occurrences）。`L(T)` 按P26定义只是在最终时刻的level，不应充当该面积。实际指标实现须保留源公式和勘误状态，等待RDL/官方解释或受控验证。

**inferred，低分辨率限制：** `4 × SQ_ACCUM_PREV` 可以构造按4cycle采样的面积近似，但不保证与每cycle累积的HIRES逐项相同，尤其是短暂level变化或不足4cycles的边界。不能在缺少配置和节拍证据时只乘4便声称精确恢复。

## 3. 平均值之前先闭合端点和实例（inferred）

下列是从量纲与积分含义导出的使用条件，不是文档声明的完整profiler算法：

1. **同一计数对象。** VMEM level要配相同对象的发生数；SMEM latency有专用 `SQ_INSTS_SMEM_NORM`（[P11 ID102](../../references/mi300-sources/mi350-perfmon/pages/page-011.png)），不能随意换成普通SMEM指令数或SQC cache lookup数。
2. **同一窗口。** 如果窗口开始时已有在途请求，或结束时仍有请求未完成，`A/N`可能混合截断寿命与完整发生数。图1示例的T覆盖所有横条；源文未给出一般边界校正算法。记录warm-up/drain/滤波方式，无法闭合则不报告无条件平均寿命。
3. **同一实例集合。** 若每实例的 `A_i`、`N_i` 均为同端点、同窗口且互不重复计数，总体每次发生的加权均值为 `ΣA_i / ΣN_i`，不是无权平均 `mean(A_i/N_i)`。若实例表示链路不同阶段，同一请求可能在多处出现，不能按该式当独立发生项合并。
4. **分清系统总并发与每实例平均。** 同一T下 `ΣA_i/T` 是选中实例的总平均并发；再除以已知实例数才能称每实例平均。文档没有给出所有counter的实例数，不能借MI400拓扑补齐。
5. **时钟与作用域一致。** `cycle`、Qcycles、accumulated waves/SIMDs/CUs不能只按名称互除；free-running GPU、SQ、TCP、TCC周期与SPI window也不保证等同kernel墙钟。
6. **禁止max/max。** 最大分子与最大分母可能来自不同实例，得到的商没有对应的实际观察对象；应先配对，再按已声明归约计算。
7. **分母为0或缺失时不计算。** 未采集不是0；不同pass的数值不自动形成同一次执行的比值；必须先建立可比性。

## 4. 从量到速率，保留测量面（inferred）

- 吞吐候选式为 `operations / duration_seconds`，带宽候选式为 `bytes / duration_seconds`。duration必须与事件窗口对齐；busy cycles分母回答的是busy期间强度，不能替代elapsed time而仍称端到端吞吐。
- 若报告bytes/cycle，需要说明周期域、实例集合及是否按busy或free-running归一化；若转seconds需要对应的有效时钟证据，不能把请求设定频率当实际平均频率。
- DRAM/GMI/IO、LDS、TCP/TCC流量分别保留端点。不将各层traffic相加称“总内存带宽”，也不默认TCC traffic全部是HBM traffic。
- [P30](../../references/mi300-sources/mi350-perfmon/pages/page-030.png)与[P31](../../references/mi300-sources/mi350-perfmon/pages/page-031.png)明确十进制和二进制：GB=10^9、GiB=1024^3、MB=10^6、MiB=1024^2、KB=10^3、KiB=1024 bytes。报告数值时固定GB/s或GiB/s，不混用。

## 导航

[来源与矛盾登记](mi350-perfmon-source.md) · [事件族](mi350-pmc-families.md) · [计算与MFMA](mi350-pmc-compute-mfma.md) · [内存/延迟/TLB](mi350-pmc-memory-latency-tlb.md) · [工作流](mi350-pmc-workflow.md) · [MI300资料总索引](../mi300/mi300-index.md)
