---
name: match-payments
description: "Match saved invoices to the bank payments that paid them, list unpaid invoices and payments with no invoice, and save the matches the user confirms. Use when the user asks to match or link invoices and payments."
---

## Tell the user which skill is running

After loading these instructions and before doing this work, say in chat: “I’m using AI Accounting’s Match Payments skill.” Use this as the opening update for a direct request. Within a longer workflow, include it in the progress update for this step. Say it once per request when this skill is actually used. If a worker runs it, the coordinator gives the update.

## Shared case memory

When working in a selected accounting workspace, use `../manage-accounting/references/case-workflow.md` memory workflow to recall applicable entity/period facts before asking questions. Persist explicit new facts and corrections through its memory helper, read them back, and return evidence to the coordinator. Resolve conflicts with operational profile/allocation records through their owning skill; memory does not authorize posting or establish tax entitlement. If the coordinator is unavailable, disclose memory persistence as unavailable rather than claiming information was saved.

## Shared ATO research

Inspect available case facts first. Before interpreting Australian tax or GST rules, use the installed `ato-docs` skill: discover and read its `SKILL.md`, then follow its official-source search, page retrieval, entity/year checks and citation workflow. Carry the conclusion, source URLs/sections, access date and unresolved facts into this skill's work. Routine searching, saving, extraction, matching and technical setup require no tax lookup unless tax treatment is being assessed.

If `ato-docs` is unavailable, follow [the bundled ATO workflow](../../references/ato-first.md). Use PageIndex and the bundled ATO documents first, then current official ATO guidance if needed. If the applicable rule or treatment is still uncertain or unverifiable, stop the affected tax step and alert the user immediately. State what could not be verified and what is needed to resume. Do not guess, save or post an unsupported treatment, or advance a dependent step.



# Match payments

On Windows, never run `python3`, `py` or `python` directly: Codex often cannot run them, and the command then fails with "file not found". Once per chat, run `powershell -NoProfile -ExecutionPolicy Bypass -File "<absolute path to ../../scripts/install/find_python.ps1>"` and use the path it prints in place of `python3` in every command in this skill, as `& "<python path>" "<absolute script path>" ...`. Use absolute paths for scripts and files.



Use shared local SQLite storage. Users do not configure a database. Retrieve records through the bundled helper at `../../scripts/ledger/accounting_store.py` (resolve relative to this skill directory).

1. Establish the business and bank account from existing user instructions or ask if unknown. Never match unrelated businesses/accounts. Both bank transactions and verified invoices must already be imported; report missing inputs.
2. Run `python3 <helper> match-payments --business "<ID>" --account "<ID>"`. Pass `--db` for the workspace chosen in this chat. This command is read-only.
3. Populate the review report with candidates: invoice ID, supplier, invoice total/outstanding amount, transaction ID, bank date/description, proposed allocation, reasons, and ambiguity. Retrieve details using `invoices --business <ID>` and `transactions --account <ID>` if needed. Amounts are stored in cents; display currency and two decimals.
4. Matching uses currency, outstanding amount, invoice reference/supplier tokens, and dates within seven days before or ninety days after invoice date. These are proposals, not proof. Amount-only matches and candidates sharing invoices/payments must be flagged. Missing invoice dates/GST/currency remain unresolved. Confirmed allocations do not establish GST eligibility, business-use percentage or tax deductibility.
5. Ask the user to confirm concrete proposed allocations. Never convert a request to find matches into confirmation. Only after explicit user confirmation write an internal JSON payload:

```json
{"confirmed_by":"user","business_id":"business ID","account_id":"bank account ID","allocations":[{"invoice_id":1,"transaction_id":2,"amount_cents":3400}]}
```

Run `python3 <helper> confirm-payments --confirmed "<JSON path>"`. The command atomically validates identities/currency and remaining balances, preventing over-allocation. Exact confirmation replays are skipped; changed allocations require audited reversal through `correct-record` before replacement. Never fabricate user confirmation.

6. Partial payments use allocations below the invoice total. A combined bank payment can allocate to multiple invoices; multiple bank payments can allocate to one invoice. Present the whole allocation group for confirmation. These group combinations are manual proposals; the helper does not automatically search all combinations. No refunds, credit-note matching, currency conversion, or automatic correction are implemented. Explicit unmatching uses `correct-record` with kind payment, id and reason.
7. Report confirmed matches, remaining invoice balances, unallocated debits and unresolved cases. Use “unmatched/outstanding in records”, not “unpaid”: absent bank evidence does not prove nonpayment. A payment email or invoice receipt alone must not create a bank transaction or match. Keep invoice/receipt duplicate handling separate.

## Shared runtime

Use the host Python 3.11+ runtime; packages installed by the setup check are found automatically. Source files are copied into the workspace documents directory and hash verified. Relative evidence paths survive moving the complete workspace.

## Show the review table in Codex

Create a payment-match-review CSV from the actual proposal result before asking for confirmation. Include invoice/transaction IDs, supplier, bank date/description, currency, proposed_amount_cents, match reasons and pending/proposed/confirmed status. Include unresolved candidates distinctly; never label a proposal confirmed because the CSV was opened. If the engine returns no candidates, show that fact; any manually proposed pair must be clearly labelled manual and retain its unresolved issues.

