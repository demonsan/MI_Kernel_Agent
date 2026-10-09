---
{
  "id": "mi350-isa-mfma-layouts",
  "title": "MI350 / CDNA4 ISA：MFMA 运算与 lane/register 视觉布局",
  "type": "instruction",
  "arch": "mi350",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "mi350",
    "cdna4",
    "mfma",
    "matrix",
    "lane-layout",
    "f64",
    "fp16",
    "accvgpr"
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
    "mi350-isa-low-precision-sparse",
    "mi350-isa-register-resources",
    "mi350-isa-waitcnt-hazards"
  ]
}
---

# MI350 / CDNA4：MFMA 运算与操作数布局

依据[CDNA4 ISA](cdna4-isa-source.md)第7章p49–77。以下为source-reported；工程含义另标inferred。**不使用wave32、WMMA或TDM模型**。

## 先读shape，再读寄存器，不把二者当同一张矩阵

§7.1 p49–50：名称形式为 `V_MFMA_<out>_<M>X<N>X<K>[_<B>B]_<in>`；B缺省为1，表示独立matrix blocks数量。数学关系为：

`D[b,i,j] = C[b,i,j] + sum_k A[b,i,k] * B[b,k,j]`。

A为M×K，B为K×N，C/D为M×N。matrix core以4×1与1×4的outer product作为基础组合单元；这不是指所有opcode只计算4×4。

[Notation图表p50](../../references/mi300-sources/cdna4-isa/pages/page-050.png)中，**表列是wave64的lane，表行是寄存器或logical item**，不是输入矩阵的row/column。本文寄存器序号沿用相对起址0。输入/输出可选Arch或Acc VGPR；ACC低/高位分别选A/B池，ACC_CD选C/D池（p50）。

## 四个dense示例（图片均已检查）

### 1. F32 32×32×1、2 blocks

[A/B布局 p52](../../references/mi300-sources/cdna4-isa/pages/page-052.png)：每lane一个输入寄存器。lane l保存 `A[l/32,l%32,0]` 和 `B[l/32,0,l%32]`，整数除法向下取整。前32lane是block0，后32lane是block1。

![C/D布局与32×32×2变体，p53](../../references/mi300-sources/cdna4-isa/pages/page-053.png)

**不要把A/B的block分组复制给C/D**：C/D的register0、lane0–31是block0,row0；lane32–63是**同一block的row4**。register1推进到row1/row5，register4推进row8/row12；register16才开始block1。每lane共有32个输出F32寄存器。

源给出的反查公式（p53）：

- `lane = j + 32*((i/4)%2)`
- `register = 16*b + 4*(i/8) + (i%4)`

要求CBSZ=ABID=BLGP=0。inferred：store epilogue应按C/D布局计算地址，不能沿用A的lane行坐标。

### 2. F32 32×32×2、单block

同页p53与[续表p54](../../references/mi300-sources/cdna4-isa/pages/page-054.png)：lane32–63现在是A的第二K列/B的第二K行，而不是第二block。C/D保留同样4×N tile排列，但只有一个block，所以每lane16个输出寄存器。仅输入shape改变时，lane所代表的“block/K”含义已发生变化。

### 3. FP16 4×4×4、16 blocks

![FP16 packed输入与F32输出，p54](../../references/mi300-sources/cdna4-isa/pages/page-054.png)

每组4lane对应一个block；同lane的四个K值按register0.low16、register0.high16、register1.low16、register1.high16排列。A沿lane推进M，B沿lane推进N。C/D是F32，不packed；register0–3沿输出row推进，lane4进入block1。不能把“输入只用两寄存器”当作累加器也只需两寄存器。

### 4. F64 16×16×4

![F64输入输出布局，p55](../../references/mi300-sources/cdna4-isa/pages/page-055.png)

F64每item占相邻两个32bit寄存器，低位在前。**输出不采用其它MFMA的4×N row-group**：每16lane推进一个output row，register0/1保存row0–3，register2/3保存row4–7，合计每lane8个32bit寄存器。图中A输入lane15高半标为[63:0]，与其它高半的[63:32]不一致；不将该单格复制为规范。

## 通用item公式与适用限制

§7.1.4 p55–58给出算法（除法取floor，ceil明确另写）。输入以A为例：

`K_L = K / (64/(M*B))`；`item = k % K_L`；`lane = i + M*(b + B*(k/K_L))`。B对应把M/i换N/j。

输出定义：

- H=1（F64）；其它H=4。
- `B_I = ceil(64/(N*M/H))`，`M_I=(64/B_I)/N`，`G=M/(H*M_I)`。
- `item=(i%H)+H*(i/(H*M_I)+G*(b/B_I))`。
- `lane=j+N*((i/H)%M_I+M_I*(b%B_I))`。

item再按little-endian塞入32bit寄存器：64bit两寄存器、32bit一寄存器、16bit两item/寄存器、8bit四item/寄存器、4bit八item/寄存器（p55–56）。**F6不是按一个DWORD填五个并留洞**：32个6bit值紧密装入6个连续寄存器形成192bit序列，值可跨32bit边界。p56举例“item4在35:30”与零起始每6bit递增不一致：inferred算术检查应是index5才到35:30，因此保留为文档疑点，不发布该例为事实。

**边界警告**：p60的F8F6F4专用FP8表把某lane的K值分成不连续两段，而通用K_L公式似乎给连续32K。不能用一套通用公式覆盖所有新低精度opcode；见[低精度专页](mi350-isa-low-precision-sparse.md)的专门图表。

## 广播字段的三种语义

§7.1.6 p61–63：

| 指令族 | CBSZ/ABID | BLGP |
|---|---|---|
| 普通支持广播的MFMA | `S=64/(1<<CBSZ)`，A lane替换为 `(lane%S)+S*ABID`；ABID必须小于2^CBSZ，CBSZ受block数限制 | 0不变；1/2广播前/后32lane；3旋转16lane；4–7广播指定16lane组 |
| F64 | 忽略 | 三个位改为A/B/C取负 |
| F8F6F4 | CBSZ选择A类型，ABID含scale控制 | BLGP选择B类型，不作普通broadcast |

p62某例说ABID=1的第二32lane块“stored by first32 lanes”，与同页公式和p52图表不符。依赖精确lane mapping的代码需对照公式、专用opcode及工具链，不照抄该句。

## 数值语义、EXEC与依赖

- p52及p58规则表：MFMA不采用普通per-lane EXEC屏蔽，强制全部lane执行；不可用EXEC尾mask作为安全矩阵padding替代。
- p51–52通用表称忽略MODE denorm、RNE、无exception；§7.4 p68细分为F32输入遵循MODE、C/D不flush、小于32bit浮点不flush、F64 RNE且不flush，并说DGEMM支持exception。**这是源内部不一致**，保留细分与通用表冲突，不写“所有矩阵数值模式完全相同”。
- 矩阵结果并非一个周期全部完成，部分结果可能可见；读结果/覆写源的间隔由§7.6决定。相同C累加forwarding不等于A/B消费也安全（p49、74–77；[hazard页](mi350-isa-waitcnt-hazards.md)）。
- [表28 p51](../../references/mi300-sources/cdna4-isa/pages/page-051.png)原始Cycles保留在源中。它不是本文测得的latency，也不能用来替代register RAW/WAR规则或推整机TFLOPS。

[来源](cdna4-isa-source.md) · [MI300资料总入口](../mi300/mi300-index.md) · [低精度/scale/sparse](mi350-isa-low-precision-sparse.md) · [LDS转置load](mi350-isa-lds-permutation.md)
