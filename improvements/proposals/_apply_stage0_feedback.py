"""One-shot transform: apply mi350-bottleneck-pmc-stage0-feedback (A1, A3-A18) to the map data.

Reads the round-2 roll-ups directly (metric_verdicts_r2.md, stage0_counter_matrix_r2.csv) so verdict text is
copied, not retyped. Run from the workspace root. Idempotent only against the frozen baseline (it rewrites
fields from scratch). Kept next to the proposal as the audit trail of how the data file was changed.
"""
import csv
import json
import re
from pathlib import Path

WS = Path(__file__).resolve().parents[3]
DATA = WS / "MI_Kernel_Agent/skills/kernel-wiki/data/mi350_bottleneck_pmc.json"
R2 = "stage0_work/profile/round2"
MV = WS / R2 / "metric_verdicts_r2.md"
CM = WS / R2 / "stage0_counter_matrix_r2.csv"
RUN = "stage0-pmc-calib-20260928"

d = json.loads(DATA.read_text(encoding="utf-8"))
M = {m["id"]: m for m in d["metrics"]}
B = {b["id"]: b for b in d["bottlenecks"]}
P = {p["id"]: p for p in d["passes"]}


def ev(paths: str) -> list[str]:
    """'profile/X/report.md; profile/Y' -> workspace-relative paths."""
    return [("stage0_work/" + p.strip()) for p in paths.split(";") if p.strip()]


def drop_clamp(note: str) -> str:
    """Round-1 notes that asserted a 2^32 clamp were retracted (ERRATA E3 amendment); do not carry them."""
    parts = []
    for part in note.split(" | "):
        sents = [s for s in re.split(r"(?<=[.;])\s+", part) if "clamp" not in s.lower()]
        if sents:
            parts.append(" ".join(sents))
    return " | ".join(parts)


# ------------------------------------------------------------------ round-2 metric roll-up
r2 = {}
for line in MV.read_text(encoding="utf-8").splitlines():
    cells = [c.strip() for c in re.split(r"(?<!\\)\|", line)[1:-1]]
    if len(cells) == 4 and cells[0] in M:
        r2[cells[0]] = cells
assert set(r2) == set(M), set(M) ^ set(r2)

VOCAB = ("formula-ok", "formula-wrong", "untestable-here", "reference-only", "open")


def short(v: str) -> str:
    for k in VOCAB:
        if v.startswith(k):
            return k
    raise ValueError(v)


for mid, (_, v, e, note) in r2.items():
    m = M[mid]
    m["verdict"] = short(v)
    m["verdict_evidence"] = ev(e)
    m["verdict_note"] = note.replace("\\|", "|")

# ------------------------------------------------------------------ per-metric changes
GC = ("reference-only (GC-side proxy): rocprofv3 sees graphics-core PMC only; TCC_EA0_* are the L2->EA request side "
      "inside GC, not DRAM-controller or fabric counters (ERRATA E2). Use for A/B direction only.")
for mid in ("l2_fabric_read_bw", "l2_fabric_write_bw", "hbm_read_bw", "remote_read_bw", "dram_read_frac",
            "dram_write_frac", "fabric_read_latency", "hbm_read_stall", "fabric_read_stall"):
    M[mid]["verdict"] = "reference-only"
    M[mid]["verdict_evidence"] = M[mid]["verdict_evidence"] + ["stage0_work/ERRATA_round1.md"]
    M[mid]["caveat"] = GC + (" " + M[mid]["caveat"] if M[mid].get("caveat") else "")

M["l2_fabric_read_bw"]["caveat"] += (" The 32B term is 0 on this node (TCC_EA0_RDREQ_32B never emitted); the 64B term "
                                     "was not provoked (not-exercised); R128 = lines exactly (L6 K1).")
M["hbm_read_bw"]["name"] = "Read Bandwidth - DRAM-home (GC-side proxy)"
M["hbm_read_bw"]["caveat"] += (" DRAM-home reads; whether MALL hits are included is unverified (L6 K3 unresolved); "
                               "remote (GMI) reads are excluded.")
M["dram_read_frac"]["caveat"] = M["dram_read_frac"]["caveat"].replace(
    "gfx950 grouping policy", "DRAM-home share; remote reads excluded; MALL accounting unverified (L6 K3). gfx950 grouping policy")

