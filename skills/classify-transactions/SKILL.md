---
name: classify-transactions
description: "Propose the account and GST for each bank transaction, with reasons and evidence, and save only what the user approves. Use when the user asks to classify, code or categorise bank transactions."
---

## Tell the user which skill is running

After loading these instructions and before doing this work, say in chat: “I’m using Nabu’s Classify Transactions skill.” Use this as the opening update for a direct request. Within a longer workflow, include it in the progress update for this step. Say it once per request when this skill is actually used. If a worker runs it, the coordinator gives the update.

## Shared case memory

When working in a selected accounting workspace, use `../manage-accounting/references/case-workflow.md` memory workflow to recall applicable entity/period facts before asking questions. Persist explicit new facts and corrections through its memory helper, read them back, and return evidence to the coordinator. Resolve conflicts with operational profile/allocation records through their owning skill; memory does not authorize posting or establish tax entitlement. If the coordinator is unavailable, disclose memory persistence as unavailable rather than claiming information was saved.

## Shared ATO research

Inspect available case facts first. Before interpreting Australian tax or GST rules, use the installed `ato-docs` skill: discover and read its `SKILL.md`, then follow its official-source search, page retrieval, entity/year checks and citation workflow. Carry the conclusion, source URLs/sections, access date and unresolved facts into this skill's work. Routine searching, saving, extraction, matching and technical setup require no tax lookup unless tax treatment is being assessed.

If `ato-docs` is unavailable, follow [the bundled ATO workflow](../../references/ato-first.md). Use PageIndex and the bundled ATO documents first, then current official ATO guidance if needed. If the applicable rule or treatment is still uncertain or unverifiable, stop the affected tax step and alert the user immediately. State what could not be verified and what is needed to resume. Do not guess, save or post an unsupported treatment, or advance a dependent step.



# Classify Transactions



Read `../../references/proactive-tax-review.md` during every transaction-use/classification review. Analyse available facts and apply verified ATO rules proactively; ask only for missing facts that change applicability, never ask the user to decide established GST/tax rules. Keep accounting category, business use, deductibility, GST treatment and missing amount evidence separate. Reuse confirmed facts and applicable prior decisions. Resolve known zero/outside-GST/no-credit treatments without leaving them pending for unrelated missing documents.

Read the imported bank transactions, invoices, payment matches and saved allocation results. Investigate ambiguous transactions using saved evidence first; ask only about unresolved factual ambiguities. Reuse confirmed supplier treatments only when applicable. Propose category, business/private amount and GST treatment with evidence; obtain confirmation before posting newly inferred classifications.

## Propose what is clear; ask only about the rest

Work through every transaction in the period in one pass. Never hold back clear transactions because others are unclear, and never wait for a missing invoice before proposing the account.

- **Clear** (the payee, a bank rule, case memory, earlier decisions or a saved invoice shows what it was): save a proposal now.
- **Small purchases ($82.50 or less, GST-inclusive):** no tax invoice is needed. If the supplier is an Australian business that charges GST (Officeworks, Transport NSW, tolls, cafes), claim 1/11 from the bank record; leave it at $0 only when the supply is GST-free or input-taxed, the supplier charged no GST (not registered, ARN), or the user chose to, and say which in the evidence. A missing, unitemised or unclear receipt is never the reason at this size; the helper refuses any other wording.
- **Account clear, GST not proven** (no tax invoice yet for a purchase over $82.50, offshore supplier, business share unknown): still save the proposal with the account, GST `"status": "pending"`, `"gst_cents": null`, a `resolve` saying exactly what settles it (for example "OpenAI tax invoice: ABN on it means claim the GST, ARN means no credit") and, if the rule is not looked up yet, `"source": {"verified": false, "note": "why"}`. Pending GST blocks the BAS until resolved, so nothing is claimed by mistake. Saving GST as pending is not saving a tax treatment: it records that the treatment is still open, so the ATO rule "do not save an unsupported treatment" does not stop it.
- **Not clear what it was** (unknown transfer, money in with no document, nothing to say if it was business or private): leave it unproposed and put it as one row in the "How to answer" table.

Report as "Proposed 38 of 46; 8 need you", list the proposals for one OK, then the table.

