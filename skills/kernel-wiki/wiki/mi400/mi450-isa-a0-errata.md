---
{
  "id": "mi450-isa-a0-errata",
  "title": "MI450 A0 ISA 勘误与写码约束：A0 vs B0 差异、13 条硬件 BUG、gfx1250-strict 编译目标",
  "type": "instruction",
  "arch": "mi400",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "mi450",
    "mi400",
    "gfx1250",
    "gfx1250-strict",
    "isa",
    "errata",
    "hardware-bug",
    "a0",
    "b0",
    "stepping",
    "clause",
    "s_clause",
    "wmma",
    "vop3px2",
    "ld_scale",
    "hazard",
    "waitcnt",
    "写码约束",
    "步进差异"
  ],
  "ip_blocks": [
    "SQ",
    "SP",
    "TCP"
  ],
  "sources": [
    "spg-mi400"
  ],
  "related": [
    "mi400-instruction-throughput",
    "mi400-valu-coexec",
    "mi400-wmma-hazards",
    "mi400-corrections-ledger",
    "mi400-lds-gl0",
    "mi400-scalar-pipeline",
    "mi400-tdm-programming",
    "mi450-bottleneck-triage",
    "mi450-bottleneck-compute-bound",
    "mi450-pmc-reference"
  ]
}
---

# MI450 A0 ISA 勘误与写码约束：A0 vs B0 差异、13 条硬件 BUG、gfx1250-strict 编译目标

> **证据状态**：本页 §1–§3 全部 **source-reported**，逐条取自 MI400 Shader Programming Guide
> （SHA-256 `fcfcdb92…b2d1c0fc`，10-Jul-2026，build `main:1d601ac1`）的 §1.1.2「MI450 A0 vs. B0」、
> Table 4、§1.1.4「Notable known bugs」与扉页（physical 2）声明。§4 的编译目标特征差异取自
> **LLVM 公开源码** commit `58b1026`（`llvm/lib/Target/AMDGPU/AMDGPU.td`、`GCNProcessors.td`、
> `clang/tools/offload-arch/AMDGPUArchByKFD.cpp`），是机器可读事实。
> §5 的「对 PMC 表的影响」是**分析结论（inferred）**，未在 A0 上验证。

**SPG 本身就是 B0 文档**：扉页写明 *"This document describes MI450-B0"*，且
*"MI450-A0 does not have a separate Shader Programming Guide"*。因此**除本页列出的差异外，
A0 与 B0 共用同一份 SPG**——这与"A0 无资料"不同，是"A0 = B0 减去下列差异"。

---

## 0. 给实现者：写码前读这一节，交付前跑检查器

> 本节是 [contracts.md §2.1](../../../../agent/roles/contracts.md) 要求 Implementation 角色在
> "写代码与 ISA 检查前"必须读到的内容。其余章节是证据与推导，本节是可执行的约束。

### 0.1 写 kernel 时必须遵守（A0）

| 规则 | 什么时候适用 | 违反的后果 |
|---|---|---|
| **含 scaled `WMMA_F8F6F4` 的 clause 必须 ≥3 条指令**，且**不得以 `ld_scale+wmma` 结尾**；clause 起始与运行中 `EXEC` 不得为 0 | 用了 `V_WMMA_SCALE*_F32_16X16X128_F8F6F4` 且被放进 `S_CLAUSE` | **数据损坏**（不需 chip-reset） |
| **`VOP3PX2` 第二个 dword 的 SRC2 字段 bits[58:50] 必须为 `0x100`（VGPR0）** | 任何 VOP3PX2 编码指令 | 设为 0 或 0..127 → SQ 误判为读 SGPR，**静默增加停顿周期** |
| **`s_sleep` 的 sleep-forever 前必须 `s_wait_xcnt 0`** | 用了 sleep-forever（SIMM16[15]） | 可能**永不唤醒**（MWAIT==0）。**A0 与 B0 都有** |
| **读 `scratch_base_lo/hi` 前先 `S_WAIT_ALU 0`** | 读 flat scratch base | 写 EXEC/S102/S103 可能被错误转发进来。**B0 也未修** |
| **`DS_*_ADDTID` 只能寻址 64 KiB** | LDS 分配 > 64 KiB 且用了 ADDTID 变体 | 够不着高位地址。B0 已扩到 20 bit |
| **`S_BUFFER_LOAD` 的 `num_records` 按字节算，但硬件乘了 stride** | 用 `S_BUFFER_LOAD` | 取错数据。**A0/B0/MI430 都有** |

