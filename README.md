# AI Accounting

Do your bookkeeping, BAS and tax return by chatting with Codex.

- Your files stay on your computer.
- It never lodges anything. You or your accountant check it and lodge.

## Install (5 minutes)

**1. Get Codex and Python.** Download Codex from [openai.com/codex](https://openai.com/codex/), open it and sign in. Then install Python from [python.org/downloads](https://www.python.org/downloads/) (Mac and Windows). On Windows, tick **Add python.exe to PATH** in the installer.

**2. Add AI Accounting.** In Codex, go to **Plugins** → **Add marketplace**, paste this link, then click **Install** on each AI Accounting plugin:

```
https://github.com/8intcloud8/ai-accounting.git
```

**3. Restart Codex.** Quit it completely (Mac: `⌘` + `Q`), open it again, start a new chat and type:

> **Set up my accounting**

That's it. Codex asks a few questions and installs anything else it needs (it asks you first).

<details>
<summary>No Plugins menu? Use Terminal instead (Mac)</summary>

1. Press `⌘` + `Space`, type **Terminal**, press `Return`.
2. Paste this and press `Return`:

   ```sh
   curl -fsSL https://raw.githubusercontent.com/8intcloud8/ai-accounting/main/scripts/install.sh | sh
   ```

3. When it says **Done**, do step 3 above.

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
- **"Python was not found" or "too old":** install Python from python.org as in step 1, then restart Codex.
- **Anything else:** ask Codex in the chat, or [open an issue](https://github.com/8intcloud8/ai-accounting/issues). Never post your bank statements, invoices or tax details there.

Developers: see [DEVELOPERS.md](DEVELOPERS.md).
