"""Steps of the AI Accounting user guide, in the order manage-accounting works them.

Each step says who does it, what to type in chat, what to have ready and what
comes back. Keep the words plain: the reader is new to BAS and tax returns.
"""
from typing import NamedTuple, Optional


class Step(NamedTuple):
    key: str
    short: str          # node label on the map
    title: str
    who: str            # "you", "ai" or "both"
    icon: str           # Lucide icon name
    say: Optional[str]  # exact words to type in chat
    ready: tuple        # what to have ready
    back: tuple         # what comes back / what happens


WHO = {"ai": "AI Accounting does it", "you": "You do it", "both": "AI Accounting + your OK"}

SET_UP = Step(
    "setup", "Set up", "Set up your business folder (first time only)", "both", "folder-cog",
    "Set up my accounting",
    ("Your ABN", "Whether you're registered for GST", "Cash or accrual GST reporting, if you know it"),
    ("A business folder on your computer for all records and reports",
     "Next time, skip this and start at step 2"))

LODGERS = {
    "sole-trader": "myGov (linked to the ATO), or your registered agent",
    "company": "ATO Online services for business, or your registered agent",
    "any": "myGov or ATO Online services for business, or your registered agent",
}
HANDOFF = {
    "sole-trader": "The business figures go in your own individual return, in the business schedule",
    "company": "The company lodges its own company tax return",
    "any": "Sole trader: in your own individual return. Company: in the company's own return",
}


def bas_steps(entity: str, employees: bool) -> list:
    steps = [
        SET_UP,
        Step("start", "Start", "Start the quarter", "you", "play",
             "Manage my BAS",
             ("The period dates on your activity statement, for example 1 July to 30 September",),
             ("AI Accounting checks your folder and asks only for what's missing",)),
        Step("bank", "Bank", "Add your bank statements", "you", "landmark",
             "Here are my bank statements for this quarter",
             ("CSV or PDF from internet banking for every business account and credit card",
              "The whole quarter, with opening and closing balances"),
             ("Each account's money in, money out and balances",
              "You confirm nothing is missing")),
        Step("invoices", "Invoices", "Add invoices and receipts", "both", "receipt",
             "Find my business invoices in Gmail for this quarter",
             ("Invoices you sent to customers", "Bills and receipts for business purchases",
              "Over $82.50? You need a tax invoice showing the supplier's ABN to claim the GST"),
             ("Invoices read and matched to their bank payments",
              "A short list of problem invoices: fix, skip, or mark not for this BAS")),
        Step("sort", "Sort", "Sort the transactions", "both", "list-checks",
             "The office paper was for work. The groceries were personal.",
             ("What each unfamiliar payment was for",
              "The business share of shared costs such as phone, internet or car"),
             ("A table of payees with a proposed category, GST and the ATO rule behind it",
              "You approve, change or split each group; nothing is saved without your OK")),
    ]
    if employees:
        steps.append(Step("wages", "Wages", "Add wages and tax withheld", "you", "users",
                          "Here are my payroll reports for this quarter",
                          ("Pay run or Single Touch Payroll (STP) reports for the quarter",),
                          ("W1 total wages and W2 tax withheld, checked against STP",)))
    steps += [
        Step("balances", "Balances", "Check balances match the bank", "both", "scale",
             "Do my balances match the bank?",
             ("The closing balance on each statement",),
             ("Opening balance + money in − money out = closing balance, for each account",
              "Any difference to fix before the BAS")),
        Step("draft", "Draft", "Review your BAS draft", "both", "file-check",
             "Show my BAS",
             ("A few minutes to look over the figures",),
             ("G1 sales, 1A GST on sales, 1B GST on purchases" + (", W1 and W2" if employees else ""),
              "The amount to pay or refund, what makes up each figure, and anything still open")),
        Step("lodge", "Lodge", "Lodge and pay", "you", "send",
             "My BAS is lodged",
             (f"Lodge through {LODGERS[entity]}", "Pay by the due date shown on the activity statement"),
             ("AI Accounting never lodges or pays",
              "After you lodge, it locks the quarter so the figures can't change by accident")),
    ]
    return steps


def tax_steps(entity: str) -> list:
    return [
        SET_UP,
        Step("start", "Start", "Start the year", "you", "play",
             "Manage my tax return",
             ("The financial year, for example 1 July 2025 to 30 June 2026",),
             ("AI Accounting checks what's already in your folder",)),
        Step("gaps", "Records", "Fill the gaps in the year", "you", "folder-search",
             "What records are missing for this year?",
             ("Bank statements for all 12 months", "Sales invoices, bills and receipts"),
             ("A list of missing months and documents",
              "If you did quarterly BAS here, most of the year is already done")),
        Step("sort", "Sort", "Sort and approve transactions", "both", "list-checks",
             "Show me what still needs sorting for the year",
             ("What each unfamiliar payment was for",),
             ("Payee groups with a proposed category; you approve, change or split them",)),
        Step("yearend", "Year-end", "Add the year-end items", "both", "calendar-check",
             "I bought a laptop in March for $2,200 and use it 70% for work",
             ("Invoices for equipment, tools or vehicles you bought",
              "Business share of home, phone, internet or car costs",
              "Car logbook or home-office hours, if you have them"),
             ("An asset register with the depreciation for the year",
              "Shared costs split into business and private")),
        Step("balances", "Balances", "Check 30 June balances", "both", "scale",
             "Do my 30 June balances match the bank?",
             ("The 30 June balance of each account",),
             ("Each account's balance checked against the bank",)),
        Step("workpaper", "Workpaper", "Get your tax workpaper", "ai", "file-spreadsheet",
             "Show me the annual tax workpaper and any open questions for my accountant",
             ("A few minutes to look over the totals",),
             ("Income and expenses on the tax return labels, with the transactions behind them",
              "An Excel workpaper to keep or give your accountant")),
        Step("lodge", "Lodge", "Lodge the return", "you", "send",
             None,
             (f"Lodge through {LODGERS[entity]}",),
             (HANDOFF[entity], "AI Accounting never lodges or pays",
              "The ATO then sends a notice: pay the amount due, or get a refund")),
    ]


BAS_DATES = (("Jul–Sep", "28 Oct"), ("Oct–Dec", "28 Feb"), ("Jan–Mar", "28 Apr"), ("Apr–Jun", "28 Jul"))
TAX_DATES = {
    "sole-trader": (("Lodging yourself", "31 Oct"), ("Through a tax agent", "Usually later")),
    "company": (("Company return", "Check with your tax agent"),),
    "any": (("Sole trader lodging yourself", "31 Oct"), ("Agent or company", "Check with your agent")),
}
