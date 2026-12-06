"""Foreground local Docker pilot for the pinned, read-only Task 4 workload.

OneCrew owns admission, the one-shot attempt, transcript export and cleanup.
The profile is limited to the lesson, image and dedicated login reviewed by the owner.
"""
import datetime as dt
import hashlib
import os
import selectors
import time
import json
import shutil
from pathlib import Path
import re
import subprocess
import tempfile
import uuid

from ..budget_core import current as current_budget
from ..control_core import Control, migrate
from ..ledger import LedgerError, canonical
from ..locking_core import task_lock
from ..snapshots import Snapshots
from . import executors, plan, plan_binding

GRANT = "docker_local:lesson4_readonly_v1"
PIN = "91dba681fb90e3cde4460030c6222bae93f64fe3"
IMAGE = "onecrew-local-lab:claude-2.1.331"
IMAGE_ID = "sha256:e5e23a29103a8fda7891b35ba1aa8b964ce011abccd04d2ae42518dcf6a9a3ed"
VOLUME = "onecrew-readonly-lab-claude-home"
MODEL = "claude-opus-5-5"

ROLE_PYTHON = "/usr/bin/env -i PATH=/usr/bin:/bin HOME=/nonexistent PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 /usr/bin/python3 -EsB"
FOCUS_COMMAND = ROLE_PYTHON + " -m unittest tests.test_money -v"
FULL_COMMAND = ROLE_PYTHON + " -m unittest discover -v"
VALUE_COMMAND = ROLE_PYTHON + ' -c "from expense_book.money import format_vnd; print(repr(format_vnd(1000)))"'

PROMPT = """Trong repo chỉ đọc /workspace, làm một lần kiểm chứng Task 4 của SPEC.md. Trả lời ngắn gọn bằng tiếng Việt.
Là main, dùng công cụ Agent của chính phiên này để giao tuần tự cho hai role đã định nghĩa trong .claude/agents:
1. Gọi executor đúng một lần. Giao việc chạy nguyên văn '{value_command}' và chạy riêng {focus}. Yêu cầu báo giá trị thực tế, số test, dòng Ran và OK/FAILED. Đợi lời trả.
2. Chuyển một kết quả cụ thể của executor vào lời giao cho reviewer và ghi rõ đó là lời báo cần kiểm chứng. Gọi reviewer đúng một lần. Yêu cầu đối chiếu độc lập SPEC.md Task 4 với mã nguồn. Dùng git log và git show để kiểm tra diff của Task 4 trong tests/test_filter.py. Tự chạy {full} và trả PASS hoặc FIX kèm commit Task 4, số test, dòng Ran và OK/FAILED. Đợi lời trả.
3. Main tự chạy {full} để đối chiếu rồi kết luận.
Giữ nguyên nguồn và test. Chỉ dùng dữ liệu tạm của unittest. Không viết mã, commit, mở worktree, dùng web hoặc gọi vai khác. Với mỗi lệnh unittest, chạy riêng đúng lệnh như ghi trên, không ghép với lệnh khác, không pipe hay redirect. Dùng subagent foreground để nhận lời trả trước khi giao bước sau.""".format(value_command=VALUE_COMMAND, focus=FOCUS_COMMAND, full=FULL_COMMAND)


ROLES = {"executor", "reviewer"}
RECEIPT = "This agent's report was delivered to you as a message from "


def blocks(row):
    value = (row.get("message") or {}).get("content")
    return value if isinstance(value, list) else []


def message_text(value):
    if isinstance(value, str):
        return value
    return "\n".join(
        b["text"]
        for b in value or []
        if isinstance(b, dict) and b.get("type") == "text" and isinstance(b.get("text"), str)
    )


