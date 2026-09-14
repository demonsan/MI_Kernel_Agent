"""
scope.py — same_pass / windows / denominators / clock-domain resolution
(analyzer v0.1).

The same-pass predicate is exactly the one in CAPTURE_CONTRACT.md section 8:
same run_id AND same group_id AND both non-null. Anything else is cross-pass
(same run, different group) or cross-run (different run). A matching group
label is never a matching run.
"""

from __future__ import annotations

from typing import Any, Optional

from .model import Capture, RulePack


def same_pass(a: dict, b: dict) -> bool:
    """Exactly the CAPTURE_CONTRACT section 8 predicate."""
    return (
        a.get("run_id") is not None
        and b.get("run_id") is not None
        and a.get("group_id") is not None
        and b.get("group_id") is not None
        and a.get("run_id") == b.get("run_id")
        and a.get("group_id") == b.get("group_id")
    )


def relation(a: dict, b: dict) -> str:
    """"same-pass" | "cross-pass" | "cross-run"."""
    if a.get("run_id") is None or b.get("run_id") is None or a.get("run_id") != b.get("run_id"):
        return "cross-run"
    if same_pass(a, b):
        return "same-pass"
    return "cross-pass"


def resolve_window(cap: Capture, scope: str, dispatch_id: Optional[str] = None) -> Optional[dict]:
    """Find the window of kind matching the scope for a dispatch (or any)."""
    candidates: list[dict] = []
    for w in cap.raw.get("windows", []):
        if w.get("kind") != scope:
            continue
        if dispatch_id is not None:
            owner = _window_dispatch(cap, w)
            if owner is not None and owner.get("dispatch_id") != dispatch_id:
                continue
        candidates.append(w)
    if not candidates:
        return None
    # deterministic: first by window_id
    candidates.sort(key=lambda w: str(w.get("window_id")))
    return candidates[0]


def _window_dispatch(cap: Capture, window: dict) -> Optional[dict]:
    wid = window.get("window_id")
    for d in cap.raw.get("dispatches", []):
        if d.get("window_ref") == wid:
            return d
    return None


def mainloop_window_usable(window: Optional[dict]) -> bool:
    """TIME_ATTRIBUTION_MODEL.md section 2: a mainloop-steady window is a
    usable denominator only with derivation != unknown, contains_non_loop_work
    == 'false' and boundary_evidence present."""
    if window is None or window.get("kind") != "mainloop-steady":
        return False
    if window.get("derivation") == "unknown":
        return False
    if window.get("contains_non_loop_work") != "false":
        return False
    be = window.get("boundary_evidence")
    if not (isinstance(be, dict) and be.get("status") == "observed" and be.get("value")):
        return False
    return True


def resolve_denominator(cap: Capture, pack: RulePack, metric: dict,
                        numerator: dict) -> tuple[Optional[dict], Optional[str]]:
    """Resolve the legal denominator for a metric given a numerator
    observation. Returns (denominator_observation, refusal_reason_id).

    Legality per TIME_ATTRIBUTION_MODEL.md section 2.1:
    different run -> cross_run_division; saturated -> saturated_denominator;
    unit_status inferred/unknown -> missing_denominator; different group in
    the same run is permitted only with the cross-pass label (the caller
    applies the label; here we return the best same-pass candidate first).
    """
    denom_ids = metric.get("denominator_signal_ids") or []
    if not denom_ids:
        return None, None

    num_run = numerator.get("run_id")
    num_group = numerator.get("group_id")
    num_kernel = kernel_of(cap, numerator)

    def _kernel_of_obs(o: dict) -> Optional[str]:
        return kernel_of(cap, o)

    # pass 1: same-pass, same-kernel candidates; pass 2: same-run cross-pass
    # same-kernel; pass 3: same-pass any kernel; pass 4: same-run cross-pass
    # any kernel. The numerator's kernel is preferred so a driver-internal
    # kernel's counters never become the denominator.
    tiers: list[list] = [[], [], [], []]
    for sid in denom_ids:
        for obs in cap.observations_for(sid):
            if _obs_value(obs) is None:
                continue
            if obs.get("saturation_status") in ("saturated", "suspected-saturated"):
                continue
            if obs.get("unit_status") in ("inferred", "unknown"):
                continue
            same_kernel = _kernel_of_obs(obs) == num_kernel
            if obs.get("run_id") == num_run and obs.get("group_id") == num_group:
                tiers[0 if same_kernel else 2].append(obs)
            elif obs.get("run_id") == num_run:
                tiers[1 if same_kernel else 3].append(obs)

    for tier in tiers:
        if tier:
            tier.sort(key=lambda o: str(o.get("observation_id")))
            return tier[0], None

    # nothing usable: classify the reason
    any_obs = [o for sid in denom_ids for o in cap.observations_for(sid)]
    if not any_obs:
        return None, "missing_denominator"
    for o in any_obs:
        if o.get("saturation_status") in ("saturated", "suspected-saturated"):
            return None, "saturated_denominator"
    for o in any_obs:
        if o.get("value", {}).get("status") == "observed" and o.get("run_id") != num_run:
            return None, "cross_run_division"
    # present but absent values
    return None, "missing_denominator"


def _obs_value(obs: dict) -> Any:
    v = obs.get("value")
    if isinstance(v, dict) and v.get("status") == "observed":
        return v.get("value")
    return None


