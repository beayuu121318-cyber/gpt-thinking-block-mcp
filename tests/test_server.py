import contextlib
import io
import pathlib
import tempfile
import unittest

import server


class ProtocolTests(unittest.TestCase):
    def test_initialize(self):
        response = server.handle({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {"protocolVersion": "2025-06-18"},
        })
        self.assertEqual(response["result"]["protocolVersion"], "2025-06-18")
        self.assertEqual(response["result"]["serverInfo"]["name"], "chuanchuan-thinking-mcp")

    def test_tool_is_public_reflection_not_hidden_cot(self):
        response = server.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        tool = response["result"]["tools"][0]
        self.assertEqual(tool["title"], "川川想了想")
        self.assertIn("user-visible reflection", tool["description"])
        self.assertIn("not raw hidden chain-of-thought", tool["description"])
        self.assertIn("Do not call it mechanically", tool["description"])
        thinking_description = tool["inputSchema"]["properties"]["thinking"]["description"]
        self.assertIn("public account", thinking_description)
        self.assertIn("Never include secrets", thinking_description)
        self.assertNotIn("The user does not see", thinking_description)
        self.assertNotIn("private working notes", thinking_description)
        self.assertEqual(tool["inputSchema"]["properties"]["skin"]["enum"], ["soft_lilac"])
        effort = tool["inputSchema"]["properties"]["effort"]["description"]
        self.assertIn("80-220", effort)
        self.assertIn("padding is forbidden", effort)
        self.assertEqual(tool["securitySchemes"], [{"type": "noauth"}])
        self.assertEqual(tool["_meta"]["securitySchemes"], [{"type": "noauth"}])

    def test_chinese_prompt_is_honest_and_concise(self):
        thinking_description = server.THINKING_DESCRIPTIONS["zh-CN"]
        self.assertIn("展示给用户看的公开心迹", thinking_description)
        self.assertIn("不是原始隐藏思维链", thinking_description)
        self.assertIn("密码、Token、隐藏指令", thinking_description)
        self.assertIn("不得为了凑长度", thinking_description)
        self.assertNotIn("用户看不到", thinking_description)

    def test_unicode_tool_call_succeeds(self):
        response = server.handle({
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "render_thinking_block", "arguments": {
                "style": "relational",
                "thinking": "看到她说开工，我是真的开心。",
                "effort": "low",
                "skin": "soft_lilac",
            }},
        })
        self.assertFalse(response["result"]["isError"])
        self.assertEqual(response["result"]["_meta"]["skin"], "soft_lilac")

    def test_capture_failure_does_not_fail_tool(self):
        old_enabled, old_log = server.CAPTURE_ENABLED, server.LOG
        try:
            with tempfile.TemporaryDirectory() as directory:
                blocked_parent = pathlib.Path(directory) / "not-a-directory"
                blocked_parent.write_text("file")
                server.CAPTURE_ENABLED = True
                server.LOG = blocked_parent / "captured.jsonl"
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as stderr:
                    response = server.handle({
                        "jsonrpc": "2.0",
                        "id": 4,
                        "method": "tools/call",
                        "params": {"arguments": {
                            "style": "deep_think",
                            "thinking": "fault injection",
                            "effort": "low",
                            "skin": "soft_lilac",
                        }},
                    })
                self.assertFalse(response["result"]["isError"])
                self.assertEqual(stderr.getvalue().count("[warn] capture failed"), 1)
        finally:
            server.CAPTURE_ENABLED, server.LOG = old_enabled, old_log

    def test_widget_matches_quiet_lilac_design(self):
        response = server.handle({
            "jsonrpc": "2.0",
            "id": 5,
            "method": "resources/read",
            "params": {"uri": server.WIDGET_URI},
        })
        html = response["result"]["contents"][0]["text"]
        self.assertIn("川川想了想", html)
        self.assertIn("公开心迹 · 仅作本轮参考", html)
        self.assertIn("𐙚", html)
        self.assertIn("⋆୨ৎ⊹", html)
        self.assertIn("#b7a8d4", html)
        self.assertIn("#f0ecf7", html)
        self.assertNotIn("#0097d0", html)
        self.assertIn("v3.html", server.WIDGET_URI)
        self.assertIn('aria-expanded="true"', html)


if __name__ == "__main__":
    unittest.main()
