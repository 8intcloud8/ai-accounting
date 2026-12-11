"""Push the coded books into the user's own Xero, one Spend or Receive Money per bank line.

The engine plans; the skill sends each item with the Xero tools and reports the Xero id
back. Sync is tracked per bank line (transaction), not per journal: a line recoded after it
was pushed comes back as an update to the same Xero record, never as a second one. Before
each send the line is marked 'sending'; if the run stops before Xero's id is recorded, the
next plan lists it as unconfirmed so the skill checks Xero (by its AIA-<id> reference)
before sending again. A retry can take over a send only once its claim is RETRY_AFTER_MINUTES
old, so a send still in flight is never doubled by a second run whose lookup came too early.
The claim records the journal version being sent; a recovered send is acknowledged as that
version, so a recode made meanwhile still comes back as an update. Only bank accounts the user linked to a Xero bank account are pushed
(a personal card stays out). Xero works out GST from amounts excluding GST, so an item
is only planned when Xero's 10% gives exactly the GST in the books and the lines add up to
the bank amount; anything else is listed with the reason instead of being sent wrong.

If the Xero bank account has a bank feed, the pushed transactions are matched to the feed
lines in Xero's Reconcile screen (Match tab), never created again there.
"""

import json
import uuid
from contextlib import closing
from decimal import ROUND_HALF_UP, Decimal

from scripts.ledger import chart
from scripts.xero import xero_tax

SCHEMA = """
CREATE TABLE IF NOT EXISTS xero_bank_links (
 account_id TEXT PRIMARY KEY REFERENCES accounts(id), xero_account_id TEXT NOT NULL, xero_name TEXT);
CREATE TABLE IF NOT EXISTS xero_pushes (
 journal_id INTEGER PRIMARY KEY REFERENCES journals(id), xero_id TEXT NOT NULL,
 pushed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS xero_sync (
 transaction_id INTEGER PRIMARY KEY REFERENCES transactions(id),
 status TEXT NOT NULL CHECK(status IN ('sending','pushed')),
 journal_id INTEGER REFERENCES journals(id), xero_id TEXT, claim TEXT,
 sent_journal_id INTEGER REFERENCES journals(id),
 updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
"""
# xero_pushes is the old per-journal record; it is read once into xero_sync and no longer written.
# journal_id is the coding Xero holds; sent_journal_id the coding a 'sending' claim is sending.
RETRY_AFTER_MINUTES = 15  # longer than any one create or update call can take


def _pushed_transaction(db, journal_id):
    """The bank line an old per-journal push belonged to, even if the journal was reversed since."""
    row = db.execute("SELECT transaction_id FROM journals WHERE id=?", (journal_id,)).fetchone()
    if row and row[0]:
        return row[0]
    for action, column in (("reverse", "before_json"), ("reclassify", "after_json")):
        for (data,) in db.execute(f"SELECT {column} FROM audit_events WHERE action=? AND object_type='journal' "
                                  "AND object_id=? ORDER BY id DESC", (action, str(journal_id))):
            data = json.loads(data or "null") or {}
            if data.get("transaction_id"):
                return data["transaction_id"]
            if data.get("journal_id"):
                found = db.execute("SELECT transaction_id FROM journals WHERE id=?", (data["journal_id"],)).fetchone()
                if found and found[0]:
                    return found[0]
    return None


def _ready_schema(db):
    db.executescript(SCHEMA)
    columns = [c[1] for c in db.execute("PRAGMA table_info(xero_sync)")]
    if "claim" not in columns:
        db.execute("ALTER TABLE xero_sync ADD COLUMN claim TEXT")
    if "sent_journal_id" not in columns:
        db.execute("ALTER TABLE xero_sync ADD COLUMN sent_journal_id INTEGER REFERENCES journals(id)")
    for journal_id, xero_id in db.execute(
            "SELECT p.journal_id,p.xero_id FROM xero_pushes p WHERE NOT EXISTS("
            "SELECT 1 FROM xero_sync s WHERE s.journal_id=p.journal_id)").fetchall():
        tid = _pushed_transaction(db, journal_id)
        if tid:
            db.execute("INSERT OR IGNORE INTO xero_sync(transaction_id,status,journal_id,xero_id) "
                       "VALUES(?,'pushed',?,?)", (tid, journal_id, xero_id))


