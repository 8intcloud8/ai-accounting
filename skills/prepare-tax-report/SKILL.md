---
name: prepare-tax-report
description: "Prepare the year-end trial balance and income and expense workpaper for the tax return from approved transactions. Use when the user asks for the annual tax workpaper, the year's profit or figures for the accountant."
---

## Tell the user which skill is running

After loading these instructions and before doing this work, say in chat: “I’m using AI Accounting’s Prepare Tax Report skill.” Use this as the opening update for a direct request. Within a longer workflow, include it in the progress update for this step. Say it once per request when this skill is actually used. If a worker runs it, the coordinator gives the update.

## Shared case memory

When working in a selected accounting workspace, use `../manage-accounting/references/case-workflow.md` memory workflow to recall applicable entity/period facts before asking questions. Persist explicit new facts and corrections through its memory helper, read them back, and return evidence to the coordinator. Resolve conflicts with operational profile/allocation records through their owning skill; memory does not authorize posting or establish tax entitlement. If the coordinator is unavailable, disclose memory persistence as unavailable rather than claiming information was saved.

## Shared ATO research

Inspect available case facts first. Before interpreting Australian tax or GST rules, use the installed `ato-docs` skill: discover and read its `SKILL.md`, then follow its official-source search, page retrieval, entity/year checks and citation workflow. Carry the conclusion, source URLs/sections, access date and unresolved facts into this skill's work. Routine searching, saving, extraction, matching and technical setup require no tax lookup unless tax treatment is being assessed.

If `ato-docs` is unavailable, follow [the bundled ATO workflow](../../references/ato-first.md). Use PageIndex and the bundled ATO documents first, then current official ATO guidance if needed. If the applicable rule or treatment is still uncertain or unverifiable, stop the affected tax step and alert the user immediately. State what could not be verified and what is needed to resume. Do not guess, save or post an unsupported treatment, or advance a dependent step.



# Prepare Tax Report

On Windows, never run `python3`, `py` or `python` directly: Codex often cannot run them, and the command then fails with "file not found". Once per chat, run `powershell -NoProfile -ExecutionPolicy Bypass -File "<absolute path to ../../scripts/install/find_python.ps1>"` and use the path it prints in place of `python3` in every command in this skill, as `& "<python path>" "<absolute script path>" ...`. Use absolute paths for scripts and files.



Resolve entity and financial-year dates. Reuse the saved evidence checklist. If key facts are missing, use the income tax section of [tax evidence](../../references/tax-evidence.md) in this workflow. Run `../../scripts/ledger/accounting_store.py tax-report --start YYYY-MM-DD --end YYYY-MM-DD` against the selected workspace. Show account balances, unresolved classifications and saved CSV/JSON.

The result also has `tax_return`: each account's year total on its return label (sole trader: business schedule P8; company: item 6), from the 2026 ATO instructions in the ATO library, and `tax_return_workbook`, an Excel file with the labels to copy into the return and the accounts behind them. Show the labels and totals in the chat, then go through every `checks` item with the user (for example consultants versus accountants, entertainment add-back, tax depreciation, car method). Pass on `warning` when present. Trusts and partnerships get no labels yet; say so.

## Fixed asset register and tax depreciation (like Xero's fixed assets)

When the books show equipment, tools, computers or vehicles bought for the business (an asset account such as 710 or 720, or a large purchase), add each one to the register from its invoice: `save-fixed-asset --request -` with `{"name","account":"720","cost_cents" (GST-exclusive if the GST credit was claimed),"first_use_date","business_use_percent","evidence":"<invoice file>"}`. Work out the business use from the records first and ask only to confirm. Then run `depreciation-schedule --start <1 July> --end <30 June>`: it applies the small business depreciation rules (instant asset write-off under $20,000 for the business share; otherwise the small business pool at 15% then 30%; a pool under the threshold is written off), and the tax report includes it as `tax_depreciation`. Use `total_deduction_cents` at the Depreciation expenses label, not book depreciation. Go through its `checks` and `blockers` (turnover under $10 million must be confirmed; cars, disposals and years after 2025-26 need checking).

This is an accounting workpaper, not a tax payable calculation or lodged return. Separately review capital assets/depreciation, non-deductible items, private use, reimbursements, losses and entity-specific tax adjustments using current ATO guidance. Keep company and individual returns distinct. Income-tax and GST timing can differ; do not relabel cash movements as accrual profit.

Do not claim a complete income statement or balance sheet without opening balances and all accrual/adjustment entries. Record tax_adjustments completion only after an actual documented review, and retain outstanding unsupported calculations explicitly.

## Show the review table in Codex

Open the generated annual accounting workpaper CSV returned by the helper. Explain its period, incomplete classifications and bookkeeping scope before asking for review; do not describe it as a complete tax return.

Save the review artifact under the selected workspace's `output/YYYY-MM-DD/reports/` using the user's local date, choosing a new filename rather than overwriting an existing result. Use the helper's exported file where available. For a derived review CSV, use a CSV writer and faithfully preserve the returned records, stable IDs, null/unknown values, period, currency and amount units; do not invent data or change the accounting result to produce a table.

Show the CSV through the local table view by default. Start `python3 <helper> --db <selected workspace>/db/accounting.db review-table --csv <absolute CSV path> --title "<stage> review"` in a persistent command session. Read the initial JSON review_url, then call `open_in_codex` with `target: { type: "browser", url: "<returned review_url>" }` and `placement: "right"`. Reuse a current tab/server for the same unchanged CSV; stop stale servers when replacing them. The table provides search, sorting, issue filtering, formatted amounts/dates, managed-source document links and check/correction request buttons. Keep the underlying CSV as the versioned export. Do not open raw CSV text unless requested or the table cannot run; report a fallback honestly. If the tool returns queued, describe opening as queued rather than displayed.

The table saves requests under output/YYYY-MM-DD/review-request-*.json. It does not approve matches/classifications or update accounting records. When the user asks to process requests, read those for the current CSV, verify csv_sha256, row identity, original values and source evidence, then apply supported changes through the existing audited correction/import commands. Treat proposed values as user input, not verified facts. Ask only about unresolved evidence; preserve existing confirmation requirements for new accounting entries. Report applied versus pending requests explicitly and regenerate the affected CSV/table after corrections. An unchanged or stale CSV must never silently approve a request.

Opening or editing a review CSV does not confirm matches, approve classifications or update SQLite. Preserve the skill's existing confirmation requirements. If the user requests applying CSV edits, validate the changes against source evidence and use the existing audited correction/import commands; never silently replace database records from an edited export.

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

## Finish the annual workpaper

Show the saved annual workpaper, open checks and the evidence needed to resolve them. Return the result to the calling workflow. Follow the requested income-year scope when an accounting command returns a BAS `next_step`.

## Passing input to commands

Commands that take `--request`, `--records`, `--rule`, `--confirmed` or `--approved` read JSON from stdin when given `-`. Pipe the JSON in (`... --request - <<'JSON'` … `JSON`) instead of writing request files: every file you write is shown to the user as an edited file. Send several documents in one call where a command accepts a list, for example `record-supporting` with `{"documents": [...]}`.
