"""The beginner process diagram: every variant builds, names real skills and is safe HTML."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.guide import process_diagram as pd

VARIANTS = [(kind, entity, employees) for kind in ("bas", "tax")
            for entity in ("sole-trader", "company") for employees in (False, True)]


class ProcessDiagramTests(unittest.TestCase):
    def test_every_variant_builds_a_complete_fragment(self):
        for kind, entity, employees in VARIANTS:
            with self.subTest(kind=kind, entity=entity, employees=employees):
                fragment, table = pd.build(kind, entity, employees)
                self.assertNotIn("__", fragment.replace("__proto__", ""))
                self.assertTrue(fragment.startswith(f"<section id=\"process-{kind}"))
                self.assertNotIn("<html", fragment)
                steps = fragment.count('<li><button type="button" class="btn"')
                self.assertEqual(steps, table.count("\n") - 1)
                self.assertIn("prefers-reduced-motion", fragment)

    def test_each_step_explains_what_why_need_get_and_your_part(self):
        for kind, entity, employees in VARIANTS:
            steps = (pd.bas_steps(entity, employees) if kind == "bas" else pd.tax_steps(entity))
            for s in steps:
                for field in ("what", "why", "need", "get", "part"):
                    self.assertTrue(s[field].strip(), f"{kind} {s['label']} has no {field}")
            fragment = pd.build(kind, entity, employees)[0]
            for label in ("What happens", "Why it matters", "You need", "You get", "Your part"):
                self.assertIn(f"<dt>{label}</dt>", fragment)
            self.assertIn('aria-label="Worked example"', fragment)

    def test_bas_example_adds_up(self):
        (_, gst_sales, _), (_, gst_buys, _), (_, net, _) = pd.BAS_EXAMPLE["rows"]
        self.assertEqual((gst_sales, gst_buys, net), (11000 // 11, 3300 // 11, gst_sales - gst_buys))
        (_, income, _), (_, costs, _), (_, profit, _) = pd.TAX_EXAMPLE["rows"]
        self.assertEqual(profit, income - costs)

    def test_wages_step_only_with_employees(self):
        self.assertNotIn("Wages", pd.build("bas", "company", False)[1])
        self.assertIn("W2", pd.build("bas", "company", True)[1])

    def test_steps_name_real_skills(self):
        pd.build("bas", "company", True)
        pd.build("tax", "company", False)
        for label, skill in pd.SKILL_OF.items():
            self.assertTrue((ROOT / "skills" / skill / "SKILL.md").is_file(), f"{label}: {skill}")

    def test_lodging_is_left_to_the_user(self):
        for kind, entity, _ in VARIANTS:
            table = pd.build(kind, entity, False)[1]
            self.assertIn("AI Accounting never lodges", table)

    def test_start_button_matches_setup_state(self):
        self.assertIn("Set up my accounting", pd.build("bas", "sole-trader", False)[0])
        self.assertIn("Manage my tax return", pd.build("tax", "sole-trader", False, set_up=True)[0])

    def test_command_writes_file_and_prints_chat_steps(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "Café folder" / "bas-process.html"
            result = subprocess.run([sys.executable, str(ROOT / "scripts/guide/process_diagram.py"),
                                     "--kind", "bas", "--out", str(out)],
                                    capture_output=True, text=True, encoding="utf-8", check=True)
            data = json.loads(result.stdout)
            self.assertTrue(out.is_file())
            self.assertIn("| 1 | **Set up** |", data["chat_steps"])
            self.assertIn("Due 28 February", out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
