"""Fixed asset register and small business (simplified) tax depreciation."""

import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.ledger.accounting_store import connect  # noqa: E402
from scripts.ledger.product_store import audit, report, setup  # noqa: E402
from scripts.bas import bas_labels  # noqa: E402
from scripts.ledger import fixed_assets  # noqa: E402

FY25 = ("2024-07-01", "2025-06-30")
FY26 = ("2025-07-01", "2026-06-30")


class FixedAssetTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "db/accounting.db"
        setup(self.db, {"business_id": "ex", "legal_name": "Ex", "entity_type": "sole_trader",
                        "gst_registered": True, "gst_basis": "cash"}, connect)
        with closing(connect(self.db)) as db, db:
            bas_labels.set_eligibility(db, {"gst_turnover_under_10m": True, "evidence": "User"})

    def tearDown(self):
        self.temp.cleanup()

    def add(self, name, cost, day, use=100, account="720"):
        return fixed_assets.save(self.db, {"name": name, "account": account, "cost_cents": cost,
                                           "first_use_date": day, "business_use_percent": use,
                                           "evidence": f"{name} invoice"}, connect, audit)

    def schedule(self, year):
        with closing(connect(self.db)) as db:
            return fixed_assets.schedule(db, *year)

    def test_asset_under_threshold_is_written_off_for_its_business_share(self):
        self.add("Laptop", 300000, "2025-09-01", use=80)
        result = self.schedule(FY26)
        self.assertEqual(result["assets"][0]["treatment"], "instant asset write-off")
        self.assertEqual(result["assets"][0]["deduction_cents"], 240000)
        self.assertEqual(result["total_deduction_cents"], 240000)
        self.assertEqual(self.schedule(FY25)["total_deduction_cents"], 0)  # not yet used

    def test_asset_at_threshold_goes_to_the_pool_15_then_30_percent(self):
        self.add("Ute fitout", 4000000, "2024-10-01")
        first = self.schedule(FY25)
        self.assertEqual(first["pool"], {"opening_cents": 0, "additions_cents": 4000000,
                                         "deduction_cents": 600000, "closing_cents": 3400000})
        second = self.schedule(FY26)
        self.assertEqual(second["pool"]["deduction_cents"], 1020000)  # 30% of 34,000
        self.assertEqual(second["pool"]["closing_cents"], 2380000)

    def test_pool_balance_under_threshold_is_written_off(self):
        self.add("Machine", 2100000, "2024-07-01")  # 21,000 - 15% = 17,850 closing
        self.assertEqual(self.schedule(FY26)["pool"]["deduction_cents"], 1785000)
        self.assertEqual(self.schedule(FY26)["pool"]["closing_cents"], 0)

    def test_unconfirmed_turnover_gives_no_figure(self):
        with closing(connect(self.db)) as db, db:
            db.execute("DELETE FROM reporting_eligibility")
        self.add("Laptop", 300000, "2025-09-01")
        result = self.schedule(FY26)
        self.assertIsNone(result["total_deduction_cents"])
        self.assertTrue(result["blockers"])

    def test_later_years_are_marked_check(self):
        self.add("Laptop", 300000, "2026-08-01")
        result = self.schedule(("2026-07-01", "2027-06-30"))
        self.assertEqual(result["total_deduction_cents"], 300000)
        self.assertTrue(any("check" in c for c in result["checks"]))

    def test_validation(self):
        with self.assertRaisesRegex(ValueError, "asset account"):
            self.add("Laptop", 300000, "2025-09-01", account="429")
        with self.assertRaisesRegex(ValueError, "business_use_percent"):
            self.add("Laptop", 300000, "2025-09-01", use=120)
        with self.assertRaisesRegex(ValueError, "financial year"):
            with closing(connect(self.db)) as db:
                fixed_assets.schedule(db, "2025-07-01", "2025-12-31")

    def test_tax_report_includes_the_schedule(self):
        self.add("Laptop", 300000, "2025-09-01")
        result = report(self.db, "tax", *FY26, connect)
        self.assertEqual(result["tax_depreciation"]["total_deduction_cents"], 300000)


if __name__ == "__main__":
    unittest.main()
