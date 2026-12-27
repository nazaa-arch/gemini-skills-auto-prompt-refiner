# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-27 (`update`)

### Stable Release
- Promoted to stable `v1.0.0` release.

## [0.1.0] - 2026-12-19

### Added
- Zero-dependency Python 3.10+ core package `prompt_refiner`:
  - `guardrails.py`: Input Guardrails validator, 0-100 prompt readiness scorer, bilingual (`en`/`id`) missing-element clarifier.
  - `templates.py`: Structured prompt presets for `coding`, `academic_research`, `report`, `data_analysis`, and `mcp_agent` with auto-detection.
  - `refiner.py`: Raw-to-structured prompt optimizer generating Role, Context, Goal, Constraints, Output Format, and Few-Shot sections with before/after readiness score and unified diff.
  - `mcp_server.py`: JSON-RPC 2.0 stdio MCP server exposing `check_prompt_guardrails`, `refine_prompt`, `list_presets`, and `get_preset_template`.
  - `cli.py`: Command-line interface (`check`, `refine`, `presets`, `mcp`).
- Gemini Agent Skill definition at `skills/auto-prompt-refiner/SKILL.md`.
- TypeScript MCP server template in `ts/` (`package.json`, `tsconfig.json`, `src/index.ts`).
- Comprehensive `unittest` suite covering guardrails, presets, prompt refinement, diffing, CLI, and MCP JSON-RPC protocol.
- GitHub Actions CI workflow testing Python 3.11 and 3.13.
