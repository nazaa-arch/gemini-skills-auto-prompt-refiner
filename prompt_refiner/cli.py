"""Command-line interface for Gemini Skills + Auto-Prompt Refiner."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Sequence

from .guardrails import evaluate_prompt
from .mcp_server import run_stdio
from .refiner import refine_prompt
from .templates import PRESETS, list_presets


def _read_prompt_arg(prompt_parts: list[str], use_stdin: bool) -> str:
    if use_stdin:
        return sys.stdin.read().strip()
    return " ".join(prompt_parts).strip()


def _format_guardrail_text(report_dict: dict) -> str:
    lines = [
        f"Prompt Readiness Score: {report_dict['score']}/100 ({report_dict['grade']})",
        f"Passes Minimum Guardrails: {report_dict['passes_minimum']}",
        f"Detected Language: {report_dict['language']} | Words: {report_dict['word_count']}",
        "",
        "Checks:",
    ]
    for check in report_dict["checks"]:
        mark = "[PASS]" if check["present"] else "[MISS]"
        lines.append(
            f"  {mark} {check['dimension']:<14} ({check['earned']:>2}/{check['weight']:>2}) - {check['reason']}"
        )
    if report_dict["warnings"]:
        lines.append("")
        lines.append("Warnings:")
        for w in report_dict["warnings"]:
            lines.append(f"  - {w}")
    if report_dict["clarifying_questions"]:
        lines.append("")
        lines.append("Clarifying Questions:")
        for idx, q in enumerate(report_dict["clarifying_questions"], start=1):
            lines.append(f"  {idx}. {q}")
    return "\n".join(lines)


def _format_refine_text(result_dict: dict, show_diff: bool) -> str:
    lines = [
        f"Preset: {result_dict['preset']} | Language: {result_dict['language']}",
        (
            f"Readiness Score: {result_dict['score_before']}/100 -> "
            f"{result_dict['score_after']}/100 (+{result_dict['score_delta']})"
        ),
        f"Needs Clarification: {result_dict['needs_clarification']}",
    ]
    if result_dict["clarifying_questions"]:
        lines.append("")
        lines.append("Suggested Clarifying Questions:")
        for idx, q in enumerate(result_dict["clarifying_questions"], start=1):
            lines.append(f"  {idx}. {q}")
    lines.append("")
    lines.append("--- Refined Prompt ---")
    lines.append(result_dict["refined_prompt"].rstrip())
    if show_diff and result_dict["unified_diff"]:
        lines.append("")
        lines.append("--- Unified Diff ---")
        lines.append(result_dict["unified_diff"])
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="prompt-refiner",
        description="Gemini Skills + Auto-Prompt Refiner CLI & MCP Server",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # check subcommand
    p_check = sub.add_parser(
        "check",
        help="Run Input Guardrails and compute prompt readiness score.",
    )
    p_check.add_argument("prompt", nargs="*", help="Raw prompt text.")
    p_check.add_argument("--stdin", action="store_true", help="Read raw prompt from stdin.")
    p_check.add_argument(
        "--language",
        choices=["auto", "en", "id"],
        default="auto",
        help="Language for clarifying questions.",
    )
    p_check.add_argument("--json", action="store_true", help="Emit JSON output.")

    # refine subcommand
    p_refine = sub.add_parser(
        "refine",
        help="Refine a raw prompt into a structured prompt template.",
    )
    p_refine.add_argument("prompt", nargs="*", help="Raw prompt text.")
    p_refine.add_argument("--stdin", action="store_true", help="Read raw prompt from stdin.")
    p_refine.add_argument(
        "--preset",
        choices=["auto", *PRESETS.keys()],
        default="auto",
        help="Domain preset (default: auto).",
    )
    p_refine.add_argument("--role", default=None, help="Optional custom Role override.")
    p_refine.add_argument("--context", default=None, help="Optional Context clarification.")
    p_refine.add_argument("--constraints", default=None, help="Optional Constraints clarification.")
    p_refine.add_argument(
        "--output-format",
        dest="output_format",
        default=None,
        help="Optional Output Format clarification.",
    )
    p_refine.add_argument(
        "--no-few-shot",
        action="store_true",
        help="Omit the Few-Shot Examples section.",
    )
    p_refine.add_argument(
        "--language",
        choices=["auto", "en", "id"],
        default="auto",
        help="Language for context and clarifying questions.",
    )
    p_refine.add_argument("--diff", action="store_true", help="Include unified diff in text output.")
    p_refine.add_argument("--json", action="store_true", help="Emit JSON output.")

    # presets subcommand
    p_presets = sub.add_parser("presets", help="List available prompt presets.")
    p_presets.add_argument("--json", action="store_true", help="Emit JSON output.")

    # mcp subcommand
    sub.add_parser("mcp", help="Start the JSON-RPC 2.0 stdio MCP server.")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "mcp":
        run_stdio()
        return 0

    if args.command == "presets":
        presets = [p.to_dict() for p in list_presets()]
        if args.json:
            print(json.dumps({"presets": presets}, indent=2, ensure_ascii=False))
        else:
            for p in presets:
                print(f"- {p['name']}: {p['title']} — {p['description']}")
        return 0

    if args.command == "check":
        raw_prompt = _read_prompt_arg(args.prompt, args.stdin)
        report = evaluate_prompt(raw_prompt, language=args.language)
        data = report.to_dict()
        if args.json:
            print(json.dumps(data, indent=2, ensure_ascii=False))
        else:
            print(_format_guardrail_text(data))
        return 0

    if args.command == "refine":
        raw_prompt = _read_prompt_arg(args.prompt, args.stdin)
        if not raw_prompt:
            print("Error: raw prompt cannot be empty.", file=sys.stderr)
            return 2
        clarifications = {
            k: v
            for k, v in {
                "role": args.role,
                "context": args.context,
                "constraints": args.constraints,
                "output_format": args.output_format,
            }.items()
            if v
        }
        result = refine_prompt(
            raw_prompt=raw_prompt,
            preset=args.preset,
            clarifications=clarifications or None,
            include_few_shot=not args.no_few_shot,
            language=args.language,
        )
        data = result.to_dict()
        if args.json:
            print(json.dumps(data, indent=2, ensure_ascii=False))
        else:
            print(_format_refine_text(data, show_diff=args.diff))
        return 0

    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
