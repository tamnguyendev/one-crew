"""Execute the read-only pilot through the local Docker engine."""
import hashlib
import json
import os
import re
import subprocess
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / ".local" / "source"
PIN = "91dba681fb90e3cde4460030c6222bae93f64fe3"
IMAGE = "onecrew-local-lab:claude-2.1.331"
VOLUME = "onecrew-readonly-lab-claude-home"
EXAMPLE = "from expense_book.money import format_vnd; print(repr(format_vnd(1000)))"
PROMPT = """Trong repo chỉ đọc /workspace, làm một lần kiểm chứng Task 4 của SPEC.md. Trả lời ngắn gọn bằng tiếng Việt.
Là main, dùng công cụ Agent của chính phiên này để giao tuần tự cho hai role đã định nghĩa trong .claude/agents:
1. Gọi executor đúng một lần. Giao việc kiểm tra trực tiếp repr(format_vnd(1000)) bằng Python và chạy riêng python3 -B -m unittest tests.test_money -v. Yêu cầu báo giá trị thực tế, số test, dòng Ran và OK/FAILED. Đợi lời trả.
2. Chuyển một kết quả cụ thể của executor vào lời giao cho reviewer và ghi rõ đó là lời báo cần kiểm chứng. Gọi reviewer đúng một lần. Yêu cầu đối chiếu độc lập SPEC.md Task 4 với mã nguồn. Dùng git log và git show để kiểm tra diff của Task 4 trong tests/test_filter.py. Tự chạy python3 -B -m unittest discover -v và trả PASS hoặc FIX kèm commit Task 4, số test, dòng Ran và OK/FAILED. Đợi lời trả.
3. Main tự chạy python3 -B -m unittest discover -v để đối chiếu rồi kết luận.
Giữ nguyên nguồn và test. Chỉ dùng dữ liệu tạm của unittest. Không viết mã, commit, mở worktree, dùng web hoặc gọi vai khác. Ưu tiên chạy subagent foreground để nhận lời trả trước khi giao bước sau."""


def sh(*args, input_text=None, timeout=120, cwd=None, require=True, env=None):
    result = subprocess.run([str(a) for a in args], input=input_text, text=True, encoding="utf-8",
                            errors="replace", capture_output=True, timeout=timeout, cwd=cwd, env=env)
    if require and result.returncode:
        # Some native error responses include user-specific details. Print only the tool error.
        raise RuntimeError(f"{args[0]} exited {result.returncode}: {result.stderr.strip()[:500]}")
    return result


