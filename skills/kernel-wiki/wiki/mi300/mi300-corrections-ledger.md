---
{
  "id": "mi300-corrections-ledger",
  "title": "MI300 来源冲突与不可直接采用的数字",
  "type": "technique",
  "arch": "mi300",
  "classification": "private",
  "confidence": "source-reported",
  "tags": [
    "corrections",
    "errata",
    "source-conflict",
    "units",
    "guardrails"
  ],
  "ip_blocks": [],
  "sources": [
    "mi300-bandwidth-source"
  ],
  "related": [
    "mi300-bandwidth-source",
    "mi300-soc-topology",
    "mi300-level-counters",
    "mi300-pmc-records"
  ]
}
---

# MI300 来源冲突与不可直接采用的数字

## 原則

以下问题在**提供的PDF本身**可见，不只是文本OCR/排版丢失。原始文本/图像保持不改；wiki明确选择或拒绝使用，推导标inferred。没有进行外部文档或硬件校准。

| 条目 | 位置与原文 | 本wiki处理 |
|---|---|---|
| MI300A总CU | Table2 P4：6 XCD、38 CU/XCD，却写288总CU | 不采288；6×38=228仅算术inferred，不宣称独立产品规格 |
| MI350代际 | Table2把MI350列也标CDNA3/HBM3、LDS128KB | 旧带宽表不能覆盖独立MI350资料；分区隔离，保留版本差异 |
| HBM容量/带宽 | Table2末两行值为空，MI350脚注1未见对应说明 | 不从空白补猜产品容量 |
| workgroup上限 | P4写2048，与API层含义未交代 | 不当HIP可启动上限；查询runtime |
| vL1D容量 | P4/5/12：32KB；P23：256KB | 采用重复明确结构4×64×128B=32KiB；把256KB记为冲突 |
| scope文字 | P13把Wave/Group分别描述成CU/SE范围 | 仅保留cache性能表，不作为语言级同步域定义 |
| 派发公式适用域 | P8 Tp=TotalCUs×Wo/WG未显式纳入SPI服务上限；P3每SPI4cycles/wave | CPC模型只在供给限制适用；WG>#XCD须检查SPI服务下界；新增下界标inferred |
| LFIFO write假设 | Table8写1entry/instruction、2/4/8CL，P16又限定每entry最多16CL | 仅作紧凑write样例，连续/对齐条件标inferred；不适用任意64-lane scatter |
| LFIFO read条目 | P16“每read16 entries”与TA有coalesced分支并存 | Table8按文内非coalesced数据流解释，不推广所有read |
| Wo模型口径 | P10 Wo称平均active waves，又在分母加入Td | 作启发式，避免已含空隙occupancy再次扣Td |
| L2 LFIFO复制范围 | P18“shared pool512 / per-client7”未明确层级 | 不乘16推测整个XCD容量 |
| TCC_BUBBLE读口径 | P27为128B request；P28计算R64=R−R32−B，但latency分母又用R+B | 不能自动选择分母；请求/beat语义和真实counter定义确认后才算 |
| SQ_WAVE_LIFE | P28=4×SQ_WAVE_CYCLES | 是累计wave-cycle而非平均life，平均还需匹配wave count |
| Level积分符号 | P29先定义I(T)=∫L(t)dt，却写L(T)/N、L(T)/T | 明确inferred为I(T)/N和I(T)/T；保留原图 |
| accumulator名字 | P28 PREV_HIRES；P29示例ACCUM_HIRES | 不默认alias，不编造配对selector |
| VMEM level名字 | P27 SQ_INST_LEVEL_VMEM；P29 sq_insts_level_vmem | 保留source spelling，运行时确认 |
| SPI LDS/barrier单位 | P27写CUs；P25说每cycle累加CU数量 | 原unit保留；时间归一化前检查是否CU-cycles |
| 事件拼写 | MAX/FULL、TCP_ALLOC_STALL_CYCLE(S)、CACHE_ACCESCES、UTCl/UTCL1混用 | source记录不静默改名，不生成配置 |
| SQ等待metric拼写 | P24 SQ_WAIT_WAIT_ISSUE/SQ_WAVE_WAIT_DEPENDENCY等与Table12 raw名不同 | 文内概念名≠已绑定raw event |
| 多实例描述 | Appendix D P29写8SE、16 vL1实例、32 L2物理channel | 与前述每XCD4SE/16channels缺乏scope说明；不套作MI300X全包实例数 |
| DOI与出版状态 | P1占位DOI、作者版本且not for redistribution | 不生成有效DOI引用，全部留内部 |

## 使用优先级

同一来源有重复结构说明且算术一致时，可明确说明为何选择（如32KB TCP）；不同来源/不同修订的配置相冲突时，保留版本，不宣称已“cross-checked”。型号参数最终应以目标GPU的有效产品资料、runtime枚举与实际配置为准。

## 未覆盖 ≠ 不支持

本批MI300主源不是完整ISA/Shader Programming Guide，因此不声称已确定MI300全部MFMA吞吐、opcode/selector、指令hazard、LDS lane/bank映射或完整memory model。另三份MI350资料只建立补充分区，不能填空后改名成MI300。
