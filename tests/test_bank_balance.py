"""Bank statement running balances: extract carries them, validate checks them."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.intake.extract import extract_rows  # noqa: E402
from scripts.intake.validate import check_running_balance  # noqa: E402

MAPPING = {
    "date": "Date",
    "description": "Description",
    "debit": "Debit",
    "credit": "Credit",
    "date_format": "%d/%m/%Y",
}

STATEMENT = (
    "Date,Description,Debit,Credit,Balance\n"
    "01/07/2025,Rent,100.00,,900.00\n"
    "02/07/2025,Salary,,50.00,950.00\n"
)


class ExtractBalanceTests(unittest.TestCase):
    def write_csv(self, text):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / "stmt.csv"
        path.write_text(text, encoding="utf-8")
        return path

    def test_balance_column_is_carried_on_each_row(self):
        path = self.write_csv(STATEMENT)

        rows = extract_rows(str(path), {**MAPPING, "balance_column": "Balance"})

        self.assertEqual([r["balance"] for r in rows], [900.0, 950.0])

    def test_csv_rows_are_tagged_as_csv_source(self):
        path = self.write_csv(STATEMENT)

        rows = extract_rows(str(path), MAPPING)

        self.assertTrue(all(r["source_type"] == "csv" for r in rows))

    def test_no_balance_column_means_no_balance_key(self):
        path = self.write_csv(STATEMENT)

        rows = extract_rows(str(path), MAPPING)

        self.assertTrue(all("balance" not in r for r in rows))


class RunningBalanceTests(unittest.TestCase):
    def test_consistent_chain_reconciles_from_opening(self):
        rows = [
            {"debit": 100.0, "credit": None, "balance": 900.0},
            {"debit": None, "credit": 50.0, "balance": 950.0},
        ]

        result = check_running_balance(rows, opening=1000.0)

        self.assertEqual(result["checked"], 2)
        self.assertEqual(result["mismatches"], [])
        self.assertIs(result["reconciled"], True)

    def test_break_is_reported_with_row_index(self):
        rows = [
            {"debit": 100.0, "credit": None, "balance": 900.0},
            {"debit": None, "credit": 50.0, "balance": 960.0},  # should be 950
        ]

        result = check_running_balance(rows, opening=1000.0)

        self.assertIs(result["reconciled"], False)
        self.assertEqual(
            result["mismatches"],
            [{"index": 1, "expected": 950.0, "balance": 960.0, "difference": -10.0}],
        )

    def test_first_row_unchecked_without_opening(self):
        rows = [
            {"debit": 100.0, "credit": None, "balance": 900.0},
            {"debit": None, "credit": 50.0, "balance": 950.0},
        ]

        result = check_running_balance(rows, opening=None)

        self.assertEqual(result["checked"], 1)
        self.assertEqual(result["unchecked"], 1)
        self.assertIs(result["reconciled"], True)

    def test_missing_balance_breaks_chain_instead_of_guessing(self):
        rows = [
            {"debit": 100.0, "credit": None, "balance": 900.0},
            {"debit": 20.0, "credit": None},  # no balance printed
            {"debit": None, "credit": 50.0, "balance": 930.0},
        ]

        result = check_running_balance(rows, opening=1000.0)

        self.assertEqual(result["checked"], 1)
        self.assertEqual(result["unchecked"], 2)
        self.assertEqual(result["mismatches"], [])

    def test_no_balances_reports_not_checked(self):
        rows = [{"debit": 100.0, "credit": None}]

        result = check_running_balance(rows, opening=1000.0)

        self.assertEqual(result["checked"], 0)
        self.assertIsNone(result["reconciled"])


class NewestFirstChainTests(unittest.TestCase):
    """Bank CSV exports often list newest first; the chain must still be found."""

    def test_newest_first_chain_reconciles_and_reports_order(self):
        rows = [
            {"debit": None, "credit": 50.0, "balance": 950.0},   # newest
            {"debit": 100.0, "credit": None, "balance": 900.0},  # oldest
        ]

        result = check_running_balance(rows, opening=1000.0)

        self.assertEqual(result["mismatches"], [])
        self.assertIs(result["reconciled"], True)
        self.assertEqual(result["order"], "newest_first")

    def test_newest_first_break_index_points_at_file_row(self):
        rows = [
            {"debit": None, "credit": 50.0, "balance": 960.0},   # newest, should be 950
            {"debit": 100.0, "credit": None, "balance": 900.0},  # oldest
        ]

        result = check_running_balance(rows, opening=1000.0)

        self.assertEqual(
            result["mismatches"],
            [{"index": 0, "expected": 950.0, "balance": 960.0, "difference": -10.0}],
        )
        self.assertEqual(result["order"], "newest_first")

    def test_printed_order_kept_when_it_ties_or_fits_better(self):
        rows = [
            {"debit": 100.0, "credit": None, "balance": 900.0},
            {"debit": None, "credit": 50.0, "balance": 950.0},
        ]

        result = check_running_balance(rows, opening=1000.0)

        self.assertEqual(result["order"], "oldest_first")


class ValidateCliBalanceTests(unittest.TestCase):
    def test_cli_reports_running_balance_break_as_issue(self):
        rows = [
            {"date": "01/07/2025", "description": "Rent", "debit": 100.0, "credit": None, "balance": 900.0},
            {"date": "02/07/2025", "description": "Salary", "debit": None, "credit": 50.0, "balance": 960.0},
        ]

        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "intake" / "validate.py"),
             "--rows", json.dumps(rows), "--opening", "1000"],
            capture_output=True, text=True, check=False,
        )

        report = json.loads(proc.stdout)
        self.assertIs(report["checks"]["running_balance"]["reconciled"], False)
        self.assertIn("Running balance breaks at 1 row(s).", report["issues"])
        self.assertFalse(report["clean"])


class VerificationGateTests(unittest.TestCase):
    ROWS = [
        {"date": "01/07/2025", "description": "Rent", "debit": 100.0, "credit": None, "balance": 900.0},
        {"date": "02/07/2025", "description": "Salary", "debit": None, "credit": 50.0, "balance": 950.0},
    ]

    def run_validate(self, *extra):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "intake" / "validate.py"),
             "--rows", json.dumps(self.ROWS), *extra],
            capture_output=True, text=True, check=False,
        )
        return json.loads(proc.stdout)

    def test_without_opening_and_closing_file_is_unverified(self):
        self.ROWS = [{k: v for k, v in row.items() if k != "balance"} for row in VerificationGateTests.ROWS]
        report = self.run_validate()

        self.assertIs(report["verified"], False)
        self.assertFalse(report["clean"])
        self.assertTrue(any(issue.startswith("Not verified") for issue in report["issues"]))

    def test_opening_and_closing_that_tie_verify_the_file(self):
        report = self.run_validate("--opening", "1000", "--closing", "950")

        self.assertIs(report["verified"], True)
        self.assertTrue(report["clean"])

    def test_opening_and_closing_that_do_not_tie_fail_verification(self):
        report = self.run_validate("--opening", "1000", "--closing", "900")

        self.assertIs(report["verified"], False)
        self.assertFalse(report["clean"])

    def test_default_without_balances_reports_balance_status_not_available(self):
        self.ROWS = [{k: v for k, v in row.items() if k != "balance"} for row in VerificationGateTests.ROWS]
        report = self.run_validate()

        self.assertEqual(report["balance_status"], "not-available")

    def test_tying_balances_report_reconciled(self):
        report = self.run_validate("--opening", "1000", "--closing", "950")

        self.assertEqual(report["balance_status"], "reconciled")

    def test_non_tying_balances_report_mismatch(self):
        report = self.run_validate("--opening", "1000", "--closing", "900")

        self.assertEqual(report["balance_status"], "mismatch")


class BalancesOptionalTests(unittest.TestCase):
    """CSV/Excel without opening/closing: approvable when the rows are otherwise clean."""

    ROWS = [{**row, "source_type": "csv"} for row in VerificationGateTests.ROWS]

    def run_rows(self, rows, *extra):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "intake" / "validate.py"),
             "--rows", json.dumps(rows), "--balances-optional", *extra],
            capture_output=True, text=True, check=False,
        )
        return json.loads(proc.stdout)

    def run_validate(self, *extra):
        return self.run_rows(self.ROWS, *extra)

    def test_missing_balances_are_clean_but_not_verified(self):
        report = self.run_validate()

        self.assertIs(report["clean"], True)
        self.assertIs(report["verified"], False)
        self.assertEqual(report["balance_status"], "boundary-not-confirmed")
        self.assertFalse(any(issue.startswith("Not verified") for issue in report["issues"]))

    def test_tying_balances_still_verify(self):
        report = self.run_validate("--opening", "1000", "--closing", "950")

        self.assertIs(report["verified"], True)
        self.assertIs(report["clean"], True)

    def test_balances_that_do_not_tie_still_block_approval(self):
        report = self.run_validate("--opening", "1000", "--closing", "900")

        self.assertEqual(report["balance_status"], "mismatch")
        self.assertFalse(report["clean"])

    def test_running_balance_break_still_blocks_approval(self):
        rows = [
            {"date": "01/07/2025", "description": "Rent", "debit": 100.0, "credit": None, "balance": 900.0, "source_type": "csv"},
            {"date": "02/07/2025", "description": "Salary", "debit": None, "credit": 50.0, "balance": 960.0, "source_type": "csv"},
        ]
        report = self.run_rows(rows)

        self.assertFalse(report["clean"])
        self.assertIn("Running balance breaks at 1 row(s).", report["issues"])

    def test_pdf_rows_refuse_the_flag(self):
        rows = [{k: v for k, v in row.items() if k != "balance"} | {"source_type": "pdf"} for row in self.ROWS]
        report = self.run_rows(rows)

        self.assertIs(report["verified"], False)
        self.assertFalse(report["clean"])
        self.assertIn("--balances-optional refused: rows are not all from CSV/Excel.", report["issues"])
        self.assertTrue(any(issue.startswith("Not verified") for issue in report["issues"]))

    def test_untagged_rows_refuse_the_flag(self):
        rows = [{k: v for k, v in row.items() if k not in ("source_type", "balance")} for row in self.ROWS]
        report = self.run_rows(rows)

        self.assertFalse(report["clean"])

    def test_excel_rows_are_allowed(self):
        rows = [{**row, "source_type": "excel"} for row in self.ROWS]
        report = self.run_rows(rows)

        self.assertIs(report["clean"], True)


UNCHECKED_FLAG = "Accepted without opening and closing balances: not checked against the bank's balance."


class CsvAcceptedWithoutBalancesTests(unittest.TestCase):
    """CSV/Excel never need opening/closing balances, with or without the flag."""

    def run_rows(self, rows):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "intake" / "validate.py"), "--rows", json.dumps(rows)],
            capture_output=True, text=True, check=False,
        )
        return json.loads(proc.stdout)

    def test_csv_without_any_balance_is_accepted(self):
        rows = [{k: v for k, v in row.items() if k != "balance"} | {"source_type": "csv"}
                for row in VerificationGateTests.ROWS]
        report = self.run_rows(rows)

        self.assertIs(report["clean"], True, report["issues"])
        self.assertIs(report["verified"], False)
        self.assertEqual(report["flags"], [UNCHECKED_FLAG])

    def test_verified_csv_has_no_flag(self):
        rows = [{**row, "source_type": "csv"} for row in VerificationGateTests.ROWS]
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "intake" / "validate.py"), "--rows", json.dumps(rows),
             "--opening", "1000", "--closing", "950"], capture_output=True, text=True, check=False)
        self.assertEqual(json.loads(proc.stdout)["flags"], [])

    def test_pdf_without_any_balance_is_still_blocked(self):
        rows = [{k: v for k, v in row.items() if k != "balance"} | {"source_type": "pdf"}
                for row in VerificationGateTests.ROWS]
        self.assertFalse(self.run_rows(rows)["clean"])


class RunningBalanceOnlyTests(unittest.TestCase):
    """No opening/closing: a clean running balance on every row is accepted, flagged unconfirmed."""

    ROWS = [{**row, "source_type": "pdf"} for row in VerificationGateTests.ROWS]

    def run_rows(self, rows, *extra):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "intake" / "validate.py"),
             "--rows", json.dumps(rows), *extra],
            capture_output=True, text=True, check=False,
        )
        return json.loads(proc.stdout)

    def test_pdf_with_clean_running_balance_is_accepted_unconfirmed(self):
        report = self.run_rows(self.ROWS)

        self.assertIs(report["clean"], True)
        self.assertIs(report["verified"], False)
        self.assertEqual(report["balance_status"], "boundary-not-confirmed")

    def test_running_balance_break_still_blocks(self):
        rows = [dict(self.ROWS[0]), {**self.ROWS[1], "balance": 960.0}]
        report = self.run_rows(rows)

        self.assertFalse(report["clean"])
        self.assertEqual(report["balance_status"], "not-available")

    def test_a_row_without_balance_still_blocks(self):
        rows = [dict(self.ROWS[0]), {k: v for k, v in self.ROWS[1].items() if k != "balance"}]
        report = self.run_rows(rows)

        self.assertFalse(report["clean"])
        self.assertTrue(any(issue.startswith("Not verified") for issue in report["issues"]))

    def test_printed_balances_still_verify(self):
        report = self.run_rows(self.ROWS, "--opening", "1000", "--closing", "950")

        self.assertIs(report["verified"], True)
        self.assertEqual(report["balance_status"], "reconciled")


class DuplicateBalanceTests(unittest.TestCase):
    """Same line twice with different running balances is two real transactions."""

    def duplicate_issues(self, rows):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "intake" / "validate.py"), "--rows", json.dumps(rows)],
            capture_output=True, text=True, check=False,
        )
        return [i for i in json.loads(proc.stdout)["issues"] if "duplicate" in i]

    def test_same_line_with_different_balances_is_not_a_duplicate(self):
        rows = [
            {"date": "17/11/2026", "description": "Coffee", "debit": 5.0, "credit": None, "balance": 100.0},
            {"date": "17/11/2026", "description": "Coffee", "debit": 5.0, "credit": None, "balance": 95.0},
        ]

        self.assertEqual(self.duplicate_issues(rows), [])

    def test_same_line_with_same_balance_is_a_duplicate(self):
        rows = [
            {"date": "17/11/2026", "description": "Coffee", "debit": 5.0, "credit": None, "balance": 95.0},
            {"date": "17/11/2026", "description": "Coffee", "debit": 5.0, "credit": None, "balance": 95.0},
        ]

        self.assertEqual(len(self.duplicate_issues(rows)), 1)


if __name__ == "__main__":
    unittest.main()
