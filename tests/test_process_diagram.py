"""The beginner guide covers every workflow step, in order, with working prompts."""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.guide.guide_steps import bas_steps, tax_steps
from scripts.guide.process_diagram import build

KINDS = ("bas", "tax", "both")
ENTITIES = ("any", "company", "sole-trader")


class GuideStepsTests(unittest.TestCase):
    def test_bas_follows_manage_accounting_stages(self):
        keys = [s.key for s in bas_steps("any", True)]
        self.assertEqual(keys, ["setup", "start", "bank", "invoices", "sort", "wages", "balances", "draft", "lodge"])
        self.assertNotIn("wages", [s.key for s in bas_steps("any", False)])

    def test_tax_covers_year_end_and_workpaper(self):
        keys = [s.key for s in tax_steps("any")]
        self.assertEqual(keys, ["setup", "start", "gaps", "sort", "yearend", "balances", "figures", "lodge"])

    def test_user_always_lodges(self):
        for steps in (bas_steps("company", False), tax_steps("sole-trader")):
            lodge = steps[-1]
            self.assertEqual(lodge.who, "you")
            self.assertTrue(any("AI Accounting never sends" in b for b in lodge.back))

    def test_key_rules_are_taught(self):
        text = " ".join(" ".join(s.upload + s.tell + s.do + s.back) for s in bas_steps("any", True))
        for phrase in ("$82.50", "opening and closing balances", "STP", "locks the quarter", "credit card"):
            self.assertIn(phrase, text)

    def test_every_step_is_complete(self):
        for steps in (bas_steps("any", True), tax_steps("company")):
            for s in steps:
                with self.subTest(step=s.key):
                    self.assertTrue(s.back and s.title and s.short and s.icon)
                    self.assertIn(s.who, ("you", "ai", "both"))


class GuideFragmentTests(unittest.TestCase):
    def test_every_variant_builds_a_valid_fragment(self):
        for kind in KINDS:
            for entity in ENTITIES:
                for employees in (False, True):
                    with self.subTest(kind=kind, entity=entity, employees=employees):
                        guide = build(kind, entity, employees)
                        self.assertNotIn("__", guide)
                        self.assertNotIn("<html", guide.lower())
                        root = re.match(r'<section id="([\w-]+)"', guide).group(1)
                        self.assertIn(f'document.getElementById("{root}")', guide)
                        self.assertEqual("Manage my BAS" in guide, kind != "tax")
                        self.assertEqual("Manage my tax return" in guide, kind != "bas")
                        self.assertEqual("payroll reports" in guide, employees and kind != "tax")
                        self.assertEqual(guide.count('role="tab"'), 2 if kind == "both" else 0)
                        nodes = guide.count('class="ag-node')
                        self.assertEqual(guide.count("ag-card ag-panel"), nodes)

    def test_fragment_uses_theme_not_hardcoded_colours(self):
        guide = build("both")
        self.assertIsNone(re.search(r"#[0-9a-fA-F]{3,6}\b", guide.split("<script>")[0]))
        self.assertNotIn("font-size:", guide.replace("font-size-base", ""))

    def test_prompts_shown_without_send_buttons(self):
        guide = build("bas")
        self.assertIn("<code>Show my BAS</code>", guide)
        for word in ("data-send", "Send</button>", "Have ready", "sendFollowUpMessage"):
            self.assertNotIn(word, guide)
        for label in ("Upload", "Tell it", "You do", "What you get"):
            self.assertIn(f'<span class="ag-label-sm">{label}</span>', guide)

    def test_guide_does_not_track_progress(self):
        guide = build("both")
        for word in ("progress", "data-done", "steps done", "widgetState"):
            self.assertNotIn(word, guide)

    def test_guide_uses_plain_words(self):
        guide = build("both", "any", True)
        for jargon in ("activity statement", "registered agent", "lodges", "workpaper", "Lodge "):
            self.assertNotIn(jargon, guide)

    def test_skill_reply_is_fixed_and_plain(self):
        skill = (ROOT / "skills/how-to-do-bas-or-tax-return/SKILL.md").read_text(encoding="utf-8")
        self.assertIn('"Sources:" line or links', skill)
        self.assertIn("plain, everyday English", skill)
        self.assertLess(skill.index("Run the guide command"), skill.index("## Follow-up questions"))

    def test_generic_with_no_business_details(self):
        guide = build("both")
        self.assertNotIn("Intelligent Cloud", guide)

    def test_command_writes_fragment_and_prints_path(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "Café folder" / "guide.html"
            result = subprocess.run([sys.executable, str(ROOT / "scripts/guide/process_diagram.py"),
                                     "--kind", "both", "--out", str(out)], capture_output=True,
                                    text=True, check=True)
            printed = json.loads(result.stdout)
            self.assertEqual(printed["path"], str(out.resolve()))
            self.assertEqual(printed["reply"],
                             "Here's how to do your BAS and your tax return with AI Accounting. "
                             "Click a step to see what to do.\n\nvisualize"
                             + json.dumps({"path": str(out.resolve())}, ensure_ascii=False, separators=(",", ":")))
            self.assertIn("Do your BAS and tax return with AI Accounting", out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
