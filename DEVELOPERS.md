# Nabu: developer notes


Install from a local checkout (maintainers):

```sh
python3 scripts/install/install.py --workspace "/path/to/Accounting" --profile profile.json --dependencies
```

Finds Codex on `PATH` or inside the Codex app. `--dependencies` installs the Python packages (`pdfplumber`, `openpyxl`) into a private folder in the Codex home. Use `--local-server yes|no` to answer the page-buttons question. Profile fields: business_id, legal_name, entity_type (company/sole_trader/trust/partnership), gst_registered (true/false/null), gst_basis (cash/accrual/unknown). Open a new chat after installing.

`scripts/install/install.sh` is the one-line installer above: it adds this repository as a Codex plugin marketplace, installs the `nabu` plugin and removes the per-skill plugins from before 0.9.

## BAS view in the chat

The plugin includes the `bas` MCP server (`scripts/bas/bas_mcp.py`, standard library only). Its `show_bas` tool renders `bas_view.html` inline in the Codex chat as an MCP App. `save_transaction_edits` saves category changes from its table: same-kind account swaps reverse and repost the journal; anything that can affect GST is sent to Codex in the chat. The live `Dashboard.html` and `BAS workbook.xlsx` are rewritten after every change in `<workspace>/output/BAS live/<start> to <end>/`.

## Layout

The repository root is the Codex plugin, so `codex plugin marketplace add 8intcloud8/ai-accounting` (or **Plugins → Add marketplace** in Codex Desktop) installs it straight from GitHub and keeps it updated.

```text
ai-accounting/
  .codex-plugin/plugin.json   manifest
  .mcp.json                   bas server (Python)
  scripts/                    shared code, one copy, grouped in folders (below); skills call ../../scripts/<folder>/...
  references/                 guidance shared by several skills
  ato-library/                ATO guides and their extracted text
  assets/                     review page templates
  skills/<name>/SKILL.md      one folder per skill
```

| Skill | Role |
|---|---|
| how-to-do-bas-or-tax-return | Beginner walkthrough of the BAS and tax return process |
| setup-accounting | Workspace and business setup |
| ato-docs | Research official ATO guidance with citations and year/entity checks |
| setup-xero-mcp | Optional Xero OAuth setup and automatically refreshed MCP connection |
| manage-accounting | Resume a BAS or tax period, check missing evidence and show the BAS view |
| search-email-invoices | Find Gmail documents |
| review-invoices | Review duplicates and non-invoices; quarantine approved files |
| upload-invoices-drive | Store invoices in Google Drive invoices/YYYY-MM folders |
| extract-bankstatements | Extract/import bank transactions |
| extract-invoices | Extract/import invoice evidence |
| match-payments | Propose and confirm payment links |
| allocate-running-costs | Apply business-use allocations |
| classify-transactions | Post balanced ledger entries with GST evidence (Xero-style Australian chart of accounts) |
| reconcile-accounts | Reconcile statement opening/closing balances |
| prepare-bas | Draft G1/1A/1B GST workpaper |
| prepare-tax-report | Trial balance and annual accounting workpaper |

All skills reuse the same local workspace. Gmail search/save are optional. No Xero account is required.

## Workspace

```text
Accounting/
  db/accounting.db
  documents/<hash-prefix>/<hash>.<extension>
  output/YYYY-MM-DD/reports/
  output/BAS live/<start> to <end>/
  backups/
```

One business per workspace. Money uses integer cents. Imports retain source hashes; managed copies survive original-file moves. Move the complete workspace together and update the workspace selector when relocating it. CSV/JSON reports are for review; SQLite is internal assistant state.

Use `AI_ACCOUNTING_DB` to explicitly select a workspace database, or the installer-managed `accounting-workspace.json` in Codex home. Existing legacy installations keep their previous default unless explicitly configured.

## Corrections and backup

The workflow supports audited withdrawal/reimport of invoice extraction, reversing payment matches and allocations, and offsetting journal reversals. Reverse dependent records first. Source documents and correction history remain available. Report snapshots are historical; regenerate after changes. Workflow review checkpoints are invalidated when accounting data changes.

