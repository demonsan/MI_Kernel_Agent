# 两阶段工作流与两个独立测试 Worker — DRAFT

> 供 [task-loop.md](./task-loop.md) 按需加载。
> 角色权限与产物所有权见 [contracts.md](../roles/contracts.md)；测量方法见 [performance.md](../method/performance.md)。

## 1. 为什么要拆成两个阶段

阶段一可单独交付经批准的原型、独立验收的私有语料，或两者；阶段二仅在另行授权**精确的 G5 原型与集成目的地**后启动。语料入库既不等同原型加速成功，也不产生 aiter 编辑权。[语料契约](./corpus.md)另列日志保真与独立入库。

原型阶段与集成阶段解决的**不是同一个问题**，失败代价也不同：

| | 阶段一：Kernel 优化与原型 | 阶段二：Kernel 扩展与 aiter 集成 |
|---|---|---|
| 核心问题 | 这个 kernel 本身算得对不对、够不够快 | 放进框架后，**整个支持面**是否仍然正确、且不回退 |
| 代码位置 | prototype playground（如 gcnasm） | aiter 生产仓库 |
| 性能视角 | kernel 级、未插桩、单点最优 | 端到端、调用开销在内、跨形状稳定 |
| 比较基准 | 参考实现 + microbenchmark + roofline | 框架现有实现 + 现网基线 |
| 失败代价 | 浪费优化预算 | **破坏生产** |
| 典型缺陷 | 数值错误、虚假加速、尾部越界 | dispatch 选错、fallback 失效、其他 shape 回退、tuning config 不可移植 |

因此两个阶段各自配备**独立的实现负责人**与**独立的测试 worker**，测试倾向刻意不同。

## 2. 阶段一：Kernel 优化与原型

**实现负责人**：Kernel Implementation Owner（及其 writer workers，每个实验 worktree 一个写入者）。

**关键设计交付物**：阶段一不只产出一个「跑得快的 kernel」，还必须产出**参数化设计**——
可支持的 tile 范围、哪些流水行为由模板参数调节、哪些是结构不变量、
以及 tuning 搜索空间的剪枝算法。目的是让阶段二的扩展工作**天生落在 Class A**。
规范见 [parameterization.md](../method/parameterization.md)。

**测试 worker：Prototype Verification Worker**

- **目标倾向：灵敏度优先。** 宁可多报可疑点，也不放过数值错误与虚假加速。
- 负责：
  - 与冻结参考实现对拍，覆盖边界、尾部、非对齐、masked、in-place/aliasing、NaN/Inf 等
  - 确认被测的是**冻结的代码与二进制**，不是改动中的工作副本
  - 检查 writer 是否通过放宽容差、缩小测试范围或修改参考来「通过」
  - 用未插桩 benchmark 复核加速是否真实（离散度、held-out 复跑、同环境 baseline）
- **不负责**：框架 API、dispatch 逻辑、构建系统集成、其他 kernel 的回归。这些不属于本阶段，报告中应明确写「未覆盖」。

**阶段一出口（按入场选项分别验收）**：原型经 G5 人类批准**精确 revision/hash**；私有语料由独立审核抽样、人类对**精确清单版本及允许使用范围**单独批准。仅选定语料的运行无需 G5；两者都选时分别验收。未取得单独的阶段二目的地/范围授权，不得修改 aiter。

## 3. 阶段二：Kernel 扩展与 aiter 集成

**实现负责人：aiter Integration Owner（专职 worker，与阶段一实现者分离）**

理由：所需技能与关注点不同——移植与扩展、框架约定、dispatch 启发式、构建与打包、向后兼容。让原型作者直接进生产，容易把「在我的 microbenchmark 上最快」的偏好带进框架决策。

职责：

- 将已验收原型移植进 aiter 的目录结构、构建系统与 API 约定
- **扩展支持面**：更多 shape / dtype / layout / 对齐情况，以及必要的 fallback 路径
- 实现或接入 **dispatch 启发式**（何时选这个 kernel，何时退回既有实现）
- 执行 **perftune**：跑 autotune 扫描，生成并固化 tuning config
- 保留已验收原型的核心算法；**偏离原型必须记录 delta 与理由**

约束：

- 属于实现角色家族，可编辑 kernel；但**不能认证自己的集成**
- 为扩展 shape 支持而修改 kernel（增加 tile、模板参数、特化分支）属于预期内的工作，
  但必须按 [change-classes.md](../policies/change-classes.md) 分级处理
- 发现原型本身需要实质性改动（Class C）时，不得静默修改：回到阶段一开新实验，或请求对新 revision 的 G5 批准

**测试 worker：Integration Verification Worker**

- **目标倾向：覆盖与回归优先。** 关注「在整个支持面上是否安全」，而不是单点是否最快。
- 负责：
  - **调用测试**：从上层框架真实调用路径进入，而不是直接调 kernel
  - **Dispatch 正确性**：在应当选中时选中，在不应当选中时**不**选中；边界条件不落进未定义分支
  - **Fallback 路径**：不支持的 shape/dtype 能正确退回且结果正确
  - **覆盖矩阵**：shape × dtype × layout × 对齐，含框架已声明支持但原型未覆盖的组合
  - **回归**：与框架现有实现逐桶比较，确认没有任何桶出现未批准的性能或精度回退
  - **端到端性能**：包含 launch、dispatch 判定、host 侧开销在内的测量
  - **Tuning config 有效性**：config 与其生成环境绑定，换 SKU / 编译器 / runtime 后是否仍然有效