# A11: valu_coissue -> MFMA+VALU co-issue; VALU2 kept as a separate dual-issue metric
old = dict(M["valu_coissue"])
M["valu_coissue"].update({
    "name": "MFMA+VALU co-issue share of MFMA busy cycles",
    "formula": "100 * SQ_VALU_MFMA_COEXEC_CYCLES / SQ_VALU_MFMA_BUSY_CYCLES",
    "counters": ["SQ_VALU_MFMA_COEXEC_CYCLES", "SQ_VALU_MFMA_BUSY_CYCLES"],
    "same_pass": True,
    "source": f"{RUN}:R2-co",
    "verdict": "formula-ok",
    "verdict_r2": "untestable-here",
    "verdict_evidence": [f"{R2}/R2-co/report.md", f"{R2}/metric_verdicts_r2.md", "stage0_work/ERRATA_round1.md"],
    "correction": ("Replaced 100*SQ_ACTIVE_INST_VALU2/(SQ_ACTIVE_INST_VALU-SQ_ACTIVE_INST_VALU2) (untestable-here for "
                   "MFMA+VALU: VALU2 does not count same-wave MFMA+VALU, R2co.14=V0; cross-wave not established, "
                   "R2co.16=W2) with 100*COEXEC/BUSY, which passes R2co.M.2 a-d (floors 0, COEXEC subset of BUSY, "
                   "linear in k with u=0.998, plateau <=100, S16/S32 ratio 1.999). The old formula is kept as "
                   "valu_dual_issue."),
    "caveat": ("Validated with v_fma_f32 as the co-issued VALU only; whether packed/DOT/DLops/v_accvgpr_* count as "
               "'normal VALU' (perfmon #95) is open. 16x16 MFMA shapes plateau lower than 32x32 (S16 u~0.5 vs S32 "
               "u~0.998; plateau share of BUSY 49% vs 69%) and COEXEC drops beyond the knee - compare within one "
               "MFMA shape, A/B only."),
})
M["valu_coissue"].pop("verdict_note", None)
dual = {
    "id": "valu_dual_issue",
    "name": "VALU+VALU dual-issue efficiency (SQ_ACTIVE_INST_VALU2)",
    "formula": old["formula"],
    "unit": "%",
    "counters": old["counters"],
    "same_pass": True,
    "source": old["source"],
    "verdict": "open",
    "verdict_evidence": [f"{R2}/R2-co/report.md", f"{R2}/stage0_counter_matrix_r2.csv"],
    "verdict_note": ("Counter SQ_ACTIVE_INST_VALU2 confirmed as a VALU+VALU dual-issue counter (R2-co X_B1 alive at "
                     "2 waves/SIMD). The ratio as a dual-issue efficiency was not calibrated against a known "
                     "dual-issue fraction in round 1 or 2, so the formula stays open. It is not an MFMA+VALU "
                     "co-issue measure (use valu_coissue)."),
}
d["metrics"].insert(d["metrics"].index(M["valu_coissue"]) + 1, dual)
M["valu_dual_issue"] = dual

# A16: lds_bank_conflict_rate
M["lds_bank_conflict_rate"].update({
    "formula": "3.125 * SQ_LDS_BANK_CONFLICT / (SQ_LDS_IDX_ACTIVE - SQ_LDS_BANK_CONFLICT - 2 * SQ_INSTS_FLAT_FLATSEG)",
    "unit": "% of the b32 worst case",
    "counters": ["SQ_LDS_BANK_CONFLICT", "SQ_LDS_IDX_ACTIVE", "SQ_INSTS_FLAT_FLATSEG"],
    "same_pass": True,
    "source": f"{RUN}:R2-lds",
    "verdict": "formula-ok",
    "verdict_r2": "formula-wrong",
    "verdict_evidence": [f"{R2}/R2-lds/report.md", f"{R2}/metric_verdicts_r2.md", "stage0_work/ERRATA_round1.md"],
    "correction": ("Denominator changed from (IDX - BANK) to (IDX - BANK - 2*SQ_INSTS_FLAT_FLATSEG): every flat_* "
                   "instruction (to global or the LDS aperture) adds 2 IDX with BANK 0, so flat traffic diluted the "
                   "rate (48.4375 vs 96.875 on the u9 A/B pair); the corrected form restores 96.875 exactly (both "
                   "geometries; fl32 cross-check). Source was rocprof-compute:1200_local_data_share_lds."),
    "caveat": ("3.125 = 100*c0_rd32/64 = '% of the b32 worst case' (ISA p.104 endpoints 2..64 cycles; ISA p.103: 64 "
               "banks) - not 100/32 banks. Per-width maximum = 3.125*(64-c0)/c0 with conflict-free cost c0 = rd32 2, "
               "rd64 2, rd128 4, wr32 2, wr64 4, wr128 8, add32 2 (human-confirmed design property): rd32/rd64/wr32/"
               "add32 96.9, rd128/wr64 46.9, wr128 21.9. Compare within one access width. read2 executes as two b32 "
               "passes (max 46.9). The FLAT charge was measured for dword flat_load/flat_store only; other FLAT "
               "widths and flat atomics are untested. SQ_INSTS_FLAT is not a substitute (it also counts global_*, "
               "which add 0 IDX)."),
})
M["lds_bank_conflict_rate"].pop("verdict_note", None)

