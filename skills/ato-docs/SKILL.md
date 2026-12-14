---
name: ato-docs
description: "Answer Australian GST, BAS and income tax questions from the bundled ATO guides, with page references, before searching the web. Use for any question about deductions, GST credits, BAS labels or tax-return rules. Not for how to do a BAS or tax return, or its steps (\"how to do my bas\"): those go to how-to-do-bas-or-tax-return."
---

## Tell the user which skill is running

After loading these instructions and before doing this work, say in chat: “I’m using AI Accounting’s ATO Guidance skill.” Use this as the opening update for a direct request. Within a longer workflow, include it in the progress update for this step. Say it once per request when this skill is actually used. If a worker runs it, the coordinator gives the update.

## Shared case memory

When working in a selected accounting workspace, use `../manage-accounting/references/case-workflow.md` memory workflow to recall applicable entity/period facts before asking questions. Persist explicit new facts and corrections through its memory helper, read them back, and return evidence to the coordinator. Resolve conflicts with operational profile/allocation records through their owning skill; memory does not authorize posting or establish tax entitlement. If the coordinator is unavailable, disclose memory persistence as unavailable rather than claiming information was saved.

# ATO Docs

Provide current, cited ATO guidance applicable to the taxpayer and reporting period.

## ATO library first

For every Australian BAS or tax-return question about rules, labels, timing, or what to report, look up the bundled ATO library automatically. Use it for standalone questions and when another accounting skill needs guidance. Run the commands below via `../../scripts/ledger/accounting_store.py`. They need no workspace or `--db`.

1. Run `ato-outline --period-end YYYY-MM-DD` using the relevant BAS period or income year. For a relevant guide, add `--guide <sha256>` to get section titles and page ranges, and `--section <id>` when you need its subheadings. The PageIndex outline covers the GST BAS guide and the 2026 company tax return instructions.
2. If the outline doesn't cover the entity, period, or topic, use `ato-search "<2-6 essential terms>" --period-end YYYY-MM-DD` across the full library, including individual and sole-trader guides. Use quotes for a phrase or `OR` for synonyms. If the period is unclear, use an unfiltered keyword search to identify likely guidance and establish the applicable period before making year-specific claims.
3. Read the full supporting page with `ato-page --guide <sha256> --page <n>`, including adjacent pages if the rule continues. Cite the page text and check any warnings. Use current official ATO guidance online when the library cannot establish an applicable answer.

If you're unsure because the first result is vague, conflicting, or missing an exception, return to the PageIndex outline and open the likely section and its subheadings. Read the original pages for the rule and any exceptions. If the outline has no relevant guide, try alternate ATO wording in keyword search and open the matching guide pages. If the applicable rule or treatment is still uncertain or unverifiable after checking official sources, stop the affected tax step and alert the user immediately. State what could not be verified and what is needed to resume. Do not guess, save or post an unsupported treatment, or advance a dependent step.

`ato-guides` lists the full library. `ato-add` and `ato-sync` are maintainer commands.

When answering from the library, show the source as a link to the guide itself, not the web page: `[<guide title>, p.<n>](<link>)` using the `link` field from `ato-search`/`ato-page` (it opens the PDF at that page), then the exact quoted sentence on its own line, then the ATO address as "Source: <url>". If `link` is empty, name the guide and page without a link. Do not fetch the web page just to confirm a library answer; check the web only when a warning says the guide may be out of date.

Cite a library guide as `{"library":{"sha256":"<guide sha256>","page":<n>,"quote":"<exact sentence from that page>"}}`. Copy the quote from `ato-page`. With `--period-end`, search excludes guides outside their stated dates. If a source warning appears, open the official ATO guidance for the relevant period. For a GST proposal, cite the official page and access date after checking it. The ledger records the library citation as unverified if it has a source warning.

If the library has nothing applicable, or the guide is stale, research the web as below and mention the page as a candidate for the library in your report.

## Web research

**First substantive action (when the library has no answer):** Search the exact requested ATO topic using a concise query of 2–6 essential terms. Use an available official ATO documentation search and page-retrieval capability first; otherwise search the web restricted to `ato.gov.au`. Actually open or fetch the relevant official page before answering. Search snippets, unopened links and prior answers do not establish the rule.

## Establish applicability

Use facts already supplied. Establish the relevant income year or BAS period, claimant/entity (individual, sole trader, company, trust or partnership), and facts material to the requested treatment. For GST, establish registration, cash/non-cash basis and relevant evidence where they affect the answer. Ask only for missing facts that change the conclusion; explain conditional outcomes when useful.

Read the page's eligibility, exclusions, evidence requirements and applicable dates. Follow relevant linked guidance when the first page does not establish the answer. A current page may describe a different income year: verify historical or future-year applicability explicitly. Never carry a rate, threshold or method into another year without supporting guidance.

## Source and interpretation boundaries

- Prefer `www.ato.gov.au` guidance and `www.ato.gov.au/law/` rulings and determinations. Use official ATO educational material on `taxsuperandyou.gov.au` only when useful, following the primary ATO guidance for the conclusion. Confirm official provenance before using another host.
- Distinguish ATO public guidance, public rulings, practical compliance guidance, draft material and community discussion. Do not present a draft, community response or educational example as a binding ruling. Check ruling status, amendments, withdrawal and date of effect when relevant. Private rulings for other taxpayers do not establish this taxpayer's entitlement.
- If statutory wording is needed, read the relevant version on `legislation.gov.au` and identify it as legislation. Report unresolved conflicts or interpretation rather than silently choosing a favourable result.
- Use general tax topics in searches; keep client identifiers, private documents and account details out of search queries.
- Separate income-tax deductions, GST credits, timing and business-use allocation. Check who incurred or reimbursed the expense. Do not transfer employee or sole-trader methods automatically to company claims, infer GST from an invoice total, or turn a deduction into a GST credit without evidence.
- Informal notes and summaries are not sources. The bundled ATO library holds the official guides themselves; anything else must be verified on the official site. No embeddings or API key are needed.

## Answer with evidence

Answer the actual question first. Cite the library page (guide, page, exact quote) or the fetched web page (exact URL, heading or ruling paragraph) supporting each material tax conclusion. Identify the applicable year/period and distinguish sourced rules from their application to the supplied facts. For calculations show inputs, units, rate source, business portion and result; keep unsupported inputs provisional.

If a page is blocked, try another official page or official printable/PDF version. If the treatment still cannot be verified, use the stop-and-alert rule above.

When another accounting skill uses this research, pass back the conclusion, applicable entity/period, supporting URLs and sections, access date, and unresolved evidence. Research alone does not authorize ledger changes or lodgment. Save a research report only when the user or calling workflow requests one, using its selected workspace and report location.

## Passing input to commands

Commands that take `--request`, `--records`, `--rule`, `--confirmed` or `--approved` read JSON from stdin when given `-`. Pipe the JSON in (`... --request - <<'JSON'` … `JSON`) instead of writing request files: every file you write is shown to the user as an edited file. Send several documents in one call where a command accepts a list, for example `record-supporting` with `{"documents": [...]}`.
