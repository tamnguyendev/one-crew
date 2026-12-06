"""Revision-bound OneCrew work for a single interactive Claude CLI conversation."""
import contextlib
import hashlib
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
import re
import sqlite3
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

from . import cli_stream, team_transport
from .docker_executor import IMAGE_ID, VOLUME, command
from .team_runner import parsed

ROOT = Path(__file__).resolve().parents[3] / "ledger" / "cli-sessions"
SCRIPT = Path(__file__).resolve().parents[2] / "plugins/onecrew/hooks/session_bridge.py"


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def database():
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(ROOT / "sessions.sqlite3", timeout=10)
    db.row_factory = sqlite3.Row
    db.execute(
        "CREATE TABLE IF NOT EXISTS jobs (sid TEXT, cwd TEXT, rev INTEGER, digest TEXT, goal TEXT, plan TEXT, phase TEXT, advice TEXT, report TEXT, detail TEXT, PRIMARY KEY(sid,cwd,rev))"
    )
    db.execute(
        "CREATE TABLE IF NOT EXISTS events (sid TEXT,cwd TEXT,rev INTEGER, kind TEXT, role TEXT, text TEXT)"
    )
    db.execute(
        "CREATE TABLE IF NOT EXISTS workers (sid TEXT,cwd TEXT,rev INTEGER,pid INTEGER,created REAL,PRIMARY KEY(sid,cwd,rev))"
    )
    db.execute(
        "CREATE TABLE IF NOT EXISTS chat_results (sid TEXT,cwd TEXT,rev INTEGER,report_digest TEXT,"
        "state TEXT,PRIMARY KEY(sid,cwd,rev,report_digest))"
    )
    if db.execute("PRAGMA user_version").fetchone()[0] == 0:
        with db:
            db.execute(
                "UPDATE jobs SET phase='login' WHERE phase='failed' AND detail=?",
                (
                    "Claude trong sandbox: Failed to authenticate: OAuth session expired and could not be refreshed",
                ),
            )
            db.execute("PRAGMA user_version=1")
    return db


def required(value, message):
    if not value:
        raise ValueError(message)


def current(db, key):
    return db.execute(
        "SELECT * FROM jobs WHERE sid=? AND cwd=? ORDER BY rev DESC LIMIT 1", key
    ).fetchone()


def event(db, key, rev, kind, role, text):
    db.execute("INSERT INTO events VALUES (?,?,?,?,?,?)", (*key, rev, kind, role, text))


def update(db, key, rev, phase, dest, **fields):
    sets = ["phase=?"] + [k + "=?" for k in fields]
    changed = db.execute(
        "UPDATE jobs SET "
        + ",".join(sets)
        + " WHERE sid=? AND cwd=? AND rev=? AND phase=?",
        (dest, *fields.values(), *key, rev, phase),
    ).rowcount
    required(changed == 1, "Trạng thái đã thay đổi. Mở lại /onecrew.")


def safe_file(cwd, name):
    required(
        isinstance(name, str)
        and name
        and not Path(name).is_absolute()
        and all(
            p not in ("", ".", "..") and not p.startswith(".") for p in name.split("/")
        ),
        "Đường dẫn đầu vào không hợp lệ.",
    )
    path = Path(cwd) / name
    required(
        path.resolve() == path
        and path.is_file()
        and path.stat().st_size <= 1024 * 1024,
        "Tệp cần có trong dự án và tối đa 1 MB: " + name,
    )
    return path


def sandbox_budget(goal, agent_count):
    # Claude CLI enforces --max-turns for each process. WebFetch can add turns.
    turns = 12 if re.search(r"https?://", goal) else 1
    return dict(agent_runs=agent_count, turns_per_agent=turns, lead_turns=1,
                timeout_per_run=480, sandbox_seconds=2100)


