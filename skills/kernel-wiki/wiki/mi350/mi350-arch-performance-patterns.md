---
{
  "id": "mi350-arch-performance-patterns",
  "title": "MI350 架构导出的性能排查模式：区分供给、驻留与局部仲裁",
  "type": "pattern",
  "arch": "mi350",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "performance",
    "diagnosis",
    "occupancy",
    "memory-pattern",
    "latency-hiding",
    "inferred"
  ],
  "ip_blocks": [
    "CP",
    "SPI",
    "SP",
    "LDS",
    "TCP",
    "TCC",
    "EA"
  ],
  "sources": [
    "mi350-architecture"
  ],
  "related": [
    "mi350-architecture",
    "mi300-index",
    "mi350-arch-cp-spi",
    "mi350-arch-registers-occupancy",
    "mi350-arch-lds",
    "mi350-arch-vector-l1",
    "mi350-arch-l2-paths",
    "mi350-arch-memory-coherency-translation"
  ]
}
---

# MI350 架构导出的性能排查模式：区分供给、驻留与局部仲裁

本页的**架构前提为source-reported**；每个排查假设和实验建议明确为**inferred**，没有本任务硬件测量。本文不提供counter selector、rocprof配置或已证实的性能收益，不能把架构增量表当成profiling结果。

## 模式一：短kernel低占用不一定是后端带宽不足

**源述前提：**MI300 multi-XCC prewalk每cycle只跳过1 invalid TG；MI350 fast skip将其扩展到NUM_XCC×TG_CHUNK_SIZE，使ADC具备1 TG/cycle/XCC供给能力。SPI另受资源分配及初始化接口约束，≤16 SGPR时给1 wave/4 cycles峰值。[物理15](../../references/mi300-sources/mi350-architecture/pages/page-015.png)、[物理17–19](../../references/mi300-sources/mi350-architecture/pages/page-019.png)

**inferred 排查：**把TG供给不足、等资源、wave初始化、计算执行分开，不从低CU忙率直接推断HBM瓶颈。短时工作负载应先核对partition模式、dispatch规模、workgroup构成以及实际资源需求；如果改变每dispatch工作量后低占用明显变化，只能形成前端假设，仍需时间线或有效事件支持。

**缺项：**源码未给fast skip所有模式的开关地址、TG_CHUNK_SIZE运行值、driver行为或实际启动延迟；不要写寄存器试错。

## 模式二：2×矩阵吞吐不等于2×kernel吞吐

**源述前提：**表4.2每CU FP16/BF16为4096 FLOP/cycle、F8为8192；vector FP32保持256，FP64 vector保持128；VGPR容量与vL1接口相对MI300不变。[物理22](../../references/mi300-sources/mi350-architecture/pages/page-022.png)、[物理24–25](../../references/mi300-sources/mi350-architecture/pages/page-025.png)、[物理31](../../references/mi300-sources/mi350-architecture/pages/page-031.png)

**inferred 排查：**分别核对数学指令份额、转换/索引开销、数据复用、register/LDS footprint、global load等待。提高算力后若数据供给不能匹配，瓶颈可能转移；但指令份额并不是时间份额。涉及FP64 MFMA时还必须看形状：4×4×4的源周期不变，16×16×4由32变64 cycles，不能套低精度2×收益。[物理23](../../references/mi300-sources/mi350-architecture/pages/page-023.png)

**缺项：**没有完整共执行/发射规则，不能把不同pipe的峰值直接相加；无实际dtype/shape/environment不能声称measured性能。

## 模式三：LDS读扩容与写入效率需分别建模

**源述前提：**160KB/CU、1280B分配粒度；读返回合计256B/cycle/CU；写仍为dword×1/2/4对应64/85/102B/cycle/CU。写总线与地址共享，B128原文效率80%。[物理18](../../references/mi300-sources/mi350-architecture/pages/page-018.png)、[物理25–26](../../references/mi300-sources/mi350-architecture/pages/page-026.png)

**inferred 排查：**更多staging buffers可能减少global等待，也可能降低workgroup驻留；应以实际分配后的LDS与VGPR量判断trade-off。对大量小粒度LDS写，源表提示地址开销较高，可以评估更宽写或布局变化，但必须先满足ISA对齐/语义并检查是否引入bank冲突。源文未给bank index函数，不凭“64 banks”直接计算任意stride的冲突因子。

