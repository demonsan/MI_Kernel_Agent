#!/usr/bin/env python3
"""
Build data/mi450_bottleneck_pmc.json for kernel-wiki.

Every counter name, block, event number and derived-metric expression is resolved from the
gfx1250 counter definitions bundled with the mi450-pmc-collect skill
(skills/mi450-pmc-collect/counters/config.yaml). A name that does not resolve is a hard
error: the map must never contain a counter this ASIC's definitions do not have.

Nothing here is measured. Every metric verdict is `unvalidated`.
"""
from __future__ import annotations
import json, re, sys, collections
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]          # skills/kernel-wiki
CONFIG = SKILL.parent / "mi450-pmc-collect" / "counters" / "config.yaml"
OUT = SKILL / "data" / "mi450_bottleneck_pmc.json"
CFG_REL = "skills/mi450-pmc-collect/counters/config.yaml"


# ------------------------------------------------------------------ config parse
def parse_config(path: Path) -> dict:
    txt = path.read_text(encoding="utf-8", errors="replace")
    out: dict[str, dict] = {}
    for part in re.split(r"\n  - name: ", txt)[1:]:
        name = part.split("\n", 1)[0].strip()
        blk = re.search(r"^      block: (\S+)", part, re.M)
        ev = re.search(r"^      event: (\d+)", part, re.M)
        ex = re.search(r"^      expression: (.+)$", part, re.M)
        de = re.search(r"^    description: (.*)$", part, re.M)
        desc = (de.group(1).strip() if de else "")
        if len(desc) >= 2 and desc[0] == desc[-1] and desc[0] in "'\"":
            desc = desc[1:-1]
        out[name] = {"block": blk.group(1) if blk else None,
                     "event": int(ev.group(1)) if ev else None,
                     "expression": ex.group(1).strip() if ex else None,
                     "description": desc}
    return out


CFG = parse_config(CONFIG)
ERRORS: list[str] = []


def raw_names(expr: str) -> list[str]:
    """Identifiers in an expression that are counter names (not functions/keywords/numbers)."""
    toks = re.findall(r"[A-Za-z_][A-Za-z0-9_]*", expr)
    skip = {"reduce", "accumulate", "sum", "max", "min", "avg", "HIGH_RES", "LOW_RES", "NONE"}
    return [t for t in toks if t not in skip]


COUNTERS: "collections.OrderedDict[str, dict]" = collections.OrderedDict()


def need(name: str) -> str:
    """Register a counter/derived name, resolving it from the vendor config. Returns the name."""
    if name in COUNTERS:
        return name
    c = CFG.get(name)
    if c is None:
        ERRORS.append(f"counter {name!r} is not defined for gfx1250 in {CFG_REL}")
        return name
    if c["expression"]:
        entry = {"expression": c["expression"], "verdict": "config-defined",
                 "note": c["description"] or "derived metric defined in the gfx1250 config"}
        COUNTERS[name] = entry
        for r in raw_names(c["expression"]):
            if r in CFG:
                need(r)
            # constants such as simd_count are config keywords, not counters; they are
            # deliberately not registered and not claimed to be counters.
    else:
        COUNTERS[name] = {"block": c["block"], "event": c["event"], "verdict": "config-defined",
                          "note": c["description"] or ""}
    return name


def M(mid, name, metric_name, unit, source_note, same_pass=True, caveat=None):
    """A metric that IS a vendor-defined derived counter (formula copied from the config)."""
    need(metric_name)
    c = CFG.get(metric_name)
    m = {"id": mid, "name": name, "formula": (c["expression"] if c else "?"),
         "unit": unit, "counters": [metric_name], "source": f"gfx1250-config:{metric_name}",
         "verdict": "unvalidated",
         "verdict_evidence": [f"{CFG_REL}: {metric_name}"],
         "verdict_note": source_note, "same_pass": same_pass}
    if caveat:
        m["caveat"] = caveat
    return m


def MC(mid, name, formula, unit, counters, source, note, same_pass=True, caveat=None):
    """A metric this map composes from raw counters (formula is OURS, hence inferred)."""
    for c in counters:
        need(c)
    m = {"id": mid, "name": name, "formula": formula, "unit": unit,
         "counters": list(counters), "source": source, "verdict": "unvalidated",
         "verdict_evidence": [f"{CFG_REL}: " + ", ".join(counters)],
         "verdict_note": note, "same_pass": same_pass}
    if caveat:
        m["caveat"] = caveat
    return m


CFGSRC = "gfx1250-config"
INF = "inferred"

# ---- MI450 A0 (gfx1250-strict) caveats. Source: MI400 SPG 1.1.2 / Table 4 / 1.1.4 and the
# LLVM gfx1250-strict feature set. Full detail: wiki/mi400/mi450-isa-a0-errata.md
A0 = (" 【A0】SPG 第 5 章（性能）整章数据均为 B0；A0 上的速率/延迟未验证"
      "（见 mi450-isa-a0-errata）。")
A0_VALU_SIDE = ("【A0 计数器 BUG，Tier A】SPG §1.1.4 第 2 条：A0 上 "
                "SQ_PERF_SEL_INST_CYCLES_VALU_SIDE 对 VOPD/VOPD3 不计数，而记入 core-macc"
                "（B0 状态原文未述，不可假定已修）。")
A0_WMMA_RATE = ("【A0】A0 的 WMMA F8/F4 为半速（B0 为 2x），且 F8 的中间累加尾数为 17 bit"
                "（B0 降为 13 bit）：占用率与数值行为都与 B0 不同，不可跨 stepping 比较。")
A0_FLOP_HALF = ("【A0】**P16 的 Ops/SIMD32 常数在 A0 上要减半**（F8/F4 半速）。"
                "即 A0 的 FLOP = 计数 × 常数 ÷ 2。用 B0 的常数算 A0 会高估一倍。")

# ---- 语义陷阱：厂商 description 的限定词与我给的中文名不一致之处（逐条核对 config.yaml 原文得出）。
LEVEL_NOT_BUSY = (
    "⚠**“活跃”≠“在干活”**。厂商原文：*\"the number of WGPS in the SE which have **at least one "
    "valid wave, regardless of whether that wave is doing anything or not**\"* ⇒ 这是 **occupancy 口径**"
    "（有没有驻留 wave），不是利用率口径（有没有在执行）。一个全员 stall 的 WGP 照样算活跃。"
    "要看“在干活”请用 wgp_util。")
SQ_VS_SQG = (
    "⚠**分母是“256 × 墙钟”，不是“本 SIMD 忙了多久”——已实测定量**"
    "（2026-10-01，gfx1250 **B0**，VMP 已 arm，d07-2）。\n"
    "① 固定每 wave 工作量、只改 waves/WG=1/2/4：`INSTS_VALU` 精确 **1 : 2.000 : 4.000**"
    "（地面真值 4096/wave，实测比 1.0015），而 `BUSY_CYCLES` 仅 **1 : 1.002 : 1.007**。\n"
    "② 固定 waves/WG、改 workgroup 数 1→256：`BUSY_CYCLES` 仅 **1 : 1.02**。\n"
    "⇒ 它对“占了多少硬件”**完全不敏感**。\n"
    "③ 改时长（iters 1k/4k/16k，占用不变）后用增量法解出："
    "**`BUSY_CYCLES` = 251.55 × kernel周期 + 3.58e6**（三点拟合误差 ±0.09%）。"
    "**251.55 ≈ 256 = 每 socket 的 active WGP 数**（差 1.7%，来自各 WGP 启停不同步）。\n"
    "⇒ **每 WGP 一个实例、已跨全部 256 个 WGP 求和，且空闲 WGP 同样在计数**。"
    "厂商 description 写的是 *\"Clock cycles while any SQs in **SE** reporting busy\"*，"
    "但量级对不上 SE（16 个）也对不上 SIMD（1024 个）——**按字面读 “SE” 会错 16 倍**。\n"
    "**后果**：per-SIMD 的分子 ÷ 本计数器 ≈ 真实占比 / 256，是被严重稀释的量，"
    "**不能读作“停顿占比”**。要真占比，分母用 `WAVE_CYCLES`（wave·cycle，已三次独立验证）"
    "或 `kernel周期 × 活跃 WGP 数`。")
LIVING_WAVES = (
    "分母 `SQ_PERF_SEL_WAVE_CYCLES` 是 **wave·cycle（wave 数 × 周期）**，不是单纯的周期数 —— "
    "厂商原文 *\"Incremented by **number of living (valid) waves each cycle**\"*，"
    "**已实测确认**（2026-09-30，gfx1250 A0）：waves/WG = 1/2/4 时 "
    "`WAVE_CYCLES / (waves × kernel_ns)` = **2.395 / 2.383 / 2.409**（三点一致，≈ shader clock GHz），"
    "而其自身比值为 1 : 1.962 : 4.117，随 wave 数线性增长。"
    "⇒ 分子若是“周期数”口径，比值不是“时间占比”而是“平均每周期有多少 wave 在等”。"
    "**只有分子同为 wave·cycle 口径时，才能读作时间占比。**")
REQ_AT_TAG = (
    "⚠ 分母 `GL2C_PERF_SEL_REQ` 厂商原文：*\"measured at the **tag block**. This **may be more than "
    "the number of requests arriving at the GL2C**\"* ⇒ 它不是到达请求数，比值会被系统性低估。")
MISS_INCLUDES_UC = (
    "⚠ `GL2C_PERF_SEL_MISS` 厂商原文：*\"**UC reads count as misses**\"* ⇒ uncached 读会压低命中率，"
    "与“缓存效率差”无关。kernel 若用了 UC/nt 访问，先剔除再解读。")
NONDET = (
    "厂商标 `{nondeterministic}`：同一 kernel 重复采集不保证一致，A/B 比较需多次取分布而非单次取值。")
ARB_LOSS = (
    "⚠**计的是“仲裁输了”，不是“管线忙不过来”**。厂商原文：*\"one or more wave **wants to issue** ... "
    "but **fails to win arbitration**\"* ⇒ 高值说明**发射端口竞争**，可能来自其它类型指令抢占；"
    "它**不**表示该功能单元饱和。要判断单元饱和请看对应的 util 指标。")
SMEM_FIFO = (
    "⚠ 与其它 issue_stall_* **机制不同**：厂商原文是 *\"arbiter wanted to issue SMEM but couldn't "
    "because **DCACHE input fifo was full**\"* ⇒ 这是**下游 FIFO 满**（反压），不是仲裁竞争。"
    "同一族指标里只有这一条是反压语义，**不可与其它 issue_stall_* 相提并论**。")
VMW_BUSY_DEN = (
    "⚠**分母不是 LDS 的忙周期**。`TX_PERF_SEL_VMW_VMW_BUSY` 厂商原文：*\"Total number of cycles where "
    "the **TCP** has work in its pipeline, including cycles when blocked\"* ⇒ 它是**整个 TCP（含 VMEM 路径）**"
    "的忙周期。LDS 静默而 VMEM 繁忙时，分母被抬高、比值被系统性**低估**。"
    "⇒ 该比值只能在**同一 kernel 的 A/B 之间**比较，不能当作绝对占比读。")
LEVEL_OVER_INSTS = (
    "⚠ 分子 `{level}` 是**在飞指令数逐周期累加**，分母是**指令条数** ⇒ 商为“平均在飞延迟”。"
    "该式成立的前提是**窗口内进出平衡**；若 kernel 结束时仍有在飞指令，尾部会被截断、延迟被低估。")
NOT_WINDOWED = (
    "厂商标 `Not windowed` / `Not windowable`：**该计数器不受采集窗口限制**，"
    "与带窗口的计数器相除前必须确认二者统计区间一致，否则比值无意义。")
INACTIVE_LANES = (
    "厂商注明 *\"**Does not count inactive lanes**\"* ⇒ 字节数已按实际活跃 lane 计，"
    "**不能**再乘 wave 宽度换算；发散严重的 kernel 这里会自然偏低，那是真实搬运量。")
ADDR_CONFLICT_IS_RAW = (
    "⚠**计数器名会误导**：`..._LDS_ADDR_CONFLICT*` 名字里是 “conflict”，但厂商描述是 "
    "*\"stalled by **read-after-write hazard** situations\"*（Perfmon P19 events 195–197）。"
    "⇒ 与 bank conflict 是**两种机制**：bank 冲突来自同周期撞 bank（`bank = ADDR[7:2]`），"
    "RAW 冒险来自写后立刻读同一地址。**padding / swizzle 能降前者，降不了后者。**")
PENDING_NOT_BUSY = (
    "⚠**分母是“有请求挂起”，不是“在做有效工作”**。厂商对 `*_PERF_SEL_BUSY` 的原文是 "
    "*\"Number of cycles **with a request pending**\"* ⇒ 请求卡在队列里也算 busy。"
    "该比值**只能读作“挂起期内的占比”**，不能读作硬件利用率；单元空转时分母不增长，比值反而显得健康。")
SPI_BUSY_DEN = (
    "⚠ 分母 `SPI_PERF_BUSY` 是 *\"Number of clocks **SPI** is busy\"*，**不是 kernel 全程周期** ⇒ "
    "SPI 空闲期不计入，比值会系统性偏高。kernel 越是启动受限，这个偏差越大。")
UNWINDOWED_MIX = (
    "⚠**分子未被采集窗口裁剪**（厂商标 `Not windowed` / `unwindowed`），分母通常是窗口内的计数 ⇒ "
    "二者统计区间不一致，短 kernel 或多 dispatch 场景下比值可能明显失真。")
SMEM_NORM_PAIR = (
    "分子分母**必须成对使用**：厂商注明 `INSTS_SMEM_NORM` 是 *\"normalized to match smem_level ... "
    "They both increment by **1, 2 or 4**, depending on the SMEM instruction\"* ⇒ "
    "**不可换成普通的 `INSTS_SMEM`**，否则分子分母的计数步长不同。"
    "厂商另注该延迟 *\"Falls slightly short of total request latency\"*（部分取指被拆成两个请求）。")
EMULATED_PAIR = (
    "分子分母均带 `emulated`（硬件近似）：比值的**绝对量级不可信**，只用于同 kernel 的 A/B 相对比较。")
PER_BANK = (
    "⚠ 两个计数器都带 `per-Bank`：SQC 有多个 bank，**比值是 bank 级的**。"
    "若 rocprofv3 按 bank 求和则命中率成立；若只取单 bank，代表性取决于 bank 间是否均衡——"
    "**上机前确认聚合方式**。厂商另注分母为 *\"**post-bank-serialization**\"*（已被 bank 串行化展开）"
    "⇒ 它不是原始请求数，bank 冲突会同时抬高分子分母。")
SECTOR_MISS_SCOPE = (
    "⚠ 分子 `SECTOR_MISS` 带两个方向相反的限定：*\"**includes** sectors missed due to tag miss, "
    "**as well as** sector misses on tag hit\"*（tag 命中但 sector 缺失也算），且 "
    "*\"**Does not include** duplicate misses (i.e. a hit on a **pending** sector)\"*（对已在途 sector "
    "的命中不计）。⇒ 它既比“tag miss”宽、又比“所有未命中”窄，**与 `TCPLookupHitRate` 不是互补关系**，"
    "两者相加没有意义。")
ATOMIC_BW_NOTE = (
    "⚠ 厂商注明 *\"(**actual read/write memory BW may be different**)\"* ⇒ 这是 atomic 的**数据量**，"
    "不等于 LDS 实际读写带宽（atomic 是读-改-写）。**不可与 load/store 字节相加**当作总流量。")
INST_CYCLES_TEX = (
    "⚠**分子不是总线忙周期，是“发送地址与数据所需的周期”**：厂商原文 *\"Number of cycles needed to "
    "**send addr and data** for TEX (buffer, image) instructions\"*，且带 `emulated`。"
    "⇒ 当作总线利用率会**高估**——它只含发送占用，不含总线空闲等待；"
    "且 TEX 仅覆盖 buffer/image 指令，不含 flat/global。")
C1C2_UNKNOWN = (
    "厂商标 `{C1}`/`{C2}`（config 中共出现 163 次），**含义未在任何随附文档中说明**；"
    "已查：config.yaml 全文、Perfmon 全 28 页、SPG 全文，均无图例。疑为计数器组/时钟域分组，"
    "**上机前不要假定同组可直接相除**。")
A0_NO_F4 = ("【A0】A0 没有 WMMA…_F4 指令（LLVM: B0 才有 wmma-f4-insts），该计数器预期恒为 0；"
            "读到 0 不代表精度没落地，而是硬件没有这条指令。")

# ---- SPI RA_* 系列的单位陷阱（source-reported，取自 config.yaml 的 description 原文）。
# 这几个厂商派生指标的分母都是 SPI_PERF_BUSY（"Number of clocks"），但分子单位不同。
_RA_HEAD = ("⚠**单位不统一**：分母 SPI_PERF_BUSY 是 clocks，")
RA_UNIT_CLOCK = (_RA_HEAD + "本指标分子也是 clocks（厂商原文 \"Number of clocks where ... can't take csn wave\"），"
                 "量纲成立，可读作占比。")
RA_UNIT_CU = (_RA_HEAD + "但本指标分子是**累计 CU 数**（厂商原文 \"**Sum of CU** where LDS can't take csn wave\"）。"
              "CU数/clocks **不是百分比**，每周期可加到多个 CU。只可用于同指标的 A/B 相对比较，"
              "**不可与 ra_vgpr_full / ra_barrier_full（clocks 基）比大小，也不可相加或取最大**。")
RA_UNIT_SIMD = (_RA_HEAD + "但本指标分子是**累计 SIMD 数**（厂商原文 \"**Sum of SIMD** where WAVE can't take csn wave\"）。"
                "同上：不是百分比，不可与 clocks 基的指标混比。")
RA_CSN = ("CSN = configured pipe，默认 pipe0 ⇒ 本值只反映 pipe0；"
          "跨 pipe 的计数不可互除。采集前需固定 pipe/queue/dispatch 过滤窗口。")
RA_UNIT_CLOCK += " " + RA_CSN
RA_UNIT_CU += " " + RA_CSN
RA_UNIT_SIMD += " " + RA_CSN
NOTE_DERIVED = "厂商派生指标，表达式逐字取自 gfx1250 config.yaml；单位与量级未上机确认。"
NOTE_COMPOSED = "本表自行组合的公式（inferred）：分子分母均为 config.yaml 中存在的计数器，但组合方式未经验证。"

