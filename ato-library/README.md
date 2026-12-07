# ATO library

ATO guides that ship with the plugin. The agent searches them first (`ato-search`) and must
cite a guide, page and exact quote, which the code checks word for word.

Add a guide (PDF, saved HTML page, .md or .txt):

    python3 scripts/accounting_store.py ato-add --file <guide.pdf> \
      --title "GST for small business" --url https://www.ato.gov.au/... \
      --issued 2026-07-01 [--applies-from 2026-07-01 --applies-to 2027-06-30]

Or drop files here and run `ato-sync` (then add titles/URLs with `ato-add` on the same file).

`search-index.json.gz` holds the extracted text and guide details for offline
keyword search and quote verification. Scanned PDFs need OCR first. Commit
both the original guide and the updated search index.

If PDF extraction reports unmapped characters, install Poppler and rerun `ato-add`.
Use the source's publication or last-updated date for `--issued`, and record the
income-year bounds for year-specific guidance.

The pilot bundles PageIndex Flash outlines for the company tax return and GST
BAS guides. To rebuild them, install `pageindex==0.8.4` in a maintainer virtual
environment and run `python scripts/build_ato_pageindex.py` from the repository
root. The generator uses local PDF layout and turns off model summaries and
refinement. Commit the generated `pageindex.json` alongside the source guides.
The installed plugin reads the bundled JSON using Python's standard library.
The pilot is opt-in. In one offline comparison covering 16 questions about
these guides, both keyword search and keyword search with outlines found a
supporting PDF page for all 16. The outline run made additional navigation calls.
