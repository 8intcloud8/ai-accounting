"""PAYG instalments on the BAS: T7 amount or T1 x T2 rate, carried to 5A/5B and 8A/8B."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.ledger.accounting_store import connect  # noqa: E402
from scripts.ledger.product_store import audit, post_journal, report, setup  # noqa: E402
from scripts.bas import bas_labels  # noqa: E402
from scripts.ledger import lock_date  # noqa: E402
from scripts.bas import payg_instalments  # noqa: E402

SOURCE = {"url": "https://www.ato.gov.au/x", "section": "GST", "accessed": "2026-11-12"}
Q1 = ("2026-07-01", "2026-09-30")


def sale(ref, day, net, gst):
    return {"date": day, "reference": ref, "description": "Sale",
            "lines": [{"account": "610", "debit_cents": net + gst}, {"account": "200", "credit_cents": net},
                      {"account": "820", "credit_cents": gst}],
            "gst": {"label": "sale", "gross_cents": net + gst, "gst_cents": gst, "status": "reviewed",
                    "attribution_date": day, "evidence": "Invoice", "source": SOURCE}}


class PaygInstalmentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "db/accounting.db"
        setup(self.db, {"business_id": "ex", "legal_name": "Ex", "entity_type": "sole_trader",
                        "gst_registered": True, "gst_basis": "accrual"}, connect)
        post_journal(self.db, sale("s1", "2026-08-01", 2010000, 201000), connect)
        post_journal(self.db, sale("s2", "2026-10-01", 500000, 50000), connect)  # next quarter

    def tearDown(self):
        self.temp.cleanup()

    def save(self, **payload):
        return payg_instalments.save(self.db, dict(start=Q1[0], end=Q1[1], evidence="ATO instalment notice",
                                                   **payload), connect, audit)

    def test_rate_option_uses_income_from_the_books_without_gst(self):
        # ATO worked example: $20,100 x 1.7% = $341.70, so 341 at T11 and 5A.
        result = self.save(option="rate", t2_percent="1.7")
        self.assertEqual(result["labels"], {"T1": 20100, "T2": "1.7", "T11": 341, "5A": 341, "5B": 0})
        self.assertTrue(any("investment income" in w for w in result["warnings"]))

    def test_amount_option_and_variation(self):
        self.assertEqual(self.save(option="amount", t7_cents=120000)["labels"],
                         {"T7": 1200, "5A": 1200, "5B": 0})
        varied = self.save(option="amount", t7_cents=120000, t8_cents=300000, t9_cents=50000, t4_reason="23")
        self.assertEqual(varied["labels"]["5A"], 500)
        self.assertEqual(varied["labels"]["T9"], 500)

    def test_negative_variation_enters_zero_and_allows_a_credit(self):
        result = self.save(option="amount", t7_cents=120000, t8_cents=0, t9_cents=-30000, t4_reason="21",
                           credit_5b_cents=30000, credit_evidence="Q1 and Q2 instalments paid")
        self.assertEqual(result["labels"]["T9"], 0)
        self.assertEqual((result["labels"]["5A"], result["labels"]["5B"]), (0, 300))

    def test_variation_needs_a_reason_code(self):
        with self.assertRaisesRegex(ValueError, "T4"):
            self.save(option="amount", t7_cents=120000, t9_cents=50000)
        with self.assertRaisesRegex(ValueError, "T4"):
            self.save(option="rate", t2_percent="1.7", t3_percent="1.0")

    def test_credit_only_with_a_variation(self):
        with self.assertRaisesRegex(ValueError, "5B"):
            self.save(option="amount", t7_cents=120000, credit_5b_cents=100, credit_evidence="x")

    def test_locked_period_refuses_saving(self):
        lock_date.set_lock(self.db, {"date": "2026-09-30", "reason": "Q1 lodged"}, connect, audit)
        with self.assertRaisesRegex(ValueError, "locked"):
            self.save(option="amount", t7_cents=120000)

    def test_bas_report_carries_5a_into_8a_and_9(self):
        self.save(option="rate", t2_percent="1.7")
        labels = report(self.db, "bas", *Q1, connect)["bas_labels"]
        self.assertEqual((labels["5A"], labels["8A"], labels["9"]), (341, 2010 + 341, 2010 + 341))

    def test_registered_for_instalments_but_none_saved_blocks(self):
        from scripts.bas.bas_applicability import save_registrations

        save_registrations(self.db, {"business_id": "ex", "answers": [
            {"topic": "payg_instalments", "answer": "yes", "evidence": "User", "provenance": "user_confirmed"}]},
            connect, audit)
        blockers = report(self.db, "bas", *Q1, connect)["blockers"]
        self.assertTrue(any("save-payg-instalment" in b for b in blockers))

    def test_summary_totals(self):
        labels = bas_labels.summary_totals({"1A": 100, "1B": 30, "W5": 20, "5A": 50, "5B": 10})
        self.assertEqual((labels["4"], labels["8A"], labels["8B"], labels["9"]), (20, 170, 40, 130))


if __name__ == "__main__":
    unittest.main()
