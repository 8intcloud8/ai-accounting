"""Plain-language content for the beginner BAS and tax return diagrams.

Each step says what happens, why it matters, what the user needs, what they get
and their part. Dates and thresholds here are checked against the ATO library by
the explain-process skill before it states them in chat.
"""

ATO_LOGIN = {"sole-trader": "myGov linked to the ATO, or a registered tax or BAS agent",
             "company": "Online services for business, or a registered tax or BAS agent"}

SKILL_OF = {}  # step label -> skill that does it (checked by tests)


def step(label, who, icon, what, why, need, get, part, skill=None):
    if skill:
        SKILL_OF[label] = skill
    return {"label": label, "who": who, "icon": icon, "what": what, "why": why,
            "need": need, "get": get, "part": part}


def bas_steps(entity, employees):
    steps = [
        step("Set up", "ai", "settings",
             "You tell AI Accounting the business name and type, and pick a folder on your computer.",
             "So every figure lands in the right business and period.",
             "Your ABN and whether you are a sole trader or a company.",
             "A folder with bankstatements, invoices and output inside.",
             "Answer three quick questions.", "setup-accounting"),
        step("Bank statements", "ai", "landmark",
             "It reads every money-in and money-out line for the quarter.",
             "The BAS is built from what actually went through your accounts.",
             "Statements for every business account, and any personal card you used for business "
             "(CSV, Excel or PDF from internet banking).",
             "One list of all the quarter's transactions, plus an Excel copy to check.",
             "Download the statements and drop them in the bankstatements folder.", "extract-bankstatements"),
        step("Invoices", "ai", "mail",
             "It finds bills and receipts in Gmail or your invoices folder and reads supplier, date, total and GST.",
             "To claim GST back on a purchase over $82.50 you need a tax invoice showing the supplier's ABN.",
             "Gmail access, or the invoice files.",
             "Every invoice saved and read, with problems flagged (for example no ABN, or not a tax invoice).",
             "Tick which emails are business invoices.", "extract-invoices"),
        step("Sort transactions", "ai_you", "tags",
             "For each transaction it suggests: business or personal, the category (software, phone, sales…) "
             "and the GST.",
             "Only business costs count, and only some purchases include GST you can claim.",
             "Answers about the few payments it can't work out.",
             "A short table: what's sorted, and what needs you.",
             "Approve the suggestions, or correct a row.", "classify-transactions"),
        step("Match payments", "ai_you", "link",
             "It links each invoice to the bank payment that paid it.",
             "It backs up each GST claim and shows bills not yet paid and payments with no invoice.",
             "Nothing extra.",
             "A list of anything left unmatched.",
             "OK the matches.", "match-payments"),
    ]
    if employees:
        steps.append(step(
            "Wages", "ai_you", "users",
            "It adds up wages paid (W1) and the tax you held back from them (W2).",
            "Employers report and pay the tax held back from wages on the BAS.",
            "Your pay run or Single Touch Payroll reports.",
            "W1 and W2, checked against your payroll.",
            "Confirm the figures.", "manage-accounting"))
    steps += [
        step("Check balances", "ai", "scale",
             "Opening balance + money in − money out must equal the closing balance on each statement.",
             "It proves no transaction is missing or counted twice.",
             "The balances printed on your statements.",
             "A tick for each account, or the exact difference to fix.",
             "Confirm the balances match your statements.", "reconcile-accounts"),
        step("BAS draft", "ai", "file-check",
             "It works out G1 total sales, 1A GST on sales, 1B GST on purchases, and 1A minus 1B.",
             "These are the boxes on the ATO's BAS form.",
             "Nothing extra.",
             "The BAS figures, the transactions behind each one, and anything still missing.",
             "Read it and check it looks right.", "prepare-bas"),
        step("Lodge and pay", "lodge", "send",
             "The BAS figures are entered on the ATO's site and the amount is paid by the due date.",
             "Lodging or paying late can bring penalties and interest.",
             ATO_LOGIN[entity] + ".",
             "A lodged BAS and a payment receipt (or a refund if 1B is bigger than 1A).",
             "This step is yours or your agent's. AI Accounting never lodges or pays."),
        step("Keep records", "ai", "archive",
             "Statements, invoices and the BAS workpaper stay organised in your folder.",
             "The ATO can ask to see them. Keep them for 5 years.",
             "Nothing extra.",
             "Everything for the quarter in one place.",
             "Nothing."),
    ]
    return steps


def tax_steps(entity):
    sole = entity == "sole-trader"
    return [
        step("Finish the year", "ai", "book-open",
             "Every transaction from 1 July to 30 June is sorted, the same way as for a BAS.",
             "The tax return is built from the whole year's income and expenses.",
             "Bank statements and invoices for the full year (or your four BAS quarters, if registered for GST).",
             "A complete, checked set of books for the year.",
             "Answer the questions it can't work out.", "manage-accounting"),
        step("Year-end items", "ai_you", "house",
             "It works out costs that need a split or a decision: home office, phone and internet, equipment, "
             "private use, money between you and the business.",
             "These change the deductions and the profit, and are easy to miss.",
             "Bills, hours worked from home, and what you bought for the business.",
             "Each item worked out, with the method used.",
             "Give the hours and business-use percentages only you know.", "allocate-running-costs"),
        step("Tax workpaper", "ai", "calculator",
             "It totals income and expenses and works out the profit.",
             "Tax is worked out on the profit, not on sales.",
             "Nothing extra.",
             "A workpaper with income, expenses and profit, and the figures behind each.",
             "Read it, and pass it to your accountant if you use one.", "prepare-tax-report"),
        step("Lodge the return", "lodge", "send",
             ("The business figures go in your own individual tax return, in the business schedule."
              if sole else "The company lodges its own company tax return."),
             "This is how the ATO works out the tax.",
             ("myTax in myGov, or a registered tax agent." if sole
              else "A registered tax agent, or Online services for business."),
             "A lodged return.",
             "This step is yours or your agent's. AI Accounting never lodges."),
        step("Pay or get a refund", "you", "wallet",
             "The ATO sends a notice of assessment with the tax to pay or the refund.",
             "It may also start PAYG instalments: tax paid in advance during the next year.",
             "Your notice of assessment.",
             "The year finished.",
             "Pay by the date on the notice."),
    ]


# Worked example shown at the top: (label, amount, kind) where kind sets the bar style.
BAS_EXAMPLE = {
    "caption": "Example: you sold $11,000 and bought $3,300 for the business this quarter (both including GST).",
    "rows": (("GST on sales (1A): $11,000 ÷ 11", 1000, "in"),
             ("GST on purchases (1B): $3,300 ÷ 11", 300, "out"),
             ("You pay the ATO: 1A − 1B", 700, "net")),
}
TAX_EXAMPLE = {
    "caption": "Example: the business earned $120,000 and spent $40,000 on business costs during the year.",
    "rows": (("Income", 120000, "in"),
             ("Business expenses", 40000, "out"),
             ("Profit: tax is worked out on this", 80000, "net")),
}

BAS_DATES = (("July–September", "Due 28 October"), ("October–December", "Due 28 February"),
             ("January–March", "Due 28 April"), ("April–June", "Due 28 July"))


def tax_dates(entity):
    due = ("By 31 October if you lodge yourself; later through a registered tax agent"
           if entity == "sole-trader" else "Depends on the company: check with the ATO or your agent")
    return (("Financial year", "1 July – 30 June"), ("Tax return due", due))
