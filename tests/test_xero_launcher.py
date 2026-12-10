"""The Xero MCP server always starts, and says what to do when Xero is not ready."""
import asyncio
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.xero import xero_auth  # noqa: E402


def talk(reason, *messages):
    out = io.StringIO()
    xero_auth.serve_not_ready(reason, io.StringIO("".join(json.dumps(m) + "\n" for m in messages)), out)
    return [json.loads(line) for line in out.getvalue().splitlines()]


class NotReadyServerTests(unittest.TestCase):
    def test_lists_one_status_tool_and_explains_on_call(self):
        replies = talk("Say set up Xero.",
                       {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                       {"jsonrpc": "2.0", "method": "notifications/initialized"},
                       {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                       {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "xero_status"}})
        self.assertEqual([1, 2, 3], [r["id"] for r in replies])
        self.assertEqual(["xero_status"], [t["name"] for t in replies[1]["result"]["tools"]])
        self.assertTrue(replies[2]["result"]["isError"])
        self.assertIn("set up Xero", replies[2]["result"]["content"][0]["text"])

    def test_serve_without_sign_in_uses_status_server(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(xero_auth, "ROOT", Path(temp)), patch.object(xero_auth, "LEGACY", Path(temp) / "shared"), \
                patch.object(xero_auth, "serve_not_ready", return_value=0) as not_ready:
            self.assertEqual(0, xero_auth.run_server(None))
        self.assertIn("not connected", not_ready.call_args.args[0])

    def test_serve_with_no_organisation_says_so(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(xero_auth, "ROOT", Path(temp)), patch.object(xero_auth, "LEGACY", Path(temp) / "shared"), \
                patch.object(xero_auth.shutil, "which", return_value="/test/runtime"), \
                patch.object(xero_auth, "status", return_value={"signed_in": True, "organisations": []}), \
                patch.object(xero_auth, "serve_not_ready", return_value=0) as not_ready:
            (Path(temp) / "state.json").write_text("{}")
            xero_auth.run_server(None)
        self.assertIn("No Xero organisation", not_ready.call_args.args[0])

    def test_status_without_sign_in(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(xero_auth, "ROOT", Path(temp)), patch.object(xero_auth, "LEGACY", Path(temp) / "shared"):
            self.assertEqual({"app_configured": False, "legacy_web_app": False,
                              "signed_in": False, "organisations": []}, xero_auth.status())

    def test_status_names_organisations(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(xero_auth, "ROOT", Path(temp)), patch.object(xero_auth, "LEGACY", Path(temp) / "shared"), \
                patch.object(xero_auth, "refresh_access", return_value={"access_token": "x"}), \
                patch.object(xero_auth, "request", return_value=[{"tenantName": "Demo Co"}]):
            (Path(temp) / "state.json").write_text('{"XERO_CLIENT_ID":"app","refresh_token":"saved"}')
            self.assertEqual(["Demo Co"], xero_auth.status()["organisations"])

    def test_serve_reports_local_sign_in_failure_without_starting_node(self):
        for reason in ("Another Xero authorization or refresh is running.", "Xero network request failed."):
            with self.subTest(reason=reason), patch.object(xero_auth, "connected", return_value=True), \
                    patch.object(xero_auth.shutil, "which", return_value="/test/runtime"), \
                    patch.object(xero_auth, "status", side_effect=RuntimeError(reason)), \
                    patch.object(xero_auth, "serve_not_ready", return_value=0) as not_ready, \
                    patch.object(xero_auth.subprocess, "call") as start_node:
                self.assertEqual(0, xero_auth.run_server(None))
                self.assertIn(reason, not_ready.call_args.args[0])
                start_node.assert_not_called()

    def test_verify_uses_local_mcp_and_keeps_only_organisation_name(self):
        stdin = Mock(drain=AsyncMock())
        replies = [
            {"id": 1, "result": {}},
            {"id": 2, "result": {"tools": [{"name": "list-organisation-details"}]}},
            {"id": 3, "result": {"content": [{"text": "Name: Demo Co\nAddress: private"}]}},
        ]
        server = Mock(stdin=stdin, stdout=Mock(readline=AsyncMock(
            side_effect=[json.dumps(reply).encode() for reply in replies]
        )), wait=AsyncMock())
        with patch.object(xero_auth.asyncio, "create_subprocess_exec", return_value=server) as spawn:
            self.assertEqual({"organisation": "Demo Co"}, asyncio.run(xero_auth.verify()))
        self.assertEqual("serve", spawn.call_args.args[-1])
        request = json.loads(stdin.write.call_args.args[0])
        self.assertEqual("list-organisation-details", request["params"]["name"])
        stdin.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
