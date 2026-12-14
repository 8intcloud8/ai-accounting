# BAS and tax return process guide

Plain-language source for the how-to-do-bas-or-tax-return skill. Check every date and threshold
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

**Steps.** Shown by the diagram command (`scripts/guide/process_diagram.py`).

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

**Steps.** Shown by the diagram command (`scripts/guide/process_diagram.py`).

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
