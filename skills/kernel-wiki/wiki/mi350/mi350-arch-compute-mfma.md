---
{
  "id": "mi350-arch-compute-mfma",
  "title": "MI350 计算架构：每 CU 吞吐、MFMA 周期与低精度增量",
  "type": "hardware",
  "arch": "mi350",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "compute",
    "MFMA",
    "XDL",
    "FP4",
    "FP6",
    "FP8",
    "transcendental",
    "FP64"
  ],
  "ip_blocks": [
    "CU",
    "SIMD",
    "SP",
    "XDL"
  ],
  "sources": [
    "mi350-architecture"
  ],
  "related": [
    "mi350-architecture",
    "mi300-index",
    "mi350-arch-registers-occupancy",
    "mi350-arch-lds",
    "mi350-arch-performance-patterns"
  ]
}
---

# MI350 计算架构：每 CU 吞吐、MFMA 周期与低精度增量

## 计算增量而非完整ISA

MI350文档新增F6/F4，延续FP16、BF16、F8、INT8、INT4 tensor类型，删除TF32支持和独立DGEMM pipeline。低精度XDL与transcendental的速率提升不能概括为“所有指令翻倍”。以下均为source-reported架构表值，不是实测，不把execution cycles直接改称依赖延迟。[§4.1.1 / 表4.1，物理21–22](../../references/mi300-sources/mi350-architecture/pages/page-021.png)

## 每CU计算吞吐（表4.2）

| 类别 / dtype | MI300X | MI350X | 单位 / 表内备注 |
|---|---:|---:|---|
| Tensor FP16 | 2048 | 4096 | FLOP/cycle/CU，DOT8 |
| Tensor BF16 | 2048 | 4096 | FLOP/cycle/CU，DOT8 |
| Tensor F8 | 4096 | 8192 | FLOP/cycle/CU，DOT16，E4M3/E5M2 |
| Tensor INT8 | 4096 | 8192 | IOP/cycle/CU，DOT16 |
| Tensor INT4 | 4096 | 8192 | IOP/cycle/CU，DOT16；**ISA层未找到对应矩阵指令**，见表后注 |
| Tensor F6/F4 | N/A | 16384 | FLOP/cycle/CU，DOT32 |
| Tensor TF32 | 1024 | N/A | FLOP/cycle/CU；MI300为DOT4 |
| Vector FMA FP32 | 256 | 256 | FLOP/cycle/CU；表注co-issue |
| Vector FMA FP64 | 128 | 128 | FLOP/cycle/CU |
| Vector FMA FP16 | 256 | 256 | FLOP/cycle/CU |
| DGEMM FP64 | 256 | 128 | FLOP/cycle/CU；管线移除后的吞吐下降 |

[原表4.2，物理22](../../references/mi300-sources/mi350-architecture/pages/page-022.png)。这些是单CU每cycle数量，不是整个SoC的TFLOPS。

**Tensor INT4 待核：** arch表4.1列INT4为Yes/Yes、表4.2给8192 IOP/cycle/CU，但CDNA4 ISA中找不到INT4的矩阵指令——已查 `cdna4-isa/text.txt`，检索 `MFMA_I32.*I4`、`_I4`、`INT4`、`IU4`，只命中VALU的 `V_DOT8_I32_I4`/`V_DOT8C_I32_I4` 与 `V_CVT_OFF_F32_I4`，表28/表33 无 I4 行。故8192仅为arch表值，其矩阵实现路径在本地ISA中未获证实；不要据此规划INT4 MFMA kernel。表未给出足以把co-issue推广到所有指令对的调度规则；也不能把INT4与F4看作相同路径/速率。

表4.1的每SIMD管线计数为DPMACC16、CMACC16、SMACC16、TMACC4；DGEMM由8变Removed，XDL由32变64（DOT8）。**冲突：**总览表1.1物理12另列DPMACC32、XDL128且两代不变。由于计数含义没有统一解释，本页优先保留明确的每CU吞吐表，不拿两表拼出一份物理ALU清单。[物理12](../../references/mi300-sources/mi350-architecture/pages/page-012.png)、[物理22](../../references/mi300-sources/mi350-architecture/pages/page-022.png)

## XDL指令执行周期（表4.3）

下表是原文所称execution cycles；不包含本任务未验证的寄存器依赖、发射间隔、跨wave重叠或端到端kernel时间。指令名按源表恢复下划线，不代替ISA编码规范。

| 指令 / 同周期组 | MI300X cycles | MI350X cycles |
|---|---:|---:|
| V_MFMA_F32_16X16X32_BF16 / F16 | 32 | 16 |
| V_MFMA_I32_16X16X64_I8 | 32 | 16 |
| V_MFMA_F32_32X32X16_BF16 / F16 | 64 | 32 |
| V_MFMA_I32_32X32X32_I8 | 64 | 32 |
| V_MFMA_F32_16x16x128_F8F6F4 | 64 | 32（**有条件**，见下） |
| V_MFMA_F32_32x32x64_F8F6F4 | 128 | 64（**有条件**，见下） |
| V_MFMA_F64_4X4X4_F64 | 16 | 16（**跨源冲突**，见下） |
| V_MFMA_F64_16X16X4_F64 | 32 | 64 |
| V_SMFMAC_F32_16X16X64_BF16 / F16 | 32 | 16 |
| V_SMFMAC_I32_16X16X128_I8 | 32 | 16 |
| V_SMFMAC_F32_16x16x128_{BF8_BF8,BF8_FP8,FP8_BF8,FP8_FP8} | 32 | 16 |
| V_SMFMAC_F32_32X32X32_BF16 / F16 | 64 | 32 |
| V_SMFMAC_I32_32X32X64_I8 | 64 | 32 |
| V_SMFMAC_F32_32x32x64_{BF8_BF8,BF8_FP8,FP8_BF8,FP8_FP8} | 64 | 32 |

