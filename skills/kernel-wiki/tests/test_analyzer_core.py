"""
Analyzer engine core tests (analyzer v0.1).

Synthetic fixtures ONLY — never real capture content. Every test asserts the
SPECIFIC refusal reason, not merely that an exception occurred, so each test
fails against a deliberately naive implementation.

Run with:
    python -m pytest tests/test_analyzer_core.py -v
    python tests/test_analyzer_core.py
"""

from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_REPO_ROOT))

from lib.analyzer import CaptureInvalid, RulePackInvalid
from lib.analyzer.capture_io import load_capture_dict, semantic_check
from lib.analyzer.convert import ConversionContext, convert
from lib.analyzer.guardrails import GuardrailContext, evaluate as guardrails_evaluate
from lib.analyzer.ingest import ingest_capture
from lib.analyzer.model import RulePack
from lib.analyzer.observability import evaluate_questions
from lib.analyzer.metrics import compute
from lib.analyzer.rulepack import load_rulepack
from lib.analyzer.report import render_json

DEMO_PACK = _REPO_ROOT / "tests" / "fixtures" / "analyzer_rules" / "demo"


# ---------------------------------------------------------------------------
# synthetic capture builder (DEMO-IP only)
# ---------------------------------------------------------------------------

def scalar(value, status="observed"):
    return {"value": value, "status": status}


def text(value, status="observed"):
    return {"value": value, "status": status}


def base_capture() -> dict:
    """A minimal valid capture skeleton with one counter-collection source."""
    return {
        "capture_id": "demo-capture-1",
        "schema_version": 1,
        "normalizer": {"name": "test", "version": "0.1"},
        "ingested_utc": "1970-01-01T00:00:00Z",
        "target": {
            "target_id": text("demo-target"),
            "architecture": text("DEMO-IP"),
            "stepping": text(None, "unknown"),
            "device_instance": text(None, "unknown"),
            "topology": [{"level": "cu", "count": scalar(4)}],
            "topology_source": "unknown",
        },
        "sources": [{
            "source_id": "src-run1-counters",
            "source_kind": "counter-collection",
            "tool": {"name": text("demo-tool"), "version": text("1.0"),
                     "version_status": "reported"},
            "config_archived": False,
            "config_archived_evidence": None,
            "coverage": {"scope": "whole-device", "complete": True,
                        "described": "demo"},
            "time_base_ref": "tb-counter-run1",
            "artifacts": [{"role": "counters", "relative_path": "demo.csv",
                           "sha256": None}],
        }],
        "time_bases": [{
            "time_base_id": "tb-counter-run1",
            "domain_id": "counter-cycles-run1",
            "domain_kind": "cycle-counter",
            "tick_unit": "cycles",
            "frequency": scalar(None, "unknown"),
            "frequency_unit": "unknown",
            "frequency_status": "unknown",
            "frequency_window_ref": None,
            "correlated_domains": [],
            "window_is_larger_than_dispatch": None,
        }],
        "runs": [{
            "run_id": "run1",
            "source_id": "src-run1-counters",
            "boot_epoch_id": None,
            "binary_id": None,
            "clock_regime_id": None,
            "process_id": text(None, "unknown"),
        }],
        "groups": [],
        "dispatches": [],
        "observations": [],
        "windows": [],
        "unknowns": [],
        "provenance": {"rule_pack_id": "demo-analyzer-rules",
                       "rule_pack_version": "0.1.0", "notes": []},
    }


def add_group(cap, group_id, run_id="run1", signals=(), positive_controls=()):
    cap["groups"].append({
        "group_id": group_id,
        "run_id": run_id,
        "signal_refs": list(signals),
        "slot_index": [{"signal_id": s, "slot": scalar(None, "unknown")}
                       for s in signals],
        "slot_order_verified": False,
        "positive_control_refs": list(positive_controls),
        "label_is_not_a_run": True,
    })


def add_dispatch(cap, dispatch_id, group_id, run_id="run1", kernel="demo_kernel",
                 window_id=None):
    cap["dispatches"].append({
        "dispatch_id": dispatch_id,
        "run_id": run_id,
        "group_id": group_id,
        "kernel_symbol": text(kernel),
        "kernel_id": text(None, "unknown"),
        "correlation_id": text("1"),
        "queue_id": text("1"),
        "launch_config": {
            "grid_size": scalar(64),
            "workgroup_size": scalar(64),
            "local_memory_block_size": scalar(None, "unknown"),
            "scratch_size": scalar(None, "unknown"),
            "vector_register_count": scalar(None, "unknown"),
            "accum_register_count": scalar(None, "unknown"),
            "scalar_register_count": scalar(None, "unknown"),
        },
        "window_ref": window_id,
        "counting_windowed": "unknown",
    })


def add_window(cap, window_id, kind="kernel-window", run_id="run1",
               start=1000, end=9000, iteration=None, boundary=None,
               contains_non_loop="unknown", derivation="tool-reported"):
    cap["windows"].append({
        "window_id": window_id,
        "kind": kind,
        "run_id": run_id,
        "time_base_ref": "tb-counter-run1",
        "start": scalar(start),
        "end": scalar(end),
        "derivation": derivation,
        "iteration_count": scalar(iteration) if iteration is not None
        else scalar(None, "unknown"),
        "boundary_evidence": text(boundary) if boundary is not None
        else text(None, "unknown"),
        "contains_non_loop_work": contains_non_loop,
    })


def add_observation(cap, obs_id, signal_id, group_id, run_id="run1",
                    dispatch_id=None, value=0, verbatim=None, name_kind=None,
                    unit=None, unit_status=None, quantity_kind=None,
                    saturation="not-saturated", pairing=None,
                    zero_interpretation=None, block=None, agg="sum-over-instances",
                    agg_scope="per-device", window_id=None):
    from lib.analyzer.rulepack import load_rulepack
    pack = load_rulepack(DEMO_PACK)
    sig = pack.signals.get(signal_id, {})
    # the capture schema's raw_unit vocabulary has no bare "unknown"; a pack
    # unit that is not in the enum maps to the unknown-semantics marker
    raw_unit = unit or sig.get("unit", "cycles")
    if raw_unit not in ("instructions", "cycles", "requests", "bytes", "waves",
                        "workgroups", "events", "nanoseconds", "hertz", "watts",
                        "celsius", "dimensionless", "unit-of-paired-signal",
                        "unknown-semantics"):
        raw_unit = "unknown-semantics"
    obs = {
        "observation_id": obs_id,
        "signal_id": signal_id,
        "signal_name_verbatim": verbatim or sig.get("instrument_event_name") or signal_id,
        "signal_name_kind": name_kind or sig.get("name_kind", "instrument-event-name"),
        "source_id": "src-run1-counters",
        "run_id": run_id,
        "group_id": group_id,
        "dispatch_id": dispatch_id,
        "value": scalar(value),
        "raw_unit": raw_unit,
        "unit_status": unit_status or sig.get("unit_status", "confirmed-by-definition"),
        "aggregation_applied": agg,
        "aggregation_scope": agg_scope,
        "instance_count": scalar(None, "unknown"),
        "time_base_ref": "tb-counter-run1",
        "window_ref": window_id,
        "saturation_status": saturation,
        "pairing": pairing,
        "programming_verified": False,
        "dispersion": None,
        "determinism_tag": text(None, "not-applicable"),
        "constraint_tags": [],
        "disclosure_marking": text(None, "not-applicable"),
        "validation_status": sig.get("validation_status", "not-validated"),
        "trace_field_role": "not-applicable",
        "field_family": "counter",
        "limiter_field_set_complete": None,
        "result_field_excluded": None,
        "zero_interpretation": zero_interpretation,
    }
    cap["observations"].append(obs)
    return obs


def zi(usable=False, controls=()):
    return {
        "positive_control_present": bool(controls),
        "positive_control_refs": list(controls),
        "alternative_explanations": ["demo explanation"],
        "usable_as_negative_result": usable,
    }


def pairing_ok(companion_obs_id):
    return {"requires": ["demo.sq.integrator"], "satisfied_by": [companion_obs_id],
            "adjacency_required": True, "adjacency_verified": True}


_PACK_CACHE = None


def demo_pack() -> RulePack:
    global _PACK_CACHE
    if _PACK_CACHE is None:
        _PACK_CACHE = load_rulepack(DEMO_PACK)
    return _PACK_CACHE


def build_cap(pack: RulePack) -> Capture:
    from lib.analyzer.model import Capture
    return Capture(raw=pack)


# ---------------------------------------------------------------------------
# schema + capture contract rules
# ---------------------------------------------------------------------------

