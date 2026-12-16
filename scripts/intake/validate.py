#!/usr/bin/env python3
"""
validate.py - Run mechanical accountant-style checks over a set of
extracted transaction rows and print a JSON report.

Note: row dates are expected in DD/MM/YYYY (the standard output format
produced by extract.py). --fy-start/--fy-end are still passed as
YYYY-MM-DD (ISO, unambiguous) and are parsed internally for comparison
against each row's DD/MM/YYYY date.

Usage:
    python3 validate.py --rows '<json>' [--opening 100.0] [--closing 500.0]
                         [--fy-start 2024-07-01] [--fy-end 2025-06-30]
                         [--balances-optional]

CSV/Excel rows never need opening and closing balances: without them the
file is not blocked (balance_status "not-available"), but every other check
still applies. --balances-optional is kept for old callers and is refused
for PDF or untagged rows.

Any file without opening and closing balances is also accepted when every
row has a running balance and the chain has no break (balance_status
"boundary-not-confirmed"; never "verified").
"""
import argparse
import json
import os
import sys
from collections import Counter
from datetime import datetime

TOLERANCE = 0.01
UNCHECKED_FLAG = "Accepted without opening and closing balances: not checked against the bank's balance."

# Only these row sources may skip opening/closing balances. PDF rows and
# rows with no source_type always need them.
BALANCE_OPTIONAL_SOURCES = ("csv", "excel")


def balances_optional_allowed(rows):
    """True only when every row came from a CSV or Excel source."""
    return all(row.get("source_type") in BALANCE_OPTIONAL_SOURCES for row in rows)


