"""Animated step-by-step diagram of the BAS or tax return process, for beginners.

Writes an inline Visualize fragment and prints JSON with the file path and a short
chat table of the same steps (shown in chat as well, in case the diagram can't render).
"""

import argparse
import html
import json
import secrets
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = ROOT / "assets" / "process-diagram.html"

WHO = {"ai": "AI Accounting", "ai_you": "AI Accounting, then you approve", "you": "You",
       "lodge": "You or your agent"}
DOT = {"ai": ("pd-ai",), "ai_you": ("pd-ai", "pd-you"), "you": ("pd-you",), "lodge": ("pd-lodge",)}
SKILL_OF = {}  # step label -> skill that does it (checked by tests)

ATO_LOGIN = {"sole-trader": "myGov linked to the ATO, or a registered agent",
             "company": "Online services for business, or a registered agent"}


def step(label, who, icon, what, need, skill=None):
    if skill:
        SKILL_OF[label] = skill
    return {"label": label, "who": who, "icon": icon, "what": what, "need": need}


def bas_steps(entity, employees):
    steps = [
        step("Set up", "ai", "settings", "Saves your business name, type and folder.",
             "your ABN and business type", "setup-accounting"),
        step("Bank statements", "ai", "landmark", "Reads every transaction for the quarter.",
             "statements for each business account (CSV, Excel or PDF)", "extract-bankstatements"),
        step("Invoices", "ai", "mail", "Finds bills and receipts in Gmail or your invoices folder and reads the GST.",
             "Gmail access or the files", "extract-invoices"),
        step("Sort transactions", "ai_you", "tags",
             "Suggests business or personal, the category and the GST for each one. You approve.",
             "answers to a few questions", "classify-transactions"),
        step("Match payments", "ai_you", "link", "Links each invoice to the payment that paid it.",
             "your OK", "match-payments"),
    ]
    if employees:
        steps.append(step("Wages", "ai_you", "users",
                          "Works out wages paid (W1) and tax held back from them (W2).",
                          "your pay run reports", "manage-accounting"))
    steps += [
        step("Check balances", "ai", "scale", "Checks the books match the bank's opening and closing balances.",
             "the balances on your statements", "reconcile-accounts"),
        step("BAS draft", "ai", "file-check",
             "Works out G1 (sales), 1A (GST on sales), 1B (GST on purchases) and what to pay or get back.",
             "nothing extra", "prepare-bas"),
        step("Lodge and pay", "lodge", "send", "Send the BAS to the ATO and pay by the due date.",
             ATO_LOGIN[entity]),
        step("Keep records", "ai", "archive", "Everything stays in your folder. Keep it for 5 years.",
             "nothing extra"),
    ]
    return steps


def tax_steps(entity):
    lodge = ("Your business figures go in your own tax return (business schedule). Lodge with myTax or a tax agent."
             if entity == "sole-trader" else
             "The company lodges its own company tax return, usually through a tax agent.")
    return [
        step("Finish the year", "ai", "book-open",
             "Sorts every transaction from 1 July to 30 June (all four BAS quarters if registered for GST).",
             "bank statements and invoices for the year", "manage-accounting"),
        step("Year-end items", "ai_you", "house",
             "Home office costs, equipment, private use, money between you and the business.",
             "bills, hours worked and asset purchases", "allocate-running-costs"),
        step("Tax workpaper", "ai", "calculator", "Totals income and expenses and works out the profit.",
             "nothing extra", "prepare-tax-report"),
        step("Lodge the return", "lodge", "send", lodge, ATO_LOGIN[entity]),
        step("Pay or get a refund", "you", "wallet",
             "The ATO sends a notice of assessment. Pay the tax or receive the refund.",
             "your notice of assessment"),
    ]


BAS_STRIP = (("July–September", "28 October"), ("October–December", "28 February"),
             ("January–March", "28 April"), ("April–June", "28 July"))


