# 建议合并进 AGENTS.md 的片段 — 未安装

> **本文件名不是 `AGENTS.md`，不会被自动加载，也不构成生效规则。** 仅在人工审阅后合并。
> Skill 与 prompt 只是行为指导；权限、调度锁、hooks、CI 才是确定性强制手段。

合并时保持简短——长规则放进 skill 与 references，这里只留永远成立的不变量。

---

## Kernel development invariants

- 本知识仓库为内部专用。不发布其内容、capture、二进制或衍生机密材料；不添加公共 remote。代码试验场 URL 不是发布授权。
- 明确要求多角色 kernel 开发时，使用 kernel-team orchestration skill。**讨论、评审或设计 prompt 不构成启动团队或执行 GPU 工作的授权。**
- 只有被指派的实现角色及其委派的 writer 可以修改 kernel 源码；每个实验 worktree 同时只有一个写入者。
- 不得为让候选通过而削弱已批准的参考实现、容差或验收检查。实现不得认证自己。
- 每个性能主张必须标明其代码、二进制、workload、环境、测量协议与支撑证据。
- 分析 profiling 指标前先做 capture 可观测性检查。缺失数据与不可计算指标必须显式保留，不得当作零。
- **worktree 隔离不等于 GPU 或机器状态隔离。** 同卡可比测量串行；未知的空闲状态不是空闲。
- 不终止他人作业，不修改时钟/电压/寄存器/VMP，不安装或重启，不在未获授权时 push。skill 中存在某命令不等于该操作已获批准。
- 复用 wrapper 前检查其副作用（自动清理、安装、寄存器写入、持久时钟变更）；超出批准范围的不得调用。
- Prototype 验收、aiter 迁移、对外发布是三个**分别**授权的边界；批准绑定到精确 revision。
- 大型原始证据留在私有存储，登记哈希、位置、保留策略与备份负责人，不进 wiki 或 Git。

---

程序细节见 orchestration skill 与 [团队契约](references/team-contracts.md)。

**注意**：这些规则也需要出现在**实际任务 workspace** 的入口处。只放在知识库根目录，无法保证从 gcnasm worktree 启动的 agent 会读到它。
