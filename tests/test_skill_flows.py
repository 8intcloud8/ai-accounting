"""Run each workflow's commands exactly as the skills tell Codex to: a fresh process per step,
started from the skill folder with the skill's relative script paths, into a new workspace whose
path has spaces and non-English letters. On Windows the interpreter comes from the bundled
find_python.ps1, as the skills require there. Runs on Mac, Linux and Windows in CI."""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WINDOWS = os.name == "nt"
START, END = "2026-07-01", "2026-09-30"


def find_python():
    """The interpreter the skills use: python3 on Mac/Linux, find_python.ps1's answer on Windows."""
    if not WINDOWS:
        return sys.executable
    out = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
         str(ROOT / "scripts/install/find_python.ps1")],
        capture_output=True, text=True, timeout=120)
    if out.returncode != 0:
        raise AssertionError("find_python.ps1 failed: " + out.stderr)
    return out.stdout.strip().splitlines()[-1]


class SkillFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """A new machine: find Python, check it, and if helper packages are missing run the
        one-off private install the setup skill offers. Shared by every test in this class."""
        cls.python = find_python()
        cls.home = tempfile.TemporaryDirectory()
        cls.codex_home = Path(cls.home.name) / "codex home"
        env = cls.base_env(cls.codex_home)
        check = ROOT / "skills" / "setup-accounting"
        status = json.loads(subprocess.run(
            [cls.python, "../../scripts/install/check_environment.py", "status"], cwd=check, env=env,
            capture_output=True, encoding="utf-8", timeout=300, check=True).stdout)
        if status["missing_packages"]:
            installed = subprocess.run(
                [cls.python, "../../scripts/install/check_environment.py", "install"], cwd=check, env=env,
                capture_output=True, encoding="utf-8", timeout=600)
            if installed.returncode != 0:
                raise AssertionError("package install failed: " + installed.stdout + installed.stderr)
            after = json.loads(installed.stdout)
            if after["missing_packages"]:
                raise AssertionError(f"still missing after install: {after}")

    @classmethod
    def tearDownClass(cls):
        cls.home.cleanup()

    @staticmethod
    def base_env(codex_home):
        env = dict(os.environ, CODEX_HOME=str(codex_home))
        env.pop("PYTHONIOENCODING", None)
        env.pop("PYTHONUTF8", None)  # behave like a default Windows console
        return env

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.workspace = self.base / "Café Ünïcode Pty" / "my books"
        self.db = self.workspace / "db" / "accounting.db"
        self.env = self.base_env(self.codex_home)

    def tearDown(self):
        self.temp.cleanup()

    def run_skill(self, skill, script, *args, ok=True):
        """`<python> ../../scripts/<script> ...` from the skill folder, like Codex runs it."""
        out = subprocess.run([self.python, f"../../scripts/{script}", *map(str, args)],
                             cwd=ROOT / "skills" / skill, env=self.env,
                             capture_output=True, encoding="utf-8", timeout=300)
        if ok:
            self.assertEqual(out.returncode, 0, f"{script} {args}\nstdout: {out.stdout}\nstderr: {out.stderr}")
        return out

    def json_out(self, *a, **k):
        return json.loads(self.run_skill(*a, **k).stdout)

    def store(self, skill, *args):
        return self.json_out(skill, "ledger/accounting_store.py", "--db", self.db, *args)

    def write_json(self, name, value):
        path = self.base / name
        path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
        return path

    def set_up_workspace(self):
        profile = self.write_json("profile.json", {
            "business_id": "cafe-unicode", "legal_name": "Café Ünïcode Pty", "entity_type": "sole_trader",
            "gst_registered": None, "gst_basis": "unknown"})
        result = self.store("setup-accounting", "setup-accounting", "--request", profile)
        self.assertTrue(result["configured"])

    def import_bank_csv(self):
        source = self.workspace / "bankstatements" / "Kontoauszug Juli.csv"
        source.write_bytes("﻿Date,Description,Debit,Credit,Balance\n"
                           "01/07/2026,Café Ünïcode Supplies,45.60,,954.40\n"
                           "03/07/2026,Customer Payment,,200.00,1154.40\n".encode("utf-8"))
        mapping = json.dumps({"date": "Date", "description": "Description", "debit": "Debit", "credit": "Credit",
                              "balance_column": "Balance", "header_row": 0, "skip_rows": [],
                              "date_format": "%d/%m/%Y"})
        extracted = self.json_out("extract-bankstatements", "intake/extract.py", "--file", source, "--mapping", mapping)
        self.assertEqual(extracted["row_count"], 2)
        rows = self.write_json("rows.json", extracted["rows"])
        report = self.json_out("extract-bankstatements", "intake/validate.py", "--rows", rows,
                               "--balances-optional", "--fy-start", "2026-07-01", "--fy-end", "2027-06-30")
        self.assertTrue(report["clean"], report)
        approved = self.write_json("approved.json", {"decision": "approved", "rows": extracted["rows"], "issues": []})
        self.store("extract-bankstatements", "import", "--source", source, "--approved", approved,
                   "--account", "business-1234")

    def test_check_environment_runs(self):
        result = self.json_out("setup-accounting", "install/check_environment.py", "status")
        self.assertTrue(result["python_ok"], result)

    def test_setup_creates_workspace_and_registers_it(self):
        self.set_up_workspace()
        for folder in ("db", "bankstatements", "invoices", "output"):
            self.assertTrue((self.workspace / folder).is_dir(), folder)
        listed = self.json_out("manage-accounting", "ledger/accounting_store.py", "workspaces")
        self.assertIn(str(self.workspace.resolve()), [w["workspace"] for w in listed["workspaces"]])

    def test_bank_csv_import_then_chat_table_and_status(self):
        self.set_up_workspace()
        self.import_bank_csv()
        exported = self.store("classify-transactions", "export-transactions", "--start", START, "--end", END)
        self.assertEqual(exported["rows"], 2)
        self.assertTrue(Path(exported["workbook"]).is_file())
        self.assertIn("Café Ünïcode Supplies", exported["chat_table"])
        self.assertIn("| -45.60 |", exported["chat_table"])
        status = self.store("manage-accounting", "workflow-status", "--start", START, "--end", END)
        self.assertIn("blockers", status)

    def test_bas_dashboard_chat_summary(self):
        self.set_up_workspace()
        self.import_bank_csv()
        out = self.run_skill("prepare-bas", "bas/bas_dashboard.py", "--db", self.db,
                             "--start", START, "--end", END, "--chat")
        self.assertIn("BAS", out.stdout)

    def test_gmail_invoices_consolidate_checklist_and_save(self):
        self.set_up_workspace()
        run_folder = self.workspace / "output" / "2026-12-11" / "reports" / "email-invoices"
        run_folder.mkdir(parents=True)
        candidates = run_folder / "candidates.json"
        candidates.write_text(json.dumps([{
            "threadId": "t1", "messageId": "m1", "date": "2026-07-05",
            "sender": {"name": "Zürich Software GmbH", "email": "billing@zurich.example"},
            "subject": "Tax invoice – July 💡", "attachmentFilenames": [], "foundVia": "keyword",
            "account": "me@example.com"}], ensure_ascii=False), encoding="utf-8")
        run = run_folder / "run.json"
        merged = self.json_out("search-email-invoices", "intake/email_invoices.py", "consolidate", candidates, run,
                               "--category", "business", "--from", START, "--to", END,
                               "--destination", self.workspace / "invoices", "--account", "me@example.com",
                               "--workspace", self.workspace)
        self.assertIn("run_id", merged)
        page = self.base / "visual" / "invoice-checklist.html"
        page.parent.mkdir()
        shown = self.json_out("search-email-invoices", "intake/email_invoices.py", "checklist", run, page)
        self.assertIn("Zürich Software", page.read_text(encoding="utf-8"))
        # One invoice still gets the chat list, emoji intact through a Windows pipe.
        self.assertEqual(shown["count"], 1)
        self.assertIn("| 1 | 5 Jul 2026 | Zürich Software GmbH | Tax invoice – July 💡 | email |", shown["chat_list"])
        items = run_folder / "items.json"
        items.write_text(json.dumps([{"row": 1, "html": "<p>Total 💡 $110.00 incl. GST</p>"}], ensure_ascii=False),
                         encoding="utf-8")
        saved = self.json_out("search-email-invoices", "intake/email_invoices.py", "save", run, items)
        self.assertEqual(saved["savedCount"], 1, saved)
        self.assertEqual(saved["failedCount"], 0, saved)
        self.assertTrue(Path(saved["manifestPath"]).is_file())


