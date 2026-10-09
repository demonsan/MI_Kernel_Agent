---
{
  "id": "mi350-arch-memory-coherency-translation",
  "title": "MI350 内存控制：UTCL1 页尺寸、TCC 交织、写回与一致性边界",
  "type": "hardware",
  "arch": "mi350",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "memory",
    "coherency",
    "UTCL1",
    "translation",
    "WBL2",
    "INVL2",
    "interleaving",
    "HBM"
  ],
  "ip_blocks": [
    "UTCL1",
    "UTCL2",
    "TCP",
    "TCC",
    "EA",
    "HBM"
  ],
  "sources": [
    "mi350-architecture"
  ],
  "related": [
    "mi350-architecture",
    "mi300-index",
    "mi350-arch-vector-l1",
    "mi350-arch-l2-paths",
    "mi350-arch-performance-patterns"
  ]
}
---

# MI350 内存控制：UTCL1 页尺寸、TCC 交织、写回与一致性边界

## 本来源能回答什么

本页只陈述v1.0提供的页尺寸表、内部请求顺序策略、地址交织式和coherency修复摘要。**它不是完整GPU内存模型**：未提供acquire/release、system/device作用域、cache状态机、fence编程或XNACK/page-walk时序。所有页码均为物理PDF页；所有文档数字为source-reported，推论另标inferred。

图5.1把Tagram/Cache mapping放在Addr Translation之前、TagRam Lookup在其后；右侧L2 Intf连接TCC路径。这是地址翻译在向量L1流水线中的位置证据，不说明一次翻译miss的代价。[图5.1，物理34](../../references/mi300-sources/mi350-architecture/pages/page-034.png)

## UTCL1：详细表与摘要并列

表5.2逐行的Yes/No已按两页表格视觉核对：

| 页大小（保留源单位） | MI300 | MI350 |
|---|---|---|
| 4KB、16KB、32KB、64KB | Yes | Yes |
| 128KB、256KB、512KB、1MB | No | Yes |
| 2MB | Yes | Yes |
| 4MB、8MB、16MB、32MB、64MB、128MB | No | Yes |

[表5.2物理34](../../references/mi300-sources/mi350-architecture/pages/page-034.png)、[续表物理35](../../references/mi300-sources/mi350-architecture/pages/page-035.png)。但表5.3的“More UTCL1 Pages Sizes”仅列 **4KB、32KB、64KB、256KB、2MB、4MB、8MB、128MB**。这是详细表的子集，缺16KB等项；原文未说明是摘要遗漏还是配置限制，因此两个列表不应无条件合并为已确认的运行时支持矩阵。[物理36](../../references/mi300-sources/mi350-architecture/pages/page-036.png)

**inferred：**较大页可能降低一定连续工作集的翻译项需求，但没有TLB entries、associativity、OS页分配或实际映射证据时，不能算定translation coverage或宣称TLB miss已经消除。本文不给UTCL2容量/页表遍历延迟猜值。

## WBL2/INVL2：默认允许非同类后续请求前进

表5.3为TCP到L2请求流提供两种由register bit选择的策略：[物理36](../../references/mi300-sources/mi350-architecture/pages/page-036.png)

| 策略 | 上一个WBL2/INVL2未收到全部ack时 |
|---|---|
| 选项1 | 停止发送全部后续L2请求，直到收到全部L2 acknowledgements |
| **选项2（默认）** | 后续非WBL2/INVL2可继续发送；下一个WBL2/INVL2必须等前一操作收齐TCC acknowledgements |

这是**内部latency-hiding/请求阻塞范围**，不是一般程序顺序的完整定义。不能据默认选项2删除软件同步，也不能把收到TCC ack直接等同于所有CPU/GPU agent已经观察到数据。物理32的§5.1.1只有标题，具体行为来自此表而非空白小节。

## HBM channel interleaving与TCC index不是同一个选择

MI350支持7-stack及8-stack HBM配置，并允许可选4K hash。§6.2.2逐项给出：[物理40](../../references/mi300-sources/mi350-architecture/pages/page-040.png)、[物理41](../../references/mi300-sources/mi350-architecture/pages/page-041.png)

