---
{
  "id": "mi300-bandwidth-roofline",
  "title": "MI300 分层理论带宽与单位",
  "type": "hardware",
  "arch": "mi300",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "bandwidth",
    "roofline",
    "bytes-per-cycle",
    "HBM",
    "带宽"
  ],
  "ip_blocks": [
    "CU",
    "LDS",
    "TCP",
    "TCC",
    "EA",
    "HBM"
  ],
  "sources": [
    "mi300-bandwidth-source"
  ],
  "related": [
    "mi300-soc-topology",
    "mi300-ta-coalescing",
    "mi300-gl2-fabric",
    "mi300-pmc-records"
  ]
}
---

# MI300 分层理论带宽与单位

## 来源与模型

BW §2.2 P4–6，Table3 P6；以下均为 **source-reported 理想带宽/模型输入**，不是 measured。

| 边界 | 作用域 | 上限 |
|---|---|---:|
| CU↔vL1D data | 每CU | 64 B/cycle |
| SIMD pair↔LDS | 每SIMD pair | 64 B/cycle；4 SIMD合计128 B/cycle |
| TCP→L2 request | 每TCP | 1 request/cycle；read128 B、write64 B |
| L2 client fabric | 每XCD，16路 | read2048 B/cycle、write1024 B/cycle |
| L2↔EA/fabric | 每XCD，16×64B | 1024 B/cycle（按源的接口模型） |
| HBM | 整包，8 stacks×16 UMC/stack | 8×16×32 B/UMC-cycle ×1.25GHz = 5120 GB/s（每UMC为40GB/s） |

容量的 KB/MB 沿用源记法；公式中的 128B/4KB 等硬件幂次尺寸按其字节数使用。**带宽 GB/TB 是十进制**，1GB=10^9 bytes。SCLK（graphics）与UCLK（memory）不是同一个时钟域。

## MI300X 的 Table3 示例

SCLK=1.3GHz、UCLK=1.25GHz、304 CU、8 XCD，仅为文档 reference operating point：

- per-CU：64×1.3 = **83.2 GB/s**。
- per-XCD fabric：1024×1.3 = **1331.2 GB/s**（源四舍五入1331）。
- 聚合 CU：83.2×304 = **25292.8 GB/s**（源25293）。
- 聚合 XCD：1331.2×8 = **10649.6 GB/s**（源10650）。
- HBM：**5120 GB/s**。

原文 Eq.(1)：SoC_BW = min{CU_BW, XCD_BW, LLC_BW, HBM_BW}。这是**同一流量路径、同一方向/字节口径、同一聚合范围**的 roofline 模型；不能把 cache-hit 带宽按 HBM 流量相加。LLC 具体可达带宽未被本表完整量化，因此上式不是本批实测结果。

## 理想宽度不等于可达带宽

- TA 地址吞吐可把 dwordx2 限在32 B/cycle，即使64B数据总线并未满。
- L2 write 仲裁效率在本源的 MI300 模型为58%，不是100%；参见 [GL2](mi300-gl2-fabric.md)。
- 源假定固定频率；真实 DPM 可能改变SCLK，必须记录 achieved clock，不能用设定值掩盖降频。
- P20 的 GL2→SoC byte counts 包括 HBM、system memory、XGMI；只有证实目标构成后才能称 HBM 带宽。

[Table3 原图](../../references/mi300-sources/mi300-bandwidth/pages/page-006.png)。MI350 列属于旧版前瞻比较，不覆盖后来的独立 MI350 架构资料。
