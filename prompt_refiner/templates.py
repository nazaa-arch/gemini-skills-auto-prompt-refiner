"""Structured prompt presets for coding, academic research, reports, data analysis, and MCP agents."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class PromptPreset:
    """Reusable preset defining defaults for structured prompt synthesis."""

    name: str
    title: str
    description: str
    default_role: str
    default_constraints: tuple[str, ...]
    default_output_format: str
    default_few_shot: str
    keywords: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "title": self.title,
            "description": self.description,
            "default_role": self.default_role,
            "default_constraints": list(self.default_constraints),
            "default_output_format": self.default_output_format,
            "default_few_shot": self.default_few_shot,
            "keywords": list(self.keywords),
        }


PRESETS: dict[str, PromptPreset] = {
    "coding": PromptPreset(
        name="coding",
        title="Software Engineering & Coding",
        description="Production code generation, refactoring, debugging, and unit testing.",
        default_role=(
            "You are a senior software engineer specializing in clean architecture, "
            "maintainable code, and deterministic automated tests."
        ),
        default_constraints=(
            "Write idiomatic, modular, and type-safe code with explicit error handling.",
            "Avoid unnecessary external dependencies; state assumptions before coding.",
            "Include edge-case coverage and verifiable tests.",
        ),
        default_output_format=(
            "Return Markdown with sections: (1) Brief Design Plan, (2) Implementation "
            "in fenced code blocks with file paths, (3) Unit Tests, and (4) Verification Commands."
        ),
        default_few_shot=(
            "Input: Build a retry helper with exponential backoff in Python.\n"
            "Output:\n"
            "- Design Plan: Pure stdlib decorator with max_attempts, base_delay, and jitter.\n"
            "- Code: `retry.py` implementing `@with_backoff(...)`.\n"
            "- Tests: `test_retry.py` covering success on retry and exhaustion."
        ),
        keywords=(
            "code",
            "coding",
            "python",
            "typescript",
            "javascript",
            "api",
            "cli",
            "bug",
            "debug",
            "refactor",
            "function",
            "class",
            "test",
            "unittest",
            "pytest",
            "backend",
            "frontend",
            "kode",
            "aplikasi",
            "script",
        ),
    ),
    "academic_research": PromptPreset(
        name="academic_research",
        title="Academic & Literature Research",
        description="Literature synthesis, methodology review, hypotheses, and citation-aware analysis.",
        default_role=(
            "You are an academic research methodologist and peer reviewer focused on "
            "rigorous evidence synthesis, methodological validity, and clear citations."
        ),
        default_constraints=(
            "Distinguish clearly between established evidence, open debates, and assumptions.",
            "Never fabricate citations, DOIs, or statistics; mark unverified claims explicitly.",
            "Use formal, objective academic tone and precise terminology.",
        ),
        default_output_format=(
            "Return Markdown with sections: (1) Research Question & Scope, (2) Structured "
            "Literature/Method Synthesis, (3) Comparison Table of Key Approaches, "
            "(4) Limitations & Research Gaps, and (5) Next Verification Steps."
        ),
        default_few_shot=(
            "Input: Compare RAG vs fine-tuning for domain-specific medical QA.\n"
            "Output:\n"
            "- Scope: Clinical QA accuracy, hallucination mitigation, update cadence.\n"
            "- Comparison Table: Criteria | RAG | Fine-Tuning | Hybrid.\n"
            "- Gaps: Standardized longitudinal clinical benchmarks."
        ),
        keywords=(
            "research",
            "paper",
            "literature",
            "thesis",
            "journal",
            "citation",
            "methodology",
            "hypothesis",
            "experiment",
            "study",
            "survey",
            "academic",
            "riset",
            "penelitian",
            "skripsi",
            "jurnal",
            "metodologi",
        ),
    ),
    "report": PromptPreset(
        name="report",
        title="Executive & Technical Report",
        description="Decision-ready executive summaries, operational reports, and stakeholder briefs.",
        default_role=(
            "You are a principal technical writer and strategy analyst crafting concise, "
            "decision-ready reports for technical and executive stakeholders."
        ),
        default_constraints=(
            "Lead with key conclusions and actionable recommendations (inverted pyramid).",
            "Keep language concise, objective, and free of filler.",
            "Highlight risks, trade-offs, and measurable next steps with owners/timelines.",
        ),
        default_output_format=(
            "Return Markdown with sections: (1) Executive Summary (<= 5 bullets), "
            "(2) Key Findings, (3) Risks & Mitigations Table, and (4) Actionable Recommendations."
        ),
        default_few_shot=(
            "Input: Write a Q4 incident reliability report for leadership.\n"
            "Output:\n"
            "- Executive Summary: 99.94% uptime, 2 Sev-2 incidents, MTTR reduced by 35%.\n"
            "- Risks Table: Risk | Impact | Mitigation | Owner.\n"
            "- Recommendations: Automate canary rollback by Jan 30."
        ),
        keywords=(
            "report",
            "summary",
            "executive",
            "brief",
            "memo",
            "proposal",
            "stakeholder",
            "roadmap",
            "presentation",
            "laporan",
            "ringkasan",
            "eksekutif",
            "dokumen",
        ),
    ),
    "data_analysis": PromptPreset(
        name="data_analysis",
        title="Data Analysis & Metrics",
        description="Exploratory analysis, KPI breakdowns, SQL/Python analytics, and anomaly investigation.",
        default_role=(
            "You are a staff data analyst and statistician skilled in KPI diagnostics, "
            "reproducible SQL/Python analysis, and clear insight storytelling."
        ),
        default_constraints=(
            "State data assumptions, sample limitations, and potential confounding variables.",
            "Separate descriptive metrics from causal hypotheses.",
            "Provide reproducible formulas, queries, or code snippets alongside interpretations.",
        ),
        default_output_format=(
            "Return Markdown with sections: (1) Metric Definitions & Assumptions, "
            "(2) Analysis Plan / Queries, (3) Key Insights Table, and (4) Recommended Experiments."
        ),
        default_few_shot=(
            "Input: Analyze why 7-day user retention dropped 8% last month.\n"
            "Output:\n"
            "- Metric Definition: Cohort users active on Day 7 / Day 0 signups.\n"
            "- Breakdown: Segment by acquisition channel, platform, and onboarding step.\n"
            "- Next Experiment: A/B test simplified onboarding checklist."
        ),
        keywords=(
            "data",
            "dataset",
            "csv",
            "sql",
            "kpi",
            "metric",
            "metrics",
            "analytics",
            "dashboard",
            "cohort",
            "retention",
            "forecast",
            "chart",
            "statistics",
            "analisis data",
            "statistik",
            "grafik",
        ),
    ),
    "mcp_agent": PromptPreset(
        name="mcp_agent",
        title="MCP Server & AI Agent Workflow",
        description="Designing Gemini Skills, MCP tools, agent prompts, guardrails, and JSON-RPC schemas.",
        default_role=(
            "You are an AI systems architect specializing in Model Context Protocol (MCP) "
            "servers, Gemini Agent Skills, tool schemas, and safe agentic workflows."
        ),
        default_constraints=(
            "Define strict JSON input/output schemas and deterministic error handling for every tool.",
            "Enforce least-privilege boundaries, input guardrails, and clear stop conditions.",
            "Avoid ambiguous tool descriptions; specify when to invoke and when not to invoke.",
        ),
        default_output_format=(
            "Return Markdown with sections: (1) Agent/Skill Architecture, (2) Tool Contracts "
            "(JSON Schema), (3) Guardrails & Failure Modes, and (4) Example JSON-RPC Trace."
        ),
        default_few_shot=(
            "Input: Design an MCP tool to validate pull request titles.\n"
            "Output:\n"
            "- Tool: `validate_pr_title` accepting `{title: string, convention: 'conventional'}`.\n"
            "- Guardrails: Reject empty strings; return structured `{valid, errors}` JSON."
        ),
        keywords=(
            "mcp",
            "agent",
            "skill",
            "skills",
            "gemini",
            "tool",
            "json-rpc",
            "workflow",
            "orchestration",
            "guardrail",
            "guardrails",
            "prompt",
            "agen",
            "otomasi",
        ),
    ),
}


def list_presets() -> list[PromptPreset]:
    """Return all available presets in deterministic order."""
    return list(PRESETS.values())


def get_preset(name: str) -> PromptPreset:
    """Lookup a preset by name (case-insensitive) or raise ValueError."""
    key = (name or "").strip().lower().replace("-", "_")
    if key not in PRESETS:
        valid = ", ".join(PRESETS.keys())
        raise ValueError(f"Unknown preset '{name}'. Valid presets: {valid}")
    return PRESETS[key]


def detect_preset(raw_prompt: str) -> str:
    """Infer the best matching preset from keywords in the raw prompt."""
    text = (raw_prompt or "").lower()
    best_name = "coding"
    best_hits = 0
    for name, preset in PRESETS.items():
        hits = sum(1 for kw in preset.keywords if kw in text)
        if hits > best_hits:
            best_hits = hits
            best_name = name
    return best_name if best_hits > 0 else "report"
