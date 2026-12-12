---
name: setup-xero-mcp
description: "Connect AI Accounting to Xero on this computer and sign in, or check and fix that connection. Use when the user asks to set up, connect or fix Xero."
metadata:
  version: "0.10.0"
---

## Tell the user which skill is running

After loading these instructions and before doing this work, say in chat: “I’m using AI Accounting’s Set Up Xero skill.” Use this as the opening update for a direct request. Within a longer workflow, include it in the progress update for this step. Say it once per request when this skill is actually used. If a worker runs it, the coordinator gives the update.

## Use AI Accounting’s local connection

Start with the local launcher's `status` command described below. Do not discover, load or call the hosted ChatGPT Xero integration, including tools under `mcp__codex_apps__xero`. Its **Reconnect** card applies to a separate sign-in. A missing or failed local tool is a local setup issue. Report the local result and the exact next step before ending the turn.

## Shared case memory

When working in a selected accounting workspace, use `../manage-accounting/references/case-workflow.md` memory workflow to recall applicable entity/period facts before asking questions. Persist explicit new facts and corrections through its memory helper, read them back, and return evidence to the coordinator. Resolve conflicts with operational profile/allocation records through their owning skill; memory does not authorize posting or establish tax entitlement. If the coordinator is unavailable, disclose memory persistence as unavailable rather than claiming information was saved.

## Shared ATO research

Inspect available case facts first. Before interpreting Australian tax or GST rules, use the installed `ato-docs` skill: discover and read its `SKILL.md`, then follow its official-source search, page retrieval, entity/year checks and citation workflow. Carry the conclusion, source URLs/sections, access date and unresolved facts into this skill's work. Routine searching, saving, extraction, matching and technical setup require no tax lookup unless tax treatment is being assessed.

If `ato-docs` is unavailable, follow [the bundled ATO workflow](../../references/ato-first.md). Use PageIndex and the bundled ATO documents first, then current official ATO guidance if needed. If the applicable rule or treatment is still uncertain or unverifiable, stop the affected tax step and alert the user immediately. State what could not be verified and what is needed to resume. Do not guess, save or post an unsupported treatment, or advance a dependent step.




Use the bundled scripts on the user's desktop computer. Resolve `../../scripts/` relative to this skill directory. Do not collect client secrets, passwords, authorization codes or tokens in chat, launchers, command arguments or reports.

## Setup in Codex Desktop

Run the bundled commands yourself. Resolve the plugin path from this skill. On macOS and Linux, use `/bin/sh <plugin>/xero-mcp.sh <action>` for every action below. On Windows, run `powershell -NoProfile -ExecutionPolicy Bypass -File "<plugin>/scripts/install/find_python.ps1"` once and use the path it prints: `& "<python path>" "<plugin>/scripts/xero/xero_auth.py" <action>`. Never use `py` or `python` directly. Request any required host approval for the specific local operation. The user handles Xero login, app registration and browser consent. Keep passwords, secrets, callback URLs and tokens out of chat.

