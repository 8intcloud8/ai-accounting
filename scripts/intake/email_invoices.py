"""Gmail invoices without a server: merge search results, show the checklist, save files.

Codex's built-in Gmail searches and fetches attachment links; this file does the rest.

  consolidate <candidates.json> <run.json> --category business --from D --to D
              --destination DIR [--account EMAIL ...]
      Merge search hits into one row per message, drop personal vendors and
      out-of-period dates, and write the run file.
  checklist <run.json> <fragment.html>
      Write the inline checklist (a Codex Visualize fragment).
  save <run.json> <items.json> [--root DIR]
      Save the selected rows. items.json: [{"row": 1, "attachments":
      [{"filename": ..., "downloadUrl": ...}], "html": ..., "text": ...}].

Prints only counts, paths and failures: never message contents or links.
Standard library only.
"""

import argparse
import csv
import html
import io
import json
import os
import re
import secrets
import shutil
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))  # plugin root holds the `scripts` package
TEMPLATE = ROOT / "assets" / "invoice-visual.html"
CATEGORIES = {"business": "Business", "personal": "Personal", "bills": "Bills"}
MIN_VENDOR_ENTRY = 3
MAX_DOWNLOAD_BYTES = 100 * 1024 * 1024
MAX_FRAGMENT_BYTES = 1_000_000
DOWNLOAD_TIMEOUT_SECONDS = 60
RUN_ID = re.compile(r"[a-f0-9]{32}")
ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
MANIFEST_HEADER = ["date", "vendor", "subject", "category", "filename", "gmail_link", "found_via", "status"]
AMOUNT = re.compile(r"(?:AUD|NZD|USD|A\$|NZ\$|US\$|\$)\s?([0-9]{1,3}(?:,[0-9]{3})*(?:\.[0-9]{2})?)", re.I)
TOTAL_CONTEXT = re.compile(r"\b(total|amount due|balance|amount owing|payable)\b", re.I)
# Saved email bodies are untrusted HTML: no scripts, and no remote loads when opened.
SAFE_HTML_HEAD = (
    '<meta charset="utf-8">\n<meta http-equiv="Content-Security-Policy" '
    "content=\"default-src 'none'; img-src data:; style-src 'unsafe-inline'\">\n"
)


# ---------- consolidate ----------

def personal_vendors(workspace: str | Path | None, on: str) -> list[str]:
    """Suppliers the user said are personal, from the workspace's case memory
    (topic supplier.<name>.purpose = Personal, user confirmed, current on `on`)."""
    if not workspace:
        return []
    import sqlite3
    from contextlib import closing
    from scripts.ledger import memory_store
    root = Path(workspace).expanduser().resolve()
    books = root / "db" / "accounting.db"
    try:
        with closing(sqlite3.connect(books.as_uri() + "?mode=ro", uri=True)) as db:
            row = db.execute("SELECT business_id FROM workspace_profile WHERE id=1").fetchone()
        if not row:
            return []
        facts = memory_store.read(root, row[0], on=on)["facts"]
    except (ValueError, OSError, sqlite3.Error):
        return []
    names: list[str] = []
    for fact in facts:
        parts = fact["topic"].split(".")
        value = fact["value"].get("purpose") if isinstance(fact["value"], dict) else fact["value"]
        if (len(parts) != 3 or parts[0] != "supplier" or parts[2] != "purpose"
                or fact["status"] != "user_confirmed" or str(value or "").strip().lower() != "personal"):
            continue
        words = parts[1].replace("-", "_").lower().split("_")
        for name in unique([" ".join(words), "".join(words)]):
            if len(name) >= MIN_VENDOR_ENTRY:
                names.append(name)
    return unique(names)


def matched_vendor(sender: dict, vendors: list[str]) -> str | None:
    name, email = sender.get("name", "").lower(), sender.get("email", "").lower()
    return next((v for v in vendors if v.lower() in name or v.lower() in email), None)


def domain_of(email: str) -> str:
    return email.rsplit("@", 1)[-1].lower()


def messages_to_save(entries: list[dict]) -> list[list[dict]]:
    """Every message with attachments gets its own row; with none, the thread's latest message."""
    by_message: dict[str, list[dict]] = {}
    for entry in entries:
        by_message.setdefault(entry["messageId"], []).append(entry)
    with_files = [m for m in by_message.values() if any(e["attachmentFilenames"] for e in m)]
    if with_files:
        return with_files
    latest = max(entries, key=lambda e: e["date"])["messageId"]
    return [by_message[latest]]


