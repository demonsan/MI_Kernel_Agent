#!/usr/bin/env python3
"""wiki_bridge.py — use kernel-wiki as the single source of metric formulas and bottleneck knowledge.

This skill does not keep its own copy of counter formulas. It loads
kernel-wiki's data/<arch>_bottleneck_pmc.json (MI350/gfx950 calibrated on
hardware; MI450/gfx1250 marked `unvalidated`), evaluates each metric formula
over ONE dispatch of ONE capture pass, and carries kernel-wiki's own verdict
for the formula into the result.

Every result has an explicit status — never a silent 0:
  ok            computed
  missing       a counter / field / variable the formula needs was not in this pass
  cross-pass    the missing names exist only in another pass (not spliced: different replays)
  not-evaluable the formula is prose, has a placeholder, or needs per-instance data
                that an aggregated CSV cannot provide (e.g. reduce(X, max))
  undefined     arithmetic is undefined (division by zero)

Stdlib only.
"""

from __future__ import annotations

import ast
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL_ROOT = HERE.parent


# ---------------------------------------------------------------------------
# locating kernel-wiki
# ---------------------------------------------------------------------------

def kernel_wiki_root(explicit: str | None = None) -> Path:
    candidates = [explicit, os.environ.get("KERNEL_WIKI_ROOT"),
                  str(SKILL_ROOT.parent / "kernel-wiki"),
                  str(Path.home() / ".claude" / "skills" / "kernel-wiki")]
    for c in candidates:
        if c and (Path(c) / "data").is_dir() and (Path(c) / "scripts" / "query.py").is_file():
            return Path(c).resolve()
    raise FileNotFoundError("kernel-wiki not found: pass --kernel-wiki, set KERNEL_WIKI_ROOT, "
                            "or install it next to this skill (skills/kernel-wiki).")


def gfx_from_version(version) -> str | None:
    """rocprofv3 agent_info Gfx_Target_Version 90500 -> gfx950, 120500 -> gfx1250."""
    try:
        v = int(version)
    except (TypeError, ValueError):
        return None
    major, minor, step = v // 10000, (v // 100) % 100, v % 100
    return f"gfx{major}{minor:x}{step:x}"


def load_arch_data(wiki: Path, gfx: str | None = None, arch: str | None = None) -> dict | None:
    for f in sorted((wiki / "data").glob("*_bottleneck_pmc.json")):
        data = json.loads(f.read_text(encoding="utf-8"))
        if (arch and data.get("arch") == arch) or (gfx and data.get("gfx") == gfx):
            data["_file"] = str(f.relative_to(wiki))
            return data
    return None


def wiki_query(wiki: Path, text: str, arch: str | None = None, limit: int = 5) -> list[dict]:
    """Run kernel-wiki's query.py --json; returns [] if it fails (never invents pages)."""
    cmd = [sys.executable, str(wiki / "scripts" / "query.py"), text, "--json"]
    if arch:
        cmd += ["--arch", arch]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=60, cwd=wiki).stdout
        data = json.loads(out)
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
        return []
    rows = data.get("results", data) if isinstance(data, dict) else data
    return rows[:limit] if isinstance(rows, list) else []


# ---------------------------------------------------------------------------
# runtime variables (CU count, XCDs, ...)
# ---------------------------------------------------------------------------

AGENT_VARS = {  # variable -> (agent_info column, provenance note)
    "cu_per_gpu": ("Cu_Count", "agent_info.Cu_Count (CUs visible to the process; partition-dependent)"),
    "num_xcd": ("Num_Xcc", "agent_info.Num_Xcc"),
    "se_per_gpu": ("Num_Shader_Banks", "agent_info.Num_Shader_Banks — ASSUMED equal to rocminfo 'Shader Engines'; override with --var se_per_gpu=N"),
    "wave_size": ("Wave_Front_Size", "agent_info.Wave_Front_Size"),
    "simd_per_cu": ("Simd_Per_Cu", "agent_info.Simd_Per_Cu"),
    "max_waves_per_simd": ("Max_Waves_Per_Simd", "agent_info.Max_Waves_Per_Simd"),
    "max_waves_per_cu": ("Max_Waves_Per_Cu", "agent_info.Max_Waves_Per_Cu"),
    "lds_kb_per_cu": ("Lds_Size_In_Kb", "agent_info.Lds_Size_In_Kb"),
    "max_sclk": ("Max_Engine_Clk_Fcompute", "agent_info.Max_Engine_Clk_Fcompute (MHz, maximum — not the clock during the run)"),
}


