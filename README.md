# Nabu

Bookkeeping, BAS and tax return preparation for Australian small businesses and sole traders, done by chatting with Codex.

- Your files stay on your computer.
- It never lodges anything. You or your accountant check it and lodge.
- It is not tax advice. Have a registered tax or BAS agent review anything before you lodge.

**Covers:** Simpler BAS GST (G1, 1A, 1B), PAYG withholding (W1–W5), PAYG instalments, bank reconciliation, Profit and Loss, Balance Sheet, and annual tax workpapers.
**Doesn't cover:** FBT, fuel tax credits, WET and LCT. If these apply, it flags the BAS as not ready.

**You need:** a ChatGPT plan that includes Codex. Long BAS runs can hit Codex usage limits; if that happens, continue when the limit resets.

## Install in Codex Desktop on Windows or macOS

Use the Codex Desktop app for Nabu. The web ChatGPT chat runs separately from this local plugin.

**1. Get Codex.** Download it from [openai.com/codex](https://openai.com/codex/), open it and sign in.

**2. Install the programs it needs.** The installer checks for Python 3.11+ and Node.js 22.12+ and installs either one if needed.

- **Mac:** press `⌘` + `Space`, type **Terminal**, press `Return`, paste this and press `Return`:

  ```sh
  curl -fsSL https://raw.githubusercontent.com/8intcloud8/ai-accounting/main/scripts/install/install.sh | sh
  ```

  If it asks for a password, it's the one you log in to your Mac with. If a window asks to install **developer tools**, click **Install**, then paste the line again.

- **Windows:** press the **Windows** key, type **PowerShell**, press `Enter`, paste this and press `Enter`:

  ```powershell
  irm https://raw.githubusercontent.com/8intcloud8/ai-accounting/main/scripts/install/install.ps1 | iex
  ```

  Click **Yes** if Windows asks for permission.

**Visualize (recommended):** in Codex open **Plugins** and install **Visualize**. It shows tables, charts, the invoice checklist and the step-by-step BAS diagram right in the chat. Without it you still get plain tables.

**Finding invoices in Gmail (optional):** in **Plugins**, install **Gmail** and sign in.

**Connecting Xero (optional):** Choose **Connect Xero** under the **Nabu** plugin, or type **Set up my local Xero connection using Nabu**. The ChatGPT Xero connector has its own sign-in. Codex guides the one-time Xero app setup, opens the consent page, provides a clickable link if the browser stays closed, and checks the connection. You provide the Client ID once, then choose your organisation and click **Allow access**.

<details>
<summary>Rather install the programs yourself?</summary>

Python:

1. Go to [python.org/downloads](https://www.python.org/downloads/) and click the big yellow **Download Python** button.
2. Open the downloaded file (in your **Downloads** folder).
3. **Mac:** click **Continue**, **Agree** and **Install** until it's finished. If it asks for a password, it's the one you log in to your Mac with.
   **Windows:** on the first screen, **tick "Add python.exe to PATH"** at the bottom, then click **Install Now** and wait for **Close**.

Node.js 22.12 or newer:

1. Go to [nodejs.org](https://nodejs.org/) and download the **LTS** version.
2. Open the downloaded file and click through (Mac: **Continue**, **Agree**, **Install**; Windows: **Next** until **Finish**).

</details>

**3. Restart Codex and add the plugin.** Quit Codex completely so it sees the new programs. Open it again, go to **Plugins → Add marketplace**, paste this link and click **Install** on **Nabu**:

```
https://github.com/8intcloud8/ai-accounting.git
```

It updates itself when Codex starts. Command line users can instead run `codex plugin marketplace add 8intcloud8/ai-accounting` and `codex plugin add nabu@nabu`.

**Upgrading from AI Accounting?** Add the marketplace from the same repository and install Nabu. Remove the previous AI Accounting plugin in Codex after Nabu is installed. Open your existing business folder to resume.

**4. Start.** Open a new chat and type:

> **Set up my accounting**

That's it. Codex asks a few questions and installs anything else it needs (it asks you first).

**New to BAS or tax returns?** Ask about the process, for example **What is the process to do the BAS?** or **How do I do my tax return?** It shows a step-by-step guide: what to type, what to upload, who does each step and when it's due. It works even after setup.

Codex asks you once to trust Nabu's hook (**Review hooks** in the message box, or **Settings > Hooks**). Trust it: it sends these questions to the guide.

<details>
<summary>Is the install line safe?</summary>

- **You can read it first.** Open the link in the line ([Mac](https://raw.githubusercontent.com/8intcloud8/ai-accounting/main/scripts/install/install.sh), [Windows](https://raw.githubusercontent.com/8intcloud8/ai-accounting/main/scripts/install/install.ps1)) in your browser to see exactly what it does.
- **It only installs what's missing.** It keeps compatible versions of Python and Node.js already installed.
- **Programs come from their official makers.** Python from python.org and Node.js from nodejs.org. On a Mac each download must match the official checksum and be signed by its maker, or it isn't installed. On Windows, Windows' own installer (winget) checks each one.
- **It never sees your password.** Your Mac or Windows asks for it in its usual way.
- **Your accounting files stay on your computer.** Gmail and Xero use their own sign-in pages; it never asks for those passwords.

</details>

## Use it

Just say what you want:

- "What is the process to do the BAS?"
- "Here are my bank statements" (drag the files into the chat)
- "Search emails for the current BAS period for business invoices"
- "Manage BAS for July to September"
- "Manage tax return"

For BAS or a tax return, Nabu checks your saved records, proposes what's clear and asks only for the missing facts or documents for that period. Answers are short: one status line, then a table of what needs you (item, amount, problem, what it needs).

Setup creates an accounting folder you choose:

- `bankstatements/`: put bank statements here (PDF or CSV).
- `invoices/`: bills and receipts, including ones saved from Gmail.
- `output/`: Excel workbooks and BAS and tax workpapers it produces.

## Included skills

Codex can choose a skill from your request. To name one directly, say **Use Nabu’s Extract Bank Statements skill to extract my bank statements**. Each Nabu skill names itself in chat when it starts. You can use the same wording with any skill listed below.

| Skill | What it does |
| --- | --- |
| [`how-to-do-bas-or-tax-return`](skills/how-to-do-bas-or-tax-return/SKILL.md) | New to this? Explains how BAS and tax returns work, step by step. |
| [`setup-accounting`](skills/setup-accounting/SKILL.md) | Set up your accounting folder and business profile. |
| [`manage-accounting`](skills/manage-accounting/SKILL.md) | Start or resume a BAS or tax return when you ask to “manage BAS” or “manage tax return”. |
| [`extract-bankstatements`](skills/extract-bankstatements/SKILL.md) | Combine bank statements into a standard CSV and an Excel review workbook. |
| [`search-email-invoices`](skills/search-email-invoices/SKILL.md) | Find bills and receipts in Gmail and save the documents you select. |
| [`review-invoices`](skills/review-invoices/SKILL.md) | Review invoice folders for duplicates and suggest which evidence to keep. |
| [`extract-invoices`](skills/extract-invoices/SKILL.md) | Import invoice and receipt details, including GST, into your local books. |
| [`match-payments`](skills/match-payments/SKILL.md) | Suggest invoice matches for bank payments and save the matches you confirm. |
| [`classify-transactions`](skills/classify-transactions/SKILL.md) | Propose the account and GST for each bank transaction; you approve. Missing invoices leave GST pending instead of stopping everything. |
| [`allocate-running-costs`](skills/allocate-running-costs/SKILL.md) | Work out the business share of electricity, internet and phone costs. |
| [`reconcile-accounts`](skills/reconcile-accounts/SKILL.md) | Check imported transactions against statement opening and closing balances. |
| [`prepare-bas`](skills/prepare-bas/SKILL.md) | Work out G1, 1A and 1B from approved transactions and flag missing evidence. |
| [`prepare-tax-report`](skills/prepare-tax-report/SKILL.md) | Prepare a trial balance and income and expense workpaper for annual tax review. |
| [`ato-docs`](skills/ato-docs/SKILL.md) | Find official ATO guidance for BAS, GST, deductions and income tax. |
| [`upload-invoices-drive`](skills/upload-invoices-drive/SKILL.md) | Upload invoices and receipts to Google Drive and organise them by month. |
| [`setup-xero-mcp`](skills/setup-xero-mcp/SKILL.md) | Connect Xero on this computer and check the sign-in. |

## Update

Nothing to do: it updates itself when Codex starts. To get a new version right away, quit Codex completely and open it again.

## Problems?

- **Codex doesn't know about accounting:** restart Codex completely and start a new chat.
- **Skills show up twice:** an older version is still installed. Type **Set up my accounting** and say yes when it offers to remove it.
- **"Python was not found" or "too old":** paste the install line again (step 2), then quit Codex completely and open it again.
- **"failed to run git clone … program not found" (Windows):** This Codex installation needs Git to add the marketplace from GitHub. Install [Git for Windows](https://git-scm.com/download/win), quit Codex completely, then reopen it and retry step 3.
- **Codex can't search Gmail:** open **Plugins** in Codex, install **Gmail**, and sign in.
- **Invoice checklist missing:** say **the checklist didn't appear** in the same chat. Codex can recover the existing search and offer text selection. Once saved, the reply gives the verified folder link.
- **Anything else:** ask Codex in the chat, or [open an issue](https://github.com/8intcloud8/ai-accounting/issues). Never post your bank statements, invoices or tax details there.

Developers: see [DEVELOPERS.md](DEVELOPERS.md).