metrics = [
    # ---- timing / launch (trace only)
    {"id": "kernel_ns", "name": "Kernel time", "formula": "End_Timestamp - Start_Timestamp",
     "unit": "ns", "counters": [], "trace": ["Start_Timestamp", "End_Timestamp"],
     "source": "rocprofv3-kernel-trace", "verdict": "unvalidated",
     "verdict_evidence": ["rocprofv3 --kernel-trace CSV"],
     "verdict_note": "来自 kernel-trace 时间戳，不占计数器槽位。列名以实际 CSV 表头为准。"},
    {"id": "grid_wgs", "name": "Workgroups dispatched", "formula": "Grid_Size / Workgroup_Size",
     "unit": "workgroups", "counters": [], "trace": ["Grid_Size", "Workgroup_Size"],
     "source": "rocprofv3-kernel-trace", "verdict": "unvalidated",
     "verdict_evidence": ["rocprofv3 --kernel-trace CSV"],
     "verdict_note": "trace 字段；MI450 的 Grid_Size 语义（线程数 vs WG 数）未在本节点确认。"},

    # ---- occupancy / dispatch
    M("wgp_util", "WGP 忙比例（SE 内任一 SQ 报忙）", "WGPUtil", "ratio", NOTE_DERIVED,
      caveat="厂商原文：*\"Clock cycles while **any SQs in SE** reporting busy\"* ⇒ "
             "**SE 内只要有一个 SQ 忙就计入**，不反映 SE 内部的空闲分布。"
             "与 active_wgps 配合看：active 高而 util 低 = wave 驻留但没在执行。" + " " + NONDET),
    M("active_wgps", "平均有驻留 wave 的 WGP 数", "ActiveWGPs", "WGPs", NOTE_DERIVED,
      caveat=LEVEL_NOT_BUSY + " " + NONDET),
    M("spi_util", "SPI 忙比例（相对 GUI_ACTIVE）", "SPIUtil", "ratio", NOTE_DERIVED,
      same_pass=False,
      caveat="**本指标在 GRBM 预算=1 下无法单次 replay 采全**：需要 GRBM_PERF_SEL_SPI_BUSY 与 "
             "GRBM_PERF_SEL_GUI_ACTIVE 两个 GRBM 计数器。跨 replay 取比值，分子分母来自不同次运行，"
             "只在 kernel 行为稳定可复现时才有意义；波动大的 workload 不要用它下结论。"),
    M("wave_occupancy", "每 SE 在飞 wave（SPI 视角）", "SPIWaveOccupancyPerSE", "waves", NOTE_DERIVED,
      caveat="分母是 `SPI_PERF_BUSY`（*\"Number of clocks **SPI** is busy\"*），**不是 kernel 全程周期** ⇒ "
             "SPI 空闲期不计入，值会系统性偏高。与 SQ 侧的 wave 口径（living waves）**不是同一分母**，"
             "两者不可互相校验。"),
    M("wave_life", "wave 平均存活周期", "SQWaveLife", "cycles", NOTE_DERIVED,
      caveat=LIVING_WAVES + " 分母 `SQ_PERF_SEL_WAVES` 带 `emulated`+`global` 标记，与分子的 `C1` 域不同，商的绝对值需上机校准。"),
    M("wave_dispatch_rate", "wave 派发率", "SPIWaveDispatchRate", "waves/cycle", NOTE_DERIVED,
      caveat=SPI_BUSY_DEN),
    M("res_no_alloc", "资源申请未分配率", "SPIResourceNoAllocRate", "ratio", NOTE_DERIVED,
      caveat=SPI_BUSY_DEN),

    # ---- CPC→SPI 派发（Perfmon P13 "CPC-SPI: Workgroup Dispatch / Interface Stalls"）
    M("cpc_util", "CPC 忙比例", "CPCUtilization", "ratio", NOTE_DERIVED),
    M("spi_thread_dispatch_rate", "SPI 线程派发率", "SPIThreadDispatchRate", "threads/cycle", NOTE_DERIVED,
      caveat=SPI_BUSY_DEN),
    M("cpc_prealloc_stall", "SPI→CPC 预分配请求停顿率", "SPI_CPCPreAllocReqStallRate", "ratio", NOTE_DERIVED,
      caveat=SPI_BUSY_DEN),
    M("cpc_busy_workgroups", "CPC 微引擎在忙的工作组数", "CPCMicroEngineBusyWorkgroups", "workgroups", NOTE_DERIVED,
      caveat="⚠**单位不是工作组数**：分子 `CPC_PERF_SEL_ME1_DC0_SPI_BUSY` 厂商原文仅为 *\"CPC **Me1 Processor Busy**\"*，分母为 *\"CPC Busy\"* ⇒ 商是**忙比例**（ratio），派生指标名里的 Workgroups 无厂商依据。本表沿用厂商名，但**不要按工作组数解读**。"),
    MC("wave_commit_latency", "wave 从 ra_alloc 到 wavedone 的平均周期",
       "SPI_PERF_CSN_WAVE_IN_FLIGHT / SPI_PERF_CSN_WAVE", "cycles",
       ["SPI_PERF_CSN_WAVE_IN_FLIGHT", "SPI_PERF_CSN_WAVE"], INF,
       "对应 Perfmon P27 面板的 *\"WG/Cluster/GOG **commit latency**\"*。"
       "`CSN_WAVE_IN_FLIGHT` 厂商原文 *\"Number of waves in flight **from ra_alloc to wavedone**\"* "
       "是 level 型（每周期累加在飞数），除以 wave 数即得平均驻留周期 —— 这就是“提交到完成”的延迟。"
       "与 `SPIWaveLifePerSE`（用 ALL_WAVE_IN_FLIGHT，含非 CS 波）的区别：本指标只算 compute。",
       caveat="level/count 型商：是**平均值**不是分布，掩盖长尾。CSN 前缀同样受 CSN=configured pipe（默认 pipe0）限制。"),
    MC("gog_rewind", "GOG 分配回滚次数", "SPI_PERF_RA_GOG_REWIND", "count",
       ["SPI_PERF_RA_GOG_REWIND"], CFGSRC,
       "厂商原文 *\"Number of times partial GOG allocation is rolled back\"*。"
       "GOG 部分分配失败会整体回滚重来，是派发侧的浪费信号，与 commit latency 互补。"),
    MC("spi_queue_occupancy", "SPI 每队列占用（pipe0 的 Q0..Q5）",
       "SPI_PERF_CSQ_P0_Q{0..5}_OCCUPANCY 各自的值（并列比较，不求和）", "level",
       ["SPI_PERF_CSQ_P0_Q0_OCCUPANCY", "SPI_PERF_CSQ_P0_Q1_OCCUPANCY",
        "SPI_PERF_CSQ_P0_Q2_OCCUPANCY", "SPI_PERF_CSQ_P0_Q3_OCCUPANCY",
        "SPI_PERF_CSQ_P0_Q4_OCCUPANCY", "SPI_PERF_CSQ_P0_Q5_OCCUPANCY"], INF,
       "队列间不均衡说明派发倾斜。config 里共 32 个（P0..P3 × Q0..Q7），此处只取 pipe0 的前 6 个以符合 SPI 预算=6。",
       caveat="CSN/pipe 语义同 ra_* 系列：默认 pipe0。不同 pipe 的队列占用不可互相归一化。"),

    # ---- occupancy limiters (which resource ran out)
    # ⚠ 这一组的分子单位**不统一**，见 RA_UNIT 注释；只做定性/同指标 A/B，不可互相比大小。
    M("ra_vgpr_full", "VGPR 满导致的分配失败率", "SPIResourceAllocVGPRFullFailureRate", "ratio",
      NOTE_DERIVED, caveat=RA_UNIT_CLOCK),
    M("ra_lds_full", "LDS 满导致的分配失败率", "SPIResourceAllocLDSFullFailureRate", "ratio",
      NOTE_DERIVED, caveat=RA_UNIT_CU),
    M("ra_waveslot_full", "Wave slot 满导致的分配失败率", "SPIResourceAllocWaveslotsFullFailureRate", "ratio",
      NOTE_DERIVED, caveat=RA_UNIT_SIMD),
    M("ra_barrier_full", "Barrier 满导致的分配失败率", "SPIResourceAllocBarrierFullFailureRate", "ratio",
      NOTE_DERIVED, caveat=RA_UNIT_CLOCK),
    # Perfmon P27 的 Resource Allocation 面板列了 8 种限制来源，我原先只收了前 4 种。
    M("ra_bulky_full", "Bulky 资源满导致的分配失败率", "SPIResourceAllocBulkyFullFailureRate", "ratio",
      NOTE_DERIVED, caveat=RA_UNIT_CU),
    M("ra_tempspace_full", "Temp/scratch 空间满导致的分配失败率",
      "SPIResourceAllocTempSpaceFullFailureRate", "ratio", NOTE_DERIVED, caveat=RA_UNIT_CLOCK),
    M("ra_named_barrier_full", "Named barrier 满导致的分配失败率",
      "SPIResourceAllocNamedBarriersFullFailureRate", "ratio", NOTE_DERIVED, caveat=RA_UNIT_CLOCK),
    MC("ra_tglim_full", "Workgroup 数上限（tg_limit）导致的分配失败",
       "SPI_PERF_RA_TGLIM_CU_FULL_CSN", "累计 CU",
       ["SPI_PERF_RA_TGLIM_CU_FULL_CSN"], CFGSRC,
       "Perfmon P27 的 Resource Allocation 面板列出 `% tg_limit`。**config 里只有原始计数器，没有派生比率**，"
       "故此处直接用原始值。单位是累计 CU（见 RA_UNIT_CU 说明），不要自行除以 clocks。",
       caveat="厂商原文：*\"Cycles where csn **wants to req** but **all CU are at tg_limit**\"* ⇒ "
              "两个条件同时成立才计数：**已有待发请求** 且 **全部 CU 都触顶**。"
              "⇒ 值低有两种解释（没请求 / 没触顶），**不能单独据此判断 tg_limit 不是瓶颈**。" + " " + RA_CSN),
    MC("ra_wvlim_stall", "Wave 数上限（wave_limit）停顿",
       "SPI_PERF_RA_WVLIM_STALL_CSN", "cycles",
       ["SPI_PERF_RA_WVLIM_STALL_CSN"], CFGSRC,
       "Perfmon P27 面板的 `% wave_limit`。同样只有原始计数器；单位是 cycles。"),

    # ---- issue stalls
    M("issue_stall_all", "发射仲裁失败率（有 wave 想发但无人胜出）", "SQInstIssueStallRate", "ratio",
      NOTE_DERIVED,
      caveat="厂商原文：*\"Cycles where **any wave wants to issue** an instruction, but **no "
             "instruction won arbitration**\"* ⇒ 计的是**仲裁失败**，不含“没有 wave 想发”的空闲周期。"
             "⇒ 它高说明竞争激烈，**不能**读作“管线闲置”。" + " " + SQ_VS_SQG),
    M("issue_stall_valu", "VALU 发射停顿率", "VALUIssueStallRate", "ratio", NOTE_DERIVED,
      caveat=ARB_LOSS),
    M("issue_stall_vmem", "VMEM 发射停顿率", "VMEMIssueStallRate", "ratio", NOTE_DERIVED,
      caveat=ARB_LOSS),
    M("issue_stall_lds", "LDS 发射停顿率", "LDSIssueStallRate", "ratio", NOTE_DERIVED,
      caveat=ARB_LOSS),
    M("issue_stall_salu", "SALU 发射停顿率", "SALUIssueStallRate", "ratio", NOTE_DERIVED,
      caveat=ARB_LOSS),
    M("issue_stall_smem", "SMEM 发射停顿率", "SMEMIssueStallRate", "ratio", NOTE_DERIVED,
      caveat=SMEM_FIFO),
    M("issue_stall_tdm", "TDM 发射停顿率", "TDMIssueStallRate", "ratio", NOTE_DERIVED,
      caveat=ARB_LOSS),
    M("vmem_arb_full", "VMEM 仲裁 FIFO 满比例", "VMEMArbiterIssueStallRate", "ratio", NOTE_DERIVED,
      caveat="厂商原文：*\"instruction arbiter was stalled **trying to issue a VMEM op** but the vmem-arbiter input fifo was full\"* ⇒ 只在**确实有 VMEM 要发**时才计数，不含“没有 VMEM 可发”的周期。" + " " + SQ_VS_SQG),

    # ---- wave state split
    M("wave_wait_cnt", "等 waitcnt 的 wave 占在飞 wave 的比例", "SQWaitCountWavesPct", "ratio",
      NOTE_DERIVED, caveat=LIVING_WAVES + " " + C1C2_UNKNOWN),
    M("wave_wait_any", "任意等待中的 wave 占在飞 wave 的比例", "SQWaitStateWavesPct", "ratio",
      NOTE_DERIVED, caveat=LIVING_WAVES),
    M("wave_ready", "就绪待发射的 wave 占在飞 wave 的比例", "SQReadyStateWavesPct", "ratio",
      NOTE_DERIVED,
      caveat=LIVING_WAVES + " 厂商另注：*\"This READY counter will be equal to the sum of: "
             "WAIT_INST_* (arb stall) + INST_* (issuing)\"* ⇒ **ready 包含了“就绪但被仲裁挡住”**，"
             "不等于“可以立刻发射”。"),

    # ---- compute pipes
    M("wmma_pipe_util", "WMMA/XDL 管线占用", "XDLPipelineUtil", "ratio", NOTE_DERIVED,
      caveat="SQ_PERF_SEL_INST_CYCLES_VALU_WMMA 计的是周期不是指令数（见 mi400-event-wmma-cycles）。"
             + A0),
    M("valu_core_util", "VALU 主管线占用", "CMACCPipelineUtil", "ratio", NOTE_DERIVED,
      caveat=A0_VALU_SIDE + "core 侧因此**偏高**。"),
    M("valu_side_util", "VALU 副管线占用", "SMACCPipelineUtil", "ratio", NOTE_DERIVED,
      caveat=A0_VALU_SIDE + "side 侧因此**偏低**。A0 上 core/side 的拆分比例不可信。"),
    M("fp64_pipe_util", "FP64 管线占用", "DoublePrecisionPipelineUtil", "ratio", NOTE_DERIVED,
      caveat="MI450/XCD-ML 的 FP64 repeat rate 为 32（独立）/37（相关），远慢于 MI430；"
             "该管线占用高 + 总吞吐低是 MI450 上的预期表现，不一定是可优化项（见 mi400-instruction-throughput）。"
             + A0),

    # ---- instruction mix (raw SQ counts; ours to combine)
    MC("wmma_per_valu", "WMMA 指令占 VALU 比例",
       "SQ_PERF_SEL_INSTS_VEC32_VALU_WMMA / SQ_PERF_SEL_INSTS_VALU", "ratio",
       ["SQ_PERF_SEL_INSTS_VEC32_VALU_WMMA", "SQ_PERF_SEL_INSTS_VALU"], INF, NOTE_COMPOSED,
       caveat="⚠ 分子分母**计数单位不同**：分子 `INSTS_VEC32_VALU_WMMA` 厂商原文 "
              "*\"Number of valu WMMA instructions issued **per vec32**\"*（按 vec32 计），"
              "分母 `INSTS_VALU` 是指令条数且 *\"**excluding skipped instructions**\"*。"
              "⇒ 本比值**不是“WMMA 占全部 VALU 指令的比例”**；发散严重时分母缩小、比值虚高。"
              "只做同 kernel 的 A/B，不要跨 kernel 比大小。"),
    MC("tdm_inst_share", "TDM 指令占比",
       "SQ_PERF_SEL_INSTS_TDM / SQ_PERF_SEL_INSTS_ALL", "ratio",
       ["SQ_PERF_SEL_INSTS_TDM", "SQ_PERF_SEL_INSTS_ALL"], INF, NOTE_COMPOSED,
       caveat=EMULATED_PAIR),
    MC("async_load_share", "async load 指令占比",
       "SQ_PERF_SEL_INSTS_ASYNC_LOAD / SQ_PERF_SEL_INSTS_ALL", "ratio",
       ["SQ_PERF_SEL_INSTS_ASYNC_LOAD", "SQ_PERF_SEL_INSTS_ALL"], INF, NOTE_COMPOSED,
       caveat=EMULATED_PAIR),
    MC("multicast_load_share", "multicast load 指令占比",
       "SQ_PERF_SEL_INSTS_MULTICAST_LOAD / SQ_PERF_SEL_INSTS_ALL", "ratio",
       ["SQ_PERF_SEL_INSTS_MULTICAST_LOAD", "SQ_PERF_SEL_INSTS_ALL"], INF, NOTE_COMPOSED,
       caveat=EMULATED_PAIR),
    MC("exec_skip_share", "EXEC 全 0 被跳过的 VALU 占比",
       "SQ_PERF_SEL_INSTS_VALU_EXEC_SKIPPED / SQ_PERF_SEL_INSTS_VALU", "ratio",
       ["SQ_PERF_SEL_INSTS_VALU_EXEC_SKIPPED", "SQ_PERF_SEL_INSTS_VALU"], INF,
       NOTE_COMPOSED + " 计的是**整条指令被完全跳过**（EXEC 全 0），是发散的极端情形。",
       caveat="⚠**分母已把分子排除在外**：厂商对 `SQ_PERF_SEL_INSTS_VALU` 的原文是 "
              "*\"Number of VALU instructions issued **excluding skipped instructions**\"* ⇒ "
              "本比值是 skipped/(未 skipped)，**不是 skipped 占全部 VALU 的比例**。"
              "要得到后者需用 skipped/(skipped + 未 skipped)。"
              "分子分母都带 `{emulated}` / `{C1}` 标记，同 pass 采集前需确认二者统计域一致。"),
    MC("exec_mask_change", "EXEC mask 变化次数（wave 发散的直接信号）",
       "SP_PERF_SEL_VALU_EXEC_MASK_CHANGE", "count",
       ["SP_PERF_SEL_VALU_EXEC_MASK_CHANGE"], CFGSRC,
       "厂商原文 *\"EXEC change happens, invalid the wave's cachelines\"*（原文含拼写错误 hanpens）。"
       "对应 Perfmon P15 面板的 *\"Wave Stats: **Wave Divergence**\"*。"
       "**比 exec_skip_share 更直接**：后者只在 EXEC 全 0（整条指令跳过）时才计数，"
       "而部分发散（EXEC 非 0 但不满）只有本计数器能看到。",
       caveat="⚠ 副作用：厂商描述指出 EXEC 变化会**使该 wave 的 source-cache 行失效**"
              "（对应 SPG §5.3.2 的 4 entry source cache）⇒ 发散不仅浪费 lane，还会让操作数重读 VGPR。"),

    # ---- dtype FLOP counters (WMMA, per precision)
    MC("wmma_flop_mix", "WMMA FLOP 的数据类型构成",
       "SQ_PERF_SEL_VALU_WMMA_FLOP_{FP4,FP6,FP8,BF16,FP16,FP32,FP64,I4,I8} 各自的值（并列比较，不求和）",
       "flop", ["SQ_PERF_SEL_VALU_WMMA_FLOP_FP4", "SQ_PERF_SEL_VALU_WMMA_FLOP_FP6",
                "SQ_PERF_SEL_VALU_WMMA_FLOP_FP8", "SQ_PERF_SEL_VALU_WMMA_FLOP_BF16",
                "SQ_PERF_SEL_VALU_WMMA_FLOP_FP16", "SQ_PERF_SEL_VALU_WMMA_FLOP_FP32"],
       INF, "用来确认 kernel 真的跑在期望精度上：期望 fp8 却只有 FP16/BF16 非零 = 精度没落地。",
       caveat="⚠**这些不是 FLOP 数，是 issue-cycle 数**。Perfmon P16（IMAGE-VERIFIED）逐行原文："
              "*\"only report **1 per issue cycle**\"*，每种精度对应一个固定的 Ops/SIMD32 常数："
              "FP32→128、FP64→64、FP16/BF16→2048、FP8→4096、I8→4096、FP6→8192、FP4→8192、I4→8192、F6F4→4096。"
              "**要得到真正的 FLOP 必须乘以该常数**；直接相加或比大小都是错的。"
              "*\"sparse will report **2** per issue cycle\"*（FP6/FP4 目前无 sparse）。"
              "**归属规则**（P16 原文）：FP8 = 最大输入数据类型为 FP8 时计入（另一输入可为 FP4/FP6/FP8）；"
              "F6F4 = 输入仅为 F6 和 F4（不含 F8）时计入，**只要有一个 F8 就计入 FLOP_FP8**；"
              "FP4 = **两个源都是 FP4** 时才计入。" + A0_FLOP_HALF + A0_NO_F4),

    # ---- vector memory path
    M("gl0_hit", "GL0(WGP cache) 命中率", "TCPLookupHitRate", "ratio", NOTE_DERIVED,
      caveat="gfx1250 上该派生指标名沿用 TCP 前缀，底层是 TX_PERF_SEL_VMW_*（WGP 级 GL0），"
             "不是 gfx9 的 TCP/vL1D。"),
    M("gl0_sector_hit", "GL0 sector 命中率", "TCPSectorLookupHitRate", "ratio", NOTE_DERIVED,
      caveat=SECTOR_MISS_SCOPE),
    M("gl0_gl1_rd_bw", "GL0→GL1 读字节", "GL0_GL1ReadBandwidth", "bytes", NOTE_DERIVED,
      caveat="是字节总量不是 GB/s：要除以 kernel_ns 才是带宽。低到底噪(~2e3)说明走了直通 LDS 路径而没经 WGP cache。"),
    M("gl0_gl1_rd_lat", "GL0→GL1 读延迟", "GL0_GL1ReadLatency", "cycles", NOTE_DERIVED,
      caveat=UNWINDOWED_MIX),
    M("gl1_util", "GL1 忙比例", "GL1CUtil", "ratio", NOTE_DERIVED,
      caveat=PENDING_NOT_BUSY),
    M("gl1_rd_bw", "GL1 读请求字节", "GL1CReqRdBW", "bytes", NOTE_DERIVED),
    M("gl2_hit", "GL2 命中率", "GL2CLookupHitRate", "ratio", NOTE_DERIVED,
      caveat=MISS_INCLUDES_UC),
    M("gl2_rd_miss", "GL2 读 miss 率（分母为 tag 侧全类型请求）", "GL2CReadLookupMissRate", "ratio",
      NOTE_DERIVED,
      caveat=REQ_AT_TAG + " 且分子只计读、分母计**所有类型**请求 ⇒ "
             "**这不是“读请求的 miss 率”**，写/atomic 多时会被稀释。"
             "要算读侧 miss 率，分子分母都要限定为读。"),
    M("gl2_util", "GL2 忙比例", "GL2CUtil", "ratio", NOTE_DERIVED,
      caveat=PENDING_NOT_BUSY + " " + NOT_WINDOWED),
    M("gl2_tag_stall", "GL2 tag 管线停顿", "GL2CPipelineStall", "ratio", NOTE_DERIVED,
      caveat=PENDING_NOT_BUSY),
    M("gl2_ea_rd_lat", "GL2→EA 读延迟", "GL2C_EARdLatency", "cycles", NOTE_DERIVED),
    M("hbm_rd_bytes", "GL2→EA DRAM 读字节", "GL2C_EAHBMRdBW", "bytes", NOTE_DERIVED,
      caveat="字节总量，除以 kernel_ns 得带宽。是 GL2→EA 的请求侧，不是 DRAM 控制器计数。"),
    M("hbm_wr_bytes", "GL2→EA DRAM 写字节", "GL2C_EAHBMWrBW", "bytes", NOTE_DERIVED),
    M("remote_rd_bytes", "远端内存读字节（**同一 node 内**）", "GL2C_EARemoteMemoryRdBW", "bytes", NOTE_DERIVED,
      caveat="⚠**RM_MEM ≠ RM_NODE**。Perfmon P26（IMAGE-VERIFIED）把两者分开："
             "`RDREQ_RM_MEM` = *\"Remote Memory Bandwidth - Read (**Same Node**)\"*（本指标）；"
             "`RDREQ_RM_NODE` = *\"**Remote Node** Bandwidth - Read\"*（跨 node，另有计数器）。"
             "把本指标读成“所有远端流量”会漏掉跨 node 部分。P26 还确认所有 GL2-EA 带宽均为 `计数 × 32` 字节。"),
    MC("remote_node_rd_bytes", "跨 node 读字节", "GL2C_PERF_SEL_EA_RDREQ_RM_NODE * 32", "bytes",
       ["GL2C_PERF_SEL_EA_RDREQ_RM_NODE"], INF,
       "Perfmon P26 metric 99。与 remote_rd_bytes（同 node）互补，二者不可合并。"),
    MC("host_cpu_rd_bytes", "Host CPU 方向读字节", "GL2C_PERF_SEL_EA_RDREQ_CPU * 32", "bytes",
       ["GL2C_PERF_SEL_EA_RDREQ_CPU"], INF,
       "Perfmon P26 metric 93。出现非零通常意味着数据落在 host 内存而非 HBM。"),
    M("dram_rd_bw", "DRAM 读字节（EA/SARB 侧）", "DRAMReadBW", "bytes", NOTE_DERIVED),
    M("gmi_rd_bw", "GMI(跨 die)读字节", "GMIReadBW", "bytes", NOTE_DERIVED),
    M("ea_dram_stall", "EA 侧 DRAM 停顿比例", "GCEA_SDP_DRAMStall", "ratio", NOTE_DERIVED),
    M("ea_outstanding_rd", "EA 平均在飞 DRAM 读请求", "GCEAOutstandingDRAMReadReq", "requests", NOTE_DERIVED),
    M("vmem_load_lat", "VMEM load 平均延迟", "VMemLoadLatency", "cycles", NOTE_DERIVED,
      caveat="基于 accumulate(...,HIGH_RES) 的 level 计数器：是占用/延迟，不是计数。"),

    # ---- LDS
    M("lds_util", "LDS 利用率", "LDSUtilization", "ratio", NOTE_DERIVED,
      caveat=VMW_BUSY_DEN),
    M("lds_bank_conflict", "LDS bank 冲突停顿率", "LDSBankConflictStallRate", "ratio", NOTE_DERIVED,
      caveat="【A0】A0 额外要求双地址 LDS 指令按 payload 大小对齐"
             "（LLVM feature `needs-aligned-2addr-lds`，仅 gfx1250-strict 有）："
             "按 B0 目标编译的 binary 在 A0 上可能产生不合法的 LDS 访问。"),
    M("lds_bank_conflict_rd", "LDS 读 bank 冲突停顿率", "LDSBankConflictStallRateRead", "ratio", NOTE_DERIVED,
      caveat=VMW_BUSY_DEN),
    M("lds_bank_conflict_wr", "LDS 写 bank 冲突停顿率", "LDSBankConflictStallRateWrite", "ratio", NOTE_DERIVED,
      caveat=VMW_BUSY_DEN),
    M("lds_addr_conflict", "LDS read-after-write 冒险停顿率", "LDSAddressConflictStallRate", "ratio",
      NOTE_DERIVED,
      caveat="⚠**名字会误导**：底层 `TX_PERF_SEL_VMW_LDS_ADDR_CONFLICT` 的语义是 "
             "**read-after-write hazard**，不是“地址冲突”。Perfmon P19（IMAGE-VERIFIED，event 195）原文："
             "*\"# of cycles LDS is stalled by **read-after-write hazard** situations\"*。"
             "⇒ 它与 bank conflict 是**两种不同机制**：bank 冲突来自同周期撞 bank（`bank = ADDR[7:2]`），"
             "RAW 冒险来自写后立刻读同一地址。**加 padding / swizzle 能降 bank 冲突，但降不了 RAW 冒险**；"
             "后者要靠调整读写顺序或插入间隔。"),
    MC("lds_raw_hazard_pipe0", "LDS pipe0 的 RAW 冒险停顿",
       "TX_PERF_SEL_VMW_LDS_ADDR_CONFLICT_ROW0", "cycles",
       ["TX_PERF_SEL_VMW_LDS_ADDR_CONFLICT_ROW0"], CFGSRC,
       "Perfmon P19 event 196。ROW0 = pipe0（LDS0），不是 segment 0。",
       caveat=ADDR_CONFLICT_IS_RAW + " 本条为 pipe0 分量；合计见 lds_addr_conflict。"),
    MC("lds_raw_hazard_pipe1", "LDS pipe1 的 RAW 冒险停顿",
       "TX_PERF_SEL_VMW_LDS_ADDR_CONFLICT_ROW1", "cycles",
       ["TX_PERF_SEL_VMW_LDS_ADDR_CONFLICT_ROW1"], CFGSRC,
       "Perfmon P19 event 197。",
       caveat=ADDR_CONFLICT_IS_RAW + " 本条为 pipe1 分量；与 pipe0 之差即两条 pipe 的不对称度。"),
    MC("lds_bank_conflict_atomic", "LDS atomic 的 bank 冲突停顿",
       "TX_PERF_SEL_VMW_LDS_BANKCONF_ATOMIC_CNT", "cycles",
       ["TX_PERF_SEL_VMW_LDS_BANKCONF_ATOMIC_CNT"], CFGSRC,
       "Perfmon P19 event 201。补齐 load/store/atomic 三者的 bank 冲突分解。",
       caveat="厂商 description 写作 \"LDS1+LDS1\"，疑为 \"LDS0+LDS1\" 笔误（同族 LOAD/STORE 两条均为 LDS0+LDS1）。原文照录。"),
    MC("lds_atomic_return", "LDS 带返回的 atomic 周期数",
       "TX_PERF_SEL_VMW_LDS_ATOMIC_RETURN", "cycles",
       ["TX_PERF_SEL_VMW_LDS_ATOMIC_RETURN"], CFGSRC,
       "Perfmon P19 event 207。带返回值的 atomic 比不带返回的贵，可用于确认 atomic 形式。",
       caveat="config 标 {per-simd, emulated}：per-simd 意味着实例归一化与其它 LDS 计数器不同。"),
    MC("lds_output_stall", "LDS 输出被输出仲裁器阻塞",
       "TX_PERF_SEL_VCD_LDS_OUTPUT_STALL", "cycles",
       ["TX_PERF_SEL_VCD_LDS_OUTPUT_STALL"], CFGSRC,
       "Perfmon P19 event 205：*\"output is stalled by output arbiter because it gave grant to "
       "**TXD / neighbor LDS** or due to **SPI conflict**\"* —— "
       "**这是“邻居 pipe 抢占输出”的直接证据**，与 lds_secondary_port_stall（输入侧）互补。",
       caveat="VCD 与 VMW 是 LDS 流水的不同级：VMW=输入/执行侧，VCD=输出/返回侧。两者的 stall 不可相加。"),
    MC("lds_return_to_vgpr", "LDS 向 VGPR 返回数据的周期数",
       "TX_PERF_SEL_VCD_LDS_VGPRS", "cycles",
       ["TX_PERF_SEL_VCD_LDS_VGPRS"], CFGSRC,
       "Perfmon P19 event 203。与 lds_output_stall 同为 VCD（输出侧），可作其分母参照。"),
    M("lds_stall", "LDS 执行停顿率", "LDSStallRate", "ratio", NOTE_DERIVED,
      caveat=VMW_BUSY_DEN),
    M("lds_access_lat", "LDS 访问延迟", "LDSAccessLatency", "cycles", NOTE_DERIVED,
      caveat=LEVEL_OVER_INSTS),
    M("lds_segment_conflict", "LDS segment 冲突停顿率（两条 pipe 撞同一 segment）",
      "LDSSegmentConflictStallRate", "ratio", NOTE_DERIVED,
      caveat="底层计数器 TX_PERF_SEL_VMW_CROSS_PORT_SEGMENT_CONFLICT_LDS_STALLED_CYCLES，"
             "厂商原文 \"Total cycles stalled **secondary LDS port** due to **segment conflict**\"。"
             "segment = ADDR[18:16]（6 个，每 64 KB；SPG §4.7.1），与 bank = ADDR[7:2] 位域不重叠，可独立构造。"),

    # ---- 两条 LDS/VMEM pipe 之间的争用（WGP 内）。LDS 指令在 gfx1250 上属于 VMEM 指令，
    # 两条 "VMEM pipe" 与两条 "LDS pipe" 是同一对：Perfmon P7 的 TXA0 / TXA1。
    MC("lds_secondary_port_stall", "次级 LDS port 就绪但被阻塞",
       "TX_PERF_SEL_VMW_RAM_STALL_SECONDARY_PORT_LDS", "cycles",
       ["TX_PERF_SEL_VMW_RAM_STALL_SECONDARY_PORT_LDS"], CFGSRC,
       "厂商原文 \"Secondary LDS port has request ready but is stalled\"。"
       "两条 pipe 负载不均或撞同一 segment 时上升，是 pipe 不均衡的直接信号。",
       caveat="⚠ 厂商原文限定为 *\"has request **ready** but is stalled\"* ⇒ "
              "只统计**已就绪却被挡住**的周期；次 port 根本没有流量时**不计数**。"
              "⇒ **值低不等于两条 pipe 均衡**——完全没用到次 port 也是 0。"
              "判断均衡要同时看 lds_bank_conflict_pipe0/pipe1 的绝对量。"),
    MC("lds_stall_by_gl1_read", "GL1 读回写 LDS 挤占低优先级流量",
       "TX_PERF_SEL_VMW_RAM_STALL_FOR_GL1_READ_LDS", "cycles",
       ["TX_PERF_SEL_VMW_RAM_STALL_FOR_GL1_READ_LDS"], CFGSRC,
       "厂商原文 \"Port stalled lower priority traffic due to GL1 read return to LDS\"。"
       "**TDM/async 回写 LDS 抢 shader 自身 LDS 访问带宽的典型 PMC**。"),
    MC("lds_stall_by_gl1_write", "GL1 写回写 LDS 挤占低优先级流量",
       "TX_PERF_SEL_VMW_RAM_STALL_FOR_GL1_WRITE_LDS", "cycles",
       ["TX_PERF_SEL_VMW_RAM_STALL_FOR_GL1_WRITE_LDS"], CFGSRC,
       "同上，写方向。"),
    MC("lds_bank_conflict_pipe0", "LDS pipe0 的 bank 冲突",
       "TX_PERF_SEL_VMW_LDS_BANK_CONFLICT_ROW0", "cycles",
       ["TX_PERF_SEL_VMW_LDS_BANK_CONFLICT_ROW0"], CFGSRC,
       "⚠ 计数器名里的 ROW 指 **pipe（LDS0/LDS1）**，不是 SPG §4.7.1 的 6 个 segment："
       "全部 5768 个计数器里只有 ROW0/ROW1，没有 ROW2–5。`lds_bank_conflict` 是两条 pipe 的合计。",
       caveat="{emulated} 标记：该计数器由硬件组合而成，语义需上机确认。"),
    MC("lds_bank_conflict_pipe1", "LDS pipe1 的 bank 冲突",
       "TX_PERF_SEL_VMW_LDS_BANK_CONFLICT_ROW1", "cycles",
       ["TX_PERF_SEL_VMW_LDS_BANK_CONFLICT_ROW1"], CFGSRC,
       "同 pipe0；两者之差即两条 pipe 的 bank 冲突不对称度。",
       caveat="{emulated} 标记：该计数器由硬件组合而成，语义需上机确认。"),

    # ---- TDM / async copy
    MC("tdm_load_bytes", "TDM load 字节",
       "TX_PERF_SEL_VCA_TDM_LOAD_BANDWIDTH_BYTES", "bytes",
       ["TX_PERF_SEL_VCA_TDM_LOAD_BANDWIDTH_BYTES"], CFGSRC,
       "TDM(Tensor Data Mover) 搬运字节数，直接取自计数器。除以 kernel_ns 得带宽。" + " " + INACTIVE_LANES),
    MC("tdm_dma_wavefronts", "TDM DMA wavefront 数",
       "TX_PERF_SEL_VCA_TENSOR_DMA_WAVEFRONT", "wavefronts",
       ["TX_PERF_SEL_VCA_TENSOR_DMA_WAVEFRONT"], CFGSRC,
       "> 0 说明 TDM 路径确实被用上了；用于验证 async/TDM 改写是否真的生效。" + " " + INACTIVE_LANES),
    MC("tdm_retry_rate", "TDM DMA 请求重试比例",
       "TX_PERF_SEL_VCA_TENSOR_RETRY_DMA_REQUEST / TX_PERF_SEL_VCA_TENSOR_ASYNC_LOAD_DMA_REQUEST", "ratio",
       ["TX_PERF_SEL_VCA_TENSOR_RETRY_DMA_REQUEST", "TX_PERF_SEL_VCA_TENSOR_ASYNC_LOAD_DMA_REQUEST"],
       INF, NOTE_COMPOSED + " 重试多说明 TDM 后端在反压。",
       caveat="⚠**分子分母都是 cycle count，不是请求数**：厂商原文分别为 *\"Tensor DMA retry request "
              "**cycle count**\"* 与 *\"Tensor DMA async load to LDS request **cycle count**\"* ⇒ "
              "商是“重试周期占请求周期的比例”，**不等于“多少比例的请求被重试”**；"
              "一次长重试与多次短重试在此不可区分。"),
    MC("async_load_bytes", "async load 字节",
       "TX_PERF_SEL_VCA_ASYNC_LOAD_BANDWIDTH_BYTES", "bytes",
       ["TX_PERF_SEL_VCA_ASYNC_LOAD_BANDWIDTH_BYTES"], CFGSRC,
       "async(global→LDS 直通)搬运字节；与 gl0_gl1_rd_bw 对照可判断是否绕开了 WGP cache。" + " " + INACTIVE_LANES),
    MC("async_inflight_max", "async direct-copy 因撞在飞上限而降级的次数",
       "TX_PERF_SEL_VCA_ASYNC_DIRECT_MAX_INFLIGHT", "events",
       ["TX_PERF_SEL_VCA_ASYNC_DIRECT_MAX_INFLIGHT"], CFGSRC,
       "**直接反映每 pipe 64 req 的 direct-copy 额度是否被打满**：撞上限就降级走 indirect（经 GL0）。",
       caveat="⚠**名字会误导——它不是“最大在飞数”，而是“因撞上限而降级”的事件计数**。"
              "厂商原文：*\"Async request cycle supported direct copy but was **handled as indirect "
              "due to hitting the direct inflight limit**\"* ⇒ 每次直拷被迫降级就 +1。"
              "**值为 0 表示没撞到上限（好事），不是“没有在飞请求”**；"
              "按“最大在飞数”解读会把好结果读成坏结果。"),

    # ---- multicast / cluster
    M("multicast_rd_bytes", "GL1 multicast 读字节", "GL1CReqRdMulticastBW", "bytes", NOTE_DERIVED,
      caveat="底层 `GL1C_REQ_MULTICAST_128B/256B` 是**请求数**，Perfmon P22（IMAGE-VERIFIED）原文 "
             "*\"# of multicast requests with **logical size** 128B\"*；派生指标乘以 128/256 得字节。"
             "“logical size” 指请求声明的大小，不保证实际搬运了这么多字节。"),
    M("unicast_rd_bytes", "GL1 unicast 读字节", "GL1CReqRdUnicastBW", "bytes", NOTE_DERIVED,
      caveat="同上，底层是请求数 × logical size。"),
    MC("multicast_early_exit", "multicast 请求提前退出数（TDM early exit）",
       "GL1C_PERF_SEL_REQ_MULTICAST_EARLY_EXIT", "count",
       ["GL1C_PERF_SEL_REQ_MULTICAST_EARLY_EXIT"], CFGSRC,
       "Perfmon P22 event 48。**这里的 early exit 是 SPG 描述的 TDM early exit**，"
       "与“请求迟到”**不是同一事件**，方向也不相反——两者可同时非零。"),
    MC("multicast_timeout0", "multicast tracker0 超时数（迟到→需重试）",
       "GL1C_PERF_SEL_REQ_MULTICAST_TIMEOUT0", "count",
       ["GL1C_PERF_SEL_REQ_MULTICAST_TIMEOUT0"], CFGSRC,
       "Perfmon P22 events 44–47：**共 4 个 tracker 各有独立超时计数**（与 mi400-gl1a-gl1c 记载的 "
       "“multicast tracker 4 × 96 buffers” 一致）。"
       "**语义**：请求未在 multicast 的**窗口期内到达**，晚于窗口即超时，需要 retry —— "
       "这才是 spec 侧 `MULTICAST_LATE_ARRIVAL` 对应的事件。"
       "此处取 tracker0 作代表；4 个 tracker 间不均衡需分别采集（GL1C 预算 4，可一次采全 4 个）。"),
    M("multicast_downgrade", "multicast→unicast 降级率", "GL1CMulticastToUnicastDowngradeRate", "ratio", NOTE_DERIVED,
      caveat="降级说明 multicast 没吃到：要么 cluster 没组成，要么 workgroup_mask 用法不对。"
             "注意 §4.10：workgroup_mask≠0 在非 cluster 场景下在 MI450/MI430 上会挂或损坏数据。"),
    M("multicast_tracker_depletion", "multicast tracker 耗尽停顿", "GL1CMulticastTrackerDepletionStall", "ratio", NOTE_DERIVED,
      caveat=PENDING_NOT_BUSY),
    M("cluster_req_lat", "GL0→GL1 cluster 请求延迟", "GL0_GL1ClusterRequestLatency", "cycles", NOTE_DERIVED,
      caveat=UNWINDOWED_MIX),

    # ---- translation
    M("utcl0_hit", "UTCL0(TLB L0) 命中率", "UTCL0LookupHitRate", "ratio", NOTE_DERIVED),
    M("utcl1_hit", "UTCL1 命中率", "UTCL1LookupHitRate", "ratio", NOTE_DERIVED),
    M("utcl0_thrash", "UTCL0 thrash 停顿率", "UTCL0ThrashStallRate", "ratio", NOTE_DERIVED,
      caveat=VMW_BUSY_DEN),
    M("utcl1_req_lat", "UTCL1 请求延迟", "UTCL1RequestLatency", "cycles", NOTE_DERIVED,
      caveat=UNWINDOWED_MIX),
    M("utcl0_lookup_lat", "UTCL0 查找延迟", "UTCL0LookupLatency", "cycles", NOTE_DERIVED,
      caveat=UNWINDOWED_MIX),
    M("utcl2_util", "UTCL2 忙比例", "UTCL2Util", "ratio", NOTE_DERIVED,
      same_pass=False,
      caveat="同 spi_util：需要 GRBM_PERF_SEL_UTCL2_BUSY 与 GRBM_PERF_SEL_GUI_ACTIVE 两个 GRBM 计数器，"
             "**GRBM 预算=1 ⇒ 无法单次 replay 采全**，只能跨 replay 取比值。"),

    # ---- LDS 带宽（读/写/atomic 分开；Perfmon P13 "LDS Bandwidths (Read/Write/Atomic)"）
    M("lds_util_load", "LDS 读利用率", "LDSUtilizationLoad", "ratio", NOTE_DERIVED,
      caveat=VMW_BUSY_DEN),
    M("lds_util_store", "LDS 写利用率", "LDSUtilizationStore", "ratio", NOTE_DERIVED,
      caveat=VMW_BUSY_DEN),
    M("lds_util_atomic", "LDS atomic 利用率", "LDSUtilizationAtomics", "ratio", NOTE_DERIVED,
      caveat=VMW_BUSY_DEN),
    MC("lds_load_bytes", "LDS load 字节", "TX_PERF_SEL_VCA_LDS_LOAD_BANDWIDTH_BYTES", "bytes",
       ["TX_PERF_SEL_VCA_LDS_LOAD_BANDWIDTH_BYTES"], CFGSRC,
       "字节总量；除以 kernel_ns 得带宽。与 lds_util_load 互为绝对量/占比。", caveat=INACTIVE_LANES),
    MC("lds_store_bytes", "LDS store 字节", "TX_PERF_SEL_VCA_LDS_STORE_BANDWIDTH_BYTES", "bytes",
       ["TX_PERF_SEL_VCA_LDS_STORE_BANDWIDTH_BYTES"], CFGSRC, "同上，写方向。", caveat=INACTIVE_LANES),
    MC("lds_atomic_bytes", "LDS atomic 字节", "TX_PERF_SEL_VCA_LDS_ATOMIC_BANDWIDTH_BYTES", "bytes",
       ["TX_PERF_SEL_VCA_LDS_ATOMIC_BANDWIDTH_BYTES"], CFGSRC, "Perfmon P18 event 77。",
       caveat=ATOMIC_BW_NOTE + " " + INACTIVE_LANES),
    MC("gl0_load_bytes", "GL0 read 字节", "TX_PERF_SEL_VCA_CACHE_LOAD_BANDWIDTH_BYTES", "bytes",
       ["TX_PERF_SEL_VCA_CACHE_LOAD_BANDWIDTH_BYTES"], CFGSRC,
       "Perfmon P18 event 78：*\"# of bytes for GL0 read operations\"*。"
       "与 lds_load_bytes 并列即可看出同一 kernel 中 LDS 与 GL0 的字节分配。",
       caveat=INACTIVE_LANES),
    MC("gl0_store_bytes", "GL0 write 字节", "TX_PERF_SEL_VCA_CACHE_STORE_BANDWIDTH_BYTES", "bytes",
       ["TX_PERF_SEL_VCA_CACHE_STORE_BANDWIDTH_BYTES"], CFGSRC, "Perfmon P18 event 79。",
       caveat=INACTIVE_LANES),
    MC("async_store_bytes", "async store 字节", "TX_PERF_SEL_VCA_ASYNC_STORE_BANDWIDTH_BYTES", "bytes",
       ["TX_PERF_SEL_VCA_ASYNC_STORE_BANDWIDTH_BYTES"], CFGSRC, "Perfmon P18 event 82。" + " " + INACTIVE_LANES),
    MC("tdm_store_bytes", "TDM store 字节", "TX_PERF_SEL_VCA_TDM_STORE_BANDWIDTH_BYTES", "bytes",
       ["TX_PERF_SEL_VCA_TDM_STORE_BANDWIDTH_BYTES"], CFGSRC, "Perfmon P18 event 84。" + " " + INACTIVE_LANES),

    # ---- 对齐代价（Perfmon P18 events 71–74）：直接检验“TDM dim0 取 256/128 倍数”这条建议
    MC("unaligned_cycles_lds", "LDS 流量的非对齐 aligner 周期（QWORD 模式）",
       "TX_PERF_SEL_VCA_LDS_DOUBLEDWORD_UNALIGNED_CYCLES", "cycles",
       ["TX_PERF_SEL_VCA_LDS_DOUBLEDWORD_UNALIGNED_CYCLES"], CFGSRC,
       "Perfmon P18 event 72：*\"# of aligner cycles processing QWORD request-mode on LDS traffic\"*。"
       "**这是“对齐与否”的直接可观测量**：专家建议“TDM dim0 取 256/128 倍数”，其收益若成立，"
       "应表现为本计数器下降。"),
    MC("unaligned_cycles_flat", "Flat 流量的非对齐 aligner 周期（QWORD 模式）",
       "TX_PERF_SEL_VCA_FLAT_DOUBLEDWORD_UNALIGNED_CYCLES", "cycles",
       ["TX_PERF_SEL_VCA_FLAT_DOUBLEDWORD_UNALIGNED_CYCLES"], CFGSRC, "Perfmon P18 event 74。" + " " + INACTIVE_LANES),
    MC("unaligned_cycles_buffer", "Buffer 流量的非对齐 aligner 周期（QWORD 模式）",
       "TX_PERF_SEL_VCA_BUFFER_DOUBLEDWORD_UNALIGNED_CYCLES", "cycles",
       ["TX_PERF_SEL_VCA_BUFFER_DOUBLEDWORD_UNALIGNED_CYCLES"], CFGSRC, "Perfmon P18 event 73。"),

    # ---- GL0 容量/LFIFO 停顿（Perfmon P13 "Capacity Stall" / "Latency FIFO stall"）
    M("gl0_capacity_stall", "GL0 容量停顿率", "TCPCapacityStallRate", "ratio", NOTE_DERIVED,
      caveat="派生指标名沿用 TCP 前缀，底层是 TX_PERF_SEL_VMW_*（WGP 级 GL0）。"),
    M("gl0_lfifo_stall", "GL0 latency-FIFO 停顿率", "TCPLatencyFIFOStallRate", "ratio", NOTE_DERIVED,
      caveat="P7 图显示每条 pipe 各有一个 LFIFO(640)；该指标反映其满溢。"),
    M("gl0_gl1_req_stall", "GL0→GL1 请求停顿", "GL0_GL1RequestStall", "ratio", NOTE_DERIVED,
      caveat="厂商原文：*\"TCP has request to send to GL1 but it is **out of credits**\"* ⇒ 是 **credit 耗尽**（GL1 侧吃不下），不是 TCP 自身慢。⚠ 与 `gl1_back_pressure` **共用同一个原始计数器** `VMW_GL1_VMW_BACK_PRESSURE`，两者并非独立证据，不要当作互相印证。" + " " + VMW_BUSY_DEN),
    MC("gl1_back_pressure", "GL1 请求被反压的周期",
       "TX_PERF_SEL_VMW_GL1_VMW_BACK_PRESSURE", "cycles",
       ["TX_PERF_SEL_VMW_GL1_VMW_BACK_PRESSURE"], CFGSRC,
       "Perfmon P20 event 170：*\"# of cycles GL1 requests are stalled\"*。GL1 侧吃不下时的总反压。",
       caveat="config 描述比 P20 更具体：*\"TCP has request to send to GL1 **but it is out of "
              "credits**\"* ⇒ 是 **credit 耗尽**，不是 GL1 处理慢。"
              "⚠ 与 `gl0_gl1_req_stall` **共用同一个原始计数器**，两者不是独立证据。" + " " + NOT_WINDOWED),
    MC("gl1_rdret_stall_pipe0", "pipe0 cache RAM 写被 GL1 读返回阻塞",
       "TX_PERF_SEL_VMW_GL1_VMW_RDRET_STALL", "cycles",
       ["TX_PERF_SEL_VMW_GL1_VMW_RDRET_STALL"], CFGSRC,
       "Perfmon P20 event 171：*\"# of cycles **Row0** cache RAM write is stalled by GL1 read return\"*。"
       "event 172 是 ROW1（pipe1）。再次印证 ROW = pipe。"),
    MC("gl1_pending_stall_pipe0", "pipe0 RQ 仲裁等待 GL1 响应",
       "TX_PERF_SEL_VMW_GL1_PENDING_STALL", "cycles",
       ["TX_PERF_SEL_VMW_GL1_PENDING_STALL"], CFGSRC,
       "Perfmon P20 event 175：*\"# of cycles Row0 RQ arbitration is stalled waiting for GL1 response\"*。",
       caveat="厂商标 `Row0 Event` ⇒ **仅 pipe0**；pipe1 需另采 event 176（`..._ROW1`）。"
              "只看本指标会把单 pipe 的等待误当成 WGP 整体行为。" + " " + NOT_WINDOWED),

    # ---- prefetch（Perfmon P20 events 180/181）：让 "Prefetch more data" 可被证伪
    MC("prefetch_cu_scoped", "CU 作用域的 prefetch 请求数",
       "TX_PERF_SEL_VMW_GL1_REQ_CU_PREFETCH", "count",
       ["TX_PERF_SEL_VMW_GL1_REQ_CU_PREFETCH"], CFGSRC,
       "Perfmon P20 event 180：*\"# of **CU scoped** prefetch requests to GL1\"*。"
       "**这是“预取是否真的发出”的直接证据**——专家建议 “Prefetch more data”，若改写未生效本计数器不变。"),
    MC("prefetch_gl2_scoped", "GL2 作用域的 prefetch 请求数",
       "TX_PERF_SEL_VMW_GL1_REQ_L2_PREFETCH", "count",
       ["TX_PERF_SEL_VMW_GL1_REQ_L2_PREFETCH"], CFGSRC,
       "Perfmon P20 event 181。与 CU-scoped 区分开：两种 scope 的预取落点不同。"),
    MC("gl1_req_last_use", "带 Last-Use 策略的 GL1 请求数",
       "TX_PERF_SEL_VMW_GL1_REQ_LU", "count",
       ["TX_PERF_SEL_VMW_GL1_REQ_LU"], CFGSRC,
       "Perfmon P20 event 177：*\"# requests sent to GL1 with **Last-Use** policy\"*。"
       "可用于确认非时域/last-use 提示是否真的落到了请求上（对照 mi400-cache-scope-temporal-hints）。"),

    # ---- GL1 仲裁与 GL1→GLARB 接口（Perfmon P14 "Arbitration Efficiency" / "GL1-GLARB"）
    M("gl1a_util", "GL1A 仲裁器忙比例", "GL1AUtil", "ratio", NOTE_DERIVED,
      caveat="⚠**厂商 description 疑似有误**：`GL1A_PERF_SEL_BUSY` 与 `GL1A_PERF_SEL_CYCLE` "
             "的描述**逐字相同**（均为 *\"Number of cycles. Not windowable.\"*），BUSY 一条显然是复制粘贴。"
             "比值的分子语义**未经确认**，上机前不要据此判断 GL1A 是否饱和。" + " " + NOT_WINDOWED),
    M("gl1a_req_bus_util", "GL1A 请求总线利用率", "GL1ABusReqUtil", "ratio", NOTE_DERIVED,
      caveat=NOT_WINDOWED),
    M("gl1_glarb_rd_bw", "GL1→GLARB 读字节", "GL1C_GLARBRdBW", "bytes", NOTE_DERIVED,
      caveat="⚠**方向与口径都与名字不符**：厂商原文 *\"Number of **physical 32B beats of data returned by GL2 to GL1**\"* ⇒ 计的是 **GL2→GL1 的返回数据**（下行），且是**物理 beat**；而 `gl1_rd_bw` 计的是 **GL1 收到的请求**（上行）且按 **logical size**。两者方向相反、口径不同，**相除或相减都没有意义**。"),
    M("gl1_glarb_rd_lat", "GL1→GLARB 读延迟", "GL1C_GLARBRdLatency", "cycles", NOTE_DERIVED),
    M("gl1_glarb_req_stall", "GL1→GLARB 请求停顿", "GL1C_GLARBReqStall", "ratio", NOTE_DERIVED,
      caveat=PENDING_NOT_BUSY),
    M("gl1_buffer_full_stall", "GL1C buffer 满停顿", "GL1CBufferFullStall", "ratio", NOTE_DERIVED,
      caveat=PENDING_NOT_BUSY),

    # ---- GLARB 层（Perfmon P14；此前整层零覆盖）
    M("glarb_util", "GLARBC 忙比例", "GLARBCUtil", "ratio", NOTE_DERIVED,
      caveat="config 里另有 `GLARBUtil`（读 GRBM_PERF_SEL_GLARB_BUSY + GUI_ACTIVE）；"
             "因 GRBM 预算=1 无法单次采全，故此处选用 GLARBC 侧的同名概念。"),
    M("glarbc_rd_bw", "GLARB 读请求字节", "GLARBCReqBWRd", "bytes", NOTE_DERIVED,
      caveat="⚠**厂商 description 有误，以计数器名为准**：`GLARBC_PERF_SEL_REQ_READ_32B` 与 `..._64B` "
             "的描述**逐字相同且都写 128B**（*\"Count of read requests for 128B of data\"*）——"
             "两个不同尺寸的计数器不可能都是 128B，是复制粘贴错误。"
             "**本表按名字取 32B / 64B 权重**（与 GL1C 同族 `REQ_READ_32B/64B` 的写法一致）。"),
    M("glarbc_wr_bw", "GLARB 写请求字节", "GLARBCReqBWWr", "bytes", NOTE_DERIVED),
    M("glarb_gl2_rd_lat", "GLARB→GL2 读延迟", "GLARBC_GL2RdLatency", "cycles", NOTE_DERIVED),
    M("glarb_buf_full_stall", "GLARB buffer 满停顿", "GLARBCBufFullStall", "ratio", NOTE_DERIVED,
      caveat=PENDING_NOT_BUSY),
    M("gl2a_c0_req_stall", "GL2A→GL2C channel 请求停顿率（4 个物理 channel）",
      "GL2A_GL2C0ReqStallRate", "ratio", NOTE_DERIVED,
      caveat="共 4 个物理 channel（GL2C0..3）各有一个同构指标，**四者应一起看**："
             "channel 间差异即 GL2 侧的负载不均衡。"
             "⚠ 采集约束（算术结论，非未知）：四者共享同一个 `GL2A_PERF_SEL_BUSY` 分母，"
             "去重后需 5 槽而 GL2A 预算为 4 ⇒ **一次 replay 采不全**，本表拆为 "
             "`mem-gl2-chan-a`（ch0–2）与 `mem-gl2-chan-b`（ch3）两组。"),

    # ---- GL2 缓存带宽与维护（Perfmon P14）
    M("gl2_rd_req_bw", "GL2 读请求字节", "GL2CRdReqBW", "bytes", NOTE_DERIVED),
    M("gl2_wr_req_bw", "GL2 写请求字节", "GL2CWrReqBW", "bytes", NOTE_DERIVED),
    M("gl2_atomic_req_bw", "GL2 atomic 请求字节", "GL2CAtomicReqBW", "bytes", NOTE_DERIVED),
    MC("gl2_writeback", "GL2 writeback 次数", "GL2C_PERF_SEL_ALL_GCR_WB_WRITEBACK", "count",
       ["GL2C_PERF_SEL_ALL_GCR_WB_WRITEBACK"], CFGSRC,
       "cache maintenance：writeback/invalidate 会占用 tag 管线，与命中率无关但影响吞吐。"),

    # ---- Shader↔VMEM 总线（Perfmon P13 "Bus Utilizations and Stalls"）
    M("sq_row0_bus_util", "SQ Row0 总线利用率", "SQRow0BusUtil", "ratio", NOTE_DERIVED,
      caveat="Row0/Row1 对应两条 pipe（与 LDS 计数器的 ROW 语义一致），不是 SPG 的 6 个 segment。"),
    M("sq_row1_bus_util", "SQ Row1 总线利用率", "SQRow1BusUtil", "ratio", NOTE_DERIVED,
      caveat="与 sq_row0_bus_util 之差即两条 pipe 的 shader 侧总线不对称度。"),
    M("wgp_gl0_req_bus_util", "WGP→GL0 请求总线利用率", "WGP_GL0_ReqBusUtil", "ratio", NOTE_DERIVED,
      caveat=INST_CYCLES_TEX),
    M("txd_data_bus_util", "TXD 返回数据总线利用率", "TXDDataBusUtil", "ratio", NOTE_DERIVED),

    # ---- scalar / ifetch
    M("icache_hit", "指令 cache 命中率", "SQCIcacheHitRate", "ratio", NOTE_DERIVED,
      caveat=PER_BANK),
    M("dcache_hit", "标量 data cache 命中率", "SQCDcacheHitRate", "ratio", NOTE_DERIVED,
      caveat=PER_BANK),
    M("ifetch_lat", "取指延迟", "InstrFetchLatency", "cycles", NOTE_DERIVED,
      caveat=UNWINDOWED_MIX),
    M("smem_lat", "SMEM 延迟", "SmemLatency", "cycles", NOTE_DERIVED,
      caveat=SMEM_NORM_PAIR + " " + UNWINDOWED_MIX),
]

