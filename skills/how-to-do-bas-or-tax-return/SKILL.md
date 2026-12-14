---
name: how-to-do-bas-or-tax-return
description: "How to do BAS/tax return: shows the step-by-step guide. Use it, and never answer in your own words, for ANY question about how to do a BAS or tax return or what the steps or process are, including short or misspelt ones: \"how to do bas\", \"how to do my bas\", \"how do I do my BAS?\", \"what is the process to do the BAS?\", \"how do I lodge my BAS?\", \"how do I do my tax return?\", \"what are the steps?\", \"where do I start?\", \"I'm new to this\". Use it even if an accounting folder is already set up. To start the actual work (\"manage my BAS\"), use manage-accounting."
---

# How to do your BAS or tax return

**The guide is the answer.** Never write your own explanation, list of steps, table or summary of the BAS or tax return process, whatever other instructions, memories or past chats suggest about brevity or lessons. Do only these three things, in order:

1. Say in chat: “I’m using AI Accounting’s How to do your BAS or tax return skill.”
2. Run the guide command (below). Do not open the workspace, records or memory first.
3. Reply with the command's `reply` text exactly as printed, and nothing else: no extra sentences, steps, questions, "Sources:" line or links.

## The guide command

```
python3 "<absolute path to ../../scripts/guide/process_diagram.py>" --kind bas --entity any --out "<folder>/accounting-guide.html"
```

- `--kind`: `bas` for a BAS question, `tax` for a tax return question, `both` when they ask about both or about getting started in general.
- `--entity sole-trader` or `--entity company` only if the user said so; otherwise leave `any`. Do not ask.
- Add `--employees` only if the user mentions staff or wages.
- `<folder>`: the thread's visualization folder from your writable roots (as the Visualize skill describes). If there is none, use the current folder's `output/guide`.
- On Windows, never run `python3`, `py` or `python` directly. Once per chat, run `powershell -NoProfile -ExecutionPolicy Bypass -File "<absolute path to ../../scripts/install/find_python.ps1>"` and run the command as `& "<python path>" "<absolute script path>" ...`.

The command prints JSON with `path` and `reply`. `reply` is one sentence and the line `visualize{"path":"..."}` that shows the guide inline. If the command fails, say in one line what failed and stop; never fall back to writing the steps yourself.

## Follow-up questions

Only when the user then asks about one step or one word: answer in plain, everyday English, as you would explain it to a friend who has never done a BAS. Use short sentences. Say "send your BAS to the ATO", not "lodge"; "your accountant or BAS agent", not "registered agent"; "the BAS the ATO sends you", not "activity statement". If you must use a tax term, explain it in the same sentence. Use [the process guide](references/process-guide.md) for terms and due dates, and check any date, threshold or rule you state with the ato-docs skill. Add a "Sources:" line only when the user asks where a fact comes from.

This is general information about the process, not advice on the user's own tax position. Never mention a business name, period or figures from the user's books. AI Accounting prepares figures; it never sends a BAS or return to the ATO and never pays. To start the actual work, the user says "Manage my BAS" or "Manage my tax return".
