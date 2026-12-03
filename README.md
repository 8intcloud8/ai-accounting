# AI Accounting

Do your bookkeeping, BAS and tax return by chatting with Codex.

- Your files stay on your computer.
- It never lodges anything. You or your accountant check it and lodge.

## Install (5 minutes)

**1. Get Codex.** Download it from [openai.com/codex](https://openai.com/codex/), open it and sign in.

**2. Install the free programs it needs.** You only do this once.

- **Mac:** 1 program (Python).
- **Windows:** 2 programs (Python, then Git for Windows). Codex can't download AI Accounting on Windows without the second one.

Python:

1. Go to [python.org/downloads](https://www.python.org/downloads/) and click the big yellow **Download Python** button.
2. Open the downloaded file (in your **Downloads** folder).
3. **Mac:** click **Continue**, **Agree** and **Install** until it's finished. If it asks for a password, it's the one you log in to your Mac with.
   **Windows:** on the first screen, **tick "Add python.exe to PATH"** at the bottom, then click **Install Now** and wait for **Close**.

Git for Windows (Windows only):

1. Go to [git-scm.com/download/win](https://git-scm.com/download/win) and click **Click here to download**.
2. Open the downloaded file. Keep clicking **Next** without changing anything, then **Install** and **Finish**.

Optional, only to find invoices in Gmail or use Xero: **Node.js 22.12 or newer**.

1. Go to [nodejs.org](https://nodejs.org/) and download the **LTS** version.
2. Open the downloaded file and click through (Mac: **Continue**, **Agree**, **Install**; Windows: **Next** until **Finish**).

The first Gmail search after installing takes about half a minute while it gets ready.

When done, quit Codex completely and open it again.

**3. Add AI Accounting.** In Codex, go to **Plugins** → **Add marketplace**, paste this link, then click **Install** on **AI Accounting**:

```
https://github.com/8intcloud8/ai-accounting.git
```

**4. Restart Codex.** Quit it completely (Mac: `⌘` + `Q`), open it again, start a new chat and type:

> **Set up my accounting**

That's it. Codex asks a few questions and installs anything else it needs (it asks you first).

<details>
<summary>No Plugins menu? Use Terminal instead (Mac)</summary>

1. Press `⌘` + `Space`, type **Terminal**, press `Return`.
2. Paste this and press `Return`:

   ```sh
   curl -fsSL https://raw.githubusercontent.com/8intcloud8/ai-accounting/main/scripts/install.sh | sh
   ```

3. When it says **Done**, do step 4 above.

If a window asks to install **developer tools**, click **Install**, then paste the line again.

</details>

## Use it

Just say what you want:

- "Here are my bank statements" (drag the files into the chat)
- "Do my BAS for July to September"
- "Prepare my tax return"

## Update

Open Terminal and paste the same line as the install:

```sh
curl -fsSL https://raw.githubusercontent.com/8intcloud8/ai-accounting/main/scripts/install.sh | sh
```

Then quit Codex completely and open it again.

## Problems?

- **Codex doesn't know about accounting:** restart Codex completely and start a new chat.
- **Skills show up twice:** an older version is still installed. Type **Set up my accounting** and say yes when it offers to remove it.
- **"Python was not found" or "too old":** install Python from python.org as in step 2, then restart Codex.
- **"failed to run git clone … program not found" (Windows):** Git for Windows is missing. Install it as in step 2, restart Codex, then add the marketplace again.
- **Anything else:** ask Codex in the chat, or [open an issue](https://github.com/8intcloud8/ai-accounting/issues). Never post your bank statements, invoices or tax details there.

Developers: see [DEVELOPERS.md](DEVELOPERS.md).
