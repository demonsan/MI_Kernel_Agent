---
{
  "id": "mi350-isa-memory-ordering",
  "title": "MI350 / CDNA4 ISA：内存寻址、缓存作用域与排序",
  "type": "instruction",
  "arch": "mi350",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "mi350",
    "cdna4",
    "smem",
    "vmem",
    "buffer",
    "flat",
    "scratch",
    "cache",
    "ordering",
    "atomic"
  ],
  "ip_blocks": [
    "SMEM",
    "VMEM",
    "LDS",
    "L1",
    "L2"
  ],
  "sources": [
    "cdna4-isa"
  ],
  "related": [
    "cdna4-isa",
    "mi300-index",
    "mi350-isa-lds-permutation",
    "mi350-isa-waitcnt-hazards",
    "mi350-isa-instruction-index"
  ]
}
---

# CDNA4：内存寻址、缓存与排序

来源：[CDNA4 ISA](cdna4-isa-source.md) §8–10，物理p78–102；不迁入MI400 cache/tensor memory规则。**地址生成、缓存命中策略、内存操作完成、跨wave同步是不同层次**。

## SMEM、Buffer、Flat/Global/Scratch

| 家族 | 地址/数据路径 | 必须注意 |
|---|---|---|
| SMEM | SGPR与scalar data cache；load1–16 DWORD，store1–4 DWORD；无byte/short格式转换 | 结果可能乱序返回，LGKM等零；源可能因XNACK replay再次读取（p78–81） |
| MUBUF | 128bit V# resource（4对齐SGPR）加scalar/vector offset/index；可load/store/atomic | format指令取resource格式，raw opcode常隐含格式，不能一句“untyped=无格式转换”概括（p82–85） |
| MTBUF | 类型格式在指令中 | load/store，进行格式转换；没有此家族atomic（p82） |
| FLAT | 无V#，VGPR flat pointer由aperture选择global/LDS/private | 同时涉及VM_CNT与LGKM_CNT，可能乱序；不支持flat直接load-to-LDS（p98–100） |
| GLOBAL | 程序保证地址不是LDS；VGPR地址或SGPR base+VGPR offset | 常规global操作只用VM_CNT；另有专门LOAD_LDS路径（p101） |
| SCRATCH | FLAT_SCRATCH base+swizzled per-thread offset | 不访问LDS aperture，常规操作只用VM_CNT；独立load-to-LDS opcode必须单独核对（p101–102） |

GLOBAL/SCRATCH“非LDS”指**地址空间解析**，不应被误读成完全不存在LDS搬运目的地；文档同节又明确专用direct movement。FLAT家族共享编码格式也不使所有SEG都支持同一LDS位组合。

## Buffer线性地址：五个来源，不混算SGPR offset

![Figure4 线性地址，物理p87](../../references/mi300-sources/cdna4-isa/pages/page-087.png)

Figure4的蓝色Offset框与绿色Index框独立，SGPR offset位于外层base加法：

`index = (IDXEN ? vgpr_index : 0) + (ADD_TID_ENABLE ? lane_id : 0)`

`offset = (OFFEN ? vgpr_offset : 0) + inst_offset`

`address = V#.base + sgpr_offset + offset + V#.stride*index`。

[p83简化图](../../references/mi300-sources/cdna4-isa/pages/page-083.png)明确V#、SGPR、VGPR、instruction、lane0–63各自来源。OFFEN不禁用inst_offset，IDXEN不等于ADD_TID_ENABLE。当index和offset都来自VGPR，VADDR是index、VADDR+1是offset（p84）。

**Range check有不同域**（§9.1.5.1 p87–88）：

- private/scratch buffer（AddTID=1,IdxEn=0）不range check。
- raw（AddTID=0,SwizzleEn=0,IdxEn=0）按inst_offset+可选VGPR offset与NumRecords比较。
- structured（AddTID=0,Stride≠0,IdxEn=1）按VGPR index与NumRecords比较。
- 超界read通常0（dst_sel=1例外），write/atomic丢弃；format/atomic全或无，DWORDx2/3/4逐component检查。

inferred：**不能假设最终address所有组成项都包含在同一个bounds check中**。p86表45的NumRecords单位文字与该节raw/structured规则存在反向疑点，查具体模式而不自动泛化。

## Figure5：AOS swizzle改变内存排列，不改变数学矩阵语义

![Figure5，物理p89](../../references/mi300-sources/cdna4-isa/pages/page-089.png)