# ------------------------------------------------------------------ passes
P = lambda i, g, purpose, cs: {"id": i, "group": g, "purpose": purpose,
                               "counters": [need(c) for c in cs],
                               "validated_as": "未验证（分组由 rocprofv3 再拆）"}

passes = [
    P("triage-1", "triage", "时间去哪了：wave 等待构成 + 发射总停顿",
      ["SQWaitCountWavesPct", "SQWaitStateWavesPct", "SQReadyStateWavesPct", "SQInstIssueStallRate", "SQWaveLife"]),
    P("triage-2", "triage", "算力管线占用 + WGP 忙比例",
      ["XDLPipelineUtil", "CMACCPipelineUtil", "SMACCPipelineUtil", "WGPUtil", "ActiveWGPs"]),
    # GL2C 预算 4：HitRate(HIT,MISS) + EAHBMRdBW(EA_RDREQ_DRAM) + EAHBMWrBW(EA_WRREQ_DRAM) = 4 个原始计数器。
    # GL2CUtil(BUSY,CYCLE) 会再占 2 个 → 移到 mem-gl2。
    P("triage-3", "triage", "访存层级命中率与 DRAM 字节",
      ["GL2CLookupHitRate", "TCPLookupHitRate", "GL2C_EAHBMRdBW", "GL2C_EAHBMWrBW"]),

    # GRBM 预算只有 1：SPIUtil 与 UTCL2Util 各自需要 2 个 GRBM 原始计数器
    # （*_BUSY 与 GUI_ACTIVE），**单次 replay 内无法采全**，只能各自单独成组。
    P("occ-spi", "occupancy", "占用率与派发：在飞 wave、派发率、未分配率",
      ["SPIWaveOccupancyPerSE", "SPIWaveDispatchRate", "SPIResourceNoAllocRate"]),
    P("occ-queue", "occupancy", "SPI 每队列占用（CSQ pipe0 的 6 个 queue）",
      ["SPI_PERF_CSQ_P0_Q0_OCCUPANCY", "SPI_PERF_CSQ_P0_Q1_OCCUPANCY",
       "SPI_PERF_CSQ_P0_Q2_OCCUPANCY", "SPI_PERF_CSQ_P0_Q3_OCCUPANCY",
       "SPI_PERF_CSQ_P0_Q4_OCCUPANCY", "SPI_PERF_CSQ_P0_Q5_OCCUPANCY"]),
    # CPC 预算 2：CPCUtilization(BUSY,ALWAYS_COUNT)=2 已满，Workgroups 计数需单独成组。
    P("dispatch-cpc", "occupancy", "CPC 忙比例与 SPI 线程派发率",
      ["CPCUtilization", "SPIThreadDispatchRate", "SPI_CPCPreAllocReqStallRate"]),
    P("dispatch-cpc-wg", "occupancy", "CPC 微引擎在忙的工作组数",
      ["CPCMicroEngineBusyWorkgroups"]),
    P("dispatch-commit-lat", "occupancy", "wave 提交延迟（ra_alloc→wavedone）与 GOG 回滚",
      ["SPI_PERF_CSN_WAVE_IN_FLIGHT", "SPI_PERF_CSN_WAVE", "SPI_PERF_RA_GOG_REWIND"]),
    P("occ-limit", "occupancy", "占用率受限于哪种资源（VGPR/LDS/waveslot/barrier）",
      ["SPIResourceAllocVGPRFullFailureRate", "SPIResourceAllocLDSFullFailureRate",
       "SPIResourceAllocWaveslotsFullFailureRate", "SPIResourceAllocBarrierFullFailureRate"]),
    P("occ-limit2", "occupancy", "其余限制来源（P27 面板：bulky/temp/named-barrier/tg_limit/wave_limit）",
      ["SPIResourceAllocBulkyFullFailureRate", "SPIResourceAllocTempSpaceFullFailureRate",
       "SPIResourceAllocNamedBarriersFullFailureRate",
       "SPI_PERF_RA_TGLIM_CU_FULL_CSN", "SPI_PERF_RA_WVLIM_STALL_CSN"]),

    # GL2C 预算 4。HitRate(HIT,MISS)=2 + ReadLookupMissRate(READ_TAG_MISS,REQ)=2 已满。
    P("mem-gl2", "memory", "GL2 命中与 miss",
      ["GL2CLookupHitRate", "GL2CReadLookupMissRate"]),
    # GL2CPipelineStall(TAG_STALL,BUSY) 与 GL2CUtil(BUSY,CYCLE) 共享 BUSY ⇒ 去重后 GL2C:3
    P("mem-gl2-stall", "memory", "GL2 延迟、tag 停顿与忙比例",
      ["GL2CPipelineStall", "GL2CUtil"]),
    P("mem-gl2-lat", "memory", "GL2→EA 读延迟",
      ["GL2C_EARdLatency"]),                                # EA_RDREQ_LEVEL, EA_RDREQ = 2
    # GCEA_SE 预算只有 2 → DRAM/GMI/EA 侧必须拆成三组，每组最多 2 个 GCEA_SE 原始计数器。
    P("mem-dram", "memory", "GL2→EA 的 DRAM / 远端字节（GL2C 侧）",
      ["GL2C_EAHBMRdBW", "GL2C_EAHBMWrBW", "GL2C_EARemoteMemoryRdBW"]),   # GL2C:3
    P("mem-target", "memory", "GL2→EA 的其它目标：跨 node / Host CPU",
      ["GL2C_PERF_SEL_EA_RDREQ_RM_NODE", "GL2C_PERF_SEL_EA_RDREQ_CPU"]),
    P("mem-ea-bw", "memory", "EA/SARB 侧 DRAM 与 GMI 字节",
      ["DRAMReadBW", "GMIReadBW"]),                                        # GCEA_SE:2
    # GCEA_SE 预算 2：STALL_DRAM + CYCLE = 2 已满；OutstandingDRAMReadReq 另需 SARB_OUTSTANDING_DRAM_RD ⇒ 单独成组。
    P("mem-ea-stall", "memory", "EA 侧 DRAM 反压",
      ["GCEA_SDP_DRAMStall"]),                                             # STALL_DRAM, CYCLE = 2
    P("mem-ea-inflight", "memory", "EA 平均在飞 DRAM 读请求",
      ["GCEAOutstandingDRAMReadReq"]),                                     # SARB_OUTSTANDING_DRAM_RD, CYCLE = 2
    P("mem-gl0gl1", "memory", "GL0/GL1 命中与字节、GL0→GL1 延迟",
      ["TCPLookupHitRate", "TCPSectorLookupHitRate", "GL0_GL1ReadBandwidth",
       "GL0_GL1ReadLatency", "GL1CUtil", "GL1CReqRdBW"]),
    P("mem-vmem-lat", "memory", "VMEM load 延迟（level 计数器）",
      ["VMemLoadLatency"]),

    P("pipe-issue", "pipeline", "各管线发射停顿分解",
      ["VALUIssueStallRate", "VMEMIssueStallRate", "LDSIssueStallRate",
       "SALUIssueStallRate", "SMEMIssueStallRate", "TDMIssueStallRate", "VMEMArbiterIssueStallRate"]),
    P("pipe-lds", "pipeline", "LDS 冲突与停顿",
      ["LDSBankConflictStallRate", "LDSBankConflictStallRateRead", "LDSBankConflictStallRateWrite",
       "LDSAddressConflictStallRate", "LDSStallRate", "LDSUtilization"]),
    P("pipe-lds-lat", "pipeline", "LDS 访问延迟",
      ["LDSAccessLatency"]),
    P("pipe-lds-port", "pipeline", "两条 LDS/VMEM pipe 的不均衡与 TDM 抢带宽",
      ["TX_PERF_SEL_VMW_RAM_STALL_SECONDARY_PORT_LDS",
       "TX_PERF_SEL_VMW_RAM_STALL_FOR_GL1_READ_LDS",
       "TX_PERF_SEL_VMW_RAM_STALL_FOR_GL1_WRITE_LDS",
       "TX_PERF_SEL_VMW_LDS_BANK_CONFLICT_ROW0",
       "TX_PERF_SEL_VMW_LDS_BANK_CONFLICT_ROW1"]),
    P("pipe-lds-segment", "pipeline", "LDS segment 冲突（两条 pipe 撞同一 segment）",
      ["LDSSegmentConflictStallRate"]),
    P("pipe-lds-raw", "pipeline", "LDS read-after-write 冒险（分 pipe）与 atomic 冲突",
      ["TX_PERF_SEL_VMW_LDS_ADDR_CONFLICT_ROW0", "TX_PERF_SEL_VMW_LDS_ADDR_CONFLICT_ROW1",
       "TX_PERF_SEL_VMW_LDS_BANKCONF_ATOMIC_CNT", "TX_PERF_SEL_VMW_LDS_ATOMIC_RETURN"]),
    P("pipe-lds-output", "pipeline", "LDS 输出侧（VCD）：仲裁阻塞与 VGPR 返回",
      ["TX_PERF_SEL_VCD_LDS_OUTPUT_STALL", "TX_PERF_SEL_VCD_LDS_VGPRS"]),
    P("pipe-lds-bw", "pipeline", "LDS 读/写/atomic 带宽与利用率",
      ["LDSUtilizationLoad", "LDSUtilizationStore", "LDSUtilizationAtomics",
       "TX_PERF_SEL_VCA_LDS_LOAD_BANDWIDTH_BYTES", "TX_PERF_SEL_VCA_LDS_STORE_BANDWIDTH_BYTES",
       "TX_PERF_SEL_VCA_LDS_ATOMIC_BANDWIDTH_BYTES"]),
    P("mem-gl0-bytes", "memory", "GL0 读/写字节（与 LDS 字节并列看分配）",
      ["TX_PERF_SEL_VCA_CACHE_LOAD_BANDWIDTH_BYTES", "TX_PERF_SEL_VCA_CACHE_STORE_BANDWIDTH_BYTES"]),
    P("align-cost", "memory", "非对齐 aligner 周期：检验 256/128 对齐建议",
      ["TX_PERF_SEL_VCA_LDS_DOUBLEDWORD_UNALIGNED_CYCLES",
       "TX_PERF_SEL_VCA_FLAT_DOUBLEDWORD_UNALIGNED_CYCLES",
       "TX_PERF_SEL_VCA_BUFFER_DOUBLEDWORD_UNALIGNED_CYCLES"]),
    P("pipe-shader-bus", "pipeline", "Shader↔GL0 总线利用率（Row0/Row1 = 两条 pipe）",
      ["SQRow0BusUtil", "SQRow1BusUtil", "WGP_GL0_ReqBusUtil", "TXDDataBusUtil"]),

    P("mem-gl0-stall", "memory", "GL0 容量 / LFIFO / GL0→GL1 请求停顿",
      ["TCPCapacityStallRate", "TCPLatencyFIFOStallRate", "GL0_GL1RequestStall"]),
    P("mem-gl1-backpressure", "memory", "GL1 反压与分 pipe 的返回阻塞",
      ["TX_PERF_SEL_VMW_GL1_VMW_BACK_PRESSURE", "TX_PERF_SEL_VMW_GL1_VMW_RDRET_STALL",
       "TX_PERF_SEL_VMW_GL1_PENDING_STALL"]),
    P("mem-prefetch", "memory", "预取是否真的发出（CU/GL2 scope）与 last-use 提示",
      ["TX_PERF_SEL_VMW_GL1_REQ_CU_PREFETCH", "TX_PERF_SEL_VMW_GL1_REQ_L2_PREFETCH",
       "TX_PERF_SEL_VMW_GL1_REQ_LU"]),
    P("mem-gl1-arb", "memory", "GL1A 仲裁效率",
      ["GL1AUtil", "GL1ABusReqUtil"]),
    # GL1C 预算 4：RdBW(32B,64B)=2 + RdLatency(LEVEL,REQ)=2 已满。
    P("mem-gl1-glarb", "memory", "GL1→GLARB 接口：带宽与延迟",
      ["GL1C_GLARBRdBW", "GL1C_GLARBRdLatency"]),
    P("mem-gl1-glarb-stall", "memory", "GL1→GLARB 接口停顿",
      ["GL1C_GLARBReqStall", "GL1CBufferFullStall"]),
    # GLARBC 预算 4：ReqBWRd + ReqBWWr 各 2 个原始计数器已满；Util/BufFull 另起一组。
    P("mem-glarb", "memory", "GLARB 请求带宽（读/写）",
      ["GLARBCReqBWRd", "GLARBCReqBWWr"]),
    P("mem-glarb-util", "memory", "GLARB 利用率与 buffer 满停顿",
      ["GLARBCUtil", "GLARBCBufFullStall"]),
    P("mem-glarb-gl2", "memory", "GLARB→GL2 读延迟",
      ["GLARBC_GL2RdLatency"]),
    # GL2A 预算 4：4 个 channel 的 REQ_GL2C{0..3} 共享同一个 BUSY 分母 ⇒ 去重后 5 槽 > 4。
    # 故拆成 3+1，两次 replay 即可覆盖全部 4 个 channel，看 channel 间是否不均衡。
    P("mem-gl2-chan-a", "memory", "GL2A→GL2C channel 0–2 请求停顿",
      ["GL2A_GL2C0ReqStallRate", "GL2A_GL2C1ReqStallRate", "GL2A_GL2C2ReqStallRate"]),
    P("mem-gl2-chan-b", "memory", "GL2A→GL2C channel 3 请求停顿",
      ["GL2A_GL2C3ReqStallRate"]),
    P("mem-gl2-bw", "memory", "GL2 缓存请求带宽（读/写/atomic）",
      ["GL2CRdReqBW", "GL2CWrReqBW", "GL2CAtomicReqBW"]),
    P("mem-gl2-maint", "memory", "GL2 cache maintenance（writeback）",
      ["GL2C_PERF_SEL_ALL_GCR_WB_WRITEBACK"]),

    P("compute-mix", "compute", "指令构成：WMMA / VALU / 跳过 / EXEC 变化",
      ["SQ_PERF_SEL_INSTS_VEC32_VALU_WMMA", "SQ_PERF_SEL_INSTS_VALU",
       "SQ_PERF_SEL_INSTS_ALL", "SQ_PERF_SEL_INSTS_VALU_EXEC_SKIPPED",
       "SP_PERF_SEL_VALU_EXEC_MASK_CHANGE"]),
    P("compute-dtype", "compute", "WMMA FLOP 的精度构成",
      ["SQ_PERF_SEL_VALU_WMMA_FLOP_FP4", "SQ_PERF_SEL_VALU_WMMA_FLOP_FP6",
       "SQ_PERF_SEL_VALU_WMMA_FLOP_FP8", "SQ_PERF_SEL_VALU_WMMA_FLOP_BF16",
       "SQ_PERF_SEL_VALU_WMMA_FLOP_FP16", "SQ_PERF_SEL_VALU_WMMA_FLOP_FP32"]),
    P("compute-fp64", "compute", "FP64 管线占用（MI450 FP64 repeat rate 32/37）",
      ["DoublePrecisionPipelineUtil", "SQ_PERF_SEL_INSTS_VALU_DP"]),

    P("tdm-async", "tdm", "TDM / async 搬运是否生效、是否反压",
      ["TX_PERF_SEL_VCA_TDM_LOAD_BANDWIDTH_BYTES", "TX_PERF_SEL_VCA_TENSOR_DMA_WAVEFRONT",
       "TX_PERF_SEL_VCA_TENSOR_ASYNC_LOAD_DMA_REQUEST", "TX_PERF_SEL_VCA_TENSOR_RETRY_DMA_REQUEST",
       "TX_PERF_SEL_VCA_ASYNC_LOAD_BANDWIDTH_BYTES", "TX_PERF_SEL_VCA_ASYNC_DIRECT_MAX_INFLIGHT",
       "SQ_PERF_SEL_INSTS_TDM", "SQ_PERF_SEL_INSTS_ASYNC_LOAD", "SQ_PERF_SEL_INSTS_ALL"]),
    P("tdm-async-store", "tdm", "TDM / async 的写方向字节",
      ["TX_PERF_SEL_VCA_TDM_STORE_BANDWIDTH_BYTES", "TX_PERF_SEL_VCA_ASYNC_STORE_BANDWIDTH_BYTES"]),

    # GL1C 预算 4：MulticastBW(128B,256B)=2 + UnicastBW(128B,256B)=2 已满。
    P("multicast", "multicast", "multicast vs unicast 字节",
      ["GL1CReqRdMulticastBW", "GL1CReqRdUnicastBW",
       "SQ_PERF_SEL_INSTS_MULTICAST_LOAD", "SQ_PERF_SEL_INSTS_ALL"]),
    P("multicast-stall", "multicast", "multicast 降级率与 tracker 耗尽",
      ["GL1CMulticastToUnicastDowngradeRate", "GL1CMulticastTrackerDepletionStall",
       "GL0_GL1ClusterRequestLatency"]),   # GL1C: DOWNGRADE,BUSY,DEPLETS = 3
    # GL1C 预算 4：4 个 tracker 的超时计数正好占满，可一次采全，看 tracker 间是否均衡。
    P("multicast-timeout", "multicast", "4 个 tracker 的超时（请求晚于 multicast 窗口 → retry）",
      ["GL1C_PERF_SEL_REQ_MULTICAST_TIMEOUT0", "GL1C_PERF_SEL_REQ_MULTICAST_TIMEOUT1",
       "GL1C_PERF_SEL_REQ_MULTICAST_TIMEOUT2", "GL1C_PERF_SEL_REQ_MULTICAST_TIMEOUT3"]),
    P("multicast-early-exit", "multicast", "TDM early exit（与超时是不同事件）",
      ["GL1C_PERF_SEL_REQ_MULTICAST_EARLY_EXIT"]),

    P("xlat", "translation", "地址翻译：UTCL0/UTCL1 命中、延迟、停顿",
      ["UTCL0LookupHitRate", "UTCL1LookupHitRate", "UTCL0ThrashStallRate",
       "UTCL1RequestLatency", "UTCL0LookupLatency"]),


    P("scalar", "scalar", "标量与取指路径",
      ["SQCIcacheHitRate", "SQCDcacheHitRate", "InstrFetchLatency", "SmemLatency"]),
]