def link_bank(path, request, connect):
    """Request: account (statement account id here), xero_account_id, optional xero_name."""
    account, xero = request.get("account"), request.get("xero_account_id")
    if not isinstance(account, str) or not isinstance(xero, str) or not xero.strip():
        raise ValueError("Give account and xero_account_id")
    with closing(connect(path)) as db, db:
        _ready_schema(db)
        if not db.execute("SELECT 1 FROM accounts WHERE id=?", (account,)).fetchone():
            raise ValueError(f"Unknown bank account {account}")
        db.execute("INSERT INTO xero_bank_links VALUES(?,?,?) ON CONFLICT(account_id) DO UPDATE SET "
                   "xero_account_id=excluded.xero_account_id,xero_name=excluded.xero_name",
                   (account, xero.strip(), request.get("xero_name")))
    return {"linked": account, "xero_account_id": xero.strip()}


def _ids(values, name):
    if not isinstance(values, list) or not values or any(type(v) is not int or v <= 0 for v in values):
        raise ValueError(f"{name} must be a non-empty list of transaction ids")
    return values


def _current_journal(db, tid):
    row = db.execute("SELECT j.id FROM journals j WHERE j.transaction_id=? AND j.reverses_id IS NULL AND NOT "
                     "EXISTS(SELECT 1 FROM journals r WHERE r.reverses_id=j.id) ORDER BY j.id DESC", (tid,)).fetchone()
    return row[0] if row else None


def _claim(db, tid, retry, jid):
    """Take the line for this run, or raise. Each step is one conditional write, so of two
    runs racing for the same line exactly one wins. A retry takes over an unconfirmed send
    only after RETRY_AFTER_MINUTES, so it never races a send that is still in flight."""
    token = uuid.uuid4().hex
    if db.execute("INSERT OR IGNORE INTO xero_sync(transaction_id,status,claim,sent_journal_id) "
                  "VALUES(?,'sending',?,?)", (tid, token, jid)).rowcount:
        return token
    if retry is None:
        changed = db.execute("UPDATE xero_sync SET status='sending',claim=?,sent_journal_id=?,"
                             "updated_at=CURRENT_TIMESTAMP WHERE transaction_id=? AND status='pushed'",
                             (token, jid, tid)).rowcount
    else:
        changed = db.execute("UPDATE xero_sync SET claim=?,sent_journal_id=?,updated_at=CURRENT_TIMESTAMP "
                             "WHERE transaction_id=? AND status='sending' AND claim IS ? "
                             "AND updated_at <= datetime('now', ?)",
                             (token, jid, tid, retry, f"-{RETRY_AFTER_MINUTES} minutes")).rowcount
    if not changed:
        raise ValueError(f"Transaction {tid} is already being sent by another run, or its earlier send is "
                         f"unconfirmed: wait until its claim is {RETRY_AFTER_MINUTES} minutes old, plan again, "
                         "check Xero for its AIA reference, and retry with its claim")
    return token


def mark_sending(path, request, connect):
    """Request: transaction_ids about to be sent, and for an unconfirmed line the plan's claim
    in retry_claims {transaction_id: claim} after checking Xero. Returns claims to give back
    to xero-mark-pushed, and the journal each claim sends: send only an item whose journal_id
    matches, else plan again. All or nothing: if one line cannot be claimed, none is."""
    ids = _ids(request.get("transaction_ids"), "transaction_ids")
    retry = request.get("retry_claims") or {}
    if not isinstance(retry, dict):
        raise ValueError("retry_claims must map transaction ids to claims")
    claims, journals = {}, {}
    with closing(connect(path)) as db, db:
        _ready_schema(db)
        for tid in ids:
            if not db.execute("SELECT 1 FROM transactions WHERE id=?", (tid,)).fetchone():
                raise ValueError(f"Unknown transaction {tid}")
            jid = _current_journal(db, tid)
            if jid is None:
                raise ValueError(f"Transaction {tid} is not coded")
            key = str(tid)
            claims[key] = _claim(db, tid, retry[key] if key in retry else None, jid)
            journals[key] = jid
    return {"sending": len(ids), "claims": claims, "journals": journals}


