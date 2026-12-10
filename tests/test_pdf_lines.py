"""Generic PDF statement lines: date, description, amount, balance. Order and direction come from the balance chain."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.intake.pdf_lines import read_transactions  # noqa: E402


class SignedNewestFirstTests(unittest.TestCase):
    """CBA-style: signed amounts, newest line first."""

    TEXT = "\n".join([
        "Date Transaction details Amount Balance",
        "04 Dec 2026 Rent $-193.99 $5397.00",
        "03 Dec 2026 Transfer $-37.00 $5590.99",
        "02 Dec 2026 Salary $100.00 $5627.99",
        "Page 1 of 1",
    ])

    def test_reads_oldest_first_with_signed_direction(self):
        rows = read_transactions(self.TEXT)

        self.assertEqual([r["date"] for r in rows], ["02/12/2026", "03/12/2026", "04/12/2026"])
        self.assertEqual([r["description"] for r in rows], ["Salary", "Transfer", "Rent"])
        self.assertEqual([r["credit"] for r in rows], [100.0, None, None])
        self.assertEqual([r["debit"] for r in rows], [None, 37.0, 193.99])
        self.assertEqual([r["balance"] for r in rows], [5627.99, 5590.99, 5397.00])


class UnsignedPrintedOrderTests(unittest.TestCase):
    """NAB-style: unsigned amounts, oldest line first. Direction comes from the balance."""

    TEXT = "\n".join([
        "Start Balance $1,000.00",
        "01 Jul 26 Rent $100.00 $900.00",
        "02 Jul 26 Salary $50.00 $950.00 CR",
    ])

    def test_direction_taken_from_balance_change(self):
        rows = read_transactions(self.TEXT)

        self.assertEqual([r["date"] for r in rows], ["01/07/2026", "02/07/2026"])
        self.assertEqual([r["debit"] for r in rows], [100.0, None])
        self.assertEqual([r["credit"] for r in rows], [None, 50.0])

    def test_dr_suffix_on_balance_is_negative(self):
        rows = read_transactions(
            "Start Balance $99.00\n01 Jul 26 Rent $100.00 $1.00 DR\n02 Jul 26 Salary $1.00 $0.00"
        )

        self.assertEqual(rows[0]["balance"], -1.0)
        self.assertEqual(rows[0]["debit"], 100.0)
        self.assertEqual(rows[1]["credit"], 1.0)

    def test_unsigned_first_line_without_opening_is_refused(self):
        # $100 ending at $900 could be a debit from $1000 or a credit from $800.
        with self.assertRaisesRegex(ValueError, "opening balance"):
            read_transactions("01 Jul 26 Rent $100.00 $900.00\n02 Jul 26 Salary $50.00 $950.00")


class ChainFailureTests(unittest.TestCase):
    def test_dropped_middle_line_is_refused(self):
        text = "\n".join([
            "Start Balance $1,000.00",
            "01 Jul 26 Rent $100.00 $900.00",
            "02 Jul 26 Gap $20.00 $880.00",
            "03 Jul 26 Salary $50.00 $930.00",
        ])
        text_missing_middle = "\n".join([
            "Start Balance $1,000.00",
            "01 Jul 26 Rent $100.00 $900.00",
            "03 Jul 26 Salary $50.00 $930.00",
        ])

        self.assertEqual(len(read_transactions(text)), 3)
        with self.assertRaisesRegex(ValueError, "balance"):
            read_transactions(text_missing_middle)

    def test_date_led_line_without_balance_is_refused(self):
        text = "01 Jul 26 Rent $100.00 $900.00\n02 Jul 26 Salary $50.00"

        with self.assertRaisesRegex(ValueError, "unrecognised"):
            read_transactions(text)

    def test_no_transactions_returns_empty(self):
        self.assertEqual(read_transactions("Account statement\nPage 1 of 1"), [])


class PrintedSummaryTests(unittest.TestCase):
    BASE = [
        "Start Balance $1,000.00",
        "01 Jul 26 Rent $100.00 $900.00",
        "02 Jul 26 Salary $50.00 $950.00 CR",
        "Total Credits $50.00",
        "Total Debits $100.00",
        "End Balance $950.00 CR",
    ]

    def test_summary_that_ties_is_accepted(self):
        rows = read_transactions("\n".join(self.BASE))

        self.assertEqual(len(rows), 2)

    def test_summary_that_does_not_tie_is_refused(self):
        bad = [line.replace("Total Credits $50.00", "Total Credits $55.00") for line in self.BASE]

        with self.assertRaisesRegex(ValueError, "summary"):
            read_transactions("\n".join(bad))


if __name__ == "__main__":
    unittest.main()
