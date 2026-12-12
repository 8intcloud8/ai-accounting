"""Gmail invoices without a server: merging, checklist fragment and safe saving."""

from contextlib import closing
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.intake import email_invoices as ei  # noqa: E402


def hit(thread, message, date="2026-08-02", files=(), via="keyword", name="Acme", email="bills@acme.com"):
    return {"threadId": thread, "messageId": message, "date": date, "subject": "Tax invoice $1,210.00 total",
            "sender": {"name": name, "email": email}, "attachmentFilenames": list(files), "foundVia": via}


def run_for(bills_input, destination, category="business"):
    return {"run_id": "a" * 32, "destination": destination,
            "result": ei.consolidate(bills_input, category, "2026-07-01", "2026-09-30")}


class ConsolidateTest(unittest.TestCase):
    def test_merges_passes_and_gives_each_message_with_files_a_row(self):
        result = ei.consolidate([
            hit("t1", "m1", files=["a.pdf"]),
            hit("t1", "m1", files=["a.pdf"], via="sender:acme.com"),
            hit("t1", "m2", date="2026-09-02", files=["b.pdf"]),
            hit("t1", "m3", date="2026-09-03"),
        ], "business", "2026-07-01", "2026-09-30")
        self.assertEqual(["m1", "m2"], [b["messageId"] for b in result["bills"]])
        self.assertEqual(["keyword", "sender:acme.com"], result["bills"][0]["foundVia"])
        self.assertEqual(2, result["counts"]["withAttachment"])

    def test_thread_without_files_saves_its_latest_message(self):
        result = ei.consolidate([hit("t1", "m1"), hit("t1", "m2", date="2026-08-09")],
                                "business", "2026-07-01", "2026-09-30")
        self.assertEqual(["m2"], [b["messageId"] for b in result["bills"]])
        self.assertTrue(result["bills"][0]["isInline"])

    def test_drops_out_of_period_and_personal_vendors(self):
        result = ei.consolidate([
            hit("t1", "m1", date="2026-06-30"),
            hit("t2", "m2", name="Netflix", email="info@netflix.com"),
            hit("t3", "m3"),
        ], "business", "2026-07-01", "2026-09-30", ["netflix"])
        self.assertEqual(["t3"], [b["threadId"] for b in result["bills"]])
        self.assertEqual(1, result["counts"]["outOfRange"])
        self.assertEqual("netflix", result["excluded"][0]["matchedRule"])
        personal = ei.consolidate([hit("t2", "m2", name="Netflix")], "personal", "2026-07-01", "2026-09-30",
                                  ["netflix"])
        self.assertEqual(1, personal["counts"]["total"])

    def test_personal_suppliers_come_from_workspace_memory(self):
        import sqlite3
        from scripts.ledger import memory_store
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "db").mkdir()
            with closing(sqlite3.connect(root / "db" / "accounting.db")) as db, db:
                db.execute("CREATE TABLE workspace_profile (id INTEGER PRIMARY KEY, business_id TEXT)")
                db.execute("INSERT INTO workspace_profile VALUES (1, 'biz')")
            def remember(topic, value, status="user_confirmed"):
                memory_store.save(root, {"entity": "biz", "topic": topic, "value": value, "status": status,
                                         "effective_from": "2026-01-01", "source": "user", "reason": "test"})
            remember("supplier.superloop.purpose", "Personal")
            remember("supplier.tpg_telecom.purpose", {"purpose": "personal"})
            remember("supplier.telstra.purpose", "Business")
            remember("supplier.aldi.purpose", "Personal", status="provisional")
            vendors = ei.personal_vendors(root, "2026-09-30")
            self.assertEqual(["superloop", "tpg telecom", "tpgtelecom"], vendors)
            self.assertEqual([], ei.personal_vendors(root, "2025-12-31"))
            self.assertEqual([], ei.personal_vendors(None, "2026-09-30"))
            result = ei.consolidate([hit("t1", "m1", name="Superloop", email="billing@superloop.com")],
                                    "business", "2026-07-01", "2026-09-30", vendors)
            self.assertEqual(0, result["counts"]["total"])

    def test_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            ei.consolidate([hit("t1", "m1", date="2/8/2026")], "business", "2026-07-01", "2026-09-30")
        with self.assertRaises(ValueError):
            ei.consolidate([], "business", "2026-09-30", "2026-07-01")


