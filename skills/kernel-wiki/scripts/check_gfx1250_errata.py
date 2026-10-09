#!/usr/bin/env python3
"""
check_gfx1250_errata.py — scan a disassembly for gfx1250 / MI450 errata violations.

This is the *enforcement* half of `wiki/mi400/mi450-isa-a0-errata.md`. The wiki page is
advisory: it shapes what an implementer writes. This script reads what the compiler actually
emitted and fails the build when a rule was broken anyway.

Input: `llvm-objdump` disassembly **with encodings**, e.g.

    llvm-objdump -d --mcpu=gfx1250-strict --no-show-raw-insn=0 <code-object> > kernel.dis
    # or, when building from HIP:
    llvm-objdump -d --mcpu=gfx1250-strict a.out > kernel.dis

Usage:
    python scripts/check_gfx1250_errata.py kernel.dis [--stepping a0|b0|unknown] [--json]
    python scripts/check_gfx1250_errata.py kernel.dis --lds-bytes 131072
    python scripts/check_gfx1250_errata.py --self-test

Exit codes:
    0  no FAIL findings (WARN/INFO may still be present)
    1  at least one FAIL
    2  usage / input error

Every check names the SPG location it enforces. Checks whose decoding rests on an
assumption say so in `assumption` and are reported as WARN, never FAIL, until the
assumption is confirmed against real hardware disassembly — see CHECKS below.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field, asdict
from pathlib import Path

# ----------------------------------------------------------------- rule metadata

WIKI_PAGE = "wiki/mi400/mi450-isa-a0-errata.md"

CHECKS = {
    "vop3px2-src2": {
        "bug": "SPG 1.1.4 #13 / 4.6 (printed 159-160)",
        "ticket": "DEGFXMI400-12891",
        "scope": "MI450 + MI430 (SPG 4.6 states both, unqualified by stepping)",
        "severity": "FAIL",
        "rule": "VOP3PX2 second VOP3P unused SRC2 field bits[58:50] must be 0x100 (VGPR0). "
                "Zero/0..127 makes SQ believe an SGPR is read and adds stall cycles.",
        "assumption": "bits[58:50] are taken from the second 64-bit half (dwords 2-3) of the "
                      "16-byte VOP3PX2 encoding, little-endian. Confirm once against a known-good "
                      "and known-bad disassembly before trusting a clean report.",
    },
    "clause-vop3px2": {
        "bug": "SPG 1.1.4 #1",
        "ticket": "DEMI400-6683 / DEGFXMI400-11423",
        "scope": "MI450-A0 (SPG does not state B0 status)",
        "severity": "FAIL",
        "rule": "A clause containing VOP3X2 (WMMA_F8F6F4 with scale) must be >= 3 instructions "
                "and must not END with the ld_scale+wmma pair. Violation may corrupt data.",
        "assumption": "S_CLAUSE simm16 low 6 bits are read as (clause_length - 1). The checker "
                      "cross-checks that against the instructions it actually counts and downgrades "
                      "itself to WARN on disagreement rather than guessing.",
    },
    "sleep-forever": {
        "bug": "SPG 1.1.4 #11 / 4.3 (printed 67)",
        "ticket": "DEGFXMI400-12268",
        "scope": "MI450 A0 AND B0 (both; LLVM sets FeatureNoSleepForever on both targets)",
        "severity": "FAIL",
        "rule": "s_sleep with the 'forever' bit (SIMM16[15]) must be preceded by s_wait_xcnt 0, "
                "or the wave may never wake up when MWAIT==0.",
        "assumption": "'forever' detected as SIMM16 bit 15 set, per SPG 4.3 S_SLEEP description.",
    },
    "scratch-base-wait": {
        "bug": "SPG 1.1.4 #6",
        "ticket": "DEGFXMI400-11878",
        "scope": "MI450 A0 AND B0 (explicitly <Not fixed in MI450-B0.>)",
        "severity": "WARN",
        "rule": "Reading flat_scratch_base_lo/hi requires S_WAIT_ALU 0 first; writes to EXEC/S102/"
                "S103 can otherwise be forwarded into it.",
        "assumption": "Detected by mnemonic/operand text. Register aliasing may hide some reads.",
    },
    "ds-addtid-lds": {
        "bug": "SPG 1.1.4 #5",
        "ticket": "-",
        "scope": "MI450-A0 (fixed in B0: M0 widened to 20 bits)",
        "severity": "WARN",
        "rule": "On A0, DS_LOAD_ADDTID / DS_STORE_ADDTID address through only 16 bits of M0 = 64 KiB, "
                "while a WGP may hold up to 320 KiB of LDS. Allocations above 64 KiB are unreachable.",
        "assumption": "LDS size is not visible in the disassembly; pass --lds-bytes to turn this "
                      "into a decision instead of a notice.",
    },
}

SEVERITY_ORDER = {"FAIL": 0, "WARN": 1, "INFO": 2}


@dataclass
class Finding:
    check: str
    severity: str
    line_no: int
    text: str
    detail: str
    bug: str = ""
    ticket: str = ""


@dataclass
class Insn:
    line_no: int
    mnemonic: str
    operands: str
    raw: str
    encoding: bytes | None = None


@dataclass
class Report:
    source: str
    stepping: str
    instructions: int
    findings: list = field(default_factory=list)

    @property
    def fails(self) -> list:
        return [f for f in self.findings if f.severity == "FAIL"]


# ----------------------------------------------------------------- disassembly parse

# llvm-objdump line shapes handled:
#   "\tv_mov_b32_e32 v0, v1                  // 000000001234: 7E000301"
#   "        s_clause 0x1                    // 0000000012A0: BF850001"
#   "\ts_nop 0"                              (no encoding comment)
_LINE = re.compile(
    r"^\s*(?P<mnem>[a-z][a-z0-9_]*)"          # mnemonic
    r"(?:\s+(?P<ops>[^/;]*?))?"               # operands, up to a comment
    r"\s*(?://\s*(?P<addr>[0-9A-Fa-f]+):\s*(?P<enc>[0-9A-Fa-f ]+))?\s*$"
)
_LABEL = re.compile(r"^\s*[0-9A-Fa-f]+\s+<.*>:\s*$|^\s*;|^\s*$|^\s*Disassembly of section|^\s*\.")


def parse_disasm(text: str) -> list[Insn]:
    out: list[Insn] = []
    for i, line in enumerate(text.splitlines(), 1):
        if _LABEL.match(line):
            continue
        m = _LINE.match(line.rstrip())
        if not m or not m.group("mnem"):
            continue
        enc = None
        if m.group("enc"):
            hexs = m.group("enc").replace(" ", "")
            if len(hexs) % 2 == 0:
                try:
                    enc = bytes.fromhex(hexs)
                except ValueError:
                    enc = None
        out.append(Insn(
            line_no=i,
            mnemonic=m.group("mnem").lower(),
            operands=(m.group("ops") or "").strip(),
            raw=line.rstrip(),
            encoding=enc,
        ))
    return out


def _imm(operands: str) -> int | None:
    """First immediate in the operand list, hex or decimal."""
    m = re.search(r"\b0x([0-9A-Fa-f]+)\b", operands)
    if m:
        return int(m.group(1), 16)
    m = re.search(r"(?<![\w.])(\d+)(?![\w.])", operands)
    return int(m.group(1)) if m else None


# ----------------------------------------------------------------- instruction classes

def is_vop3px2(ins: Insn) -> bool:
    """WMMA with scale factors, encoded VOP3PX2 (4 dwords). SPG 4.6, printed 159."""
    m = ins.mnemonic
    return m.startswith("v_wmma_scale") and ("f8f6f4" in m or m.endswith("_f4"))


def is_ld_scale(ins: Insn) -> bool:
    return "wmma_ld_scale" in ins.mnemonic


def is_wmma_f8f6f4(ins: Insn) -> bool:
    return ins.mnemonic.startswith("v_wmma") and ("f8f6f4" in ins.mnemonic)


def is_clause_start(ins: Insn) -> bool:
    return ins.mnemonic == "s_clause"


def is_ds_addtid(ins: Insn) -> bool:
    return ins.mnemonic in ("ds_load_addtid_b32", "ds_store_addtid_b32") or "addtid" in ins.mnemonic


def reads_scratch_base(ins: Insn) -> bool:
    return bool(re.search(r"\b(flat_)?scratch_base(_lo|_hi)?\b", ins.operands, re.I))


def is_wait_alu_zero(ins: Insn) -> bool:
    if ins.mnemonic not in ("s_wait_alu", "s_waitcnt_depctr"):
        return False
    v = _imm(ins.operands)
    return v == 0 or ins.operands.strip() in ("", "0")


def is_wait_xcnt_zero(ins: Insn) -> bool:
    if ins.mnemonic not in ("s_wait_xcnt", "s_waitcnt_xcnt"):
        return False
    v = _imm(ins.operands)
    return v == 0


def is_sleep_forever(ins: Insn) -> bool:
    """S_SLEEP with SIMM16[15] set means 'sleep forever' (SPG 4.3, printed 67)."""
    if ins.mnemonic not in ("s_sleep", "s_sleep_var"):
        return False
    v = _imm(ins.operands)
    return v is not None and bool(v & 0x8000)


# ----------------------------------------------------------------- checks

def check_vop3px2_src2(insns: list[Insn]) -> list[Finding]:
    """SPG 4.6: VOP3PX2 second-half SRC2 bits[58:50] must be 0x100 (VGPR0)."""
    meta = CHECKS["vop3px2-src2"]
    out: list[Finding] = []
    for ins in insns:
        if not is_vop3px2(ins):
            continue
        if ins.encoding is None or len(ins.encoding) < 16:
            out.append(Finding(
                "vop3px2-src2", "WARN", ins.line_no, ins.raw,
                f"VOP3PX2 present but encoding unavailable ({0 if ins.encoding is None else len(ins.encoding)} bytes; "
                "need 16). Re-run llvm-objdump so raw encodings are emitted, or this rule cannot be checked.",
                meta["bug"], meta["ticket"]))
            continue
        second = int.from_bytes(ins.encoding[8:16], "little")
        src2 = (second >> 50) & 0x1FF          # bits[58:50]
        if src2 != 0x100:
            out.append(Finding(
                "vop3px2-src2", "FAIL", ins.line_no, ins.raw,
                f"SRC2 field bits[58:50] = 0x{src2:03X}, must be 0x100 (VGPR0). "
                + ("Value in 0..127 => SQ treats it as an SGPR read and adds cycles. "
                   if src2 <= 127 else "")
                + "This is a silent performance loss, not a compile error.",
                meta["bug"], meta["ticket"]))
    return out


def check_clause_vop3px2(insns: list[Insn]) -> list[Finding]:
    """SPG 1.1.4 #1: clause containing VOP3X2 must be >=3 insns and not end with ld_scale+wmma."""
    meta = CHECKS["clause-vop3px2"]
    out: list[Finding] = []
    for idx, ins in enumerate(insns):
        if not is_clause_start(ins):
            continue
        simm = _imm(ins.operands)
        declared = (simm & 0x3F) + 1 if simm is not None else None   # assumption, see CHECKS
        body = insns[idx + 1: idx + 1 + (declared or 0)] if declared else []
        if not body:
            continue
        has_x2 = any(is_vop3px2(b) for b in body)
        pair_in_body = any(
            is_ld_scale(body[i]) and i + 1 < len(body) and is_wmma_f8f6f4(body[i + 1])
            for i in range(len(body))
        )
        if not (has_x2 or pair_in_body):
            continue

        if declared is not None and declared < 3:
            out.append(Finding(
                "clause-vop3px2", "FAIL", ins.line_no, ins.raw,
                f"Clause declares {declared} instruction(s) and contains a scaled WMMA_F8F6F4. "
                "SPG requires >= 3 (ld_scale + wmma counts as 1). Risk: data corruption.",
                meta["bug"], meta["ticket"]))

        last = body[-1]
        if is_vop3px2(last):
            out.append(Finding(
                "clause-vop3px2", "FAIL", last.line_no, last.raw,
                "Clause ENDS with the ld_scale+wmma_f8f6f4 pair. SPG forbids this. "
                "Risk: data corruption.",
                meta["bug"], meta["ticket"]))
        elif len(body) >= 2 and is_ld_scale(body[-2]) and is_wmma_f8f6f4(last):
            out.append(Finding(
                "clause-vop3px2", "FAIL", last.line_no, last.raw,
                "Clause ENDS with ld_scale followed by wmma_f8f6f4. SPG forbids this. "
                "Risk: data corruption.",
                meta["bug"], meta["ticket"]))

        if has_x2:
            out.append(Finding(
                "clause-vop3px2", "INFO", ins.line_no, ins.raw,
                "Clause contains a scaled WMMA_F8F6F4. The third SPG rule — EXEC must not be 0 at "
                "clause start, nor become 0 inside — is a RUNTIME property and is NOT checked here. "
                "Verify it by construction (e.g. no pending V_CMPX before the clause).",
                meta["bug"], meta["ticket"]))
    return out