def unique(values) -> list:
    return list(dict.fromkeys(values))


def check_candidate(candidate: dict) -> dict:
    for key in ("threadId", "messageId", "date", "subject"):
        if not isinstance(candidate.get(key), str):
            raise ValueError(f"Candidate is missing {key}")
    if not ISO_DATE.fullmatch(candidate["date"]):
        raise ValueError("Candidate dates must be YYYY-MM-DD")
    sender = candidate.get("sender") or {}
    return {
        **candidate,
        "sender": {"name": str(sender.get("name") or ""), "email": str(sender.get("email") or "")},
        "attachmentFilenames": [str(f) for f in candidate.get("attachmentFilenames") or []],
        "foundVia": str(candidate.get("foundVia") or "gmail"),
        "account": str(candidate.get("account") or "").strip().lower(),
    }


def bill_row(thread_id: str, message: list[dict], message_ids: list[str]) -> dict:
    primary = message[0]
    sender = primary["sender"]
    domain = domain_of(sender["email"])
    attachments = unique(f for e in message for f in e["attachmentFilenames"])
    return {
        "threadId": thread_id,
        "messageId": primary["messageId"],
        "messageIds": message_ids,
        "date": primary["date"],
        "sender": sender,
        "vendor": sender["name"] or domain,
        "vendorDomain": domain,
        "subject": primary["subject"],
        "attachments": attachments,
        "isInline": not attachments,
        "foundVia": unique(e["foundVia"] for e in message),
        "accounts": unique(e["account"] for e in message if e["account"]),
        "gmailLink": f"https://mail.google.com/mail/u/0/#all/{thread_id}",
    }


def consolidate(candidates: list[dict], category: str, date_from: str, date_to: str,
                vendors: list[str] | None = None) -> dict:
    if category not in CATEGORIES:
        raise ValueError("Category must be business, personal or bills")
    if not (ISO_DATE.fullmatch(date_from) and ISO_DATE.fullmatch(date_to)) or date_from > date_to:
        raise ValueError("Dates must be YYYY-MM-DD, from before to")
    by_thread: dict[str, list[dict]] = {}
    out_of_range = 0
    for candidate in map(check_candidate, candidates):
        if not date_from <= candidate["date"] <= date_to:
            out_of_range += 1
            continue
        by_thread.setdefault(candidate["threadId"], []).append(candidate)
    vendors = (vendors or []) if category == "business" else []
    bills, excluded = [], []
    for thread_id, entries in by_thread.items():
        message_ids = unique(e["messageId"] for e in entries)
        for message in messages_to_save(entries):
            sender = message[0]["sender"]
            rule = matched_vendor(sender, vendors)
            if rule:
                excluded.append({"vendor": sender["name"] or domain_of(sender["email"]),
                                 "sender": f'{sender["name"]} <{sender["email"]}>', "matchedRule": rule})
            else:
                bills.append(bill_row(thread_id, message, message_ids))
    bills.sort(key=lambda b: (b["vendor"].lower(), b["date"]))
    with_files = sum(not b["isInline"] for b in bills)
    return {
        "bills": bills,
        "excluded": excluded,
        "counts": {
            "total": len(bills), "withAttachment": with_files, "inline": len(bills) - with_files,
            "vendorsCount": len({b["vendorDomain"] for b in bills}),
            "excludedCount": len(excluded), "outOfRange": out_of_range,
        },
        "category": category,
        "dateFrom": date_from,
        "dateTo": date_to,
        "dateRangeTag": f"{date_from}_{date_to}",
    }


# ---------- checklist ----------

MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def short_date(value: str) -> str:
    """2026-10-22 -> 22 Oct 2026; anything else is shown as given."""
    match = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", value or "")
    if not match or not 1 <= int(match[2]) <= 12:
        return value or ""
    return f"{int(match[3])} {MONTHS[int(match[2]) - 1]} {match[1]}"


CHAT_SUBJECT_MAX = 50
CHAT_MARKDOWN = set("\\`*_{}[]()<>#+!|~")


def _chat_cell(value, limit=None) -> str:
    """Email text for a chat table: one line, cut to `limit`, unable to become a link or formatting."""
    text = " ".join("".join(c for c in str(value or "") if c.isprintable() or c.isspace()).split())
    if limit and len(text) > limit:
        text = text[:limit - 1].rstrip() + "…"
    return "".join("\\" + c if c in CHAT_MARKDOWN else c for c in text)


