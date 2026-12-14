"""Generate the local AI Accounting user guide for a BAS, a tax return, or both."""
import argparse
import json
import secrets
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[2] / "assets"
TITLES = {"bas": "Use AI Accounting for your BAS",
          "tax": "Use AI Accounting for your tax return",
          "both": "Use AI Accounting for your BAS and tax return"}
HANDOFF = {"sole-trader": "Use the business figures in your individual return.",
           "company": "Use the reviewed business figures to prepare the company return.",
           "any": "A sole trader uses the business figures in their individual return. A company uses them for its company return."}


def build(kind, entity, employees):
    sections = []
    for path in (("bas", "tax") if kind == "both" else (kind,)):
        section = (ASSETS / f"accounting-guide-{path}.html").read_text(encoding="utf-8")
        payroll = "<p>Also attach the payroll reports for wages and tax withheld for this period.</p>" if employees else ""
        sections.append(section.replace("__PAYROLL__", payroll).replace("__HANDOFF__", HANDOFF[entity]))
    template = (ASSETS / "accounting-user-guide.html").read_text(encoding="utf-8")
    return (template.replace("__ID__", f"process-{kind}-{secrets.token_hex(4)}")
            .replace("__TITLE__", TITLES[kind]).replace("__PATHS__", "\n".join(sections)))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kind", required=True, choices=tuple(TITLES))
    parser.add_argument("--entity", default="any", choices=tuple(HANDOFF))
    parser.add_argument("--employees", action="store_true")
    parser.add_argument("--out", required=True, type=Path, help="absolute path of the .html fragment to write")
    args = parser.parse_args(argv)
    fragment = build(args.kind, args.entity, args.employees)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(fragment, encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps({"path": str(args.out.resolve())}, ensure_ascii=False))


if __name__ == "__main__":
    main()
