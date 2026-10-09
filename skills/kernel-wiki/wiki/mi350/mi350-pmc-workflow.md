---
{
  "id": "mi350-pmc-workflow",
  "title": "MI350 PMC采集规划：窗口、实例聚合与拒绝条件",
  "type": "technique",
  "arch": "mi350",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "mi350",
    "pmc",
    "workflow",
    "sampling",
    "aggregation",
    "dispatch",
    "guardrails",
    "unverified-binding"
  ],
  "ip_blocks": [
    "CPC",
    "SPI",
    "GRBM",
    "SQ",
    "TCP",
    "TCC",
    "UTCL1"
  ],
  "sources": [
    "mi350-perfmon"
  ],
  "related": [
    "mi300-index",
    "mi350-perfmon",
    "mi350-pmc-families",
    "mi350-pmc-units-normalization",
    "mi350-pmc-compute-mfma",
    "mi350-pmc-memory-latency-tlb"
  ]
}
---

# MI350 PMC采集规划：窗口、实例聚合与拒绝条件

> 本页没有可执行的rocprof配置。来源事实为 `source-reported`，工作流建议和保护条件为 **inferred**。本轮仅进行了文档/图像审阅，没有MI350硬件测量，也没有验证selector或profiler binding（指本页 PDF 源事件名；rocprofiler-compute gfx950 瓶颈映射的绑定已在 MI355X 验证一次，见[瓶颈分诊](mi350-bottleneck-triage.md)，scope 限该节点与工具链）。

来源：[MI350规范登记](mi350-perfmon-source.md)；事件检索：[计数器族](mi350-pmc-families.md)。架构分区是 `mi350`，不从MI300、MI400或gfx1250配置迁移事件编码、slot预算或instance拓扑。

## 1. “approved for ROCProf integration”不是绑定证明

[物理P7 Introduction](../../references/mi300-sources/mi350-perfmon/pages/page-007.png)说事件approved for ROCProf tool integration，定义适配自hardware RDL。第2章表格给出源文事件名、单位、描述，但没有可直接确认当前工具程序行为的runtime配置。

**inferred：** 在执行任何指标前至少分开下列状态：

| 证据层 | 此次状态 | 下一步需要什么 |
|---|---|---|
| PDF Event字段存在 | 主要400行已读；增强表有额外name-only项 | 保存原名、表ID、页码及语义冲突 |
| rocprof接受的MI350事件名 | **UNVERIFIED** | 与目标GPU/版本对应的工具事件枚举、受支持事件定义 |
| selector/模式/实例编程 | **UNVERIFIED** | MI350 RDL/regspec与工具实际加载配置；不能把表ID当selector |
| 编程与采集确实生效 | 未执行 | 运行时配置、采集日志、已知条件的受控验证 |
| metric可计算 | 取决于量纲/窗口/端点/实例/同次执行 | 分子分母配对与转换证据，冲突闭合 |

源名称中含`SQ_`、`TCP_`或`TCC_`只是名字存在的证据。即使名字与某另一GPU工具配置一样，也不能据此认定MI350的编码、scope或单位相同。**禁止用gfx1250 counter config补出MI350绑定；本组页面不修改data/pmc.json。**

## 2. 先选正确的窗口和dispatch层级

### SPI的窗口和busy是有pipe条件的（source-reported）

[物理P17 表15](../../references/mi300-sources/mi350-perfmon/pages/page-017.png)分别定义CS0–CS3：

- `SPI_CS0_WINDOW_VALID`等：由该pipe的 **perfcounter_start event** enable的cycles。
- `SPI_CS0_BUSY`等：该pipe中有outstanding waves的cycles。
- `SPI_CS0_NUM_THREADGROUPS`等：该pipe launched workgroups；`SPI_CS0_WAVE`等：launched waves。
- `SPI_CS0_CRAWLER_STALL`等：wave/event ordering FIFO满的cycles；`SPI_CS0_EVENT_WAVE`等：processed events **and** waves，不等于只计waves。
- `SPI_CSN_WINDOW_VALID / BUSY / NUM_THREADGROUPS / WAVE`：configured pipe，**default pipe:0**。

[P18 表15](../../references/mi300-sources/mi350-perfmon/pages/page-018.png)列出pipe0–3各queue0–7的`SPI_CSQ_Px_Qy_OCCUPANCY`以及各pipe总`SPI_CSQ_Px_OCCUPANCY`；源定义只写wave occupancy，没有把它们明确成百分比或给出完整快照/累积模式。