# A3: spi_res_stall scope
M["spi_res_stall"].update({
    "formula": "100 * SPI_RA_RES_STALL_CSN / (GRBM_SPI_BUSY_PER_XCD * num_xcd)",
    "verdict": "formula-ok",
    "verdict_r2": "formula-wrong",
    "verdict_evidence": ["stage0_work/profile/L3-occ/report.md", f"{R2}/metric_verdicts_r2.md"],
    "correction": ("Denominator scope changed from per-SE (GRBM_SPI_BUSY_PER_XCD * se_per_gpu, /32 on MI355X SPX) to "
                   "per-XCC (* num_xcd): SPI_RA_RES_STALL_CSN counts per-XCC cycles (8 instances). L3.p7.1 on fully "
                   "starved kernels: /32 gives 24.4-24.9%, /8 gives 97.6-99.8% (serial arm 99.77-99.78%); never-"
                   "starved kernels 0.00% (L3.p7.2)."),
    "caveat": ("Verified in SPX only (num_xcd = 8) on full-GPU starved launches; other partition modes not measured. "
               "CSN = configured SPI pipe (CS0 on every stage-0 kernel). RES > 0 iff some *_FULL counter > 0 "
               "(logical OR, L3.p7.4)."),
})
M["spi_res_stall"].pop("verdict_note", None)
M["spi_scratch_stall"]["caveat"] = (
    "untestable-here: no scratch throttle was provoked (default env and HSA_SCRATCH_SINGLE_LIMIT env). Formula kept "
    "as rocprof-compute writes it; its per-SE denominator has the same shape that was wrong for SPI_RA_RES_STALL_CSN, "
    "and the scope of SPI_RA_TMP_STALL_CSN is not measured.")

# A4: wave_quantization
M["wave_quantization"].update({
    "formula": ("frac( ceil(Grid_Size / Workgroup_Size) / (cu_per_gpu * wg_per_cu) ), wg_per_cu from occ_limit_regs "
                "and the per-workgroup LDS allocation (static LDS from the code object + dynamic LDS bytes from the "
                "launch arguments)"),
    "trace": ["Grid_Size", "Workgroup_Size", "VGPR_Count", "Accum_VGPR_Count"],
    "verdict": "open",
    "verdict_r2": "formula-wrong",
    "verdict_evidence": ["stage0_work/profile/L5-grid/report.md", f"{R2}/R2-lds/report.md", f"{R2}/metric_verdicts_r2.md"],
    "correction": ("LDS input moved off the trace: the old field LDS_Per_Workgroup is not a rocprofv3 column, and "
                   "rocprofv3 1.1.0 LDS_Block_Size reports static LDS only (0 for dynamic-LDS kernels, L5 grid.61; "
                   "65536 raw without the +32 KiB dynamic pad, R2-lds u8.0). The replacement input (code object + "
                   "launch args) has not been re-run against the L5 oracle, so the verdict stays open."),
    "caveat": ("The fill rule itself matched the oracle on all 17 L5 points (grid.60/62). 0 is ambiguous: perfect "
               "fill and an empty tail both give frac() = 0."),
})
M["wave_quantization"].pop("verdict_note", None)

