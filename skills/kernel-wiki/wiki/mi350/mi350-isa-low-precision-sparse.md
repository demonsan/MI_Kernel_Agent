---
{
  "id": "mi350-isa-low-precision-sparse",
  "title": "MI350 / CDNA4 ISA：FP4/FP6/FP8、block-scale 与稀疏矩阵布局",
  "type": "instruction",
  "arch": "mi350",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "mi350",
    "cdna4",
    "fp4",
    "fp6",
    "fp8",
    "bf8",
    "bf6",
    "block-scaling",
    "smfmac",
    "sparse",
    "visual-layout"
  ],
  "ip_blocks": [
    "SIMD",
    "Matrix Core",
    "VGPR"
  ],
  "sources": [
    "cdna4-isa"
  ],
  "related": [
    "cdna4-isa",
    "mi300-index",
    "mi350-isa-mfma-layouts",
    "mi350-isa-lds-permutation",
    "mi350-isa-waitcnt-hazards"
  ]
}
---

# CDNA4：低精度、block scaling 与 sparse MFMA

依据[CDNA4 ISA](cdna4-isa-source.md) §6.7、7.1.5、7.2–7.5（物理p47–73）。本页在MI350分区，不把这些能力归给MI300。

## 格式与F8F6F4指令族

[p58表](../../references/mi300-sources/cdna4-isa/pages/page-058.png)列出 `V_MFMA_F32_16X16X128_F8F6F4`、`V_MFMA_F32_32X32X64_F8F6F4`及对应SCALE变体。A/B可独立选择：CBSZ=0/1/2/3/4对应FP8 E4M3、BF8 E5M2、FP6 E2M3、BF6 E3M2、FP4 E2M1；BLGP对B作同样选择。字段此时不是一般广播控制。

每lane、每输入矩阵需要F8=8、F6=6、F4=4 VGPR；C/D分别是4或16个F32寄存器。p51/p58把含F8的变体列为较多Cycles；这只是文档指令表，未转换成测量延迟/TFLOPS。

[p65格式表30](../../references/mi300-sources/cdna4-isa/pages/page-065.png)明确FP8 E4M3最大448、无INF，BF8 E5M2最大57344、有INF；二者都有正负零。这是本CDNA4来源的格式，不导入其它代际FNUZ约定。BF6最小denorm列印0.0675且位样例可疑；本页**不将它当可靠阈值**。

## Dense低精度布局：row0–row3是16-lane组

![FP4/FP6专用布局，p59](../../references/mi300-sources/cdna4-isa/pages/page-059.png)

p59：

- FP4 16×16×128：lane组0/1/2/3对应K=0–31/32–63/64–95/96–127，每组覆盖M或N=0–15。每lane四VGPR，32个4bit item。
- FP4 32×32×64：组0/1共同覆盖K0–31，但M/N分别0–15/16–31；组2/3覆盖K32–63。
- FP6 16×16×128：每lane六VGPR，前三寄存器容16个6bit item，后三容另16个；矩阵M/N、K分组与FP4保持对应。packing跨DWORD，不留padding。

![FP6续表、FP8及BF16，p60](../../references/mi300-sources/cdna4-isa/pages/page-060.png)

**FP8不可照搬FP4的连续K布局**。p60在16×16×128形状：lane0–15的v0–3装K0–15、v4–7装K64–79；lane16–31是K16–31与80–95；后两组依次K32–47/96–111和K48–63/112–127。32×32×64则v0–3先覆盖K0–15或16–31，v4–7再覆盖32–47或48–63。

这与§7.1.4连续 `K_L=32` 的泛化存在差异。inferred：应按**具体opcode/数据类型专用layout**核对pack/transpose，而不是仅由M/N/K计算一个万能layout。本文没有用硬件证明哪一版本可覆盖所有情形。

BF16、IU8更宽K的专用图位于[p60](../../references/mi300-sources/cdna4-isa/pages/page-060.png)及[p61](../../references/mi300-sources/cdna4-isa/pages/page-061.png)：BF16每寄存器两K，IU8四K；16与32输出形状分别改变lane组的M/N覆盖。图中同一个row0不是固定矩阵row0。

## Block scaling：scale沿K块共享，而非全矩阵一个数

§7.2 p63–65规定块长 **32个K元素**；scale为E8M0 exponent offset，bias127，0xFF为NaN。SCALE值只作用于当前矩阵指令，不自动延续到非SCALE MFMA。

![Block-scale关系与四DWORD编码，p64](../../references/mi300-sources/cdna4-isa/pages/page-064.png)