def normalize(data, cwd):
    lead = data["lead"]
    agents = data["agents"]
    names = set()
    required(
        isinstance(lead, str) and 0 < len(lead.strip()) <= 12000,
        "Thiếu nội dung CLAUDE.md.",
    )
    required(
        isinstance(agents, list) and 1 <= len(agents) <= 8,
        "Cần 1–8 vai trong kế hoạch.",
    )
    for a in agents:
        required(
            isinstance(a, dict)
            and isinstance(a.get("name"), str)
            and re.fullmatch("[a-z][a-z0-9-]{0,48}", a["name"])
            and a["name"] not in names
            and isinstance(a.get("assignment"), str)
            and 0 < len(a["assignment"].strip()) <= 5000,
            "Vai trùng hoặc thiếu lời giao.",
        )
        names.add(a["name"])
    inputs = data.get("inputs", [])
    required(
        isinstance(inputs, list)
        and len(inputs) <= 40
        and all(isinstance(name, str) for name in inputs)
        and len(set(inputs)) == len(inputs),
        "Danh sách tệp đầu vào không hợp lệ.",
    )
    files = {
        name: hashlib.sha256(safe_file(cwd, name).read_bytes()).hexdigest()
        for name in inputs
    }
    roles = []
    for a in agents:
        assigned = a.get("inputs")
        if assigned is None:
            assigned = [name for name in inputs if name in a["assignment"]] or list(
                inputs
            )
        required(
            isinstance(assigned, list)
            and all(isinstance(name, str) and name in files for name in assigned),
            "Tệp giao cho vai phải nằm trong kế hoạch.",
        )
        role = dict(name=a["name"], assignment=a["assignment"], inputs=assigned)
        for field, limit in (("title", 100), ("summary", 360)):
            if field in a:
                value = a[field]
                required(isinstance(value, str) and 0 < len(value.strip()) <= limit,
                         "Tên vai hoặc tóm tắt phân công quá dài hoặc trống.")
                role[field] = value.strip()
        roles.append(role)
    plan = dict(lead=lead, agents=roles, files=files)
    outcome = data.get("outcome")
    if outcome is not None:
        required(isinstance(outcome, str) and 0 < len(outcome.strip()) <= 1600,
                 "Mô tả kết quả bàn giao cần có từ 1 đến 1600 ký tự.")
        plan["outcome"] = outcome.strip()
    return plan


def materialize(root, plan):
    root.mkdir(exist_ok=True, parents=True)
    (root / "CLAUDE.md").write_text(plan["lead"], encoding="utf-8")
    roles = root / ".claude" / "agents"
    roles.mkdir(parents=True, exist_ok=True)
    for agent in plan["agents"]:
        name = agent["name"]
        (roles / (name + ".md")).write_text(
            f"---\nname: {name}\ndescription: OneCrew task role\n---\n"
            + agent["assignment"],
            encoding="utf-8",
        )


def interrupted(db, key, row):
    if row["phase"] not in ("submitted", "checking", "approved", "running"):
        return False
    lease = db.execute(
        "SELECT pid,created FROM workers WHERE sid=? AND cwd=? AND rev=?",
        (*key, row["rev"]),
    ).fetchone()
    if lease is None:
        return False  # Older lab runs did not track their process.
    if lease["pid"] is None:
        return time.time() - lease["created"] > 60
    try:
        os.kill(lease["pid"], 0)
        return False
    except ProcessLookupError:
        return True


TRACE_MARKER = "\nONECREW_TRACE\n"


def split_report(text, handbacks):
    report, marker, tail = text.partition(TRACE_MARKER)
    links = []
    if marker and report.strip():
        try:
            items = json.loads(tail.strip())
        except ValueError:
            items = []
        for item in items if isinstance(items, list) else []:
            if not isinstance(item, dict):
                continue
            role, source, target = (item.get(k) for k in ("role", "reply_excerpt", "report_excerpt"))
            if (all(isinstance(v, str) and v.strip() for v in (role, source, target))
                    and source in handbacks.get(role, "") and target in report):
                links.append(dict(role=role, reply_excerpt=source, report_excerpt=target))
    return report.rstrip(), links


