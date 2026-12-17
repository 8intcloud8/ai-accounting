"""ATO: purchases of $82.50 or less (GST-inclusive) need no tax invoice to claim the GST credit."""

import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.ledger.accounting_store import connect, import_approved  # noqa: E402
from scripts.ledger.product_store import post_journal, setup  # noqa: E402

SOURCE = {"url": "https://www.ato.gov.au/businesses-and-organisations/gst-excise-and-indirect-taxes/gst",
          "section": "GST", "accessed": "2026-11-12"}


def zero_credit(cents, evidence, tid=1):
    return {"date": "2026-07-01", "reference": f"r{cents}", "description": "Officeworks", "transaction_id": tid,
            "lines": [{"account": "453", "debit_cents": cents}, {"account": "090", "credit_cents": cents}],
            "gst": {"label": "purchase", "gross_cents": cents, "gst_cents": 0, "status": "reviewed",
                    "attribution_date": "2026-07-01", "evidence": evidence, "source": SOURCE}}


class SmallPurchaseGstTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = Path(temp.name) / "db/accounting.db"
        setup(self.db, {"business_id": "x", "legal_name": "X", "entity_type": "company",
                        "gst_registered": True, "gst_basis": "accrual"}, connect)
        source = Path(temp.name) / "s.csv"
        source.write_text("s")
        import_approved(self.db, source, "bank", {"decision": "approved", "rows": [
            {"date": "01/07/2026", "description": "OFFICEWORKS", "debit": "26.00"},
            {"date": "01/07/2026", "description": "JB HI FI", "debit": "90.00"}]})

    def test_no_invoice_is_not_a_reason_to_drop_a_small_credit(self):
        with self.assertRaisesRegex(ValueError, r"\$82\.50 or less"):
            post_journal(self.db, zero_credit(2600, "No GST credit without the supplier invoice."), connect)

    def test_missing_receipt_wording_is_refused_too(self):
        with self.assertRaisesRegex(ValueError, r"\$82\.50 or less"):
            post_journal(self.db, zero_credit(2600, "No GST credit without the supporting receipt."), connect)

    def test_gst_free_small_purchase_is_allowed(self):
        post_journal(self.db, zero_credit(2600, "GST-free: basic food."), connect)
        with closing(connect(self.db)) as c:
            self.assertEqual(c.execute("SELECT gst_cents FROM gst_items").fetchone()[0], 0)

    def test_user_choice_to_leave_the_credit_out_is_allowed(self):
        post_journal(self.db, zero_credit(2600, "User chose to leave the credit out; no invoice held."), connect)

    def test_unitemised_wording_is_refused_too(self):
        with self.assertRaisesRegex(ValueError, r"\$82\.50 or less"):
            post_journal(self.db, zero_credit(2600, "Card amount supports cost, while the taxable content of the "
                                                    "goods remains unidentified. No input credit included."), connect)

    def test_user_confirming_the_purpose_is_not_a_choice_to_drop_the_credit(self):
        with self.assertRaisesRegex(ValueError, r"\$82\.50 or less"):
            post_journal(self.db, zero_credit(1851, "User confirmed business trip meals. GST charged is not "
                                                    "itemised; no input credit included."), connect)

    def test_supplier_with_an_arn_is_allowed(self):
        post_journal(self.db, zero_credit(2600, "Overseas supplier quotes an ARN; no GST credit for business."), connect)

    def test_over_threshold_without_invoice_may_be_left_out(self):
        post_journal(self.db, zero_credit(9000, "No tax invoice held, so no GST credit.", tid=2), connect)


if __name__ == "__main__":
    unittest.main()
