"""Regenerate the bundled ATO pilot outlines with PageIndex Flash 0.8.4."""

import hashlib
import json

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # plugin root holds the `scripts` package

from scripts.ato import ato_library

PILOT_FILES = (
    "company-tax-return-instructions-2026.pdf",
    "completing_your_bas_for_gst_Web_98e0ef06-57b7-4811-a119-5236f1676a3c.pdf",
)


def clean_sections(sections):
    for section in sections:
        section["title"] = section["title"].replace("\0", " ").strip()
        clean_sections(section.get("nodes", []))


def main():
    from pageindex.flash import page_index_flash

    folder = ato_library.library_dir()
    guides = {guide["file"]: guide for guide in ato_library.load()}
    outlines = {}
    for filename in PILOT_FILES:
        guide = guides[filename]
        path = folder / filename
        if hashlib.sha256(path.read_bytes()).hexdigest() != guide["sha256"]:
            raise ValueError(f"{filename} does not match the ATO search index. Update the library first.")
        result = page_index_flash(path, summary=False, optimize=False)
        if result["toc_source"] in {"pages", "unreadable"} or not result["structure"]:
            raise ValueError(f"No section hierarchy found in {filename}")
        clean_sections(result["structure"])
        outlines[guide["sha256"]] = result["structure"]

    target = folder / ato_library.OUTLINES
    target.write_text(json.dumps(outlines, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