def show(db, key):
    row = current(db, key)
    if not row:
        return dict(phase="empty")
    if interrupted(db, key, row):
        with db:
            db.execute(
                "UPDATE jobs SET phase='failed',detail=? WHERE sid=? AND cwd=? AND rev=? AND phase=?",
                (
                    "Tiến trình đã dừng trước khi bàn giao. Xem trao đổi đã lưu và chọn Yêu cầu sửa để lập lại kế hoạch.",
                    *key,
                    row["rev"],
                    row["phase"],
                ),
            )
        row = current(db, key)
    view = dict(row)
    view["report_digest"] = (
        hashlib.sha256(row["report"].encode()).hexdigest() if row["report"] else ""
    )
    receipt = db.execute(
        "SELECT state FROM chat_results WHERE sid=? AND cwd=? AND rev=? AND report_digest=?",
        (*key, row["rev"], view["report_digest"]),
    ).fetchone()
    view["chat_result"] = receipt[0] if receipt else ""
    view["auth_mode"] = sandbox_auth_mode(db, key, row["rev"])
    if view["phase"] == "login" and view["auth_mode"] == "subscription":
        view["detail"] = LOGIN_HELP
    view["plan"] = json.loads(view["plan"])
    view["budget"] = view["plan"].get("budget") or sandbox_budget(row["goal"], len(view["plan"]["agents"]))
    view["events"] = [
        dict(e)
        for e in db.execute(
            "SELECT kind,role,text FROM events WHERE sid=? AND cwd=? AND rev=? ORDER BY rowid",
            (*key, row["rev"]),
        )
    ]
    # Older plans recorded the advisor verdict before the explicit ready event existed.
    if not any(e["kind"] == "plan-ready" for e in view["events"]):
        for index, e in enumerate(view["events"]):
            if e["kind"] == "advisor":
                try:
                    verdict = parsed(e["text"])
                except (ValueError, TypeError):
                    continue
                if isinstance(verdict, dict) and verdict.get("verdict") == "PASS":
                    view["events"].insert(index + 1, dict(kind="plan-ready", role="OneCrew", text="Chờ bạn duyệt kế hoạch"))
                    break
    replies = {e["role"]:e["text"] for e in view["events"] if e["kind"] == "reply"}
    view["contributions"] = []
    for e in view["events"]:
        if e["kind"] == "contribution":
            item = json.loads(e["text"])
            if item["report_excerpt"] in row["report"] and item["reply_excerpt"] in replies.get(e["role"], ""):
                view["contributions"].append(item)
    return view


def advise(db, key, row):
    prompt = (
        "Bạn là advisor độc lập. Đối chiếu kế hoạch với yêu cầu, phạm vi, từng vai và khả năng nghiệm thu. "
        'Chỉ đánh giá, không thực thi. Trả JSON {"verdict":"PASS" hoặc "REVISE","note":"lý do tiếng Việt"}. '
        "Sandbox xử lý nội dung prompt, các tệp đã liệt kê và tài liệu web công khai khi cần; trả kết quả dạng văn bản.\n"
        + encode(dict(goal=row["goal"], plan=json.loads(row["plan"])))
    )
    result = team_transport.call("gpt-6-luna", prompt, 120)
    required(not result.get("error"), result.get("error") or "Advisor chưa trả lời.")
    advice = parsed(result["answer"])
    required(
        advice["verdict"] in ("PASS", "REVISE")
        and isinstance(advice["note"], str)
        and advice["note"].strip(),
        "Lời review không hợp lệ.",
    )
    with db:
        event(db, key, row["rev"], "advisor", "gpt-6-luna", result["answer"])
        if advice["verdict"] == "PASS":
            event(db, key, row["rev"], "plan-ready", "OneCrew", "Chờ bạn duyệt kế hoạch")
        update(
            db,
            key,
            row["rev"],
            "checking",
            "ready" if advice["verdict"] == "PASS" else "changes",
            advice=advice["note"],
        )


