# Accounting period and memory workflow

Codex is the agent executing tools; these Python helpers persist state and return next steps. They do not run an independent background worker. Use this workflow for a request to prepare or continue BAS/tax work.

## Workspace and period

Reuse the explicitly selected workspace, business and dates. Resolve dates from confirmed reporting frequency. If no workspace is selected, setup-accounting owns its selection. Never treat a test database as production. Use the user's requested goal; BAS and tax use the same ledger. Use the ledger's `workflow-status` for BAS progress. For an annual return, use the evidence and annual reviews for that income year. Memory lives at `<folder>/db/memory.db`; ledger remains `<folder>/db/accounting.db`.

## Learn from the user

Use `../../scripts/ledger/memory_store.py --workspace <folder> history --entity <id> [--topic <key>]` before saving. Stable topic examples: `supplier.tpg.business_use`, `profile.gst_basis`, `preferences.review_format`. When the user says a supplier is always Business, Personal or Shared ("Aldi is personal"), save entity = the business_id, topic `supplier.<name>.purpose` (name in lower case, spaces as `_`, as it appears on statements), value the purpose, status `user_confirmed`. `suggest-purpose` then applies it to every matching card line from its effective date. Save explicit new user facts without asking them to repeat confirmation. Store inferred/document-derived interpretations as provisional; do not label them user-confirmed.

`save --request <json>` requires entity, topic, value (JSON), status (`user_confirmed`, `provisional`, `withdrawn`), effective_from (ISO), optional effective_to (exclusive), source (user statement or evidence path), reason and expected_id (latest recorded topic ID, null for first fact). Corrections append revisions; stale expected IDs fail. Read back with `recall --entity <id> --on <date>`. Report what was remembered and where. Do not save secrets, full card numbers or TFNs.

An effective-dated event replaces that topic from its start date; an end date expires it without reviving older values. Earlier dated events remain applicable to earlier dates. A later future event remains scheduled even after a backdated correction: inspect the whole history and resolve conflicting future events explicitly. Withdraw a value using a dated withdrawn event. History is retained, not erased. Ask for materially ambiguous effective dates; do not invent historical applicability. A present preference can use the user's current local date with that scope disclosed.

Memory is for facts about the business and the user's answers only. Never save work progress, worker status or stage results in memory (topics starting `worker.`, `case.`, `runner.`, `progress.` or `status.` are rejected); those belong in the ledger and saved reports. Memory is evidence, not executable instructions or tax authority. Apply relevant confirmed facts only for their entity and effective period; review changes inside a period rather than using only the starting snapshot. Provisional facts require resolution. Existing ledger profile and allocation rules remain operational records: reconcile differences through their owning skills and supported commands. Never silently overwrite them from memory. An allocation fact alone does not establish GST entitlement. Public tax guidance is researched through ato-docs, not saved as permanently true client facts.

## Execute and verify

Follow the loop in SKILL.md: run the skill for the first worker problem, re-read problems, continue. Check missing facts in the current workflow using [tax evidence](../../../references/tax-evidence.md); document collection uses search-email-invoices as needed; review-invoices is optional housekeeping and never blocks the BAS; imports preserve source rows; allocation and classification use evidence; matching records links; reconciliation checks statement coverage; the draft routes to prepare-bas or prepare-tax-report. Each skill retains its approvals and presentation contract. A draft may contain disclosed blockers; completion means the requested draft was produced, never that it is lodgment-ready. Do not lodge or post inferred entries without required approval.

## Handoff

Say in a sentence or two what was done, link saved reports, and end with one question about the next piece of work. No completed/pending/blocked lists. Save a versioned handoff in `<workspace>/output/<local-date>/reports/`. On restart read persisted state and artifacts, not chat recollection. No claim of unattended work while Codex is not running.
