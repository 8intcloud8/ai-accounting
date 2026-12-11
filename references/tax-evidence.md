# Check missing evidence for BAS or income tax

Use this during the requested accounting workflow. Follow [ATO research](ato-first.md) before assessing tax treatment.

Draft intake coverage. This questionnaire has not yet been mapped exhaustively to year-specific BAS and return instructions or independently reviewed. Record uncovered topics as unresolved.

Use the question coverage below to guide the evidence interview. Check current official ATO instructions for the entity and year when you need to establish whether a topic applies.

## Start with available facts

Read the selected workspace profile, previous intake, reporting settings and supplied records. Identify what is known, its source and applicable dates. Reuse confirmed facts for their applicable entity and period. Verify changes when a new period could affect them. Keep the company and its director's individual return as separate cases. A sole trader's business belongs in their individual case.

Use the task, entity and period the user already gave. Ask only for missing scope. Check original versus amendment, activities, ownership changes and residency only where relevant. If both BAS and a return were requested, reuse shared evidence and track missing items separately for each. Resolve the workspace through setup-accounting if needed. Do not request full TFNs, account credentials or refund banking details for intake.

## Interview progressively

Use the topic reference as a coverage checklist. Ask at most three related questions per turn, with ordinary language and an unknown option. Explain briefly why a question matters when it is unclear. Ask about events and records, then assess applicable law yourself. Do not ask the user to diagnose PSI, Division 7A, GST-free status or deduction entitlement.

First screen for applicable topics. Drill down only into triggered branches. Inspect already-authorised records before asking the user to repeat information. Never ask the user for an amount or total the records can produce (e.g. wages paid, loan repayments, sales): compute it from the bank transactions and documents, show the figure and workings, and ask only for confirmation or the specific missing document. A missing or blank answer stays unknown. Record explicit negative answers. New transaction evidence can reopen an apparently inapplicable topic.

## BAS intake

Start with the actual activity statement or saved ATO evidence for the selected period. Check its due date, frequency, reporting method and labels, plus the effective GST registration and accounting basis. Reuse confirmed settings until new evidence or a change in circumstances makes them stale. Ask for the statement or specific missing facts. Use labels and activities to screen for PAYG withholding, PAYG instalments, FBT instalments, fuel tax credits, wine equalisation tax, luxury car tax and deferred import GST. Keep answers unknown where evidence is insufficient. For applicable labels, derive figures from available records before asking for missing evidence.

Persist confirmed facts with the shared `../scripts/ledger/accounting_store.py` and the selected workspace's `db/accounting.db`.

- Use `update-profile --request -` for confirmed `gst_registered`, `gst_basis` and the reason for a change. Follow the helper's review requirements when existing GST entries are affected.
- Use `configure-reporting --request -` for the confirmed method, expected accounts, `gst_turnover_under_10m` and evidence. The plugin's BAS workpaper supports confirmed Simpler BAS. Verify turnover and reporting method against ATO records or other applicable evidence. Verify the cash/non-cash GST basis separately.
- Use `save-bas-registrations --request -` for confirmed business-wide answers. Run `bas-applicability` for the requested period and save new period answers with `save-bas-applicability --request -`. Follow [BAS applicability](bas-applicability.md) for request fields and evidence.

## Income tax return intake

Use the entity-specific branch and the ATO return instructions for the income year. Start from supplied income records, prefill if available, and the prior return or financial statements where relevant. Identify gaps in income, expense evidence and year-end adjustments. Check for duplicate claims or reimbursements across business and personal cases when the facts warrant it. Keep GST basis separate from the method for recognising income. Skip the BAS interview for return-only requests.

## Save and continue

Save an intake JSON and concise Markdown evidence checklist under the selected workspace's output/<local-date>/reports/tax-intake-<unique-run-id>/. Once a run has started, update its own artifacts and preserve previous answers with a dated change history. Each case records entity, task, dates, question ID, answer, unknown/confirmed/evidence-pending status, source, confirmed date, effective period, linked evidence and next action. Collect only data needed for applicable questions. Never put private client answers in the package source or global agent memory.

Read back saved facts and link the checklist. Summarise the scope, missing evidence, who can supply it and the next supported step. Report applicable gaps or any save failure clearly. Intake status describes the evidence collected. Calculation and lodgement have their own checks.

Continue with the requested preparation in the current workflow when its prerequisites are met. Treat any BAS `next_step` returned by a save command as advisory. If the user only asked what is missing, finish with the evidence checklist.

## Question coverage

Use these topics to screen for relevant follow-up questions. Derive follow-up questions from the facts and current year-specific ATO instructions.