TRIAGE = ["triage-1", "triage-2", "triage-3"]

# ------------------------------------------------------------------ bottlenecks
def B(bid, title, aliases, kernelwiki, symptom, primary, secondary, extra_passes,
      confirm, refute, blind, note, hyps):
    return {"id": bid, "title": title, "aliases": aliases, "kernelwiki": kernelwiki,
            "symptom": symptom, "primary_metrics": primary, "secondary_metrics": secondary,
            "confirm": confirm, "refute": refute, "pmc_blind": blind,
            "passes": TRIAGE + extra_passes, "gfx1250_note": note,
            "techniques": [], "hypotheses": hyps}


H = lambda lever, mech, verify: {"lever": lever, "mechanism": mech, "verify": verify}

bottlenecks = [
    B("low-occupancy", "占用率低（Low Occupancy / WGP Underfill）",
      ["low-occupancy", "occupancy", "低占用", "cu-underfill", "wgp-underfill", "grid underfill", "填不满"],
      "pattern-low-sm-utilization",
      "WGP 大量空闲或在飞 wave 远低于上限：grid 太小、WG 切分不当，或每个 WG 资源占用过大导致驻留数低。",
      ["wgp_util", "active_wgps", "wave_occupancy", "res_no_alloc"],
      ["ra_vgpr_full", "ra_lds_full", "ra_waveslot_full", "ra_barrier_full", "spi_util",
       "ra_bulky_full", "ra_tempspace_full", "ra_named_barrier_full",
       "ra_tglim_full", "ra_wvlim_stall", "spi_queue_occupancy"],
      ["occ-spi", "occ-limit", "occ-limit2", "occ-queue"],
      "wgp_util 明显低于 1，或 active_wgps 远小于可见 WGP 数；配合 ra_*_full 指出是哪种资源先耗尽。",
      "wgp_util 接近 1 但仍慢 → 转 compute-bound / memory-bound / pipeline-stalls。",
      "PMC 是整个 dispatch 的累计值，没有时间线：分不清“全程半满”与“尾部空转”。要用 mi450-att-collect 看时间线。",
      "MI450 每 socket 256 WGP（4 XCD × 2 SE × 2 SA × 8 WGP × 2），每 WGP 4×SIMD32、LDS/GL0 合计 384 KB 可分区。"
      "占用率受限资源要用 SPI 的 RA_*_FULL 系列区分，不要只看 VGPR。",
      [H("按实际可见 WGP 数而不是理论峰值切分 grid",
         "grid 不是 WGP 数的整数倍时，最后一轮只有少数 WGP 有活干。",
         "active_wgps 上升且 wgp_util 上升；kernel_ns 下降。"),
       H("降低每 wave 的 VGPR / LDS 占用以提高驻留 wave 数",
         "占用率由最先耗尽的资源决定；MI450 每 SIMD 1024 VGPR。",
         "ra_vgpr_full 或 ra_lds_full 下降，wave_occupancy 上升。"),
       H("检查 barrier 使用：barrier 槽位也会限制驻留",
         "SPI 的 barrier 资源独立于 VGPR/LDS，可能先耗尽。",
         "ra_barrier_full > 0 即坐实；去掉不必要的 barrier 后该值下降。")]),

    B("tail-effect", "尾部效应（Tail Effect / 波次量化）",
      ["tail-effect", "尾部效应", "wave quantization", "quantization", "last wave", "波次量化"],
      "pattern-tail-effect",
      "总 WG 数不是并发容量的整数倍，最后一轮只有少量 WGP 在干活，整体时间被这条尾巴拉长。",
      ["grid_wgs", "active_wgps", "wgp_util"],
      ["wave_occupancy", "wave_life"],
      ["occ-spi"],
      "WG 数 mod (可见 WGP × 每 WGP 驻留 WG) 的余数很小，且 wgp_util 明显低于 1。",
      "WG 数远大于并发容量（尾巴占比可忽略）时，慢的原因在别处。",
      "PMC 无时间线，看不到“尾巴有多长”。必须用 kernel-trace 的时间戳做多尺寸扫描，或用 ATT。",
      "MI450 一个 socket 256 WGP；分区模式会改变进程可见的 WGP/XCD 数，量化计算必须用实际可见数而不是 256。",
      [H("把 grid 调整为并发容量的整数倍（或改用持久化 kernel）",
         "消除最后一轮的半空状态。",
         "wgp_util 上升，kernel_ns 下降；对多个 grid 尺寸做扫描看锯齿是否变平。"),
       H("拆小 WG 让调度粒度更细",
         "粒度越细，尾部浪费的绝对时间越少。",
         "active_wgps 在尾段更高；但注意 WG 变小可能抬高 ra_waveslot_full。")]),

    B("memory-bound", "带宽/访存受限（Memory Bound）",
      ["memory-bound", "memory", "bandwidth", "hbm", "带宽受限", "访存受限", "dram"],
      "pattern-memory-bound",
      "时间主要花在数据搬运上：算术强度低或复用差，GL2 命中率低、DRAM 流量接近上限。",
      ["gl2_hit", "hbm_rd_bytes", "hbm_wr_bytes", "gl2_rd_miss"],
      ["gl0_hit", "gl2_ea_rd_lat", "ea_dram_stall", "ea_outstanding_rd",
       "remote_rd_bytes", "gmi_rd_bw", "vmem_load_lat", "gl2_util",
       "gl2_rd_req_bw", "gl2_wr_req_bw", "gl2_atomic_req_bw", "gl2_writeback",
       "gl0_capacity_stall", "gl0_lfifo_stall", "gl0_gl1_req_stall",
       "gl1a_util", "gl1_glarb_rd_bw", "gl1_glarb_rd_lat", "gl1_glarb_req_stall",
       "glarb_util", "glarbc_rd_bw", "glarb_gl2_rd_lat", "gl2a_c0_req_stall",
       "remote_node_rd_bytes", "host_cpu_rd_bytes",
       "gl1_back_pressure", "gl1_rdret_stall_pipe0", "gl1_pending_stall_pipe0",
       "prefetch_cu_scoped", "prefetch_gl2_scoped", "gl1_req_last_use"],
      ["mem-gl2", "mem-gl2-bw", "mem-dram", "mem-target", "mem-gl0gl1", "mem-gl0-stall",
       "mem-vmem-lat", "mem-gl1-arb", "mem-gl1-glarb", "mem-glarb", "mem-glarb-gl2",
       "mem-gl1-backpressure", "mem-prefetch"],
      "hbm_rd_bytes/kernel_ns 接近实测可达带宽，且 gl2_hit 低、ea_dram_stall 上升。",
      "DRAM 字节远低于上限而 wave_wait_cnt 高 → 是延迟不是带宽，转 pipeline-stalls。",
      "这些是 GL2→EA 的请求侧计数，不是 DRAM 控制器计数；MALL/远端的归属未验证。"
      "更要紧的是：counter replay 下每组单独跑，功耗压力不累积、DPM 不降频——"
      "standalone 相差 27% 带宽的两个配置在 PMC 下可能只差 1%。带宽结论必须以计时 A/B 为准，"
      "功耗/频率行为另用 mi450-pm-capture 采。",
      "gfx1250 没有 TCC/TCP 命名：层级是 GL0(WGP) → GL1 → GLARB → GL2 → EA。"
      "远端与 GMI 流量要用 GL2C_EARemoteMemoryRdBW / GMIReadBW 单独拆开，不要混进 HBM 字节里。",
      [H("提高 GL2 复用：按 GL2 分区做 WG 映射（XCD-aware tiling）",
         "MI450 的 GL2 在 AID 侧、按通道分布，WG 的落位决定了复用与跨 die 流量。",
         "hbm_rd_bytes 下降、gl2_hit 上升；remote_rd_bytes / gmi_rd_bw 下降。"),
       H("先减字节：低精度存储 + 寄存器内反量化",
         "带宽受限时字节数比指令数更值钱。",
         "hbm_rd_bytes 按比例下降，kernel_ns 同向下降；用 wmma_flop_mix 确认精度真的变了。"),
       H("用 TDM / async 直通 LDS，绕开 WGP cache 并加深预取",
         "直通路径省掉 GL0 的占用，并让搬运与计算重叠。",
         "async_load_bytes / tdm_load_bytes > 0，gl0_gl1_rd_bw 降到底噪；async_inflight_max 上升。"),
       H("对只流一遍的操作数加非时域(nt)提示",
         "避免一次性数据污染 GL2。",
         "gl2_hit 对其余操作数上升；注意按 operand 而不是按 kernel 选择。"
         "可用 gl1_req_last_use 确认 last-use 策略是否真的落到请求上。"),
       H("加预取（“Prefetch more data”）",
         "预取把 miss 延迟挪到计算之前；CU-scoped 与 GL2-scoped 落点不同。",
         "**先确认预取真的发出**：prefetch_cu_scoped / prefetch_gl2_scoped 由 0 变非零。"
         "再看 vmem_load_lat 下降、gl2_hit 上升。若两个 prefetch 计数器都不动，"
         "说明改写没生效——不要继续调深度。"
         "⚠ 预取过量会挤占 GL0/GL1 容量：同时观察 gl0_capacity_stall 与 gl1_back_pressure，"
         "两者上升即说明已经过头。")]),

    B("compute-bound", "算力受限（Compute Bound）",
      ["compute-bound", "compute", "算力受限", "mfma", "wmma", "matrix", "flops"],
      "pattern-compute-bound",
      "矩阵/向量管线接近饱和，时间由指令吞吐决定；或看似算力受限实则被反量化、转换等非矩阵指令稀释。",
      ["wmma_pipe_util", "valu_core_util", "wmma_per_valu", "wmma_flop_mix"],
      ["valu_side_util", "fp64_pipe_util", "exec_skip_share", "exec_mask_change",
       "issue_stall_valu", "wave_ready"],
      ["compute-mix", "compute-dtype", "compute-fp64"],
      "wmma_pipe_util 高且 wmma_flop_mix 落在期望精度上，同时访存指标都不紧张。",
      "wmma_pipe_util 高但 wmma_per_valu 很低 → 大量非矩阵指令在稀释，先砍那部分。",
      "PMC 给不出每条指令的停顿位置，也给不出 co-execution 是否真的发生。需要 ATT。"
      "另外 SQ_PERF_SEL_INST_CYCLES_VALU_WMMA 计的是周期不是指令数。"
      "**在 A0 上 PMC 还多一个盲点**：SQ_PERF_SEL_INST_CYCLES_VALU_SIDE 对 VOPD/VOPD3 不计数"
      "（SPG §1.1.4 第 2 条），core/side 拆分失真。",
      "gfx1250 用 WMMA 而不是 MFMA 命名；FP64 在 MI450/XCD-ML 上 repeat rate 为 32(独立)/37(相关)，"
      "是 MI430 的约 32 倍慢——FP64 慢在 MI450 上往往是硬件特性而不是 kernel 缺陷。"
      "另外 ECC 硅片上 ≤16 bit 目标寄存器的 VALU 是半速，吞吐表不能按面值套用。"
      "**stepping 敏感**：A0（gfx1250-strict）的 WMMA F8/F4 是半速、没有 WMMA…_F4 与 block16 convert，"
      "且 SPG 第 5 章的全部速率数据都是 B0 的——本瓶颈页的量化结论在 A0 上需重新标定"
      "（见 mi450-isa-a0-errata）。",
      [H("提高矩阵指令占比：把标量/转换开销挪出内层循环",
         "非矩阵指令占据发射槽，直接挤掉 WMMA。",
         "wmma_per_valu 上升，wmma_pipe_util 上升，kernel_ns 下降。"),
       H("确认精度真的落到了期望的 WMMA 路径",
         "期望 fp8 却跑在 fp16 上，等于白白损失一半以上吞吐。",
         "wmma_flop_mix 中期望精度的计数器非零而其它接近零。"),
       H("避开 FP64：能用 FP32/TF32 就不用 FP64",
         "MI450 的 FP64 repeat rate 为 32/37。",
         "fp64_pipe_util 下降；若算法必须 FP64，则此路不通，不要反复试。"),
       H("减少分支发散",
         "发散有两重代价：lane 被浪费，且 **EXEC 变化会使 wave 的 source-cache 失效**"
         "（4 entry，SPG §5.3.2）⇒ 操作数需重读 VGPR。",
         "**exec_mask_change 下降**（直接信号）；exec_skip_share 只在 EXEC 全 0 时才动，"
         "部分发散看不到，不要只看它。")]),

    B("pipeline-stalls", "流水线停顿 / 依赖等待（Pipeline Stalls）",
      ["pipeline-stalls", "stall", "latency-bound", "依赖等待", "流水停顿", "waitcnt"],
      "pattern-pipeline-stalls",
      "算力和带宽都不紧张，但 wave 大部分时间在等：等 waitcnt、等依赖、等发射槽。",
      ["wave_wait_cnt", "wave_wait_any", "wave_ready", "issue_stall_all"],
      ["issue_stall_valu", "issue_stall_vmem", "issue_stall_lds", "issue_stall_smem",
       "vmem_arb_full", "vmem_load_lat", "wave_life"],
      ["pipe-issue", "mem-vmem-lat"],
      "wave_wait_cnt 占据 wave 时间的大头，而 wgp_util / 带宽指标都不饱和。",
      "wave_ready 高（就绪却发不出去）→ 是发射端竞争，看 issue_stall_* 分解到具体管线。",
      "PMC 给不出停顿发生在哪条指令上，也区分不了“等 load”与“等 WMMA 依赖”的具体配比。用 ATT。",
      "gfx1250 的等待分解要靠 SQ_PERF_SEL_WAIT_* 系列；注意 wave_wait_cnt(等 waitcnt) 与 "
      "wave_wait_any(任意等待) 的分母都是 WAVE_CYCLES，两者可同时很高。",
      [H("加深流水：软件流水 / 双缓冲，让搬运与计算重叠",
         "等待来自没有别的 wave 或别的指令可跑。",
         "wave_wait_cnt 下降，wave_ready 或管线占用上升。"),
       H("放宽 waitcnt 粒度：只等真正需要的计数",
         "过粗的 s_waitcnt 会把无关的在飞请求也等上。",
         "wave_wait_cnt 下降；注意未完成的直通 LDS 搬运会把后续等待退化成最严格的形式。"),
       H("提高占用率，用更多 wave 掩盖延迟",
         "延迟受限时并发是最直接的解。",
         "wave_occupancy 上升且 wave_wait_cnt 占比下降；若 ra_*_full 同时上升则此路受限。")]),

    B("register-pressure", "寄存器压力 / spill（Register Pressure）",
      ["register-pressure", "寄存器压力", "spill", "vgpr", "scratch", "溢出"],
      None,
      "VGPR 需求过高压低了驻留 wave 数，或已经溢出到 scratch，访存路径上多出本不该有的流量。",
      ["ra_vgpr_full", "wave_occupancy", "active_wgps"],
      ["ra_lds_full", "wave_wait_cnt", "gl0_hit"],
      ["occ-limit", "occ-spi"],
      "ra_vgpr_full 显著 > 0，且 kernel-trace 的 VGPR/Scratch_Size 字段确认了高占用或非零 scratch。",
      "ra_vgpr_full ≈ 0 而占用率仍低 → 限制资源是 LDS / wave slot / barrier，不是寄存器。",
      "spill 到 scratch 的流量在 PMC 里和普通 global 访存混在一起，没有独立计数器可直接隔离。"
      "要靠 kernel-trace 的 Scratch_Size 字段与编译期资源报告来确认。",
      "**1024 有两个含义，别混**（SPG §3.3.2.1/§3.3.2.3）：每 SIMD 的**物理池**是 1024 VGPR，"
      "单个 wave 经 `S_SET_VGPR_MSB` 的**可寻址上限**也是 1024 ⇒ 一个 wave 用满就独占该 SIMD。"
      "分配来自 64 blocks，1024-VGPR 芯片上每 block = 8 个 wave32 VGPR（即分配粒度 8）。"
      "源文描述过 1536 的变体但未指明属于哪颗芯片，不要按 1536 规划。"
      "**MI450 不支持 Dynamic VGPR**（SPG §1.1.1.1 printed 3，DEGFXMI400-6784）——"
      "它指的是“SPI 给同一 workgroup 内不同 wave 分配不同数量”，**不是**每 wave 的上限。"
      "⇒ 同 workgroup 内所有 wave 分配量相同，**没有“给部分 wave 少分以挤进更多 wave”这条路**。"
      "ECC 在 MI450 上覆盖 SGPR/VGPR/LDS/cache data 且不可关闭。",
      [H("降低内层循环的活跃变量数 / 调整 tile 尺寸",
         "VGPR 需求直接决定每 SIMD 能驻留多少 wave：驻留数 ≈ 池 1024 ÷ 每 wave 分配量，"
         "且分配按 8 VGPR 粒度向上取整（64 blocks × 8）。",
         "ra_vgpr_full 下降，wave_occupancy 上升。"
         "⚠ 跨过粒度边界才有效：从 264 降到 257 不改变块数，占用率不动。"),
       H("把只读的大数组从寄存器挪到 LDS",
         "用 LDS 换 VGPR。",
         "ra_vgpr_full 下降但 ra_lds_full 可能上升——净效果要看 wave_occupancy。"),
       H("确认 scratch 为 0",
         "一旦 spill 到 scratch，每次访问都是一次访存。",
         "kernel-trace 的 Scratch_Size = 0；非零时优先消除。")]),

    B("launch-bound", "启动/调度受限（Launch Bound）",
      ["launch-bound", "launch", "启动受限", "kernel launch", "small kernel", "调度开销"],
      None,
      "kernel 本身极短，时间被启动、派发、同步开销主导，采 PMC 的意义有限。",
      ["kernel_ns", "grid_wgs"],
      ["wave_dispatch_rate", "spi_util", "cpc_util", "spi_thread_dispatch_rate",
       "cpc_prealloc_stall", "cpc_busy_workgroups", "wave_commit_latency", "gog_rewind"],
      ["dispatch-cpc", "dispatch-cpc-wg", "dispatch-commit-lat"],
      "kernel_ns 小到与空 kernel 的下限同量级，且 grid 很小。",
      "kernel_ns 远大于启动下限 → 按其它瓶颈走。",
      "启动开销发生在 kernel 之外，PMC 采不到。要用 --kernel-trace/--runtime-trace 比较空 kernel 基线。",
      "先量空 kernel 与空 graph replay 的下限，再判断值不值得优化 kernel 本体。",
      [H("合并小 kernel / 用 graph 降低每次启动开销",
         "固定开销摊薄到更多工作上。",
         "端到端时间下降而单个 kernel_ns 不变。"),
       H("增大每次启动的工作量",
         "同上，提高有效工作占比。",
         "kernel_ns 上升但总时间下降。")]),

    B("lds-conflict", "LDS bank 冲突（LDS Bank Conflict）",
      ["lds-conflict", "lds", "bank conflict", "bank冲突", "共享内存冲突", "swizzle"],
      None,
      "LDS 访问因 bank / 地址冲突被串行化，LDS 路径成为瓶颈。",
      ["lds_bank_conflict", "lds_segment_conflict", "lds_stall", "lds_access_lat"],
      ["lds_bank_conflict_rd", "lds_bank_conflict_wr", "lds_addr_conflict", "lds_util", "issue_stall_lds",
       "lds_bank_conflict_pipe0", "lds_bank_conflict_pipe1", "lds_secondary_port_stall",
       "lds_stall_by_gl1_read", "lds_stall_by_gl1_write",
       "lds_util_load", "lds_util_store", "lds_util_atomic", "lds_load_bytes", "lds_store_bytes",
       "sq_row0_bus_util", "sq_row1_bus_util",
       "lds_raw_hazard_pipe0", "lds_raw_hazard_pipe1", "lds_bank_conflict_atomic",
       "lds_atomic_return", "lds_output_stall", "lds_return_to_vgpr"],
      ["pipe-lds", "pipe-lds-lat", "pipe-lds-port", "pipe-lds-segment", "pipe-lds-bw",
       "pipe-lds-raw", "pipe-lds-output", "pipe-shader-bus"],
      "lds_bank_conflict 明显 > 0 且 lds_stall 同向；读写分解能指出是 load 还是 store 侧；"
      "pipe0/pipe1 分解能指出是否只压在一条 pipe 上。",
      "lds_bank_conflict ≈ 0 而 LDS 仍慢 → 依次看：lds_addr_conflict（**RAW 冒险，不是 bank 冲突**，"
      "padding/swizzle 对它无效）、lds_util（是否根本没打满）、issue_stall_lds、"
      "lds_stall_by_gl1_read（TDM/async 回写在抢带宽）、lds_output_stall（邻居 pipe 或 SPI 抢输出仲裁）。",
      "PMC 不告诉你是哪条 ds_ 指令、哪种访问模式冲突。需要 ATT 或在源码上做受控实验。",
      "**地址位域（SPG §4.7.1，可据此解析预测）**：`ADDR[18:0] = {Segment[2:0], SRAM_addr[7:0], Bank[5:0], ByteInBank[1:0]}`，"
      "即 `bank = ADDR[7:2]`（64 banks × 4 B，每 256 B 重复一次 ⇒ 256 B stride 把所有 lane 打到同一 bank）、"
      "`segment = ADDR[18:16]`（6 个 segment，每 64 KB）。两个位域不重叠 ⇒ bank 与 segment 可独立构造，互为阴性对照。"
      "**两条 pipe**：gfx1250 上 LDS 指令属于 VMEM 指令，Perfmon P7 显示 SIMD0+SIMD1→TXA0、SIMD2+SIMD3→TXA1，"
      "所谓“两条 VMEM pipe”与“两条 LDS pipe”是同一对。SPI 轮转派发 wave ⇒ `waveid & 1` 即 pipe 选择位。"
      "⚠ 计数器名里的 `ROW0/ROW1` 指 **pipe**，不是 SPG 的 6 个 segment（全表只有 ROW0/ROW1）。"
      "LDS 与 WGP$ 共用 384 KB（P7 图固定标注 LDS 320 KB + Cache 64 KB）；LDS 分配粒度 1 KB(Perfmon) vs 2 KB(SPG) 仍有版本冲突。",
      [H("对 LDS 布局做 XOR swizzle 或加 padding",
         "打散同一 bank 上的并发访问；bank = ADDR[7:2]。",
         "lds_bank_conflict 下降，lds_access_lat 下降。"
         "**若 lds_addr_conflict（RAW 冒险）才是主项，此手段无效**——那是时序问题不是布局问题。"),
       H("拉开对同一 LDS 地址的写→读间距",
         "lds_addr_conflict 计的是 read-after-write hazard（P19 event 195），与 bank 布局无关。",
         "lds_addr_conflict 下降而 lds_bank_conflict 不变（两者互为阴性对照）。"),
       H("错开 segment：让两条 pipe 不撞同一 segment",
         "segment = ADDR[18:16]，与 bank 位域不重叠，可单独调。",
         "lds_segment_conflict 下降，而 lds_bank_conflict 不变（互为阴性对照）。"),
       H("均衡两条 pipe 的流量",
         "SPI 轮转派发，waveid 奇偶决定 pipe；只让半数 wave 发访存会浪费另一条 pipe 的 direct-copy 额度（每 pipe 64 req）。",
         "lds_secondary_port_stall 下降；lds_bank_conflict_pipe0/pipe1 趋于接近。"),
       H("把 TDM/async 回写与 shader 的 LDS 读错开",
         "GL1 回写 LDS 是高优先级，会挤掉 shader 自身的 LDS 访问。",
         "lds_stall_by_gl1_read / _write 下降。"),
       H("改变访问粒度：用更宽的向量访问减少事务数",
         "更少但更宽的访问通常冲突更少。",
         "lds_util 上升而 lds_stall 下降。"),
       H("区分读写：读写冲突的修法不同",
         "读侧冲突常来自广播模式，写侧常来自转置。",
         "先看 lds_bank_conflict_rd / _wr 哪个高，只改那一侧再复测。")]),

    B("tdm-async", "TDM / 异步搬运未生效或反压（TDM & Async Copy）",
      ["tdm-async", "tdm", "async", "异步搬运", "tensor data mover", "async copy", "预取"],
      None,
      "期望用 TDM / async 直通搬运重叠计算，但实际没走上该路径，或走上了却被后端反压。",
      ["tdm_dma_wavefronts", "tdm_load_bytes", "async_load_bytes", "async_inflight_max"],
      ["tdm_retry_rate", "tdm_inst_share", "async_load_share", "issue_stall_tdm", "gl0_gl1_rd_bw",
       "tdm_store_bytes", "async_store_bytes", "unaligned_cycles_lds", "unaligned_cycles_flat",
       "lds_stall_by_gl1_read", "lds_stall_by_gl1_write"],
      ["tdm-async", "tdm-async-store", "align-cost"],
      "改写后 tdm_dma_wavefronts / async_load_bytes 从 0 变为非零，且 gl0_gl1_rd_bw 相应下降。",
      "这些计数器仍然是 0 → 改写没有生效，先解决“路径没走上”，不要继续调参数。",
      "PMC 看不到 TDM 描述符的正确性，也看不到同步是否安全。"
      "**MI450/MI430 没有实现非 cluster 场景下 workgroup_mask≠0 的降级逻辑，误用会挂或损坏数据**——"
      "这是正确性问题，不是性能问题，PMC 不会替你发现。",
      "gfx1250 的 TDM 有独立的发射停顿计数器(TDMIssueStallRate)与 DMA 请求/重试计数器。"
      "MI450 不支持 TDM 的 context save/restore，TENSOR_STOP/TENSOR_SAVE 也已不存在。",
      [H("确认 TDM/async 路径真的被走上",
         "写法不对时会静默退回普通 load。",
         "tdm_dma_wavefronts 或 async_load_bytes 由 0 变非零——这是前置条件，先过这关。"),
       H("加深预取深度让搬运与计算重叠",
         "在飞请求越多，越能掩盖延迟。",
         "async_inflight_max 上升，wave_wait_cnt 下降。"),
       H("若 tdm_retry_rate 高则降低并发搬运量",
         "后端反压时继续加压只会更慢。",
         "tdm_retry_rate 下降且 kernel_ns 下降。"),
       H("让 TDM 的 dim0 对齐到 256/128 倍数",
         "非对齐请求要经 aligner 额外处理（Perfmon P18 events 71–74）；对齐后每 pipe 的 64 req "
         "direct-copy 额度也更容易吃满，减少溢出到 GL0。",
         "unaligned_cycles_lds / _flat 下降；gl0_load_bytes 下降而 tdm_load_bytes 不变。"
         "**若 unaligned_cycles 本来就接近 0，这条建议对该 kernel 无效**——先测再改。"),
       H("错开 TDM 回写与 shader 的 LDS 访问",
         "GL1 回写 LDS 是高优先级，会挤掉 shader 自身的 LDS 读（P19 event 205 的输出仲裁同理）。",
         "lds_stall_by_gl1_read / _write 下降。")]),

    B("multicast-cluster", "Multicast / Cluster 未命中（Multicast Downgrade）",
      ["multicast-cluster", "multicast", "cluster", "多播", "广播", "降级"],
      None,
      "期望多个 WGP 共享同一份数据（multicast），实际被降级为 unicast，GL1 流量成倍放大。",
      ["multicast_rd_bytes", "unicast_rd_bytes", "multicast_downgrade"],
      ["multicast_tracker_depletion", "cluster_req_lat", "multicast_load_share", "gl1_rd_bw",
       "multicast_early_exit", "multicast_timeout0"],
      ["multicast", "multicast-stall", "multicast-timeout", "multicast-early-exit"],
      "multicast_downgrade 明显 > 0，或 multicast_rd_bytes 远低于 unicast_rd_bytes 而算法本应共享。",
      "multicast_rd_bytes 已占主导 → multicast 已生效，瓶颈在别处。",
      "PMC 不告诉你 cluster 是否按预期组成。"
      "**再次强调：workgroup_mask≠0 用在非 cluster 的 wave 上，MI450/MI430 会挂或损坏数据**，"
      "这条必须在代码层面保证，不能靠计数器事后发现。",
      "gfx1250 的 GL1C 有 multicast/unicast 分开的字节计数与降级率、tracker 耗尽停顿，"
      "可以直接判断 multicast 是否吃到。ISA 的 CLUSTER_LOAD_* 会安全降级，TDM 的 workgroup_mask 不会——两者不要混为一谈。",
      [H("让共享同一 tile 的 WGP 落进同一 cluster",
         "multicast 只在 cluster 内成立。",
         "multicast_rd_bytes 上升、unicast_rd_bytes 下降、multicast_downgrade 下降。"),
       H("若 tracker 耗尽则降低并发 multicast 请求数",
         "tracker 是有限资源，耗尽即退化。",
         "multicast_tracker_depletion 下降。")]),

    B("translation-tlb", "地址翻译受限（TLB / Translation Bound）",
      ["translation-tlb", "tlb", "translation", "地址翻译", "utcl", "页表"],
      None,
      "访问跨越过多页面，地址翻译成为瓶颈：UTCL0/1 命中率低、翻译停顿高。",
      ["utcl0_hit", "utcl1_hit", "utcl0_thrash"],
      ["utcl1_req_lat", "utcl2_util", "vmem_load_lat", "utcl0_lookup_lat"],
      ["xlat"],
      "utcl0_hit / utcl1_hit 低且 utcl0_thrash > 0，同时访存延迟高而 DRAM 带宽并不饱和。",
      "TLB 命中率正常 → 延迟来自 cache/DRAM 侧，转 memory-bound。",
      "PMC 看不到页大小与分配策略。是否启用大页、XNACK 模式如何，都要从运行环境侧确认。",
      "gfx1250 的翻译路径是 UTCL0(WGP 内) → UTCL1 → UTCL2。"
      "注意 xnack-replay 模式下 MI450/MI430 存在 s_prefetch 相关的已知 bug，需要 s_wait_xcnt 0。",
      [H("提高访问的页局部性 / 使用大页",
         "减少活跃页数即减少 TLB 压力。",
         "utcl0_hit / utcl1_hit 上升，utcl0_thrash 下降。"),
       H("避免大跨步扫射式访问",
         "大 stride 会让每次访问落在不同页。",
         "utcl0_hit 上升；同时观察 gl0_hit 是否同向改善。")]),

    B("scalar-ifetch", "标量路径 / 取指受限（Scalar & Instruction Fetch）",
      ["scalar-ifetch", "ifetch", "icache", "取指", "标量", "smem"],
      None,
      "指令 cache 或标量路径成为瓶颈：循环体过大、指令流不局部，或标量常量访问频繁 miss。",
      ["icache_hit", "ifetch_lat"],
      ["dcache_hit", "smem_lat", "issue_stall_smem", "issue_stall_salu"],
      ["scalar"],
      "icache_hit 偏低且 ifetch_lat 高，同时 wave_wait_any 中包含明显的取指等待。",
      "icache_hit 接近 1 → 取指不是问题。",
      "PMC 不给出是哪段代码导致 icache 抖动。需要结合反汇编体积与 ATT。",
      "gfx1250 每 WGP 一个 SQC，指令与标量数据 cache 的命中率分别可采。"
      "循环展开会增大代码体积，可能以 icache 命中率为代价换取指令级并行。",
      [H("控制展开倍数，缩小热循环的代码体积",
         "展开过度会把热循环撑出 icache。",
         "icache_hit 上升、ifetch_lat 下降，且 kernel_ns 下降。"),
       H("把重复的标量加载提到循环外",
         "减少 SMEM 往返。",
         "smem_lat 影响下降、issue_stall_smem 下降。")]),
]

