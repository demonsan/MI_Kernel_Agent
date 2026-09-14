"""
lib/analyzer — the analyzer engine v0.1.

Vendor-neutral: the engine source contains no device-specific constants (no
event names, no selectors, no block names, no register budgets, no instance
counts, no frequencies, no request sizes, no architecture strings). All such
values live in rule packs loaded at runtime as DATA.

Refusal is a first-class success: emitting a precise negative is the product.

Stdlib only, Python >= 3.10. No network, no hardware execution, no subprocess.
"""

from .model import (
    ANALYZER_VERSION,
    AnalysisResult,
    Capture,
    CaptureInvalid,
    ConversionResult,
    GuardrailHit,
    MetricResult,
    Refusal,
    RulePack,
    RulePackInvalid,
    TargetRecord,
    VerdictRecord,
)

__version__ = ANALYZER_VERSION

__all__ = [
    "ANALYZER_VERSION",
    "AnalysisResult",
    "Capture",
    "CaptureInvalid",
    "ConversionResult",
    "GuardrailHit",
    "MetricResult",
    "Refusal",
    "RulePack",
    "RulePackInvalid",
    "TargetRecord",
    "VerdictRecord",
]