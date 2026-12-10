"""Read transactions from text-based statement PDFs, for any bank.

Each transaction is one line: date, description, amount, balance. No column
layout is assumed. Every balance must move by its printed amount, so the reader
keeps whichever order (printed or reversed) makes every balance match. Printed
summary totals, when present, must tie as well. Anything that does not tie is
refused rather than guessed.
"""
import re
from datetime import datetime
from decimal import Decimal

DATE = r"(\d{1,2} [A-Za-z]{3} \d{2,4}|\d{2}/\d{2}/\d{4})"
MONEY = r"(\$?-?[\d,]+\.\d{2}(?: ?(?:CR|DR))?)"
LINE = re.compile(rf"^{DATE} (.+?) {MONEY} {MONEY}$")
DATE_START = re.compile(rf"^{DATE}\s")
DATE_FORMATS = ("%d %b %y", "%d %b %Y", "%d/%m/%Y")
SUMMARY_LABELS = {
    "opening": "Start Balance|Opening balance",
    "closing": "End Balance|Closing balance",
    "credits": "Total Credits",
    "debits": "Total Debits",
}


def read_transactions(text):
    """Return oldest-first rows: date (DD/MM/YYYY), description, debit, credit, balance."""
    rows = _transactions(text)
    if not rows:
        return []
    summary = _summary(text)
    ordered = _ordered(rows)
    out = _with_directions(ordered, summary.get("opening"))
    _check_summary(out, summary)
    return out


def _money(text):
    value = Decimal(re.sub(r"[^\d.]", "", text))
    negative = "-" in text or text.endswith("DR")
    return -value if negative else value


def _date(text):
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).strftime("%d/%m/%Y")
        except ValueError:
            continue
    raise ValueError(f"Statement date unreadable: {text}")


def _transactions(text):
    rows = []
    for line in text.splitlines():
        line = line.strip()
        match = LINE.match(line)
        if match:
            rows.append({
                "date": _date(match[1]),
                "description": match[2].strip(),
                "amount": _money(match[3]),
                "balance": _money(match[4]),
            })
        elif DATE_START.match(line):
            raise ValueError(f"Statement line unrecognised: {line}")
    # A statement that prints any minus sign uses signed amounts for every line
    # (credit positive, debit negative). Otherwise amounts are unsigned magnitudes.
    signed = any(row["amount"] < 0 for row in rows)
    for row in rows:
        row["signed"] = signed
        row["amount"] = row["amount"] if signed else abs(row["amount"])
    return rows


def _breaks(ordered):
    """Rows whose balance change does not equal their amount (oldest-first input)."""
    broken = []
    for previous, row in zip(ordered, ordered[1:]):
        change = row["balance"] - previous["balance"]
        if row["signed"]:
            tied = change == row["amount"]
        else:
            tied = abs(change) == row["amount"]
        if not tied:
            broken.append(row)
    return broken


def _ordered(rows):
    """Printed order if balances tie that way, else reversed. Refuse if neither ties."""
    if len(rows) < 2:
        return rows
    for candidate in (rows, rows[::-1]):
        if not _breaks(candidate):
            return candidate
    first = _breaks(rows)[0]
    raise ValueError(
        f"Running balance does not match amounts; first mismatch {first['date']} {first['description']}"
    )


def _with_directions(ordered, opening):
    """Debit/credit per row. Signed amounts give direction; unsigned take it from the balance."""
    out = []
    previous_balance = opening
    for row in ordered:
        if row["signed"]:
            change = row["amount"]
        elif previous_balance is not None:
            change = row["balance"] - previous_balance
        else:
            raise ValueError("Debit or credit unknown for first unsigned line; opening balance needed")
        previous_balance = row["balance"]
        out.append({
            "date": row["date"],
            "description": row["description"],
            "debit": float(-change) if change < 0 else None,
            "credit": float(change) if change > 0 else None,
            "balance": float(row["balance"]),
        })
    return out


def _summary(text):
    found = {}
    for key, labels in SUMMARY_LABELS.items():
        match = re.search(rf"(?:{labels})\s+{MONEY}", text, re.IGNORECASE)
        if match:
            found[key] = _money(match[1])
    return found


def _check_summary(rows, summary):
    if not summary:
        return
    credits = round(sum(r["credit"] or 0.0 for r in rows), 2)
    debits = round(sum(r["debit"] or 0.0 for r in rows), 2)
    problems = []
    if "credits" in summary and round(float(summary["credits"]), 2) != credits:
        problems.append("total credits")
    if "debits" in summary and round(float(summary["debits"]), 2) != debits:
        problems.append("total debits")
    if "opening" in summary and "closing" in summary:
        if round(float(summary["opening"]) + credits - debits, 2) != round(float(summary["closing"]), 2):
            problems.append("opening, closing")
    if problems:
        raise ValueError("Printed summary does not match transactions: " + ", ".join(problems))
