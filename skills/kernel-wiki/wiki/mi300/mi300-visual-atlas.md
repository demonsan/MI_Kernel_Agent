---
{
  "id": "mi300-visual-atlas",
  "title": "MI300 PDF 图像解析图谱",
  "type": "technique",
  "arch": "mi300",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "figures",
    "visual-evidence",
    "diagram",
    "图片",
    "图表"
  ],
  "ip_blocks": [],
  "sources": [
    "mi300-bandwidth-source"
  ],
  "related": [
    "mi300-index",
    "mi300-corrections-ledger"
  ]
}
---

# MI300 PDF 图像解析图谱

## 覆盖说明

MI300带宽白皮书30页全部提取文字并整页渲染；下面21页覆盖全部11幅编号图和14张编号表，已实际打开图片核读。其余页不是逐像素审阅；整页图仍保留供复核。**rendered 不等于 visually-reviewed**。所有页码都是1-based物理PDF页码，本源恰与印刷页一致。

每项给出图中独有信息、正文对照及限制，不是仅记录caption。

### P2 — Table 1

[打开原页](../../references/mi300-sources/mi300-bandwidth/pages/page-002.png) · [逐页文本](../../references/mi300-sources/mi300-bandwidth/page-002.txt)

- 按SoC区分CU与HBM带宽；MI300X304CU/5.1TB/s与MI30880CU/5.1TB/s分列。

限制：规格来自2024来源，不代表当前产品配置。

### P3 — Fig. 1

[打开原页](../../references/mi300-sources/mi300-bandwidth/pages/page-003.png) · [逐页文本](../../references/mi300-sources/mi300-bandwidth/page-003.txt)

- AID0–3叠层，XCD内SE/CU和16-channel L2；scalar/instruction cache也接L2。
- Fabric左右连Remote Sockets/Peer AID，下面LLC接两个HBM stack示意；不能等同HBM-only流量。

限制：示意图不提供软件可见地址到HBM的hash。

### P4 — Table 2

[打开原页](../../references/mi300-sources/mi300-bandwidth/pages/page-004.png) · [逐页文本](../../references/mi300-sources/mi300-bandwidth/page-004.txt)

- MI300A6XCD、38CU/XCD、总数288互相冲突。
- HBM容量/带宽行空白；MI350列CDNA3/HBM3/LDS128KB为旧源内容。

限制：冲突值不能直接当硬件配置。

### P6 — Table 3 / Equation 1

[打开原页](../../references/mi300-sources/mi300-bandwidth/pages/page-006.png) · [逐页文本](../../references/mi300-sources/mi300-bandwidth/page-006.txt)

- MI300X模型1.3GHz SCLK/1.25GHz UCLK；83.2GB/s每CU；5120GB/s HBM。
- SoC_BW是各层级roofline的min。

限制：fixed-frequency理论模型。

### P7 — Fig. 2

[打开原页](../../references/mi300-sources/mi300-bandwidth/pages/page-007.png) · [逐页文本](../../references/mi300-sources/mi300-bandwidth/page-007.txt)

- CPC横向跨XCD协作，每CPC向4SPI扇出。
- 公式分数线确认Cs=C/#SPI*WG*4。

限制：WG<#XCD是该派发模型条件。

### P8 — Table 4 / Equations 2–3

[打开原页](../../references/mi300-sources/mi300-bandwidth/pages/page-008.png) · [逐页文本](../../references/mi300-sources/mi300-bandwidth/page-008.txt)

- VGPR512粒度16、LDS64KB粒度512、8wave slots/SIMD。
- Tp=TotalCUs*Wo/WG，例2432cycles。

限制：SGPR的scope/capacity不能直接当完整occupancy模型；Tp原式还需CPC供给适用域与SPI服务能力下界核查，详见dispatch页的inferred分析。

### P9 — Fig. 3 / Fig. 4

[打开原页](../../references/mi300-sources/mi300-bandwidth/pages/page-009.png) · [逐页文本](../../references/mi300-sources/mi300-bandwidth/page-009.txt)

- SPI有Wave Controller/Resource Mgmt以及Wave Dispatch、SGPR Init、VGPR Init三个输出。
- CU内wave0–7和各自PC，五类issue路径；TA请求与TD返回分开。

限制：图不提供每条指令依赖latency。

### P11 — Fig. 5 / Fig. 6 / Fig. 7

[打开原页](../../references/mi300-sources/mi300-bandwidth/pages/page-011.png) · [逐页文本](../../references/mi300-sources/mi300-bandwidth/page-011.txt)

- 请求TA→Input→mapping→translation→tag lookup→control→L2；返回由Latency Hiding→Cache Read→Output→TD。
- Fig6 VMEM黄色issue从密集变稀疏，蓝箭头16cycles；Fig7多wave活动稀疏且lifespan很长。

限制：trace完整输入/shape/clock未提供，不能量化通用加速比。

### P12 — Table 5

[打开原页](../../references/mi300-sources/mi300-bandwidth/pages/page-012.png) · [逐页文本](../../references/mi300-sources/mi300-bandwidth/page-012.txt)

- dword非coalesced/coalesced分别16/64B/cycle，x2为32，x4为64。

限制：TA地址管线理想模型非measured HBM。

