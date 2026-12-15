"""Two statements for one account that cover the same days."""

import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.ledger.accounting_store import import_approved  # noqa: E402

FORMAL = [
    {"date": "01/07/2026", "description": "Rent", "debit": "100.00"},
    {"date": "02/07/2026", "description": "Coffee", "debit": "5.00"},
    {"date": "02/07/2026", "description": "Coffee", "debit": "5.00"},
    {"date": "03/07/2026", "description": "Customer", "credit": "200.00"},
]


class StatementOverlapTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.db = self.root / "db/accounting.db"
        self.import_file("formal.pdf", FORMAL)

    def tearDown(self):
        self.temp.cleanup()

    def import_file(self, name, rows):
        source = self.root / name
        source.write_text(name + str(rows))
        return import_approved(self.db, source, "bank", {"decision": "approved", "rows": rows})

    def count(self):
        with closing(sqlite3.connect(self.db)) as db:
            return db.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]

    def test_file_fully_covered_adds_nothing_and_is_kept(self):
        result = self.import_file("app-export.pdf", FORMAL[:3])

        self.assertEqual(result["new_transactions"], 0)
        self.assertEqual(result["existing_transactions"], 3)
        self.assertEqual(self.count(), 4)
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM imports").fetchone()[0], 2)

    def test_only_rows_not_in_the_books_are_added(self):
        later = {"date": "04/07/2026", "description": "Fuel", "debit": "60.00"}
        result = self.import_file("app-export.pdf", [FORMAL[3], later])

        self.assertEqual(result["new_transactions"], 1)
        self.assertEqual(self.count(), 5)

    def test_extra_identical_line_is_a_new_transaction(self):
        third_coffee = FORMAL[1:3] + [dict(FORMAL[1])]
        result = self.import_file("app-export.pdf", third_coffee)

        self.assertEqual(result["new_transactions"], 1)
        self.assertEqual(self.count(), 5)

    def test_same_date_and_amount_with_other_wording_is_refused(self):
        reworded = {"date": "01/07/2026", "description": "RENT PAYMENT REF 991", "debit": "100.00"}
        with self.assertRaisesRegex(ValueError, "same date and amount"):
            self.import_file("app-export.pdf", [reworded])
        self.assertEqual(self.count(), 4)


if __name__ == "__main__":
    unittest.main()
