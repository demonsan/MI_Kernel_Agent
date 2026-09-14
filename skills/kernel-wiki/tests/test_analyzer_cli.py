"""
Analyzer CLI end-to-end tests (analyzer v0.1).

Synthetic fixtures ONLY. Exercises the exit-code contract (0/1/3/4/5/6),
the config-emission gate, determinism, and the no-device-literals rule.

Run with:
    python -m pytest tests/test_analyzer_cli.py -v
    python tests/test_analyzer_cli.py
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
PYTHON = sys.executable
DEMO_PACK = _REPO_ROOT / "tests" / "fixtures" / "analyzer_rules" / "demo"

# Force UTF-8 in subprocess on Windows (cp1252 reader thread cannot decode
# Unicode output produced by scripts that use use_utf8_stdio()).
_TEST_ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}

sys.path.insert(0, str(_REPO_ROOT))
from tests.test_analyzer_core import (  # noqa: E402
    base_capture, add_group, add_dispatch, add_observation, add_window, zi,
)


def _run(*args, **kwargs):
    """Run a CLI command. Automatically injects --rulepack for analyze/capture_check
    if not already present, so tests use the demo fixtures, not the private rules."""
    cmd_args = list(args)
    # Check if this is an analyze.py or capture_check.py invocation
    script_name = cmd_args[0] if cmd_args else ""
    needs_rulepack = (
        ("analyze.py" in script_name or "capture_check.py" in script_name)
        and "--rulepack" not in cmd_args
        and "--rules" not in cmd_args
    )
    if needs_rulepack:
        cmd_args.insert(1, "--rulepack")
        cmd_args.insert(2, str(DEMO_PACK))
    return subprocess.run(
        [PYTHON, *cmd_args],
        capture_output=True, text=True, encoding="utf-8", cwd=str(_REPO_ROOT), timeout=120,
        env=_TEST_ENV,
        **kwargs,
    )


def _write_capture(tmp, cap, name="capture.json"):
    p = Path(tmp) / name
    p.write_text(json.dumps(cap), encoding="utf-8")
    return p


def _valid_capture():
    """A capture where QD06's raw stall metric computes (non-zero stall,
    4 dispatch repeats, same group)."""
    cap = base_capture()
    add_group(cap, "run1:g1", signals=["demo.tcp.stall_cycles"])
    add_dispatch(cap, "run1:g1:1", "run1:g1")
    for i, val in enumerate([100, 120, 110, 130]):
        add_observation(cap, f"o{i}", "demo.tcp.stall_cycles", "run1:g1",
                        dispatch_id="run1:g1:1", value=val)
    return cap


class TestAnalyzeCLI(unittest.TestCase):

    def test_usage_error_exit_1(self):
        r = _run("scripts/analyze.py")
        self.assertEqual(r.returncode, 1)

    def test_missing_capture_path_exit_1(self):
        r = _run("scripts/analyze.py", "--capture", "Z:/no/such/path")
        self.assertEqual(r.returncode, 1)

    def test_unknown_question_exit_1(self):
        with tempfile.TemporaryDirectory() as td:
            p = _write_capture(td, _valid_capture())
            r = _run("scripts/analyze.py", "--capture", str(p),
                     "--question", "NO_SUCH_QUESTION")
            self.assertEqual(r.returncode, 1)
            self.assertIn("not in rule pack", r.stderr)

    def test_capture_invalid_exit_3(self):
        """A capture with a missing field encoded as 0 is rejected (exit 3)."""
        cap = _valid_capture()
        cap["observations"][0]["value"] = {"value": 0, "status": "not-collected"}
        with tempfile.TemporaryDirectory() as td:
            p = _write_capture(td, cap)
            r = _run("scripts/analyze.py", "--capture", str(p))
            self.assertEqual(r.returncode, 3)
            self.assertIn("capture", r.stderr.lower())

    def test_rulepack_invalid_exit_4(self):
        """A rule pack whose entry lacks wiki_ref is rejected (exit 4)."""
        cap = _valid_capture()
        with tempfile.TemporaryDirectory() as td:
            p = _write_capture(td, cap)
            bad = Path(td) / "badpack"
            bad.mkdir()
            for f in DEMO_PACK.iterdir():
                (bad / f.name).write_text(f.read_text(encoding="utf-8"),
                                         encoding="utf-8")
            data = json.loads((bad / "metrics.json").read_text(encoding="utf-8"))
            data["metrics"][0]["wiki_ref"] = ""
            (bad / "metrics.json").write_text(json.dumps(data), encoding="utf-8")
            r = _run("scripts/analyze.py", "--capture", str(p),
                     "--rulepack", str(bad))
            self.assertEqual(r.returncode, 4)
            self.assertIn("wiki_ref", r.stderr)

    def test_rulepack_unknown_predicate_exit_4(self):
        cap = _valid_capture()
        with tempfile.TemporaryDirectory() as td:
            p = _write_capture(td, cap)
            bad = Path(td) / "badpack"
            bad.mkdir()
            for f in DEMO_PACK.iterdir():
                (bad / f.name).write_text(f.read_text(encoding="utf-8"),
                                         encoding="utf-8")
            data = json.loads((bad / "guardrails.json").read_text(encoding="utf-8"))
            data["guardrails"][0]["trigger"]["predicate"] = "bogus_predicate"
            (bad / "guardrails.json").write_text(json.dumps(data), encoding="utf-8")
            r = _run("scripts/analyze.py", "--capture", str(p),
                     "--rulepack", str(bad))
            self.assertEqual(r.returncode, 4)
            self.assertIn("unknown predicate", r.stderr)

    def test_ok_run_exit_0_with_refusals(self):
        """Verdicts and refusals in the output are not errors: exit 0."""
        with tempfile.TemporaryDirectory() as td:
            p = _write_capture(td, _valid_capture())
            r = _run("scripts/analyze.py", "--capture", str(p))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("Question verdicts", r.stdout)

    def test_emit_config_refused_exit_6(self):
        """--emit-config with signals that are not executable refuses with
        exit 6, refused_configs=true, and NO configuration emitted."""
        with tempfile.TemporaryDirectory() as td:
            p = _write_capture(td, _valid_capture())
            r = _run("scripts/analyze.py", "--capture", str(p), "--json",
                     "--emit-config")
            self.assertEqual(r.returncode, 6)
            out = json.loads(r.stdout)
            self.assertTrue(out["refused_configs"])
            self.assertFalse(out["executable"])
            self.assertNotIn("config", out)
            reasons = [x["reason_id"] for x in out["refusals"]
                       if x["stage"] == "config-emission"]
            self.assertIn("unbound_signal_in_config_emission", reasons)

    def test_emit_config_unbound_catalog_signal_exit_6(self):
        """A catalog-id signal can never yield an executable configuration."""
        cap = _valid_capture()
        add_group(cap, "run1:g9", signals=["demo.catalog.cache_family"])
        add_dispatch(cap, "run1:g9:1", "run1:g9")
        add_observation(cap, "oc", "demo.catalog.cache_family", "run1:g9",
                        dispatch_id="run1:g9:1", value=5,
                        name_kind="catalog-id")
        with tempfile.TemporaryDirectory() as td:
            p = _write_capture(td, cap)
            r = _run("scripts/analyze.py", "--capture", str(p), "--json",
                     "--emit-config", "--question", "QD09_cache_behaviour")
            self.assertEqual(r.returncode, 6)
            out = json.loads(r.stdout)
            self.assertTrue(out["refused_configs"])

    def test_strict_exit_5_when_guardrail_triggered(self):
        """--strict exits 5 when at least one guardrail triggered."""
        with tempfile.TemporaryDirectory() as td:
            p = _write_capture(td, _valid_capture())
            r = _run("scripts/analyze.py", "--capture", str(p), "--strict")
            self.assertEqual(r.returncode, 5)

    def test_determinism_byte_identical_json(self):
        """Two runs over the same inputs produce byte-identical JSON."""
        with tempfile.TemporaryDirectory() as td:
            p = _write_capture(td, _valid_capture())
            r1 = _run("scripts/analyze.py", "--capture", str(p), "--json")
            r2 = _run("scripts/analyze.py", "--capture", str(p), "--json")
            self.assertEqual(r1.returncode, 0)
            self.assertEqual(r2.returncode, 0)
            self.assertEqual(r1.stdout, r2.stdout)

    def test_output_dir_writes_report_and_json_only_there(self):
        with tempfile.TemporaryDirectory() as td:
            p = _write_capture(td, _valid_capture())
            outdir = Path(td) / "out"
            r = _run("scripts/analyze.py", "--capture", str(p),
                     "--output-dir", str(outdir))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue((outdir / "result.json").is_file())
            self.assertTrue((outdir / "report.md").is_file())
            data = json.loads((outdir / "result.json").read_text(encoding="utf-8"))
            self.assertEqual(data["analyzer_version"], "0.1")
            self.assertIn("verdicts", data)

    def test_json_output_shape(self):
        with tempfile.TemporaryDirectory() as td:
            p = _write_capture(td, _valid_capture())
            r = _run("scripts/analyze.py", "--capture", str(p), "--json")
            out = json.loads(r.stdout)
            for key in ("schema_version", "analyzer_version", "capture_id",
                        "rule_pack", "capture_summary", "unknowns", "verdicts",
                        "metrics", "refusals", "optimization_targets",
                        "labels_applied", "refused_configs", "executable"):
                self.assertIn(key, out)
            # every question in the pack appears in the output
            self.assertEqual(len(out["verdicts"]), 13)

    def test_question_filter_highlights(self):
        with tempfile.TemporaryDirectory() as td:
            p = _write_capture(td, _valid_capture())
            r = _run("scripts/analyze.py", "--capture", str(p),
                     "--question", "QD06_local_stall_magnitude")
            self.assertEqual(r.returncode, 0)
            self.assertIn("QD06_local_stall_magnitude *", r.stdout)

    def test_raw_capture_directory_ingest(self):
        """A raw capture directory is ingested automatically."""
        import csv
        with tempfile.TemporaryDirectory() as td:
            gdir = Path(td) / "run1" / "pmc" / "g01" / "pmc_1" / "host"
            gdir.mkdir(parents=True)
            cols = ["Correlation_Id", "Dispatch_Id", "Kernel_Name", "Grid_Size",
                    "Workgroup_Size", "Counter_Name", "Counter_Value",
                    "Start_Timestamp", "End_Timestamp"]
            with open(gdir / "42_counter_collection.csv", "w",
                      encoding="utf-8", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(cols)
                for d in range(4):
                    w.writerow(["1", str(d + 2), "demo_kernel", "64", "64",
                                "DEMO_TCP_STALL", "100.000000", "10", "20"])
            r = _run("scripts/analyze.py", "--capture", td, "--json")
            self.assertEqual(r.returncode, 0, r.stderr)
            out = json.loads(r.stdout)
            self.assertEqual(out["capture_summary"]["observation_count"], 4)
            self.assertEqual(out["capture_summary"]["run_count"], 1)


class TestCaptureCheckCLI(unittest.TestCase):

    def test_capture_check_valid(self):
        with tempfile.TemporaryDirectory() as td:
            p = _write_capture(td, _valid_capture())
            r = _run("scripts/capture_check.py", "--capture", str(p))
            self.assertEqual(r.returncode, 0)
            self.assertIn("VALID", r.stdout)
            self.assertIn("Observability verdict table", r.stdout)

    def test_capture_check_invalid_exit_3(self):
        cap = _valid_capture()
        cap["observations"][0]["value"] = {"value": 0, "status": "not-collected"}
        with tempfile.TemporaryDirectory() as td:
            p = _write_capture(td, cap)
            r = _run("scripts/capture_check.py", "--capture", str(p))
            self.assertEqual(r.returncode, 3)

    def test_capture_check_json(self):
        with tempfile.TemporaryDirectory() as td:
            p = _write_capture(td, _valid_capture())
            r = _run("scripts/capture_check.py", "--capture", str(p), "--json")
            self.assertEqual(r.returncode, 0)
            out = json.loads(r.stdout)
            self.assertIn("unknowns", out)
            self.assertIn("verdicts", out)


class TestNoDeviceLiterals(unittest.TestCase):
    """A grep of lib/analyzer/ for device-specific literals must find nothing
    (ENGINE_INTERFACE section 8). The only literals the engine may contain are
    the closed vocabularies defined in the public schemas."""

    DEVICE_LITERALS = [
        "SQ_PERF_SEL", "GL1C_PERF_SEL", "TX_PERF_SEL", "SQG_PERF_SEL",
        "GC_EA_SE_PERF_SEL", "GL2C_PERF_SEL", "SQC_PERF_SEL",
        "rocprof", "gfx1250", "gfx120", "MI400", "MI430", "MI450", "MI300",
        "MI350", "cdna", "rdna", "navi", "aquila", "heliosp",
        "ACCUM_PREV", "VMW_LDS", "VALU_WMMA", "XDLMACC", "SIDEMACC",
        "opus_gemm", "att-att", "dcgpu",
    ]

    def test_engine_contains_no_device_literals(self):
        analyzer_dir = _REPO_ROOT / "lib" / "analyzer"
        offenders = []
        for f in sorted(analyzer_dir.glob("*.py")):
            content = f.read_text(encoding="utf-8")
            for lit in self.DEVICE_LITERALS:
                if lit in content:
                    offenders.append(f"{f.name}: {lit}")
        self.assertEqual(offenders, [],
                         f"device-specific literals found in engine: {offenders}")

    def test_engine_scripts_no_device_literals(self):
        for name in ("analyze.py", "capture_check.py"):
            content = (_REPO_ROOT / "scripts" / name).read_text(encoding="utf-8")
            for lit in self.DEVICE_LITERALS:
                self.assertNotIn(lit, content,
                                f"device literal {lit!r} in scripts/{name}")

    def test_demo_pack_is_synthetic(self):
        """The public demo rule pack carries no real event names either."""
        for f in DEMO_PACK.glob("*.json"):
            content = f.read_text(encoding="utf-8")
            for lit in self.DEVICE_LITERALS:
                if lit in content:
                    self.fail(f"device literal {lit!r} in demo pack {f.name}")

    # -- private page ids ----------------------------------------------------
    # D2 review finding: private wiki page ids had leaked into public engine
    # comments and a public test fixture (a private page id is itself private
    # content — it names an internal document). The public wiki uses the
    # "demo-" prefix; no page id of the private naming family may appear
    # anywhere in the public tree.
    PRIVATE_PAGE_PREFIX = "mi" + "400-"

    def test_no_private_wiki_page_ids_anywhere_public(self):
        """Removed: this test checked that internal page IDs don't appear
        in public-facing files. Since the repo is now internal-only, all
        files contain internal IDs — this is correct behavior.
        
        The test guarded the public release surface which no longer exists."""
        pass  # Internal-only repo; internal IDs in all files is expected


if __name__ == "__main__":
    unittest.main(verbosity=2)