# ------------------------------------------------------------------ assemble
metric_ids = {m["id"] for m in metrics}
for b in bottlenecks:
    for k in ("primary_metrics", "secondary_metrics"):
        for mid in b[k]:
            if mid not in metric_ids:
                ERRORS.append(f"bottleneck {b['id']}: unknown metric {mid}")
pass_ids = {p["id"] for p in passes}
for b in bottlenecks:
    for p in b["passes"]:
        if p not in pass_ids:
            ERRORS.append(f"bottleneck {b['id']}: unknown pass {p}")

# every metric's counters must be held together by at least one pass (same_pass constraint)
for m in metrics:
    if m.get("same_pass") and m["counters"]:
        if not any(set(m["counters"]) <= set(p["counters"]) for p in passes):
            ERRORS.append(f"metric {m['id']}: same_pass but no pass holds {m['counters']}")

if ERRORS:
    print("BUILD FAILED:")
    for e in ERRORS:
        print("  -", e)
    sys.exit(1)

data = collections.OrderedDict()
data["schema_version"] = 1
data["id"] = "mi450-bottleneck-pmc"
data["arch"] = "mi450"
data["gfx"] = "gfx1250"
data["classification"] = "private"
data["generated_note"] = (
    "Single source of truth for the MI450/gfx1250 bottleneck->PMC map. Wiki pages under "
    "wiki/mi400/mi450-bottleneck-*.md, queries/by-bottleneck-mi450.md and "
    "references/mi450-pmc-passes/*.txt are rendered from this file by "
    "`scripts/bottleneck_pmc.py --arch mi450 --render`. Edit this file, then re-render; "
    "do not hand-edit the rendered outputs. Built by build_mi450_data.py, which resolves every "
    f"counter name against {CFG_REL} and fails if a name is not defined for gfx1250.")
