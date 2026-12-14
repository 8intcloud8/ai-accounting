---
name: explain-process
description: "Beginner user guide to using AI Accounting in Codex for BAS, tax return preparation, or both. Use for questions such as what is the process to do the BAS?, how do I use this for my tax return?, or how do I get started?, even if an accounting folder is already set up. When asked to actually start the books, use manage-accounting."
---

## Tell the user which skill is running

After loading these instructions and before doing this work, say in chat: “I’m using AI Accounting’s Using AI Accounting for BAS and Tax Returns skill.” Say it once per request.

# Explain the BAS and tax return process

The user knows nothing about BAS or tax returns. Teach them the process so they can do it with AI Accounting. Read [the process guide](references/process-guide.md) before answering: it explains the concepts, due dates and terms. The steps themselves come from the diagram command below.

On Windows, never run `python3`, `py` or `python` directly: Codex often cannot run them, and the command then fails with "file not found". Once per chat, run `powershell -NoProfile -ExecutionPolicy Bypass -File "<absolute path to ../../scripts/install/find_python.ps1>"` and use the path it prints in place of `python3` in every command in this skill, as `& "<python path>" "<absolute script path>" ...`. Use absolute paths for scripts and files.

## Find out what they need

This is a general explanation of the process, not about the user's own business. Do not open the workspace, records or case memory, and never mention a business name, period, figures or anything from the user's books.

Use only what the user said in this request:

1. BAS or tax return: from their words. For both, or a general product introduction, use `--kind both`.
2. Business type: `--entity sole-trader` or `--entity company` only if they said so; otherwise `--entity any`. Do not ask.
3. `--employees` only if they mention staff or wages.

If they ask about BAS, stay with BAS. Where applicability is unclear, tell them to check which obligations appear on their activity statement.

## How to explain

Build the practical product guide with `<python> <absolute path to ../../scripts/guide/process_diagram.py> --kind bas|tax|both --entity any|sole-trader|company [--employees] --out <visualization folder>/accounting-guide.html`. Read and follow the Visualize skill’s file and content-reference rules. If the host cannot show it inline, link the generated guide and include the first setup prompt in chat.

Introduce the guide in one sentence and show it. It is a clickable step map: each step says who does it, the exact words to type (with a Send button), what to have ready and what comes back, with the due dates underneath. Do not repeat the steps in chat as a table or list. Let the reader choose when to start. For a follow-up about one step, explain that action directly.

## Facts and sources

- Due dates, thresholds and rules come from the ATO. Check each one you state through the ato-docs skill's library workflow (`ato-search` with the period end) before giving it, and put the links on one short "Sources:" line at the end. If something could not be checked, say so instead of guessing.
- This is general information about the process, not advice on the user's own tax position. For decisions about their situation, the doing skills look at their actual records.
- AI Accounting prepares figures and workpapers. It never lodges or pays. The user lodges and pays through the ATO (myGov for individuals and sole traders, Online services for business), or a registered tax or BAS agent does it for them.