Save every inferred classification with verified tax treatment that needs the user's confirmation as a proposal, not only in the workbook: `../../scripts/ledger/accounting_store.py save-proposals --request <JSON>` with `{"proposals":[{"journal":<the full post-journal payload, including transaction_id>,"reason":"evidence and why"}]}`. Every proposal's `journal.gst` must carry `source`: a local ATO library quote `{"library":{"sha256":"...","page":n,"quote":"exact sentence from that page"}}` (the code rejects a quote that is not on the page), the official page you actually opened, `{"url":"https://www.ato.gov.au/...","section":"heading or paragraph","accessed":"YYYY-MM-DD"}` (ato.gov.au or legislation.gov.au only). If the tax source cannot be verified, still save the proposal with GST pending as above and show it in the table; never post or claim unverified GST. Never cite a page you did not read. Look up each distinct treatment once per period (not per transaction) before proposing, and reuse that citation for every row with the same treatment. The citation is kept with the posted journal, shown in the review workbook and the BAS evidence, and any unverified source is a BAS blocker until rechecked. Proposals stay off the ledger and show as `proposals_awaiting_approval` in workflow-status. Saving again replaces a transaction's open proposal. List with `proposals --start --end`; `proposal-groups --start --end` groups them by payee for review in chat; `export-proposals --start --end` writes the standard editable review workbook and `apply-proposals-workbook --workbook <file>` applies its Decision column (only on the user's returned file). Only after the user's explicit approval, run `decide-proposals --request '{"approve":[ids],"reject":[ids],"note":"..."}'`; approval posts the saved journal, rejection returns the transaction for a new proposal. One call is all or nothing: if any approved proposal cannot be posted, none of the call is saved and the error names that proposal; fix or reject it, then run the call again.

Use `../../scripts/ledger/accounting_store.py post-journal --request <JSON>`. Resolve helper relative to this skill and pass `--db <chosen workspace>/db/accounting.db`. Money is integer cents. Every journal must balance. The chart follows Xero's Australian default codes; read `references/chart-of-accounts.md` before choosing accounts. Engine accounts: 090 bank, 820 GST (one account for sales and purchase GST), 610 receivables, 800 payables, 880 owner drawings, 881 owner funds introduced, 900 loan. Choose the most specific expense account, e.g. phone/internet 489, bank fees 404, software and SaaS subscriptions 485, wages 477, super 478, electricity 445, accountant 412, domestic travel 493, insurance 433; use 429 General Expenses only when nothing specific fits.

Example confirmed cash sale:
```json
{"reference":"sale-unique-reference","date":"2026-07-01","description":"Customer payment","transaction_id":1,"lines":[{"account":"090","debit_cents":11000},{"account":"200","credit_cents":10000},{"account":"820","credit_cents":1000}],"gst":{"label":"sale","gross_cents":11000,"gst_cents":1000,"status":"reviewed","attribution_date":"2026-07-01","evidence":"Verified source invoice and payment"}}
```
For purchases debit the expense/asset account and 820 GST, credit 090 bank. Link `invoice_ids` for purchase GST evidence. If missing invoice evidence leaves GST entitlement uncertain, leave GST pending with a `resolve` (the account can still be proposed) and show it in the table. Existing entries flagged `invoice_missing` need review before the affected BAS step can advance. Use label sale/purchase/sale_refund/purchase_refund/excluded/settlement. Use settlement only for evidenced GST-control settlements; excluded movements cannot change GST control balances. Refund inputs are positive amounts; reverse ledger direction, and the report subtracts refunded GST. The bank direction must match the classification, and the 820 GST lines must net to the journal's GST (credit for sales, debit for purchases). Pending GST stays null and status pending. Zero-rated/exempt treatment needs evidence too.

Transfers/loans/capital use excluded with zero gross/GST; retain explanatory evidence. A transfer between two of the business's own imported accounts is two movements, one per statement: post each against 090 and 855 Transfers Between Own Accounts (label excluded, zero gross/GST, no ATO source needed), never as income/expense or 850 Suspense. `transfers_unmatched` in workflow-status means 855 does not net to zero for the period: find and post the other side, or explain a transfer that crosses the period end. Private company expenses need a justified director-loan treatment rather than an assumed deduction.

For non-cash GST, verify the actual attribution date, source recognition and payment treatment; avoid a second GST item when a receivable/payable is settled. Reviewed cash GST needs the linked bank transaction. Cash partial payments use confirmed links and per-invoice GST caps. For a multi-invoice journal supply invoice_tax_allocations as a list of invoice_id/gst_cents objects summing to the journal GST. The engine prevents cumulative overclaiming. A complete ledger journal cannot mix sale and purchase GST.

Review current official ATO guidance before final tax treatment. Use `reverse-journal --request <JSON>` with id/reason for correction, then post replacement with a new reference. Print what was posted and what remains unresolved.

## Bank rules (like Xero)

Before classifying a period, run `../../scripts/ledger/accounting_store.py --db <db> apply-bank-rules --start <start> --end <end>`. Every open bank line an active rule matches gets a proposal coded like the rule's journal and scaled to its amount; show them grouped by rule for one OK, as Xero shows "rule applied". Lines in `skipped` (money the other way) are classified normally.

