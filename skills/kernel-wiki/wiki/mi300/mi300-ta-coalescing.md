---
{
  "id": "mi300-ta-coalescing",
  "title": "MI300 TA coalescing、访问宽度与回压时序",
  "type": "instruction",
  "arch": "mi300",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "TA",
    "coalescing",
    "buffer_load_dwordx4",
    "VMEM",
    "backpressure"
  ],
  "ip_blocks": [
    "TA",
    "TD",
    "TCP",
    "CU"
  ],
  "sources": [
    "mi300-bandwidth-source"
  ],
  "related": [
    "mi300-cu-vmem",
    "mi300-tcp-cache",
    "mi300-pattern-bandwidth-diagnosis"
  ]
}
---

# MI300 TA coalescing、访问宽度与回压时序

## 两种不同的 coalescing

BW §3.3 P10–12、Table5 P12；TCP的另一级合并在§3.4.3 P13。

- **TA线程地址压缩**：每cycle送4个unique addresses；一个编码地址最多表示4个相邻thread访问。源中最大可压缩element为1 DWORD/thread。
- 不可压缩的完整wave64需要64/4=16cycles；理想可压缩时4cycles。
- **TCP cache-line合并**：只合并同一cycle收到的地址中相同cache line，不跨cycle。不能把TA压缩率与TCP hit rate当成同一个量。

## 地址管线限定下的 per-CU 理想吞吐

| 指令 | TA可压缩 | bytes/thread | bytes/wave64 | bytes/cycle |
|---|---|---:|---:|---:|
| buffer_load_dword | 否 | 4 | 256 | 16 |
| buffer_load_dword | 是 | 4 | 256 | 64 |
| buffer_load_dwordx2 | 否 | 8 | 512 | 32 |
| buffer_load_dwordx4 | 否 | 16 | 1024 | 64 |

这些是BW源的MI300模型（full wave、理想地址/数据路径），不是整机实测HBM结果。**x4不做TA coalescing仍可填满64B/cycle数据通路**；不可据此说“没有coalescing就一定慢四倍”。

## Fig.6 / Fig.7：仅在图片中的时序证据

![TA回压trace细节](../../references/mi300-sources/mi300-bandwidth/pages/page-011-traces.png)

- Fig.6 的横轴是cycle时间，VMEM行先有密集黄色issue方块，之后显著稀疏；青色双箭头明确标注 **16 cycles**。上面SIMD0–3的绿色活动与VMEM不是同一行/同一管线。
- 正文说明这是non-coalescible dwordx2 burst：输入4cycles/instruction、输出16cycles/instruction，约12条burst后FIFO积压并反压CU，稳态issue间隔受TA传出能力限定。
- Fig.7 显示多个wave行长时间横跨同一时间范围，内部活动稀疏，支持“non-coalesced VMEM拉长wave life”的定性观察。**没有完整trace文件、kernel形状/时钟/测量协议，不能从截图声称量化加速比或测出普遍latency。**

## 分析与优化（inferred）

在访问合法、对齐、边界掩码和寄存器占用允许时比较x2/x4，固定有效数据量而不是指令数。联合看TA地址压缩率、SQ-TA command/address/data stall、UTCL1请求量及执行时间。x4扩大寄存器或读入无用字节可能抵消收益，不能盲目替换。

P28原式：TA_BUF_ADDR_COALESCE_RATE = 4×TA_BUFFER_WAVEFRONTS/TA_BUFFER_TOTAL_CYCLES；P22解释最佳1.0、最差0.25。分母0时无定义；事件scope与同pass必须确认。源事件名不代表当前rocprof已经绑定。