[表4.3整页图，物理23](../../references/mi300-sources/mi350-architecture/pages/page-023.png)。每行列对齐已通过整页表格核对；表头印作M K K（不是本页自动纠正的M N K）。两个F8F6F4行在MI300X列也有数值，但表4.1说MI300X不支持F6/F4：**不得据该比较周期声称MI300拥有新低精度类型**。FP64的4×4×4不变，16×16×4周期反而翻倍。按CDNA4 ISA物理74的分类，F64 MFMA属 **DGEMM** 而非 XDLOP，arch物理22也把DGEMM下降单独归因于"removal of DGEMM pipeline"，所以严格说它不是"XDL全部翻倍"的例外，而是另一条款；但该说法本身仍过宽（见下两条）。

**必须登记的两处跨源差异（本页不单边采信）：**

- **F8F6F4 的 32/64 是有条件的。** CDNA4 ISA 物理51表28与物理58写明 "If either matrix A or B is F8 → 32 cycles，Else → 16"（32x32x64 对应 64 / 32）。即 A、B 均为 F6/F4 时只要一半周期——这也正是表4.2能给出F4 16384 IOP/cycle/CU的原因。arch表4.3丢掉了这个条件，本页此前照抄。
- **FP64 4×4×4 两源不一致。** arch表4.3给16 cycles，CDNA4 ISA表28给 `4x4x4_4B` 为 **32 cycles**。本地无法判定哪个正确（inferred：16周期对应128 FLOP/cyc/CU，恰为表4.2的DGEMM峰值；32周期对应64），两值并列保留，不据此给"周期不变"的实践建议。

**"2×矩阵吞吐"的适用范围（inferred，重要）：** arch物理22原句是 "XDL performance doubles for all supported data types"。但用 `2·M·N·K ÷ cycles × 4 SIMD` 去核对ISA表28：新增的双倍K形状（16x16x32 F16/BF16、16x16x64 I8、16x16x128 F8F6F4）才给出表4.2的4096/8192/16384；而旧形状（32x32x8 F16=32cyc、16x16x16 F16=16cyc、16x16x32 FP8=16cyc）只到其**一半**。即峰值只有新 opcode 能达到，沿用旧形状的kernel拿不到2×。本仓的实测侧也与此一致：[compute-bound页](mi350-bottleneck-compute-bound.md)记录 "Classical fp8_fp8 opcodes reach only half the f8f6f4 peak (L1.p5.4)"。该推导假设每SIMD同时只执行一条MFMA、每CU 4个SIMD，不是厂商写明的公式。

## Transcendental的合并单元格含义

表4.4把F16的SIN、COS、EXP、RCP、SQRT、RSQ、LOG列为一组，把F32对应七种及RCP_IFLAG_F32列为另一组；**两组的合并MI300X单元格均为16 cycles，MI350X均为8 cycles**。不是只有首行SIN有周期，也不是后续空白行等于零。[表4.4，物理24](../../references/mi300-sources/mi350-architecture/pages/page-024.png)

## 低精度与数据供给增量

表4.7物理27–28列出以下架构增量：

- scaled FP8/FP6/FP4，包含V_MFMA_LD_SCALE_B32及F8F6F4 MFMA；FP8格式对齐项、随机舍入用V_PRNG_B32。
- F32↔F8/F6/F4、F16/BF16↔F8/F6/F4、F32↔F16/BF16、INT32↔INT8转换。
- BF16 RNE与atomic-add相关条目列DOT2_F32_BF16、DOT2C_F32_BF16、BUFFER_ATOMIC_PK_ADD_BF16；不由表标题推断每条指令的rounding/atomic完整语义。
- MFMA transpose load列DS_READ_B64_TR_B16/B8/B4与DS_READ_B128_TR_B6；详细lane布局未在本来源提供。
- XDL Co-execution一行说明为空；因此本页不编造可共执行组合、端口占用或hazard规则。

证据：[物理27](../../references/mi300-sources/mi350-architecture/pages/page-027.png)、[物理28](../../references/mi300-sources/mi350-architecture/pages/page-028.png)。全局到LDS数据流的宽度与指令支持见[LDS页](mi350-arch-lds.md)，寄存器供给见[寄存器页](mi350-arch-registers-occupancy.md)。

**inferred：**同一数据复用程度下，矩阵算力提高而VGPR容量、vL1接口不变，更容易暴露数据供给或驻留限制；需实际profile验证，不能从峰值表判定某个kernel已经memory-bound。

来源：[mi350-architecture](mi350-architecture-source.md)；总入口：[mi300-index](../mi300/mi300-index.md)。
