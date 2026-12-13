---
name: explain-process
description: "Explain to a complete beginner how a BAS or a tax return works with an animated step-by-step diagram: what it is, who needs it, what to collect, what AI Accounting does at each step, what the user or their accountant does, and when it is due. Use whenever the user asks about the process or the steps, even if an accounting folder is already set up: \"what is the process to do the BAS?\", \"how do I do my BAS / tax return?\", \"what are the steps?\", \"walk me through it\", \"where do I start?\", or says they are new. Answer these with this skill's diagram, never with a paragraph. To actually do the work, use manage-accounting."
---

## Tell the user which skill is running

After loading these instructions and before doing this work, say in chat: “I’m using AI Accounting’s How BAS and Tax Returns Work skill.” Say it once per request.

# Explain the BAS and tax return process

The user knows nothing about BAS or tax returns. Teach them the process so they can do it with AI Accounting. Read [the process guide](references/process-guide.md) before answering: it explains the concepts, due dates and terms. The steps themselves come from the diagram command below.

On Windows, never run `python3`, `py` or `python` directly: Codex often cannot run them, and the command then fails with "file not found". Once per chat, run `powershell -NoProfile -ExecutionPolicy Bypass -File "<absolute path to ../../scripts/install/find_python.ps1>"` and use the path it prints in place of `python3` in every command in this skill, as `& "<python path>" "<absolute script path>" ...`. Use absolute paths for scripts and files.

## Find out what they need

Work out three things, from what the user said, a workspace already used in this chat, or case memory (`../manage-accounting/references/case-workflow.md`):

1. BAS, tax return, or both.
2. Business type: sole trader or company (or not sure).
3. For BAS: registered for GST, and whether they have employees.

Ask only what is still unknown, in one short message, each with a plain answer to pick (for example "Sole trader (just you, using your own name and ABN) or company (Pty Ltd)?"). If they are not sure, explain the difference in one line and carry on with the most common case, saying which one you assumed.

If the business is not registered for GST and pays no wages, it usually has no BAS to lodge: say so in one line and explain the tax return instead.

## How to explain

Show the process as a step-by-step walkthrough, not a wall of text. It has the one sum the process comes down to (BAS: GST charged − GST paid = amount to pay; tax return: income − expenses = profit), a shortcut that runs everything ("Manage my BAS" / "Manage my tax return"), and each step with what AI Accounting does, what the user does, what they need and the exact words to type, with a Send button. Due dates are at the bottom.

1. Build the diagram: `<python> <absolute path to ../../scripts/guide/process_diagram.py> --kind bas|tax --entity sole-trader|company [--employees] [--set-up] --out <visualization folder>/<bas-process or tax-process>.html`. Read and follow the built-in Visualize skill's file rules for the visualization folder. Add `--employees` when the business pays wages, and `--set-up` when an accounting folder already exists (the walkthrough then opens on the step after setup). Do not edit the fragment.
2. Reply in this order, and nothing more:
   - The big picture in at most three short sentences: what it is, why it matters, how often. Plain words; explain any term the first time (for example "GST credits: the GST you paid on business purchases, which you get back").
   - The Visualize content reference for the file, on its own line.
   - The command's `chat_steps` exactly as returned (so the steps show even if the diagram can't). Never write your own list, summary or numbered explanation of the steps: the walkthrough and `chat_steps` already give each step, what the user does and the words to type.
   - The due date for the user's next period, in one line.
   - One next action: the shortcut, for example "Easiest: say **Manage my BAS** and I'll do the steps in order." If no accounting folder exists yet, say **Set up my accounting** first.
3. Never mention Visualize, scripts or files to the user.
4. When the user asks about one step, explain only that step: what, why, what they need, and an example with made-up round numbers clearly labelled as an example. When they ask what a word means, answer from "Words you'll see" in the guide, one line per word.

## Facts and sources

- Due dates, thresholds and rules come from the ATO. Check each one you state through the ato-docs skill's library workflow (`ato-search` with the period end) for the user's period before giving it, and put the links on one short "Sources:" line at the end. If something could not be checked, say so instead of guessing.
- This is general information about the process, not advice on the user's own tax position. For decisions about their situation, the doing skills look at their actual records.
- AI Accounting prepares figures and workpapers. It never lodges or pays. The user lodges and pays through the ATO (myGov for individuals and sole traders, Online services for business), or a registered tax or BAS agent does it for them.
