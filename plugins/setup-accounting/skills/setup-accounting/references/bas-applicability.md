# BAS applicability review

Use this when preparing a BAS period. It identifies required work; it does not calculate tax or complete the annual return. Read the saved profile, source inventory, period records and previously confirmed answers first. Confirm actual ATO activity-statement obligations rather than deriving them from GST registration or the absence of bank payments.

1. Run `<helper> --db <workspace>/db/accounting.db bas-applicability --start YYYY-MM-DD --end YYYY-MM-DD`. It saves a versioned CSV and returns each question, current answer, evidence and follow-up action. Open saved_csv using review-table in the Codex browser panel.
2. Read `registrations` in the result: sections answered no for the business are already not applicable; never ask them again. If `registrations` are all unknown (older workspace), ask the setup-accounting "Which BAS sections apply" question once and save it with `save-bas-registrations`. For PAYG instalments answered yes, ask: "What PAYG instalment amount did the ATO give you for this quarter? It is on your BAS in ATO Online services or myGov, or on your instalment notice." Never ask for the "ATO prefill". Ask the remaining missing questions in small meaningful groups: applicable ATO obligations, exceptional transactions, then supporting records. Reuse facts already explicitly confirmed for this business and period. Do not ask sixteen unrelated questions at once. A statement showing which sections apply can support several answers together; read it first.
3. Save only answered topics through `save-bas-applicability --request <JSON>`. Payload: business_id, start, end, answers. Each answer includes topic, answer (yes/no/unknown), evidence (actual source or user confirmation) and provenance (user_confirmed/source_verified/unknown). A definite answer needs confirmed provenance. No transaction found is not proof of no obligation. Never mass-fill no to clear blockers.
4. Obligation topics: payg_withholding, payg_instalments, fbt_instalments, wine_tax, luxury_car_tax, fuel_tax_credits, deferred_import_gst. Event topics: vehicle_events, capital_events, overseas_purchases, insurance_events, finance_agreements, owner_loans, grants, payroll_terminations, cash_activity.
5. Explain results: no means no task identified from that confirmed answer; unknown requires an answer; yes creates a specific review task and owning skill. Applicable additional tax calculations remain outside this version's GST-only engine and block readiness. Transaction-event reviews can be completed using the evidence-backed workflow below. Additional BAS obligation calculations remain unsupported and cannot be cleared with this command. A saved yes, generic checkpoint or correction request is not completed work.
6. Imported period evidence/profile/scope changes make existing answers stale. Recheck the saved answers against new evidence; reuse their context and ask only unresolved questions. Another reporting period starts with unanswered scope questions. Answers are append-only and corrections retain history.
7. Regenerate/export after saving answers and show the updated table plus a short pending list. Assessment complete means all answers known/current; follow-up tasks may still block BAS preparation. Never equate it to ready for lodgement.

## Work it out before asking

Never ask the user for a figure the saved records can produce. First compute it from bank transactions, invoices and documents in the workspace, then show the result with its workings and ask the user to confirm or correct it. Ask an open question only when nothing in the records supports a figure, and then name the exact document needed.

Payroll (W1/W2): find wage payments by bank description, payee and pattern, and look for payslips, payroll or STP reports under `documents/`. If they exist, total gross wages (W1) and tax withheld (W2) from them. Save them with `save-payg-withholding --request <JSON>`: `{"start","end","evidence","runs":[{"pay_date","employee","gross_cents","withheld_cents","net_cents","transaction_ids":[bank ids paying the net],"evidence":"payslip file"}],"w3_cents":0,"w4_cents":0,"stp":{"w1_cents","w2_cents","source"}}`. Net pay must equal the linked bank payments. W4 is tax withheld (47%) from suppliers who gave no ABN. Add `stp` from the ATO pre-fill or STP report when available; a mismatch blocks the BAS. Saving pay runs completes the payg_withholding review. With bank payments only, use gross = net, withheld 0 and say so. If only net bank payments exist, total them per pay run and propose: "Net wages paid $X across N payments. No withholding records found, so W1 cannot be confirmed above $X and W2 is $0 on the evidence." Flag that a company paying wages without withholding needs review (PAYG withholding, STP, super guarantee). The user confirms or supplies the payroll report; never ask for the totals blank.