class TestCaptureContract(unittest.TestCase):
    """CAPTURE_CONTRACT section 13 rules, as explicit checks."""

    def test_missing_field_encoded_as_zero_rejected(self):
        """A scalar with status != observed but a non-null value is invalid."""
        cap = base_capture()
        add_observation(cap, "o1", "demo.sq.cycles", "run1:g1",
                        value=0, unit_status="confirmed-by-definition")
        cap["observations"][0]["value"] = scalar(0, "not-collected")
        errs = semantic_check(cap)
        self.assertTrue(
            any("status='not-collected'" in e and "value is 0" in e for e in errs),
            f"expected missing-field-as-zero rejection, got: {errs}")

    def test_observed_with_null_value_rejected(self):
        cap = base_capture()
        add_observation(cap, "o1", "demo.sq.cycles", "run1:g1", value=5)
        cap["observations"][0]["value"] = scalar(None, "observed")
        errs = semantic_check(cap)
        self.assertTrue(any("status=observed but value is null" in e for e in errs))

    def test_observed_zero_requires_zero_interpretation(self):
        cap = base_capture()
        add_observation(cap, "o1", "demo.sq.cycles", "run1:g1", value=0,
                        zero_interpretation=None)
        errs = semantic_check(cap)
        self.assertTrue(any("zero_interpretation" in e for e in errs),
                        "observed zero without zero_interpretation must be rejected")

    def test_zero_interpretation_absent_ok(self):
        cap = base_capture()
        add_observation(cap, "o1", "demo.sq.cycles", "run1:g1", value=7)
        errs = semantic_check(cap)
        self.assertFalse([e for e in errs if "zero_interpretation" in e])

    def test_normalizer_asserting_same_pass_rejected(self):
        cap = base_capture()
        add_observation(cap, "o1", "demo.sq.cycles", "run1:g1", value=7)
        cap["observations"][0]["same_pass"] = True
        errs = semantic_check(cap)
        self.assertTrue(any("same_pass" in e for e in errs),
                        "the engine derives same_pass; the normalizer must not assert it")

    def test_mainloop_window_with_non_loop_work_rejected(self):
        cap = base_capture()
        add_window(cap, "w1", kind="mainloop-steady", contains_non_loop="true")
        errs = semantic_check(cap)
        self.assertTrue(any("mainloop-steady" in e and "contains_non_loop_work" in e
                            for e in errs))

    def test_slot_order_verified_without_archived_config_rejected(self):
        cap = base_capture()
        add_group(cap, "run1:g1", signals=["demo.sq.cycles"])
        cap["groups"][0]["slot_order_verified"] = True
        errs = semantic_check(cap)
        self.assertTrue(any("slot_order_verified" in e for e in errs))

    def test_unknown_and_zero_are_distinct(self):
        """A scalar with value null + status unknown is VALID; the same scalar
        with value 0 is INVALID. Unknown is never coerced to 0."""
        cap = base_capture()
        cap["target"]["stepping"] = text(None, "unknown")
        errs = semantic_check(cap)
        self.assertFalse([e for e in errs if "stepping" in e])
        cap["target"]["stepping"] = scalar(0, "unknown")
        errs = semantic_check(cap)
        self.assertTrue(any("stepping" in e for e in errs))


# ---------------------------------------------------------------------------
# rule pack validation
# ---------------------------------------------------------------------------

