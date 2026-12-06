"""One bounded repair of the archived, blocked synthesis. No chapter-reader dispatch."""
import datetime as dt
import difflib
import json
import re
import time
from pathlib import Path

from ..control_core import Control
from ..ledger import LedgerError, content_hash
from ..locking_core import task_lock
from ..owned_intake import submit
from . import plan, plan_binding
from .docker_executor import MODEL, command, history_by_task
from .docker_synthesis import IMAGE, Run, decode_object
from .synthesis_history import (BASE, FINAL, READERS, REVIEW, REVIEW_MODEL, add_file, digest,
                                final_digest, identity, verify, write_export)

REPAIR_PLAN = "plan-ns:tong-hop-repair-1"
REPAIR_REVISION_SHA = "93a96329bea3c8322c212424a103446545aa80d131809afb5c859ef85a944e1b"
BLOCKED_SHA = "17b90628822beb38ea6dc4c63204924e794f1c9912695fb76963306e10c4c747"
# Coordinates of the three actual findings in the immutable reviewed pair.
LOCATIONS = {"1": (FINAL[0], 123), "2": (FINAL[0], 136), "3": (FINAL[1], 70)}
GRANT = ("Dùng lại 4 tệp trích, cho lead sửa đúng 3 lỗi, review thêm 1 vòng "
         "rồi xóa container và mở /onecrew cho tôi xem diff và kết quả.")


def parent_input(ledger, ids):
    old = history_by_task(ledger, *ids)
    verify(old, ids, rejected=True)
    if old["status"] != "REVIEW_BLOCKED" or old["cleanup"] != "removed" or final_digest(old["files"]) != BLOCKED_SHA:
        raise LedgerError("Expected the archived three-finding baseline.")
    return old


def apply_edits(before, edits):
    if not isinstance(edits, dict) or set(edits) != set(LOCATIONS):
        raise LedgerError("Expected one replacement for each finding.")
    after = {name: before[name].splitlines(keepends=True) for name in FINAL}
    for key,(name,number) in reversed(list(LOCATIONS.items())):
        lines = edits[key]
        if (not isinstance(lines, list) or not 1 <= len(lines) <= (4 if key == "2" else 1)
                or any(not isinstance(line, str) or len(line.splitlines()) > 1 or '\n' in line or '\r' in line for line in lines)):
            raise LedgerError("Invalid replacement lines for finding " + key)
        replacement = [line+"\n" for line in lines]
        if after[name][number-1:number] == replacement:
            raise LedgerError("Finding has no change: " + key)
        after[name][number-1:number] = replacement
    return {name: "".join(lines) for name,lines in after.items()}


def diff_text(before, after):
    return "".join(line for n in FINAL for line in difflib.unified_diff(
        before[n].splitlines(keepends=True), after[n].splitlines(keepends=True),
        fromfile="blocked/"+n, tofile="repaired/"+n, n=0))


def verify_repair(r, old, expected, rejected):
    f, p = r["files"], old["files"]
    if (identity(r) != tuple(expected) or r["parent"] != list(identity(old)) or r["source"] != BASE
            or r["parent_digest"] != final_digest(p) or r['parent_digest'] != BLOCKED_SHA):
        raise LedgerError("Repair provenance mismatch.")
    if set(f) != set(p) or any(f[n] != p[n] for n in READERS.values()) or r["inherited_trace"] != old["trace"]:
        raise LedgerError("Archived reader evidence was changed.")
    before = {n:p[n]["text"] for n in FINAL}
    after = apply_edits(before, r["edits"])
    if (any(f[n]["text"] != after[n] or f[n]["origin"] != r["session_id"] for n in FINAL)
            or r["diff"] != diff_text(before, after) or digest(r["diff"]) != r["diff_sha256"]):
        raise LedgerError("Diff or contents differ from the three approved edits.")
    if any(f[n]["run"] != list(expected) or digest(f[n]["text"]) != f[n]["sha256"] for n in (*FINAL, REVIEW)):
        raise LedgerError("Local artifact hash or origin mismatch.")
    if [c["role"] for c in r["calls"]] != ["lead", "reviewer"] or len(r["reviews"]) != 1:
        raise LedgerError("Expected one lead and one reviewer, with zero reader calls.")
    lead, reviewer = r["calls"]
    note, = r["reviews"]
    sha = final_digest(f)
    verdict = "CHẶN" if rejected else "KHÔNG CHẶN"
    if (lead.get("observed") != [MODEL] or lead["session"] != r["session_id"]
            or reviewer["model"] != REVIEW_MODEL or reviewer["digest"] != sha or note["model"] != REVIEW_MODEL
            or sha == r["parent_digest"] or note["digest"] != sha or not note["thread"]
            or note["thread"] in {x["thread"] for x in old["reviews"]} or f[REVIEW]["origin"] != note["thread"]
            or f[REVIEW]["text"] != note["text"] or f"Bản tài liệu: {sha}" not in note["text"]
            or re.findall(r"(?m)^Phán quyết: (KHÔNG CHẶN|CHẶN)[ \t]*$",note["text"]) != [verdict]
            or [c["code"] for c in r["checks"]["m1"]] != [0]
            or [c["code"] for c in r["checks"]["m2"]] != [int(rejected)]):
        raise LedgerError("Review and machine checks must attest to the repaired pair.")