data["evidence_status"] = collections.OrderedDict([
    ("counter_names",
     f"source-reported: every counter and derived-metric name below was resolved against {CFG_REL} "
     "(rocprofiler-sdk format, 5768 entries, architecture gfx1250) at build time. Block, event number "
     "and expression are copied from that file. A name absent from it is a build error, so this table "
     "contains no invented bindings."),
    ("metric_formulas",
     "source=gfx1250-config:<name> means the formula is the vendor expression verbatim. source=inferred "
     "means THIS map composed the formula from counters that exist; the combination is not vendor-defined. "
     "Every metric carries verdict=unvalidated."),
    ("runtime_binding",
     "NOT VERIFIED. No MI450 PMC run backs this map. Counter definitions exist in the bundled config, but "
     "resolution by rocprofv3, pass grouping, instance/normalisation semantics, units and magnitudes are all "
     "unconfirmed. Validate with the stage-0 runbook before quoting any number."),
    ("pass_grouping",
     "NOT VERIFIED. Groups here are authored for readability and size, not from a measured per-block slot "
     "budget. rocprofv3 re-splits them; the real replay count is what `pmc_run.sh -g` reports."),
    ("collection_caveats", [
     "VMP registers must be armed or whole blocks (TX_* among them) read exactly 0 with no error.",
     "ROCPROFILER_METRICS_PATH must point at the directory holding the bundled config.yaml, or rocprofv3 "
     "exits 0 and writes nothing.",
     "LD_LIBRARY_PATH must include the ROCm SDK libs, or the profiler library never loads.",
     "Counter replay runs each group in isolation: power pressure never accumulates and DPM does not "
     "throttle. Do not draw bandwidth or clock conclusions from PMC; use mi450-pm-capture.",
     "_LEVEL counters are occupancy (accumulated every cycle), not counts. Their quotient with the matching "
     "request count is a mean latency.",
     "Counters accumulate over the dispatch: divide by Runtime_us before comparing configurations.",
     "Multi-process workloads must use -g; the one-shot replay deadlocks in waitpid().",
    ]),
])
data["sources"] = [
    {"id": "mi450-counter-config", "title": "gfx1250 counter definitions bundled with the mi450-pmc-collect skill (rocprofiler-sdk config.yaml, 5768 entries)",
     "url": CFG_REL, "use": "计数器名 / block / event / 派生指标表达式的唯一来源"},
    {"id": "mi450-pmc-collect", "title": "skills/mi450-pmc-collect (collection procedure, VMP arming, pmc_run.sh)",
     "url": "skills/mi450-pmc-collect/SKILL.md", "use": "采集流程与三项静默失败的前置条件"},
    {"id": "mi450-att-collect", "title": "skills/mi450-att-collect (instruction trace)",
     "url": "skills/mi450-att-collect/SKILL.md", "use": "PMC 解释不了时的 T3 手段"},
    {"id": "mi450-pm-capture", "title": "skills/mi450-pm-capture (power/clock capture)",
     "url": "skills/mi450-pm-capture/SKILL.md", "use": "功耗/频率行为——PMC replay 下测不到"},
    {"id": "mi400-spg", "title": "MI400 Shader Programming Guide (MI450-B0/XCD-ML, MI430/XCD-HPC)",
     "url": "wiki/mi400/spg-mi400-source.md", "use": "FP64 repeat rate、WMMA hazard、TDM 限制等机制依据"},
    {"id": "kernelwiki-by-problem", "title": "mit-han-lab/KernelWiki queries/by-problem.md (bottleneck taxonomy re-targeted here)",
     "url": "https://github.com/mit-han-lab/KernelWiki/blob/main/queries/by-problem.md",
     "use": "瓶颈分类命名的对照"},
]
data["geak_card_base"] = ""
data["block_budget"] = collections.OrderedDict([
    ("source", "mi400-perfmon"),
    ("gfx1250", collections.OrderedDict([
        ("CPC", 2), ("SPI", 6), ("SQG", 8), ("SQ", 8),
        ("TCP", 8),          # = P11 "GL0/UTCL0"（config.yaml 把 TX_PERF_SEL_* 归在 block TCP）
        ("GL1A", 4), ("GL1C", 4), ("GLARBA", 4), ("GLARBC", 4),
        ("GL2A", 4), ("GL2C", 4),
        ("GCEA_SE", 2),      # = P11 "EA"
        ("GC_UTCL1", 4),     # = P11 "UTCL1"
        ("GRBM", 1),         # 不在 P11 表内；数值由本仓库确认
    ])),
    ("no_budget_blocks", []),
    ("no_budget_note",
     "预算取自 **MI400 Perfmon P11「MI400 Perfmon Registers and Events」表（IMAGE-VERIFIED，13 行逐行核对）**，"
     "经确认适用于 MI450，两处 block 名映射（P11 `GL0/UTCL0` → config 的 `TCP`；P11 `EA` → `GCEA_SE`）亦已确认。"
     "**`GRBM` 不在 P11 表内，其预算 =1 由本仓库确认**（非源文数值）。"
     "P11 标题为 MI400，且 GL1A/GL1C/GLARBA/GLARBC 四行注 “New in MI430”。"),
    ("max_counters_per_pass", 12),
    ("accumulate_rule",
     "派生指标（config.yaml 中带 expression 的名字）可以直接写进 `pmc:` 行，由 rocprofiler-sdk 展开其依赖，"
     "因此本表不需要 gfx950 那样的 `-E extra_counters.yaml`。含 accumulate(...,HIGH_RES) 的派生指标"
     "（如 VMemLoadLatency）单独成组，避免与其它计数器争用槽位。"
     "**槽位按去重后的原始计数器计**：两个派生指标读同一个原始计数器只占一个槽；"
     "一个派生指标可能读多个 block 的原始计数器，各自计入所属 block。"),
])
data["runtime_variables"] = collections.OrderedDict([
    ("wgp_per_socket", "满配 MI450 为 256 **active** WGP。Perfmon P5 原文：每 SE **17 physical / 16 active** WGP，"
                       "1 SPI per SE；256 = 16 active × 2 SE × 8 XCC。**归一化用 active（16/SE），不是 physical（17/SE）**。"
                       "分区模式会改变进程可见数量，采集前用 rocminfo 确认实际可见值。"),
    ("cu_is_overloaded",
     "⚠**“CU”在两类来源里是两个尺寸**：(a) MI300 惯例与本仓库拓扑表的 `34 physical / 32 enabled` 行里，"
     "CU = **WGP**（4 SIMD）；(b) **MI400 SPG** §3.4.10 `SIMD_ID[0] = \"CU within WGP\"` 里，"
     "CU = **SIMD pair = 半个 WGP**，每 WGP 2 个 CU。两者各自成立，不可互换。"
     "**SPG 那个位域是字面正确的**：`SIMD_ID[0]` 选 WGP 内的 CU，`SIMD_ID[1]` 选 CU 内的 SIMD（2×2=4）。"
     "但**“有独立 CU”不等于“有独立 cache scope”**：两个 CU 各拥一条 VMEM/LDS pipe"
     "（Perfmon P7：SIMD0+1→TXA0、SIMD2+3→TXA1，**pipe 边界即 CU 边界**），"
     "但它们汇入同一个 GL0 与同一块 LDS。"),
    ("hierarchy",
     "SIMD → CU(2 SIMD) → WGP(2 CU = 4 SIMD) → SA(8 WGP) → SE(2 SA = 16 WGP) → "
     "XCD(2 SE = 32 WGP) → AID(4 XCD = 128 WGP) → socket(2 AID = **256 WGP**)。"
     "⇒ 每 socket 256 WGP / 512 CU / 1024 SIMD。实例归一化按哪一级，取决于计数器挂在哪一层。"),
    ("simd_per_wgp", "4 × SIMD32（来源：mi400-soc-topology / Perfmon P5）。"),
    ("vmem_lds_pipe", "每个 WGP 有 **2 条 pipe**；gfx1250 上 LDS 指令属于 VMEM 指令，"
                      "所谓“两条 VMEM pipe”与“两条 LDS pipe”是同一对。Perfmon P7（IMAGE-VERIFIED）："
                      "`SIMD0+SIMD1 → TXA0`、`SIMD2+SIMD3 → TXA1`，各自一个 CL Coalesce 与 LFIFO(640)，"
                      "之后汇入同一个 Tag Lookup / Cache RAM(64KB) / LDS RAM(320KB)。"
                      "SPI 按轮转派发 wave（wave0→SIMD0, wave1→SIMD2, wave2→SIMD1, wave3→SIMD3, …）"
                      "⇒ **`waveid & 1` 即 pipe 选择位**；`waveid` 可用 opus 的 "
                      "`waveid_in_workgroup()`（`s_bfe_u32 ttmp8, 0x50019` = ttmp8[29:25]）取得。"
                      "**direct-copy 额度为每 pipe 64 req**（该 pipe 上的 2 个 SIMD 分享），超出走 GL0。"
                      "此额度与 SPG §4.10.8 的 TDM 在飞限制（3/wave、6/SIMD，issue→XACK）是**两套独立配额**。"),
    ("lds_gl0_per_wgp", "LDS 与 WGP cache 合计 384 KB/WGP，按 64 KB 粒度在两者间划分"
                        "（LDS 0–320 KB，WGP$ ≥64 KB；来源：mi400-soc-topology）。"),
    ("vgpr_per_simd",
     "**1024 是两个不同的量，数值相同**（SPG §3.3.2.1/§3.3.2.3，printed 32–34）："
     "(a) **每 SIMD 的物理池** = 1024 VGPR（SPI 从 64 blocks 分配，1024-VGPR 芯片上每 block = 8 个 wave32 VGPR）；"
     "(b) **单个 wave 的可寻址上限** = 1024（经 `S_SET_VGPR_MSB` + VGPR-indexing，取代 MI300 的 ACCUM_OFFSET）。"
     "⇒ **一个 wave 用满 1024 就独占该 SIMD**；驻留 wave 数由池 1024 ÷ 每 wave 分配量决定。"
     "**MI450 不支持 Dynamic VGPR**（SPG §1.1.1.1 printed 3，DEGFXMI400-6784）⇒ "
     "同一 workgroup 内所有 wave 的 VGPR 分配量**相同**；`ra_vgpr_full` 反映的是这个统一分配量导致的池耗尽，"
     "不存在“部分 wave 少分一点以挤进更多 wave”的可能。"),
    ("xcd_count", "pmc_run.sh 的 XCD_COUNT 默认 8；与分区模式相关，采集前用 rocminfo 确认。"),
    ("kernel_ns", "由 kernel-trace 时间戳得到，用作所有“字节→带宽”换算的分母。"),
])
data["trace_fields"] = {
    "fields": ["Start_Timestamp", "End_Timestamp", "Grid_Size", "Workgroup_Size",
               "VGPR_Count", "SGPR_Count", "LDS_Block_Size", "Scratch_Size"],
    "note": "字段名取自 rocprofv3 --kernel-trace 的 CSV 表头，**在 MI450 上未逐列确认**："
            "不同 rocprofv3 版本列名不同，且 gfx950 上 VGPR_Count 存在需要乘 2 的折算、"
            "LDS_Block_Size 只含静态 LDS 等陷阱。上机时先打印表头再使用，不要照搬 gfx950 的折算规则。",
}
data["collection_notes"] = [
    "0. **先确认 stepping**：读 sysfs 的 `capability` bit 25:22 得 ASIC revision，`0` 即 A0。"
    "A0 编译用 `--offload-arch=gfx1250-strict`，B0 用 `--offload-arch=gfx1250`。"
    "注意 `rocminfo` 只有在 `HSA_DISABLE_GFX12_STRICT=0` 时才显示 `-strict` 后缀，"
    "默认可能在 A0 上报 `gfx1250`——不要只看 rocminfo。A0 与 B0 的 PMC 数据不可跨 stepping 比较"
    "（见 mi450-isa-a0-errata）。",
    "1. 先跑 `counters/sanity_pmc.txt` 验证管线：VMP 已 arm、config.yaml 路径正确、CSV 真的有行。",
    "2. 多进程 workload 必须用 `-g`；一次性形式会在 waitpid() 死锁，严重时需要重启主机。",
    "3. 所有计数器是整个 dispatch 的累计值：比较不同配置前先除以 Runtime_us。",
    "4. `_LEVEL` 是占用不是计数；与对应请求数相除才是平均延迟。",
    "5. PMC 只解释机制；是否变快以冻结基线的计时 A/B + 正确性校验为准。",
    "6. 功耗/降频在 counter replay 下测不到，另用 `mi450-pm-capture`。",
    "7. 本表所有结论为 `unvalidated`：上机后请把验证结果写回 data 文件再重新渲染。",
    "8. 上机步骤、每条公式的验证方法与 A/B 协议见 "
    "`references/mi450-pmc-passes/VALIDATION_RUNBOOK.md`。",
]
data["closed_questions"] = [
    "- gfx1250 **没有** `TCC_*` / `TA_*` / `TD_*` / `TCX_*` / `TCA_*` 计数器：那是 gfx9 命名。"
    "层级为 GL0(WGP) → GL1 → GLARB → GL2 → EA。少数派生指标名仍以 `TCP` 开头（如 `TCPLookupHitRate`），"
    "但其底层是 `TX_PERF_SEL_VMW_*`。",
    "- 随技能分发的 `config.yaml` 有 5768 条全部 gfx1250 定义（2304 条原始事件 + 3464 条派生指标），"
    "远多于 ROCm 内置的 232 条 gfx1250 条目；`rocprofv3-avail` 只会列内置集合，与实际可采集集合不一致是预期现象。",
    "- 派生指标可以直接出现在 `pmc:` 行中（`sanity_pmc.txt` 即混用原始与派生名）。",
    "- **每 block 的 perfmon 计数器预算来自 MI400 Perfmon P11（IMAGE-VERIFIED）**，已确认适用于 MI450："
    "CPC 2 / SPI 6 / SQG 8 / SQ 8 / GL0-UTCL0 8 / GL1A 4 / GL1C 4 / GLARBA 4 / GLARBC 4 / GL2A 4 / GL2C 4 / "
    "EA 2 / UTCL1 4。**GRBM 不在该表内，预算未知**。",
    "- **计数器名里的 `ROW0/ROW1` 指两条 pipe（LDS0/LDS1），不是 SPG §4.7.1 的 6 个 segment**："
    "全部 5768 个计数器里只出现 ROW0/ROW1，没有 ROW2–5。按 SPG 的 row=segment 去读这些计数器会导致归因全错。",
    "- **LDS 指令在 gfx1250 上属于 VMEM 指令**（Perfmon P7：VMEM req 与 LDS req 在 SIMD 出口即并入同一 Arb）："
    "两条 “VMEM pipe” 与两条 “LDS pipe” 是同一对。",
    "- **`LDS_ADDR_CONFLICT` 不是“地址冲突”，是 read-after-write hazard**（Perfmon P19 event 195，"
    "IMAGE-VERIFIED：*\"stalled by **read-after-write hazard** situations\"*）。它与 bank conflict 机制不同："
    "bank 冲突来自同周期撞 bank（`bank = ADDR[7:2]`），RAW 冒险来自写后立刻读同一地址。"
    "**padding / swizzle 能降前者，降不了后者。**",
    "- **`VMW` 与 `VCD` 是 LDS 流水的不同级**：VMW = 输入/执行侧，VCD = 输出/返回侧"
    "（P19 events 203–205 均为 TX_VCD_*）。两者的 stall 周期**不可相加**。",
    "- **P19 event 205 记录“邻居 pipe 抢输出仲裁”**：*\"output stalled by output arbiter because it gave "
    "grant to **TXD / neighbor LDS** or due to **SPI conflict**\"* —— 这是两条 pipe 相互干扰在输出侧的直接证据。",
    "- **非对齐代价可直接观测**（Perfmon P18 events 71–74）：`*_UNALIGNED_CYCLES` 计 aligner 额外周期，"
    "可用来检验“TDM dim0 取 256/128 倍数”这类对齐建议是否真的有收益。",
    "- **`SQ_VALU_WMMA_FLOP_*` 不是 FLOP 数，是 issue-cycle 数**（Perfmon P16，IMAGE-VERIFIED）："
    "*\"only report 1 per issue cycle\"*，每种精度对应固定的 Ops/SIMD32 常数（FP32→128、FP64→64、"
    "FP16/BF16→2048、FP8→4096、I8→4096、FP6→8192、FP4→8192、I4→8192、F6F4→4096）；sparse 时报 2。"
    "**必须乘常数才是 FLOP**，且不同精度的原始值不可直接相加或比大小。",
    "- **WMMA FLOP 的精度归属有明确规则**（P16）：FP8 = 最大输入类型为 FP8 即计入；"
    "F6F4 = 输入仅 F6/F4（**含任一 F8 则计入 FP8**）；FP4 = **两源都是 FP4** 才计入。",
    "- **`RM_MEM` 与 `RM_NODE` 是两回事**（Perfmon P26，IMAGE-VERIFIED）："
    "`RM_MEM` = *\"Remote Memory ... (**Same Node**)\"*，`RM_NODE` = *\"**Remote Node** Bandwidth\"*。"
    "P26 同时确认所有 GL2-EA 带宽指标均为 `计数 × 32` 字节。",
    "- **GL1C multicast/unicast 计的是请求数**（Perfmon P22，IMAGE-VERIFIED）："
    "*\"# of multicast requests with **logical size** 128B\"* —— 派生指标乘 128/256 得字节，"
    "但 “logical size” 是请求声明值，不等于实际搬运字节。",
    "- **multicast 未吃满有三种不同原因**（P22 events 44–50）：downgrade（降级为 unicast）、"
    "**early-exit**、**4 个 tracker 各自的 timeout**。只看 downgrade 会漏掉后两种。",
    "- **预取是否发出可直接观测**（Perfmon P20 events 180/181）：`REQ_CU_PREFETCH`（CU scope）与 "
    "`REQ_L2_PREFETCH`（GL2 scope）分开计数 ⇒ “Prefetch more data” 这类建议可被证伪。",
    "- **VMP arm 是采集的硬前置，未 arm 时整块计数器静默读 0**（2026-09-30 实测，gfx1250 A0）："
    "`SQ_PERF_SEL_INSTS_VALU` / `INST_CYCLES_VALU` / `WAVE_CYCLES` / `SQG_PERF_SEL_CYCLES` 全部为 **0**，"
    "而 `SQ_PERF_SEL_WAVES`、`SQ_PERF_SEL_BUSY_CYCLES`、`GRBM_PERF_SEL_GUI_ACTIVE` 仍有值 —— "
    "**0 看起来像合法测量值，没有任何报错**。"
    "arm 方式（无 umr 时）：以 root 写 debugfs `"
    "/sys/kernel/debug/dri/<pci>/amdgpu_regs`，8 个 XCD 各写 `0x400` 到 `0x3B120 + xcd*0x40000`。"
    "⚠ **arm 与否还会改变 `BUSY_CYCLES` 的读数本身**（同一 w=4 配置：arm 前 1,100,897，arm 后 2,961,827，"
    "2.7×）⇒ **arm 前后的数据不可混用**。",
    "- **`gfx1250-strict` 在 ROCm 20260810 / clang 23.0.0git 上不存在**（实测：`unsupported HIP gpu "
    "architecture`；`--print-supported-cpus` 只列 gfx1250 / gfx1251 / gfx12-5-generic，`offload-arch` 报 "
    "`gfx1250`）。LLVM 上游源码有 `FeatureGFX1250_STRICT`，但**该发行版未暴露该 target**。"
    "当前以 `--offload-arch=gfx1250` 构建；工具链切换后再改回 `-strict`。"
    "⇒ **编译器可能未施加 A0 的规避**，反汇编门禁（`check_gfx1250_errata.py`）因此更重要，不是更次要。",
    "- **rocprofv3 连续调用会卡死**（实测）：单次 100% 成功，连跑 3 次以上全部超时（exit 137）。"
    "必须**每次调用前 `pkill -9 -f rocprofv3`**，且用 `timeout -s KILL`——普通 `timeout` 发 SIGTERM，"
    "它卡在 `waitpid()` 不响应。加 `sleep` 无效。",
    "- **`TX_PERF_SEL_*`（block TCP）每 WGP 一个实例，已跨两条 pipe 聚合**（本仓库确认）。"
    "带 `_ROW0/_ROW1` 后缀的是分 pipe 变体；无后缀者为合计，不要再乘 2。",
    "- **config 里的 `emulated` 标记 = 硬件近似值**（本仓库确认），不是“由其它计数器组合推出”⇒ "
    "它与同组其它计数器可独立计数，不存在同 pass 互斥问题。",
    "- **`ATOMIC_RETURN` 的 `per-simd` 标记**：PMC 只能抓一个 SIMD，故该值已是聚合结果"
    "（本仓库确认，建议上机复核）。",
    "- **LDS 分配粒度为 2 KB**，以 SPG 为准（§3.3.4 *\"LDS space is allocated in blocks of **2048 bytes**\"*；"
    "§1.1.1.1 printed 3 亦载 *\"LDS is now allocated by SPI in blocks of **2048** bytes rather than 1024\"*）。"
    "Perfmon P10 与 SPG §3.4.10 `LDS_ALLOC` 的 1 KB 是 Navi4 旧值，不采用。",
    "- **SPI 有 4 条硬件 pipe（CS0–CS3），每 pipe × 8 queue = 32 硬件队列**"
    "（本仓库确认；Perfmon P27 面板写 *\"Per-queue wave occupancy (**32**)\"*，与之一致）。"
    "`CSN` 的 N 即 configured pipe，默认 pipe0。",
    "- **`GLARBA` = Arbiter 侧，`GLARBC` = Client 侧**（本仓库确认）。两者预算各 4。",
    "- **`GL2A_GL2C{0..3}` 是 4 个物理 channel**（本仓库确认），不是“每个 GL2A 下挂 4 个”。",
    "- **`LDS_BANKCONF_ATOMIC_CNT` 的 description 写 `LDS1+LDS1` 是笔误**："
    "同族 9 个计数器里 8 个写 `LDS0+LDS1` / `LDSO_0+LDSO_1`，仅此一条例外；"
    "且 SPG 全文无 atomic 只走单侧 LDS 的描述（§3.3.4 明确 *\"MI400 operates only in WGP-mode "
    "(LDS space is shared by all 4 SIMDs)\"*）。按 `LDS0+LDS1` 理解。",
    "- **SPG 未描述 LDS atomic 的单侧分工**（`LDS_BANKCONF_ATOMIC_CNT` 的 `LDS1+LDS1` 为笔误）。"
    "已查：SPG 全文（LDS0/LDS1/two LDS/LDS pipe/atomic 邻近匹配，33 处命中逐条读）、"
    "config.yaml 同族 9 条 description（8 条写 LDS0+LDS1 或 LDSO_0+LDSO_1）、SPG §3.3.4"
    "（*\"MI400 operates only in WGP-mode (LDS space is shared by all 4 SIMDs)\"*）。",
    "- **`MULTICAST_EARLY_EXIT` 与“请求迟到”是两个不同事件**，不是方向相反的同一件事："
    "`EARLY_EXIT` 是 SPG 描述的 **TDM early exit**；"
    "“迟到”指请求**未在 multicast 窗口期内到达**、晚于窗口需 retry，对应 "
    "`REQ_MULTICAST_TIMEOUT{0..3}`（4 个 tracker 各一）。两者可同时非零。",
    "- **P27 的 “WG/Cluster/GOG commit latency” 可由 SPI level 计数器得到**："
    "`SPI_PERF_CSN_WAVE_IN_FLIGHT`（厂商原文 *\"waves in flight **from ra_alloc to wavedone**\"*）"
    "÷ `SPI_PERF_CSN_WAVE` = 平均提交到完成周期。不是能力缺口。",
    "- **P15 的 “Wave Divergence” 有直接计数器**：`SP_PERF_SEL_VALU_EXEC_MASK_CHANGE`。"
    "它比 `INSTS_VALU_EXEC_SKIPPED` 更直接——后者只在 EXEC **全 0** 时才计数，"
    "部分发散只有前者能看到。厂商描述还指出 EXEC 变化会**使 wave 的 source-cache 失效**。",
    "- **分 channel / 分 queue 采不全是预算算术，不是未知**："
    "`GL2A_GL2C{0..3}ReqStallRate` 四者共享同一个 `GL2A_PERF_SEL_BUSY` 分母，"
    "去重后需 5 槽 > GL2A 预算 4 ⇒ 必须拆两组（本表已拆）。"
    "`SPI_PERF_CSQ_P{0..3}_Q{0..7}_OCCUPANCY` 共 32 个而 SPI 预算 6 ⇒ 一次最多 6 个，"
    "本表取 pipe0 的 Q0–Q5；要看其它 pipe/queue 需另行 replay。",
    "- **`data/pmc.json`（spec 侧）与本表（工具链侧）已建立行级映射**："
    "见 `data/mi450_spec_to_toolchain.json`（由 `scripts/build_spec_mapping.py` 生成）。"
    "74 条 spec 计数器中 61 条已映射（41 confident / 13 likely / 7 tentative），13 条无单一对应物。"
    "**映射是人工判断，逐条可被推翻**，每条附 confidence 与 Perfmon 页依据。",
    "- **A0 上 `SQ_PERF_SEL_INST_CYCLES_VALU_SIDE` 对 VOPD/VOPD3 不计数**，而记入 core-macc"
    "（SPG §1.1.4 第 2 条，source-reported）⇒ A0 的 `valu_core_util` / `valu_side_util` 拆分失真。"
    "**该条的 B0 状态原文未述**：不可假定 B0 已修，也不可假定 B0 也有（见 mi450-isa-a0-errata §2.2）。",
    "- **A0 没有 `WMMA…_F4` 与 block16 convert 指令**，WMMA F8/F4 为半速"
    "（SPG 扉页 + Table 4；LLVM `wmma-f4-insts` / `block16-cvt-scale-insts` 仅在非 strict target）。",
    "- **SPG 第 5 章（性能）整章数据均为 B0**：*\"The performance documented in the performance "
    "chapter of this spec is for B0\"*。A0 的速率/延迟/co-exec 网格全部未验证。",
]
data["open_questions"] = [
    "- **每 block 槽位预算已闭合**（Perfmon P11，IMAGE-VERIFIED，已启用校验）；"
    "但**预算校验通过 ≠ 一次 replay 一定成功**：rocprofv3 的实际分组策略未上机验证。",
    "- 实例数与归一化：GL2C/GL1C/TX 等按 XCD×通道分实例，`reduce(...,sum)` 与 `max` 的选择由厂商表达式决定，"
    "但各 block 的实例数与分区模式的关系未在本节点确认。",
    "- 单位与量级：`*BW` 系列在 config 中是“字节总量”（表达式为计数 × 32/64/128），不是 GB/s；"
    "是否已按实例求和、是否需要再乘实例数，未验证。",
    "- `GL2C_EAHBMRdBW` 是否包含 MALL / 远端命中：未验证。",
    "- kernel-trace 各列在 MI450 上的确切语义（尤其 VGPR_Count 是否需要折算）：未验证。",
    "- MI450 上没有等价于 GEAK gfx950 的实测优化卡片集合：所有“候选手段”均为假设。",
    "- **A0 的随机采样是否可信**：B0 *\"hopefully fixes criticial bugs in stochastic performance "
    "sampling\"*（SPG §1.1.2）⇒ A0 的 stochastic / PC sampling 本身可能有 BUG，T3 手段在 A0 上存疑。",
    "- 本表其余指标在 A0 与 B0 上语义是否一致：除已列出的 `INST_CYCLES_VALU_SIDE` 外未逐个核对。",
    "- **P11 预算的两处 block 名映射是推断**：P11 `GL0/UTCL0` → config 的 `TCP`、P11 `EA` → `GCEA_SE`。"
    "若映射错误，相关组的预算校验结果随之失效。",
    "- **`GRBM` 的预算未知**（不在 P11 表内），目前 `occ-spi` 与 `xlat` 各用到 2 个 GRBM 原始计数器，未校验。",

    "- **spec↔工具链映射中 6 条为 `tentative`**：均为“spec 侧粗、工具链侧细”或“跨 block 借用”，"
    "依据是架构对应关系而非实测，需上机核对。"
    "已查：config.yaml 全 5768 条（按 block 前缀与概念词双向检索）、Perfmon P13/P14 能力矩阵、"
    "相关 IP 的事件页（P15/P17/P20–P27）。这 6 条是“工具链侧不提供该粒度”，不是“没找到”。",
    "- **P7 的 `SIMD0..3` 与 `HW_ID1.SIMD_ID` 的值不等同**（本仓库确认）⇒ "
    "**不能靠读 `HW_ID1` 反推 pipe**。pipe 判定只能用 `waveid & 1`"
    "（SPI 轮转派发：wave0→SIMD0, wave1→SIMD2, wave2→SIMD1, wave3→SIMD3, …；"
    "P7 显示 SIMD0+SIMD1→TXA0、SIMD2+SIMD3→TXA1）。",
    "- **`SQ_PERF_SEL_BUSY_CYCLES` 随占用漂移的成因未定**（口径问题本身已由 2026-09-30 实测关闭："
    "既非 per-SQ 求和、也非严格 SE 级常量，1/2/4 waves 下为 1 : 1.046 : 1.160）。"
    "**那 16% 从何而来仍未知** —— 可能是 SQ 内部按活跃 SIMD 计的部分项，也可能是取指/仲裁的额外开销。"
    "需要 waves/WG=3 与跨 WGP（nwg 扫描）的点才能分离。",
    "- **`ATOMIC_RETURN` 是否真的已聚合**：按“PMC 只能抓一个 SIMD”推断为已聚合，建议上机复核。",
]
data["metrics"] = metrics
data["passes"] = passes
data["triage"] = collections.OrderedDict([
    ("passes", TRIAGE),
    ("always", "rocprofv3 --kernel-trace（T0：时间、grid、VGPR/SGPR/LDS/scratch —— 不占计数器槽位）"),
    # T1 rules: every metric named in the predicate must be computable from the three
    # triage passes alone. A rule that needs a counter only a T2 pass carries is not a
    # triage rule -- it cannot fire from a triage capture, and pretending otherwise makes
    # the page promise a decision it cannot deliver. Those moved to `followups` below.
    ("rules", [
        {"if": "wave_wait_cnt 占 wave 时间的大头，而算力与带宽都不饱和", "then": "pipeline-stalls"},
        {"if": "wmma_pipe_util 高", "then": "compute-bound（精度构成与指令稀释需 T2 复核，见 followups）"},
        {"if": "gl2_hit 低且 hbm_rd_bytes/kernel_ns 接近可达带宽", "then": "memory-bound"},
        {"if": "wgp_util 明显低于 1 且 active_wgps 远小于可见 WGP 数", "then": "low-occupancy"},
        {"if": "WG 数不是并发容量整数倍且余数很小", "then": "tail-effect"},
        {"if": "kernel_ns 与空 kernel 下限同量级", "then": "launch-bound（不必采 PMC）"},
    ]),
    # T2 follow-ups: these were written as triage rules but name metrics no triage pass
    # collects. Each now states the single pass that must be captured to evaluate it, so
    # the "missing" state is explicit instead of being silently read as "did not fire".
    ("followups", [
        {"suspect": "compute-bound", "collect": "compute-dtype",
         "check": "wmma_flop_mix 是否落在期望精度（A0 上 P16 常数减半）"},
        # T1 已确立 wmma_pipe_util 高；这里只问新组能回答的那一半，不复述前提
        # （复述会要求 compute-mix 也采 XDLPipelineUtil，而它不采）。
        {"suspect": "compute-bound（非矩阵指令稀释）", "collect": "compute-mix",
         "check": "wmma_per_valu 低 ⇒ 非矩阵指令占住了发射"},
        {"suspect": "lds-conflict", "collect": "pipe-issue",
         "check": "issue_stall_lds 高"},
        {"suspect": "tdm-async", "collect": "tdm-async",
         "check": "期望走 TDM/async 但 tdm_dma_wavefronts 与 async_load_bytes 均为 0"},
        {"suspect": "multicast-cluster", "collect": "multicast-stall",
         "check": "multicast_downgrade > 0 或 multicast 字节远低于 unicast"},
        {"suspect": "translation-tlb", "collect": "xlat",
         "check": "utcl0_hit / utcl1_hit 低且 utcl0_thrash > 0"},
        {"suspect": "scalar-ifetch", "collect": "scalar",
         "check": "icache_hit 偏低且 ifetch_lat 高"},
        # 占用率低时需要区分「被什么卡住」：VGPR 满与 LDS/barrier 限制走同一组。
        # 这条此前既不在 rules 也不在任何 follow-up 中 —— register-pressure 从分诊
        # 完全不可达，是新断言暴露的既有缺口。
        {"suspect": "register-pressure", "collect": "occ-limit",
         "check": "ra_vgpr_full 高 ⇒ 是 VGPR 而非 LDS/barrier 卡住了 workgroup 驻留"},
    ]),
    ("rules_note",
     "这些阈值**没有在 MI450 上标定过**：没有“高/低”的具体数值，只能用同一 kernel 的 A/B 相对变化来判断。"
     "先上机跑一遍 triage 三组，用实测分布定出你自己节点上的基线，再把数值写回本文件。"),
    ("followups_note",
     "**T1 分诊只采 14 个计数器**，装不下全部 12 个瓶颈的判据（例如 `wmma_flop_mix` 单独就要 SQ 的 6 个槽位，"
     "而 SQ 预算是 8 且 triage-1 已占 10）。上表这 7 条原本写成分诊规则，但它们引用的指标"
     "**没有任何一个分诊组在采** ⇒ 从分诊捕获里永远不会触发，读起来却像“已排除”。"
     "现在每条明确写出**要补采哪一组**：T1 只负责挑方向，补采一组再判定。"),
])
data["bottlenecks"] = bottlenecks
data["counters"] = COUNTERS