编译目标：**A0 应当用 `--offload-arch=gfx1250-strict`**，B0 用 `--offload-arch=gfx1250`。
详见 §4；stepping 判定方法见 §4.1（**不要只看 `rocminfo` 的后缀**）。

> ⚠ **实测（2026-09-30，ctheliosr-rck-g02-g21-10，A0）：该目标在当前工具链上不存在。**
>
> ```
> $ hipcc --offload-arch=gfx1250-strict ...
> clang++: error: unsupported HIP gpu architecture: gfx1250-strict
> ```
>
> ROCm `20260810` / `AMD clang 23.0.0git (0240d70)` 的 `--print-supported-cpus` 只列
> **`gfx1250` / `gfx1251` / `gfx12-5-generic`**，`offload-arch` 也只报 `gfx1250`。
> LLVM 上游源码里确有 `FeatureGFX1250_STRICT`（`SubArchSpelling = "12.50s"`），
> 但**该发行版未暴露它** —— 「源码里有」不等于「这台机器上有」。
>
> **当前做法**：用 `--offload-arch=gfx1250` 构建，工具链更新后切回 `-strict`。
> **这使 §0.2 的反汇编门禁更重要，而不是更次要** —— 编译器很可能没有施加 A0 的规避，
> 唯一的防线是编译产物本身。实测即印证：串行 FMA 链被编译器
> **代数折叠成闭式**（4096 次迭代 → 1 条 `v_fma_f32`），
> 若不看反汇编就采集，拿到的会是一个完全错误的"地面真值"。

### 0.2 交付前对照反汇编检查

wiki 页是 advisory，**它无法阻止**违反规则的代码被编译出来。下面这步才是 enforcement：

```bash
cd skills/kernel-wiki

# 1) 出反汇编（必须带编码，检查器要读 VOP3PX2 的 bits[58:50]）
llvm-objdump -d --mcpu=gfx1250-strict <code-object> > kernel.dis

# 2) 扫描
python scripts/check_gfx1250_errata.py kernel.dis --stepping a0 --lds-bytes <每 WG 的 LDS 字节>

# 机器可读（接 CI / 移交闸门）
python scripts/check_gfx1250_errata.py kernel.dis --stepping a0 --json
```

退出码：`0` 无 FAIL；`1` 有 FAIL；`2` 用法/输入错误。
按 [contracts.md 的移交闸门](../../../../agent/roles/contracts.md)，**这一步应与"编译通过 / GPU 运行通过 /
公开 golden 初步 debug（golden 确立后）/ ASM 效果审查"并列**，其输出写进 `records/experiments/<id>/implementation.md`。正确性不在移交闸门里判定，由 Evidence Owner 的 gate 负责。

### 0.3 检查器**不能**替你保证的

| 规则 | 为什么静态查不了 |
|---|---|
| clause 内 `EXEC != 0` | **运行时属性**。检查器只会在发现含 scaled WMMA 的 clause 时给 INFO 提醒，要靠构造保证（例如 clause 前没有未完成的 `V_CMPX`） |
| `S_BUFFER_LOAD` 的 `num_records` 语义 | 值来自运行时的 buffer descriptor，不在指令流里 |
| `ScaleOffset` 未作用于 block load/store | 表现为地址算错，反汇编上看不出来 |
| cluster barrier 乱序、TDM `workgroup_mask` 误用 | 都是运行时/描述符层面的行为 |