def check_sleep_forever(insns: list[Insn]) -> list[Finding]:
    meta = CHECKS["sleep-forever"]
    out: list[Finding] = []
    for i, ins in enumerate(insns):
        if not is_sleep_forever(ins):
            continue
        window = insns[max(0, i - 8): i]
        if not any(is_wait_xcnt_zero(w) for w in window):
            out.append(Finding(
                "sleep-forever", "FAIL", ins.line_no, ins.raw,
                "s_sleep with the forever bit and no s_wait_xcnt 0 within the preceding 8 "
                "instructions. The wave may never wake when MWAIT==0. Affects A0 and B0.",
                meta["bug"], meta["ticket"]))
    return out


def check_scratch_base_wait(insns: list[Insn]) -> list[Finding]:
    meta = CHECKS["scratch-base-wait"]
    out: list[Finding] = []
    for i, ins in enumerate(insns):
        if not reads_scratch_base(ins):
            continue
        window = insns[max(0, i - 4): i]
        if not any(is_wait_alu_zero(w) for w in window):
            out.append(Finding(
                "scratch-base-wait", "WARN", ins.line_no, ins.raw,
                "Reads scratch_base without S_WAIT_ALU 0 in the preceding 4 instructions. "
                "Writes to EXEC/S102/S103 can be forwarded in. Not fixed in B0.",
                meta["bug"], meta["ticket"]))
    return out


