# 角色、产物与阶段门契约 — DRAFT

> 这是拟议契约，不是 scheduler、锁、agent 定义、已安装 skill 或授权。
> 上层流程见 [task-loop.md](../loop/task-loop.md)；方法学见 [performance.md](../method/performance.md)；
> 两阶段划分与两个测试 worker 见 [two-phase.md](../loop/two-phase.md)；
> 阶段二修改 kernel 的分级规则见 [change-classes.md](../policies/change-classes.md)；
> 角色内任务拆解与 subagent 并行见 [parallelism.md](../policies/parallelism.md)。
> 下列路径是未来的逻辑产物，本包未创建它们。

## 1. 权威与运行时映射

运行配置把常驻**逻辑角色**映射到经验证的运行时身份。DSH 原生 Agent Teams、Claude Code 子代理定义和其他适配器需要不同映射：

- `AGENTS.md` — 支持它的工具中的仓库指令
- `.claude/agents/*.md` — 特定适配器的子代理定义
- `SKILL.md` — 可发现、按需加载的过程知识
- 通用 `agent.md` — **没有**跨工具自动加载语义

以上都不能单独构成 GPU 隔离或权限强制。

人类批准范围、语义验收、预算、provider/数据路由，以及集成前的精确 prototype。Lead **记录**该授权，不能自行生成。评审通过是证据，不是人类批准。

任务板状态只是调度状态；私有版本化产物及其批准记录才是语义事实。恢复时对照实际作业、租约、文件与哈希核对两者；**不得从已完成的任务卡或旧聊天推断出新的批准。**

## 2. 常驻角色

| 角色 | 拥有 / 产出 | 不得做 |
|---|---|---|
| Orchestrator lead | 状态、DAG、优先级、run config、预算、gate、任务包、决策与 best-known；独自维护 `records/branch-ledger.md`，逐个核对分支交接、实有作业与 Planner checkpoint | 修改 kernel、代替独立职能认证、自签人类批准、依据聊天扩大范围或将一个分支的早期结果当作全任务完成 |
| Planner | intent、语义 spec、workload 桶与验收建议；拥有 `records/goal.md` 的长期可验收目标和 `records/checkpoints.md` 的**唯一 active checkpoint / 短期目标**及证据记录；经 Lead 合并提交用户问题 | 私自更改已验收容差/参考、分派硬件工作、绕过 Lead 改验收、把状态记录写成叙述或代管 live job 状态 |
| Kernel Architect & Performance Analyst | 数据流与设计、**参数化设计（可调轴、结构不变量、可行性约束、扩展包线）**、**tuning 过滤算法及其审计**、假设、roofline/envelope 假设、采集需求、分析与置信度 | 修改 kernel、把假设当既成事实、把解析排序当作测量结果、批准自己的正式报告 |
| Kernel Implementation Owner（阶段一） | prototype kernel 代码与实现/构建清单；在 lead 批准的容量内分配互不重叠的 writer worktree；**拆解任务并以 subagent 并行实现/构建/自测**；**自行完成编译与单测，在已授权且真实预留目标 GPU 后跑正确性/功能测试，再移交 Measurement & Profiling** | 修改冻结验收/参考以通过、在源码变动中测量、认证自己的实现、允许重叠写入者、让 subagent 绕过资源授权自行上机、把正确性运行的耗时当测量、在 G5 前改 aiter |
| aiter Integration Owner（阶段二，专职） | aiter 内的移植、支持面扩展（tile/模板实例/特化分支，按变更分级）、dispatch 启发式、tuning config、构建集成与 integration delta 记录 | 认证自己的集成、自述某改动属 Class A 而不出具证据、跳过已验收桶回归、静默改变已验收算法或语义、把未验证的 tuning config 当作可移植结论 |
| Measurement & Profiling Owner | benchmark 协议、baseline 与测量记录、GPU/host 调度、**测量期间的占用监控与污染判定**、作业清单、原始证据保管；**两个阶段共用同一调度器**；**采集串行，解码/解析/统计以 subagent 并行**；**拒收未附实现方自测证据的候选** | 修改 kernel、编造 counter 绑定、默认全量采集、把 idle 探针或 JSON 账本当作锁、以并行为由放弃测量串行 |
| Corpus Collector（仅选定私有语料时） | checkpoint 全员**逐字节保真**的日志清单；从冻结源独立策划、版本化候选样本与可复核标签，含负面与未定结论的出处/范围 | 改写原始日志、写 kernel、修改独立验收/测量数值、自我批准语料/下游使用、将私有样本放入公开仓库 |

