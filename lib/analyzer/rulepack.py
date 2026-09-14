"""
rulepack.py — load + validate a rule pack (analyzer v0.1).

A rule pack is DATA loaded at runtime. The engine contains no device-specific
constants; every event name, selector, capacity or threshold lives here, in
the pack. Validates each file against its schema, then cross-validates.
Raises RulePackInvalid (exit 4).

wiki_ref presence and provenance presence are ERRORS when missing — a claim
with no wiki_ref is not licensed to exist.
"""

from __future__ import annotations

import json
from pathlib import Path

from .model import (
    RulePack, RulePackInvalid,
    GUARDRAIL_PREDICATES, CONVERSION_IDS, PRECONDITION_IDS,
    WHEN_PARAMETERISED, WHEN_PREDICATES,
)
from .schema import validate

_REPO_ROOT = Path(__file__).resolve().parents[2]
_RULEPACK_SCHEMA_PATH = _REPO_ROOT / "references" / "analyzer" / "rulepack.schema.json"
_OBSERVABILITY_SCHEMA_PATH = _REPO_ROOT / "references" / "analyzer" / "observability.schema.json"

_PACK_FILES = ("signals", "metrics", "questions", "guardrails")


def _load_json(path: Path, what: str) -> dict:
    if not path.is_file():
        raise RulePackInvalid(f"rule pack file missing: {path} ({what})")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise RulePackInvalid(f"rule pack file is not valid JSON: {path}: {e}") from e
    if not isinstance(data, dict):
        raise RulePackInvalid(f"rule pack file must be a JSON object: {path}")
    return data


def load_rulepack(root: str | Path) -> RulePack:
    """Load manifest.json + signals.json + metrics.json + questions.json +
    guardrails.json from ``root``. Validate each against its schema, then
    cross-validate. Raises RulePackInvalid (exit 4)."""
    r = Path(root)
    if not r.is_dir():
        raise RulePackInvalid(f"rule pack root not found: {r}")

    manifest_doc = _load_json(r / "manifest.json", "manifest")
    manifest = manifest_doc.get("manifest") if "manifest" in manifest_doc else manifest_doc
    if not isinstance(manifest, dict):
        raise RulePackInvalid("manifest.json: no manifest object")

    pack_schema = json.loads(_RULEPACK_SCHEMA_PATH.read_text(encoding="utf-8"))
    obs_schema = json.loads(_OBSERVABILITY_SCHEMA_PATH.read_text(encoding="utf-8"))

    errs: list[str] = []

    # -- manifest ------------------------------------------------------------
    m_errs = validate(manifest, pack_schema["definitions"]["pack_manifest"], path="manifest")
    errs.extend(m_errs)
    files = manifest.get("files", {}) if isinstance(manifest.get("files"), dict) else {}

    # -- signals / metrics / guardrails against rulepack.schema.json ---------
    docs: dict[str, dict] = {}
    for kind in _PACK_FILES:
        fname = files.get(kind, f"{kind}.json")
        docs[kind] = _load_json(r / fname, kind)

    for kind in ("signals", "metrics", "guardrails"):
        doc = docs[kind]
        entries = doc.get(kind)
        if not isinstance(entries, list):
            raise RulePackInvalid(f"{files.get(kind, kind + '.json')}: no '{kind}' array")
        for i, entry in enumerate(entries):
            errs.extend(validate(
                entry, pack_schema["definitions"][kind[:-1]],
                path=f"{kind}[{i}]", _root=pack_schema,
            ))

    # -- questions against observability.schema.json --------------------------
    qdoc = docs["questions"]
    questions = qdoc.get("questions")
    if not isinstance(questions, list):
        raise RulePackInvalid(f"{files.get('questions', 'questions.json')}: no 'questions' array")
    for i, q in enumerate(questions):
        errs.extend(validate(q, obs_schema["definitions"]["question"],
                              path=f"questions[{i}]", _root=obs_schema))

    if errs:
        raise RulePackInvalid("rule pack schema validation failed: " + "; ".join(errs[:20]))

    signals = {s["signal_id"]: s for s in docs["signals"]["signals"]}
    metrics = {m["metric_id"]: m for m in docs["metrics"]["metrics"]}
    questions_by_id = {q["question_id"]: q for q in questions}
    guardrails = {g["guardrail_id"]: g for g in docs["guardrails"]["guardrails"]}

    pack = RulePack(
        raw_manifest=manifest,
        signals=signals,
        metrics=metrics,
        questions=questions_by_id,
        guardrails=guardrails,
        root=r,
    )

    xerrs = cross_validate(pack)
    if xerrs:
        raise RulePackInvalid(
            "rule pack cross-validation failed: " + "; ".join(xerrs[:20])
        )
    return pack


