"""A topic's review reopens only when its own entries change, not on any ledger edit."""

import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.ledger.accounting_store import connect, import_approved  # noqa: E402
from scripts.bas.bas_applicability import CATALOG, checklist, complete_task, save_answers  # noqa: E402
from scripts.ledger.product_store import audit, post_journal, reverse_journal, setup  # noqa: E402

SOURCE = {"url": "https://www.ato.gov.au/businesses-and-organisations/gst-excise-and-indirect-taxes/gst",
          "section": "GST", "accessed": "2026-11-22"}
PERIOD = {"business_id": "x", "start": "2026-07-01", "end": "2026-09-30"}


def purchase(tid, account, day):
    return {"date": day, "reference": f"p{tid}-{account}", "description": f"p{tid}", "transaction_id": tid,
            "lines": [{"account": account, "debit_cents": 5000}, {"account": "820", "debit_cents": 500},
                      {"account": "090", "credit_cents": 5500}],
            "gst": {"label": "purchase", "gross_cents": 5500, "gst_cents": 500, "status": "reviewed",
                    "attribution_date": day, "evidence": "Receipt", "source": SOURCE}}


class ReviewScopeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.db = root / "db/accounting.db"
        setup(self.db, {"business_id": "x", "legal_name": "X", "entity_type": "company",
                        "gst_registered": True, "gst_basis": "cash"}, connect)
        source = root / "s.csv"
        source.write_text("s")
        import_approved(self.db, source, "bank", {"decision": "approved", "rows": [
            {"date": "01/07/2026", "description": "PHONE SHOP", "debit": "55.00"},
            {"date": "02/07/2026", "description": "QANTAS", "debit": "55.00"}]})
        self.asset = post_journal(self.db, purchase(1, "720", "2026-07-01"), connect)["journal_id"]
        self.flight = post_journal(self.db, purchase(2, "493", "2026-07-02"), connect)["journal_id"]
        answers = [{"topic": t, "answer": "yes" if t == "capital_events" else "no",
                    "evidence": "User confirmed", "provenance": "user_confirmed"} for t in CATALOG]
        save_answers(self.db, dict(PERIOD, answers=answers), connect, audit)
        (root / "output").mkdir(exist_ok=True)
        (root / "output/asset-review.txt").write_text("Phone bought as computer equipment")
        complete_task(self.db, dict(PERIOD, topic="capital_events", reviewer="Owner",
                                    conclusion="Asset, instant write-off", confirmed=True,
                                    evidence_files=["output/asset-review.txt"]), connect, audit)

    def tearDown(self):
        self.temp.cleanup()

    def capital(self):
        with closing(connect(self.db)) as db:
            db.row_factory = sqlite3.Row
            rows = checklist(db, PERIOD["start"], PERIOD["end"])["rows"]
        return next(r for r in rows if r["topic_id"] == "capital_events")["status"]

    def test_recoding_an_unrelated_entry_keeps_the_review(self):
        self.assertEqual(self.capital(), "review_completed")
        reverse_journal(self.db, {"id": self.flight, "reason": "International"}, connect)
        post_journal(self.db, purchase(2, "494", "2026-07-02"), connect)
        self.assertEqual(self.capital(), "review_completed")

    def test_changing_the_asset_entry_reopens_it(self):
        reverse_journal(self.db, {"id": self.asset, "reason": "Expense, not asset"}, connect)
        self.assertNotEqual(self.capital(), "review_completed")


if __name__ == "__main__":
    unittest.main()