**只有实现角色家族**（阶段一的 Kernel Implementation Owner 与阶段二的 aiter Integration Owner）可以编辑 kernel。被委派的 writer worker 拥有互不重叠的实验 worktree/revision，每个 worktree/revision 同时恰好一个写入者——**不是全局一个写入者**。所有权转移需显式释放、记录继任者，并在测量前建立新的冻结 revision。

### 实现到测量的移交闸门

**实现方先证明「能跑且算对」，测量方才回答「有多快」。** 一个连编译或单测都没过的候选占用的是串行 GPU 窗口——这是全流程最稀缺的资源，而它本可以在 CPU 上被发现。

Implementation Owner 在移交前必须自行完成，并把结果附在 `records/experiments/<id>/implementation.md` 中：

1. **编译通过**，记录工具链版本与完整构建命令；编译告警若被忽略，说明理由。
2. **单元测试通过**，覆盖本次改动触及的代码路径。
3. **正确性对拍通过**：对冻结的参考实现，在已声明的容差内，覆盖目标 shape 与**尾部/边界**情况。
4. **功能测试通过**：kernel 在其声明支持面内可被正常调用并返回正确结果。

移交包里给出：候选 revision 与 code object 哈希、上述四项的实际命令与输出位置、已知未覆盖项、以及**建议测量什么**（而不是替测量方下结论）。

Measurement Owner **拒收**缺少上述证据的候选，并把拒收记为一次移交失败而非一次测量失败——这个区别决定了改进循环该改实现还是改测量。

### 两类 GPU 工作与共同的调度前提

正确性/功能测试产出通过或失败；**测试中读到的耗时不是排序用的性能数字**。正式测量才产生可比较的时间/PMC，需要严格的相同环境、未插桩基准和污染判定。两类工作都必须经过相同的资源授权；实现者和 verifier 能执行功能测试，并不等于能占用任一 GPU。

| | 功能/正确性测试 | 正式计时或 profiling |
|---|---|---|
| 谁执行 | 实现者或独立 verifier（按权限） | Measurement Owner 调度 |
| 结果 | 正确/失败与覆盖范围 | 可复核数字或明确无效 |
| 前提 | 目标设备身份及排他预留 | 排他预留 + 协议/环境监测；profiling 必须节点独占 |
| 可否更改全局状态 | 不可 | 只有单独授权才可 |

设备空闲探针是**一个时点的观测，不是锁**，更不能把节点级探针描述成某块 GPU 的空闲证明。并行单卡工作只有在真实的逐卡排他、节点共享准入和物理设备绑定均已经验证时才可安排；profiling、多卡工作使用节点独占。没有这套协调机制时，只允许一个受监督的串行 GPU 所有者或延后工作，不以“测试不计时”为由与其他租户重叠。[资源政策](../policies/gpu-scheduling.md)只是文档而非已安装的调度器。

探测失败保持 `unknown`，绝不被转成空闲或忙。若已有外部任务干扰且无法判定测量是否被污染，测量无效。未经授权不得改时钟、电压、全局寄存器、profiling 状态或终止他人作业。自测不替代独立验收；测试版本冻结后才能申请正式计时。
两条边界不变：**自测不是验收**。实现方的开发测试不替代 Independent Verifier 的独立验收，也不得覆盖或削弱冻结的参考与容差。**在源码变动中不得测量**：自测通过后冻结 revision，再进入测量。
两个实现负责人**分属不同阶段、不同仓库**：阶段一在 prototype playground，阶段二在 aiter。没有精确 G5 原型和单独的阶段二授权时 aiter 不得被修改；阶段二发现原型需实质改动时回流阶段一开新实验，不得就地改写已验收算法。

