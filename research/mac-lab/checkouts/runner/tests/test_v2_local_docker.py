"""Mac pilot: real Git projects, OneCrew plan/budget/attempts and durable receipts,
with a deterministic Docker transport. No model subscription needed for this suite."""
import contextlib
import io
import json
import shutil
import subprocess
import sys
from unittest.mock import patch

from onecrew.ledger import LedgerError
from onecrew.locking_core import task_lock
from onecrew.owned_intake import submit
from onecrew.v2 import docker_executor as runner, engine_cli, plan
from tests.v2_fixture import Fixture, plan_json


class DockerTransport:
    cid = "a" * 64

    def __init__(self, original):
        self.original = original
        self.commands = []
        self.sid = None
        self.owner = True
        self.login = True
        self.interrupt = False
        self.remove = True

    def __call__(self, argv, **kwargs):
        if argv[0] != "docker":
            return self.original(argv, **kwargs)
        self.commands.append(argv)
        value, code = "", 0
        if argv[1] == "create":
            self.label = argv[argv.index("--label") + 1].split("=", 1)[1]
            self.source = next(m.split(",")[1][7:] for m in argv if m.startswith("type=bind,"))
            value = self.cid
        elif argv[1] == "inspect":
            value = json.dumps(
                [
                    {
                        "Id": self.cid,
                        "Image": runner.IMAGE_ID,
                        "Config": {
                            "Labels": {"onecrew.attempt": self.label if self.owner else "other"},
                            "User": "node",
                        },
                        "Mounts": [
                            {"Destination": "/workspace", "Type": "bind", "Source": self.source, "RW": False},
                            {"Destination": "/run/onecrew-login.json", "Type": "volume", "Name": runner.VOLUME, "RW": False},
                        ],
                        "HostConfig": {
                            "ReadonlyRootfs": True,
                            "NetworkMode": "bridge",
                            "CapDrop": ["ALL"],
                            "SecurityOpt": ["no-new-privileges:true"],
                        },
                    }
                ]
            )
        elif "rev-parse" in argv:
            value = runner.PIN
        elif runner.PROBE in argv:
            value = json.dumps({
                "example": "'1.000 VND'",
                "focus": {"tests": 4, "passed": True, "skipped": 0},
                "full": {"tests": 49, "passed": True, "skipped": 0},
            })
        elif "auth" in argv:
            value = json.dumps({"loggedIn": self.login, "authMethod": "claude.ai"})
        elif argv[1] == "rm":
            value, code = self.cid, 0 if self.remove else 1
        return subprocess.CompletedProcess(argv, code, value, "")

    def stream(self, argv, sid, timeout, on_change, *, prompt):
        self.received_prompt = prompt
        self.commands.append(argv)
        trace = runner.PublicStream(sid)

        def send(kind, parent, block, **extra):
            msg = {
                "type": kind,
                "session_id": sid,
                "parent_tool_use_id": parent,
                "message": {
                    "content": [block],
                    "model": {"e": "claude-sonnet-5-5", "r": "claude-haiku-5-5", None: runner.MODEL}[parent],
                },
                **extra,
            }
            trace.consume(msg)

        def use(parent, tool, key, **args):
            send("assistant", parent, {"type": "tool_use", "name": tool, "id": key, "input": args})

        def result(parent, key, text, **extra):
            send("user", parent, {"type": "tool_result", "tool_use_id": key, "content": text}, **extra)

        for role, key, suite, n in (
            ("executor", "e", "tests.test_money", 4),
            ("reviewer", "r", "discover", 49),
        ):
            use(None, "Agent", key, subagent_type=role, prompt="Check 1.000 VND")
            use(key, "Bash", key + "t", command=runner.FOCUS_COMMAND if role == "executor" else runner.FULL_COMMAND)
            result(key, key + "t", f"Ran {n} tests in 0.1s\n\nOK")
            if role == "executor":
                use(
                    key,
                    "Bash",
                    "v",
                    command=runner.VALUE_COMMAND,
                )
                result(key, "v", "'1.000 VND'\n")
            result(
                None, key, "PASS" if role == "reviewer" else "4 tests", tool_use_result={"status": "completed"}
            )
            on_change(trace.trace(), {})
            if self.interrupt:
                raise KeyboardInterrupt()
        use(None, "Bash", "main-test", command=runner.FULL_COMMAND)
        result(None, "main-test", "Ran 49 tests in 0.2s\n\nOK")
        return trace.trace(), {"session_id": sid, "is_error": False, "result": "Complete"}, 0


