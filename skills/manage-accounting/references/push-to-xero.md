# Push the books into the user's Xero

Use when the user asks to move, send, sync or push their books to Xero. Nothing goes to
Xero without the user's OK for the batch, because it is their live ledger.

1. Xero tools: the Xero MCP tools (`list-accounts`, `list-contacts`, `create-contact`,
   `create-bank-transaction`) must be available. If not, use the `setup-xero-mcp` skill
   first. Confirm the Xero organisation name with `list-organisation-details`.
2. Plan: `../../scripts/ledger/accounting_store.py --db <db> xero-push-plan --start <start> --end <end>`.
   - `unlinked_bank_accounts`: for each, call `list-accounts`, show the user the Xero bank
     accounts (type BANK) and ask which one it is, or whether it stays out (a personal card
     usually stays out). Link with `xero-link-bank --request '{"account": "<ours>",
     "xero_account_id": "<AccountID>", "xero_name": "<name>"}'`, then plan again.
   - `accounts_used`: every code must exist in Xero (`list-accounts`). The chart here
     follows Xero's Australian default, so most do. List any missing ones and ask the user
     to add them in Xero (Accounting > Chart of accounts) or to recode here first.
   - `held`: say why each is held (GST not decided, GST Xero would calculate differently,
     lines that don't add up to the bank amount, or only bank and GST accounts, such as a
     GST payment to the ATO, which the user enters in Xero by hand). They are not sent.
   - `unconfirmed`: a send that started but was never recorded. Before anything else, look
     each one up in Xero (`list-bank-transactions` for its bank account; match the
     `reference`, which starts `AIA-<transaction_id>`). Found: record it with
     `xero-mark-pushed` using that BankTransactionID, the item's `claim` and its
     `sent_journal_id` as `journal_id` (if the line was recoded since, the next plan lists it
     as an update). Not found: send it like a `ready` item, passing its `claim` in
     `retry_claims` at step 4.1. A claim younger than 15 minutes is refused, because that send
     may still be in flight: skip it and plan again later.
   - `update`: lines already in Xero whose coding changed here since. They go to the same
     Xero record with `update-bank-transaction` (`bankTransactionId` as planned), never a new one.
   - `in_xero_not_coded`: in Xero but no longer coded here. Tell the user; they decide
     whether to void it in Xero. Nothing is sent for them.
3. Ask once: "Send N new and update M transactions (total $X out, $Y in) to <organisation>?"
   Mention that if the Xero bank account has a bank feed, the user should reconcile them in
   Xero with the **Match** tab, never **Create**, or they would be counted twice.
4. Send, one item at a time:
   1. `xero-mark-sending --request '{"transaction_ids": [<transaction_id>]}'` (for an item
      that carries a `claim`, add `"retry_claims": {"<transaction_id>": "<claim>"}`). It returns
      `claims` and `journals`. If a returned journal is not the item's `journal_id`, the line was
      recoded: plan again before sending. If it refuses because the line is already being
      sent, another run has it: skip that item and plan again later. Never send without a claim.
   2. `ready`: find the contact by payee (`list-contacts` with `searchTerm`; create it with
      `create-contact` when none matches), then `create-bank-transaction` with `type`,
      `bankAccountId`, `contactId`, `date`, `reference` and `lineItems` exactly as planned
      (amounts exclude GST; Xero adds it from `taxType`). `update`:
      `update-bank-transaction` with `bankTransactionId` and all planned `lineItems`.
   3. Straight away: `xero-mark-pushed --request '{"pushed": [{"transaction_id": <id>,
      "journal_id": <journal_id>, "xero_id": "<BankTransactionID>", "claim": "<claim>"}]}'`.
   Stop on the first error and report it plainly. A repeat plan skips what is recorded.
5. Report: how many were sent and updated, the Xero links the tool returned, and what was held.