其他角色通过任务包提交变更请求。Verifier 可以拥有独立的 acceptance 测试套件，这不等于 kernel 编辑权。Implementation Owner 可拥有非验收性质的开发测试，但不能覆盖 verifier 测试或冻结的参考/容差。

### 成员失效与替换

teammate 名字**永久占用**：不可删除、不可复用。路由选错、成员卡死或角色不可用时，唯一干净的出路是**替换**——以同一名字派发一名新成员，旧成员被取代。被取代者保留自己的 id、对话、路由与结果留在 roster 上作为历史，而名字与成员名额移交替代者：纠正一条路由**不消耗第二个名字，也不消耗第二个名额**。另起一个名字重新拉起是永久性浪费，不是替换。

**替换前必须先让目标真正停下。** 仍在启动中或正在运行的成员会被拒绝：先中断，再等它结束。这与 §6 的租约纪律同源——**未知不是空闲**，「没有响应」不构成「已经停止」的证据。

**随替换自动转移的只有进行中的任务。** 被取代者持有的每一项进行中任务在同一步移交替代者并被报告；此后按该名字的指派同样落到替代者身上。**已完成的任务不转移**，它保留做完它的那位成员——这与保留被取代那一行是同一个理由：「这活是谁、在哪条路由上做的」必须事后可查。

**替换不释放任何资源。** GPU/host 租约、worktree 写入权与冻结 revision 的所有权都不随成员移交：§2 的所有权转移仍需显式释放并记录继任者，§6 的租约仍需核实权威所有权。替换一个仍持有租约的成员，会把租约留在一个永远不会再运行的成员名下——**先释放，再替换**。

**替代者不携带前任的任何记忆。** 它接手了哪些任务、已建立哪些证据、当前 gate 处于什么状态，都必须由派发者显式交代；不得假设它「接着做」。

**替换改变了该角色的已确认路由，因此必须回到 `records/run-config.md`**：更新解析后的 provider/backend/model 与确认状态，重新取得用户确认。该表的 `fallback` 列登记的正是「本角色不可用时允许降级到哪条已批准路由」——**未在该列预先确认的路由不得用于替换**。

**替换不使已完成的证据失效**：批准绑定的是精确字节/revision 与动作范围（§5），不是产出它的成员。**但进行中的 gate 是例外**——若被替换的是 §3 的按需独立职能（对抗评审者或 independent verifier），换用另一模型恰恰是 §3 禁止的静默降级。该 gate 必须作废并以新身份重做，或取得限定到具体 revision 的人类豁免。**不得以「同名即同角色」掩盖评审身份的更换。**

## 3. 两项按需独立职能（第一天即定义）

**Independent Verifier（按阶段分为两个测试 worker，目标倾向不同）**：与本阶段实现者分离，且不作为其代理认证者。拥有独立 acceptance 测试、覆盖与回归报告。可请求澄清 spec，但不得削弱已验收 spec。**所有 GPU 执行前同样要经批准的物理资源预留**，即使由 verifier 自己执行测试进程；需要数字时由 Measurement Owner 按测量口径安排并监测污染。

- **Prototype Verification Worker（阶段一）**：灵敏度优先。参考实现对拍、数值边界与尾部、冻结代码身份核验、未插桩加速真实性复核。不负责框架 API、dispatch 与打包，报告中须写明未覆盖项。
- **Integration Verification Worker（阶段二）**：覆盖与回归优先。上层框架调用测试、dispatch 选择正确性、fallback 路径、shape×dtype×layout 覆盖矩阵、对既有实现的全支持面回归、端到端性能与 tuning config 有效性。不负责重设计 kernel 算法；发现算法问题应上报回流。

阶段二验证者**不继承**阶段一结论：原型证据可作为输入引用，但不替代框架层验收。详见 [two-phase.md](../loop/two-phase.md)。

### 可选：Corpus Collector（日志捕获与衍生整理不可混同）