# A5: trace-field users
M["occ_limit_regs"].update({
    "formula": ("min(8, floor(512 / align8(2 * (VGPR_Count + Accum_VGPR_Count))))  - rocprofv3 1.1.0 trace feed; "
                "equivalently min(8, floor(512 / align8(align4(ArchVGPR) + AGPR))) from the code object"),
    "trace": ["VGPR_Count", "Accum_VGPR_Count"],
    "caveat": ("Arch VGPR and AGPR share one pool (<=512/wave, <=256 each, granule 8; ISA p.20-21 §3.6.4). The "
               "rocprofv3 1.1.0 trace reports that pool halved: VGPR_Count = align8(align4(Arch)+AGPR)/2, "
               "Accum_VGPR_Count = 0, so the raw feed needs x2 (code-object .vgpr_count = 2x trace VGPR_Count); "
               "L3.p9.4 corrected feed reproduces 12/12 points. SGPR is a separate resource (16-102/wave in units "
               "of 16, ISA p.20 §3.6.2) not covered by this formula; stage 0 observed hardware occupancy 6 at 108 "
               "SGPRs where the compiler remark said 7 (observation, not a budget). Prefer the compiler's "
               "'Occupancy [waves/SIMD]' remark and check SGPR separately."),
    "correction": ("Was min(8, floor(512/(alloc(Arch_VGPR)+alloc(Accum_VGPR)))) with rocprof-compute field names; "
                   "separate granulation is wrong (v68a4 -> 7, not 6) and the trace values are halved (L3 §10 items "
                   "1-2)."),
})
M["scratch_spill"].update({"formula": "Scratch_Size > 0  (bytes per lane)", "trace": ["Scratch_Size"]})

# A10: lds_dma_waves
M["lds_dma_waves"].update({
    "name": "Loads returning to LDS (direct global->LDS), buffer + global forms",
    "formula": ("TA_BUFFER_READ_LDS_WAVEFRONTS_sum + TA_FLAT_READ_LDS_WAVEFRONTS_sum  (> 0 means a direct-to-LDS "
                "path engaged; buffer_load ... lds counts in BUFFER, global_load_lds in FLAT - report both terms)"),
    "counters": ["TA_BUFFER_READ_LDS_WAVEFRONTS_sum", "TA_FLAT_READ_LDS_WAVEFRONTS_sum"],
    "same_pass": True,
    "correction": ("Added the FLAT term: global_load_lds_dwordx4 adds 0 to TA_BUFFER_READ_LDS_WAVEFRONTS and exactly "
                   "WvN (524,288) to TA_FLAT_READ_LDS_WAVEFRONTS (L6.ldsf.1/.2, serial-confirmed). Each term counts "
                   "one per wave-instruction, size-independent."),
    "source": "rocm-mi350-counters",
})

# A7 / K4 / others: notes on unchanged formulas
M["cu_util"]["caveat"] = ("SQ_BUSY_CU_CYCLES is Σ-over-SIMD quad-cycles, residency-based (L5 semantic-note); the "
                          "ratio equals CU utilisation exactly at 4 waves per CU and scales with the resident-wave "
                          "count otherwise. GUI has an ~7 µs tail past dispatch end: correct very short (≲50 µs) "
                          "dispatches.")
M["ipc"]["caveat"] = ("Instructions per Σ-SIMD quad-cycle (SQ_BUSY_CU_CYCLES semantics, L5); equals inst/CU-cycle "
                      "only at 4 waves per CU. SQ_INSTS counts s_waitcnt and s_nop.")
M["valu_non_mfma_per_mfma"]["caveat"] = ("SQ_INSTS_VALU includes MFMA (measured, L1 K5). The MX-scale ld_scale "
                                         "prefix word is counted by none of SQ_INSTS / SQ_INSTS_VALU / SQ_INSTS_MFMA "
                                         "(L1.p9.2) - no halving on MX kernels. Compare A/B, not absolute.")
M["mfma_f8_flops"]["caveat"] = ("MX-scale f8f6f4 with any fp8 operand counts in MOPS_F8 (L1.p6.2/p8.1); no MX "
                                "exclusion needed. Classical fp8_fp8 opcodes reach only half the f8f6f4 peak (L1.p5.4).")
M["kernel_ns"]["caveat"] = ("Concurrent rocprofv3 sessions on one node corrupt kernel_ns and SQ counters (C-xgpu O4): "
                            "one profiler session per node.")
