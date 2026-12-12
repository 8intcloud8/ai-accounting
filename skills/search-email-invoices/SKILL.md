---
name: search-email-invoices
description: >
  Use when the user wants bills, invoices, or receipts found in their EMAIL
  and saved to disk — "find/get/show my bills", "search for invoices", "hunt
  down receipts", "collect bills for tax time / BAS", or gathering source
  documents for a date range. Searches Gmail with Codex's built-in Gmail,
  shows a checklist inline in the chat, then saves the selected documents
  locally with a manifest.
  Not the Xero connector: Xero returns ledger records already entered in the
  books (supplier, amount, paid/unpaid) and cannot retrieve the original PDF.
  For documents, receipts, attachments, or anything for the accountant, tax,
  or BAS, use this skill. Use Xero only when the user names Xero or asks what
  is owed, outstanding, or overdue. If ambiguous, ask first.
metadata:
  version: "0.8.1"
---

## Tell the user which skill is running

After loading these instructions and before doing this work, say in chat: “I’m using AI Accounting’s Search Email for Invoices skill.” Use this as the opening update for a direct request. Within a longer workflow, include it in the progress update for this step. Say it once per request when this skill is actually used. If a worker runs it, the coordinator gives the update.

## Shared case memory

When working in a selected accounting workspace, use `../manage-accounting/references/case-workflow.md` memory workflow to recall applicable entity/period facts before asking questions. Persist explicit new facts and corrections through its memory helper, read them back, and return evidence to the coordinator. Resolve conflicts with operational profile/allocation records through their owning skill; memory does not authorize posting or establish tax entitlement. If the coordinator is unavailable, disclose memory persistence as unavailable rather than claiming information was saved.

## Shared ATO research

Inspect available case facts first. Before interpreting Australian tax or GST rules, use the installed `ato-docs` skill: discover and read its `SKILL.md`, then follow its official-source search, page retrieval, entity/year checks and citation workflow. Carry the conclusion, source URLs/sections, access date and unresolved facts into this skill's work. Routine searching, saving, extraction, matching and technical setup require no tax lookup unless tax treatment is being assessed.

If `ato-docs` is unavailable, follow [the bundled ATO workflow](../../references/ato-first.md). Use PageIndex and the bundled ATO documents first, then current official ATO guidance if needed. If the applicable rule or treatment is still uncertain or unverifiable, stop the affected tax step and alert the user immediately. State what could not be verified and what is needed to resume. Do not guess, save or post an unsupported treatment, or advance a dependent step.



# search-email-invoices

Find every bill, invoice and receipt in Gmail for a period, show them in one checklist inline in the chat, and save the ones the user selects into the accounting workspace.

Everything runs on Codex's built-in tools and one local script; there is no invoice server to install.

- **Gmail:** Codex's built-in Gmail plugin searches, reads messages or threads and gives attachment links. Tool names differ between Gmail versions (for example `gmail_search_emails` or a thread search, `gmail_read_email` or a thread read, `gmail_read_attachment`): use whichever search, read and attachment tools are available.
- **Checklist:** the built-in Visualize skill shows the checklist inline.
- **Merge and save:** `<python> <plugin>/scripts/intake/email_invoices.py`, where `<plugin>` is this skill folder's `../..`. It prints only counts, paths and failures.

`<python>` is `python3` on Mac and Linux. On Windows, use the path printed by `powershell -NoProfile -ExecutionPolicy Bypass -File "<plugin>/scripts/install/find_python.ps1"`.

## Output rules

- Every search result message must show the list: paste the checklist command's `chat_list` exactly as returned, every time, even for one invoice, on every system (Windows included). Never replace it with a count or a summary, never retype or reformat it, never put it in a code block. Add the inline checklist reference after it when available. After a save, give verified counts and the folder and manifest paths.
- Tool output is chat output. Never print raw Gmail results, candidate or bill arrays, raw bodies, MIME, file bytes or download links. `chat_list` is the only invoice list to show. Keep Gmail data inside the tool orchestration (Codex `functions.exec`) and in local JSON files; emit only progress counts and real blockers.
- If orchestration state is lost, reload the run file; do not rerun searches.

## What to say

Write for someone who is not technical. Use these messages for results and approvals after the opening skill update.

- Search complete: "Found [N] invoices in Gmail. Reply **save all**, or **save rows 1, 3**." Then `chat_list` exactly as returned (always, even when N is 1), then the inline checklist reference when available. Creating the fragment or including its reference does not prove the user can see it; the pasted list is what they can rely on.
- Saving needs the user's OK: "OK to save [12] invoices from Gmail into [<workspace>/invoices]? Reply **yes**."
- Saved: "Saved [12] invoices to [folder link]. List: [manifest.csv link]." If some failed, add: "[2] couldn't be saved: [Vendor] ([reason in plain words, e.g. the email has no file])."
- Something failed: say what didn't happen and what the user can do, in one sentence.