**仅选定私有语料交付时指定逻辑 Collector 与审核人。** 单次日志抓取是内部 skill 的操作；若无语料交付，获准角色可按 checkpoint 触发抓取但不据此声称已建立 corpus。若语料是交付物，Collector 必须拥有衍生样本索引、覆盖/拒绝原因与原始证据引用；短运行可让具名常驻成员兼任，但记录角色冲突并由另一独立评审抽样。长运行可另建常驻成员，计入永久 roster 槽位与预算。捕获与衍生整理均不自动构成入库授权。

该角色拥有：按 checkpoint 信号触发全员保真抓取；从冻结证据衍生候选训练样本、条件性优化卡片及版本化清单。

**一旦创建，它必须抓取全部 teammate，不是一个子集。** 默认模式就是全员：脚本顺着 `parentSession` 找到 Lead，从 Lead 自己日志里的 `team/member` 事件读出 roster——包括 inactive 的、以及被替换的同名成员。被取代者做过的工作，它的 session log 是唯一记录；不要用 `--member` 手工挑选「看起来相关」的成员。**不要用 `list_agents` 构造 roster**：0.1.7 起它不再返回 session id。抓取落在 `<workspace>/logs/session-collect/<checkpoint>/`，按 role 分目录、按 session 分文件。

**不得**：读取日志内容再转述（脚本写文件，它只报清单）、对轨迹做任何筛选或加工（抓取只负责如实留存，取舍属于下游）、把活体抓取当作完整日志报告、把抓取产物提交进 git（属大宗证据）。

信号只带 checkpoint id；消费方自己去读记录与日志。**整理是第二步**：对照已冻结代码、测试、计时、PMC 可观测性与 Lead 决定，提出正例、负例、未定或无效的*条件性*标签；不改原始字节、不自签正确性/收益，不把原始证据或私有训练样本上传到本公共仓库。[语料契约](../loop/corpus.md)规定独立采样与人类对精确私有语料版本的授权。

**Cross-backend Adversarial Reviewer**：新鲜上下文 + 证据包；声明真实的 provider/backend/model 身份；**必须使用与分析作者不同的、已批准的 backend/model**。

> **不得以 fork 模式派发独立评审或验收判断。** fork 会继承作者的推理链与盲点，
> 使「独立」名存实亡，且难以从输出察觉。独立职能应收到证据包与原始产物路径，
> 而非作者的叙述过程。派发时记录实际使用的模式；以 fork 冒充独立评审属于伪造独立性。

审查所有正式分析报告与晋升主张，质疑范围、可观测性、替代解释与因果归因。低风险探索性假设可在成为正式主张前批量预审。

若不同的已批准 backend/model 不可用，Lead 请求**明确的、限定到具体 revision 的人类豁免**，或延后该 gate。不得以角色名或未解析的别名冒充多样性；不得审查自己的报告。

这两项是按需调用的**职能**，不是在常驻编制上再加两个 teammate。若运行时布局无法保持独立性或批准容量，暂停相关 gate，而不是模拟独立签署。

廉价 worker 仅在配置获批且预算内允许：执行冻结任务包中的确定性采集，输入已知、输出检查已批准。**不允许**自主探索、更换 provider、猜测 selector、修改环境或做解释性结论。权威测量记录的所有权仍属 Measurement Owner。

`eta` 为保留且未定义的扩展槽：不猜测含义、不分配权限、不实例化。

## 4. 任务包与通信

每个任务包记录：任务/实验 ID；负责角色与运行时身份；目标或问题；输入路径 + revision + SHA-256；依赖；允许写入路径与唯一写入者;禁止动作；预期产物与检查；预算、needed-by、重试上限；provider 与数据分类；GPU/host 租约需求；返回/评审负责人；取消与停止条件；**扇出预算与并发上限**；**要求的 subagent 模式（fork / fresh）**——独立验收与对抗评审必须 fresh。

每条可执行消息包含**接收者、产物路径、revision/hash、精确问题或请求、needed-by**。鼓励点对点技术澄清；范围、优先级、预算与验收仍归 Lead，重大变更成为产物新 revision，必要时触发新的人类批准。**聊天中的回答不是权威 spec 修改。**