**检查器报告干净 ≠ 没有 errata 风险。** 它覆盖的是能从指令流判定的那一部分。

---

## 1. A0 vs B0 差异总表

扉页（physical 2）给出的 5 条概述：

| # | A0 相对 B0 | 来源 |
|---|---|---|
| 1 | A0 **有** `WMMA..IU4` 系列 op，但**不应使用**——B0 中已移除 | 扉页 |
| 2 | A0 的 **WMMA FP8 / FP4 性能只有 B0 的一半**（B0 是 2x rate） | 扉页 |
| 3 | A0 **没有** `WMMA…_F4` op | 扉页 |
| 4 | A0 **没有** block16 convert ops | 扉页 |
| 5 | A0 **没有**降低 ALU 速率的 FUSE（*"B0 might not either - pending FCR"*） | 扉页 |

§1.1.2（printed 7–8）从 B0 视角复述并补充：

- **WMMA F8 与 F4 性能翻倍**
  - 代价：*"reduces the precision slightly for F8 wmma ops (reduce intermediate accumulator
    mantissa from **17 to 13 bits**)"* ← **这是数值行为差异，不只是速度差异**
- 新增 `WMMA…_F4` opcode
- `V_CVT_PK_FP8_F32` / `V_CVT_SR_FP8_F32` / `V_CVT_F32_FP8` 用 CLAMP 位支持转换到 **E5M3**
- *"Hopefully fixes criticial bugs in stochastic performance sampling"*（原文拼写）
- **`VOP3P` opcode 字段从 7 bit 扩到 8 bit**
- > ⚠ *"**The performance documented in the performance chapter of this spec is for B0**"*
  > —— **第 5 章（性能）整章的数据都是 B0 的**，包括 FP64 repeat rate、co-execution 网格、
  > 指令延迟表。在 A0 上这些数字全部未经验证。

### Table 4 — Changes from MI450-A0 to MI450-B0（逐行照录）

| 动作 | 指令 |
|---|---|
| REMOVE | `V_WMMA_I32_16X16X128_IU4` |
| REMOVE | `V_SWMMAC_I32_16X16X256_IU4` |
| faster | `V_WMMA_F16_16X16X64_{BF8_BF8, BF8_FP8, FP8_BF8, FP8_FP8}` |
| faster | `V_WMMA_F32_16X16X64_{BF8_BF8, BF8_FP8, FP8_BF8, FP8_FP8}` |
| new | `V_WMMA_F16_16X16X128_{BF8_BF8, BF8_FP8, FP8_BF8, FP8_FP8}` |
| new | `V_WMMA_F32_16X16X128_{BF8_BF8, BF8_FP8, FP8_BF8, FP8_FP8}` |
| faster | `V_WMMA_SCALE_F32_16X16X128_F8F6F4`<br>`V_WMMA_SCALE16_F32_16X16X128_F8F6F4` |
| new | `V_WMMA_F32_32x16x128_F4` (has scales)<br>`V_WMMA_SCALE16_F32_32x16x128_F4` |

**在 A0 上：`new` 行的指令不存在；`faster` 行的指令存在但半速；`REMOVE` 行的指令存在但不应使用。**

---

## 2. A0 已知硬件 BUG（§1.1.4，printed 10–11）

原文小节标题是 `MI450-A0:`，其下共 13 条。逐条照录，保留 ticket ID。

本节用**两个彼此独立的轴**来组织这 13 条，因为它们回答的是不同问题：

- **§2.1 分级（Tier A–D）** — *这条会不会毁掉我这次上机的测量？* 用于排采集顺序。
- **§2.2 B0 状态** — *换到 B0 还有没有？* 用于判断能否跨 stepping 比较。

