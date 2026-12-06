import json
import unittest
from types import SimpleNamespace

from onecrew.v2.cli_session import split_report, TRACE_MARKER
from plugins.onecrew.hooks.team_view import present_team


class Contributions(unittest.TestCase):
    def test_store_only_exact_role_and_report_excerpts(self):
        rows = [dict(role="reader", reply_excerpt="four cartons", report_excerpt="Total: four"),
                dict(role="another", reply_excerpt="four cartons", report_excerpt="Total: four"),
                dict(role="reader", reply_excerpt="five cartons", report_excerpt="Total: four")]
        self.assertEqual(split_report("Total: four"+TRACE_MARKER+json.dumps(rows),{"reader":"I counted four cartons"}),
                         ("Total: four",rows[:1]))
        self.assertEqual(split_report("Original answer", {}), ("Original answer",[]))

    def test_bound_report_and_handoff_are_distinct_from_source_quote(self):
        text = "## Kết quả\n\nGiữ phiên này.\n\n## Phân công\n\nNgười đọc đã xong.\n\n**Nhóm đọc · B01** · nguồn\n\n> Đoạn bàn giao.\n\nNguồn · a.md\n\n> Exact source."
        record = dict(report="sha",review=dict(sha256="sha",verdict="PASS"),unused={},
                      citations=[dict(point="Người đọc đã xong.",batch="B01",quote="Exact source.")],
                      handoffs=[dict(key="read-B01",role="reader",assignment="give",reply="reply")],
                      reading={"B01":{"coverage":[["a.md",1,1,"đủ"]]}})
        blobs = SimpleNamespace(read_blob=lambda ref: {"sha":text}.get(ref,"").encode())
        view = present_team(record,blobs,"result","task")
        self.assertEqual(view["summary"],"Giữ phiên này.")
        self.assertEqual(view["citations"][0]["portion"],"Đoạn bàn giao.")
        self.assertEqual(view["citations"][0]["title"],"Phân công")
        with self.assertRaises(ValueError):
            present_team(record,blobs,"team-report/task@changed/full","task")
