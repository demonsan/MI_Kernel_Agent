---
{
  "id": "mi300-utcl-translation",
  "title": "MI300 UTCL1 / UTCL2 翻译与串行化",
  "type": "hardware",
  "arch": "mi300",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "UTCL1",
    "UTCL2",
    "TLB",
    "translation",
    "serialization"
  ],
  "ip_blocks": [
    "TCP",
    "UTCL1",
    "UTCL2",
    "TA",
    "SQ"
  ],
  "sources": [
    "mi300-bandwidth-source"
  ],
  "related": [
    "mi300-tcp-cache",
    "mi300-pattern-bandwidth-diagnosis",
    "mi300-pmc-records"
  ]
}
---

# MI300 UTCL1 / UTCL2 翻译与串行化

## 接口模型

BW §3.4.4 P15、§4.2.3 P23–24。4个tagram每cycle最多提出4次翻译，但TCP→UTCL1只有**两个probe接口**：

- 只有一个请求时走probe0；两个请求分别走probe0/1。
- 3–4个请求需在probe接口上串行化。
- MI300的两接口按源描述 **lock-step**：两边都ready才能继续发。一边不ready或FIFO满会让TCP停住，再反压TA/CU。
- Fig.5中翻译位于mapping之后、tagram lookup之前；不能因缓存是physically-tagged就认为VA映射与翻译无关。

## 高TLB命中率不能排除translation瓶颈

P23举接近97%命中率仍可能受request burst、hit/miss latency、max inflight和LFIFO约束。源给UTCL2 hit约82cycles、page walk数百cycles作为说明；**不是所有访问的固定latency，也非本次实测**。

| 源事件/线索 | 解释 |
|---|---|
| TCP_UTCL1_SERIALIZATION_STALL | 两probe吞吐不足导致请求串行 |
| TCP_UTCL1_REQUEST / TRANSLATION_HIT / TRANSLATION_MISS | request及命中构成 |
| TCP_UTCL1_STALL_INFLIGHT_MAX（正文） | inflight limit；Table12写FULL，名字未裁决 |
| TCP_UTCL1_STALL_LFIFO_NOT_RES | requested page not present，非重复miss可能触发UTCL2 |
| TCP_UTCL1_LFIFO_FULL | 翻译延迟队列满 |
| TCP_TCP_TA_ADDR_STALL_CYCLES | 上游最终可见的汇总回压，不能独自区分翻译与缓存 |

## 可检验假设（inferred）

固定有效字节量，比较dwordx2与dwordx4的翻译请求数、回压和kernel时间；调整页布局/访问局部性；以真实页大小和runtime地址空间为准。本批MI300源未给可直接执行的page-size配置或TLB容量表，不从MI350补填。

没有完整的level配对、正确request分母、同一采样窗口与实例映射，**不计算UTCL latency**。P28拼写和level语义问题见 [勘误](mi300-corrections-ledger.md)。
