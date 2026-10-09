---
{
  "id": "mi300-occupancy-resources",
  "title": "MI300 occupancy：VGPR / LDS 资源与图片算例",
  "type": "hardware",
  "arch": "mi300",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "occupancy",
    "VGPR",
    "AGPR",
    "SGPR",
    "LDS",
    "资源"
  ],
  "ip_blocks": [
    "SPI",
    "CU",
    "SIMD",
    "LDS",
    "VGPR"
  ],
  "sources": [
    "mi300-bandwidth-source"
  ],
  "related": [
    "mi300-cpc-spi",
    "mi300-cu-vmem",
    "mi300-corrections-ledger"
  ]
}
---

# MI300 occupancy：VGPR / LDS 资源与图片算例

## SPI 资源表

BW Table4 P8（按源的逻辑计数记法，不把容量数字直接解释成字节）：

| 资源 | Scope | Capacity | 分配粒度 |
|---|---|---:|---:|
| VGPR | SIMD | 512 | 16 |
| SGPR | SIMD（原表标签） | 112 | 8 |
| wave slot | SIMD | 8 | 1 |
| bulky workgroup | CU | 1 | 1 |
| LDS | CU | 64KB | 512 B |
| barrier | CU | 32 | 1 |
| named barrier | CU | 64 | 4 |
| scratch ring | SE | config | 1 |

SGPR这一行是原表的资源标签，不足以单独建立正确的SGPR物理容量/占用公式。完整occupancy同时受workgroup打包、VGPR、LDS、barrier、scratch等约束；不能只把32 slots填满就称达到上限。

## Fig.10 的图片字段（文本提取没有这些键值）

![Fig.10：原始资源截图](../../references/mi300-sources/mi300-bandwidth/pages/page-025.png)

| 截图字段 | 值 | 解读 |
|---|---:|---|
| Grid_Size | 131072 | 原图显示131,072 |
| Workgroup_Size | 256 | 4个wave64 |
| LDS_Per_Workgroup | 27648 | 即27×1024 bytes |
| Scratch_Per_Workitem | 0 | 仅此示例 |
| Arch_VGPR | 112 | 与accum相加 |
| Accum_VGPR | 128 | 不能漏算 |
| SGPR | 64 | 仅截图值，不替代分配规则 |

BW §4.2.5 P25 解释：VGPR=112+128=240，512/240取整为2 waves/SIMD；LDS floor(65536/27648)=2 workgroups/CU；每组4waves ⇒ **8 waves/CU**，也与4×2 waves/SIMD吻合。这是来源算例，不是本次跑出的kernel结果。

## 易错点

- 只算 Arch_VGPR=112 会高估驻留能力。
- allocation granularity 必须先向上取整；并需使用编译器/运行时实际资源定义。
- Wo 的静态上限与运行中平均 active waves 不同；后者需要level积分及正确实例归一化。
- SPI_RA_VGPR_SIMD_FULL_CSN 的SIMD-cycles不能与LDS类的CU占用累积裸值直接比较。P25正文解释“每cycle累加CU”，而P27表写CUs；见 [勘误](mi300-corrections-ledger.md)。
