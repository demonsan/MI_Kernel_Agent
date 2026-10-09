---
{
  "id": "omniperf-201-mi300-mi350-comparison",
  "title": "Omniperf 2.0.1 性能模型与 MI300/MI350 Wiki 对照",
  "type": "technique",
  "arch": "common",
  "classification": "private",
  "confidence": "inferred",
  "tags": ["Omniperf", "rocprofiler-compute", "MI2XX", "mi300", "mi350", "performance-model", "cache-hit", "normalization", "memory-type", "LDS"],
  "ip_blocks": ["CU", "LDS", "SQ", "TA", "TCP", "SQC", "TCC", "SPI", "CPC"],
  "sources": ["omniperf-201-performance-model-source", "mi300-bandwidth-source", "mi350-architecture", "mi350-perfmon", "cdna4-isa"],
  "related": ["mi300-index", "mi350-index", "mi300-soc-topology", "mi350-arch-lds", "mi350-pmc-units-normalization", "mi350-pmc-memory-latency-tlb"]
}
---

# Omniperf 2.0.1 性能模型与 MI300/MI350 Wiki 对照

> **作用域：**[在线原文](https://rocm.github.io/rocprofiler-compute/performance_model.html)主要建模 MI50/MI100/MI2XX，示例是 MI250 + ROCm 5.6.0 + Omniperf 2.0.0；不是 MI300/MI350 的 profiling 报告。表内“已覆盖”仅指**本地 PDF 的来源陈述**，并非从 Omniperf 迁移得到的硬件验证。跨来源比较和下面的诊断建议是 **inferred**；不宣称事件已绑定，也不从旧页面生成新代 rocprof 指标。

## 1. 哪些是差异，哪些已有覆盖

| 主题 | Omniperf 2.0.1 页面（旧范围） | MI300 / MI350 wiki 独立证据与处理 |
|---|---|---|
| wave 和调度 | CDNA2 wave64、4×16-lane SIMD、8 slots/SIMD；调度器“最多5 IPC”是按 VALU/VMEM/SALU-or-SMEM/LDS/branch 分组的**简化模型**，且原文承认 internal instructions 的例外。 | [MI300 拓扑](../mi300/mi300-soc-topology.md)、[MI350 资源](../mi350/mi350-arch-registers-occupancy.md)已有 wave64、4 SIMD、8 slots/SIMD；[MI350 SQ 事件](../mi350/mi350-pmc-compute-mfma.md)另有 `SQ_ACTIVE_INST_VALU2` 与 MFMA/VALU coexec，不把旧“5 IPC”当 MI350 峰值或独立流水线数量。 |
| LDS | 旧范围为 **32 banks×4B**；原文模型整体128B/clock，单 SIMD pair 读返回64B/cycle；同地址多 lane 读可广播，bank conflict（不同地址同bank）与 atomic address conflict（同地址更新）不同。 | [MI350 架构表](../mi350/mi350-arch-lds.md)给 **MI300 32 banks、MI350 64 banks**；MI350 读256B/cycle/CU，而 dword×1/×2/×4 写为64/85/102B/cycle/CU，地址与写数据共享总线。**128B/clock 不得迁到 MI350 读路径**；bank 映射/同址写行为应依目标 ISA/验证，不能从旧例子推定。 |
| vector L1 行粒度 | 旧范围 vL1D 为 **64B/line**，其 Cache Bandwidth 按请求整行乘 line size，并非有效 payload。 | [MI300 TCP](../mi300/mi300-tcp-cache.md)、[MI350 Vector L1](../mi350/mi350-arch-vector-l1.md)均列 **128B/line**、约32KB实例；旧64B换算为 MI300/MI350 字节会少计一倍。按实际请求端点与 line/sector 粒度区分“lookup bytes”“返回 bytes”“有效载荷 bytes”。 |
| L2 行/实例 | 原文 MI100 为64B/line、MI2XX 为128B/line；MI100/MI2XX 写32个channel/accelerator。 | [MI300 GL2](../mi300/mi300-gl2-fabric.md)是128B/line、16 channels/**XCD**；[MI350 L2](../mi350/mi350-arch-l2-paths.md)有其自身分组路径。**旧32/accelerator不能与新16/XCD直接比较总数或分母**；先固定 GPU partition 和有效实例。 |
| MFMA/寄存器 | MI2XX 的 VGPR/AGPR 分区及 `v_accvgpr_*`、MFMA shadow 与 co-exec 依旧型号指令而变；旧 FLOP 公式不代表所有操作。 | [MI300 资源算例](../mi300/mi300-occupancy-resources.md)同时计 Arch/Accum VGPR；[MI350 MFMA](../mi350/mi350-arch-compute-mfma.md)及[计算 PMC](../mi350/mi350-pmc-compute-mfma.md)区分形状、issued instructions、MOPS 与 busy/coexec cycles。不能把 MI2XX 每条指令的 FLOP、周期或 AGPR 静态布局套入新代。 |
| 指令计数与 EXEC | 旧报告 Instruction Mix 计**发射**而非真实 lane 操作，EXEC=0 仍可能计该指令；旧 FLOP 约定 ADD/MUL/TRANS=1、FMA=2 每 lane，packed 指令计数有近似。 | [MI350 wave 状态](../mi350/mi350-isa-wave64-state.md)已有零 EXEC 仍发射；[MI350 ISA MFMA](../mi350/mi350-isa-mfma-layouts.md)还说明 MFMA 对 lane mask 的**例外**。本地 [PMC 定义](../mi350/mi350-pmc-compute-mfma.md)的 MFMA MOPS÷512 与普通 VALU ops 不是 Omniperf 的旧缩放；必须验证目标 profiler 实现和 mask/packed 规则才可报有效 FLOPs。 |
| 前端和内存路径 | TA→UTCL1→TCP/TC→TD→CU；L2 除向量客户端外还服务 scalar、instruction、CP。 | [MI300 TA/TCP](../mi300/mi300-ta-coalescing.md)、[MI350 Vector L1](../mi350/mi350-arch-vector-l1.md)和[MI350 memory PMC](../mi350/mi350-pmc-memory-latency-tlb.md)已有更详细端点/反压。旧页面的 TA Coalescing 25–100% 不能替换 MI300 的 `4×TA_BUFFER_WAVEFRONTS/TA_BUFFER_TOTAL_CYCLES`，即使二者恰好有相同取值范围。 |
| kernel launch 与 occupancy | CP→SPI→CU；旧版 profiler 可能串行化 concurrent kernels，因此“四个 scheduler pipes 的占比最高25%”是**测量条件导致的表象**。旧短 kernel occupancy 也可能失真。 | [MI300 CPC/SPI](../mi300/mi300-cpc-spi.md)、[MI350 CP/SPI](../mi350/mi350-arch-cp-spi.md)和[MI350 PMC 工作流](../mi350/mi350-pmc-workflow.md)已有 dispatch、资源及窗口限制；不可给新代设置25%正确阈值，也不能仅凭低 CU busy 推导后端瓶颈。 |

**特别注意：**旧页面未涵盖 MI300 的 AID/XCD/partition 拓扑或 MI350 的 LDS/direct-to-LDS、新低精度 MFMA、新 UTCL1/TCC 路径。已有 wiki 是这些主题的优先入口，而不是“旧模型已经确认新代一致”。[MI300 勘误](../mi300/mi300-corrections-ledger.md)与[MI350 索引的跨来源差异](../mi350/mi350-index.md)保留了本地 PDF 本身的冲突。

**额外的旧文公式边界（inferred）：**原文 Wavefront Launch Stats 把总 waves 写成 `ceil(Grid Size / 64)`；这只在单 workgroup 或每 workgroup 的线程数为64整数倍等条件下成立。对 `G` 个相同且完整、每组 `B` 个 work-items 的 wave64 dispatch，按**每组独立分配 wave**，应计算 `G × ceil(B / 64)`；例如2组×96 threads需要4个wave，而 `ceil(192/64)=3`。这是基于 [MI300](../mi300/mi300-soc-topology.md) 与 [MI350](../mi350/mi350-arch-registers-occupancy.md) 的 wave64 和 workgroup 单CU范围推导，不是实测 profiler 修正；若用 `SQ_WAVES` 等计数，还要核查 context save/restore、实例和窗口。[MI350 wave 入口页](../mi350/mi350-pmc-compute-mfma.md)已提示这类口径约束。

## 2. 原页面补充的计数语义：可用作排查提问，不可直接套公式

### 命中率不等于已取回数据、同名指标不等于同计数域

原文 Vector L1 和 L2 的 hit-on-miss 解释为：**同一 cache line 的第一次请求仍在等待时，后来请求可能已经计作 hit**；高 hit rate 因而不保证低延迟。原文 Scalar L1D 和 L1I 把这种重叠请求记入 **duplicated miss**，不是同一个 numerator/denominator。它还指出旧型号 UTCL1 不计这种 hit-on-miss。三个层级的“miss”不能简单相加，`1 − miss/req` 是否是工具给出的 hit rate 必须查定义。

**与新代的差距：**[MI350 TCP/TCC 文档计数](../mi350/mi350-pmc-memory-latency-tlb.md)列 cache access/miss，`TCC_MISS` 明确**含 UC read**，且 `SQC_DCACHE_MISSES` 的 Definition 竟写 hits；SQC duplicate-miss 增强项只有名称。现有来源**没有证实 MI300/MI350 重现旧版各层 hit-on-miss 规则**。诊断时并排看 TCP/TCC 命中、pending/inflight、response latency 与 UC/bypass；没有目标 RDL/定义及受控对照，拒绝给出“真实重用率”或已验证 miss 公式。

### 分清 wall-time、wave 累计、单位和峰值

[原文 Definitions / Normalization units](https://rocm.github.io/rocprofiler-compute/performance_model.html)列 `per_kernel` 原始总量、`per_wave` 除 launched waves（**Omniperf 当时默认**）、`per_cycle` 除 CP kernel cycles、`per_second` 除 CP kernel time；是**工具输出选项**而非 MI350 原始 counter 单位。旧版 Kernel Time/Cycles 带 CP 调度开销；Wave Cycles 是每波的累计/归一化，不能直接与 kernel wall cycles 比；原文还警告极短运行（约远小于 1ms）的 occupancy 可能不准。MI300 的[wave life 勘误](../mi300/mi300-corrections-ledger.md)和 MI350 的[Qcycles/level 积分](../mi350/mi350-pmc-units-normalization.md)已另有作用域；不能将上述 Omniperf 除数当成它们的运行时绑定公式。

原文的 `speed-of-light` 峰值有些用 `rocminfo` **最大时钟**算理论上限，不等于该 workload 的持续实测频率；L1/L2 带宽常为整行 lookup bytes，和有用数据字节、HBM/远端链路流量不是同一量。FLOPs/s 又区分 VALU 与 MFMA。比较 MI300/MI350 前应保存 GPU SKU/partition、有效时钟、counter版本/预缩放、实例数、时间窗口、操作数定义与请求字节口径；[MI350 单位页](../mi350/mi350-pmc-units-normalization.md)有 LDS÷64、MFMA÷512、TCC32B 与 cycle/Qcycle 的独立规则。

### LDS 冲突分类、指令与时间指标不能互换

旧版 LDS 模型把**不同地址落同bank**与**多个 lane 对同地址 atomic**分开；同址只读广播不等于bank conflict，同址非原子写在旧文中通常是未定义行为。其 Bank Conflict Rate 是冲突处理周期与无冲突基准周期的比值，旧版上限96.875%依赖**旧32-bank调度模型**，不能作 MI350 阈值。[MI350 PMC](../mi350/mi350-pmc-compute-mfma.md)分别列 `SQ_LDS_BANK_CONFLICT`、`SQ_LDS_ADDR_CONFLICT`、`SQ_LDS_UNALIGNED_STALL`，**单位是cycles**；不等于冲突发生次数，更不能按旧版比例生套。MI350 bank/宽度及 ISA 约束见[架构 LDS](../mi350/mi350-arch-lds.md)和[ISA LDS](../mi350/mi350-isa-lds-permutation.md)。

### Memory space × allocation type × location 是三个问题

旧页面 Definitions 区分 LLVM/HIP **address space**（global、flat/generic、LDS/local、private/scratch、constant）、物理**归属地**（本地HBM、远端GPU、host）及缓存/一致性**allocation type**（UC/NC/CC/RW；与 coarse/fine-grained 关联）。`flat` 是地址空间选择，不等于 host/remote；`private` 可能发生 scratch/stack 流量，不能把所有 VMEM 当用户 global 数据；`__constant__` 访问也只有编译出合适的 uniform scalar load 才可能走 scalar L1，不能仅凭声明保证 SQC 命中。[MI350 ISA 内存页](../mi350/mi350-isa-memory-ordering.md)记录当前指令与缓存策略，旧 MI2XX 的 UC/NC/CC/RW 对 hipMalloc*/hipHostMalloc* 的具体映射**不可迁移为新代默认**。

旧版 L2↔fabric 实验还展示读/写/atomic、32/64B 事务尺寸与 local/remote、uncached 标签**可以重叠**；MI250 的一条64B uncached read 会被记作两条32B uncached read，于是该工具的 `Uncached Read Traffic` **可达200%**，并非数据量真的增长一倍。这个数字只解释其旧模型和示例，**不用于 MI300/MI350**：MI350 的 EA 尺寸分项包括32/64/128B request，而目的地 DRAM/GMI/IO 的32B单位列为 traffic，见[MI350 PMC 单位](../mi350/mi350-pmc-units-normalization.md)和[内存事件](../mi350/mi350-pmc-memory-latency-tlb.md)。按目的地、请求数、字节数、原子是否重复入写类分开核验；不要把目的地请求比例直接称为字节带宽占比。

## 3. 入库与使用护栏

1. **已覆盖**：MI300/350 的拓扑、LDS、新代 ISA、VMEM/TCP/TCC 路径、资源和部分 PMC 端点已有独立来源；回到上表的本地链接看具体参数。**新增**：缓存 hit-on-miss vs duplicated miss 的旧版定义、Omniperf 输出归一化/峰值的陷阱、memory space/type/location 三轴和旧 fabric 分类不互斥的示例，统一放在本页且限定源范围。
2. **尚未覆盖/不可证明**：MI300/MI350 实际使用的 Omniperf 面板公式、各 cache 的 hit-on-miss 计数、UC 分裂和最大 IPC；需要**目标机器工具版本与指标表达式/RDL、硬件文档或可复现受控实验**。仅通过同名 counter 无法证明。
3. **没有实测性能结论**：旧示例的命令/数值不是 MI300/MI350 的测量；本页不提供 rocprof selector，也不对用户机器触发 profiling。原文自身有笔误/矛盾，[来源页](omniperf-201-performance-model-source.md)单独记载。若需要比较，先固定代码、二进制、workload、环境和测量协议，再验证 capture 的可观测性与 runtime binding。
