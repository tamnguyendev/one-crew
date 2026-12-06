"""Resolve the latest assignment of this project in the local Docker lab's ledger."""
import hashlib
import json
import sqlite3
import sys
from pathlib import Path


def latest(cwd, lab, mode="result"):
    store = lab / ".local/ledger/ledger.sqlite3"
    if not store.is_file():
        return {}
    with sqlite3.connect(store.as_uri()+"?mode=ro", uri=True) as db:
        db.row_factory = sqlite3.Row
        if mode == "plan":
            bound = db.execute("""SELECT t.id FROM tasks t WHERE t.project_path=? AND t.request_key NOT LIKE 'plan%'
                AND t.request_key NOT LIKE 'verifier-%' ORDER BY t.created_at DESC,t.id DESC LIMIT 1""",(str(cwd.resolve()),)).fetchone()
            if bound:
                sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
                from onecrew.ledger import Ledger
                from onecrew.v2.team_runner import selected_packet
                from onecrew.v2.research_packet import load
                directory = selected_packet(Ledger(cwd,store.parent),bound[0])
                if directory:
                    packet = load(cwd,directory)
                    return {"directory":str(cwd/directory),"revision":packet["revision"]}

            roots = db.execute("""SELECT t.id,t.request_key,t.project_id,e.payload FROM tasks t
                JOIN events e ON t.id=e.task_id WHERE t.project_path=? AND t.request_key LIKE 'plan-ns:%'
                AND e.kind IN ('plan.proposed','plan.amended') ORDER BY e.seq DESC LIMIT 1""", (str(cwd.resolve()),)).fetchone()
            if not roots:
                return {}
            event = json.loads(roots["payload"])
            name = roots["request_key"].split(":",1)[1]
            packet = store.parent/"plans"/roots["project_id"]/name/("v"+str(event["revision"])+".team")
            return {"directory":str(packet) if packet.is_dir() else None, "plan": name, "revision":event["revision"]}
        task = db.execute("""SELECT t.id,t.payload,e.status FROM tasks t LEFT JOIN executions e ON e.task_id=t.id
            WHERE t.project_path=? AND t.request_key NOT LIKE 'plan:%' AND t.request_key NOT LIKE 'plan-ns:%'
            AND t.request_key NOT LIKE 'verifier-%' ORDER BY t.created_at DESC,t.id DESC LIMIT 1""", (str(cwd.resolve()),)).fetchone()
        if not task:
            return {}
        task_id = task["id"]
        goal = json.loads(task["payload"]).get("goal", "")
        result = {"task":task_id, "goal":goal, "state":task["status"] or "queued"}
        team = db.execute("SELECT payload FROM events WHERE task_id=? AND kind='team.result' ORDER BY seq DESC LIMIT 1", (task_id,)).fetchone()
        if team:
            sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
            from onecrew.snapshots import Snapshots
            record = json.loads(team[0])
            blobs = Snapshots(store.parent)
            from plugins.onecrew.hooks.team_view import present_team
            view = present_team(record, blobs, mode, task_id)
            if mode.startswith("team-"):
                return view
            result["team"] = view
            return result
        if db.execute("SELECT 1 FROM requests WHERE task_id=? AND json_extract(payload,'$.action.type')='research.assignment_review'",(task_id,)).fetchone():
            sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
            from onecrew.ledger import Ledger
            from onecrew.v2.team_runner import check, selected_packet
            from onecrew.v2.research_packet import load
            ledger = Ledger(cwd,store.parent)
            packet = load(cwd,selected_packet(ledger,task_id))
            facts = check(ledger,task_id,packet)
            if facts["blockers"]:
                intro = f"Đã duyệt nội dung bản {facts['revision']}. " if facts['content_approved'] else ""
                result["state"] = intro+" ".join(facts["blockers"])
        latest_error = db.execute("SELECT payload FROM events WHERE task_id=? AND kind='team.stopped' ORDER BY seq DESC LIMIT 1",(task_id,)).fetchone()
        if latest_error:
            result["state"] = json.loads(latest_error[0])["reason"]
        rows = db.execute("SELECT kind,payload FROM events WHERE task_id=? AND kind IN ('docker.pilot','entry.note') ORDER BY seq DESC", (task_id,))
        for row in rows:
            event = json.loads(row["payload"])
            if row["kind"] == "docker.pilot":
                result["state"] = event["status"]
                for file in (lab/"runs"/task_id/event["attempt"]).glob("*/onecrew-history.json"):
                    data = json.loads(file.read_bytes())
                    # The ledger blob is canonical JSON, the export uses a presentation encoding.
                    canonical = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",",":")).encode()
                    ref = event["blob"]
                    if hashlib.sha256(canonical).hexdigest() != (ref.get("sha256") if isinstance(ref,dict) else ref):
                        continue
                    if data["task_id"] == task_id and file.parent.name == data["session_id"]:
                        result["directory"] = str(file.parent)
                        if data.get("parent"):
                            parent = lab.joinpath("runs", *data["parent"])
                            linked = parent/"onecrew-final/onecrew-history.json"
                            if linked.is_file() and json.loads(linked.read_bytes()) == data:
                                result["directory"] = str(parent)
                        break
                if "directory" not in result and event["status"] in ("PASS","INCOMPLETE"):
                    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
                    from onecrew.v2.docker_executor import history_by_task
                    from onecrew.v2.lint import ReadOnlyLedger
                    report = history_by_task(ReadOnlyLedger(cwd, store.parent), task_id, event["attempt"])
                    if report.get("final") and report.get("trace"):
                        result["coding"] = {"final": report["final"], "events": report["trace"]["events"],
                                            "status": report["status"], "revision": report["source"]}
                return result
            source = event.get("provenance", {})
            if source.get("source") != "Local Docker lab adapter (external evidence)":
                continue
            path = (lab/source["reference"]).resolve()
            if not path.is_relative_to(lab/"runs"/task_id) or path.name != "report.json" or not path.is_file():
                continue
            raw = path.read_bytes()
            report = json.loads(raw)
            if report.get("kind") != "native":
                continue
            if (report["task_id"] != task_id or not event["summary"].endswith(hashlib.sha256(raw).hexdigest())
                    or json.loads((path.parent/"onecrew-receipt.json").read_bytes()) != event):
                raise ValueError("Hồ sơ báo cáo khác biên nhận của task.")
            return dict(result, directory=str(path.parent))
        return result


if __name__ == "__main__":
    print(json.dumps(latest(Path(sys.argv[1]), Path(__file__).resolve().parents[5], sys.argv[2] if len(sys.argv)>2 else "result"), ensure_ascii=False))