class RepairRun(Run):
    def budget(self, turns):
        with self.ledger.transaction() as conn:
            plan_binding.validate(self.ledger, conn, self.report["plan"])
        if len(self.report["calls"]) >= 2 or turns != 1 or time.time() >= self.end:
            raise LedgerError("Continuation grant exhausted.")

    def collect_inputs(self):
        old, r = self.old, self.report
        r.update(parent=list(identity(old)), parent_digest=final_digest(old["files"]), inherited_trace=old["trace"])
        for n,entry in old["files"].items():
            path = ("docs/he_thong/" if n in FINAL else "docs/tong_hop/review/" if n==REVIEW else "docs/tong_hop/")+n
            self.put(path,entry["text"])
            if self.docker(["sha256sum",path]).stdout.split()[0] != entry["sha256"]:
                raise LedgerError("Restored bytes differ for "+n)
            if n in READERS.values():
                r["files"][n] = entry
        self.checkpoint()

    def synthesize(self):
        r=self.report
        old=self.old["files"]
        before={n:old[n]["text"] for n in FINAL}
        supplied=[]
        for prefix, nums in (("08_viec_mo__B.md",(12,52,60,250)),("13_bo_sung_dot_3.md",(50,51,171))):
            lines=self.sources["docs/he_thong/"+prefix].splitlines()
            supplied.extend(f"[{prefix}:{i}] {lines[i-1]}" for i in nums)
        sources="\n".join(supplied)
        request=("Sửa đúng ba phát hiện trong NV.md. Bạn nhận hai bản bị chặn và bốn tệp trích đã lưu. "
                 "Chỉ trả object JSON với ba khóa 1, 2, 3 (chuỗi); mỗi giá trị là mảng các dòng Markdown thay thế. "
                 "Với lỗi 1 thay riêng dòng 123 tổng quan, giữ tiền tố 3. Với lỗi 2 thay dòng 136 tổng quan "
                 "bằng hai mục 15. và 16. của danh sách công việc, mỗi mục dẫn nguồn tệp:dòng đúng, có thể "
                 "giữ dòng tra cứu chung. Với lỗi 3 thay riêng hàng Đ-13-21 (dòng 70 chương 16); giữ cấu trúc "
                 "bảng và trạng thái chưa phân xử. Tránh thay đổi bất kỳ ý nào khác.\n"
                 +old[REVIEW]["text"]+"\nCác dòng nguồn nguyên văn:\n"+sources+"\n"+json.dumps(before,ensure_ascii=False)
                 +"\nBốn tệp trích kế thừa:\n"+"\n".join(n+"\n"+old[n]["text"] for n in READERS.values()))
        request=r["approved_contract"]["team"]["lead"]+"\n\n"+request
        result=self.claude_message("lead",MODEL,r["session_id"],request,"Bạn là lead sửa tài liệu theo review đã lưu.")
        r["lead_reply"]=result
        self.checkpoint()
        r["edits"]=decode_object(result)
        after=apply_edits(before,r["edits"])
        for n in FINAL:
            add_file(r,n,after[n],r["session_id"])
            self.put("docs/he_thong/"+n,after[n])
        r["diff"]=diff_text(before,after)
        r["diff_sha256"]=digest(r["diff"])
        self.checkpoint()
        if not self.check("m1"):
            raise LedgerError("The repair failed M1.")
        return self.review("\nĐây là một vòng review bổ sung. Kiểm độc lập từng lỗi 1, 2, 3 dưới đây; "
             "ghi kết quả từng lỗi và tác động ngoài phạm vi nếu có. Giữ định dạng phán quyết ở trên."
             +"\nReview trước:\n"+old[REVIEW]["text"]+"\nNguồn đánh số từ commit cố định:\n"+sources
             +"\nDiff nguyên văn so với bản bị chặn:\n"+r["diff"])

    def verify_archive(self, report, rejected):
        verify_repair(report,self.old,identity(self.report),rejected)