Never mention plugins, scripts, Visualize, JSON, MCP, metadata, payloads, sandbox or "approval review".

**Save selected** sends `Save invoice review <run_id>, rows 1, 3, 4.` into the chat as the user's message (step 5). A typed "save", "yes", "ok" or "save all" with no such message means every row of the checklist. If Codex then needs the user's OK, ask the saving question above once. A "yes" to it is the approval; don't ask again.

## 1. Confirm Gmail

Check that the built-in Gmail tools are available. If they are not, say: "Gmail isn't connected in Codex. Open **Plugins**, install or connect **Gmail**, then ask me again." and stop.

Make one minimal Gmail search and note the connected account's address. If no account is connected, say so and stop.

## 2. Ask for missing inputs, in one message

Bills are business by default (`--category business`; business runs drop the user's personal vendors). Never ask business or personal; use `personal` only if the user asks for personal bills.

- The period (accept "FY25", "last quarter" or dates; normalise to `YYYY-MM-DD`). Treat "all time" or "all the time" as `1970-01-01` to today and omit the Gmail `after:` filter.
- Where to save, only if not settled in this chat: read `$CODEX_HOME/accounting-workspaces.json` (default `~/.codex`).
  - Workspaces listed: ask "Which workspace should I use?". Never ask for a separate save folder.
  - No workspaces: ask "Which folder should I save the invoices to?" and use the answer for this run.

The destination is `<workspace>/invoices` (or the folder given), as an absolute path. The script adds `<Category>/<date range>/` and `manifest.csv`.

## 3. Search

Every query: `after:YYYY/MM/DD before:YYYY/MM/DD` (omit `after:` for all time; `before:` is the day after the last day) and `-in:spam -in:trash`. Use the Gmail search tool and page to the end. When the results already give each message's date, sender, subject and attachment filenames, they are the candidate metadata: do not read messages one by one. When they do not (some Gmail versions return only thread IDs and snippets), read each matching thread or message for just those fields, in batches inside the orchestration, using a batch read when one exists. Never stop because search alone lacks dates or attachments; stop only if the read tools also fail, and then say which tool failed.

Round 1:
1. `{invoice receipt bill "tax invoice" statement "payment received" "order confirmation" renewal subscription remittance "amount due" "GST invoice"}`
2. `has:attachment filename:pdf`
3. For each label matching `receipt|purchase|finance|bill` (case-insensitive): `label:"<name>"`
4. `{receipt "order confirmation" "payment confirmation" invoice} -has:attachment`
5. `subject:Fwd {invoice receipt bill statement}`

Round 2 onward, once each: synonyms `{"tax receipt" "order summary" "payment confirmation" "subscription renewed" "your statement is ready" "direct debit" "auto-pay" "top-up"}`; Australian categories `{insurance "bank fee" "merchant fee" "software licence" "software license" accountant lawyer "professional services" supplier ATO "government fee" vehicle fuel phone internet rent lease}`.

Sender expansion, every round: `from:<domain>` for each sender domain kept as a bill and not yet searched. Skip personal mail providers: gmail.com, googlemail.com, outlook.com, hotmail.com, live.com, yahoo.com, icloud.com, me.com, bigpond.com, optusnet.com.au. Stop when a round adds no new bill, or after 3 expansion rounds.

For each kept message record `{threadId, messageId, date (YYYY-MM-DD), sender {name, email}, subject, attachmentFilenames, foundVia, account}` (`foundVia` names the pass, e.g. `"keyword"`, `"sender:aws.amazon.com"`; `account` is the Gmail address it was found in; required when more than one account is searched). Never write or edit `run.json` yourself: only `consolidate` makes it. Repeats across passes are fine: the script merges them. Read a full body only for a genuinely borderline item.

### Keep only real bills

Test: does the email show money actually charged or owed for goods or services?

- Keep: tax invoices, invoices and bills with an amount payable; receipts and payment confirmations where money was taken; supplier statements of charges; renewals confirming a completed charge.
- Drop: bookings, reservations and itineraries; appointments and reminders; quotes, estimates and pro-forma invoices; upcoming-charge and card-expiry notices; shipping and delivery updates; payment reminders without the invoice; failed, declined or cancelled payments; marketing; bank and credit-card statements (another workflow).
- An attached tax invoice or receipt PDF always counts (`invoice_1234.pdf` yes; `itinerary.pdf`, `ticket.pdf` no). A hotel booking is out; the hotel's final tax invoice is in.
- Keep a genuine 50/50 item for the user to untick. A booking is not 50/50.

Keep kept/dropped counts and reasons in the orchestration. If the user disputes the filter, refilter without searching again.

## 4. Show the checklist inline

Use a run folder outside the save folder: `<workspace>/output/<YYYY-MM-DD>/reports/email-invoices/` (no workspace: `<folder>/reports/email-invoices/`).

1. Write the kept candidates to `<run folder>/candidates.json`, then run:
   `<python> <plugin>/scripts/intake/email_invoices.py consolidate <run folder>/candidates.json <run folder>/run.json --category business --from <date_from> --to <date_to> --destination <absolute destination> --account <searched address> --workspace <workspace>`
   It merges repeats, gives each message with files its own row (a thread with no files saves its latest message), drops out-of-period dates and personal vendors, and prints `run_id` and counts. Delete `candidates.json` afterwards.
2. If the total is 0, say no invoices were found for the period and stop.
3. Read and follow the built-in Visualize skill's file rules (where its fragments go). Visualize is not offered in Codex on Windows: there, or whenever it is not installed, write the fragment to `<run folder>/invoice-checklist.html`, skip the inline reference, and carry on; never stop, wait, or tell the user to install it. The pasted `chat_list` is then the checklist. Write the checklist fragment there with `<python> <plugin>/scripts/intake/email_invoices.py checklist <run folder>/run.json <visualization folder>/invoice-checklist.html`. Do not edit the fragment.
4. Final message: the ready line from "What to say", then the command's `chat_list` exactly as returned, then the Visualize content reference for that file on its own line. The list is required even for one invoice and even when the inline checklist works. Showing it does not authorise saving or posting anything.
5. If inline display is unavailable, creating the fragment fails, or the user says they cannot see the checklist, the pasted `chat_list` is the checklist: the user replies **save rows 1, 3** or **save all** using its row numbers. If writing the fragment fails, still run the checklist command's list: rerun `checklist` with a fragment path inside the run folder. The list itself grants no permission to save.

### Answer “Where are the invoices?”

Use the active run and inspect its destination and manifest before answering. For saved files, check that the manifest entries marked saved still exist, and give the full folder path and manifest link. If the search has results pending save, state the pending count and offer to show them again or use the text fallback. If files from earlier runs are present, distinguish those from pending results. If the relevant run cannot be recovered, say so and offer a new search. A location question never authorizes saving.

## 5. Save the selection

The selection arrives as `Save invoice review <run_id>, rows …` (or the user types `save rows …` or names vendors; resolve the selection against the active run). Load the run file whose `run_id` matches; row N is `result.bills[N-1]`. If the run file is missing, say the checklist has expired and offer to search again.

1. For each selected row, inside one orchestration:
   - Row with `attachments`: call `gmail_read_attachment` with that row's `messageId` and each attachment (ID or exact filename). Keep only `structuredContent.file_uri.download_url` and the filename.
   - Row with no attachments: read the message once (`gmail_read_email(format="full")`), take the `text/html` part (else `text/plain`) from the nested MIME parts. Never request raw format.
   - Build `[{"row": N, "attachments": [{"filename": "...", "downloadUrl": "..."}]}, {"row": M, "html": "..."}]` and write it to `<run folder>/items.json`. Fetch links just before saving: they expire.
2. Run `<python> <plugin>/scripts/intake/email_invoices.py save <run folder>/run.json <run folder>/items.json`, then delete `items.json` (it holds temporary links). Downloads need internet; if Codex asks to allow network access for this command, approve that one command.
3. Report from its JSON: `savedCount`, `failedCount`, `folderPath`, `manifestPath`, and each `failed` vendor and reason in plain words. Count files, not rows. Never report a failed item as saved.

Attachments are saved as they came. Emails with no file are saved as `.html` pages with scripts and remote images blocked; extraction reads them like any other invoice.

## Personal-vendor exclusions (business runs)

Read from the workspace database: suppliers saved in case memory as personal (`supplier.<name>.purpose` = Personal, user confirmed; see manage-accounting's `references/case-workflow.md`). When the user says a sender is personal ("Superloop is personal"), save it there; there is no separate list. Matching is a case-insensitive substring of the sender name or email; names under 3 characters are ignored. Show exclusions only when asked (they are in the run file's `result.excluded`).

## Notes

- Gmail only. If bills probably live in another inbox, say so.
- Large result counts are normal: never stop to ask whether to continue. Over about 2,000 rows, split the period.

## Save failures and recovery

- The script retries each file once, never overwrites an existing file (it adds `-2`, `-3`) and removes partial files. Successful files stay saved.
- `manifest.csv` gets a `saved` or `failed` row per attempted file; earlier rows are kept.
- Retry only failed rows, with fresh links. Never resubmit rows already saved: check the manifest first.
- If the command times out or errors with no JSON, check the folder and manifest before retrying; report anything unverified as unverified.
- If a retry fails again, report that item and continue with the rest. Never relay raw MIME or file bytes through the model.
