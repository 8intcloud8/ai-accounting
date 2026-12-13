"""Step-by-step walkthrough of the BAS or tax return process, for beginners.

Writes an inline Visualize fragment and prints JSON with the file path and a chat
table of the same steps (shown in chat as well, in case the walkthrough can't render).
"""

import argparse
import html
import json
import secrets
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))  # plugin root holds the `scripts` package

from scripts.guide.process_steps import (ATO_LOGIN, BAS_DATES, BAS_SUM, SKILL_OF, TAX_SUM,  # noqa: E402,F401
                                         WHO, bas_steps, tax_dates, tax_steps)

TEMPLATE = ROOT / "assets" / "process-diagram.html"
FIELDS = ("ai", "you", "need")


def attr(value):
    return html.escape(value, quote=True)


def node_html(number, s):
    data = " ".join(f'data-{f}="{attr(s[f])}"' for f in FIELDS)
    say = f' data-say="{attr(s["say"])}"' if s["say"] else ""
    return (f'<li><button type="button" class="cursor-interaction" aria-current="false" '
            f'data-label="{attr(s["label"])}" data-who="{attr(WHO[s["who"]])}" {data}{say}>'
            f'<span class="pd-circle"><span class="pd-num tabular-nums">{number}</span>'
            f'<span class="pd-done-mark" aria-hidden="true">✓</span></span>'
            f'<span class="pd-short text-small">{html.escape(s["short"])}</span></button></li>')


def sum_html(total):
    (a, x), (b, y), (c, z) = total["terms"]
    op1, op2 = total["ops"]
    card = lambda label, amount, extra="": (
        f'<div class="card viz-stat{extra}"><span class="text-muted">{html.escape(label)}</span>'
        f'<span class="viz-stat-value tabular-nums">${amount:,}</span></div>')
    return (card(a, x) + f'<span class="pd-op" aria-hidden="true">{op1}</span>' + card(b, y)
            + f'<span class="pd-op" aria-hidden="true">{op2}</span>' + card(c, z, " pd-total"))


def dates_html(dates, label):
    cells = "".join(f'<div><span class="text-small text-muted">{html.escape(a)}</span>'
                    f'<span class="tabular-nums">{html.escape(b)}</span></div>' for a, b in dates)
    return f'<div class="pd-strip" aria-label="{attr(label)}">{cells}</div>'


def cell(text):
    return text.replace("|", "/").replace("\n", " ")


def chat_steps(steps):
    lines = ["| # | Step | You do | Say this |", "|---:|---|---|---|"]
    lines += [f"| {i} | **{s['label']}** | {cell(s['you'])} | {cell(s['say']) if s['say'] else '—'} |"
              for i, s in enumerate(steps, 1)]
    return "\n".join(lines)


def build(kind, entity, employees, set_up=False):
    if kind not in ("bas", "tax"):
        raise ValueError("kind must be bas or tax")
    if entity not in ATO_LOGIN:
        raise ValueError("entity must be sole-trader or company")
    steps = bas_steps(entity, employees) if kind == "bas" else tax_steps(entity)
    who = "sole trader" if entity == "sole-trader" else "company"
    if kind == "bas":
        title, subtitle = "How to do your BAS", f"Every quarter, for a GST-registered {who}"
        total, dates, shortcut = BAS_SUM, dates_html(BAS_DATES, "Due dates"), "Manage my BAS"
    else:
        title, subtitle = "How to do your tax return", f"Once a year, for a {who}"
        total, dates, shortcut = TAX_SUM, dates_html(tax_dates(entity), "Key dates"), "Manage my tax return"
    first = 1 if set_up and kind == "bas" else 0  # already set up: open on the step after Set up
    fragment = (TEMPLATE.read_text(encoding="utf-8")
                .replace("__ID__", f"process-{kind}-{secrets.token_hex(4)}")
                .replace("__TITLE__", html.escape(title))
                .replace("__SUBTITLE__", html.escape(subtitle))
                .replace("__CAPTION__", html.escape(total["caption"]))
                .replace("__SUM__", sum_html(total))
                .replace("__SHORTCUT__", html.escape(shortcut))
                .replace("__FIRST__", str(first))
                .replace("__NODES__", "\n      ".join(node_html(i, s) for i, s in enumerate(steps, 1)))
                .replace("__STRIP__", dates))
    return fragment, chat_steps(steps)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kind", required=True, choices=("bas", "tax"))
    parser.add_argument("--entity", default="sole-trader", choices=tuple(ATO_LOGIN))
    parser.add_argument("--employees", action="store_true")
    parser.add_argument("--set-up", action="store_true", help="an accounting folder already exists")
    parser.add_argument("--out", required=True, type=Path, help="absolute path of the .html fragment to write")
    args = parser.parse_args(argv)
    fragment, table = build(args.kind, args.entity, args.employees, args.set_up)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(fragment, encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps({"path": str(args.out.resolve()), "chat_steps": table}, ensure_ascii=False))


if __name__ == "__main__":
    main()
