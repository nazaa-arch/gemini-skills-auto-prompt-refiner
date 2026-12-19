"""Raw-to-structured prompt optimizer with before/after readiness score and unified diff."""

from __future__ import annotations

from dataclasses import dataclass
import difflib
from typing import Any

from .guardrails import GuardrailReport, evaluate_prompt
from .templates import PromptPreset, detect_preset, get_preset


@dataclass(frozen=True)
class RefinementResult:
    """Result of transforming a raw prompt into a structured, guardrail-compliant prompt."""

    raw_prompt: str
    preset: str
    language: str
    before_guardrails: GuardrailReport
    after_guardrails: GuardrailReport
    score_before: int
    score_after: int
    score_delta: int
    refined_prompt: str
    clarifying_questions: list[str]
    needs_clarification: bool
    unified_diff: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "raw_prompt": self.raw_prompt,
            "preset": self.preset,
            "language": self.language,
            "score_before": self.score_before,
            "score_after": self.score_after,
            "score_delta": self.score_delta,
            "needs_clarification": self.needs_clarification,
            "clarifying_questions": list(self.clarifying_questions),
            "refined_prompt": self.refined_prompt,
            "unified_diff": self.unified_diff,
            "before_guardrails": self.before_guardrails.to_dict(),
            "after_guardrails": self.after_guardrails.to_dict(),
        }


def _normalize_clarifications(
    clarifications: dict[str, str] | None,
) -> dict[str, str]:
    if not clarifications:
        return {}
    normalized: dict[str, str] = {}
    for key, value in clarifications.items():
        if value is None:
            continue
        cleaned_val = str(value).strip()
        if cleaned_val:
            normalized[key.strip().lower().replace("-", "_")] = cleaned_val
    return normalized


def _build_structured_prompt(
    raw_prompt: str,
    preset: PromptPreset,
    clarifications: dict[str, str],
    language: str,
    include_few_shot: bool,
) -> str:
    cleaned_raw = raw_prompt.strip()

    role_text = clarifications.get("role") or preset.default_role

    if "context" in clarifications:
        context_text = clarifications["context"]
    elif language == "id":
        context_text = (
            f"Permintaan awal pengguna terkait domain **{preset.title}**. "
            "Gunakan asumsi yang wajar dan nyatakan asumsi tersebut secara eksplisit bila ada detail yang belum disebutkan."
        )
    else:
        context_text = (
            f"The user's raw request falls under **{preset.title}**. "
            "State any reasonable assumptions explicitly before producing the final answer."
        )

    goal_text = clarifications.get("goal") or cleaned_raw

    constraint_items: list[str] = list(preset.default_constraints)
    if "constraints" in clarifications:
        constraint_items.insert(0, clarifications["constraints"])
    if language == "id":
        constraint_items.append("Jawab dalam Bahasa Indonesia yang jelas, terstruktur, dan tepat sasaran.")
    constraints_md = "\n".join(f"- {item}" for item in constraint_items)

    output_format_text = clarifications.get("output_format") or preset.default_output_format

    sections: list[str] = [
        f"## Role\n{role_text}",
        f"## Context\n{context_text}",
        f"## Goal\n{goal_text}",
        f"## Constraints\n{constraints_md}",
        f"## Output Format\n{output_format_text}",
    ]

    if include_few_shot:
        examples_text = clarifications.get("examples") or preset.default_few_shot
        sections.append(f"## Few-Shot Examples\n{examples_text}")

    return "\n\n".join(sections) + "\n"


def _compute_unified_diff(raw_prompt: str, refined_prompt: str) -> str:
    raw_lines = raw_prompt.strip().splitlines(keepends=True)
    if raw_lines and not raw_lines[-1].endswith("\n"):
        raw_lines[-1] += "\n"
    refined_lines = refined_prompt.splitlines(keepends=True)
    diff_iter = difflib.unified_diff(
        raw_lines,
        refined_lines,
        fromfile="raw_prompt.md",
        tofile="refined_prompt.md",
        lineterm="",
    )
    return "\n".join(line.rstrip("\n") for line in diff_iter)


def refine_prompt(
    raw_prompt: str,
    preset: str = "auto",
    clarifications: dict[str, str] | None = None,
    include_few_shot: bool = True,
    language: str = "auto",
) -> RefinementResult:
    """Validate, clarify, and refine a raw prompt into a structured template."""
    if not raw_prompt or not raw_prompt.strip():
        raise ValueError("raw_prompt must be a non-empty string.")

    before = evaluate_prompt(raw_prompt, language=language)
    resolved_preset_name = (
        detect_preset(raw_prompt)
        if (preset or "auto").strip().lower() == "auto"
        else preset
    )
    preset_obj = get_preset(resolved_preset_name)
    clar = _normalize_clarifications(clarifications)

    refined_text = _build_structured_prompt(
        raw_prompt=raw_prompt,
        preset=preset_obj,
        clarifications=clar,
        language=before.language,
        include_few_shot=include_few_shot,
    )

    after = evaluate_prompt(refined_text, language=before.language)
    diff_text = _compute_unified_diff(raw_prompt, refined_text)

    # Filter out clarifying questions already answered via clarifications dict.
    remaining_questions: list[str] = []
    if before.missing_elements:
        for dim, question in zip(before.missing_elements, before.clarifying_questions):
            if dim not in clar:
                remaining_questions.append(question)

    needs_clarification = (not before.passes_minimum) or (
        before.score < 75 and len(remaining_questions) > 0
    )

    return RefinementResult(
        raw_prompt=raw_prompt,
        preset=preset_obj.name,
        language=before.language,
        before_guardrails=before,
        after_guardrails=after,
        score_before=before.score,
        score_after=after.score,
        score_delta=after.score - before.score,
        refined_prompt=refined_text,
        clarifying_questions=remaining_questions,
        needs_clarification=needs_clarification,
        unified_diff=diff_text,
    )
