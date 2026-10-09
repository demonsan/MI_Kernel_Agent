"""MI350 bottleneck -> PMC map: data invariants, pass budgets, rendering, query paths."""
import collections
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import bottleneck_pmc as bp  # noqa: E402
from lib.wiki_core import build_index_from_pack, load_pack  # noqa: E402

KERNELWIKI_PATTERNS = {
    "pattern-low-sm-utilization", "pattern-memory-bound", "pattern-moe-load-imbalance",
    "pattern-compute-bound", "pattern-pipeline-stalls", "pattern-register-pressure",
    "pattern-tail-effect",
}


class TestBottleneckPmc(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = bp.load_data(ROOT)

    def test_check_is_clean(self):
        # Covers: every counter known, same-pass ratios satisfiable, block budgets,
        # one *_ACCUM per pass, rendered outputs current, manifest registration.
        self.assertEqual(bp.check(ROOT, self.data), [])

    def test_every_kernelwiki_pattern_is_retargeted(self):
        got = {b["kernelwiki"] for b in self.data["bottlenecks"] if b.get("kernelwiki")}
        self.assertEqual(got, KERNELWIKI_PATTERNS)

    def test_budget_rejects_overfull_pass(self):
        d = json.loads(json.dumps(self.data))
        d["passes"][0]["counters"] = ["TCC_HIT_sum", "TCC_MISS_sum", "TCC_REQ_sum", "TCC_BUSY_sum", "TCC_EA0_RDREQ_sum"]
        errs = [e for e in bp.check(ROOT, d) if "budget" in e]
        self.assertTrue(errs, "5 TCC counters must exceed the gfx950 TCC budget of 4")

    def test_accum_rules(self):
        d = json.loads(json.dumps(self.data))
        d["passes"][0]["counters"] = ["SQ_LEVEL_WAVES_ACCUM", "SQ_INST_LEVEL_LDS_ACCUM"]
        self.assertTrue(any("more than one *_ACCUM" in e for e in bp.check(ROOT, d)))
        self.assertEqual(bp.slot_usage(self.data, ["SQ_LEVEL_WAVES_ACCUM"]), {"SQ": 2})

    def test_same_pass_ratio_detected(self):
        d = json.loads(json.dumps(self.data))
        for p in d["passes"]:
            p["counters"] = [c for c in p["counters"] if c != "TCC_EA0_RDREQ_DRAM_sum"]
        d["passes"].append({"id": "x", "group": "memory", "purpose": "x", "counters": ["TCC_EA0_RDREQ_DRAM_sum"]})
        self.assertTrue(any("dram_read_frac" in e for e in bp.check(ROOT, d)))

    def test_every_metric_has_a_stage0_verdict(self):
        for m in self.data["metrics"]:
            with self.subTest(m=m["id"]):
                self.assertIn(m.get("verdict"), bp.METRIC_VERDICTS)
                self.assertTrue(m.get("verdict_evidence"))
        d = json.loads(json.dumps(self.data))
        d["metrics"][0]["verdict"] = "fine"
        self.assertTrue(any("verdict 'fine'" in e for e in bp.check(ROOT, d)))
        d = json.loads(json.dumps(self.data))
        d["counters"]["SQ_INSTS_FLAT_FLATSEG"].pop("verdict")
        self.assertTrue(any("SQ_INSTS_FLAT_FLATSEG" in e and "verdict" in e for e in bp.check(ROOT, d)))

    def test_stage0_formula_changes(self):
        m = bp._idx(self.data["metrics"])
        self.assertEqual(m["valu_coissue"]["formula"], "100 * SQ_VALU_MFMA_COEXEC_CYCLES / SQ_VALU_MFMA_BUSY_CYCLES")
        self.assertIn("SQ_ACTIVE_INST_VALU2", m["valu_dual_issue"]["formula"])
        self.assertEqual(m["lds_bank_conflict_rate"]["formula"],
                         "3.125 * SQ_LDS_BANK_CONFLICT / (SQ_LDS_IDX_ACTIVE - SQ_LDS_BANK_CONFLICT - 2 * SQ_INSTS_FLAT_FLATSEG)")
        self.assertIn("num_xcd", m["spi_res_stall"]["formula"])
        self.assertIn("TA_FLAT_READ_LDS_WAVEFRONTS_sum", m["lds_dma_waves"]["counters"])
        for mid in ("hbm_read_bw", "dram_read_frac", "dram_write_frac", "remote_read_bw", "fabric_read_stall",
                    "hbm_read_stall", "fabric_read_latency", "l2_fabric_read_bw", "l2_fabric_write_bw"):
            self.assertEqual(m[mid]["verdict"], "reference-only", mid)
        for mid in ("vmem_latency", "wave_dep_wait", "wave_issue_wait", "wave_active"):
            self.assertEqual(m[mid]["verdict"], "untestable-here", mid)
        self.assertEqual(m["wave_quantization"]["verdict_r2"], "formula-wrong")
        self.assertNotIn("LDS_Block_Size", m["wave_quantization"].get("trace", []))

    def test_no_clamp_claim_anywhere(self):
        # ERRATA E3 amendment: the 2^32 clamp premise was retracted. The only allowed hit is a GEAK card filename.
        text = json.dumps(self.data, ensure_ascii=False).replace("unclamp-the-kv-tile", "")
        self.assertNotIn("clamp", text.lower())
        self.assertNotIn("2^32", text)

    def test_extra_counters_yaml_covers_accum(self):
        y = bp.render_extra_counters(self.data)
        for c in {c for p in self.data["passes"] for c in p["counters"] if bp.is_accum(self.data, c)}:
            self.assertIn(f"- name: {c}\n", y)
        self.assertTrue((ROOT / bp.PASS_DIR_REL / bp.EXTRA_COUNTERS).is_file())

    def test_find_by_alias_and_chinese(self):
        for q, want in (("尾部效应", "tail-effect"), ("pattern-memory-bound", "memory-bound"),
                        ("AGPR", "register-pressure"), ("fnuz", "dtype-emulation")):
            with self.subTest(q=q):
                self.assertIn(want, [b["id"] for b in bp.find_bottleneck(self.data, q)])

    def test_emit_pmc_includes_triage_then_specific(self):
        b = bp.find_bottleneck(self.data, "register-pressure")[0]
        lines = bp.emit_pmc(self.data, b).splitlines()
        self.assertEqual(len(lines), 3 + 2)
        self.assertTrue(lines[3].startswith("pmc: SQ_LEVEL_WAVES_ACCUM"))
        launch = bp.find_bottleneck(self.data, "launch-bound")[0]
        self.assertEqual(bp.emit_pmc(self.data, launch), "")

    def test_check_avail(self):
        # Base counters only (as `rocprofv3 -L` lists them on job 7272): accumulate counters are NOT available
        # by name and must be flagged, not passed (the earlier check passed them — false positive).
        avail = "\n".join(f"Counter_Name : {bp.base_counter(self.data, c)}" for c in self.data["counters"]) + "\n"
        r = bp.check_avail(self.data, avail)
        self.assertEqual(r["missing"], [])
        self.assertIn("SQ_LEVEL_WAVES_ACCUM", r["needs_extra_counters"])
        r = bp.check_avail(self.data, avail.replace("Counter_Name : TCC_EA0_RDREQ_DRAM\n", ""))
        self.assertIn("TCC_EA0_RDREQ_DRAM_sum", r["missing"])
        # Expression text mentioning a counter is not a listing of it.
        r = bp.check_avail(self.data, "Counter_Name : SQ_LEVEL_WAVES\nExpression : x(SQ_LEVEL_WAVES_ACCUM)\n")
        self.assertIn("SQ_LEVEL_WAVES_ACCUM", r["needs_extra_counters"])

    def test_pages_are_in_pack_and_queryable(self):
        pack = load_pack(ROOT)
        for pid in bp.generated_page_ids(self.data):
            with self.subTest(pid=pid):
                self.assertEqual(pack.pages[pid].arch, "mi350")
        idx = build_index_from_pack(ROOT)
        top = [p.id for p in idx.search(query="尾部效应", arch="mi350", limit=3)]
        self.assertIn("mi350-bottleneck-tail-effect", top)

    def test_cli_json(self):
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "bottleneck_pmc.py"), "memory-bound", "--json"],
                           capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual(out[0]["page"], "mi350-bottleneck-memory-bound")
        self.assertTrue(all(t["card_url"].startswith(self.data["geak_card_base"]) for t in out[0]["techniques"]))


