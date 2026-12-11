"""The push plan turns coded bank lines into Xero bank transactions, once each."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.ledger.accounting_store import connect, import_approved  # noqa: E402
from contextlib import closing  # noqa: E402
from scripts.ledger.product_store import audit, post_journal, setup  # noqa: E402
from scripts.ledger import transaction_edits  # noqa: E402
from scripts.xero import xero_push  # noqa: E402

SOURCE = {"url": "https://www.ato.gov.au/businesses-and-organisations/gst-excise-and-indirect-taxes/gst",
          "section": "GST", "accessed": "2026-11-12"}


def journal(tid, day, lines, label, gross, gst):
    return {"date": day, "reference": f"j{tid}", "description": f"j{tid}", "transaction_id": tid, "lines": lines,
            "gst": {"label": label, "gross_cents": gross, "gst_cents": gst, "status": "reviewed",
                    "attribution_date": day, "evidence": "Invoice", "source": SOURCE}}


class XeroPushTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.db = root / "db/accounting.db"
        setup(self.db, {"business_id": "example", "legal_name": "Example", "entity_type": "sole_trader",
                        "gst_registered": True, "gst_basis": "cash"}, connect)
        for account, rows in (("business", [
                {"date": "01/07/2026", "description": "TELSTRA", "debit": "55.00"},
                {"date": "02/07/2026", "description": "CLIENT PAYMENT", "credit": "1100.00"},
                {"date": "03/07/2026", "description": "OPTUS SHARED", "debit": "55.00"}]),
                ("card", [{"date": "04/07/2026", "description": "TELSTRA", "debit": "55.00"}])):
            source = root / f"{account}.csv"
            source.write_text(account)
            import_approved(self.db, source, account, {"decision": "approved", "rows": rows})
        post_journal(self.db, journal(1, "2026-07-01", [
            {"account": "489", "debit_cents": 5000}, {"account": "820", "debit_cents": 500},
            {"account": "090", "credit_cents": 5500}], "purchase", 5500, 500), connect)
        post_journal(self.db, journal(2, "2026-07-02", [
            {"account": "090", "debit_cents": 110000}, {"account": "200", "credit_cents": 100000},
            {"account": "820", "credit_cents": 10000}], "sale", 110000, 10000), connect)
        post_journal(self.db, journal(3, "2026-07-03", [  # half business, half private
            {"account": "489", "debit_cents": 2500}, {"account": "820", "debit_cents": 250},
            {"account": "880", "debit_cents": 2750}, {"account": "090", "credit_cents": 5500}],
            "purchase", 2750, 250), connect)
        post_journal(self.db, journal(4, "2026-07-04", [
            {"account": "489", "debit_cents": 5000}, {"account": "820", "debit_cents": 500},
            {"account": "090", "credit_cents": 5500}], "purchase", 5500, 500), connect)
        xero_push.link_bank(self.db, {"account": "business", "xero_account_id": "xero-bank-1"}, connect)

    def tearDown(self):
        self.temp.cleanup()

    def plan(self):
        return xero_push.plan(self.db, "2026-07-01", "2026-09-30", connect)

    def test_plan_in_xero_terms_and_only_linked_accounts(self):
        plan = self.plan()
        self.assertEqual(plan["unlinked_bank_accounts"], ["card"])
        by_ref = {i["reference"]: i for i in plan["ready"]}
        self.assertEqual(sorted(by_ref), ["AIA-1 j1", "AIA-2 j2", "AIA-3 j3"])
        self.assertEqual((by_ref["AIA-1 j1"]["type"], by_ref["AIA-1 j1"]["bankAccountId"]), ("SPEND", "xero-bank-1"))
        self.assertEqual(by_ref["AIA-1 j1"]["lineItems"], [{"description": "TELSTRA", "quantity": 1, "unitAmount": 50.0,
                                                      "accountCode": "489", "taxType": "INPUT"}])
        self.assertEqual(by_ref["AIA-2 j2"]["type"], "RECEIVE")
        self.assertEqual(by_ref["AIA-2 j2"]["lineItems"][0]["taxType"], "OUTPUT")
        shared = {l["accountCode"]: l["taxType"] for l in by_ref["AIA-3 j3"]["lineItems"]}
        self.assertEqual(shared, {"489": "INPUT", "880": "BASEXCLUDED"})

    def test_pushed_items_are_not_planned_again(self):
        first = self.plan()["ready"][0]
        self.send(first, "abc")
        self.assertNotIn(first["transaction_id"], [i["transaction_id"] for i in self.plan()["ready"]])

    def send(self, item, xero_id):
        claims = xero_push.mark_sending(self.db, {"transaction_ids": [item["transaction_id"]]}, connect)["claims"]
        xero_push.mark_pushed(self.db, {"pushed": [{"transaction_id": item["transaction_id"],
                                                    "journal_id": item["journal_id"], "xero_id": xero_id,
                                                    "claim": claims[str(item["transaction_id"])]}]}, connect)

    def test_only_one_run_can_claim_a_line_for_sending(self):
        import threading
        barrier, won, lost = threading.Barrier(6), [], []

        def claim():
            barrier.wait()
            try:
                won.append(xero_push.mark_sending(self.db, {"transaction_ids": [1]}, connect))
            except ValueError as error:
                lost.append(str(error))
        threads = [threading.Thread(target=claim) for _ in range(6)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len(won), 1)
        self.assertEqual(len(lost), 5)
        self.assertIn("already being sent", lost[0])

    def test_unconfirmed_retry_needs_the_claim_and_only_one_retry_wins(self):
        xero_push.mark_sending(self.db, {"transaction_ids": [1]}, connect)
        with self.assertRaisesRegex(ValueError, "already being sent"):
            xero_push.mark_sending(self.db, {"transaction_ids": [1]}, connect)
        old = self.plan()["unconfirmed"][0]["claim"]
        retry = {"transaction_ids": [1], "retry_claims": {"1": old}}
        with self.assertRaisesRegex(ValueError, "minutes old"):
            xero_push.mark_sending(self.db, retry, connect)  # the first send may still be in flight
        self.age_claims()
        new = xero_push.mark_sending(self.db, retry, connect)["claims"]["1"]
        self.assertNotEqual(new, old)
        with self.assertRaisesRegex(ValueError, "already being sent"):
            xero_push.mark_sending(self.db, retry, connect)  # a second run holding the same old claim loses

    def age_claims(self):
        with closing(connect(self.db)) as db, db:
            db.execute("UPDATE xero_sync SET updated_at=datetime('now','-1 hour')")

    def add_line(self, day, text, credit, journal_lines, label, gross, gst):
        source = Path(self.temp.name) / f"{text}.csv"
        source.write_text(text)
        import_approved(self.db, source, "business", {"decision": "approved", "rows": [
            {"date": day, "description": text, "credit": credit}]})
        with closing(connect(self.db)) as db:
            tid = db.execute("SELECT id FROM transactions WHERE description=?", (text,)).fetchone()[0]
        iso = "-".join(reversed(day.split("/")))
        post_journal(self.db, journal(tid, iso, journal_lines, label, gross, gst), connect)
        return tid

    def test_gst_free_sale_keeps_its_gst_free_code(self):
        tid = self.add_line("06/07/2026", "EXPORT CLIENT", "300.00", [
            {"account": "090", "debit_cents": 30000}, {"account": "200", "credit_cents": 30000}], "sale", 30000, 0)
        sale = next(i for i in self.plan()["ready"] if i["transaction_id"] == tid)
        self.assertEqual(sale["lineItems"][0]["taxType"], "EXEMPTOUTPUT")

    def test_recovered_send_is_recorded_as_the_coding_sent_so_a_recode_still_updates(self):
        first = next(i for i in self.plan()["ready"] if i["transaction_id"] == 1)
        sent = xero_push.mark_sending(self.db, {"transaction_ids": [1]}, connect)
        self.assertEqual(sent["journals"]["1"], first["journal_id"])
        # Xero created it, the acknowledgement was lost, then the user recoded the line.
        transaction_edits.apply(self.db, [{"transaction_id": 1, "account": "429"}], connect, audit, post_journal)
        lost = next(i for i in self.plan()["update"] + self.plan()["unconfirmed"] if i["transaction_id"] == 1)
        self.assertEqual(lost["sent_journal_id"], first["journal_id"])
        with self.assertRaisesRegex(ValueError, "record that journal"):
            xero_push.mark_pushed(self.db, {"pushed": [{"transaction_id": 1, "journal_id": lost["journal_id"],
                                                        "xero_id": "found", "claim": lost["claim"]}]}, connect)
        xero_push.mark_pushed(self.db, {"pushed": [{"transaction_id": 1, "journal_id": lost["sent_journal_id"],
                                                    "xero_id": "found", "claim": lost["claim"]}]}, connect)
        update = next(i for i in self.plan()["update"] if i["transaction_id"] == 1)
        self.assertEqual((update["bankTransactionId"], update["lineItems"][0]["accountCode"]), ("found", "429"))

    def test_only_the_claim_holder_can_record_the_send(self):
        first = next(i for i in self.plan()["ready"] if i["transaction_id"] == 1)
        xero_push.mark_sending(self.db, {"transaction_ids": [1]}, connect)
        with self.assertRaisesRegex(ValueError, "claim"):
            xero_push.mark_pushed(self.db, {"pushed": [{"transaction_id": 1, "journal_id": first["journal_id"],
                                                        "xero_id": "x", "claim": "someone-else"}]}, connect)

    def test_recoded_line_updates_the_xero_record_instead_of_a_new_one(self):
        first = next(i for i in self.plan()["ready"] if i["transaction_id"] == 1)
        self.send(first, "xero-tx-1")
        result = transaction_edits.apply(self.db, [{"transaction_id": 1, "account": "429"}], connect, audit,
                                         post_journal)
        self.assertEqual(len(result["saved"]), 1)
        plan = self.plan()
        self.assertNotIn(1, [i["transaction_id"] for i in plan["ready"]])
        update = next(i for i in plan["update"] if i["transaction_id"] == 1)
        self.assertEqual(update["bankTransactionId"], "xero-tx-1")
        self.assertEqual(update["lineItems"][0]["accountCode"], "429")
        self.send(update, "xero-tx-1")
        self.assertEqual(self.plan()["update"], [])

    def test_unconfirmed_send_is_checked_in_xero_before_sending_again(self):
        first = next(i for i in self.plan()["ready"] if i["transaction_id"] == 1)
        xero_push.mark_sending(self.db, {"transaction_ids": [1]}, connect)  # then the run stopped
        plan = self.plan()
        self.assertNotIn(1, [i["transaction_id"] for i in plan["ready"]])
        self.assertEqual([i["transaction_id"] for i in plan["unconfirmed"]], [1])
        self.assertIn("AIA-1", plan["unconfirmed"][0]["reference"])
        xero_push.mark_pushed(self.db, {"pushed": [{"transaction_id": 1, "journal_id": first["journal_id"],
                                                    "xero_id": "found-in-xero",
                                                    "claim": plan["unconfirmed"][0]["claim"]}]}, connect)
        self.assertEqual(self.plan()["unconfirmed"], [])

    def test_line_with_nothing_for_xero_or_wrong_total_is_held(self):
        source = Path(self.temp.name) / "settle.csv"
        source.write_text("settlement")
        import_approved(self.db, source, "business", {"decision": "approved", "rows": [
            {"date": "05/07/2026", "description": "ATO GST", "debit": "50.00"}]})
        with closing(connect(self.db)) as db:
            tid = db.execute("SELECT id FROM transactions WHERE description='ATO GST'").fetchone()[0]
        post_journal(self.db, {"date": "2026-07-05", "reference": "settle", "description": "GST paid",
                               "transaction_id": tid, "lines": [{"account": "820", "debit_cents": 5000},
                                                                {"account": "090", "credit_cents": 5000}],
                               "gst": {"label": "settlement", "gross_cents": 0, "gst_cents": 0,
                                       "status": "reviewed", "attribution_date": "2026-07-05",
                                       "evidence": "ATO statement", "source": SOURCE}},
                     connect)
        plan = self.plan()
        self.assertNotIn(tid, [i["transaction_id"] for i in plan["ready"]])
        self.assertIn(tid, [h["transaction_id"] for h in plan["held"]])

    def test_old_per_journal_pushes_still_count_after_a_recode(self):
        first = next(i for i in self.plan()["ready"] if i["transaction_id"] == 1)
        with closing(connect(self.db)) as db, db:
            db.execute("INSERT INTO xero_pushes(journal_id,xero_id) VALUES(?,?)", (first["journal_id"], "old-1"))
        transaction_edits.apply(self.db, [{"transaction_id": 1, "account": "429"}], connect, audit, post_journal)
        plan = self.plan()
        self.assertNotIn(1, [i["transaction_id"] for i in plan["ready"]])
        self.assertEqual([(i["transaction_id"], i["bankTransactionId"]) for i in plan["update"]], [(1, "old-1")])

    def test_gst_xero_cannot_reproduce_is_held(self):
        self.assertEqual(xero_push.tenth(1125), 113)
        self.assertEqual(xero_push.tenth(-1125), -113)


if __name__ == "__main__":
    unittest.main()