1. Run the launcher with `status`. If it names an organisation, go straight to verification. For a check-only request report any missing or invalid connection. If the user asked to set up or repair and `app_configured` is true, reuse the saved Client ID, even if no organisation was selected on the last try. A saved legacy Web App uses `--web-app`.
2. If there is no saved Client ID, give the user this one-time setup in [Xero My Apps](https://developer.xero.com/app/manage). After they sign in, choose **New app**, enter **AI Accounting** for the name, select **Mobile or desktop app**, use `http://localhost` for the app URL and `http://localhost:8000/callback` for the redirect URI. Have them accept Xero’s terms, click **Create app**, and send only the **Client ID**. Wait for it. If they already have a Xero desktop app, reuse its Client ID and check that its redirect URI matches.
3. Tell the user before launching: “I’ll open Xero consent. Select your organisation and click **Allow access**.” Run the launcher with `setup --client-id <Client ID>` with the ID passed as one literal argument, or omit it for the saved app. Start a persistent command session and yield after a few seconds. As soon as it prints `Open Xero consent:`, share that exact local URL as a clickable **Open Xero consent** link, even if the browser appears to have opened. Keep the same command running and poll it for the final result. The link works on the same computer for up to five minutes. Do not ask for the URL the browser redirects to after consent or start a second listener while this one waits.
4. If the result confirms an organisation, run the launcher with `verify` immediately. If Xero returned no organisation, explain where to select it and wait for the user to retry. Keep the saved app. If the selector is unavailable, ask the user to confirm access to that organisation in Xero rather than cycling through sign-in.

Default access: reads (invoices, payments, settings, manual journals, reports) plus write for bank transactions and contacts, which sending the books to Xero needs, and `offline_access` for renewal. These are Xero's granular scopes, which apps created from 2 March 2026 must use. Scopes do not authorize transactions: anything written to Xero still needs the user's confirmation in chat. If Xero says a scope is invalid, ask the user to check the app's scopes in Xero My Apps.

## Local storage

`~/.ai-accounting/xero/state.json` (Windows: `%USERPROFILE%\.ai-accounting\xero`) stores the Client ID, refresh token and, for legacy Web Apps, the client secret. Unix directory/file permissions are 0700/0600. This is local plaintext protected by filesystem permissions, not encryption or an OS keychain. On Windows use a private user profile with restricted ACLs; POSIX permission bits do not enforce Windows ACLs. Do not copy storage into the checkout, cloud folders or chat.

This folder belongs to AI Accounting alone. `~/.xero_mcp` is used by other Xero tools (such as Claude's Xero plugin) that rotate their own refresh token there. Its Client ID (and Web App secret) are reused so the user needn't create a new app, but never its tokens: the first setup here always asks for a fresh **Allow access**. Never change or delete `~/.xero_mcp`. Fresh PKCE authorization replaces only the new state file. Authentication/refresh holds an OS lock to prevent simultaneous token rotation.

## Register and verify MCP

Run the launcher with `verify`. It starts the same bundled local MCP server, calls its read-only organisation tool, and reports only the organisation name. It works in the setup chat, even if Codex has yet to reload its list of Xero tools. If it fails, show the specific local message and what fixes it. Say setup succeeded only after the lookup succeeds. After success, ask the user to reopen Codex once to load the full tool list for other chats. The plugin registers the server, so no manual Codex configuration is needed.

The launcher installs the pinned official `@xeroapi/xero-mcp-server@0.0.18` runtime under `~/.ai-accounting/xero/runtime` on first use. It attaches a local token manager to that server's authentication interface without modifying upstream package files. Node.js/npm and network access are required for this first installation. Other upstream versions must be reviewed before changing the pin.

Access tokens refresh automatically two minutes before their reported expiry (normally at 28 minutes). The manager updates the running SDK token set, and authentication requests check freshness too, including after laptop sleep. Concurrent requests share one refresh; Python serializes rotation across processes and saves the replacement refresh token atomically. No routine reconnect or repeated login is needed while refresh authorization remains valid.

Transient refresh failures retry after ten seconds; a still-valid token remains available. Expired tokens are blocked until refresh succeeds. Persistent authorization failures require reauthorization. The adapter never retries a financial API operation or restarts the server to refresh tokens.

## Failures

- Another authorization or refresh is running: if a Xero consent page is already open, use that page to finish or cancel it. Otherwise wait briefly and rerun the local status check. Keep one setup process at a time.
- Port 8000 occupied: stop setup, identify the process; do not kill it automatically.
- Consent declined, wrong state/path, timeout: no token exchange. Retain the first-time Client ID and any existing sign-in.
- Token request failure: existing file remains intact. Do not print raw token responses. Retry a failed refresh promptly; Xero allows a 30-minute recovery grace period for the previous token. If recovery fails, reauthorize.
- Unused refresh tokens expire after 60 days. OAuth success alone does not prove MCP registration, scopes for every tool, or correct organisation selection.

Official references: [PKCE](https://developer.xero.com/documentation/guides/oauth2/pkce-flow/), [token handling](https://developer.xero.com/documentation/guides/oauth2/token-types/), [scopes](https://developer.xero.com/documentation/guides/oauth2/scopes/), [official MCP server](https://github.com/XeroAPI/xero-mcp-server).
