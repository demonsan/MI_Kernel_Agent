# Kernel Team v2 — 交付索引

本包是对「AMD GPU kernel agent team」组织方式与启动 prompt 的分析与改进方案。

**状态：设计文档，未启用。** 本次没有启动开发团队、没有克隆仓库、没有编译或运行 kernel、没有做任何 GPU profiling、没有修改现有 `AGENTS.md` / `CLAUDE.md` / skills，也没有执行本包中的评估案例。

## 核心结论

采用四层分工，而不是把所有内容塞进一个超长 prompt 或一个超长 `AGENTS.md`：

| 层 | 承载内容 | 本包文件 |
|---|---|---|
| 可复用流程 | intake、阶段门、假设循环、停止与恢复 | [SKILL.draft.md](SKILL.draft.md) |
| 阶段划分 | 两阶段边界、两个测试 worker 的不同倾向 | [references/two-phase-workflow.md](references/two-phase-workflow.md) |
| 灰色地带 | 阶段二改 kernel 的变更分级与判据 | [references/kernel-change-classes.md](references/kernel-change-classes.md) |
| 参数化与调优 | tile 包线设计、模板轴、tuning 剪枝算法 | [references/parameterization-and-tuning.md](references/parameterization-and-tuning.md) |
| 角色内并行 | 任务拆解、fork/fresh 选择、CPU 并行与 GPU 串行 | [references/parallel-execution.md](references/parallel-execution.md) |
| 角色与产物契约 | 谁拥有什么、交接什么、如何验收 | [references/team-contracts.md](references/team-contracts.md) |
| 方法学 | roofline 定义、测量协议、证据约束 | [references/performance-method.md](references/performance-method.md) |
| 常驻规则 | 永远成立的安全与证据不变量 | [AGENTS.fragment.md](AGENTS.fragment.md) |
| 单次任务输入 | kernel、workload、预算、权限、模型 | [launch-prompt.md](launch-prompt.md) / [launch-short.md](launch-short.md) |

## 阅读顺序

1. [README.zh-CN.md](README.zh-CN.md) — 文章解读、原 prompt 问题诊断、组织建议
2. [launch-prompt.md](launch-prompt.md) — 完整启动 prompt（未安装 skill 时使用）
3. [launch-short.md](launch-short.md) — 简短启动 prompt（安装 skill 后使用）
4. [SKILL.draft.md](SKILL.draft.md) — orchestration skill 草案
5. [references/two-phase-workflow.md](references/two-phase-workflow.md) — 两阶段划分与两个测试 worker
6. [references/kernel-change-classes.md](references/kernel-change-classes.md) — 阶段二改 kernel 的灰色地带分级
7. [references/parameterization-and-tuning.md](references/parameterization-and-tuning.md) — 参数化设计与 tuning 剪枝
8. [references/parallel-execution.md](references/parallel-execution.md) — 任务拆解与 subagent 并行
9. [references/team-contracts.md](references/team-contracts.md) — 角色权限、产物所有权、阶段门
10. [references/performance-method.md](references/performance-method.md) — 性能建模与证据标准
11. [AGENTS.fragment.md](AGENTS.fragment.md) — 建议合并进 `AGENTS.md` 的片段
12. [eval-cases.md](eval-cases.md) — prompt / skill / 模型变更时的回归案例

## 重要边界

- 本包是**指导性文档**，不是确定性控制实现。写权限、GPU 互斥、预算上限、审批检查必须由 runtime / scheduler / OS lock / hooks / CI 实际实现并验证。
- 文档通过审阅不等于硬件或性能已验证。
- 本包含内部工作流背景，保持私有，不发布到公共仓库。

方法论来源：[The AI-Native SDLC playbook](https://claude.com/blog/the-ai-native-sdlc-playbook)（作为方法参考，不证明本环境已具备文中的 hooks / CI / 权限机制）。