LOGIN_HELP = "Mở login.command của lab trên Mac để đăng nhập Claude cho sandbox, rồi chọn Chạy lại trong /onecrew."


INSTALL_ACCESS = """
const fs = require('fs');
const login = JSON.parse(fs.readFileSync('/run/claude-login', 'utf8'));
const oauth = login.claudeAiOauth;
if (!oauth || !oauth.accessToken || !(oauth.expiresAt > Date.now() + 60000)) process.exit(42);
delete oauth.refreshToken;
fs.mkdirSync('/home/node/.claude', {recursive:true,mode:0o700});
fs.writeFileSync('/home/node/.claude/.credentials.json', JSON.stringify(login), {mode:0o600});
"""


class SandboxLoginRequired(ValueError):
    """The dedicated lab account must sign in again on the Mac."""


API_HELP = "Mở Nhap-key-Anthropic.command trên Mac để lưu API key trực tiếp của Anthropic vào Keychain, rồi chọn Chạy bằng API key trong /onecrew."
KEYCHAIN_SERVICE = "OneCrew Mac Lab - Anthropic API"
API_LAUNCH = 'export ANTHROPIC_API_KEY="$(cat /home/node/.onecrew-api-key)"; export ANTHROPIC_BASE_URL=https://api.anthropic.com; exec claude "$@"'


def sandbox_auth_mode(db, key, rev):
    record = db.execute(
        "SELECT text FROM events WHERE sid=? AND cwd=? AND rev=? AND kind='sandbox-auth' ORDER BY rowid DESC LIMIT 1",
        (*key, rev),
    ).fetchone()
    return record["text"] if record else "subscription"


def install_api_key(cid):
    result = command(
        [
            "/usr/bin/security",
            "find-generic-password",
            "-s",
            KEYCHAIN_SERVICE,
            "-a",
            "sandbox",
            "-w",
        ],
        check=False,
    )
    value = result.stdout.strip()
    if result.returncode:
        raise SandboxLoginRequired("OneCrew chưa đọc được key từ Keychain. " + API_HELP)
    if not re.fullmatch(r"sk-ant-[A-Za-z0-9_-]+", value):
        raise SandboxLoginRequired(
            "Giá trị trong Keychain chưa đúng định dạng API key Anthropic. " + API_HELP
        )
    # stdin is not part of Docker inspect, shell arguments or OneCrew's event log.
    command(
        [
            "docker",
            "exec",
            "-i",
            cid,
            "sh",
            "-ec",
            "umask 077; cat > /home/node/.onecrew-api-key",
        ],
        data=value,
    )