> **⚠ 对小节标题的精度更正。** 原文只把整节挂在 `MI450-A0:` 下，**并未逐条声明 B0 是否也有**。
> 13 条里只有 7 条在正文里写明了 B0 状态，其余 6 条 **B0 状态未述**。本页早前版本把 #1/#2
> 归入"A0 专属"，那**超出了原文**：它们是"A0 确认有，B0 未述"，不是"B0 确认没有"。
> 已按 §2.2 更正。**不要把"未述"读成"已修"。**

### 2.1 按对采集的影响分级

| Tier | 含义 | 条目 |
|---|---|---|
| **A** | **让测量本身说谎**——不报错、不崩，只给出可信但错误的数字 | **2, 13** |
| **B** | 计时之前就让结果无效——正确性门禁 | **1, 4, 5, 6, 10, 12** |
| **C** | 挂机风险，一次毁掉整个 session | **7, 9, 11** |
| **D** | 与 PMC 采集基本无关 | **3, 8** |

**Tier A — 优先级最高**

| # | BUG | 对采集的具体后果 | Ticket |
|---|---|---|---|
| **2** | **`SQ_PERF_SEL_INST_CYCLES_VALU_SIDE` 对 `VOPD`/`VOPD3` op 不计数**，只算作 core-macc | `valu_side_util` 偏低、`valu_core_util` 偏高；VOPD 越多偏得越狠。**A0 上 core/side 拆分作废**。见 §5.1 | — |
| **13** | `VOP3PX2` 编码错误使用了前 2 个 dword 中未用的位（在 vop3p 中本是 SRC2）。用户应设为 "VGPR0" 的编码；**若设为 0..127，SQ 会以为在读 SGPR 并增加额外周期**<br>**§4.6（printed 159–160）给出精确字段**：*"the unused bits in the second of 4 dwords … (in normal VOP3P's this is **SRC2: bits[58:50]**) must be set to **0x100 (VGPR0)**. Setting this field to zero will result in additional stall cycles."* | **不是测量误差，是真的变慢**。PMC 如实反映，但慢的原因不在 kernel 逻辑里——极易被误读成"某优化变慢了"。**可机器检查**：`scripts/check_gfx1250_errata.py` | DEGFXMI400-12891 |

> **⚠ #13 的适用范围比 §1.1.4 的标题更广。** §1.1.4 把它列在 `MI450-A0:` 下，但 §4.6 的同一条
> BUG 写的是 **"BUG (MI450, MI430)"**——**没有 stepping 限定，且包含 MI430**。两处对照后，
> #13 应按 **A0 与 B0 都适用**处理，而不是 A0 专属。§2.2 已据此归类。

**Tier B — 正确性门禁**

| # | BUG | 为何与本次测试相关 | Ticket |
|---|---|---|---|
| **1** | **`VOP3X2`（带 scale factor 的 `WMMA_F8F6F4`）与 Clause 交互**<br>• clause 必须**至少 3 条指令**长（`ld_scale + wmma` 算 1 条）<br>• clause **不得以** `ld_scale+wmma_f8f6f4` **结尾**<br>• clause 开始时**不得 `EXEC==0`**，运行中也不得变为 0（例如前面有尚未完成的 `V_CMPX`）。软件可能需用 expert mode 或一条触发 "wait for exec update" 的指令保证 | *"may result in **data corruption**, but should not require a chip-reset"*。**正好砸在低精度 GEMM / compute-bound 要测的路径上** | DEMI400-6683 / DEGFXMI400-11423 |
| **5** | `DS_LOAD_ADDTID`/`DS_STORE_ADDTID` 只用 M0 的 16 bit 作地址 | 16 bit = **64 KB 可寻址，而 gfx1250 每 WGP LDS 最大 320 KB** ⇒ LDS 重的 kernel 在 A0 上够不着高位 | — |
| **4** | `ScaleOffset` 未作用于 block load/store（本应作用） | 地址算错但**不报错** | DEGFX13-11961 / DEGFXARCD-17 |
| **12** | `S_BUFFER_LOAD` 误解 `num_records`——本应是**字节**，硬件却乘了 stride | 越界/取错数据 | DEGFXMI400-128860 |
| **10** | `Buffer_load_b64` 越界检测不完全正确 | 同上 | DEGFXMI400-12138 |
| **6** | 写 `EXEC`/`S102`/`S103` 可能被错误转发进 `scratch_base_lo/hi`；**workaround：读 `scratch_base_lo/hi` 前先 `S_WAIT_ALU 0`** | workaround 本身带来极小计时开销，但 A0/B0 一致，不构成 stepping 混淆 | DEGFXMI400-11878 |

