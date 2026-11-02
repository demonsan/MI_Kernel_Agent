# Proposal: MI350 语义审计修正（断章取义类）

状态：**执行中**（用户 2026-09-29 授权 "go"）
提出者：审计会话（Lead + 两个独立子代理：Opus 架构/ISA、GPT-6-Sol PMC/校准）

## 1. 什么是错的，以及确立它的证据

上一轮审计用「正则命中 PDF 关键词」+「`bottleneck_pmc.py --check` 渲染自比」得出
「30+ 条解读全部相符、无越源解读」。**该结论已撤回**：这两种方法只能证明
*文本出现过*，证明不了*成立条件是否被删*。

改用「把每条正面断言拿回一手证据读完整整句」后，三方独立核验共查出 **17 条**。
完整清单与 file:line 见 reference memory 条目 `kernel-wiki MI350 审计 2026-09-29`。

分三类：

- **A 类 直接误读（5）**：原文说的是另一回事。
- **B 类 过度泛化（8）**：单条件 microbenchmark 结论被写成通用诊断规则。
- **C 类 跨源矛盾未登记（4）**：arch 与 ISA 给出不同数值，wiki 只采一侧。

### 三条在审计过程中被推翻的判断（随修正一起记录，防止变成新误传）

1. `mfma_useful_ratio` 的公式方向**不反**。perfmon `text.txt:349-359` 写明 MOPS 是
   "performed **dividied by 512**"，故 `512×MOPS` = executed FLOPs，比值确为
   executed/useful，>1 自洽。真实缺陷是**命名**反向 + counters 只绑 F8。
2. FNUZ「静默模拟」**并非无一手支持**。GEAK reinterpret 卡 description 确实写了
   "silently emulated in fp16 on CDNA4"；缺陷是 lever 正文只说 "compiler **may**
   emulate" 且限某 Triton 链路，而另一张 FNUZ upcast 卡写 "(**Triton warns about
   it**)" —— 「静默」被所引证据否掉。
3. `512 VGPR/SIMD` **不是**作用域误写。arch p11 表1.1 / p18 表3.1 直接给出每-SIMD
   512（128KB÷64÷4 自洽）。真正缺环是公式未声明 v = Arch+Acc 之和。

### 一条纠偏（影响修复范围）

不得描述为「限定完全消失」。多处 metric 行的 `caveat` 其实保留了（wave_quantization
的 frac0 歧义、GC proxy E2、coalescing width-blind、TCC_MISS UC reads、FLAT dword
宽度）。**丢失发生在 confirm/refute 判定句与 triage 汇总表的继承处** —— 所以修复
应动决策谓词与汇总渲染，而非笼统重写 caveat。

## 2. 改什么，在哪个路径

源头优先：渲染产物一律不手改。

| 路径 | 改动 |
|---|---|
| `data/mi350_bottleneck_pmc.json` | A1/A2/A3/A5 + B 类 caveat、命名、counters、零分母 guard、confirm/refute 谓词 |
| `wiki/mi350/mi350-arch-*.md`、`mi350-isa-*.md` | C1–C4、A4、A06–A12（手写页，直接改） |
| `wiki/mi350/mi350-architecture-source.md` | 登记新发现的跨源冲突 |
| `scripts/bottleneck_pmc.py` | 两条新 `--check` 断言 |
| `tests/rendered_baseline.json` | 渲染改动后重录 |

## 3. 预期影响，以及这会使什么失效

- 使**失效**的下游结论：任何引用 `cu_util`/`se_util` 为"无条件 CU/SE 利用率"的分析；
  任何用 `mfma_useful_ratio` 在非 F8 dtype 上算 padding 的 MoE 诊断；任何在 T1 层
  直接判 memory-bound 的分诊记录；任何据 "flat BANK=0" 解释 LDS bank 冲突的结论。
- **不**使失效：`valu_coissue`、`ipc`、`occ_limit_regs`、LDS 带宽页 —— 这些经核验
  作用域完整。

