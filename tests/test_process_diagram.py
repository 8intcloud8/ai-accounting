"""The beginner BAS/tax story: every variant builds, names real skills and is safe HTML."""

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.guide import process_diagram as pd
from scripts.guide import process_scenes as sc

VARIANTS = [(kind, entity, employees) for kind in ("bas", "tax")
            for entity in ("any", "sole-trader", "company") for employees in (False, True)]


class ProcessStoryTests(unittest.TestCase):
    def test_every_variant_builds_a_complete_fragment(self):
        for kind, entity, employees in VARIANTS:
            with self.subTest(kind=kind, entity=entity, employees=employees):
                fragment, steps = pd.build(kind, entity, employees)
                self.assertNotIn("__", fragment)
                self.assertTrue(fragment.startswith(f"<section id=\"process-{kind}"))
                self.assertNotIn("<html", fragment)
                scenes = fragment.count('class="pd-scene"')
                self.assertEqual(scenes, len(steps) + 1)  # the idea, then one scene per step
                self.assertEqual(fragment.count('class="pd-bar '), scenes)
                self.assertIn("prefers-reduced-motion", fragment)
                self.assertIn("example figures", fragment)

    def test_every_step_has_a_scene_and_says_what_to_type(self):
        for kind, entity, employees in VARIANTS:
            for step, scene in pd.story(kind, entity, employees)[1]:
                self.assertTrue(scene["narration"] and scene["plates"])
                self.assertTrue(step["you"].strip())
                if step["who"] != "you":
                    self.assertTrue(step["say"], f"{kind} {step['label']} has nothing to type")

    def test_example_figures_add_up(self):
        rows = {t: dict(p["rows"]) for p in sc.BAS_INTRO["plates"] for t in [p["title"]]}
        num = lambda s: float(s.replace(",", "").replace("+", "").replace("−", ""))
        self.assertEqual(num(rows["Sales"]["Sold"]) / 11, num(rows["Sales"]["GST in it ÷ 11"]))
        self.assertEqual(num(rows["Purchases"]["Bought"]) / 11, num(rows["Purchases"]["GST in it ÷ 11"]))
        self.assertEqual(num(rows["Sales"]["GST in it ÷ 11"]) - num(rows["Purchases"]["GST in it ÷ 11"]),
                         num(rows["ATO"]["You pay"]))
        check = dict(sc.BAS_SCENES["Check balances"]["plates"][0]["rows"])
        out = sum(num(v) for k, v in sc.STATEMENT_ROWS if v.startswith("−"))
        self.assertEqual(num(check["− Money out"]), out)
        self.assertEqual(num(check["Opening"]) + num(check["+ Money in"]) - out, num(check["= Closing"]))
        draft = dict(sc.BAS_SCENES["BAS draft"]["plates"][0]["rows"])
        self.assertEqual(num(draft["1A GST on sales"]) - num(draft["1B GST on purchases"]), num(draft["To pay"]))
        profit = dict(sc.TAX_INTRO["plates"][2]["rows"])["Profit"]
        self.assertEqual(num(profit), 120000 - 40000)

    def test_wages_scene_only_with_employees(self):
        self.assertNotIn("W1 Wages", pd.build("bas", "any", False)[0])
        self.assertIn("W1 Wages", pd.build("bas", "any", True)[0])

    def test_steps_name_real_skills(self):
        for kind, entity, employees in VARIANTS:
            pd.story(kind, entity, employees)
        for label, skill in pd.SKILL_OF.items():
            self.assertTrue((ROOT / "skills" / skill / "SKILL.md").is_file(), f"{label}: {skill}")

    def test_lodging_is_left_to_the_user(self):
        for kind, entity, _ in VARIANTS:
            lodge = [s for s, _ in pd.story(kind, entity, False)[1] if s["label"].startswith("Lodge")][0]
            self.assertIn("never lodges", lodge["ai"])
            self.assertIsNone(lodge["say"])

    def test_no_shortcut_box_and_generic_by_default(self):
        fragment = pd.build("bas", "any", False)[0]
        self.assertNotIn("Easiest", fragment)
        self.assertIn("for a GST-registered business", fragment)

    def test_card_hooks_do_not_clash_with_scene_data(self):
        fragment = pd.build("bas", "company", True)[0]
        for hook in ("data-card-title", "data-card-who", "data-card-say"):
            self.assertEqual(len(re.findall(hook + r"[\s>\]\"]", fragment)), 2, hook)

    def test_command_writes_file_and_prints_only_the_path(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "Café folder" / "bas-process.html"
            result = subprocess.run([sys.executable, str(ROOT / "scripts/guide/process_diagram.py"),
                                     "--kind", "bas", "--out", str(out)],
                                    capture_output=True, text=True, encoding="utf-8", check=True)
            self.assertEqual(list(json.loads(result.stdout)), ["path"])
            self.assertIn("Due 28 February", out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