def sandbox(db, key, row):
    rev = row["rev"]
    plan = json.loads(row["plan"])
    required(
        hashlib.sha256(encode([key, rev, row["goal"], plan]).encode()).hexdigest()
        == row["digest"],
        "Kế hoạch đã thay đổi.",
    )
    budget = plan.get("budget") or sandbox_budget(row["goal"], len(plan["agents"]))
    use_api_key = sandbox_auth_mode(db, key, rev) == "anthropic-api"
    name = "oc-cli-" + uuid.uuid4().hex

    def log(kind, role, text):
        with contextlib.closing(database()) as writer, writer:
            event(writer, key, rev, kind, role, text)

    def run_claude(cid, role, instructions, prompt, web=False):
        preview_row = None

        def preview(text):
            nonlocal preview_row
            with contextlib.closing(database()) as writer, writer:
                if preview_row is None:
                    event(writer, key, rev, "preview", "Lead", text)
                    preview_row = writer.execute("SELECT last_insert_rowid()").fetchone()[0]
                else:
                    writer.execute("UPDATE events SET text=? WHERE rowid=?", (text, preview_row))

        argv = [
            "docker",
            "exec",
            "-i",
            cid,
            "sh", "-ec", cli_stream.DELIVER, "onecrew-inbox",
            *(["sh", "-ec", API_LAUNCH, "onecrew"] if use_api_key else ["claude"]),
            "-p",
            "--model",
            "sonnet",
            "--tools",
            "WebFetch" if web else "",
            "--strict-mcp-config",
            "--setting-sources",
            "",
            "--disable-slash-commands",
            "--max-turns",
            str(budget["turns_per_agent"] if role is not None else budget["lead_turns"]),
            "--output-format",
            "stream-json", "--verbose", "--include-partial-messages",
            "--append-system-prompt",
            instructions,
        ]
        if role is not None:
            definition = {
                role: {
                    "description": "Vai trong kế hoạch đã duyệt",
                    "prompt": instructions,
                    "tools": ["WebFetch"] if web else [],
                }
            }
            argv.extend(["--agents", encode(definition), "--agent", role])
        if web:
            argv.extend(["--allowedTools", "WebFetch"])
        result = cli_stream.read_result(
            argv, data=prompt, timeout=budget["timeout_per_run"],
            on_sent=lambda: log("sent", role or "Lead", "Đã gửi lời giao tới sandbox."),
            on_preview=None if role else preview,
        )
        if use_api_key and result.returncode and not result.stdout.strip():
            raise SandboxLoginRequired(
                "Claude không nhận được yêu cầu API. Kiểm tra key và tài khoản Anthropic. "
                + API_HELP
            )
        try:
            data = json.loads(result.stdout)
        except ValueError:
            raise ValueError(
                "Claude trong sandbox không trả kết quả JSON (mã "
                + str(result.returncode)
                + ")."
            )
        if result.returncode or data.get("is_error"):
            message = str(data.get("result", "")).lower()
            if use_api_key:
                if any(term in message for term in ("credit", "balance", "billing")):
                    raise SandboxLoginRequired(
                        "Kiểm tra số dư và thanh toán trong Anthropic Console, rồi chọn chạy lại bằng API key."
                    )
                if any(
                    term in message
                    for term in (
                        "api key",
                        "api_key",
                        "401",
                        "403",
                        "authenticat",
                        "not logged in",
                    )
                ):
                    raise SandboxLoginRequired(
                        "Anthropic chưa chấp nhận API key. " + API_HELP
                    )
                raise ValueError(
                    "Claude API chưa hoàn tất yêu cầu trong sandbox (mã "
                    + str(result.returncode)
                    + ")."
                )
            if (
                "failed to authenticate" in message
                or "not logged in" in message
                or "oauth session expired" in message
            ):
                raise SandboxLoginRequired(LOGIN_HELP)
        required(
            not result.returncode
            and not data.get("is_error")
            and isinstance(data.get("result"), str)
            and data["result"].strip(),
            "Claude trong sandbox: "
            + str(data.get("result") or data.get("subtype") or result.returncode)[:600],
        )
        return data["result"]

    contents = {}
    for path, sha in plan["files"].items():
        raw = safe_file(key[1], path).read_bytes()
        required(
            hashlib.sha256(raw).hexdigest() == sha,
            "Tệp đã đổi từ khi lập kế hoạch: " + path,
        )
        contents[path] = raw.decode()

    def execute_container(root):
        cid = command(
            [
                "docker",
                "create",
                "--pull=never",
                "--rm",
                "--name",
                name,
                "--label",
                "onecrew.session=" + key[0],
                "--read-only",
                "--user",
                "node",
                "--cap-drop=ALL",
                "--security-opt=no-new-privileges",
                "--pids-limit",
                "256",
                "--tmpfs",
                "/tmp:mode=1777",
                "--tmpfs",
                "/home/node:uid=1000,gid=1000,mode=0700",
                "--mount",
                "type=bind,src=" + str(root) + ",dst=/workspace,readonly",
                *(
                    []
                    if use_api_key
                    else [
                        "--mount",
                        "type=volume,src="
                        + VOLUME
                        + ",dst=/run/claude-login,volume-subpath=.claude/.credentials.json,readonly",
                    ]
                ),
                "--workdir",
                "/workspace",
                IMAGE_ID,
                "sleep",
                str(budget["sandbox_seconds"]),
            ]
        ).stdout.strip()
        try:
            info = json.loads(command(["docker", "inspect", cid]).stdout)[0]
            required(
                info["Image"] == IMAGE_ID
                and info["HostConfig"]["ReadonlyRootfs"]
                and info["Config"]["User"] == "node",
                "Sandbox khác cấu hình đã trình.",
            )
            command(["docker", "start", cid])
            if use_api_key:
                install_api_key(cid)
            else:
                # Only the lab login owns token rotation. A throwaway home must not consume its refresh token.
                login = command(
                    ["docker", "exec", cid, "node", "-e", INSTALL_ACCESS], check=False
                )
                if login.returncode == 42:
                    raise SandboxLoginRequired(LOGIN_HELP)
                required(
                    login.returncode == 0,
                    "Không thể chuẩn bị tài khoản Claude riêng của sandbox.",
                )
            log("sandbox", "OneCrew", "Docker " + cid[:12] + " · nguồn chỉ đọc")

            def collect(agent):
                role = agent["name"]
                assignment = agent["assignment"]
                log("assignment", role, assignment)
                names = agent.get(
                    "inputs", [n for n in contents if n in assignment] or list(contents)
                )
                assigned = {name: contents[name] for name in names}
                data = encode(
                    dict(
                        goal=row["goal"],
                        assignment=assignment,
                        inputs=assigned,
                        source="OneCrew đã đọc nguyên văn các tệp được giao và đối chiếu mã kiểm tra với bản được duyệt.",
                    )
                )
                reply = run_claude(
                    cid,
                    role,
                    assignment + "\nBàn giao bằng tiếng Việt. Nêu phần chưa kiểm được.",
                    data,
                    web=bool(re.search(r"https?://", row["goal"])),
                )
                log("reply", role, reply)
                return role, reply

            with ThreadPoolExecutor(max_workers=min(4, len(plan["agents"]))) as pool:
                handbacks = dict(pool.map(collect, plan["agents"]))
            log("synthesis", "Lead", "Đang tổng hợp các bàn giao.")
            report = run_claude(
                cid,
                None,
                plan["lead"] + "\nViết kết quả cuối cho chủ việc bằng tiếng Việt. "
                "Mở đầu bằng kết quả. Dùng các văn bản nguồn trong inputs để đối chiếu lời trả của từng vai. "
                "Nêu nguồn đóng góp và chỉ nêu giới hạn ảnh hưởng tới yêu cầu. Viết gọn theo phạm vi người dùng giao."
                "\nSau báo cáo, xuống dòng ghi ONECREW_TRACE rồi xuống dòng ghi một mảng JSON. Với mỗi phần đã dùng, ghi "
                "{role,reply_excerpt,report_excerpt}. Chép chính xác một đoạn có nghĩa từ lời trả của vai và đoạn "
                "trong báo cáo sử dụng nó. Vai không dùng thì bỏ qua. Phần này được lưu riêng.",
                encode(
                    dict(
                        goal=row["goal"],
                        handbacks=handbacks,
                        inputs=contents,
                        source="inputs chứa nguyên văn từ tệp người dùng duyệt, đã đối chiếu mã kiểm tra.",
                    )
                ),
            )
        finally:
            command(["docker", "rm", "-f", cid])
        with db:
            report, links = split_report(report, handbacks)
            required(report.strip(), "Trưởng nhóm chưa trả báo cáo.")
            update(db, key, rev, "running", "complete", report=report)
            event(db, key, rev, "final", "Lead", "Kết quả cuối · Chờ bạn duyệt kết quả")
            for link in links:
                event(db, key, rev, "contribution", link["role"], encode(link))

    # Recreate only the reviewed bytes. The human-readable copy may have been edited since review.
    with tempfile.TemporaryDirectory(prefix="onecrew-plan-") as folder:
        root = Path(folder) / "work"
        materialize(root, plan)
        return execute_container(root)


