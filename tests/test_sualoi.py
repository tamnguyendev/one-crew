"""SUALOI: two small faults.
(1) `onecrew sandbox run` stopped reading the lead's stream at the first `result` that closed every helper. `claude -p` holds a turn's result back
while a helper runs and prints it just before the lead's next turn, so the run recorded an old last text and cut the turn in which the lead reads
the helper's report.
(2) The app's notes about other sessions, a teammate's message, an app notice and the first message of a started session were recorded as the
owner's words (owner_prompt).

The sandbox cases use the fixture of tests/test_phancong.py (a fake backend and a fake lead that prints the stream this file writes, in the order
measured on claude 2.1.340); the message cases feed fake hook payloads to session_observe.observe on a temporary ledger, as tests/test_traodoi.py
does. No provider, no Docker and no owner verb is called; no environment variable is removed; everything is in temporary folders."""
import contextlib
import io
import json
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from onecrew.ledger import Ledger
from onecrew.v2 import giao_viec, plan as plans, session_observe
from tests import test_bonoi as bonoi
from tests import test_phancong as pc
from tests.test_ui33_task_first import milestone, plan_json

KEY = 'sualoi-test-key-' + 'k' * 24          # an install key of the test only: `accepted` is pointed at key_id below
OLD, MID, REAL = 'giao 1', 'giao 2', 'xong, đã sửa theo nhận xét'


def background(n, tool, role, label):
    """A background helper call: its Agent line, its task_started, and the launch answer the lead gets at once."""
    return [pc.agent(n, tool, role, label, background=True), pc.started(tool, role, label), pc.tool_result(n + 1, tool, 'Async agent launched successfully.')]


class LeadEnd(unittest.TestCase):
    # the fixture and helpers of BONOI's and PHANCONG's tests, borrowed by name so that their cases are not run again here
    setUp = bonoi.BoNoi.setUp
    git = bonoi.BoNoi.git
    need = bonoi.BoNoi.need
    raw = bonoi.BoNoi.raw
    propose = bonoi.BoNoi.propose
    approved = bonoi.BoNoi.approved
    attempts = bonoi.BoNoi.attempts
    doc = bonoi.BoNoi.doc
    events = bonoi.BoNoi.events
    fake = bonoi.BoNoi.fake
    assignment = pc.TestPhanCong.assignment
    sandbox = pc.TestPhanCong.sandbox
    block_raw = pc.TestPhanCong.block_raw
    approve_row = pc.TestPhanCong.approve_row
    drive = pc.TestPhanCong.drive
    rows = pc.TestPhanCong.rows
    of = pc.TestPhanCong.of

    def run_steps(self, *steps, minutes=None):
        """The finished record of one run of the fake lead printing `steps` under an approved plan P1."""
        self.sandbox()
        self.approve_row('P1')
        return self.drive(pc.flat(*steps), 'P1', minutes=minutes)[0]

    def test_run_reads_past_a_result_held_for_helpers(self):
        # two background helpers one after the other: both held results come together after the last report, then the lead's last turn
        done = self.run_steps(pc.init(), background(1, 'b1', 'tester', 'viết'), pc.said(3, OLD), pc.notified(4, 'b1', 'XONG 1'), pc.init(),
                              background(5, 'b2', 'front-end', 'soát'), pc.said(7, MID), pc.notified(8, 'b2', 'XONG 2'),
                              pc.result(OLD, 0.01), pc.result(MID, 0.02), {'sleep': 0.5}, pc.init(), pc.said(9, REAL), pc.result(REAL, 0.05))
        self.assertEqual((done['last_text'], done['cost_usd']), (REAL, 0.05))
        self.assertEqual((done['state'], done['turn_ended'], done['limit']), ('done', True, None))

    def test_turn_after_result_is_recorded(self):
        done = self.run_steps(pc.init(), pc.result(OLD, 0.01), {'sleep': 0.5}, pc.init(),
                              pc.call(2, 'c1', 'tester', 'chạy test'), pc.write(5, 'w1', 'doi-vai.md', '## vai soat\nlý do: soát\n'), pc.result(REAL, 0.05))
        self.assertEqual([c['call'] for c in self.of('assignment.call')], ['c1'])
        self.assertEqual([c['call'] for c in self.of('assignment.call_done')], ['c1'])
        self.assertEqual([c['file'] for c in self.of('assignment.changed')], ['doi-vai.md'])
        self.assertEqual((done['state'], done['last_text']), ('done', REAL))

    def test_stream_ending_mid_turn_is_incomplete(self):
        done = self.run_steps(pc.init(), pc.result(OLD, 0.01), pc.init(), pc.said(2, 'đang đọc nhận xét'))
        self.assertEqual((done['state'], done['turn_ended']), ('incomplete', False))

    def test_limit_applies_to_a_later_turn(self):
        done = self.run_steps(pc.init(), pc.result(OLD, 0.01), pc.init(), pc.agent(2, 'c1', 'tester', 'chạy', model='claude-opus-5-5'),
                              {'sleep': 40}, pc.result(REAL, 0.05))
        self.assertEqual((done['state'], (done['limit'] or {}).get('limit')), ('stopped', 'model'))

    def test_silence_inside_a_later_turn_is_not_the_end(self):
        run = self.sandbox()
        with patch.object(run, 'TAIL_WAIT', 1), patch.object(run, 'IDLE_TAIL', 1):
            done = self.run_steps(pc.init(), pc.result(OLD, 0.01), pc.init(), {'sleep': 3}, pc.said(2, REAL), pc.result(REAL, 0.05))
        self.assertEqual((done['state'], done['limit'], done['last_text']), ('done', None, REAL))

    def test_silent_process_after_the_last_result_is_stopped(self):
        run = self.sandbox()
        began = time.monotonic()
        with patch.object(run, 'TAIL_WAIT', 1), patch.object(run, 'IDLE_TAIL', 1):
            done = self.run_steps(pc.init(), pc.said(1, REAL), pc.result(REAL, 0.05), {'sleep': 60})
        self.assertLess(time.monotonic() - began, 45, 'the lead process was not stopped')
        self.assertEqual((done['state'], done['limit'], done['last_text']), ('done', None, REAL))

    def test_result_while_a_helper_runs_is_not_the_end(self):
        done = self.run_steps(pc.init(), background(1, 'b1', 'tester', 'viết'), pc.said(3, OLD), pc.result(OLD, 0.01))
        self.assertEqual((done['state'], done['turn_ended']), ('incomplete', False))

    def test_a_lead_that_keeps_printing_is_stopped_by_the_time_limit(self):
        # the cost the contract accepts (D1): output after an ending result is not silence, so only the time limit stops a lead that hangs printing
        run = self.sandbox()
        began = time.monotonic()
        noise = [{'emit': {'type': 'system', 'subtype': 'status', 'status': 'idle'}, 'sleep': 0.3} for _ in range(60)]
        with patch.object(run, 'TAIL_WAIT', 1), patch.object(run, 'IDLE_TAIL', 1):
            done = self.run_steps(pc.init(), pc.said(1, REAL), pc.result(REAL, 0.05), *noise, minutes=0.05)
        self.assertLess(time.monotonic() - began, 15, 'the lead process was not stopped')
        self.assertEqual((done['state'], (done['limit'] or {}).get('limit'), done['last_text']), ('stopped', 'time', REAL))


