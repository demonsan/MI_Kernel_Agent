"""
metrics.py — metric computation (analyzer v0.1).

Computes ONLY metrics licensed by verdicts whose value is 'answerable' or
'partially-answerable'. For every other metric emits
MetricResult(status='skipped', reason_id=<the blocking question's reason_id>).

Hard rule: if distribution_required is true and the distribution is None, the
result is refused with reason_id="distribution_missing". A mean alone is never
emitted for such a metric.

Every emitted number carries provenance: source, locator, formula, unit,
aggregation scope, and the run/group/pass it came from.
"""

from __future__ import annotations

import ast
import statistics
from typing import Any, Optional

from . import scope as scope_mod
from .convert import ConversionContext, convert, evaluate_preconditions, _reason_for_failed
from .guardrails import GuardrailContext, evaluate as guardrails_evaluate
from .model import Capture, RulePack, MetricResult, VerdictRecord


def _obs_value(obs: dict) -> Any:
    v = obs.get("value")
    if isinstance(v, dict) and v.get("status") == "observed":
        return v.get("value")
    return None


def _kernel_of(cap: Capture, obs: dict) -> Optional[str]:
    disp = cap.dispatch(obs.get("dispatch_id")) if obs.get("dispatch_id") else None
    if disp is None:
        return None
    ks = disp.get("kernel_symbol")
    if isinstance(ks, dict) and ks.get("status") == "observed":
        return ks.get("value")
    return None


def _locate_metric_inputs(cap: Capture, pack: RulePack, metric: dict) -> dict:
    req_ids = list(metric.get("required_signals") or [])
    opt_ids = [s for s in (metric.get("optional_signals") or [])
               if cap.observations_for(s)]
    _kernel, _run, located = scope_mod.select_scope(cap, req_ids + opt_ids)
    if not located:
        return {sid: [] for sid in sorted(set(req_ids + opt_ids))}
    for sid in set(req_ids + opt_ids):
        located.setdefault(sid, [])
    return located


def _distribution(values: list) -> Optional[dict]:
    """The mandatory distribution block. None when no values exist."""
    nums = [v for v in values if isinstance(v, (int, float)) and not isinstance(v, bool)]
    if not nums:
        return None
    n = len(nums)
    s = sorted(nums)
    median = statistics.median(nums)
    def _pct(p):
        if n == 1:
            return s[0]
        k = (n - 1) * p
        f = int(k)
        c = min(f + 1, n - 1)
        return s[f] + (s[c] - s[f]) * (k - f)
    mean = sum(nums) / n
    cv = (statistics.pstdev(nums) / mean) if mean else 0.0
    return {
        "n": n,
        "min": s[0],
        "max": s[-1],
        "median": median,
        "p10": _pct(0.10),
        "p90": _pct(0.90),
        "cv": cv,
    }


def _provenance_for(cap: Capture, metric: dict, inputs: list) -> list:
    """Provenance entries: the rule-pack record plus one per input observation
    (source, locator, formula, unit, aggregation scope, run/group/pass)."""
    prov: list = []
    for obs in inputs:
        src = cap.source(obs.get("source_id")) if obs.get("source_id") else None
        artifacts = (src or {}).get("artifacts") or []
        prov.append({
            "kind": "observation",
            "observation_id": obs.get("observation_id"),
            "signal_id": obs.get("signal_id"),
            "source_id": obs.get("source_id"),
            "artifact": artifacts[0].get("relative_path") if artifacts else None,
            "run_id": obs.get("run_id"),
            "group_id": obs.get("group_id"),
            "dispatch_id": obs.get("dispatch_id"),
            "aggregation_scope": obs.get("aggregation_scope"),
            "unit": obs.get("raw_unit"),
        })
    prov.append({
        "kind": "metric-definition",
        "metric_id": metric.get("metric_id"),
        "formula": metric.get("formula"),
        "unit": metric.get("output_unit"),
        "denominator_scope": metric.get("denominator_scope"),
        "wiki_ref": metric.get("wiki_ref"),
        "rule_pack_provenance": metric.get("provenance"),
    })
    return prov


