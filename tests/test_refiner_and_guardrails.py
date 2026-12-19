"""Tests for Input Guardrails, presets, and raw-to-structured prompt refinement."""

from __future__ import annotations

import unittest

from prompt_refiner.guardrails import DIMENSION_WEIGHTS, detect_language, evaluate_prompt
from prompt_refiner.refiner import refine_prompt
from prompt_refiner.templates import PRESETS, detect_preset, get_preset, list_presets


class TestGuardrails(unittest.TestCase):
    def test_weights_sum_to_100(self) -> None:
        self.assertEqual(sum(DIMENSION_WEIGHTS.values()), 100)

    def test_empty_prompt_fails_guardrails(self) -> None:
        report = evaluate_prompt("   ")
        self.assertFalse(report.passes_minimum)
        self.assertEqual(report.score, 0)
        self.assertEqual(report.grade, "insufficient")
        self.assertEqual(len(report.missing_elements), 6)
        self.assertTrue(len(report.clarifying_questions) > 0)

    def test_short_vague_prompt_needs_clarification(self) -> None:
        report = evaluate_prompt("fix bug")
        self.assertFalse(report.passes_minimum)
        self.assertLess(report.score, 75)
        self.assertIn("context", report.missing_elements)
        self.assertIn("output_format", report.missing_elements)

    def test_indonesian_language_detection_and_questions(self) -> None:
        self.assertEqual(detect_language("buatkan laporan ringkas untuk tim"), "id")
        report = evaluate_prompt("buatkan laporan ringkas")
        self.assertEqual(report.language, "id")
        self.assertTrue(
            any("?" in q for q in report.clarifying_questions)
        )
        self.assertTrue(
            any("format" in q.lower() or "batasan" in q.lower() or "konteks" in q.lower() or "latar belakang" in q.lower() for q in report.clarifying_questions)
        )

    def test_well_structured_prompt_scores_ready(self) -> None:
        prompt = (
            "Act as a senior Python engineer. Context: building a CLI tool for CSV validation. "
            "Goal: implement a strict schema validator. Constraints: must use stdlib only and avoid external packages. "
            "Output format: return Markdown sections with code blocks and unit tests. "
            "Example: Input: invalid row -> Output: error line number."
        )
        report = evaluate_prompt(prompt)
        self.assertTrue(report.passes_minimum)
        self.assertEqual(report.score, 100)
        self.assertEqual(report.grade, "ready")
        self.assertEqual(report.missing_elements, [])
        self.assertEqual(report.clarifying_questions, [])


class TestTemplatesAndRefiner(unittest.TestCase):
    def test_all_required_presets_exist(self) -> None:
        expected = {"coding", "academic_research", "report", "data_analysis", "mcp_agent"}
        self.assertEqual(set(PRESETS.keys()), expected)
        self.assertEqual(len(list_presets()), 5)

    def test_invalid_preset_raises(self) -> None:
        with self.assertRaises(ValueError):
            get_preset("nonexistent_preset")

    def test_auto_preset_detection(self) -> None:
        self.assertEqual(detect_preset("Refactor this Python API endpoint with unittest"), "coding")
        self.assertEqual(detect_preset("Synthesize literature methodology for my thesis paper"), "academic_research")
        self.assertEqual(detect_preset("Analyze cohort retention metrics in SQL dataset"), "data_analysis")
        self.assertEqual(detect_preset("Design an MCP agent tool with Gemini Skills guardrails"), "mcp_agent")
        self.assertEqual(detect_preset("Draft an executive summary report for stakeholders"), "report")

    def test_refine_improves_score_and_generates_diff(self) -> None:
        raw = "Build a Python CSV validator"
        result = refine_prompt(raw, preset="auto")
        self.assertEqual(result.preset, "coding")
        self.assertGreater(result.score_after, result.score_before)
        self.assertEqual(result.score_delta, result.score_after - result.score_before)
        self.assertEqual(result.score_after, 100)
        for heading in (
            "## Role",
            "## Context",
            "## Goal",
            "## Constraints",
            "## Output Format",
            "## Few-Shot Examples",
        ):
            self.assertIn(heading, result.refined_prompt)
        self.assertIn("--- raw_prompt.md", result.unified_diff)
        self.assertIn("+++ refined_prompt.md", result.unified_diff)

    def test_refine_with_clarifications_and_no_few_shot(self) -> None:
        result = refine_prompt(
            "Summarize Q4 latency metrics",
            preset="report",
            clarifications={
                "role": "Act as a Site Reliability Engineering Lead.",
                "context": "Quarterly executive review for VP of Engineering.",
                "constraints": "Maximum 150 words; highlight Sev-1 incidents only.",
                "output_format": "Markdown table + 3 executive bullets.",
            },
            include_few_shot=False,
        )
        self.assertIn("Site Reliability Engineering Lead", result.refined_prompt)
        self.assertIn("Quarterly executive review", result.refined_prompt)
        self.assertIn("Maximum 150 words", result.refined_prompt)
        self.assertNotIn("## Few-Shot Examples", result.refined_prompt)
        self.assertGreaterEqual(result.score_after, 95)

    def test_refine_empty_prompt_raises(self) -> None:
        with self.assertRaises(ValueError):
            refine_prompt("   ")


if __name__ == "__main__":
    unittest.main()
