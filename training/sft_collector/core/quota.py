"""Collection Quota — dual-model aware, per-architecture tracking.

Supports two modes:
  - Legacy single-model: CollectionQuota(analysis=500, opus=1000, concept=800)
  - Dual-model: CollectionQuota(model_targets={
        "coder": {"opus_kernel:gfx950": 1000, ...},
        "agent": {"analysis_trajectory": 500, ...},
    })

Keys use "type:arch" for per-architecture tracking, or plain "type" for
architecture-agnostic targets.
"""

import time
from typing import Any, Dict, List, Optional, Set


DUAL_MODEL_DEFAULTS = {
    "coder": {
        "opus_kernel:gfx950": 1000,
        "opus_kernel:gfx942": 1000,
        "concept_snapshot": 50,
    },
    "agent": {
        "analysis_trajectory": 500,
        "concept_snapshot": 800,
        "opus_kernel": 30,
    },
}


def _make_key(sample_type, gpu_arch=""):
    # type: (str, str) -> str
    if gpu_arch:
        return "{}:{}".format(sample_type, gpu_arch)
    return sample_type


class CollectionQuota:
    """Tracks per-model, per-type, per-architecture sample counts."""

    def __init__(
        self,
        model_targets=None,  # type: Optional[Dict[str, Dict[str, int]]]
        analysis=0,          # type: int
        opus=0,              # type: int
        concept=0,           # type: int
    ):
        # type: (...) -> None
        if model_targets is not None:
            self.targets = model_targets
        elif analysis or opus or concept:
            self.targets = {
                "default": {
                    "analysis_trajectory": analysis,
                    "opus_kernel": opus,
                    "concept_snapshot": concept,
                },
            }
        else:
            self.targets = {
                k: dict(v) for k, v in DUAL_MODEL_DEFAULTS.items()
            }

        self.counts = {}  # type: Dict[str, Dict[str, int]]
        for model in self.targets:
            self.counts[model] = {}
            for key in self.targets[model]:
                self.counts[model][key] = 0

        self.aux_counts = {
            "dead_end": 0,
            "rejected": 0,
            "pending": 0,
        }

    def record(self, sample_type, gpu_arch=""):
        # type: (str, str) -> bool
        """Increment matching quota slots. Returns True if any slot just filled."""
        key_specific = _make_key(sample_type, gpu_arch)
        key_generic = sample_type
        any_filled = False

        for model, targets in self.targets.items():
            if key_specific in targets:
                self.counts[model][key_specific] = self.counts[model].get(key_specific, 0) + 1
                if self.counts[model][key_specific] >= targets[key_specific]:
                    any_filled = True
            elif key_generic in targets and key_specific != key_generic:
                self.counts[model][key_generic] = self.counts[model].get(key_generic, 0) + 1
                if self.counts[model][key_generic] >= targets[key_generic]:
                    any_filled = True

        return any_filled

    def record_aux(self, aux_type):
        # type: (str) -> None
        self.aux_counts[aux_type] = self.aux_counts.get(aux_type, 0) + 1

    def needs_more(self, sample_type, gpu_arch=""):
        # type: (str, str) -> bool
        """True if any model still needs samples of this type+arch."""
        key_specific = _make_key(sample_type, gpu_arch)
        key_generic = sample_type

        for model, targets in self.targets.items():
            if key_specific in targets:
                if self.counts[model].get(key_specific, 0) < targets[key_specific]:
                    return True
            elif key_generic in targets:
                if self.counts[model].get(key_generic, 0) < targets[key_generic]:
                    return True
        return False

    def is_model_full(self, model_name):
        # type: (str) -> bool
        targets = self.targets.get(model_name, {})
        for key, target in targets.items():
            if self.counts.get(model_name, {}).get(key, 0) < target:
                return False
        return True

    def is_all_full(self):
        # type: () -> bool
        return all(self.is_model_full(m) for m in self.targets)

    def model_progress(self, model_name):
        # type: (str) -> Dict[str, Dict[str, Any]]
        targets = self.targets.get(model_name, {})
        result = {}
        for key, target in targets.items():
            current = self.counts.get(model_name, {}).get(key, 0)
            pct = (current / target * 100) if target > 0 else 0.0
            result[key] = {
                "current": current,
                "target": target,
                "pct": round(pct, 1),
                "full": current >= target,
            }
        return result

    def total_target(self):
        # type: () -> int
        return sum(
            sum(targets.values())
            for targets in self.targets.values()
        )

    def write_status(self, path):
        # type: (str) -> None
        lines = []  # type: List[str]
        lines.append("=== SFT Collection Status ===")
        lines.append("Generated: {}".format(
            time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        ))
        lines.append("")

        not_ready = []  # type: List[str]
        grand_current = 0
        grand_target = 0

        for model_name in sorted(self.targets.keys()):
            lines.append("[{} Model]".format(model_name.capitalize()))
            lines.append("{:<30s} {:>8s} {:>8s} {:>10s}".format(
                "Type", "Current", "Target", "Progress"
            ))
            lines.append("-" * 60)

            prog = self.model_progress(model_name)
            model_current = 0
            model_target = 0

            for key in sorted(prog.keys()):
                p = prog[key]
                mark = "  DONE" if p["full"] else ""
                lines.append("{:<30s} {:>8d} {:>8d} {:>9.1f}%{}".format(
                    key, p["current"], p["target"], p["pct"], mark,
                ))
                model_current += p["current"]
                model_target += p["target"]
                if not p["full"]:
                    need = p["target"] - p["current"]
                    not_ready.append("{}/{} (need {} more)".format(
                        model_name, key, need,
                    ))

            pct = (model_current / model_target * 100) if model_target > 0 else 0.0
            lines.append("Subtotal: {} / {} ({:.1f}%)".format(
                model_current, model_target, pct,
            ))
            lines.append("")

            grand_current += model_current
            grand_target += model_target

        lines.append("Dead ends (RL neg):     {:>6d}".format(
            self.aux_counts.get("dead_end", 0)
        ))
        lines.append("Rejected:               {:>6d}".format(
            self.aux_counts.get("rejected", 0)
        ))
        lines.append("Pending (await verify):  {:>6d}".format(
            self.aux_counts.get("pending", 0)
        ))
        lines.append("")

        overall_pct = (grand_current / grand_target * 100) if grand_target > 0 else 0.0
        lines.append("Overall: {} / {} ({:.1f}%)".format(
            grand_current, grand_target, overall_pct,
        ))

        if not_ready:
            lines.append("Status: NOT READY")
            for item in not_ready:
                lines.append("  - {}".format(item))
        else:
            lines.append("Status: READY FOR TRAINING")

        lines.append("")

        with open(path, "w") as f:
            f.write("\n".join(lines))
