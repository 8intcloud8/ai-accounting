"""The Xero MCP server always starts, and says what to do when Xero is not ready."""
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import xero_auth  # noqa: E402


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
        with tempfile.TemporaryDirectory() as temp, patch.object(xero_auth, "ROOT", Path(temp)), \
                patch.object(xero_auth, "serve_not_ready", return_value=0) as not_ready:
            self.assertEqual(0, xero_auth.run_server(None))
        self.assertIn("not connected", not_ready.call_args.args[0])

    def test_serve_with_no_organisation_says_so(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(xero_auth, "ROOT", Path(temp)), \
                patch.object(xero_auth, "organisations_missing", return_value=True), \
                patch.object(xero_auth, "serve_not_ready", return_value=0) as not_ready:
            (Path(temp) / "state.json").write_text("{}")
            xero_auth.run_server(None)
        self.assertIn("No Xero organisation", not_ready.call_args.args[0])

    def test_status_without_sign_in(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(xero_auth, "ROOT", Path(temp)):
            self.assertEqual({"signed_in": False, "organisations": []}, xero_auth.status())

    def test_status_names_organisations(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(xero_auth, "ROOT", Path(temp)), \
                patch.object(xero_auth, "refresh_access", return_value={"access_token": "x"}), \
                patch.object(xero_auth, "request", return_value=[{"tenantName": "Demo Co"}]):
            (Path(temp) / "state.json").write_text("{}")
            self.assertEqual(["Demo Co"], xero_auth.status()["organisations"])

    def test_organisation_check_ignores_network_failure(self):
        with patch.object(xero_auth, "refresh_access", side_effect=RuntimeError("offline")):
            self.assertFalse(xero_auth.organisations_missing())


if __name__ == "__main__":
    unittest.main()