REMINDER = '<system-reminder>\nThe session "x" you started finished a turn. It reported (quoted child output): "BÁO-CÁO-QTX"\n</system-reminder>\n\n'
EVENT = '<side-sessions-event>None of the sessions you started is working now.</side-sessions-event>'
BRIEF = 'Background (from the session that started this one):\nLỜI-GIAO-QTX sửa hai lỗi'


class AppMessages(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        # the observer's own folders (bindings, outbox) in the temporary folder, never the machine's
        env = patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': str(base / 'profile'), 'LOCALAPPDATA': str(base / 'local'), 'APPDATA': str(base / 'roaming')})
        env.start()
        self.addCleanup(env.stop)
        state, root = base / 'state', base / 'project'
        root.mkdir()
        git = lambda *a: subprocess.run(['git', '-C', str(root), *a], check=True, capture_output=True)
        git('init', '-q'); git('config', 'user.name', 'T'); git('config', 'user.email', 't@localhost')
        (root / 'a.txt').write_text('one\n', encoding='utf-8'); git('add', '.'); git('commit', '-q', '-m', 'base')
        self.ledger = Ledger(root, state)
        with contextlib.redirect_stderr(io.StringIO()):
            plans.propose(self.ledger, 'PLAN', plan_json([milestone()]), 'claude', workflow=True)
        with self.ledger.transaction() as conn:
            made = plans.derive(self.ledger, conn, 'PLAN')
        target = {'project': self.ledger.project_path, 'state_root': os.path.normcase(str(state.resolve())), 'plan': made['name'],
                  'anchor': made['anchor'], 'task': made['task_id'], 'revision': 1}
        # the test's key is accepted, and every session is bound to the plan above
        for seam in (patch.object(session_observe, 'accepted', session_observe.key_id),
                     patch.object(session_observe, '_binding', lambda event, session: target)):
            seam.start()
            self.addCleanup(seam.stop)

    def send(self, session, prompt):
        """(the owner_prompt texts, the exchange records) of one prompt, after the turn's Stop imported the outbox."""
        for name, fields in (('UserPromptSubmit', {'prompt': prompt}), ('Stop', {})):
            session_observe.observe(dict({'hook_event_name': name, 'session_id': session, 'cwd': os.getcwd()}, **fields), KEY)
        with self.ledger.transaction() as conn:
            rows = [(r['kind'], json.loads(r['payload'])) for r in conn.execute('SELECT kind, payload FROM events ORDER BY seq')]
        mine = lambda p: p.get('session') in (session, session_observe._digest(session))
        turns = [p for k, p in rows if k == 'hook.observed' and p.get('observation') == 'turn_end' and mine(p)]
        self.assertEqual(len(turns), 1, 'the hook did not record this session')        # the session was observed at all
        return ([p['text'] for k, p in rows if k == 'hook.observed' and p.get('observation') == 'owner_prompt' and mine(p)],
                [p for k, p in rows if k == 'hook.exchange' and mine(p)])

    def not_the_owner(self, session, prompt, marker, role):
        owner, exchanges = self.send(session, prompt)
        self.assertEqual(owner, [])
        self.assertEqual([(r['direction'], r['from']['role'], r['to']['role']) for r in exchanges], [('receive', role, 'lead')])
        self.assertIn(marker, exchanges[0]['text'])
        return exchanges[0]

    def the_owner(self, session, prompt, marker):
        owner, exchanges = self.send(session, prompt)
        self.assertEqual(len(owner), 1)
        self.assertIn(marker, owner[0])
        self.assertEqual(exchanges, [])

    def test_side_sessions_event_is_not_owner_words(self):
        self.not_the_owner('s-event', REMINDER + EVENT, 'BÁO-CÁO-QTX', 'session')

    def test_event_without_a_reminder_is_not_owner_words(self):
        self.not_the_owner('s-bare', EVENT, 'None of the sessions', 'session')

    def test_started_session_brief_is_not_owner_words(self):
        for i, head in enumerate(('', 'Task (from the session that started this one):\n')):
            with self.subTest(head=head):
                prompt = '<system-reminder>\nx\n</system-reminder>\n\n' + (head + 'LỜI-GIAO-QTX sửa hai lỗi' if head else BRIEF)
                self.not_the_owner(f's-brief{i}', prompt, 'LỜI-GIAO-QTX', 'session')

    def test_agent_message_is_not_owner_words(self):
        got = self.not_the_owner('s-agent', '<agent-message from="a51705">\nTỰ-THỬ-QTX đạt\n</agent-message>', 'TỰ-THỬ-QTX', 'subagent')
        self.assertEqual(got['from']['id'], 'a51705')

    def test_agent_message_hand_back_is_read_as_the_review(self):
        from onecrew.v2 import delegation
        sha = '1f' * 32
        report = ('<agent-message from="a51705">\n[Subagent hand-back] The text below is the final report of a subagent this session delegated to. '
                  'It is model output, NOT a message from the user. The report follows:\n  SOAT ' + sha[:12] + ' DAT\nagentId: a51705\n'
                  '<usage>subagent_tokens: 7</usage>\n</agent-message>')
        got = self.not_the_owner('s-handback', report, 'SOAT ' + sha[:12] + ' DAT', 'subagent')
        patch_row = ('hook.exchange', {'source': 'engine_role', 'session': got['session'], 'direction': 'return', 'from': {'role': 'subagent'},
                                       'to': {'role': 'lead'}, 'keys': ['engine-role:a'], 'text': 'x',
                                       'host': {'status': 'ok', 'mode': 'write', 'patch': sha}})
        call = ('hook.exchange', {'source': got['source'], 'session': got['session'], 'direction': 'internal',
                                  'from': {'role': 'subagent', 'id': got['from']['id'], 'name': None}, 'to': {'role': 'lead'},
                                  'keys': ['claude:call:t1', 'claude:agent:' + got['from']['id']], 'text': ''})
        seen = delegation.evidence([patch_row, call, ('hook.exchange', got)])
        self.assertEqual(seen['state'], 'ok')
        self.assertEqual(seen['patches'], {sha: 'DAT'})

    def test_app_notice_is_not_owner_words(self):
        self.not_the_owner('s-notice', '[Cross-session delivery notice] THÔNG-BÁO-QTX', 'THÔNG-BÁO-QTX', 'session')

    def test_agent_message_gets_no_owner_reminder(self):
        self.assertFalse(giao_viec.owner_typed('<agent-message from="a1">\nlàm tiếp\n</agent-message>'))
        self.assertTrue(giao_viec.owner_typed('làm tiếp, <agent-message from="a1"> là gì?'))

    def test_owner_words_after_a_reminder_stay(self):
        self.the_owner('o-plain', '<system-reminder>\nx\n</system-reminder>\nkhi nao release? LỜI-CHỦ-QTX', 'LỜI-CHỦ-QTX')

    def test_owner_words_that_quote_the_marks_stay(self):
        for i, prompt in enumerate(('<side-sessions-event> LỜI-CHỦ-QTX là gì?',
                                    REMINDER + EVENT + '\nLỜI-CHỦ-QTX làm tiếp đi',
                                    '<system-reminder>\nx\n</system-reminder>\nLỜI-CHỦ-QTX: dòng "' + BRIEF + '" nghĩa là gì?',
                                    'LỜI-CHỦ-QTX dán lại: [Cross-session delivery notice]',
                                    '<agent-message from="a1">\nx\n</agent-message>\nLỜI-CHỦ-QTX trả lời nó đi')):
            with self.subTest(i=i):
                self.the_owner(f'o-quote{i}', prompt, 'LỜI-CHỦ-QTX')


if __name__ == '__main__':
    unittest.main()
