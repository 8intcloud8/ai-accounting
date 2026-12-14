"""Steps of the AI Accounting user guide, in the order manage-accounting works them.

Each step says who does it, what to type in chat, what to upload, what to tell
AI Accounting, what the user does themselves and what comes back. Keep the
words plain: the reader is new to BAS and tax returns.
"""
from typing import NamedTuple, Optional


class Step(NamedTuple):
    key: str
    short: str          # node label on the map
    title: str
    who: str            # "you", "ai" or "both"
    icon: str           # Lucide icon name
    say: Optional[str]  # exact words to type in chat
    upload: tuple = ()  # files to upload in chat
    tell: tuple = ()    # facts to tell AI Accounting
    do: tuple = ()      # what the user does outside the chat
    back: tuple = ()    # what comes back


SECTIONS = (("upload", "Upload"), ("tell", "Tell it"), ("do", "You do"), ("back", "What you get"))
WHO = {"ai": "AI Accounting does it", "you": "You do it", "both": "AI Accounting does it, you approve"}

SET_UP = Step(
    "setup", "Set up", "Set up your accounting folder (first time only)", "both", "folder-cog",
    "Set up my accounting",
    tell=("Your ABN (Australian Business Number)", "Whether you're registered for GST",
          "Whether you report GST when you're paid or when you send the invoice (cash or accrual), if you know"),
    back=("A folder on your computer that keeps all your records and reports",
          "Next time, skip this and go straight to step 2"))

LODGERS = {
    "sole-trader": "myGov",
    "company": "ATO Online services for business",
    "any": "myGov (sole traders) or ATO Online services for business (companies)",
}
HANDOFF = {
    "sole-trader": "As a sole trader, your business figures go in your own personal tax return",
    "company": "A company sends its own company tax return",
    "any": "A sole trader puts the business figures in their own personal tax return. A company sends its own company tax return",
}


def bas_steps(entity: str, employees: bool) -> list:
    steps = [
        SET_UP,
        Step("start", "Start", "Start your BAS", "you", "play", "Manage my BAS",
             tell=("The dates the BAS covers, for example 1 July to 30 September. They're on the BAS the "
                   "ATO sends you, or in ATO Online services",),
             back=("AI Accounting looks at what's already in your folder and tells you what it still needs",)),
        Step("bank", "Bank", "Add your bank statements", "you", "landmark",
             "Here are my bank statements for this quarter",
             upload=("Statements for every bank account and credit card you use for the business, downloaded "
                     "from internet banking as CSV or PDF",
                     "They must cover the whole quarter and show the opening and closing balances"),
             back=("A summary of each account: money in, money out and balances",
                   "You confirm no account is missing")),
        Step("invoices", "Invoices", "Add your invoices and receipts", "both", "receipt",
             "Find my business invoices in Gmail for this quarter",
             upload=("Invoices you sent to customers", "Bills and receipts for things you bought for the business",
                     "For anything over $82.50, a tax invoice showing the seller's ABN. Without it you can't "
                     "claim the GST back"),
             back=("Each invoice read and matched to its payment in the bank",
                   "A short list of invoices with problems. For each one you fix it, skip it, or leave it out of this BAS")),
        Step("sort", "Sort", "Tell it what each payment was for", "both", "list-checks",
             "The office paper was for work. The groceries were personal.",
             tell=("What each payment you don't recognise was for",
                   "How much of shared costs, such as phone, internet or car, is for the business"),
             back=("Payments grouped by who was paid, each with a suggested category, the GST and the ATO "
                   "rule it's based on",
                   "You approve, change or split each group. Nothing is saved until you approve it")),
    ]
    if employees:
        steps.append(Step("wages", "Wages", "Add your wages", "you", "users",
                          "Here are my payroll reports for this quarter",
                          upload=("Your payroll reports for the quarter, from your payroll software "
                                  "(Single Touch Payroll, or STP)",),
                          back=("Total wages (W1) and tax held back from wages (W2), checked against what "
                                "your payroll software sent the ATO",)))
    steps += [
        Step("balances", "Balances", "Check your balances match the bank", "both", "scale",
             "Do my balances match the bank?",
             tell=("Whether the closing balances it shows match your bank statements",),
             back=("For each account: opening balance, plus money in, minus money out, should equal the closing balance",
                   "Any difference is found and fixed before the BAS")),
        Step("draft", "Check", "Check your BAS figures", "both", "file-check", "Show my BAS",
             back=("Your total sales (G1), the GST on your sales (1A) and the GST you paid on purchases (1B)"
                   + (", plus wages (W1) and tax withheld (W2)" if employees else ""),
                   "How much you pay the ATO or get back, and what makes up each figure")),
        Step("lodge", "Send", "Send your BAS to the ATO and pay", "you", "send",
             "I've sent my BAS to the ATO",
             do=(f"Send it yourself through {LODGERS[entity]}, or ask your accountant or BAS agent to send it",
                 "Pay what you owe by the due date",
                 "Then tell AI Accounting, using the words above"),
             back=("AI Accounting never sends your BAS or pays for you",
                   "It locks the quarter so the figures can't be changed by mistake")),
    ]
    return steps