def runtime_vars(agent: dict | None, overrides: dict) -> tuple[dict, dict]:
    values, provenance = {}, {}
    for var, (col, note) in AGENT_VARS.items():
        if agent and isinstance(agent.get(col), (int, float)):
            values[var], provenance[var] = agent[col], note
    for k, v in overrides.items():
        values[k], provenance[k] = v, "--var (user override)"
    return values, provenance


# ---------------------------------------------------------------------------
# formula evaluation
# ---------------------------------------------------------------------------

class Missing(Exception):
    def __init__(self, names):
        super().__init__(", ".join(sorted(names)))
        self.names = set(names)


class NotEvaluable(Exception):
    pass


_CUT = re.compile(r"\s{2,}(?=[\[(\-—])|;|\s—\s|，|。")


def expression_part(formula: str) -> str:
    """kernel-wiki formulas append notes after two spaces / ';' / ' — '. Keep the expression."""
    return _CUT.split((formula or "").strip(), maxsplit=1)[0].strip()


def _align(n):
    return lambda x: math.ceil(x / n) * n


FUNCS = {"min": min, "max": max, "abs": abs, "floor": math.floor, "ceil": math.ceil, "round": round,
         "frac": lambda x: x - math.floor(x), "align4": _align(4), "align8": _align(8), "align16": _align(16),
         "align64": _align(64), "sqrt": math.sqrt}
_BIN = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b,
        ast.Div: lambda a, b: a / b, ast.FloorDiv: lambda a, b: a // b, ast.Mod: lambda a, b: a % b,
        ast.Pow: lambda a, b: a ** b}
_CMP = {ast.Gt: lambda a, b: a > b, ast.GtE: lambda a, b: a >= b, ast.Lt: lambda a, b: a < b,
        ast.LtE: lambda a, b: a <= b, ast.Eq: lambda a, b: a == b, ast.NotEq: lambda a, b: a != b}


class Evaluator:
    """Evaluate kernel-wiki metric formulas over one dispatch of one pass."""

    def __init__(self, data: dict, dispatch, rvars: dict):
        self.metrics = {m["id"]: m for m in data.get("metrics", [])}
        self.d = dispatch
        self.rvars = rvars
        self.assumptions: set[str] = set()
        self._stack: list[str] = []

    # -- name resolution -----------------------------------------------------
    def lookup(self, name: str):
        d = self.d
        if name in d.counters and d.counters[name] is not None:
            return d.counters[name]
        if name in ("Start_Timestamp", "End_Timestamp"):
            v = d.start_ns if name == "Start_Timestamp" else d.end_ns
            if v is None:
                raise Missing({name})
            return v
        if name in d.geometry and not isinstance(d.geometry[name], list):
            return d.geometry[name]
        if name in self.rvars:
            return self.rvars[name]
        if name.endswith("_PER_XCD"):
            base = name[: -len("_PER_XCD")]
            if "num_xcd" not in self.rvars:
                raise Missing({"num_xcd"})
            self.assumptions.add(f"{name} = {base} / num_xcd (kernel-wiki runtime_variables)")
            return self.lookup(base) / self.rvars["num_xcd"]
        if name in self.metrics:
            return self.metric_value(name)
        raise Missing({name})

    def metric_value(self, mid: str):
        if mid in self._stack:
            raise NotEvaluable(f"cyclic metric reference via {mid}")
        self._stack.append(mid)
        try:
            return self._eval_text(self.metrics[mid].get("formula", ""))
        finally:
            self._stack.pop()

    # -- expression ------------------------------------------------------------
    def _eval_text(self, formula: str):
        expr = expression_part(formula)
        if not expr:
            raise NotEvaluable("empty formula")
        if re.search(r"<[^>]+>|\bsum_|\bΣ|∑|\{[^}]*\.\.[^}]*\}|\{[^}]*,[^}]*\}", expr):
            raise NotEvaluable("formula contains a placeholder, a counter family or a symbolic sum")
        if re.fullmatch(r"[A-Za-z_][\w]*(\s*,\s*[A-Za-z_][\w]*)+(\s*\(.*)?", expr):
            raise NotEvaluable("a list of raw counters, not one value (an A/B-delta metric): compare each counter directly")
        try:
            tree = ast.parse(expr, mode="eval")
        except SyntaxError as exc:
            raise NotEvaluable(f"formula is not an arithmetic expression ({exc.msg})") from None
        return self._eval(tree.body)

    def _eval(self, node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.Name):
            return self.lookup(node.id)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            v = self._eval(node.operand)
            return -v if isinstance(node.op, ast.USub) else v
        if isinstance(node, ast.BinOp) and type(node.op) in _BIN:
            missing, vals = set(), []
            for side in (node.left, node.right):
                try:
                    vals.append(self._eval(side))
                except Missing as m:
                    missing |= m.names
            if missing:
                raise Missing(missing)
            return _BIN[type(node.op)](*vals)
        if isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in _CMP:
            return _CMP[type(node.ops[0])](self._eval(node.left), self._eval(node.comparators[0]))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            fn = node.func.id
            if fn == "reduce":
                return self._reduce(node)
            if fn in FUNCS:
                missing, args = set(), []
                for a in node.args:
                    try:
                        args.append(self._eval(a))
                    except Missing as m:
                        missing |= m.names
                if missing:
                    raise Missing(missing)
                return FUNCS[fn](*args)
            raise NotEvaluable(f"unsupported function {fn}()")
        raise NotEvaluable(f"unsupported syntax {type(node).__name__}")

    def _reduce(self, node):
        if len(node.args) != 2 or not isinstance(node.args[1], ast.Name):
            raise NotEvaluable("reduce() with unexpected arguments")
        mode = node.args[1].id
        if mode != "sum":
            raise NotEvaluable(f"reduce(..., {mode}) needs per-instance values; an aggregated rocprofv3 CSV "
                               "cannot recover it — collect the config-defined derived metric instead")
        self.assumptions.add("reduce(X, sum) taken as the CSV Counter_Value (rocprofv3 aggregates instances)")
        return self._eval(node.args[0])


