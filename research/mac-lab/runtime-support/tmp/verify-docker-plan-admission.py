import datetime, json, os, pathlib, sqlite3, subprocess, sys
base = pathlib.Path.cwd()
work = base/".local/product-docker-runner"
state = base/".local/ledger"
review = base/"onecrew-plan"
draft = json.loads((review/"plan-record.json").read_text())
sol = draft["contract"]["solution_ref"]
root = draft["anchor_task"]
env = dict(os.environ, ONECREW_ACTOR="codex")
def snapshot():
    with sqlite3.connect((state/"ledger.sqlite3").as_uri()+"?mode=ro", uri=True) as db:
        project, = db.execute("SELECT project_id FROM tasks WHERE id=?", (root,)).fetchone()
        keys = [row[0] for row in db.execute("SELECT id FROM tasks WHERE project_id=? ORDER BY id", (project,))]
        attempts = db.execute("SELECT count(*) FROM attempts a JOIN tasks t ON t.id=a.task_id WHERE t.project_id=?", (project,)).fetchone()[0] if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='attempts'").fetchone() else 0
        return {"project_tasks":keys,"execution_attempts":attempts}
def run(argv):
    result=subprocess.run(argv, cwd=work, env=env, text=True, capture_output=True)
    return result.returncode, (result.stdout+"\n"+result.stderr).strip()
def stamp(): return datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00","Z")
cmd_base=[sys.executable,"-B","-m","onecrew","--project",str(work),"--state-root",str(state)]
v2=[str(review/"onecrew")]
live_code, live = run(v2+["plan","show",draft["plan"]])
if live_code or json.loads(live)["status"] != "proposed":
    sys.exit("Approval-state probe only runs against a proposed plan.")
contract = {"schema_version":1,"goal":"Inspect admission of the linked read-only local Docker runner proposal before owner approval.",
    "scope":{"repository":".","paths":[]},"preserve":["The product and lesson work trees."],
    "acceptance":["Return the authorization decision before enrolling any worker."],
    "authority":{"edit":False,"commands":False,"local_branches":[],"branch_at":"pinned_head","apply_to_project":False,"edit_tests":False},
    "authorized_by":{"source":"Local lab verification","reference":"Admission-only check under the user's request to continue the Docker lab. No authorization of a worker or product edits."}}
probe=base/".local/tmp/readonly-admission-probe.json"
probe.write_text(json.dumps(contract))
started=stamp()
before=snapshot()
args=["job","submit","--mode","work","--contract",str(probe),"--key","readonly-docker-runner-admission-r1","--solution-id",sol["id"],"--solution-revision",sol["revision"]]
code, receipt=run(cmd_base+args)
after=snapshot()
ended=stamp()
docker=subprocess.run(["docker","events","--since",started,"--until",ended,"--filter","type=container","--filter","event=create","--format","{{json .}}"],text=True,capture_output=True,timeout=12)
out={"plan":draft["plan"],"revision":draft["revision"],"sha":draft["sha"],"root_task":root,"status_at_test":"proposed","operation":"onecrew job submit --mode work bound to SOL; no --start","start":started,"end":ended,"exit_code":code,"response":receipt,"ledger_before":before,"ledger_after":after,"docker_container_creates_during_admission":len(docker.stdout.splitlines()) if not docker.returncode else None,"docker_event_query_exit":docker.returncode}
out["rejected_before_task_registration"]=code!=0 and "approv" in receipt.lower() and before==after
(review/"admission-before-approval.json").write_text(json.dumps(out,indent=2,ensure_ascii=False)+"\n")
print(json.dumps(out,ensure_ascii=False))
sys.exit(0 if out["rejected_before_task_registration"] else 1)
