---
{
  "id": "mi300-cpc-spi",
  "title": "MI300 CPC / SPI dispatch 与短 wave 瓶颈",
  "type": "hardware",
  "arch": "mi300",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "dispatch",
    "CPC",
    "SPI",
    "short-wave",
    "occupancy"
  ],
  "ip_blocks": [
    "CPC",
    "SPI",
    "SE",
    "CU"
  ],
  "sources": [
    "mi300-bandwidth-source"
  ],
  "related": [
    "mi300-occupancy-resources",
    "mi300-cu-vmem",
    "mi300-pattern-bandwidth-diagnosis"
  ]
}
---

# MI300 CPC / SPI dispatch 与短 wave 瓶颈

## 工作分配路径

BW §2.1 P3、§3.1 P7–9；Fig.2/3。

![Fig.2：跨XCD的CPC协作](../../references/mi300-sources/mi300-bandwidth/pages/page-007.png)

图里 CPC 之间有横向连接，而每个 CPC 向本地4个 SPI 扇出。Host kernel 被切成每块 C 个 workgroups，多个 XCD round-robin 取 chunk；本地 CPC 再 round-robin 派给 SE/SPI。这不是单一全局 SPI 同时向所有 CU 发 wave。

- CPC walk：1 workgroup/cycle。
- 发到某个SE的 workgroup rate：4 cycles/workgroup。
- SPI wave dispatch：4 cycles/wave。
- **整个 workgroup 的所有 waves 资源都可满足**之后才开始展开派发，而非逐wave凑够资源就执行。

Fig.3 P9 还画出 Pipe0–3 内Q0–Q7、Wave Controller→Resource Mgmt；三个输出分别是 Wave Dispatch→SQ、SGPR Init→SQ、VGPR Init→SIMD。初始化和资源分配也属于前端，而非只有“发 wave”一个动作。

## 原文分析公式（不是无条件硬件保证）

令 WG 为 waves/workgroup，#SPI=4：

- CPC chunk 周期 Cp=#XCD×C cycles。
- SPI 消化一个chunk的时间 Cs=(C/#SPI)×WG×4 cycles。
- Cs<Cp ⇒ WG<#XCD 时，可能出现 chunk supply / workgroup dispatch 限制。

在8-XCD示例中就是 WG<8。这不是建议所有内核都改成至少512线程：扩大workgroup同时可能降低occupancy、增加barrier成本，还受API上限约束。

BW Eq.(2)(3) P8：每wave slot的派发周期 Tp=#TotalCUs×Wo/WG。例：304 CU、Wo=32 waves/CU、WG=4 ⇒ Tp=2432 cycles。若wave lifespan Ts<Tp，源模型判断有wave dispatch bound风险。必须满足文内 round-robin、稳定资源占用等前提；不要把2432当作固定 kernel launch latency。

**inferred适用域核查：该式只刻画CPC供给一侧，不能无条件当成真实Tp。** 每XCD有4SPI、每SPI最多1wave/4cycles，因此包级SPI服务能力最多#XCD waves/cycle。在均匀轮换、补充#TotalCUs×Wo个wave槽的模型下，还有服务能力下界：

    Tp_SPI >= #TotalCUs * Wo / #XCD
    Tp_model >= max(#TotalCUs * Wo / WG, #TotalCUs * Wo / #XCD)

这是根据源速率推导的下界，不是厂商验证的新公式。WG≤#XCD时CPC供给项才不小于SPI服务项；WG>#XCD时单用原式会低估周期。例如WG=16、Wo=16、304CU、8XCD，原式给304cycles，但SPI至少需要608cycles来补充这些槽。实际排队/资源约束只会使此理想模型更受限，不能用它替代trace。

## 诊断用法（inferred）

固定总工作量比较不同 workgroup size、每wave内迭代数，观察 active occupancy、波生命周期和执行时间是否同步改善。仅看到低occupancy不足以断言VGPR耗尽；也可能是短wave补充不及时、grid不足或分配资源等待。资源约束见 [occupancy](mi300-occupancy-resources.md)。
