---
{
  "id": "mi350-isa-waitcnt-hazards",
  "title": "MI350 / CDNA4 ISA：waitcnt、barrier 与软件依赖间隔",
  "type": "instruction",
  "arch": "mi350",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "mi350",
    "cdna4",
    "waitcnt",
    "barrier",
    "hazard",
    "raw",
    "war",
    "waw",
    "mfma",
    "synchronization"
  ],
  "ip_blocks": [
    "SALU",
    "VALU",
    "VMEM",
    "LDS",
    "Matrix Core"
  ],
  "sources": [
    "cdna4-isa"
  ],
  "related": [
    "cdna4-isa",
    "mi300-index",
    "mi350-isa-memory-ordering",
    "mi350-isa-lds-permutation",
    "mi350-isa-mfma-layouts"
  ]
}
---

# CDNA4：waitcnt、barrier 与hazard

依据[CDNA4 ISA](cdna4-isa-source.md) §4.3–4.5、7.6、8.3、10.2和SOPP条目。p均为物理PDF页。以下是source-reported软件正确性要求，不是硬件实测latency。

## 三个问题应分开问

1. **长延迟操作是否完成？** 由相应计数器及S_WAITCNT处理。
2. **同group其它wave是否到达同步点？** 由S_BARRIER处理。
3. **硬件未检测的寄存器/控制旁路间隔是否满足？** 由NOP或独立指令处理，不能用一张memory counter表替代。

这是基于来源规则的inferred阅读框架，不声称waitcnt能解决所有ALU hazard。

## Counter完成域

| Counter | 来源定义 | 限制 |
|---|---|---|
| VM_CNT（6bit） | 每VMEM read/write发射递增；read回写VGPR、write写L2后下降 | p16、27；不是host可见性证明 |
| LGKM_CNT（4bit） | LDS、SMEM、message；FLAT也递增；LDS read回VGPR/write入LDS后完成 | p17、27–28 |
| EXP_CNT（3bit） | §3/4标为unused | p16、28；不能因S_WAITCNT编码仍有位就推导MI350存在export路径 |

S_WAITCNT等待count **≤ 指定阈值**，不是等待恰好等于。可在长延迟请求之后做无关工作，直到真正消费结果前再等待（p27）。一般同类顺序规则有重要例外：SMEM及不同aperture的FLAT可能乱序。

SMEM：单DWORD fetch计1，≥2 DWORD计2，完成时按相等量下降（§8.3 p81）；因为乱序，来源要求使用零等待目标。§4.4 p28“每Dword下降”文字与p81按instruction计数描述不完全一致，不能自行用load宽度构造非零阈值依赖。

FLAT：同时占VM_CNT与LGKM_CNT；一条命中LDS、一条命中texture cache时可后发先回，两个计数都需完成，p100指出只应使用零目标。GLOBAL/SCRATCH普通路径只涉及VM_CNT，专用LDS搬运语义仍应查具体指令（p101–102）。

## S_BARRIER不会自动清空memory counter

![S_BARRIER与S_WAITCNT条目，物理p153](../../references/mi300-sources/cdna4-isa/pages/page-153.png)

S_BARRIER条目明确：没有自动等counter归零；若用于保护未完成memory operation，应在barrier前用正确S_WAITCNT。它等整个group（包括尚未创建的wave）；已终止的wave只等待存活者。不能拿barrier替代memory结果就绪，更不能视为跨workgroup/host全局fence。

S_WAITCNT编码同页：VM低4bit在SIMM16[3:0]、高2bit在[15:14]；LGKM在[11:8]；[6:4]仍写export/mem-write-data旧名称。编码位与counter实际用途应合读，不导入其它架构的新counter。

## 普通软件wait-state：保留producer→consumer条件

[表11 p28](../../references/mi300-sources/cdna4-isa/pages/page-028.png)、[续表p29](../../references/mi300-sources/cdna4-isa/pages/page-029.png)均已视觉核对。

