---
{
  "id": "mi350-arch-vector-l1",
  "title": "MI350 Vector L1：TA/TCP/TD 数据路径与 Tagram Hash",
  "type": "hardware",
  "arch": "mi350",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "vL1D",
    "TCP",
    "TA",
    "TD",
    "cache",
    "tagram",
    "hash",
    "bandwidth"
  ],
  "ip_blocks": [
    "TA",
    "TCP",
    "TD",
    "TCR",
    "UTCL1",
    "SQC"
  ],
  "sources": [
    "mi350-architecture"
  ],
  "related": [
    "mi350-architecture",
    "mi300-index",
    "mi350-arch-l2-paths",
    "mi350-arch-memory-coherency-translation",
    "mi350-arch-performance-patterns"
  ]
}
---

# MI350 Vector L1：TA/TCP/TD 数据路径与 Tagram Hash

## 架构范围

§5.1说MI350与MI300共享Vector L1架构，CU–L1、L1–L2接口宽度和lookup rate相同；增量主要为write-back/invalidation延迟隐藏、tagram hash改善及perfmon可见性。原文有“MI350 improves the MI350’s”自指笔误，本文不借此推导两个不同MI350配置。[物理31](../../references/mi300-sources/mi350-architecture/pages/page-031.png)

## 图5.1：入口、控制与返回不能压成一根线

![Vector L1完整图，物理34](../../references/mi300-sources/mi350-architecture/pages/page-034.png)

按已核对箭头，图左上入口从TA进入Input，依次向右经过 **Tagram/Cache mapping → Addr Translation**；随后向下是 **TagRam Lookup → Cache Ctrl → Latency Hiding**。底部箭头从Latency Hiding向左到 **Cache Read → Output**，再向上至TD并从左侧输出。中央Cache Mem画成多层叠片，与Cache Read有上下双向连接；Cache Ctrl还连Cache Mem以及右侧L2 Intf，L2 Intf外侧画出一出一入箭头。

这张图的关键区分是：tagram选择、地址翻译、tag查找、数据存储、等待/返回组织为不同方框。**没有逐级cycle标注**；方框的左右/上下排列是数据流逻辑，不是可据以估计物理距离或延迟的floorplan。4张叠片也不能独立推出地址bank函数，容量仍应查表5.1。

## 接口与容量

| 项目 | 值 | Scope / 单位 |
|---|---:|---|
| Client–TCP read bus / BW | 64B / 64B/cycle | 单个表述的client–TCP接口，非全芯片 |
| Client–TCP write bus / BW | 64B / 64B/cycle | 同上 |
| TCP–TCR read bus | 128B | 接口宽度；表未另列该行B/cycle |
| TCP–TCR write bus | 64B | 接口宽度 |
| Tagrams | 4 | per TCP cache |
| Ways | 64 | 表5.1字段原文 |
| Cache line | 128B | per line |
| Total capacity | 32KB | Vector L1实例 |
| Lookup rate | 4/cycle | 表未进一步按请求种类拆分 |
| Latency FIFO | 704 | 单位空白；不是704 cycles延迟 |

证据：[表5.1物理31](../../references/mi300-sources/mi350-architecture/pages/page-031.png)、[续表物理32](../../references/mi300-sources/mi350-architecture/pages/page-032.png)。表1.1物理12把vL1D写为4 tagrams、64 tags/bank、associativity=Full；§5.1.2又使用“四个cache sets”用字。本文保留每处字段，不声称所有256条line都在一个无分区全相联池中。inferred：4×64×128B=32768B与常见二进制32KiB组织相符，但原文KB缩略语定义十进制，不能静默消除单位差异。

### 与其他L1的区别

总览表另列L1I：64KB、128B line、4 banks、4 ways、16 sets、4 SQ/cache；sL1D：16KB、64B line、4 ways、32 banks、2 SQ/cache。这些表项并非TCP参数，不把instruction/scalar请求强制套入图5.1的TA/TD向量路径。[表1.1物理12](../../references/mi300-sources/mi350-architecture/pages/page-012.png)

## Tagram Hash：旧映射与MI350新增混合

§5.1.2明确先描述**MI300**算法：令`x = VA >> 7`（128B cache-line对齐）。FLAT或BUFFER且cache_swizzle=0时：

`setID[1] = VA[7]; setID[0] = VA[8]`

因此顺序cache line映射序列为0、2、1、3。BUFFER打开cache swizzle、stride为256/512/1024/2048/4096/8192B时，选择相应stride对齐地址低位并将VA[7]与其中一位XOR；例如512B stride代码为`setID[1]=VA[9]; setID[0]=VA[10]^VA[7]`。非所列power-of-two stride以及128B stride走基础VA[8:7]分配。[物理32–33](../../references/mi300-sources/mi350-architecture/pages/page-033.png)

原文解释基础映射易出现tagram热点，减少有效可用于延迟隐藏的cache lines。MI350新增使用VA[20:7]的hash，在物理34写成：

`Tag[1] = VA[8]^VA[9]^VA[11]^VA[13]^VA[15]^VA[17]^VA[18]^VA[20]`

`Tag[0] = VA[7]^VA[9]^VA[10]^VA[11]^VA[12]^VA[13]^VA[14]^VA[16]^VA[18]^VA[19]`

[精确公式与图，物理34](../../references/mi300-sources/mi350-architecture/pages/page-034.png)。这里Tag[1:0]是该小节的tagram选择用字，不是完整cache tag位域。表5.3还说新hash允许register-configurable setting，但未给完整寄存器地址/编码或全部默认条件。[物理36](../../references/mi300-sources/mi350-architecture/pages/page-036.png)

**inferred：**padding或stride变化可能改变tagram分布；不过不能假定实际运行总是使用新hash，不能仅凭数组stride断定miss率，更不能把tagram热点等同于HBM通道热点。新hash改善的是此L1分布，TCC channel/index hash是另一层地址函数。

## 写回、失效与后续请求

物理32的§5.1.1只有标题“WBINV2 Latency Hiding”，细节实际在表5.3物理36：对WBL2/INVL2有寄存器位选择两种行为，默认允许继续向L2发送非WBL2/INVL2的后续请求；遇到下一个WBL2/INVL2时，必须等上一个从TCCs收到全部acknowledgements才发送。另一个选项是前一操作收到全部L2 ack前阻塞所有后续请求。[物理36](../../references/mi300-sources/mi350-architecture/pages/page-036.png)

这说明内部请求流的串行化范围变化，**不代表软件fence/barrier失去必要性**。完整内存模型与UTCL1页大小差异见[内存页](mi350-arch-memory-coherency-translation.md)。

## 观测线索而非事件绑定

表5.3列重新启用TCC read/write/hole latency和TCP latency事件、TA buffer/flat read-LDS wavefront事件、cache miss事件以及coalescable wavefront计数修复。没有给出足够的selector/单位/运行配置信息，不能从事件名字创建rocprof配置或把计数当cycle。[物理36](../../references/mi300-sources/mi350-architecture/pages/page-036.png)

来源：[mi350-architecture](mi350-architecture-source.md)；总入口：[mi300-index](../mi300/mi300-index.md)。
