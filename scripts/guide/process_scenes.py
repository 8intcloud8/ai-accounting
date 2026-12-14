"""Story scenes for the beginner BAS and tax return walkthrough.

One example business is followed through every scene, so the numbers carry over:
three statement lines (Officeworks $110, Telstra $88, Woolworths $64 personal),
a $5,500 client payment, and a quarter with $11,000 of sales and $3,300 of purchases.
Every figure is made up and labelled as an example on screen.
"""

import html

# A plate is one drawn object on the stage.
#   kind: doc (page with lines), folder, form (labelled boxes), place (big icon: bank, Gmail, ATO)
#   rows: (left, right) pairs; right may be "" ; "count" marks a number to count up


def plate(kind, title, caption, rows=(), icon=None, mark=None, count=False):
    return {"kind": kind, "title": title, "caption": caption, "rows": tuple(rows),
            "icon": icon, "mark": mark, "count": count}


def scene(narration, plates, link="directed"):
    return {"narration": narration, "plates": tuple(plates), "link": link}


STATEMENT_ROWS = (("Client payment", "+5,500.00"), ("Officeworks", "−110.00"),
                  ("Telstra", "−88.00"), ("Woolworths", "−64.00"))

BAS_INTRO = scene(
    "In this GST-only example, sales include $1,000 GST and business purchases qualify for $300 in GST credits. "
    "That leaves $700 to pay.",
    [plate("doc", "Sales", "GST you collected", [("Sold", "11,000"), ("GST in it ÷ 11", "1,000")]),
     plate("doc", "Purchases", "GST you claim back", [("Bought", "3,300"), ("GST in it ÷ 11", "300")]),
     plate("place", "ATO", "1,000 − 300", [("You pay", "700")], icon="landmark", count=True)])

BAS_SCENES = {
    "Set up": scene(
        "Ask AI Accounting to guide you. It helps set up your business folder and asks for the records it needs.",
        [plate("place", "Chat", "You type", [("“Help me prepare my BAS”", "")], icon="message-square"),
         plate("folder", "Your folder", "Made for you", [("bankstatements/", ""), ("invoices/", ""), ("output/", "")])]),
    "Bank statements": scene(
        "You download the quarter's statements from internet banking. AI Accounting reads every line.",
        [plate("place", "Internet banking", "Download CSV or PDF", icon="landmark"),
         plate("doc", "Statement Jul–Sep", "Every line read", STATEMENT_ROWS)]),
    "Invoices": scene(
        "AI Accounting reads your saved invoices and receipts. It can also find bills in connected Gmail.",
        [plate("place", "Gmail", "Bills and receipts found", icon="mail"),
         plate("folder", "invoices/", "Saved, GST read",
               [("Officeworks.pdf", "GST 10.00"), ("Telstra.pdf", "GST 8.00")], mark="Saved ✓")]),
    "Sort transactions": scene(
        "Each line gets a label: what it was, business or personal, and its GST. You OK the list.",
        [plate("doc", "Statement", "Unsorted", STATEMENT_ROWS[1:]),
         plate("form", "Sorted", "You approve",
               [("Officeworks", "Office · GST 10"), ("Telstra", "Phone · GST 8"),
                ("Woolworths", "Personal")], mark="Your OK ✓")]),
    "Match payments": scene(
        "AI Accounting suggests which bank payment goes with each invoice. You check the suggested pairs.",
        [plate("doc", "Officeworks invoice", "Tax invoice", [("Total", "110.00"), ("GST", "10.00")]),
         plate("doc", "Bank line", "Paid", [("Officeworks", "−110.00")], mark="Matched ✓")],
        link="plain"),
    "Wages": scene(
        "If you pay staff, the wages and the tax held back from them go on the BAS too.",
        [plate("doc", "Pay runs", "From your payroll", [("Wages paid", "20,000"), ("Tax held back", "3,000")]),
         plate("form", "BAS", "Wages boxes", [("W1 Wages", "20,000"), ("W2 Tax withheld", "3,000")], count=True)]),
    "Check balances": scene(
        "The books must land on the same closing balance as the bank. A difference means the entries need another check.",
        [plate("form", "Check", "Worked out",
               [("Opening", "2,000.00"), ("+ Money in", "5,500.00"), ("− Money out", "262.00"),
                ("= Closing", "7,238.00")]),
         plate("doc", "Statement", "Printed by the bank", [("Closing balance", "7,238.00")], mark="Same ✓")],
        link="plain"),
    "BAS draft": scene(
        "AI Accounting fills in the BAS boxes from the sorted transactions. You check the figures.",
        [plate("form", "BAS draft", "Ready to check",
               [("G1 Total sales", "11,000"), ("1A GST on sales", "1,000"), ("1B GST on purchases", "300"),
                ("To pay", "700")], count=True)]),
    "Lodge and pay": scene(
        "You, or your agent, type the figures into the ATO site, lodge and pay by the due date. "
        "AI Accounting never lodges.",
        [plate("form", "BAS", "Your figures", [("1A", "1,000"), ("1B", "300"), ("To pay", "700")]),
         plate("place", "ATO", "Lodgement receipt", [("Due date", "See your BAS")], icon="landmark", mark="Lodged ✓")]),
}

