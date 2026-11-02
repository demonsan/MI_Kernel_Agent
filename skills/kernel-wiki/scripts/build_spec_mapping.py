"""D10: 把 data/pmc.json（spec 侧，unbound）逐条映射到 config.yaml 的可采计数器/派生指标。

映射是**人工判断**，不是自动推断：每条给出 confidence 与依据。
输出 data/mi450_spec_to_toolchain.json 供 wiki 引用。
"""
import json, re, sys, collections
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")

SKILL = Path(__file__).resolve().parents[1]          # skills/kernel-wiki
CFG = SKILL.parent / "mi450-pmc-collect" / "counters" / "config.yaml"

spec = json.loads((SKILL / "data" / "pmc.json").read_text(encoding="utf-8"))
txt = CFG.read_text(encoding="utf-8", errors="replace")
cfg_names = set(re.findall(r"\n  - name: (\S+)", txt))
mine = json.loads((SKILL / "data" / "mi450_bottleneck_pmc.json").read_text(encoding="utf-8"))["counters"]

# 人工映射表：spec id -> (工具链名 list, confidence, 依据)
MAP = {
 # --- CPC
 "MI400_CPC_WG_DISPATCH":        (["CPCMicroEngineBusyWorkgroups"], "likely", "Perfmon P13 'CPC-SPI: Workgroup Dispatch'"),
 "MI400_CPC_SPI_STALL":          (["SPI_CPCPreAllocReqStallRate"], "likely", "Perfmon P13 'CPC-SPI: Interface Stalls'"),
 # --- SPI
 "MI400_SPI_WAVE_DISPATCH":      (["SPIWaveDispatchRate"], "confident", "同名概念，P27 'Wave Dispatch'"),
 "MI400_SPI_PER_PIPE_OCCUPANCY": (["SPI_PERF_ALL_WAVE_IN_FLIGHT"], "tentative", "P27 'Per-pipe wave occupancy'；config 无 per-pipe 派生名"),
 "MI400_SPI_PER_QUEUE_OCCUPANCY":(["SPI_PERF_CSQ_P0_Q0_OCCUPANCY"], "confident", "P27 'Per-queue wave occupancy (32)' = 4 pipe x 8 queue"),
 "MI400_SPI_RESOURCE_WAVESLOT_FULL": (["SPIResourceAllocWaveslotsFullFailureRate"], "confident", "P27 '% waveslot full'"),
 "MI400_SPI_RESOURCE_VGPR_FULL":     (["SPIResourceAllocVGPRFullFailureRate"], "confident", "P27 '% VGPR pressure'"),
 "MI400_SPI_RESOURCE_LDS_FULL":      (["SPIResourceAllocLDSFullFailureRate"], "confident", "P27 '% LDS full'"),
 "MI400_SPI_RESOURCE_BARRIER_FULL":  (["SPIResourceAllocBarrierFullFailureRate"], "confident", "P27 '% Barrier'"),
 # --- SQG / SQ
 "MI400_SQG_INSTR_MIX_SALU":     (["SQ_PERF_SEL_INSTS_SALU"], "confident", "P15 'Instr Mix: SALU/SMEM'"),
 "MI400_SQG_INSTR_MIX_VALU":     (["SQ_PERF_SEL_INSTS_VALU"], "confident", "P15 'Instr Mix: VALU'"),
 "MI400_SQG_WAVE_DEPENDENCY_WAIT":(["SQWaitCountWavesPct"], "likely", "P15 'Wave lifetime: Dependency Wait'"),
 "MI400_SQG_WAVE_ISSUE_WAIT":    (["SQInstIssueStallRate"], "likely", "P15 'Wave lifetime: Issue Wait'"),
 "MI400_SQ_IPC":                 (["SQ_PERF_SEL_INSTS_ALL", "SQ_PERF_SEL_BUSY_CYCLES"], "likely", "P15 'Pipeline Activity: IPC'；需自行相除"),
 "MI400_SQ_ACTIVE_WGPS":         (["ActiveWGPs"], "confident", "P15 'Pipeline Activity: Active WGPs'"),
 "MI400_SQ_SP_GL0_BUS_UTIL":     (["WGP_GL0_ReqBusUtil"], "likely", "P15 'SP->GL0 bus util'"),
 "MI400_SQ_GL0_SP_BUS_UTIL":     (["TXDDataBusUtil"], "tentative", "P15 'GL0->SP bus util'；TXD 是返回侧"),
 # --- GL0/UTCL0
 "MI400_GL0_HIT":                (["TCPLookupHitRate"], "confident", "P13 'GL0: Cache hit/miss'"),
 "MI400_GL0_CAPACITY_STALL":     (["TCPCapacityStallRate"], "confident", "P13 'GL0: Capacity Stall'"),
 "MI400_GL0_LFIFO_STALL":        (["TCPLatencyFIFOStallRate"], "confident", "P13 'GL0: Latency FIFO stall'"),
 "MI400_UTCL0_HIT":              (["UTCL0LookupHitRate"], "confident", "P14 'UTCL0: Requests/Hit/Miss'"),
 "MI400_UTCL0_LATENCY":          (["UTCL0LookupLatency"], "confident", "P14 'UTCL0: Lookup latency'"),
 # --- GL1
 "MI400_GL1A_ARB":               (["GL1AUtil"], "likely", "P14 'GL1: Arbitration Efficiency'"),
 "MI400_GL1C_MULTICAST":         (["GL1CReqRdMulticastBW"], "confident", "P22 multicast 事件族"),
 "MI400_GL1C_UNICAST":           (["GL1CReqRdUnicastBW"], "confident", "P22 unicast 事件族"),
 # --- GLARB
 "MI400_GLARBA_UTIL":            (["GLARBAUtil"], "confident", "GLARBA = Arbiter 侧"),
 "MI400_GLARBC_UTIL":            (["GLARBCUtil"], "confident", "GLARBC = Client 侧"),
 # --- GL2
 "MI400_GL2C_HIT":               (["GL2CLookupHitRate"], "confident", "P14 'GL2: Cache Performance (hit/miss)'"),
 "MI400_GL2C_BW":                (["GL2CRdReqBW", "GL2CWrReqBW"], "confident", "P14 'GL2: Cache Bandwidth'"),
 "MI400_GL2A_STALL":             (["GL2A_GL2C0ReqStallRate"], "likely", "P14 'GLARB-GL2: Interface Stalls'；4 个物理 channel 之一"),
 # --- EA
 "MI400_EA_DRAM_BW":             (["DRAMReadBW"], "confident", "P26 'GL2-EA HBM Bandwidth'"),
 "MI400_EA_STALL":               (["GCEA_SDP_DRAMStall"], "confident", "P14 'EA-Data Fabric Requests/stalls'"),
 # --- UTCL1
 "MI400_UTCL1_HIT":              (["UTCL1LookupHitRate"], "confident", "P14 'UTCL0-UTCL1 Interface'"),
 "MI400_UTCL1_LATENCY":          (["UTCL1RequestLatency"], "confident", "同上"),

 # ===== 第二批 =====
 # --- SPI 其余资源限制（P27 Resource Allocation 面板 8 项）
 "MI400_SPI_RESOURCE_VGPR_PRESSURE": (["SPIResourceAllocVGPRFullFailureRate"], "confident", "P27 '% VGPR pressure'"),
 "MI400_SPI_RESOURCE_BARRIER":   (["SPIResourceAllocBarrierFullFailureRate"], "confident", "P27 '% Barrier'"),
 "MI400_SPI_RESOURCE_BULKY":     (["SPIResourceAllocBulkyFullFailureRate"], "confident", "P27 '% Bulky'"),
 "MI400_SPI_RESOURCE_TEMP":      (["SPIResourceAllocTempSpaceFullFailureRate"], "confident", "P27 '% Temp'"),
 "MI400_SPI_RESOURCE_TG_LIMIT":  (["SPI_PERF_RA_TGLIM_CU_FULL_CSN"], "confident", "P27 '% tg_limit'；config 只有原始计数器"),
 "MI400_SPI_RESOURCE_WAVE_LIMIT":(["SPI_PERF_RA_WVLIM_STALL_CSN"], "confident", "P27 '% wave_limit'；同上"),
 "MI400_SPI_WG_CLUSTER_COMMIT":  (["SPI_PERF_CSN_WAVE_IN_FLIGHT", "SPI_PERF_CSN_WAVE"], "confident",
                                  "P27 'WG/Cluster/GOG commit latency'；CSN_WAVE_IN_FLIGHT 厂商原文 "
                                  "'waves in flight from ra_alloc to wavedone'，除以 wave 数即平均提交延迟"),
 # --- SQG / SQ 其余
 "MI400_SQG_WAVE_EXEC":          (["SQ_PERF_SEL_WAVE_CYCLES"], "likely", "P15 'Wave lifetime: Exec'"),
 "MI400_SQG_WAVE_OCCUPANCY":     (["SPIWaveOccupancyPerSE"], "likely", "P15 'Wave Stats: Wave Occupancy'；SPI 侧视角"),
 "MI400_SQG_WAVE_DIVERGENCE":    (["SP_PERF_SEL_VALU_EXEC_MASK_CHANGE"], "confident",
                                  "P15 'Wave Stats: Wave Divergence'；厂商原文 'EXEC change happens'，"
                                  "比 INSTS_VALU_EXEC_SKIPPED（仅 EXEC 全 0）更直接"),
 "MI400_SQG_VMEM_LOAD_LATENCY":  (["VMemLoadLatency"], "confident", "P15 'Memory Latency: VMEM (load/store)'"),
 "MI400_SQ_FLOP_IOP":            (["SQ_PERF_SEL_VALU_WMMA_FLOP_FP8"], "likely", "P16 FLOP/IOP 族；spec 侧是概括名，工具链侧按精度分开"),
 "MI400_SQ_VALU_STALL":          (["VALUIssueStallRate"], "confident", "P15 'Stalls: VALU issue stall'"),
 "MI400_SQ_VMEM_STALL":          (["VMEMIssueStallRate"], "confident", "P15 'Stalls: VMEM issue stall'"),
 "MI400_SQ_SALU_STALL":          (["SALUIssueStallRate"], "confident", "P15 'Stalls: SALU issue stall'"),
 # --- GL0 / LDS / UTCL0 其余
 "MI400_GL0_UTIL":               (["TX_PERF_SEL_VMW_VMW_BUSY"], "confident", "P13 'GL0: Utilization'"),
 "MI400_GL0_HIT_MISS":           (["TCPLookupHitRate", "TCPSectorLookupHitRate"], "confident", "P13 'GL0: Cache hit/miss'"),
 "MI400_GL0_GL1_BW":             (["GL0_GL1ReadBandwidth"], "confident", "P14 'GL0-GL1: Bandwidth'"),
 "MI400_GL0_GL1_STALL":          (["GL0_GL1RequestStall"], "confident", "P14 'GL0-GL1: Interface Stalls'"),
 "MI400_LDS_BANK_CONFLICT":      (["LDSBankConflictStallRate"], "confident", "P19 bank conflict 事件族"),
 "MI400_LDS_SEGMENT_CONFLICT":   (["LDSSegmentConflictStallRate"], "confident", "P13 'LDS: Bank Conflict and Segment Conflicts'"),
 "MI400_LDS_BW":                 (["LDSUtilizationLoad", "LDSUtilizationStore"], "confident", "P18 LDS bandwidth 事件族"),
 "MI400_UTCL0_HIT_MISS":         (["UTCL0LookupHitRate"], "confident", "P14 'UTCL0: Requests/Hit/Miss'"),
 "MI400_UTCL0_UTCL1_LATENCY":    (["UTCL1RequestLatency"], "likely", "P14 'UTCL0-UTCL1: Requests/Latency/Responses'"),
 "MI400_ADDRESSER_TENSOR_INSTR": (["TX_PERF_SEL_VCA_TENSOR_DMA_WAVEFRONT"], "confident", "P13 'VMEM Addresser: Instruction Dispatch'"),
 "MI400_ADDRESSER_ASYNC_BW":     (["TX_PERF_SEL_VCA_ASYNC_LOAD_BANDWIDTH_BYTES"], "confident", "P18 event 81 async load bandwidth"),
 # --- GL1A / GL1C 其余
 "MI400_GL1A_ARB_UTIL":          (["GL1AUtil"], "confident", "P14 'GL1: Arbitration Efficiency'"),
 "MI400_GL1A_ARB_LATENCY":       (["GL1CRetArbLatency"], "tentative", "spec 侧在 GL1A，工具链侧的延迟指标挂在 GL1C 返回仲裁"),
 "MI400_GL1A_ARB_STALL":         (["GL1ABusReqUtil"], "tentative", "config 无 GL1A 专门的 stall 派生指标"),
 "MI400_GL1C_UNICAST_UTIL":      (["GL1CUtil"], "likely", "P14 'GL1: Unicast/Multicast Tracking Performance'"),
 "MI400_GL1C_UNICAST_BW":        (["GL1CReqRdUnicastBW"], "confident", "P22 event 42/43"),
 "MI400_GL1C_UNICAST_OUT_OF_BUF":(["GL1CBufferFullStall"], "likely", "unicast tracker 270 buffers 耗尽"),
 "MI400_GL1C_MULTICAST_TIMEOUT": (["GL1C_PERF_SEL_REQ_MULTICAST_TIMEOUT0"], "confident", "P22 events 44–47（4 个 tracker）"),
 "MI400_GL1C_MULTICAST_LATE_ARRIVAL": (["GL1C_PERF_SEL_REQ_MULTICAST_TIMEOUT0",
                                       "GL1C_PERF_SEL_REQ_MULTICAST_TIMEOUT1",
                                       "GL1C_PERF_SEL_REQ_MULTICAST_TIMEOUT2",
                                       "GL1C_PERF_SEL_REQ_MULTICAST_TIMEOUT3"], "confident",
                                       "迟到 = 请求未在 multicast 窗口期内到达、晚于窗口需 retry = tracker 超时（P22 events 44–47）。"
                                       "**不是** EARLY_EXIT（那是 SPG 的 TDM early exit，另一回事）"),
 "MI400_GL1C_MULTICAST_BW":      (["GL1CReqRdMulticastBW"], "confident", "P22 event 40/41"),
 # --- GLARB
 "MI400_GLARBA_BW":              (["GLARBCReqBWRd", "GLARBCReqBWWr"], "tentative", "spec 在 A 侧，config 的 BW 指标在 C 侧"),
 "MI400_GLARBA_ARB_EFFICIENCY":  (["GLARBAUtil"], "confident", "GLARBA = Arbiter 侧"),
 "MI400_GLARBC_GL2_BW":          (["GLARBCReqBWRd"], "confident", "P14 'GLARB-GL2: Interface Bandwidth'"),
 "MI400_GLARBC_GL2_STALL":       (["GLARBCBufFullStall"], "confident", "P14 'GLARB-GL2: Interface Stalls'"),
 # --- GL2A / GL2C 其余
 "MI400_GL2A_ARB_UTIL":          (["GL2A_GL2C0ReqStallRate"], "tentative", "config 无 GL2A 利用率派生指标，只有分 channel 停顿率"),
 "MI400_GL2A_ARB_LATENCY":       (["GLARBC_GL2RdLatency"], "likely", "GLARB→GL2 读延迟"),
 "MI400_GL2A_ARB_STALL":         (["GL2A_GL2C0ReqStallRate"], "confident", "P14 'GLARB-GL2: Interface Stalls'"),
 "MI400_GL2C_UTIL":              (["GL2CUtil"], "confident", "P14 'GL2: Utilization'"),
 "MI400_GL2C_MISS":              (["GL2CReadLookupMissRate"], "confident", "P14 'GL2: Cache Performance'"),
 "MI400_GL2C_WB_INVAL":          (["GL2C_PERF_SEL_ALL_GCR_WB_WRITEBACK"], "confident", "P14 'GL2: Cache Maintenance (Writeback/Invalidate)'"),
 "MI400_GL2C_PIPELINE_STALL":    (["GL2CPipelineStall"], "confident", "P14 'GL2: Pipeline stalls and triage'"),
 "MI400_GL2C_ATOMIC":            (["GL2CAtomicReqBW"], "confident", "P14 'GL2: Request breakdown (Read/Write/Atomic)'"),
 "MI400_GL2C_EA_BW":             (["GL2C_EAHBMRdBW", "GL2C_EAHBMWrBW"], "confident", "P26 GL2-EA 带宽族"),
 # --- EA 其余
 "MI400_EA_REQ_BREAKDOWN":       (["DRAMReadBW", "GMIReadBW"], "confident", "P14 'EA: Request Breakdown'"),
 "MI400_EA_DF_REQ":              (["GCEAOutstandingDRAMReadReq"], "likely", "P14 'EA-Data Fabric Requests/stalls'"),
 "MI400_EA_DF_BW_PER_TARGET":    (["GL2C_EAHBMRdBW", "GL2C_EARemoteMemoryRdBW"], "confident", "P26 per-target 带宽（HBM/CPU/PCIE/RM_NODE/RM_MEM）"),
 "MI400_EA_GMI_BW":              (["GMIReadBW"], "confident", "P14 per-target 中的 GMI"),
 "MI400_EA_DRAM_STALL":          (["GCEA_SDP_DRAMStall"], "confident", "P14 'EA-Data Fabric Requests/stalls'"),
 "MI400_EA_OUTSTANDING":         (["GCEAOutstandingDRAMReadReq"], "confident", "在飞请求数"),
 # --- UTCL1 其余
 "MI400_UTCL1_REQ":              (["UTCL1LookupHitRate"], "likely", "P14 UTCL1 请求族；config 的派生指标已含 REQS 分母"),
 "MI400_UTCL1_STALL":            (["UTCL0ThrashStallRate"], "tentative", "spec 在 UTCL1，工具链侧的 thrash 停顿在 UTCL0"),
}

