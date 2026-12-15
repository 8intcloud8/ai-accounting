"""Money moved between the business's own bank accounts."""

import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.ledger import chart, proposal_store  # noqa: E402
from scripts.ledger.accounting_store import connect, import_approved  # noqa: E402
from scripts.ledger.product_store import post_journal, setup, status_report  # noqa: E402


def transfer(tid, day, out_cents=0, in_cents=0):
    bank = {"account": "090", "debit_cents": in_cents} if in_cents else {"account": "090", "credit_cents": out_cents}
    other = ({"account": chart.TRANSFERS, "credit_cents": in_cents} if in_cents
             else {"account": chart.TRANSFERS, "debit_cents": out_cents})
    return {"date": day, "reference": f"transfer-{tid}", "description": "Transfer to saver",
            "transaction_id": tid, "lines": [bank, other],
            "gst": {"label": "excluded", "gross_cents": 0, "gst_cents": 0, "status": "reviewed",
                    "attribution_date": day, "evidence": "Own-account transfer, matched on both statements"}}


class TransferTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.db = root / "db/accounting.db"
        setup(self.db, {"business_id": "example", "legal_name": "Example", "entity_type": "company",
                        "gst_registered": True, "gst_basis": "cash"}, connect)
        for name, account, row in (("main.csv", "main", {"debit": "500.00"}),
                                   ("saver.csv", "saver", {"credit": "500.00"})):
            source = root / name
            source.write_text(name)
            import_approved(self.db, source, account, {"decision": "approved", "rows": [
                {"date": "05/08/2026", "description": "Transfer to saver", **row}]})

    def tearDown(self):
        self.temp.cleanup()

    def problems(self):
        with closing(connect(self.db)) as db:
            db.row_factory = sqlite3.Row
            return {p["code"]: p for p in status_report(db, "2026-07-01", "2026-09-30")["problems"]}

    def test_chart_has_a_transfer_account(self):
        with closing(sqlite3.connect(self.db)) as db:
            self.assertTrue(db.execute("SELECT 1 FROM ledger_accounts WHERE code=?", (chart.TRANSFERS,)).fetchone())

    def test_existing_workspace_gets_the_transfer_account(self):
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("DELETE FROM ledger_accounts WHERE code=?", (chart.TRANSFERS,))
        with closing(connect(self.db)) as db:
            self.assertTrue(db.execute("SELECT 1 FROM ledger_accounts WHERE code=?", (chart.TRANSFERS,)).fetchone())

    def test_transfer_proposal_needs_no_ato_source(self):
        saved = proposal_store.save(self.db, {"proposals": [
            {"journal": transfer(1, "2026-08-05", out_cents=50000), "reason": "transfer"}]}, connect)
        self.assertEqual(1, len(saved["saved"]))

    def test_other_excluded_proposal_still_needs_a_source(self):
        loan = transfer(1, "2026-08-05", out_cents=50000)
        loan["lines"][1]["account"] = chart.LOAN
        with self.assertRaisesRegex(ValueError, "needs a source"):
            proposal_store.save(self.db, {"proposals": [{"journal": loan, "reason": "loan"}]}, connect)

    def test_one_sided_transfer_is_flagged_until_the_other_side_is_posted(self):
        post_journal(self.db, transfer(1, "2026-08-05", out_cents=50000), connect)
        self.assertIn("transfers_unmatched", self.problems())
        post_journal(self.db, transfer(2, "2026-08-05", in_cents=50000), connect)
        self.assertNotIn("transfers_unmatched", self.problems())


if __name__ == "__main__":
    unittest.main()