TAX_INTRO = scene(
    "Tax is worked out on profit: what the business earned, minus what it spent to earn it.",
    [plate("doc", "Income", "Earned in the year", [("Sales", "120,000")]),
     plate("doc", "Expenses", "Business costs", [("Costs", "40,000")]),
     plate("form", "Profit", "Taxed on this", [("Profit", "80,000")], count=True)])

TAX_SCENES = {
    "Finish the year": scene(
        "All twelve months get sorted the same way as a BAS, from 1 July to 30 June.",
        [plate("place", "Financial year", "1 July – 30 June", icon="calendar"),
         plate("folder", "Your books", "Every quarter done",
               [("Jul–Sep", "✓"), ("Oct–Dec", "✓"), ("Jan–Mar", "✓"), ("Apr–Jun", "✓")])]),
    "Year-end items": scene(
        "Some costs need a split: working from home, phone, equipment. You give the numbers only you know.",
        [plate("place", "Home office", "Your hours and use", icon="house"),
         plate("form", "Worked out", "With the method used",
               [("Hours from home", "600 h"), ("Phone business use", "50%"), ("Laptop bought", "2,200")])]),
    "Tax workpaper": scene(
        "Income and expenses are totalled and the profit worked out, with the figures behind each.",
        [plate("form", "Tax workpaper", "For you or your accountant",
               [("Income", "120,000"), ("Expenses", "40,000"), ("Profit", "80,000")], count=True)]),
    "Lodge the return": scene(
        "You, or your tax agent, lodge the return with the ATO. AI Accounting never lodges.",
        [plate("form", "Tax return", "Business figures in", [("Profit", "80,000")]),
         plate("place", "ATO", "Lodged", icon="landmark", mark="Lodged ✓")]),
    "Pay or get a refund": scene(
        "The ATO sends a notice of assessment. You pay the tax, or get a refund.",
        [plate("doc", "Notice of assessment", "From the ATO", [("Tax to pay", "or refund")]),
         plate("place", "You", "Pay by the date on it", icon="wallet", mark="Done ✓")]),
}

LINK = ('<svg class="pd-link" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.5">'
        '<line class="pd-across" x1="1" y1="50%" x2="99%" y2="50%"{head}/>'
        '<line class="pd-down" x1="50%" y1="1" x2="50%" y2="98%"{head}/></svg>')


def esc(text):
    return html.escape(text, quote=True)


def plate_html(p, start):
    """One drawn object; `start` is the reveal order index of its first part."""
    order = start
    icon = (f'<span class="pd-icon"><i data-lucide="{esc(p["icon"])}" aria-hidden="true"></i></span>'
            if p["icon"] else "")
    rows = []
    for left, right in p["rows"]:
        order += 1
        value = (f'<span class="pd-val tabular-nums" data-count="{esc(right)}">{esc(right)}</span>'
                 if p["count"] and right else f'<span class="pd-val tabular-nums">{esc(right)}</span>')
        rows.append(f'<div class="pd-row act" style="--i:{order}"><span>{esc(left)}</span>{value}</div>')
    mark = ""
    if p["mark"]:
        order += 1
        mark = f'<span class="viz-badge pd-mark act act-pop" style="--i:{order}">{esc(p["mark"])}</span>'
    body = (f'<div class="pd-obj pd-{p["kind"]} act" style="--i:{start}">'
            f'<div class="pd-obj-title">{icon}<strong>{esc(p["title"])}</strong></div>'
            f'{"".join(rows)}{mark}</div>')
    caption = f'<span class="pd-caption text-small text-muted act" style="--i:{start}">{esc(p["caption"])}</span>'
    return f'<div class="pd-plate">{body}{caption}</div>', order


def scene_html(s, index):
    head = ' marker-end="url(#pd-head)"' if s["link"] == "directed" else ""
    parts, order = [], 0
    for n, p in enumerate(s["plates"]):
        if n:
            order += 1
            parts.append(f'<div class="pd-link-wrap act act-draw" style="--i:{order}">{LINK.format(head=head)}</div>')
            order += 1
        html_, order = plate_html(p, order)
        parts.append(html_)
    single = len(s["plates"]) == 1
    columns = "auto" if single else " ".join(["minmax(0, 1fr)"] + ["56px minmax(0, 1fr)"] * (len(s["plates"]) - 1))
    ms = 3800 + order * 450
    return (f'<div class="pd-scene" data-scene="{index}" data-ms="{ms}" hidden>'
            f'<div class="pd-flow{" is-single" if single else ""}" style="grid-template-columns:{columns}">{"".join(parts)}</div></div>'), ms