class TestMi450BottleneckPmc(unittest.TestCase):
    """MI450 / gfx1250 map. The profile is a module global, so it is set and restored per test."""

    CONFIG = ROOT.parents[1] / "skills" / "mi450-pmc-collect" / "counters" / "config.yaml"

    @classmethod
    def setUpClass(cls):
        bp.set_profile("mi450")
        try:
            cls.data = bp.load_data(ROOT)
        finally:
            bp.set_profile("mi350")

    def setUp(self):
        bp.set_profile("mi450")
        self.addCleanup(bp.set_profile, "mi350")

    def test_check_is_clean(self):
        self.assertEqual(bp.check(ROOT, self.data), [])

    def test_every_counter_exists_in_the_vendor_config(self):
        """The no-fabrication invariant: no counter may be named that gfx1250 does not define."""
        if not self.CONFIG.is_file():
            self.skipTest(f"gfx1250 counter config not present at {self.CONFIG}")
        import re
        txt = self.CONFIG.read_text(encoding="utf-8", errors="replace")
        defined = set(re.findall(r"^  - name: (\S+)$", txt, re.M))
        self.assertTrue(defined, "failed to parse any counter names from the config")
        for name in self.data["counters"]:
            with self.subTest(counter=name):
                self.assertIn(name, defined,
                              f"{name} is not defined for gfx1250 — the map must not invent bindings")

    def test_derived_expressions_match_the_vendor_config(self):
        """A derived metric's formula must be the vendor expression, not a paraphrase."""
        if not self.CONFIG.is_file():
            self.skipTest("gfx1250 counter config not present")
        import re
        txt = self.CONFIG.read_text(encoding="utf-8", errors="replace")
        expr = {}
        for part in re.split(r"\n  - name: ", txt)[1:]:
            nm = part.split("\n", 1)[0].strip()
            m = re.search(r"^      expression: (.+)$", part, re.M)
            if m:
                expr[nm] = m.group(1).strip()
        for name, d in self.data["counters"].items():
            if "expression" in d and name in expr:
                with self.subTest(counter=name):
                    self.assertEqual(d["expression"], expr[name])

    def test_every_metric_is_unvalidated(self):
        """Nothing here has been measured on an MI450; the map must say so."""
        for m in self.data["metrics"]:
            with self.subTest(m=m["id"]):
                self.assertEqual(m.get("verdict"), "unvalidated")
                self.assertTrue(m.get("verdict_evidence"))

    def test_no_measured_techniques_only_hypotheses(self):
        for b in self.data["bottlenecks"]:
            with self.subTest(b=b["id"]):
                self.assertEqual(b["techniques"], [], "there are no measured gfx1250 cards")
                self.assertTrue(b["hypotheses"])
                for h in b["hypotheses"]:
                    self.assertTrue(h["lever"] and h["mechanism"] and h["verify"])

    def test_runtime_binding_is_declared_unverified(self):
        self.assertIn("NOT VERIFIED", self.data["evidence_status"]["runtime_binding"])

    def test_no_gfx9_block_names_leak_in(self):
        """gfx1250 has no TCC_*/TA_*/TD_*/TCA_* counters; those are gfx9 names."""
        for name in self.data["counters"]:
            with self.subTest(counter=name):
                for bad in ("TCC_", "TA_", "TD_", "TCA_", "TCX_"):
                    self.assertFalse(name.startswith(bad), f"{name} looks like a gfx9 counter")

    def test_pass_size_capped(self):
        cap = self.data["block_budget"]["max_counters_per_pass"]
        for p in self.data["passes"]:
            with self.subTest(p=p["id"]):
                self.assertLessEqual(len(p["counters"]), cap)

    def test_perfmon_visibility_matrix_is_covered(self):
        """Perfmon P13/P14 list what the hardware exposes. Anything missing here is a
        capability the map cannot see at all -- the whole GLARB layer was once absent."""
        names = set(self.data["counters"])
        for blk, cap, pat in [
            ("CPC-SPI", "Workgroup Dispatch", r"CPCMicroEngineBusyWorkgroups|CPCUtilization"),
            ("CPC-SPI", "Interface Stalls", r"SPI_CPCPreAllocReqStallRate"),
            ("SPI", "Per-Queue Occupancy", r"SPI_PERF_CSQ_P\d_Q\d_OCCUPANCY"),
            ("Sh-VMEM", "Bus Utilizations", r"SQRow\dBusUtil|WGP_GL0_ReqBusUtil"),
            ("LDS", "Bandwidths R/W/Atomic", r"LDSUtilization(Load|Store|Atomics)"),
            ("GL0", "Capacity Stall", r"TCPCapacityStallRate"),
            ("GL0", "Latency FIFO stall", r"TCPLatencyFIFOStallRate"),
            ("GL0-GL1", "Interface Stalls", r"GL0_GL1RequestStall"),
            ("GL1", "Arbitration Efficiency", r"GL1AUtil|GL1ABusReqUtil"),
            ("GL1-GLARB", "Interface Bandwidth", r"GL1C_GLARBRdBW"),
            ("GL1-GLARB", "Request Latency", r"GL1C_GLARBRdLatency"),
            ("GL1-GLARB", "Interface Stalls", r"GL1C_GLARBReqStall|GL1CBufferFullStall"),
            ("GLARB", "Request Bandwidth", r"GLARBCReqBWRd|GLARBCReqBWWr"),
            ("GLARB", "Arbitration Efficiency", r"GLARBCUtil"),
            ("GLARB-GL2", "Request Latency", r"GLARBC_GL2RdLatency"),
            ("GLARB-GL2", "Interface Stalls", r"GL2A_GL2C\dReqStallRate|GLARBCBufFullStall"),
            ("GL2", "Cache Bandwidth", r"GL2C(Rd|Wr|Atomic)ReqBW"),
            ("GL2", "Cache Maintenance", r"WB_WRITEBACK"),
            ("UTCL0", "Lookup latency", r"UTCL0LookupLatency|UTCL0_INFLIGHT"),
        ]:
            import re as _re
            rx = _re.compile(pat, _re.I)
            with self.subTest(block=blk, capability=cap):
                self.assertTrue(any(rx.search(n) for n in names),
                                f"Perfmon P13/P14 capability '{blk}: {cap}' has no counter")

    def test_addr_conflict_is_labelled_as_raw_hazard(self):
        """Perfmon P19 event 195 (IMAGE-VERIFIED) defines LDS_ADDR_CONFLICT as a
        read-after-write hazard, NOT an address/bank conflict. Mislabelling it sends the
        reader to padding/swizzle, which cannot fix a RAW hazard."""
        m = bp._idx(self.data["metrics"])["lds_addr_conflict"]
        self.assertIn("read-after-write", m.get("caveat", ""))
        self.assertIn("RAW", m.get("caveat", "") + m["name"])
        self.assertNotIn("地址冲突停顿率", m["name"])

    def test_wmma_flop_is_labelled_as_issue_cycles(self):
        """Perfmon P16 (IMAGE-VERIFIED): the WMMA_FLOP counters report 1 per ISSUE CYCLE,
        with a per-precision Ops/SIMD32 constant. Reading them as FLOPs, or summing across
        precisions, is wrong by a factor that differs per type."""
        m = bp._idx(self.data["metrics"])["wmma_flop_mix"]
        cav = m.get("caveat", "")
        self.assertIn("issue-cycle", cav)
        for const in ("128", "2048", "4096", "8192"):
            with self.subTest(const=const):
                self.assertIn(const, cav)

    def test_remote_mem_vs_remote_node_are_distinguished(self):
        """Perfmon P26: RM_MEM is same-node remote memory; RM_NODE is cross-node. Treating
        RM_MEM as 'all remote traffic' silently drops the cross-node component."""
        ctrs = self.data["counters"]
        self.assertIn("GL2C_PERF_SEL_EA_RDREQ_RM_NODE", ctrs)
        m = bp._idx(self.data["metrics"])["remote_rd_bytes"]
        self.assertIn("RM_NODE", m.get("caveat", ""))

    def test_multicast_timeout_is_the_late_arrival_signal(self):
        """EARLY_EXIT is the SPG TDM early-exit; a request arriving after the multicast
        window is a tracker TIMEOUT. They are different events, not opposite directions."""
        for i in range(4):
            with self.subTest(tracker=i):
                self.assertIn(f"GL1C_PERF_SEL_REQ_MULTICAST_TIMEOUT{i}", self.data["counters"])
        m = bp._idx(self.data["metrics"])
        self.assertIn("TDM early exit", m["multicast_early_exit"]["name"] + m["multicast_early_exit"]["verdict_note"])
        self.assertIn("窗口", m["multicast_timeout0"]["verdict_note"])

    def test_divergence_and_commit_latency_are_covered(self):
        """Both were once recorded as capability gaps; they are not."""
        self.assertIn("SP_PERF_SEL_VALU_EXEC_MASK_CHANGE", self.data["counters"])
        for c in ("SPI_PERF_CSN_WAVE_IN_FLIGHT", "SPI_PERF_CSN_WAVE"):
            with self.subTest(counter=c):
                self.assertIn(c, self.data["counters"])

    def test_all_four_gl2a_channels_are_collectable(self):
        """4 channels share one BUSY denominator -> 5 slots vs budget 4, so they must be
        split across two passes rather than silently reduced to one representative."""
        passes = {p["id"]: p["counters"] for p in self.data["passes"]}
        collected = {c for pid, cs in passes.items() for c in cs if c.startswith("GL2A_GL2C")}
        self.assertEqual(len(collected), 4, f"expected all 4 channels, got {sorted(collected)}")

    def test_semantic_digest_is_rendered_and_ordered_by_blast_radius(self):
        """Semantic errors are the class --check cannot catch, so the claims must be
        collected where a domain reader will actually scan them, highest-fanout first."""
        page = bp.render_source_page(self.data)
        self.assertIn("语义断言汇总", page)
        for mid in ("active_wgps", "lds_addr_conflict", "wmma_flop_mix", "gl2_rd_miss"):
            with self.subTest(metric=mid):
                self.assertIn(f"`{mid}`", page)
        # the highest-fanout entry must come before a zero-fanout one
        body = page.split("语义断言汇总", 1)[1]
        self.assertLess(body.index("`active_wgps`"), body.index("`lds_atomic_return`"))

    def test_inverted_or_cross_domain_semantics_are_flagged(self):
        """Second sweep. Each of these reads backwards or across domains if taken at face
        value: a zero that means success, a denominator from a different unit, a direction
        opposite to the name, a ratio whose denominator already excludes its numerator."""
        m = bp._idx(self.data["metrics"])
        for mid, must in [
            ("async_inflight_max", "值为 0 表示没撞到上限"),   # 0 is the good outcome
            ("lds_util", "TCP"),                              # denominator is TCP, not LDS
            ("gl1_glarb_rd_bw", "returned by GL2 to GL1"),    # downstream, not request side
            ("exec_skip_share", "excluding skipped"),         # denominator excludes numerator
            ("issue_stall_smem", "DCACHE input fifo"),        # backpressure, not arbitration
            ("issue_stall_valu", "fails to win arbitration"), # contention, not saturation
        ]:
            with self.subTest(metric=mid):
                self.assertIn(must, m[mid].get("caveat", ""))

    def test_denominators_that_are_not_what_the_name_implies(self):
        """Third sweep. A "utilisation" whose denominator counts pending requests, or a
        "rate" divided by SPI-busy rather than kernel duration, reads healthy exactly when
        the unit is idle. Each caveat names the actual denominator."""
        m = bp._idx(self.data["metrics"])
        for mid, must in [
            ("gl1_util", "request pending"),          # pending, not doing work
            ("gl2_tag_stall", "request pending"),
            ("res_no_alloc", "SPI_PERF_BUSY"),        # not kernel duration
            ("wave_dispatch_rate", "SPI_PERF_BUSY"),
            ("utcl0_thrash", "TCP"),                  # TCP-wide, not UTCL0
            ("smem_lat", "1, 2 or 4"),                # numerator/denominator step together
            ("tdm_retry_rate", "cycle count"),        # cycles, not requests
            ("wmma_per_valu", "per vec32"),           # different counting units
        ]:
            with self.subTest(metric=mid):
                self.assertIn(must, m[mid].get("caveat", ""))

    def test_on_machine_measurements_are_recorded(self):
        """Measured on gfx1250 B0 (2026-10-01, VMP armed), superseding an earlier A0 reading
        taken on a card already corrupted by an out-of-bounds kernel.

        The decisive experiment was varying DURATION at fixed occupancy: BUSY_CYCLES does not
        respond to occupancy at all, so sweeping waves/WG could never identify it. The
        increment method then gives BUSY = 251.55 x kernel_cycles + C, and 251.55 ~ 256 =
        active WGPs per socket."""
        m = bp._idx(self.data["metrics"])
        cav = m["issue_stall_all"].get("caveat", "")
        self.assertIn("251.55", cav)               # fitted aggregation factor
        self.assertIn("256", cav)                  # = active WGP per socket
        self.assertIn("1 : 1.002 : 1.007", cav)    # flat in waves/WG
        self.assertIn("SE", cav)                   # vendor word, wrong by 16x if read literally
        lw = m["wave_wait_cnt"].get("caveat", "")
        self.assertIn("已实测确认", lw)

    def test_triage_rules_are_computable_from_triage_passes(self):
        """T1 only collects 14 counters, so a rule naming a metric no triage pass carries can
        never fire from a triage capture — yet it reads as "checked and did not fire". Eleven
        such rules existed; they were moved to `followups`, not weakened away."""
        data = self.data
        tri = {c for p in data["passes"] if p["id"] in data["triage"]["passes"]
               for c in p["counters"]}
        for rule in data["triage"]["rules"]:
            pred = re.split(r"(?:[。，]|\.\s)", rule["if"], maxsplit=1)[0]
            for m in data["metrics"]:
                if m["id"] in pred and m.get("counters"):
                    with self.subTest(rule=rule["if"][:30], metric=m["id"]):
                        self.assertFalse([c for c in m["counters"] if c not in tri])

    def test_followups_name_a_pass_that_can_answer_them(self):
        """The follow-up tier must not become a place to park unanswerable rules: the pass it
        names has to actually collect what its check reads."""
        data = self.data
        by_pass = {p["id"]: set(p["counters"]) for p in data["passes"]}
        fus = data["triage"].get("followups") or []
        self.assertTrue(fus, "follow-ups should exist; T1 cannot cover 12 bottlenecks")
        bot = {b["id"] for b in data["bottlenecks"]}
        for fu in fus:
            with self.subTest(collect=fu["collect"]):
                self.assertIn(fu["collect"], by_pass)
                self.assertIn(fu["suspect"].split("（")[0].strip(), bot)
                for m in data["metrics"]:
                    if m["id"] in fu["check"] and m.get("counters"):
                        self.assertFalse(
                            [c for c in m["counters"] if c not in by_pass[fu["collect"]]],
                            f"{fu['collect']} cannot answer {m['id']}")

    def test_every_bottleneck_is_reachable_from_triage(self):
        """Splitting rules into two tiers must not drop a bottleneck: each one is still
        reachable either as a T1 rule outcome or as a follow-up suspect."""
        data = self.data
        reached = {r["then"].split("（")[0].strip() for r in data["triage"]["rules"]}
        reached |= {f["suspect"].split("（")[0].strip()
                    for f in data["triage"].get("followups", [])}
        missing = {b["id"] for b in data["bottlenecks"]} - reached
        self.assertEqual(missing, set(), f"unreachable from triage: {sorted(missing)}")

    def test_case_design_covers_every_bottleneck(self):
        cd = self.data["case_design"]
        got = {g["bottleneck"] for g in cd["groups"]}
        want = {b["id"] for b in self.data["bottlenecks"]}
        self.assertEqual(got, want)
        for g in cd["groups"]:
            with self.subTest(b=g["bottleneck"]):
                self.assertIn(g["tier"], ("T1", "T2", "T3"))
                self.assertTrue(g["lever"], "every group needs a kernel-side lever")
                self.assertTrue(g["null_control"], "every group needs a null control")

    def test_diluted_denominator_is_always_called_out(self):
        """A metric whose denominator is BUSY_CYCLES reads as true/256 and drifts with
        occupancy; one over VMW_BUSY is diluted by unrelated VMEM traffic. Such a metric may
        still appear in a buildable group, but it must never sit silently next to sound ones
        -- the blocker field has to name it, or a reader will compare incomparable numbers."""
        for g in self.data["case_design"]["groups"]:
            bad = [m for m, k in g["denominators"].items() if k in ("diluted", "tcp-wide")]
            if not bad:
                continue
            with self.subTest(b=g["bottleneck"]):
                self.assertTrue(g["blocker"],
                                f"{g['bottleneck']} uses {bad} without recording a blocker")

    def test_tier_rule_discriminates(self):
        """The rule must not collapse to one tier, and shared metrics (grid_wgs, kernel_ns)
        must not qualify a group as buildable: they confirm the launch, not the mechanism."""
        tiers = collections.Counter(g["tier"] for g in self.data["case_design"]["groups"])
        self.assertGreaterEqual(len(tiers), 2, "tier rule is not discriminating")
        by_id = {g["bottleneck"]: g for g in self.data["case_design"]["groups"]}
        # launch-bound's only sound metrics are the shared ones, so it cannot be T1.
        self.assertNotEqual(by_id["launch-bound"]["tier"], "T1")
        # tdm-async is four bottleneck-specific absolute counters -> buildable now.
        self.assertEqual(by_id["tdm-async"]["tier"], "T1")

    def test_lds_case_uses_the_disjoint_bitfields_as_null_control(self):
        """bank = ADDR[7:2] and segment = ADDR[18:16] do not overlap, so each is the other's
        natural control. The LDS case is the one place a null control comes for free."""
        g = {x["bottleneck"]: x for x in self.data["case_design"]["groups"]}["lds-conflict"]
        self.assertIn("segment", g["null_control"])
        self.assertIn("不重叠", g["null_control"])
        # padding cannot fix a read-after-write hazard, so that metric is also a control
        self.assertIn("lds_addr_conflict", g["null_control"])

    def test_name_description_mismatch_is_caught(self):
        """Counter name and vendor description can contradict each other. Two real cases:
        GLARBC_..._REQ_READ_32B/64B whose descriptions BOTH say 128B (name wins — two sizes
        cannot be one byte count), and LDS_ADDR_CONFLICT whose vendor text says
        read-after-write hazard (description wins — different mechanism from bank conflict).
        Verified by removing the caveat, not just by the corpus being clean."""
        data = json.loads(json.dumps(bp.load_data(ROOT)))
        by_id = {m["id"]: m for m in data["metrics"]}
        for mid in ("glarbc_rd_bw", "lds_addr_conflict"):
            with self.subTest(metric=mid):
                saved = by_id[mid].pop("caveat", None)
                self.assertIsNotNone(saved, f"{mid} should have a caveat to begin with")
                errs = [e for e in bp.check_name_description_agreement(data) if mid in e]
                self.assertTrue(errs, f"removing {mid}'s caveat should be flagged")
                by_id[mid]["caveat"] = saved
        self.assertEqual(bp.check_name_description_agreement(data), [])

    def test_size_is_taken_from_the_name(self):
        """GLARBC 32B/64B: the description is a copy-paste error, the name is authoritative."""
        m = bp._idx(self.data["metrics"])["glarbc_rd_bw"]
        self.assertIn("以计数器名为准", m["caveat"])
        self.assertIn("32B", m["caveat"])
        self.assertIn("64B", m["caveat"])

    def test_all_three_addr_conflict_metrics_carry_the_raw_warning(self):
        """The per-pipe variants hit the same trap as the aggregate and were missing it."""
        m = bp._idx(self.data["metrics"])
        for mid in ("lds_addr_conflict", "lds_raw_hazard_pipe0", "lds_raw_hazard_pipe1"):
            with self.subTest(metric=mid):
                self.assertIn("read-after-write", m[mid].get("caveat", ""))

    def test_cu_overloading_is_recorded(self):
        """'CU' means a WGP in MI300-era rows and a SIMD *pair* (half a WGP) in the MI400 SPG.
        An earlier revision 'resolved' this by declaring the SPG usage legacy naming, which
        denied a real structural unit: the VMEM/LDS pipe boundary IS the CU boundary."""
        rv = self.data["runtime_variables"]
        self.assertIn("cu_is_overloaded", rv)
        txt = rv["cu_is_overloaded"]
        self.assertIn("SIMD pair", txt)
        self.assertIn("pipe 边界即 CU 边界", txt)
        for frag in ("256 WGP", "512 CU", "1024 SIMD"):
            with self.subTest(frag=frag):
                self.assertIn(frag, rv["hierarchy"])

    def test_vmp_arming_is_documented_as_a_hard_prerequisite(self):
        """Unarmed VMP makes whole counter blocks read exactly 0 with no error — a zero
        looks like a legitimate measurement. This is the most dangerous failure mode found."""
        page = bp.render_source_page(self.data)
        self.assertIn("0x3B120", page)
        self.assertIn("静默读 0", page)
        self.assertIn("arm 前后的数据不可混用", page)

    def test_qualifier_check_catches_a_dropped_condition(self):
        """The rule that generalises all 28 semantic errors: a vendor description carrying
        a qualifier ("excluding", "regardless", "with a request pending", ...) cannot be
        compressed into a short name without losing it, so it must carry a caveat.
        Verified by re-introducing the failure, not just by the corpus being clean."""
        data = json.loads(json.dumps(bp.load_data(ROOT)))
        probe = "probe_metric"
        data["metrics"].append({
            "id": probe, "name": "n", "formula": "f", "unit": "ratio",
            "counters": ["SQ_PERF_SEL_INSTS_VALU"], "source": "x",
            "verdict": "unvalidated", "verdict_evidence": "", "verdict_note": "",
        })
        errs = bp.check_qualified_descriptions(data)
        self.assertTrue(any(probe in e for e in errs),
                        "a metric on INSTS_VALU ('excluding skipped') must be flagged")
        data["metrics"][-1]["caveat"] = "分母已排除被跳过的指令"
        self.assertEqual([e for e in bp.check_qualified_descriptions(data) if probe in e], [])

    def test_current_map_has_no_unacknowledged_qualifier(self):
        bp.set_profile("mi450")
        self.addCleanup(bp.set_profile, "mi350")
        self.assertEqual(bp.check_qualified_descriptions(bp.load_data(ROOT)), [])

    def test_vendor_description_defects_are_recorded(self):
        """Two vendor descriptions are self-contradictory. Recording them stops a later
        reader from 'fixing' the map to match a broken description."""
        m = bp._idx(self.data["metrics"])
        self.assertIn("疑似有误", m["gl1a_util"]["caveat"])        # BUSY and CYCLE identical text
        # 32B/64B descriptions both say 128B; the NAME is authoritative for size.
        self.assertIn("有误", m["glarbc_rd_bw"]["caveat"])
        self.assertIn("以计数器名为准", m["glarbc_rd_bw"]["caveat"])

    def test_counter_semantics_that_contradict_the_display_name(self):
        """Each of these vendor descriptions says something the metric's name does not.
        They were found by diffing display names against config.yaml descriptions after
        the LDS ADDR_CONFLICT mislabel; the caveat is the only thing carrying the truth."""
        m = bp._idx(self.data["metrics"])
        for mid, must in [
            ("active_wgps", "regardless of whether"),   # occupancy, not utilisation
            ("wave_ready", "arb stall"),                # ready includes arbitration-blocked
            ("gl2_hit", "UC reads count as misses"),    # UC depresses hit rate
            ("gl2_rd_miss", "tag block"),               # denominator is all request types
            ("issue_stall_all", "won arbitration"),     # contention, not idle
            ("wave_occupancy", "SPI_PERF_BUSY"),        # denominator is not kernel duration
        ]:
            with self.subTest(metric=mid):
                self.assertIn(must, m[mid].get("caveat", ""))

    def test_vgpr_pool_and_per_wave_ceiling_are_distinguished(self):
        """1024 is two quantities that happen to share a value: the per-SIMD physical pool and
        one wave's addressable ceiling. Collapsing them makes the occupancy model wrong.
        Dynamic VGPR (unequal per-wave allocation within a workgroup) does not exist on MI450,
        so 'give some waves fewer VGPRs' is not an available lever.
        See mi400-corrections-ledger item 44."""
        v = self.data["runtime_variables"]["vgpr_per_simd"]
        self.assertIn("物理池", v)
        self.assertIn("可寻址上限", v)
        self.assertIn("不支持 Dynamic VGPR", v)

    def test_prefetch_counters_present(self):
        """'Prefetch more data' is only falsifiable if we can see whether a prefetch was
        actually issued (P20 events 180/181)."""
        for c in ("TX_PERF_SEL_VMW_GL1_REQ_CU_PREFETCH",
                  "TX_PERF_SEL_VMW_GL1_REQ_L2_PREFETCH"):
            with self.subTest(counter=c):
                self.assertIn(c, self.data["counters"])

    def test_alignment_cost_counters_present(self):
        """The '256/128 alignment' advice is only testable if the aligner-cycle counters
        are in the map."""
        for c in ("TX_PERF_SEL_VCA_LDS_DOUBLEDWORD_UNALIGNED_CYCLES",
                  "TX_PERF_SEL_VCA_FLAT_DOUBLEDWORD_UNALIGNED_CYCLES",
                  "TX_PERF_SEL_VCA_BUFFER_DOUBLEDWORD_UNALIGNED_CYCLES"):
            with self.subTest(counter=c):
                self.assertIn(c, self.data["counters"])

    def test_grbm_limited_metrics_are_flagged(self):
        """GRBM budget is 1, but SPIUtil/UTCL2Util each need 2 GRBM counters: they cannot
        be collected in one replay. That must be stated, not silently grouped."""
        m = bp._idx(self.data["metrics"])
        for mid in ("spi_util", "utcl2_util"):
            with self.subTest(m=mid):
                self.assertFalse(m[mid].get("same_pass"),
                                 "must not claim same_pass when GRBM budget forbids it")
                self.assertIn("GRBM", m[mid].get("caveat", ""))

    def test_block_budget_is_from_perfmon_p11(self):
        """The P11 budget is IMAGE-VERIFIED; regressing to 'no budget' would silently
        re-enable over-budget passes."""
        bud = self.data["block_budget"]["gfx1250"]
        for blk, n in {"CPC": 2, "SPI": 6, "SQG": 8, "SQ": 8, "TCP": 8,
                       "GL1A": 4, "GL1C": 4, "GLARBA": 4, "GLARBC": 4,
                       "GL2A": 4, "GL2C": 4, "GCEA_SE": 2, "GC_UTCL1": 4}.items():
            with self.subTest(block=blk):
                self.assertEqual(bud.get(blk), n)
        # GRBM is absent from P11; its budget of 1 is a repo-confirmed value, and the note
        # must say so rather than implying P11 provided it.
        self.assertEqual(bud.get("GRBM"), 1)
        self.assertEqual(self.data["block_budget"]["no_budget_blocks"], [])
        self.assertIn("GRBM", self.data["block_budget"]["no_budget_note"])

    def test_no_pass_exceeds_block_budget(self):
        bud = self.data["block_budget"]["gfx1250"]
        exempt = set(self.data["block_budget"]["no_budget_blocks"])
        for p in self.data["passes"]:
            for blk, n in bp.slot_usage(self.data, p["counters"]).items():
                if blk in exempt:
                    continue
                with self.subTest(p=p["id"], block=blk):
                    self.assertIn(blk, bud, f"{blk} has no budget entry")
                    self.assertLessEqual(n, bud[blk])

    def test_slot_usage_counts_all_raw_deps(self):
        """A derived metric reading two raw counters occupies two slots, not one."""
        # GL2CLookupHitRate = reduce(HIT)/(reduce(HIT)+reduce(MISS)) -> 2 distinct GL2C raws.
        self.assertEqual(bp.slot_usage(self.data, ["GL2CLookupHitRate"]).get("GL2C"), 2)
        # Two metrics sharing a raw counter must not double-count it.
        both = bp.slot_usage(self.data, ["GL2CPipelineStall", "GL2CUtil"]).get("GL2C")
        self.assertEqual(both, 3, "TAG_STALL + BUSY + CYCLE, with BUSY shared")

    def test_lds_pipe_and_tdm_contention_counters_present(self):
        """The counters behind 'balance the two VMEM pipes' and 'TDM steals LDS read
        bandwidth' must be in the map."""
        for c in ("TX_PERF_SEL_VMW_RAM_STALL_SECONDARY_PORT_LDS",
                  "TX_PERF_SEL_VMW_RAM_STALL_FOR_GL1_READ_LDS",
                  "TX_PERF_SEL_VMW_RAM_STALL_FOR_GL1_WRITE_LDS",
                  "TX_PERF_SEL_VMW_LDS_BANK_CONFLICT_ROW0",
                  "TX_PERF_SEL_VMW_LDS_BANK_CONFLICT_ROW1",
                  "TX_PERF_SEL_VMW_CROSS_PORT_SEGMENT_CONFLICT_LDS_STALLED_CYCLES"):
            with self.subTest(counter=c):
                self.assertIn(c, self.data["counters"])

    def test_ra_unit_hazard_is_annotated(self):
        """RA_*_CU_FULL / _SIMD_FULL divide an accumulated CU/SIMD count by clocks. The
        vendor defines them that way, so the formula stays -- but the hazard must be stated."""
        m = bp._idx(self.data["metrics"])
        for mid in ("ra_lds_full", "ra_waveslot_full"):
            with self.subTest(m=mid):
                self.assertIn("单位不统一", m[mid].get("caveat", ""))
        for mid in ("ra_vgpr_full", "ra_lds_full", "ra_waveslot_full", "ra_barrier_full"):
            with self.subTest(m=mid):
                self.assertIn("CSN", m[mid].get("caveat", ""))

    def test_pages_are_in_pack_under_mi400_arch(self):
        pack = load_pack(ROOT)
        for pid in bp.generated_page_ids(self.data):
            with self.subTest(pid=pid):
                # MI450 is the gfx1250 part of the MI400 generation: pages live in wiki/mi400/.
                self.assertEqual(pack.pages[pid].arch, "mi400")

    def test_cli_json(self):
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "bottleneck_pmc.py"),
                            "--arch", "mi450", "tdm-async", "--json"],
                           capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual(out[0]["page"], "mi450-bottleneck-tdm-async")
        self.assertTrue(out[0]["hypotheses"])

    def test_emit_pmc_starts_with_triage(self):
        b = bp.find_bottleneck(self.data, "memory-bound")[0]
        lines = bp.emit_pmc(self.data, b).splitlines()
        triage = self.data["triage"]["passes"]
        extra = [p for p in b["passes"] if p not in triage]
        self.assertEqual(len(lines), len(triage) + len(extra))
        self.assertTrue(all(ln.startswith("pmc: ") for ln in lines))
        # triage passes come first, in order
        by_id = {p["id"]: p for p in self.data["passes"]}
        for i, pid in enumerate(triage):
            self.assertEqual(lines[i], "pmc: " + " ".join(by_id[pid]["counters"]))


