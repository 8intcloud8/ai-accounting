"""GST reconciliation: the GST account in the books against the BAS (1A less 1B)."""

import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.ledger.accounting_store import connect  # noqa: E402
from scripts.ledger.product_store import post_journal, report, reverse_journal, setup  # noqa: E402
from scripts.reports import gst_reconciliation  # noqa: E402

SOURCE = {"url": "https://www.ato.gov.au/x", "section": "GST", "accessed": "2026-11-12"}
Q1 = ("2026-07-01", "2026-09-30")


def journal(ref, day, lines, label, gross, gst, status="reviewed", attribution=None):
    tax = {"label": label, "gross_cents": gross, "gst_cents": gst, "status": status,
           "attribution_date": attribution or day, "evidence": "Invoice", "source": SOURCE}
    if status == "pending":
        tax["resolve"] = "Check the supplier invoice for an ABN"
    return {"date": day, "reference": ref, "description": ref, "lines": lines, "gst": tax}


def sale(ref, day, net, gst, attribution=None):
    return journal(ref, day, [{"account": "610", "debit_cents": net + gst}, {"account": "200", "credit_cents": net},
                              {"account": "820", "credit_cents": gst}], "sale", net + gst, gst,
                   attribution=attribution)


def purchase(ref, day, net, gst, status="reviewed"):
    return journal(ref, day, [{"account": "429", "debit_cents": net}, {"account": "820", "debit_cents": gst},
                              {"account": "800", "credit_cents": net + gst}], "purchase", net + gst, gst, status)


class GstReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "db/accounting.db"
        setup(self.db, {"business_id": "ex", "legal_name": "Ex", "entity_type": "sole_trader",
                        "gst_registered": True, "gst_basis": "accrual"}, connect)

    def tearDown(self):
        self.temp.cleanup()

    def post(self, payload):
        return post_journal(self.db, payload, connect)["journal_id"]

    def run_report(self):
        with closing(connect(self.db)) as db:
            return gst_reconciliation.reconcile(db, *Q1)

    def test_books_and_bas_agree(self):
        self.post(sale("s1", "2026-08-01", 10000, 1000))
        self.post(purchase("p1", "2026-08-02", 5000, 50))
        result = self.run_report()
        self.assertEqual((result["ledger_net_cents"], result["bas_net_cents"], result["difference_cents"]),
                         (950, 950, 0))
        self.assertTrue(result["reconciled"])
        self.assertEqual(result["items"], [])

    def test_pending_gst_is_an_unexplained_difference(self):
        self.post(sale("s1", "2026-08-01", 10000, 1000))
        jid = self.post(purchase("p1", "2026-08-02", 1000, 100, status="pending"))
        result = self.run_report()
        self.assertEqual(result["difference_cents"], -100)
        self.assertFalse(result["reconciled"])
        self.assertEqual(result["items"][0]["journal_id"], jid)
        self.assertIn("not reviewed", result["items"][0]["reason"])

    def test_settlement_and_timing_are_explained(self):
        self.post(sale("s1", "2026-09-30", 10000, 1000, attribution="2026-10-02"))
        self.post(journal("ato", "2026-08-21", [{"account": "820", "debit_cents": 700},
                                                {"account": "090", "credit_cents": 700}], "settlement", 0, 0))
        result = self.run_report()
        self.assertEqual(result["difference_cents"], 300)
        self.assertEqual(result["unexplained_cents"], 0)
        self.assertTrue(result["reconciled"])
        self.assertEqual(sorted(i["kind"] for i in result["items"]), ["settlement", "timing"])

    def test_reversed_journals_net_to_nothing(self):
        jid = self.post(sale("s1", "2026-08-01", 10000, 1000))
        reverse_journal(self.db, {"id": jid, "reason": "Wrong customer"}, connect)
        result = self.run_report()
        self.assertEqual((result["ledger_net_cents"], result["difference_cents"]), (0, 0))

    def test_opening_and_closing_balances(self):
        self.post(sale("s0", "2026-06-15", 10000, 1000))
        self.post(sale("s1", "2026-08-01", 20000, 2000))
        result = self.run_report()
        self.assertEqual((result["opening_balance_cents"], result["closing_balance_cents"]), (1000, 3000))

    def test_bas_report_includes_it_and_warns_when_unreconciled(self):
        self.post(purchase("p1", "2026-08-02", 1000, 100, status="pending"))
        result = report(self.db, "bas", *Q1, connect)
        self.assertFalse(result["gst_reconciliation"]["reconciled"])
        self.assertTrue(any("GST account" in w for w in result["warnings"]))


if __name__ == "__main__":
    unittest.main()
