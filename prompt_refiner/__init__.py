"""Gemini Skills + Auto-Prompt Refiner core package (zero external dependencies)."""

from .guardrails import (
    DIMENSION_WEIGHTS,
    GuardrailCheck,
    GuardrailReport,
    detect_language,
    evaluate_prompt,
)
from .refiner import RefinementResult, refine_prompt
from .templates import PRESETS, PromptPreset, detect_preset, get_preset, list_presets

__all__ = [
    "DIMENSION_WEIGHTS",
    "GuardrailCheck",
    "GuardrailReport",
    "PRESETS",
    "PromptPreset",
    "RefinementResult",
    "detect_language",
    "detect_preset",
    "evaluate_prompt",
    "get_preset",
    "list_presets",
    "refine_prompt",
]

__version__ = "0.1.0"