def compute(cap: Capture, pack: RulePack, verdicts: list) -> list:
    """Compute only metrics referenced by verdicts whose value is 'answerable'
    or 'partially-answerable'."""
    verdict_by_q = {v.question_id: v for v in verdicts}
    licensed: dict[str, str] = {}
    blocked_by: dict[str, list] = {}
    for qid, q in pack.questions.items():
        for mid in (q.get("on_answerable") or {}).get("metric_ids") or []:
            v = verdict_by_q.get(qid)
            if v is not None and v.verdict in ("answerable", "partially-answerable"):
                licensed.setdefault(mid, qid)
            else:
                blocked_by.setdefault(mid, []).append(qid)

    results: list[MetricResult] = []
    for mid in sorted(pack.metrics):
        metric = pack.metrics[mid]
        if mid in licensed:
            results.append(_compute_one(cap, pack, metric, licensed[mid],
                                        verdict_by_q[licensed[mid]]))
        else:
            reason = "metric_not_licensed"
            if mid in blocked_by:
                bq = sorted(blocked_by[mid])[0]
                v = verdict_by_q.get(bq)
                if v is not None:
                    reason = v.reason_id or "metric_not_licensed"
            results.append(MetricResult(
                metric_id=mid, status="skipped", reason_id=reason,
                denominator_scope=metric.get("denominator_scope", "none"),
                wiki_ref=metric.get("wiki_ref", ""),
                labels=list(metric.get("mandatory_labels") or []),
                strength="UNSUPPORTED",
                is_measurement=metric.get("is_measurement", True),
                mandatory_sentence=metric.get("mandatory_sentence"),
                formula=metric.get("formula", ""),
            ))
    return results