**inferred：** 采集前固定pipe、queue、dispatch过滤与perfcounter_start窗口。不能将默认pipe0的CSN与另一pipe计数互除；queue与pipe总量也不能在未验证包含关系前相加。窗口busy比例不是自动的kernel elapsed-time比例。

### SPI资源不足不是一种统一的“stall周期”（source-reported）

| 来源事件 | Unit与条件 |
|---|---|
| `SPI_RA_REQ_NO_ALLOC` / `SPI_RA_REQ_NO_ALLOC_CSN` | cycles：资源分配失败；CSN限定configured pipe，默认0 |
| `SPI_RA_RES_STALL_CSN`、`SPI_RA_TMP_STALL_CSN` | cycles：no resource fit / temp space分配失败 |
| `SPI_RA_WAVE_SIMD_FULL_CSN`、VGPR、SGPR对应项 | **累计SIMDs**：wave slots、VGPRs、SGPRs无法分配 |
| `SPI_RA_LDS_CU_FULL_CSN`、BAR、BULKY对应项 | **累计CUs**：LDS、barriers、Bulky无法分配 |
| `SPI_RA_TGLIM_CU_FULL_CSN`、`SPI_RA_WVLIM_STALL_CSN` | **cycles**：workgroup limit / wave limit |

来源：[P17 ID309–315](../../references/mi300-sources/mi350-perfmon/pages/page-017.png)、[P18 ID316–320](../../references/mi300-sources/mi350-perfmon/pages/page-018.png)。

**inferred：** RA full计数高可提示某资源约束值得检查，不等于该资源造成同等百分比的kernel耗时。SIMDs/CUs累计与cycles不能直接相加、取最大或归一化为同一种百分比；还需要有效实例数、资源请求发生口径与同pipe窗口。

### CPC的multi-XCC和master-XCD限制（source-reported）

[物理P19 表16](../../references/mi300-sources/mi350-perfmon/pages/page-019.png)提供：

- `CPC_ALWAYS_COUNT`为free-running CPC cycles；`CPC_TG_SEND`为送往SPI的workgroups。
- `CPC_ADC_VALID_CHUNK_NOT_AVAIL`描述在**multi-xcc mode**中dispatch walking进行时valid chunk不可用的cycles；`CPC_ADC_VALID_CHUNK_END`和`CPC_WALK_NEXT_CHUNK`也明确multi-xcc mode。
- `CPC_STALLED_BY_SE0_SPI`至SE3观察CPC被相应SPI阻塞的cycles。
- `CPC_LTE_ALL`原注释：“only **Master XCD** cares LteAll”。
- `CPC_SYNC_WRREQ_FIFO_BUSY`表示sync-counter request FIFO非空；`CPC_CANE_BUSY`表示有inflight sync-counter requests；`CPC_CANE_STALL`表示sync发送被CANE阻塞。
- `CPC_SYNC_FIFO_FULL_LEVEL`与`CPC_SYNC_FIFO_FULL`均列cycles；前者定义“# of cycles SYNC FIFO full last cycles”不够清晰，不能仅凭LEVEL推导它是SQ式level累加器。

**inferred：** 必须记录single/multi-XCC模式和master实例归属；不能把每XCD上的`CPC_LTE_ALL`盲目相加后当全系统同步时间。也不要从SE0–SE3名称反向导出完整物理拓扑或当前启用数量。

### GRBM给宏观busy，不给流水线时间分解

[P19 表17首行](../../references/mi300-sources/mi350-perfmon/pages/page-019.png)及[P20 续表](../../references/mi300-sources/mi350-perfmon/pages/page-020.png)定义`GRBM_COUNT`为free-running GPU cycles，`GRBM_GUI_ACTIVE`为GPU处理pending requests的busy cycles，并列CP/SPI/TA/GDS/TC/CPC/CPF/UTCL2/EA busy。`GRBM_TC_BUSY`涵盖Level-1 **or** Level-2 cache。

**inferred：** 多个block可以同时busy，因此不能把各block busy相加成总GPU时间，不能从GRBM_TC_BUSY分出L1/L2忙碌比例，更不能将它当HBM带宽。

## 3. 有边界的五步规划（inferred，概念方案）