class SkillWindowsInstructionTests(unittest.TestCase):
    def test_gmail_skill_always_shows_the_list(self):
        text = (ROOT / "skills/search-email-invoices/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("`chat_list` exactly as returned", text)
        self.assertIn("even for one invoice", text)

    def test_no_skill_tells_codex_to_run_py_directly(self):
        bad = []
        for skill in sorted((ROOT / "skills").glob("*/SKILL.md")):
            text = skill.read_text(encoding="utf-8")
            if "as `py -3`" in text or "use `py -3" in text:
                bad.append(skill.parent.name)
        self.assertEqual(bad, [], "these skills tell Codex to run `py -3` on Windows")

    def test_skills_running_python_point_windows_to_the_finder(self):
        missing = []
        for skill in sorted((ROOT / "skills").glob("*/SKILL.md")):
            text = skill.read_text(encoding="utf-8")
            if ("python3 ../../scripts" in text or "<python>" in text) and "find_python.ps1" not in text:
                missing.append(skill.parent.name)
        self.assertEqual(missing, [], "these skills run Python but don't say how on Windows")

    def test_data_skills_show_data_with_visualize(self):
        data_skills = ["allocate-running-costs", "classify-transactions", "extract-bankstatements",
                       "extract-invoices", "manage-accounting", "match-payments", "prepare-bas",
                       "prepare-tax-report", "reconcile-accounts", "review-invoices"]
        missing = []
        for name in data_skills:
            text = (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            if not ("## Showing data with Visualize" in text and "built-in Visualize skill" in text
                    and "Keep the plain chat text" in text):
                missing.append(name)
        self.assertEqual(missing, [], "these skills show data but don't use Visualize")

    def test_explain_process_skill_teaches_beginners(self):
        skill = ROOT / "skills/how-to-do-bas-or-tax-return"
        text = (skill / "SKILL.md").read_text(encoding="utf-8")
        guide = (skill / "references/process-guide.md").read_text(encoding="utf-8")
        self.assertIn("name: how-to-do-bas-or-tax-return", text)
        self.assertIn("**The guide below is the answer.**", text)
        self.assertIn("Do not run commands, open files or search the web", text)
        self.assertIn("exactly as written", text)
        for heading in ("## BAS guide", "## Tax return guide", "## Follow-up questions"):
            self.assertIn(heading, text)
        bas = text[text.index("## BAS guide"):text.index("## Tax return guide")]
        for phrase in ("`Set up my accounting`", "`Manage my BAS`", "credit card", "$82.50", "wages",
                       "`Do my balances match the bank?`", "`Show my BAS`", "`I've sent my BAS to the ATO`",
                       "28 Oct", "non-cash method", "$110", "Completing your BAS for GST",
                       "pay any amount due separately"):
            self.assertIn(phrase, bas)
        tax = text[text.index("## Tax return guide"):text.index("## Follow-up questions")]
        for phrase in ("`Manage my tax return`", "12 months", "equipment", "31 October",
                       "P8", "item 6", "item 7", "myTax", "Company tax return instructions 2026"):
            self.assertIn(phrase, tax)
        for internal_name in ("prepare-bas", "prepare-tax-report", "manage-accounting", "visualize"):
            self.assertNotIn(internal_name, (bas + tax).lower())
        self.assertNotIn("scripts/", text)
        self.assertTrue((skill / "agents/openai.yaml").is_file())
        for heading in ("## BAS (Business Activity Statement)", "## Tax return", "## Words you'll see"):
            self.assertIn(heading, guide)

    def test_process_questions_route_to_the_diagram(self):
        def desc(name):
            text = (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            line = next(l for l in text.split("---")[1].splitlines() if l.startswith("description:"))
            return json.loads(line.split(":", 1)[1].strip())
        self.assertIn("how to do my bas", desc("how-to-do-bas-or-tax-return"))
        # Codex shows the model only ~24 characters of each description.
        self.assertTrue(desc("how-to-do-bas-or-tax-return").startswith("How to do BAS/tax return"))
        self.assertIn("never answer in your own words", desc("how-to-do-bas-or-tax-return"))
        self.assertIn("how-to-do-bas-or-tax-return", desc("prepare-bas"))
        self.assertIn("what is the process to do the BAS?", desc("how-to-do-bas-or-tax-return"))
        self.assertIn("even if an accounting folder is already set up", desc("how-to-do-bas-or-tax-return"))
        self.assertIn("goes to how-to-do-bas-or-tax-return", desc("manage-accounting"))
        self.assertIn("go to how-to-do-bas-or-tax-return", desc("ato-docs"))
        manage = (ROOT / "skills/manage-accounting/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("load the how-to-do-bas-or-tax-return skill and follow it", manage)

    def test_data_skills_answer_with_a_problem_table(self):
        data_skills = ["allocate-running-costs", "classify-transactions", "extract-bankstatements",
                       "extract-invoices", "manage-accounting", "match-payments", "prepare-bas",
                       "prepare-tax-report", "reconcile-accounts", "review-invoices"]
        missing = []
        for name in data_skills:
            text = (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            if not ("## How to answer" in text
                    and "| # | Item | Amount (AUD) | Problem | What I need |" in text
                    and "never as paragraphs" in text):
                missing.append(name)
        self.assertEqual(missing, [], "these skills don't answer with the problem table")
        classify = (ROOT / "skills/classify-transactions/SKILL.md").read_text(encoding="utf-8")
        self.assertNotIn("numbered questions", classify)

    def test_classify_proposes_clear_ones_and_leaves_gst_pending(self):
        text = (ROOT / "skills/classify-transactions/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("## Propose what is clear; ask only about the rest", text)
        self.assertIn("Never hold back clear transactions because others are unclear", text)
        self.assertIn('"status": "pending"', text)
        self.assertNotIn("stop the affected classification", text)


if __name__ == "__main__":
    unittest.main()


USER_FACING_EXCEPTIONS = {"scripts/agent/simulate_user.py", "scripts/ato/build_ato_pageindex.py",
                          "scripts/install/install.py"}  # maintainer tools, not run by the skills


class PrivatePackageTests(unittest.TestCase):
    def test_every_script_needing_packages_loads_the_private_folder(self):
        """Setup installs openpyxl/pdfplumber into a private folder; a script that forgets
        check_environment.activate() fails with 'No module named ...' on a fresh machine."""
        import ast
        import re

        def uses_packages(path, seen):
            if path in seen or not path.exists():
                return False
            seen.add(path)
            source = path.read_text(encoding="utf-8")
            if re.search(r"\b(openpyxl|pdfplumber)\b", source):
                return True
            for node in ast.walk(ast.parse(source)):
                names = []
                if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("scripts"):
                    names = [node.module] + [f"{node.module}.{a.name}" for a in node.names]
                elif isinstance(node, ast.Import):
                    names = [a.name for a in node.names if a.name.startswith("scripts")]
                if any(uses_packages(ROOT / (n.replace(".", "/") + ".py"), seen) for n in names):
                    return True
            return False

        missing = []
        for path in sorted((ROOT / "scripts").rglob("*.py")):
            rel = path.relative_to(ROOT).as_posix()
            source = path.read_text(encoding="utf-8")
            if rel in USER_FACING_EXCEPTIONS or "__main__" not in source:
                continue
            if uses_packages(path, set()) and "activate()" not in source:
                missing.append(rel)
        self.assertEqual(missing, [])
