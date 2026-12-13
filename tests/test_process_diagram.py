"""The beginner BAS/tax walkthrough: every variant builds, names real skills and is safe HTML."""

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


def steps_of(kind, entity, employees):
    return pd.bas_steps(entity, employees) if kind == "bas" else pd.tax_steps(entity)


class ProcessDiagramTests(unittest.TestCase):
    def test_every_variant_builds_a_complete_fragment(self):
        for kind, entity, employees in VARIANTS:
            with self.subTest(kind=kind, entity=entity, employees=employees):
                fragment, table = pd.build(kind, entity, employees)
                self.assertNotIn("__", fragment)
                self.assertTrue(fragment.startswith(f"<section id=\"process-{kind}"))
                self.assertNotIn("<html", fragment)
                self.assertEqual(fragment.count('<li><button type="button"'), table.count("\n") - 1)
                self.assertIn("prefers-reduced-motion", fragment)

    def test_each_step_says_who_does_what_and_what_to_type(self):
        for kind, entity, employees in VARIANTS:
            for s in steps_of(kind, entity, employees):
                for field in ("ai", "you", "need"):
                    self.assertTrue(s[field].strip(), f"{kind} {s['label']} has no {field}")
                if s["who"] != "you":
                    self.assertTrue(s["say"], f"{kind} {s['label']} has nothing to type")

    def test_card_hooks_do_not_clash_with_step_data(self):
        fragment = pd.build("bas", "company", True)[0]
        for hook in ("data-card-title", "data-card-who", "data-card-say"):
            self.assertEqual(fragment.count(hook + ">") + fragment.count(hook + '"') + fragment.count(hook + "]"), 2)

    def test_sums_add_up(self):
        (_, charged), (_, paid), (_, owed) = pd.BAS_SUM["terms"]
        self.assertEqual((charged, paid, owed), (11000 // 11, 3300 // 11, charged - paid))
        (_, income), (_, costs), (_, profit) = pd.TAX_SUM["terms"]
        self.assertEqual(profit, income - costs)

    def test_wages_step_only_with_employees(self):
        self.assertNotIn("Wages", pd.build("bas", "company", False)[1])
        self.assertIn("Add my payroll", pd.build("bas", "company", True)[1])

    def test_steps_name_real_skills(self):
        for kind, entity, employees in VARIANTS:
            steps_of(kind, entity, employees)
        for label, skill in pd.SKILL_OF.items():
            self.assertTrue((ROOT / "skills" / skill / "SKILL.md").is_file(), f"{label}: {skill}")

    def test_lodging_is_left_to_the_user(self):
        for kind, entity, _ in VARIANTS:
            last_ai = [s for s in steps_of(kind, entity, False) if s["label"].startswith("Lodge")][0]
            self.assertIn("never lodges", last_ai["ai"])
            self.assertIsNone(last_ai["say"])

    def test_shortcut_and_first_step(self):
        self.assertIn('data-send="Manage my BAS"', pd.build("bas", "sole-trader", False)[0])
        self.assertIn('data-send="Manage my tax return"', pd.build("tax", "sole-trader", False)[0])
        self.assertIn("show(1);", pd.build("bas", "sole-trader", False, set_up=True)[0])
        self.assertIn("show(0);", pd.build("bas", "sole-trader", False)[0])

    def test_command_writes_file_and_prints_chat_steps(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "Café folder" / "bas-process.html"
            result = subprocess.run([sys.executable, str(ROOT / "scripts/guide/process_diagram.py"),
                                     "--kind", "bas", "--out", str(out)],
                                    capture_output=True, text=True, encoding="utf-8", check=True)
            data = json.loads(result.stdout)
            self.assertTrue(out.is_file())
            self.assertIn("| 1 | **Set up** | Answer 3 questions. | Set up my accounting |", data["chat_steps"])
            self.assertIn("Due 28 February", out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