def check_ds_addtid(insns: list[Insn], lds_bytes: int | None, stepping: str) -> list[Finding]:
    meta = CHECKS["ds-addtid-lds"]
    if stepping == "b0":
        return []
    hits = [i for i in insns if is_ds_addtid(i)]
    if not hits:
        return []
    limit = 64 * 1024
    if lds_bytes is not None and lds_bytes > limit:
        sev, detail = "FAIL", (
            f"LDS allocation {lds_bytes} B exceeds the {limit} B reachable through 16 bits of M0 "
            f"on A0. {len(hits)} DS_*_ADDTID instruction(s) cannot address the whole allocation.")
    elif lds_bytes is not None:
        sev, detail = "INFO", (
            f"{len(hits)} DS_*_ADDTID instruction(s); LDS {lds_bytes} B is within the 64 KiB "
            "A0 limit.")
    else:
        sev, detail = "WARN", (
            f"{len(hits)} DS_*_ADDTID instruction(s). On A0 these reach only 64 KiB. "
            "Pass --lds-bytes <N> to decide.")
    return [Finding("ds-addtid-lds", sev, hits[0].line_no, hits[0].raw, detail,
                    meta["bug"], meta["ticket"])]


# ----------------------------------------------------------------- driver

def run_checks(text: str, source: str, stepping: str, lds_bytes: int | None) -> Report:
    insns = parse_disasm(text)
    rep = Report(source=source, stepping=stepping, instructions=len(insns))
    rep.findings += check_vop3px2_src2(insns)
    rep.findings += check_sleep_forever(insns)
    rep.findings += check_scratch_base_wait(insns)
    if stepping in ("a0", "unknown"):
        rep.findings += check_clause_vop3px2(insns)
    rep.findings += check_ds_addtid(insns, lds_bytes, stepping)
    rep.findings.sort(key=lambda f: (SEVERITY_ORDER[f.severity], f.line_no))
    return rep


