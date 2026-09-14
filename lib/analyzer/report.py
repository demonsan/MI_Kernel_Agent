"""
report.py — JSON and text rendering (analyzer v0.1).

render_json: canonical, sorted keys, indent=2. Two runs over the same inputs
produce byte-identical JSON.
render_text: human summary; NO new facts — everything rendered comes from the
AnalysisResult. An insufficient-evidence output has five parts: the question
restated, what is observable, what is not observable and of which kind, what
would close the gap, and the explicit refusal sentence.

render_text runs a banned-phrase check over its own output and raises
RuntimeError (exit 2) if it emits one: "appears to be", "seems to", "likely"
without a stated prior and alternative, "no observable exists", "we can
conclude that ... although".
"""

from __future__ import annotations

import json
from typing import Any

from .model import AnalysisResult, BANNED_PHRASES, MetricResult, VerdictRecord


def _metric_to_dict(m: MetricResult) -> dict:
    return {
        "metric_id": m.metric_id,
        "status": m.status,
        "value": m.value,
        "unit": m.unit,
        "denominator_scope": m.denominator_scope,
        "distribution": m.distribution,
        "labels": sorted(m.labels),
        "strength": m.strength,
        "is_measurement": m.is_measurement,
        "mandatory_sentence": m.mandatory_sentence,
        "reason_id": m.reason_id,
        "unmet_preconditions": list(m.unmet_preconditions),
        "triggered_guardrails": list(m.triggered_guardrails),
        "evidence": list(m.evidence),
        "wiki_ref": m.wiki_ref,
        "provenance": m.provenance,
        "bound_direction": m.bound_direction,
        "formula": m.formula,
        "input_observations": list(m.input_observations),
    }


def _verdict_to_dict(v: VerdictRecord) -> dict:
    return {
        "question_id": v.question_id,
        "verdict": v.verdict,
        "scope": v.scope,
        "claim_category": v.claim_category,
        "reason_id": v.reason_id,
        "message": v.message,
        "supported_subclaims": list(v.supported_subclaims),
        "unsupported_subclaims": [dict(u) for u in v.unsupported_subclaims],
        "missing": [dict(m) for m in v.missing],
        "failed_preconditions": list(v.failed_preconditions),
        "triggered_guardrails": list(v.triggered_guardrails),
        "evidence": list(v.evidence),
        "would_close_it": v.would_close_it,
        "labels": sorted(v.labels),
        "wiki_ref": v.wiki_ref,
        "strength": v.strength,
    }


def build_output(result: AnalysisResult) -> dict:
    """The top-level output shape (ENGINE_INTERFACE.md section 6)."""
    cap = result.capture
    pack = result.pack

    refusals = []
    for r in result.refusals:
        refusals.append({
            "stage": r.stage,
            "reason_id": r.reason_id,
            "guardrail_id": r.guardrail_id,
            "message": r.message,
            "evidence": list(r.evidence),
            "would_close_it": r.would_close_it,
        })
    refusals.sort(key=lambda r: (r["stage"], r["reason_id"], r["guardrail_id"] or ""))

    from .capture_io import capture_summary
    summary = capture_summary(cap)

    unknowns = sorted(cap.raw.get("unknowns", []), key=lambda u: u.get("ref", ""))

    return {
        "schema_version": 1,
        "analyzer_version": "0.1",
        "capture_id": cap.capture_id,
        "rule_pack": {
            "id": pack.rule_pack_id,
            "version": pack.rule_pack_version,
            "classification": pack.classification,
        },
        "target": cap.raw.get("target", {}),
        "capture_summary": summary,
        "unknowns": unknowns,
        "verdicts": [_verdict_to_dict(v) for v in
                     sorted(result.verdicts, key=lambda v: v.question_id)],
        "metrics": [_metric_to_dict(m) for m in
                    sorted(result.metrics, key=lambda m: m.metric_id)],
        "conversions": [
            {
                "conversion_id": c.conversion_id,
                "status": c.status,
                "value": c.value,
                "unit": c.unit,
                "labels": sorted(c.labels),
                "reason_id": c.reason_id,
                "unmet_preconditions": list(c.unmet_preconditions),
                "message": c.message,
                "would_close_it": c.would_close_it,
                "inputs": list(c.inputs),
            }
            for c in sorted(result.conversions, key=lambda c: (c.conversion_id, str(c.inputs)))
        ],
        "refusals": refusals,
        "optimization_targets": [
            {
                "target_id": t.target_id,
                "regime": t.regime,
                "regime_basis": t.regime_basis,
                "objective": t.objective,
                "primary_metric_id": t.primary_metric_id,
                "scope": t.scope,
                "denominator_scope": t.denominator_scope,
                "distribution_required": t.distribution_required,
                "mandatory_labels": sorted(t.mandatory_labels),
                "anti_patterns": sorted(t.anti_patterns),
                "same_work_invariants": sorted(t.same_work_invariants),
                "status": t.status,
                "reason_id": t.reason_id,
                "wiki_ref": t.wiki_ref,
            }
            for t in sorted(result.targets, key=lambda t: t.target_id)
        ],
        "labels_applied": sorted(set(result.labels_applied)),
        "refused_configs": result.refused_configs,
        "executable": result.executable,
    }


