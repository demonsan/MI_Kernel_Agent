---
{
  "id": "mi300-tcp-swizzle",
  "title": "MI300 TCP tagram swizzle 与地址热点",
  "type": "hardware",
  "arch": "mi300",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "cache-swizzle",
    "tagram",
    "hash",
    "hotspot",
    "stride"
  ],
  "ip_blocks": [
    "TCP",
    "TA"
  ],
  "sources": [
    "mi300-bandwidth-source"
  ],
  "related": [
    "mi300-tcp-cache",
    "mi300-ta-coalescing",
    "mi300-pattern-bandwidth-diagnosis"
  ]
}
---

# MI300 TCP tagram swizzle 与地址热点

## 默认映射

BW §3.4.3 P13–15；只描述此源的TCP set mapping，不是HBM channel或GL2 hash。

令x=VA>>7（128B cache-line address）：默认setID[1]=x[0]、setID[0]=x[1]。连续cacheline的set序列是 **0,2,1,3**，不是0,1,2,3。地址相差512B时低两cacheline位相同，会落在同一tagram。

## Buffer descriptor swizzle

FLAT保持默认；Buffer需启用V#.Cache_Swizzle且stride属于以下集合：

| stride(bytes) | setID[1] | setID[0] |
|---:|---|---|
| 256 | x[1] | x[2] XOR x[0] |
| 512 | x[2] | x[3] XOR x[0] |
| 1024 | x[3] | x[4] XOR x[0] |
| 2048 | x[4] | x[5] XOR x[0] |
| 4096 | x[5] | x[6] XOR x[0] |
| 8192 | x[6] | x[7] XOR x[0] |

其他stride（含128）回到默认。原文关于“XOR with VA[10:9]”的文字较含糊，此处按P14伪代码逐位列出，只对**低位setID[0]**做XOR。

## Table7 的颜色信息

![Table7：蓝色高亮表示按stride采样的位置](../../references/mi300-sources/mi300-bandwidth/pages/page-015.png)

蓝色高亮并非另一个数值字段：256B列在CL index0,2,4,…处高亮；512B列在0,4,8,12处高亮，对应值0,2,1,3；1KB列突出0,8；2KB列当前截面只突出0。它展示的是**按stride跳步观察**得到的散列分布，不是每一条连续cache line都会均匀打散。

对stride=512B列，16个CL（2048B）为重复周期；一般swizzle stride=nKB时，4nKB步长仍可形成热点。改变layout/padding应按实际访问pattern验证，不是打开swizzle就消除所有热点。

## 诊断条件

4tagram各最多1lookup/cycle；一个set饱和只剩64条cacheline隐藏延迟。P23建议比较TCP_TAGRAM0_REQ…3_REQ，但这些是**miss计数**，不是全部lookup。只有各set命中率近似时，miss不平衡才能近似反映请求不平衡；“最热/最冷>5”只是源经验线索。冷set=0时不要生成无限比值后直接判根因。