def _compute_one(cap: Capture, pack: RulePack, metric: dict,
                 question_id: str, verdict: VerdictRecord) -> MetricResult:
    mid = metric.get("metric_id")
    req_ids = list(metric.get("required_signals") or [])
    located = _locate_metric_inputs(cap, pack, metric)
    inputs: list[dict] = []
    for sid in sorted(located):
        inputs.extend(located[sid])
    inputs.sort(key=lambda o: str(o.get("observation_id")))

    missing = [s for s in req_ids if not located.get(s)]
    if missing:
        return _refused_metric(metric, "required_signal_absent",
                                f"Required signal(s) absent: {', '.join(missing)}.",
                                [], [], inputs, cap)

    # labels inherited from the question's verdict: a labelled cross-pass
    # computation licensed by the verdict carries its labels into the metric
    labels = list(metric.get("mandatory_labels") or [])
    for lb in (verdict.labels if verdict is not None else []):
        if lb not in labels:
            labels.append(lb)

    # ---- preconditions before arithmetic; no value computed then discarded --
    # resolve the metric's window: from its denominator scope when that names a
    # window kind, else from the first input's window_ref
    window = None
    den_scope = metric.get("denominator_scope")
    if den_scope in ("kernel-window", "mainloop-steady", "per-iteration",
                     "per-wave", "per-block-busy", "collection-window",
                     "telemetry-window"):
        window = scope_mod.resolve_window(cap, den_scope)
    if window is None and inputs:
        wref = inputs[0].get("window_ref")
        if wref:
            window = cap.window(wref)

    ctx = ConversionContext(
        cap=cap, pack=pack, conversion_id="",
        inputs=inputs, scope=den_scope if den_scope != "none" else None,
        window=window,
        metric=metric, question=pack.questions.get(question_id),
        labels=labels,
        family_signal_ids=[s for s in req_ids
                           if (pack.signals.get(s) or {}).get("family_members")],
    )
    failed = evaluate_preconditions(ctx, metric.get("preconditions") or [])
    # a licensed cross-pass label satisfies P.SAMEPASS for same-run inputs
    # (UNIT_CONVERSION_RULES C5: "P.SAMEPASS (or an explicit cross-pass label)")
    if "P.SAMEPASS" in failed and "cross-pass" in labels:
        runs = {o.get("run_id") for o in inputs}
        if len(runs) == 1 and None not in runs:
            failed = [f for f in failed if f != "P.SAMEPASS"]
    if failed:
        return _refused_metric(metric, _reason_for_failed(failed),
                                f"Preconditions unmet: {', '.join(failed)}.",
                                failed, [], inputs, cap)

    # ---- resolve denominator ----------------------------------------------
    denominator = None
    if metric.get("denominator_signal_ids"):
        num = inputs[0] if inputs else None
        if num is not None:
            denominator, reason = scope_mod.resolve_denominator(cap, pack, metric, num)
            if denominator is None and reason:
                return _refused_metric(metric, reason,
                                        "No legal denominator for the requested scope.",
                                        [], [], inputs, cap)
            if denominator is not None and denominator not in inputs:
                inputs.append(denominator)
                inputs.sort(key=lambda o: str(o.get("observation_id")))

    # ---- distribution (before guardrails: distribution_missing must see it) -
    distribution = None
    if metric.get("distribution_required"):
        primary_values = [_obs_value(o) for o in located.get(req_ids[0], [])] if req_ids else []
        distribution = _distribution(primary_values)
        if distribution is None:
            return _refused_metric(metric, "distribution_missing",
                                    "A distribution is required and no repeat values exist "
                                    "to form one; a mean alone is never emitted.",
                                    [], [], inputs, cap)

    # ---- guardrails at metric stage -----------------------------------------
    gctx = GuardrailContext(
        cap=cap, pack=pack, stage="metric",
        inputs=inputs, conversion_ids=metric.get("conversions") or [],
        metric=metric, question=pack.questions.get(question_id),
        labels=labels,
        family_signal_ids=ctx.family_signal_ids,
        denominator=denominator,
        window=ctx.window,
        scope=metric.get("denominator_scope")
        if metric.get("denominator_scope") != "none" else None,
        distribution=distribution,
    )
    hits = guardrails_evaluate(pack, gctx,
                               explicit_ids=set(metric.get("guardrails") or []))
    triggered: list[str] = []
    for hit in hits:
        triggered.append(hit.guardrail_id)
        if hit.action == "refuse":
            return _refused_metric(metric, hit.guardrail_id, hit.message,
                                   failed, triggered, inputs, cap,
                                   would_close_it=hit.would_close_it)
        if hit.action in ("refuse-unless-labelled", "force-label") and hit.required_label:
            if hit.required_label not in labels:
                labels.append(hit.required_label)
        if hit.action == "downgrade-strength":
            labels.append("strength-capped")

    # ---- compute by kind ----------------------------------------------------
    conversions = metric.get("conversions") or []
    value = None
    unit = metric.get("output_unit")
    bound_direction = None

    if conversions:
        value, unit, reason, msg, conv_labels = _compute_via_conversions(
            cap, pack, metric, ctx, inputs, denominator, labels)
        if value is None and reason:
            return _refused_metric(metric, reason, msg, [], triggered, inputs, cap)
        for lb in conv_labels:
            if lb not in labels:
                labels.append(lb)
        if "diluted-lower-bound" in labels:
            bound_direction = "lower-bound"
    elif metric.get("denominator_signal_ids"):
        # per-record formula over the required signals (e.g. (latency-stall)/hitcount)
        value, unit, reason, msg = _compute_per_record(metric, located, req_ids)
        if value is None and reason:
            return _refused_metric(metric, reason, msg, [], triggered, inputs, cap)
    elif len(req_ids) == 1:
        # raw value metric: the recorded observation in its native unit
        obs_list = located.get(req_ids[0]) or []
        vals = [_obs_value(o) for o in obs_list]
        value = _representative(vals)
        unit = (obs_list[0].get("raw_unit") if obs_list else unit)
    else:
        # census / structural metrics over telemetry or trace fields
        value, unit, reason, msg = _compute_structural(metric, located, req_ids)
        if value is None and reason:
            return _refused_metric(metric, reason, msg, [], triggered, inputs, cap)

    if "diluted-lower-bound" in labels:
        bound_direction = "lower-bound"

    # ---- distribution of the computed quantity across dispatch repeats ------
    if (metric.get("distribution_required") and distribution is not None
            and denominator is not None and value is not None):
        # per-repeat quotients when numerator and denominator align by dispatch
        # ordinal (the replay index within the kernel; dispatch ids embed the
        # group, so the ordinal is the alignment key across groups)
        def _ordinal(obs: dict) -> Optional[str]:
            did = obs.get("dispatch_id") or ""
            return did.rsplit(":", 1)[-1] if did else None

        num_sig = next((s for s in req_ids
                        if s not in (metric.get("denominator_signal_ids") or [])), None)
        if num_sig:
            num_by_disp = {_ordinal(o): _obs_value(o)
                           for o in located.get(num_sig, [])}
            den_by_disp = {_ordinal(o): _obs_value(o)
                           for o in located.get(denominator.get("signal_id"), [])}
            quotients = []
            for did, nv in sorted(num_by_disp.items()):
                dv = den_by_disp.get(did)
                if nv is not None and dv:
                    quotients.append(nv / dv)
            if len(quotients) >= 2:
                distribution = _distribution(quotients) or distribution

    # ---- strength: never above the licensed maximum -------------------------
    strength = metric.get("max_strength", "UNSUPPORTED")
    if "strength-capped" in labels:
        strength = "CONSISTENT-WITH-MODEL"

    return MetricResult(
        metric_id=mid, status="ok", value=value, unit=unit,
        denominator_scope=metric.get("denominator_scope", "none"),
        distribution=distribution,
        labels=sorted(set(labels)),
        strength=strength,
        is_measurement=metric.get("is_measurement", True),
        mandatory_sentence=metric.get("mandatory_sentence"),
        triggered_guardrails=sorted(set(triggered)),
        evidence=sorted({f"observation:{o.get('observation_id')}" for o in inputs}),
        wiki_ref=metric.get("wiki_ref", ""),
        provenance=_provenance_for(cap, metric, inputs),
        bound_direction=bound_direction,
        formula=metric.get("formula", ""),
        input_observations=[o.get("observation_id") for o in inputs],
    )


