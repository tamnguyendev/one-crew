#!/usr/bin/env python3
"""Run the isolated lesson lab and reopen its evidence from the host."""
import argparse
import datetime as dt
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import uuid
from pathlib import Path

import sandbox
from sandbox import PIN, ROOT, SOURCE, sh

LOCAL = ROOT / ".local"
LEDGER = LOCAL / "ledger"
RUNS = ROOT / "runs"
ONECREW = Path(os.environ.get("ONECREW_REPO", ROOT.parents[2] / "one-crew")).resolve()
LESSON = Path(os.environ.get("LESSON_REPO", ROOT.parent / "lesson-1.1")).resolve()
KEY = "local-docker-task4-readonly-91dba68"


def oc(*args, require=True):
    temp = str(LOCAL / "tmp")
    env = {**os.environ, "ONECREW_ACTOR": os.environ.get("ONECREW_ACTOR", "user"), "TEMP": temp, "TMP": temp}
    return sh(sys.executable, "-B", "-m", "onecrew", "--project", SOURCE, "--state-root", LEDGER,
              *args, cwd=ONECREW, env=env, require=require)


def task_id():
    db = LEDGER / "ledger.sqlite3"
    if db.is_file():
        with sqlite3.connect(db.as_uri() + "?mode=ro", uri=True) as conn:
            row = conn.execute("SELECT id FROM tasks WHERE request_key=? AND project_path=?",
                               (KEY, str(SOURCE))).fetchone()
            if row:
                return row[0]
    return None


def connect(task):
    return json.loads(oc("entry", "connect", task, "--json").stdout)


def prepare():
    for path in [LOCAL, LOCAL / "tmp", RUNS]:
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not SOURCE.exists():
        sh("git", "init", "--quiet", SOURCE)
    current = sh("git", "-C", SOURCE, "rev-parse", "--verify", "HEAD", require=False)
    if current.returncode:
        if sh("git", "-C", SOURCE, "ls-files", "--others", "--exclude-standard").stdout.strip():
            raise RuntimeError("The empty Git snapshot has user files; inspect .local/source first.")
        sh("git", "-C", SOURCE, "fetch", "--no-tags", LESSON, PIN)
        sh("git", "-C", SOURCE, "checkout", "--detach", PIN)
    sandbox.check_source()
    if sandbox.git("rev-parse", "--is-shallow-repository") == "true":
        sh("git", "-C", SOURCE, "fetch", "--no-tags", "--unshallow", LESSON, PIN)
    if not task_id():
        result = oc("job", "submit", "--mode", "work", "--contract", ROOT / "contract.json",
                    "--provider", "claude", "--key", KEY, "--start", "--terminal", require=False)
        (LOCAL / "onecrew-submit.txt").write_text(result.stdout + result.stderr, encoding="utf-8")
    task = task_id()
    if not task:
        raise RuntimeError("No OneCrew task receipt. Inspect .local/onecrew-submit.txt.")
    sh("docker", "build", "--tag", sandbox.IMAGE, ROOT, timeout=900)
    print(f"Source {PIN}\nTask {task}\nOneCrew execution {connect(task)['task']['execution']}")


def save(path, text):
    tmp = path.with_name("." + path.name + "-" + uuid.uuid4().hex)
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def render(report, role=None):
    lines = [f"# {report['kind']} · {report['status']}", "", f"Task {report['task_id']}",
             f"Source {report['revision']}", f"Owner of this run: {report['execution_owner']}",
             f"Task container removed: {report['container_removed']}", ""]
    smoke = report.get("smoke")
    if smoke:
        lines += [f"Docker harness observed {smoke['repr']}", ""]
        for name in ["focused", "full"]:
            item = smoke[name]
            lines += [f"{name}: {item['ran']} / {item['outcome']}", ""]
    live = report.get("native", {})
    trace = live.get("trace", {})
    calls = trace.get("calls", [])
    if calls:
        lines += ["Agents in this run: " + ", ".join(c["role"] for c in calls), ""]
    for e in trace.get("events", []):
        if role and role not in (e["from"], e["to"]):
            continue
        lines += [f"## {e['from']} → {e['to']}", "",
                  f"{e['at']} · {e['source']} · {e['source_id']}", "", e["text"], ""]
    if live.get("final") and not role:
        lines += ["## Main conclusion", "", live["final"], ""]
    if live.get("checks") and not role:
        lines += ["## Native evidence", ""] + [f"- {k}: {v}" for k, v in live["checks"].items()]
    if report.get("error"):
        lines += ["", report["error"]]
    return "\n".join(lines).strip() + "\n"


def register(folder, report):
    task = report["task_id"]
    ref = str((folder / "report.json").relative_to(ROOT))
    summary = (f"External local Docker lab {report['kind']}: {report['status']}. "
               f"Container removal verified: {report['container_removed']}. "
               f"Read the host report and history.md beside it. SHA-256: "
               + hashlib.sha256((folder / "report.json").read_bytes()).hexdigest())
    if "smoke" in report:
        s = report["smoke"]
        summary += f" Harness suites: {s['focused']['tests']} ({s['focused']['outcome']}), {s['full']['tests']} ({s['full']['outcome']})."
    save(folder / "entry-note.txt", summary)
    for attempt in range(3):
        before = connect(task)
        receipt = next((n for n in before["notes"]["items"] if n["request_id"] == folder.name), None)
        if receipt:
            break
        response = oc("entry", "note", task, "--revision", before["revision"], "--request-id", folder.name,
                      "--kind", "proposal", "--file", folder / "entry-note.txt",
                      "--source", "Local Docker lab adapter (external evidence)", "--reference", ref, "--json", require=False)
        receipt = json.loads(response.stdout)
        if response.returncode == 0:
            break
        reason = receipt.get("error", "Failed to attach report.")
        if "Stale entry context" not in reason or attempt == 2:
            raise RuntimeError(reason)
    if receipt["provenance"]["reference"] != ref or receipt["summary"] != summary or receipt["action_applied"] is not False:
        raise RuntimeError("Unexpected OneCrew entry note receipt.")
    readback = connect(task)
    if not any(x.get("request_id") == folder.name for x in readback["notes"]["items"]):
        raise RuntimeError("Evidence reference missing on OneCrew readback.")
    save(folder / "onecrew-receipt.json", json.dumps(receipt, ensure_ascii=False, indent=2) + "\n")


