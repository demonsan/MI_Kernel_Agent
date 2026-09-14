#!/usr/bin/env python3
"""
analyze.py — analyzer v0.1 CLI.

Runs the observability matrix FIRST, then computes only the metrics licensed
by answerable/partially-answerable verdicts. Refusals are first-class results,
not errors.

Usage:
    python scripts/analyze.py --capture PATH [--rulepack PATH] [options]

    --capture PATH        normalized capture JSON, or a raw capture directory
                          (ingested automatically)
    --rulepack PATH       rule pack root directory (alias: --rules)
                          default: the public demo rule pack
    --question ID         repeatable; highlight these questions
    --scope SCOPE         kernel-window|mainloop-steady|per-iteration|per-wave|per-block-busy
    --assert-regime R     compute-bound|memory-bound (recorded as caller-asserted)
    --json                emit the JSON result to stdout (default: text summary)
    --explain             verbose text: five-part refusal records
    --strict              exit 5 if ANY guardrail triggered
    --emit-config         request an executable instrument configuration
    --output-dir PATH     write report.md and result.json here (nothing is
                          written anywhere else)

Exit codes:
    0 ran to completion (verdicts and refusals in the output are not errors)
    1 usage error (bad arguments, unreadable path)
    2 internal error (a bug)
    3 capture invalid
    4 rule pack invalid
    5 --strict and at least one guardrail triggered
    6 --emit-config requested and refused

No --force, no --assume-*, no --best-effort flag exists. Adding one is a
contract violation.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
_SKILL_ROOT = _SCRIPT_DIR.parent
sys.path.insert(0, str(_SKILL_ROOT))

from lib.analyzer import (  # noqa: E402
    AnalysisResult, CaptureInvalid, Refusal, RulePackInvalid,
)
from lib.analyzer.ingest import ingest_capture  # noqa: E402
from lib.analyzer.capture_io import load_capture, load_capture_dict  # noqa: E402
from lib.analyzer.rulepack import load_rulepack  # noqa: E402
from lib.analyzer.observability import evaluate_questions  # noqa: E402
from lib.analyzer.metrics import compute  # noqa: E402
from lib.analyzer.targets import emit_targets  # noqa: E402
from lib.analyzer.report import render_json, render_text  # noqa: E402
from lib.analyzer.model import (  # noqa: E402
    EXIT_CAPTURE_INVALID, EXIT_CONFIG_REFUSED, EXIT_INTERNAL,
    EXIT_OK, EXIT_RULEPACK_INVALID, EXIT_STRICT, EXIT_USAGE,
)

DEFAULT_RULEPACK = _SKILL_ROOT / "rules"


def _load_capture_input(path: Path, pack):
    """Load a normalized capture JSON or ingest a raw capture directory."""
    if path.is_dir():
        raw = ingest_capture(path, pack, capture_id=path.name)
        return load_capture_dict(raw, pack=pack)
    return load_capture(path, pack=pack)


def _emit_config(pack, question_ids):
    """Executable-configuration emission (ENGINE_INTERFACE section 5).
    Emits a configuration only when EVERY requested signal satisfies all
    clauses; otherwise emits nothing, sets refused_configs, exits 6."""
    requested: list[str] = []
    if question_ids:
        for qid in question_ids:
            q = pack.questions.get(qid)
            if q is None:
                continue
            for r in q.get("required_signals") or []:
                sid = r.get("signal_id")
                if sid not in requested:
                    requested.append(sid)
    else:
        requested = sorted(pack.signals)

    failures: list[dict] = []
    config: dict = {}
    for sid in sorted(requested):
        sig = pack.signals.get(sid)
        if sig is None:
            continue
        clause = None
        if sig.get("binding_status") != "bound":
            clause = "binding_status != bound"
        elif sig.get("executable_config_allowed") is not True:
            clause = "executable_config_allowed is false"
        elif not isinstance(sig.get("instrument_event_name"), str) or not sig.get("instrument_event_name"):
            clause = "instrument_event_name is null"
        elif sig.get("selector") is None:
            clause = "selector is null"
        elif sig.get("selector_provenance") in ("none", "unknown"):
            clause = "selector_provenance is none/unknown"
        elif sig.get("name_kind") == "catalog-id":
            clause = "name_kind is catalog-id (a catalog id is never an event name)"
        if clause is not None:
            failures.append({"signal_id": sid, "failing_clause": clause})
        else:
            config[sid] = {
                "instrument_event_name": sig.get("instrument_event_name"),
                "selector": sig.get("selector"),
                "select_register": sig.get("select_register"),
                "selector_provenance": sig.get("selector_provenance"),
            }
    if failures:
        return None, failures
    return config, []


def _usage_error(parser):
    """argparse exits 2 on usage errors; this CLI's contract says exit 1."""
    def _error(message):
        parser.print_usage(sys.stderr)
        print(f"ERROR (usage, exit 1): {message}", file=sys.stderr)
        sys.exit(EXIT_USAGE)
    return _error