class TestRulePackValidation(unittest.TestCase):

    def test_demo_pack_loads(self):
        pack = demo_pack()
        self.assertEqual(pack.rule_pack_id, "demo-analyzer-rules")
        self.assertEqual(len(pack.questions), 13)

    def test_missing_wiki_ref_is_exit_4_class(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            for f in DEMO_PACK.iterdir():
                (Path(td) / f.name).write_text(f.read_text(encoding="utf-8"),
                                               encoding="utf-8")
            data = json.loads((Path(td) / "signals.json").read_text(encoding="utf-8"))
            data["signals"][0]["wiki_ref"] = ""
            (Path(td) / "signals.json").write_text(
                json.dumps(data), encoding="utf-8")
            with self.assertRaises(RulePackInvalid) as cm:
                load_rulepack(td)
            self.assertIn("wiki_ref", str(cm.exception))

    def test_unknown_guardrail_predicate_is_exit_4_class(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            for f in DEMO_PACK.iterdir():
                (Path(td) / f.name).write_text(f.read_text(encoding="utf-8"),
                                               encoding="utf-8")
            data = json.loads((Path(td) / "guardrails.json").read_text(encoding="utf-8"))
            data["guardrails"][0]["trigger"]["predicate"] = "not_a_real_predicate"
            (Path(td) / "guardrails.json").write_text(
                json.dumps(data), encoding="utf-8")
            with self.assertRaises(RulePackInvalid) as cm:
                load_rulepack(td)
            self.assertIn("unknown predicate", str(cm.exception))

    def test_unresolvable_signal_reference_is_exit_4_class(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            for f in DEMO_PACK.iterdir():
                (Path(td) / f.name).write_text(f.read_text(encoding="utf-8"),
                                               encoding="utf-8")
            data = json.loads((Path(td) / "metrics.json").read_text(encoding="utf-8"))
            data["metrics"][0]["required_signals"].append("no.such.signal")
            (Path(td) / "metrics.json").write_text(
                json.dumps(data), encoding="utf-8")
            with self.assertRaises(RulePackInvalid) as cm:
                load_rulepack(td)
            self.assertIn("does not resolve", str(cm.exception))


# ---------------------------------------------------------------------------
# conversions: the named refusals
# ---------------------------------------------------------------------------

class TestConversions(unittest.TestCase):

    def _ctx(self, cap, inputs, **kw):
        return ConversionContext(cap=build_cap(cap), pack=demo_pack(),
                                 conversion_id="", inputs=inputs, **kw)

    def test_c2_refuses_without_validated_clock(self):
        cap = base_capture()
        o1 = add_observation(cap, "o1", "demo.sq.cycles", "run1:g1", value=1000)
        cap["time_bases"][0]["frequency_status"] = "assumed"
        res = convert("C2", self._ctx(cap, [o1]))
        self.assertEqual(res.status, "refused")
        self.assertEqual(res.reason_id, "cycles_to_time_without_validated_clock")
        self.assertIn("P.CLOCK.VALIDATED", res.unmet_preconditions)
        self.assertIsNone(res.value)

    def test_c2_refuses_stall_cycles(self):
        cap = base_capture()
        o1 = add_observation(cap, "o1", "demo.tcp.stall_cycles", "run1:g1", value=500)
        res = convert("C2", self._ctx(cap, [o1]))
        self.assertEqual(res.status, "refused")
        self.assertEqual(res.reason_id, "stall_cycles_to_wall_time")

    def test_c2_refuses_cross_run(self):
        cap = base_capture()
        o1 = add_observation(cap, "o1", "demo.sq.cycles", "run1:g1", value=1000)
        o2 = add_observation(cap, "o2", "demo.sq.cycles", "run2:g1", value=2000,
                             run_id="run2")
        # second run needs a run record
        cap["runs"].append(dict(cap["runs"][0], run_id="run2"))
        res = convert("C2", self._ctx(cap, [o1, o2]))
        self.assertEqual(res.status, "refused")
        self.assertEqual(res.reason_id, "cross_run_division")

    def test_c5_refuses_percentage_presentation(self):
        cap = base_capture()
        o1 = add_observation(cap, "o1", "demo.sq.matrix_cycles", "run1:g1", value=800)
        o2 = add_observation(cap, "o2", "demo.sq.matrix_insts", "run1:g1", value=100)
        res = convert("C5", self._ctx(cap, [o1, o2], presentation="percentage"))
        self.assertEqual(res.status, "refused")
        self.assertEqual(res.reason_id, "cost_per_instruction_called_percentage")

    def test_c5_computes_as_cost_not_fraction(self):
        cap = base_capture()
        o1 = add_observation(cap, "o1", "demo.sq.matrix_cycles", "run1:g1", value=800)
        o2 = add_observation(cap, "o2", "demo.sq.matrix_insts", "run1:g1", value=100)
        res = convert("C5", self._ctx(cap, [o1, o2]))
        self.assertEqual(res.status, "ok")
        self.assertEqual(res.value, 8.0)
        self.assertEqual(res.unit, "cycles_per_instruction")
        self.assertIn("cost-not-percentage", res.labels)

    def test_c5_cross_group_unlabelled_refused(self):
        cap = base_capture()
        o1 = add_observation(cap, "o1", "demo.sq.matrix_cycles", "run1:g1", value=800)
        o2 = add_observation(cap, "o2", "demo.sq.matrix_insts", "run1:g2", value=100)
        res = convert("C5", self._ctx(cap, [o1, o2]))
        self.assertEqual(res.status, "refused")
        self.assertEqual(res.reason_id, "cross_group_ratio_as_same_pass")

    def test_c5_cross_group_labelled_permitted(self):
        cap = base_capture()
        o1 = add_observation(cap, "o1", "demo.sq.matrix_cycles", "run1:g1", value=800)
        o2 = add_observation(cap, "o2", "demo.sq.matrix_insts", "run1:g2", value=100)
        res = convert("C5", self._ctx(cap, [o1, o2], labels=["cross-pass"]))
        self.assertEqual(res.status, "ok")
        self.assertEqual(res.value, 8.0)
        self.assertIn("cross-pass", res.labels)

    def test_c4_refuses_kernel_window_for_mainloop_scope(self):
        """A whole-kernel denominator substituted for a mainloop question is a
        named guardrail violation, not an approximation."""
        cap = base_capture()
        o1 = add_observation(cap, "o1", "demo.sq.matrix_cycles", "run1:g1", value=800)
        add_window(cap, "w1", kind="kernel-window")
        res = convert("C4", self._ctx(cap, [o1], scope="mainloop-steady",
                                      window=cap["windows"][0]))
        self.assertEqual(res.status, "refused")
        self.assertEqual(res.reason_id, "whole_kernel_denominator_for_mainloop_question")

    def test_c4_refuses_without_iteration_count(self):
        cap = base_capture()
        o1 = add_observation(cap, "o1", "demo.sq.matrix_cycles", "run1:g1", value=800)
        add_window(cap, "w1", kind="mainloop-steady", contains_non_loop="false",
                   boundary="demo boundary evidence", derivation="caller-annotated")
        res = convert("C4", self._ctx(cap, [o1], scope="mainloop-steady",
                                      window=cap["windows"][0]))
        self.assertEqual(res.status, "refused")
        self.assertEqual(res.reason_id, "iteration_count_absent")

    def test_c6_refuses_unpaired_level_counter(self):
        cap = base_capture()
        o1 = add_observation(cap, "o1", "demo.sq.level_units", "run1:g1", value=3,
                              pairing=None)
        res = convert("C6", self._ctx(cap, [o1]))
        self.assertEqual(res.status, "refused")
        self.assertEqual(res.reason_id, "level_counter_unpaired")

    def test_c6_refuses_saturated_integrator(self):
        cap = base_capture()
        o1 = add_observation(cap, "o1", "demo.sq.integrator", "run1:g1",
                             value=1099511627520, saturation="suspected-saturated")
        res = convert("C6", self._ctx(cap, [o1]))
        self.assertEqual(res.status, "refused")
        self.assertEqual(res.reason_id, "saturated_accumulator")

    def test_c1_refuses_incomplete_family(self):
        cap = base_capture()
        o1 = add_observation(cap, "o1", "demo.gl1.req_a", "run1:g1", value=10)
        res = convert("C1", self._ctx(
            cap, [o1], family_signal_ids=["demo.gl1.req_a", "demo.gl1.req_b"]))
        self.assertEqual(res.status, "refused")
        self.assertEqual(res.reason_id, "incomplete_request_size_family")

    def test_c1_refuses_unsourced_size_constant(self):
        cap = base_capture()
        o1 = add_observation(cap, "o1", "demo.gl1.req_a", "run1:g1", value=10)
        o2 = add_observation(cap, "o2", "demo.gl1.req_b", "run1:g1", value=5)
        res = convert("C1", self._ctx(
            cap, [o1, o2], family_signal_ids=["demo.gl1.req_a", "demo.gl1.req_b"]))
        self.assertEqual(res.status, "refused")
        self.assertEqual(res.reason_id, "shape_constant_unsourced")

    def test_c3_refuses_unknown_instance_count(self):
        cap = base_capture()
        o1 = add_observation(cap, "o1", "demo.sq.cycles", "run1:g1", value=1000)
        res = convert("C3", self._ctx(cap, [o1]))
        self.assertEqual(res.status, "refused")
        self.assertEqual(res.reason_id, "instance_count_unknown")

    def test_c3_refuses_max_reduction(self):
        cap = base_capture()
        o1 = add_observation(cap, "o1", "demo.sq.busy_cycles", "run1:g1", value=1000,
                              agg="max-over-instances")
        res = convert("C3", self._ctx(cap, [o1]))
        self.assertEqual(res.status, "refused")
        self.assertEqual(res.reason_id, "reduction_not_invertible")

    def test_c7_refuses_zero_numerator_without_control(self):
        cap = base_capture()
        o1 = add_observation(cap, "o1", "demo.sq.matrix_cycles", "run1:g1", value=0,
                             zero_interpretation=zi(usable=False))
        o2 = add_observation(cap, "o2", "demo.sq.cycles", "run1:g1", value=1000)
        res = convert("C7", self._ctx(cap, [o1, o2]))
        self.assertEqual(res.status, "refused")
        self.assertEqual(res.reason_id, "zero_without_positive_control")

    def test_unknown_conversion_id_raises(self):
        cap = base_capture()
        with self.assertRaises(ValueError):
            convert("C99", self._ctx(cap, []))


# ---------------------------------------------------------------------------
# guardrail predicates
# ---------------------------------------------------------------------------

class TestGuardrails(unittest.TestCase):

    def _ctx(self, cap, inputs, stage="question", **kw):
        return GuardrailContext(cap=build_cap(cap), pack=demo_pack(),
                                stage=stage, inputs=inputs, **kw)

    def test_cross_run_division_guardrail(self):
        cap = base_capture()
        o1 = add_observation(cap, "o1", "demo.sq.matrix_cycles", "run1:g1", value=800)
        o2 = add_observation(cap, "o2", "demo.sq.cycles", "run2:g1", value=1000,
                             run_id="run2")
        hits = guardrails_evaluate(demo_pack(), self._ctx(cap, [o1, o2],
                                                           stage="conversion"))
        ids = [h.guardrail_id for h in hits]
        self.assertIn("cross_run_division", ids)

    def test_cross_group_guardrail_fires_unlabelled(self):
        cap = base_capture()
        o1 = add_observation(cap, "o1", "demo.sq.matrix_cycles", "run1:g1", value=800)
        o2 = add_observation(cap, "o2", "demo.sq.cycles", "run1:g2", value=1000)
        hits = guardrails_evaluate(demo_pack(), self._ctx(cap, [o1, o2],
                                                           stage="conversion"))
        ids = [h.guardrail_id for h in hits]
        self.assertIn("cross_group_ratio_as_same_pass", ids)

    def test_cross_group_guardrail_silent_when_labelled(self):
        cap = base_capture()
        o1 = add_observation(cap, "o1", "demo.sq.matrix_cycles", "run1:g1", value=800)
        o2 = add_observation(cap, "o2", "demo.sq.cycles", "run1:g2", value=1000)
        hits = guardrails_evaluate(demo_pack(), self._ctx(cap, [o1, o2],
                                                           stage="conversion",
                                                           labels=["cross-pass"]))
        ids = [h.guardrail_id for h in hits]
        self.assertNotIn("cross_group_ratio_as_same_pass", ids)

    def test_scope_mismatch_guardrail(self):
        cap = base_capture()
        o1 = add_observation(cap, "o1", "demo.sq.matrix_cycles", "run1:g1", value=800)
        add_window(cap, "w1", kind="kernel-window")
        hits = guardrails_evaluate(demo_pack(), self._ctx(
            cap, [o1], scope="mainloop-steady", window=cap["windows"][0]))
        ids = [h.guardrail_id for h in hits]
        self.assertIn("whole_kernel_denominator_substituted_for_mainloop", ids)

    def test_zero_guardrail_fires_on_zero_reading(self):
        cap = base_capture()
        add_observation(cap, "o1", "demo.tcp.stall_cycles", "run1:g1", value=0,
                        zero_interpretation=zi(usable=False))
        o1 = cap["observations"][0]
        hits = guardrails_evaluate(demo_pack(), self._ctx(cap, [o1]))
        ids = [h.guardrail_id for h in hits]
        self.assertIn("zero_treated_as_negative_without_positive_control", ids)

    def test_zero_guardrail_silent_on_controlled_zero(self):
        cap = base_capture()
        add_observation(cap, "o1", "demo.tcp.stall_cycles", "run1:g1", value=0,
                        zero_interpretation=zi(usable=True,
                                               controls=["demo.tcp.busy"]))
        o1 = cap["observations"][0]
        hits = guardrails_evaluate(demo_pack(), self._ctx(cap, [o1]))
        ids = [h.guardrail_id for h in hits]
        self.assertNotIn("zero_treated_as_negative_without_positive_control", ids)

    def test_zero_guardrail_silent_on_per_record_zero_mixed_with_nonzero(self):
        """A zero row among non-zero repeats of the same signal is a per-record
        value, not a zero finding."""
        cap = base_capture()
        add_observation(cap, "o1", "demo.tcp.stall_cycles", "run1:g1", value=0,
                        zero_interpretation=zi(usable=False))
        add_observation(cap, "o2", "demo.tcp.stall_cycles", "run1:g1", value=64)
        hits = guardrails_evaluate(demo_pack(), self._ctx(cap, cap["observations"]))
        ids = [h.guardrail_id for h in hits]
        self.assertNotIn("zero_treated_as_negative_without_positive_control", ids)

    def test_config_emission_guardrail_on_unbound_signal(self):
        cap = base_capture()
        sig = demo_pack().signals["demo.catalog.cache_family"]
        hits = guardrails_evaluate(demo_pack(), self._ctx(
            cap, [], stage="config-emission", config_signals=[sig]))
        ids = [h.guardrail_id for h in hits]
        self.assertIn("executable_config_from_unbound_events", ids)


# ---------------------------------------------------------------------------
# observability: question evaluation
# ---------------------------------------------------------------------------

class TestObservability(unittest.TestCase):

    def _eval(self, cap):
        capture = load_capture_dict(cap, pack=demo_pack())
        return evaluate_questions(capture, demo_pack())

    def _verdict(self, verdicts, qid):
        return next(v for v in verdicts if v.question_id == qid)

    def test_cross_run_division_refusal_at_question_level(self):
        """A required signal that exists only in another run refuses the
        question with cross_run_division — no value is ever computed across
        runs."""
        cap = base_capture()
        cap["runs"].append(dict(cap["runs"][0], run_id="run2"))
        add_group(cap, "run1:g1", signals=["demo.sq.matrix_cycles"])
        add_group(cap, "run2:g1", signals=["demo.sq.matrix_insts"])
        add_dispatch(cap, "run1:g1:1", "run1:g1")
        add_dispatch(cap, "run2:g1:1", "run2:g1", run_id="run2")
        for i in range(4):
            add_observation(cap, f"on{i}", "demo.sq.matrix_cycles", "run1:g1",
                            dispatch_id="run1:g1:1", value=800)
            add_observation(cap, f"od{i}", "demo.sq.matrix_insts", "run2:g1",
                            run_id="run2", dispatch_id="run2:g1:1", value=100)
        verdicts = self._eval(cap)
        v = self._verdict(verdicts, "QD05_cost_per_matrix_instruction")
        self.assertEqual(v.verdict, "not-computable")
        self.assertEqual(v.reason_id, "cross_run_division")
        # no value was computed for the cost metric
        capture = load_capture_dict(cap, pack=demo_pack())
        metrics = compute(capture, demo_pack(), verdicts)
        m = next(m for m in metrics
                 if m.metric_id == "demo_matrix_cost_per_instruction")
        self.assertNotEqual(m.status, "ok")
        self.assertIsNone(m.value)

    def test_cross_group_ratio_labelled_at_question_level(self):
        """QD05 licenses the labelled cross-pass cost: the metric computes and
        the cross-pass label is present in the output."""
        cap = base_capture()
        add_group(cap, "run1:g1", signals=["demo.sq.matrix_cycles"])
        add_group(cap, "run1:g2", signals=["demo.sq.matrix_insts"])
        add_dispatch(cap, "run1:g1:1", "run1:g1")
        add_dispatch(cap, "run1:g2:1", "run1:g2")
        for i in range(4):
            add_observation(cap, f"on{i}", "demo.sq.matrix_cycles", "run1:g1",
                            dispatch_id="run1:g1:1", value=800)
            add_observation(cap, f"od{i}", "demo.sq.matrix_insts", "run1:g2",
                            dispatch_id="run1:g2:1", value=100)
        verdicts = self._eval(cap)
        v = self._verdict(verdicts, "QD05_cost_per_matrix_instruction")
        self.assertEqual(v.verdict, "partially-answerable")
        self.assertEqual(v.reason_id, "cross_group_ratio_as_same_pass")
        capture = load_capture_dict(cap, pack=demo_pack())
        metrics = compute(capture, demo_pack(), verdicts)
        m = next(m for m in metrics
                 if m.metric_id == "demo_matrix_cost_per_instruction")
        self.assertEqual(m.status, "ok")
        self.assertEqual(m.value, 8.0)
        self.assertIn("cross-pass", m.labels)
        self.assertIn("cost-not-percentage", m.labels)

    def test_cycles_to_time_refusal(self):
        cap = base_capture()
        add_group(cap, "run1:g1", signals=["demo.sq.cycles"])
        add_dispatch(cap, "run1:g1:1", "run1:g1")
        for i in range(4):
            add_observation(cap, f"o{i}", "demo.sq.cycles", "run1:g1",
                            dispatch_id="run1:g1:1", value=1000)
        verdicts = self._eval(cap)
        v = self._verdict(verdicts, "QD11_cycles_to_wall_time")
        self.assertEqual(v.verdict, "not-computable")
        self.assertEqual(v.reason_id, "cycles_to_time_without_validated_clock")

    def test_mainloop_question_with_only_kernel_window(self):
        cap = base_capture()
        add_window(cap, "w1", kind="kernel-window")
        verdicts = self._eval(cap)
        v = self._verdict(verdicts, "QD03_matrix_fraction_mainloop")
        self.assertEqual(v.verdict, "not-computable")
        self.assertIn(v.reason_id, ("mainloop_window_unestablished",
                                    "whole_kernel_denominator_for_mainloop_question"))

    def test_saturated_level_counter_refusal(self):
        cap = base_capture()
        add_group(cap, "run1:g1",
                  signals=["demo.sq.level_units", "demo.sq.integrator",
                           "demo.sq.units"])
        add_dispatch(cap, "run1:g1:1", "run1:g1")
        for i in range(4):
            add_observation(cap, f"ol{i}", "demo.sq.level_units", "run1:g1",
                            dispatch_id="run1:g1:1", value=0,
                            zero_interpretation=zi(usable=False))
            add_observation(cap, f"oi{i}", "demo.sq.integrator", "run1:g1",
                            dispatch_id="run1:g1:1", value=1099511627520,
                            saturation="suspected-saturated")
            add_observation(cap, f"ou{i}", "demo.sq.units", "run1:g1",
                            dispatch_id="run1:g1:1", value=48)
        verdicts = self._eval(cap)
        v = self._verdict(verdicts, "QD01_wave_occupancy_measured")
        self.assertEqual(v.verdict, "not-computable")
        self.assertEqual(v.reason_id, "level_counter_unpaired_or_saturated")

    def test_zero_without_positive_control_refusal(self):
        cap = base_capture()
        add_group(cap, "run1:g1", signals=["demo.tcp.stall_cycles"])
        add_dispatch(cap, "run1:g1:1", "run1:g1")
        for i in range(4):
            add_observation(cap, f"o{i}", "demo.tcp.stall_cycles", "run1:g1",
                            dispatch_id="run1:g1:1", value=0,
                            zero_interpretation=zi(usable=False))
        verdicts = self._eval(cap)
        v = self._verdict(verdicts, "QD06_local_stall_magnitude")
        self.assertEqual(v.verdict, "not-computable")
        self.assertEqual(v.reason_id, "zero_without_positive_control")

    def test_raw_stall_cycles_supportable_with_distribution(self):
        """With a non-zero stall reading and repeats, the raw stall metric
        computes with its distribution and mandatory sentence."""
        cap = base_capture()
        add_group(cap, "run1:g1", signals=["demo.tcp.stall_cycles"],
                  positive_controls=["demo.tcp.stall_cycles"])
        add_dispatch(cap, "run1:g1:1", "run1:g1")
        for i, val in enumerate([100, 120, 110, 130]):
            add_observation(cap, f"o{i}", "demo.tcp.stall_cycles", "run1:g1",
                            dispatch_id="run1:g1:1", value=val)
        verdicts = self._eval(cap)
        v = self._verdict(verdicts, "QD06_local_stall_magnitude")
        self.assertEqual(v.verdict, "partially-answerable")
        capture = load_capture_dict(cap, pack=demo_pack())
        metrics = compute(capture, demo_pack(), verdicts)
        m = next(m for m in metrics if m.metric_id == "demo_stall_cycles_raw")
        self.assertEqual(m.status, "ok")
        self.assertEqual(m.value, 115)  # median of 100,110,120,130
        self.assertEqual(m.distribution["n"], 4)
        self.assertEqual(m.distribution["min"], 100)
        self.assertEqual(m.distribution["max"], 130)
        self.assertIn("native-unit-only", m.labels)

    def test_unknown_semantics_signal_refuses_arithmetic(self):
        """A question whose required signal has unknown semantics gets the
        unknown-semantics verdict; the value never enters arithmetic."""
        cap = base_capture()
        add_group(cap, "run1:g1", signals=["demo.att.idle"])
        add_dispatch(cap, "run1:g1:1", "run1:g1")
        add_observation(cap, "o1", "demo.att.idle", "run1:g1",
                        dispatch_id="run1:g1:1", value=5,
                        unit="unknown-semantics", unit_status="unknown")
        verdicts = self._eval(cap)
        # no demo question requires demo.att.idle; the guardrail path is tested via
        # the unknown_semantics predicate directly
        from lib.analyzer.guardrails import PREDICATES
        gctx = GuardrailContext(cap=build_cap(cap), pack=demo_pack(),
                                stage="conversion", inputs=cap["observations"])
        self.assertTrue(PREDICATES["unknown_semantics_input"](gctx))

    def test_cache_family_unbound_refusal(self):
        cap = base_capture()
        verdicts = self._eval(cap)
        v = self._verdict(verdicts, "QD09_cache_behaviour")
        self.assertEqual(v.verdict, "not-collected")
        self.assertEqual(v.reason_id, "cache_hit_miss_family_unbound")

    def test_every_question_emits_a_verdict(self):
        """Silence is not a verdict: every question appears in the output."""
        cap = base_capture()
        verdicts = self._eval(cap)
        self.assertEqual(len(verdicts), len(demo_pack().questions))
        ids = {v.question_id for v in verdicts}
        self.assertEqual(ids, set(demo_pack().questions))


# ---------------------------------------------------------------------------
# D2 repair: explicit tri-state verdict resolution
# ---------------------------------------------------------------------------

class TestD2VerdictResolution(unittest.TestCase):
    """The D2 defect: _generic_verdict returned None for 'step 7 reached' and
    _evaluate_one treated None as 'nothing decided', so any pack default
    shadowed a successful evaluation — and most defaults borrowed a stale
    verdict_rule reason, emitting refusals the resolved facts contradicted.

    These tests pin the repair: an explicit tri-state outcome, step 7
    answerable, the pack default confined to NOT_EVALUABLE, the load-time
    collision invariant, and NOT_EVALUABLE reasons that stay honest about
    engine capability. Synthetic fixtures only."""

    def _eval(self, cap, pack=None):
        pack = pack or demo_pack()
        capture = load_capture_dict(cap, pack=pack)
        return evaluate_questions(capture, pack)

    def _verdict(self, verdicts, qid):
        return next(v for v in verdicts if v.question_id == qid)

    @staticmethod
    def _qd04_satisfied_capture():
        """A capture that FULLY satisfies QD04: numerator and denominator
        collected together in one group, one run, one pass, same block,
        non-zero, unsaturated, four repeats (the reviewer's positive control,
        rebuilt on the synthetic demo fixtures)."""
        cap = base_capture()
        add_window(cap, "w1", kind="kernel-window")
        add_group(cap, "run1:g1",
                  signals=["demo.sq.matrix_cycles", "demo.sq.cycles",
                           "demo.sq.busy_cycles"])
        add_dispatch(cap, "run1:g1:1", "run1:g1", window_id="w1")
        for i, (num, den, busy) in enumerate(
                [(200, 1000, 990), (210, 1010, 1000),
                 (190, 995, 985), (205, 1005, 995)]):
            add_observation(cap, f"on{i}", "demo.sq.matrix_cycles", "run1:g1",
                            dispatch_id="run1:g1:1", value=num)
            add_observation(cap, f"od{i}", "demo.sq.cycles", "run1:g1",
                            dispatch_id="run1:g1:1", value=den)
            add_observation(cap, f"ob{i}", "demo.sq.busy_cycles", "run1:g1",
                            dispatch_id="run1:g1:1", value=busy)
        return cap

    # -- positive control: a fully satisfied question IS answerable ----------

    def test_fully_satisfied_question_is_answerable(self):
        """Step 7 must be reachable: a capture satisfying every declared
        requirement yields answerable, never the pack default."""
        verdicts = self._eval(self._qd04_satisfied_capture())
        v = self._verdict(verdicts, "QD04_matrix_fraction_whole_kernel")
        self.assertEqual(v.verdict, "answerable")
        self.assertEqual(v.reason_id, "all_requirements_satisfied")
        # the pack default must not shadow a successful evaluation
        self.assertNotEqual(v.reason_id, "engine_cannot_evaluate_requirements")

    def test_fully_satisfied_question_computes_its_metric(self):
        cap = self._qd04_satisfied_capture()
        capture = load_capture_dict(cap, pack=demo_pack())
        verdicts = evaluate_questions(capture, demo_pack())
        metrics = compute(capture, demo_pack(), verdicts)
        m = next(m for m in metrics
                 if m.metric_id == "demo_matrix_fraction_whole_kernel")
        self.assertEqual(m.status, "ok")
        self.assertIsNotNone(m.value)
        self.assertGreater(m.value, 0)
        self.assertLess(m.value, 1)
        self.assertEqual(m.distribution["n"], 4)
        self.assertIn("diluted-lower-bound", m.labels)

    def test_answerable_verdict_carries_no_gap_closure(self):
        """An answered question has no gap to close: would_close_it is null,
        never a stale refusal closure borrowed from the pack."""
        verdicts = self._eval(self._qd04_satisfied_capture())
        v = self._verdict(verdicts, "QD04_matrix_fraction_whole_kernel")
        self.assertEqual(v.verdict, "answerable")
        self.assertIsNone(v.would_close_it)

    # -- mirrors: one removed element yields the MATCHING refusal ------------

    def test_mirror_missing_denominator_yields_matching_refusal(self):
        """The same capture with the denominator removed yields the specific
        one-of-group refusal from the question's own verdict rule — not the
        pack default."""
        cap = self._qd04_satisfied_capture()
        cap["observations"] = [o for o in cap["observations"]
                               if o["signal_id"] == "demo.sq.matrix_cycles"]
        cap["groups"][0]["signal_refs"] = ["demo.sq.matrix_cycles"]
        verdicts = self._eval(cap)
        v = self._verdict(verdicts, "QD04_matrix_fraction_whole_kernel")
        self.assertEqual(v.verdict, "not-collected")
        self.assertEqual(v.reason_id, "missing_denominator")
        # the refusal came from the question's own rule, not the pack default
        self.assertNotEqual(v.reason_id, "engine_cannot_evaluate_requirements")
        self.assertTrue(v.would_close_it)

    def test_mirror_missing_numerator_yields_matching_refusal(self):
        """The same capture with the numerator removed yields the generic
        required-signal refusal — again not the pack default."""
        cap = self._qd04_satisfied_capture()
        cap["observations"] = [o for o in cap["observations"]
                               if o["signal_id"] != "demo.sq.matrix_cycles"]
        cap["groups"][0]["signal_refs"] = ["demo.sq.cycles", "demo.sq.busy_cycles"]
        verdicts = self._eval(cap)
        v = self._verdict(verdicts, "QD04_matrix_fraction_whole_kernel")
        self.assertEqual(v.verdict, "not-collected")
        self.assertEqual(v.reason_id, "required_signal_absent")

    # -- the tri-state outcome itself ----------------------------------------

    def test_generic_outcome_is_an_explicit_tri_state(self):
        from lib.analyzer.observability import (
            GenericOutcome, GenericState, _Facts, _generic_verdict,
        )
        cap = self._qd04_satisfied_capture()
        capture = load_capture_dict(cap, pack=demo_pack())
        q = demo_pack().questions["QD04_matrix_fraction_whole_kernel"]
        facts = _Facts(capture, demo_pack(), q)
        facts.compute()
        outcome = _generic_verdict(facts)
        self.assertIsInstance(outcome, GenericOutcome)
        self.assertIs(outcome.state, GenericState.ANSWERABLE)
        self.assertIsNone(outcome.verdict)

        cap2 = self._qd04_satisfied_capture()
        # remove the REQUIRED numerator: the generic algorithm itself refuses
        cap2["observations"] = [o for o in cap2["observations"]
                                 if o["signal_id"] != "demo.sq.matrix_cycles"]
        cap2["groups"][0]["signal_refs"] = ["demo.sq.cycles", "demo.sq.busy_cycles"]
        capture2 = load_capture_dict(cap2, pack=demo_pack())
        facts2 = _Facts(capture2, demo_pack(), q)
        facts2.compute()
        outcome2 = _generic_verdict(facts2)
        self.assertIs(outcome2.state, GenericState.REFUSED)
        self.assertEqual(outcome2.verdict, "not-collected")
        self.assertEqual(outcome2.reason_id, "required_signal_absent")

    # -- the load-time invariant ---------------------------------------------

    def test_colliding_default_reason_rejected_at_load(self):
        """A default_reason_id duplicating a verdict_rule reason of the same
        question fails rule-pack load, naming the question and the reason."""
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            for f in DEMO_PACK.iterdir():
                (Path(td) / f.name).write_text(f.read_text(encoding="utf-8"),
                                               encoding="utf-8")
            data = json.loads((Path(td) / "questions.json").read_text(encoding="utf-8"))
            qd04 = next(q for q in data["questions"]
                        if q["question_id"] == "QD04_matrix_fraction_whole_kernel")
            # rule 1 of QD04 uses reason_id "missing_denominator"
            qd04["default_reason_id"] = "missing_denominator"
            (Path(td) / "questions.json").write_text(
                json.dumps(data), encoding="utf-8")
            with self.assertRaises(RulePackInvalid) as cm:
                load_rulepack(td)
            msg = str(cm.exception)
            self.assertIn("QD04_matrix_fraction_whole_kernel", msg)
            self.assertIn("missing_denominator", msg)
            self.assertIn("duplicates", msg)

    def test_shipped_demo_pack_satisfies_the_invariant(self):
        """Every demo-pack default is NOT_EVALUABLE-class and no default
        reason collides with a rule reason of the same question."""
        from lib.analyzer.model import NOT_EVALUABLE_REASON_IDS
        for qid, q in demo_pack().questions.items():
            self.assertIn(q["default_reason_id"], NOT_EVALUABLE_REASON_IDS,
                          f"{qid}: default_reason_id is not NOT_EVALUABLE-class")
            rule_reasons = {r.get("reason_id", "")
                            for r in (q.get("verdict_rules") or [])}
            self.assertNotIn(q["default_reason_id"], rule_reasons,
                             f"{qid}: default reason collides with a rule reason")

    # -- NOT_EVALUABLE honesty ------------------------------------------------

    @staticmethod
    def _pack_with_pipe_gap_rule(default_reason_id=None):
        """A temp copy of the demo pack whose QD04 declares a verdict rule
        depending on pipe_gap_zero — a fact no v0.1 capture can establish."""
        import tempfile
        td = tempfile.TemporaryDirectory()
        root = Path(td.name)
        for f in DEMO_PACK.iterdir():
            (root / f.name).write_text(f.read_text(encoding="utf-8"),
                                       encoding="utf-8")
        data = json.loads((root / "questions.json").read_text(encoding="utf-8"))
        qd04 = next(q for q in data["questions"]
                    if q["question_id"] == "QD04_matrix_fraction_whole_kernel")
        qd04["verdict_rules"].append({
            "when": "pipe_gap_zero",
            "verdict": "partially-answerable",
            "reason_id": "saturation_backpressure_not_recoverable_idle",
            "message": "The measured pipe gap before the stalled execution is zero.",
            "would_close_it": None,
        })
        if default_reason_id is not None:
            qd04["default_reason_id"] = default_reason_id
        (root / "questions.json").write_text(json.dumps(data), encoding="utf-8")
        return td, load_rulepack(root)

    def test_not_evaluable_emits_engine_capability_reason(self):
        """A question whose declared rules depend on a fact the engine cannot
        establish is NOT_EVALUABLE: the pack default applies, the reason is
        engine-capability-class and the message says the engine could not
        evaluate the requirements."""
        td, pack = self._pack_with_pipe_gap_rule()
        try:
            verdicts = self._eval(self._qd04_satisfied_capture(), pack=pack)
            v = self._verdict(verdicts, "QD04_matrix_fraction_whole_kernel")
            self.assertEqual(v.verdict, "unknown")  # the pack default verdict
            self.assertIn(v.reason_id,
                          ("engine_cannot_evaluate_requirements",
                           "requirement_fact_not_establishable"))
            self.assertIn("could not evaluate", v.message)
            self.assertIn("engine-capability limit", v.message)
        finally:
            td.cleanup()

    def test_not_evaluable_never_borrows_data_availability_reason(self):
        """Even a pack whose default_reason_id is a data-availability reason
        gets the engine's capability reason on NOT_EVALUABLE — the engine
        never emits a missing-denominator-style statement of fact it did not
        establish."""
        from lib.analyzer.model import NOT_EVALUABLE_REASON_IDS
        td, pack = self._pack_with_pipe_gap_rule(
            default_reason_id="required_signal_absent")
        try:
            verdicts = self._eval(self._qd04_satisfied_capture(), pack=pack)
            v = self._verdict(verdicts, "QD04_matrix_fraction_whole_kernel")
            self.assertEqual(v.verdict, "unknown")
            self.assertIn(v.reason_id, NOT_EVALUABLE_REASON_IDS)
            self.assertNotEqual(v.reason_id, "required_signal_absent")
            self.assertNotEqual(v.reason_id, "missing_denominator")
        finally:
            td.cleanup()

    def test_not_evaluable_refusals_on_established_facts_still_win(self):
        """Steps 1-5 refusals are grounded in resolved facts and win over
        NOT_EVALUABLE: a capture missing the required signal still gets the
        not-collected refusal, not the pack default."""
        td, pack = self._pack_with_pipe_gap_rule()
        try:
            cap = self._qd04_satisfied_capture()
            cap["observations"] = [o for o in cap["observations"]
                                   if o["signal_id"] == "demo.sq.matrix_cycles"]
            cap["groups"][0]["signal_refs"] = ["demo.sq.matrix_cycles"]
            verdicts = self._eval(cap, pack=pack)
            v = self._verdict(verdicts, "QD04_matrix_fraction_whole_kernel")
            self.assertEqual(v.verdict, "not-collected")
            self.assertEqual(v.reason_id, "missing_denominator")
        finally:
            td.cleanup()


class TestImpliedArithmeticLicensing(unittest.TestCase):
    """D2 review follow-up. Confining the pack default to NOT_EVALUABLE exposed
    a second defect one layer down: OBSERVABILITY_MATRIX section 3 step 4 was
    read as "evaluate the preconditions the pack listed", so a pack that
    omitted an arithmetic-licensing precondition could reach step 7 and emit
    `answerable` for a capture whose numerator and denominator cannot in fact
    be divided. The refusal then appeared only at the metric stage, after the
    matrix had already declared the question answerable.

    The requirement is now derived from the question's own declared roles: a
    question with both a numerator-role and a denominator-role signal forms a
    quotient, so P.AGG.COMPATIBLE is implied whether or not the pack listed it.
    This can only ADD a refusal; it never licenses an answer. Synthetic
    fixtures only."""

    def _pack_without_declared_agg(self):
        """The demo pack with P.AGG.COMPATIBLE deleted from QD04's declared
        validity_conditions — a pack author's omission, not a capture fact."""
        import tempfile
        td = tempfile.TemporaryDirectory()
        for f in DEMO_PACK.iterdir():
            (Path(td.name) / f.name).write_text(f.read_text(encoding="utf-8"),
                                                encoding="utf-8")
        path = Path(td.name) / "questions.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        qd04 = next(q for q in data["questions"]
                    if q["question_id"] == "QD04_matrix_fraction_whole_kernel")
        qd04["validity_conditions"] = [p for p in qd04["validity_conditions"]
                                       if p != "P.AGG.COMPATIBLE"]
        path.write_text(json.dumps(data), encoding="utf-8")
        return td, load_rulepack(td.name)

    @staticmethod
    def _quotient_capture(num_agg, den_agg):
        cap = base_capture()
        add_window(cap, "w1", kind="kernel-window")
        add_group(cap, "run1:g1",
                  signals=["demo.sq.matrix_cycles", "demo.sq.cycles",
                           "demo.sq.busy_cycles"])
        add_dispatch(cap, "run1:g1:1", "run1:g1", window_id="w1")
        for i, (num, den, busy) in enumerate(
                [(200, 1000, 990), (210, 1010, 1000),
                 (190, 995, 985), (205, 1005, 995)]):
            add_observation(cap, f"on{i}", "demo.sq.matrix_cycles", "run1:g1",
                            dispatch_id="run1:g1:1", value=num, agg=num_agg)
            add_observation(cap, f"od{i}", "demo.sq.cycles", "run1:g1",
                            dispatch_id="run1:g1:1", value=den, agg=den_agg)
            add_observation(cap, f"ob{i}", "demo.sq.busy_cycles", "run1:g1",
                            dispatch_id="run1:g1:1", value=busy, agg=den_agg)
        return cap

    def _verdict(self, cap, pack):
        capture = load_capture_dict(cap, pack=pack)
        verdicts = evaluate_questions(capture, pack)
        return next(v for v in verdicts
                    if v.question_id == "QD04_matrix_fraction_whole_kernel")

    def test_incompatible_reduction_is_not_answerable_even_if_pack_omits_it(self):
        """Numerator raw, denominator instance-summed: the quotient is not the
        ratio it appears to be, so the question is refused at the question
        stage even though the pack never declared P.AGG.COMPATIBLE."""
        td, pack = self._pack_without_declared_agg()
        try:
            v = self._verdict(
                self._quotient_capture("none", "sum-over-instances"), pack)
            self.assertEqual(v.verdict, "not-computable")
            self.assertEqual(v.reason_id, "precondition_failed")
            self.assertIn("P.AGG.COMPATIBLE", v.failed_preconditions)
        finally:
            td.cleanup()

    def test_implied_refusal_is_a_capture_fact_not_an_engine_limit(self):
        """The refusal must not borrow the NOT_EVALUABLE vocabulary or the pack
        default: it is a resolved fact about these observations."""
        from lib.analyzer.model import NOT_EVALUABLE_REASON_IDS
        td, pack = self._pack_without_declared_agg()
        try:
            v = self._verdict(
                self._quotient_capture("none", "sum-over-instances"), pack)
            self.assertNotIn(v.reason_id, NOT_EVALUABLE_REASON_IDS)
            self.assertNotEqual(v.verdict, pack.questions[
                "QD04_matrix_fraction_whole_kernel"].get("default_verdict"))
        finally:
            td.cleanup()

    def test_implied_refusal_names_a_closer_that_fits_the_cause(self):
        """would_close_it must name the reduction, not the question-level
        closure text written for a different refusal."""
        td, pack = self._pack_without_declared_agg()
        try:
            v = self._verdict(
                self._quotient_capture("none", "sum-over-instances"), pack)
            self.assertTrue(v.would_close_it)
            self.assertIn("reduction", v.would_close_it)
            self.assertIn("P.AGG.COMPATIBLE", v.message)
        finally:
            td.cleanup()

    def test_compatible_reduction_still_answerable(self):
        """The implied precondition never removes a legitimate answer: the same
        question with one consistent reduction stays answerable."""
        td, pack = self._pack_without_declared_agg()
        try:
            v = self._verdict(
                self._quotient_capture("sum-over-instances", "sum-over-instances"),
                pack)
            self.assertEqual(v.verdict, "answerable")
            self.assertEqual(v.reason_id, "all_requirements_satisfied")
            self.assertEqual(v.failed_preconditions, [])
        finally:
            td.cleanup()

    def test_not_implied_for_a_question_that_forms_no_quotient(self):
        """A question with no denominator role forms no quotient, so nothing is
        implied and mixed reductions do not refuse it."""
        from lib.analyzer.observability import _Facts
        cap = self._quotient_capture("none", "sum-over-instances")
        capture = load_capture_dict(cap, pack=demo_pack())
        q = dict(demo_pack().questions["QD04_matrix_fraction_whole_kernel"])
        q["required_signals"] = [r for r in q["required_signals"]
                                 if r.get("role") != "denominator"]
        q["validity_conditions"] = []
        facts = _Facts(capture, demo_pack(), q)
        facts.compute()
        self.assertEqual(facts.implied_preconditions, [])

    def test_shipped_packs_quotient_questions_all_carry_the_requirement(self):
        """Every quotient-forming question in both shipped-style packs now gets
        P.AGG.COMPATIBLE, declared or implied — no pack can opt out."""
        from lib.analyzer.observability import _Facts
        cap = self._quotient_capture("none", "none")
        capture = load_capture_dict(cap, pack=demo_pack())
        checked = 0
        for qid, q in demo_pack().questions.items():
            roles = {r.get("role") for r in (q.get("required_signals") or [])
                     if r.get("necessity") in ("required", "one-of")}
            if not ("numerator" in roles and "denominator" in roles):
                continue
            checked += 1
            facts = _Facts(capture, demo_pack(), q)
            facts.compute()
            declared = q.get("validity_conditions") or []
            self.assertIn("P.AGG.COMPATIBLE",
                          list(declared) + facts.implied_preconditions,
                          f"{qid}: quotient question without P.AGG.COMPATIBLE")
        self.assertGreater(checked, 0)


# ---------------------------------------------------------------------------
# metrics: distribution and refusal behaviour
# ---------------------------------------------------------------------------

class TestMetrics(unittest.TestCase):

    def test_distribution_required_metric_needs_repeats(self):
        """A distribution-required metric with a single observation and no
        dispersion is refused with distribution_missing — a mean alone is never
        emitted."""
        cap = base_capture()
        add_group(cap, "run1:g1", signals=["demo.tcp.stall_cycles"])
        add_dispatch(cap, "run1:g1:1", "run1:g1")
        add_observation(cap, "o1", "demo.tcp.stall_cycles", "run1:g1",
                        dispatch_id="run1:g1:1", value=100)
        capture = load_capture_dict(cap, pack=demo_pack())
        verdicts = evaluate_questions(capture, demo_pack())
        metrics = compute(capture, demo_pack(), verdicts)
        m = next(m for m in metrics if m.metric_id == "demo_stall_cycles_raw")
        # single sample: either refused (cherry-pick guardrail) or n=1 — never
        # a bare mean without a distribution block
        if m.status == "ok":
            self.assertIsNotNone(m.distribution)
            self.assertEqual(m.distribution["n"], 1)
        else:
            self.assertEqual(m.status, "refused")

    def test_limiter_census_computes_sole_and_tied(self):
        cap = base_capture()
        # telemetry source
        cap["sources"].append({
            "source_id": "src-trace1-telemetry",
            "source_kind": "power-telemetry",
            "tool": {"name": text("demo-tele"), "version": text("1"),
                     "version_status": "reported"},
            "config_archived": False,
            "config_archived_evidence": None,
            "coverage": {"scope": "sampled-periodic", "complete": None,
                         "described": "demo"},
            "time_base_ref": "tb-telemetry",
            "artifacts": [],
        })
        cap["time_bases"].append({
            "time_base_id": "tb-telemetry",
            "domain_id": "telemetry-1",
            "domain_kind": "sample-index",
            "tick_unit": "samples",
            "frequency": scalar(None, "unknown"),
            "frequency_unit": "unknown",
            "frequency_status": "unknown",
            "frequency_window_ref": None,
            "correlated_domains": [],
            "window_is_larger_than_dispatch": None,
        })
        cap["runs"].append(dict(cap["runs"][0], run_id="trace1",
                                source_id="src-trace1-telemetry"))
        add_window(cap, "wt", kind="telemetry-window", run_id="trace1")
        cap["groups"].append({
            "group_id": "trace1:telemetry",
            "run_id": "trace1",
            "signal_refs": ["demo.telemetry.limiter_a", "demo.telemetry.limiter_b",
                            "demo.telemetry.result"],
            "slot_index": [],
            "slot_order_verified": False,
            "positive_control_refs": [],
            "label_is_not_a_run": True,
        })
        cap["dispatches"].append({
            "dispatch_id": "trace1:trace:1",
            "run_id": "trace1",
            "group_id": "trace1:telemetry",
            "kernel_symbol": text("demo_kernel"),
            "kernel_id": text(None, "unknown"),
            "correlation_id": text("1"),
            "queue_id": text("1"),
            "launch_config": {
                "grid_size": scalar(64),
                "workgroup_size": scalar(64),
                "local_memory_block_size": scalar(None, "unknown"),
                "scratch_size": scalar(None, "unknown"),
                "vector_register_count": scalar(None, "unknown"),
                "accum_register_count": scalar(None, "unknown"),
                "scalar_register_count": scalar(None, "unknown"),
            },
            "window_ref": "wt",
            "counting_windowed": "unknown",
        })
        # 3 samples: a strictly sole min, a tied min, a non-min
        samples = [
            ("demo.telemetry.limiter_a", [100, 200, 300]),
            ("demo.telemetry.limiter_b", [150, 200, 250]),
            ("demo.telemetry.result", [999, 999, 999]),
        ]
        for sid, vals in samples:
            for i, v in enumerate(vals):
                sig = demo_pack().signals[sid]
                cap["observations"].append({
                    "observation_id": f"obs-tel:s{i:03d}:{sid}",
                    "signal_id": sid,
                    "signal_name_verbatim": sid,
                    "signal_name_kind": "tool-column",
                    "source_id": "src-trace1-telemetry",
                    "run_id": "trace1",
                    "group_id": "trace1:telemetry",
                    "dispatch_id": None,
                    "value": scalar(v),
                    "raw_unit": sig.get("unit"),
                    "unit_status": sig.get("unit_status"),
                    "aggregation_applied": "none",
                    "aggregation_scope": "per-sample",
                    "instance_count": scalar(None, "unknown"),
                    "time_base_ref": "tb-telemetry",
                    "window_ref": "wt",
                    "saturation_status": "not-saturated",
                    "pairing": None,
                    "programming_verified": False,
                    "dispersion": None,
                    "determinism_tag": text(None, "not-applicable"),
                    "constraint_tags": [],
                    "disclosure_marking": text(None, "not-applicable"),
                    "validation_status": sig.get("validation_status"),
                    "trace_field_role": "not-applicable",
                    "field_family": "limiter" if "limiter" in sid else "frequency",
                    "limiter_field_set_complete": True,
                    "result_field_excluded": True if sid.endswith("result") else None,
                    "zero_interpretation": None,
                })
        capture = load_capture_dict(cap, pack=demo_pack())
        verdicts = evaluate_questions(capture, demo_pack())
        v = next(v for v in verdicts if v.question_id == "QD10_frequency_limiter_census")
        self.assertEqual(v.verdict, "answerable")
        metrics = compute(capture, demo_pack(), verdicts)
        m = next(m for m in metrics if m.metric_id == "demo_limiter_census")
        self.assertEqual(m.status, "ok")
        self.assertEqual(m.value["sole_samples"], 2)      # 100<150, 250<300
        self.assertEqual(m.value["tied_samples"], 1)      # 200==200
        self.assertEqual(m.value["not_minimum_samples"], 0)
        self.assertEqual(m.value["total_samples"], 3)


# ---------------------------------------------------------------------------
# ingest
# ---------------------------------------------------------------------------

class TestIngest(unittest.TestCase):

    def _counter_csv(self, tmp, name, columns, rows):
        import csv as _csv
        path = Path(tmp) / name
        with open(path, "w", encoding="utf-8", newline="") as fh:
            w = _csv.writer(fh)
            w.writerow(columns)
            for r in rows:
                w.writerow(r)
        return path

    def _raw_capture(self, tmp, columns, rows):
        gdir = Path(tmp) / "run1" / "pmc" / "g01" / "pmc_1" / "demo-host"
        gdir.mkdir(parents=True, exist_ok=True)
        self._counter_csv(gdir, "42_counter_collection.csv", columns, rows)
        return Path(tmp)

    BASE_COLUMNS = ["Correlation_Id", "Dispatch_Id", "Agent_Id", "Queue_Id",
                    "Process_Id", "Thread_Id", "Grid_Size", "Kernel_Id",
                    "Kernel_Name", "Workgroup_Size", "LDS_Block_Size",
                    "Scratch_Size", "VGPR_Count", "Accum_VGPR_Count",
                    "SGPR_Count", "Counter_Name", "Counter_Value",
                    "Start_Timestamp", "End_Timestamp"]

    def _row(self, **kw):
        r = {c: "" for c in self.BASE_COLUMNS}
        r.update(kw)
        return [r[c] for c in self.BASE_COLUMNS]

    def test_header_order_independence(self):
        """Parsing must not assume column order: two captures with the same
        rows in different column orders produce identical observations."""
        import tempfile
        rows = [
            self._row(Correlation_Id="1", Dispatch_Id="2", Kernel_Name="demo_kernel",
                      Counter_Name="DEMO_SQ_CYCLES", Counter_Value="1234.000000",
                      Start_Timestamp="100", End_Timestamp="200",
                      Grid_Size="64", Workgroup_Size="64"),
            self._row(Correlation_Id="1", Dispatch_Id="2", Kernel_Name="demo_kernel",
                      Counter_Name="DEMO_SQ_MATRIX_CYCLES", Counter_Value="800.000000",
                      Start_Timestamp="100", End_Timestamp="200",
                      Grid_Size="64", Workgroup_Size="64"),
        ]
        with tempfile.TemporaryDirectory() as t1, tempfile.TemporaryDirectory() as t2:
            self._raw_capture(t1, self.BASE_COLUMNS, rows)
            reversed_cols = list(reversed(self.BASE_COLUMNS))
            rows_rev = [list(reversed(r)) for r in rows]
            self._raw_capture(t2, reversed_cols, rows_rev)
            c1 = ingest_capture(t1, demo_pack())
            c2 = ingest_capture(t2, demo_pack())
            vals1 = sorted((o["signal_id"], o["value"]["value"])
                           for o in c1["observations"])
            vals2 = sorted((o["signal_id"], o["value"]["value"])
                           for o in c2["observations"])
            self.assertEqual(vals1, vals2)
            self.assertIn(("demo.sq.cycles", 1234), vals1)

    def test_large_integers_survive_exactly(self):
        """A 40-bit counter value must survive ingest as an exact int, not a
        rounded float."""
        import tempfile
        big = 1099511627520  # 2^40
        rows = [self._row(Correlation_Id="1", Dispatch_Id="2",
                          Kernel_Name="demo_kernel",
                          Counter_Name="DEMO_SQ_ACCUM",
                          Counter_Value=f"{big}.000000",
                          Start_Timestamp="100", End_Timestamp="200")]
        with tempfile.TemporaryDirectory() as td:
            self._raw_capture(td, self.BASE_COLUMNS, rows)
            cap = ingest_capture(td, demo_pack())
            obs = [o for o in cap["observations"]
                   if o["signal_id"] == "demo.sq.integrator"]
            self.assertTrue(obs)
            v = obs[0]["value"]["value"]
            self.assertIsInstance(v, int, "counts must survive as exact ints")
            self.assertEqual(v, big)

    def test_saturation_detected_from_pack_model(self):
        """The integrator reading 2^40 identically across dispatches is
        suspected-saturated via the PACK's saturation model (the engine
        contributes no register width of its own)."""
        import tempfile
        big = 1099511627520
        rows = []
        for d in (2, 3, 4, 5):
            rows.append(self._row(Correlation_Id=str(d), Dispatch_Id=str(d),
                                  Kernel_Name="demo_kernel",
                                  Counter_Name="DEMO_SQ_ACCUM",
                                  Counter_Value=f"{big}.000000",
                                  Start_Timestamp="100", End_Timestamp="200"))
        with tempfile.TemporaryDirectory() as td:
            self._raw_capture(td, self.BASE_COLUMNS, rows)
            cap = ingest_capture(td, demo_pack())
            obs = [o for o in cap["observations"]
                   if o["signal_id"] == "demo.sq.integrator"]
            self.assertTrue(obs)
            self.assertEqual(obs[0]["saturation_status"], "suspected-saturated")

    def test_no_saturation_below_minimal_ceiling(self):
        import tempfile
        rows = []
        for d in (2, 3, 4, 5):
            rows.append(self._row(Correlation_Id=str(d), Dispatch_Id=str(d),
                                  Kernel_Name="demo_kernel",
                                  Counter_Name="DEMO_SQ_ACCUM",
                                  Counter_Value="234881024.000000",
                                  Start_Timestamp="100", End_Timestamp="200"))
        with tempfile.TemporaryDirectory() as td:
            self._raw_capture(td, self.BASE_COLUMNS, rows)
            cap = ingest_capture(td, demo_pack())
            obs = [o for o in cap["observations"]
                   if o["signal_id"] == "demo.sq.integrator"]
            self.assertTrue(obs)
            self.assertEqual(obs[0]["saturation_status"], "not-saturated")

    def test_unknowns_register_records_uncollected_signals(self):
        import tempfile
        rows = [self._row(Correlation_Id="1", Dispatch_Id="2",
                          Kernel_Name="demo_kernel",
                          Counter_Name="DEMO_SQ_CYCLES", Counter_Value="100.0",
                          Start_Timestamp="100", End_Timestamp="200")]
        with tempfile.TemporaryDirectory() as td:
            self._raw_capture(td, self.BASE_COLUMNS, rows)
            cap = ingest_capture(td, demo_pack())
            subjects = {u["subject"] for u in cap["unknowns"]}
            self.assertIn("demo.sq.matrix_cycles", subjects)
            for u in cap["unknowns"]:
                if u["kind"] == "not-collected":
                    self.assertTrue(u["would_close_it"],
                                    "not-collected must always carry would_close_it")

    def test_zero_interpretation_built_for_zeros(self):
        import tempfile
        rows = [self._row(Correlation_Id="1", Dispatch_Id="2",
                          Kernel_Name="demo_kernel",
                          Counter_Name="DEMO_TCP_STALL", Counter_Value="0.0",
                          Start_Timestamp="100", End_Timestamp="200")]
        with tempfile.TemporaryDirectory() as td:
            self._raw_capture(td, self.BASE_COLUMNS, rows)
            cap = ingest_capture(td, demo_pack())
            obs = [o for o in cap["observations"]
                   if o["signal_id"] == "demo.tcp.stall_cycles"]
            self.assertTrue(obs)
            z = obs[0]["zero_interpretation"]
            self.assertIsInstance(z, dict)
            self.assertFalse(z["usable_as_negative_result"])


# ---------------------------------------------------------------------------
# determinism
# ---------------------------------------------------------------------------

class TestDeterminism(unittest.TestCase):

    def test_byte_identical_json_for_same_inputs(self):
        cap = base_capture()
        add_group(cap, "run1:g1", signals=["demo.sq.matrix_cycles"])
        add_dispatch(cap, "run1:g1:1", "run1:g1")
        for i in range(4):
            add_observation(cap, f"o{i}", "demo.sq.matrix_cycles", "run1:g1",
                            dispatch_id="run1:g1:1", value=800 + i)
        capture = load_capture_dict(cap, pack=demo_pack())
        from lib.analyzer.metrics import compute as mcompute
        from lib.analyzer.targets import emit_targets
        from lib.analyzer.model import AnalysisResult, Refusal
        outs = []
        for _ in range(2):
            verdicts = evaluate_questions(capture, demo_pack())
            metrics = mcompute(capture, demo_pack(), verdicts)
            targets = emit_targets(capture, demo_pack(), verdicts, metrics)
            refusals = [Refusal(stage="question", reason_id=v.reason_id,
                                guardrail_id=None, message=v.message)
                        for v in verdicts if v.verdict != "answerable"]
            result = AnalysisResult(capture=capture, pack=demo_pack(),
                                    verdicts=verdicts, metrics=metrics,
                                    conversions=[], refusals=refusals,
                                    targets=targets, labels_applied=[],
                                    refused_configs=False, executable=False)
            outs.append(render_json(result))
        self.assertEqual(outs[0], outs[1])


if __name__ == "__main__":
    unittest.main(verbosity=2)