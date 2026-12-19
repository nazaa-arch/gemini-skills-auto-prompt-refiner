"""Tests for the JSON-RPC 2.0 stdio MCP server and CLI subcommands."""

from __future__ import annotations

import contextlib
import io
import json
import unittest

from prompt_refiner.cli import main as cli_main
from prompt_refiner.mcp_server import handle_request, run_stdio


class TestMcpServer(unittest.TestCase):
    def test_initialize_and_tools_list(self) -> None:
        init_resp = handle_request(
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}
        )
        self.assertIsNotNone(init_resp)
        assert init_resp is not None
        self.assertEqual(init_resp["id"], 1)
        self.assertEqual(init_resp["result"]["serverInfo"]["name"], "gemini-skills-auto-prompt-refiner")

        # Notifications return None
        notif = handle_request(
            {"jsonrpc": "2.0", "method": "notifications/initialized"}
        )
        self.assertIsNone(notif)

        list_resp = handle_request(
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}
        )
        assert list_resp is not None
        tool_names = {t["name"] for t in list_resp["result"]["tools"]}
        self.assertEqual(
            tool_names,
            {
                "check_prompt_guardrails",
                "refine_prompt",
                "list_presets",
                "get_preset_template",
            },
        )

    def test_tools_call_check_and_refine(self) -> None:
        check_resp = handle_request(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "check_prompt_guardrails",
                    "arguments": {"raw_prompt": "buatkan skrip python"},
                },
            }
        )
        assert check_resp is not None
        self.assertFalse(check_resp["result"]["isError"])
        check_payload = json.loads(check_resp["result"]["content"][0]["text"])
        self.assertEqual(check_payload["language"], "id")
        self.assertIn("score", check_payload)

        refine_resp = handle_request(
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "refine_prompt",
                    "arguments": {
                        "raw_prompt": "Design an MCP tool for PR validation",
                        "preset": "mcp_agent",
                    },
                },
            }
        )
        assert refine_resp is not None
        self.assertFalse(refine_resp["result"]["isError"])
        refine_payload = json.loads(refine_resp["result"]["content"][0]["text"])
        self.assertEqual(refine_payload["preset"], "mcp_agent")
        self.assertGreater(refine_payload["score_after"], refine_payload["score_before"])

    def test_stdio_loop_handles_multiple_requests_and_parse_error(self) -> None:
        in_lines = "\n".join(
            [
                json.dumps({"jsonrpc": "2.0", "id": 10, "method": "ping"}),
                "{invalid json",
                json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": 11,
                        "method": "tools/call",
                        "params": {"name": "list_presets", "arguments": {}},
                    }
                ),
            ]
        ) + "\n"
        out_buf = io.StringIO()
        run_stdio(io.StringIO(in_lines), out_buf)
        responses = [json.loads(line) for line in out_buf.getvalue().strip().splitlines()]
        self.assertEqual(len(responses), 3)
        self.assertEqual(responses[0]["result"], {})
        self.assertEqual(responses[1]["error"]["code"], -32700)
        presets_data = json.loads(responses[2]["result"]["content"][0]["text"])
        self.assertEqual(len(presets_data["presets"]), 5)


class TestCli(unittest.TestCase):
    def _run_cli(self, argv: list[str]) -> tuple[int, str, str]:
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = cli_main(argv)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_cli_presets_json(self) -> None:
        code, out, err = self._run_cli(["presets", "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        data = json.loads(out)
        self.assertEqual(len(data["presets"]), 5)

    def test_cli_check_json(self) -> None:
        code, out, _ = self._run_cli(["check", "Build a REST API", "--json"])
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertTrue(data["passes_minimum"])
        self.assertIn("clarifying_questions", data)

    def test_cli_refine_text_with_diff(self) -> None:
        code, out, _ = self._run_cli(
            ["refine", "Build a Python CSV parser", "--preset", "coding", "--diff"]
        )
        self.assertEqual(code, 0)
        self.assertIn("## Role", out)
        self.assertIn("--- Unified Diff ---", out)

    def test_cli_refine_empty_returns_exit_2(self) -> None:
        code, _, err = self._run_cli(["refine"])
        self.assertEqual(code, 2)
        self.assertIn("cannot be empty", err)


if __name__ == "__main__":
    unittest.main()
