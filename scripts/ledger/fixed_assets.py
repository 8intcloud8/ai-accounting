"""Fixed asset register and small business tax depreciation (simplified depreciation rules).

Like Xero's fixed asset register, each asset records its cost, the date it was first used
or installed ready for use, and its business (taxable) use. The schedule then works out
the year's tax deduction for the return's Depreciation expenses label (sole trader P8,
company item 6 X) under the simplified depreciation rules for small businesses
(aggregated turnover under $10 million):

- an asset costing less than the instant asset write-off threshold is deducted in full
  (its business share) in the year it is first used or installed ready for use;
- other assets go into the small business pool: 15% in the year added, 30% of the opening
  balance each later year;
- if the pool balance before the year's deduction is under the threshold at year end,
  the whole balance is deducted.

Sources (ATO): Simpler depreciation for small business and Instant asset write-off,
https://www.ato.gov.au/businesses-and-organisations/income-deductions-and-concessions/depreciation-and-capital-expenses-and-allowances/simpler-depreciation-for-small-business ;
$20,000 threshold for 2023-24 to 2025-26 (legislated); announced as permanent from
1 July 2026 in the 2026-27 Budget,
https://www.ato.gov.au/businesses-and-organisations/small-business-newsroom/20000-instant-asset-writeoff-iawo-here-to-stay
(marked check until confirmed law). Disposals, balancing adjustments, cars (car limit),
opting out of the rules and years before 2023-24 are not worked out here: check.
Cost is GST-exclusive when the GST credit was claimed.
"""

import re
from contextlib import closing
from datetime import date

from scripts.ledger import chart

SCHEMA = """
CREATE TABLE IF NOT EXISTS fixed_assets (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, account_code TEXT NOT NULL REFERENCES ledger_accounts(code),
 cost_cents INTEGER NOT NULL CHECK(cost_cents > 0), first_use_date TEXT NOT NULL,
 business_use_percent INTEGER NOT NULL CHECK(business_use_percent BETWEEN 0 AND 100),
 evidence TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
"""
SOURCE = ("ATO, Simpler depreciation for small business; https://www.ato.gov.au/businesses-and-organisations/"
          "income-deductions-and-concessions/depreciation-and-capital-expenses-and-allowances/"
          "simpler-depreciation-for-small-business")
# Instant asset write-off threshold (cost must be less than this), by the year the income year ends.
THRESHOLDS = {2024: 2000000, 2025: 2000000, 2026: 2000000, 2027: 2000000}
CONFIRMED_UP_TO = 2026  # later thresholds are announced, not yet confirmed here
FIRST_YEAR_RATE, LATER_RATE = 15, 30
NOT_ASSETS = (chart.BANK, chart.RECEIVABLES, "620")  # bank, debtors and prepayments are not depreciating assets


def _text(payload, key, message):
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(message)
    return value.strip()