- **不负责**：重新设计 kernel 算法。发现算法级问题应作为发现上报，回流阶段一。

**阶段二出口**：G6 独立生产评审 → G7 单独的发布/合并授权。

## 4. 两个测试 worker 的对照

| | Prototype Verification Worker | Integration Verification Worker |
|---|---|---|
| 提问 | 这个 kernel 对吗、快吗 | 它在框架里安全吗、有没有拖累别人 |
| 基准 | 冻结参考实现、microbenchmark | 框架现有实现、现网基线 |
| 计时范围 | kernel/device time，未插桩 | 端到端，含调用与 dispatch 开销 |
| 覆盖重点 | 数值边界与尾部 | 支持面矩阵与 fallback |
| 偏好 | 灵敏度（宁可误报） | 覆盖与回归（宁可多测） |
| 明确不管 | 框架集成、dispatch、打包 | kernel 算法重设计 |
| 失败含义 | 候选不可晋级 | 集成不可发布 |

两者都必须独立于**各自阶段**的实现负责人。阶段二的验证者不继承阶段一的结论：原型正确性证据可作为输入引用，但**不替代**框架层验收。

**例外：灰色地带需要两者同时介入。** 当阶段二为扩展 shape 而新增结构性分支（Class B）时，
该代码同时具有「新算法代码」与「框架扩展」两重属性：由 Prototype Verification Worker
负责新分支的数值正确性，Integration Verification Worker 负责覆盖矩阵与全支持面回归。
分级规则见 [change-classes.md](../policies/change-classes.md)。

## 5. 阶段交接产物

G5 批准时，阶段一向阶段二交付 **integration brief**，至少包含：

- 已验收 prototype 的精确 revision / build / code-object 哈希
- 冻结的语义契约与数值容差
- 已验证覆盖的 shape/dtype 范围，以及**明确未覆盖**的范围
- kernel 级性能结果（分桶、含离散度）与测量协议
- 算法关键不变量、对齐/尾部假设、已知风险
- roofline / envelope 假设与剩余差距
- 已知的环境依赖（编译器、runtime、时钟条件）
- **参数化设计与扩展包线**：可调轴及取值范围、结构不变量、解析可行性约束、
  预期变更等级、以及明确不预期改动的部分
- **包线验证状态**，分三档标注：已验证性能的范围 / 已验证正确性的范围 / 仅解析可行的范围
- **tuning 过滤算法**及其假设、实例化数量上限与编译体积预算

阶段二不得假设 brief 之外的任何保证。**brief 里写「未覆盖」的组合，就是阶段二必须自己建立证据的地方。**

## 6. 阶段二特有的陷阱

- **Tuning config 不可移植。** autotune 结果绑定到具体 SKU、编译器、runtime 与 workload 分布。必须记录生成环境，并在环境变化时重新验证或失效。
- **搜索空间爆炸。** 模板轴一多，笛卡尔积立刻失控。必须应用阶段一设计的过滤算法，并同时受编译时间、二进制体积与 tuning GPU 时间三重预算约束。
- **过滤算法可能剪错。** 它是关于最优解位置的假设。实测最优落在预测区域之外时，回流 Architect 修订，不得就地放宽。
- **Dispatch 启发式是新代码。** 它本身需要正确性测试，而不只是性能测试。选择逻辑的边界条件是常见缺陷来源。
- **局部最优拖累全局。** 新 kernel 在目标桶更快，但抢占了其他桶原本更优的路径，导致整体回退。必须做**全支持面**回归，而不只测目标桶。
- **端到端 ≠ kernel 时间。** 阶段一的加速可能被 launch 开销、dispatch 判定、host 同步吃掉。以端到端口径复核。
- **框架既有基线也会漂移。** 与 aiter 现有实现比较时，基线必须与被测同环境、同 revision。

## 7. 阶段回流

阶段二发现以下情况时（即 Class C），回流阶段一，并**开新实验**而不是就地改：

- 需要改变 kernel 核心算法、数据流、累加顺序或同步结构
- 需要放宽已冻结的语义或数值容差
- 覆盖面扩展要求的改动超出预声明的扩展包线
- 改动实测影响了已验收桶的数值输出或性能（无论作者意图）

共享路径上的**小缺陷修复**走快速通道：重新验证全部已验收桶 + 对 G5 批准追加修订记录，
不需要完整的新优化循环。判据与快速通道细则见 [change-classes.md](../policies/change-classes.md)。

回流不是失败，是有价值的信息。记录为 incident 或新 intent，并说明它使哪些既有证据失效。

## 8. 共享约束

无论哪个阶段：

- 同一 GPU 上的测量由 Measurement & Profiling Owner 统一串行调度；两个阶段的功能/正确性测试亦必须取得经验证的目标设备预留。profiling、多卡及全局操作节点独占；无真实调度时受监督串行或延后（见 [资源政策](../policies/gpu-scheduling.md)）
- 实现者不认证自己；正式性能分析需要跨 backend 反驳评审
- 所有性能主张标明代码、二进制、workload、环境、协议与证据
- 预算、停止条件与人类批准门同样适用于阶段二