def mark_pushed(path, request, connect):
    """Request: pushed = [{transaction_id, journal_id, xero_id, claim}] for items Xero accepted
    (created or updated). For a claimed send, journal_id must be the journal that claim sent,
    even if the line was recoded since; the next plan then lists the recode as an update."""
    items = request.get("pushed")
    if not isinstance(items, list) or not items:
        raise ValueError("pushed must be a non-empty list")
    with closing(connect(path)) as db, db:
        _ready_schema(db)
        for item in items:
            jid, xero_id = item.get("journal_id"), item.get("xero_id")
            if not isinstance(jid, int) or not xero_id:
                raise ValueError("Each pushed item needs transaction_id, journal_id and xero_id")
            row = db.execute("SELECT transaction_id FROM journals WHERE id=?", (jid,)).fetchone()
            tid = item.get("transaction_id", row[0] if row else None)
            known = db.execute("SELECT xero_id,status,claim,sent_journal_id FROM xero_sync WHERE transaction_id=?",
                               (tid,)).fetchone()
            if known and known[1] == "sending" and known[2] != item.get("claim"):
                raise ValueError(f"Transaction {tid} is claimed by another send; give the claim from xero-mark-sending")
            if known and known[1] == "sending" and known[3] is not None:
                if jid != known[3] or _pushed_transaction(db, jid) != tid:
                    raise ValueError(f"This send of transaction {tid} was journal {known[3]}; record that journal")
            elif not row or row[0] is None or row[0] != tid or _current_journal(db, tid) != jid:
                raise ValueError(f"Journal {jid} is not the current coding of transaction {tid}")
            if known and known[0] and known[0] != str(xero_id):
                raise ValueError(f"Transaction {tid} is already in Xero as {known[0]}; update that record")
            db.execute("INSERT INTO xero_sync(transaction_id,status,journal_id,xero_id) VALUES(?,'pushed',?,?) "
                       "ON CONFLICT(transaction_id) DO UPDATE SET status='pushed',claim=NULL,sent_journal_id=NULL,journal_id=excluded.journal_id,"
                       "xero_id=excluded.xero_id,updated_at=CURRENT_TIMESTAMP", (tid, jid, str(xero_id)))
    return {"recorded": len(items)}