def main() -> None:
    from lib.wiki_core import use_utf8_stdio
    use_utf8_stdio()
    parser = argparse.ArgumentParser(
        description="analyzer v0.1 — observability matrix first, refusal as a first-class result",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--capture", required=True,
                        help="normalized capture JSON or raw capture directory")
    parser.add_argument("--rulepack", "--rules", dest="rulepack",
                        default=str(DEFAULT_RULEPACK),
                        help="rule pack root directory (default: public demo pack)")
    parser.add_argument("--question", action="append", default=[],
                        help="highlight this question (repeatable)")
    parser.add_argument("--scope", default=None,
                        choices=["kernel-window", "mainloop-steady",
                                 "per-iteration", "per-wave", "per-block-busy"],
                        help="analysis scope")
    parser.add_argument("--assert-regime", default=None,
                        choices=["compute-bound", "memory-bound"],
                        help="regime asserted by the caller (recorded as an assumption)")
    parser.add_argument("--json", action="store_true",
                        help="emit the JSON result to stdout")
    parser.add_argument("--explain", action="store_true",
                        help="verbose text output with five-part refusal records")
    parser.add_argument("--strict", action="store_true",
                        help="exit 5 if any guardrail triggered")
    parser.add_argument("--emit-config", action="store_true",
                        help="request an executable instrument configuration")
    parser.add_argument("--output-dir", default=None,
                        help="write report.md and result.json here (and nowhere else)")
    # usage errors are exit 1 in this CLI's contract, not argparse's 2
    parser.error = _usage_error(parser)
    args = parser.parse_args()

    # -- rule pack (exit 4) --------------------------------------------------
    try:
        pack = load_rulepack(args.rulepack)
    except RulePackInvalid as e:
        print(f"ERROR (rule pack invalid, exit 4): {e}", file=sys.stderr)
        sys.exit(EXIT_RULEPACK_INVALID)
    except (OSError, ValueError) as e:
        print(f"ERROR (usage, exit 1): {e}", file=sys.stderr)
        sys.exit(EXIT_USAGE)

    # -- capture (exit 3) ----------------------------------------------------
    cap_path = Path(args.capture)
    if not cap_path.exists():
        print(f"ERROR (usage, exit 1): capture path not found: {cap_path}",
              file=sys.stderr)
        sys.exit(EXIT_USAGE)
    try:
        cap = _load_capture_input(cap_path, pack)
    except CaptureInvalid as e:
        print(f"ERROR (capture invalid, exit 3): {e}", file=sys.stderr)
        sys.exit(EXIT_CAPTURE_INVALID)
    except (OSError, ValueError) as e:
        print(f"ERROR (usage, exit 1): {e}", file=sys.stderr)
        sys.exit(EXIT_USAGE)

    # -- validate requested question ids ------------------------------------
    for qid in args.question:
        if qid not in pack.questions:
            print(f"ERROR (usage, exit 1): question {qid!r} not in rule pack "
                  f"{pack.rule_pack_id}", file=sys.stderr)
            sys.exit(EXIT_USAGE)

    # -- matrix first, then metrics ------------------------------------------
    verdicts = evaluate_questions(cap, pack, filter_ids=args.question or None)
    metrics = compute(cap, pack, verdicts)
    targets = emit_targets(cap, pack, verdicts, metrics,
                           asserted_regime=args.assert_regime)

    # -- refusals from every stage -------------------------------------------
    refusals: list[Refusal] = []
    for v in verdicts:
        if v.verdict not in ("answerable",):
            refusals.append(Refusal(
                stage="question", reason_id=v.reason_id, guardrail_id=None,
                message=v.message,
                evidence=list(v.evidence),
                would_close_it=v.would_close_it,
            ))
    for m in metrics:
        if m.status == "refused":
            refusals.append(Refusal(
                stage="metric", reason_id=m.reason_id or "not_computable_in_v01",
                guardrail_id=m.triggered_guardrails[0] if m.triggered_guardrails else None,
                message=m.message,
                evidence=list(m.evidence),
                would_close_it=m.would_close_it,
            ))
    for t in targets:
        if t.status == "refused":
            refusals.append(Refusal(
                stage="output", reason_id=t.reason_id or "metric_not_licensed",
                guardrail_id=None,
                message=f"Optimization target {t.target_id} refused: the primary "
                        f"metric is not computable from this capture.",
                evidence=[], would_close_it=None,
            ))

    # -- config emission (exit 6) ---------------------------------------------
    refused_configs = False
    executable = False
    config_emission = None
    if args.emit_config:
        config, failures = _emit_config(pack, args.question)
        if config is None:
            refused_configs = True
            for f in failures:
                refusals.append(Refusal(
                    stage="config-emission",
                    reason_id="unbound_signal_in_config_emission",
                    guardrail_id="executable_config_from_unbound_events",
                    message=f"Signal {f['signal_id']} fails emission: "
                            f"{f['failing_clause']}. No configuration is emitted.",
                    evidence=[f"signal:{f['signal_id']}"],
                    would_close_it="Bind the event to a tool-reported event name "
                                   "and selector with cited provenance.",
                ))
        else:
            executable = True
            config_emission = config

    labels_applied: list[str] = []
    for v in verdicts:
        labels_applied.extend(v.labels)
    for m in metrics:
        labels_applied.extend(m.labels)

    result = AnalysisResult(
        capture=cap, pack=pack, verdicts=verdicts, metrics=metrics,
        conversions=[], refusals=refusals, targets=targets,
        labels_applied=labels_applied, refused_configs=refused_configs,
        executable=executable, config_emission=config_emission,
        highlighted_questions=list(args.question),
        asserted_regime=args.assert_regime,
    )

    # -- render (banned-phrase check raises -> exit 2) -------------------------
    try:
        if args.json:
            out = render_json(result)
        else:
            out = render_text(result, explain=args.explain)
    except RuntimeError as e:
        print(f"ERROR (internal, exit 2): {e}", file=sys.stderr)
        sys.exit(EXIT_INTERNAL)

    print(out)

    # -- write outputs only to the caller-named directory ----------------------
    if args.output_dir:
        out_dir = Path(args.output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "result.json").write_text(render_json(result), encoding="utf-8")
        (out_dir / "report.md").write_text(
            "# Analyzer report — " + cap.capture_id + "\n\n```\n"
            + render_text(result, explain=True) + "\n```\n",
            encoding="utf-8",
        )

    # -- exit code --------------------------------------------------------------
    if args.emit_config and refused_configs:
        sys.exit(EXIT_CONFIG_REFUSED)
    if args.strict:
        any_hit = any(v.triggered_guardrails for v in verdicts) or \
            any(m.triggered_guardrails for m in metrics if m.status == "ok")
        if any_hit:
            sys.exit(EXIT_STRICT)
    sys.exit(EXIT_OK)


if __name__ == "__main__":
    main()