1. **写出可证伪假设。** 例如“TCP→TCC返回路径比计算供给更值得检查”，而不是先断言HBM瓶颈。确定kernel、输入shape/dtype、复现参数、GPU分区和目标dispatch。
2. **查源语义与冲突。** 为候选事件保存source名、Unit、Definition、页码、端点、默认pipe/模式。遇到name-only事件或SQC miss冲突先标缺证，不猜测单位。
3. **建立MI350绑定证据。** 拿到实际工具版本、GPU身份、事件定义和selector映射，检查slot预算、pairing限制、counter位宽与溢出。当前规范不足以给出一份保证可同时采集的计数器组合。
4. **设计分子分母同组。** 周期域、单位缩放、实例、窗口尽量一起验证；SQ level与accumulator、normalized SMEM count、TCC atomic-inclusive latency等都要保留对应条件。不同pass不是同时发生，同一个dispatch编号也不证明是同一次执行。
5. **可观测性先于metric。** 先检查采集是否支持目标结论，再按[单位/Level规则](mi350-pmc-units-normalization.md)计算。重复实验和正反例用于检验假设，不用单个局部stall的相关性代替因果证据。

下表仅是候选证据组合，不是rocprof采集配置：

| 假设 | 需要保留的候选观察 | 避免过度结论 |
|---|---|---|
| 计算供给或共执行不足 | MFMA issued/MOPS、busy/coexec、VALU2、wave入口/level | 指令比例≠pipe busy比例；Qcycles与cycles不混用 |
| LDS相关压力 | LDS指令/bytes÷64、bank/address/unaligned stall | conflict为cycles而非次数；不能直接算bank conflict“发生率” |
| TCP/TCC返回或缓冲压力 | TCP LFIFO/RFIFO/TCR-return/pending，TCC response latency与对应请求 | response边界不是端到端SQ→VGPR或纯DRAM延迟 |
| 翻译压力 | UTCL1 lookup分类、inflight、LFIFO、UTCL2 credits | miss、permission、under-miss及stall不保证互斥 |
| dispatch/资源问题 | 同pipe SPI窗口/launch/RA/occupancy，CPC→SPI backpressure | 默认pipe0、SIMD/CU累计及multi-XCC条件不能丢 |

各事件的具体物理页见[计算页](mi350-pmc-compute-mfma.md)、[内存页](mi350-pmc-memory-latency-tlb.md)和本页第2节。

## 4. 实例聚合必须是一部分结果（inferred）

任何比率至少标明：`raw unit`、缩放、clock domain、endpoint、window、instance set、aggregation、pass、profiler binding状态。

- 计数的`sum`只有在实例互不重复且覆盖目标范围时才是总量；同请求跨路径阶段会重复出现。
- 平均延迟需要按发生数加权，条件成立时用`Σarea_i / Σcount_i`；`mean(area_i/count_i)`回答不同问题。
- 总并发与平均每实例并发相差实例数，缺少有效实例数时不能报告后者。
- **max/max可能来自不同实例**，禁止作为“热点实例利用率”或平均latency。
- 不将不同clock域cycles直接相除，不将busy分母换成elapsed分母而不改结论名称。
- 记录0与缺失、定义存在但未采、采集失败、未绑定等独立状态；不要把缺失补0。

## 5. 何时应拒绝输出数字或配置（inferred）

| 缺口/矛盾 | 此时拒绝什么 | 补证路径 |
|---|---|---|
| 只有PDF事件名，没有MI350运行时定义 | 可执行rocprof配置、已绑定selector声明 | 目标工具事件列表及实际加载配置/RDL |
| 名称或定义冲突 | SQC dcache miss率、未经验证的TD/UTCL1 alias | 原始RDL、厂商勘误、受控验证 |
| Level的I(T)/L(T)矛盾未闭合 | 作为无争议厂商公式的平均life/occupancy | 保留[P26](../../references/mi300-sources/mi350-perfmon/pages/page-026.png)/[P27](../../references/mi300-sources/mi350-perfmon/pages/page-027.png)原式；候选解释标inferred |
| 原始缩放、预缩放不明 | bytes/s、ops/s等绝对速率 | Definition和运行时转换链；见LDS÷64/MFMA÷512/TCC32B |
| 缺实例映射/边界/时间 | 全GPU总量、每CU百分比、无条件平均latency | 实例集合、window、clock与端点记录 |
| 分子分母来自不可比pass或分母为0 | 该比率 | 重采同组或记录无法估计 |
| 只有局部stall或busy相关性 | 唯一瓶颈、预测加速比、已测性能结论 | 其他端点、端到端时间及控制变量实验 |

“拒绝计算并列出缺证”是正常结果，不用另一个架构的常量给出一个看似合理的估计。

## 导航

[来源与勘误](mi350-perfmon-source.md) · [事件族](mi350-pmc-families.md) · [单位/Level/聚合](mi350-pmc-units-normalization.md) · [计算与MFMA](mi350-pmc-compute-mfma.md) · [内存/延迟/TLB](mi350-pmc-memory-latency-tlb.md) · [MI300资料总索引](../mi300/mi300-index.md)
