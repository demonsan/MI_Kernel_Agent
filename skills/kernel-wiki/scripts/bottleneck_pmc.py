#!/usr/bin/env python3
"""
bottleneck_pmc.py — MI350 / gfx950 bottleneck -> PMC -> technique lookup.

Single source of truth: data/mi350_bottleneck_pmc.json.

Query (agent use):
    python scripts/bottleneck_pmc.py --list [--json]
    python scripts/bottleneck_pmc.py "尾部效应" [--json]          # bottleneck by id / alias / symptom text
    python scripts/bottleneck_pmc.py --counter TCC_EA0_RDREQ_DRAM_sum [--json]
    python scripts/bottleneck_pmc.py --metric l2_fabric_read_bw [--json]
    python scripts/bottleneck_pmc.py --triage [--json]
    python scripts/bottleneck_pmc.py --emit-pmc memory-bound     # rocprofv3 -i input text (triage + bottleneck passes)
    python scripts/bottleneck_pmc.py --check-avail avail.txt     # names in the plan that `rocprofv3 -L` output lacks

Maintenance:
    python scripts/bottleneck_pmc.py --render   # rewrite generated pages / query / pass files
    python scripts/bottleneck_pmc.py --check    # validate data + detect stale generated outputs

Stdlib only. No network. Counter names and blocks come from the embedded
sdk_config extract. Runtime binding and per-metric / per-counter verdicts come
from stage-0 run stage0-pmc-calib-20260928 (MI355X, rocprofv3 1.1.0); see the
data file's evidence_status for scope.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
_SKILL_ROOT = _SCRIPT_DIR.parent
sys.path.insert(0, str(_SKILL_ROOT))

from lib.wiki_core import render_frontmatter, use_utf8_stdio  # noqa: E402

VERDICT_LABEL = {"effective": "✅ 有效", "no-gain": "⛔ ~1.00x", "negative": "⛔ 变慢"}
# Metric formula verdicts. The first five come from the MI350 stage-0 calibration; `unvalidated`
# is for a map whose formulas have not yet been replayed on hardware at all (MI450 today).
METRIC_VERDICTS = {"formula-ok": "✅ formula-ok", "formula-wrong": "❌ formula-wrong",
                   "untestable-here": "◻ untestable-here", "reference-only": "ℹ reference-only (GC-side proxy)",
                   "open": "❓ open", "unvalidated": "⏳ unvalidated（未上机）"}
# Counter behaviour verdicts. `config-defined` = the name exists in the vendor counter
# definitions shipped for this ASIC, but has not been exercised in a run.
COUNTER_VERDICTS = ("confirmed", "functional", "semantic-note", "not-exercised", "config-defined")

# --------------------------------------------------------------- arch profiles
# Everything arch-specific lives here. The MI350 entry reproduces the strings this script
# used when it was MI350-only, so `--arch mi350` output stays byte-for-byte identical.

PROFILES: dict[str, dict] = {
    "mi350": {
        "gfx": "gfx950",
        "page_arch": "mi350",
        "data_rel": "data/mi350_bottleneck_pmc.json",
        "wiki_dir_rel": "wiki/mi350",
        "query_rel": "queries/by-bottleneck.md",
        "pass_dir_rel": "references/mi350-pmc-passes",
        "page_prefix": "mi350-bottleneck-",
        "triage_page": "mi350-bottleneck-triage",
        "source_page": "mi350-rocm-pmc-reference",
        "source_page_file": "mi350-rocm-pmc-reference-source.md",
        "note_key": "gfx950_note",
        "extra_counters": "extra_counters.yaml",
        "cli": "python scripts/bottleneck_pmc.py",
        "enforce_block_budget": True,
        "techniques_mode": "geak",
        "metric_table_head": "| 指标 | 公式 | 单位 | 同一 pass | stage-0 结论 | 来源 |",
        "page_title": "MI350 瓶颈：{title} — 看哪些 PMC、用哪些 gfx950 手段",
        "base_tags": ["mi350", "gfx950", "bottleneck", "pmc", "rocprofv3"],
        "evidence_banner":
            "> **证据状态**：计数器名称与 block 来自 AMD rocprofiler-compute 的 gfx950 定义（source-reported）；"
            "瓶颈→指标→手段的映射是分析结论（**inferred**）。rocprofv3 绑定、pass 分组与每个指标的“stage-0 结论”"
            "来自 stage-0 校准（MI355X job 7272，rocprofv3 1.1.0，ROCm 7.2.4，stage0-pmc-calib-20260928 rounds 1–2），"
            "范围仅限该节点与工具链。rocprofv3 只看得到 GC 侧 PMC：DRAM/fabric 指标是 GC-side proxy，仅供参考。"
            "手段效果来自 GEAK 卡片，是各自基线下的倍数，不可跨 kernel 比较。",
        "collect_intro": "每行一个 pass（一次 replay），已按 gfx950 block 预算分组；`*_ACCUM` 单独成组。",
        "collect_cmd":
            "`rocprofv3 --kernel-trace -E {pass_dir}/{extra} -i <上面保存的文件> "
            "--kernel-include-regex <kernel> -d out -- <cmd>`（固定文件见 `{pass_dir}/`；"
            "`-E` 缺失时 `*_ACCUM` 会被静默丢弃；每个节点同时只跑一个 rocprofv3 会话）",
        "no_pmc_line": "不采 PMC。`rocprofv3 --kernel-trace --runtime-trace -d out -- <cmd>`，并先测空 graph replay 的下限。",
        "techniques_heading": "## gfx950 优化手段",
        "techniques_footer":
            "GEAK 卡片是 advisory：只能增加候选方向，不能排除方向；是否有效以本机冻结基线的 A/B + 正确性校验为准。",
        "triage_title": "MI350 瓶颈分诊：分层 PMC 采集、pass 目录与瓶颈索引",
        "triage_tags": ["mi350", "gfx950", "bottleneck", "triage", "pmc", "rocprofv3", "pass-grouping", "分诊"],
        "triage_banner":
            "> 不为每个 kernel 采全部 PMC。先 T0 + T1 分诊，再按瓶颈选 T2 pass，PMC 解释不了的用 T3（ATT / PC sampling）。"
            "计数器名称与 block 为 source-reported（rocprofiler-compute gfx950 定义）；判定规则为 **inferred**；"
            "rocprofv3 绑定与 pass 分组已在 MI355X 上验证（{runtime_binding}）。",
        "triage_t3": "| T3 | `rocprofv3 --att`；PC sampling（ROCm 7.0 起支持 MI350/MI355X） | 较重 |",
        "pass_dir_heading": "## Pass 目录（gfx950 block 预算）",
        "same_pass_note": "以下指标的分子分母必须来自同一次 replay（gfx950 的 rocprof-compute 分组策略为空，不会替你保证）：",
        "source_title": "MI350 PMC 公开参考：ROCm 计数器文档、rocprofiler-compute gfx950 配置、GEAK / KernelWiki",
        "source_tags": ["source", "mi350", "gfx950", "pmc", "rocprofv3", "rocprof-compute", "geak", "kernelwiki"],
        # Render the semantic-assertion digest on the source page: name-vs-description
        # drift is the error class --check cannot see, so it needs a human-scannable
        # surface. (check_qualified_descriptions additionally needs a
        # counter_descriptions block in the JSON — pending an sdk_config fetch.)
        "semantic_digest": True,
        "source_related": ["mi350-perfmon"],
        "source_version": "rocm-systems develop @ 2026-09-28; ROCm docs 'latest' @ 2026-09-28",
        "source_locator_idx": 2,
        "source_intro":
            "本页登记 `mi350-bottleneck-*` 页面所用的外部来源。它们与 [MI350 perfmon 规范 PDF](mi350-perfmon-source.md) 是**不同来源**："
            "此处的计数器名来自 ROCm 公开文档与 rocprofiler-compute 的 gfx950 配置，而不是从 PDF 推导。两者差异不在此合并。",
        "query_title": "# Private Index — by Bottleneck (MI350 / gfx950)",
        "query_intro": "症状 → 瓶颈页面 → 应采的 PMC / 派生指标 → gfx950 手段。对应 KernelWiki `queries/by-problem.md` 的 gfx950 版本。",
        "query_counter_note": "stage-0 结论来自 `stage0_counter_matrix_r2.csv`（MI355X，rocprofv3 1.1.0）。",
        "query_table_head": "| 症状 / 别名 | 瓶颈页面 | 主要指标（PMC） | 追加 pass | ✅ 手段数 | KernelWiki |",
        "pass_readme_title": "# MI350 PMC pass files (generated from `{data_rel}`)",
        "verdict_heading": "## Stage-0 指标结论",
        # Vocabulary is baked in per profile: METRIC_VERDICTS is shared and grows as new
        # arches are added, but each page must list only the verdicts its own map uses.
        "verdict_intro": "每个指标当前公式的结论（`formula-ok`, `formula-wrong`, `untestable-here`, "
                         "`reference-only`, `open`）与证据；“round-2” 列是被替换前公式的 round-2 汇总结论。",
        "verdict_table_head": ["| 指标 | 结论 | round-2（旧公式） | 证据 |", "|---|---|---|---|"],
        "closed_heading": "## 已由 stage-0 闭合",
        "open_heading": "## 未闭合的问题",
        "emit_extra_counters": True,
        "pass_readme_body": [
            "`rocprofv3 --kernel-trace -E {extra} -i <file> ...` input. One `pmc:` line = one replay. "
            "Files carry no comments because the rocprofv3 text parser is not verified to accept them.",
            "",
            "Runtime binding: {runtime_binding}",
            "",
            "- `{extra}` must be passed with `-E` whenever a pass lists a `*_ACCUM` counter; without it "
            "rocprofv3 1.1.0 silently drops the name.",
            "- Run one rocprofv3 session per node; concurrent sessions (even on different GPUs) corrupt counters.",
            "- On another node or toolchain: `rocprofv3 -L > avail.txt` and "
            "`{cli} --check-avail avail.txt` first.",
        ],
        "extra_related": {
            "low-cu-utilization": ["mi350-arch-cp-spi", "mi350-arch-registers-occupancy"],
            "tail-effect": ["mi350-arch-topology", "mi350-arch-cp-spi"],
            "memory-bound": ["mi350-arch-l2-paths", "mi350-arch-vector-l1", "mi350-pmc-memory-latency-tlb"],
            "moe-load-imbalance": ["mi350-arch-compute-mfma"],
            "compute-bound": ["mi350-arch-compute-mfma", "mi350-pmc-compute-mfma", "mi350-isa-mfma-layouts"],
            "pipeline-stalls": ["mi350-isa-waitcnt-hazards", "mi350-arch-lds"],
            "register-pressure": ["mi350-arch-registers-occupancy", "mi350-isa-register-resources"],
            "launch-bound": [],
            "dtype-emulation": ["mi350-isa-low-precision-sparse", "mi350-pmc-compute-mfma"],
        },
        "common_related": ["mi350-pmc-workflow", "mi350-pmc-units-normalization", "mi350-index"],
    },
    "mi450": {
        "gfx": "gfx1250",
        # MI450 is the gfx1250 part of the MI400 generation: pages live in the mi400 partition
        # and must declare arch "mi400" (wiki/<arch>/ integrity check in validate.py).
        "page_arch": "mi400",
        "data_rel": "data/mi450_bottleneck_pmc.json",
        "wiki_dir_rel": "wiki/mi400",
        "query_rel": "queries/by-bottleneck-mi450.md",
        "pass_dir_rel": "references/mi450-pmc-passes",
        "page_prefix": "mi450-bottleneck-",
        "triage_page": "mi450-bottleneck-triage",
        "source_page": "mi450-pmc-reference",
        "source_page_file": "mi450-pmc-reference-source.md",
        "note_key": "gfx1250_note",
        "extra_counters": "extra_counters.yaml",
        "cli": "python scripts/bottleneck_pmc.py --arch mi450",
        # Per-block perfmon budget comes from MI400 Perfmon P11 (IMAGE-VERIFIED); the user
        # confirmed it applies to MI450. Blocks absent from that table are listed in the data
        # file's block_budget.no_budget_blocks and skipped rather than failed.
        "enforce_block_budget": True,
        "techniques_mode": "hypotheses",
        "emit_extra_counters": False,
        "metric_table_head": "| 指标 | 公式 | 单位 | 同一组 | 验证状态 | 来源 |",
        "page_title": "MI450 瓶颈：{title} — 看哪些 PMC（gfx1250）",
        "base_tags": ["mi450", "mi400", "gfx1250", "bottleneck", "pmc", "rocprofv3"],
        "evidence_banner":
            "> **证据状态**：计数器名与表达式为 **source-reported**，逐个核对自本仓库随 `mi450-pmc-collect` 技能分发的 "
            "gfx1250 计数器定义（`skills/mi450-pmc-collect/counters/config.yaml`，5768 条全部 gfx1250）；"
            "凡该文件中不存在的名字一律不写入本表。瓶颈→指标的映射是分析结论（**inferred**）。"
            "**D165 更新（2026-10-08）**：选定原始事件及专用测试组已有 MI450 E8/E12/E13 实测，"
            "见 [measured validation](mi450-pmc-measured-validation.md)。该页只认证明示 code/shape/host/epoch 的关系；"
            "本表派生公式、实例/单位与真实 kernel 优化没有整体认证，`unvalidated` 仍按指标保留。"
            "候选手段不是已验证优化建议。采集需当前授权的 VMP/config/完整目标列检查；rc=0 或一个 CSV 不能证明目标采到。",
        "collect_intro":
            "每行一个 `pmc:` 组，交给 `mi450-pmc-collect/scripts/pmc_run.sh -c <文件>` 使用。"
            "**分组未经验证**：rocprofv3 会按硬件槽位再行拆分，实际 replay 次数以 `-g` 模式的日志为准。",
        "collect_cmd":
            "`$S/pmc_run.sh -o /abs/out -c <上面保存的文件> -g -k <kernel> -- <cmd>`"
            "（`$S=skills/mi450-pmc-collect/scripts`；`-g` 每组一次独立 rocprofv3，多进程 workload 必须用它；"
            "先用 `counters/sanity_pmc.txt` 验证管线，再确认 CSV 真的产出——rocprofv3 退出 0 不代表有输出）",
        "no_pmc_line": "不采 PMC。`rocprofv3 --kernel-trace --runtime-trace -d out -- <cmd>`，先测启动/调度本身的下限。",
        "techniques_heading": "## 候选手段（假设，未验证）",
        "techniques_footer":
            "以上是**机制假设**，不是实测结论：gfx1250 目前没有等价于 GEAK gfx950 卡片的实测集合。"
            "每一条都必须先在冻结基线上做计时 A/B + 正确性校验，并用“验证方式”一列的 PMC 变化方向佐证机制，"
            "才能写成结论。方向不符 = 假设被否定，不要保留。",
        "triage_title": "MI450 瓶颈分诊（gfx1250）：分层 PMC 采集、pass 目录与瓶颈索引",
        "triage_tags": ["mi450", "mi400", "gfx1250", "bottleneck", "triage", "pmc", "rocprofv3", "分诊"],
        "triage_banner":
            "> 不为每个 kernel 采全部 4863 个计数器。先 T0 + T1 分诊，再按瓶颈选 T2 组，PMC 解释不了的用 T3（ATT）。"
            "计数器名与表达式为 source-reported（gfx1250 `config.yaml`）；判定规则为 **inferred**；"
            "**运行时验证是限定子集，不是整体认证**（{runtime_binding}）。见 [measured validation](mi450-pmc-measured-validation.md)。",
        "triage_t3": "| T3 | `mi450-att-collect`（指令级 trace）；PC sampling | 重 |",
        "pass_dir_heading": "## Pass 目录（gfx1250）",
        "same_pass_note":
            "以下指标的分子分母必须来自同一次 replay。派生指标（`config.yaml` 中带 expression 的名字）由 rocprofiler-sdk "
            "自行保证同组；此处列出的是本表额外要求同组的组合：",
        "source_title": "MI450 PMC 参考：gfx1250 计数器定义、采集技能与瓶颈映射来源",
        "source_tags": ["source", "mi450", "mi400", "gfx1250", "pmc", "rocprofv3", "rocprofiler-sdk"],
        # Collect "metric X means Y" claims into one section: semantic errors are the class
        # --check cannot detect, so they need a human-scannable surface.
        "semantic_digest": True,
        "source_related": ["mi400-pmc-records", "mi400-sources-registry"],
        "source_version": "gfx1250 counter config.yaml as bundled in skills/mi450-pmc-collect (5768 entries)",
        "source_locator_idx": 0,
        "source_intro":
            "本页登记 `mi450-bottleneck-*` 页面所用的来源。计数器名、block、event 编号与派生指标表达式**全部**来自本仓库内 "
            "`skills/mi450-pmc-collect/counters/config.yaml`（rocprofiler-sdk 格式，5768 条，架构全部为 gfx1250）——"
            "不是从 MI400 SPG/GLXSS/Perfmon PDF 推导的，也**没有**从 gfx950 迁移任何编码或公式。"
            "与 [MI400 PMC 记录](mi400-pmc-records.md) 的关系：那里是规范文档侧的事件语义，这里是工具链侧的可采集绑定，两者不合并。",
        "query_title": "# Private Index — by Bottleneck (MI450 / gfx1250)",
        "query_intro": "症状 → 瓶颈页面 → 应采的 PMC / 派生指标 → 候选手段（未验证）。gfx950 版见 `by-bottleneck.md`。",
        "query_table_head": "| 症状 / 别名 | 瓶颈页面 | 主要指标（PMC） | 追加组 | 候选手段数 | KernelWiki |",
        "query_counter_note":
            "所有计数器均来自 gfx1250 `config.yaml`；“结论”列一律为 `config-defined`（定义存在，未上机验证）。",
        "verdict_heading": "## 指标验证状态",
        "verdict_intro":
            "本表派生指标默认 `unvalidated`；这不再表示所有底层事件从未采集。"
            "E8/E12/E13 的原始事件响应、指定 WMMA 权重与单 wave LEVEL 积分已有独立证据，"
            "详见 measured-validation 页面（ID: mi450-pmc-measured-validation；各入口页已链接）。"
            "未完整复采本表具体公式/窗口时，不批量升级 `formula-ok`。",
        "verdict_table_head": ["| 指标 | 结论 | 来源类型 | 证据 |", "|---|---|---|---|"],
        "closed_heading": "## 已确定的事实",
        "open_heading": "## 未闭合的问题（上机前必须知道）",
        "pass_readme_title": "# MI450 PMC counter-list files (generated from `{data_rel}`)",
        "pass_readme_body": [
            "Input for `mi450-pmc-collect/scripts/pmc_run.sh -c <file>`. One `pmc:` line = one counter group. "
            "Files carry no comments because the rocprofv3 text parser is not verified to accept them.",
            "",
            "Runtime binding: {runtime_binding}",
            "",
            "- Grouping here is NOT verified. rocprofv3 re-splits groups to fit hardware slots; the real replay "
            "count is whatever `-g` reports.",
            "- Three prerequisites fail SILENTLY (counters read 0, or no CSV at all): VMP registers armed, "
            "`ROCPROFILER_METRICS_PATH` pointing at the bundled `config.yaml`, and the ROCm SDK on "
            "`LD_LIBRARY_PATH`. Validate with `counters/sanity_pmc.txt` first.",
            "- Use `-g` for any multi-process workload: the one-shot form deadlocks in `waitpid()`.",
            "- A counter name absent from the bundled `config.yaml` resolves to nothing and rocprofv3 still "
            "exits 0. Always confirm a CSV exists and has rows.",
            "",
            "Validation procedure for this map: `VALIDATION_RUNBOOK.md` in this directory.",
        ],
        "extra_related": {
            "low-occupancy": ["mi400-occupancy-resources", "mi400-cpc-spi"],
            "tail-effect": ["mi400-soc-topology", "mi400-cpc-spi"],
            "memory-bound": ["mi400-gl2-ea", "mi400-gl1a-gl1c", "mi400-glarb"],
            "compute-bound": ["mi400-valu-performance-classes", "mi400-instruction-throughput",
                              "mi400-wmma-hazards", "mi450-isa-a0-errata"],
            "pipeline-stalls": ["mi400-dependency-counters", "mi400-issue-arbitration", "mi400-instruction-latency"],
            "register-pressure": ["mi400-gpr-banking", "mi400-occupancy-resources"],
            "launch-bound": ["mi400-cpc-spi"],
            "lds-conflict": ["mi400-lds-gl0"],
            "tdm-async": ["mi400-tdm-programming", "mi400-tdm-sync", "mi400-async-multicast-paths"],
            "multicast-cluster": ["mi400-async-multicast-paths", "mi400-pattern-multicast", "mi400-gl1a-gl1c"],
            "translation-tlb": ["mi400-pattern-translation"],
            "scalar-ifetch": ["mi400-scalar-pipeline"],
        },
        "common_related": ["mi450-isa-a0-errata", "mi400-pmc-records", "mi400-technique-pmc-strategy",
                           "mi400-sources-registry"],
    },
}

# Active profile. `set_profile()` rebinds the module globals the render functions read, so the
# original MI350-only code paths are untouched.
P: dict = PROFILES["mi350"]
DATA_REL = P["data_rel"]
WIKI_DIR_REL = P["wiki_dir_rel"]
QUERY_REL = P["query_rel"]
PASS_DIR_REL = P["pass_dir_rel"]
PAGE_PREFIX = P["page_prefix"]
TRIAGE_PAGE = P["triage_page"]
SOURCE_PAGE = P["source_page"]
EXTRA_COUNTERS = P["extra_counters"]
EXTRA_RELATED = P["extra_related"]
COMMON_RELATED = P["common_related"]


def set_profile(arch: str) -> None:
    """Point the module globals at one arch profile."""
    global P, DATA_REL, WIKI_DIR_REL, QUERY_REL, PASS_DIR_REL
    global PAGE_PREFIX, TRIAGE_PAGE, SOURCE_PAGE, EXTRA_COUNTERS, EXTRA_RELATED, COMMON_RELATED
    if arch not in PROFILES:
        raise SystemExit(f"unknown --arch {arch!r}; known: {', '.join(sorted(PROFILES))}")
    P = PROFILES[arch]
    DATA_REL = P["data_rel"]
    WIKI_DIR_REL = P["wiki_dir_rel"]
    QUERY_REL = P["query_rel"]
    PASS_DIR_REL = P["pass_dir_rel"]
    PAGE_PREFIX = P["page_prefix"]
    TRIAGE_PAGE = P["triage_page"]
    SOURCE_PAGE = P["source_page"]
    EXTRA_COUNTERS = P["extra_counters"]
    EXTRA_RELATED = P["extra_related"]
    COMMON_RELATED = P["common_related"]


# --------------------------------------------------------------------- data

def load_data(root: Path = _SKILL_ROOT) -> dict:
    return json.loads((root / DATA_REL).read_text(encoding="utf-8"))


def _idx(items: list[dict]) -> dict[str, dict]:
    return {x["id"]: x for x in items}


_EXPR_FUNCS = ("reduce", "accumulate")
# Reduction modes and resolutions that appear as bare identifiers inside expressions.
_EXPR_KEYWORDS = frozenset({"sum", "max", "min", "avg", "HIGH_RES", "LOW_RES", "NONE"})


def base_counter(data: dict, name: str) -> str:
    """Return the hardware counter a reduce()/accumulate() counter is built on.

    Skips the wrapper function names so a nested form such as
    `reduce(accumulate(SQ_..., HIGH_RES), sum)` resolves to the counter, not to `accumulate`.
    """
    c = data["counters"][name]
    expr = c.get("expression")
    if not expr:
        return name
    for m in re.finditer(r"\(\s*(\w+)", expr):
        tok = m.group(1)
        if tok not in _EXPR_FUNCS:
            return tok
    return name


def is_accum(data: dict, name: str) -> bool:
    return (data["counters"][name].get("expression") or "").startswith("accumulate(")


def raw_deps(data: dict, name: str, _seen: set[str] | None = None) -> set[str]:
    """Every distinct raw (block-backed) counter a name ultimately reads.

    A derived metric may read several raw counters — possibly from more than one block.
    `base_counter` returns only the first, which undercounts slot usage; this returns all.
    """
    if _seen is None:
        _seen = set()
    c = data["counters"].get(name)
    if c is None:
        return set()
    if "block" in c:
        return {name}
    out: set[str] = set()
    for tok in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", c.get("expression", "")):
        if tok in _EXPR_FUNCS or tok in _EXPR_KEYWORDS or tok in _seen:
            continue
        if tok in data["counters"]:
            _seen.add(tok)
            out |= raw_deps(data, tok, _seen)
    return out


def slot_usage(data: dict, counters: list[str]) -> dict[str, int]:
    """Per-block hardware slots a pass would use.

    Counts **distinct** raw counters per block: two derived metrics reading the same raw
    counter occupy one slot, not two. An `accumulate(...)` counter reserves one extra slot
    in its own block (see the data file's accumulate_rule).
    """
    use: dict[str, int] = {}
    raws: set[str] = set()
    for n in counters:
        raws |= raw_deps(data, n) or {base_counter(data, n)}
    for r in raws:
        b = data["counters"].get(r, {}).get("block")
        use[b] = use.get(b, 0) + 1
    for n in counters:
        if is_accum(data, n):
            b = data["counters"].get(base_counter(data, n), {}).get("block")
            use[b] = use.get(b, 0) + 1
    return use


def page_id(bottleneck_id: str) -> str:
    return PAGE_PREFIX + bottleneck_id


def find_bottleneck(data: dict, query: str) -> list[dict]:
    """Match by id, alias, KernelWiki id, then symptom/title substring."""
    q = query.strip().lower()
    if not q:
        return []
    exact, fuzzy = [], []
    for b in data["bottlenecks"]:
        keys = [b["id"], page_id(b["id"]), (b.get("kernelwiki") or "")] + b["aliases"]
        if any(q == k.lower() for k in keys if k):
            exact.append(b)
        elif any(q in k.lower() or (len(k) > 2 and k.lower() in q) for k in keys if k) \
                or q in b["symptom"].lower() or q in b["title"].lower():
            fuzzy.append(b)
    return exact or fuzzy


def bottleneck_passes(data: dict, b: dict) -> list[dict]:
    """Triage passes + the bottleneck's own. An empty `passes` list means: collect no PMC."""
    if not b["passes"]:
        return []
    passes = _idx(data["passes"])
    ids = list(data["triage"]["passes"]) + [p for p in b["passes"] if p not in data["triage"]["passes"]]
    return [passes[i] for i in ids]


def expand_bottleneck(data: dict, b: dict) -> dict:
    metrics = _idx(data["metrics"])
    base = data["geak_card_base"]
    out = {
        "id": b["id"],
        "page": page_id(b["id"]),
        "title": b["title"],
        "aliases": b["aliases"],
        "kernelwiki": b.get("kernelwiki"),
        "symptom": b["symptom"],
        "primary_metrics": [metrics[m] for m in b["primary_metrics"]],
        "secondary_metrics": [metrics[m] for m in b["secondary_metrics"]],
        "confirm": b["confirm"],
        "refute": b["refute"],
        "pmc_blind": b["pmc_blind"],
        P["note_key"]: b[P["note_key"]],
        "passes": [{"id": p["id"], "counters": p["counters"]} for p in bottleneck_passes(data, b)],
        "techniques": [dict(t, card_url=base + t["card"]) for t in b["techniques"]],
        "evidence_status": data["evidence_status"],
    }
    if b.get("hypotheses"):
        out["hypotheses"] = b["hypotheses"]
    return out


def emit_pmc(data: dict, b: dict | None) -> str:
    ps = bottleneck_passes(data, b) if b else [_idx(data["passes"])[i] for i in data["triage"]["passes"]]
    return "".join("pmc: " + " ".join(p["counters"]) + "\n" for p in ps)


def counter_usage(data: dict, name: str) -> dict:
    metrics = [m["id"] for m in data["metrics"] if name in m["counters"]]
    passes = [p["id"] for p in data["passes"] if name in p["counters"]]
    bns = [b["id"] for b in data["bottlenecks"]
           if set(metrics) & set(b["primary_metrics"] + b["secondary_metrics"])]
    return {"counter": name, "definition": data["counters"].get(name), "metrics": metrics,
            "passes": passes, "bottlenecks": bns}


# ------------------------------------------------------------------ render

def _cell(s: str) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ")


# Placeholders the data file may use in free text. Deliberately NOT str.format(): counter
# descriptions legitimately contain braces (e.g. the vendor's `{emulated}` tag), and
# str.format() would read those as fields and raise KeyError.
_SUBST = ("extra", "pass_dir", "cli")


def _subst(text: str) -> str:
    for k in _SUBST:
        v = {"extra": EXTRA_COUNTERS, "pass_dir": PASS_DIR_REL, "cli": P["cli"]}[k]
        text = text.replace("{" + k + "}", str(v))
    return text


def _src_label(src: str) -> str:
    return src.replace("rocprof-compute:", "rocprof-compute ")


def _verdict_cell(m: dict) -> str:
    v = METRIC_VERDICTS.get(m.get("verdict"), "—")
    if P["gfx"] == "gfx1250" and m.get("verdict") == "unvalidated":
        v = "⏳ 本公式/完整窗口未认证（底层事件可有独立实测）"
    if m.get("verdict_r2") and m["verdict_r2"] != m.get("verdict"):
        v += f"（round-2：{m['verdict_r2']}，已修正）"
    return v


def _metric_rows(ms: list[dict]) -> list[str]:
    rows = [P["metric_table_head"], "|---|---|---|---|---|---|"]
    for m in ms:
        f = f"`{_cell(m['formula'])}`" + (f"<br>⚠ {_cell(m['caveat'])}" if m.get("caveat") else "")
        if m.get("correction"):
            f += f"<br>✎ {_cell(m['correction'])}"
        rows.append(f"| `{m['id']}` {_cell(m['name'])} | {f} | {_cell(m['unit'])} | "
                    f"{'是' if m.get('same_pass') else '—'} | {_verdict_cell(m)} | {_src_label(m['source'])} |")
    return rows


def _related_ok(b_id: str, pack_ids: set[str] | None) -> list[str]:
    rel = [TRIAGE_PAGE] + EXTRA_RELATED.get(b_id, []) + COMMON_RELATED
    return [r for r in rel if pack_ids is None or r in pack_ids]


def render_bottleneck_page(data: dict, b: dict, pack_ids: set[str] | None = None) -> str:
    e = expand_bottleneck(data, b)
    blocks = sorted({data["counters"][base_counter(data, c)]["block"]
                     for p in e["passes"] for c in p["counters"]})
    meta = {
        "id": e["page"], "title": P["page_title"].format(title=b["title"]),
        "type": "pattern", "arch": P["page_arch"], "classification": "private", "confidence": "inferred",
        "tags": list(dict.fromkeys(P["base_tags"] + [b["id"]] + b["aliases"][:4])),
        "ip_blocks": blocks, "sources": [SOURCE_PAGE],
        "related": [r for r in _related_ok(b["id"], pack_ids) if r != e["page"]],
    }
    L = [f"<!-- GENERATED by scripts/bottleneck_pmc.py from {DATA_REL} — do not hand-edit. -->", "",
         f"# {meta['title']}", "",
         P["evidence_banner"], "",
         f"查询：`{P['cli']} {b['id']} --json` · 采集清单："
         f"`{P['cli']} --emit-pmc {b['id']}` · 分诊入口：[triage]({TRIAGE_PAGE}.md)", "",
         "## 症状", "", b["symptom"], "",
         f"别名：{', '.join('`'+a+'`' for a in b['aliases'])}"
         + (f" · KernelWiki 对应：`{b['kernelwiki']}`" if b.get("kernelwiki") else " · KernelWiki 无对应类"), "",
         "## 主要观察指标", ""] + _metric_rows(e["primary_metrics"])
    if e["secondary_metrics"]:
        L += ["", "## 辅助 / 机制确认指标", ""] + _metric_rows(e["secondary_metrics"])
    L += ["", "## 判定", "", f"- **支持该瓶颈**：{b['confirm']}", f"- **否定 / 转向**：{b['refute']}",
          f"- **PMC 看不到的**：{b['pmc_blind']}", "", "## 采集", ""]
    if e["passes"]:
        L += [P["collect_intro"], "", "```text"]
        L += [f"pmc: {' '.join(p['counters'])}" for p in e["passes"]]
        L += ["```", "",
              P["collect_cmd"].format(pass_dir=PASS_DIR_REL, extra=EXTRA_COUNTERS)]
    else:
        L += [P["no_pmc_line"]]
    L += ["", P["techniques_heading"], "", f"_{b[P['note_key']]}_", ""]
    if P["techniques_mode"] == "geak":
        L += ["| 手段 | GEAK 实测 | 结论 | 卡片 |", "|---|---|---|---|"]
        for t in e["techniques"]:
            L.append(f"| {_cell(t['lever'])} | {_cell(t['effect'])} | {VERDICT_LABEL[t['verdict']]} | "
                     f"[{t['card'][:48]}…]({t['card_url']}) |")
    else:
        L += ["| 候选手段 | 机制假设 | 验证方式（PMC 应如何变化） |", "|---|---|---|"]
        for t in b.get("hypotheses", []):
            L.append(f"| {_cell(t['lever'])} | {_cell(t['mechanism'])} | {_cell(t['verify'])} |")
    L += ["", P["techniques_footer"], ""]
    return render_frontmatter(meta, "\n" + "\n".join(L))


def render_triage_page(data: dict, pack_ids: set[str] | None = None) -> str:
    metrics = _idx(data["metrics"])
    bud = data["block_budget"].get(data["gfx"], {})
    meta = {
        "id": TRIAGE_PAGE, "title": P["triage_title"],
        "type": "technique", "arch": P["page_arch"], "classification": "private", "confidence": "inferred",
        "tags": P["triage_tags"],
        "ip_blocks": sorted({v.get("block") for v in data["counters"].values() if v.get("block")}),
        "sources": [SOURCE_PAGE],
        "related": [r for r in [page_id(b["id"]) for b in data["bottlenecks"]] + COMMON_RELATED
                    if pack_ids is None or r in pack_ids or r.startswith(PAGE_PREFIX)],
    }
    L = [f"<!-- GENERATED by scripts/bottleneck_pmc.py from {DATA_REL} — do not hand-edit. -->", "",
         f"# {meta['title']}", "",
         P["triage_banner"].format(runtime_binding=data["evidence_status"]["runtime_binding"]), "",
         "## 分层", "",
         "| 层 | 内容 | 代价 |", "|---|---|---|",
         f"| T0 | {data['triage']['always']} | 0 PMC |",
         f"| T1 | 分诊 pass：{', '.join('`'+p+'`' for p in data['triage']['passes'])} | "
         f"{len(data['triage']['passes'])} 次 replay |",
         "| T2 | 按瓶颈追加的 pass（见下表） | 按需 |",
         P["triage_t3"], "",
         "## 分诊规则", ""]
    for r in data["triage"]["rules"]:
        L.append(f"- 若 {r['if']} → **{r['then']}**")
    L += ["", f"_{data['triage']['rules_note']}_"]
    fus = data["triage"].get("followups") or []
    if fus:
        L += ["", "## T2 复核项（分诊数据算不出，需补采一组）", "",
              "| 怀疑 | 补采 pass | 判据 |", "|---|---|---|"]
        for fu in fus:
            L.append(f"| {fu['suspect']} | `{fu['collect']}` | {fu['check']} |")
        if data["triage"].get("followups_note"):
            L += ["", f"_{data['triage']['followups_note']}_"]
    L += ["", "## 瓶颈索引", "",
          "| 瓶颈 | 主要指标 | 追加 pass | 页面 |", "|---|---|---|---|"]
    for b in data["bottlenecks"]:
        extra = [p for p in b["passes"] if p not in data["triage"]["passes"]]
        L.append(f"| {b['title']} | {', '.join('`'+m+'`' for m in b['primary_metrics'])} | "
                 f"{', '.join('`'+p+'`' for p in extra) or '—'} | [{page_id(b['id'])}]({page_id(b['id'])}.md) |")
    budget_line = ("预算：" + ", ".join(f"{k} {v}" for k, v in bud.items())
                   + f"（来源 `{data['block_budget']['source']}`）。") if bud \
        else data["block_budget"]["no_budget_note"]
    L += ["", P["pass_dir_heading"], "", budget_line,
          data["block_budget"]["accumulate_rule"], "",
          "| pass | 组 | 用途 | 计数器 | 占用 | 验证 |", "|---|---|---|---|---|---|"]
    for p in data["passes"]:
        use = slot_usage(data, p["counters"])
        occ = ", ".join(f"{k}:{v}/{bud[k]}" if k in bud else f"{k}:{v}" for k, v in sorted(use.items()))
        L.append(f"| `{p['id']}` | {p['group']} | {_cell(p['purpose'])} | {' '.join('`'+c+'`' for c in p['counters'])} | "
                 f"{occ} | {_cell(p.get('validated_as', '—'))} |")
    L += ["", "## 同 pass 约束", "", P["same_pass_note"], ""]
    for m in data["metrics"]:
        if m.get("same_pass") and m["counters"]:
            ok = [p["id"] for p in data["passes"] if set(m["counters"]) <= set(p["counters"])]
            L.append(f"- `{m['id']}` ← {', '.join('`'+c+'`' for c in m['counters'])} — 满足于 "
                     f"{', '.join('`'+x+'`' for x in ok) or '**无**'}")
    L += ["", "## 运行时变量与 trace 字段", ""]
    for k, v in data["runtime_variables"].items():
        L.append(f"- `{k}`：{v}")
    L += ["", f"kernel-trace 字段：{', '.join('`'+f+'`' for f in data['trace_fields']['fields'])}。{data['trace_fields']['note']}", "",
          "## 采集注意（collection caveats）", ""]
    L += [f"- {c}" for c in data["evidence_status"].get("collection_caveats", [])]
    L += ["", "## 注意", ""]
    L += [_subst(n) for n in data["collection_notes"]]
    L += ["", P["verdict_heading"], "", P["verdict_intro"], "",
          "| 指标 | 结论 | round-2（旧公式） | 证据 |", "|---|---|---|---|"]
    for m in data["metrics"]:
        L.append(f"| `{m['id']}` | {METRIC_VERDICTS.get(m.get('verdict'), '—')} | {m.get('verdict_r2') or '—'} | "
                 f"{'<br>'.join('`'+_cell(x)+'`' for x in m.get('verdict_evidence', [])) or '—'} |")
    L.append("")
    del metrics
    return render_frontmatter(meta, "\n" + "\n".join(L))


def render_source_page(data: dict) -> str:
    meta = {
        "id": SOURCE_PAGE, "title": P["source_title"],
        "type": "source", "arch": P["page_arch"], "classification": "private", "confidence": "source-reported",
        "tags": P["source_tags"],
        "ip_blocks": [], "sources": [],
        "related": [TRIAGE_PAGE] + P["source_related"],
        "source_kind": "vendor-doc",
        "source_locator": data["sources"][P["source_locator_idx"]]["url"],
        "source_version": P["source_version"],
    }
    L = [f"<!-- GENERATED by scripts/bottleneck_pmc.py from {DATA_REL} — do not hand-edit. -->", "",
         f"# {meta['title']}", "",
         P["source_intro"], "",
         "| id | 来源 | 用途 |", "|---|---|---|"]
    use = {s["id"]: s.get("use", "") for s in data["sources"]}
    for s in data["sources"]:
        link = f"[{_cell(s['title'])}]({s['url']})" if s["url"].startswith("http") else f"{_cell(s['title'])}：`{s['url']}`"
        L.append(f"| `{s['id']}` | {link} | {use.get(s['id'], '')} |")
    L += ["", "## 证据状态", ""]
    for k, v in data["evidence_status"].items():
        if isinstance(v, list):
            L.append(f"- **{k}**：")
            L += [f"  - {x}" for x in v]
        else:
            L.append(f"- **{k}**：{v}")
    L += render_case_design(data)
    L += render_semantic_digest(data)
    L += ["", P["closed_heading"], ""]
    L += [_subst(q) for q in data["closed_questions"]]
    L += ["", P["open_heading"], ""]
    L += [_subst(q) for q in data["open_questions"]]
    L += [""]
    return render_frontmatter(meta, "\n" + "\n".join(L))


_TIER_HEAD = {
    "T1": ("可直接造 case", "主指标中至少有两个**本瓶颈专属**的绝对量或可靠分母。"),
    "T2": ("需先换分母", "杠杆明确，但部分主指标的分母被稀释或跨域，差值不可直接解释。"),
    "T3": ("需先标定", "没有既可靠又专属的主指标 —— 先做分母标定实验，再谈 A/B。"),
}
_KIND_TEXT = {
    "absolute": "绝对量（无分母）",
    "sound": "分母可靠",
    "diluted": "⚠ 分母稀释（256×墙钟）",
    "tcp-wide": "⚠ 分母跨域（整个 TCP）",
    "unverified": "? 分母未验证",
    "unknown": "?",
}


def render_case_design(data: dict) -> list[str]:
    """Group the bottlenecks by whether a readable A/B case can be built for them.

    Grouping by bottleneck NAME does not answer the question the next step actually asks:
    can a kernel change be shown to move this PMC? That needs a lever, a null control, and
    a denominator that means what its name says. The denominator diagnosis here is computed
    from the metric formulas, so it cannot drift from the map.
    """
    cd = data.get("case_design")
    if not cd:
        return []
    L = ["", "## 造 case 的可行性分级", "",
         "下一步要用配对 kernel（base vs 改动版）验证"
         "“代码改动确实移动了它应该移动的 PMC”。能不能读出结果，取决于三件事：", "",
         "1. **分母是否匹配当前事件/窗口** —— 历史 `BUSY_CYCLES ≈ 251.55 × kernel周期 + intercept` "
         "只是指定 workload 的经验拟合，不证明 256 个物理实例或通用 /256 利用率。"
         "`WAVE_CYCLES` 为 wave·cycle 定义及部分范围的实测量，但不能自动替代所有 pipe/clock-domain 分母；"
         "`VMW_BUSY` 是整个 TCP，LDS 比值会被无关 VMEM 流量稀释。",
         "2. **有没有干净的杠杆** —— 一个只动该机制的代码改动。",
         "3. **有没有阴性对照** —— 一个“如果杠杆是专一的就必须不变”的量。"
         "没有它，无法区分“手段生效”和“整体变慢”。", "",
         f"> {cd['tier_rule']}", "",
         "> **效应量边界**：历史 CV 属于原 workload/窗口，不是通用 5% 或 2σ 准入阈值。"
         "使用同 host/epoch/pass/shape 的独立 n3 range/SD 与 own A/A；AAmax 是描述性量，不是 CI "
         "或不同剂量/时长的 ambient bound。指令数是否稳定也应核匹配样本，不因某旧组 CV=0 而省略重复。", ""]
    order = {"T1": 0, "T2": 1, "T3": 2}
    for tier in ("T1", "T2", "T3"):
        grp = [g for g in cd["groups"] if g["tier"] == tier]
        if not grp:
            continue
        head, why = _TIER_HEAD[tier]
        L += [f"### {tier} — {head}（{len(grp)} 个）", "", why, ""]
        for g in sorted(grp, key=lambda x: x["bottleneck"]):
            L += [f"#### `{g['bottleneck']}` — {g['title']}", ""]
            L += ["| 主指标 | 分母性质 |", "|---|---|"]
            for mid, kind in sorted(g["denominators"].items()):
                L.append(f"| `{mid}` | {_KIND_TEXT.get(kind, kind)} |")
            L.append("")
            if g.get("lever"):
                L += [f"- **杠杆**：{g['lever']}"]
            if g.get("null_control"):
                L += [f"- **阴性对照**：{g['null_control']}"]
            if g.get("measured_counters"):
                L += [f"- **已实测的底层计数器**：{', '.join('`'+c+'`' for c in g['measured_counters'])}"]
            if g.get("blocker"):
                L += [f"- 🔴 **先解决**：{g['blocker']}"]
            L.append("")
    return L


def render_semantic_digest(data: dict) -> list[str]:
    """Collect every "this metric means X" assertion into one reviewable section.

    Coverage errors are now catchable mechanically; semantic errors are not. The failure
    mode is a display name that asserts more than the vendor description supports — a
    derived metric called "LDS address conflict" whose counter actually measures a
    read-after-write hazard. Those only surface when a domain reader scans the claims
    side by side, so the claims have to be in one place instead of spread over 12 pages.
    """
    if not P.get("semantic_digest"):
        return []
    rows = [m for m in data["metrics"] if m.get("caveat")]
    if not rows:
        return []
    fan: dict[str, int] = {}
    primary: set[str] = set()
    for b in data["bottlenecks"]:
        primary |= set(b.get("primary_metrics", []))
        for k in ("primary_metrics", "secondary_metrics"):
            for mid in b.get(k, []):
                fan[mid] = fan.get(mid, 0) + 1
    rows.sort(key=lambda m: (-(fan.get(m["id"], 0)), m["id"]))

    L = ["", "## 语义断言汇总（供人工复核）", "",
         "本节把所有**“这个指标的含义是 X”**式断言集中于一处。原因：覆盖问题（“查过没有”）已可由 "
         "`--check` 机械校验，**语义问题不能**——名字与厂商描述不一致时不会报错，只会安静地传播。"
         "典型例：`LDSAddressConflictStallRate` 的底层计数器实测的是 **read-after-write hazard**，"
         "不是“地址冲突”。",
         "", "扫读建议：只看「厂商原文」与「本表读法」两列是否真的说同一件事；"
         "**扇出高者优先**（错了影响的下游结论多）。", "",
         "| 扇出 | 指标 | 本表命名 | 语义限定 |", "|---|---|---|---|"]
    for m in rows:
        f = fan.get(m["id"], 0)
        star = "**主**" if m["id"] in primary else ""
        L.append(f"| {f}{star} | `{m['id']}` | {_cell(m['name'])} | {_cell(m['caveat'])} |")
    L += ["", f"共 {len(rows)} 条。未列出的指标表示**尚未标注语义限定**——"
          "这不代表它们没有陷阱，只代表还没人核过。"]
    return L


def render_query(data: dict) -> str:
    L = [f"<!-- GENERATED by scripts/bottleneck_pmc.py from {DATA_REL} — do not hand-edit. -->",
         "<!-- Classification: PRIVATE. All links are portable relative paths. -->", "",
         P["query_title"], "",
         P["query_intro"],
         f"机器查询：`{P['cli']} <瓶颈或别名> --json`；采集清单：`--emit-pmc <瓶颈>`。", "",
         P["query_table_head"], "|---|---|---|---|---|---|"]
    metrics = _idx(data["metrics"])
    for b in data["bottlenecks"]:
        pm = "<br>".join(f"`{m}` ({', '.join(metrics[m]['counters']) or 'trace'})" for m in b["primary_metrics"])
        extra = [p for p in b["passes"] if p not in data["triage"]["passes"]]
        if P["techniques_mode"] == "geak":
            last = f"{sum(1 for t in b['techniques'] if t['verdict'] == 'effective')}/{len(b['techniques'])}"
            tail = b.get("kernelwiki") or "—"
        else:
            last = str(len(b.get("hypotheses", [])))
            tail = b.get("kernelwiki") or "—"
        L.append(f"| {_cell(', '.join(b['aliases'][:5]))} | [{b['title']}](../{WIKI_DIR_REL}/{page_id(b['id'])}.md) | {pm} | "
                 f"{', '.join('`'+p+'`' for p in extra) or '—'} | {last} | {tail} |")
    L += ["", f"分诊与 pass 目录：[{TRIAGE_PAGE}](../{WIKI_DIR_REL}/{TRIAGE_PAGE}.md) · "
          f"来源：[{SOURCE_PAGE}](../{WIKI_DIR_REL}/{P['source_page_file']})", "",
          "## 计数器 → 瓶颈（反查）", "",
          P["query_counter_note"], "",
          "| 计数器 | block / 表达式 | stage-0 结论 | 指标 | 瓶颈 |", "|---|---|---|---|---|"]
    names = sorted({c for m in data["metrics"] for c in m["counters"]} | {c for p in data["passes"] for c in p["counters"]})
    for n in names:
        u = counter_usage(data, n)
        d = u["definition"]
        L.append(f"| `{n}` | {d.get('block') or _cell(d.get('expression'))} | {_cell(d.get('verdict') or '—')} | "
                 f"{', '.join(u['metrics']) or '—'} | {', '.join(u['bottlenecks']) or '—'} |")
    L.append("")
    return "\n".join(L)


def render_extra_counters(data: dict) -> str:
    """rocprofv3 `-E` file defining every *_ACCUM counter a pass uses (format as used on job 7272 in stage 0)."""
    used = list(dict.fromkeys(c for p in data["passes"] for c in p["counters"] if is_accum(data, c)))
    L = [f"# GENERATED by scripts/bottleneck_pmc.py from {DATA_REL} - do not hand-edit.",
         "# rocprofv3 1.1.0 silently drops *_ACCUM names unless they are defined with `-E <this file>`.",
         "rocprofiler-sdk:", "  counters-schema-version: 1", "  counters:"]
    for n in used:
        expr = data["counters"][n]["expression"]
        L += [f"  - name: {n}", f"    description: {expr}", "    properties: []", "    definitions:",
              f"    - architectures: [{data['gfx']}]", f"      expression: {expr}"]
    return "\n".join(L) + "\n"


def render_pass_files(data: dict) -> dict[str, str]:
    out: dict[str, str] = {}
    for g in sorted({p["group"] for p in data["passes"]}):
        out[f"{g}.txt"] = "".join("pmc: " + " ".join(p["counters"]) + "\n"
                                  for p in data["passes"] if p["group"] == g)
    for b in data["bottlenecks"]:
        text = emit_pmc(data, b)
        if text:
            out[f"bottleneck-{b['id']}.txt"] = text
    readme = [P["pass_readme_title"].format(data_rel=DATA_REL), ""]
    readme += [line.format(extra=EXTRA_COUNTERS, cli=P["cli"],
                           runtime_binding=data["evidence_status"]["runtime_binding"])
               for line in P["pass_readme_body"]]
    readme += ["", "| file | passes |", "|---|---|"]
    for name, text in out.items():
        readme.append(f"| `{name}` | {text.count('pmc:')} |")
    if P["emit_extra_counters"]:
        out[EXTRA_COUNTERS] = render_extra_counters(data)
        readme.append(f"| `{EXTRA_COUNTERS}` | — (`-E` counter definitions) |")
    out["README.md"] = "\n".join(readme) + "\n"
    return out


def rendered_outputs(root: Path, data: dict) -> dict[Path, str]:
    from lib.wiki_core import load_pack
    try:
        pack_ids = set(load_pack(root).pages.keys())
    except Exception:
        pack_ids = None
    if pack_ids is not None:
        pack_ids |= {page_id(b["id"]) for b in data["bottlenecks"]} | {TRIAGE_PAGE, SOURCE_PAGE}
    out: dict[Path, str] = {}
    w = root / WIKI_DIR_REL
    for b in data["bottlenecks"]:
        out[w / f"{page_id(b['id'])}.md"] = render_bottleneck_page(data, b, pack_ids)
    out[w / f"{TRIAGE_PAGE}.md"] = render_triage_page(data, pack_ids)
    out[w / P["source_page_file"]] = render_source_page(data)
    out[root / QUERY_REL] = render_query(data)
    for name, text in render_pass_files(data).items():
        out[root / PASS_DIR_REL / name] = text
    return out


def generated_page_ids(data: dict) -> list[str]:
    return [page_id(b["id"]) for b in data["bottlenecks"]] + [TRIAGE_PAGE, SOURCE_PAGE]


# ------------------------------------------------------------------- check

# Phrases that assert something is absent **from the source material**.
#
# Deliberately narrow: it must be a claim about the corpus, not about the hardware. "LDS0 and
# LDS1 do not contend" is a mechanism statement and needs no search scope; "config.yaml has no
# such counter" is a retrieval claim and does. The first draft of this matched any 不存在 and
# immediately produced a false positive on a mechanism sentence.
_CORPUS = r"(?:config(?:\.yaml)?|SPG|[Pp]erfmon|wiki|文档|资料|源文|手册|spec|原文|表里|本表|清单)"
_ABSENCE_RE = re.compile(
    rf"{_CORPUS}[^。;\n]{{0,40}}(?:里|中|内|侧)?[^。;\n]{{0,20}}"
    rf"(?:没有找到|没有对应|无对应|未找到|查不到|都没有|也没有|没有任何|均无|并无)"
    rf"|(?:没有找到|未找到|查不到|无对应|没有对应)[^。;\n]{{0,30}}{_CORPUS}"
    rf"|no (?:such|corresponding|matching)[^.;\n]{{0,30}}(?:counter|entry|event|name)"
    rf"|not (?:present|available|found) in [^.;\n]{{0,30}}{_CORPUS}",
    re.I)
# Markers that the absence was established by an actual search.
_SEARCHED_RE = re.compile(r"已查[：:]|查过[：:]|searched[：:]|sources searched[：:]", re.I)


def check_absence_claims(data: dict) -> list[str]:
    """A negative claim carries its scope.

    Reporting "X is not in the material" is a claim like any other. Four times in one session
    a literal-term search came up empty and was written up as absence, while the fact sat in a
    primary source under a different name (a latency stored as a level counter, divergence as
    an EXEC-mask change). Once such a claim is recorded, later work builds on it silently.

    So: any entry asserting absence must also say what was searched.
    """
    errs: list[str] = []
    for field in ("open_questions", "closed_questions", "collection_notes"):
        for i, entry in enumerate(data.get(field, [])):
            if not isinstance(entry, str):
                continue
            hit = _ABSENCE_RE.search(entry)
            if hit and not _SEARCHED_RE.search(entry):
                errs.append(
                    f"{field}[{i}]: asserts absence ({hit.group(0)!r}) without naming what was "
                    f"searched — add '已查：<sources>' / 'searched: <sources>'. "
                    f"Not-found and not-looked-for are different states.")
    return errs


# Words that mark a condition in a vendor counter description. A short display name almost
# never survives them intact: three sweeps over the MI450 map found 28 metrics whose name
# asserted more than the description supported, and the qualifier was nearly always in the
# second half of the sentence -- the part a summary drops.
# Words that mark a *measurement* condition in a stage-0 verdict note: the metric was
# validated on one family/shape/kernel, or only under a stated assumption. Distinct from
# _QUALIFIER_RE (which scans vendor descriptions); this one scans our own evidence notes.
_SCOPE_WORD_RE = re.compile(
    r"(\bon this\b|\bfamily\b|\bprovisional\b|\bpure loop\b|\bexact only\b|"
    r"\bonly at\b|\bonly because\b|\bassum\w+|\bevaluated at\b|\bwithin\b|"
    r"\bdegenerate\b|\buntestable\b|\bper-SIMD\b|\bjoint with\b)", re.I)

_QUALIFIER_RE = re.compile(
    r"\b(excluding|regardless|except|unless|only|but|rather than|does not|doesn't|"
    r"may be more|falls short|post-bank|per[- ](?:simd|bank|vec32)|normalized|"
    r"with a request pending|not windowed|unwindowed)\b", re.I)


def check_qualified_descriptions(data: dict) -> list[str]:
    """A metric whose vendor description carries a qualifier must carry a caveat.

    This does not verify the caveat is *correct* -- nothing here can. It verifies that a
    qualifier was noticed at all, which is the step that failed 28 times.
    """
    if not P.get("semantic_digest"):
        return []
    descs = data.get("counter_descriptions") or {}
    if not descs:
        return []
    errs: list[str] = []
    for m in data["metrics"]:
        if m.get("caveat"):
            continue
        for r in sorted({x for c in m["counters"] for x in raw_deps(data, c)}):
            hit = _QUALIFIER_RE.search(descs.get(r, ""))
            if hit:
                errs.append(
                    f"metric {m['id']}: {r} description contains {hit.group(0)!r} but the "
                    f"metric has no caveat — a qualifier that a short name cannot carry "
                    f"must be recorded (see SKILL.md)")
                break
    return errs


# A counter's NAME and its vendor DESCRIPTION can disagree. The name wins for sizes
# (32B/64B/...): two counters differing only in size cannot both describe the same byte count,
# so the description is the copy-paste error. The description wins for mechanism ("conflict"
# vs "read-after-write hazard"). Either way the disagreement must be recorded, because a
# reader who sees only one of the two draws the wrong conclusion.
_SIZE_IN_NAME = re.compile(r"_(\d+)B(?:_|$)")
_SIZE_IN_DESC = re.compile(r"\b(32|64|96|128|256)[- ]?(?:byte|B)\b")


def check_name_description_agreement(data: dict) -> list[str]:
    """Metrics whose counters have a name/description mismatch must carry a caveat."""
    if not P.get("semantic_digest"):
        return []
    descs = data.get("counter_descriptions") or {}
    if not descs:
        return []
    errs: list[str] = []
    for m in data["metrics"]:
        if m.get("caveat"):
            continue
        for r in sorted({x for c in m["counters"] for x in raw_deps(data, c)}):
            ds = descs.get(r, "")
            if not ds:
                continue
            nm_sz = set(_SIZE_IN_NAME.findall(r))
            ds_sz = set(_SIZE_IN_DESC.findall(ds))
            if nm_sz and ds_sz and not (nm_sz & ds_sz):
                errs.append(
                    f"metric {m['id']}: {r} name says {sorted(nm_sz)}B, description says "
                    f"{sorted(ds_sz)}B — name wins, but the conflict needs a caveat")
                break
            if "CONFLICT" in r and re.search(r"hazard", ds, re.I):
                errs.append(
                    f"metric {m['id']}: {r} is named CONFLICT but the vendor calls it a "
                    f"hazard — different mechanism, needs a caveat")
                break
    return errs


def check(root: Path, data: dict) -> list[str]:
    errs: list[str] = []
    errs += check_absence_claims(data)
    errs += check_qualified_descriptions(data)
    errs += check_name_description_agreement(data)
    ctr = data["counters"]
    metrics = _idx(data["metrics"])
    passes = _idx(data["passes"])
    bud = data["block_budget"].get(data["gfx"], {})
    for n, d in ctr.items():
        if ("block" in d) == ("expression" in d):
            errs.append(f"counter {n}: exactly one of block/expression required")
        if "expression" in d and base_counter(data, n) not in ctr:
            errs.append(f"counter {n}: base counter {base_counter(data, n)} not in table")
    for m in data["metrics"]:
        for c in m["counters"]:
            if c not in ctr:
                errs.append(f"metric {m['id']}: unknown counter {c}")
        for f in m.get("trace", []):
            if f not in data["trace_fields"]["fields"]:
                errs.append(f"metric {m['id']}: unknown trace field {f}")
        if m.get("same_pass") and m["counters"] and not any(set(m["counters"]) <= set(p["counters"]) for p in data["passes"]):
            errs.append(f"metric {m['id']}: same_pass but no pass holds all of {m['counters']}")
        if m.get("verdict") not in METRIC_VERDICTS:
            errs.append(f"metric {m['id']}: verdict {m.get('verdict')!r} not in {list(METRIC_VERDICTS)}")
        if m.get("verdict_r2") is not None and m["verdict_r2"] not in METRIC_VERDICTS:
            errs.append(f"metric {m['id']}: verdict_r2 {m['verdict_r2']!r} not in {list(METRIC_VERDICTS)}")
        if not m.get("verdict_evidence"):
            errs.append(f"metric {m['id']}: verdict_evidence missing")
        if m.get("verdict") == "open" and not (m.get("verdict_note") or m.get("correction") or m.get("caveat")):
            errs.append(f"metric {m['id']}: open verdict needs a reason (verdict_note/correction/caveat)")
        # A formula-ok verdict whose evidence names a condition must render that condition.
        # The condition usually lives in verdict_note, but only `caveat` is rendered (the
        # metric row and the semantic digest both key off caveat), so a scope recorded only
        # in verdict_note disappears from every output while --check stays green. That is how
        # cu_util ("on this 4-wave/WG family") and se_util ("provisional ... at rho_bc = 1")
        # reached the pages as unqualified green ticks.
        if m.get("verdict") == "formula-ok" and not m.get("caveat"):
            hit = _SCOPE_WORD_RE.search(m.get("verdict_note") or "")
            if hit:
                errs.append(
                    f"metric {m['id']}: verdict_note names a condition ({hit.group(0)!r}) but the "
                    f"metric has no caveat — that scope would not render anywhere (see SKILL.md)")
        if m.get("verdict_r2") and m["verdict_r2"] != m.get("verdict") and not m.get("correction"):
            errs.append(f"metric {m['id']}: verdict differs from verdict_r2 without a `correction`")
    # A triage rule must be computable from the counters its own tier collects. The T1 rule
    # "l2_fabric_read_bw + l2_fabric_write_bw near hbm_peak" named a metric needing
    # TCC_EA0_WRREQ_64B_sum, which only the T2 passes carry -- so the rule could not be
    # evaluated from a T1 capture, and the triage page contradicted itself about it.
    # Missing is not zero, and a counter from another replay is not the same execution.
    _triage_ctrs = {c for p in data["passes"] if p["id"] in data["triage"]["passes"]
                    for c in p["counters"]}
    for rule in data["triage"].get("rules", []):
        # Only the decision predicate is checked. Text after the first full-width comma is
        # prose explaining what is NOT available at this tier (and is allowed to name a
        # T2-only metric); treating it as part of the predicate would make the honest
        # explanation itself trip the gate.
        predicate = re.split(r"(?:[。，]|\.\s)", rule.get("if", ""), maxsplit=1)[0]
        for m in data["metrics"]:
            if m["id"] in predicate and m.get("counters"):
                missing = [c for c in m["counters"] if c not in _triage_ctrs]
                if missing:
                    errs.append(
                        f"triage rule {rule['if'][:40]!r}: metric {m['id']} needs {missing} "
                        f"which no triage pass collects — rule is not computable at T1")
    # A follow-up is the escape hatch for a decision T1 cannot make, so it has to be
    # honest in the other direction: the pass it names must actually collect what its
    # check reads. Otherwise "go capture X" sends the reader to a capture that still
    # cannot answer the question, which is the same defect one tier down.
    _by_pass = {p["id"]: set(p["counters"]) for p in data["passes"]}
    _bot_ids = {b["id"] for b in data["bottlenecks"]}
    for fu in data["triage"].get("followups", []):
        pid = fu.get("collect")
        if pid not in _by_pass:
            errs.append(f"triage followup {fu.get('check','')[:40]!r}: unknown pass {pid!r}")
            continue
        suspect = (fu.get("suspect") or "").split("（")[0].strip()
        if suspect and suspect not in _bot_ids:
            errs.append(f"triage followup {pid}: suspect {suspect!r} is not a bottleneck id")
        for m in data["metrics"]:
            if m["id"] in fu.get("check", "") and m.get("counters"):
                missing = [c for c in m["counters"] if c not in _by_pass[pid]]
                if missing:
                    errs.append(
                        f"triage followup {pid}: metric {m['id']} needs {missing} which "
                        f"pass {pid} does not collect — the follow-up cannot answer it either")
    for p in data["passes"]:
        for c in p["counters"]:
            v = ctr.get(c, {}).get("verdict")
            if c in ctr and (v is None or not v.startswith(COUNTER_VERDICTS)):
                errs.append(f"counter {c} (pass {p['id']}): missing or unknown verdict {v!r}")
    for p in data["passes"]:
        unknown = [c for c in p["counters"] if c not in ctr]
        for c in unknown:
            errs.append(f"pass {p['id']}: unknown counter {c}")
        if len(set(p["counters"])) != len(p["counters"]):
            errs.append(f"pass {p['id']}: duplicate counter")
        if unknown:
            continue
        acc = [c for c in p["counters"] if is_accum(data, c)]
        if len(acc) > 1:
            errs.append(f"pass {p['id']}: more than one *_ACCUM {acc}")
        for a in acc:
            if base_counter(data, a) in p["counters"]:
                errs.append(f"pass {p['id']}: {a} listed with its raw level counter")
        if P["enforce_block_budget"]:
            exempt = set(data["block_budget"].get("no_budget_blocks", []))
            for blk, n in slot_usage(data, p["counters"]).items():
                if blk in exempt:
                    continue
                if blk not in bud:
                    errs.append(f"pass {p['id']}: block {blk} has no budget")
                elif n > bud[blk]:
                    errs.append(f"pass {p['id']}: block {blk} uses {n} > budget {bud[blk]}")
        elif len(p["counters"]) > data["block_budget"].get("max_counters_per_pass", 10**9):
            errs.append(f"pass {p['id']}: {len(p['counters'])} counters exceeds "
                        f"max_counters_per_pass {data['block_budget']['max_counters_per_pass']}")
    for pid in data["triage"]["passes"]:
        if pid not in passes:
            errs.append(f"triage: unknown pass {pid}")
    seen_alias: dict[str, str] = {}
    for b in data["bottlenecks"]:
        for k in ("primary_metrics", "secondary_metrics"):
            for m in b[k]:
                if m not in metrics:
                    errs.append(f"bottleneck {b['id']}: unknown metric {m}")
        for p in b["passes"]:
            if p not in passes:
                errs.append(f"bottleneck {b['id']}: unknown pass {p}")
        if P["techniques_mode"] == "geak":
            for t in b["techniques"]:
                if t["verdict"] not in VERDICT_LABEL:
                    errs.append(f"bottleneck {b['id']}: bad verdict {t['verdict']}")
                if not t["card"].endswith(".md") or "/" in t["card"]:
                    errs.append(f"bottleneck {b['id']}: card must be a GEAK learned/ filename: {t['card']}")
        else:
            if b.get("techniques"):
                errs.append(f"bottleneck {b['id']}: techniques must be empty when there are no measured cards")
            if not b.get("hypotheses"):
                errs.append(f"bottleneck {b['id']}: needs at least one hypothesis")
            for t in b.get("hypotheses", []):
                for k in ("lever", "mechanism", "verify"):
                    if not t.get(k):
                        errs.append(f"bottleneck {b['id']}: hypothesis missing {k}")
        for a in [b["id"]] + b["aliases"]:
            k = a.lower()
            if k in seen_alias and seen_alias[k] != b["id"]:
                errs.append(f"alias {a!r} used by both {seen_alias[k]} and {b['id']}")
            seen_alias[k] = b["id"]
        if b["id"] not in EXTRA_RELATED:
            errs.append(f"bottleneck {b['id']}: missing EXTRA_RELATED entry")
    if errs:
        return errs
    for path, text in rendered_outputs(root, data).items():
        if not path.is_file():
            errs.append(f"stale: {path.relative_to(root)} missing (run --render)")
        elif path.read_text(encoding="utf-8") != text:
            errs.append(f"stale: {path.relative_to(root)} differs from render (run --render)")
    manifest = json.loads((root / "data" / "manifest.json").read_text(encoding="utf-8"))
    for pid in generated_page_ids(data):
        if pid not in manifest["pages"]:
            errs.append(f"manifest.json: {pid} not listed")
    if SOURCE_PAGE not in manifest["sources"]:
        errs.append(f"manifest.json: {SOURCE_PAGE} not in sources")
    return errs


def _avail_names(avail_text: str) -> set[str]:
    """Counter names from `rocprofv3 -L` output. Prefer `Counter_Name : X` lines; fall back to bare tokens
    only when the text has no such lines (plain name lists, test fixtures)."""
    names = set(re.findall(r"Counter_Name\s*:\s*([A-Za-z0-9_]+)", avail_text))
    return names or set(re.findall(r"[A-Z][A-Z0-9_]+", avail_text))


def check_avail(data: dict, avail_text: str) -> dict[str, list[str]]:
    """Classify every plan counter against `rocprofv3 -L` output.

    missing:  the counter and (for reduce()) its base are not listed -> cannot be collected.
    needs_extra_counters: an accumulate(...) counter whose own name is not listed. rocprofv3 1.1.0
      silently DROPS such names (rc=0, no row) unless they are defined via `-E <extra_counters.yaml>`;
      found on job 7272, 2026-09-28. Its base being listed is NOT sufficient.
    """
    names = _avail_names(avail_text)
    used = {c for p in data["passes"] for c in p["counters"]}
    missing, needs_extra = [], []
    for c in sorted(used):
        if c in names:
            continue
        if is_accum(data, c):
            (needs_extra if base_counter(data, c) in names else missing).append(c)
        elif base_counter(data, c) not in names:
            missing.append(c)
    return {"missing": missing, "needs_extra_counters": needs_extra}


# --------------------------------------------------------------------- cli

def _print_bottleneck_text(e: dict) -> None:
    print(f"## {e['title']}  [{e['id']}]  page: {e['page']}")
    print(f"symptom: {e['symptom']}")
    print("primary metrics:")
    for m in e["primary_metrics"]:
        print(f"  - {m['id']} [{m.get('verdict', '?')}]: {m['formula']}")
    if e["secondary_metrics"]:
        print("secondary metrics: " + ", ".join(m["id"] for m in e["secondary_metrics"]))
    print(f"confirm: {e['confirm']}")
    print(f"refute:  {e['refute']}")
    print(f"PMC blind spot: {e['pmc_blind']}")
    print("passes:")
    for p in e["passes"]:
        print(f"  pmc: {' '.join(p['counters'])}")
    print(f"{P['gfx']}: {e[P['note_key']]}")
    if P["techniques_mode"] == "geak":
        print("techniques:")
        for t in e["techniques"]:
            print(f"  [{t['verdict']}] {t['lever']} — {t['effect']}\n      {t['card_url']}")
    else:
        print("candidate levers (unvalidated):")
        for t in e.get("hypotheses", []):
            print(f"  - {t['lever']}\n      机制: {t['mechanism']}\n      验证: {t['verify']}")
    print()


def main() -> int:
    use_utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("query", nargs="?", default="")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--counter")
    ap.add_argument("--metric")
    ap.add_argument("--triage", action="store_true")
    ap.add_argument("--emit-pmc", metavar="BOTTLENECK", nargs="?", const="")
    ap.add_argument("--check-avail", metavar="FILE")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--json", action="store_true", dest="as_json")
    ap.add_argument("--repo-root", default=None)
    ap.add_argument("--arch", default="mi350", choices=sorted(PROFILES),
                    help="which arch map to operate on (default: mi350)")
    a = ap.parse_args()
    set_profile(a.arch)
    root = Path(a.repo_root) if a.repo_root else _SKILL_ROOT
    data = load_data(root)
    out = lambda obj: print(json.dumps(obj, indent=2, ensure_ascii=False))  # noqa: E731

    if a.check:
        errs = check(root, data)
        if a.as_json:
            out({"passed": not errs, "errors": errs})
        else:
            print("[OK] bottleneck PMC map consistent." if not errs else "[FAIL]\n  - " + "\n  - ".join(errs))
        return 0 if not errs else 1
    if a.render:
        errs = [e for e in check(root, data) if not e.startswith(("stale:", "manifest.json:"))]
        if errs:
            print("[FAIL] data invalid, not rendering:\n  - " + "\n  - ".join(errs), file=sys.stderr)
            return 1
        for path, text in rendered_outputs(root, data).items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
            print(f"wrote {path.relative_to(root)}")
        return 0
    if a.check_avail:
        r = check_avail(data, Path(a.check_avail).read_text(encoding="utf-8", errors="replace"))
        if a.as_json:
            out(r)
        else:
            if not r["missing"] and not r["needs_extra_counters"]:
                print("all plan counters listed by name")
            if r["missing"]:
                print("absent from rocprofv3 -L output:\n  " + "\n  ".join(r["missing"]))
            if r["needs_extra_counters"]:
                print("accumulate counters not listed by name — collect with `rocprofv3 -E <extra_counters.yaml>`"
                      " or they are silently dropped:\n  " + "\n  ".join(r["needs_extra_counters"]))
        return 0 if not r["missing"] else 1
    if a.emit_pmc is not None:
        if a.emit_pmc == "":
            sys.stdout.write(emit_pmc(data, None))
            return 0
        hits = find_bottleneck(data, a.emit_pmc)
        if len(hits) != 1:
            print(f"need exactly one bottleneck, matched {[h['id'] for h in hits]}", file=sys.stderr)
            return 1
        text = emit_pmc(data, hits[0])
        sys.stdout.write(text or "# no PMC for this bottleneck: use --kernel-trace --runtime-trace\n")
        return 0
    if a.counter:
        if a.counter not in data["counters"]:
            print(f"unknown counter {a.counter} (not in the {P['gfx']} plan table)", file=sys.stderr)
            return 1
        u = counter_usage(data, a.counter)
        out(u) if a.as_json else print(json.dumps(u, ensure_ascii=False, indent=1))
        return 0
    if a.metric:
        m = _idx(data["metrics"]).get(a.metric)
        if not m:
            print(f"unknown metric {a.metric}", file=sys.stderr)
            return 1
        out(m) if a.as_json else print(json.dumps(m, ensure_ascii=False, indent=1))
        return 0
    if a.triage:
        t = dict(data["triage"], pmc=emit_pmc(data, None).splitlines())
        out(t) if a.as_json else print(json.dumps(t, ensure_ascii=False, indent=1))
        return 0
    if a.list or not a.query:
        rows = [{"id": b["id"], "title": b["title"], "page": page_id(b["id"]), "aliases": b["aliases"]}
                for b in data["bottlenecks"]]
        if a.as_json:
            out(rows)
        else:
            for r in rows:
                print(f"{r['id']:22s} {r['title']}  ({', '.join(r['aliases'][:4])})")
        return 0
    hits = find_bottleneck(data, a.query)
    if not hits:
        if a.as_json:
            out([])
        else:
            print("No bottleneck matched. Try --list.")
        return 0
    exp = [expand_bottleneck(data, h) for h in hits]
    if a.as_json:
        out(exp)
    else:
        for e in exp:
            _print_bottleneck_text(e)
    return 0


if __name__ == "__main__":
    sys.exit(main())