class TestRenderedBaseline(unittest.TestCase):
    """A regression baseline has to name what it is frozen against.

    For most of one session the 'MI350 unaffected' check compared against hashes taken from
    that same session's first render — the files are untracked, so `git show HEAD:` returns an
    empty blob. Repeated renders agreeing with each other proves determinism, not absence of
    regression. This file is the reference that was missing.

    Frozen against (2026-09-29): bottleneck_pmc.py --render for BOTH profiles (mi350:
    27 files incl. the generated source page and 15 pass files; mi450: 37), plus
    build_query_indices.py output (4 query indices) — 68 files total. The rendered files
    and data/*_bottleneck_pmc.json were git-untracked at freeze time, so byte-identity
    against any pre-session state is unrecoverable; the freeze is instead anchored to
    `bottleneck_pmc.py --check` (both profiles), `build_query_indices.py --check`, and
    `validate.py`, all green at record time. Re-record only for intended changes:
    `python scripts/record_rendered_baseline.py`.
    """

    BASELINE = ROOT / "tests" / "rendered_baseline.json"

    def test_rendered_outputs_match_recorded_baseline(self):
        import hashlib
        recorded = json.loads(self.BASELINE.read_text(encoding="utf-8"))
        self.assertGreater(len(recorded), 20, "baseline suspiciously small")
        for rel, want in sorted(recorded.items()):
            p = ROOT / rel
            with self.subTest(file=rel):
                self.assertTrue(p.exists(), f"{rel} disappeared")
                got = hashlib.sha256(p.read_bytes()).hexdigest()[:16]
                self.assertEqual(got, want,
                                 f"{rel} changed; if intended, re-record the baseline")