**缺项：**160KB与bank乘积、126KB笔误均未在源中解释；不要以自行修补后的容量给出精确occupancy保证。

## 模式四：容量够用仍可能遇到tagram热点

**源述前提：**TCP为4 tagrams，源文说明MI300部分指令使用VA[8:7]分配，热点会减少可用cache lines与latency hiding；MI350新增VA[20:7]混合hash且允许寄存器配置。[物理32–34](../../references/mi300-sources/mi350-architecture/pages/page-034.png)、[物理36](../../references/mi300-sources/mi350-architecture/pages/page-036.png)

**inferred 排查：**总工作集小于32KB并不足以证明四组tagram均匀分布。对访问stride/padding进行受控变化时，应同时保留访问量、对齐和实际hash配置；若性能变化，只能把tagram分布列为候选原因，不能跳过coalescing、LDS与TCC interleave等变化。新hash只针对这一层，不自动均衡HBM。

**缺项：**无实际VA/PA及hash设置，不给确定的set冲突结论。

## 模式五：写流低于接口上限可能是hole仲裁

**源述前提：**L2 client写侧表峰值1024B/cycle（16×64B）；设计调试叙述中hole输入近100% duty、grant约60%。两级结构先16选8 TCC，再经17个RR arbiter处理client pair冲突。[物理37](../../references/mi300-sources/mi350-architecture/pages/page-037.png)、[物理41–42](../../references/mi300-sources/mi350-architecture/pages/page-042.png)

**inferred 排查：**请求存在不等于请求获准；应区分请求队列充足、client冲突、TCC–EA credits、下游HBM服务。不能把局部hole stall直接解释为HBM饱和，也不能用源文60%给当前kernel写带宽上限。图6.2只有原/新方案结构比较，未给最终收益。

**缺项：**完整client配对函数与精确新增逻辑不清，不能按thread索引直接预测仲裁胜率。

## 模式六：translation与WB/INV不可归入同一个“cache miss”

**源述前提：**UTCL1详细页尺寸表比摘要表更宽；TCP默认允许WBL2/INVL2后的非同类请求继续，但下一WBL2/INVL2须等上一轮ack。[物理34–36](../../references/mi300-sources/mi350-architecture/pages/page-036.png)

**inferred 排查：**翻译工作集、page mapping、数据cache复用、writeback序列是独立维度；大页实验必须先确认实际页大小。减少不必要WB/INV可能改善内部阻塞，但任何代码变更都必须先由正确内存模型证明同步语义仍成立，不能仅据此架构摘要删fence。

**缺项：**TLB容量、page-walk路径、scope fence与跨agent可见性规则未在本文档完整给出。

## 最小证据清单（inferred 方法建议）

- 架构/目标：确切SKU、active CU数、partition配置、源文版本；不要把baseline频率当achieved clock。
- 工作负载：dtype、shape、grid/workgroup、生成的ISA、实际VGPR/SGPR/LDS分配；原始capture留在任务目录而非wiki。
- 数据与同步：访问字节数、stride、cache/translation配置、页映射、barrier/fence语义。
- 观测：先确认工具事件绑定、实例范围、计数单位与同一次执行关系，再解读计数；缺失不是零，count不等于time，多pass不是同时采样。
- 对照：每次只改变可解释因素，并报告环境和噪声；没有这些证据，以上只能称inferred候选模式。

## 文档提供的观测入口而非配置

CP的ADC/CNDI launch、SPI的per-pipe/per-queue occupancy、TCP latency/cache miss、TCC–EA不同traffic/credit stall都在增量表出现。尤其MI300A1到MI350的CC/RW语义有专门修订说明，不能把旧定义套过来。[物理16](../../references/mi300-sources/mi350-architecture/pages/page-016.png)、[物理20](../../references/mi300-sources/mi350-architecture/pages/page-020.png)、[物理36](../../references/mi300-sources/mi350-architecture/pages/page-036.png)、[物理43–44](../../references/mi300-sources/mi350-architecture/pages/page-044.png)

来源与所有冲突：[mi350-architecture](mi350-architecture-source.md)；总入口：[mi300-index](../mi300/mi300-index.md)。
