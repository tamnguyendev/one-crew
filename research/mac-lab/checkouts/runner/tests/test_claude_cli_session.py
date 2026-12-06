"""The host may submit a plan, but only an approval of the reviewed bytes may start work."""

import contextlib
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock
from uuid import uuid4

from onecrew.v2 import cli_session as flow


class ClaudeCliSession(TestCase):
    def setUp(self):
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        temp = Path(self.stack.enter_context(TemporaryDirectory())).resolve()
        self.stack.enter_context(mock.patch.object(flow, "ROOT", temp / "ledger"))
        self.db = self.stack.enter_context(contextlib.closing(flow.database()))
        self.project = temp / "project"
        self.project.mkdir()
        self.key = (str(uuid4()), str(self.project))
        self.file = self.project / "note.txt"
        self.file.write_text("six cartons")
        self.launch = self.stack.enter_context(mock.patch.object(flow, "launch"))
        self.data = dict(
            goal="Count cartons",
            lead="Use the source",
            inputs=["note.txt"],
            agents=[
                dict(name="reader", assignment="Read note.txt", inputs=["note.txt"])
            ],
        )

    def submit(self):
        return flow.handle(self.db, self.key, "propose", self.data)

    def advise(self, revision, verdict="PASS"):
        with mock.patch.object(
            flow.team_transport,
            "call",
            return_value=dict(
                answer=flow.encode(dict(verdict=verdict, note="Avis indépendant"))
            ),
        ):
            flow.child(self.db, self.key, revision, "advisor")

    def act(self, verb, record):
        return flow.handle(self.db, self.key, verb, dict(digest=record["digest"]))

    def test_revision_and_session_bound_approval_starts_exactly_once(self):
        first = self.submit()
        with self.assertRaises(ValueError):
            self.act("approve", first)
        self.advise(1, "REVISE")
        with self.assertRaises(ValueError):
            self.act("approve", first)
        self.data["lead"] += " and cite the source"
        second = self.submit()
        self.advise(2)
        with self.assertRaises(ValueError):
            self.act("approve", first)
        for other in [(str(uuid4()), self.key[1]), (self.key[0], "/elsewhere")]:
            with self.assertRaises(ValueError):
                flow.handle(self.db, other, "approve", dict(digest=second["digest"]))
        self.act("approve", second)
        self.act("approve", second)
        self.assertEqual(
            [c.args[-1] for c in self.launch.call_args_list],
            ["advisor", "advisor", "worker"],
        )
        copied = flow.ROOT / self.key[0] / second["digest"]
        self.assertEqual((copied / "CLAUDE.md").read_text(), self.data["lead"])
        self.assertIn(
            "Read note.txt", (copied / ".claude/agents/reader.md").read_text()
        )
        with self.assertRaises(ValueError):
            self.act("accept", second)

    def test_wording_edit_preserves_handoffs_and_requires_review_of_current_report(self):
        plan = self.submit()
        self.advise(1)
        self.act("approve", plan)
        with self.db:
            flow.update(self.db, self.key, 1, "approved", "complete", report="37 đạt, 10 cần kiểm lại. Không trùng.")
            flow.event(self.db, self.key, 1, "reply", "reader", "37 đạt")
        previous = flow.show(self.db, self.key)
        edit = dict(digest=plan["digest"], report_digest=previous["report_digest"], request="Sửa câu về mã", old="Không trùng.", new="Chưa thể kiểm tra trùng mã.")
        for invalid in ("", "đạt 123"):
            with self.assertRaises(ValueError):
                flow.handle(self.db, self.key, "edit-report", dict(edit, old=invalid))
        revised = flow.handle(self.db, self.key, "edit-report", edit)
        self.assertEqual(revised["report"], "37 đạt, 10 cần kiểm lại. Chưa thể kiểm tra trùng mã.")
        self.assertEqual((revised["rev"], revised["phase"]), (1, "complete"))
        self.assertEqual(revised["events"][:-1], previous["events"])
        self.assertEqual(revised["events"][-1]["kind"], "report-edit")
        with self.assertRaises(ValueError):
            flow.handle(self.db, self.key, "edit-report", edit)
        for stale in (dict(digest=plan["digest"]), edit):
            with self.assertRaises(ValueError):
                flow.handle(self.db, self.key, "accept", stale)
        latest = dict(edit, report_digest=revised["report_digest"])
        accepted = flow.handle(self.db, self.key, "accept", latest)
        self.assertEqual(accepted["phase"], "accepted")
        with self.assertRaises(ValueError):
            flow.handle(self.db, self.key, "edit-report", latest)
        self.assertEqual(self.launch.call_count, 2)

    def test_chat_handoff_is_bound_to_the_final_text_across_approval_and_reopen(self):
        plan = self.submit()
        self.advise(1)
        self.act("approve", plan)
        ref = dict(digest=plan["digest"], report_digest=hashlib.sha256(b"37").hexdigest())
        with self.assertRaises(ValueError):
            flow.handle(self.db, self.key, "chat-claim", ref)
        with self.db:
            flow.update(self.db, self.key, 1, "approved", "complete", report="37")
        with contextlib.closing(flow.database()) as reopened:
            def chat(verb):
                return flow.handle(reopened, self.key, verb, ref)
            self.assertTrue(chat("chat-claim")["chat_claimed"])
            self.assertFalse(flow.handle(self.db, self.key, "chat-claim", ref)["chat_claimed"])
            chat("chat-refused")
            self.assertTrue(chat("chat-claim")["chat_claimed"])
            self.assertEqual(chat("chat-queued")["chat_result"], "queued")
            self.assertEqual(chat("accept")["phase"], "accepted")
            self.assertFalse(chat("chat-claim")["chat_claimed"])
            self.assertEqual(self.launch.call_count, 2)

    def test_approval_preview_shows_the_budget_bound_to_this_revision(self):
        self.data.update(outcome="Tổng số kiện trên phiếu.")
        self.data["goal"] += " Check https://example.org."
        first = self.submit()
        budget = first["budget"]
        self.assertEqual(first["plan"]["outcome"], self.data["outcome"])
        self.assertEqual(first["plan"]["budget"], budget)
        self.assertEqual((budget["turns_per_agent"], budget["lead_turns"]), (12, 1))
        self.assertEqual(budget["agent_runs"], len(first["plan"]["agents"]))
        self.assertEqual(first["digest"], hashlib.sha256(
            flow.encode([self.key, first["rev"], first["goal"], first["plan"]]).encode()).hexdigest())

    def test_existing_reviewed_plan_shows_actual_limits_without_changing_reviewed_bytes(self):
        first = self.submit()
        plan = first["plan"].copy()
        del plan["budget"]
        old_digest = hashlib.sha256(flow.encode([self.key, first["rev"], first["goal"], plan]).encode()).hexdigest()
        with self.db:
            self.db.execute("UPDATE jobs SET plan=?,digest=? WHERE sid=? AND cwd=?",
                            (flow.encode(plan), old_digest, *self.key))
        old = flow.show(self.db, self.key)
        self.assertEqual(old["plan"], plan)
        self.assertEqual(old["digest"], old_digest)
        self.assertEqual(old["budget"], flow.sandbox_budget(self.data["goal"], 1))
        self.assertEqual(old["budget"]["turns_per_agent"], 1)

    def test_changed_input_fails_before_docker(self):
        plan = self.submit()
        self.advise(1)
        self.act("approve", plan)
        self.file.write_text("seven cartons")
        with mock.patch.object(flow, "command") as docker, self.assertRaisesRegex(
            ValueError, "Tệp đã đổi"
        ):
            flow.child(self.db, self.key, 1, "worker")
        docker.assert_not_called()
        self.assertEqual(flow.show(self.db, self.key)["phase"], "failed")

    def test_auth_recovery_requires_explicit_retry_and_preserves_review(self):
        plan = self.submit()
        self.advise(1)
        self.act("approve", plan)
        with mock.patch.object(
            flow, "sandbox", side_effect=flow.SandboxLoginRequired(flow.LOGIN_HELP)
        ):
            flow.child(self.db, self.key, 1, "worker")
        self.assertEqual(flow.show(self.db, self.key)["phase"], "login")
        self.assertEqual(self.launch.call_count, 2)
        self.act("retry", plan)
        with self.assertRaises(ValueError):
            self.act("retry", plan)
        self.assertEqual(self.launch.call_count, 3)
        self.assertEqual(flow.show(self.db, self.key)["digest"], plan["digest"])

    def test_role_may_only_receive_listed_inputs(self):
        self.data["agents"][0]["inputs"] = ["unlisted.txt"]
        with self.assertRaises(ValueError):
            self.submit()
        self.launch.assert_not_called()

    def test_interrupted_launch_is_visible_and_never_replayed_from_show(self):
        self.submit()
        with self.db:
            self.db.execute("UPDATE workers SET created=0")
        self.assertEqual(flow.show(self.db, self.key)["phase"], "failed")
        self.assertEqual(self.launch.call_count, 1)

    def test_api_is_revision_bound_and_inherited_only_for_an_explicit_retry(self):
        plan = self.submit()
        with self.assertRaises(ValueError):
            self.act("approve-api", plan)
        self.advise(1)
        self.assertEqual(flow.show(self.db, self.key)["auth_mode"], "subscription")
        self.act("approve", plan)
        with mock.patch.object(
            flow, "sandbox", side_effect=flow.SandboxLoginRequired(flow.LOGIN_HELP)
        ):
            flow.child(self.db, self.key, 1, "worker")
        with self.assertRaises(ValueError):
            self.act("retry-api", {"digest": "stale"})
        self.assertEqual(self.act("retry-api", plan)["auth_mode"], "anthropic-api")
        with mock.patch.object(
            flow, "sandbox", side_effect=flow.SandboxLoginRequired(flow.API_HELP)
        ):
            flow.child(self.db, self.key, 1, "worker")
        self.assertEqual(flow.show(self.db, self.key)["detail"], flow.API_HELP)
        self.assertEqual(self.act("retry", plan)["auth_mode"], "anthropic-api")
        self.assertEqual(
            len([c for c in self.launch.call_args_list if c.args[-1] == "worker"]), 3
        )

    def test_direct_key_sandbox_ignores_oauth_and_uses_key_for_workers_and_lead(self):
        import json
        from subprocess import CompletedProcess

        plan = self.submit()
        self.advise(1)
        self.act("approve-api", plan)
        fixture = "sk-ant-unit-fixture"
        argv_log = []

        def dispatch(argv, **kwargs):
            argv_log.append(argv)
            self.assertNotIn(fixture, str(argv))
            if argv[0] == "/usr/bin/security":
                result = " \t" + fixture + " \r\n"
            elif argv[1] == "create":
                self.assertNotIn(flow.VOLUME, str(argv))
                result = "fixture-container"
            elif argv[1] == "inspect":
                result = json.dumps(
                    [
                        dict(
                            Image=flow.IMAGE_ID,
                            HostConfig=dict(ReadonlyRootfs=True),
                            Config=dict(User="node"),
                        )
                    ]
                )
            elif flow.API_LAUNCH in argv:
                self.assertNotIn(fixture, kwargs["data"])
                result = json.dumps(dict(result="output"))
            else:
                if "cat > /home/node/.onecrew-api-key" in str(argv):
                    self.assertEqual(kwargs["data"], fixture)
                result = ""
            return CompletedProcess(argv, 0, result, "")

        with mock.patch.object(flow, "command", side_effect=dispatch), mock.patch.object(
            flow.cli_stream, "read_result", side_effect=dispatch
        ):
            flow.child(self.db, self.key, 1, "worker")
        view = flow.show(self.db, self.key)
        self.assertEqual(view["phase"], "complete")
        invocations = [args for args in argv_log if flow.API_LAUNCH in args]
        self.assertEqual(len(invocations), plan["budget"]["agent_runs"] + 1)
        self.assertEqual([int(args[args.index("--max-turns") + 1]) for args in invocations],
                         [plan["budget"]["turns_per_agent"], plan["budget"]["lead_turns"]])
        self.assertFalse(any(flow.INSTALL_ACCESS in a for a in argv_log))
        self.assertNotIn(fixture, str(view))

    def test_missing_key_stops_before_any_agent_receives_work(self):
        from subprocess import CompletedProcess

        with mock.patch.object(
            flow, "command", return_value=CompletedProcess([], 44, "", "")
        ) as commands:
            with self.assertRaises(flow.SandboxLoginRequired):
                flow.install_api_key("test")
        self.assertEqual(commands.call_count, 1)