PAYG instalments (T labels, 5A/5B): read the period's figures from the ATO instalment notice or prefilled BAS (ATO Online services or myGov); never guess the ATO amount or rate. Save them with `save-payg-instalment --request <JSON>`. Option 1: `{"start","end","option":"amount","t7_cents","evidence":"ATO instalment notice"}`. Option 2: `{"start","end","option":"rate","t2_percent":"1.7","evidence"}`; T1 is worked out from the income accounts in the books (net of GST), or pass `t1_cents` with `t1_evidence` when investment income outside the books must be added. Only on the user's request to vary: add `t8_cents` and `t9_cents` (option 1) or `t3_percent` (option 2), plus the `t4_reason` code; a 5B credit (`credit_5b_cents`, `credit_evidence`) is only for a negative varied amount or a lower varied rate. 5A goes into 8A and 5B into 8B. If the business is registered for instalments and nothing is saved, the BAS is blocked.

Example for a user-confirmed fact only:

```json
{"business_id":"example","start":"2026-07-01","end":"2026-09-30","answers":[{"topic":"vehicle_events","answer":"no","evidence":"User confirmed no vehicle acquisitions/disposals/trade-ins in this period","provenance":"user_confirmed"}]}
```

Current references (checked 26 October 2026):
- https://business.gov.au/finance/tax/business-activity-statement — sections depend on registrations and reporting period.
- https://www.ato.gov.au/businesses-and-organisations/income-deductions-and-concessions/payg-instalments — notified amount/rate methods.
- https://smallbusiness.taxsuperandyou.gov.au/paying-workers/withholding-amounts — withholding evidence/reporting.
- https://www.ato.gov.au/api/public/content/0-5cfa3e60-d95b-41aa-9be1-cea62009de33 — deferred import GST context.

Refresh applicable tax guidance before final treatment. The accountant's checklist guides operational completeness; it does not establish entitlement or current rates.

## Complete a transaction-event review

Route to its owning skill, inspect actual documents and apply any necessary classifications, journals or reconciliations through existing audited helpers first. Resolve the specific next_action, explain the treatment and obtain explicit user confirmation of this completed review. Do not invent confirmation or a reviewer identity. A saved file is supporting evidence, not proof that accounting treatment is correct.

Call `complete-bas-task --request review.json` with business_id, start, end, topic, reviewer (actual person confirming review), conclusion (specific treatment, entries/reconciliations and rationale), confirmed: true, and evidence_files (1–30 paths inside this workspace). Preserve original source documents and save review workpapers under output/YYYY-MM-DD. Files must exist, be nonempty and at most 12 MB each. Prefer original source evidence plus the reviewed workpaper; do not create a placeholder solely to satisfy validation.

This supports the nine transaction-event topics only. A current yes answer is required. Completion is append-only, audited, bound to that exact answer, evidence hashes and accounting state. Editing/deleting evidence, changing entries/reconciliations or replacing the answer requires another review. Regenerate bas-applicability, open its saved CSV in review-table and show what remains blocked. Completed scope review clears only that scope blocker, never other accounting/GST checks. The seven additional BAS obligation calculations remain blocked pending implementation; never change an applicable answer to no to bypass them.

Example shape (replace with actual confirmed facts):
```json
{"business_id":"example","start":"2026-07-01","end":"2026-09-30","topic":"capital_events","reviewer":"Actual reviewer","conclusion":"Document the reviewed treatment and posted entry references","confirmed":true,"evidence_files":["documents/source.pdf","output/2026-10-26/capital-review.csv"]}
```
