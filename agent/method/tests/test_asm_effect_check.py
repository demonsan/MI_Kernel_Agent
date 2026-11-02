import hashlib
import importlib.util
import json
import os
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPT = Path(__file__).resolve().parents[1] / "asm_effect_check.py"
spec = importlib.util.spec_from_file_location("asm_effect_check", SCRIPT)
checker = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = checker
spec.loader.exec_module(checker)


def compiled(arch, ops):
    return (f'\t.amdgcn_target "amdgcn-amd-amdhsa--{arch}"\nfoo:\n'
            + "\n".join(f"\t{op} v0, v1" for op in ops) + "\n").encode()


def contract(arch, a, b, checks, **more):
    return {"format": 1, "arch": arch, "a_sha256": hashlib.sha256(a).hexdigest(),
            "b_sha256": hashlib.sha256(b).hexdigest(), "checks": checks, **more}


class AsmEffectTests(unittest.TestCase):
    def test_gfx950_predeclared_mfma_direction(self):
        a = compiled("gfx950", ["v_mfma_f32", "s_waitcnt"])
        b = compiled("gfx950", ["v_mfma_f32", "v_mfma_f32", "s_waitcnt"])
        rule = contract("gfx950", a, b, [{"id": "matrix-work", "prefix": "v_mfma_", "direction": "increase"}])
        report = checker.evaluate(rule, a, b)
        self.assertEqual(report["status"], "PASS")
        self.assertIn("independent-correctness", report["next_gates"])

    def test_identical_emission_is_not_an_effect(self):
        a = compiled("gfx950", ["v_mfma_f32", "s_waitcnt"])
        rule = contract("gfx950", a, a, [{"id": "present", "prefix": "v_mfma_", "direction": "present-b"}])
        report = checker.evaluate(rule, a, a)
        self.assertEqual(report["status"], "FAIL")
        self.assertEqual(report["checks"][-1]["id"], "exact-asm-identity")

    def test_multiple_kernel_functions_refused(self):
        a = compiled("gfx950", ["v_mfma_f32"])
        b = a + b"\t.type kernel_a,@function\n\t.type kernel_b,@function\n"
        rule = contract("gfx950", a, b, [{"id": "matrix", "prefix": "v_mfma_", "direction": "same"}])
        with self.assertRaisesRegex(ValueError, "multiple functions"):
            checker.evaluate(rule, a, b)

    def test_gfx1250_stepping_and_errata_remain_separate(self):
        a = compiled("gfx1250", ["v_wmma_f32", "s_clause"])
        b = compiled("gfx1250", ["v_wmma_f32", "v_wmma_f32", "s_clause"])
        rule = contract("gfx1250", a, b, [{"id": "wmma", "prefix": "v_wmma_", "direction": "increase"}], stepping="a0")
        report = checker.evaluate(rule, a, b)
        self.assertEqual(report["status"], "PASS")
        self.assertIn("encoded-disassembly-gfx1250-errata-checker", report["next_gates"])
        del rule["stepping"]
        with self.assertRaisesRegex(ValueError, "stepping"):
            checker.evaluate(rule, a, b)

    def test_arch_or_hash_mismatch_refused(self):
        a = compiled("gfx950", ["v_mfma_f32"])
        b = compiled("gfx950", ["v_mfma_f32", "s_waitcnt"])
        rule = contract("gfx950", a, b, [{"id": "wait", "prefix": "s_waitcnt", "direction": "increase"}])
        wrong_arch = compiled("gfx1250", ["v_wmma_f32"])
        arch_rule = contract("gfx950", a, wrong_arch, [{"id": "wait", "prefix": "s_waitcnt", "direction": "increase"}])
        with self.assertRaisesRegex(ValueError, "target"):
            checker.evaluate(arch_rule, a, wrong_arch)
        with self.assertRaisesRegex(ValueError, "sha256"):
            checker.evaluate(rule, a, b + b"\n")

    @unittest.skipUnless(os.environ.get('MI_ASM_TEST_FILE_IO') == '1', 'file sandbox denies temporary file creation; CLI I/O not tested here')
    def test_cli_return_codes_and_no_operator_noop(self):
        with TemporaryDirectory(dir=Path(__file__).resolve().parent) as temp:
            root = Path(temp)
            a = compiled("gfx950", ["v_mfma_f32"])
            b = compiled("gfx950", ["v_mfma_f32", "s_waitcnt"])
            pa, pb, rule = root / "a.s", root / "b.s", root / "rule.json"
            pa.write_bytes(a); pb.write_bytes(b)
            rule.write_text(json.dumps(contract("gfx950", a, b, [{"id": "wait", "prefix": "s_waitcnt", "direction": "increase"}])))
            self.assertEqual(checker.main(["--a", str(pa), "--b", str(pb), "--contract", str(rule)]), 0)
            rule.write_text(json.dumps(contract("gfx950", a, b, [{"id": "wait", "prefix": "s_waitcnt", "direction": "decrease"}])))
            self.assertEqual(checker.main(["--a", str(pa), "--b", str(pb), "--contract", str(rule)]), 1)
            rule.write_text("{not JSON}")
            self.assertEqual(checker.main(["--a", str(pa), "--b", str(pb), "--contract", str(rule)]), 2)


if __name__ == "__main__":
    unittest.main()