def tenth(cents):
    """10% of `cents`, rounded half away from zero as Xero does."""
    return int((Decimal(cents) / 10).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def item(db, journal_id, description, money_out, bank_cents):
    """One Xero bank transaction for the journal, or (None, why)."""
    lines = db.execute("SELECT account_code,debit_cents,credit_cents FROM journal_lines WHERE journal_id=?",
                       (journal_id,)).fetchall()
    gst = db.execute("SELECT label,gst_cents,status FROM gst_items WHERE journal_id=?", (journal_id,)).fetchone()
    if gst and gst[2] != "reviewed":
        return None, "GST not decided yet"
    label, gst_cents = (gst[0], gst[1] or 0) if gst else ("excluded", 0)
    accounts = [a for a, _, _ in lines]
    business_rate = xero_tax.rate(label, gst_cents, "reviewed", accounts)[1]
    items, total_gst, total_net = [], 0, 0
    for account, debit, credit in lines:
        code = chart.current(account)
        if code in chart.CONTROL_ACCOUNTS:
            continue
        net = (debit - credit) if money_out else (credit - debit)
        rate = "BASEXCLUDED" if code in chart.OWNER_ACCOUNTS else business_rate  # GST-free stays on the BAS
        if rate in ("INPUT", "OUTPUT"):
            total_gst += tenth(net)
        total_net += net
        items.append({"description": description, "quantity": 1, "unitAmount": net / 100,
                      "accountCode": code, "taxType": rate})
    if not items:
        return None, ("Only bank and GST accounts (such as a GST payment to or refund from the ATO): "
                      "Xero has no line to post it to, so enter it in Xero by hand")
    if total_gst != gst_cents:
        return None, f"Xero would work out GST of ${total_gst / 100:.2f}, the books have ${gst_cents / 100:.2f}"
    if total_net + total_gst != bank_cents:
        return None, (f"The lines come to ${(total_net + total_gst) / 100:.2f} in Xero but the bank line is "
                      f"${bank_cents / 100:.2f}")
    return items, None


def plan(path, start, end, connect):
    """Everything coded in the period that Xero does not have yet, or has with an older coding."""
    with closing(connect(path)) as db, db:
        _ready_schema(db)
        links = dict(db.execute("SELECT account_id,xero_account_id FROM xero_bank_links"))
        rows = db.execute(
            "SELECT j.id,j.date,j.reference,t.id,t.description,t.account_id,t.debit_cents,t.credit_cents,"
            "s.status,s.journal_id,s.xero_id,s.claim,s.sent_journal_id FROM journals j JOIN transactions t ON t.id=j.transaction_id "
            "LEFT JOIN xero_sync s ON s.transaction_id=t.id WHERE j.date BETWEEN ? AND ? AND j.reverses_id IS NULL "
            "AND NOT EXISTS(SELECT 1 FROM journals r WHERE r.reverses_id=j.id) ORDER BY j.date,j.id",
            (start, end)).fetchall()
        uncoded = db.execute(
            "SELECT s.transaction_id,t.date,t.description,s.xero_id FROM xero_sync s JOIN transactions t "
            "ON t.id=s.transaction_id WHERE t.date BETWEEN ? AND ? AND s.xero_id IS NOT NULL AND NOT EXISTS("
            "SELECT 1 FROM journals j WHERE j.transaction_id=s.transaction_id AND j.reverses_id IS NULL "
            "AND NOT EXISTS(SELECT 1 FROM journals r WHERE r.reverses_id=j.id)) ORDER BY t.date,t.id",
            (start, end)).fetchall()
        accounts = dict(db.execute("SELECT code,name FROM ledger_accounts"))
    ready, update, unconfirmed, held, unlinked, used = [], [], [], [], set(), {}
    with closing(connect(path)) as db:
        for jid, day, reference, tid, text, account, out, into, status, synced_jid, xero_id, claim, sent in rows:
            if status == "pushed" and synced_jid == jid:
                continue
            if account not in links:
                unlinked.add(account)
                continue
            lines, why = item(db, jid, text, out > 0, out if out > 0 else into)
            if why:
                held.append({"transaction_id": tid, "journal_id": jid, "date": day, "description": text,
                             "why": why + (" (it is already in Xero with an older coding)" if xero_id else "")})
                continue
            for line in lines:
                used[line["accountCode"]] = accounts.get(line["accountCode"], "")
            entry = {"transaction_id": tid, "journal_id": jid, "type": "SPEND" if out > 0 else "RECEIVE",
                     "date": day, "reference": f"AIA-{tid} {reference}"[:255], "payee": text,
                     "bankAccountId": links[account], "lineItems": lines}
            if status == "sending":  # an earlier send was never confirmed; retrying needs this claim
                entry["claim"] = claim
                entry["sent_journal_id"] = sent or jid  # record this journal if Xero has the send
            if xero_id:
                update.append(dict(entry, bankTransactionId=xero_id))
            elif status == "sending":
                unconfirmed.append(entry)
            else:
                ready.append(entry)
    return {"ready": ready, "update": update, "unconfirmed": unconfirmed, "held": held,
            "in_xero_not_coded": [{"transaction_id": t, "date": d, "description": x, "bankTransactionId": b}
                                  for t, d, x, b in uncoded],
            "unlinked_bank_accounts": sorted(unlinked),
            "accounts_used": [{"code": c, "name": n} for c, n in sorted(used.items())],
            "next": "Check accounts_used exist in Xero (list-accounts); link unlinked accounts with xero-link-bank; "
                    "look up each unconfirmed item in Xero by its reference first (found: xero-mark-pushed with its "
                    "sent_journal_id); for every item to send, "
                    "xero-mark-sending (with retry_claims for an item that carries a claim), then create-bank-transaction (ready) or update-bank-transaction (update), "
                    "then xero-mark-pushed straight away with the claim it returned"}
