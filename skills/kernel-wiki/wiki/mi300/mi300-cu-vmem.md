---
{
  "id": "mi300-cu-vmem",
  "title": "MI300 CU / SQ / VMEM 与延迟隐藏模型",
  "type": "hardware",
  "arch": "mi300",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "VMEM",
    "SQ",
    "latency-hiding",
    "Little-law",
    "wave64"
  ],
  "ip_blocks": [
    "CU",
    "SQ",
    "SIMD",
    "TA",
    "TD"
  ],
  "sources": [
    "mi300-bandwidth-source"
  ],
  "related": [
    "mi300-ta-coalescing",
    "mi300-cpc-spi",
    "mi300-level-counters"
  ]
}
---

# MI300 CU / SQ / VMEM 与延迟隐藏模型

## 从 Fig.4 看共享与独立路径

BW §2.1 P2–3、§3.2 P8–10，Fig.4 P9。

![Fig.3/4：SPI和CU性能模型](../../references/mi300-sources/mi300-bandwidth/pages/page-009.png)

Fig.4 中每SIMD有wave0–7及各自PC；经过仲裁后分到VALU、SCA、VMEM/Flat、LDS、Br/Msg五类管线。右侧TA负责请求、TD负责返回；scalar L1和instruction cache是独立画出的路径。四SIMD共享一个VMEM pipeline，不能按4条独立VMEM总线计算峰值。

- 源描述最多5类指令并行issue，不等价于同类VMEM每cycle发5条。
- SALU/SMEM与branch：1 cycle/instruction；VALU和VMEM：4 cycles/instruction（quad-cycle）。
- VMEM四相位，每相位处理16 threads；完整wave64命令/地址传输理想为4cycles。
- SQ到向量缓存接口：command FIFO 48、address FIFO 48、write data FIFO 64（P8）；这是此接口缓存深度，**不与TCP Input的10/6/4混为一个FIFO**。

## BW Eq.(4)(5) 的 wave 模型

Wo=wave并发数，n=每wave memory instructions，R=每条instruction请求字节，Td=wave结束到下一wave开始的间隔，Ts=wave实例化到retire的lifespan：

    BWcu = min(Wo * n * R / (Td + Ts), 64)  # bytes/cycle

完整wave的buffer_load_dwordx2：R=64×8=512B。提高并发、单wave请求数、请求粒度，或减少dispatch/等待延迟，都可能改善带宽，但会互相影响：更多waves也可能加剧VMEM共享与排队。

**模型口径注意**：P10把Wo称作equilibrium平均active waves，同时把Td加进分母。若Wo已经包含空隙的时间平均占用，再次用Td会有重复折损风险。这是原文启发式模型；实际测量应统一时间窗，不能直接当成精确拟合恒等式。排队论独立关系是N=λT，N要指同一边界上的inflight requests，而不只是wave slots。

## pipeline等待 ≠ 执行时间

P24把wave活动分为dependency resolution、ready后的issue等待、issue/execution；SQ_WAIT_INST_*是并发wave上的累计等待，不是kernel墙钟分解。高VMEM issue等待可能来自共享pipeline、TA回压或更下游cache；需结合 [诊断路径](mi300-pattern-bandwidth-diagnosis.md) 定位。