M["lds_latency"]["caveat"] = ("SQ_INSTS_LDS does not include flat-to-LDS loads on rocprofv3 1.1.0 / gfx950 (R2-lds "
                              "u9.5), although the `-L` text says 'including FLAT'. SQ_INST_LEVEL_LDS_ACCUM needs "
                              "`-E extra_counters.yaml`.")
M["wave_occupancy"]["caveat"] += " Needs `-E extra_counters.yaml` (the _ACCUM name is silently dropped otherwise)."
UNT = "untestable-here (kept formula): "
M["vmem_latency"]["caveat"] = UNT + ("the L4 in-kernel timer reference carries a +60 clk/hop overhead, so the band "
                                     "test was inconclusive; area semantics, HIGH_RES per-cycle unit and tier "
                                     "ordering are confirmed. Not formula-wrong. Needs `-E extra_counters.yaml`.")
for mid in ("wave_dep_wait", "wave_issue_wait", "wave_active"):
    M[mid]["caveat"] = UNT + ("the L4 premise that one wave saturates its SIMD was refuted (ACTIVE/WAVE 0.66-0.73 "
                              "on VALU), so no calibrated band exists; counter units (quad-cycles) are confirmed. Not "
                              "formula-wrong.")
M["host_gap"]["caveat"] = "Host-side metric; not a PMC calibration concern (untestable-here in stage 0)."
M["spi_vgpr_starved"]["caveat"] = M["spi_vgpr_starved"]["caveat"] + " Map factor 100 confirmed (r_simd ≈ 8, L3)."
M["spi_lds_starved"]["caveat"] = "Map factor 400 confirmed (r_lds ≈ 2 per SE-cycle, L3.p5.4). CSN = configured SPI pipe."

# ------------------------------------------------------------------ counters
C = d["counters"]
C["SQ_VALU_MFMA_COEXEC_CYCLES"] = {"block": "SQ"}
C["SQ_INSTS_FLAT_FLATSEG"] = {"block": "SQ"}
C["TA_FLAT_READ_LDS_WAVEFRONTS"] = {"block": "TA"}
C["TA_FLAT_READ_LDS_WAVEFRONTS_sum"] = {"expression": "reduce(TA_FLAT_READ_LDS_WAVEFRONTS,sum)"}
d["counters"] = dict(sorted(C.items()))
C = d["counters"]

rows = list(csv.DictReader(CM.open(encoding="utf-8")))
for r in rows:
    n = r["counter"]
    if n not in C:
        continue  # e.g. SQ_INSTS_FLAT_NO_LDS: functional, no map formula uses it
    C[n]["verdict"] = r["verdict"]
    C[n]["verdict_evidence"] = ev(r["evidence_path"])
    C[n]["verdict_note"] = drop_clamp(r["note"])
C["SQ_VALU_MFMA_BUSY_CYCLES"]["verdict_note"] = (  # matrix note is mostly about the retracted premise; restate
    "Per dispatch BUSY = k*INSTS_MFMA with k in {8,16,32,64} per ISA p.51 Table 28 (0 anomalies in 1,912 rows; L1 "
    "p1_B reads 2^33 in a single dispatch with INSTS_MFMA = 2^28). R2-co confirms BUSY = c_m*INSTS_MFMA, independent "
    "of the co-issued VALU count (R2co.4/4b/4c). The round-1 'broken' verdict is superseded (ERRATA E3 amendment); "
    "unit = cycles.")
C["TA_FLAT_READ_LDS_WAVEFRONTS_sum"].update({
    "verdict": "confirmed",
    "verdict_evidence": ["stage0_work/profile/L6-mem/report.md"],
    "verdict_note": ("Not a row of the round-2 matrix; L6 lane table: confirmed as the global_load_lds counter "
                     "(= WvN, L6.ldsf.2 record 1.0, serial-identical)."),
})
C["SQ_INSTS_LDS"]["verdict_note"] += (" | R2-lds u9.5: flat-to-LDS loads add 0 to SQ_INSTS_LDS on rocprofv3 1.1.0 / "
                                      "gfx950 (the `-L` text 'including FLAT' is refuted for flat-to-LDS).")