| 选择级别 | 原文式 / 条件 |
|---|---|
| 16 TCC interleave | `PA[11:8]` |
| 8-stack ChanSel[3:0] | `Addr[11:8] hashed` |
| 8-stack DieSel[1:0] | `Addr[13:12] hashed` |
| 8-stack StackSel | `Addr[14] hashed` |
| 7-stack模式 | 只支持NPS1，harvest specific location |
| 7-stack ChanSel[3:0] | `Addr[11:8] hashed` |
| 7-stack StackSel[2:0] | `Addr[47:12] % 7` |

源文对若干项只写hashed，未在这里定义完整布尔式。不要把VA用于需要PA的TCC选择，不要把TCC编号当成HBM堆栈编号。

物理41另给TCC set index表达式（下面保留不完整处，**不是可执行规格**）：

`HashPA = enable_TCC_4K_hash ? ({SPACE, IO, PA[47:12]} ^ PA[19:16]) : {SPACE, IO, PA[47:12]}`

`MOD7 = HashPA % 7`；`MOD9 = HashPA % 9`

`TCC_INDEX[6:1] = MOD * 9 + {IO, PA[47:12]%9}`

`TCC_INDEX[0] = enable_TCC_64K_2M_1G_1T_hash ? (PA[7]^PA[18]^PA[25]^PA[32]^PA[39]^PA[46]) : PA[7]`

`TCC tag = ADDR[47:12]`

**源式缺项：**MOD未定义，虽然前面有MOD7/MOD9；拼接/XOR的位宽扩展以及SPACE、IO细义没有展开。不能自行把MOD替换为MOD7并宣称精确映射。文中一会用PA、一会Addr/ADDR，本文不以书写差异创造新地址空间。

## 288GB HBM与Dirty-bit SRAM

§6.2.3说扩大到288GB后，原dirty-bit SRAM覆盖不足，因此重定义segment size；SRAM保持 **512 depth × 4 banks × 64 width**。每bit表示一个 **512KB / 1MB / 2MB / 4MB segment** 的dirty状态，选项依赖 **xxEA_MAM_CTRL.ADRAM_MODE**。[物理41](../../references/mi300-sources/mi350-architecture/pages/page-041.png)

原文说配置“table below”但该页及后续未出现对应编码表，故不生成ADRAM_MODE值与segment size的映射。此位图是segment dirty tracking，不是每128B cache line都一个独立dirty bit的声明；也不根据容量反算实际启用的mode。

## MI300问题在MI350的修复：范围只到源述摘要

| 源文ID | 物理43描述的MI300问题 / MI350修复条目 |
|---|---|
| DEGGIGX90-4452 | WBL2_NC之后的read可能得到TCC stale data |
| MI350 DEGGIGX90-4461 / MI300 DEMI300-4531 | 同一GC slice对相同GPU cache line并发分配不同Way ID，破坏HW coherency |
| DEGGIGX90-4325 | Heterosync fetchadd mutex测试在SOC lite LSD挂起 |
| DEGGIGX90-4490 | MI300 A1 rocFFT测试失败 |

[表6.3物理43](../../references/mi300-sources/mi350-architecture/pages/page-043.png)。这只是该版本文档报告的修复列表，不意味着所有MI300 stepping都有这些问题，也不代表MI350所有coherency角落已验证。

表6.4物理44还明确说明CC/RW统计语义与DEMI300-4531修复有关：MI300A1曾把CC_READ_REQ计入RW_REQ，CC_REQ只对应CC write/atomic；MI350增强修复后源文描述恢复RW_REQ与CC_REQ各自计数，称只是tcc.rdl描述变化、无RTL改动。**同名事件跨代不可直接相加/比较**；架构摘要不是已验证的rocprof绑定。[物理44](../../references/mi300-sources/mi350-architecture/pages/page-044.png)

来源：[mi350-architecture](mi350-architecture-source.md)；总入口：[mi300-index](../mi300/mi300-index.md)。