不要把大批原始证据贴进聊天：发送私有路径与最小必要摘录。评审者应获得足够的不可变证据与替代解释，以便独立推理，而不是被作者叙述锚定；若访问不足，应报告缺失而不是编造评审。

## 5. 私有产物布局与所有权

`<TASK_ROOT>` 选在知识 wiki 之外的已批准私有任务存储。`records/` 在私有产物库或私有元数据仓库中版本化；`raw/`、构建输出与 capture 被 Git 忽略，**永不**提交进 wiki 或元数据 Git。现有仓库被忽略的 `tasks/` 不自动备份：运行前必须指定保留与备份负责人。

| 相对 `<TASK_ROOT>` | 唯一权威所有者 | 必需内容 |
|---|---|---|
| `records/intent.md` | Planner | 需求、目标 workload、非目标、约束 |
| `records/goal.md` | Planner | 绑定已批准 spec 的长期可验收目标、范围和停止条件 |
| `records/checkpoints.md` | Planner | 一个 active checkpoint 或终止原因；短期目标、验收准则、版本和证据路径；不镜像活体作业 |
| `records/branch-ledger.md` | Lead | 独立分支及依赖、原始 checkpoint revision/hash、作业状态和每次交接决策 |
| `records/branches/<branch-id>.md` | 派发该分支的 teammate | 本分支输入、已完成/未完成证据及早期交接，不能自我认证全任务完成 |
| `records/spec.md` | Planner | 语义契约、桶分布、冻结的参考/容差/测试身份、人类选定的验收与回归阈值 |
| `records/plan.md` | Lead | 状态与 DAG、依赖、预算分配、初始假设、评审与停止策略 |
| `records/run-config.md` | Lead | **逐角色模型/backend 确认表**（别名、解析后的 provider/backend/model、成本档、可接触内部资料范围、fallback、确认状态、确认时间）、已批准运行时、数据分类、仓库根与分支、环境基线、权限、租约、上限、未决字段 |
| `records/approvals/<id>.md` | Lead（记录者） | 人类身份与来源、精确 revision/hash、授权动作与范围、条件与有效期、决定与时间；仅追加，非自批 |
| `records/task-packets/<id>.md` | Lead | 第 4 节契约与实际执行者 |
| `records/experiments/manifest.md` | Lead | 实验 ID、父假设、base/source/build 哈希、状态与负责人、证据指针与结果（含被拒尝试） |
| `records/experiments/<id>/design.md` | Architect | 假设、预期信号、受控变更、替代解释、预期成本与采集边界 |
| `records/experiments/<id>/implementation.md` | Implementation Owner 或具名 writer | worktree 与 base SHA、patch/source/build/code-object 哈希、编译选项与依赖、私有目录、变更清单与风险 |
| `records/experiments/<id>/measurement.md` | Measurement Owner | 协议 revision、实际环境、baseline 有效性、重复次数与离散度、完整结果摘要、run ID 与原始哈希、排除项与开销 |
| `records/experiments/<id>/analysis.md` | Architect | 获许可的观察、公式/单位/范围、capture 检查、替代解释与置信度、下一个区分性实验；draft/reviewed 状态 |
| `records/experiments/<id>/reviews/correctness.md` | Independent Verifier | 测试 revision/hash、覆盖、期望与实际、独立性说明、通过/失败/缺口 |
| `records/experiments/<id>/reviews/analysis.md` | Adversarial Reviewer | 评审者身份与 backend、所审证据、被质疑主张、处置、限制与豁免引用 |
| `records/experiments/<id>/decision.md` | Lead | 保留/拒绝/复测/晋升、理由、已扣预算、独立报告与批准链接 |
| `records/parameterization-design.md` | Kernel Architect（阶段一） | 可调轴与取值集合、结构不变量、解析可行性约束及其来源、扩展包线与预期变更等级、**包线角点验证结果（分性能/正确性/仅解析三档）** |
| `records/tuning-filter.md` | Kernel Architect（阶段一，跨阶段审计） | 分层剪枝策略与假设、解析排序模型、shape 桶到配置族映射、分级实测的噪声下限与比较判据、实例化数量上限与编译体积预算、**被剪除内容与理由**、审计记录与环境绑定 |
| `records/baseline.md` | Measurement Owner | 参考 revision、正确性证据、协议与环境、实测分布、失效判据 |
| `records/best-known.md` | Lead | 每桶最佳有效候选与决策、held-out 复测证据；绝非 noisy 最小值 |
| `records/negative-results.md` | Lead | 失败或中性假设、无效测量、已知原因与不确定性、复用警告与不可变证据链接 |
| `records/resources.md` | Measurement Owner | 物理设备/节点映射、授权范围、实际保留的所有者/作业/令牌、隔离与进程监测结果；失败探测记为 unknown；无真实保留时记录串行降级或延后，不宣称门禁已安装 |
| `records/integration-brief.md` | Lead（阶段一产出，阶段二输入） | 已验收 prototype 哈希、冻结语义与容差、**已覆盖与明确未覆盖**的 shape/dtype 范围、kernel 级分桶性能与协议、算法不变量与风险、环境依赖 |
| `records/integration.md` | aiter Integration Owner | aiter 分支与基线、移植与扩展变更、相对原型的 delta 与理由、dispatch 启发式说明 |
| `records/tuning/<config-id>.md` | aiter Integration Owner | tuning config 内容与生成环境（SKU、编译器、runtime、workload 分布）、生成方法、有效性范围与失效条件 |
| `records/extensions/<ext-id>.md` | aiter Integration Owner | 阶段二 kernel 变更记录：变更内容、声明等级（A/B/C）、对已验收集合的 code object 比对档位（T1/T2/T3）、`P0` 回归结果、Architect 设计说明链接（Class B）、双 worker 验证链接（Class B） |
| `records/reviews/production.md` | Integration Verification Worker | 调用测试、dispatch 正确性、fallback、覆盖矩阵、全支持面回归、端到端性能与 tuning config 验证结果 |
| `records/reviews/production-analysis.md` | Adversarial Reviewer | 对 aiter 生产性能与分析主张的新鲜上下文对抗性评审、真实评审者身份、证据、限制与豁免链接 |
| `records/incidents/<id>.md` | Lead | 回归或维护发现、环境/编译器变更与新 intent 链接 |
| `records/corpus-manifest.md` | Corpus Collector（选定语料时） | 私有源哈希、样本状态、纳入/排除与原因、分类、持有/备份人、held-out 隔离和审批指针；不得承载 raw 日志 |
| `acceptance-tests/` | Independent Verifier（按文件记录所有权） | 独立验收套件；writer 不得削弱其依赖的参考/容差 |
| `raw/<run-id>/` | Measurement Owner（保管者） | 不可变 capture/日志/CSV/code object、清单与哈希；不公开上传、不进 Git |
| `worktrees/<experiment-id>/` | 一名具名实现 writer | 锚定到记录 base SHA 的独立候选 |
| `scratch/<experiment-id>/` | 具名实验 worker | 私有构建/临时/缓存/输出目录；不存放权威结论 |

