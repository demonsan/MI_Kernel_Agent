---
{
  "id": "mi300-sources-registry",
  "title": "MI300 / MI350 PDF 来源注册表与证据规则",
  "type": "source",
  "arch": "mi300",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "source",
    "registry",
    "provenance",
    "PDF",
    "version"
  ],
  "ip_blocks": [],
  "sources": [
    "mi300-bandwidth-source",
    "mi350-architecture",
    "mi350-perfmon",
    "cdna4-isa"
  ],
  "related": [
    "mi300-index",
    "mi300-visual-atlas",
    "mi300-corrections-ledger"
  ],
  "source_kind": "internal-memo",
  "source_locator": "references/mi300-sources/manifest.json",
  "source_version": "local four-PDF ingestion; SHA-256 pinned"
}
---

# MI300 / MI350 PDF 来源注册表与证据规则

## 输入文档

| source ID | 文件 | 物理页 | 版本/日期证据 | 分区 |
|---|---|---:|---|---|
| mi300-bandwidth-source | mi300_gpu_bandwidth.pdf | 30 | June2024，作者版本 | MI300主源，MI308/MI350仅按列作对照 |
| mi350-architecture | mi350_gfxip_arch.pdf | 52 | v1.0；metadata创建2025-05-19，不当发布日 | MI350，文内CDNA3.5/GFX9.5 |
| mi350-perfmon | MI350_perfmon_spec.pdf | 32 | v0.2；封面Jan21,2024与修订顺序矛盾，metadata2025-01-21 | MI350 |
| cdna4-isa | amd-instinct-cdna4-instruction-set-architecture.pdf | 608 | 封面5-August-2025；无独立版本号 | MI350补充分区中的CDNA4 ISA |

合计**722页**。各文件SHA-256、字节数、metadata、PDF目录都保存在[manifest](../../references/mi300-sources/manifest.json)和各source的document.json。没有替换或修改原始 `mi355/*.pdf`。

### 精确指纹

- MI300 BW：`02e985b67ca032c9826bfde6b01146a359db3a5bd08b1c74885a79ca406979e7`
- MI350 arch：`9ba0cf9d0d1e1a65950b660354e394ef9468bbe425bdd6e3ac7da8357975b744`
- MI350 perfmon：`fa8cf99963424f0946bb01d696fdfc4aac6f4a360c674c87f381cff016b39b90`
- CDNA4 ISA：`c459fb8db759006da52df57b5d7b913686ed7a68b52dc76e3f557f553a5d667f`

## 引用统一用物理页码

- BW：P1–30与印刷页一致。
- MI350 arch：正文P9–52=印刷1–44（+8）。
- MI350 perfmon：P2–32=印刷1–31（+1）。
- CDNA4 ISA：P9–608=印刷1–600（+8）。

保留原文件名、caption、章节号与原页图，避免目录印刷页与PDF跳页错位。

## 解析策略

完整提取文本不代表识别了图像；仅提取embedded image又会漏掉矢量方框、箭头、表格、公式。这里用PyMuPDF整页渲染所有页面，按需生成高分辨率细节图，逐图核读关键关系并保存文字描述。Decorative logo/watermark不当技术图。**生成722幅整页PNG不代表逐像素审核722页**；审阅台账独立记录实际打开的图表页。

- [MI300逐页索引](../../references/mi300-sources/mi300-bandwidth/page-index.md)
- [MI350架构逐页索引](../../references/mi300-sources/mi350-architecture/page-index.md)
- [MI350 perfmon逐页索引](../../references/mi300-sources/mi350-perfmon/page-index.md)
- [CDNA4 ISA逐页索引](../../references/mi300-sources/cdna4-isa/page-index.md)

## 证据等级与限制

源中数字用source-reported；图中文字补录仍是source-reported，不升级成measured。不同文件重复相同草稿/图示不自动构成独立cross-check；算术/量纲修正标inferred。现场GPU配置、事件绑定、selector、真实clock以及benchmark结果都未验证。

MI400旧wiki仅提供组织范式，不作为这批MI300/MI350参数的权威。未访问任何文档里的内部网络路径或额外引用规范；也不将引用列表误记为已经读取的来源。源中密级/作者版限制延续到衍生wiki，全部内部使用。
