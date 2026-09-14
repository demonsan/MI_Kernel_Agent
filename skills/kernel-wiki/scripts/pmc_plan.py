#!/usr/bin/env python3
"""
pmc_plan.py — Generate conceptual PMC sampling plans for a diagnostic objective.

Usage:
    python scripts/pmc_plan.py OBJECTIVE [options]

Options:
    --ip IP_BLOCK          Filter counters by IP block (exact match)
    --all                  List all counters even with no-matching objective
    --json                 Output as JSON
    --repo-root PATH       Path to skill root

All PMC data is internal-only.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
_SKILL_ROOT = _SCRIPT_DIR.parent
sys.path.insert(0, str(_SKILL_ROOT))

from lib.wiki_core import load_pack


def load_pmc_data(root: Path) -> dict | None:
    """Load pmc.json from a pack root."""
    pmc_path = root / "data" / "pmc.json"
    if pmc_path.is_file():
        return json.loads(pmc_path.read_text(encoding="utf-8"))
    return None


def plan_passes(objective: str, pmc_data: dict, ip_filter: str | None = None,
                show_all: bool = False) -> dict:
    """Generate a conceptual PMC sampling plan."""
    blocks = pmc_data.get("blocks", [])
    derived_metrics = pmc_data.get("derived_metrics", [])

    if ip_filter:
        ip_lower = ip_filter.lower()
        blocks = [
            b for b in blocks
            if b.get("logical_ip", "").lower() == ip_lower
            or b.get("id", "").lower() == ip_lower
        ]

    objective_lower = objective.lower()
    keywords = objective_lower.split() if objective_lower else []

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
        return {
            "objective": objective,
            "ip_filter": ip_filter,
            "passes": [],
            "derived_metrics_available": [],
            "refused_configs": True,
            "plan_only": True,
            "executable": False,
            "message": f"No counters matched objective: {objective}.",
            "note": "PMC plan is CONCEPTUAL only. V0.1 NEVER emits executable rocprof configurations.",
        }

    relevant_counters.sort(key=lambda c: -c["_score"])

    passes = []
    counters_by_block: dict[str, list[dict]] = {}
    for c in relevant_counters:
        bid = c["_block_id"]
        counters_by_block.setdefault(bid, []).append(c)

    pass_num = 1
    for bid, ctrs in counters_by_block.items():
        budget = ctrs[0]["_register_budget"] if ctrs else 0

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
                warnings.append(f"{c['id']}: coverage family - no rocprof event name or selector.")
            elif binding == "unknown":
                warnings.append(f"{c['id']}: binding_status unknown - cannot confirm executable")
            elif binding == "bound" and c.get("event_name") is None:
                warnings.append(f"{c['id']}: binding_status='bound' but event_name=null")
            elif binding == "bound" and c.get("event_name"):
                warnings.append(f"{c['id']}: marked bound but v0.1 does not emit executable configs.")

        pass_desc = {
            "pass": pass_num,
            "group_kind": "coverage-family-group",
            "record_kind": "coverage-family",
            "hypothesis": f"Block {bid} families may reveal behavior for "
                          f"{' and '.join(c['id'] for c in ctrs[:3])}",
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
                    "catalog_id_note": "This ID is a catalog record ID, NOT a rocprof event name",
                    "binding_status": c.get("binding_status", "unknown"),
                    "event_name": c.get("event_name") if c.get("binding_status") == "bound" and c.get("event_name") else None,
                    "selector": c.get("selector") if c.get("binding_status") == "bound" and c.get("selector") else None,
                    "units": c.get("units"),
                    "raw_units": None,
                    "desired_metric_units": c.get("units"),
                    "aggregation_scope": c.get("aggregation_scope"),
                    "physical_ownership": None,
                    "description": c.get("description"),
                    "source_refs": c.get("source_refs", []),
                }
                for c in ctrs
            ],
            "warnings": warnings,
        }
        passes.append(pass_desc)
        pass_num += 1

    relevant_metrics = []
    for dm in derived_metrics:
        dm_text = f"{dm.get('name', '')} {dm.get('description', '')}".lower()
        if keywords:
            if not any(kw in dm_text for kw in keywords):
                if not show_all:
                    continue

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
            "executable": False,
        })

    return {
        "objective": objective,
        "ip_filter": ip_filter,
        "passes": passes,
        "derived_metrics_available": relevant_metrics,
        "refused_configs": True,
        "plan_only": True,
        "executable": False,
        "note": "PMC plan is CONCEPTUAL only. V0.1 NEVER emits executable rocprof configurations.",
    }


def main():
    from lib.wiki_core import use_utf8_stdio
    use_utf8_stdio()
    parser = argparse.ArgumentParser(
        description="Generate conceptual PMC sampling plan",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("objective", nargs="?", default="", help="Diagnostic objective")
    parser.add_argument("--ip", default=None, help="Filter by IP block (exact match)")
    parser.add_argument("--all", action="store_true", dest="show_all", help="List all counters")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Output as JSON")
    parser.add_argument("--repo-root", default=None, help="Skill root")
    parser.add_argument("--include-private", action="store_true", help="(legacy, no-op)")
    parser.add_argument("--private-root", default=None, help="(legacy, no-op)")

    args = parser.parse_args()

    skill_root = Path(args.repo_root) if args.repo_root else _SKILL_ROOT
    if not skill_root.is_dir():
        print(f"Error: root not found: {skill_root}", file=sys.stderr)
        sys.exit(1)

    pmc_data = load_pmc_data(skill_root)
    if pmc_data is None:
        pmc_data = {"blocks": [], "derived_metrics": []}

    plan = plan_passes(args.objective, pmc_data, args.ip, args.show_all)

    if args.as_json:
        print(json.dumps(plan, indent=2, ensure_ascii=False))
        return

    print("# PMC Sampling Plan (CONCEPTUAL ONLY - v0.1)")
    if plan.get("message"):
        print(f"\n{plan['message']}\n")
    print(f"Objective: {plan['objective']}")
    if plan["ip_filter"]:
        print(f"IP filter: {plan['ip_filter']}")
    print(f"Plan only: {plan['plan_only']}  Executable: {plan['executable']}")
    print(f"\n{plan['note']}\n")

    for p in plan.get("passes", []):
        print(f"## Group {p['pass']}: {p.get('block', '')}")
        print(f"Kind: {p.get('group_kind', 'unknown')}")
        print(f"Budget available: {p.get('budget_available', '?')}")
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
        print()

    if plan["refused_configs"]:
        print("## !!  CONFIG REFUSAL")
        print("No executable rocprof configuration is produced. V0.1 is plan_only=true, executable=false.")


if __name__ == "__main__":
    main()