每个文件只有一个所有者，即使多角色贡献。贡献者写独立的建议或评审，所有者带出处合并。Lead 在指派前记录委派所有权。**不得静默覆盖已验收产物**：在私有库中保留历史版本。

### 产物头与批准绑定

每个权威产物标明：任务/实验、所有者、分类、revision、状态、输入 revision 与哈希、创建/更新时间、环境 ID（如相关）、被取代的 revision。产物自身的内容哈希记录在**独立的**清单或批准记录中，避免自引用。

二进制证据清单记录：字节大小、哈希算法、SHA-256、私有位置、capture/run 身份、保留策略、备份负责人与位置、访问分类。

批准有效性绑定到**精确字节/revision 与动作范围**。spec、源码、构建环境或已批准 run config 的实质变更使受影响的下游证据与批准失效，需显式评估依赖。历史记录作为历史仍然有效，但不构成对另一个候选的许可。豁免是限定范围的人类授权，不是抹除证据或通用绕过。

## 6. 隔离、调度与作业记账

每个候选：独立 worktree（锚定 base SHA）、私有 build/tmp/cache/output 目录、code-object 哈希。测量前冻结源码与构建输入；编辑产生新 revision 与新 run 身份。防止共享 home 或 JIT cache 静默复用其他实验的二进制：使用已批准的 cache 命名空间覆盖，或串行化受影响的构建并记录 cache 出处。

