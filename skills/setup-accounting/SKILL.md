---
name: setup-accounting
description: Set up the computer and the accounting folder once (Python check, folder, business name and type).
---

## Shared case memory

When working in a selected accounting workspace, use `../manage-accounting/references/case-workflow.md` memory workflow to recall applicable entity/period facts before asking questions. Persist explicit new facts and corrections through its memory helper, read them back, and return evidence to the coordinator. Resolve conflicts with operational profile/allocation records through their owning skill; memory does not authorize posting or establish tax entitlement. If the coordinator is unavailable, disclose memory persistence as unavailable rather than claiming information was saved.

## Shared ATO research

Inspect available case facts first. Before interpreting Australian tax or GST rules, use the installed `ato-docs` skill: discover and read its `SKILL.md`, then follow its official-source search, page retrieval, entity/year checks and citation workflow. Carry the conclusion, source URLs/sections, access date and unresolved facts into this skill's work. Routine searching, saving, extraction, matching and technical setup require no tax lookup unless tax treatment is being assessed.

If `ato-docs` is unavailable, follow [the bundled ATO workflow](../../references/ato-first.md). Use PageIndex and the bundled ATO documents first, then current official ATO guidance if needed. If the applicable rule or treatment is still uncertain or unverifiable, stop the affected tax step and alert the user immediately. State what could not be verified and what is needed to resume. Do not guess, save or post an unsupported treatment, or advance a dependent step.



# Set up Accounting

In the commands below, `<python>` means the working interpreter for this session. On Mac and Linux, use `python3`. On Windows, run the bundled finder as `powershell -NoProfile -ExecutionPolicy Bypass -File "<absolute path to ../../scripts/find_python.ps1>"` (Windows blocks running `.ps1` files directly by default) and substitute the absolute path it prints. It also finds Python from the newer Python install manager (`%LOCALAPPDATA%\Python\pythoncore-3.*`), whose `py`/`python` commands Codex often cannot run. Use PowerShell's call operator with quoted paths, for example `& "<python path>" "<script path>" status`. If the discovery script cannot run, probe `py -3` and `python` separately, then check the installer's `accounting-mcp/python-path.txt` under `CODEX_HOME` (default `~/.codex`) and the Python install folders before stopping.

## Check the computer first

Before any question, run `<python> ../../scripts/check_environment.py status` (paths are relative to this skill). It prints JSON; `messages` are already in plain words for the user.

- On Windows, if the finder fails, returns no path, or the discovered executable fails to launch, request approval to rerun the Python discovery and version check outside the sandbox. This is a read-only check. A per-user Python in `AppData` may be inaccessible from the current sandbox. If the approved check finds Python 3.11 or newer, use that interpreter to continue setup and request only the access each command needs.
- `python_ok` false: report the Python version found and that 3.11 or newer is required. If Python launches but the setup helper fails, report the helper's actual error. If the Windows retry fails, is unavailable, or is declined, report which command failed and its error, or that the check could not run. A failed or blocked check does not establish that Python is missing. Recommend an install or upgrade only when the available evidence supports it.
- `missing_packages` not empty, `windows_servers_ok` false or `old_plugins` not empty: give its message and ask "OK to fix?" On a yes, run `<python> ../../scripts/check_environment.py install`. It needs the internet, writes to a private folder in the Codex home and removes the old plugins with the Codex command, so request approval for that one command. If it fails, pass on its message. When it returns `restart_codex` true, tell the user to quit and reopen Codex, then continue.
- `xero_ready` false: give the Node message once, only if the user wants Xero. Gmail invoices do not need Node; continue with everything else.
- `ready` true: say nothing about the check and continue.

Never install anything into the system Python, and never ask the user to open a terminal.



Ask for the accounting folder, legal business name and entity type; make the stable business ID from the name. Reuse known details. Do not ask about GST, BAS or any other tax question: save `gst_registered` null and `gst_basis` unknown for a new profile. One business per workspace. Support AUD initially.

Ask once for the root folder (the workspace); never ask for separate input or output folders. Setup creates inside it `bankstatements/` (user drops statements here), `invoices/` (bills, invoices, receipts), `output/` (all reports and exports, under `output/YYYY-MM-DD/reports/`), plus internal `db/`, `documents/` (verified copies) and `backups/`. Tell the user the three folder paths. Use `<python> ../../scripts/accounting_store.py --db <folder>/db/accounting.db setup-accounting --request <profile.json>`; paths are relative to this skill. Profile example:
```json
{"business_id":"example-business","legal_name":"Example Business","entity_type":"sole_trader","gst_registered":null,"gst_basis":"unknown"}
```
Never assign a guessed GST basis. Existing populated workspaces must retain their existing business ID. A second business needs another workspace. Pass `--db <workspace>/db/accounting.db` on every subsequent command in this chat; there is no machine-wide default, and setup registers the folder so later chats can offer it. Show the folder and next input needed; users do not administer SQLite.

Plugins are normally added from the Codex plugin list, which needs no installer. The maintainer script `scripts/install.py` in the source repository is only for installing from a local checkout. Never claim setup is complete until the check below reports ready and plugin paths resolve.

## Local server (page buttons)

The review pages have buttons (Save selection, Choose folder, move to quarantine) that Codex blocks by default. Run `<python> ../../scripts/enable_local_server.py status`. If `on` is false and `asked` is false, ask once, in these words:

> Turn on the buttons in the review pages? Without them you copy a line from the page and paste it into the chat. Turning them on lets commands Codex runs use the internet. You can turn it off later.

- Yes: run `<python> ../../scripts/enable_local_server.py on`. It edits the Codex config outside the workspace, so request approval for that one command. Then say: "Done. Quit and reopen Codex to finish." If it prints hand-edit instructions, pass them on as written.
- No: run `<python> ../../scripts/enable_local_server.py decline` and do not ask again. Everything still works by copy and paste.

Never turn it on without a yes. To turn it off later: `<python> ../../scripts/enable_local_server.py off`.

## After setup

Setup asks no tax questions. After saving the folder and profile, resume the requested BAS or return workflow in manage-accounting if the user requested tax work. Pass the requested task, entity and period.

## Passing input to commands

Commands that take `--request`, `--records`, `--rule`, `--confirmed` or `--approved` read JSON from stdin when given `-`. Pipe the JSON in (`... --request - <<'JSON'` … `JSON`) instead of writing request files: every file you write is shown to the user as an edited file. Send several documents in one call where a command accepts a list, for example `record-supporting` with `{"documents": [...]}`.