class TestAbsenceClaimsCarryScope(unittest.TestCase):
    """A negative claim carries its scope.

    The four strings below are the actual claims made during the MI450 map build; each was
    wrong, and each was written after a literal-term search came up empty. The check exists
    to make that shape fail loudly instead of becoming a premise for later work.
    See improvements/proposals/negative-claims-carry-scope.md.
    """

    # Criterion 1 of the proposal's evaluation: the motivating cases must fail.
    REAL_FAILURES = [
        "- 每个 block 的硬件槽位预算：config 里没有找到可引用的权威数值，因此不编造。",
        "- WG/Cluster/GOG commit latency：config 里无对应计数器，是真实能力缺口。",
        "- Wave Divergence：config 中没有对应的派生指标，只能间接近似。",
        "- `un-xacked` 的确切含义在资料里未找到，属未解析术语。",
    ]
    # Criterion 3: stating absence *with* a searched-list must still pass, otherwise the rule
    # just pressures people to delete honest unknowns.
    ANNOTATED = [
        "- WG/Cluster/GOG commit latency：config 里无对应计数器。"
        "已查：config.yaml 全 5768 条（LATENCY/LAT/DELAY/COMMIT/LEVEL 各式）、SPG 全文、Perfmon P27。",
        "- Wave Divergence 无对应派生指标。searched: config.yaml (Diverg/EXEC/LANE/MASK), SPG, Perfmon P15.",
    ]
    # Mechanism statements are not retrieval claims and must not be caught.
    MECHANISM = [
        "- `emulated` = 硬件近似值 ⇒ 与同组计数器可独立计数，不存在同 pass 互斥问题。",
        "- LDS0 与 LDS1 不存在固定分工：SPG 明确 WGP-mode 下 LDS 由 4 个 SIMD 共享。",
        "- 预取过量会挤占 GL0 容量，此时继续加深没有收益。",
    ]

    def _errs(self, entries):
        return bp.check_absence_claims({"open_questions": entries})

    def test_real_failures_are_rejected(self):
        for s in self.REAL_FAILURES:
            with self.subTest(claim=s[:40]):
                self.assertTrue(self._errs([s]), f"should have been flagged: {s}")

    def test_annotated_absence_passes(self):
        for s in self.ANNOTATED:
            with self.subTest(claim=s[:40]):
                self.assertEqual(self._errs([s]), [], f"false positive on: {s}")

    def test_mechanism_statements_are_not_flagged(self):
        for s in self.MECHANISM:
            with self.subTest(claim=s[:40]):
                self.assertEqual(self._errs([s]), [], f"false positive on: {s}")

    def test_current_data_is_clean(self):
        bp.set_profile("mi450")
        self.addCleanup(bp.set_profile, "mi350")
        self.assertEqual(bp.check_absence_claims(bp.load_data(ROOT)), [])