def load_rows(raw):
    if os.path.exists(raw):
        with open(raw, encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = json.loads(raw)

    if isinstance(data, dict) and "rows" in data:
        return data["rows"]
    return data


def _chain(rows, opening):
    """Walk rows in the given order. Returns (checked, unchecked, mismatches)."""
    checked = 0
    unchecked = 0
    mismatches = []
    previous = opening
    for i, row in enumerate(rows):
        balance = row.get("balance")
        if balance is None:
            unchecked += 1
            previous = None
            continue
        if previous is None:
            unchecked += 1
        else:
            debit = row.get("debit") or 0.0
            credit = row.get("credit") or 0.0
            expected = round(previous + credit - debit, 2)
            diff = round(expected - balance, 2)
            checked += 1
            if abs(diff) > TOLERANCE:
                mismatches.append({
                    "index": i,
                    "expected": expected,
                    "balance": balance,
                    "difference": diff,
                })
        previous = balance
    return checked, unchecked, mismatches


def check_running_balance(rows, opening=None):
    """Check each row's running balance against the previous one.

    Rows are tried in printed order (oldest first) and reversed (newest
    first, as many bank CSV exports list them). The order with fewer breaks
    wins; ties keep printed order. Reported indexes are file row positions.

    Row 1 (in chronological order) is checked against `opening` when given.
    A row with no balance breaks the chain: the next balance cannot be
    checked, so it is counted as unchecked rather than guessed at.
    """
    printed = _chain(rows, opening)
    last = len(rows) - 1
    reverse = _chain(list(reversed(rows)), opening)
    reverse_mismatches = [{**m, "index": last - m["index"]} for m in reverse[2]]

    if len(reverse[2]) < len(printed[2]):
        checked, unchecked, mismatches = reverse[0], reverse[1], reverse_mismatches
        order = "newest_first"
    else:
        checked, unchecked, mismatches = printed
        order = "oldest_first"
    return {
        "checked": checked,
        "unchecked": unchecked,
        "mismatches": mismatches,
        "reconciled": (not mismatches) if checked else None,
        "order": order,
    }


def running_balance_covers_all(rows, running):
    """True when every row carries a balance and the chain has no break.

    Then the file is accepted without printed opening/closing balances, as
    "boundary-not-confirmed": the rows agree with each other, but a missing
    line before the first or after the last row cannot be ruled out.
    """
    return bool(rows) and all(row.get("balance") is not None for row in rows) and not running["mismatches"]


def balance_status(reconciled):
    """Plain-language balance outcome: reconciled, mismatch or not-available."""
    if reconciled is True:
        return "reconciled"
    if reconciled is False:
        return "mismatch"
    return "not-available"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rows", required=True)
    parser.add_argument("--opening", type=float, default=None)
    parser.add_argument("--closing", type=float, default=None)
    parser.add_argument("--fy-start", default=None)
    parser.add_argument("--fy-end", default=None)
    parser.add_argument("--balances-optional", action="store_true")
    args = parser.parse_args()

    try:
        rows = load_rows(args.rows)
    except Exception as e:
        print(json.dumps({"error": f"Could not parse rows: {e}"}))
        sys.exit(1)

    balances_optional = balances_optional_allowed(rows)  # CSV/Excel never need opening/closing
    report = {
        "row_count": len(rows),
        "balances_optional": balances_optional,
        "checks": {},
    }

    total_debit = 0.0
    total_credit = 0.0
    negative_values = []
    zero_value_rows = []
    both_set_rows = []
    empty_description_rows = []
    seen = Counter()
    duplicates = []
    dates = []
    out_of_range = []

    for i, row in enumerate(rows):
        debit = row.get("debit")
        credit = row.get("credit")
        desc = (row.get("description") or "").strip()
        date_str = row.get("date")

        if debit is not None:
            total_debit += debit
            if debit < 0:
                negative_values.append({"index": i, "field": "debit", "value": debit})
            if debit == 0:
                zero_value_rows.append(i)
        if credit is not None:
            total_credit += credit
            if credit < 0:
                negative_values.append({"index": i, "field": "credit", "value": credit})
            if credit == 0:
                zero_value_rows.append(i)

        if debit is not None and credit is not None:
            both_set_rows.append(i)

        if not desc:
            empty_description_rows.append(i)

        # With a running balance, identical lines at different balances are separate transactions.
        key = (date_str, desc, debit, credit, row.get("balance"))
        seen[key] += 1

        if date_str:
            try:
                d = datetime.strptime(date_str, "%d/%m/%Y")
                dates.append(d)
            except ValueError:
                pass

        if args.fy_start and args.fy_end and date_str:
            try:
                d = datetime.strptime(date_str, "%d/%m/%Y")
                fy_start = datetime.strptime(args.fy_start, "%Y-%m-%d")
                fy_end = datetime.strptime(args.fy_end, "%Y-%m-%d")
                if not (fy_start <= d <= fy_end):
                    out_of_range.append({"index": i, "date": date_str})
            except ValueError:
                pass

    for key, count in seen.items():
        if count > 1:
            duplicates.append({"row": {"date": key[0], "description": key[1], "debit": key[2], "credit": key[3], "balance": key[4]}, "count": count})

    report["checks"]["total_debit"] = round(total_debit, 2)
    report["checks"]["total_credit"] = round(total_credit, 2)
    report["checks"]["negative_values"] = negative_values
    report["checks"]["zero_value_rows"] = zero_value_rows
    report["checks"]["rows_with_both_debit_and_credit"] = both_set_rows
    report["checks"]["empty_description_rows"] = empty_description_rows
    report["checks"]["duplicate_rows"] = duplicates
    report["checks"]["transactions_outside_fy_range"] = out_of_range

    if args.opening is not None and args.closing is not None:
        expected_closing = args.opening + total_credit - total_debit
        diff = round(expected_closing - args.closing, 2)
        reconciled = abs(diff) <= TOLERANCE
        report["checks"]["balance_reconciliation"] = {
            "opening": args.opening,
            "closing_expected": round(expected_closing, 2),
            "closing_given": args.closing,
            "difference": diff,
            "reconciled": reconciled,
        }
    else:
        report["checks"]["balance_reconciliation"] = {
            "reconciled": None,
            "note": "opening/closing balance not provided",
        }

    report["checks"]["running_balance"] = check_running_balance(rows, args.opening)

    if dates:
        span_days = (max(dates) - min(dates)).days
        looks_like_full_month = span_days >= 25
        report["checks"]["suspiciously_few_transactions"] = {
            "flag": looks_like_full_month and len(rows) < 5,
            "row_count": len(rows),
            "date_span_days": span_days,
        }
    else:
        report["checks"]["suspiciously_few_transactions"] = {
            "flag": len(rows) < 5,
            "row_count": len(rows),
            "date_span_days": None,
        }

    issues = []
    if negative_values:
        issues.append(f"{len(negative_values)} row(s) with negative debit/credit values.")
    if zero_value_rows:
        issues.append(f"{len(zero_value_rows)} row(s) with zero-value debit/credit.")
    if both_set_rows:
        issues.append(f"{len(both_set_rows)} row(s) have both debit and credit set.")
    if empty_description_rows:
        issues.append(f"{len(empty_description_rows)} row(s) with empty description.")
    if duplicates:
        issues.append(f"{len(duplicates)} duplicate row group(s) found.")
    if out_of_range:
        issues.append(f"{len(out_of_range)} row(s) fall outside the given financial year range.")
    if report["checks"]["balance_reconciliation"].get("reconciled") is False:
        issues.append("Balance does not reconcile with opening/closing values.")
    reconciled = report["checks"]["balance_reconciliation"].get("reconciled")
    running = report["checks"]["running_balance"]
    chain_only = reconciled is None and running_balance_covers_all(rows, running)
    report["balance_status"] = "boundary-not-confirmed" if chain_only else balance_status(reconciled)
    if args.balances_optional and not balances_optional:
        issues.append("--balances-optional refused: rows are not all from CSV/Excel.")
    if reconciled is None and not balances_optional and not chain_only:
        issues.append("Not verified: opening and closing balance not supplied.")
    if running["mismatches"]:
        issues.append(f"Running balance breaks at {len(running['mismatches'])} row(s).")
    if report["checks"]["suspiciously_few_transactions"]["flag"]:
        issues.append("Suspiciously few transactions for a file that appears to span a full month.")

    report["issues"] = issues
    # Accepted but not checked against the bank's balance: shown to the user, does not block.
    report["flags"] = [UNCHECKED_FLAG] if reconciled is None and (balances_optional or chain_only) else []
    report["verified"] = report["checks"]["balance_reconciliation"].get("reconciled") is True
    report["clean"] = len(issues) == 0

    print(json.dumps(report, indent=2, default=str))


if __name__ == "__main__":
    main()