def strip_html(kind, entity):
    if kind == "bas":
        cells = "".join(f'<div><span class="text-small text-muted">{html.escape(q)}</span>'
                        f'<span class="tabular-nums">Due {html.escape(d)}</span></div>' for q, d in BAS_STRIP)
        return (f'<div class="pd-strip" aria-label="Quarterly due dates">{cells}</div>')
    due = ("Lodge yourself by 31 October, or later through a tax agent"
           if entity == "sole-trader" else "Due date depends on the company: check with the ATO or your agent")
    return ('<div class="pd-strip" aria-label="Key dates">'
            '<div><span class="text-small text-muted">Financial year</span><span>1 July – 30 June</span></div>'
            f'<div><span class="text-small text-muted">Tax return</span><span>{html.escape(due)}</span></div>'
            '</div>')


def node_html(number, s, last):
    attr = lambda v: html.escape(v, quote=True)
    dots = "".join(f'<span class="pd-dot {c}"></span>' for c in DOT[s["who"]])
    arrow = "" if last else '<i data-lucide="chevron-right" class="pd-arrow" aria-hidden="true"></i>'
    return (f'<li><button type="button" class="btn" aria-pressed="false" '
            f'data-label="{attr(s["label"])}" data-who="{attr(WHO[s["who"]])}" '
            f'data-what="{attr(s["what"])}" data-need="{attr(s["need"])}">'
            f'<span class="pd-node-body">{dots}'
            f'<i data-lucide="{attr(s["icon"])}" aria-hidden="true"></i>'
            f'<span class="pd-num">{number}</span> {html.escape(s["label"])}</span></button>{arrow}</li>')


def chat_steps(steps):
    lines = ["| # | Step | Who |", "|---:|---|---|"]
    lines += [f"| {i} | {s['label']}: {s['what']} | {WHO[s['who']]} |" for i, s in enumerate(steps, 1)]
    return "\n".join(lines)


def build(kind, entity, employees, set_up=False):
    if kind not in ("bas", "tax"):
        raise ValueError("kind must be bas or tax")
    if entity not in ATO_LOGIN:
        raise ValueError("entity must be sole-trader or company")
    steps = bas_steps(entity, employees) if kind == "bas" else tax_steps(entity)
    who = "sole trader" if entity == "sole-trader" else "company"
    title = "How your BAS works" if kind == "bas" else "How your tax return works"
    subtitle = (f"Every quarter, for a GST-registered {who}" if kind == "bas"
                else f"Once a year, for a {who}")
    if set_up:
        start_label = "Start my BAS" if kind == "bas" else "Start my tax return"
        start_prompt = "Manage my BAS" if kind == "bas" else "Manage my tax return"
    else:
        start_label, start_prompt = "Start step 1", "Set up my accounting"
    fragment = (TEMPLATE.read_text(encoding="utf-8")
                .replace("__ID__", f"process-{kind}-{secrets.token_hex(4)}")
                .replace("__TITLE__", html.escape(title))
                .replace("__SUBTITLE__", html.escape(subtitle))
                .replace("__NODES__", "\n    ".join(node_html(i, s, i == len(steps))
                                                    for i, s in enumerate(steps, 1)))
                .replace("__STRIP__", strip_html(kind, entity))
                .replace("__START_LABEL__", html.escape(start_label))
                .replace("__START_PROMPT__", start_prompt))
    return fragment, chat_steps(steps)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kind", required=True, choices=("bas", "tax"))
    parser.add_argument("--entity", default="sole-trader", choices=tuple(ATO_LOGIN))
    parser.add_argument("--employees", action="store_true")
    parser.add_argument("--set-up", action="store_true", help="an accounting folder already exists")
    parser.add_argument("--out", required=True, type=Path, help="absolute path of the .html fragment to write")
    args = parser.parse_args(argv)
    fragment, table = build(args.kind, args.entity, args.employees, args.set_up)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(fragment, encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps({"path": str(args.out.resolve()), "chat_steps": table}, ensure_ascii=False))


if __name__ == "__main__":
    main()