Save the review artifact under the selected workspace's `output/YYYY-MM-DD/reports/` using the user's local date, choosing a new filename rather than overwriting an existing result. Use the helper's exported file where available. For a derived review CSV, use a CSV writer and faithfully preserve the returned records, stable IDs, null/unknown values, period, currency and amount units; do not invent data or change the accounting result to produce a table.

Show the CSV through the local table view by default. Pass the period so invoice rows get a **Not for this BAS** button (the user's way to leave out private, duplicate or zero-amount documents; it is saved straight to the books and can be put back). Start `python3 <helper> --db <selected workspace>/db/accounting.db review-table --csv <absolute CSV path> --title "<stage> review" --start <period start> --end <period end>` in a persistent command session. Read the initial JSON review_url, then call `open_in_codex` with `target: { type: "browser", url: "<returned review_url>" }` and `placement: "right"`. Reuse a current tab/server for the same unchanged CSV; stop stale servers when replacing them. The table provides search, sorting, issue filtering, formatted amounts/dates, managed-source document links and check/correction request buttons. Keep the underlying CSV as the versioned export. Do not open raw CSV text unless requested or the table cannot run; report a fallback honestly. If the tool returns queued, describe opening as queued rather than displayed.

The table saves requests under output/YYYY-MM-DD/review-request-*.json. It does not approve matches/classifications or update accounting records. When the user asks to process requests, read those for the current CSV, verify csv_sha256, row identity, original values and source evidence, then apply supported changes through the existing audited correction/import commands. Treat proposed values as user input, not verified facts. Ask only about unresolved evidence; preserve existing confirmation requirements for new accounting entries. Report applied versus pending requests explicitly and regenerate the affected CSV/table after corrections. An unchanged or stale CSV must never silently approve a request.

Opening or editing a review CSV does not confirm matches, approve classifications or update SQLite. Preserve the skill's existing confirmation requirements. If the user requests applying CSV edits, validate the changes against source evidence and use the existing audited correction/import commands; never silently replace database records from an edited export.

## Sales receipts and settlements

The helper supports purchase payments and sale receipts according to the imported document role. Confirm the role and direction first. Credit-note refunds still require explicit review rather than automatic matching. Matching creates links only. For accrual, subsequent posting settles receivables/payables; do not recognise the original invoice again. Partial and grouped matches must reconcile to the selected bank movement. Unpaid documents remain in document review.

## Fixed HTML report contract

Use the bundled `review-table` renderer for every CSV review. Its fixed HTML
and controls live in `../../scripts/web/review_table.py`. Do not generate a replacement HTML page,
invent a dashboard, rewrite CSS, or change layout between runs. Preserve the
renderer’s column order from the exported CSV, controls, labels, formatting,
source links and correction-request behaviour. Data, title, period, row counts,
issue messages and schema-required columns may change; presentation must not.
A different export schema may have different columns without a new design.

Open and verify the returned browser URL. Keep detailed results in that report;
chat should provide its link and any necessary action/blocker, not a duplicate
table. If the renderer fails, report the failure and link the saved CSV as an
explicit fallback; do not improvise another HTML design. Template changes require
an explicit implementation request and belong in the plugin source, never in
per-run output.

Personal-card purchases belong in expense claims. Match a company reimbursement
to its claim using record-purchase action reimburse, not to the supplier invoice.
Use the existing payment reference when linking a previously recorded reimbursement.

## Expense-claim ownership

Own payment-source and expense-claim state through record-purchase: set-source, approve, confirm-unreimbursed and reimburse. Inspect the bundled helper schema before constructing requests. Require actual user confirmation and evidence for each mutation. Keep supplier payment separate from company reimbursement. Reuse stable reimbursement references; link bank debits without recording the payment twice. These actions do not post journals; route posting to classify-transactions. Return saved claim fields to invoice reports.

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

Report the proposed or confirmed matches and remaining unmatched items. Return the result to manage-accounting if it called this skill. Treat BAS `next_step` suggestions as status; the calling workflow decides whether BAS preparation continues. A standalone request ends with this task's result.

## Passing input to commands

Commands that take `--request`, `--records`, `--rule`, `--confirmed` or `--approved` read JSON from stdin when given `-`. Pipe the JSON in (`... --request - <<'JSON'` … `JSON`) instead of writing request files: every file you write is shown to the user as an edited file. Send several documents in one call where a command accepts a list, for example `record-supporting` with `{"documents": [...]}`.

## Personal-card supplier evidence links

When a confirmed personal-card bank debit paid an already recognised purchase, use `link-supplier-payments --request -` to record evidence only, separately from a company reimbursement. Request: `{"business_id":"...","account_id":"...","source_nickname":"...","confirmed_by":"user","reason":"actual verified supplier evidence and authorization","links":[{"transaction_id":1,"journal_id":2,"amount_cents":1100}]}`. Choose the recorded personal payment source; never change ownership to bypass matching controls. Allocate the complete bank debit across live reviewed purchase journals, within their gross amounts. Split service/surcharge journals explicitly and retain distinct equal-value bank occurrences. This creates audited links, no journals or new GST. Replaying identical links is idempotent. Use the same command with `"action":"unlink"` and the transaction/journal pairs to remove mistaken or stale links with a reason before replacement. A changed source or reversed journal invalidates classification. Verify workflow, workbook and dashboard plus unchanged GST/expense totals afterward. Never invent a reimbursement or duplicate journal merely to clear a status.