def chat_list(bills: list[dict]) -> str:
    """Numbered list for chat, same row numbers as the checklist; shown even for one invoice."""
    lines = ["| # | Date | Supplier | Subject | Files |", "|---:|---|---|---|---:|"]
    for number, bill in enumerate(bills, 1):
        files = len(bill.get("attachments") or [])
        lines.append(f"| {number} | {short_date(str(bill.get('date') or ''))} | "
                     f"{_chat_cell(bill.get('vendor') or 'Unknown sender')} | "
                     f"{_chat_cell(bill.get('subject') or '(no subject)', CHAT_SUBJECT_MAX)} | "
                     f"{files if files else 'email'} |")
    return "\n".join(lines)


def checklist_row(number: int, bill: dict) -> str:
    files = len(bill.get("attachments") or [])
    detail = (f'<span class="viz-badge">{files} file{"s" if files != 1 else ""}</span>' if files
              else '<span class="text-muted">email only</span>')
    subject = html.escape(str(bill.get("subject") or "(no subject)"))
    return (
        '<label class="form-check invoice-row">'
        f'<input type="checkbox" class="form-check-input" data-row value="{number}" checked>'
        '<span class="form-check-label invoice-line">'
        f'<span class="text-muted invoice-date">{number}. '
        f'{html.escape(short_date(str(bill.get("date") or "")))}</span>'
        f'<span class="invoice-subject">{subject}</span>{detail}</span></label>'
    )


def checklist(run: dict) -> str:
    run_id = run.get("run_id", "")
    if not RUN_ID.fullmatch(run_id):
        raise ValueError("Run file has no valid run_id")
    bills = run["result"]["bills"]
    if not bills:
        raise ValueError("No invoices to review")
    searched = [str(a) for a in run.get("accounts") or [] if a]
    groups: dict[str, list[str]] = {}
    group_accounts: dict[str, list[str]] = {}
    for number, bill in enumerate(bills, 1):
        vendor = str(bill.get("vendor") or "Unknown sender")
        groups.setdefault(vendor, []).append(checklist_row(number, bill))
        accounts = (bill.get("accounts") or ([bill["account"]] if bill.get("account") else [])
                    or (searched if len(searched) == 1 else []))
        group_accounts[vendor] = unique(group_accounts.get(vendor, []) + [str(a) for a in accounts])
    sections = []
    for vendor, rows in groups.items():
        accounts = ", ".join(group_accounts[vendor])
        where = f' <span class="text-muted">· {html.escape(accounts)}</span>' if accounts else ""
        sections.append(
            '<div class="invoice-group" data-group>'
            '<label class="form-check">'
            '<input type="checkbox" class="form-check-input" data-group-all checked>'
            f'<span class="form-check-label"><strong class="invoice-sender">{html.escape(vendor)}</strong>'
            f'{where}</span></label>'
            + "".join(rows) + '</div>'
        )
    with_files = sum(1 for bill in bills if bill.get("attachments"))
    summary = (f"{len(bills)} from {len(groups)} sender{'s' if len(groups) != 1 else ''} · "
               f"{with_files} with files · {len(bills) - with_files} email only")
    fragment = TEMPLATE.read_text(encoding="utf-8").replace("__RUN__", run_id)
    fragment = fragment.replace("__SUMMARY__", html.escape(summary))
    fragment = fragment.replace("__ROWS__", "\n    ".join(sections))
    if len(fragment.encode("utf-8")) > MAX_FRAGMENT_BYTES:
        raise ValueError("Too many invoices for one checklist; split the period")
    return fragment


# ---------- save ----------

def amount_in(text: str) -> str | None:
    """A dollar amount from the subject, preferring one after "total" or "amount due"."""
    matches = list(AMOUNT.finditer(text))
    if not matches:
        return None
    near_total = [m for m in matches if TOTAL_CONTEXT.search(text[max(0, m.start() - 20):m.start()])]
    return (near_total or matches[-1:])[0].group(1).replace(",", "")


def clean_part(text: str) -> str:
    return re.sub(r'[/\\?%*:|"<>\x00-\x1f]', "-", text).strip()


def build_filename(iso_date: str, vendor: str, subject: str, ext: str, base: str) -> str:
    """DD-MM-YYYY_vendor_amount.ext, or DD-MM-YYYY_vendor_original-name.ext without an amount."""
    year, month, day = iso_date.split("-")
    vendor_part = re.sub(r"\s+", "-", re.sub(r"[^\w\s-]", "", unicodedata.normalize("NFKD", vendor)).strip())
    suffix = amount_in(subject) or clean_part(base)[:80] or "file"
    return f"{day}-{month}-{year}_{vendor_part or 'Unknown'}_{suffix}{clean_part(ext)[:10]}"