**Tier C — 挂机风险**

| # | BUG | 备注 | Ticket |
|---|---|---|---|
| **11** | `s_monitor_sleep` 的 "sleep forever" 在 `MWAIT==0` 时**可能不唤醒**；须先 `s_wait_xcnt 0` | LLVM 的 `gfx1250` 与 `gfx1250-strict` **两个 target 都带** `FeatureNoSleepForever` | DEGFXMI400-12268 |
| **7** | `s_signal_barrier_isfirst` + `user_cluster_barrier` 不可用：SCC 可能任意时刻返回且无法追踪；**会破坏调试器**（单个 wave 进 trap 而非整个 cluster） | 做 multicast / cluster 优化时会碰到 | — |
| **9** | cluster barrier：user 与 trap 可能乱序返回，`user-cluster-barrier-done` 可能返回很晚 | 影响 CWSR / save-context | — |

**Tier D — 与 PMC 采集基本无关**

| # | BUG | Ticket |
|---|---|---|
| 3 | `FLAT_SCRATCH_BASE` 不能作为 64-bit VALU op 的源，只能 32-bit（编译器层面处理） | DEGFXMI400-11758 |
| 8 | `S_GET_BARRIER_STATE` 读 workgroup barrier 时不返回 `Named_barrier_count`（只有读 named barrier 时才返回） | — |

### 2.2 B0 状态：三分，不是二分

**判据是原文有没有写，不是推测。**

| B0 状态 | 条目 | 原文依据 |
|---|---|---|
| **明确 B0 已修** | **5** | **`<Fixed in MI450-B0>`**（M0 扩到 20 bit） |
| **明确 B0 未修 / A0&B0 共有** | **6**<br>**11**<br>**12**<br>**13**<br>*(3)*<br>*(9)* | **`<Not fixed in MI450-B0.>`**<br>条目自带前缀 **`A0 & B0`**<br>条目自带前缀 **`-A0 和 -B0`**<br>**§4.6 写作 "BUG (MI450, MI430)"**——无 stepping 限定（§1.1.4 处未述，以 §4.6 为准）<br>*"**Might** be fixed in MI450-B0"* ⇒ **未定**<br>*"software workaround that **may be needed** in MI450-B0 as well"* ⇒ **未定** |
| **B0 状态未述** | **1, 2, 4, 8, 10** | 原文只列在 `MI450-A0:` 标题下，**未提 B0** |

条目 7 单独说明：原文称 *"Should trigger illegal instruction exception in MI450 B0"* ——
B0 的行为是**把误用变成异常**，而不是让该用法可用；真正的修复在 Arcadia（用 KMcnt 追踪）。

> **对上机的直接后果**：Tier A 两条里，**#13 经 §4.6 确认 A0/B0 都适用**（所以检查器对两个
> stepping 都跑这条）；**#2 仍是"B0 状态未述"**——既不能假设"换到 B0 就好了"，也不能假设
> "B0 也有"。要么实测，要么按未知处理。

其它章节中的同一 BUG 交叉引用：

- §4.3（printed 67）`S_SLEEP`：*"BUG: sleep-forever cannot not be used without `s_wait_xcnt`
  as the wave might never wake up (MWAIT=0) due to a bug in MI450 (**A0 & B0**)"*（原文语法照录）
