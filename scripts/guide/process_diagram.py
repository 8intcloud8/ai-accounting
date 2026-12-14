"""Build the AI Accounting user guide (a Visualize fragment) for a BAS, a tax return, or both."""
import argparse
import json
import secrets
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.guide.guide_steps import BAS_DATES, SECTIONS, TAX_DATES, WHO, bas_steps, tax_steps  # noqa: E402

TEMPLATE = Path(__file__).resolve().parents[2] / "assets" / "accounting-guide.html"
TITLES = {"bas": "Do your BAS with AI Accounting",
          "tax": "Do your tax return with AI Accounting",
          "both": "Do your BAS and tax return with AI Accounting"}
ENTITIES = ("any", "sole-trader", "company")
INTROS = {"bas": "Here's how to do your BAS with AI Accounting. Click a step to see what to do.",
          "tax": "Here's how to do your tax return with AI Accounting. Click a step to see what to do.",
          "both": "Here's how to do your BAS and your tax return with AI Accounting. Click a step to see what to do."}
TAB_NAMES = {"bas": "BAS (every quarter)", "tax": "Tax return (every year)"}


def _list(items) -> str:
    return "".join(f"<li>{escape(item)}</li>" for item in items)


def _node(index: int, step) -> str:
    return (f'<li><button type="button" class="ag-node cursor-interaction" data-step="{index}" '
            f'data-key="{step.key}" data-who="{step.who}" aria-current="false" '
            f'aria-label="Step {index + 1}: {escape(step.title)}">'
            f'<span class="ag-dot"><i data-lucide="{step.icon}" aria-hidden="true"></i></span>'
            f'<span class="ag-label text-small">{escape(step.short)}</span></button></li>')


def _panel(index: int, total: int, step) -> str:
    say = ""
    if step.say:
        say = (f'<div class="ag-say"><span class="ag-label-sm">Type in chat</span>'
               f'<code>{escape(step.say)}</code></div>')
    lists = "".join(f'<div><span class="ag-label-sm">{label}</span><ul>{_list(getattr(step, field))}</ul></div>'
                    for field, label in SECTIONS if getattr(step, field))
    return (f'<div class="card ag-card ag-panel" data-who="{step.who}" hidden>'
            f'<div class="ag-card-head"><span class="ag-step-no tabular-nums" aria-label="Step {index + 1} of {total}">'
            f'{index + 1}</span><h3>{escape(step.title)}</h3><span class="viz-badge">{WHO[step.who]}</span></div>'
            f'{say}<div class="ag-lists">{lists}</div></div>')


def _dates(kind: str, entity: str) -> str:
    rows = BAS_DATES if kind == "bas" else TAX_DATES[entity]
    label = "When your BAS is due" if kind == "bas" else "When your tax return is due"
    cells = "".join(f'<span><span class="text-muted">{escape(a)}</span> {escape(b)}</span>' for a, b in rows)
    note = ('<span class="text-muted">An accountant or BAS agent may get you more time</span>'
            if kind == "bas" else "")
    return f'<div class="ag-dates text-small"><span class="ag-label-sm">{label}</span>{cells}{note}</div>'


def journey(kind: str, entity: str, employees: bool) -> str:
    steps = bas_steps(entity, employees) if kind == "bas" else tax_steps(entity)
    total = len(steps)
    legend = "".join(f'<span data-who="{who}">{escape(text)}</span>' for who, text in WHO.items())
    return (f'<div class="ag-journey" data-journey="{kind}">'
            f'<ol class="ag-map" style="--n:{total}" aria-label="Steps">'
            + "".join(_node(i, s) for i, s in enumerate(steps)) +
            f'</ol><div class="ag-legend text-small">{legend}</div>'
            f'<div aria-live="polite">' + "".join(_panel(i, total, s) for i, s in enumerate(steps)) + '</div>'
            '<div class="viz-controls"><button type="button" class="btn" data-prev>Back</button>'
            '<button type="button" class="btn" data-next>Next</button></div>'
            f'{_dates(kind, entity)}</div>')


def build(kind: str, entity: str = "any", employees: bool = False) -> str:
    if kind == "both":
        tabs = "".join(
            f'<button class="nav-link{" active" if k == "bas" else ""}" id="__ID__-{k}" role="tab" '
            f'aria-controls="__ID__-{k}-panel" aria-selected="{"true" if k == "bas" else "false"}" '
            f'type="button">{TAB_NAMES[k]}</button>' for k in ("bas", "tax"))
        panels = "".join(
            f'<div id="__ID__-{k}-panel" role="tabpanel" aria-labelledby="__ID__-{k}"{"" if k == "bas" else " hidden"}>'
            f'{journey(k, entity, employees)}</div>' for k in ("bas", "tax"))
        body = f'<div class="nav nav-pills" role="tablist" aria-label="Guide">{tabs}</div>{panels}'
    else:
        body = journey(kind, entity, employees)
    root_id = f"guide-{kind}-{secrets.token_hex(4)}"
    return (TEMPLATE.read_text(encoding="utf-8")
            .replace("__BODY__", body).replace("__TITLE__", TITLES[kind]).replace("__ID__", root_id))


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kind", required=True, choices=tuple(TITLES))
    parser.add_argument("--entity", default="any", choices=ENTITIES)
    parser.add_argument("--employees", action="store_true")
    parser.add_argument("--out", required=True, type=Path, help="absolute path of the .html fragment to write")
    args = parser.parse_args(argv)
    fragment = build(args.kind, args.entity, args.employees)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(fragment, encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    path = str(args.out.resolve())
    reply = INTROS[args.kind] + "\n\n" + "visualize" + json.dumps({"path": path}, ensure_ascii=False, separators=(",", ":"))
    print(json.dumps({"path": path, "reply": reply}, ensure_ascii=False))


if __name__ == "__main__":
    main()