def trial(kind):
    task = task_id()
    if not task:
        raise RuntimeError("Run the prepare command first.")
    state = connect(task)["task"]
    if state["dispatch_enabled"] or state["execution"] != "queued":
        raise RuntimeError("A OneCrew controller may own execution. Inspect task status before starting an external trial.")
    now = dt.datetime.now(dt.timezone.utc)
    name = now.strftime("%Y%m%dT%H%M%SZ") + "-" + kind + "-" + uuid.uuid4().hex[:8]
    folder = RUNS / task / name
    folder.mkdir(parents=True, mode=0o700)
    report = {"schema_version": 1, "kind": kind, "task_id": task, "run_id": name, "started_at": now.isoformat(),
              "revision": PIN, "execution_owner": "local Docker lab adapter", "container_removed": False,
              "onecrew_execution_at_start": state["execution"], "status": "INCOMPLETE"}
    cid = None
    try:
        cid = sandbox.create(kind == "native")
        report["container_id"] = cid
        sh("docker", "start", cid)
        report["sandbox"] = sandbox.preflight(cid, kind == "native")
        result = sandbox.native(cid, report["sandbox"]["agent_definitions"]) if kind == "native" else sandbox.smoke(cid)
        report[kind] = result
        report["status"] = result["status"]
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        report["error"] = str(exc)[:750]
    finally:
        if cid:
            try:
                sandbox.remove(cid)
                report["container_removed"] = True
            except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
                report["cleanup_error"] = str(exc)[:500]
                report["status"] = "INCOMPLETE"
        report["finished_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
        save(folder / "report.json", json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        save(folder / "history.md", render(report))
    print(f"{report['status']}  {folder / 'report.json'}", flush=True)
    register(folder, report)
    return 0 if report["status"] == "PASS" else 1


def from_task(task, role):
    packet = connect(task)
    if packet["task"]["id"] != task:
        raise RuntimeError("OneCrew returned a different task.")
    run_root = (RUNS / task).resolve()
    choices = []
    for note in reversed(packet["notes"]["items"]):
        source = note["provenance"]
        if source["source"] != "Local Docker lab adapter (external evidence)":
            continue
        path = (ROOT / source["reference"]).resolve()
        if path.name != "report.json" or run_root not in path.parents or not path.is_file():
            continue
        blob = path.read_bytes()
        if hashlib.sha256(blob).hexdigest() not in note["summary"]:
            raise RuntimeError("Host report hash disagrees with the note in OneCrew.")
        report = json.loads(blob)
        if report["task_id"] == task:
            choices.append((path, report["kind"]))
    for path, kind in choices:
        if kind == "native":
            return path
    if choices and not role:
        return choices[0][0]
    raise RuntimeError("No matching report among this task's five recent OneCrew notes. Use list to open an older saved run.")


def show(path, role, task):
    if path is not None and task is not None:
        raise ValueError("Choose a saved report path or a OneCrew task ID.")
    if task is not None:
        path = from_task(task, role)
    if path is None:
        candidates = sorted(RUNS.glob("TASK-*/*/report.json"), key=lambda p: p.parent.name)
        native = [p for p in candidates if "-native-" in p.parent.name]
        if not candidates:
            raise RuntimeError("No saved run. Use smoke or run first.")
        path = (native or candidates)[-1]
    if path.is_dir():
        path = path / "report.json"
    report = json.loads(path.read_text(encoding="utf-8"))
    if role and not any(c["role"] == role for c in report.get("native", {}).get("trace", {}).get("calls", [])):
        raise RuntimeError(f"No recorded assignment for {role} in this run.")
    print(render(report, role))
    receipt_path = path.with_name("onecrew-receipt.json")
    if receipt_path.is_file():
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest not in receipt["summary"]:
            raise RuntimeError("Saved report hash does not match the OneCrew note receipt.")
        print("OneCrew note:", receipt["provenance"]["reference"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    for name in ("prepare", "smoke", "run", "list"):
        subs.add_parser(name)
    viewer = subs.add_parser("show")
    viewer.add_argument("report", nargs="?", type=Path)
    viewer.add_argument("--role", choices=["executor", "reviewer"])
    viewer.add_argument("--task", help="Resolve and verify the host report through a OneCrew entry note.")
    args = parser.parse_args()
    os.umask(0o077)
    if args.command == "prepare":
        prepare()
    elif args.command == "show":
        show(args.report, args.role, args.task)
    elif args.command == "list":
        for path in sorted(RUNS.glob("TASK-*/*/report.json")):
            report = json.loads(path.read_text(encoding="utf-8"))
            print(f"{report['kind']:6}  {report['status']:13} {path.relative_to(ROOT)}")
    else:
        return trial("native" if args.command == "run" else "smoke")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, ValueError, sqlite3.Error, subprocess.SubprocessError) as error:
        sys.exit(str(error))
