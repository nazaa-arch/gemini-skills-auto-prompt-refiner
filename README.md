# Gemini Skills + Auto-Prompt Refiner CLI/MCP

[![CI](https://github.com/firmansyahnaza/gemini-skills-auto-prompt-refiner/actions/workflows/ci.yml/badge.svg)](https://github.com/firmansyahnaza/gemini-skills-auto-prompt-refiner/actions/workflows/ci.yml)
[![Update](https://img.shields.io/badge/Update-2026--12--19-blue.svg)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

A zero-dependency Python 3.10+ CLI, JSON-RPC 2.0 stdio MCP server, Gemini Agent Skill (`skills/auto-prompt-refiner/SKILL.md`), and TypeScript MCP server template that combines **Gemini Skills** with an **Auto-Prompt Refiner** pipeline:

1. **Input Guardrails** — Validates minimum prompt requirements before sending to an LLM.
2. **Prompt Readiness Score (0–100)** — Evaluates 6 weighted prompt-engineering dimensions (`goal`, `context`, `constraints`, `output_format`, `role`, `examples`).
3. **Clarifying Questions** — Automatically asks concise, targeted questions in English (`en`) or Indonesian (`id`) when key elements are missing.
4. **Structured Prompt Refinement** — Paraphrases raw requests into a canonical 6-section template (**Role, Context, Goal, Constraints, Output Format, Few-Shot Examples**) with before/after score delta and unified diff.

---

## Input Guardrails & Readiness Rubric

| Dimension | Weight | What It Checks |
| :--- | :---: | :--- |
| `goal` | 30 | Actionable verb or explicit deliverable |
| `context` | 20 | Background, audience, domain, or technical stack |
| `constraints` | 20 | Limits, dependencies, style rules, or guardrails |
| `output_format` | 15 | Explicit format (Markdown sections, JSON, table, code + tests) |
| `role` | 10 | Expert persona or perspective |
| `examples` | 5 | Few-shot input/output anchor |

**Readiness Grades:**
- `ready`: Score >= 75
- `needs_clarification`: Score 45–74
- `insufficient`: Score < 45 or fails minimum guardrails (`< 3` words or missing `goal`)

---

## Built-in Presets

| Preset | Domain |
| :--- | :--- |
| `coding` | Software engineering, refactoring, debugging, unit testing |
| `academic_research` | Literature synthesis, methodology review, citation-safe analysis |
| `report` | Executive summaries, technical briefs, stakeholder memos |
| `data_analysis` | KPI diagnostics, SQL/Python analytics, cohort investigation |
| `mcp_agent` | MCP tool contracts, Gemini Skills, agentic guardrails |

Use `--preset auto` (default) to automatically detect the best preset from prompt keywords.

---

## Quick Start (Python — Zero Dependencies)

Python 3.10+ stdlib only — works immediately without `pip install`:

```bash
# 1. Check Input Guardrails & Prompt Readiness Score
python -m prompt_refiner check "buatkan api python"

# 2. Refine a raw prompt with unified diff
python -m prompt_refiner refine "Build a Python CLI for CSV validation" --preset coding --diff

# 3. Refine with explicit clarifications and JSON output
python -m prompt_refiner refine "Summarize Q4 latency" \
  --preset report \
  --context "Engineering leadership quarterly review" \
  --constraints "Max 200 words, highlight Sev-1 incidents" \
  --output-format "Markdown executive brief with risk table" \
  --json

# 4. List all presets
python -m prompt_refiner presets
```

Optional editable install to expose the `prompt-refiner` console script:

```bash
pip install -e .
prompt-refiner presets
```

---

## MCP Server Usage

### Python Stdio MCP Server (Zero Dependencies)

Start the JSON-RPC 2.0 stdio server:

```bash
python -m prompt_refiner mcp
```

Example MCP client configuration (`mcp_config.json`):

```json
{
  "mcpServers": {
    "auto-prompt-refiner": {
      "command": "python",
      "args": ["-m", "prompt_refiner", "mcp"]
    }
  }
}
```

Exposed MCP tools:
- `check_prompt_guardrails`
- `refine_prompt`
- `list_presets`
- `get_preset_template`

### TypeScript MCP Server Template (`ts/`)

```bash
cd ts
npm install
npm run build
npm start
```

---

## Gemini Agent Skill

Copy or point your Gemini CLI / Antigravity skills loader to:
- `skills/auto-prompt-refiner/SKILL.md`

---

## Running Tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT License — Copyright (c) 2026 Muhammad Naza Firmansyah. See [LICENSE](LICENSE).