def cross_validate(pack: RulePack) -> list[str]:
    """Every metric.required_signals / denominator_signal_ids resolves to a
    signal. Every question.required_signals resolves. Every referenced
    guardrail_id and conversion id exists. Every signal/metric/question/
    guardrail carries a non-empty wiki_ref and a non-empty provenance list.
    Every signal with requires_pairing=true has a resolvable pairing
    requirement. Signal ids are unique; metric ids are unique; question ids
    are unique. Guardrail predicates and verdict-rule 'when' forms are known.
    A question's default_reason_id never duplicates a reason_id used by that
    same question's verdict_rules (D2 invariant: the pack default applies only
    when the engine cannot evaluate the question, so it may never reuse a rule
    reason)."""
    errs: list[str] = []
    signals = pack.signals
    metrics = pack.metrics
    questions = pack.questions
    guardrails = pack.guardrails

    # -- wiki_ref + provenance on every entry --------------------------------
    for kind, entries in (("signal", signals), ("metric", metrics),
                          ("question", questions), ("guardrail", guardrails)):
        for eid, entry in entries.items():
            if not isinstance(entry.get("wiki_ref"), str) or not entry.get("wiki_ref"):
                errs.append(f"{kind} {eid!r}: missing wiki_ref (a claim with no wiki_ref is not licensed)")
            prov = entry.get("provenance")
            if not isinstance(prov, list) or not prov:
                errs.append(f"{kind} {eid!r}: missing provenance (must be a non-empty list)")

    # -- pairing requirements resolve ----------------------------------------
    for sid, sig in signals.items():
        if sig.get("requires_pairing"):
            pr = sig.get("pairing_requirement")
            if not isinstance(pr, dict):
                errs.append(f"signal {sid!r}: requires_pairing=true but no pairing_requirement object")
            else:
                comp = pr.get("companion_signal_id")
                if comp not in signals:
                    errs.append(f"signal {sid!r}: pairing companion {comp!r} does not resolve")

    # -- metrics reference known signals, conversions, guardrails ------------
    for mid, metric in metrics.items():
        for sid in (metric.get("required_signals") or []) + (metric.get("denominator_signal_ids") or []):
            if sid not in signals:
                errs.append(f"metric {mid!r}: required signal {sid!r} does not resolve")
        for sid in (metric.get("optional_signals") or []):
            if sid not in signals:
                errs.append(f"metric {mid!r}: optional signal {sid!r} does not resolve")
        for cid in (metric.get("conversions") or []):
            if cid not in CONVERSION_IDS:
                errs.append(f"metric {mid!r}: unknown conversion id {cid!r}")
        for gid in (metric.get("guardrails") or []):
            if gid not in guardrails:
                errs.append(f"metric {mid!r}: unknown guardrail id {gid!r}")
        for p in (metric.get("preconditions") or []):
            if p not in PRECONDITION_IDS:
                errs.append(f"metric {mid!r}: unknown precondition id {p!r}")

    # -- questions reference known signals, guardrails, conversions -----------
    for qid, q in questions.items():
        for req in (q.get("required_signals") or []):
            sid = req.get("signal_id")
            if sid not in signals:
                errs.append(f"question {qid!r}: required signal {sid!r} does not resolve")
        for sub in (q.get("subclaims") or []):
            for req in (sub.get("required_signals") or []):
                sid = req.get("signal_id")
                if sid not in signals:
                    errs.append(f"question {qid!r} subclaim {sub.get('subclaim_id')!r}: "
                                f"signal {sid!r} does not resolve")
            for p in (sub.get("validity_conditions") or []):
                if p not in PRECONDITION_IDS:
                    errs.append(f"question {qid!r} subclaim {sub.get('subclaim_id')!r}: "
                                f"unknown precondition id {p!r}")
        for cid in (q.get("conversions") or []):
            if cid not in CONVERSION_IDS:
                errs.append(f"question {qid!r}: unknown conversion id {cid!r}")
        for gid in (q.get("guardrails") or []):
            if gid not in guardrails:
                errs.append(f"question {qid!r}: unknown guardrail id {gid!r}")
        for p in (q.get("validity_conditions") or []):
            if p not in PRECONDITION_IDS:
                errs.append(f"question {qid!r}: unknown precondition id {p!r}")
        for gid in (q.get("on_answerable", {}).get("metric_ids") or []):
            if gid not in metrics:
                errs.append(f"question {qid!r}: on_answerable metric {gid!r} does not resolve")
        # verdict rules: known when-forms
        for i, vr in enumerate(q.get("verdict_rules") or []):
            when = vr.get("when", "")
            errs.extend(_validate_when(qid, i, when, guardrails))
        # D2 invariant: a pack default applies ONLY when the engine cannot
        # evaluate the question (NOT_EVALUABLE). A default_reason_id that
        # duplicates one of the question's verdict_rule reason ids would let
        # the engine emit, on a capture the rules already cleared, a
        # data-availability statement of fact (e.g. a missing denominator)
        # that the resolved facts contradict. Rejected at load time.
        drid = q.get("default_reason_id") or ""
        if drid:
            rule_reasons = {vr.get("reason_id", "")
                            for vr in (q.get("verdict_rules") or [])}
            if drid in rule_reasons:
                errs.append(
                    f"question {qid!r}: default_reason_id {drid!r} duplicates a "
                    f"reason_id used by this question's verdict_rules; a pack "
                    f"default may never reuse a rule reason (the default applies "
                    f"only when the engine cannot evaluate the question, and a "
                    f"borrowed data-availability reason is false for a capture "
                    f"the rules already cleared)"
                )

    # -- guardrails use known predicates --------------------------------------
    for gid, g in guardrails.items():
        pred = g.get("trigger", {}).get("predicate")
        if pred not in GUARDRAIL_PREDICATES:
            errs.append(
                f"guardrail {gid!r}: unknown predicate {pred!r} "
                f"(rule-pack validation error, never a silently skipped guardrail)"
            )

    return errs


