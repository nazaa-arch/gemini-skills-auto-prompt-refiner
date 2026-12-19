"""Input Guardrails, prompt readiness scoring, and missing-element clarifier."""

from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Any

# Weighted rubric totaling 100 points.
DIMENSION_WEIGHTS: dict[str, int] = {
    "goal": 30,
    "context": 20,
    "constraints": 20,
    "output_format": 15,
    "role": 10,
    "examples": 5,
}

_INDONESIAN_HINTS = (
    "buat",
    "buatkan",
    "tolong",
    "analisis",
    "analisa",
    "ringkas",
    "jelaskan",
    "laporan",
    "kode",
    "dengan",
    "untuk",
    "dalam",
    "format",
    "batasan",
    "contoh",
    "peran",
    "konteks",
    "tujuan",
    "jangan",
    "gunakan",
    "bahasa",
)

_GOAL_PATTERNS = (
    r"\b(build|create|write|design|implement|refactor|debug|fix|analyze|analyse|"
    r"summarize|summarise|compare|draft|generate|review|explain|optimize|optimise|"
    r"evaluate|plan|extract|classify|translate|audit|test|migrate|document)\b",
    r"\b(buat|buatkan|tulis|rancang|implementasikan|perbaiki|analisis|analisa|"
    r"ringkas|bandingkan|susun|jelaskan|optimalkan|evaluasi|rencanakan|ekstrak|"
    r"klasifikasi|terjemahkan|audit|uji|dokumentasikan)\b",
    r"(?im)^#+\s*(goal|objective|task|tujuan)\b",
)

_CONTEXT_PATTERNS = (
    r"\b(context|background|audience|scenario|environment|stack|dataset|repo|"
    r"repository|codebase|using|for a|for an|for our|for my|in python|in typescript|"
    r"in javascript|in go|in rust|target users|stakeholders|domain|architecture)\b",
    r"\b(konteks|latar belakang|audiens|skenario|lingkungan|untuk|pada proyek|"
    r"dengan python|dengan typescript|pengguna target|domain|arsitektur|data)\b",
    r"(?im)^#+\s*(context|background|konteks)\b",
)

_CONSTRAINTS_PATTERNS = (
    r"\b(must|should|must not|do not|don't|avoid|without|only|at most|at least|"
    r"maximum|minimum|max\s+\d+|min\s+\d+|limit|constraint|constraints|zero|"
    r"no external|strict|concise|under \d+|within \d+|budget|latency|deadline|"
    r"stdlib|read-only|non-breaking|backward)\b",
    r"\b(harus|wajib|jangan|hindari|tanpa|hanya|maksimal|minimal|batas|batasan|"
    r"syarat|ketentuan|ringkas|singkat|ketat|kurang dari|tidak boleh)\b",
    r"(?im)^#+\s*(constraints|rules|guardrails|batasan|aturan)\b",
)

_OUTPUT_FORMAT_PATTERNS = (
    r"\b(json|yaml|markdown|table|bullet|bullets|bulleted|checklist|csv|sql|"
    r"code block|schema|sections|headings|step-by-step|numbered list|diff|"
    r"output format|return a|respond with|format as|executive summary|report)\b",
    r"\b(format output|format keluaran|bentuk tabel|poin-poin|daftar bernomor|"
    r"langkah demi langkah|ringkasan eksekutif|blok kode|skema|bagian)\b",
    r"(?im)^#+\s*(output format|deliverable|format keluaran|format output)\b",
)

_ROLE_PATTERNS = (
    r"\b(act as|you are a|you are an|as a senior|as an expert|role:|persona:)\b",
    r"\b(berperan sebagai|kamu adalah|anda adalah|sebagai seorang|peran:)\b",
    r"(?im)^#+\s*(role|persona|peran)\b",
)

_EXAMPLES_PATTERNS = (
    r"\b(example|examples|few-shot|e\.g\.|for instance|sample input|sample output|"
    r"input:|output:)\b",
    r"\b(contoh|misalnya|seperti berikut|input contoh|output contoh)\b",
    r"(?im)^#+\s*(few-shot|examples|few-shot examples|contoh)\b",
)

_CLARIFYING_QUESTIONS: dict[str, dict[str, str]] = {
    "en": {
        "goal": "What specific deliverable or outcome should the model produce?",
        "context": "What is the background, target audience, or technical stack/domain?",
        "constraints": "Are there strict constraints (length, style, dependencies, edge cases, or things to avoid)?",
        "output_format": "What output format do you want (e.g., Markdown sections, JSON schema, table, code + tests)?",
        "role": "Should the model adopt a specific expert role or perspective?",
        "examples": "Can you share one brief input/output example to anchor tone and structure?",
    },
    "id": {
        "goal": "Apa hasil akhir atau deliverable spesifik yang ingin dihasilkan?",
        "context": "Apa latar belakang, audiens target, atau stack teknis/domain yang digunakan?",
        "constraints": "Adakah batasan khusus (panjang, gaya bahasa, dependensi, atau hal yang harus dihindari)?",
        "output_format": "Format keluaran apa yang diinginkan (misalnya Markdown terstruktur, JSON, tabel, atau kode + tes)?",
        "role": "Apakah model perlu mengambil peran ahli atau sudut pandang tertentu?",
        "examples": "Bisakah berikan satu contoh singkat input/output sebagai acuan gaya dan struktur?",
    },
}


@dataclass(frozen=True)
class GuardrailCheck:
    """Result for a single prompt quality dimension."""

    dimension: str
    present: bool
    weight: int
    earned: int
    reason: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "dimension": self.dimension,
            "present": self.present,
            "weight": self.weight,
            "earned": self.earned,
            "reason": self.reason,
        }