def free_name(wanted: str, used: set[str]) -> str:
    stem, dot, ext = wanted.rpartition(".") if "." in wanted else (wanted, "", "")
    name, number = wanted, 2
    while name.lower() in used:
        name = f"{stem}-{number}{dot}{ext}"
        number += 1
    used.add(name.lower())
    return name


def check_download_url(url: str) -> None:
    parts = urllib.parse.urlsplit(url)
    if (parts.scheme != "https" or not re.fullmatch(r"[a-z0-9-]+\.oaiusercontent\.com", parts.hostname or "", re.I)
            or not parts.path.startswith("/files/")):
        raise ValueError("not a Gmail attachment link")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise urllib.error.URLError("redirects are not allowed")


def download(url: str, target: Path) -> None:
    check_download_url(url)
    opener = urllib.request.build_opener(NoRedirect)
    with opener.open(url, timeout=DOWNLOAD_TIMEOUT_SECONDS) as response, target.open("xb") as out:
        if int(response.headers.get("Content-Length") or 0) > MAX_DOWNLOAD_BYTES:
            raise ValueError("file is over 100 MB")
        size = 0
        while chunk := response.read(1 << 16):
            size += len(chunk)
            if size > MAX_DOWNLOAD_BYTES:
                raise ValueError("file is over 100 MB")
            out.write(chunk)
    if size == 0:
        raise ValueError("Gmail sent an empty file")


def write_body(item: dict, subject: str, target: Path) -> None:
    if item.get("html"):
        body = re.sub(r"(?is)<script\b.*?</script\s*>", "", str(item["html"]))
    elif item.get("text"):
        body = f'<pre style="white-space:pre-wrap;font-family:sans-serif">{html.escape(str(item["text"]))}</pre>'
    else:
        raise ValueError("the email has no file and no text")
    page = f"<!DOCTYPE html>\n<html><head>\n{SAFE_HTML_HEAD}<title>{html.escape(subject)}</title>\n</head><body>\n"
    with target.open("x", encoding="utf-8") as out:
        out.write(page + body + "\n</body></html>\n")


def publish(temp: Path, folder: Path, wanted: str, used: set[str]) -> str:
    """Move a finished file to a free name without ever overwriting an existing file."""
    name = wanted
    try:
        while True:
            try:
                os.link(temp, folder / name)
                return name
            except FileExistsError:
                used.add(name.lower())
                name = free_name(wanted, used)
            except OSError:  # folders without hard links
                try:
                    with temp.open("rb") as src, (folder / name).open("xb") as dst:
                        shutil.copyfileobj(src, dst)
                    return name
                except FileExistsError:
                    used.add(name.lower())
                    name = free_name(wanted, used)
    finally:
        temp.unlink(missing_ok=True)


def save_one(write, folder: Path, wanted: str, used: set[str]) -> tuple[str, str | None]:
    """Write a file (one retry), then publish it. Returns (filename, failure reason or None)."""
    reason = None
    for _ in range(2):
        temp = folder / f".saving-{secrets.token_hex(8)}{Path(wanted).suffix}"
        try:
            write(temp)
            if temp.stat().st_size == 0:
                raise ValueError("wrote 0 bytes")
            return publish(temp, folder, wanted, used), None
        except (OSError, ValueError, urllib.error.URLError) as error:
            temp.unlink(missing_ok=True)
            reason = str(getattr(error, "reason", None) or error)
    return wanted, reason


def manifest_cell(value: str) -> str:
    return "'" + value if value[:1] in ("=", "+", "-", "@", "\t", "\r") else value


def append_manifest(folder: Path, rows: list[list[str]]) -> None:
    path = folder / "manifest.csv"
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    if not path.exists():
        writer.writerow(MANIFEST_HEADER)
    writer.writerows([manifest_cell(str(cell)) for cell in row] for row in rows)
    with path.open("a", encoding="utf-8", newline="") as out:
        out.write(buffer.getvalue())