class LocalDocker(Fixture):
    def setUp(self):
        super().setUp()
        self.pin = self.git("rev-parse", "HEAD")
        self.enterContextCompat(patch.object(runner, "PIN", self.pin))
        self.host_reader = runner.collect_stream
        self.transport = DockerTransport(runner.command)
        self.enterContextCompat(patch.object(runner, "command", self.transport))
        self.enterContextCompat(patch.object(runner, "collect_stream", self.transport.stream))
        self.plan = plan_json(authority={"commands": True, "granted_actions": [runner.GRANT]})
        self.plan["understanding"]["target"]["ref"] = self.pin
        self.selector = "plan-ns:pilot"
        self.work = {
            "schema_version": 1,
            "goal": self.plan["understanding"]["restated_goal"],
            "acceptance": ["Public exchanges"],
            "authority": {"commands": True},
            "authorized_by": {"source": "test", "reference": "temporary fixture"},
        }

    def enterContextCompat(self, patcher):
        patcher.start()
        self.addCleanup(patcher.stop)

    def job(self, approved=True):
        if approved:
            self.approved("pilot", self.plan)
        else:
            self.propose("pilot", self.plan)
        return submit(
            self.ledger,
            None,
            "pilot",
            mode="work",
            provider="claude",
            model=runner.MODEL,
            plan_selector=self.selector if approved else None,
            max_calls=3,
            max_seconds=600,
            contract=self.work,
        )["id"]

    def run_job(self, task):
        return runner.run_task(self.ledger, self.selector, task)

    def test_unapproved(self):
        task = self.job(False)
        with self.assertRaises(LedgerError):
            self.run_job(task)
        self.assertEqual(self.transport.commands, [])

    def test_stale(self):
        task = self.job()
        plan.amend(self.ledger, "pilot", dict(self.plan, title="Amended"), "New revision", "codex")
        with self.assertRaises(LedgerError):
            self.run_job(task)
        self.assertEqual(self.transport.commands, [])

    def test_wrong_commit(self):
        task = self.job()
        self.git("-c", "user.name=T", "commit", "-q", "--allow-empty", "-m", "new head")
        with self.assertRaisesRegex(LedgerError, "commit"):
            self.run_job(task)
        self.assertEqual(self.transport.commands, [])

    def test_dirty_source(self):
        task = self.job()
        (self.root / "a.txt").write_text("changed")
        with self.assertRaisesRegex(LedgerError, "dirty"):
            self.run_job(task)
        self.assertEqual(self.transport.commands, [])

    def test_lock_cross_process(self):
        script = """from pathlib import Path
from types import SimpleNamespace
from onecrew.locking_core import task_lock
from onecrew.ledger import LedgerError
import sys
try:
    with task_lock(SimpleNamespace(state_root=Path(sys.argv[1])), 'pilot'): pass
except LedgerError: sys.exit(3)
"""
        args = [sys.executable, "-B", "-c", script, str(self.ledger.state_root)]
        with task_lock(self.ledger, "pilot"):
            self.assertEqual(subprocess.run(args).returncode, 3)
        self.assertEqual(subprocess.run(args).returncode, 0)

    def test_history_survives_removal_and_replay(self):
        task = self.job()
        report = self.run_job(task)
        self.assertEqual((report["status"], report["cleanup"]), ("PASS", "removed"), report)
        self.assertEqual(self.run_job(task), report)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = engine_cli.main(
                [
                    "--project",
                    str(self.root),
                    "--state-root",
                    str(self.ledger.state_root),
                    "engine",
                    "docker-history",
                    task,
                ]
            )
        self.assertEqual(code, 0, out.getvalue())
        self.assertEqual(json.loads(out.getvalue()), report)
        self.assertEqual(sum(c[1] == "create" for c in self.transport.commands), 1)
        self.assertEqual(self.transport.commands[-1], ["docker", "rm", "-f", self.transport.cid])

    def test_other_container_is_never_removed(self):
        task = self.job()
        self.transport.owner = False
        report = self.run_job(task)
        self.addCleanup(shutil.rmtree, report["snapshot_path"])
        self.assertEqual(report["cleanup"], "unknown")
        self.assertEqual(self.run_job(task), report)
        self.assertFalse(any(c[1] in ("start", "rm") for c in self.transport.commands))

    def test_failed_removal_is_held(self):
        task = self.job()
        self.transport.remove = False
        report = self.run_job(task)
        self.addCleanup(shutil.rmtree, report["snapshot_path"])
        self.assertEqual((report["status"], report["cleanup"]), ("INCOMPLETE", "unconfirmed"))
        self.assertEqual(self.run_job(task), report)
        self.assertEqual(sum(c[1] == "rm" for c in self.transport.commands), 1)

    def test_interrupted_model_keeps_its_transcript(self):
        task = self.job()
        self.transport.interrupt = True
        report = self.run_job(task)
        self.addCleanup(shutil.rmtree, report["snapshot_path"])
        self.assertEqual(report["cleanup"], "held_for_evidence")
        self.assertFalse(any(c[1] == "rm" for c in self.transport.commands))
        self.assertEqual(self.run_job(task), report)

    def test_missing_subscription(self):
        task = self.job()
        self.transport.login = False
        report = self.run_job(task)
        self.assertEqual((report["status"], report["cleanup"]), ("INCOMPLETE", "removed"))
        self.assertFalse(any("--session-id" in c for c in self.transport.commands))

    def test_handback_receipt_is_not_a_reply(self):
        stream = runner.PublicStream("s")

        def put(kind, block, parent=None, sid="s", **extra):
            stream.consume(
                dict(
                    type=kind, session_id=sid, parent_tool_use_id=parent, message={"content": [block]}, **extra
                )
            )

        put(
            "assistant",
            dict(
                type="tool_use",
                name="Agent",
                id="e",
                input={"subagent_type": "executor", "prompt": " Original question  "},
            ),
        )
        put(
            "user",
            dict(
                type="tool_result", tool_use_id="e", content=runner.RECEIPT + "X (its SubagentHandback call)."
            ),
        )
        self.assertEqual(len(stream.events), 1)
        reply = {
            "type": "tool_use",
            "name": "SubagentHandback",
            "id": "handback",
            "input": {"message": "  Original reply\n"},
        }
        put("assistant", reply, parent="another call")
        put("assistant", reply, parent="e", sid="another session")
        put("assistant", reply, parent="e")
        self.assertEqual(
            [(e["text"], e["call_id"], e["turn"]) for e in stream.events],
            [(" Original question  ", "e", 1), ("  Original reply\n", "e", 1)],
        )
        self.assertEqual(stream.events[1]["source_id"], "handback")

    def test_preserves_long_unmodified_foreground_report(self):
        stream = runner.PublicStream("s")

        def emit(kind, block, **kw):
            stream.consume(dict(type=kind, session_id="s", message={"content": [block]}, **kw))

        emit(
            "assistant",
            dict(type="tool_use", name="Agent", id="r", input={"subagent_type": "reviewer", "prompt": "q"}),
        )
        raw = " \n" + "V" * 12000 + "<tools-used-before-summary>x</tools-used-before-summary>\n"
        emit(
            "user",
            dict(type="tool_result", tool_use_id="r", content=raw),
            tool_use_result={"status": "completed"},
        )
        self.assertEqual(stream.events[-1]["text"], raw)
        self.assertEqual(runner.assess(stream.trace(), {"result": raw}, "s", 1)["final"], raw)

    def test_reader_uses_host_stdout_excludes_other_sessions(self):
        # The transport double only replaces the model call. Execute the original host reader on a real pipe.
        original = self.host_reader
        rows = [
            {"type": "result", "session_id": "wrong", "result": "elsewhere"},
            {"type": "result", "session_id": "correct", "is_error": False, "result": "done"},
        ]
        script = "import sys;sys.stdin.read();print(sys.argv[1])"
        updates = []
        trace, final, code = original(
            [sys.executable, "-B", "-c", script, "\n".join(map(json.dumps, rows))],
            "correct",
            5,
            lambda t, f: updates.append((t, f)),
        )
        self.assertEqual((code, final["result"], len(trace["events"])), (0, "done", 0))
        self.assertTrue(updates)

    def test_interrupt_persists_partial_host_evidence_and_freezes_container(self):
        task = self.job()
        self.transport.interrupt = True
        report = self.run_job(task)
        self.addCleanup(shutil.rmtree, report["snapshot_path"])
        self.assertTrue(report["pause_confirmed"])
        self.assertEqual(runner.history_by_task(self.ledger, task)["trace"]["events"][-1]["text"], "4 tests")

    def test_default_listing_is_stable(self):
        from onecrew.v2.executors import listing

        names = lambda rows: {r["executor"] for r in rows}
        self.assertEqual(names(listing(True)) - names(listing()), {"local-docker-readonly"})

    def test_save_failure_prevents_deletion(self):
        task = self.job()
        store = runner.save

        def disk_failure(ledger, report):
            if report.get("status") == "AWAITING_CLEANUP":
                raise LedgerError("simulated disk failure")
            return store(ledger, report)

        with patch.object(runner, "save", disk_failure), self.assertRaisesRegex(LedgerError, "disk failure"):
            self.run_job(task)
        self.assertFalse(any(c[1] == "rm" for c in self.transport.commands))
        from pathlib import Path

        create = next(c for c in self.transport.commands if c[1] == "create")
        mount = next(a for a in create if a.startswith("type=bind,source="))
        path = Path(mount.split("source=", 1)[1].split(",target=", 1)[0])
        self.addCleanup(shutil.rmtree, path)
        self.assertEqual(self.run_job(task)["trace"]["events"][-1]["text"], "PASS")
        self.assertEqual(sum(c[1] == "create" for c in self.transport.commands), 1)

    def test_reopen_requires_the_reserved_attempt_and_recorded_session(self):
        task = self.job()
        report = self.run_job(task)
        self.assertEqual(report["status"], "PASS", report)
        aid, sid = report["attempt"], report["session_id"]
        foreign = dict(report, attempt="ATT-other", session_id="foreign")
        runner.save(self.ledger, foreign)
        self.assertEqual(runner.history_by_task(self.ledger, task, aid, sid), report)
        for attempt, session in [(foreign["attempt"], sid), (aid, "foreign")]:
            with self.assertRaises(LedgerError):
                runner.history_by_task(self.ledger, task, attempt, session)
        self.assertEqual(len(report["trace"]["events"]), 4)
        self.assertEqual(report["trace"]["session_id"], sid)
        self.assertEqual(self.run_job(task), report)
        self.assertEqual(sum(c[1] == "create" for c in self.transport.commands), 1)

    def test_rejects_swapped_session_task_and_settled_blob(self):
        task = self.job()
        report = self.run_job(task)
        store = runner.Snapshots(self.ledger.state_root)
        for field, value in [("session_id", "other"), ("attempt", "other"),
                             ("task_id", "other"), ("final", "content from another run")]:
            with self.subTest(field=field):
                forged = store.evidence(json.dumps(dict(report, **{field: value})).encode())
                with self.ledger.transaction(write=True) as conn:
                    self.ledger._event(conn, task, "docker.pilot", {
                        "attempt": report["attempt"], "status": report["status"], "blob": forged,
                    })
                with self.assertRaises(LedgerError):
                    self.run_job(task)

    def test_source_and_observation_time_and_unknown_model(self):
        stream = runner.PublicStream("s")
        def emit(kind, block, **extra):
            stream.consume(dict(type=kind, session_id="s", message={"content": [block]}, **extra))
        emit("assistant", dict(type="tool_use", name="Agent", id="a",
                               input={"subagent_type": "executor", "prompt": "line one\n line two "}))
        emit("assistant", dict(type="tool_use", name="Bash", id="b",
                               input={"command": runner.FOCUS_COMMAND}), parent_tool_use_id="a")
        emit("user", dict(type="tool_result", tool_use_id="b", content="Ran 4 tests in 0.2s\n\nOK"),
             parent_tool_use_id="a")
        stamp = "2026-12-03T00:15:00.000Z"
        emit("user", dict(type="tool_result", tool_use_id="a", content=" answer "),
             timestamp=stamp, tool_use_result={"status": "completed"})
        trace = stream.trace()
        self.assertIsNone(trace["events"][0]["at"])
        self.assertTrue(trace["events"][0]["observed_at"])
        self.assertEqual(trace["events"][1]["at"], stamp)
        self.assertEqual(trace["evidence"]["a"]["models"], [])
        self.assertEqual(trace["evidence"]["a"]["bash"][0]["suites"][0]["tests"], 4)

    def test_real_pipe_checkpoints_valid_exchange_before_bad_row(self):
        row = dict(type="assistant", session_id="s", message={"content": [
            dict(type="tool_use", name="Agent", id="e", input={"subagent_type": "executor", "prompt": "exact "})
        ]})
        missing_prompt = json.loads(json.dumps(row))
        missing_prompt["message"]["content"][0]["id"] = "r"
        del missing_prompt["message"]["content"][0]["input"]["prompt"]
        for bad in ["{bad JSON", json.dumps(missing_prompt), "null"]:
            updates = []
            payload = json.dumps(row) + "\n" + bad
            program = "import sys; sys.stdin.read(); sys.stdout.write(sys.argv[1])"
            with self.assertRaisesRegex(LedgerError, "row 2"):
                self.host_reader([sys.executable, "-B", "-c", program, payload], "s", 5,
                                 lambda t, f: updates.append(json.loads(json.dumps(t))))
            self.assertEqual(updates[0]["events"][0]["text"], "exact ")
            self.assertEqual(updates[-1]["transport_error"]["bytes"], len(bad.encode()))
            self.assertEqual(updates[-1]["events"], updates[0]["events"])

    def test_timeout_records_partial_row_without_private_payload(self):
        updates = []
        program = "import sys,time; sys.stdin.read(); print('private fragment',end='',flush=True); time.sleep(10)"
        with self.assertRaisesRegex(LedgerError, "timed out"):
            self.host_reader([sys.executable, "-B", "-c", program], "s", 1,
                             lambda t, f: updates.append(t))
        self.assertEqual(updates[-1]["transport_error"]["bytes"], 16)
        self.assertNotIn("private fragment", json.dumps(updates[-1]))

    def test_clean_host_verification_failure_prevents_agent_launch(self):
        task = self.job()
        def broken_suite(argv, **kwargs):
            if runner.PROBE in argv:
                self.assertEqual(argv[:4], ["docker", "exec", "-i", self.transport.cid])
                self.assertIn("/usr/bin/env", argv)
                self.assertIn("-I", argv)
                return subprocess.CompletedProcess(argv, 0, "{}", "")
            return self.transport(argv, **kwargs)
        with patch.object(runner, "command", broken_suite):
            report = self.run_job(task)
        self.assertFalse(report["host_verification"]["matched"])
        self.assertEqual((report["status"], report["cleanup"]), ("INCOMPLETE", "removed"))
        self.assertFalse(any("--session-id" in cmd for cmd in self.transport.commands))

    def test_cli_docker_path_does_not_construct_a_native_executor(self):
        task = self.job(False)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = engine_cli.main(["--project", str(self.root), "--state-root", str(self.ledger.state_root),
                                    "engine", "step", self.selector, "--docker-task", task],
                                   native_executor=lambda *_: self.fail("native executor constructed"))
        self.assertNotEqual(code, 0)
        self.assertEqual(self.transport.commands, [])

    def test_windows_lock_keeps_legacy_byte_lock_calls(self):
        import types
        from unittest.mock import Mock
        calls = Mock()
        api = types.SimpleNamespace(LK_NBLCK=1, LK_UNLCK=2, locking=calls)
        with patch.dict(sys.modules, msvcrt=api), patch("onecrew.locking_core.os.name", "nt"):
            with task_lock(self.ledger, "win"):
                self.assertEqual(calls.call_count, 1)
        self.assertEqual([(call.args[1], call.args[2]) for call in calls.call_args_list], [(1, 1), (2, 1)])

    def test_approval_change_after_reservation_refuses_before_docker(self):
        task = self.job()
        original = runner.snapshot
        def snapshot_and_amend(project, target):
            original(project, target)
            plan.amend(self.ledger, "pilot", dict(self.plan, title="Changed"), "Supersedes approval", "codex")
        with patch.object(runner, "snapshot", snapshot_and_amend):
            report = self.run_job(task)
        self.assertEqual(report["status"], "INCOMPLETE")
        self.assertEqual(self.transport.commands, [])

    def test_owner_reviews_exact_files_and_runtime_uses_the_approved_roles(self):
        from pathlib import Path
        from onecrew.v2 import team_packet
        proposal = self.propose("pilot", self.plan)
        folder = Path(proposal["team_packet"])
        self.assertEqual(proposal["status"], "proposed")
        self.assertEqual((folder/"CLAUDE.md").read_text(), runner.PROMPT)
        reviewer = folder/".claude/agents/reviewer.md"
        original = reviewer.read_bytes()
        reviewer.write_text("Different instruction")
        with self.assertRaisesRegex(LedgerError, "phân công"):
            plan.approve(self.ledger, "pilot", "owner", "fixture only")
        reviewer.write_bytes(original)
        revised = team_packet.prepare(self.plan)
        revised["team"]["agents"]["reviewer"] += "\nĐọc cả kết quả dạng CSV."
        plan.amend(self.ledger, "pilot", revised, "Change reviewed brief", "codex")
        with self.assertRaisesRegex(LedgerError, "latest"):
            plan.approve(self.ledger, "pilot", "owner", "fixture only", revision=1)
        plan.approve(self.ledger, "pilot", "owner", "fixture only", revision=2)
        task = submit(self.ledger, None, "pilot", mode="work", provider="claude", model=runner.MODEL,
                      plan_selector=self.selector, plan_revision=2, max_calls=3, max_seconds=600,
                      contract=self.work)["id"]
        current = team_packet.directory(self.ledger, self.selector, 2)/"CLAUDE.md"
        lead = current.read_bytes()
        current.write_text("unapproved edit")
        with self.assertRaisesRegex(LedgerError, "phân công"):
            self.run_job(task)
        self.assertFalse(self.transport.commands)
        current.write_bytes(lead)
        report = self.run_job(task)
        self.assertEqual(report["status"], "PASS", report)
        invocation = next(cmd for cmd in self.transport.commands if "--agents" in cmd)
        agents = json.loads(invocation[invocation.index("--agents")+1])
        self.assertEqual(agents["reviewer"]["prompt"], revised["team"]["agents"]["reviewer"])
        self.assertIn(lead.decode(), self.transport.received_prompt)
        self.assertEqual(report["team"], revised["team"])
