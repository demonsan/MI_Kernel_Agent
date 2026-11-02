---
{
  "id": "mi300-soc-topology",
  "title": "MI300 SoC 拓扑与 CU / Cache 层级",
  "type": "hardware",
  "arch": "mi300",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "topology",
    "XCD",
    "AID",
    "CDNA3",
    "wave64"
  ],
  "ip_blocks": [
    "XCD",
    "AID",
    "SE",
    "CU",
    "SQ",
    "TCP",
    "TCC",
    "HBM"
  ],
  "sources": [
    "mi300-bandwidth-source"
  ],
  "related": [
    "mi300-bandwidth-roofline",
    "mi300-cpc-spi",
    "mi300-corrections-ledger"
  ]
}
---

# MI300 SoC 拓扑与 CU / Cache 层级

## 来源范围

BW §2.1 P2–4、Fig.1 P3。下列是这份白皮书的 MI300 模型，不是对所有产品/固件的运行时枚举。

![Fig.1：AID、XCD、缓存及 fabric 层级](../../references/mi300-sources/mi300-bandwidth/pages/page-003.png)

## 图像解读（Fig.1）

1. 最外层 AID0–AID3 的叠层框表示多 AID；一个 AID 内画 XCD0/XCD1。每个 XCD 的 SE0…SE3 拥有各自 CU 群，**不是每个 HBM stack 对应一个 CU 或一个 L2 channel**。
2. CU 内画 LDS、SALU、SIMD0–3、SGPR/VGPR 及专属 vL1D；旁边的 scalar L1 和 instruction cache 也连到共享 L2。不能把 L2 请求全部视作 vector load。
3. L2（16 channels）在 XCD 内，向下连接 Infinity Fabric；LLC/Infinity Cache 在 fabric 与 HBM 之间。Fabric 还横向连 Remote Sockets 与 Peer AID，因此 L2→SoC 流量不等于 HBM 流量。

## 可用的型号/层级参数

| 项目 | MI300X | MI300A | 限定 |
|---|---:|---:|---|
| AID/socket | 4 | 4 | Table2 |
| XCD/socket | 8 | 6 | Table2 |
| SE/XCD | 4 | 4 | §2.1 / Table2 |
| CU/XCD | 38 | 38 | Table2；不要按所有 SE 完全均匀拆分 |
| CU 总数 | 304 | **原表288，与6×38冲突** | A 型不采用冲突总数作计算 |
| SIMD/CU | 4 | 4 | §2.1 |
| wave size / slots | 64 threads / 8 slots per SIMD | 同左 | 每 CU 最大32 waves |
| LDS/CU | 64 KB | 64 KB | bandwidth 文档参数 |
| vL1D/CU | 32 KB | 32 KB | 4 sets ×64 ways ×128 B |
| L2/XCD | 4 MB，16 channels | 同左 | 每channel128 sets ×16 ways ×128 B |
| HBM stacks | 8 | 8 | 原表容量行空白，不补写容量 |

Table2 的“Max workgroup Size 2048”只保留为文档条目，不能当作 HIP 单 workgroup 的可执行上限。API 限制、启用 CU 数和 GPU 分区必须现场查询。MI300A 总 CU 的算术推导 6×38=228 标为 **inferred**，不等于本批独立验证的产品规格。

## 术语不能从 MI400 直接搬来

这份文档使用 CU/SIMD/wave64、TA/TD/TCP、TCC/GL2。MI400 wiki 的 WGP、wave32、GL0/GL1C、TDM 等不是此源的同义词。这里的 GL1 是 TA+TD+TCP 的向量缓存子系统。原文不同位置的错误参数集中在 [勘误](mi300-corrections-ledger.md)。