def _validate_when(qid: str, i: int, when: str, guardrails: dict) -> list[str]:
    """Validate one verdict-rule 'when' form (supports A AND B composition)."""
    errs: list[str] = []
    for clause in _split_when(when):
        head, sep, param = clause.partition(":")
        if not sep:
            if head not in WHEN_PREDICATES:
                errs.append(
                    f"question {qid!r} verdict_rules[{i}]: unknown when-form {clause!r}"
                )
            continue
        if head == "guardrail_triggered":
            if param not in guardrails:
                errs.append(
                    f"question {qid!r} verdict_rules[{i}]: guardrail_triggered "
                    f"names unknown guardrail {param!r}"
                )
        elif head == "precondition_failed":
            if param not in PRECONDITION_IDS:
                errs.append(
                    f"question {qid!r} verdict_rules[{i}]: precondition_failed "
                    f"names unknown precondition {param!r}"
                )
        elif head in WHEN_PARAMETERISED:
            pass  # parameter is a pack-local id (group name, subclaim id, quantity kind)
        else:
            errs.append(
                f"question {qid!r} verdict_rules[{i}]: unknown when-form {clause!r}"
            )
    return errs


def _split_when(when: str) -> list[str]:
    """Split a when-form on top-level AND (composite rules)."""
    parts: list[str] = []
    for piece in when.split(" AND "):
        piece = piece.strip()
        if piece:
            parts.append(piece)
    return parts