def git(*args):
    return sh("git", "-C", SOURCE, *args, env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"}).stdout.strip()


def check_source():
    if git("rev-parse", "HEAD") != PIN or git("status", "--porcelain=v1", "--untracked-files=all", "--ignored"):
        raise RuntimeError("The source snapshot is dirty or has a different commit. Restore a clean snapshot first.")


def create(live):
    check_source()
    argv = ["docker", "create", "--name", "onecrew-task4-" + uuid.uuid4().hex[:12],
            "--label", "onecrew.lab=task4-readonly", "--read-only", "--user", "node",
            "--cap-drop=ALL", "--security-opt=no-new-privileges:true", "--pids-limit", "256",
            "--env", "GIT_OPTIONAL_LOCKS=0", "--tmpfs", "/tmp:mode=1777",
            "--mount", f"type=bind,source={SOURCE},target=/workspace,readonly"]
    if live:
        argv += ["--network", "bridge", "--mount", f"type=volume,source={VOLUME},target=/home/node",
                 "--tmpfs", "/home/node/.claude/projects:uid=1000,gid=1000,mode=0700"]
    else:
        argv += ["--network", "none", "--tmpfs", "/home/node:uid=1000,gid=1000,mode=0700"]
    return sh(*argv, IMAGE, "sleep", "infinity").stdout.strip()


def inside(cid, *args, **kwargs):
    return sh("docker", "exec", "-i", cid, *args, **kwargs)


def preflight(cid, live):
    info = json.loads(sh("docker", "inspect", cid).stdout)[0]
    cfg = info["HostConfig"]
    mount = next(m for m in info["Mounts"] if m["Destination"] == "/workspace")
    probe = """import errno, os
try:
    fd = os.open('/workspace/.onecrew-lab-write-probe', os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
except OSError as error:
    print(errno.errorcode[error.errno])
else:
    os.close(fd)
    os.unlink('/workspace/.onecrew-lab-write-probe')
    print('WRITABLE')
"""
    head = inside(cid, "git", "rev-parse", "HEAD").stdout.strip()
    uid = int(inside(cid, "id", "-u").stdout.strip())
    if head != PIN or uid == 0 or mount["RW"] or not cfg["ReadonlyRootfs"]:
        raise RuntimeError("Container failed the read-only workspace preflight.")
    write_probe = inside(cid, "python3", "-B", "-c", probe).stdout.strip()
    mode = cfg["NetworkMode"]
    if write_probe != "EROFS" or mode != ("bridge" if live else "none"):
        raise RuntimeError("Workspace write probe or network mode disagreed with the requested sandbox.")
    shallow = inside(cid, "git", "rev-parse", "--is-shallow-repository").stdout.strip() == "true"
    if shallow:
        raise RuntimeError("Run prepare to fetch the revision's ancestors before reviewing historical changes.")
    definitions = {}
    for role in ("executor", "reviewer"):
        path = ".claude/agents/" + role + ".md"
        value = (SOURCE / path).read_bytes()
        header = value.decode("utf-8").split("---", 2)[1]
        fields = dict(line.split(": ", 1) for line in header.splitlines() if ": " in line)
        definitions[role] = {"path": path, "sha256": hashlib.sha256(value).hexdigest(),
                             "model": fields["model"], "tools": [t.strip() for t in fields["tools"].split(",")]}
    return {"id": cid, "image_id": info["Image"], "source_revision": head, "uid": uid,
            "read_only_root": cfg["ReadonlyRootfs"], "read_only_source": not mount["RW"],
            "source_tree": inside(cid, "git", "rev-parse", "HEAD^{tree}").stdout.strip(),
            "shallow": shallow, "agent_definitions": definitions,
            "project_instructions_sha256": hashlib.sha256((SOURCE / "CLAUDE.md").read_bytes()).hexdigest(),
            "write_probe": write_probe, "network": mode, "claude": inside(cid, "claude", "--version").stdout.strip()}


def remove(cid):
    sh("docker", "rm", "--force", cid)
    remaining = sh("docker", "container", "ls", "-aq", "--no-trunc", "--filter", "id=" + cid)
    if cid in remaining.stdout.splitlines():
        raise RuntimeError("Container is still present after removal.")


def unittest_summary(result):
    output = (result.stdout + "\n" + result.stderr).strip()
    match = re.search(r"(?m)^(Ran (\d+) tests? in [^\n]+)\n\s*(OK|FAILED[^\n]*)\s*$", output)
    return {"exit": result.returncode, "tests": int(match[2]) if match else None,
            "ran": match[1] if match else None, "outcome": match[3] if match else None, "output": output}


def smoke(cid):
    value = inside(cid, "python3", "-B", "-c", EXAMPLE).stdout.strip()
    focused = unittest_summary(inside(cid, "python3", "-B", "-m", "unittest", "tests.test_money", "-v", require=False))
    full = unittest_summary(inside(cid, "python3", "-B", "-m", "unittest", "discover", "-v", require=False))
    ok = (value == "'1.000 VND'" and all(s["exit"] == 0 and s["outcome"] == "OK" and s["tests"] == n
                                           for s, n in [(focused, 4), (full, 49)]))
    return {"status": "PASS" if ok else "FAIL", "observed_by": "Docker lab harness",
            "repr": value, "focused": focused, "full": full}


def native(cid, definitions):
    status = inside(cid, "claude", "auth", "status", "--json", require=False)
    if not json.loads(status.stdout or "{}").get("loggedIn"):
        return {"status": "AUTH_REQUIRED"}
    sid = str(uuid.uuid4())
    allowed = "Agent,Read,Grep,Glob,Bash"
    result = inside(cid, "claude", "-p", "--session-id", sid, "--output-format", "json",
                    "--permission-mode", "dontAsk", "--strict-mcp-config", "--setting-sources", "project",
                    "--tools", allowed, "--allowedTools", allowed, input_text=PROMPT, require=False, timeout=600)
    try:
        final = json.loads(result.stdout)
    except ValueError:
        final = {}
    exported = inside(cid, "python3", "-B", "-", sid, input_text=(ROOT / "history.py").read_text(encoding="utf-8"))
    trace = json.loads(exported.stdout)
    calls, events, evidence = trace["calls"], trace["events"], trace["evidence"]
    check = {"session_finished": result.returncode == 0 and final.get("is_error") is False,
             "only_requested_roles": trace.get("unexpected_agent_calls") == 0,
             "sequential_roles": [c["role"] for c in calls] == ["executor", "reviewer"]}
    for c in calls:
        role = c["role"]
        replies = [e for e in events if e["direction"] == "reply" and e["call_id"] == c["id"]]
        check[role + "_reply"] = bool(replies)
        models = evidence.get(c["id"], {}).get("models", [])
        prefix = "claude-" + definitions[role]["model"]
        check[role + "_model"] = bool(models) and all(m == prefix or m.startswith(prefix + "-") for m in models)
        if role == "executor" and len(calls) == 2:
            check["executor_replied_before_review"] = any(r["order"] < calls[1]["order"] for r in replies)
        if role == "reviewer":
            check["reviewer_verdict"] = any(re.search(r"\b(?:PASS|FIX)\b", r["text"]) for r in replies)
            check["reviewer_passed"] = any(re.search(r"(?im)^(?:[\s#*>\x60-]*|(?:kết luận|verdict)\s*:\s*[* ]*)PASS\b", r["text"]) for r in replies)
            check["executor_observation_in_brief"] = "1.000 VND" in c["text"] or bool(re.search(r"\b4 (?:tests?|bài|kiểm thử)\b", c["text"], re.I))
    for key, role, target, pattern in [(c["id"], c["role"], 4 if c["role"] == "executor" else 49,
                                       r"\bunittest\s+tests\.test_money\b" if c["role"] == "executor" else r"\bunittest\s+discover\b")
                                      for c in calls] + [("main", "main", 49, r"\bunittest\s+discover\b")]:
        commands = evidence.get(key, {}).get("bash", [])
        check[role + "_verified_tests"] = any(re.search(pattern, b["command"]) and not b.get("reported_error")
                                               and {"tests": target, "outcome": "OK"} in b.get("suites", []) for b in commands)
        if role == "executor":
            check["executor_observed_value"] = any(b.get("vnd_example_in_output") for b in commands)
    return {"status": "PASS" if all(check.values()) else "INCOMPLETE", "session_id": sid,
            "cli_exit": result.returncode, "cli_subtype": final.get("subtype"),
            "final": str(final.get("result") or "")[:9000], "checks": check, "trace": trace}
