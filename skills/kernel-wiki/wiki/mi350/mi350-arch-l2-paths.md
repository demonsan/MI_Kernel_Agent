---
{
  "id": "mi350-arch-l2-paths",
  "title": "MI350 L2/TCC：双分组数据路径、客户端映射与 Hole 仲裁",
  "type": "hardware",
  "arch": "mi350",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "L2",
    "TCC",
    "TCR",
    "TCA",
    "TCX",
    "EA",
    "bandwidth",
    "hole-arbitration"
  ],
  "ip_blocks": [
    "SE",
    "TCR",
    "TCX",
    "TCA",
    "TCC",
    "EA"
  ],
  "sources": [
    "mi350-architecture"
  ],
  "related": [
    "mi350-architecture",
    "mi300-index",
    "mi350-arch-vector-l1",
    "mi350-arch-memory-coherency-translation",
    "mi350-arch-performance-patterns"
  ]
}
---

# MI350 L2/TCC：双分组数据路径、客户端映射与 Hole 仲裁

本来源用 **L2 / TCC（Texture Cache per Channel）** 描述此层，不把其他代际“GL2”的微架构规则转移进来。§6.1明确说MI350与MI300共享此L2架构。[物理37](../../references/mi300-sources/mi350-architecture/pages/page-037.png)

## 图6.1：两组SE与跨接

![L2架构全图，物理38](../../references/mi300-sources/mi350-architecture/pages/page-038.png)

图上方从左至右为SE0、SE1、SE2、SE3；**SE0/1对应TCR0–TCX0侧，SE2/3对应TCR1–TCX1侧**。下方左列为TCC0–7、EA0–7，右列为TCC8–15、EA8–15。TCX0与TCX1横向交叉连接，两方向各标 **8×128B**；不能因图分左右而声称一个SE只能访问本侧八个TCC。

图内每个半组的方向/标注：

| 图中路径 | 向上（返回上游方向） | 向下（写数据方向） |
|---|---:|---:|
| TCX ↔ TCR侧 | 8×128B | 8×64B |
| TCC半组 ↔ TCX | 8×128B | 8×64B |
| EA半组 ↔ TCC半组 | 8×64B | 8×64B |

TCA0、TCA1方框位于TCX与TCC之间的侧旁，图未画出所有控制连线，不能按方框位置添加额外“必须经过TCA SRAM”的数据拷贝阶段。以上宽度是图的并行接口组标注，不是单请求payload大小，也不是可保证的端到端有效BW。图显示**4个SE**，与总览表物理11的2 SE/XCD矛盾，而与SPI表物理19一致。

## 16通道L2的带宽范围

| 接口/组织 | 单接口宽度 | 数量 | 表6.1聚合值 |
|---|---:|---:|---:|
| Client–TCC read | 128B | 16 | 2048B/cycle |
| Client–TCC write | 64B | 16 | 1024B/cycle |
| TCC–EA read | 64B | 16 | 1024B/cycle |
| TCC–EA write | 64B | 16 | 1024B/cycle |
| Channels / sets / ways | — | 16 / 128 / 16 | — |
| Cache line | 128B | — | — |
| Capacity | — | — | 4MB（正文物理9界定per XCD） |
| Latency FIFO | — | — | 512（单位未写） |

证据：[表6.1物理37](../../references/mi300-sources/mi350-architecture/pages/page-037.png)、[L2范围物理9](../../references/mi300-sources/mi350-architecture/pages/page-009.png)。这里2048B/cycle是16路client侧聚合，并非一条TCP能取得2048B/cycle；EA侧读聚合只有其一半。没有本来源确认的clock domain/achieved clock时，不把B/cycle直接换算成测得TB/s。Latency FIFO512也不是512-cycle访问延迟。

inferred：16×128 sets×16 ways×128B=4,194,304B，与常用二进制4MiB相符，但原文容量写4MB，术语表定义MB十进制；单位差异保留，不据此修改源文。

## Client ID表：TCR局部编号与Cache全局编号

表6.2视觉上是**左右并排两组（CG0/CG1）**，不是一列向下的同组继续。CG0和CG1各自TCR ClientID为0–33；Cache ClientID分别为0–33与34–67。[物理39](../../references/mi300-sources/mi350-architecture/pages/page-039.png)、[续表物理40](../../references/mi300-sources/mi350-architecture/pages/page-040.png)

| TCR局部ID | CG0：Cache ID / Client | CG1：Cache ID / Client |
|---|---|---|
| 0–8 | 0–8 / SE0TCP0–8 | 34–42 / SE2TCP0–8 |
| 9–17 | 9–17 / SE1TCP0–8 | 43–51 / SE3TCP0–8 |
| 18–22 | 18–22 / SE0SQC0–4 | 52–56 / SE2SQC0–4 |
| 23–27 | 23–27 / SE1SQC0–4 | 57–61 / SE3SQC0–4 |
| 28 | 28 / SQG0 | 62 / SQG2 |
| 29 | 29 / SQG1 | 63 / SQG3 |
| 30 | 30 / 空白（未命名） | 64 / RLC |
| 31 | 31 / CPG | 65 / TPI |
| 32 | 32 / PBIST0 | 66 / CPF |
| 33 | 33 / PBIST1 | 67 / UTCL2 |

Even/Odd列随TCR局部ID交替；因此SE1TCP0（局部9）是Odd，而SE0TCP0（局部0）是Even。不能仅按TCP后缀奇偶判断路由类别。源表的CG0局部30名称为空，不擅自补成已删除的GDS或任何客户端。36 physical CU与32 enabled CU的区别也不能由客户端列表反推出实际harvest位置。[§6.2.1，物理39–40](../../references/mi300-sources/mi350-architecture/pages/page-039.png)

## Hole仲裁：请求充足仍可能少grant

§6.2.4的设计调试叙述说hole arbiter输入近100% duty cycles，而输出grant约60%，据波形定位写性能问题。原文描述两级结构：

1. 第一级从16 TCC中选择8个；
2. 第二级用17个round-robin arbiters处理同一client pair冲突，例如TCP0/TCP9、TCP1/TCP10。

若client0与client9在第一级同时胜出，第二级只能放行一个，产生被冲突吞掉的候选机会。注意60%是源文特定调试叙述，**不是MI350最终硅片写BW固定上限，也不是本任务硬件测量**。[物理41–42](../../references/mi300-sources/mi350-architecture/pages/page-042.png)

![图6.2原方案到新方案，物理42](../../references/mi300-sources/mi350-architecture/pages/page-042.png)

[200dpi细节](../../references/mi300-sources/mi350-architecture/pages/page-042-detail-200dpi.png)。图左标original、右标new，中间粗箭头表示设计变更；两侧各保留上下两路输入逻辑、优先级更新反馈和后级组合grant的结构，红色虚线圈重点圈出中间选择区域。**并不是运行数据从左图流入右图**。小信号文字仍模糊，不将其解释为完整布尔方程或确切重排算法；源文仅承诺小范围修改缓解冲突，没有量化新grant率。

末尾client27&client35示例又不遵循前面+9形式，不能外推完整pair函数。访存分布、地址哈希、客户端配对与这张图之间还需完整TCC/TCA规范连接，不能据kernel的threadIdx直接推哪个arbiter冲突。

来源：[mi350-architecture](mi350-architecture-source.md)；总入口：[mi300-index](../mi300/mi300-index.md)。
