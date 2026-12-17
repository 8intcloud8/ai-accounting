"""Short printed form of the status and report commands.

An agent pays for everything a command prints, and again on every later step of its
conversation. These commands print what the agent acts on (problems, open documents, open
BAS topics, labels, saved file paths); the full detail stays in the saved report, or in
the output of the same command with `--full`."""

from collections import Counter

COMMANDS = frozenset({"workflow-status", "prepare-bas", "tax-report"})
SETTLED_DOCUMENTS = frozenset({"recognised", "excluded"})
SETTLED_TOPICS = frozenset({"not_applicable", "review_completed"})
DOCUMENT_FIELDS = ("invoice_id", "role", "invoice_date", "contact", "total_cents", "status", "reason")
TOPIC_FIELDS = ("topic_id", "answer", "status", "next_action")
REASON_CHARS = 160
FULL_HINT = "Summary only. Rerun with --full for every document, BAS topic and GST evidence row."


def _short(text, limit=REASON_CHARS):
    text = text or ""
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _documents(documents):
    open_docs = [
        {**{k: d[k] for k in DOCUMENT_FIELDS if k in d}, "reason": _short(d.get("reason"))}
        for d in documents if d.get("status") not in SETTLED_DOCUMENTS
    ]
    return dict(Counter(d.get("status") for d in documents)), open_docs


def _applicability(assessment):
    rows = assessment.get("rows", [])
    open_rows = [{k: r[k] for k in TOPIC_FIELDS if k in r} for r in rows if r.get("status") not in SETTLED_TOPICS]
    summary = {k: assessment[k] for k in ("assessment_complete", "followup_tasks", "blockers") if k in assessment}
    return {**summary, "open": open_rows, "settled": len(rows) - len(open_rows)}


def compact(result):
    """A new, shorter copy of a status or report result. The input is not changed."""
    out = {k: v for k, v in result.items() if k not in ("documents", "bas_applicability", "gst_evidence")}
    if "documents" in result:
        out["document_counts"], out["documents"] = _documents(result["documents"])
    if isinstance(result.get("bas_applicability"), dict):
        out["bas_applicability"] = _applicability(result["bas_applicability"])
    if "gst_evidence" in result:
        out["gst_evidence_items"] = len(result["gst_evidence"])
    applicability = out.get("bas_applicability")
    if applicability and set(applicability.get("blockers", [])) <= set(result.get("blockers", [])):
        applicability.pop("blockers", None)  # The same text is in the top-level blockers.
    out["full_output"] = FULL_HINT
    return out