class ChecklistTest(unittest.TestCase):
    def test_fragment_escapes_email_text_and_numbers_rows(self):
        run = run_for([hit("t1", "m1", files=["a.pdf"], name="<b>Evil</b>")], "/ws/invoices")
        fragment = ei.checklist(run)
        self.assertNotIn("<b>Evil</b>", fragment)
        self.assertIn('data-row value="1"', fragment)
        self.assertIn("invoice-review-" + "a" * 32, fragment)
        self.assertIn('<span class="viz-badge">1 file</span>', fragment)
        self.assertIn("2 Aug 2026", fragment)
        self.assertIn("data-group-all", fragment)
        self.assertNotIn("__", fragment)

    def test_rows_are_grouped_by_sender_in_order(self):
        hits = [hit("t1", "m1", name="Alpha"), hit("t2", "m2", name="Beta"), hit("t3", "m3", name="Alpha")]
        fragment = ei.checklist(run_for(hits, "/ws/invoices"))
        self.assertEqual(2, fragment.count("data-group>"))
        self.assertIn("3 from 2 senders", fragment)

    def test_sender_heading_shows_gmail_account(self):
        hits = [dict(hit("t1", "m1", name="Alpha"), account="Work@Example.com"),
                dict(hit("t2", "m2", name="Alpha"), account="me@example.com"),
                hit("t3", "m3", name="Beta")]
        run = run_for(hits, "/ws/invoices")
        fragment = ei.checklist(run)
        self.assertIn("· work@example.com, me@example.com</span>", fragment)
        self.assertNotIn("· 2</span>", fragment)
        run["result"]["bills"][-1]["account"] = "hand@example.com"
        self.assertIn("· hand@example.com</span>", ei.checklist(run))
        del run["result"]["bills"][-1]["account"]
        run["accounts"] = ["solo@example.com"]
        self.assertIn("· solo@example.com</span>", ei.checklist(run))
        for number in (1, 2, 3):
            self.assertIn(f'data-row value="{number}"', fragment)

    def test_rejects_bad_run_id(self):
        run = run_for([hit("t1", "m1")], "/ws")
        run["run_id"] = "x"
        with self.assertRaises(ValueError):
            ei.checklist(run)


class SaveTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "invoices"
        self.addCleanup(self.temp.cleanup)

    def test_saves_attachment_and_inline_body_with_manifest(self):
        run = run_for([hit("t1", "m1", files=["inv.pdf"]), hit("t2", "m2", name="=Shop")], str(self.root))
        rows = {b["threadId"]: n for n, b in enumerate(run["result"]["bills"], 1)}

        def fake_download(url, target):
            target.write_bytes(b"%PDF-1.4")

        with patch.object(ei, "download", fake_download):
            out = ei.save(run, [
                {"row": rows["t1"], "attachments": [{"filename": "inv.pdf", "downloadUrl": "u"}]},
                {"row": rows["t2"], "html": "<p>Paid</p><script>alert(1)</script>"},
            ], None)
        self.assertEqual((2, 0), (out["savedCount"], out["failedCount"]))
        folder = self.root / "Business" / "2026-07-01_2026-09-30"
        names = sorted(p.name for p in folder.iterdir())
        self.assertIn("02-08-2026_Acme_1210.00.pdf", names)
        page = (folder / "02-08-2026_Shop_1210.00.html").read_text()
        self.assertNotIn("<script>", page)
        self.assertIn("Content-Security-Policy", page)
        manifest = (folder / "manifest.csv").read_text()
        self.assertIn("'=Shop", manifest)
        self.assertEqual(3, len(manifest.strip().splitlines()))

    def test_never_overwrites_and_reports_failures(self):
        run = run_for([hit("t1", "m1", files=["inv.pdf"])], str(self.root))
        folder = self.root / "Business" / "2026-07-01_2026-09-30"
        folder.mkdir(parents=True)
        (folder / "02-08-2026_Acme_1210.00.pdf").write_bytes(b"old")

        def fake_download(url, target):
            target.write_bytes(b"new")

        with patch.object(ei, "download", fake_download):
            out = ei.save(run, [{"row": 1, "attachments": [{"filename": "inv.pdf", "downloadUrl": "u"}]},
                                {"row": 9}], None)
        self.assertEqual(b"old", (folder / "02-08-2026_Acme_1210.00.pdf").read_bytes())
        self.assertEqual(b"new", (folder / "02-08-2026_Acme_1210.00-2.pdf").read_bytes())
        self.assertEqual(1, out["failedCount"])

    def test_failed_download_is_retried_once_and_leaves_no_partial_file(self):
        run = run_for([hit("t1", "m1", files=["inv.pdf"])], str(self.root))
        calls = []

        def broken(url, target):
            calls.append(url)
            target.write_bytes(b"part")
            raise ValueError("network down")

        with patch.object(ei, "download", broken):
            out = ei.save(run, [{"row": 1, "attachments": [{"filename": "inv.pdf", "downloadUrl": "u"}]}], None)
        self.assertEqual(2, len(calls))
        self.assertEqual("network down", out["failed"][0]["reason"])
        folder = self.root / "Business" / "2026-07-01_2026-09-30"
        self.assertEqual(["manifest.csv"], sorted(p.name for p in folder.iterdir()))

    def test_only_gmail_file_links_are_downloaded(self):
        for url in ("http://x.oaiusercontent.com/files/1", "https://evil.com/files/1",
                    "https://x.oaiusercontent.com/other", "https://x.oaiusercontent.com.evil.com/files/1"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                ei.check_download_url(url)
        ei.check_download_url("https://files-1.oaiusercontent.com/files/abc")

    def test_relative_folder_is_refused(self):
        with self.assertRaises(ValueError):
            ei.save(run_for([hit("t1", "m1")], "invoices"), [], None)


class CommandLineTest(unittest.TestCase):
    def test_several_accounts_need_account_on_each_candidate(self):
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            (temp / "c.json").write_text(json.dumps([hit("t1", "m1")]))
            with self.assertRaisesRegex(ValueError, "account"):
                ei.main(["consolidate", str(temp / "c.json"), str(temp / "run.json"),
                         "--from", "2026-07-01", "--to", "2026-09-30", "--destination", str(temp),
                         "--account", "a@example.com", "--account", "b@example.com"])

    def test_consolidate_then_checklist(self):
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            (temp / "c.json").write_text(json.dumps([hit("t1", "m1", files=["a.pdf"])]))
            out = ei.main(["consolidate", str(temp / "c.json"), str(temp / "run.json"),
                           "--from", "2026-07-01", "--to", "2026-09-30", "--destination", str(temp)])
            self.assertEqual(1, out["counts"]["total"])
            ei.main(["checklist", str(temp / "run.json"), str(temp / "list.html")])
            self.assertIn(out["run_id"], (temp / "list.html").read_text())


if __name__ == "__main__":
    unittest.main()


class ChatListTest(unittest.TestCase):
    """The numbered list Codex must paste in chat, whatever the inline viewer does."""

    def bill(self, **extra):
        return {"threadId": "t1", "messageId": "m1", "date": "2026-07-05", "vendor": "Zürich Software",
                "subject": "Tax invoice – July 💡", "attachments": ["inv.pdf"], **extra}

    def test_one_invoice_still_gets_a_list(self):
        lines = ei.chat_list([self.bill()]).splitlines()
        self.assertEqual(lines[0], "| # | Date | Supplier | Subject | Files |")
        self.assertEqual(lines[1], "|---:|---|---|---|---:|")
        self.assertEqual(lines[2], "| 1 | 5 Jul 2026 | Zürich Software | Tax invoice – July 💡 | 1 |")
        self.assertEqual(len(lines), 3)

    def test_rows_keep_checklist_numbers_and_email_only_rows_say_so(self):
        lines = ei.chat_list([self.bill(), self.bill(vendor="Acme", attachments=[])]).splitlines()
        self.assertTrue(lines[3].startswith("| 2 | 5 Jul 2026 | Acme |"))
        self.assertTrue(lines[3].endswith("| email |"))

    def test_email_text_cannot_become_markdown_and_long_subjects_are_cut(self):
        row = ei.chat_list([self.bill(vendor="[x](http://evil) | *b*", subject="y" * 90)]).splitlines()[2]
        self.assertIn("\\[x\\]\\(http://evil\\) \\| \\*b\\*", row)
        subject = row.split(" | ")[3]
        self.assertEqual(len(subject), 50)
        self.assertTrue(subject.endswith("…"))

    def test_checklist_command_returns_the_list(self):
        with tempfile.TemporaryDirectory() as temp:
            run = Path(temp) / "run.json"
            run.write_text(json.dumps({"run_id": "a" * 32, "result": {"bills": [self.bill()]}}), encoding="utf-8")
            result = ei.main(["checklist", str(run), str(Path(temp) / "page.html")])
        self.assertEqual(result["count"], 1)
        self.assertIn("| 1 | 5 Jul 2026 | Zürich Software |", result["chat_list"])
