# AI Accounting plugin

One Codex plugin with every AI Accounting skill. Bookkeeping, BAS and tax return
workpapers for Australian small businesses and sole traders. Files stay on the
computer; nothing is lodged.

## Skills

| Skill | What it does |
|---|---|
| how-to-do-bas-or-tax-return | Explains the BAS and tax return process for beginners |
| setup-accounting | Computer check, accounting folder, business name and type |
| manage-accounting | Checks missing evidence, guides the BAS or return workflow and shows the BAS view |
| extract-bankstatements | Reads bank statements (CSV, Excel, PDF) |
| search-email-invoices | Finds Gmail bills and receipts and saves the ones picked |
| extract-invoices | Reads saved bills, invoices and receipts |
| review-invoices | Groups duplicates, keeps the best copy |
| upload-invoices-drive | Files invoices in Google Drive by month |
| match-payments | Matches invoices to bank payments |
| allocate-running-costs | Business share of power, internet and phone |
| classify-transactions | Codes transactions and posts entries with GST evidence |
| reconcile-accounts | Checks statement opening and closing balances |
| prepare-bas | Draft BAS GST workpaper |
| prepare-tax-report | Trial balance and annual tax workpaper |
| ato-docs | Official ATO guidance with page citations |
| setup-xero-mcp | Optional Xero connection |

## Layout

| Folder | Holds |
|---|---|
| `scripts/` | The shared code (one copy). Skills call it as `../../scripts/...`. |
| `references/` | Guidance used by several skills |
| `ato-library/` | ATO guides and their extracted text |
| `assets/` | Review page templates |
| `agents/` | Helper agents for reading bank statements |
| `bas-mcp.sh` | Starts the BAS view server (Python) |

Python 3.11+ is needed. Node.js is needed only for Xero. Gmail uses Codex's built-in Gmail plugin.
