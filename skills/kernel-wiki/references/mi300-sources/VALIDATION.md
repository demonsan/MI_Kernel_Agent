# MI300 / MI350 Wiki 构建验收

## 交付与覆盖

- 新增45篇wiki：MI300 19篇，MI350/CDNA4补充26篇。全库92篇（另有原MI400 46篇、common 1篇）。
- 四份输入PDF共722个物理页：完整逐页文字和722张整页PNG，另4张细节图。
- 实际视觉核读130页：MI300 BW21、MI350 arch34、MI350 perfmon32、CDNA4 ISA43。**不是722页全部逐像素审计。**
- MI300全部11幅编号图/14张编号表；MI350架构全部5幅命名图/19张命名表及续页；perfmon全部22张表及Level图；ISA全部6幅编号图及主要dense/sparse/scale/hazard布局。
- MI300 Table12保留66源表行、64不同事件名；Table13保留42源公式。事件绑定均未验证，公式不是可执行规则。

## 已执行验证

从skills/kernel-wiki运行：

| 命令 | 结果 |
|---|---|
| python scripts/validate.py | 全库JSON frontmatter、来源/related图、架构分区通过 |
| python scripts/audit_mi300_sources.py --source-root ../../../mi355 | 四份原PDF SHA-256匹配；722页文本/PNG、审核台账和全部新增wiki本地链接通过 |
| python scripts/build_indices.py | 92页可移植索引已重建 |
| query.py + --arch mi300 / mi350 | 新分区检索通过，架构过滤正确 |
| get_page.py mi300-ta-coalescing --follow-sources --json --no-body | 正确取回MI300来源元数据 |
| get_page.py mi350-isa-mfma-layouts --follow-sources --json --no-body | 正确取回CDNA4来源元数据（mi350分区） |
| python -m pytest tests/ -q -p no:cacheprovider | **292 passed, 1 skipped, 3 subtests passed** |
| git diff --check | 通过 |

正常检索/审计保持Python stdlib。可选重提取脚本用PyMuPDF，不是新增运行时查询依赖。

### 测试过程中修复的问题

首次全量测试受沙箱系统临时目录写权限限制，已通过获准的更宽权限重跑。随后发现旧e2e测试以Windows cp1252默认编码读取UTF-8中文索引，已将该读取显式设为UTF-8。最终全量重跑通过；没有为了过测试跳过新增wiki检查或修改原MI400架构内容。

## 内容复核修正

1. HBM等式显式写8 stacks×16 UMC/stack×32B×1.25GHz=5120GB/s，避免误把每UMC的40GB/s写成整包结果。
2. 原Tp公式补充CPC供给适用域与SPI服务下界；新增下界标inferred，不宣称厂商勘误。
3. LFIFO Table8的write行限定为紧凑访问样例；连续/对齐假设标inferred，禁止推广到任意64-lane scatter。
4. 所有源内/源间冲突保留：代际标签、容量/拓扑、计数器单位/拼写、积分符号、矩阵布局、编码前缀与hazard条件等。

## 未声称完成的事项

- 未进行GPU benchmark、counter binding、selector/programming、运行时实例/clock验证。
- MI300主源不是完整ISA手册；不以MI350或MI400资料填造MI300的opcode/性能/hazard表。
- CDNA4第12章保留完整原文与家族页码索引，但未逐条审计全部指令伪代码或汇编器合法性。
- MI350架构P10/P42的极小底图文字有不可可靠辨认项，明确留为限制。
- 现有MI450 profiling脚本、MI400 analyzer规则及data/pmc.json未扩展为MI300/MI350的可执行采集/分析支持。
- 原mi355/下的四份PDF未修改；所有新资料仅供内部使用，未推送到任何远程。

入口：[MI300](../../wiki/mi300/mi300-index.md) · [MI350](../../wiki/mi350/mi350-index.md) · [证据与复现](README.md)
