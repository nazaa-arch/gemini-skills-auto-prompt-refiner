---
name: auto-prompt-refiner
description: >
  Validate raw prompts with Input Guardrails, compute a 0-100 prompt readiness score,
  ask concise clarifying questions for missing elements, and refine raw requests into a
  structured prompt template (Role, Context, Goal, Constraints, Output Format, Few-Shot)
  using presets for coding, academic_research, report, data_analysis, and mcp_agent.
---

# Auto-Prompt Refiner Skill

Use this Gemini Agent Skill whenever a user provides an ambiguous, underspecified, or raw prompt and wants it optimized before execution—or when enforcing Input Guardrails in an agentic workflow.

## Workflow

1. **Run Input Guardrails (`check_prompt_guardrails`)**
   - Inspect the raw prompt across 6 weighted dimensions (total = 100):
     - `goal` (30): clear action verb and deliverable
     - `context` (20): background, audience, domain, or stack
     - `constraints` (20): limits, rules, dependencies, or style boundaries
     - `output_format` (15): expected structure (Markdown, JSON, table, code + tests)
     - `role` (10): explicit persona / expertise
     - `examples` (5): few-shot input/output anchor
   - Classify readiness grade:
     - `ready` (score >= 75)
     - `needs_clarification` (45–74)
     - `insufficient` (< 45 or fails minimum guardrails)

2. **Ask Brief Clarifying Questions (When Needed)**
   - If `passes_minimum` is `false` or `score < 75`, present at most 3–4 concise clarifying questions targeting only the missing dimensions.
   - Match the user's language (`en` or `id`).

3. **Select a Domain Preset**
   - Use `auto` detection or pick explicitly from:
     - `coding`: software engineering, refactoring, debugging, unit tests
     - `academic_research`: literature synthesis, methodology, citation-safe analysis
     - `report`: executive summaries, technical briefs, decision memos
     - `data_analysis`: KPI diagnostics, SQL/Python analytics, cohort analysis
     - `mcp_agent`: MCP tool contracts, Gemini Skills, agent guardrails

4. **Refine into Structured Prompt (`refine_prompt`)**
   - Paraphrase the raw request and any user clarifications into the canonical 6-section Markdown template:
     - `## Role`
     - `## Context`
     - `## Goal`
     - `## Constraints`
     - `## Output Format`
     - `## Few-Shot Examples` (optional via `include_few_shot`)
   - Report the before/after readiness score (`score_before -> score_after`) and unified diff.

## Tool & CLI Usage

### MCP Tools
- `check_prompt_guardrails({ raw_prompt, language })`
- `refine_prompt({ raw_prompt, preset, clarifications, include_few_shot, language })`
- `list_presets({})`
- `get_preset_template({ preset })`

### CLI Commands
```bash
# Score a raw prompt and get clarifying questions
python -m prompt_refiner check "buatkan api python"

# Refine with auto-detected preset and unified diff
python -m prompt_refiner refine "buatkan api python" --preset coding --diff

# Start the zero-dependency JSON-RPC 2.0 stdio MCP server
python -m prompt_refiner mcp
```