### Shared facts and records
- Entity/claimant, legal structure, activities, period, original/amended return, start/stop dates, relevant residency and ownership changes.
- All bank, credit-card, cash, merchant/platform and foreign-currency channels; statement coverage and opening/closing balances.
- Sales/income sources, invoices/RCTIs, refunds, grants, insurance/compensation, asset sales, barter and overseas transactions.
- Expense records, business purpose, private use, asset ownership, who incurred/paid the expense, reimbursements and claims already made elsewhere.
- Prior lodged returns/BAS, assessments, accountant adjustments, opening balances, carried-forward items and outstanding corrections.

### BAS branch
- GST registration dates/changes, reporting frequency, cash/non-cash basis, actual reporting method and labels shown on the activity statement.
- Sales types and locations, exports/imports, GST-free/input-taxed activities, special arrangements such as GST groups or margin scheme where applicable.
- Invoice/payment dates, unpaid/part-paid balances, credit notes, bad debts and changes in use.
- Capital purchases/disposals, mixed-purpose costs and GST supporting evidence, including import documentation.
- Employees/director wages, withholding, PAYG instalment notices, fringe benefits instalments, fuel use and any other obligations shown on the statement. Screen specialist taxes when activities trigger them.
- Previously reported amounts, corrections and annual adjustments. Do not substitute a GST-only workpaper for all applicable BAS labels.

### Annual business branch
- Financial statements, debtors/creditors, stock, work in progress, prepayments/accruals and accounting/tax timing differences.
- Assets acquired/disposed of, dates first used/ready for use, finance/leases, depreciation schedules and business-use evidence.
- Payroll, super payments and timing, contractors, benefits, reimbursements, entertainment, donations and other items needing tax adjustments.
- Services mainly generated by an individual's efforts, contracts, client concentration, payment terms, equipment, rectification liability, other workers and premises. These facts support a PSI/PSB assessment.
- Loans, interest, related parties, overseas dealings, capital gains/losses, prior tax losses, ownership changes and relevant elections.
- Company follow-ups: director/shareholder payments and loans, personal benefits, dividends/franking, group relationships and turnover/passive-income evidence relevant to concessions.
- Partnership/trust follow-ups: governing agreements/deeds, partners/beneficiaries, allocation/distribution records and dates, unpaid entitlements, elections and prior schedules. Route complex determinations to specialist review.

### Individual branch
- Residency and changes, employment and government payments, interest, dividends, managed funds, trust/partnership distributions, business/gig income and foreign income/tax.
- Rental properties, ownership shares, availability/private use, finance, repairs/improvements and acquisition/disposal records.
- Property, shares, crypto and other asset disposals/transfers with cost-base and prior loss records.
- Work expenses, vehicles/travel, home working, education, donations, tax-agent costs, reimbursements and evidence.
- Personal super contributions, acknowledgement records, reportable contributions, income tests and education-loan obligations where relevant.
- Spouse/relationship dates and relevant income, dependants, private hospital cover and Medicare entitlement/exemptions where relevant to the return.
- Reconcile prefill with actual statements and missing income. Ask age/date-of-birth facts only where a rule requires them.

### Source map — researched 7 November 2026

These are design sources. Refresh topic-specific ATO instructions for the selected year before assessing a case. This is a screening design derived from ATO coverage, not an ATO-issued universal questionnaire.

- ATO small-business education, Tax return records, income and source-record table
  https://smallbusiness.taxsuperandyou.gov.au/record-keeping/tax-returns-records
- ATO small-business education, Records required for GST, supporting transactions and adjustments
  https://smallbusiness.taxsuperandyou.gov.au/record-keeping/records-required-for-gst
- ATO small-business education, Company record-keeping requirements, financial statements and calculation evidence
  https://smallbusiness.taxsuperandyou.gov.au/record-keeping/record-keeping-requirements-3
- ATO education topic references for personal services income, home business and vehicles
  https://smallbusiness.taxsuperandyou.gov.au/record-keeping/personal-services-incomes-records
  https://smallbusiness.taxsuperandyou.gov.au/record-keeping/home-based-business-deductions-records
  https://smallbusiness.taxsuperandyou.gov.au/record-keeping/motor-vehicle-deductions-records
- ATO Community, Spouse details and your tax return, family circumstances and income tests
  https://community.ato.gov.au/s/article/a079s0000009GmvAAE/spouse-details-and-your-tax-return

Direct fetch of the ATO Completing your BAS for GST page returned 403 during research. Its timing provisions require live verification through the browser before use. Search-index extracts were available for PSI and Division 7A but were not treated as verified full guidance. The individual and entity-specific screening branches require current return instructions during use.