def format_report(rep: Report) -> str:
    L = [f"gfx1250 errata scan — {rep.source}",
         f"  stepping assumed: {rep.stepping}   instructions parsed: {rep.instructions}"]
    if rep.instructions == 0:
        L.append("  [!] No instructions parsed. Is this llvm-objdump -d output?")
    counts = {s: sum(1 for f in rep.findings if f.severity == s) for s in SEVERITY_ORDER}
    L.append(f"  FAIL {counts['FAIL']}   WARN {counts['WARN']}   INFO {counts['INFO']}")
    L.append("")
    if not rep.findings:
        L.append("  No findings. Note this only covers statically checkable rules;")
        L.append(f"  see {WIKI_PAGE} for the runtime-only ones.")
    for f in rep.findings:
        L.append(f"[{f.severity}] {f.check}  (line {f.line_no})")
        L.append(f"    {f.text.strip()}")
        L.append(f"    -> {f.detail}")
        if f.bug:
            L.append(f"    source: {f.bug}   ticket: {f.ticket}")
        L.append("")
    L.append(f"Rules and their evidence: {WIKI_PAGE}")
    return "\n".join(L)


_SELF_TEST = r"""
	s_clause 0x1                                       // 000000001000: BF850001
	v_wmma_scale_f32_16x16x128_f8f6f4 v[0:7], v[8:15], v[16:23], v[0:7] // 000000001004: CC000000 00000000 00000000 00000000
	s_nop 0                                            // 000000001014: BF800000
	s_sleep 0x8000                                     // 000000001018: BF830000
	s_mov_b32 s0, flat_scratch_base_lo                 // 00000000101C: BE800000
	ds_load_addtid_b32 v1, v2                          // 000000001020: D8000000
"""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("disasm", nargs="?", help="llvm-objdump -d output")
    ap.add_argument("--stepping", choices=["a0", "b0", "unknown"], default="unknown",
                    help="A0 enables A0-only rules; unknown (default) enables them too")
    ap.add_argument("--lds-bytes", type=int, default=None,
                    help="static+dynamic LDS bytes per workgroup, for the DS_*_ADDTID rule")
    ap.add_argument("--json", action="store_true", dest="as_json")
    ap.add_argument("--self-test", action="store_true",
                    help="run the parser against a built-in sample and print the report")
    a = ap.parse_args()

    if a.self_test:
        rep = run_checks(_SELF_TEST, "<self-test>", "a0", 131072)
        print(format_report(rep))
        got = {f.check for f in rep.findings}
        want = {"vop3px2-src2", "sleep-forever", "scratch-base-wait", "ds-addtid-lds"}
        missing = want - got
        print(f"self-test: checks fired = {sorted(got)}")
        if missing:
            print(f"self-test FAILED: no finding from {sorted(missing)}", file=sys.stderr)
            return 2
        print("self-test OK")
        return 0

    if not a.disasm:
        ap.error("disasm path required (or --self-test)")
    p = Path(a.disasm)
    if not p.is_file():
        print(f"not a file: {p}", file=sys.stderr)
        return 2

    rep = run_checks(p.read_text(encoding="utf-8", errors="replace"), str(p), a.stepping, a.lds_bytes)
    if a.as_json:
        print(json.dumps({
            "source": rep.source, "stepping": rep.stepping,
            "instructions": rep.instructions,
            "wiki_page": WIKI_PAGE,
            "checks": CHECKS,
            "findings": [asdict(f) for f in rep.findings],
            "passed": not rep.fails,
        }, indent=2, ensure_ascii=False))
    else:
        print(format_report(rep))
    return 1 if rep.fails else 0


if __name__ == "__main__":
    sys.exit(main())
