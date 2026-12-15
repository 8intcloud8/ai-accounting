---
name: extract-bankstatements
description: "Read bank statements (CSV, Excel or PDF) into the books and produce a standard CSV and a review workbook. Use when the user asks to import, extract or combine bank statements. A date range or financial year in the request only sets the period."
---

## Tell the user which skill is running

After loading these instructions and before doing this work, say in chat: “I’m using Nabu’s Extract Bank Statements skill.” Use this as the opening update for a direct request. Within a longer workflow, include it in the progress update for this step. Say it once per request when this skill is actually used. If a worker runs it, the coordinator gives the update.

## Shared case memory

When working in a selected accounting workspace, use `../manage-accounting/references/case-workflow.md` memory workflow to recall applicable entity/period facts before asking questions. Persist explicit new facts and corrections through its memory helper, read them back, and return evidence to the coordinator. Resolve conflicts with operational profile/allocation records through their owning skill; memory does not authorize posting or establish tax entitlement. If the coordinator is unavailable, disclose memory persistence as unavailable rather than claiming information was saved.

## Shared ATO research

Inspect available case facts first. Before interpreting Australian tax or GST rules, use the installed `ato-docs` skill: discover and read its `SKILL.md`, then follow its official-source search, page retrieval, entity/year checks and citation workflow. Carry the conclusion, source URLs/sections, access date and unresolved facts into this skill's work. Routine searching, saving, extraction, matching and technical setup require no tax lookup unless tax treatment is being assessed.

If `ato-docs` is unavailable, follow [the bundled ATO workflow](../../references/ato-first.md). Use PageIndex and the bundled ATO documents first, then current official ATO guidance if needed. If the applicable rule or treatment is still uncertain or unverifiable, stop the affected tax step and alert the user immediately. State what could not be verified and what is needed to resume. Do not guess, save or post an unsupported treatment, or advance a dependent step.



# Extract Bank Statement

On Windows, never run `python3`, `py` or `python` directly: Codex often cannot run them, and the command then fails with "file not found". Once per chat, run `powershell -NoProfile -ExecutionPolicy Bypass -File "<absolute path to ../../scripts/install/find_python.ps1>"` and use the path it prints in place of `python3` in every command in this skill, as `& "<python path>" "<absolute script path>" ...`. Use absolute paths for scripts and files.



Read `../../references/proactive-tax-review.md` during every transaction-use/classification review. Analyse available facts and apply verified ATO rules proactively; ask only for missing facts that change applicability, never ask the user to decide established GST/tax rules. Keep accounting category, business use, deductibility, GST treatment and missing amount evidence separate. Reuse confirmed facts and applicable prior decisions. Resolve known zero/outside-GST/no-credit treatments without leaving them pending for unrelated missing documents.

Combine bank statement files (CSV, Excel, PDF) into a standardised CSV with columns: `date, description, debit, credit, file`, plus an editable `.xlsx` review workbook. Excel is the default user-facing review; retain CSV and local storage for source integrity.

Each CSV or Excel file goes through three steps — map, extract, validate — in a review loop so each statement's quirks are handled correctly before being added to the combined output. Follow `references/bank-mapper.md`, `references/bank-extractor.md` and `references/bank-validator.md` for each step.

## Steps

**0. Read `instructions.md` first.** It contains saved facts and preferences (e.g. known counterparties, categorisation rules) from previous runs. Apply them silently — don't re-ask the user things already answered there.

**1. Establish the input folder before extraction.** Use the selected workspace's `bankstatements/` folder. Ask only for the workspace root folder, and only when none is selected yet (setup-accounting); never ask for a separate statements folder. If the user names a different folder for this run, use it. Do not infer a folder from an attached file or scan all of Downloads. An explicit request to test a specific attached file can run that file alone; it does not establish the folder for future runs.

**2. Reuse the requested reporting dates.** Ask for dates only when missing; a BAS quarter does not require a new financial-year question.

**3. Check dependencies:** Run `../../scripts/install/check_environment.py status`. If `missing_packages` is not empty, tell the user its message and, on a yes, run `../../scripts/install/check_environment.py install` (it installs into a private folder in the Codex home; request approval for network and that folder). The scripts find those packages by themselves afterwards. Never change system Python packages or use `--break-system-packages`.

**4. List and identify files.** List all CSV/Excel/PDF files in the folder. Identify which are actual bank statements — skip anything that's clearly an invoice, bill, or receipt (those aren't statements and belong to a different workflow).

**5. Run the mapper → extractor → validator loop for each CSV or Excel statement file.** For a PDF, follow "PDF statements" below instead of the mapper and extractor, then validate the same way:

- Map: follow `references/bank-mapper.md` for the file → get a column mapping.
- Extract: follow `references/bank-extractor.md` with the file + mapping → get extracted rows.
- Validate: follow `references/bank-validator.md` with the file + mapping + rows → get a decision: `approved`, `remap`, or `re-extract`.
- If `remap`: map again using the validation feedback.
- If `re-extract`: extract again using the validation feedback.
- If `approved`: keep the rows for the combined output.
- **Cap at 3 rounds total per file.** If still not approved after 3 rounds, skip the file and warn the user which file failed and why.

**6. Save approved records automatically.** SQLite is internal assistant memory; never ask the user to install, create, or manage a database. `../../scripts/ledger/accounting_store.py` creates the selected workspace’s `db/accounting.db` (legacy fallback: `~/.ai-accounting/accounting.db`) on the first approved import. Pass `--db <chosen workspace>/db/accounting.db` on every command; the user picks the workspace at the start of each chat.