# ------------------------------------------------------------------ passes (A11/A16/A10)
d["passes"].insert(d["passes"].index(P["pipe-lds"]) + 1, {
    "id": "pipe-lds-rate", "group": "pipeline",
    "purpose": "LDS bank-conflict rate with the FLAT correction (IDX, BANK, FLATSEG in one replay)",
    "counters": ["SQ_INSTS_LDS", "SQ_WAVES", "SQ_LDS_IDX_ACTIVE", "SQ_LDS_BANK_CONFLICT", "SQ_INSTS_FLAT_FLATSEG",
                 "GRBM_GUI_ACTIVE"],
    "validated_as": "subset of stage0_work/design/round2/R2-lds/pmc.txt line 1 (REF); SQ_INSTS_FLAT and SQ_INSTS_FLAT_NO_LDS dropped (no map formula uses them)",
})
d["passes"].insert(d["passes"].index(P["mem-coalesce"]) + 1, {
    "id": "mem-lds-dma", "group": "memory",
    "purpose": "direct global->LDS loads, buffer and global forms",
    "counters": ["TA_BUFFER_READ_LDS_WAVEFRONTS_sum", "TA_FLAT_READ_LDS_WAVEFRONTS_sum", "SQ_INSTS_VMEM_RD",
                 "SQ_INSTS_LDS", "SQ_WAVES", "GRBM_GUI_ACTIVE"],
    "validated_as": "stage0_work/design/L6-mem/pmc.txt line 6 (verbatim)",
})
d["passes"].append({
    "id": "compute-coissue", "group": "compute",
    "purpose": "MFMA+VALU co-issue (COEXEC/BUSY) and VALU+VALU dual issue (VALU2/ACTIVE_VALU)",
    "counters": ["SQ_VALU_MFMA_COEXEC_CYCLES", "SQ_VALU_MFMA_BUSY_CYCLES", "SQ_ACTIVE_INST_VALU2",
                 "SQ_ACTIVE_INST_VALU", "SQ_INSTS_VALU", "SQ_INSTS_MFMA", "GRBM_GUI_ACTIVE"],
    "validated_as": "subset of stage0_work/design/round2/R2-co/pmc.txt line 1 (P1); GRBM_COUNT dropped (not a map counter)",
})
for pid in list(P):
    P[pid]["validated_as"] = "stage0 L7 single-replay-ok (stage0_work/profile/pass_verdicts.md)"
for p in d["passes"]:  # key order: id, group, purpose, counters, validated_as
    va = p.pop("validated_as")
    p["validated_as"] = va
P["compute-mix"]["purpose"] = "MFMA dtype mix (detect fp8 emulation), transcendental/scalar overhead, VALU2"

B["compute-bound"]["passes"].append("compute-coissue")
B["compute-bound"]["secondary_metrics"].insert(B["compute-bound"]["secondary_metrics"].index("valu_coissue") + 1,
                                               "valu_dual_issue")
B["dtype-emulation"]["passes"].append("compute-coissue")
B["dtype-emulation"]["secondary_metrics"].insert(1, "valu_dual_issue")
B["pipeline-stalls"]["passes"].insert(B["pipeline-stalls"]["passes"].index("pipe-lds") + 1, "pipe-lds-rate")
B["memory-bound"]["passes"].insert(B["memory-bound"]["passes"].index("mem-coalesce") + 1, "mem-lds-dma")

# ------------------------------------------------------------------ bottleneck text touching changed facts
mb = B["memory-bound"]
mb["gfx950_note"] = mb["gfx950_note"].replace(
    "直写 LDS 看 TA_BUFFER_READ_LDS_WAVEFRONTS_sum > 0。",
    "直写 LDS：buffer_load…lds 看 TA_BUFFER_READ_LDS_WAVEFRONTS_sum > 0，global_load_lds 看 TA_FLAT_READ_LDS_WAVEFRONTS_sum > 0（stage-0 L6）。"
    "TCC_EA0_RDREQ_DRAM_sum 是 GC 侧请求计数（参考用）。")
mb["pmc_blind"] = ("rocprofv3 只能看到图形核心（GC）侧 PMC：TCC_EA0_* 是 GC 内 L2→EA 的请求侧，不是 DRAM 控制器或 fabric 计数器；"
                   "所有 DRAM/fabric 派生指标都是 GC-side proxy，仅供参考（ERRATA E2），带宽结论以计时 A/B 为准。" + mb["pmc_blind"])
