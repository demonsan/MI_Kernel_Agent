"""Unit tests for rocprof-report helpers (stdlib unittest; no GPU).

    python -m unittest discover -s skills/rocprof-report/tests -v
"""

from __future__ import annotations

import csv
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

HELPERS = Path(__file__).resolve().parents[1] / "helpers"
sys.path.insert(0, str(HELPERS))

import analyze_run  # noqa: E402
import make_report  # noqa: E402
from rocprof_io import Dispatch, load_capture, num  # noqa: E402
from wiki_bridge import evaluate_metric, expression_part, gfx_from_version, kernel_wiki_root, load_arch_data  # noqa: E402

KERNEL = "_Z6kernelPf"
AGENT_COLS = ["Node_Id", "Agent_Type", "Cu_Count", "Num_Xcc", "Num_Shader_Banks", "Wave_Front_Size", "Simd_Per_Cu",
              "Max_Waves_Per_Simd", "Max_Waves_Per_Cu", "Lds_Size_In_Kb", "Max_Engine_Clk_Fcompute", "Gfx_Target_Version", "Name"]
TRACE_COLS = ["Kind", "Agent_Id", "Dispatch_Id", "Kernel_Name", "Start_Timestamp", "End_Timestamp", "LDS_Block_Size",
              "Scratch_Size", "VGPR_Count", "Accum_VGPR_Count", "SGPR_Count", "Workgroup_Size_X", "Workgroup_Size_Y",
              "Workgroup_Size_Z", "Grid_Size_X", "Grid_Size_Y", "Grid_Size_Z"]
CC_COLS = ["Correlation_Id", "Dispatch_Id", "Agent_Id", "Kernel_Name", "Grid_Size", "Workgroup_Size", "LDS_Block_Size",
           "Scratch_Size", "VGPR_Count", "Accum_VGPR_Count", "SGPR_Count", "Counter_Name", "Counter_Value",
           "Start_Timestamp", "End_Timestamp"]


