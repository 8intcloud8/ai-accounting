# AI Accounting

Do your bookkeeping, BAS and tax return by chatting with Codex.

- Your files stay on your computer.
- It never lodges anything. You or your accountant check it and lodge.

## Install in Codex Desktop

**1. Get Codex.** Download it from [openai.com/codex](https://openai.com/codex/), open it and sign in.

**2. Choose an install method.** If you already have Python 3.11+ and Git, use **Plugins → Add marketplace** in Codex. Paste `https://github.com/8intcloud8/ai-accounting.git` and click **Install** on **AI Accounting**.

The installer below checks for missing programs and offers Node.js for Gmail and Xero.

- **Mac:** press `⌘` + `Space`, type **Terminal**, press `Return`, paste this and press `Return`:

  ```sh
  curl -fsSL https://raw.githubusercontent.com/8intcloud8/ai-accounting/main/scripts/install.sh | sh
  ```

  If it asks for a password, it's the one you log in to your Mac with. If a window asks to install **developer tools**, click **Install**, then paste the line again.

- **Windows:** press the **Windows** key, type **PowerShell**, press `Enter`, paste this and press `Enter`:

  ```powershell
  irm https://raw.githubusercontent.com/8intcloud8/ai-accounting/main/scripts/install.ps1 | iex
  ```

  Click **Yes** if Windows asks for permission.

Node.js 22.12+ is needed for Gmail and Xero. The Gmail server downloads and builds its dependencies on first launch, which may take a minute or longer.

<details>
<summary>Rather install the programs yourself?</summary>

Python:

1. Go to [python.org/downloads](https://www.python.org/downloads/) and click the big yellow **Download Python** button.
2. Open the downloaded file (in your **Downloads** folder).
3. **Mac:** click **Continue**, **Agree** and **Install** until it's finished. If it asks for a password, it's the one you log in to your Mac with.
   **Windows:** on the first screen, **tick "Add python.exe to PATH"** at the bottom, then click **Install Now** and wait for **Close**.

Git for Windows (Windows only; Codex can't download AI Accounting on Windows without it):

1. Go to [git-scm.com/download/win](https://git-scm.com/download/win) and click **Click here to download**.
2. Open the downloaded file. Keep clicking **Next** without changing anything, then **Install** and **Finish**.

Node.js 22.12 or newer (optional, for Gmail or Xero):

1. Go to [nodejs.org](https://nodejs.org/) and download the **LTS** version.
2. Open the downloaded file and click through (Mac: **Continue**, **Agree**, **Install**; Windows: **Next** until **Finish**).

Then quit Codex completely, open it again, go to **Plugins** → **Add marketplace**, paste this link and click **Install** on **AI Accounting**:

```
https://github.com/8intcloud8/ai-accounting.git
```

</details>

**3. Restart Codex.** Quit it completely (Mac: `⌘` + `Q`), open it again, start a new chat and type:

> **Set up my accounting**

That's it. Codex asks a few questions and installs anything else it needs (it asks you first).

<details>
<summary>Is the install line safe?</summary>

- **You can read it first.** Open the link in the line ([Mac](https://raw.githubusercontent.com/8intcloud8/ai-accounting/main/scripts/install.sh), [Windows](https://raw.githubusercontent.com/8intcloud8/ai-accounting/main/scripts/install.ps1)) in your browser to see exactly what it does.
- **It only installs what's missing.** Programs you already have are left alone, and it asks before installing Node.js.
- **Programs come from their official makers.** Python from python.org, Node.js from nodejs.org, Git from git-scm.com. On a Mac each download must match the official checksum and be signed by its maker, or it isn't installed. On Windows, Windows' own installer (winget) checks each one.
- **It never sees your password.** Your Mac or Windows asks for it in its usual way.
- **Your accounting files stay on your computer.** Gmail and Xero use their own sign-in pages; it never asks for those passwords.

</details>

## Use it

Just say what you want:

- "Here are my bank statements" (drag the files into the chat)
- "Do my BAS for July to September"
- "Prepare my tax return"

## Included skills

| Skill | What it does |
| --- | --- |
| [`setup-accounting`](plugins/ai-accounting/skills/setup-accounting/SKILL.md) | Set up your accounting folder and business profile. |
| [`manage-accounting`](plugins/ai-accounting/skills/manage-accounting/SKILL.md) | Guide you through bookkeeping and review for a BAS or tax period. |
| [`tax-intake`](plugins/ai-accounting/skills/tax-intake/SKILL.md) | Ask for missing details and records needed for BAS or income tax. |
| [`extract-bankstatements`](plugins/ai-accounting/skills/extract-bankstatements/SKILL.md) | Combine bank statements into a standard CSV and an Excel review workbook. |
| [`search-email-invoices`](plugins/ai-accounting/skills/search-email-invoices/SKILL.md) | Find bills and receipts in Gmail and save the documents you select. |
| [`review-invoices`](plugins/ai-accounting/skills/review-invoices/SKILL.md) | Review invoice folders for duplicates and suggest which evidence to keep. |
| [`extract-invoices`](plugins/ai-accounting/skills/extract-invoices/SKILL.md) | Import invoice and receipt details, including GST, into your local books. |
| [`match-payments`](plugins/ai-accounting/skills/match-payments/SKILL.md) | Suggest invoice matches for bank payments and save the matches you confirm. |
| [`classify-transactions`](plugins/ai-accounting/skills/classify-transactions/SKILL.md) | Review transaction categories and record balanced entries with GST evidence. |
| [`allocate-running-costs`](plugins/ai-accounting/skills/allocate-running-costs/SKILL.md) | Work out the business share of electricity, internet and phone costs. |
| [`reconcile-accounts`](plugins/ai-accounting/skills/reconcile-accounts/SKILL.md) | Check imported transactions against statement opening and closing balances. |
| [`prepare-bas`](plugins/ai-accounting/skills/prepare-bas/SKILL.md) | Prepare a Simpler BAS GST workpaper and flag missing evidence. |
| [`prepare-tax-report`](plugins/ai-accounting/skills/prepare-tax-report/SKILL.md) | Prepare a trial balance and income and expense workpaper for annual tax review. |
| [`ato-docs`](plugins/ai-accounting/skills/ato-docs/SKILL.md) | Find official ATO guidance for BAS, GST, deductions and income tax. |
| [`upload-invoices-drive`](plugins/ai-accounting/skills/upload-invoices-drive/SKILL.md) | Upload invoices and receipts to Google Drive and organise them by month. |
| [`setup-xero-mcp`](plugins/ai-accounting/skills/setup-xero-mcp/SKILL.md) | Set up or repair the connection to Xero. |

## Update

Paste the same line you used to install (Mac: Terminal, Windows: PowerShell). It gets the latest version and skips programs you already have. If it tells you to finish in Codex, follow the steps it shows.

Then quit Codex completely and open it again.

## Problems?

- **Codex doesn't know about accounting:** restart Codex completely and start a new chat.
- **Skills show up twice:** an older version is still installed. Type **Set up my accounting** and say yes when it offers to remove it.
- **"Python was not found" or "too old":** paste the install line again (step 2), then restart Codex.
- **"failed to run git clone … program not found" (Windows):** Git for Windows is missing. Paste the install line again (step 2), then restart Codex.
- **Anything else:** ask Codex in the chat, or [open an issue](https://github.com/8intcloud8/ai-accounting/issues). Never post your bank statements, invoices or tax details there.

Developers: see [DEVELOPERS.md](DEVELOPERS.md).