mb["confirm"] = mb["confirm"] + "（均为 GC-side proxy，仅作参考）"
cb = B["compute-bound"]
cb["gfx950_note"] = ("MX-scale f8f6f4：任一操作数为 fp8 即计入 MOPS_F8，fp6/fp4 计入 MOPS_F6F4；ld_scale 前缀字不计入 "
                     "SQ_INSTS/VALU/MFMA（stage-0 L1）。MFMA+VALU co-issue 看 SQ_VALU_MFMA_COEXEC_CYCLES；"
                     "SQ_ACTIVE_INST_VALU2 只数 VALU+VALU（stage-0 R2-co）。gfx950 没有 2-SM MMA / TMEM 对应物。")
rp = B["register-pressure"]
rp["confirm"] = rp["confirm"].replace("Scratch_Per_Workitem", "Scratch_Size")
rp["gfx950_note"] = ("CDNA4 上 ArchVGPR 与 AGPR 共用一个池（每 wave ≤512，粒度 8）：waves = min(8, floor(512/align8(ArchVGPR+AGPR)))；"
                     "rocprofv3 1.1.0 kernel-trace 的 VGPR_Count 是该池的一半，需 ×2。SGPR 是独立资源（每 wave 16–102，单位 16），"
                     "可单独限制 occupancy。把累加器挪到 AGPR 不能提高 occupancy，AGPR 不是 TMEM 的对应物。")
rp["pmc_blind"] = rp["pmc_blind"].replace("不是 ELF 或 profiler 的 VGPR 列。",
                                          "不是 ELF 或 profiler 的 VGPR 列（trace VGPR_Count 需 ×2，见 occ_limit_regs）。")
for r in d["triage"]["rules"]:
    if r["if"].startswith("l2_fabric_read_bw"):
        r["if"] += " (GC-side proxy, reference only — confirm with timing A/B)"
d["triage"]["always"] = ("rocprofv3 --kernel-trace (T0: timing, grid, VGPR/AGPR/SGPR/LDS/scratch — costs no PMC slot; "
                         "LDS_Block_Size is static LDS only)")

# ------------------------------------------------------------------ top-level status blocks
d["evidence_status"] = {
    "counter_names": d["evidence_status"]["counter_names"],
    "metric_formulas": ("source-reported where source=rocprof-compute:<panel>; measured where "
                        f"source={RUN}:<lane> (formula derived and checked in that lane); inferred where source=inferred. "
                        "Every metric carries `verdict` (formula-ok | formula-wrong | untestable-here | reference-only | "
                        "open) for its CURRENT formula plus `verdict_evidence`; `verdict_r2` records the round-2 roll-up "
                        "verdict of the formula it replaced when a `correction` was applied."),
    "counter_verdicts": (f"per-counter `verdict` copied from stage0_work/profile/round2/stage0_counter_matrix_r2.csv "
                         "(confirmed | functional | semantic-note | not-exercised, optionally qualified 'GC-side request "
                         "count'). Raw counters listed only as the base of a _sum/_ACCUM carry no verdict of their own."),
    "gc_scope": ("rocprofv3 sees graphics-core (GC) PMC only. TCC_EA0_* are the L2->EA request side inside GC; every "
                 "DRAM/fabric-derived metric is reference-only (GC-side proxy) (stage0_work/ERRATA_round1.md E2)."),
    "bottleneck_mapping": d["evidence_status"]["bottleneck_mapping"],
    "pass_grouping": ("measured: the 14 original passes were accepted single-replay by rocprofv3 1.1.0 on MI355X "
                      "(passes_written == pmc_lines, no MISSING_COUNTER, stage0_work/profile/pass_verdicts.md). "
                      "compute-coissue, pipe-lds-rate and mem-lds-dma are subsets of pmc lines captured in stage-0 "
                      "rounds 1-2 (see each pass's `validated_as`); they were not replayed as map passes themselves."),
    "runtime_binding": (f"verified on MI355X job 7272, rocprofv3 1.1.0, ROCm 7.2.4 container, run {RUN} rounds 1-2 "
                        "(70/70 map counters captured in round 1; SQ_VALU_MFMA_COEXEC_CYCLES and SQ_INSTS_FLAT_FLATSEG "
                        "in round 2). Scope: that node and toolchain; re-run `rocprofv3 -L` and --check-avail elsewhere."),
    "collection_caveats": [
        "One rocprofv3 session per node: concurrent sessions (even on different GPUs) corrupt SQ counters and kernel_ns (C-xgpu O4; MI_Kernel_Agent/evidence/runs/stage0-pmc-calib-20260928/checkpoints/C-xgpu.md).",
        "`*_ACCUM` names are collected only with `rocprofv3 -E extra_counters.yaml` (references/mi350-pmc-passes/extra_counters.yaml); without it rocprofv3 1.1.0 silently drops them (rc=0, no row).",
        "SQ_INSTS_LDS does not include flat-to-LDS loads (R2-lds u9.5), despite the `-L` text 'including FLAT'.",
        "MX-scale f8f6f4 MFMA with any fp8 operand counts in SQ_INSTS_VALU_MFMA_MOPS_F8; the ld_scale prefix is invisible to SQ_INSTS/VALU/MFMA (L1).",
        "GRBM_GUI_ACTIVE and GRBM_SPI_BUSY from rocprofv3 are summed over all XCDs including idle ones; normalise per XCD before use (L5 K4, L3 p7s).",
        "Kernel-trace LDS_Block_Size reports static LDS only; dynamic LDS is not visible there (L5 grid.61, R2-lds u8.0).",
    ],
}
rv = d["runtime_variables"]
rv["GRBM_GUI_ACTIVE_PER_XCD"] = ("GRBM_GUI_ACTIVE / num_xcd; in SPX = raw / 8. Raw GRBM_GUI_ACTIVE from rocprofv3 is "
                                 "the sum over all 8 XCDs including idle ones (L5 K4, any grid size); raw/8 equals "
                                 "rocprofv3's reduce(.,max) exactly. GRBM ticks at ~2.40-2.44 GHz per XCD, close to "
                                 "but not sclk - do not convert to time with max_sclk.")