图上阴影A行和B列对应一个D元素，Ax行scale与Bx列scale乘到dot product。它为了示意采用M=N=K=S=4，**不是把真实块长改成4**；正文数学定义仍为D=A×B+C，图内简式省略C，不能据图删掉累加语义。

SCALE形式是一条 **4 DWORD / 128bit指令**，结构类似load-scale与MFMA两个VOP3P相邻部分。前半载入A/B scale，OPSEL从每lane源DWORD选一个byte，后半包含MFMA及矩阵源。16×16×128需16×4=64个scale byte/矩阵；32×32×64需32×2=64个。两者都可由64lane中一个VGPR的指定byte提供（p64–65）。

[p65 scale lane表](../../references/mi300-sources/cdna4-isa/pages/page-065.png)：16输出按16lane切K块；32输出按32lane切K块。**scale排布也必须独立核对**，尤其不能因FP8数据分成两段就假定scale字段按同一种寄存器顺序排列。

编码冲突必须保留：p64正文称首部分0xD3AC，紧邻字段表写0xCC35。本页不给机器码，也不声称哪一值正确。ABID[0]开启SCALE操作；未使用scale时该控制将scale视为1.0（p59）。

## 转换与随机舍入

§7.3 p65–68：packed convert与stochastic-round分别处理多个小值或利用提供的随机数舍入；多pass FP32/FP16/BF16→FP4/FP6时内部更新随机值，不写回PRNG源VGPR。带SCALE转换用E8M0；低精度输入保留denorm，F32转换有MODE规则，FP4/FP6超范围饱和且过小归零。具体修饰位与源限制必须看opcode，不能把所有CVT泛化为支持SGPR/inline。

连续写同一目的VGPR不同half/byte的转换存在forwarding限制：p66要求NOP或写其它目的的独立指令。p68还要求SH_MEM_CONFIG bit8=1以得到正确BF8/FP8结果；这里只记录软件环境前提，不擅自给驱动寄存器配置命令。

## Sparse：只有A压缩，SRC2不再是C

§7.5 p68–70：V_SMFMAC实行A沿K维每4个取2个非零，A非零值紧密存储获得2:1压缩，**B保持dense**。C与D共用VDST；SRC2提供index VGPR，每个非零用2bit指出原来四个位置，成对索引须严格递增、不同。ACC_CD只选D的Arch/Acc，不能把SRC2索引误放Acc池。

| 专用布局 | 图片 / source-reported关系 |
|---|---|
| 低K F16/BF16：16×16×32或32×32×16 | [p70](../../references/mi300-sources/cdna4-isa/pages/page-070.png)、[p71](../../references/mi300-sources/cdna4-isa/pages/page-071.png)：B四VGPR/lane，A两VGPR；每lane4个2bit索引，SRC2可装4套8bit集合 |
| 低K I8/FP8/BF8：16×16×64或32×32×32 | [p71](../../references/mi300-sources/cdna4-isa/pages/page-071.png)：每lane8个2bit索引，SRC2为2套16bit集合 |
| 高K F16/BF16：16×16×64或32×32×32 | [p72](../../references/mi300-sources/cdna4-isa/pages/page-072.png)、[p73续表](../../references/mi300-sources/cdna4-isa/pages/page-073.png)：B八VGPR，压缩A四VGPR；每套index占16bit |
| 高K I8/F8：16×16×128或32×32×64 | [p73](../../references/mi300-sources/cdna4-isa/pages/page-073.png)、[p74续表](../../references/mi300-sources/cdna4-isa/pages/page-074.png)：B八VGPR，A四VGPR；整个32bit index只含一套 |

这些图表不是四套可任意互换的pack方式。p69“矩阵A两VGPR、B四VGPR、C16VGPR”是局部旧形状描述，不能覆盖下方新形状；p70高K摘要仍写两套8bit，与p72逐位表不符。p71有重复K23及Vn[19:19]、p73有[16:8]九位“byte”。本页记录关系，不修补后宣称得到规范编码。

inferred实现核验顺序：确认opcode→压缩A非零顺序→dense B lane分配→2bit index所属slot→C/D大小和池→scale/rounding控制→RAW/WAR间隔。稀疏理论数据压缩不等于kernel必然2倍加速。

[来源/勘误边界](cdna4-isa-source.md) · [MI300资料总入口](../mi300/mi300-index.md) · [普通MFMA布局](mi350-isa-mfma-layouts.md) · [等待](mi350-isa-waitcnt-hazards.md)