class TestFreeTextSubstitution(unittest.TestCase):
    """Free text from the data file must not go through str.format(): vendor counter
    descriptions legitimately contain braces (e.g. `{emulated}`), which str.format()
    would read as a field name and reject with KeyError."""

    def test_braces_in_data_text_do_not_crash_render(self):
        bp.set_profile("mi450")
        self.addCleanup(bp.set_profile, "mi350")
        data = bp.load_data(ROOT)
        probe = "vendor tag {emulated} and {per-simd} must survive"
        data = json.loads(json.dumps(data))
        data["closed_questions"] = [probe]
        data["open_questions"] = [probe]
        data["collection_notes"] = [probe]
        out = bp.render_source_page(data)          # would raise KeyError before the fix
        self.assertIn("{emulated}", out)
        self.assertIn("{per-simd}", out)

    def test_known_placeholders_still_substitute(self):
        bp.set_profile("mi450")
        self.addCleanup(bp.set_profile, "mi350")
        self.assertEqual(bp._subst("see {extra} now"), f"see {bp.EXTRA_COUNTERS} now")
        self.assertIn("bottleneck_pmc.py", bp._subst("{cli}"))


class TestProfileIsolation(unittest.TestCase):
    """The MI350 outputs must not change when a second arch profile exists."""

    def test_default_profile_is_mi350(self):
        self.assertEqual(bp.P["gfx"], "gfx950")
        self.assertEqual(bp.DATA_REL, "data/mi350_bottleneck_pmc.json")
        self.assertEqual(bp.PAGE_PREFIX, "mi350-bottleneck-")

    def test_unknown_arch_is_rejected(self):
        with self.assertRaises(SystemExit):
            bp.set_profile("mi999")
        self.assertEqual(bp.P["gfx"], "gfx950")

    def test_profiles_do_not_share_page_namespace(self):
        bp.set_profile("mi450")
        self.addCleanup(bp.set_profile, "mi350")
        mi450_ids = set(bp.generated_page_ids(bp.load_data(ROOT)))
        bp.set_profile("mi350")
        mi350_ids = set(bp.generated_page_ids(bp.load_data(ROOT)))
        self.assertEqual(mi450_ids & mi350_ids, set())


if __name__ == "__main__":
    unittest.main()