def tax_steps(entity: str) -> list:
    return [
        SET_UP,
        Step("start", "Start", "Start your tax return", "you", "play", "Manage my tax return",
             tell=("The financial year. It runs from 1 July to 30 June, for example 1 July 2025 to 30 June 2026",),
             back=("AI Accounting looks at what's already in your folder",)),
        Step("gaps", "Records", "Fill in the missing records", "you", "folder-search",
             "What records are missing for this year?",
             upload=("Bank statements for all 12 months",
                     "Invoices you sent, and bills and receipts for business purchases"),
             back=("A list of the months and documents still missing",
                   "If you did your BAS with AI Accounting, most of the year is already done")),
        Step("sort", "Sort", "Tell it what each payment was for", "both", "list-checks",
             "Show me what still needs sorting for the year",
             tell=("What each payment you don't recognise was for",),
             back=("Payments grouped by who was paid, each with a suggested category. You approve, change "
                   "or split each group",)),
        Step("yearend", "Year-end", "Add big purchases and shared costs", "both", "calendar-check",
             "I bought a laptop in March for $2,200 and use it 70% for work",
             upload=("Invoices for equipment, tools or vehicles you bought",
                     "Your car logbook or a record of the hours you worked from home, if you kept them"),
             tell=("How much of your home, phone, internet or car is used for the business",),
             back=("A list of your equipment and how much of its cost you can claim this year (depreciation)",
                   "Shared costs split into business and private")),
        Step("balances", "Balances", "Check your 30 June balances", "both", "scale",
             "Do my 30 June balances match the bank?",
             upload=("Your bank statements showing the 30 June balance of each account",),
             back=("Each account's 30 June balance checked against the bank",)),
        Step("figures", "Figures", "Get your tax return figures", "ai", "file-spreadsheet",
             "Show me the year's figures for my tax return and anything my accountant should check",
             back=("Your income and expenses, placed where they go on the tax return, with the payments "
                   "behind each figure",
                   "An Excel file to keep or give to your accountant")),
        Step("lodge", "Send", "Send your tax return to the ATO", "you", "send", None,
             do=(f"Send it yourself through {LODGERS[entity]}, or ask your tax agent to send it",
                 HANDOFF[entity]),
             back=("AI Accounting never sends your return or pays for you",
                   "The ATO then sends you a notice of assessment: pay what you owe, or get a refund")),
    ]


BAS_DATES = (("Jul–Sep", "28 Oct"), ("Oct–Dec", "28 Feb"), ("Jan–Mar", "28 Apr"), ("Apr–Jun", "28 Jul"))
TAX_DATES = {
    "sole-trader": (("If you send it yourself", "31 Oct"), ("Through a tax agent", "Usually later")),
    "company": (("Company tax return", "Ask your tax agent"),),
    "any": (("Sole trader sending it yourself", "31 Oct"), ("Through a tax agent, or a company", "Ask your tax agent")),
}
