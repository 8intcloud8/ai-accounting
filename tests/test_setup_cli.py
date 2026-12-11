"""Run setup exactly as the skill does: a fresh process, an absolute path that does not exist yet."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SetupCliTests(unittest.TestCase):
    def test_new_workspace_with_spaces_is_created_from_nothing(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            workspace = root / "OneDrive - Apple Pty" / "apple books"
            profile = root / "profile.json"
            profile.write_text(json.dumps({"business_id": "apple", "legal_name": "Apple", "entity_type": "sole_trader",
                                           "gst_registered": None, "gst_basis": "unknown"}), encoding="utf-8")
            env = dict(os.environ, CODEX_HOME=str(root / "codex home"))
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts/ledger/accounting_store.py"), "--db",
                 str(workspace / "db" / "accounting.db"), "setup-accounting", "--request", str(profile)],
                capture_output=True, text=True, env=env, cwd=root)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(json.loads(result.stdout)["configured"])
            for folder in ("db", "bankstatements", "invoices", "output"):
                self.assertTrue((workspace / folder).is_dir(), folder)
            registry = json.loads((root / "codex home" / "accounting-workspaces.json").read_text(encoding="utf-8"))
            self.assertIn(str(workspace.resolve()), registry["workspaces"])


if __name__ == "__main__":
    unittest.main()
