# mi-kernel-wiki

> GPU 架构与 PMC 诊断知识框架 | v0.1  
> 受 [mit-han-lab/KernelWiki](https://github.com/mit-han-lab/KernelWiki) 组织概念启发，独立原创实现  
> 项目地址：[MI_Kernel_Agent](https://github.com/demonsan/MI_Kernel_Agent.git)

## 概述

mi-kernel-wiki 是一个面向 GPU 架构与 PMC（性能监控计数器）诊断的
知识组织框架。设计为可安装到 ROCm/aiter 环境中的**外部编码代理技能**。

### 功能特点

- **渐进式检索**：`query.py` 搜索 → `get_page.py` 查看详情 → `pmc_plan.py` 诊断规划
- **证据分级**：每页标注置信度（来源报告、交叉验证、推理、实验、实测）
- **拒绝编造**：未绑定的计数器明确标注 `unbound`；`pmc_plan.py` 拒绝从未绑定覆盖族生成可执行的 rocprof 配置
- **默认无硬件执行**：纯知识检索系统，非 profiler
- **Stdlib 纯 Python**：Python >=3.10，零 PyPI 依赖
- **公私有分离**：公开仓库仅含合成 DEMO 数据；内部知识存储于独立私有包

## 快速开始

```bash
# 搜索
python scripts/query.py "L1 缓存带宽" --json

# 查看页面
python scripts/get_page.py demo-pmc-basics

# PMC 诊断规划
python scripts/pmc_plan.py "L1 命中率分析" --json

# 验证语料库
python scripts/validate.py

# 安装到 aiter
python scripts/install.py --aiter-root /path/to/aiter --dry-run
python scripts/install.py --aiter-root /path/to/aiter
```

## 目录结构

```
mi-kernel-wiki/
├── SKILL.md              # 代理技能入口
├── README.md             # 本文件
├── AGENTS.md             # 代理使用指南
├── index.md              # 页面索引
├── wiki/                 # 知识页面 (*.md + JSON frontmatter)
├── data/                 # manifest.json, pmc.json, 索引
├── scripts/              # CLI 工具
│   ├── query.py          # 自然语言查询
│   ├── get_page.py       # 页面检索
│   ├── pmc_plan.py       # PMC 采样计划
│   ├── validate.py       # 语料验证
│   ├── build_indices.py  # 构建索引
│   ├── repo_status.py    # 仓库状态
│   └── install.py        # 安装到 aiter
├── lib/                  # 共享库
│   └── wiki_core.py      # 核心库
├── queries/               # Query indices (markdown)
├── references/           # 参考文档
│   ├── schema.md         # 模式参考
│   ├── primer.md         # 入门指南
│   ├── examples.md       # 使用示例
│   └── aiter-integration.md  # aiter 集成
└── tests/                # 单元测试
```

## 重要提示

- **DEMO-IP 非真实硬件**：公开数据均为合成示例
- **覆盖族 ≠ rocprof 事件**：文档中的计数器族不一定有对应的 rocprof 事件名
- **`event_name: null` 表示未知**：请勿自行编造事件名
- **置信度 ≠ 基准测试证据**：`measured` 需要显式的 `env`/`dtype`/`shape`/`metric`/`value`/`source`
- **代理技能，非算子插件**：不导入 aiter 或 torch，纯文件系统级集成

## 私有知识包

```bash
export MI_KERNEL_KB_ROOT=/path/to/MI_Kernel_Knowledge_Private
python scripts/query.py "..." --include-private
```

安装器**永不**将私有知识复制到 aiter 中。

## 许可证

MIT License. 详见 [LICENSE](LICENSE) 文件。