When the user says a confirmed transaction should always be coded that way ("always do Telstra like this", "make it a rule"), post or approve that journal first, then run `save-bank-rule --request '{"journal_id": <id>, "match": "<word on the bank line>", "note": "<why>"}'`. Use the shortest distinctive word or name on the line (the payee, not reference numbers); it matches whole words only. `bank-rules` lists them; `end-bank-rule --request '{"id": <n>, "reason": "..."}'` stops one ("Telstra is personal now": end it, then code the next one and make a new rule). Never edit or delete a rule otherwise. A purpose-only fact with no confirmed journal yet ("Aldi is always personal") stays in case memory as `supplier.<name>.purpose`.

Tax rates are shown with Xero's names (GST on Income, GST Free Income, GST on Expenses, GST Free Expenses, BAS Excluded; assets take the expense rates, as in Xero's Simpler BAS); use these names with the user.

## Review workbook

Continue the user's latest Excel review when one exists. Read the saved workbook and its baseline/support records before changing it; preserve user edits, source values, stable transaction IDs/accounts, confirmations and exclusions. Do not launch a replacement HTML table or expose an Evidence column. Keep tax sources and reasons in supporting records keyed by ID/account, with concise treatment and actual missing evidence in the workbook Notes.

For a new review, save proposals first, then run `export-proposals --start --end`: it writes the standard workbook (Summary by payee group, Review with one row per proposal and editable Decision / New account / Note columns, hidden check column). Do not build a different workbook layout. Apply the user's returned file with `apply-proposals-workbook --workbook <file>`; rows edited after the proposal changed are skipped as stale and reported.

Save under the selected workspace's `output/YYYY-MM-DD/reports/` with a new filename. Check saved amounts, identities, formulas, controls and visible layout before delivery. Apply workbook edits only when requested: verify baseline/source evidence and identity, reject duplicate/missing IDs or stale source changes, use supported audited correction/posting commands and preserve existing confirmation requirements. Report applied versus pending changes and regenerate the affected workbook. If Excel cannot be produced, report the blocker; offer the existing fixed `review-table` renderer as an explicit fallback, never a silent default or redesigned HTML report.

## Accrual recognition and settlements

Read `references/accrual-workflow.md` for complete invoice/settlement examples. Use invoice_ids for sales as well as purchases so document completeness is visible. For accrual, post invoices to receivables/payables without requiring a bank link. Later payments settle those accounts with zero additional GST and confirmed payment links. The engine rejects a second live recognition of an accrual document; reverse and replace a mistaken recognition. Split recognition of one document is not supported by this version.

G1 uses GST-inclusive gross: for reviewed sales, gross_cents must reconcile to net sales/other-income lines plus GST. GST-free/input-taxed sales still use sale with evidenced zero GST, not excluded. Separate non-sales receipts into justified balance-sheet lines.

## Showing transactions

Whenever you show the user bank transactions (any list: "show me these", a payee group, the unclassified ones), run `export-transactions --start --end` with `--ids 12,15,...` for just those transactions (for the whole period, link the live `output/BAS live/<start> to <end>/BAS workbook.xlsx` instead: every change rewrites it). It writes an Excel workbook in `output/` with a Summary by payee and one row per transaction showing its status (Classified, Proposed, Not classified), category and GST. Give the user the workbook link, plus a short grouped summary in chat (count and total per payee group). When the user asks to see transactions in chat (inline, "list them", "show me"), paste the command's `chat_table` exactly as returned, whatever the row count: do not retype it, reformat it, add columns or put it in a code block. Without such a request, never paste a table of more than 10 transactions in chat. For proposals the user will approve in Excel, use `export-proposals` instead: its Decision column can be applied back.

## How to answer

Keep replies short and easy to scan. Start with one line saying what was done, with counts and totals (for example "Classified 30 of 46 November transactions; 16 need you."). Then show everything the user must answer, check or provide as one table, never as paragraphs or a long numbered list:

| # | Item | Amount (AUD) | Problem | What I need |
|---:|---|---:|---|---|
| 1 | Paxus (5 credits) | 30,604.05 | No invoice or RCTI saved | Invoices, or confirm they are sales |
| 2 | OpenAI (2) | 64.20 | Business use not known | Business or personal? |

- One row per payee or group, not per transaction; show the count in Item.
- Problem: what blocks it, in a few words. What I need: the one fact or document that unblocks it, asked so the user can answer in a word where possible.
- Use only amounts the commands returned.
- Put ATO and other links on one short "Sources:" line under the table, not inside sentences.
- At most two short sentences outside the table. No background explanations unless the user asks why.
- Finish with one line on what happens next once the user answers.

## Showing data with Visualize