例子原始记录X/Y/Z/W/U/V，stride=24B。index_stride=8、element_size=4B时先排列X0…X7，再Y0…Y7；element_size=8B时改为XY成对。图中颜色/括号标识连续index分组跨度，下方地址网格直观显示元素重排。

§9.1.5.2 p88将index和offset各拆高低部分：

`buffer_offset=(index_msb*stride+offset_msb*element_size)*index_stride + index_lsb*element_size + offset_lsb`。

最终再加base和sgpr_offset；**sgpr_offset不参与offset的分拆**。该模式要求DWORD对齐、单次fetch不大于element_size、stride为element_size整倍数。inferred：它可能改善某类结构数组的局部性，但图本身没有证明命中率或性能提升。

## Direct buffer→LDS：两套地址同时构造

[p91–92](../../references/mi300-sources/cdna4-isa/pages/page-092.png)：支持所列BUFFER_LOAD u/s byte、u/s short、DWORD、DWORDx3/x4、format_x直达LDS，不经VGPR中转。memory地址按buffer规则；LDS地址在allocated base+M0 offset+instruction offset之上加lane*4，多DWORDx3/x4改lane*16，x3留下第四DWORD空位。

图中memory一侧加TID受资源ADD_TID_ENABLE控制，LDS一侧总加TID。不要让相同TID误导为两边完全相同的地址模式。p92图标M0[15:0]，p91/101正文是18bit相关表达，属于来源位宽差异；详见[来源账本](cdna4-isa-source.md)。

## Scope与NT：load/store和atomic解释不同

§9.1.10 p92–94；[表49/50原图 p93](../../references/mi300-sources/cdna4-isa/pages/page-093.png)。

load/store的SC[1:0]：0=wave，1=group，2=device，3=system。NT=0期待temporal reuse，NT=1不期待。

| 情形 | 表49/50给出的关系 |
|---|---|
| wave/group, NT0 load | 通常CU Hit LRU、L2 Hit LRU；last-level在wave为Hit LRU、group为Hit Evict |
| wave/group, NT0 store | CU Miss LRU、L2及last-level Hit LRU |
| wave/group, NT1 | CU Miss Evict、L2 Hit Stream、last-level Hit Evict |
| device | CU Miss Evict；单L2时Hit LRU/Stream，多L2时Coherent Cache Bypass |
| system | CU Miss Evict、L2 Coherent Cache Bypass；NT决定last-level LRU/Evict |

TG_SPLIT下group load NT0有特殊行（Miss LRU, Hit LRU, Hit LRU），不能漏掉。**atomic则SC0=是否返回pre-op值，SC1=0 device/1 system，NT=last-level allocate/no-allocate**；不能按四级load/store scope解码atomic。BUFFER_WBL2、BUFFER_INV的SC位又有独立动作表（p94），某些组合为NOP。

SMEM只用GLC，但load/store/atomic语义各异（p92）：GLC1 load强制miss L1/L2到data fabric；stores的wave间L1 persistence不同；atomics的GLC专指是否返回旧值。p78概述“write-combine/write-thru”与p92细节口径不同，本文保留细节出处，不反推MI400缓存层次。

## 完成与一致性不能靠cache hint代替

- VM_CNT一般load在回写VGPR时下降、store在写L2后下降（§4.4 p27）；这不是“主机已看到”的充分证明。
- SMEM load跨cache line可部分返回且乱序，等待相关LGKM归零（p81）。XNACK replay意味着同一SMEM clause不能任意覆写其源，单DWORD独立clause有例外（p79–80）。
- FLAT可能一条命中texture，一条命中LDS，后发先完成；共享目的VGPR无等待会结果未知。p100要求FLAT后只使用零wait目标，两个计数均需完成。
- S_BARRIER不自动等counter零；见[waitcnt/barrier](mi350-isa-waitcnt-hazards.md)。scope/cache hint不等于acquire/release协议，也不代替程序同步（inferred）。

## Floating atomic数值边界

§9.2 p95–97：atomic ADD固定RNE。LDS F16/F32 ADD denorm受MODE，LDS F64不flush；L2 F32 ADD flush、F64和packed F16/BF16不flush。MIN/MAX即使在比较时flush，返回的是选中的原始未改写输入。LDS不因SNaN生成arithmetic exception；NaN/±0语义按具体atomic查表。p101另称float atomics须SC0=0（无返回），与通用atomic“可返回”说明应区分；不要为float任意开启return。

[来源](cdna4-isa-source.md) · [MI300资料总入口](../mi300/mi300-index.md) · [LDS](mi350-isa-lds-permutation.md) · [等待与hazard](mi350-isa-waitcnt-hazards.md)