## 4. 评估标准（在知道结果前定下）

1. `scripts/validate.py` 通过（含正文链接检查）。
2. `bottleneck_pmc.py --check`（mi350 与 mi450 两个 profile）通过。
3. `build_query_indices.py --check` 通过。
4. `tests/test_bottleneck_pmc.py` 全绿，含 `TestRenderedBaseline` 68 项。
5. **新增断言必须先在修复前失败、修复后通过**（否则断言没有证明力）。
6. 两条不该受影响的对照：`valu_coissue` 与 `occ_limit_regs` 的 caveat 文本保持不变。

## 4b. 执行结果（2026-09-29）

| 标准 | 结果 |
|---|---|
| 1 `validate.py` | ✅ |
| 2 `bottleneck_pmc.py --check`（mi350） | ✅ |
| 3 `build_query_indices.py --check` | ✅ |
| 4 `test_bottleneck_pmc.py` + `test_mi300_corpus.py` | 73 passed / 1248 subtests；**1 failed**（见下） |
| 5 新断言先失败后通过 | ✅ 两条都先在真实缺陷上报错；triage 断言另做了反向测试（改回旧文本仍能捕获） |
| 6 对照组 `valu_coissue`/`occ_limit_regs` caveat 不变 | ✅ |

### 唯一失败项：`TestMi450BottleneckPmc::test_check_is_clean`

新增的「triage 规则必须可由本层 pass 计算」断言在 **mi450 map 上命中 11 条同类缺陷**
（wmma_flop_mix、wmma_per_valu、issue_stall_lds、tdm_dma_wavefronts、async_load_bytes、
multicast_downgrade、utcl0_hit、utcl1_hit、utcl0_thrash、icache_hit、ifetch_lat）。
已人工核实非误报：mi450 的 T1 只采 14 个 counter，上述指标所需 counter 全在 T2。

**没有为了让门禁变绿而放宽断言** —— 按本文件 §3 与 rsi-loop，弱化被测量的基准正是
该流程要防止的失败。这 11 条属 mi450 owner 的范围，需各自决定：升 pass 入 T1、
把规则下移 T2、或在规则文本标明需追加 pass。在此之前 mi450 的 `--render` 会被挡住。

### 另外修好的两个基线缺陷（非原计划，过程中发现）

1. `tests/rendered_baseline.json` 被某次重录从 **68 项缩到 26 项**，覆盖面被静默收窄。
   `record_rendered_baseline.py` 现在会把先前记录过、本次未重渲染的文件**结转**，
   并在收窄时报告 —— 静默缩小的基线与没有基线等价。
2. 同一脚本此前遇到任一 profile 渲染失败就整体中止，导致基线根本没写出。现在改为
   记录成功的部分、**大声报告**失败的 profile，而不是让另一 arch 的缺陷连坐。

当前基线 46 项（mi350 全部重渲染 + mi450 结转旧哈希）。mi450 修好后应重录回全量。

## 5. 不做的事

- **不改 stage-0 证据记录。** `L5-grid/report.md:153` 自己误写了 "exact"（实测
  per-XCC 比值 0.988/0.986/0.980，mean 不可能等于 max）。按 AGENTS.md，证据记录
  不被重写；改为在 JSON/wiki 侧标注该偏差，并在本提案登记证据侧勘误待处理。
- 不扩大到 MI300 侧周期核对 —— 本地无 CDNA3 ISA。
- 不声称 GEAK 全部卡片已验证 —— 只验了 3 张公开原卡。

## 6. 覆盖边界

未看图：arch p10/p27-29/p42-44；ISA p53-55/p57/p60-62/p71-74 布局图、表53 列头。
`isa-instruction-index` 大部分断言仅抽查。C1/C2 的 FLOP 换算是推导（每 SIMD 同时
一条 MFMA、每 CU 4 SIMD），能精确复现表4.2 所有新 opcode 值，但非厂商公式。
