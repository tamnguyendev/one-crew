import copy
import unittest
from unittest.mock import patch
from onecrew.ledger import LedgerError
from onecrew.v2 import synthesis_repair as repair
from onecrew.v2.synthesis_history import FINAL, REVIEW, REVIEW_MODEL, READERS, add_file, digest, final_digest, identity
from tests.test_docker_synthesis_history import archive


class RepairHistory(unittest.TestCase):
    def setUp(self):
        self.old=archive()
        for name in FINAL:
            add_file(self.old,name,"".join(f"{i}\n" for i in range(1,177)),"old-lead")
        baseline=final_digest(self.old['files'])
        p=patch.object(repair,'BLOCKED_SHA',baseline)
        p.start()
        self.addCleanup(p.stop)
        old=self.old
        self.r=r=dict(task_id="child",attempt="attempt",session_id="lead",parent=list(identity(old)),
                parent_digest=baseline,source=old["source"],inherited_trace=copy.deepcopy(old['trace']),
                files={n:copy.deepcopy(old['files'][n]) for n in READERS.values()},
                edits={"1":["first"],"2":["a","b"],"3":["third"]},checks={"m1":[{"code":0}],"m2":[{"code":0}]})
        before={n:old["files"][n]["text"] for n in FINAL}
        after=repair.apply_edits(before,r['edits'])
        for n in FINAL:
            add_file(r,n,after[n],"lead")
        r['diff']=repair.diff_text(before,after)
        r['diff_sha256']=digest(r['diff'])
        sha=final_digest(r['files'])
        r['calls']=[dict(role="lead",session="lead",observed=[repair.MODEL]),dict(role="reviewer",model=REVIEW_MODEL,digest=sha)]
        text=f"Bản tài liệu: {sha}\nPhán quyết: KHÔNG CHẶN"
        r['reviews']=[dict(thread="new-review",model=REVIEW_MODEL,digest=sha,text=text)]
        add_file(r,REVIEW,text,"new-review")

    def check(self):
        repair.verify_repair(self.r,self.old,identity(self.r),False)

    def test_repair(self):
        self.check()
        self.assertEqual(self.r['diff'].count('@@ -'),3)

    def test_wrong_diff(self):
        self.r['diff']+="extra"
        with self.assertRaises(LedgerError): self.check()

    def test_stale_review(self):
        self.r['reviews'][0]['digest']=self.r['parent_digest']
        with self.assertRaises(LedgerError): self.check()

    def test_changed_handoff(self):
        self.r['files']['trich_12.md']['run'][1]='wrong'
        with self.assertRaises(LedgerError): self.check()

    def test_extra_model_call(self):
        self.r['calls'].append(self.r['calls'][-1])
        with self.assertRaises(LedgerError): self.check()

    def test_out_of_scope_line(self):
        self.r['files'][FINAL[0]]['text']+="other change"
        with self.assertRaises(LedgerError): self.check()

    def test_single_blocking_reviewer_keeps_its_verdict(self):
        r=self.r
        review=r["reviews"][0]
        review["text"]=review["text"].replace("KHÔNG CHẶN","CHẶN")
        add_file(r,REVIEW,review["text"],review["thread"])
        r["checks"]["m2"][0]["code"]=1
        repair.verify_repair(r,self.old,identity(r),True)
        with self.assertRaises(LedgerError): self.check()

    def test_source_parent_not_interchangeable(self):
        self.r["parent"][1]="different-attempt"
        with self.assertRaises(LedgerError): self.check()
