# MCP server

Exposes `search_email_invoices(category, date_from, date_to, candidates, accounts?, destination?)` and the inline checklist UI resource (`ui://email-invoices/checklist.html`, from `checklist-app.html`). It consolidates host-supplied Gmail metadata. Also exposes `save_invoices(items, category, date_range, root_folder)`, which streams attachments from host-supplied temporary links to disk (or renders inline receipts to PDF with Puppeteer, JavaScript disabled) and appends `manifest.csv`.

Build: `npm ci && npm run typecheck && npm run build`.
Run stdio: `./launch.sh --stdio` after building.

Optional HTTP development mode: `npm run serve`. `HOST` defaults to `127.0.0.1`, `PORT` to `3001`. Set `MCP_AUTH_TOKEN` in the process environment, or a generated token is stored at `~/.bill-search-app/mcp-token.txt`. The token is printed at startup; do not share those logs. Use an Authorization Bearer header. The example `.env` file is documentation; environment variables must be supplied by your shell or host.

`BILLS_ROOT_DEFAULT` sets the save folder suggested in the UI, not a local save operation. Personal-vendor settings live in `$CODEX_HOME/accounting-personal-vendors.json` (default `~/.codex`).