rv["GRBM_SPI_BUSY_PER_XCD"] = ("GRBM_SPI_BUSY / num_xcd; in SPX = raw / 8 (raw is summed over XCDs; SPI_BUSY/GUI "
                               "staircase = active XCDs / 8, L3 p7s).")
rv["kernel_ns"] = "End_Timestamp - Start_Timestamp from --kernel-trace (one rocprofv3 session per node)."
d["trace_fields"] = {
    "note": ("rocprofv3 1.1.0 --kernel-trace CSV column names (MI355X, stage-0). VGPR_Count is the combined Arch "
             "VGPR + AGPR allocation halved: VGPR_Count = align8(align4(ArchVGPR)+AGPR)/2 and Accum_VGPR_Count = 0 on "
             "every measured kernel, so occupancy needs 2*(VGPR_Count+Accum_VGPR_Count) (= code-object .vgpr_count; "
             "L3 §10). SGPR_Count = align16(SGPRs). LDS_Block_Size = static LDS bytes only - dynamic LDS is not "
             "included (0 for dynamic-only kernels, L5; 65536 without the +32 KiB pad, R2-lds). Scratch_Size = bytes "
             "per lane. Other rocprofv3 versions may spell columns differently; check the CSV header."),
    "fields": ["Start_Timestamp", "End_Timestamp", "Grid_Size", "Workgroup_Size", "VGPR_Count", "Accum_VGPR_Count",
               "SGPR_Count", "LDS_Block_Size", "Scratch_Size"],
}
d["block_budget"]["accumulate_rule"] += (" Confirmed on rocprofv3 1.1.0 / MI355X (stage-0 L7): the block-budget model "
                                         "and the _ACCUM slot convention hold; _ACCUM names need `-E extra_counters.yaml`.")
d["sources"].append({
    "id": "stage0-pmc-calib",
    "title": f"Stage-0 PMC calibration run {RUN}, rounds 1-2 (MI355X job 7272, rocprofv3 1.1.0, ROCm 7.2.4) — internal",
    "url": "MI_Kernel_Agent/evidence/runs/stage0-pmc-calib-20260928/checkpoints/S0-done.md",
})

DATA.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
print("ok", len(d["metrics"]), "metrics", len(d["passes"]), "passes", len(d["counters"]), "counters")
