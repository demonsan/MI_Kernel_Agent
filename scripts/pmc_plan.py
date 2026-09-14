#!/usr/bin/env python3
"""
pmc_plan.py — Generate conceptual PMC sampling plans for a diagnostic objective.

Returns PASSES (conceptual breakdown) and HYPOTHESES. V0.1 NEVER emits
executable rocprof configs (plan_only=true, executable=false).
Coverage families are NOT actual hardware events.

Usage:
    python scripts/pmc_plan.py OBJECTIVE [options]

Options:
    --ip IP_BLOCK          Filter counters by IP block (exact match)
    --all                  List all counters even with no-matching objective
    --json                 Output as JSON
    --repo-root PATH       Path to public repo root
    --include-private      Include private pack PMC data
    --private-root PATH    Path to private pack root

Key behaviors:
    - Coverage families have record_kind "coverage-family", not "bound-event".
    - Unbound, unknown, partially-bound, and synthetic counters are all
      non-executable.
    - V0.1 is plan_only + executable=false: NEVER emits rocprof configs.
    - Merge collisions between public/private IDs are ERRORS.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _SCRIPT_DIR.parent
sys.path.insert(0, str(_REPO_ROOT))

from lib.wiki_core import validate_roots, load_pack, resolve_private_root


def load_pmc_data(root: Path) -> dict | None:
    """Load pmc.json from a pack root if it exists."""
    pmc_path = root / "data" / "pmc.json"
    if pmc_path.is_file():
        return json.loads(pmc_path.read_text(encoding="utf-8"))
    return None


def merge_pmc_data(public: dict | None, private: dict | None) -> dict:
    """
    Merge public and private PMC data. Collisions on block/derived-metric IDs
    are ERRORS, not silent overwrites.
    """
    if public is None and private is None:
        return {"blocks": [], "derived_metrics": []}
    if private is None:
        return public
    if public is None:
        return private

    merged = {"blocks": [], "derived_metrics": []}
    public_block_ids = {b["id"] for b in public.get("blocks", [])}
    private_block_ids = {b["id"] for b in private.get("blocks", [])}

    # Detect collisions
    collisions = public_block_ids & private_block_ids
    if collisions:
        raise ValueError(
            f"PMC block ID collision between public and private packs: "
            f"{sorted(collisions)}. Private must not shadow public IDs."
        )

    # Merge blocks (private first, then public)
    for block in private.get("blocks", []):
        merged["blocks"].append(dict(block))
    for block in public.get("blocks", []):
        merged["blocks"].append(dict(block))

    # Merge derived metrics with collision detection
    public_dm_ids = {m["id"] for m in public.get("derived_metrics", [])}
    private_dm_ids = {m["id"] for m in private.get("derived_metrics", [])}
    dm_collisions = public_dm_ids & private_dm_ids
    if dm_collisions:
        raise ValueError(
            f"Derived metric ID collision between packs: {sorted(dm_collisions)}"
        )

    merged["derived_metrics"].extend(private.get("derived_metrics", []))
    merged["derived_metrics"].extend(public.get("derived_metrics", []))
    return merged


def plan_passes(
    objective: str,
    pmc_data: dict,
    ip_filter: str | None = None,
    show_all: bool = False,
) -> dict:
    """
    Generate a conceptual PMC sampling plan.

    For unbound/coverage families: conceptual GROUPS with budget_available,
    required_slots=null, schedulability=unknown. NEVER claims a valid
    hardware pass.

    V0.1: plan_only=true, executable=false.
    """
    blocks = pmc_data.get("blocks", [])
    derived_metrics = pmc_data.get("derived_metrics", [])

    # Filter blocks by IP if requested (exact match)
    if ip_filter:
        ip_lower = ip_filter.lower()
        blocks = [
            b for b in blocks
            if b.get("logical_ip", "").lower() == ip_lower
            or b.get("id", "").lower() == ip_lower
        ]

    # Parse intent: match objective keywords against counter descriptions
    objective_lower = objective.lower()
    keywords = objective_lower.split() if objective_lower else []

    # Score each counter for relevance
    relevant_counters: list[dict] = []
    for block in blocks:
        for ctr in block.get("counters", []):
            desc = ctr.get("description", "").lower()
            family = ctr.get("family", "").lower()
            cid = ctr.get("id", "").lower()
            text = f"{desc} {family} {cid}"
            score = sum(1 for kw in keywords if kw in text) if keywords else 0
            if score > 0 or show_all:
                relevant_counters.append({
                    **ctr,
                    "_block_id": block["id"],
                    "_register_budget": block.get("register_budget", 0),
                    "_score": score,
                    "_block_binding_status": block.get("binding_status", "unknown"),
                })

    if not relevant_counters:
        # No matches and not --all: report no matches
        return {
            "objective": objective,
            "ip_filter": ip_filter,
            "passes": [],
            "derived_metrics_available": [],
            "refused_configs": True,
            "plan_only": True,
            "executable": False,
            "message": (
                f"No counters matched objective: {objective}. "
                f"Try broader keywords, --all flag, or check available blocks."
            ),
            "note": (
                "PMC plan is CONCEPTUAL only. V0.1 NEVER emits executable "
                "rocprof configurations. Coverage families do NOT imply "
                "available rocprof events. Verify binding status against "
                "current ROCm/rocprof documentation."
            ),
        }

    # Sort by score descending
    relevant_counters.sort(key=lambda c: -c["_score"])

    # Build passes — for unbound families, output GROUPS not hardware passes
    passes = []
    refused_configs = True  # V0.1: always refused since nothing is truly executable
    counters_by_block: dict[str, list[dict]] = {}
    for c in relevant_counters:
        bid = c["_block_id"]
        counters_by_block.setdefault(bid, []).append(c)

    pass_num = 1
    for bid, ctrs in counters_by_block.items():
        budget = ctrs[0]["_register_budget"] if ctrs else 0

        # Determine the actual binding status
        all_unbound = all(
            c.get("binding_status") in ("unbound", "unknown") for c in ctrs
        )
        any_bound = any(
            c.get("binding_status") == "bound" for c in ctrs
        )
        # Even "bound" demo counters aren't real executable events in v0.1
        # So everything is refused
        refused_configs = True

        # For unbound families: GROUP, not pass
        group_kind = "coverage-family-group"

        # Determine family kind for each counter
        for c in ctrs:
            binding = c.get("binding_status", "unknown")
            if binding == "bound":
                c["_record_kind"] = "bound-event"
            elif c.get("family") and binding in ("unbound", "unknown"):
                c["_record_kind"] = "coverage-family"
            else:
                c["_record_kind"] = "derived-metric" if c.get("formula") else "coverage-family"

        warnings = []
        for c in ctrs:
            binding = c.get("binding_status", "unknown")
            if binding == "unbound":
                warnings.append(
                    f"{c['id']}: coverage family — no rocprof event name or selector. "
                )
            elif binding == "unknown":
                warnings.append(
                    f"{c['id']}: binding_status unknown — cannot confirm executable "
                )
            elif binding == "bound" and c.get("event_name") is None:
                warnings.append(
                    f"{c['id']}: binding_status='bound' but event_name=null"
                )
            elif binding == "bound" and c.get("event_name"):
                # Even with bound event_name, v0.1 doesn't emit executable configs
                warnings.append(
                    f"{c['id']}: marked bound but v0.1 does not emit executable configs. "
                    f"Verify against current rocprof documentation."
                )

        pass_desc = {
            "pass": pass_num,
            "group_kind": group_kind,
            "record_kind": "coverage-family",
            "hypothesis": (
                f"Block {bid} families may reveal behavior for "
                f"{' and '.join(c['id'] for c in ctrs[:3])}"
            ),
            "block": bid,
            "budget_available": budget,
            "required_slots": None,
            "schedulability": "unknown",
            "plan_only": True,
            "executable": False,
            "counters_needed": [
                {
                    "id": c["id"],
                    "family": c.get("family"),
                    "record_kind": c.get("_record_kind", "coverage-family"),
                    "catalog_id_note": (
                        "This ID is a catalog record ID, NOT a rocprof event name"
                    ),
                    "binding_status": c.get("binding_status", "unknown"),
                    "event_name": (
                        c.get("event_name") if c.get("binding_status") == "bound" and c.get("event_name")
                        else None
                    ),
                    "selector": (
                        c.get("selector") if c.get("binding_status") == "bound" and c.get("selector")
                        else None
                    ),
                    "units": c.get("units"),
                    "raw_units": None,  # raw hardware units unknown
                    "desired_metric_units": c.get("units"),  # optional inferred metadata
                    "aggregation_scope": c.get("aggregation_scope"),
                    "physical_ownership": None,  # unknown for coverage families
                    "description": c.get("description"),
                    "source_refs": c.get("source_refs", []),
                }
                for c in ctrs
            ],
            "warnings": warnings,
        }
        passes.append(pass_desc)
        pass_num += 1

    # Add relevant derived metrics
    relevant_metrics = []
    for dm in derived_metrics:
        dm_text = f"{dm.get('name', '')} {dm.get('description', '')}".lower()
        if keywords:
            if not any(kw in dm_text for kw in keywords):
                if not show_all:
                    continue

        # Derived metrics require ALL dependencies bound with valid metadata
        all_bound = True
        unbound_deps = []
        for cr_id in dm.get("counters_required", []):
            found = False
            for c in relevant_counters:
                if c["id"] == cr_id:
                    found = True
                    if c.get("binding_status") != "bound":
                        all_bound = False
                        unbound_deps.append(cr_id)
                    elif c.get("event_name") is None:
                        all_bound = False
                        unbound_deps.append(cr_id)
                    break
            if not found:
                all_bound = False
                unbound_deps.append(f"{cr_id} (not found)")

        relevant_metrics.append({
            "id": dm["id"],
            "name": dm.get("name"),
            "formula": dm.get("formula"),
            "record_kind": "derived-metric",
            "binding_status": "bound" if all_bound else "unbound",
            "counters_required": dm.get("counters_required", []),
            "all_dependencies_bound": all_bound,
            "unbound_dependencies": unbound_deps,
            "executable": False,  # v0.1
        })

    if not passes and not relevant_metrics and not show_all:
        return {
            "objective": objective,
            "ip_filter": ip_filter,
            "passes": [],
            "derived_metrics_available": [],
            "refused_configs": True,
            "plan_only": True,
            "executable": False,
            "message": f"No counters matched objective: {objective}",
            "note": (
                "PMC plan is CONCEPTUAL only. V0.1 NEVER emits executable "
                "rocprof configurations."
            ),
        }

    return {
        "objective": objective,
        "ip_filter": ip_filter,
        "passes": passes,
        "derived_metrics_available": relevant_metrics,
        "refused_configs": refused_configs,
        "plan_only": True,
        "executable": False,
        "note": (
            "PMC plan is CONCEPTUAL only. V0.1 NEVER emits executable "
            "rocprof configurations. Coverage families do NOT imply available "
            "rocprof events. Verify binding status against current ROCm/rocprof "
            "documentation before attempting profiling."
        ),
    }


def main():
    parser = argparse.ArgumentParser(
        description="Generate conceptual PMC sampling plan",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("objective", nargs="?", default="",
                        help="Diagnostic objective (natural language)")
    parser.add_argument("--ip", default=None, help="Filter by IP block (exact match)")
    parser.add_argument("--all", action="store_true", dest="show_all",
                        help="List all counters even with empty objective")
    parser.add_argument("--json", action="store_true", dest="as_json",
                        help="Output as JSON")
    parser.add_argument("--repo-root", default=None, help="Public repo root")
    parser.add_argument("--include-private", action="store_true",
                        help="Include private pack PMC data")
    parser.add_argument("--private-root", default=None,
                        help="Private knowledge pack root")

    args = parser.parse_args()

    public_root = Path(args.repo_root) if args.repo_root else _REPO_ROOT
    if not public_root.is_dir():
        print(f"Error: public root not found: {public_root}", file=sys.stderr)
        sys.exit(1)

    private_root = None
    if args.include_private:
        priv = resolve_private_root(public_root, args.private_root, opted_in=True)
        if not priv:
            print(
                "Error: --include-private found no private pack: pass "
                "--private-root, set MI_KERNEL_KB_ROOT, or place the pack in "
                "the in-repo knowledge-private/ directory",
                file=sys.stderr,
            )
            sys.exit(1)
        private_root = Path(priv)
    else:
        if args.private_root:
            print(
                "Error: --private-root requires --include-private to opt in",
                file=sys.stderr,
            )
            sys.exit(1)

    try:
        validate_roots(public_root, private_root)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    public_pmc = load_pmc_data(public_root)
    private_pmc = load_pmc_data(private_root) if private_root else None

    try:
        merged = merge_pmc_data(public_pmc, private_pmc)
    except ValueError as e:
        print(f"Error merging PMC data: {e}", file=sys.stderr)
        sys.exit(1)

    # Determine classification from data
    classification = "public"
    if private_pmc:
        classification = "private"

    plan = plan_passes(args.objective, merged, args.ip, args.show_all)
    plan["classification"] = classification

    if args.as_json:
        print(json.dumps(plan, indent=2, ensure_ascii=False))
        return

    print(f"# PMC Sampling Plan (CONCEPTUAL ONLY — v0.1)")
    if plan.get("message"):
        print(f"\n{plan['message']}\n")
    print(f"Objective: {plan['objective']}")
    if plan["ip_filter"]:
        print(f"IP filter: {plan['ip_filter']}")
    print(f"Classification: {plan.get('classification', 'public')}")
    print(f"Plan only: {plan['plan_only']}  Executable: {plan['executable']}")
    print(f"\n{plan['note']}\n")

    for p in plan.get("passes", []):
        print(f"## Group {p['pass']}: {p.get('block', '')}")
        print(f"Kind: {p.get('group_kind', 'unknown')}")
        print(f"Budget available: {p.get('budget_available', '?')}")
        print(f"Required slots: {p.get('required_slots', 'null')}")
        print(f"Schedulability: {p.get('schedulability', 'unknown')}")
        print(f"Hypothesis: {p['hypothesis']}")
        print("Families:")
        for c in p["counters_needed"]:
            bound = c["binding_status"]
            marker = " [UNBOUND]" if bound in ("unbound", "unknown") else ""
            print(f"  - {c['id']} ({bound}){marker} [{c.get('record_kind', '?')}]")
            if c.get("event_name"):
                print(f"    event: {c['event_name']}  selector: {c.get('selector')}")
            if c.get("description"):
                print(f"    {c['description']}")
            if c.get("source_refs"):
                print(f"    sources: {', '.join(c['source_refs'])}")
        for w in p.get("warnings", []):
            print(f"  !!  {w}")
        print()

    if plan.get("derived_metrics_available"):
        print("## Available Derived Metrics")
        for dm in plan["derived_metrics_available"]:
            print(f"  - {dm['name']} ({dm['binding_status']})")
            print(f"    formula: {dm['formula']}")
            print(f"    executable: {dm.get('executable', False)}")
        print()

    if plan["refused_configs"]:
        print("## !!  CONFIG REFUSAL")
        print(
            "No executable rocprof configuration is produced. "
            "V0.1 is plan_only=true, executable=false. "
            "Coverage families are NOT rocprof events. "
        )


if __name__ == "__main__":
    main()