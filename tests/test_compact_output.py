"""Status and report commands print a short summary by default: every agent call pays for
what they print, again on every later step. `--full` prints everything."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.ledger import compact_output  # noqa: E402

PROBLEM = {"code": "intake_question", "count": 1, "text": "BAS scope — fbt: Do you pay FBT?", "who": "user", "step": 5}


def report():
    return {
        "blockers": [PROBLEM["text"]],
        "problems": [PROBLEM],
        "documents": [
            {"invoice_id": 1, "contact": "Paxus", "status": "recognised", "reason": "x" * 500},
            {"invoice_id": 2, "contact": "Green Gadgets", "status": "deferred", "reason": "y" * 500,
             "invoice_date": "2026-07-06", "total_cents": 83400, "role": "purchase", "currency": "AUD"},
        ],
        "bas_applicability": {
            "assessment_complete": False, "followup_tasks": 1, "blockers": [], "scope": "long text",
            "rows": [
                {"topic_id": "fbt", "question": "Q?", "answer": "no", "status": "not_applicable",
                 "next_action": "None", "evidence": "e" * 400},
                {"topic_id": "capital_events", "question": "Q?", "answer": "yes", "status": "review_required",
                 "next_action": "Review asset treatment", "evidence": "e" * 400},
            ]},
        "gst_evidence": [{"journal_id": n, "evidence": "z" * 300} for n in range(50)],
        "saved_report": "/w/output/report.json",
        "bas_labels": {"G1": 61208},
    }


class CompactOutputTests(unittest.TestCase):
    def test_keeps_what_the_agent_acts_on(self):
        out = compact_output.compact(report())
        self.assertEqual(out["problems"], [PROBLEM])
        self.assertEqual(out["bas_labels"], {"G1": 61208})
        self.assertEqual(out["saved_report"], "/w/output/report.json")

    def test_keeps_blockers_and_drops_their_copy_in_applicability(self):
        r = report()
        r["bas_applicability"]["blockers"] = [PROBLEM["text"]]
        out = compact_output.compact(r)
        self.assertEqual(out["blockers"], [PROBLEM["text"]])
        self.assertNotIn("blockers", out["bas_applicability"])

    def test_documents_show_counts_and_only_the_unsettled_ones(self):
        out = compact_output.compact(report())
        self.assertEqual(out["document_counts"], {"recognised": 1, "deferred": 1})
        self.assertEqual([d["invoice_id"] for d in out["documents"]], [2])
        self.assertLessEqual(len(out["documents"][0]["reason"]), 160)

    def test_applicability_shows_only_open_topics(self):
        out = compact_output.compact(report())["bas_applicability"]
        self.assertEqual([r["topic_id"] for r in out["open"]], ["capital_events"])
        self.assertNotIn("evidence", out["open"][0])
        self.assertEqual(out["settled"], 1)
        self.assertFalse(out["assessment_complete"])

    def test_gst_evidence_becomes_a_count_pointing_at_the_saved_report(self):
        out = compact_output.compact(report())
        self.assertNotIn("gst_evidence", out)
        self.assertEqual(out["gst_evidence_items"], 50)

    def test_says_how_to_get_everything(self):
        self.assertIn("--full", compact_output.compact(report())["full_output"])

    def test_is_much_smaller(self):
        self.assertLess(len(json.dumps(compact_output.compact(report()))), len(json.dumps(report())) / 5)

    def test_does_not_change_the_input(self):
        r = report()
        compact_output.compact(r)
        self.assertEqual(r, report())

    def test_cli_status_is_compact_and_full_flag_gives_everything(self):
        import tempfile
        from scripts.ledger.accounting_store import connect
        from scripts.ledger.product_store import setup
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "db/accounting.db"
            setup(db, {"business_id": "x", "legal_name": "X", "entity_type": "company",
                       "gst_registered": True, "gst_basis": "accrual"}, connect)
            cli = [sys.executable, str(ROOT / "scripts/ledger/accounting_store.py"), "--db", str(db),
                   "workflow-status", "--start", "2026-07-01", "--end", "2026-09-30"]
            short = json.loads(subprocess.run(cli, capture_output=True, text=True, check=True).stdout)
            full = json.loads(subprocess.run(cli + ["--full"], capture_output=True, text=True, check=True).stdout)
        self.assertIn("full_output", short)
        self.assertIn("rows", full["bas_applicability"])
        self.assertIn("keep_going", short["next_step"])


if __name__ == "__main__":
    unittest.main()