spec_ids = [c["id"] for b in spec["blocks"] for c in b.get("counters", [])]
print(f"pmc.json 计数器: {len(spec_ids)}    已建映射: {len(MAP)}")

rows, bad = [], []
for b in spec["blocks"]:
    for c in b.get("counters", []):
        sid = c["id"]
        if sid not in MAP:
            rows.append({"spec_id": sid, "spec_block": b["id"], "toolchain": [],
                         "confidence": "unmapped",
                         "basis": "未建立映射：spec 侧名称过于概括，或工具链侧需多个计数器组合"})
            continue
        names, conf, basis = MAP[sid]
        miss = [n for n in names if n not in cfg_names]
        if miss:
            bad.append((sid, miss))
        rows.append({"spec_id": sid, "spec_block": b["id"], "toolchain": names,
                     "confidence": conf, "basis": basis,
                     "in_mi450_map": all(n in mine for n in names)})

if bad:
    print("\n❌ 映射到不存在的名字：")
    for sid, miss in bad:
        print(f"   {sid} -> {miss}")
    sys.exit(1)

cnt = collections.Counter(r["confidence"] for r in rows)
print("confidence 分布:", dict(cnt))
print("已在 mi450 map 中:", sum(1 for r in rows if r.get("in_mi450_map")))

out = {
  "schema_version": 1,
  "id": "mi450-spec-to-toolchain",
  "note": ("data/pmc.json（MI400 Perfmon PDF，spec 侧，全部 unbound、event_name 为 null）与 "
           "data/mi450_bottleneck_pmc.json（gfx1250 config.yaml，工具链侧，全部 bound）之间的**人工**映射。"
           "confidence: confident=同名同义且有 Perfmon 页佐证；likely=概念对应但命名不同；"
           "tentative=只能大致对应，需上机核对；unmapped=spec 侧过于概括，无单一对应物。"
           "**这不是自动推断的结果，逐条可被推翻。**"),
  "confidence_levels": ["confident", "likely", "tentative", "unmapped"],
  "mappings": rows,
}
p = SKILL / "data" / "mi450_spec_to_toolchain.json"
p.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("wrote", p)