| Producer → Consumer | 表中wait-state数量 | 不能省略的限定 |
|---|---:|---|
| S_SETREG → 同一reg的S_GETREG或S_SETREG | 2 | p37简述“加S_NOP”没有给出同样细度，勿替代表11 |
| S_SETREG MODE.vskip → vector op | 2 | 要NOP或非vector独立指令 |
| VALU写VCC/EXEC → VALU将VCCZ/EXECZ作为数据源 | 5 | 不是普通每次branch都套此值 |
| VALU写SGPR/VCC → READ/WRITELANE的lane select | 4 | 和作为一般constant/carry-in不同 |
| VALU写SGPR → VMEM读该SGPR | 5 | 硬件假设无该依赖，软件必须处理 |
| VALU写VGPR → DPP读同VGPR | 2 | p29 |
| VALU写EXEC → DPP | 5 | 无EXEC forwarding |
| VALU带OPSEL/SDWA改变结果bit位置 → 下一VALU消费 | 1 | 另见p40/66转换限制 |
| transcendental VALU → non-trans VALU消费 | 1 | trans清单表12，不能只按指令名猜 |
| CMPX写EXEC → PERMLANE | 4 | PERMLANE还有vdst读依赖 |
| VALU写vdst → PERMLANE读vdst | 2 | p29 |

特殊store类的源VGPR重用见p28：DWORDx3/x4及compare-swap等条目有1与2两行（后者特指VALU覆写），以及buffer使用SGPR offset的例外。本文不压平为“所有store后N周期可重用”。VCC别名与SGPR编号混用也可能逃过依赖检测（p22、29）。

## MFMA：同C forwarding、结果消费、源覆写必须区别

矩阵结果分多阶段写回，可有部分结果可见（p49）。[表38 p74](../../references/mi300-sources/cdna4-isa/pages/page-074.png)首先定义DLOP、XDLOP、DGEMM及PASS=4 clocks；**Required Waits不是统一opcode latency列**。

- 普通non-DL VALU写VGPR→MFMA/SMFMA读取列2 waits（p74）。
- DLOP同opcode以精确C路径累加可列0，但A/B依赖列3；其它opcode读/写结果也列3（p74）。
- [p75](../../references/mi300-sources/cdna4-isa/pages/page-075.png)把相同pass数、同起址、同VGPR size的C重叠与一般overlap分开；不得看到任一“0”就认为所有累加链免费。
- [p76](../../references/mi300-sources/cdna4-isa/pages/page-076.png)的16×16×4 F64例：同C精确匹配列0，作为A/B读取列19，VM/LDS/FLAT读结果列18；**只是该表该producer/consumer条件**。
- CMPX写EXEC→MFMA列4（p76），即便矩阵规则写明强制全lane，仍不能忽略该调度规则。
- [p77](../../references/mi300-sources/cdna4-isa/pages/page-077.png)另列XDL/SMFMA读SrcC后VALU覆写源的**WAR**；只查RAW不能保证安全。

### 矩阵表的覆盖缺口

p75/p77多个wait数竖列在一个合并单元格内，部分子行没有明示每个数对应哪种pass/shape；p76的4×4 F64某行Required Waits=6，注释却说已有2 HW waits所以仅需1 software wait。**本文不猜测修正或制造完整performance/latency表**。F8F6F4新组合是否完全落在这些旧类说明内，同样需目标汇编器、原厂勘误或受控实验补足。

## 检查依赖的实践流程（inferred）

1. 标出每次load/store/atomic的counter类别与真正完成域；非零wait优化必须有返回顺序证明。
2. 标出消费者前的最晚等待点，不把schedule重叠机会误当允许提前读数据。
3. 若跨wave共享LDS，在producer完成后再做group barrier，并检查所有存活wave的控制流。
4. 独立检查RAW、WAW、WAR以及EXEC/VCC/M0控制路径，尤其MFMA与VALU共用Arch VGPR。
5. 记录opcode、shape、寄存器区间、ACC选择和来源表行；没有完整条件不要输出一个万能NOP数。

[来源与矛盾](cdna4-isa-source.md) · [MI300资料总入口](../mi300/mi300-index.md) · [内存](mi350-isa-memory-ordering.md) · [矩阵](mi350-isa-mfma-layouts.md)
