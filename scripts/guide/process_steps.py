"""Plain-language content for the beginner BAS and tax return walkthroughs.

Each step says what AI Accounting does, what the user does, what they need and the
exact words to type. Dates and thresholds are checked against the ATO library by
the explain-process skill before it states them in chat.
"""

ATO_LOGIN = {"sole-trader": "myGov (linked to the ATO), or a registered tax or BAS agent",
             "company": "ATO Online services for business, or a registered tax or BAS agent",
             "any": "myGov (sole traders) or ATO Online services for business (companies), "
                    "or a registered tax or BAS agent"}

WHO = {"ai": "AI Accounting", "ai_you": "AI Accounting + your OK", "you": "You"}

SKILL_OF = {}  # step label -> skill that does it (checked by tests)


def step(label, short, who, icon, ai, you, need, say=None, skill=None):
    if skill:
        SKILL_OF[label] = skill
    return {"label": label, "short": short, "who": who, "icon": icon,
            "ai": ai, "you": you, "need": need, "say": say}


def bas_steps(entity, employees):
    login = ATO_LOGIN[entity]
    steps = [
        step("Set up", "Set up", "ai", "settings",
             "Creates your accounting folder and saves the business name and type.",
             "In Codex, give the dates shown on your BAS. AI Accounting will guide you through the whole period.",
             "Your ABN.",
             "Help me prepare my BAS. This is my first time.", "manage-accounting"),
        step("Bank statements", "Statements", "ai", "landmark",
             "Reads every money-in and money-out line for the quarter.",
             "Download the quarter's statements from internet banking (CSV or PDF) and drag them into the chat.",
             "Statements for every business account, and any personal card used for business.",
             "Here are my bank statements", "extract-bankstatements"),
        step("Invoices", "Invoices", "ai", "mail",
             "Finds bills and receipts in Gmail, saves them and reads the GST on each.",
             "Share saved invoices and receipts, or select the business invoices found in Gmail.",
             "Gmail connected in Codex, or the invoice files in your invoices folder.",
             "Find my invoices in Gmail for this quarter", "extract-invoices"),
        step("Sort transactions", "Sort", "ai_you", "tags",
             "Suggests business or personal, the category and the GST for every transaction.",
             "Approve the suggestions and answer the few it can't work out.",
             "Nothing extra.",
             "Classify my transactions for this quarter", "classify-transactions"),
        step("Match payments", "Match", "ai_you", "link",
             "Links each invoice to the bank payment that paid it.",
             "OK the matches.",
             "Nothing extra.",
             "Match my invoices to payments", "match-payments"),
    ]
    if employees:
        steps.append(step(
            "Wages", "Wages", "ai_you", "users",
            "Adds up wages paid (W1) and tax held back from them (W2).",
            "Confirm the figures.",
            "Your pay run or Single Touch Payroll reports for the quarter.",
            "Add my payroll for this quarter", "manage-accounting"))
    steps += [
        step("Check balances", "Balances", "ai", "scale",
             "Checks opening balance + money in − money out = closing balance on each statement.",
             "Confirm the balances match your statements.",
             "The balances printed on your statements.",
             "Reconcile my bank accounts", "reconcile-accounts"),
        step("BAS draft", "Draft", "ai", "file-check",
             "Works out G1 (sales), 1A (GST on sales), 1B (GST on purchases) and the amount to pay.",
             "Check sales and GST against your records. Resolve missing items before lodging.",
             "Nothing extra.",
             "Prepare my BAS draft", "prepare-bas"),
        step("Lodge and pay", "Lodge", "you", "send",
             "Nothing. AI Accounting never lodges or pays.",
             "You or your registered agent lodge the reviewed BAS. Check the outcome and pay any amount owing by its due date.",
             login + ".",
             None),
    ]
    return steps


def tax_steps(entity):
    lodge_do = {"sole-trader": "Put the business figures in your own tax return (business schedule) and lodge it.",
                "company": "Lodge the company tax return.",
                "any": "Sole trader: put the business figures in your own tax return (business schedule). "
                       "Company: lodge the company tax return."}[entity]
    lodge_need = {"sole-trader": "myTax in myGov, or a registered tax agent.",
                  "company": "A registered tax agent, or ATO Online services for business.",
                  "any": "myTax in myGov (sole traders), or a registered tax agent."}[entity]
    return [
        step("Finish the year", "Year", "ai_you", "book-open",
             "Sorts every transaction from 1 July to 30 June, the same way as for a BAS.",
             "Give it the statements and answer its questions.",
             "Bank statements and invoices for the whole year.",
             "Manage my tax return", "manage-accounting"),
        step("Year-end items", "Year-end", "ai_you", "house",
             "Works out home office, phone and internet use, equipment and private use.",
             "Give the hours and business-use percentages only you know.",
             "Bills, hours worked from home, and what you bought for the business.",
             "Work out my home office costs", "allocate-running-costs"),
        step("Tax workpaper", "Workpaper", "ai", "calculator",
             "Totals income and expenses and works out the profit.",
             "Check it, or pass it to your accountant.",
             "Nothing extra.",
             "Prepare my tax workpaper", "prepare-tax-report"),
        step("Lodge the return", "Lodge", "you", "send",
             "Nothing. AI Accounting never lodges.",
             lodge_do, lodge_need, None),
        step("Pay or get a refund", "Pay", "you", "wallet",
             "Nothing.",
             "Pay the tax on your notice of assessment by its due date, or receive the refund.",
             "Your notice of assessment from the ATO.",
             None),
    ]


# The one sum each process comes down to: (label, amount) pairs joined by the operator.
BAS_SUM = {
    "caption": "Example quarter: you sold $11,000 and bought $3,300 for the business (both including GST).",
    "terms": (("GST you charged (1A)", 1000), ("GST you paid (1B)", 300), ("You pay the ATO", 700)),
    "ops": ("−", "="),
}
TAX_SUM = {
    "caption": "Example year: the business earned $120,000 and spent $40,000 on business costs.",
    "terms": (("Income", 120000), ("Expenses", 40000), ("Profit: tax is worked out on this", 80000)),
    "ops": ("−", "="),
}

BAS_DATES = (("July–September", "Due 28 October"), ("October–December", "Due 28 February"),
             ("January–March", "Due 28 April"), ("April–June", "Due 28 July"),
             ("Records", "Keep 5 years"))


def tax_dates(entity):
    due = {"sole-trader": "31 October if you lodge yourself; later with a registered tax agent",
           "company": "Depends on the company: ask the ATO or your agent",
           "any": "Sole trader lodging yourself: 31 October. Otherwise it depends on your agent or company"}[entity]
    return (("Financial year", "1 July – 30 June"), ("Return due", due), ("Records", "Keep 5 years"))
