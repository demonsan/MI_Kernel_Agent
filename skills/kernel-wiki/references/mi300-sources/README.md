# MI300 / MI350 PDF 证据库（内部使用）

入口：[MI300 wiki](../../wiki/mi300/mi300-index.md) · [MI350补充wiki](../../wiki/mi350/mi350-index.md) · [来源注册表](../../wiki/mi300/mi300-sources-registry.md)

[本次构建验收、测试结果与覆盖限制](VALIDATION.md)

## 包含什么

| 目录 | 原始PDF | 完整物理页数 | 逐页入口 |
|---|---|---:|---|
| mi300-bandwidth | mi300_gpu_bandwidth.pdf | 30 | [page index](mi300-bandwidth/page-index.md) |
| mi350-architecture | mi350_gfxip_arch.pdf | 52 | [page index](mi350-architecture/page-index.md) |
| mi350-perfmon | MI350_perfmon_spec.pdf | 32 | [page index](mi350-perfmon/page-index.md) |
| cdna4-isa | amd-instinct-cdna4-instruction-set-architecture.pdf | 608 | [page index](cdna4-isa/page-index.md) |

共722页完整文字与722幅整页PNG（另有少量高清细节图）。原始PDF保留在用户输入mi355/，没有重复分发；内部技能安装后，本文本/图像证据仍是可移植的。源PDF SHA-256、字节数、metadata、TOC保存在[manifest.json](manifest.json)。

每个source目录包含：

- text.txt：完整文本，以物理PDF页分段；不是图像内容的替代品。
- page-NNN.txt：对应页面的原始文本提取。
- pages/page-NNN.png：130dpi整页渲染，包含embedded bitmap、矢量线条/方框、公式、表格和颜色。
- document.json：逐页文字、文字量、bitmap occurrence和矢量drawing数量；生成时的visual_review=pending只是**提取时初始状态**。
- visual-review.json：独立人工/视觉模型核读台账，只有实际打开的页才记录review。**此文件才是视觉审核状态的依据**，不能以rendered字段推断已核读。
- page-index.md：每页文字/图片链接和是否已视觉核读。

MI300带宽另附events.json（66原表行/64个不同source名）与metrics.json（42原公式），保留原拼写/单位冲突；全部未绑定，不是rocprof配置，也不是可执行rule pack。

## 图像解析做了什么

MI300：11幅编号图与14张编号表全部核对，文字解释包括AID/XCD/Fabric连线、SPI初始化路径、TA回压的16cycles标注、swizzle蓝色高亮、资源截图的112+128VGPR和27648B LDS、level计数的横条重叠等。

MI350架构：所有技术图/表的布局、总线、队列和增量关系；3张图另存200dpi。仍模糊的微小底图标签明确列为限制，没有猜电路方程。

MI350 perfmon：全部32页目视检查，含跨页表格、bytes/64与ops/512量纲、32B流量单位、积分公式错误及日期冲突。Logo/watermark不算技术图。

CDNA4 ISA：6幅编号Figure全部核对，另检查dense/sparse/block-scale MFMA布局、软件hazard合并单元格及关键encoding图。不是逐条审核608页opcode/所有重复编码表；未核读页照样保留完整文本/PNG。

详细覆盖度和局限以各source的visual-review.json及source wiki页为准。原文冲突不静默纠正，不把source-reported当成measured。

## 复现提取

正常wiki检索/验证只需Python标准库。可选PDF重新导入工具需要PyMuPDF（本次环境已安装，未联网安装依赖）：

从工作区执行：

    python MI_Kernel_Agent/skills/kernel-wiki/scripts/extract_mi300_sources.py --source-root mi355

该脚本重建全部逐页文本/整页图片与manifest，不重写visual-review.json或wiki。若更换PDF文件，必须重新核对review与SHA，不能沿用旧审核结论。

从skill根目录审计/重建页索引：

    python scripts/audit_mi300_sources.py --write-index
    python scripts/audit_mi300_sources.py --source-root ../../../mi355
    python scripts/validate.py

高分辨率细节图的生成参数：MI300 P11 trace crop = (0.16W,0.405H,0.84W,0.68H)，260dpi；MI350 architecture P10/P18/P42为200dpi整页。裁图只是帮助读标注，不替代原页证据。

## 不可移植的原文引用

PDF里引用的内部共享路径/外部文献未被本任务访问。它们只保留在原始提取文本中，不作为已获取的来源。图文内容和原始作者版/内部文档限制一起保留，勿公开发布。