def _refused_metric(metric: dict, reason_id: str, message: str,
                    unmet: list, triggered: list, inputs: list, cap: Capture,
                    would_close_it: Optional[str] = None) -> MetricResult:
    return MetricResult(
        metric_id=metric.get("metric_id"), status="refused", value=None,
        unit=None, denominator_scope=metric.get("denominator_scope", "none"),
        distribution=None,
        labels=list(metric.get("mandatory_labels") or []),
        strength="UNSUPPORTED",
        is_measurement=metric.get("is_measurement", True),
        mandatory_sentence=metric.get("mandatory_sentence"),
        reason_id=reason_id, unmet_preconditions=unmet,
        triggered_guardrails=sorted(set(triggered)),
        evidence=sorted({f"observation:{o.get('observation_id')}" for o in inputs}),
        wiki_ref=metric.get("wiki_ref", ""),
        provenance=_provenance_for(cap, metric, inputs),
        formula=metric.get("formula", ""),
        input_observations=[o.get("observation_id") for o in inputs],
        message=message,
        would_close_it=would_close_it,
    )


def _representative(vals: list) -> Any:
    """A representative value for a raw metric: the exact value when all
    repeats agree, else the median (the contract's preferred statistic)."""
    nums = [v for v in vals if isinstance(v, (int, float)) and not isinstance(v, bool)]
    if not nums:
        return None
    if all(v == nums[0] for v in nums):
        return nums[0]
    return statistics.median(nums)


def _compute_via_conversions(cap: Capture, pack: RulePack, metric: dict,
                             ctx: ConversionContext, inputs: list,
                             denominator: Optional[dict], labels: list):
    """Run the metric's conversion chain; labels propagate and never weaken."""
    conversions = metric.get("conversions") or []
    all_labels: list[str] = []
    current_inputs = list(inputs)
    value = None
    unit = metric.get("output_unit")

    for cid in conversions:
        cctx = ConversionContext(
            cap=cap, pack=pack, conversion_id=cid,
            inputs=current_inputs,
            window=ctx.window,
            scope=metric.get("denominator_scope")
            if metric.get("denominator_scope") != "none" else ctx.scope,
            metric=metric, question=ctx.question,
            labels=sorted(set(labels + all_labels)),
            presentation=ctx.presentation,
            family_signal_ids=ctx.family_signal_ids,
            size_constants=ctx.size_constants,
        )
        result = convert(cid, cctx)
        if result.status == "refused":
            return None, None, result.reason_id, result.message, all_labels
        value = result.value
        unit = result.unit or unit
        for lb in result.labels:
            if lb not in all_labels:
                all_labels.append(lb)
    if value is None and conversions:
        return None, None, "not_computable_in_v01", \
            "The conversion chain produced no value.", all_labels
    return value, unit, None, "", all_labels


# -- per-record formula evaluation (identifier = signal id suffix) -----------

_ALLOWED_NODES = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Add, ast.Sub,
                 ast.Mult, ast.Div, ast.USub, ast.UAdd, ast.Constant, ast.Name,
                 ast.Load)