def child(db, key, rev, action):
    initial, active = (
        ("submitted", "checking") if action == "advisor" else ("approved", "running")
    )
    with db:
        update(db, key, rev, initial, active)
        db.execute(
            "UPDATE workers SET pid=? WHERE sid=? AND cwd=? AND rev=?",
            (os.getpid(), *key, rev),
        )
    row = db.execute(
        "SELECT * FROM jobs WHERE sid=? AND cwd=? AND rev=?", (*key, rev)
    ).fetchone()
    try:
        if action == "advisor":
            advise(db, key, row)
        else:
            sandbox(db, key, row)
    except SandboxLoginRequired as exc:
        with db:
            event(db, key, rev, "login", "OneCrew", str(exc))
            update(db, key, rev, active, "login", detail=str(exc))
    except Exception as exc:
        with db:
            update(db, key, rev, active, "failed", detail=str(exc)[:1000])
        raise


def launch(db, key, rev, stage):
    try:
        subprocess.Popen(
            [sys.executable, "-I", "-B", str(SCRIPT), *key, stage, str(rev)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except OSError as exc:
        with db:
            update(
                db,
                key,
                rev,
                "submitted" if stage == "advisor" else "approved",
                "failed",
                detail=str(exc),
            )
        raise


def handle(db, key, verb, data):
    if verb == "show":
        return show(db, key)
    db.execute("BEGIN IMMEDIATE")
    with db:
        row = current(db, key)
        if verb == "propose":
            required(
                not row or row["phase"] in ("draft", "changes", "failed", "next"),
                "Chọn yêu cầu sửa hoặc bắt đầu việc mới trong /onecrew.",
            )
            plan = normalize(data, key[1])
            rev = row["rev"] + 1 if row else 1
            goal = data["goal"]
            required(
                isinstance(goal, str) and 0 < len(goal.strip()) <= 32000,
                "Thiếu yêu cầu ban đầu.",
            )
            plan["budget"] = sandbox_budget(goal, len(plan["agents"]))
            sha = hashlib.sha256(encode([key, rev, goal, plan]).encode()).hexdigest()
            materialize(ROOT / key[0] / sha, plan)
            db.execute(
                "INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?,?,?)",
                (*key, rev, sha, goal, encode(plan), "submitted", "", "", ""),
            )
        else:
            required(
                row and row["digest"] == data["digest"],
                "Phiên hoặc bản kế hoạch đã thay đổi.",
            )
            rev = row["rev"]
            if verb in ("chat-claim", "chat-queued", "chat-refused"):
                report_hash = data.get("report_digest")
                required(row["phase"] in ("complete", "accepted") and row["report"] and
                         report_hash == hashlib.sha256(row["report"].encode()).hexdigest(),
                         "Kết quả đã thay đổi.")
                identity = (*key, rev, report_hash)
                if verb == "chat-claim":
                    claimed = db.execute("INSERT OR IGNORE INTO chat_results VALUES (?,?,?,?,'pending')",
                                         identity).rowcount == 1
                    return dict(show(db, key), chat_claimed=claimed)
                if verb == "chat-queued":
                    db.execute("UPDATE chat_results SET state='queued' WHERE sid=? AND cwd=? AND rev=? "
                               "AND report_digest=? AND state='pending'", identity)
                else:
                    db.execute("DELETE FROM chat_results WHERE sid=? AND cwd=? AND rev=? AND report_digest=? "
                               "AND state='pending'", identity)
            elif verb in ("approve", "approve-api"):
                if row["phase"] in ("approved", "running", "complete", "accepted"):
                    return show(db, key)
                update(db, key, rev, "ready", "approved")
                event(db, key, rev, "approval", "Chủ việc", row["digest"])
            elif verb in ("retry", "retry-api"):
                update(db, key, rev, "login", "approved", detail="")
                event(db, key, rev, "previous-error", "OneCrew", row["detail"])
                event(db, key, rev, "retry", "Chủ việc", row["digest"])
            elif verb == "change":
                required(
                    row["phase"]
                    in ("ready", "changes", "failed", "login", "complete", "accepted"),
                    "Chưa thể sửa ở trạng thái này.",
                )
                update(db, key, rev, row["phase"], "draft")
            elif verb == "new":
                update(db, key, rev, "accepted", "next")
            elif verb == "edit-report":
                required(
                    row["phase"] == "complete", "Chỉ sửa được báo cáo đang chờ duyệt."
                )
                original = row["report"]
                required(
                    data.get("report_digest")
                    == hashlib.sha256(original.encode()).hexdigest(),
                    "Báo cáo đã đổi. Mở lại /onecrew.",
                )
                request = data.get("request")
                required(isinstance(request, str) and request.strip() and len(request) <= 32000, "Thiếu lời yêu cầu sửa.")
                old, new = data.get("old"), data.get("new")
                required(
                    isinstance(old, str)
                    and old
                    and original.count(old) == 1
                    and isinstance(new, str)
                    and old != new,
                    "Đoạn cần sửa phải xuất hiện đúng một lần trong báo cáo.",
                )
                changed = original.replace(old, new, 1)
                required(
                    changed.strip() and len(changed) <= 200000,
                    "Nội dung báo cáo sau khi sửa không hợp lệ.",
                )
                update(db, key, rev, "complete", "complete", report=changed)
                event(
                    db,
                    key,
                    rev,
                    "report-edit",
                    "OneCrew",
                    encode(dict(old=old, new=new, request=request)),
                )
            elif verb == "accept":
                report_digest = hashlib.sha256(row["report"].encode()).hexdigest()
                if "report_digest" in data:
                    current_report = data["report_digest"] == report_digest
                else:
                    # Older clients only identify the plan. That suffices until its report is edited.
                    current_report = not db.execute(
                        "SELECT 1 FROM events WHERE sid=? AND cwd=? AND rev=? AND kind='report-edit' LIMIT 1",
                        (*key, rev),
                    ).fetchone()
                required(current_report, "Mở lại /onecrew để duyệt đúng nội dung đang hiển thị.")
                update(db, key, rev, "complete", "accepted")
                event(db, key, rev, "acceptance", "Chủ việc", row["digest"])
            else:
                raise ValueError("Lệnh không hợp lệ.")
        if verb in ("approve-api", "retry-api"):
            event(db, key, rev, "sandbox-auth", "Chủ việc", "anthropic-api")
        if verb in ("propose", "approve", "retry", "approve-api", "retry-api"):
            db.execute(
                "INSERT OR REPLACE INTO workers VALUES (?,?,?,NULL,?)",
                (*key, rev, time.time()),
            )
    if verb in ("propose", "approve", "retry", "approve-api", "retry-api"):
        launch(db, key, rev, "advisor" if verb == "propose" else "worker")
    return show(db, key)


def main():
    sid, cwd, verb = sys.argv[1:4]
    required(str(uuid.UUID(sid)) == sid, "Phiên Claude không hợp lệ.")
    key = (sid, str(Path(cwd).resolve()))
    with contextlib.closing(database()) as db:
        if verb in ("worker", "advisor"):
            child(db, key, int(sys.argv[4]), verb)
            return
        print(
            encode(
                handle(db, key, verb, json.load(sys.stdin) if verb != "show" else {})
            )
        )
