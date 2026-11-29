import json
import sqlite3
import unittest

from onecrew.ledger import content_hash
from onecrew.v2.tracking_activity_reviews import display_outcome, review_items


class TaskReviewsTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        self.db.execute("CREATE TABLE tasks(id TEXT PRIMARY KEY, project_id TEXT)")
        self.db.executemany("INSERT INTO tasks VALUES(?,?)", [("task", "p"), ("other", "p")])
        # The read-only wheel can open v1 data without shipping its conversation writer.
        self.db.executescript("""
            CREATE TABLE conversations(id TEXT PRIMARY KEY, project_id, current_solution);
            CREATE TABLE solutions(id TEXT PRIMARY KEY, conversation, revision, payload);
            CREATE TABLE consultations(id TEXT PRIMARY KEY, conversation, payload, state);
            CREATE TABLE solution_bindings(task_id, conversation, solution, revision, decision);
        """)
        for conversation, project in [("chat", "p"), ("foreign", "q")]:
            self.db.execute("INSERT INTO conversations VALUES(?,?,NULL)", (conversation, project))

    def add_review(self, name, detail, conversation="chat", status="completed", verdict="PASS"):
        solution = {"detail": detail}
        revision = content_hash(solution)
        self.db.execute("INSERT INTO solutions VALUES(?,?,?,?)",
                        (name, conversation, revision, json.dumps(solution)))
        self.db.execute("UPDATE conversations SET current_solution=? WHERE id=?", (name, conversation))
        request = {"solution": name, "revision": revision, "solution_content": solution,
                   "route": {"provider": "codex"}, "question": "private request"}
        state = {"status": status, "created_at": "2026-11-28T01:00:00Z",
                 "runner": {"started_at": "2026-11-28T01:01:00Z"},
                 "completed_at": "2026-11-28T01:02:00Z",
                 "output": {"verdict": verdict, "findings": "password=private-test-value",
                            "alternatives": "private raw output"}}
        self.db.execute("INSERT INTO consultations VALUES(?,?,?,?)",
                        ("consult-" + name, conversation, json.dumps(request), json.dumps(state)))
        return revision

    def items(self):
        return review_items(self.db, "task", "p")

    @staticmethod
    def packet(task="task", sha="a" * 64):
        return json.dumps({"task": task, "candidate_sha256": sha})

    def test_prose_outcome_keeps_original_verdict_and_findings(self):
        sentence = "PASS is a scoped review assessment, not approval, acceptance, or authorization to implement or deploy."
        findings = "PASS — candidate_sha256: " + "a" * 64 + ", on the supplied evidence."
        self.add_review("clock", self.packet(), verdict=sentence)
        self.db.execute("UPDATE consultations SET state=json_set(state,'$.output.findings',?)", (findings,))
        row = self.items()[0]
        self.assertEqual((row["verdict_code"], row["verdict"], row["detail"]), ("PASS", sentence, findings))

    def test_component_pass_cannot_stand_in_for_revision_verdict(self):
        unit = "PASS — unit tests only."
        for outcome in ("FAIL", "INCONCLUSIVE"):
            findings = unit + " Final verdict for this revision: " + outcome + "."
            with self.subTest(outcome=outcome):
                self.assertEqual(display_outcome(unit, findings), outcome)
                self.assertNotEqual(display_outcome("PASS", findings), "PASS")
                self.assertNotEqual(display_outcome("PASS — all criteria were met.",
                    "Unit suite green. Reviewer assessment for the entire candidate: " + outcome), "PASS")
        for findings in (unit, unit + " No decision for the revision yet.",
                         unit + " Final verdict: FAIL. Overall verdict: INCONCLUSIVE.",
                         unit + " Final verdict: FAIL. Overall verdict: PASS."):
            with self.subTest(findings=findings):
                self.assertIsNone(display_outcome(unit, findings))

    def test_prose_decisions_reject_mixed_conditional_or_unbound_labels(self):
        cases = [
            ("PASS — unit tests passed.", "PASS — unit tests passed. Review is still pending.", None),
            ("PASS", "All tests passed. Overall verdict: CHANGES REQUESTED.", "FAIL"),
            ("PASS", "Review is pending.", None),
            ("PASS — all acceptance criteria were met.", "", "PASS"),
            ("pass: all scoped checks passed.", "", "PASS"),
            ("PASS.", "", "PASS"),
            ("FAIL — some tests PASS", "PASS — unit tests", "FAIL"),
            ("INCONCLUSIVE: one check is PASS", "PASS — unit tests", "INCONCLUSIVE"),
            ("PASS — all checks passed.", "FAIL — wrong artifact", None),
            ("PASS — all checks passed.", "INCONCLUSIVE — missing evidence", None),
            ("PASS — all checks passed.", "PASS — smoke checks only. Overall verdict: INCONCLUSIVE.", None),
            ("PASS — smoke checks completed.", "PASS — expected outcome. Final verdict: FAIL.", None),
            ("PASS — all checks passed.", "The final verdict is FAIL.", None),
            ("PASS — rejected for this revision.", "PASS — preliminary checks only.", None),
            ("PASS", "FAIL — the reviewer rejected this candidate", None),
            ("PASS — " + "x" * 130 + ", final verdict: FAIL", "PASS — tests", None),
            ("PASS — " + "x" * 130 + ", final verdict: INCONCLUSIVE", "PASS — tests", None),
            ("PASS only if the check is repeated", "PASS", None),
            ("PASS — not yet confirmed", "PASS", None),
            ("PASS?", "PASS", None), ("NOT PASS", "PASS", None),
            ("BYPASS", "PASS", None), ("PASSIVE", "PASS", None),
            ("", "PASS — all tests passed", None),
        ]
        for verdict, findings, expected in cases:
            with self.subTest(verdict=verdict, findings=findings):
                self.assertEqual(display_outcome(verdict, findings), expected)

    def test_only_linked_selected_and_historical_review_results(self):
        self.add_review("ignored", self.packet("other"))
        self.add_review("foreign", self.packet(), "foreign")
        self.add_review("plain", "Review task by name")
        self.add_review("bad-sha", self.packet(sha="broken"))
        self.add_review("round1", self.packet(), verdict="FAIL")
        self.add_review("round2", self.packet(sha="b" * 64))
        rows = self.items()
        self.assertEqual([(r["candidate"], r["verdict"], r["stale"]) for r in rows],
                         [("b" * 64, "PASS", False), ("a" * 64, "FAIL", True)])
        for secret in ("private-test-value", "private raw output", "private request"):
            self.assertNotIn(secret, str(rows))
        self.assertEqual(review_items(self.db, "task", "q"), [])

    def test_pending_and_failed_requests_have_no_reviewer_outcome(self):
        for status in ("queued", "running", "waiting_input", "failed", "cancelled"):
            with self.subTest(status=status):
                self.add_review(status, self.packet(), status=status)
                row = self.items()[0]
                self.assertEqual(row["status"], status)
                self.assertNotIn("verdict", row)
                self.assertNotIn("detail", row)
                if status == "running":
                    self.assertEqual(row["at"], "2026-11-28T01:01:00Z")

    def test_native_binding_requires_matching_revision_and_consistent_packet(self):
        revision = self.add_review("native", "A solution described in prose")
        self.assertEqual(self.items(), [])
        self.db.execute("INSERT INTO solution_bindings VALUES(?,?,?,?,?)",
                        ("task", "chat", "native", revision, "decision"))
        self.assertEqual(self.items()[0]["solution_revision"], revision)
        self.assertIsNone(self.items()[0]["candidate"])
        self.db.execute("UPDATE consultations SET payload=json_set(payload,'$.solution_content.detail','new')")
        self.assertEqual(self.items(), [])

    def test_conflicting_task_or_malformed_document_is_not_projected(self):
        revision = self.add_review("wrong-task", self.packet("other"))
        self.db.execute("INSERT INTO solution_bindings VALUES(?,?,?,?,?)",
                        ("task", "chat", "wrong-task", revision, "decision"))
        self.assertEqual(self.items(), [])
        self.add_review("ok", self.packet())
        self.db.execute("UPDATE consultations SET payload='{' WHERE id='consult-wrong-task'")
        self.assertEqual([r["consultation_id"] for r in self.items()], ["consult-ok"])
