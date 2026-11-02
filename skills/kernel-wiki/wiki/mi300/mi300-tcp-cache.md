---
{
  "id": "mi300-tcp-cache",
  "title": "MI300 TCP / vL1D：缓存、LFIFO与回压路径",
  "type": "hardware",
  "arch": "mi300",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "TCP",
    "vL1D",
    "LFIFO",
    "RFIFO",
    "backpressure",
    "cache"
  ],
  "ip_blocks": [
    "TA",
    "TD",
    "TCP",
    "UTCL1",
    "TCC"
  ],
  "sources": [
    "mi300-bandwidth-source"
  ],
  "related": [
    "mi300-tcp-swizzle",
    "mi300-utcl-translation",
    "mi300-cache-policy",
    "mi300-gl2-fabric"
  ]
}
---

# MI300 TCP / vL1D：缓存、LFIFO与回压路径

## Fig.5 不能只读文本标题

BW Fig.5 P11、§3.4 P12–17。

![Fig.5与trace原页](../../references/mi300-sources/mi300-bandwidth/pages/page-011.png)

请求方向按图：TA→Input→Tagram/Cache mapping→Addr Translation→TagRam Lookup→Cache Ctrl→L2 Intf。返回/消费方向是Cache Ctrl或L2返回数据进入Cache Mem，Latency Hiding→Cache Read→Output→TD→CU。图中Cache Read与Cache Mem双向相连。**Latency FIFO不仅是miss队列，hit也可能排队等待返回路径。**

## 容量与速率（源模型）

| 项目 | 值 | 证据/含义 |
|---|---:|---|
| vL1D | 32KB/CU | 4sets×64ways×128B；P23的256KB与此冲突 |
| Tagram lookup | 4/cycle | 每set最多1/cycle，同set不同line串行 |
| Input FIFO | cmd10 / addr6 / data4 | §3.4.2；不是SQ侧48/48/64 |
| LFIFO | 704 entries | 同时缓存hit和miss |
| RFIFO | 64 entries | 每cycle最多收4个miss，向L2发1req/cycle |
| L2 transaction | read128B / write64B | §3.4.8 |
| CU return/write bus | 64B/cycle | §2.2 |

## LFIFO容量不等于704条内存指令

Table8 P17原表如下。**write行的1 entry/instruction仅保留为源的紧凑数据样例，不是任意scatter写的容量规则**；“连续/充分对齐的full-wave写”是根据2/4/8CL数值作出的inferred适用条件，原文没有明说通用条件。

| 事务 | LFIFO entry代表的数据 | entries/instruction | 全FIFO容量的cache-line当量 |
|---|---|---:|---:|
| dwordx1 write | 2CL | 1 | 1408 |
| dwordx2 write | 4CL | 1 | 2816 |
| dwordx4 write | 8CL | 1 | 5632 |
| dwordx1 read | 4DW | 16 | 88 |
| dwordx2 read | 8DW | 16 | 176 |
| dwordx4 read | 16DW | 16 | 352 |

源的read表按非coalesced传输建模；不要把dwordx1行套给TA最佳coalesced情况。CL当量是数据累计容量，不代表缓存有这么多独立resident tags。P16说明write combining最多16CL，已有13CL即消费entry以避免下一cycle四lookup导致超过16。

**inferred反例：**wave64的DWORD scatter若触及64条不同cache line，即使有效字节只有256B（2CL当量），也不可能装进最多16CL的一个write entry。实际entries由触及的独立CL、同cycle合并/写合并及消费边界决定；本源未提供任意scatter写的通用entry公式，不能按表中1 entry承诺704条write instruction同时在途。

## 回压定位

Controller可因LFIFO full、RFIFO full、cache-memory写被TCR返回读数据阻塞、write-data FIFO empty而停顿，继而反压tagram。

| 观察 | 候选含义，不是充分结论 |
|---|---|
| TCP_TCP_TA_ADDR_STALL_CYCLES | TCP入口向TA的汇总回压 |
| TCP_ALLOC_STALL_CYCLES | 至少一个tagram满，可能容量/地址热点/长下游延迟 |
| TCP_RFIFO_STALL_CYCLES | 向L2的请求队列积压 |
| TCP_LFIFO_STALL_CYCLES | 隐藏延迟的容量耗尽；先查请求粒度/返回路径 |
| TCP_TCR_TCP_STALL_CYCLES | 来自L2/TCR方向的回压 |

所有事件需核实runtime bindings。计数原因可重叠，不作互斥时间相加。
