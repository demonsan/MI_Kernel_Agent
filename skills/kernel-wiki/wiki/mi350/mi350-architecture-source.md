---
{
  "id": "mi350-architecture",
  "title": "来源：AMD Instinct MI350 GFXIP Architecture v1.0",
  "type": "source",
  "arch": "mi350",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "source",
    "architecture",
    "MI350",
    "CDNA3.5",
    "GFX9.5",
    "source-conflicts"
  ],
  "ip_blocks": [],
  "sources": [],
  "related": [
    "mi300-index",
    "mi350-arch-topology",
    "mi350-arch-cp-spi",
    "mi350-arch-compute-mfma",
    "mi350-arch-registers-occupancy",
    "mi350-arch-lds",
    "mi350-arch-vector-l1",
    "mi350-arch-l2-paths",
    "mi350-arch-memory-coherency-translation",
    "mi350-arch-performance-patterns"
  ],
  "source_kind": "vendor-doc",
  "source_locator": "references/mi300-sources/mi350-architecture/document.json",
  "source_version": "Version 1.0（PDF物理第4页）；PDF creationDate/modDate 2025-05-19 11:17:17 -05:00"
}
---

# 来源：AMD Instinct MI350 GFXIP Architecture v1.0

## 身份与证据边界

| 字段 | 本地证据 |
|---|---|
| 文件 | `mi350_gfxip_arch.pdf`，52 个物理 PDF 页，1,782,805 bytes |
| 标题 | 版权页正式标题 AMD Instinct™ MI350 GFXIP Architecture；封面拼作 MACHINE INSTICT™ MI350，不以封面拼写推测另一文件 |
| 版本 | **Version: 1.0**，直接核对物理第4页 |
| 作者 | Xiaomin Lu，GFXIP Architecture，Advanced Micro Devices Inc.，物理第3页 |
| 密级 | 全页 AMD INTERNAL USE ONLY 水印；本 wiki 仅内部使用 |
| SHA-256 | `9ba0cf9d0d1e1a65950b660354e394ef9468bbe425bdd6e3ac7da8357975b744` |
| PDF 元数据 | title/author 字段为空；creator=LaTeX with hyperref；producer=pdfTeX-1.40.26；creationDate、modDate 均为 `D:20250519111717-05'00'` |

证据：[作者页，物理3](../../references/mi300-sources/mi350-architecture/pages/page-003.png)、[版权/版本页，物理4](../../references/mi300-sources/mi350-architecture/pages/page-004.png)、[本地文档记录](../../references/mi300-sources/mi350-architecture/document.json)。PDF 元数据日期不是另行确认的发布日，不添加外部发布机构、URL 或修订历史。

**本文档是相对于 MI300 的增量架构概述，不是完整微架构规范**；物理第10页声明比较基线为 MI350x 与 MI300x，除非另有说明。不能将某一基线的频率、CU 启用数量或配置外推到所有 MI350/MI355 SKU。原文以 **CDNA3.5 / GFX9.5** 称 MI350，以 CDNA3 / GFX9 称 MI300；这里保留源文术语，不使用其他资料的 CDNA4 名称覆盖原文，也不引入 MI400 参数。[物理9–11](../../references/mi300-sources/mi350-architecture/pages/page-009.png)

## 页码、阅读与视觉覆盖

所有本组 wiki 引用均为 **物理 PDF 页码**。物理9–52 对应印刷1–44，即正文 `printed = physical − 8`；物理5–8 的目录页印刷 v–viii。物理14、30 为近空白隔页。

已逐页读取物理1–52的本地文本；已打开并检查所有技术图、表、公式所在页面，不以 embedded-image 数量判断视觉内容。审核台账：[visual-review.json](../../references/mi300-sources/mi350-architecture/visual-review.json)。其中只列实际打开的图像页面：3、4、9–13、16、18–29、31–44；纯文字的15、17及前后附录页只作文本阅读，不虚报视觉审核。

