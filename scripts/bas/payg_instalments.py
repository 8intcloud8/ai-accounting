"""PAYG instalments on the activity statement: T labels, then 5A and 5B.

Option 1 (amount): pay the ATO's amount at T7, or a varied amount at T9 with the
estimated tax at T8 and a reason code at T4. 5A is T7, or T9 when varied.
Option 2 (rate): instalment income at T1 times the ATO rate at T2 (or a varied rate at
T3 with a reason code at T4) gives T11, which goes to 5A.
A negative varied amount is entered as 0 at T9; a credit for earlier instalments of the
year may then be claimed at 5B.

Source: ATO, "PAYG instalments - how to complete your activity statement"
(ato-library/payg_instalments_how_to_complete_your_activity_statement_Web_*.pdf, pp. 2-5;
https://www.ato.gov.au/forms-and-instructions/payg-instalments-how-to-complete-your-activity-statement).
T1 is worked out from the books: "generally, your instalment income is your gross business
and investment income, excluding GST" (p. 3). The ATO's T7, T2 and any 5B credit are read
from the ATO notice or prefilled BAS, never guessed.
"""

import json
from contextlib import closing
from decimal import Decimal, InvalidOperation

from scripts.ledger import lock_date
from scripts.bas.bas_labels import whole_dollars

SCHEMA = """
CREATE TABLE IF NOT EXISTS payg_instalments (
 start TEXT NOT NULL, end TEXT NOT NULL, payload_json TEXT NOT NULL,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(start,end));
"""
SOURCE = ("ATO, PAYG instalments - how to complete your activity statement, pp. 2-5; "
          "https://www.ato.gov.au/forms-and-instructions/payg-instalments-how-to-complete-your-activity-statement")
OPTIONS = {"amount": "amount", "rate": "rate", 1: "amount", 2: "rate", "1": "amount", "2": "rate"}


def _cents(payload, key, signed=False):
    value = payload.get(key)
    if value is None:
        return None
    if type(value) is not int or (value < 0 and not signed):
        raise ValueError(f"{key} must be whole cents" + ("" if signed else ", zero or more"))
    return value


def _rate(payload, key):
    value = payload.get(key)
    if value is None:
        return None
    try:
        rate = Decimal(str(value))
    except InvalidOperation:
        raise ValueError(f"{key} must be a percentage such as \"1.7\"") from None
    if not rate.is_finite() or not 0 <= rate <= 100:
        raise ValueError(f"{key} must be a percentage between 0 and 100")
    return str(rate)


def validate(payload):
    """The cleaned request; raises with a plain reason when it does not follow the ATO form."""
    option = OPTIONS.get(payload.get("option"))
    if option is None:
        raise ValueError("option must be \"amount\" (T7, option 1) or \"rate\" (T1 x T2, option 2)")
    evidence = payload.get("evidence")
    if not isinstance(evidence, str) or not evidence.strip():
        raise ValueError("Name the ATO notice or prefilled BAS the instalment figures come from")
    clean = {"option": option, "evidence": evidence.strip()}
    if option == "amount":
        clean["t7_cents"] = _cents(payload, "t7_cents")
        if clean["t7_cents"] is None:
            raise ValueError("Option 1 needs t7_cents, the ATO instalment amount")
        clean["t8_cents"] = _cents(payload, "t8_cents")
        clean["t9_cents"] = _cents(payload, "t9_cents", signed=True)
        varied = clean["t9_cents"] is not None
    else:
        clean["t2_percent"] = _rate(payload, "t2_percent")
        if clean["t2_percent"] is None:
            raise ValueError("Option 2 needs t2_percent, the ATO instalment rate")
        clean["t3_percent"] = _rate(payload, "t3_percent")
        clean["t1_cents"] = _cents(payload, "t1_cents")
        if clean["t1_cents"] is not None:
            clean["t1_evidence"] = _text(payload, "t1_evidence", "Say how T1 was worked out when you give t1_cents")
        varied = clean["t3_percent"] is not None
    if varied:
        clean["t4_reason"] = _text(payload, "t4_reason", "A varied instalment needs the T4 reason code")
    credit = _cents(payload, "credit_5b_cents")
    if credit:
        negative = option == "amount" and (clean["t9_cents"] or 0) < 0
        lower_rate = option == "rate" and varied and Decimal(clean["t3_percent"]) < Decimal(clean["t2_percent"])
        if not (negative or lower_rate):
            raise ValueError("5B credit is only for a negative varied amount (T9) or a lower varied rate (T3)")
        clean["credit_5b_cents"] = credit
        clean["credit_evidence"] = _text(payload, "credit_evidence", "Show how the 5B credit was worked out")
    return clean


def _text(payload, key, message):
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(message)
    return value.strip()


def save(path, payload, connect, audit):
    """Save the period's instalment figures (one record per period; saving again replaces)."""
    from scripts.ledger import product_store

    start, end = product_store.period(payload.get("start"), payload.get("end"))
    clean = validate(payload)
    with closing(connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        lock_date.check(db, end, "PAYG instalment")
        before = db.execute("SELECT payload_json FROM payg_instalments WHERE start=? AND end=?",
                            (start, end)).fetchone()
        db.execute("INSERT OR REPLACE INTO payg_instalments(start,end,payload_json) VALUES (?,?,?)",
                   (start, end, json.dumps(clean, sort_keys=True)))
        audit(db, "save", "payg_instalments", f"{start}..{end}", json.loads(before[0]) if before else None,
              clean, clean["evidence"])
        return labels(db, start, end)


def instalment_income_cents(db, start, end):
    """Income accounts for the period from the books; they are already net of GST."""
    from scripts.reports import reports  # needs openpyxl; loaded only when T1 is worked out

    return sum(b for _, kind, b in reports.balances(db, end, start).values() if kind == "income")


def labels(db, start, end):
    """T labels, 5A and 5B in whole dollars with warnings; None when nothing is saved."""
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='payg_instalments'").fetchone():
        return None
    row = db.execute("SELECT payload_json FROM payg_instalments WHERE start=? AND end=?", (start, end)).fetchone()
    if row is None:
        return None
    data = json.loads(row[0])
    warnings = []
    if data["option"] == "amount":
        out = {"T7": whole_dollars(data["t7_cents"])}
        if data.get("t9_cents") is not None:
            out["T8"] = whole_dollars(data.get("t8_cents") or 0)
            out["T9"] = max(whole_dollars(data["t9_cents"]), 0)  # ATO: a nil or negative amount is entered as 0
            out["T4"] = data["t4_reason"]
        out["5A"] = out.get("T9", out["T7"])
    else:
        income = data.get("t1_cents")
        if income is None:
            income = instalment_income_cents(db, start, end)
            warnings.append("T1 is the income accounts in the books, net of GST. Add investment income kept "
                            "outside the books (interest, dividends, rent) and take out amounts that are not "
                            "instalment income; check")
        out = {"T1": whole_dollars(max(income, 0)), "T2": data["t2_percent"]}
        rate = data["t2_percent"]
        if data.get("t3_percent") is not None:
            out["T3"], out["T4"], rate = data["t3_percent"], data["t4_reason"], data["t3_percent"]
        out["T11"] = int(Decimal(out["T1"]) * Decimal(rate) / 100)
        out["5A"] = out["T11"]
    out["5B"] = whole_dollars(data.get("credit_5b_cents") or 0)
    return {"option": data["option"], "labels": out, "warnings": warnings, "evidence": data["evidence"],
            "source": SOURCE}
