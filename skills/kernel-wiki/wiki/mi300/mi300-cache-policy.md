---
{
  "id": "mi300-cache-policy",
  "title": "MI300 cache policy、访问 scope 与 partition",
  "type": "instruction",
  "arch": "mi300",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "cache-policy",
    "temporal",
    "non-temporal",
    "SPX",
    "DPX",
    "CPX"
  ],
  "ip_blocks": [
    "TCP",
    "TCC"
  ],
  "sources": [
    "mi300-bandwidth-source"
  ],
  "related": [
    "mi300-tcp-cache",
    "mi300-gl2-fabric",
    "mi300-corrections-ledger"
  ]
}
---

# MI300 cache policy、访问 scope 与 partition

## 使用边界

BW Table6 P13、Table9 P18。这里记录源对**性能缓存行为**的解释，不是完整语言内存模型；不能据此编写省略barrier/fence的并发代码。源没有提供MI300指令位域映射，本页不推测GLC/SLC/SCOPE/TH的编码。

## TCP/vL1D（Table6）

| 操作 | Temporal | Non-temporal |
|---|---|---|
| Read，Wave/Group scope | 正常命中；LRU age更新 | forced-miss；evict |
| Read，Device/System scope | forced-miss；evict | forced-miss；evict |
| Write | forced-miss；LRU update | forced-miss；evict |
| Atomic | forced-miss；evict | forced-miss；evict |

forced-miss命中dirty line时先writeback再invalidate，再为新请求分配line。Evict update在L2请求发出后把line标为invalid，响应返回/消费完成后更快回收；**bypass/evict不表示内部完全不占cache RAM或队列**。Temporal若确有重用可减少miss；streaming数据可能因早回收而更适合NT。

## GL2/L2（Table9）

| Read/Write scope | Temporal | Non-temporal |
|---|---|---|
| Wave/Group | LRU | Streaming |
| Device + CPX | LRU | Streaming |
| Device + SPX/DPX | Bypass | Bypass |
| System | Bypass | Bypass |
| Atomic（所有scope） | Bypass | Bypass |

LRU允许hit并更新age；Streaming允许hit但不刷新age；Bypass不保留跨请求重用，可能仍暂存返回数据，dirty-hit需回写。

源P18：SPX把所有XCD合成一逻辑device，DPX分成两个，CPX每XCD一个逻辑device。**这里只是源列出的三种模式，并非断言运行时只有三种分区**。先记录机器实际partition与数据放置，再解读cache hit/miss和scope。

## 必须保留的限制

P13文字把Wave scope描述为同CU、Group scope描述为同SE；这不是严格的wave/workgroup语言级同步定义，不能扩大同步域。完整ISA/ROCm内存模型不在本批MI300主源中。MI350的CDNA4指令位域和MI400的cache hint编码都不能填补这一空缺。

原图：[TCP policy](../../references/mi300-sources/mi300-bandwidth/pages/page-013.png)、[GL2 policy](../../references/mi300-sources/mi300-bandwidth/pages/page-018.png)。
