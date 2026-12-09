# AI Accounting

Bookkeeping, BAS and tax return preparation for Australian small businesses and sole traders, done by chatting with Codex.

- Your files stay on your computer.
- It never lodges anything. You or your accountant check it and lodge.
- It is not tax advice. Have a registered tax or BAS agent review anything before you lodge.

**Covers:** Simpler BAS GST (G1, 1A, 1B), PAYG withholding (W1–W5), PAYG instalments, bank reconciliation, Profit and Loss, Balance Sheet, and annual tax workpapers.
**Doesn't cover:** FBT, fuel tax credits, WET and LCT. If these apply, it flags the BAS as not ready.

**You need:** a ChatGPT plan that includes Codex. Long BAS runs can hit Codex usage limits; if that happens, continue when the limit resets.

## Install in Codex Desktop on Windows or macOS

Use the Codex Desktop app for AI Accounting. The web ChatGPT chat runs separately from this local plugin.

**1. Get Codex.** Download it from [openai.com/codex](https://openai.com/codex/), open it and sign in.

**2. Install the programs it needs.** Python 3.11+, and Git on Windows (Codex can't download plugins without it). The line below installs only what's missing, and offers Node.js for Xero.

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

Node.js 22.12+ is needed only for Xero.

**Finding invoices in Gmail (optional):** in Codex open **Plugins**, install **Gmail** and sign in, and install **Visualize** (it shows the invoice checklist).

**Connecting Xero (optional):** needs Node.js. Choose **Local Xero Setup** under the **AI Accounting** plugin, or type **Set up my local Xero connection using AI Accounting**. The ChatGPT Xero connector has its own sign-in. Codex guides the one-time Xero app setup, opens the consent page, provides a clickable link if the browser stays closed, and checks the connection. You provide the Client ID once, then choose your organisation and click **Allow access**.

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

Node.js 22.12 or newer (optional, for Xero):

1. Go to [nodejs.org](https://nodejs.org/) and download the **LTS** version.
2. Open the downloaded file and click through (Mac: **Continue**, **Agree**, **Install**; Windows: **Next** until **Finish**).

</details>

**3. Restart Codex and add the plugin.** Quit Codex completely (Mac: `⌘` + `Q`; Windows: also close its icon near the clock) so it sees the new programs. Open it again, go to **Plugins → Add marketplace**, paste this link and click **Install** on **AI Accounting**:

```
https://github.com/8intcloud8/ai-accounting.git
```

It updates itself when Codex starts. Command line users can instead run `codex plugin marketplace add 8intcloud8/ai-accounting` and `codex plugin add ai-accounting@ai-accounting`.

**4. Start.** Open a new chat and type:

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
- "Search emails for the current BAS period for business invoices"
- "Do my BAS for July to September"
- "Prepare my tax return"

For BAS or a tax return, AI Accounting checks your saved records and asks only for the missing facts or documents for that period.

Setup creates an accounting folder you choose:

- `bankstatements/`: put bank statements here (PDF or CSV).
- `invoices/`: bills and receipts, including ones saved from Gmail.
- `output/`: Excel workbooks and BAS and tax workpapers it produces.

## Included skills

You don't call these directly. Just chat; Codex picks the right one.

| Skill | What it does |
| --- | --- |
| [`setup-accounting`](skills/setup-accounting/SKILL.md) | Set up your accounting folder and business profile. |
| [`manage-accounting`](skills/manage-accounting/SKILL.md) | Check what's missing and guide you through bookkeeping and review for a BAS or tax period. |
| [`extract-bankstatements`](skills/extract-bankstatements/SKILL.md) | Combine bank statements into a standard CSV and an Excel review workbook. |
| [`search-email-invoices`](skills/search-email-invoices/SKILL.md) | Find bills and receipts in Gmail and save the documents you select. |
| [`review-invoices`](skills/review-invoices/SKILL.md) | Review invoice folders for duplicates and suggest which evidence to keep. |
| [`extract-invoices`](skills/extract-invoices/SKILL.md) | Import invoice and receipt details, including GST, into your local books. |
| [`match-payments`](skills/match-payments/SKILL.md) | Suggest invoice matches for bank payments and save the matches you confirm. |
| [`classify-transactions`](skills/classify-transactions/SKILL.md) | Review transaction categories and record balanced entries with GST evidence. |
| [`allocate-running-costs`](skills/allocate-running-costs/SKILL.md) | Work out the business share of electricity, internet and phone costs. |
| [`reconcile-accounts`](skills/reconcile-accounts/SKILL.md) | Check imported transactions against statement opening and closing balances. |
| [`prepare-bas`](skills/prepare-bas/SKILL.md) | Prepare a Simpler BAS GST workpaper and flag missing evidence. |
| [`prepare-tax-report`](skills/prepare-tax-report/SKILL.md) | Prepare a trial balance and income and expense workpaper for annual tax review. |
| [`ato-docs`](skills/ato-docs/SKILL.md) | Find official ATO guidance for BAS, GST, deductions and income tax. |
| [`upload-invoices-drive`](skills/upload-invoices-drive/SKILL.md) | Upload invoices and receipts to Google Drive and organise them by month. |
| [`setup-xero-mcp`](skills/setup-xero-mcp/SKILL.md) | Set up or repair AI Accounting's local Xero connection. |

## Update

Nothing to do: it updates itself when Codex starts. To get a new version right away, quit Codex completely and open it again.

## Problems?

- **Codex doesn't know about accounting:** restart Codex completely and start a new chat.
- **Skills show up twice:** an older version is still installed. Type **Set up my accounting** and say yes when it offers to remove it.
- **"Python was not found" or "too old":** paste the install line again (step 2), then quit Codex completely and open it again.
- **"failed to run git clone … program not found" (Windows):** Git for Windows is missing, or Codex was open when it was installed. Paste the install line again (step 2), then quit Codex completely (including its icon near the clock) and open it again.
- **Codex can't search Gmail:** open **Plugins** in Codex, install **Gmail**, and sign in.
- **Invoice checklist missing:** say **the checklist didn't appear** in the same chat. Codex can recover the existing search and offer text selection. Once saved, the reply gives the verified folder link.
- **Anything else:** ask Codex in the chat, or [open an issue](https://github.com/8intcloud8/ai-accounting/issues). Never post your bank statements, invoices or tax details there.

Developers: see [DEVELOPERS.md](DEVELOPERS.md).