| 内容 | 物理 PDF 页 | 可核查范围 |
|---|---|---|
| 总览、图1.1、表1.1 | 9–13 | 布局、基线规格及冲突 |
| CP | 15–16 | prewalk fast skip、CP 增量 |
| SPI、图3.1、表3.1–3.2 | 17–20 | 控制方向、资源范围、启动接口 |
| 计算、寄存器、LDS、表4.1–4.8 | 21–29 | 数据类型、周期、容量、总线及增量 |
| vL1/TCP、图5.1、表5.1–5.3 | 31–36 | TA/TD 路径、tagram、UTCL1、WBL2/INVL2 |
| L2/TCC、图6.1–6.2、表6.1–6.4 | 37–44 | 分组拓扑、带宽、交织、hole、coherency修复 |
| 参考文献、缩略语 | 45–52 | 仅核对本文引用的文档与词汇，不代表已取得这些规范 |

图1.1、3.1、6.2还另建并打开200dpi整页细节图：`page-010-detail-200dpi.png`、`page-018-detail-200dpi.png`、`page-042-detail-200dpi.png`，原始页面渲染未覆盖。图6.2的底图小标签仍模糊，图1.1的微小模块文字也未全部可辨；仅使用可辨的方框、箭头和布局，未宣称逐信号校验。

## 必须保留的源内矛盾与缺项

以下不是无声“纠错”，而是限制使用范围的登记。数值仍为 source-reported；算术一致性检查属于 **inferred**。

| 问题 | 源文位置与差异 | 本组处理 |
|---|---|---|
| AID/XCD、SE 层级 | 物理9写4 AIDs、2 XCD/AID；表1.1物理11写2 AIDs、4 XCD/AID、2 SE/XCD；物理19写4 SE/XCC、9 CU/SE；图6.1物理38画SE0–3 | 以正文4×2及SPI 4×9分别陈述；完整保留表1.1冲突，不拿表中2 SE算CU总数 |
| 计算管线计数 | 表1.1物理12 DPMACC=32/SIMD、XDL=128/SIMD且两代不变；表4.1物理22 DPMACC=16、XDL=32→64且注DOT8 | 用专题表4.2的每CU吞吐量；不合并为单一物理ALU数 |
| LDS容量 | 表4.7物理27写126KB；正文/表3.1/4.6/4.8反复写160KB | 以160KB为主要源述值，126KB作为未解决冲突 |
| LDS bank乘积 | 物理26写64 banks、1 DWord、depth512、capacity160KB | inferred：64×4×512=131,072 bytes，无法独立推出160KB；不猜bank深度或额外存储 |
| SGPR范围/字节数 | 表3.1物理18写Scope=SIMD、Size=112；表4.5物理25写1024/SIMD、128/wave，同时写8KB/SIMD | 分开报告；112恰等于102+6+4只是一项算术观察，不证明Scope应为wave；1024×4 bytes与8KB也未解释 |
| MFMA表适用范围 | 表4.3物理23列F8F6F4在MI300X下也有周期，而物理21说F6/F4为MI350新增 | 不据周期列声称MI300支持F6/F4；表头原印M K K，不擅自改成精确ISA定义 |
| "XDL全部翻倍"的范围 | 物理22写 "XDL performance doubles for all supported data types"；但CDNA4 ISA表28（物理51）的旧形状周期未变（32x32x8 F16=32cyc、16x16x16 F16=16cyc、16x16x32 FP8=16cyc） | inferred（2MNK÷cycles×4 SIMD）：表4.2的4096/8192/16384只有新增双倍K形状能达到，旧形状约为一半。两说并列，不把"2×"当作所有MFMA指令的属性；与实测侧 "classical fp8_fp8 只到 f8f6f4 峰值一半" 一致 |
| F8F6F4执行周期的条件 | 表4.3给32/64为无条件；CDNA4 ISA物理51/58写 "If either matrix A or B is F8 → 32 cycles, Else → 16"（32x32x64 为 64/32） | 以ISA的条件式为准记录，arch表值视为F8情形；F6/F4为一半 |
| FP64 4×4×4周期 | 表4.3物理23写16（MI300X与MI350X同）；CDNA4 ISA表28写 `4x4x4_4B` 为32 cycles | 两值并列未解决；不据任一侧给"周期不变"的实践建议 |
| Tensor INT4 | 表4.1列INT4 Yes/Yes、表4.2给8192 IOP/cycle/CU；CDNA4 ISA中检索 `MFMA_I32.*I4`/`_I4`/`INT4`/`IU4` 只命中 `V_DOT8_I32_I4`、`V_DOT8C_I32_I4`、`V_CVT_OFF_F32_I4`（均为VALU），表28/33无I4行 | 记为arch表值，矩阵实现路径在本地ISA未证实 |
| UTCL1页尺寸 | 表5.2物理34–35有15种；表5.3物理36仅列8种子集 | 完整表与摘要并列，不能当作OS已经启用全部页尺寸 |
| TCC index公式 | 物理41定义MOD7、MOD9却在INDEX[6:1]使用未定义MOD | 只做源式展示，不变成可执行地址映射器 |
| Dirty-bit配置 | 物理41说“settings … table below”，却无该配置表 | 仅记录segment选项，不编造ADRAM_MODE编码 |
| Hole仲裁 | 物理42示例client0/9、1/10等，末项却写27/35；底图细标签200dpi仍模糊 | 不外推完整client配对函数或门级实现 |
| 单位约定 | 缩略语物理48–49定义KB/MB/GB为十进制，缓存容量表常呈二进制组织乘积 | 保留原写KB/MB/GB；不静默统一成KiB/MiB，也不凭标注推bytes |
| 未填条目 | 物理27–29有XDL Co-execution、Load Transpose等空白描述；物理32 §5.1.1仅标题 | 不能据空白标题推导实现；WBL2/INVL2行为由物理36表5.3补充 |