- §4.5（printed 109）`S_BUFFER_LOAD`：*"BUG: **MI450-A0, -B0 and MI430**: … `num_records` is
  actually in bytes, not units of stride"* — DEGFXMI400-12886（注：与 §1.1.4 第 12 条的
  ticket 号 `128860` 不一致，**原文如此，不做合并**）

---

## 3. 与 A0 无关但常被混淆的两条

- §4.10 的 **TDM `workgroup_mask ≠ 0` 在非 cluster 场景会挂或损坏数据**：*"MI450/MI430 did not
  implement the logic…"* —— 这是 **A0 与 B0 都有**，且两者都未修（*"Arcadia may fix this GL1…TBD"*）。
- §3.3.4 的 **LDS 分配粒度 2048 字节**：SPG 正文所述，与 Perfmon P10 的 1 KB 冲突（见
  [corrections-ledger](mi400-corrections-ledger.md)）。该冲突是**文档版本冲突，不是 stepping 差异**。

---

## 4. 编译目标：`gfx1250-strict`（A0）vs `gfx1250`（B0）

### 4.1 rocminfo / offload-arch 如何得出 target

来自 LLVM `clang/tools/offload-arch/AMDGPUArchByKFD.cpp`（commit `58b1026`）：

1. 遍历 `/sys/devices/virtual/kfd/kfd/topology/nodes/<n>/properties`
2. 读 `gfx_target_version`（gfx1250 = **120500**）与 `capability`
3. **ASIC revision = `capability` 的 bit 25:22**，即 `(Capability >> 22) & 0xf`
4. **`ASICRevision == 0` 即 A0**
5. 后缀规则（原文注释）：

> *"A temporary patch in ROCr has ISA defaulting to gfx1250 on A0 and enabling the `-strict`
> suffix with `HSA_DISABLE_GFX12_STRICT=0`"*
> *"For A0, print `gfx1250-strict` to match rocminfo"*

```cpp
static StringRef getRevisionSuffix(long GFXVersion, long ASICRevision) {
  return (GFXVersion == GFX1250_VERSION && ASICRevision == 0 &&
          isStrictEnabled()) ? "-strict" : "";
}
// isStrictEnabled() == (getenv("HSA_DISABLE_GFX12_STRICT") == "0")
```

> ⚠ **关键陷阱**：`-strict` 后缀**默认不出现**。只有当环境变量
> **`HSA_DISABLE_GFX12_STRICT=0`**（注意：值是 **"0"**，变量名含 DISABLE，语义是双重否定）
> 时才会输出 `gfx1250-strict`。**这意味着在 A0 上 `rocminfo` 默认可能报 `gfx1250`**，
> 而按 B0 目标编译的 binary 在 A0 上行为未定义。采集前必须显式确认 ASIC revision。

在 A0 机器上确认 stepping 的直接方法（不依赖 rocminfo 的后缀）：

```sh
for n in /sys/devices/virtual/kfd/kfd/topology/nodes/*/properties; do
  gfx=$(awk '/^gfx_target_version/{print $2}' "$n")
  cap=$(awk '/^capability /{print $2}' "$n")
  [ "$gfx" = "0" ] && continue
  echo "$n gfx=$gfx asic_rev=$(( (cap >> 22) & 0xf ))"
done
# asic_rev = 0  -> A0 ; gfx=120500 -> gfx1250
```

### 4.2 `gfx1250-strict` 是独立的 processor model

`llvm/lib/Target/AMDGPU/GCNProcessors.td`：

```tablegen
def GFX1250_STRICT : AMDGPUProcessorModel<"gfx1250-strict", GFX1250SpeedModel,
  FeatureISAVersion12_50_STRICT.Features, [12, 5, 0]> {
  let SubArchSpelling = "12.50s";
}
def GFX1250 : AMDGPUProcessorModel<"gfx1250", GFX1250SpeedModel,
  FeatureISAVersion12_50.Features, [12, 5, 0]>;
```