`backup-workspace` creates a consistent database/evidence ZIP; `restore-workspace` requires a new destination. Backup files contain private financial data. Keep them locally in a suitable location.

## Supported scope

This is a beta accounting workpaper product. It does not lodge BAS or income-tax returns. BAS output covers reviewed GST and PAYG withholding labels; special GST schemes require additional work. Tax output is a bookkeeping workpaper, not tax payable or a complete statutory return. Accrual recognition requires reviewed entries and explicit attribution evidence. Opening balances and year-end adjustments must be entered before relying on full accounts. Cash partial payments use confirmed payment links and bounded per-invoice GST allocations. Multiple invoices in one journal require explicit invoice_tax_allocations. Mixed-use allocations must match the GST basis and attribution period.

## Development and release

`scripts/` is the only copy of the code; edit it directly. `scripts/install/build_release.py` checks the plugin, writes the local marketplace and, with `--output`, a release ZIP.

Folders under `scripts/` are Python packages and import each other as `scripts.<folder>.<module>`, so run the code from the repository root. Files that run from the command line add the plugin root to `sys.path` first.

| Folder | What is in it |
|---|---|
| `ledger/` | Books and stores: `accounting_store.py` (command-line entry), chart, products, proposals, journals, locks, recodes, bank rules, memory |
| `intake/` | Source documents in: bank statements (`extract.py` and `inspect_statement.py` for CSV/Excel; PDFs are read by the agent; `validate.py` checks all) and Gmail invoices (`email_invoices.py`) |
| `bas/` | BAS and PAYG: applicability, labels, dashboard and its MCP view (`bas_mcp.py`, `bas_view.html`) |
| `reports/` | Workbooks and returns: Xero-style reports, the master workbook, GST reconciliation, tax labels |
| `xero/` | Xero connection and push: `xero_auth.py` (launcher and OAuth), `xero_push.py`, `xero_tax.py`, the token helpers and Node server |
| `web/` | Local review pages: invoice checklist, review tables and folders, local server switch |
| `agent/` | Unattended runs: `accounting_runner.py`, `simulate_user.py`, `next_step.py`, workspace instructions |
| `install/` | Installers, environment checks, Windows launcher, package check and release build |
| `ato/` | Bundled ATO library search and the PageIndex outline builder |

```sh
python3 -m unittest discover -s tests -v
node --test tests/test_xero_token_manager.mjs
python3 scripts/install/build_release.py --output /tmp/nabu-release
```

CI runs the Python tests on macOS and Linux and launches the BAS server from a packaged copy of the plugin. Run fresh-install validation before public distribution.

MIT licensed. Never commit private statements, invoices, credentials or database files.

## Review tables in Codex

Accounting skills show review CSVs as a local table beside the chat: search, sort, filter issues, read formatted amounts, open managed source documents and save check/correction requests. CSV exports remain available. The view runs only on this computer and needs no cloud service or additional Python package.

```sh
python3 scripts/ledger/accounting_store.py --db /path/to/accounting/db/accounting.db review-table --csv /path/to/accounting/output/YYYY-MM-DD/reports/invoice-review.csv --title "Invoice review"
```

Open the returned review_url in Codex's browser panel. Keep the command running while reviewing; stop it with Ctrl-C afterwards. Requests are saved as dated JSON workpapers with original row values and the CSV hash. Ask Codex to review and apply them through audited accounting commands. The table itself never edits SQLite or silently approves tax treatment. Source links serve only existing managed files under that workspace's documents folder.

## Official guidance lookup

Every skill has topic-specific official-source references. Before tax or regulatory decisions, Codex searches and reads applicable ATO guidance (or ASIC/Fair Work for the relevant obligations), cites exact URLs and access dates, and retains source notes with the draft workpaper. Failed access is disclosed and dependent treatment remains pending. Routine extraction and matching can continue.

Browsing/search is supplied by the host, not installed by this package. These instructions do not add a tax/payroll engine or a scheduled crawler. Installed copies are not updated by editing source files; reinstall or update the plugin.