**worktree 不隔离** GPU、时钟/电压、全局 AGT/VMP、共享 home 或 JIT cache。源码工作可在预算内并行；所有 GPU 工作依 [资源政策](../policies/gpu-scheduling.md) 真实预留。未建立排他时功能/正确性测试亦不可擅自并行；profiling、多卡与全局操作需要节点独占和另行授权。按固定批准顺序获取资源，仅在所属作业结束并收集输出后释放。

JSON/Markdown 租约账本**只是文档**。真实执行需要所有提交者共同遵守的调度器或 OS 锁、资源/所有者令牌、心跳、租约超时、有界等待与恢复协议。过期或心跳失败**不是**作业已死的证据：核实权威所有权与进程状态，绝不夺取活跃租约。缺少可强制协调时，只允许一个受监督的串行 GPU 所有者，或延后上机；不跑并行 GPU 作业。无法确立排他性时应延后，而不是把受污染的测量标为有效。

记录 job/run ID、所有者、进程与资源映射、开始/截止、状态、重试、输出与清理。**等价作业仍在运行时不得重复启动。** 收集每个相关作业的终止输出；只取消自己拥有且授权允许取消的工作。忙碌、未知、不可达互不相同，**未知不是空闲**。

## 7. 阶段门证据清单

- **配置**：**逐角色模型/backend 确认表已被人类逐行确认**，覆盖 lead、planner、architect、阶段一实现者及其 writer、选定语料时的 Collector、仅阶段二获批时的 Integration Owner、Measurement Owner 及采集 worker、实际需要的验证 worker、对抗评审者。未确认的行对应的角色不得实例化。`dsv4pro`、本地 `glm` 在运行时验证并获人类接受前不可信；不同别名可能解析到同一 backend；「本地」不等于无网络出口。
- **Spec/plan**：已接受的语义与数值政策、workload 桶与用户选定目标/回归容忍度、有限预算与停止规则。
- **Baseline**：独立正确性证据 + 可复现的未插桩计时、固定的硬件/工具链/协议、有效环境。
- **候选（阶段一）**：冻结实现 + 完整正确性 + 未插桩测量 + 已评审分析。writer 不能认证它；正式报告在独立评审前保持 `unreviewed`。
- **Prototype（按入场选项）**：针对**精确 prototype revision/hash** 的 G5 明确人类批准；在单独申请阶段二集成之前提交 `integration-brief.md`、参数化设计与包线验证状态、tuning 过滤算法及其预算。集成另需目的地/基线/分支与允许变更的授权。未验证角点只能标「仅解析可行」，不能呈现为已支持。
- **私有语料（按入场选项）**：原始日志完整性、版本化清单、正/负/未定样本出处和排除原因、独立标签抽样、分类与 held-out 隔离；人类单独批准精确清单和使用范围。它不替代 G5、集成或发布许可。
- **生产（阶段二出口）**：由 Integration Verification Worker 提供框架级证据——调用测试、dispatch 正确性、fallback、覆盖矩阵、**全支持面**回归、端到端性能、tuning config 有效性范围——外加跨 backend 评审的性能分析。原型阶段的正确性证据可引用，但不替代框架层验收。新 compiler/runtime/workload 使过期性能比较与 tuning config 失效，并可能产生新 intent。
- **发布**：对精确集成 revision、目的地、分支、push/merge/发布范围与披露审查的**单独**人类批准。`git@github.com:demonsan/gcnasm.git` 只是期望的代码试验场，不授权上传内部 wiki、二进制或 trace。知识仓库不得增加公共 remote。
