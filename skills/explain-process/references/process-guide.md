# BAS and tax return process guide

Plain-language source for the explain-process skill. Check every date and threshold
against the ATO library or ato.gov.au for the user's period before stating it.

## BAS (Business Activity Statement)

**What it is.** A short form a business sends the ATO, usually every quarter. It
reports the GST charged on sales, the GST paid on business purchases, and tax held
back from wages. The difference is paid to the ATO, or refunded.

**Who needs it.** Businesses registered for GST. Registration is required once
GST turnover reaches $75,000 a year and optional below that. Employers that
withhold tax from wages also report it on the BAS.

**Simpler BAS.** Most small businesses (GST turnover under $10 million) report only:

| Label | Meaning |
|---|---|
| G1 | Total sales, including GST |
| 1A | GST on sales (owed to the ATO) |
| 1B | GST on purchases (claimed back) |

With employees also: W1 total wages, W2 tax withheld from them.

**Cash or accrual.** Cash: count a sale or purchase when the money moves.
Accrual: count it on the invoice date. Small businesses usually use cash.

**Quarterly due dates** (lodge and pay):

| Quarter | Due |
|---|---|
| July–September | 28 October |
| October–December | 28 February |
| January–March | 28 April |
| April–June | 28 July |

A registered tax or BAS agent may get later dates. Weekend or public holiday:
the next business day.

**Steps with AI Accounting**

| Step | What happens | What you need | Who does it |
|---:|---|---|---|
| 1 | Set up: business name, type, folder | ABN, business type | AI Accounting (setup-accounting) |
| 2 | Read the bank statements for the quarter | Statements (CSV, Excel or PDF) for every business account, and any personal card used for business | AI Accounting (extract-bankstatements) |
| 3 | Collect invoices and receipts | Gmail access or the files in the invoices folder | AI Accounting (search-email-invoices, review-invoices, extract-invoices) |
| 4 | Sort each transaction: business or personal, what it was, GST | Answers to a few questions | AI Accounting proposes (classify-transactions); you approve |
| 5 | Link invoices to the payments | Nothing extra | AI Accounting (match-payments); you confirm |
| 6 | Wages, if any: wages paid and tax held back | Pay run reports | AI Accounting works it out; you confirm |
| 7 | Check the books match the bank balances | Statement opening and closing balances | AI Accounting (reconcile-accounts) |
| 8 | Draft BAS: G1, 1A, 1B (W1, W2), amount to pay or refund | Nothing extra | AI Accounting (prepare-bas) |
| 9 | Lodge the BAS and pay by the due date | ATO login (myGov or Online services for business) or an agent | You or your agent |
| 10 | Keep the records for 5 years | Nothing extra | AI Accounting keeps them in your folder |

**Key rule.** To claim GST back on a purchase over $82.50 (including GST) you need
a tax invoice from the supplier showing their ABN and the GST.

## Tax return

**What it is.** A yearly report of income and expenses for the financial year
(1 July to 30 June). The ATO works out the tax from it.

**Sole trader.** The business income and expenses go in the owner's own
individual tax return, with the business and professional items schedule. Tax
is at personal rates. Lodging yourself: due 31 October. Through a registered
tax agent: usually later.

**Company (Pty Ltd).** The company lodges its own company tax return and pays
company tax. The director's salary or dividends go in the director's own return.
Company returns are usually lodged by a tax agent; due dates vary, so check.

**Steps with AI Accounting**

| Step | What happens | What you need | Who does it |
|---:|---|---|---|
| 1 | Finish the books for the whole year (all four BAS quarters, or all transactions if not GST-registered) | Bank statements and invoices July–June | AI Accounting (manage-accounting) |
| 2 | Year-end items: home office costs, equipment and assets, private use, money between owner and business | Bills, hours worked, asset purchases | AI Accounting (allocate-running-costs and others); you answer questions |
| 3 | Year-end workpaper: income, expenses, profit | Nothing extra | AI Accounting (prepare-tax-report) |
| 4 | Review and lodge the return | myTax (individuals) or a registered tax agent | You or your accountant |
| 5 | Pay the tax or receive the refund; the ATO may set PAYG instalments (tax paid in advance during the next year) | Notice of assessment | You |

## Words you'll see

| Term | Meaning |
|---|---|
| ATO | Australian Taxation Office, the tax authority |
| ABN | Australian Business Number, your business ID |
| GST | 10% tax on most goods and services |
| GST credit | GST you paid on business purchases, claimed back |
| BAS | Business Activity Statement, the regular GST report |
| Tax invoice | Supplier invoice with their ABN and GST, needed to claim GST over $82.50 |
| PAYG withholding | Tax an employer holds back from wages and pays to the ATO |
| PAYG instalments | Income tax paid in advance during the year |
| STP | Single Touch Payroll, payroll software reporting wages to the ATO |
| Financial year | 1 July to 30 June |
| Lodge | Send the form to the ATO |
| Reconcile | Check your records match the bank's |
| Registered agent | A tax or BAS agent registered to lodge for you |
