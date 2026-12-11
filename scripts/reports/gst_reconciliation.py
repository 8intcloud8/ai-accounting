"""GST reconciliation, as in Xero: does the GST account in the books agree with the BAS?

The period's movement on the GST control account (820, credit = owed to the ATO) is
compared with the BAS net GST (1A less 1B, from reviewed GST items). Each journal that
moves the account differently from what it adds to the BAS is listed with the reason:

- settlement: GST paid to or refunded by the ATO (clears the account; not a BAS amount);
- timing: booked in one period, GST counted in another (attribution date);
- pending: GST not reviewed yet, so left off the BAS until it is resolved;
- mismatch: the GST item and the GST account line differ.

Settlement and timing explain a difference; pending and mismatch need action before the
BAS matches the books. GST is attributed to the period under the ATO attribution rules
(cash or accrual basis): ATO, Completing your BAS for GST
(ato-library/completing_your_bas_for_gst_Web_*.pdf) and
https://www.ato.gov.au/businesses-and-organisations/gst-excise-and-indirect-taxes/gst/in-detail/your-industry/gst-and-the-attribution-rules
"""

from contextlib import closing
from datetime import date, timedelta

from scripts.ledger.chart import GST

SIGN = {"sale": 1, "purchase_refund": 1, "sale_refund": -1, "purchase": -1}
EXPLAINED = ("settlement", "timing")


def _balance(db, end):
    row = db.execute("SELECT COALESCE(SUM(l.credit_cents-l.debit_cents),0) FROM journal_lines l "
                     "JOIN journals j ON j.id=l.journal_id WHERE l.account_code=? AND j.date<=?", (GST, end))
    return row.fetchone()[0]


def _journals(db, start, end):
    """Live journals (not reversed, not reversals) that touch the GST account in the period
    or have GST attributed to it, with their ledger and BAS amounts."""
    return db.execute(
        "SELECT j.id,j.date,j.reference,j.description,g.label,g.status,g.attribution_date,g.gst_cents,"
        " (SELECT COALESCE(SUM(l.credit_cents-l.debit_cents),0) FROM journal_lines l "
        "  WHERE l.journal_id=j.id AND l.account_code=?) "
        "FROM journals j LEFT JOIN gst_items g ON g.journal_id=j.id "
        "WHERE j.reverses_id IS NULL AND NOT EXISTS(SELECT 1 FROM journals r WHERE r.reverses_id=j.id) "
        "AND ((j.date BETWEEN ? AND ? AND EXISTS(SELECT 1 FROM journal_lines l WHERE l.journal_id=j.id "
        "AND l.account_code=?)) OR (g.attribution_date BETWEEN ? AND ?)) ORDER BY j.date,j.id",
        (GST, start, end, GST, start, end)).fetchall()


def _reason(label, status, day, attribution, start, end):
    if label == "settlement":
        return "settlement", "GST paid to or refunded by the ATO: clears the GST account, not a BAS amount"
    if status == "pending":
        return "pending", "GST not reviewed yet, so it is left off the BAS: resolve it to include it"
    if attribution and (start <= day <= end) != (start <= attribution <= end):
        return "timing", f"Booked {day}, GST counted on {attribution}: it belongs to another period's BAS"
    return "mismatch", "The GST item and the GST account line differ: check and correct the journal"


def reconcile(db, start, end):
    """The period's GST account movement against the BAS, with each difference explained."""
    items, ledger_total, bas_total = [], 0, 0
    for jid, day, ref, text, label, status, attribution, gst, ledger in _journals(db, start, end):
        booked = ledger if start <= day <= end else 0
        counted = ((gst or 0) * SIGN.get(label, 0)
                   if status == "reviewed" and attribution and start <= attribution <= end else 0)
        ledger_total, bas_total = ledger_total + booked, bas_total + counted
        if booked == counted:
            continue
        kind, reason = _reason(label, status, day, attribution, start, end)
        items.append({"journal_id": jid, "date": day, "reference": ref, "description": text,
                      "gst_attribution_date": attribution, "ledger_cents": booked, "bas_cents": counted,
                      "difference_cents": booked - counted, "kind": kind, "reason": reason})
    unexplained = sum(i["difference_cents"] for i in items if i["kind"] not in EXPLAINED)
    needs_action = [i for i in items if i["kind"] not in EXPLAINED]
    opening = _balance(db, (date.fromisoformat(start) - timedelta(days=1)).isoformat())
    return {"start": start, "end": end, "account": GST,
            "opening_balance_cents": opening, "closing_balance_cents": _balance(db, end),
            "ledger_net_cents": ledger_total, "bas_net_cents": bas_total,
            "difference_cents": ledger_total - bas_total, "unexplained_cents": unexplained,
            "reconciled": not needs_action, "items": items,
            "summary": ("The GST account agrees with the BAS once ATO payments and timing are allowed for"
                        if not needs_action else
                        f"{len(needs_action)} journal(s) put GST in the books that the BAS leaves out "
                        f"(${unexplained / 100:,.2f}): resolve them so the BAS matches the GST account")}


def reconcile_for(path, start, end, connect):
    with closing(connect(path)) as db:
        return reconcile(db, start, end)


def sheet(book, data):
    """Xero-style GST Reconciliation sheet for the master workbook."""
    from scripts.reports import workbook_style as style
    from openpyxl.styles import Font

    ws = book.create_sheet("GST Reconciliation")
    ws["A1"] = "GST Reconciliation"
    ws["A1"].font = Font(size=14, bold=True)
    ws["A2"] = f"{data['start']} to {data['end']} · GST account {data['account']} against the BAS (1A less 1B)"
    rows = [("Opening GST account balance", data["opening_balance_cents"]),
            ("GST account movement in the period", data["ledger_net_cents"]),
            ("Net GST on the BAS (1A less 1B)", data["bas_net_cents"]),
            ("Difference", data["difference_cents"]),
            ("Of which needs action", data["unexplained_cents"]),
            ("Closing GST account balance", data["closing_balance_cents"])]
    for number, (label, cents) in enumerate(rows, start=4):
        ws.cell(number, 1, label).font = Font(bold=True)
        ws.cell(number, 3, cents / 100).number_format = style.MONEY
    ws.cell(11, 1, data["summary"])
    header = 13
    for column, title in enumerate(("Date", "Reference", "Description", "GST counted on", "In the books",
                                    "On the BAS", "Difference", "Why"), start=1):
        ws.cell(header, column, title).font = Font(bold=True)
    for offset, item in enumerate(data["items"], start=1):
        values = (item["date"], item["reference"], item["description"], item["gst_attribution_date"],
                  item["ledger_cents"] / 100, item["bas_cents"] / 100, item["difference_cents"] / 100,
                  item["reason"])
        for column, value in enumerate(values, start=1):
            box = ws.cell(header + offset, column, value)
            if 5 <= column <= 7:
                box.number_format = style.MONEY
    for column, width in zip("ABCDEFGH", (34, 18, 36, 14, 14, 14, 14, 70)):
        ws.column_dimensions[column].width = width
    ws.sheet_view.showGridLines = False
    return ws