def evaluate_metric(data: dict, mid: str, dispatch, rvars: dict) -> dict:
    m = {x["id"]: x for x in data.get("metrics", [])}[mid]
    ev = Evaluator(data, dispatch, rvars)
    res = {"id": mid, "name": m.get("name", mid), "unit": m.get("unit", ""), "verdict": m.get("verdict", "unknown"),
           "formula": m.get("formula", ""), "expression": expression_part(m.get("formula", "")),
           "value": None, "status": "ok", "detail": "", "assumptions": []}
    try:
        v = ev.metric_value(mid)
        if isinstance(v, bool):
            v = int(v)
        res["value"] = v
    except Missing as exc:
        res["status"], res["detail"], res["missing"] = "missing", f"needs {exc}", sorted(exc.names)
    except NotEvaluable as exc:
        res["status"], res["detail"] = "not-evaluable", str(exc)
    except ZeroDivisionError:
        res["status"], res["detail"] = "undefined", "division by zero (denominator counter is 0 in this dispatch)"
    except (OverflowError, ValueError, TypeError) as exc:
        res["status"], res["detail"] = "undefined", f"arithmetic error: {exc}"
    # gfx1250 formulas are written on raw per-instance counters (often reduce(X, max)), but the passes
    # collect the vendor config's derived metric of the same quantity (metric.counters == [<derived name>]).
    # rocprofv3 evaluates that expression itself and writes the result under the derived name.
    derived = m.get("counters") or []
    if res["status"] != "ok" and len(derived) == 1 and isinstance(dispatch.counters.get(derived[0]), (int, float)):
        defn = (data.get("counters") or {}).get(derived[0]) if isinstance(data.get("counters"), dict) else None
        if defn is None or defn.get("expression") or defn.get("verdict") == "config-defined":
            res.update(value=dispatch.counters[derived[0]], status="ok", detail="")
            res.pop("missing", None)
            ev.assumptions.add(f"value of the vendor-derived metric {derived[0]} as emitted by rocprofv3"
                               + (f" (config expression: {defn['expression']})" if defn and defn.get("expression") else ""))
    res["assumptions"] = sorted(ev.assumptions)
    if m.get("caveat"):
        res["caveat"] = m["caveat"]
    return res