def write_csv(path: Path, cols, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow(r)


def make_capture(root: Path, gfx_version=90500, passes=None, kernel=KERNEL, trace=True):
    """passes: {"pmc_1": {counter: value}, ...}; two dispatches per pass."""
    passes = passes or {"pmc_1": {"GRBM_GUI_ACTIVE": 8000, "SQ_BUSY_CU_CYCLES": 128000, "TCC_HIT_sum": 90, "TCC_MISS_sum": 10},
                        "pmc_2": {"GRBM_GUI_ACTIVE": 8000, "SQ_WAIT_ANY": 50, "SQ_WAVE_CYCLES": 0}}
    agent = {"Node_Id": 2, "Agent_Type": "GPU", "Cu_Count": 256, "Num_Xcc": 8, "Num_Shader_Banks": 32, "Wave_Front_Size": 64,
             "Simd_Per_Cu": 4, "Max_Waves_Per_Simd": 8, "Max_Waves_Per_Cu": 32, "Lds_Size_In_Kb": 160,
             "Max_Engine_Clk_Fcompute": 2400, "Gfx_Target_Version": gfx_version, "Name": "gfx950"}
    geo = {"LDS_Block_Size": 0, "Scratch_Size": 0, "VGPR_Count": 64, "Accum_VGPR_Count": 0, "SGPR_Count": 48}
    for p, counters in passes.items():
        host = root / p / "host"
        write_csv(host / "1_agent_info.csv", AGENT_COLS, [agent, {**agent, "Node_Id": 0, "Agent_Type": "CPU"}])
        if trace:
            write_csv(host / "1_kernel_trace.csv", TRACE_COLS, [
                {"Kind": "KERNEL_DISPATCH", "Agent_Id": "Agent 2", "Dispatch_Id": did, "Kernel_Name": kernel,
                 "Start_Timestamp": 1000 * did, "End_Timestamp": 1000 * did + 500 + did, **geo,
                 "Workgroup_Size_X": 256, "Workgroup_Size_Y": 1, "Workgroup_Size_Z": 1,
                 "Grid_Size_X": 65536, "Grid_Size_Y": 1, "Grid_Size_Z": 1} for did in (1, 2)])
        rows = []
        for did in (1, 2):
            for name, value in counters.items():
                rows.append({"Correlation_Id": did, "Dispatch_Id": did, "Agent_Id": "Agent 2", "Kernel_Name": kernel,
                             "Grid_Size": 65536, "Workgroup_Size": 256, **geo, "Counter_Name": name,
                             "Counter_Value": value, "Start_Timestamp": 1000 * did, "End_Timestamp": 1000 * did + 500 + did})
        write_csv(host / "1_counter_collection.csv", CC_COLS, rows)
    return root


def tiny_data(formulas):
    return {"arch": "x", "gfx": "gfx0", "metrics": [{"id": k, "formula": v, "unit": "u", "verdict": "formula-ok"} for k, v in formulas.items()]}


class ParsingTests(unittest.TestCase):
    def test_num_never_turns_empty_into_zero(self):
        self.assertIsNone(num(""))
        self.assertIsNone(num(None))
        self.assertEqual(num("12.000000"), 12)
        self.assertEqual(num("2494683958726809"), 2494683958726809)
        self.assertEqual(num("1.5"), 1.5)

    def test_load_capture_keeps_passes_separate_and_reads_geometry(self):
        with tempfile.TemporaryDirectory() as t:
            cap = load_capture(make_capture(Path(t)))
            self.assertEqual(sorted(cap.passes), ["pmc_1", "pmc_2"])
            d = cap.passes["pmc_1"][1]
            self.assertEqual(d.geometry["Grid_Size"], 65536)
            self.assertEqual(d.geometry["Workgroup_Size_XYZ"], [256, 1, 1])
            self.assertEqual(d.duration_ns, 501)
            self.assertIn("SQ_BUSY_CU_CYCLES", d.counters)
            self.assertNotIn("SQ_WAIT_ANY", d.counters, "pass 2 counters must not leak into pass 1")
            self.assertEqual(cap.gpu_agent("Agent 2")["Cu_Count"], 256)

    def test_rocpd_database_is_reported_not_guessed(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "host").mkdir()
            (Path(t) / "host" / "123_results.db").write_bytes(b"SQLite format 3\0")
            cap = load_capture(t)
            self.assertTrue(any("rocpd" in w for w in cap.warnings))

    def test_gfx_version(self):
        self.assertEqual(gfx_from_version(90500), "gfx950")
        self.assertEqual(gfx_from_version(120500), "gfx1250")
        self.assertEqual(gfx_from_version(90402), "gfx942")
        self.assertIsNone(gfx_from_version("n/a"))


class EvaluatorTests(unittest.TestCase):
    def d(self, **counters):
        return Dispatch("pmc_1", 1, KERNEL, start_ns=100, end_ns=600, geometry={"VGPR_Count": 64, "Accum_VGPR_Count": 0},
                        counters=counters)

    def ev(self, formula, rvars=None, **counters):
        return evaluate_metric(tiny_data({"m": formula, "kernel_ns": "End_Timestamp - Start_Timestamp"}), "m",
                               self.d(**counters), rvars or {"num_xcd": 8, "cu_per_gpu": 256})

    def test_ok_with_notes_stripped(self):
        r = self.ev("512 * A / kernel_ns  [GFLOP/s]; peak = max_sclk * 8192", A=1000)
        self.assertEqual((r["status"], r["value"]), ("ok", 512 * 1000 / 500))

    def test_missing_lists_names(self):
        r = self.ev("100 * A / (A + B)", A=1)
        self.assertEqual(r["status"], "missing")
        self.assertEqual(r["missing"], ["B"])

    def test_division_by_zero_is_undefined_not_zero(self):
        r = self.ev("A / B", A=1, B=0)
        self.assertEqual(r["status"], "undefined")
        self.assertIsNone(r["value"])

    def test_per_xcd_and_functions(self):
        r = self.ev("100 * SQ_BUSY_CU_CYCLES / (GRBM_GUI_ACTIVE_PER_XCD * cu_per_gpu)", GRBM_GUI_ACTIVE=8000, SQ_BUSY_CU_CYCLES=128000)
        self.assertAlmostEqual(r["value"], 100 * 128000 / (1000 * 256))
        self.assertTrue(any("num_xcd" in a for a in r["assumptions"]))
        r = self.ev("min(8, floor(512 / align8(2 * (VGPR_Count + Accum_VGPR_Count))))  - note")
        self.assertEqual(r["value"], 4)

    def test_reduce_sum_ok_reduce_max_refused(self):
        r = self.ev("reduce(A,sum)/reduce(B,sum)", A=6, B=3)
        self.assertEqual((r["status"], r["value"]), ("ok", 2))
        self.assertTrue(r["assumptions"])
        r = self.ev("reduce(A,max)/reduce(B,max)", A=6, B=3)
        self.assertEqual(r["status"], "not-evaluable")
        self.assertIn("per-instance", r["detail"])

    def test_prose_lists_and_placeholders_are_not_evaluable(self):
        self.assertEqual(self.ev("wall time per call - sum(kernel_ns)")["status"], "not-evaluable")
        self.assertEqual(self.ev("A, B (A/B delta; nondeterministic)", A=1, B=2)["status"], "not-evaluable")
        self.assertEqual(self.ev("512 * SQ_INSTS_VALU_MFMA_MOPS_<dtype> / X")["status"], "not-evaluable")
        self.assertEqual(self.ev("SPI_Q{0..5}_OCC")["status"], "not-evaluable")

    def test_expression_part(self):
        self.assertEqual(expression_part("100 - 100 * (A + B) / C"), "100 - 100 * (A + B) / C")
        self.assertEqual(expression_part("A / B  (note)"), "A / B")


class AnalyzeTests(unittest.TestCase):
    def test_cross_pass_metric_is_refused_not_spliced(self):
        data = tiny_data({"busy_per_wait": "SQ_BUSY_CU_CYCLES / SQ_WAIT_ANY", "l2": "100 * TCC_HIT_sum / (TCC_HIT_sum + TCC_MISS_sum)",
                          "dep": "SQ_WAIT_ANY / SQ_WAVE_CYCLES", "absent": "NOT_COLLECTED / 2"})
        with tempfile.TemporaryDirectory() as t:
            cap = load_capture(make_capture(Path(t)))
            k = analyze_run.analyze_capture(cap, data, None, {})[KERNEL]
            self.assertEqual(k["metrics"]["l2"]["status"], "ok")
            self.assertAlmostEqual(k["metrics"]["l2"]["stats"]["median"], 90.0)
            self.assertEqual(k["metrics"]["busy_per_wait"]["status"], "cross-pass")
            self.assertIn("not spliced", k["metrics"]["busy_per_wait"]["detail"])
            self.assertEqual(k["metrics"]["dep"]["status"], "undefined")
            self.assertEqual(k["metrics"]["absent"]["status"], "missing")
            self.assertEqual(k["derived_geometry"]["workgroups"], 256)
            self.assertEqual(k["derived_geometry"]["waves_per_workgroup"], 4)
            self.assertEqual(k["dispatches_per_pass"], {"pmc_1": 2, "pmc_2": 2})

    def test_gfx1250_reads_vendor_derived_metric_and_headline_and_page_ids(self):
        try:
            wiki = kernel_wiki_root()
        except FileNotFoundError:
            self.skipTest("kernel-wiki not installed next to this skill")
        data = load_arch_data(wiki, gfx="gfx1250")
        self.assertIsNotNone(data)
        with tempfile.TemporaryDirectory() as t:
            cap = make_capture(Path(t) / "c", gfx_version=120500,
                               passes={"pmc_1": {"XDLPipelineUtil": 37.5, "SQ_PERF_SEL_BUSY_CYCLES": 100}})
            k = analyze_run.analyze_capture(load_capture(cap), data, None, {})[KERNEL]
            w = k["metrics"]["wmma_pipe_util"]
            self.assertEqual(w["status"], "ok")
            self.assertEqual(w["stats"]["median"], 37.5)
            self.assertEqual(w["verdict"], "unvalidated")
            self.assertTrue(any("XDLPipelineUtil" in a for a in w["assumptions"]))
            self.assertGreater(len(k["headline"]), 5, "gfx1250 headline comes from its own bottleneck metrics")
            md = analyze_run.render_bottlenecks("t", data, {KERNEL: k})
            self.assertIn("get_page.py mi450-bottleneck-", md)
            self.assertNotIn("pattern-", md.split("get_page.py")[1][:40])

    def test_end_to_end_with_kernel_wiki_and_report(self):
        try:
            wiki = kernel_wiki_root()
        except FileNotFoundError:
            self.skipTest("kernel-wiki not installed next to this skill")
        self.assertIsNotNone(load_arch_data(wiki, gfx="gfx950"))
        with tempfile.TemporaryDirectory() as t:
            a = make_capture(Path(t) / "a")
            b = make_capture(Path(t) / "b", passes={"pmc_1": {"GRBM_GUI_ACTIVE": 8000, "SQ_BUSY_CU_CYCLES": 256000,
                                                              "TCC_HIT_sum": 50, "TCC_MISS_sum": 50}})
            unknown = make_capture(Path(t) / "u", gfx_version=110000)
            run = Path(t) / "run"
            with redirect_stdout(io.StringIO()):
                analyze_run.main(["--run-dir", str(run), "--capture", str(a), "--tag", "base", "--capture", str(b), "--tag", "opt",
                                  "--capture", str(unknown), "--tag", "rdna"])
                make_report.main(["--run-dir", str(run), "--tag", "base", "--tag", "opt"])
            an = run / "analysis"
            for f in ("summary_base.txt", "metrics_base.json", "bottlenecks_base.md", "compare_base_vs_opt.txt", "summary_rdna.txt"):
                self.assertTrue((an / f).exists(), f)
            m = json.loads((an / "metrics_base.json").read_text(encoding="utf-8"))
            cu = m["kernels"][KERNEL]["metrics"]["cu_util"]
            self.assertEqual(cu["verdict"], "formula-ok")
            self.assertAlmostEqual(cu["stats"]["median"], 100 * 128000 / (1000 * 256))
            rdna = json.loads((an / "metrics_rdna.json").read_text(encoding="utf-8"))
            self.assertIn("NOT computed", rdna["arch_note"])
            self.assertEqual(rdna["kernels"][KERNEL]["metrics"], {}, "no formulas borrowed from another generation")
            self.assertFalse((an / "bottlenecks_rdna.md").exists())
            self.assertIn("cu_util", (an / "compare_base_vs_opt.txt").read_text(encoding="utf-8"))
            report = (run / "REPORT.md").read_text(encoding="utf-8")
            self.assertIn("| `cu_util` |", report)
            self.assertIn("Metrics not computed (missing is not zero)", report)
            with redirect_stdout(io.StringIO()), self.assertRaises(SystemExit):
                make_report.main(["--run-dir", str(run)])


if __name__ == "__main__":
    unittest.main()