两者 **ISA version 同为 `[12,5,0]`**，仅 feature set 不同；`gfx1250-strict` 的 subarch 拼写为 `12.50s`。

### 4.3 Feature 差集（`AMDGPU.td`，机器可读）

对 `FeatureISAVersion12_50_STRICT`（A0）与 `FeatureISAVersion12_50`（B0）取差集：

| 方向 | Feature | 字符串 | 描述（照录） |
|---|---|---|---|
| **仅 A0** | `FeatureGFX1250_STRICT` | `gfx1250-strict` | *"gfx1250 strict mode"* |
| **仅 A0** | `FeatureNeedsAligned2addrDS` | `needs-aligned-2addr-lds` | *"Needs 2addr LDS instructions to be aligned to payload size"* |
| **仅 B0** | `FeatureWMMAF4Insts` | `wmma-f4-insts` | *"Has WMMA_*_F4 instructions"* |
| **仅 B0** | `FeatureBlock16ConversionScaleInsts` | `block16-cvt-scale-insts` | *"Has block16 conversion scale instructions"* |

这与 SPG 扉页第 3、4 条（A0 无 `WMMA…_F4`、无 block16 convert）**完全对应**，互为独立印证。

`FeatureNeedsAligned2addrDS`（**双地址 LDS 指令需按 payload 大小对齐**）是 SPG §1.1.4 未列出、
但 LLVM 为 A0 额外施加的约束。注意这里的证据强度与 §2.2 不同：**LLVM 的 feature 差集是显式的
二元事实**——该 feature 只出现在 `gfx1250-strict` 的集合里，所以就编译器建模而言 B0 确实没有这条
约束。这比 SPG 的"未述"要强，但仍只是**编译器对硬件的建模**，不等于 AMD 对 B0 硅片行为的声明。

### 4.4 A0 与 B0 共有的 gfx1250 hazard/workaround feature

以下在两个 target 中**都**存在，说明是 gfx1250 共性而非 A0 专属——不要误当作 A0 差异：

`FeatureVOPD3F64OPYSrcHazard` · `FeatureTransCoexecutionHazard` ·
`FeatureWMMACoexecutionHazards` · `FeatureVOP3PX2IncrementsVaVdstTwice`
（*"VOP3PX2 encoded instructions increment the VaVdst counter twice"*）·
`FeatureRequiresInitialUnclausedVmem`（*"Hardware entrypoints require first VMEM instruction to be unclaused"*）·
`FeatureNeedsTDMDrain`（*"Needs to keep tensor count low"*）·
`FeatureNoSleepForever`（*"s_monitor_sleep should not use sleep_forever"* ← 对应 §1.1.4 第 11 条）·
`FeatureSlowMaxMinMulI64Insts` · `FeatureSetregVGPRMSBFixup` · `FeatureGFX1250VALUBlockingCycles`

---

## 5. 对本仓库 MI450 PMC 表的影响（**inferred，未验证**）

### 5.1 必须修正的计数器语义

**§1.1.4 第 2 条是 PMC BUG**：A0 上 `SQ_PERF_SEL_INST_CYCLES_VALU_SIDE` **对 `VOPD`/`VOPD3`
不计数，而是记到 core-macc**。因此在 A0 上：

| 指标 | A0 上的后果 |
|---|---|
| `valu_side_util`（`SMACCPipelineUtil`） | **偏低**——VOPD/VOPD3 的副管线工作没被计入 |
| `valu_core_util`（`CMACCPipelineUtil`） | **偏高**——多计了本属副管线的 VOPD/VOPD3 |

⇒ 在 A0 上，**core/side 的管线占用拆分不可信**；两者之和可能仍有意义，但比例无意义。
用 VOPD 比例高的 kernel 做 A/B 时尤其危险。

### 5.2 需要重新解读的指标

