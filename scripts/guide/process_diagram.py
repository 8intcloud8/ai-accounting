"""Animated step-by-step diagram of the BAS or tax return process, for beginners.

Writes an inline Visualize fragment and prints JSON with the file path and a chat
table of the same steps (shown in chat as well, in case the diagram can't render).
"""

import argparse
import html
import json
import secrets
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))  # plugin root holds the `scripts` package

from scripts.guide.process_steps import (ATO_LOGIN, BAS_DATES, BAS_EXAMPLE, SKILL_OF,  # noqa: E402,F401
                                         TAX_EXAMPLE, bas_steps, tax_dates, tax_steps)

TEMPLATE = ROOT / "assets" / "process-diagram.html"

WHO = {"ai": "AI Accounting", "ai_you": "AI Accounting, then you approve", "you": "You",
       "lodge": "You or your agent"}
DOT = {"ai": ("pd-ai",), "ai_you": ("pd-ai", "pd-you"), "you": ("pd-you",), "lodge": ("pd-lodge",)}
FIELDS = ("what", "why", "need", "get", "part")


def attr(value):
    return html.escape(value, quote=True)


def node_html(number, s, last):
    dots = "".join(f'<span class="pd-dot {c}"></span>' for c in DOT[s["who"]])
    arrow = "" if last else '<i data-lucide="chevron-right" class="pd-arrow" aria-hidden="true"></i>'
    data = " ".join(f'data-{f}="{attr(s[f])}"' for f in FIELDS)
    return (f'<li><button type="button" class="btn" aria-pressed="false" '
            f'data-label="{attr(s["label"])}" data-who="{attr(WHO[s["who"]])}" {data}>'
            f'<span class="pd-node-body">{dots}'
            f'<i data-lucide="{attr(s["icon"])}" aria-hidden="true"></i>'
            f'<span class="pd-num">{number}</span> {html.escape(s["label"])}</span></button>{arrow}</li>')


def example_html(example):
    top = max(amount for _, amount, _ in example["rows"])
    rows = "".join(
        f'<div class="pd-ex-row"><span>{html.escape(label)}</span>'
        f'<span class="pd-ex-track"><span class="pd-ex-bar pd-ex-{kind}" style="--share:{amount / top:.3f}"></span></span>'
        f'<span class="tabular-nums pd-ex-amount">${amount:,}</span></div>'
        for label, amount, kind in example["rows"])
    return (f'<div class="pd-example" aria-label="Worked example">'
            f'<span class="text-muted">{html.escape(example["caption"])}</span>{rows}</div>')


def dates_html(dates, label):
    cells = "".join(f'<div><span class="text-small text-muted">{html.escape(a)}</span>'
                    f'<span class="tabular-nums">{html.escape(b)}</span></div>' for a, b in dates)
    return f'<div class="pd-strip" aria-label="{attr(label)}">{cells}</div>'


def cell(text):
    return text.replace("|", "/").replace("\n", " ")


def chat_steps(steps):
    lines = ["| # | Step | What happens | Your part |", "|---:|---|---|---|"]
    lines += [f"| {i} | **{s['label']}** | {cell(s['what'])} | {cell(s['part'])} |"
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
        title, subtitle = "How your BAS works", f"Every quarter, for a GST-registered {who}"
        example, dates = BAS_EXAMPLE, dates_html(BAS_DATES, "Quarterly due dates")
    else:
        title, subtitle = "How your tax return works", f"Once a year, for a {who}"
        example, dates = TAX_EXAMPLE, dates_html(tax_dates(entity), "Key dates")
    if set_up:
        start_label = "Start my BAS" if kind == "bas" else "Start my tax return"
        start_prompt = "Manage my BAS" if kind == "bas" else "Manage my tax return"
    else:
        start_label, start_prompt = "Start step 1", "Set up my accounting"
    fragment = (TEMPLATE.read_text(encoding="utf-8")
                .replace("__ID__", f"process-{kind}-{secrets.token_hex(4)}")
                .replace("__TITLE__", html.escape(title))
                .replace("__SUBTITLE__", html.escape(subtitle))
                .replace("__EXAMPLE__", example_html(example))
                .replace("__NODES__", "\n    ".join(node_html(i, s, i == len(steps))
                                                    for i, s in enumerate(steps, 1)))
                .replace("__STRIP__", dates)
                .replace("__START_LABEL__", html.escape(start_label))
                .replace("__START_PROMPT__", start_prompt))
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