class PublicStream:
    """Only the host reads the SDK stream. A Bash tool's stdout is data within its result,
    never parsed as SDK events. No container file, private model block or prose is used to infer a reply."""

    def __init__(self, sid, roles=None):
        self.roles = ROLES if roles is None else frozenset(roles)
        self.sid = sid
        self.calls = {}
        self.tools = {}
        self.events = []
        self.handback_ids = set()
        self.receipts = []
        self.commands = {}
        self.models = {}
        self.public_child_text = {}
        self.unexpected = 0
        self.final = {}
        self.transport_error = None
        self.order = 0

    def event(self, call, direction, text, row, source, source_id):
        role = call["role"]
        self.events.append(
            {
                "order": self.order,
                "direction": direction,
                "from": "main" if direction == "assignment" else role,
                "to": role if direction == "assignment" else "main",
                "text": text,
                "source": source,
                "source_id": source_id,
                "call_id": call["id"],
                "run_id": call["id"],
                "turn": call["turn"],
                "at": row.get("timestamp"),
                "observed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            }
        )

    def consume(self, row):
        if row.get("session_id") != self.sid:
            return
        self.order += 1
        parent = row.get("parent_tool_use_id")
        actor = parent or "main"
        kind = row.get("type")
        if parent and parent not in self.calls:
            return
        if kind == "result" and not parent:
            self.final = {k: row.get(k) for k in ("session_id", "result", "is_error", "subtype")}
            return
        model = (row.get("message") or {}).get("model")
        if kind == "assistant" and model and model != "<synthetic>":
            self.models.setdefault(actor, set()).add(model)
        for block in blocks(row):
            if parent and kind == "assistant" and block.get("type") == "text":
                self.public_child_text[parent] = block.get("text")
            if kind == "assistant" and block.get("type") == "tool_use":
                tool, key, args = block.get("name"), block.get("id"), block.get("input", {})
                if not key:
                    continue
                if tool in ("Task", "Agent"):
                    role = args.get("subagent_type")
                    if parent or role not in self.roles or key in self.calls:
                        self.unexpected += 1
                        continue
                    turn = 1 + sum(c["role"] == role for c in self.calls.values())
                    call = {"role": role, "id": key, "text": args["prompt"], "turn": turn, "order": self.order}
                    if not isinstance(call["text"], str) or not call["text"].strip():
                        raise ValueError("Invalid assignment")
                    self.calls[key] = call
                    self.event(call, "assignment", args["prompt"], row, "Agent.tool_use", key)
                elif tool == "SubagentHandback" and parent and isinstance(args.get("message"), str):
                    if (parent, key) not in self.handback_ids:
                        self.handback_ids.add((parent, key))
                        self.event(self.calls[parent], "reply", args["message"], row, tool, key)
                elif tool == "Bash":
                    self.tools[(actor, key)] = args.get("command", "")
            elif kind == "user" and block.get("type") == "tool_result":
                key = block.get("tool_use_id")
                if (actor, key) in self.tools:
                    cmd = self.tools[(actor, key)]
                    text = message_text(block.get("content"))
                    # Retain only the observed test lines and the example. Other shell output can include source data.
                    outcomes = [
                        {"tests": int(m[1]), "outcome": m[2], "output": m[0]}
                        for m in re.finditer(r"(?m)^Ran (\d+) tests? in [^\n]+\n\s*(OK|FAILED)\b", text)
                    ]
                    self.commands.setdefault(actor, []).append(
                        {
                            "command": cmd if cmd.strip() in (VALUE_COMMAND, FOCUS_COMMAND, FULL_COMMAND) else "[other command]",
                            "tool_use_id": key,
                            "reported_error": bool(block.get("is_error")),
                            "suites": outcomes,
                            "vnd_example_in_output": bool(re.search(r"(?m)^'1\.000 VND'\s*$", text)),
                        }
                    )
                if parent or key not in self.calls or block.get("is_error"):
                    continue
                result = row.get("tool_use_result") or {}
                if not isinstance(result, dict):
                    result = {}
                raw = result.get("content") or block.get("content")
                text = message_text(raw)
                if result.get("status") in ("async_launched", "running") or text.lstrip().startswith(RECEIPT):
                    self.receipts.append({"call_id": key, "source_id": row.get("uuid"), "text": text})
                elif result.get("status") == "completed" and text:
                    self.event(self.calls[key], "reply", text, row, "tool_result", row.get("uuid") or key)

                elif self.public_child_text.get(key) and text.startswith(self.public_child_text[key]):
                    # The exact public child message has now arrived in the parent's result for that same call.
                    self.event(self.calls[key], "reply", self.public_child_text[key], row, "tool_result", row.get("uuid") or key)

    def trace(self):
        evidence = {
            k: {"models": sorted(self.models.get(k, ())), "bash": self.commands.get(k, [])}
            for k in self.models.keys() | self.commands.keys()
        }
        return {
            "calls": list(self.calls.values()),
            "events": self.events,
            "receipts": self.receipts,
            "evidence": evidence,
            "unexpected_agent_calls": self.unexpected,
            "trace_status": "host_sdk_stream",
            "session_id": self.sid,
            "transport_error": self.transport_error,
        }


def collect_stream(argv, sid, timeout, on_change, *, prompt=PROMPT, roles=None):
    stream = PublicStream(sid, roles)
    deadline = time.monotonic() + timeout
    with subprocess.Popen(
        argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
    ) as proc:
        try:
            proc.stdin.write(prompt.encode())
            proc.stdin.close()
            buf = b""
            line_number = 0

            def diagnostic(reason, partial):
                stream.transport_error = {
                    "reason": reason, "line": line_number + 1, "bytes": len(partial),
                    "sha256": hashlib.sha256(partial).hexdigest(),
                }
                on_change(stream.trace(), stream.final)

            def accept(line):
                nonlocal line_number
                if line.strip():
                    try:
                        row = json.loads(line)
                        if not isinstance(row, dict):
                            raise ValueError("Expected a stream object.")
                        stream.consume(row)
                    except (ValueError, TypeError, KeyError, AttributeError):
                        diagnostic("invalid SDK row", line)
                        raise LedgerError(f"Invalid SDK row {line_number + 1}.") from None
                    on_change(stream.trace(), stream.final)
                line_number += 1

            with selectors.DefaultSelector() as selector:
                selector.register(proc.stdout, selectors.EVENT_READ)
                try:
                    while True:
                        left = deadline - time.monotonic()
                        if left <= 0 or not selector.select(left):
                            diagnostic("timeout", buf)
                            raise LedgerError("Model CLI timed out; execution held.")
                        data = os.read(proc.stdout.fileno(), 65536)
                        if not data:
                            if buf:
                                accept(buf)
                            break
                        *lines, buf = (buf + data).split(b"\n")
                        for line in lines:
                            accept(line)
                except KeyboardInterrupt:
                    diagnostic("interrupted", buf)
                    raise
            return stream.trace(), stream.final, proc.wait(timeout=max(0.01, deadline - time.monotonic()))
        finally:
            if proc.poll() is None:
                proc.kill()


def assess(trace, final, sid, code):
    calls, events, evidence = trace["calls"], trace["events"], trace["evidence"]
    check = {
        "session_finished": code == 0 and final.get("is_error") is False and final.get("session_id") == sid,
        "only_requested_roles": trace.get("unexpected_agent_calls") == 0,
        "sequential_roles": [c["role"] for c in calls] == ["executor", "reviewer"],
    }
    check["main_model"] = evidence.get("main", {}).get("models") == [MODEL]
    for c in calls:
        role = c["role"]
        replies = [e for e in events if e["direction"] == "reply" and e["call_id"] == c["id"]]
        check[role + "_reply"] = bool(replies)
        models = evidence.get(c["id"], {}).get("models", [])
        expected = {"executor": "claude-sonnet-5-5", "reviewer": "claude-haiku-5-5"}[role]
        check[role + "_model"] = bool(models) and all(m == expected for m in models)
        if role == "executor" and len(calls) == 2:
            check["executor_replied_before_review"] = any(r["order"] < calls[1]["order"] for r in replies)
        if role == "reviewer":
            latest = replies[-1]["text"] if replies else ""
            verdicts = re.findall(r"(?im)^(?:[\s#*>\x60-]*|(?:kết luận|verdict)\s*:\s*[* ]*)(PASS|FIX)\b", latest)
            check["reviewer_verdict"] = bool(verdicts)
            check["reviewer_passed"] = bool(verdicts) and set(v.upper() for v in verdicts) == {"PASS"}
            check["executor_observation_in_brief"] = "1.000 VND" in c["text"] or bool(
                re.search(r"\b4 (?:tests?|bài|kiểm thử)\b", c["text"], re.I)
            )
    suites = [(c["id"], c["role"]) for c in calls] + [("main", "main")]
    for key, role in suites:
        target, expected_command = (4, FOCUS_COMMAND) if role == "executor" else (49, FULL_COMMAND)
        commands = evidence.get(key, {}).get("bash", [])
        check[role + "_verified_tests"] = any(
            b["command"].strip() == expected_command
            and not b.get("reported_error")
            and any(t["tests"] == target and t["outcome"] == "OK" for t in b.get("suites", []))
            for b in commands
        )
        if role == "executor":
            check["executor_observed_value"] = any(
                b.get("vnd_example_in_output")
                and not b.get("reported_error")
                and b["command"].strip() == VALUE_COMMAND
                for b in commands
            )
    return {
        "status": "PASS" if all(check.values()) else "INCOMPLETE",
        "session_id": sid,
        "cli_exit": code,
        "cli_subtype": final.get("subtype"),
        "final": final.get("result") or "",
        "checks": check,
        "trace": trace,
    }


def command(argv, *, data=None, timeout=45, check=True):
    try:
        result = subprocess.run(argv, input=data, text=True, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired as error:
        raise LedgerError(f"{argv[0]} timed out after {timeout} seconds.") from error
    if check and result.returncode:
        # Tool stderr can contain auth material. Preserve only operation and exit code.
        raise LedgerError(f"{argv[0]} {argv[1]} exited {result.returncode}.")
    return result


# Run once on the read-only snapshot before starting any agent. The interpreter,
# imports and environment are independent of the agent's shell or writable home.
PROBE = """import io, json, sys, unittest
sys.path.insert(0, '/workspace')
from expense_book.money import format_vnd
def run(suite):
    result = unittest.TextTestRunner(stream=io.StringIO()).run(suite)
    return {"tests": result.testsRun, "passed": result.wasSuccessful(), "skipped": len(result.skipped)}
loader = unittest.defaultTestLoader
print(json.dumps({
    "example": repr(format_vnd(1000)),
    "focus": run(loader.loadTestsFromName('tests.test_money')),
    "full": run(loader.discover('/workspace/tests', top_level_dir='/workspace')),
}))
"""


def clean_probe(inside):
    result = command(inside + [
        "/usr/bin/env", "-i", "PATH=/usr/bin:/bin", "HOME=/nonexistent",
        "PYTHONNOUSERSITE=1", "PYTHONDONTWRITEBYTECODE=1",
        "/usr/bin/python3", "-I", "-S", "-B", "-c", PROBE,
    ])
    observed = json.loads(result.stdout)
    expected = {
        "example": "'1.000 VND'",
        "focus": {"tests": 4, "passed": True, "skipped": 0},
        "full": {"tests": 49, "passed": True, "skipped": 0},
    }
    return {"source": "host_docker_exec", "observed": observed, "matched": observed == expected}


def validate_task(ledger, conn, selector, task_id):
    task = ledger._task(conn, task_id)
    state = plan_binding.state_for_task(ledger, conn, task)
    binding = plan_binding.read(task)
    if not binding or not state or selector not in (state["name"], state["selector"]):
        raise LedgerError("Docker task requires a sealed binding to the selected approved plan.")
    contract, _ = plan.load(ledger, state)
    auth = contract.get("authority") or {}
    target = contract["understanding"]["target"]
    owned = json.loads(task["payload"]).get("owned_execution") or {}
    work = owned.get("contract") or {}
    if (
        GRANT not in auth.get("granted_actions", [])
        or auth.get("edit")
        or not auth.get("commands")
        or target["ref"] != PIN
        or target["repo"] != "."
        or task["request_key"] != state["name"]
        or owned.get("mode") != "work"
        or owned.get("provider") != "claude"
        or owned.get("model") != MODEL
        or owned.get("image") not in (None, IMAGE_ID)
        or work.get("authority", {}).get("edit")
        or not work.get("authority", {}).get("commands")
        or work["scope"]["paths"]
        or any(
            work["authority"].get(k)
            for k in ("unconfined_commands", "edit_tests", "local_branches", "apply_to_project")
        )
        or work["scope"]["repository"]
        or work["goal"] != contract["understanding"]["restated_goal"]
    ):
        raise LedgerError(
            "Task, source, role model or read-only Docker grant does not match the approved pilot."
        )
    budget = current_budget(conn, task)
    remaining = (
        dt.datetime.fromisoformat(budget["deadline"]) - dt.datetime.now(dt.timezone.utc)
    ).total_seconds()
    if remaining < 1:
        raise LedgerError("Docker task deadline expired.")
    return dict(task), binding, remaining


def check_source(project):
    git = ["git", "--no-optional-locks", "-C", str(project)]
    # Approval exports this one untracked hook pointer. Git fetch never includes it in the snapshot.
    changes = command(
        git + ["status", "--porcelain=v1", "-z", "--ignored", "--untracked-files=all"]
    ).stdout.split("\0")
    hook = ".onecrew/active-plan.json"
    head = command(git + ["rev-parse", "--verify", "HEAD^{commit}"]).stdout.strip()
    if head != PIN or any(
        entry not in ("", "?? " + hook, "!! " + hook) for entry in changes
    ):
        raise LedgerError("Read-only source is dirty or differs from the approved commit.")


def admitted(ledger, conn, selector, task_id):
    task, binding, remaining = validate_task(ledger, conn, selector, task_id)
    check_source(ledger.project)
    return task, binding, remaining


def snapshot(project, target):
    git = ["git", "-c", "core.hooksPath=/dev/null", "-C", str(target)]
    command(git + ["init", "-q"])
    command(git + ["fetch", "-q", "--no-tags", str(project), PIN])
    command(git + ["checkout", "-q", "--detach", PIN])
    check_source(target)


def history_by_task(ledger, task_id, attempt_id=None, session_id=None):
    with ledger.transaction() as conn:
        task = ledger._task(conn, task_id)
        binding = plan_binding.submitted(conn, task)
        attempt = conn.execute(
            "SELECT * FROM attempts WHERE task_id=? AND request_key IN ('docker-pilot-once','docker-synthesis-once','docker-repair-once')", (task_id,)
        ).fetchone()
        if not attempt or (attempt_id is not None and attempt_id != attempt["id"]):
            raise LedgerError("No matching Docker attempt for this task.")
        events = conn.execute(
            "SELECT payload FROM events WHERE task_id=? AND kind='docker.pilot' "
            "AND json_extract(payload,'$.attempt')=? ORDER BY seq", (task_id, attempt["id"])
        ).fetchall()
    if not events:
        raise LedgerError("No Docker pilot receipt for this attempt.")
    first, last = (json.loads(row["payload"]) for row in (events[0], events[-1]))
    store = Snapshots(ledger.state_root)
    anchor = json.loads(store.read_evidence(first["blob"]))
    report = json.loads(store.read_evidence(last["blob"]))
    identity = json.loads(attempt["identity"] or "{}")
    sid = anchor.get("session_id")
    expected = {"task_id": task_id, "attempt": attempt["id"], "session_id": sid, "plan": binding}
    if (
        not sid or not binding or anchor.get("status") != "RESERVED"
        or any(doc.get(k) != v for doc in (anchor, report) for k, v in expected.items())
        or any(doc.get("generation", attempt["generation"]) != attempt["generation"] for doc in (anchor, report))
        or identity and (identity.get("session_id") != sid or identity.get("container_id") != report.get("container_id"))
        or session_id is not None and session_id != sid
        or report.get("trace", {}).get("session_id", sid) != sid
        or last.get("status") != report.get("status")
    ):
        raise LedgerError("Docker receipt identity mismatch.")
    if attempt["status"] == "settled":
        sealed = json.loads(attempt["result"])
        if sealed.get("receipt") != last["blob"] or sealed.get("status") != report.get("status"):
            raise LedgerError("Docker receipt differs from the settled attempt.")
    return report


def save(ledger, report):
    blob = Snapshots(ledger.state_root).evidence(canonical(report).encode())
    with ledger.transaction(write=True) as conn:
        ledger._event(
            conn,
            report["task_id"],
            "docker.pilot",
            {"attempt": report["attempt"], "status": report["status"], "blob": blob},
        )
    return blob


def sandbox_profile(info, directory):
    mounts = {m["Destination"]: m for m in info["Mounts"]}
    cfg = info["HostConfig"]
    if (
        info["Image"] != IMAGE_ID
        or not cfg["ReadonlyRootfs"]
        or cfg["NetworkMode"] != "bridge"
        or info["Config"]["User"] != "node"
        or cfg.get("Privileged")
        or cfg.get("CapAdd")
        or "ALL" not in cfg["CapDrop"]
        or "no-new-privileges:true" not in cfg["SecurityOpt"]
        or set(mounts) - {"/workspace", "/run/onecrew-login.json", "/home/node", "/tmp"}
        or mounts["/workspace"]["Type"] != "bind"
        or Path(mounts["/workspace"]["Source"]).resolve() != Path(directory).resolve()
        or mounts["/workspace"]["RW"]
        or any(m["Type"] != "tmpfs" for dst, m in mounts.items() if dst in ("/home/node", "/tmp"))
        or mounts["/run/onecrew-login.json"]["Type"] != "volume"
        or mounts["/run/onecrew-login.json"].get("Name") != VOLUME
        or mounts["/run/onecrew-login.json"]["RW"]
    ):
        raise LedgerError("Container image or sandbox differs from approved profile.")
    return {
        "source_readonly": True,
        "rootfs_readonly": True,
        "network": cfg["NetworkMode"],
        "login_mount": VOLUME,
        "user": "node",
        "cap_drop": cfg["CapDrop"],
    }


class DockerExecutor(executors.Executor):
    declaration = executors.Declaration("local-docker-readonly", "managed", ("start", "isolate"))

    def start(self, ledger, control, task, binding, attempt):
        aid, generation = attempt["id"], attempt["generation"]
        name = "onecrew-" + aid.lower()
        sid = str(uuid.uuid4())
        report = {
            "task_id": task["id"],
            "attempt": aid,
            "generation": generation,
            "plan": binding,
            "session_id": sid,
            "source": PIN,
            "container_name": name,
            "status": "RESERVED",
            "cleanup": "not_created",
        }
        save(ledger, report)
        cid = None
        creating = False
        launched = False
        completed = False
        directory = tempfile.mkdtemp(prefix="onecrew-docker-")
        try:
            # Reserve and validate the owner-bound task before the first Docker command.
            snapshot(ledger.project, Path(directory))
            with ledger.transaction(write=True) as conn:
                admitted(ledger, conn, binding["selector"], task["id"])
                state = plan_binding.validate(ledger, conn, binding)
                contract, _ = plan.load(ledger, state)
                packet = contract.get("team")
                if not packet:
                    raise LedgerError("Trình lại plan kèm phân công và duyệt trước khi chạy.")
                prompt = packet["lead"] + "\n\n" + "\n\n".join(
                    role + "\n" + brief for role, brief in sorted(packet["agents"].items()))
                definitions = {role: {"description": "Phân công đã duyệt cho " + role,
                                      "prompt": brief, "tools": ["Read", "Grep", "Glob", "Bash"],
                                      "model": {"executor": "sonnet", "reviewer": "haiku"}[role]}
                               for role, brief in packet["agents"].items()}
                report["team"] = packet
                command(["docker", "volume", "inspect", VOLUME, "--format", "{{.Name}}"])
                creating = True
                result = command(
                    [
                        "docker",
                        "create",
                        "--pull=never",
                        "--name",
                        name,
                        "--label",
                        "onecrew.attempt=" + aid,
                        "--read-only",
                        "--user",
                        "node",
                        "--cap-drop=ALL",
                        "--security-opt=no-new-privileges:true",
                        "--pids-limit",
                        "256",
                        "--network",
                        "bridge",
                        "--tmpfs",
                        "/tmp:mode=1777",
                        "--tmpfs",
                        "/home/node:uid=1000,gid=1000,mode=0700",
                        "--env",
                        "GIT_OPTIONAL_LOCKS=0",
                        "--mount",
                        f"type=bind,source={directory},target=/workspace,readonly",
                        "--mount",
                        f"type=volume,src={VOLUME},dst=/run/onecrew-login.json,volume-subpath=.claude/.credentials.json,readonly",
                        "--workdir",
                        "/workspace",
                        IMAGE_ID,
                        "sleep",
                        "infinity",
                    ]
                )
            candidate = result.stdout.strip()
            if not re.fullmatch(r"[0-9a-f]{64}", candidate):
                raise LedgerError("Docker returned no full container identity.")
            info = json.loads(command(["docker", "inspect", candidate]).stdout)[0]
            if info["Id"] != candidate or info["Config"]["Labels"].get("onecrew.attempt") != aid:
                raise LedgerError("Container ownership could not be verified.")
            cid = candidate
            report.update(container_id=cid, cleanup="pending", image=info["Image"])
            report["sandbox"] = sandbox_profile(info, directory)
            save(ledger, report)
            command(["docker", "start", cid])
            inside = ["docker", "exec", "-i", cid]
            # The isolated copy is owned by the host user. Trust only its exact mount in this temporary home.
            command(
                inside
                + [
                    "sh",
                    "-ec",
                    "umask 077; mkdir -p ~/.claude; cp /run/onecrew-login.json ~/.claude/.credentials.json; git config --global --add safe.directory /workspace",
                ]
            )
            head = command(inside + ["git", "rev-parse", "HEAD"]).stdout.strip()
            if head != PIN:
                raise LedgerError("Container sees another source commit.")
            report["host_verification"] = clean_probe(inside)
            if not report["host_verification"]["matched"]:
                raise LedgerError("Independent Python verification did not match the lesson.")
            auth = json.loads(
                command(inside + ["claude", "auth", "status", "--json"], check=False).stdout or "{}"
            )
            if not auth.get("loggedIn") or auth.get("authMethod") != "claude.ai":
                raise LedgerError("Claude subscription login required.")
            with ledger.transaction() as conn:
                _, _, seconds = admitted(ledger, conn, binding["selector"], task["id"])
            control.launched(aid, generation, {"container_id": cid, "session_id": sid})
            launched = True
            tools = "Agent,Read,Grep,Glob,Bash"

            def checkpoint(trace, final):
                report.update(trace=trace, final=final.get("result") or "", status="RUNNING")
                save(ledger, report)

            trace, final, code = collect_stream(
                inside
                + [
                    "claude",
                    "-p",
                    "--model",
                    MODEL,
                    "--session-id",
                    sid,
                    "--output-format",
                    "stream-json",
                    "--verbose",
                    "--forward-subagent-text",
                    "--agents",
                    json.dumps(definitions, ensure_ascii=False),
                    "--permission-mode",
                    "dontAsk",
                    "--strict-mcp-config",
                    "--setting-sources",
                    "project",
                    "--tools",
                    tools,
                    "--allowedTools",
                    tools,
                ],
                sid,
                min(seconds, 600),
                checkpoint,
                prompt=prompt,
            )
            report.update(assess(trace, final, sid, code))
            completed = (
                bool(final) and code == 0 and all(report["checks"].get(role + "_reply") for role in ROLES)
            )
            if not completed:
                report["status"] = "INCOMPLETE"
        except (OSError, ValueError, KeyError, LedgerError, KeyboardInterrupt) as error:
            report.update(
                status="INCOMPLETE",
                error=str(error) if isinstance(error, LedgerError) else type(error).__name__,
            )
        finally:
            if creating and not cid:
                report.update(cleanup="unknown", status="INCOMPLETE")
            # Store the trace before removing its only copy. A storage failure leaves the container for inspection.
            verdict = report["status"]
            if verdict == "PASS":
                report["status"] = "AWAITING_CLEANUP"
            save(ledger, report)
            if launched and not completed:
                # A timeout can leave Claude running in the container. Preserve its home and the snapshot.
                try:
                    freeze = command(["docker", "pause", cid], check=False)
                    report["pause_confirmed"] = freeze.returncode == 0
                except (LedgerError, OSError):
                    report["pause_confirmed"] = False
                report["cleanup"] = "held_for_evidence"
            elif cid:
                try:
                    removed = command(["docker", "rm", "-f", cid], check=False)
                    report["cleanup"] = (
                        "removed"
                        if removed.returncode == 0 and removed.stdout.strip() == cid
                        else "unconfirmed"
                    )
                except (OSError, LedgerError):
                    report["cleanup"] = "unconfirmed"
            if report["cleanup"] == "removed":
                report["status"] = verdict
            if report["cleanup"] in ("not_created", "removed"):
                try:
                    shutil.rmtree(directory)
                except OSError:
                    report.update(status="INCOMPLETE", snapshot_cleanup="unconfirmed", snapshot_path=directory)
            else:
                report["snapshot_path"] = directory
            if report["cleanup"] in ("unknown", "unconfirmed", "held_for_evidence"):
                report["status"] = "INCOMPLETE"
            receipt = save(ledger, report)
            if report["cleanup"] in ("unknown", "unconfirmed", "held_for_evidence"):
                control.unknown(aid, "Docker ownership or cleanup unconfirmed. Inspect " + name)
            else:
                control.finish(
                    aid, generation, {"receipt": receipt, "status": report["status"]}, not_started=not launched
                )
                with ledger.transaction(write=True) as conn:
                    conn.execute(
                        "UPDATE executions SET status=? WHERE task_id=? AND status='queued'",
                        ("completed" if completed and report["status"] == "PASS" else "failed", task["id"]),
                    )
        return report


def run_task(ledger, selector, task_id):
    with task_lock(ledger, task_id):
        with ledger.transaction() as conn:
            task, binding, _ = admitted(ledger, conn, selector, task_id)
        migrate(ledger)
        control = Control(ledger)
        config = control.configure(
            task_id, task["revision"], {"executor": DockerExecutor.declaration.name, "plan": binding}
        )
        fresh = []
        attempt = control.reserve(
            task_id,
            config["revision"],
            "docker-pilot-once",
            {"unit": "docker-pilot"},
            on_reserved=lambda conn, row: fresh.append(row["id"]),
        )
        if not fresh:
            return history_by_task(ledger, task_id, attempt["id"])
        return executors.Dispatcher().send(DockerExecutor(), "start", ledger, control, task, binding, attempt)