| 指标 | A0 注意事项 |
|---|---|
| `wmma_flop_mix` 中的 `SQ_PERF_SEL_VALU_WMMA_FLOP_FP4` | A0 **没有** `WMMA…_F4` op ⇒ 该计数器预期恒为 0。**读到 0 不代表"精度没落地"**，而是硬件就没有这条指令 |
| `wmma_pipe_util`（`XDLPipelineUtil`） | A0 的 F8/F4 WMMA 是**半速** ⇒ 同样的 FLOP 需要约 2 倍周期，占用率天然更高。**不可与 B0 的数值直接比较** |
| `fp64_pipe_util` 及一切引用 §5 的速率 | §5 整章是 B0 数据（FP64 repeat rate 32/37、co-exec 网格、指令延迟表）。**A0 上全部未验证** |
| `lds_*` 系列 | A0 额外要求双地址 LDS 指令按 payload 对齐（`needs-aligned-2addr-lds`）。编译器若按 B0 目标生成，可能产生 A0 上不合法的访问 |
| 任何 stochastic / PC sampling 结果 | B0 *"hopefully fixes criticial bugs in stochastic performance sampling"* ⇒ **A0 的随机采样本身可能有 BUG**，T3 层手段在 A0 上需额外存疑 |

### 5.3 采集门禁追加项

`VALIDATION_RUNBOOK.md` 的 `M0-env` 必须额外记录：

- [ ] **ASIC revision**（按 §4.1 的 sysfs 方法读，不要只信 rocminfo 的后缀）
- [ ] **编译目标**：A0 用 `--offload-arch=gfx1250-strict`，B0 用 `--offload-arch=gfx1250`
- [ ] `HSA_DISABLE_GFX12_STRICT` 的取值（影响 rocminfo 输出的后缀，**不影响硬件**）
- [ ] 确认 binary 的 code object target 与硬件 stepping 一致

> **A0 与 B0 的 PMC 数据不可跨 stepping 比较**：指令集不同（F4/block16 有无）、
> WMMA 速率不同（F8/F4 半速 vs 2x）、且至少一个计数器（`INST_CYCLES_VALU_SIDE`）
> 在 A0 上语义不同。跨 stepping 的 A/B 是无效对照。

### 5.4 按 Tier 排的上机顺序

| 顺序 | 做什么 | 对应 Tier |
|---|---|---|
| 1 | 确认 stepping + 用对 `--offload-arch`（§4.1） | 前置 |
| 2 | 检查 kernel 是否命中 **#1** 的 clause 约束（用了带 scale 的 `WMMA_F8F6F4` 就必查）；检查 **#13** 的 `VOP3PX2` 未用位是否设成了 "VGPR0" 编码 | **B、A** |
| 3 | 跑 G0 管线门禁（VMP / config.yaml / CSV 有行） | 前置 |
| 4 | 采 triage 三组；**A0 上直接跳过 core/side 拆分的解读**（#2） | **A** |
| 5 | 若 kernel 用 LDS > 64 KB 且走 `DS_*_ADDTID`，先确认 **#5** 的影响 | **B** |
| 6 | 若要做 cluster / multicast 实验，留意 **#7、#9**；长跑前确认没用 sleep-forever（**#11**） | **C** |

**#13 的检查方式**：它不是源码层面能直接看出来的，需要看反汇编/编码。若 A/B 中"变慢"的一方
恰好引入了 `VOP3PX2` 编码指令，先排除这条再谈机制。

---

## 6. 源文自述的局限

- 扉页：*"This is a work in progress - feel free to suggest improvements or point out errors"*
- §1.1.4 第 5 条 *"MI450-B0 **will hopefully** expand this to 20 bits"*、
  第 1.1.2 *"**Hopefully** fixes criticial bugs"* —— 这些是**预期而非确认**，
  B0 的实际行为仍需实测。
- 扉页第 5 条 A0 无 ALU 降速 FUSE，括注 *"B0 might not either - **pending FCR**"* ——
  **B0 侧未定**，不要当作 B0 确定有该 FUSE。
