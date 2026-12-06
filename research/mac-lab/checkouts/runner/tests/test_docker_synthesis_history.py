import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from onecrew.ledger import LedgerError
from onecrew.v2 import docker_synthesis as runner
from onecrew.v2.docker_executor import PublicStream, RECEIPT
from onecrew.v2.synthesis_history import (BASE, FINAL, READERS, REVIEW, REVIEW_MODEL, REVISION_SHA, accept_readers,
                                         add_file, export, final_digest, identity, verify)


def archive():
    r = dict(task_id="T", attempt="A", session_id="S", source=BASE, plan={"sha":REVISION_SHA}, files={},
             cleanup="removed", status="PASS", checks={"m1":[{"code":0}], "m2":[{"code":0}]})
    stream=PublicStream("S", READERS)
    def row(kind, blocks, parent=None, **extra):
        stream.consume(dict(type=kind,session_id="S",parent_tool_use_id=parent,
                            message=dict(model="claude-sonnet-5-5",content=blocks),**extra))
    for i,role in enumerate(READERS):
        call="call"+str(i)
        row("assistant",[dict(type="tool_use",name="Agent",id=call,input=dict(subagent_type=role,prompt=role+" giao"))])
        row("assistant",[dict(type="tool_use",name="SubagentHandback",id=call+"-reply",input=dict(message=role+" trả"))],call)
        row("user",[dict(type="tool_result",tool_use_id=call,content=RECEIPT+"somewhere else")])
    r["trace"]=stream.trace()
    accept_readers(r)
    for name in FINAL:
        add_file(r,name,name+"\n","writer")
    sha=final_digest(r["files"])
    text=f"Lens: NV\nBản tài liệu: {sha}\nPhán quyết: KHÔNG CHẶN\n"
    add_file(r,REVIEW,text,"review1")
    r["reviews"]=[dict(model=REVIEW_MODEL,digest=sha,thread="review1",text=text)]
    return r


class History(unittest.TestCase):
    def test_export_after_removal(self):
        r=archive()
        with TemporaryDirectory() as folder:
            export(r,identity(r),folder)
            self.assertEqual((Path(folder)/"trich_12.md").read_text(),"reader-12 trả")
            self.assertEqual(json.loads((Path(folder)/"onecrew-history.json").read_text())["attempt"],"A")

    def test_cross_attempt_rejected(self):
        r=archive()
        with self.assertRaises(LedgerError):
            verify(r,("T","other","S"))

    def test_stale_review_even_with_updated_file_hash(self):
        r=archive()
        add_file(r,FINAL[0],"edited after review","writer")
        with self.assertRaises(LedgerError):
            verify(r,identity(r))

    def test_forwarded_notice_cannot_be_a_file(self):
        r=archive()
        t=copy.deepcopy(r["trace"])
        t["events"]=[e for e in t["events"] if e["direction"]!="reply"]
        r["trace"]=t
        with self.assertRaises(LedgerError):
            accept_readers(r)

    def test_missing_file_held_before_removal(self):
        r=archive()
        del r["files"]["trich_12.md"]
        with self.assertRaises(LedgerError):
            verify(r,identity(r))

    def test_agent_model_must_be_observed(self):
        r=archive()
        r["trace"]["evidence"]["call1"]["models"]=[]
        with self.assertRaises(LedgerError):
            accept_readers(r)

    def test_failed_m2_and_changed_artifact_rejected(self):
        for op in ("badcheck","badfile"):
            with self.subTest(op=op):
                r=archive()
                if op=="badcheck":
                    r["checks"]["m2"][-1]["code"]=1
                else:
                    r["files"][REVIEW]["text"]+="x"
                with self.assertRaises(LedgerError):
                    verify(r,identity(r))

    def test_missing_brief_and_duplicate_call_id(self):
        for duplicate in (False, True):
            with self.subTest(duplicate=duplicate):
                r = archive()
                trace = r["trace"]
                if duplicate:
                    trace["calls"][1]["id"] = trace["calls"][0]["id"]
                else:
                    trace["events"] = [e for e in trace["events"] if e["direction"] != "assignment"]
                with self.assertRaises(LedgerError):
                    verify(r, identity(r))

    def test_three_blocking_reviews_are_exportable_only_as_blocked(self):
        r = archive()
        review = r["reviews"][0]
        review["text"] = review["text"].replace("Phán quyết: KHÔNG CHẶN", "Phán quyết: CHẶN")
        add_file(r, REVIEW, review["text"], review["thread"])
        r["checks"]["m2"] = [{"code": 1}] * 3
        r["reviews"] = [dict(review, thread="earlier1"), dict(review, thread="earlier2"), review]
        with self.assertRaises(LedgerError):
            verify(r, identity(r))
        r["status"] = "REVIEW_BLOCKED"
        with TemporaryDirectory() as folder:
            export(r, identity(r), folder)
            self.assertIn("Phán quyết: CHẶN", (Path(folder)/REVIEW).read_text())
        r["reviews"].pop()
        with self.assertRaises(LedgerError):
            verify(r, identity(r), rejected=True)


class ApprovedAssignmentTests(unittest.TestCase):
    def test_dispatches_reviewed_chapter_instructions_without_a_new_planning_call(self):
        from unittest.mock import Mock
        from onecrew.v2.docker_synthesis import Run
        run = Run(None, None, {"task_id":"t","id":"a","generation":1}, {}, 0)
        agents = {role:"Giao nguyên văn cho "+role for role in READERS}
        run.report["approved_contract"] = {"team":{"lead":"Viết tổng quan","agents":agents}}
        run.chapter = lambda n: (str(n)+".md", "dòng nguồn")
        run.checkpoint = Mock()
        run.put = Mock()
        calls = []
        def receive(role, model, session, prompt, system):
            calls.append((role,prompt))
            run.report["calls"].append({"observed":[model]})
            return "Trả lời của "+role
        run.claude_message = receive
        run.collect_inputs()
        self.assertEqual([role for role,_ in calls], list(READERS))
        for role,prompt in calls:
            self.assertTrue(prompt.startswith(agents[role]+"\n\n"))
        assignments = [e["text"] for e in run.report["trace"]["events"] if e["direction"] == "assignment"]
        self.assertEqual(assignments, list(agents.values()))

    def test_blocking_final_review_is_returned_once(self):
        from onecrew.v2.docker_synthesis import Run
        from unittest.mock import Mock
        run = Run(None,None,{"task_id":"t","id":"a","generation":1},{},0)
        run.write = Mock()
        run.check = Mock(return_value=True)
        run.review = Mock(return_value=False)
        self.assertFalse(run.synthesize())
        run.review.assert_called_once_with()
        run.write.assert_called_once_with("")