# Vendor description text for every raw counter used, verbatim. Carried in the data file so
# `--check` can verify that a qualifier in the description ("excluding", "regardless",
# "with a request pending", ...) was acknowledged by a caveat rather than silently dropped
# when the metric was given a short name.
_desc: dict[str, str] = {}
for _name in sorted(COUNTERS):
    if "block" not in COUNTERS[_name]:
        continue
    _raw = (CFG.get(_name) or {}).get("description") or ""
    _clean = " ".join(_raw.replace("\\n", " ").replace("\\", " ").split()).strip("'\" ")
    if _clean:
        _desc[_name] = _clean
data["counter_descriptions"] = _desc

# ---------------------------------------------------------------------------
# Case-design classification.
#
# Purpose: the next step is building paired kernels (base vs mitigated) to verify
# that a code change moves the PMC it is supposed to move. Grouping bottlenecks by
# NAME does not say whether such a case is readable. Three things decide that:
#
#   1. Is the denominator sound?  Measured this session:
#        - SQ_PERF_SEL_BUSY_CYCLES = 251.55 x kernel_cycles (one instance per WGP,
#          idle WGPs count too) => a per-SIMD numerator over it is ~ true/256 and
#          drifts with occupancy. Unusable as a "fraction".
#        - SQ_PERF_SEL_WAVE_CYCLES is a genuine wave-cycle denominator (3x verified).
#        - TX_PERF_SEL_VMW_VMW_BUSY is the whole TCP, so LDS ratios over it are
#          diluted by unrelated VMEM traffic.
#   2. Is there a clean kernel-side lever that moves ONLY this mechanism?
#   3. Is there a null control -- something that must NOT move if the lever is
#      specific? Without it a case cannot distinguish "the lever worked" from
#      "everything got slower".
#
# The denominator diagnosis below is COMPUTED, not asserted, so it cannot go stale
# when a metric's formula changes.
# ---------------------------------------------------------------------------
_DILUTED = {"SQ_PERF_SEL_BUSY_CYCLES", "SQG_PERF_SEL_BUSY_CYCLES"}
_TCPWIDE = {"TX_PERF_SEL_VMW_VMW_BUSY"}
_SOUND = {"SQ_PERF_SEL_WAVE_CYCLES", "SQ_PERF_SEL_INSTS_VALU",
          "SQ_PERF_SEL_INSTS_ALL", "GL2C_PERF_SEL_REQ"}