def save(path, payload, connect, audit):
    """Add an asset to the register. Payload: name, account, cost_cents, first_use_date,
    business_use_percent, evidence."""
    name = _text(payload, "name", "Name the asset")
    evidence = _text(payload, "evidence", "Name the invoice or document showing the asset's cost")
    cost = payload.get("cost_cents")
    if type(cost) is not int or cost <= 0:
        raise ValueError("cost_cents must be whole cents above zero (GST-exclusive if the GST credit was claimed)")
    use = payload.get("business_use_percent")
    if type(use) is not int or not 0 <= use <= 100:
        raise ValueError("business_use_percent must be a whole number from 0 to 100")
    first_use = date.fromisoformat(_text(payload, "first_use_date", "Give first_use_date (YYYY-MM-DD)")).isoformat()
    account = chart.current(str(payload.get("account") or ""))
    with closing(connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT kind FROM ledger_accounts WHERE code=?", (account,)).fetchone()
        if row is None or row[0] != "asset" or account in NOT_ASSETS:
            raise ValueError("account must be a fixed asset account such as 710 Office Equipment or 720 Computer Equipment")
        ident = db.execute(
            "INSERT INTO fixed_assets(name,account_code,cost_cents,first_use_date,business_use_percent,evidence) "
            "VALUES (?,?,?,?,?,?)", (name, account, cost, first_use, use, evidence)).lastrowid
        after = {"name": name, "account": account, "cost_cents": cost, "first_use_date": first_use,
                 "business_use_percent": use}
        audit(db, "save", "fixed_asset", ident, None, after, evidence)
    return dict(after, asset_id=ident)


def register(db):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='fixed_assets'").fetchone():
        return []
    keys = ("id", "name", "account", "cost_cents", "first_use_date", "business_use_percent", "evidence")
    return [dict(zip(keys, r)) for r in db.execute(
        "SELECT id,name,account_code,cost_cents,first_use_date,business_use_percent,evidence FROM fixed_assets "
        "ORDER BY first_use_date,id")]


def _year_end(day):
    d = date.fromisoformat(day)
    return d.year + 1 if d.month >= 7 else d.year


def _taxable(asset):
    return asset["cost_cents"] * asset["business_use_percent"] // 100


def _pool(assets, through):
    """Pool movement for each year up to `through` (the year ending 30 June)."""
    pooled = [a for a in assets if a["pool"]]
    if not pooled:
        return None
    closing_balance, movement = 0, None
    for year in range(min(_year_end(a["first_use_date"]) for a in pooled), through + 1):
        opening = closing_balance
        additions = sum(_taxable(a) for a in pooled if _year_end(a["first_use_date"]) == year)
        if opening + additions < THRESHOLDS.get(year, 0):
            deduction = opening + additions
        else:
            deduction = opening * LATER_RATE // 100 + additions * FIRST_YEAR_RATE // 100
        closing_balance = opening + additions - deduction
        movement = {"opening_cents": opening, "additions_cents": additions,
                    "deduction_cents": deduction, "closing_cents": closing_balance}
    return movement


def schedule(db, start, end):
    """The financial year's tax depreciation: each asset's treatment and deduction, the pool,
    the total for the return, and what needs checking."""
    if not (start[5:] == "07-01" and end[5:] == "06-30" and int(end[:4]) == int(start[:4]) + 1):
        raise ValueError("Tax depreciation is worked out for a financial year, 1 July to 30 June")
    year = int(end[:4])
    assets = register(db)
    blockers, checks = [], []
    eligible = db.execute("SELECT turnover_under_10m FROM reporting_eligibility WHERE id=1").fetchone()
    if eligible is None:
        blockers.append("Confirm aggregated turnover is under $10 million before using the small business "
                        "depreciation rules")
    elif not eligible[0]:
        blockers.append("Turnover of $10 million or more: the small business depreciation rules do not apply; "
                        "use the general depreciation rules (check with your accountant)")
    unknown = sorted({_year_end(a["first_use_date"]) for a in assets if _year_end(a["first_use_date"]) not in THRESHOLDS})
    if unknown and min(unknown) <= year:
        checks.append(f"Assets first used in years ending {', '.join(map(str, unknown))} are outside the "
                      "thresholds known here: check their treatment")
    if year > CONFIRMED_UP_TO:
        checks.append(f"The $20,000 threshold for {year - 1}-{str(year)[2:]} was announced as permanent; "
                      "check it is law before lodging")
    for asset in assets:
        limit = THRESHOLDS.get(_year_end(asset["first_use_date"]))
        asset["pool"] = limit is not None and asset["cost_cents"] >= limit
    rows = [dict(a, treatment="added to the small business pool" if a["pool"] else "instant asset write-off",
                 deduction_cents=None if a["pool"] else _taxable(a))
            for a in assets if _year_end(a["first_use_date"]) == year and year in THRESHOLDS]
    pool = _pool([a for a in assets if _year_end(a["first_use_date"]) in THRESHOLDS], year)
    total = sum(r["deduction_cents"] for r in rows if r["deduction_cents"]) + (pool["deduction_cents"] if pool else 0)
    if any(a["business_use_percent"] < 100 for a in assets):
        checks.append("Assets with private use are claimed for their business share only; keep the basis "
                      "for the percentage (for example a logbook or diary)")
    if any(re.search(r"\b(car|vehicle|ute)\b", a["name"], re.I) for a in assets):
        checks.append("Cars have a cost limit and their own rules: check")
    return {"start": start, "end": end, "assets": rows, "pool": pool,
            "total_deduction_cents": None if blockers else total,
            "label": "Depreciation expenses (sole trader P8; company item 6 X)",
            "blockers": blockers, "checks": checks, "source": SOURCE,
            "note": "Disposals and balancing adjustments are not worked out here: tell your accountant "
                    "about any asset sold, scrapped or no longer used"}


def schedule_for(path, start, end, connect):
    with closing(connect(path)) as db:
        return schedule(db, start, end)