When you show the user data that reads better as a view than as sentences (several transactions, invoices or matches; BAS labels and amounts; totals by category, supplier, payee or month; items the user must pick or check), also show it inline with the built-in Visualize skill. Read and follow its rules for where its files go, build the view only from figures the commands returned (never retype or estimate numbers), and put its content reference on its own line in your message. Pick the simplest form that fits: a table for rows, a bar chart for amounts by category or month, a few key figures for BAS totals. Keep the plain chat text, tables and file links the other rules ask for as well, so the answer stands even if the view does not show. Skip Visualize for a single figure, a yes/no answer or a short question. Never mention Visualize to the user.

## Finish the requested task

Report the classification proposals or approved entries and any decisions still needed. Return the result to manage-accounting if it called this skill. Treat BAS `next_step` suggestions as status; the calling workflow decides whether BAS preparation continues. A standalone request ends with this task's result.

## Passing input to commands

Commands that take `--request`, `--records`, `--rule`, `--confirmed` or `--approved` read JSON from stdin when given `-`. Pipe the JSON in (`... --request - <<'JSON'` … `JSON`) instead of writing request files: every file you write is shown to the user as an edited file. Send several documents in one call where a command accepts a list, for example `record-supporting` with `{"documents": [...]}`.

## Personal-card supplier evidence links

When a confirmed personal-card bank debit paid an already recognised purchase, use `link-supplier-payments --request -` to record evidence only, separately from a company reimbursement. Request: `{"business_id":"...","account_id":"...","source_nickname":"...","confirmed_by":"user","reason":"actual verified supplier evidence and authorization","links":[{"transaction_id":1,"journal_id":2,"amount_cents":1100}]}`. Choose the recorded personal payment source; never change ownership to bypass matching controls. Allocate the complete bank debit across live reviewed purchase journals, within their gross amounts. Split service/surcharge journals explicitly and retain distinct equal-value bank occurrences. This creates audited links, no journals or new GST. Replaying identical links is idempotent. Use the same command with `"action":"unlink"` and the transaction/journal pairs to remove mistaken or stale links with a reason before replacement. A changed source or reversed journal invalidates classification. Verify workflow, workbook and dashboard plus unchanged GST/expense totals afterward. Never invent a reimbursement or duplicate journal merely to clear a status.

## Personal cards that sometimes pay for the business

When a personal card or account is imported, run `suggest-purpose --start --end` before classifying its lines. It scores every undecided line from workspace evidence: a user-confirmed `supplier.<name>.purpose` fact in case memory (strong), a saved invoice or receipt for the same amount near the date from a matching supplier (strong, Business), how the same payee was decided before (strong), the same payee paid from a business account (medium), and the merchant type (medium; phone, internet, fuel, tolls, parking, rides, energy and electronics are Shared). Card repayments and transfers come back as Transfer. Results are grouped by payee: answer once per merchant, never once per charge.

- Read every line's `signals` before acting; they are evidence, not a decision. Add your own evidence (invoice text, memory, Gmail results) where it changes the answer.
- Show the user one message: high and medium suggestions as one table by payee to OK in one reply, then the `ask` payees as rows of the "How to answer" table with your best answer in What I need. Shared payees need the business-use %, which only the user can give.
- After the OK, record each line as `how_to_record` says. Business on a personal card: post the expense and GST with the credit to `business_funding_account` (900 Loan for a company, 881 Funds Introduced for a sole trader), never to 090 bank. Claim GST only with a tax invoice for purchases over $82.50 including GST, and only for the business share (ATO: https://www.ato.gov.au/businesses-and-organisations/gst-excise-and-indirect-taxes/gst/tax-invoices and https://www.ato.gov.au/businesses-and-organisations/gst-excise-and-indirect-taxes/gst/claiming-gst-credits; check they are current). Personal: `review-transaction-purpose` with outside_bas=true. Shared: allocate-running-costs with the user's %. When an already recognised purchase was paid with the card, use `link-supplier-payments` instead.
- Save each merchant answer to case memory so the next period's history signal decides it without asking.

## Business, Personal and Shared purpose

Keep transaction purpose separate from company recognition and GST allocation. Use `review-transaction-purpose --request -` for explicit confirmed purpose corrections on a recorded personal source: business_id, account_id, source_nickname, start/end, confirmed_by=user, and records with transaction_id, purpose (Business/Personal/Shared), category, outside_bas boolean, and reason. Shared does not establish a business percentage or GST claim. Set outside_bas=true only when the user explicitly retains the payment outside this BAS; it closes purpose review without posting a company expense or GST. Existing postings or supplier links must be resolved before such exclusion. Changed source evidence invalidates the review. Do not infer a percentage or claim simply to clear a status. Export the workbook to show its Purpose column and refresh the dashboard purpose counts.