def save_folder(run: dict, root: str | None) -> Path:
    base = Path(root or run.get("destination") or "").expanduser()
    if not str(base) or not base.is_absolute():
        raise ValueError("Give an absolute save folder")
    result = run["result"]
    folder = (base / CATEGORIES[result["category"]] / result["dateRangeTag"]).resolve()
    if not folder.is_relative_to(base.resolve()):
        raise ValueError("Save folder escapes the chosen folder")
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def save_bill(bill: dict, item: dict, folder: Path, used: set[str]):
    """Save one checklist row. Yields (filename, failure reason or None)."""
    date, vendor, subject = bill["date"], bill["vendor"], bill["subject"]
    attachments = item.get("attachments") or []
    if bill["attachments"] and not attachments:
        yield free_name(build_filename(date, vendor, subject, ".pdf", subject), used), "no download link was given"
        return
    for attachment in attachments:
        raw = str(attachment.get("filename") or "attachment")
        base, ext = os.path.splitext(raw)
        wanted = free_name(build_filename(date, vendor, subject, ext, base), used)
        url = str(attachment.get("downloadUrl") or "")
        yield save_one(lambda temp, url=url: download(url, temp), folder, wanted, used)
    if not attachments:
        wanted = free_name(build_filename(date, vendor, subject, ".html", subject), used)
        yield save_one(lambda temp: write_body(item, subject, temp), folder, wanted, used)


def save(run: dict, items: list[dict], root: str | None) -> dict:
    result = run["result"]
    bills = result["bills"]
    folder = save_folder(run, root)
    used = {p.name.lower() for p in folder.iterdir()}
    label = CATEGORIES[result["category"]]
    saved, failed, manifest = [], [], []
    for item in items:
        row = item.get("row")
        if not isinstance(row, int) or not 1 <= row <= len(bills):
            failed.append({"row": row, "reason": "not a row of this checklist"})
            continue
        bill = bills[row - 1]
        for filename, reason in save_bill(bill, item, folder, used):
            year, month, day = bill["date"].split("-")
            manifest.append([f"{day}-{month}-{year}", bill["vendor"], bill["subject"], label, filename,
                             bill["gmailLink"], ", ".join(bill["foundVia"]), "failed" if reason else "saved"])
            entry = {"row": row, "vendor": bill["vendor"], "date": bill["date"], "filename": filename}
            (failed if reason else saved).append({**entry, "reason": reason} if reason else entry)
    if manifest:
        append_manifest(folder, manifest)
    return {"savedCount": len(saved), "failedCount": len(failed), "folderPath": str(folder),
            "manifestPath": str(folder / "manifest.csv"), "saved": saved, "failed": failed}


# ---------- command line ----------

def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(path)


def main(argv: list[str]) -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    merge = commands.add_parser("consolidate")
    merge.add_argument("candidates", type=Path)
    merge.add_argument("run", type=Path)
    merge.add_argument("--category", default="business", choices=sorted(CATEGORIES))
    merge.add_argument("--from", dest="date_from", required=True)
    merge.add_argument("--to", dest="date_to", required=True)
    merge.add_argument("--destination", required=True)
    merge.add_argument("--account", action="append", default=[])
    merge.add_argument("--workspace", help="accounting folder; its personal suppliers are dropped")
    show = commands.add_parser("checklist")
    show.add_argument("run", type=Path)
    show.add_argument("fragment", type=Path)
    keep = commands.add_parser("save")
    keep.add_argument("run", type=Path)
    keep.add_argument("items", type=Path)
    keep.add_argument("--root")
    args = parser.parse_args(argv)

    if args.command == "consolidate":
        vendors = personal_vendors(args.workspace, args.date_to)
        candidates = read_json(args.candidates)
        if len(args.account) > 1 and any(not str(c.get("account") or "").strip() for c in candidates):
            raise ValueError("Several Gmail accounts were searched: give every candidate its account")
        result = consolidate(candidates, args.category, args.date_from, args.date_to, vendors)
        run = {"run_id": secrets.token_hex(16), "result": result,
               "accounts": args.account, "destination": args.destination}
        write_json(args.run, run)
        return {"run_id": run["run_id"], "run": str(args.run), "counts": result["counts"]}
    if args.command == "checklist":
        args.fragment.parent.mkdir(parents=True, exist_ok=True)
        run = read_json(args.run)
        args.fragment.write_text(checklist(run), encoding="utf-8")
        bills = run["result"]["bills"]
        return {"fragment": str(args.fragment), "count": len(bills), "chat_list": chat_list(bills)}
    return save(read_json(args.run), read_json(args.items), args.root)


if __name__ == "__main__":
    # Email subjects carry emoji and accents; Windows pipes default to cp1252 and would crash.
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        print(json.dumps(main(sys.argv[1:]), ensure_ascii=False))
    except (OSError, ValueError, KeyError) as error:
        print(json.dumps({"error": str(error)}))
        sys.exit(1)