def render_json(result: AnalysisResult) -> str:
    """Canonical JSON: sorted keys, indent=2. Byte-identical across runs."""
    out = build_output(result)
    return json.dumps(out, indent=2, sort_keys=True, ensure_ascii=False,
                      default=_json_default) + "\n"


def _json_default(o: Any):
    if hasattr(o, "to_dict"):
        return o.to_dict()
    raise TypeError(f"not JSON serializable: {type(o).__name__}")


def render_text(result: AnalysisResult, highlighted: list | None = None,
                explain: bool = False) -> str:
    """Human summary; no new facts. Raises RuntimeError if a banned phrase
    appears in its own output. With ``explain``, every refused question is
    rendered as the five-part insufficient-evidence record: the question
    restated, what is observable, what is not observable and of which kind,
    what would close the gap, and the explicit refusal sentence."""
    from .capture_io import capture_summary
    cap = result.capture
    pack = result.pack
    lines: list[str] = []
    hl = set(highlighted or result.highlighted_questions or [])

    lines.append(f"Analyzer v0.1 — capture {cap.capture_id}")
    lines.append(f"Rule pack: {pack.rule_pack_id} {pack.rule_pack_version} "
                 f"({pack.classification})")
    summary = capture_summary(cap)
    lines.append(
        f"Capture: {summary['observation_count']} observations, "
        f"{summary['run_count']} runs, {summary['group_count']} groups, "
        f"{summary['dispatch_count']} dispatches; "
        f"config_archived={str(summary['config_archived']).lower()}"
    )
    if result.asserted_regime:
        lines.append(f"ASSUMPTION (caller-asserted regime): {result.asserted_regime}")
    lines.append("")

    # verdict table
    lines.append("Question verdicts")
    lines.append("-" * 72)
    for v in sorted(result.verdicts, key=lambda v: v.question_id):
        marker = " *" if v.question_id in hl else ""
        lines.append(f"{v.question_id}{marker}: {v.verdict}  [{v.reason_id}]")
        if v.verdict not in ("answerable",):
            lines.append(f"    {v.message}")
            if v.would_close_it:
                lines.append(f"    would close it: {v.would_close_it}")
        if explain:
            q = pack.questions.get(v.question_id) or {}
            if v.verdict not in ("answerable",):
                lines.append(f"    Question: {q.get('question_text', v.question_id)}")
                observable = [e for e in v.evidence if e.startswith("observation:")]
                lines.append(f"    Observable in this capture: "
                             f"{len(observable)} observation(s) located "
                             f"({', '.join(observable[:5])}"
                             + ("..." if len(observable) > 5 else "") + ")")
                not_obs = []
                for m in v.missing:
                    not_obs.append(f"{m.get('signal_id')} ({m.get('kind')})")
                if v.failed_preconditions:
                    not_obs.append("preconditions unmet: "
                                   + ", ".join(v.failed_preconditions))
                if v.triggered_guardrails:
                    not_obs.append("guardrails triggered: "
                                   + ", ".join(v.triggered_guardrails))
                lines.append("    Not observable / not licensed: "
                             + ("; ".join(not_obs) if not_obs else "see reason above"))
                if v.would_close_it:
                    lines.append(f"    Would close the gap: {v.would_close_it}")
                lines.append("    No conclusion is drawn on this question from "
                             "this capture. That is a statement about the "
                             "capture, not about the hardware.")
    lines.append("")

    # metrics
    ok_metrics = [m for m in result.metrics if m.status == "ok"]
    refused_metrics = [m for m in result.metrics if m.status == "refused"]
    skipped_metrics = [m for m in result.metrics if m.status == "skipped"]
    lines.append(f"Metrics: {len(ok_metrics)} ok, {len(refused_metrics)} refused, "
                 f"{len(skipped_metrics)} skipped")
    lines.append("-" * 72)
    for m in sorted(result.metrics, key=lambda m: m.metric_id):
        if m.status == "ok":
            val = _fmt_value(m.value, m.unit)
            dist = ""
            if m.distribution:
                d = m.distribution
                dist = (f" | distribution n={d.get('n')} min={d.get('min')} "
                        f"max={d.get('max')} median={_fmt_value(d.get('median'), None)}")
            lines.append(f"{m.metric_id}: {val}{dist}")
            if m.labels:
                lines.append(f"    labels: {', '.join(sorted(m.labels))}")
            if m.bound_direction == "lower-bound":
                lines.append("    This figure is a lower bound: the counting window "
                             "includes activity outside the dispatch.")
            if m.mandatory_sentence:
                lines.append(f"    {m.mandatory_sentence}")
        elif m.status == "refused":
            lines.append(f"{m.metric_id}: REFUSED [{m.reason_id}]")
            if m.message:
                lines.append(f"    {m.message}")
            if m.would_close_it:
                lines.append(f"    would close it: {m.would_close_it}")
    lines.append("")

    # refusals summary
    if result.refusals:
        lines.append(f"Refusals: {len(result.refusals)}")
        lines.append("-" * 72)
        seen = set()
        for r in sorted(result.refusals, key=lambda r: (r.stage, r.reason_id,
                                                        r.guardrail_id or "")):
            key = (r.stage, r.reason_id, r.guardrail_id)
            if key in seen:
                continue
            seen.add(key)
            lines.append(f"[{r.stage}] {r.reason_id}"
                         + (f" (guardrail {r.guardrail_id})" if r.guardrail_id else ""))
            lines.append(f"    {r.message}")
            if r.would_close_it:
                lines.append(f"    would close it: {r.would_close_it}")
        lines.append("")

    # targets
    if result.targets:
        lines.append("Optimization targets")
        lines.append("-" * 72)
        for t in sorted(result.targets, key=lambda t: t.target_id):
            lines.append(f"{t.target_id}: regime={t.regime} basis={t.regime_basis} "
                         f"status={t.status}"
                         + (f" reason={t.reason_id}" if t.reason_id else ""))
            if t.regime_basis == "caller-asserted":
                lines.append("    ASSUMPTION: the regime was asserted by the caller, "
                             "not established by evidence.")
            if t.status == "conditional":
                lines.append("    Conditional: the regime is undetermined; the "
                             "experiment that would select it has not been run.")
        lines.append("")

    if result.refused_configs:
        lines.append("Executable configuration: REFUSED (no configuration emitted)")
        lines.append("")

    text = "\n".join(lines)
    _banned_phrase_check(text)
    return text


def _fmt_value(value, unit) -> str:
    if value is None:
        return "no value"
    if isinstance(value, dict):
        parts = [f"{k}={v}" for k, v in sorted(value.items())]
        return "{" + ", ".join(parts) + "}"
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, int):
        return f"{value} {unit}" if unit else str(value)
    return f"{value:.6g} {unit}" if unit else f"{value:.6g}"


def _banned_phrase_check(text: str) -> None:
    """report.py must fail (exit 2) if it emits a banned phrase."""
    for phrase in BANNED_PHRASES:
        if phrase in text:
            raise RuntimeError(
                f"INTERNAL ERROR: report.py emitted a banned phrase {phrase!r}; "
                f"refusing to render hedged output"
            )
    # "likely" without a stated prior and alternative
    lowered = text.lower()
    if "likely" in lowered:
        raise RuntimeError(
            "INTERNAL ERROR: report.py emitted 'likely' without a stated prior "
            "and alternative; refusing to render hedged output"
        )