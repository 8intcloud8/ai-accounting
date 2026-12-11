"""A purchase over $82.50 with no tax invoice is recorded; only its GST credit waits."""

import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.ledger.accounting_store import connect, import_approved  # noqa: E402
from scripts.ledger.product_store import post_journal, setup  # noqa: E402
from scripts.bas import bas_dashboard  # noqa: E402

SOURCE = {"url": "https://www.ato.gov.au/businesses-and-organisations/gst-excise-and-indirect-taxes/gst",
          "section": "Tax invoices", "accessed": "2026-11-22"}


class NoInvoiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.db = root / "db/accounting.db"
        setup(self.db, {"business_id": "x", "legal_name": "X", "entity_type": "sole_trader",
                        "gst_registered": True, "gst_basis": "cash"}, connect)
        source = root / "s.csv"
        source.write_text("s")
        import_approved(self.db, source, "bank", {"decision": "approved", "rows": [
            {"date": "01/07/2026", "description": "OFFICEWORKS", "debit": "110.00"}]})

    def tearDown(self):
        self.temp.cleanup()

    def test_gst_counts_in_the_bas_but_is_flagged_until_the_invoice_comes(self):
        from scripts.reports import master_workbook
        from openpyxl import load_workbook
        from scripts.ledger.product_store import status_report

        result = post_journal(self.db, {
            "date": "2026-07-01", "reference": "ow", "description": "Officeworks", "transaction_id": 1,
            "lines": [{"account": "453", "debit_cents": 10000}, {"account": "820", "debit_cents": 1000},
                      {"account": "090", "credit_cents": 11000}],
            "gst": {"label": "purchase", "gross_cents": 11000, "gst_cents": 1000, "status": "reviewed",
                    "attribution_date": "2026-07-01", "evidence": "Bank line", "source": SOURCE}}, connect)
        self.assertEqual(result["gst_status"], "reviewed")
        self.assertIn("without a tax invoice", result["invoice_missing"])
        self.assertEqual(bas_dashboard.snapshot(self.db, "2026-07-01", "2026-09-30")["labels"]["1B"], 10)
        import sqlite3

        with closing(connect(self.db)) as db:
            db.row_factory = sqlite3.Row
            codes = [p["code"] for p in status_report(db, "2026-07-01", "2026-09-30")["problems"]]
        self.assertIn("invoices_missing", codes)
        out = master_workbook.build(self.db, "2026-07-01", "2026-09-30", Path(self.temp.name) / "b.xlsx")
        book = load_workbook(out)
        sheet = book["GST items"]
        header = [c.value for c in sheet[1]]
        row = dict(zip(header, next(sheet.iter_rows(min_row=2, values_only=True))))
        self.assertEqual((row["Status"], row["1B"]), ("No invoice yet", 10))
        bas_text = " ".join(str(c.value) for r in book["BAS"].iter_rows() for c in r if c.value)
        self.assertIn("Included but not confirmed", bas_text)

    def test_small_purchase_still_claims_without_invoice(self):
        import_approved(self.db, Path(self.temp.name) / "s.csv", "bank2", {"decision": "approved", "rows": [
            {"date": "02/07/2026", "description": "CAFE", "debit": "55.00"}]})
        result = post_journal(self.db, {
            "date": "2026-07-02", "reference": "cafe", "description": "Stationery", "transaction_id": 2,
            "lines": [{"account": "461", "debit_cents": 5000}, {"account": "820", "debit_cents": 500},
                      {"account": "090", "credit_cents": 5500}],
            "gst": {"label": "purchase", "gross_cents": 5500, "gst_cents": 500, "status": "reviewed",
                    "attribution_date": "2026-07-02", "evidence": "Receipt", "source": SOURCE}}, connect)
        self.assertNotIn("gst_held_cents", result)
        self.assertEqual(result["gst_status"], "reviewed")


if __name__ == "__main__":
    unittest.main()
