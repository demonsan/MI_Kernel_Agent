#!/usr/bin/env python3
"""Bounded, arch-scoped Opus A/B emitted-ASM effect gate (not a race checker).

Requires a PREDECLARED JSON contract with exact A/B SHA-256 digests. It checks
only that the compiled opcodes/resources reflect the intended A/B manipulation.
It cannot establish that those kernels executed, are correct, or are faster.
For gfx1250 an independent check_gfx1250_errata.py scan of encoded disassembly
and actual stepping is mandatory; this tool NEVER replaces that scanner.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ARCH = {"gfx950", "gfx1250"}
DIRECTION = {"increase", "decrease", "same", "different", "present-b", "absent-b"}
TOKEN = re.compile(r"^[A-Za-z][A-Za-z0-9_.]*$")
CHECK_ID = re.compile(r"^[A-Za-z][A-Za-z0-9_.-]*$")
OPCODE = re.compile(r"^\s*([a-z][a-z0-9_.]*)\b")
TARGET = re.compile(r'\.amdgcn_target\s+"[^"]*--(gfx\d+)"')
MAX_BYTES = 3_000_000


def read_blob(path: Path) -> bytes:
    if path.stat().st_size > MAX_BYTES:
        raise ValueError(f"ASM input too large: {path}")
    return path.read_bytes()


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def instructions(raw: bytes, arch: str) -> list[str]:
    text = raw.decode("utf-8")
    target = set(TARGET.findall(text))
    if target != {arch}:
        raise ValueError(f"emitted ASM target {sorted(target)} does not match {arch}")
    functions = re.findall(r'^\s*\.type\s+[^,]+,\s*@function\b', text, re.MULTILINE)
    if len(functions) > 1:
        raise ValueError('ASM input contains multiple functions: extract the exact A/B device kernel symbol first')
    out = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith((";", "#", ".")):
            continue
        hit = OPCODE.match(line)
        if hit and (hit.group(1).startswith(("v_", "s_", "ds_", "buffer_", "global_", "scratch_", "flat_"))):
            out.append(hit.group(1))
    if not out:
        raise ValueError("no recognizable AMDGPU instructions in emitted ASM")
    return out


def evaluate(contract: dict, a_bytes: bytes, b_bytes: bytes) -> dict:
    if contract.get("format") != 1 or contract.get("arch") not in ARCH:
        raise ValueError("format=1 and arch gfx950/gfx1250 are required")
    arch = contract["arch"]
    if arch == "gfx1250" and contract.get("stepping") not in {"a0", "b0", "unknown"}:
        raise ValueError("gfx1250 stepping=a0/b0/unknown is required")
    for name, data in (("a_sha256", a_bytes), ("b_sha256", b_bytes)):
        if contract.get(name) != digest(data):
            raise ValueError(f"{name} does not match exact emitted ASM bytes")
    checks = contract.get("checks")
    if not isinstance(checks, list) or not checks:
        raise ValueError("at least one predeclared opcode check required")
    ops_a, ops_b = instructions(a_bytes, arch), instructions(b_bytes, arch)
    results = []
    ids = set()
    for check in checks:
        if not isinstance(check, dict) or set(check) != {"id", "prefix", "direction"}:
            raise ValueError("each check requires only id/prefix/direction")
        key, prefix, direction = check["id"], check["prefix"], check["direction"]
        if not isinstance(key, str) or not CHECK_ID.fullmatch(key) or key in ids:
            raise ValueError("check.id must be unique and normalized")
        ids.add(key)
        if not isinstance(prefix, str) or not TOKEN.fullmatch(prefix) or direction not in DIRECTION:
            raise ValueError(f"invalid prefix or direction for {key}")
        n_a = sum(op.startswith(prefix) for op in ops_a)
        n_b = sum(op.startswith(prefix) for op in ops_b)
        ok = {
            "increase": n_b > n_a, "decrease": n_b < n_a,
            "same": n_b == n_a, "different": n_b != n_a,
            "present-b": n_b > 0, "absent-b": n_b == 0,
        }[direction]
        results.append({"id": key, "prefix": prefix, "direction": direction,
                        "a_count": n_a, "b_count": n_b, "verdict": "PASS" if ok else "FAIL"})
    # The emitted-ASM text can be identical while the source diff is not.
    # Never call an all-PASS report a correctness/performance certification.
    if a_bytes == b_bytes:
        results.append({"id": "exact-asm-identity", "verdict": "FAIL",
                        "reason": "A/B emitted ASM bytes identical: no compiled effect demonstrated"})
    return {"arch": arch, "stepping": contract.get("stepping"),
            "a_sha256": digest(a_bytes), "b_sha256": digest(b_bytes),
            "status": "PASS" if all(x["verdict"] == "PASS" for x in results) else "FAIL",
            "checks": results, "scope": "emitted-opcode-only; execution, safety and speed UNVERIFIED",
            "next_gates": ["dispatch-identity", "independent-correctness", "unprofiled-A/A-A/B", "valid-PMC"]
            + (["encoded-disassembly-gfx1250-errata-checker"] if arch == "gfx1250" else [])}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--a", type=Path, required=True, help="A-without emitted .s")
    p.add_argument("--b", type=Path, required=True, help="B-with emitted .s")
    p.add_argument("--contract", type=Path, required=True, help="predeclared JSON with A/B hashes")
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    try:
        rule = json.loads(a.contract.read_text(encoding="utf-8"))
        report = evaluate(rule, read_blob(a.a), read_blob(a.b))
    except (ValueError, OSError, UnicodeError, json.JSONDecodeError) as exc:
        print(json.dumps({"status": "REFUSED", "reason": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2 if a.json else None))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