原图核对：[表1.1物理11](../../references/mi300-sources/mi350-architecture/pages/page-011.png)、[表4.6物理26](../../references/mi300-sources/mi350-architecture/pages/page-026.png)、[表4.7物理27](../../references/mi300-sources/mi350-architecture/pages/page-027.png)、[地址公式物理41](../../references/mi300-sources/mi350-architecture/pages/page-041.png)。

## 尚未由本来源覆盖的内容

- 参考文献物理45–46列出14份内部规范/PRS（CP、SPI、SQ/SP/LDS、TA/TCP/TD、TCC/TCA等）；本任务未打开这些引用路径，不把它们列成“已交叉验证”。
- 没有完整一致性状态机、fence/barrier可见性规则、XNACK replay流程、page-walk层级/延迟、地址哈希完整寄存器配置、MFMA操作数lane映射。
- perfmon表为架构增量线索，不是rocprof事件绑定/selector验证。本组不生成counter配置。
- 所有吞吐与周期均为文档给出的架构值；文档中的调试波形叙述不等于本任务测量，不作硬件 measured 声明。

## 主题入口

- [mi350-arch-topology](mi350-arch-topology.md)
- [mi350-arch-cp-spi](mi350-arch-cp-spi.md)
- [mi350-arch-compute-mfma](mi350-arch-compute-mfma.md)
- [mi350-arch-registers-occupancy](mi350-arch-registers-occupancy.md)
- [mi350-arch-lds](mi350-arch-lds.md)
- [mi350-arch-vector-l1](mi350-arch-vector-l1.md)
- [mi350-arch-l2-paths](mi350-arch-l2-paths.md)
- [mi350-arch-memory-coherency-translation](mi350-arch-memory-coherency-translation.md)
- [mi350-arch-performance-patterns](mi350-arch-performance-patterns.md)

总入口：[mi300-index](../mi300/mi300-index.md)。
