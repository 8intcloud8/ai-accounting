"""The accounting rules Codex reads on every turn, kept in the workspace AGENTS.md.

Skills are read only when started, so a quick follow-up ("drop that bill") runs
without them. AGENTS.md is loaded for every turn in the workspace and explains
when to use BAS guidance returned by helpers. Only the
block between the markers is ours; anything else in the file is the user's.
"""

from pathlib import Path

START = "<!-- ai-accounting:start -->"
END = "<!-- ai-accounting:end -->"
BLOCK = f"""{START}
## Accounting: keep working; stop only when you need the user

Work autonomously: do all the work the records support without asking permission, and stop only for a fact only the user knows, a missing document, or their OK to post.

- Follow the helper's BAS `next_step` only when the user has requested BAS preparation and it is still in scope. In that workflow, act on `do_next` when `keep_going` is true. When false, ask for the missing evidence or approval. For other tasks, treat it as status and finish the requested work.
- Never show step numbers, step lists or progress summaries. Results and decisions go in the chat.
- During BAS work, before you end a reply, run `workflow-status` for the period. If its `next_step.keep_going` is true, do `do_next` instead of ending. If false, ask every item in `ask_all` in that one message.
- Use only this folder's files and its own books. Never open other accounting folders, their databases or outputs, or past extractions, even for the same business: read and extract every statement and invoice here yourself.
- Never ask "shall I…" for work you can do, and never end with a promise such as "I'll continue with…".
- On Windows, run `python3` commands as `py -3` (or `python` if `py` is missing).
- When the user states a lasting fact ("Aldi is always personal"), save it in case memory with manage-accounting's `references/case-workflow.md` (a supplier's purpose is topic `supplier.<name>.purpose`), never as a loose note file.
- When the user says a confirmed transaction should always be coded that way, make a bank rule from its journal (classify-transactions `save-bank-rule`). Run `apply-bank-rules` before classifying a period.
- To send the books to the user's Xero, follow manage-accounting's `references/push-to-xero.md`; never send without the user's OK.
{END}
"""


def merged(existing: str) -> str:
    """`existing` with our block added or replaced; the user's text is untouched."""
    if START in existing and END in existing:
        before, _, rest = existing.partition(START)
        _, _, after = rest.partition(END)
        return before + BLOCK.rstrip("\n") + after
    if not existing.strip():
        return BLOCK
    return existing.rstrip("\n") + "\n\n" + BLOCK


def ensure(root: Path) -> Path:
    """Write or refresh the block in `<root>/AGENTS.md`. Returns the file path."""
    target = Path(root) / "AGENTS.md"
    existing = target.read_text(encoding="utf-8") if target.exists() else ""
    updated = merged(existing)
    if updated != existing:
        temp = target.with_name(".AGENTS.md.tmp")
        temp.write_text(updated, encoding="utf-8")
        temp.replace(target)
    return target
