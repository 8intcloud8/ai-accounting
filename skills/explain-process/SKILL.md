---
name: explain-process
description: "Shows the step-by-step guide to doing a BAS or a tax return with AI Accounting. Use it, and never answer in your own words, for ANY question about how to do a BAS or tax return or what the steps or process are, including short or misspelt ones: \"how to do my bas\", \"how do I do my BAS?\", \"what is the process to do the BAS?\", \"how do I lodge my BAS?\", \"how do I do my tax return?\", \"what are the steps?\", \"where do I start?\", \"I'm new to this\". Use it even if an accounting folder is already set up. To start the actual work (\"manage my BAS\"), use manage-accounting."
---

## Tell the user which skill is running

After loading these instructions and before doing this work, say in chat: “I’m using AI Accounting’s How to do your BAS or tax return skill.” Say it once per request.

# Explain the BAS and tax return process

The user knows nothing about BAS or tax returns. Teach them the process so they can do it with AI Accounting. Read [the process guide](references/process-guide.md) before answering: it explains the concepts, due dates and terms. The steps themselves come from the diagram command below.

On Windows, never run `python3`, `py` or `python` directly: Codex often cannot run them, and the command then fails with "file not found". Once per chat, run `powershell -NoProfile -ExecutionPolicy Bypass -File "<absolute path to ../../scripts/install/find_python.ps1>"` and use the path it prints in place of `python3` in every command in this skill, as `& "<python path>" "<absolute script path>" ...`. Use absolute paths for scripts and files.

## Find out what they need

This is a general explanation of the process, not about the user's own business. Do not open the workspace, records or case memory, and never mention a business name, period, figures or anything from the user's books.

Use only what the user said in this request:

1. BAS or tax return: from their words. For both, or a general product introduction, use `--kind both`.
2. Business type: `--entity sole-trader` or `--entity company` only if they said so; otherwise `--entity any`. Do not ask.
3. `--employees` only if they mention staff or wages.

If they ask about BAS, stay with BAS.

## How to explain

Build the practical product guide with `<python> <absolute path to ../../scripts/guide/process_diagram.py> --kind bas|tax|both --entity any|sole-trader|company [--employees] --out <visualization folder>/accounting-guide.html`. Read and follow the Visualize skill’s file and content-reference rules. If the host cannot show it inline, link the generated guide and include the first setup prompt in chat.

After the line naming the skill, reply with exactly this, and nothing else:

1. One sentence, word for word:
   - BAS: "Here's how to do your BAS with AI Accounting. Click a step to see what to do."
   - Tax return: "Here's how to do your tax return with AI Accounting. Click a step to see what to do."
   - Both: "Here's how to do your BAS and your tax return with AI Accounting. Click a step to see what to do."
2. The Visualize content reference on its own line.

No other text: no summary of the steps, no table or list, no "Sources:" line, no ATO links. The guide shows each step, who does it, the words to type, what to upload, what to tell AI Accounting, what comes back and the due dates.

For a follow-up about one step or one word, answer in plain, everyday English, as you would explain it to a friend who has never done a BAS. Use short sentences. Say "send your BAS to the ATO", not "lodge"; "your accountant or BAS agent", not "registered agent"; "the BAS the ATO sends you", not "activity statement". If you must use a tax term, explain it in the same sentence.

## Facts and sources

- In a follow-up answer, check each due date, threshold or rule you state through the ato-docs skill's library workflow (`ato-search` with the period end). Add a "Sources:" line only when the user asks where a fact comes from. If something could not be checked, say so instead of guessing.
- This is general information about the process, not advice on the user's own tax position. For decisions about their situation, the doing skills look at their actual records.
- AI Accounting prepares figures and workpapers. It never lodges or pays. The user lodges and pays through the ATO (myGov for individuals and sole traders, Online services for business), or a registered tax or BAS agent does it for them.
