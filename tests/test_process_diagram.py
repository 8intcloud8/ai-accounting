"""Exercise each installed-guide format and its beginner instructions."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.guide.process_diagram import build


class UserGuideTests(unittest.TestCase):
    def test_each_path_delivers_its_own_prompts(self):
        for kind in ("bas", "tax", "both"):
            for entity in ("any", "company", "sole-trader"):
                for employees in (False, True):
                    with self.subTest(kind=kind, entity=entity, employees=employees):
                        guide = build(kind, entity, employees)
                        self.assertNotIn("__", guide)
                        self.assertEqual(guide.count("Set up my accounting"), 1)
                        self.assertEqual("Manage my BAS" in guide, kind != "tax")
                        self.assertEqual("Manage my tax return" in guide, kind != "bas")
                        self.assertEqual("annual tax workpaper" in guide, kind != "bas")
                        self.assertEqual("attach the payroll reports" in guide, employees and kind != "tax")
                        self.assertEqual(guide.count("<summary>"), 8 if kind == "both" else 4)

    def test_command_returns_readable_combined_guide(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "Café folder" / "guide.html"
            result = subprocess.run([sys.executable, str(ROOT / "scripts/guide/process_diagram.py"),
                                     "--kind", "both", "--out", str(out)], capture_output=True,
                                    text=True, check=True)
            self.assertEqual(json.loads(result.stdout)["path"], str(out.resolve()))
            self.assertIn("Use AI Accounting for your BAS and tax return", out.read_text(encoding="utf-8"))