def _eval_formula(formula: str, env: dict) -> float:
    """Safely evaluate an arithmetic formula over named values (stdlib ast)."""
    tree = ast.parse(formula, mode="eval")
    for node in ast.walk(tree):
        if not isinstance(node, _ALLOWED_NODES):
            raise ValueError(f"disallowed syntax in formula: {type(node).__name__}")
        if isinstance(node, ast.Constant) and not isinstance(node.value, (int, float)):
            raise ValueError("only numeric constants allowed in formulas")
        if isinstance(node, ast.Name) and node.id not in env:
            raise ValueError(f"unknown identifier in formula: {node.id}")
    return float(_eval_node(tree.body, env))


def _eval_node(node: ast.AST, env: dict) -> float:
    if isinstance(node, ast.Constant):
        return float(node.value)
    if isinstance(node, ast.Name):
        return float(env[node.id])
    if isinstance(node, ast.UnaryOp):
        v = _eval_node(node.operand, env)
        if isinstance(node.op, ast.USub):
            return -v
        return v
    if isinstance(node, ast.BinOp):
        left = _eval_node(node.left, env)
        right = _eval_node(node.right, env)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if isinstance(node.op, ast.Div):
            return left / right
    raise ValueError(f"unsupported formula node: {type(node).__name__}")


def _compute_per_record(metric: dict, located: dict, req_ids: list):
    """Evaluate the metric formula per aligned record (per address / sample)
    across the required signals; the value is the median across records."""
    lists = [located.get(sid) or [] for sid in req_ids]
    lengths = {len(lst) for lst in lists}
    if not lists or 0 in lengths:
        return None, None, "required_signal_absent", "A required signal has no records."
    if len(lengths) != 1:
        return None, None, "records_not_aligned", \
            "The per-record observations of the required signals are not aligned."
    n = lengths.pop()
    if n == 0:
        return None, None, "required_signal_absent", "No records."
    # identifier = last path segment of the signal id
    env_names = {}
    for sid in req_ids:
        env_names[sid.rsplit(".", 1)[-1] if "." in sid else sid] = sid
    per_record: list[float] = []
    for i in range(n):
        env = {}
        ok = True
        for name, sid in env_names.items():
            obs_list = located.get(sid) or []
            v = _obs_value(obs_list[i])
            if v is None:
                ok = False
                break
            env[name] = v
        if not ok:
            continue
        try:
            per_record.append(_eval_formula(metric.get("formula", ""), env))
        except (ValueError, ZeroDivisionError):
            return None, None, "formula_not_evaluable", \
                "The formula could not be evaluated over the records."
    if not per_record:
        return None, None, "formula_not_evaluable", "No record produced a value."
    return statistics.median(per_record), metric.get("output_unit"), None, ""


def _compute_structural(metric: dict, located: dict, req_ids: list):
    """Census computation over per-sample telemetry fields: per sample, min
    over the limiter fields (result column excluded); classify each sample as
    sole, tied, or not-minimum; report all three counts."""
    limiter_lists = []
    result_list = []
    for sid in req_ids:
        obs_list = located.get(sid) or []
        if obs_list and any(o.get("field_family") == "limiter" for o in obs_list):
            limiter_lists.append((sid, obs_list))
        elif obs_list and any(o.get("result_field_excluded") is True for o in obs_list):
            result_list.append((sid, obs_list))
        else:
            limiter_lists.append((sid, obs_list))
    if not limiter_lists:
        return None, None, "required_signal_absent", "No telemetry fields located."
    lengths = {len(lst) for _, lst in limiter_lists}
    if len(lengths) != 1 or 0 in lengths:
        return None, None, "records_not_aligned", "Telemetry samples are not aligned."
    n = lengths.pop()
    sole = 0
    tied = 0
    for i in range(n):
        vals = []
        for sid, lst in limiter_lists:
            v = _obs_value(lst[i])
            if v is not None:
                vals.append((sid, float(v)))
        if not vals:
            continue
        m = min(v for _, v in vals)
        at_min = [sid for sid, v in vals if v == m]
        if len(at_min) == 1:
            sole += 1
        else:
            tied += 1
    return {
        "sole_samples": sole,
        "tied_samples": tied,
        "not_minimum_samples": n - sole - tied,
        "total_samples": n,
    }, metric.get("output_unit"), None, ""