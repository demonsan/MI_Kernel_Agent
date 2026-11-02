---
{
  "id": "mi300-gl2-fabric",
  "title": "MI300 GL2 / TCC、仲裁网络与 fabric 边界",
  "type": "hardware",
  "arch": "mi300",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "GL2",
    "TCC",
    "L2",
    "EA",
    "arbitration",
    "HBM"
  ],
  "ip_blocks": [
    "TCC",
    "EA",
    "TCP",
    "SQC",
    "UTCL2"
  ],
  "sources": [
    "mi300-bandwidth-source"
  ],
  "related": [
    "mi300-cache-policy",
    "mi300-bandwidth-roofline",
    "mi300-pmc-records"
  ]
}
---

# MI300 GL2 / TCC、仲裁网络与 fabric 边界

## Fig.8 的图示信息

BW §3.5 P17–19，Fig.8 P17。

![GL2每channel的请求和返回路径](../../references/mi300-sources/mi300-bandwidth/pages/page-017.png)

左侧Arb Network接受clients请求；每channel顺序进入Input Buffer→Tag Lookup→Latency FIFO；Tag Lookup也连接Cache RAM。Mem Interface连Fabric并与Cache RAM、Latency FIFO交互，Data/Ack Return再经仲裁网络返回client。叠层标Channel#0…#15。**请求仲裁、写数据、read/ACK返回是独立处理的路径**，不是一个“带宽值”覆盖所有方向。

## 参数、仲裁和共享

- 16 independent channels/XCD；每channel128sets×16ways×128B=256KiB，合计4MiB（源记4MB）。writeback/write-allocate。
- 每client接16对读写总线中的一对，read128B、write64B；两方向可同cycle活跃，每channel服务1request/cycle。
- write/atomic的request和data异步；channel请求源client发送64B数据。一个client一个cycle最多赢得一个channel的数据写传输。
- §3.5.4描述shared LFIFO pool 512 deep、per-client FIFO 7 deep；原文没有清晰给出这两个数字在所有实现中的物理复制范围，**不再乘16推算总容量**。
- Fabric接口每channel64B，原文称read/write共享；16路合计1024B/cycle。分别缓冲read/write请求。

## Table10 的效率（source-reported模型，不是本次measured）

| MI300A/X项 | per-XCD | 按38CU摊分 |
|---|---:|---:|
| read peak | 2048B/cycle | 不保证每CU都能独占 |
| read eff（90%） | 1843B/cycle（源取整） | 48.5B/cycle |
| write peak | 1024B/cycle | 同上 |
| write eff（58%） | 594B/cycle（源取整） | 15.6B/cycle |

这是源的仲裁效率假设。MI350列写75% write efficiency，不能当MI300数值。

## Tag stall 的多义性

Table11 P22列出EA read FIFO full（2 deep；non-bypass14）、writeback FIFO full（2）、set16ways全部in-use、LFIFO入口2deep、uncached write/atomic FIFO2deep、HBM/GMI read credit各64、IO read credit72、RW probed-in-use、ACK entry、bypass选中way忙/dirty、probe FIFO full（512）。

因此TCC_TAG_STALL不专指HBM饱和。应联合看外部带宽/延迟、channel流量、write占比、cache policy和TCP←TCR回压。L2查找快但返回端慢也可能形成排队；不能只用hit rate排除GL2问题。

[Table10](../../references/mi300-sources/mi300-bandwidth/pages/page-019.png)、[Table11](../../references/mi300-sources/mi300-bandwidth/pages/page-022.png)。