@dataclass(frozen=True)
class GuardrailReport:
    """Full Input Guardrails assessment for a prompt."""

    raw_prompt: str
    language: str
    word_count: int
    passes_minimum: bool
    score: int
    grade: str
    checks: list[GuardrailCheck] = field(default_factory=list)
    missing_elements: list[str] = field(default_factory=list)
    clarifying_questions: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "raw_prompt": self.raw_prompt,
            "language": self.language,
            "word_count": self.word_count,
            "passes_minimum": self.passes_minimum,
            "score": self.score,
            "grade": self.grade,
            "checks": [c.to_dict() for c in self.checks],
            "missing_elements": list(self.missing_elements),
            "clarifying_questions": list(self.clarifying_questions),
            "warnings": list(self.warnings),
        }


def detect_language(text: str, preferred: str = "auto") -> str:
    """Detect English ('en') or Indonesian ('id') from prompt text."""
    pref = (preferred or "auto").strip().lower()
    if pref in {"en", "id"}:
        return pref
    tokens = re.findall(r"[a-zA-Z]+", text.lower())
    if not tokens:
        return "en"
    id_hits = sum(1 for tok in tokens if tok in _INDONESIAN_HINTS)
    return "id" if id_hits >= 2 or (len(tokens) <= 6 and id_hits >= 1) else "en"


def _matches_any(text: str, patterns: tuple[str, ...]) -> bool:
    return any(re.search(pat, text, flags=re.IGNORECASE) for pat in patterns)


def evaluate_prompt(
    raw_prompt: str,
    language: str = "auto",
    max_questions: int = 4,
) -> GuardrailReport:
    """Evaluate a raw prompt against Input Guardrails and compute a 0-100 readiness score."""
    cleaned = (raw_prompt or "").strip()
    words = re.findall(r"\S+", cleaned)
    word_count = len(words)
    lang = detect_language(cleaned, preferred=language)
    warnings: list[str] = []

    if not cleaned:
        warnings.append("Prompt is empty. Provide at least a clear task or goal.")
        checks = [
            GuardrailCheck(
                dimension=dim,
                present=False,
                weight=weight,
                earned=0,
                reason="Empty input.",
            )
            for dim, weight in DIMENSION_WEIGHTS.items()
        ]
        missing = list(DIMENSION_WEIGHTS.keys())
        questions = [
            _CLARIFYING_QUESTIONS[lang][dim] for dim in missing[:max_questions]
        ]
        return GuardrailReport(
            raw_prompt=raw_prompt,
            language=lang,
            word_count=0,
            passes_minimum=False,
            score=0,
            grade="insufficient",
            checks=checks,
            missing_elements=missing,
            clarifying_questions=questions,
            warnings=warnings,
        )

    if word_count < 3:
        warnings.append(
            "Prompt is very short (< 3 words); high ambiguity risk."
        )

    has_goal = _matches_any(cleaned, _GOAL_PATTERNS) or word_count >= 8
    has_context = _matches_any(cleaned, _CONTEXT_PATTERNS) or word_count >= 25
    has_constraints = _matches_any(cleaned, _CONSTRAINTS_PATTERNS)
    has_output_format = _matches_any(cleaned, _OUTPUT_FORMAT_PATTERNS)
    has_role = _matches_any(cleaned, _ROLE_PATTERNS)
    has_examples = _matches_any(cleaned, _EXAMPLES_PATTERNS)

    dimension_results: list[tuple[str, bool, str, str]] = [
        (
            "goal",
            has_goal,
            "Actionable goal or deliverable detected.",
            "No explicit action verb or clear deliverable detected.",
        ),
        (
            "context",
            has_context,
            "Background, domain, or target context detected.",
            "Missing background context, audience, or technical domain.",
        ),
        (
            "constraints",
            has_constraints,
            "Constraints, boundaries, or quality rules detected.",
            "No explicit constraints, limits, or guardrails specified.",
        ),
        (
            "output_format",
            has_output_format,
            "Expected output structure or format detected.",
            "No output format or response structure specified.",
        ),
        (
            "role",
            has_role,
            "Explicit persona or expert role detected.",
            "No expert persona/role defined.",
        ),
        (
            "examples",
            has_examples,
            "Few-shot example or sample input/output detected.",
            "No few-shot example provided.",
        ),
    ]

    checks: list[GuardrailCheck] = []
    missing_elements: list[str] = []
    score = 0

    for dim, present, ok_reason, miss_reason in dimension_results:
        weight = DIMENSION_WEIGHTS[dim]
        earned = weight if present else 0
        score += earned
        checks.append(
            GuardrailCheck(
                dimension=dim,
                present=present,
                weight=weight,
                earned=earned,
                reason=ok_reason if present else miss_reason,
            )
        )
        if not present:
            missing_elements.append(dim)

    # Minimum guardrail: must have >= 3 words and at least a goal.
    passes_minimum = word_count >= 3 and has_goal
    if not passes_minimum and word_count >= 3:
        warnings.append(
            "Minimum guardrail not met: add a clear action verb and deliverable."
        )

    if score >= 75:
        grade = "ready"
    elif score >= 45:
        grade = "needs_clarification"
    else:
        grade = "insufficient"

    questions = [
        _CLARIFYING_QUESTIONS[lang][dim]
        for dim in missing_elements[:max_questions]
    ]

    return GuardrailReport(
        raw_prompt=raw_prompt,
        language=lang,
        word_count=word_count,
        passes_minimum=passes_minimum,
        score=score,
        grade=grade,
        checks=checks,
        missing_elements=missing_elements,
        clarifying_questions=questions,
        warnings=warnings,
    )