- Identify the bank account from verified source information. Reuse the same stable identifier across files and runs. If absent, ask which account the statement belongs to; never invent one or use the filename as account identity. Only AUD imports are currently supported; stop for other currencies.
- After the validator approves a file, save its rows as an internal JSON file with `decision: "approved"`, `rows: [...]`, and `issues: []`. Never label unvalidated rows approved.
- Import the full approved source rows (before financial-year filtering):

```sh
python3 ../../scripts/ledger/accounting_store.py import --source "<original statement>" --approved "<approved JSON>" --account "<stable account ID>"
```

- The script validates every row before writing, saves amounts as integer cents, and atomically saves the source hash, import history, transactions, and source links. A failure must be reported; never claim data was saved if the command fails.
- Identical source reimports are skipped. Changed extracted rows for an already imported source require explicit correction; never delete old history to force reimport.
- Statements for the same account may overlap (for example a formal statement and an app export). Rows already in the books (same date, description and amount) are linked to the new file, not added again; only the rest are added, and the file is kept as a source. If a new row has the same date and amount as an existing transaction but different wording, the script refuses the whole file: tell the user which row, and do not change descriptions or account IDs to get past it. Repeated identical rows within one file are kept. Exact source reimports are safely skipped.
- Exclude generated CSV exports from source discovery. Preserve source files.
- Retrieve the deduplicated records for the requested financial-year dates and create a fresh CSV export. If the destination exists, choose a new filename; the exporter refuses to overwrite files:

```sh
python3 ../../scripts/ledger/accounting_store.py export --account "<stable account ID>" --start "<YYYY-MM-DD>" --end "<YYYY-MM-DD>" --output "<workspace>/output/<YYYY-MM-DD>/reports/<FY>.csv"
```

Omit `--account` only when exporting all imported accounts intentionally. Use `summary` for aggregate totals and `transactions` for relevant dated records in later conversations. Those commands are read-only and do not create missing storage. Do not add opening/closing balance claims to database summaries; use separately verified source balances.

**6a. Hand off transaction review.** After faithful import, use classify-transactions to enrich the saved transactions and create or continue the single review workbook. It owns business/private purpose, categories, GST proposals and applying workbook edits. Supply stable transaction IDs, complete source rows and validation results. Preserve every source transaction.

**7. Report extraction and personal/business review results.** Include the following in the Excel workbook; keep chat to the workbook link and necessary questions/blockers. The parent agent converts internal JSON into readable results:

- Folder processed (or filename for an explicitly requested single-file test).
- Transaction date range and transaction count.
- Total money out (debits), total money in (credits), and net movement (credits minus debits), formatted to two decimal places.
- Opening and closing balances when verified from the source; otherwise say unavailable.
- Reconciliation status and any skipped files, invalid rows, or unresolved issues. Do not claim reconciled without verified balances or source totals.
- Saved workbook and CSV locations.

For multiple files, also include a compact table in the report with one row per file: filename, transaction count, total debit, total credit, balance status (`reconciled` / `boundary-not-confirmed` / `not-available` / `mismatch`), followed by combined totals. Combined totals use the final deduplicated output. Do not equate bank credits with taxable income or debits with deductible expenses.

## PDF statements

CSV and Excel files go through the scripts. Nabu has no fixed PDF statement reader: you extract each PDF yourself, text or scanned, with whatever works for that file — pdfplumber (installed by the setup check), pdftotext, a one-off script in your scratch space, or looking at the page images. Write any such code for this file only; never add it to the plugin's scripts.

- Read every page in full. If a page has no text, look at an image of the page.
- Write one JSON row per transaction, in printed order: `date` (DD/MM/YYYY), `description` as printed, `debit` or `credit` (positive, exactly one), `balance` as printed when the line shows one, `file` (file name) and `source_type: "pdf"`. Skip opening/closing balance lines, carried-forward lines, page totals and headings.
- Copy the statement's printed opening and closing balances, and its printed total debits and credits when shown. Never work them out from your own rows.
- Check your rows with validate.py (`--opening`, `--closing`), and compare your debit and credit totals with the printed totals. If anything breaks or does not tie, reread those lines of the PDF and fix the rows, up to 3 rounds. Never change a number to make it tie.
- If the statement prints no opening or closing balance (an app export or screenshot), run validate.py without them. When every row has a printed running balance and the chain has no break, it reports `balance_status: boundary-not-confirmed` and the file may be approved. Never report it as verified or reconciled; show validate.py's `flags` entry to the user next to that file. Without a running balance on every row and without opening and closing balances, it is not approved: tell the user what is missing.

CSV and Excel files are accepted without opening and closing balances. validate.py then returns a `flags` entry: show it to the user next to that file in the report and the workbook, and never call the file verified or reconciled.

## Shared runtime

Use the host Python 3.11+ runtime; packages installed by the setup check are found automatically. Source files are copied into the workspace documents directory and hash verified. Relative evidence paths survive moving the complete workspace.

## Review handoff

Use classify-transactions for the single versioned Excel review workbook and applying edits. Pass source counts, amounts, identities, exclusions and source-balance limitations. If unavailable, save the validated CSV and report classification/workbook creation as pending.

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

Report the verified import, exports and any unresolved statement issues. Return the result to manage-accounting if it called this skill. Treat BAS `next_step` suggestions as status; the calling workflow decides whether BAS preparation continues. A standalone request ends with this task's result.

## Passing input to commands

Commands that take `--request`, `--records`, `--rule`, `--confirmed` or `--approved` read JSON from stdin when given `-`. Pipe the JSON in (`... --request - <<'JSON'` … `JSON`) instead of writing request files: every file you write is shown to the user as an edited file. Send several documents in one call where a command accepts a list, for example `record-supporting` with `{"documents": [...]}`.
