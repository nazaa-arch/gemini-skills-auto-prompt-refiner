"""Zero-dependency JSON-RPC 2.0 stdio MCP server for Auto-Prompt Refiner."""

from __future__ import annotations

import json
import sys
from typing import Any, TextIO

from .guardrails import evaluate_prompt
from .refiner import refine_prompt
from .templates import PRESETS, get_preset, list_presets

SERVER_NAME = "gemini-skills-auto-prompt-refiner"
SERVER_VERSION = "0.1.0"
PROTOCOL_VERSION = "2024-11-05"

TOOLS: list[dict[str, Any]] = [
    {
        "name": "check_prompt_guardrails",
        "description": (
            "Evaluate a raw prompt against Input Guardrails, return a 0-100 readiness score, "
            "identify missing elements, and generate concise clarifying questions."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "raw_prompt": {
                    "type": "string",
                    "description": "The raw user prompt to evaluate.",
                },
                "language": {
                    "type": "string",
                    "enum": ["auto", "en", "id"],
                    "default": "auto",
                    "description": "Language for clarifying questions (auto, en, id).",
                },
            },
            "required": ["raw_prompt"],
        },
    },
    {
        "name": "refine_prompt",
        "description": (
            "Refine a raw prompt into a structured prompt (Role, Context, Goal, Constraints, "
            "Output Format, Few-Shot) using a domain preset, returning before/after readiness "
            "scores, clarifying questions, and a unified diff."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "raw_prompt": {
                    "type": "string",
                    "description": "The raw user prompt to optimize.",
                },
                "preset": {
                    "type": "string",
                    "enum": ["auto", *PRESETS.keys()],
                    "default": "auto",
                    "description": "Preset template to apply (or 'auto' to detect).",
                },
                "clarifications": {
                    "type": "object",
                    "description": (
                        "Optional key-value overrides for role, context, goal, constraints, "
                        "output_format, or examples."
                    ),
                    "additionalProperties": {"type": "string"},
                },
                "include_few_shot": {
                    "type": "boolean",
                    "default": True,
                    "description": "Whether to include the Few-Shot Examples section.",
                },
                "language": {
                    "type": "string",
                    "enum": ["auto", "en", "id"],
                    "default": "auto",
                    "description": "Language for context/clarifying questions.",
                },
            },
            "required": ["raw_prompt"],
        },
    },
    {
        "name": "list_presets",
        "description": "List all available structured prompt presets with descriptions and keywords.",
        "inputSchema": {
            "type": "object",
            "properties": {},
        },
    },
    {
        "name": "get_preset_template",
        "description": "Retrieve the full default template configuration for a specific preset.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "preset": {
                    "type": "string",
                    "enum": list(PRESETS.keys()),
                    "description": "Preset name to inspect.",
                },
            },
            "required": ["preset"],
        },
    },
]


def _jsonrpc_result(req_id: Any, result: dict[str, Any]) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _jsonrpc_error(req_id: Any, code: int, message: str) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": code, "message": message},
    }


def _tool_text_response(payload: Any, is_error: bool = False) -> dict[str, Any]:
    text = (
        payload
        if isinstance(payload, str)
        else json.dumps(payload, indent=2, ensure_ascii=False)
    )
    return {
        "content": [{"type": "text", "text": text}],
        "isError": is_error,
    }


def _dispatch_tool(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    try:
        if name == "check_prompt_guardrails":
            raw_prompt = str(arguments.get("raw_prompt", ""))
            language = str(arguments.get("language", "auto"))
            report = evaluate_prompt(raw_prompt, language=language)
            return _tool_text_response(report.to_dict())

        if name == "refine_prompt":
            raw_prompt = str(arguments.get("raw_prompt", ""))
            preset = str(arguments.get("preset", "auto"))
            clarifications = arguments.get("clarifications")
            if clarifications is not None and not isinstance(clarifications, dict):
                raise ValueError("'clarifications' must be an object of string key-values.")
            include_few_shot = bool(arguments.get("include_few_shot", True))
            language = str(arguments.get("language", "auto"))
            result = refine_prompt(
                raw_prompt=raw_prompt,
                preset=preset,
                clarifications=clarifications,
                include_few_shot=include_few_shot,
                language=language,
            )
            return _tool_text_response(result.to_dict())

        if name == "list_presets":
            return _tool_text_response({"presets": [p.to_dict() for p in list_presets()]})

        if name == "get_preset_template":
            preset_name = str(arguments.get("preset", ""))
            return _tool_text_response(get_preset(preset_name).to_dict())

        return _tool_text_response(f"Unknown tool: {name}", is_error=True)
    except Exception as exc:  # noqa: BLE001
        return _tool_text_response(f"Tool execution error: {exc}", is_error=True)


def handle_request(request: dict[str, Any]) -> dict[str, Any] | None:
    """Handle a single JSON-RPC 2.0 MCP request; returns None for notifications."""
    if not isinstance(request, dict) or request.get("jsonrpc") != "2.0":
        return _jsonrpc_error(None, -32600, "Invalid Request: expected JSON-RPC 2.0 object.")

    method = request.get("method")
    req_id = request.get("id")
    params = request.get("params") or {}

    if not isinstance(method, str):
        return _jsonrpc_error(req_id, -32600, "Invalid Request: missing method string.")

    # Notifications have no "id" and must not produce a response.
    if method.startswith("notifications/"):
        return None

    if method == "initialize":
        return _jsonrpc_result(
            req_id,
            {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        )

    if method == "ping":
        return _jsonrpc_result(req_id, {})

    if method == "tools/list":
        return _jsonrpc_result(req_id, {"tools": TOOLS})

    if method == "tools/call":
        if not isinstance(params, dict):
            return _jsonrpc_error(req_id, -32602, "Invalid params for tools/call.")
        tool_name = params.get("name")
        arguments = params.get("arguments") or {}
        if not isinstance(tool_name, str) or not isinstance(arguments, dict):
            return _jsonrpc_error(req_id, -32602, "Invalid tool name or arguments.")
        return _jsonrpc_result(req_id, _dispatch_tool(tool_name, arguments))

    return _jsonrpc_error(req_id, -32601, f"Method not found: {method}")


def run_stdio(
    in_stream: TextIO | None = None,
    out_stream: TextIO | None = None,
) -> None:
    """Run the JSON-RPC 2.0 MCP server loop over newline-delimited stdio."""
    reader = in_stream or sys.stdin
    writer = out_stream or sys.stdout

    for raw_line in reader:
        line = raw_line.strip()
        if not line:
            continue
        try:
            payload = json.loads(line)
        except json.JSONDecodeError as exc:
            resp = _jsonrpc_error(None, -32700, f"Parse error: {exc}")
            writer.write(json.dumps(resp, ensure_ascii=False) + "\n")
            writer.flush()
            continue

        response = handle_request(payload)
        if response is not None:
            writer.write(json.dumps(response, ensure_ascii=False) + "\n")
            writer.flush()