### P13 — Table 6

[打开原页](../../references/mi300-sources/mi300-bandwidth/pages/page-013.png) · [逐页文本](../../references/mi300-sources/mi300-bandwidth/page-013.txt)

- Atomic合并格跨Temporal/NT，均forced-miss/evict；read wave/group与device/system不同。

限制：scope散文不是语言级同步契约。

### P15 — Table 7

[打开原页](../../references/mi300-sources/mi300-bandwidth/pages/page-015.png) · [逐页文本](../../references/mi300-sources/mi300-bandwidth/page-015.txt)

- 蓝色高亮选择按stride跳步的行；512B列CL0,4,8,12映射0,2,1,3。

限制：高亮不是新的cache事件或数值列。

### P17 — Table 8 / Fig. 8

[打开原页](../../references/mi300-sources/mi300-bandwidth/pages/page-017.png) · [逐页文本](../../references/mi300-sources/mi300-bandwidth/page-017.txt)

- LFIFO read16entries/instr与write1entry/instr分开；CL当量不等于resident tags。
- GL2 Arb Network、channel0–15叠层、Data/Ack Return与Mem Interface/Fabric路径。

限制：LFIFO复制范围未明确；write的1entry/instruction只能作紧凑访问样例，不能覆盖任意scatter，详见TCP页的inferred反例。

### P18 — Table 9

[打开原页](../../references/mi300-sources/mi300-bandwidth/pages/page-018.png) · [逐页文本](../../references/mi300-sources/mi300-bandwidth/page-018.txt)

- Read/Write共用scope/partition策略，Atomic整行Bypass。

限制：只记录源列出的SPX/DPX/CPX，不宣称完整模式集合。

### P19 — Table 10

[打开原页](../../references/mi300-sources/mi300-bandwidth/pages/page-019.png) · [逐页文本](../../references/mi300-sources/mi300-bandwidth/page-019.txt)

- MI300 read仲裁90%/write58%，MI350 write75%；per-CU是摊分值。

限制：效率是source model非实测。

### P21 — Fig. 9

[打开原页](../../references/mi300-sources/mi300-bandwidth/pages/page-021.png) · [逐页文本](../../references/mi300-sources/mi300-bandwidth/page-021.txt)

- 自顶向下由EA→L2回压、TCR→TCP回压定位；右支有L2 hotspot/hit/write；下部有set-full/tagram/UTCL1/UTCL2。
- 底部候选为Workload、TCP capacity、UTCL2、L2 Arb。

限制：若干箭头无yes/no标签，不能伪造布尔决策器。

### P22 — Table 11

[打开原页](../../references/mi300-sources/mi300-bandwidth/pages/page-022.png) · [逐页文本](../../references/mi300-sources/mi300-bandwidth/page-022.txt)

- Tag stall跨多个FIFO/credit/dirty-way原因；read FIFO2deep，non-bypass14deep。

限制：汇总stall不能唯一定位HBM。

### P25 — Fig. 10

[打开原页](../../references/mi300-sources/mi300-bandwidth/pages/page-025.png) · [逐页文本](../../references/mi300-sources/mi300-bandwidth/page-025.txt)

- Grid131072、WG256、LDS27648、Scratch0、ArchVGPR112、AccumVGPR128、SGPR64为截图字段。
- 112+128=240，对512VGPR及64KB LDS示例得到8waves/CU。

限制：来源截图，不是本次hardware capture。

### P26 — Fig. 11

[打开原页](../../references/mi300-sources/mi300-bandwidth/pages/page-026.png) · [逐页文本](../../references/mi300-sources/mi300-bandwidth/page-026.txt)

- t竖线穿Event1/2/4，L(t)=3；横条长度才是event duration。

限制：event-time重叠不可直接作kernel time。

### P27 — Table 12

[打开原页](../../references/mi300-sources/mi300-bandwidth/pages/page-027.png) · [逐页文本](../../references/mi300-sources/mi300-bandwidth/page-027.txt)

- 66行事件含2重复；quad-cycle、SIMD-cycles、Cycles、CUs及#分列。

限制：名字非runtime绑定，部分单位与正文冲突。

### P28 — Table 13

[打开原页](../../references/mi300-sources/mi300-bandwidth/pages/page-028.png) · [逐页文本](../../references/mi300-sources/mi300-bandwidth/page-028.txt)

- 42metric；BW多是Bytes；read latency分母RDREQ+BUBBLE与read byte口径待核。

限制：拼写/分母不能直接编译成rule pack。

### P29 — Table 14 / integral and latency formulas

[打开原页](../../references/mi300-sources/mi300-bandwidth/pages/page-029.png) · [逐页文本](../../references/mi300-sources/mi300-bandwidth/page-029.txt)

- 平均life公式分子印L(T)，但前面定义积分I(T)。
- instrFetchLatency分数线明确为accumulator/IFETCH，文本提取会丢失斜杠。

限制：accumulator别名与多实例附录scope未验证。

## 机器可读记录

[visual-review.json](../../references/mi300-sources/mi300-bandwidth/visual-review.json)；[全源页索引](../../references/mi300-sources/mi300-bandwidth/page-index.md)。MI350和CDNA4另有各自的审阅记录，不能把MI300完成度当作其他文档完成度。