def launch(ledger, ids, selector=REPAIR_PLAN):
    old=parent_input(ledger,ids)
    if command(["git","-C",str(ledger.project),"rev-parse","HEAD"]).stdout.strip()!=BASE:
        raise LedgerError("Different source baseline.")
    with ledger.transaction() as c:
        binding=plan_binding.capture(ledger,c,selector)
        state=plan_binding.validate(ledger,c,binding)
        contract, _ = plan.load(ledger, state)
        if "team" not in contract or content_hash({k:v for k,v in contract.items() if k != "team"}) != REPAIR_REVISION_SHA or state["approved"]["chosen"] != "A":
            raise LedgerError("Expected the owner-approved continuation revision.")
        approved=dt.datetime.fromisoformat(plan_binding.first_approval_at(ledger,c,binding)).timestamp()
    end=approved+7200
    if time.time() >= end:
        raise LedgerError("Continuation window expired.")
    key="repair-"+ids[1].lower()+"-"+binding["sha"][:16]
    work=dict(schema_version=1,goal=GRANT,scope=dict(repository=".",paths=["docs/he_thong/"+n for n in FINAL]),
              preserve=["Retain the blocked parent and its four byte-identical reader handoffs."],
              acceptance=["Three findings repaired; one independent review bound to the final pair; diff reopenable after removal."],
              authority=dict(edit=True,commands=True,apply_to_project=False),
              authorized_by=dict(source="Owner in Codex chat",reference=GRANT+" Parent "+" / ".join(ids)))
    # Stable parent-derived key; honor an already-dispatched child even after a CLI retry.
    with task_lock(ledger,ids[0]):
        with ledger.transaction() as c:
            row=c.execute("SELECT id FROM tasks WHERE project_id=? AND request_key=?",(ledger.project_id,key)).fetchone()
        tid=row["id"] if row else submit(ledger,GRANT,key,mode="work",provider="claude",model=MODEL,
                                         contract=work,plan_selector=selector,plan_revision=binding["revision"],max_calls=2,max_seconds=max(1,int(end-time.time())))["id"]
    with task_lock(ledger,tid):
        with ledger.transaction() as c:
            t=ledger._task(c,tid)
        if json.loads(t["payload"]).get("plan_binding") != binding:
            raise LedgerError("Unexpected repair job binding.")
        ctrl=Control(ledger)
        config=ctrl.configure(tid,t["revision"],dict(executor="docker-repair",parent=list(ids),digest=BLOCKED_SHA,image=IMAGE))
        fresh=[]
        a=ctrl.reserve(tid,config["revision"],"docker-repair-once",{"unit":"repair"},on_reserved=lambda c,a:fresh.append(a["id"]))
        if not fresh:
            return history_by_task(ledger,tid,a["id"])
        run=RepairRun(ledger,ctrl,a,binding,dt.datetime.fromisoformat(t["deadline"]).timestamp())
        run.report["approved_contract"]=contract
        run.old=old
        return run.execute()


def export_repair(ledger,report,ids,path):
    old=parent_input(ledger,report["parent"])
    verify_repair(report,old,ids,report["status"]=="REVIEW_BLOCKED")
    if report["cleanup"]!="removed" or report["status"] not in ("PASS","REVIEW_BLOCKED"):
        raise LedgerError("Unsettled continuation.")
    extra = {"changes.diff": report["diff"]}
    write_export(report, path, extra)
    directory = Path(path)
    if directory.parts[-3:] == tuple(ids):
        parent = directory.parents[2].joinpath(*report["parent"])
        manifest = parent / "onecrew-history.json"
        if manifest.is_file() and json.loads(manifest.read_text()) == old:
            write_export(report, parent / "onecrew-final", extra)
