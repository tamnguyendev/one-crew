import json
import sys
import unittest

from onecrew.v2 import cli_stream


class SandboxStreamTests(unittest.TestCase):
    def read(self, rows, receipts):
        source = "import sys; sys.stdin.read(); print(" + repr("\n".join(map(json.dumps, rows))) + ")"
        return cli_stream.read_result([sys.executable, "-c", source], data="phiếu", timeout=5,
                                      on_sent=lambda: receipts.append("sent"), on_preview=receipts.append)

    def test_preview_requires_public_text_and_success_is_separate(self):
        receipts = []
        result = self.read([
            {"type": "onecrew_inbox_received"}, {"type": "onecrew_inbox_received"},
            {"type": "stream_event", "event": {"delta": {"type": "thinking_delta", "thinking": "hidden"}}},
            {"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "Tổng 37\nONECREW_TR"}}},
            {"type": "result", "subtype": "success", "result": "Tổng 37"},
        ], receipts)
        self.assertEqual(receipts, ["sent", "Tổng 37"])
        self.assertEqual(json.loads(result.stdout)["result"], "Tổng 37")

    def test_closed_stream_and_failed_result_do_not_publish_a_final(self):
        with self.assertRaisesRegex(ValueError, "trước khi"):
            self.read([{"type":"onecrew_inbox_received"}], [])
        result = self.read([{"type":"result", "subtype":"error_max_turns","result":"unfinished"}], [])
        self.assertTrue(json.loads(result.stdout)["is_error"])
