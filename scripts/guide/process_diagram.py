"""Animated story of the BAS or tax return process, for beginners.

Writes an inline Visualize fragment (scenes that play like a short video, with
what the user does and the words to type) and prints JSON with the file path.
"""

import argparse
import html
import json
import secrets
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))  # plugin root holds the `scripts` package

from scripts.guide.process_scenes import (BAS_INTRO, BAS_SCENES, TAX_INTRO, TAX_SCENES,  # noqa: E402
                                          scene_html)
from scripts.guide.process_steps import (ATO_LOGIN, BAS_DATES, SKILL_OF, WHO,  # noqa: E402,F401
                                         bas_steps, tax_dates, tax_steps)

TEMPLATE = ROOT / "assets" / "process-diagram.html"


def attr(value):
    return html.escape(value, quote=True)


def bar_html(index, title, story, who="", you="", say=""):
    data = {"title": title, "story": story, "who": who, "you": you, "say": say}
    fields = " ".join(f'data-{k}="{attr(v)}"' for k, v in data.items() if v)
    return (f'<button type="button" class="pd-bar cursor-interaction" aria-label="{attr(title)}" '
            f'aria-current="false" {fields}><span></span></button>')


def dates_html(dates, label):
    cells = "".join(f'<div><span class="text-small text-muted">{html.escape(a)}</span>'
                    f'<span class="tabular-nums">{html.escape(b)}</span></div>' for a, b in dates)
    return f'<div class="pd-strip" aria-label="{attr(label)}">{cells}</div>'


def story(kind, entity, employees):
    """(intro scene, [(step, scene)]) for the chosen process."""
    if kind == "bas":
        return BAS_INTRO, [(s, BAS_SCENES[s["label"]]) for s in bas_steps(entity, employees)]
    return TAX_INTRO, [(s, TAX_SCENES[s["label"]]) for s in tax_steps(entity)]


def build(kind, entity, employees, set_up=False):
    if kind not in ("bas", "tax"):
        raise ValueError("kind must be bas or tax")
    if entity not in ATO_LOGIN:
        raise ValueError("entity must be any, sole-trader or company")
    intro, steps = story(kind, entity, employees)
    who = {"sole-trader": "sole trader", "company": "company", "any": "business"}[entity]
    if kind == "bas":
        title, subtitle = "How to do your BAS", f"Every quarter, for a GST-registered {who} · example figures"
        dates = dates_html(BAS_DATES, "Due dates")
    else:
        title, subtitle = "How to do your tax return", f"Once a year, for a {who} · example figures"
        dates = dates_html(tax_dates(entity), "Key dates")
    bars = [bar_html(0, "The idea", intro["narration"])]
    scenes = [scene_html(intro, 0)[0]]
    for n, (s, sc) in enumerate(steps, 1):
        bars.append(bar_html(n, f"Step {n} of {len(steps)} · {s['label']}", sc["narration"],
                             WHO[s["who"]], s["you"], s["say"] or ""))
        scenes.append(scene_html(sc, n)[0])
    fragment = (TEMPLATE.read_text(encoding="utf-8")
                .replace("__ID__", f"process-{kind}-{secrets.token_hex(4)}")
                .replace("__TITLE__", html.escape(title))
                .replace("__SUBTITLE__", html.escape(subtitle))
                .replace("__BARS__", "\n    ".join(bars))
                .replace("__SCENES__", "\n    ".join(scenes))
                .replace("__STRIP__", dates))
    return fragment, [s for s, _ in steps]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kind", required=True, choices=("bas", "tax"))
    parser.add_argument("--entity", default="any", choices=tuple(ATO_LOGIN))
    parser.add_argument("--employees", action="store_true")
    parser.add_argument("--out", required=True, type=Path, help="absolute path of the .html fragment to write")
    args = parser.parse_args(argv)
    fragment, _ = build(args.kind, args.entity, args.employees)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(fragment, encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps({"path": str(args.out.resolve())}, ensure_ascii=False))


if __name__ == "__main__":
    main()
