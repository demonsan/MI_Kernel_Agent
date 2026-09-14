#!/usr/bin/env python3
"""
capture_check.py — capture-only validation CLI (analyzer v0.1).

Validates the capture, prints the unknowns[] register and, with a rule pack,
the full observability verdict table WITHOUT computing any metric. This is
the "what can this capture support?" command.

Usage:
    python scripts/capture_check.py --capture PATH [--rulepack PATH] [--json]

Exit codes: 0 ok, 1 usage, 3 capture invalid, 4 rule pack invalid.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
_SKILL_ROOT = _SCRIPT_DIR.parent
sys.path.insert(0, str(_SKILL_ROOT))

from lib.analyzer import CaptureInvalid, RulePackInvalid  # noqa: E402
from lib.analyzer.capture_io import load_capture, load_capture_dict  # noqa: E402
from lib.analyzer.ingest import ingest_capture  # noqa: E402
from lib.analyzer.rulepack import load_rulepack  # noqa: E402
from lib.analyzer.observability import evaluate_questions  # noqa: E402
from lib.analyzer.model import (  # noqa: E402
    EXIT_CAPTURE_INVALID, EXIT_OK, EXIT_RULEPACK_INVALID, EXIT_USAGE,
)

DEFAULT_RULEPACK = _SKILL_ROOT / "rules"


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
        description="Validate a capture and show what it can support (no metrics)",
        epilog=__doc__,
    )
    parser.add_argument("--capture", required=True,
                        help="normalized capture JSON or raw capture directory")
    parser.add_argument("--rulepack", "--rules", dest="rulepack",
                        default=str(DEFAULT_RULEPACK),
                        help="rule pack root directory")
    parser.add_argument("--json", action="store_true", dest="as_json",
                        help="output as JSON")
    parser.error = _usage_error(parser)
    args = parser.parse_args()

    try:
        pack = load_rulepack(args.rulepack)
    except RulePackInvalid as e:
        print(f"ERROR (rule pack invalid, exit 4): {e}", file=sys.stderr)
        sys.exit(EXIT_RULEPACK_INVALID)
    except (OSError, ValueError) as e:
        print(f"ERROR (usage, exit 1): {e}", file=sys.stderr)
        sys.exit(EXIT_USAGE)

    cap_path = Path(args.capture)
    if not cap_path.exists():
        print(f"ERROR (usage, exit 1): capture path not found: {cap_path}",
              file=sys.stderr)
        sys.exit(EXIT_USAGE)
    try:
        if cap_path.is_dir():
            raw = ingest_capture(cap_path, pack, capture_id=cap_path.name)
            cap = load_capture_dict(raw, pack=pack)
        else:
            cap = load_capture(cap_path, pack=pack)
    except CaptureInvalid as e:
        print(f"ERROR (capture invalid, exit 3): {e}", file=sys.stderr)
        sys.exit(EXIT_CAPTURE_INVALID)
    except (OSError, ValueError) as e:
        print(f"ERROR (usage, exit 1): {e}", file=sys.stderr)
        sys.exit(EXIT_USAGE)

    verdicts = evaluate_questions(cap, pack)

    if args.as_json:
        out = {
            "capture_id": cap.capture_id,
            "valid": True,
            "unknowns": sorted(cap.raw.get("unknowns", []),
                               key=lambda u: u.get("ref", "")),
            "verdicts": [
                {
                    "question_id": v.question_id,
                    "verdict": v.verdict,
                    "reason_id": v.reason_id,
                    "message": v.message,
                    "would_close_it": v.would_close_it,
                }
                for v in sorted(verdicts, key=lambda v: v.question_id)
            ],
        }
        print(json.dumps(out, indent=2, ensure_ascii=False))
    else:
        print(f"Capture {cap.capture_id}: VALID")
        print(f"Unknowns register ({len(cap.raw.get('unknowns', []))} entries):")
        for u in sorted(cap.raw.get("unknowns", []), key=lambda u: u.get("ref", "")):
            print(f"  [{u.get('kind')}] {u.get('subject')} — {u.get('why')}")
            if u.get("would_close_it"):
                print(f"      would close it: {u.get('would_close_it')}")
        print()
        print("Observability verdict table (no metrics computed):")
        for v in sorted(verdicts, key=lambda v: v.question_id):
            print(f"  {v.question_id}: {v.verdict}  [{v.reason_id}]")
            print(f"      {v.message}")
    sys.exit(EXIT_OK)


if __name__ == "__main__":
    main()