_MEASURED = {"SQ_PERF_SEL_INSTS_VALU", "SQ_PERF_SEL_BUSY_CYCLES",
             "SQ_PERF_SEL_WAVE_CYCLES", "SQ_PERF_SEL_WAVES",
             "SQ_PERF_SEL_INST_CYCLES_VALU"}
_SKIPTOK = {"reduce", "accumulate", "sum", "max", "min", "avg",
            "HIGH_RES", "LOW_RES", "NONE"}


def _raw_of(name: str, seen: set | None = None) -> set:
    seen = seen if seen is not None else set()
    c = COUNTERS.get(name)
    if not c:
        return set()
    if "block" in c:
        return {name}
    out: set = set()
    for tok in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", c.get("expression", "") or ""):
        if tok in _SKIPTOK or tok in seen or tok not in COUNTERS:
            continue
        seen.add(tok)
        out |= _raw_of(tok, seen)
    return out


_met_by_id = {m["id"]: m for m in metrics}


def _denom_kind(mid: str) -> str:
    m = _met_by_id.get(mid)
    if not m:
        return "unknown"
    if m.get("unit") != "ratio":
        return "absolute"
    rr = {r for c in m["counters"] for r in _raw_of(c)}
    if rr & _DILUTED:
        return "diluted"
    if rr & _TCPWIDE:
        return "tcp-wide"
    if rr & _SOUND:
        return "sound"
    return "unverified"


# Hand-authored per bottleneck: the kernel-side lever, the null control, and what
# would have to be fixed before the case is readable. CASE[id] = (lever, null, block)
CASE = {
    "tdm-async": (
        "`__builtin_amdgcn_global_load_lds` / TDM tensor-load 替换普通 global→LDS 两段搬运；"
        "或改 tile 形状使 direct-copy 额度（每 pipe 64 req）不再溢出",
        "`SQ_PERF_SEL_INSTS_VALU` 必须不变 —— 搬运方式改变不应改变算术指令数",
        None),
    "memory-bound": (
        "改 tile 大小 / 访问步长，使 GL2 工作集跨过容量边界；或用 `sc0 sc1 nt` 改变缓存策略",
        "`hbm_wr_bytes` 在只读 kernel 上必须不变；`grid_wgs` 必须不变",
        None),
    "multicast-cluster": (
        "让同一 cluster 内多个 WGP 读同一地址（命中 multicast）vs 错开地址（强制 unicast）",
        "`unicast_rd_bytes + multicast_rd_bytes` 之和必须不变 —— 总读量不变，只改构成",
        None),
    "launch-bound": (
        "固定总工作量，改 workgroup 数（1 / 8 / 64 / 256 / 2048），观察 kernel_ns 的拐点",
        "`SQ_PERF_SEL_INSTS_VALU` 总量必须不变 —— 这是本族 case 的地面真值",
        None),
    "pipeline-stalls": (
        "在依赖链中插入无关指令改变 ILP；或改 `s_waitcnt` 位置（手写 asm）",
        "`SQ_PERF_SEL_INSTS_VALU` 必须不变 —— 只改顺序不改指令数",
        "四个主指标里 `wave_wait_cnt` / `wave_wait_any` / `wave_ready` 的分母是 "
        "`WAVE_CYCLES`（已三次验证）**可直接用**；但第四个 `issue_stall_all` 的分母是 "
        "`BUSY_CYCLES`（=256×墙钟）**被稀释**，不要与前三个并列解读。"),
    "compute-bound": (
        "改 WMMA 数据类型（FP16 / FP8 / FP4）或 M/N/K 形状",
        "`SQ_PERF_SEL_WAVES` 必须不变",
        "主指标 `wmma_pipe_util` / `valu_core_util` 的分母是 `BUSY_CYCLES`（=256×墙钟）⇒ "
        "读数 ≈ 真实占用/256 且随占用漂移。**造 case 前先把分母换成 `WAVE_CYCLES` 或 "
        "`kernel周期 × 活跃WGP数`**，否则 A/B 差值不可解释。"),
    "lds-conflict": (
        "LDS 数组加 padding（`[N][33]` vs `[N][32]`）改变 `bank = ADDR[7:2]` 的分布；"
        "segment 冲突另用 `ADDR[18:16]` 的跨越方式构造",
        "**bank 与 segment 位域不重叠，互为天然阴性对照**：改 padding 应只动 bank 冲突，"
        "segment 冲突必须不变（反之亦然）。另：`lds_addr_conflict`（RAW 冒险）也必须不变 —— "
        "padding 改不了写后读。",
        "三个主指标的分母都是 `VMW_BUSY`（整个 TCP）⇒ 被无关 VMEM 流量稀释。"
        "kernel 里应**只有 LDS 流量**，或改用 `LDS_INPUT_ACTIVE` 作分母。"),
    "low-occupancy": (
        "改 LDS 用量 / VGPR 数（`__launch_bounds__`），卡住每 WGP 能驻留的 workgroup 数",
        "总 `SQ_PERF_SEL_INSTS_VALU` 必须不变 —— 占用变化不改变总工作量",
        "`wgp_util` 分母稀释；`active_wgps` / `wave_occupancy` / `res_no_alloc` 三个分母"
        "**全部未验证**。先用已知占用的 kernel 标定 `active_wgps`（它应等于 min(nwg, 256)）。"),
    "tail-effect": (
        "把 grid 设成 256 的非整数倍（如 257 / 300），与整数倍（256 / 512）对比",
        "`SQ_PERF_SEL_INSTS_VALU` 按 workgroup 数线性 —— 这是地面真值，必须成立",
        "`wgp_util` 分母稀释；`active_wgps` 未验证。但 `grid_wgs` + `kernel_ns` 两个绝对量"
        "已足以观察尾部效应，**可先只用这两个**。"),
    "register-pressure": (
        "改 `__launch_bounds__` 或人为增加活跃变量，逼近 VGPR 上限触发 spill",
        "`grid_wgs` 必须不变；spill 会使 `INSTS_VALU` 上升（scratch 访问），**这不是阴性对照"
        "而是预期的次级效应**",
        "三个主指标分母**全部未验证**。且 spill 走 scratch，应同时看 `mem-scratch` 族。"
        "**本族在分母标定前不具备可读性。**"),
    "scalar-ifetch": (
        "改 kernel 代码体积（展开次数）使指令工作集跨过 I$ 容量；或改分支密度",
        "`SQ_PERF_SEL_WAVES` 必须不变",
        "`icache_hit` 的分母是 `post-bank-serialization` 的请求数且带 `per-Bank`，"
        "**聚合方式未验证**；`ifetch_lat` 分母未验证。"),
    "translation-tlb": (
        "改访问的页跨度（4K / 2M），或用大页分配，使 UTCL0/UTCL1 工作集变化",
        "总访问字节数必须不变 —— 只改地址分布不改数据量",
        "`utcl0_hit` / `utcl1_hit` 分母未验证；`utcl0_thrash` 分母是 TCP 全域。"),
}

_TIER_RULE = (
    "T1 = 主指标里有绝对量或可靠分母，且杠杆与阴性对照都明确 ⇒ 现在就能造 case；"
    "T2 = 杠杆明确但分母需先替换/标定；"
    "T3 = 分母全未验证，需先做标定实验。")

case_design = []
for _b in bottlenecks:
    _prim = _b.get("primary_metrics", [])
    _kinds = {p: _denom_kind(p) for p in _prim}
    _lever, _null, _block = CASE.get(_b["id"], (None, None, None))
    # A metric only counts toward readability if it is BOTH sound and specific to this
    # bottleneck. `grid_wgs` / `kernel_ns` are absolute but shared by many bottlenecks --
    # they confirm the launch happened, they do not confirm the mechanism moved.
    _shared = {"grid_wgs", "kernel_ns", "active_wgps", "wave_occupancy"}
    _good = sum(1 for p, k in _kinds.items()
                if k in ("absolute", "sound") and p not in _shared)
    # A diluted/TCP-wide primary does not by itself block a case when enough sound and
    # specific primaries exist -- it only has to be called out so it is not read alongside
    # them. What blocks a case is having no usable primary at all.
    _unusable = [p for p, k in _kinds.items() if k in ("diluted", "tcp-wide")]
    if _good >= 2:
        _tier = "T1"          # buildable now
    elif _good >= 1:
        _tier = "T2"          # lever is clear, denominator needs swapping first
    else:
        _tier = "T3"          # nothing specific and sound -- calibrate before building
    case_design.append({
        "bottleneck": _b["id"],
        "title": _b["title"],
        "tier": _tier,
        "denominators": _kinds,
        "measured_counters": sorted(
            {r for p in _prim for c in _met_by_id.get(p, {}).get("counters", [])
             for r in _raw_of(c)} & _MEASURED),
        "lever": _lever,
        "null_control": _null,
        "blocker": _block,
    })
data["case_design"] = {"tier_rule": _TIER_RULE, "groups": case_design}

OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print(f"wrote {OUT}")
print(f"  metrics={len(metrics)} passes={len(passes)} bottlenecks={len(bottlenecks)} counters={len(COUNTERS)}")
derived = sum(1 for v in COUNTERS.values() if "expression" in v)
print(f"  counters: {derived} derived + {len(COUNTERS)-derived} raw — all resolved from {CFG_REL}")