def kernel_of(cap: Capture, obs: dict) -> Optional[str]:
    """kernel_symbol of the dispatch owning an observation."""
    disp = cap.dispatch(obs.get("dispatch_id")) if obs.get("dispatch_id") else None
    if disp is None:
        return None
    ks = disp.get("kernel_symbol")
    if isinstance(ks, dict) and ks.get("status") == "observed":
        return ks.get("value")
    return None


def select_scope(cap: Capture, signal_ids: list) -> tuple[Optional[str], Optional[str], dict]:
    """Deterministically select the (kernel_symbol, run_id) carrying the most
    observations of the given signals. Ties: lexicographic (kernel, run).
    Returns (kernel_symbol, run_id, {signal_id: [observations]}).

    A single (kernel, run) scope is selected so that no computation ever mixes
    kernels or runs; the choice is recorded by callers as evidence."""
    counts: dict[tuple, int] = {}
    obs_by_kr: dict[tuple, dict] = {}
    for sid in signal_ids:
        for obs in cap.observations_for(sid):
            if _obs_value(obs) is None:
                continue
            key = (kernel_of(cap, obs), obs.get("run_id"))
            counts[key] = counts.get(key, 0) + 1
            obs_by_kr.setdefault(key, {}).setdefault(sid, []).append(obs)
    if not counts:
        return None, None, {}
    best = sorted(counts.items(),
                  key=lambda kv: (-kv[1], str(kv[0][0]), str(kv[0][1])))[0][0]
    located = obs_by_kr.get(best, {})
    for sid in located:
        located[sid].sort(key=lambda o: str(o.get("observation_id")))
    return best[0], best[1], located


def select_kernel_scope(cap: Capture, signal_ids: list) -> tuple[Optional[str], list[dict]]:
    """Backward-compatible wrapper: majority kernel + its observations."""
    kernel, _run, located = select_scope(cap, signal_ids)
    obs = [o for sid in located for o in located[sid]]
    obs.sort(key=lambda o: str(o.get("observation_id")))
    return kernel, obs


def pick_observations(cap: Capture, signal_id: str, prefer_run: Optional[str] = None) -> list[dict]:
    """All observed observations of a signal, deterministically ordered.
    When several runs carry the signal, restrict to the run with the most
    observations (ties: lexicographically smallest run_id) so that no metric
    ever mixes runs."""
    obs_all = [o for o in cap.observations_for(signal_id) if _obs_value(o) is not None]
    if prefer_run is not None:
        preferred = [o for o in obs_all if o.get("run_id") == prefer_run]
        if preferred:
            return sorted(preferred, key=lambda o: str(o.get("observation_id")))
    by_run: dict[str, list[dict]] = {}
    for o in obs_all:
        by_run.setdefault(o.get("run_id"), []).append(o)
    if not by_run:
        return []
    best_run = sorted(by_run.items(), key=lambda kv: (-len(kv[1]), str(kv[0])))[0][0]
    chosen = by_run[best_run]
    return sorted(chosen, key=lambda o: str(o.get("observation_id")))


def clock_for(cap: Capture, time_base_id: str, window: Optional[dict]) -> tuple[Optional[float], str]:
    """Return (frequency_hz_or_None, frequency_status) for a time base,
    checking that the frequency window covers the conversion window."""
    tb = cap.time_base(time_base_id)
    if tb is None:
        return None, "unknown"
    freq = tb.get("frequency")
    status = tb.get("frequency_status", "unknown")
    if not (isinstance(freq, dict) and freq.get("status") == "observed"):
        return None, status
    # window coverage: the frequency window must cover the conversion window
    if window is not None:
        fref = tb.get("frequency_window_ref")
        if not fref:
            return None, "unknown"
        if window.get("window_id") != fref:
            # a frequency measured in a different window than the one being
            # converted is at best derived-from-correlation
            if status in ("measured-in-window", "reported-constant"):
                return float(freq.get("value")), "derived-from-correlation"
            return None, status
    return float(freq.get("value")), status


def clock_regime(cap: Capture, obs: dict) -> Optional[str]:
    """clock_regime_id of the run owning an observation (None when unknown)."""
    run = cap.run(obs.get("run_id")) if obs.get("run_id") else None
    if run is None:
        return None
    return run.get("clock_regime_id")


def obs_domain(cap: Capture, obs: dict) -> Optional[str]:
    """domain_id of the time base an observation lives in."""
    tb_id = obs.get("time_base_ref")
    if not tb_id:
        return None
    tb = cap.time_base(tb_id)
    return tb.get("domain_id") if tb else None


def domains_correlated(cap: Capture, d1: Optional[str], d2: Optional[str]) -> bool:
    """True when the capture records a paired-samples-in-capture correlation
    between the two domains."""
    if d1 is None or d2 is None or d1 == d2:
        return d1 is not None and d1 == d2
    for tb in cap.raw.get("time_bases", []):
        for corr in tb.get("correlated_domains", []):
            other = corr.get("other_domain_id")
            if (tb.get("domain_id"), other) in ((d1, d2), (d2, d1)):
                if corr.get("evidence") == "paired-samples-in-capture":
                    return True
    return False


def window_diluted(cap: Capture, obs: dict) -> bool:
    """The counting-window dilution rule: window_is_larger_than_dispatch
    true or unknown -> every derived fraction is a diluted lower bound."""
    tb_id = obs.get("time_base_ref")
    tb = cap.time_base(tb_id) if tb_id else None
    if tb is None:
        return True  # unknown -> treated as diluted
    flag = tb.get("window_is_larger_than_dispatch")
    return flag is not False  # None (unknown) or True -> diluted