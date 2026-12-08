---
name: setup-xero-mcp
description: Configure or repair a local Xero OAuth connection and MCP launcher. Use for Xero authentication errors or initial Xero MCP setup.
metadata:
  version: "0.10.0"
---

## Shared case memory

When working in a selected accounting workspace, use `../manage-accounting/references/case-workflow.md` memory workflow to recall applicable entity/period facts before asking questions. Persist explicit new facts and corrections through its memory helper, read them back, and return evidence to the coordinator. Resolve conflicts with operational profile/allocation records through their owning skill; memory does not authorize posting or establish tax entitlement. If the coordinator is unavailable, disclose memory persistence as unavailable rather than claiming information was saved.

## Shared ATO research

Inspect available case facts first. Before interpreting Australian tax or GST rules, use the installed `ato-docs` skill: discover and read its `SKILL.md`, then follow its official-source search, page retrieval, entity/year checks and citation workflow. Carry the conclusion, source URLs/sections, access date and unresolved facts into this skill's work. Routine searching, saving, extraction, matching and technical setup require no tax lookup unless tax treatment is being assessed.

If `ato-docs` is unavailable, follow [the bundled ATO workflow](../../references/ato-first.md). Use PageIndex and the bundled ATO documents first, then current official ATO guidance if needed. If the applicable rule or treatment is still uncertain or unverifiable, stop the affected tax step and alert the user immediately. State what could not be verified and what is needed to resume. Do not guess, save or post an unsupported treatment, or advance a dependent step.




Use the bundled scripts on the user's desktop computer. Resolve `../../scripts/` relative to this skill directory. Do not collect client secrets, passwords, authorization codes or tokens in chat, launchers, command arguments or reports.

## Setup

Do every step yourself in the chat; the user only creates the Xero app, pastes its Client ID, and clicks Allow. Run these commands outside the sandbox (they open the browser, listen on port 8000 and write `~/.xero_mcp`); request that permission once. Use `py -3` for `python3` on Windows.

1. Check first: `python3 <plugin>/scripts/xero_auth.py status`. If `signed_in` is true and `organisations` is not empty, name them and stop: Xero is ready. If Node.js 22.12+ is missing, tell the user to install the LTS from nodejs.org and continue; the Xero tools need it, setup does not.
2. If there is no saved sign-in, the user needs a free Xero app (one time). Send exactly these steps:
   1. Open https://developer.xero.com/app/manage and sign in with your Xero login.
   2. Click **New app**. Name: anything (e.g. "My accounting"). Integration type: **Mobile or desktop app**. Company or application URL: `http://localhost`. Redirect URI: `http://localhost:8000/callback`. Tick the terms, click **Create app**.
   3. Copy the **Client ID** and paste it here. (It is not a password; there is no secret for this kind of app.)
3. Run `python3 <plugin>/scripts/xero_auth.py setup --client-id <Client ID>`. Tell the user: "A Xero page is opening. Pick your organisation, then click **Allow access**." It waits up to 5 minutes. To reconnect with the saved app, omit `--client-id`. A saved legacy Web App needs `--web-app` (its saved secret is reused).
4. If it says no organisation is connected, run step 3 again and tell the user to pick the organisation on the Xero page.
5. Run `status` again and name the connected organisations. Then tell the user to quit Codex completely and open it again so the Xero tools load.

Never ask for a password, client secret or token in chat. Default scopes are read-only accounting plus `offline_access`; explain that. If the user needs writes, pass only the needed scopes from current Xero documentation with `--scopes "... offline_access"`; scopes alone do not authorize posting.

## Local storage

`~/.xero_mcp/state.json` stores the Client ID, refresh token and, for legacy Web Apps, the client secret. Unix directory/file permissions are 0700/0600. This is local plaintext protected by filesystem permissions, not encryption or an OS keychain. On Windows use a private user profile with restricted ACLs; POSIX permission bits do not enforce Windows ACLs. Do not copy storage into the checkout, cloud folders or chat.

Existing `~/.xero_mcp/config` and `refresh_token` files are read as data for migration on first refresh. They are retained; never delete existing credentials automatically. Fresh PKCE authorization replaces only the new state file. Authentication/refresh holds an OS lock to prevent simultaneous token rotation.

## Register and verify MCP

The plugin starts the Xero server itself (`xero` in `.mcp.json`; on Windows the installer registers it). Never add it to the Codex config by hand. Until Xero is set up it offers only `xero_status`, which says what is missing: no sign-in, no Node.js, or no organisation connected. After setup, tell the user to quit Codex completely and open it again, then do a read-only organisation lookup and name the organisation. If the lookup says "You don't have permission" or `xero_status` says no organisation is connected, run setup again and tell the user to pick their organisation on the Xero page before clicking Allow access.

The launcher installs the pinned official `@xeroapi/xero-mcp-server@0.0.18` runtime under `~/.xero_mcp/runtime` on first use. It attaches a local token manager to that server's authentication interface without modifying upstream package files. Node.js/npm and network access are required for this first installation. Other upstream versions must be reviewed before changing the pin.

Access tokens refresh automatically two minutes before their reported expiry (normally at 28 minutes). The manager updates the running SDK token set, and authentication requests check freshness too, including after laptop sleep. Concurrent requests share one refresh; Python serializes rotation across processes and saves the replacement refresh token atomically. No routine reconnect or repeated login is needed while refresh authorization remains valid.

Transient refresh failures retry after ten seconds; a still-valid token remains available. Expired tokens are blocked until refresh succeeds. Persistent authorization failures require reauthorization. The adapter never retries a financial API operation or restarts the server to refresh tokens.

## Failures

- Port 8000 occupied: stop setup, identify the process; do not kill it automatically.
- Consent declined, wrong state/path, timeout: no token exchange or overwrite.
- Token request failure: existing file remains intact. Do not print raw token responses. Retry a failed refresh promptly; Xero allows a 30-minute recovery grace period for the previous token. If recovery fails, reauthorize.
- Unused refresh tokens expire after 60 days. OAuth success alone does not prove MCP registration, scopes for every tool, or correct organisation selection.

Official references: [PKCE](https://developer.xero.com/documentation/guides/oauth2/pkce-flow/), [token handling](https://developer.xero.com/documentation/guides/oauth2/token-types/), [scopes](https://developer.xero.com/documentation/guides/oauth2/scopes/), [official MCP server](https://github.com/XeroAPI/xero-mcp-server).
