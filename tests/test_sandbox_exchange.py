"""L0: what a sandbox run's lead and roles tell each other, through the exchange gate (writer `sandbox_run`), shown in the Phân công block.

A = new behaviour, fails BY ASSERTION on the base aa1669b (getattr with a default, then an assertion); C = control, passes on base and candidate.
Fixture, fake backend and fake lead from tests/test_phancong.py. No provider, docker, ssh or real claude; the run's key is made up.
"""
import json
import re
import time
import unittest
from unittest.mock import patch

from onecrew.snapshots import Snapshots
from onecrew.v2 import exchange, plan as plans, tracking, tracking_text, tracking_web
from tests import test_bonoi as bonoi
from tests import test_phancong as ph
from tests.test_phancong import FIXTURE, assistant, flat, init, notified, result, said, started, tool_result

VI = re.compile('[àáảãạăắằẳẵặâấầẩẫậđèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵ]')
FAKE_KEY = 'zq7Qw3NOPREFIXkeyV4lue9981kdj'      # a made-up key of the run, not key-shaped (M1 reads this literal)
built = ''.join                  # made-up secrets are joined at run time
FAKE_PREFIXED = built(['sk-', 'ant-api03-FAKEFAKEFAKEFAKE0000'])  # a made-up key a mask knows by its prefix
FINISHED_KEYS = {'plan', 'run', 'state', 'turn_ended', 'limit', 'last_text', 'cost_usd', 'tokens', 'resolved_models', 'changed', 'removed', 'outside',
                 'applied', 'apply_note', 'at'}       # the keys of `sandbox.finished` on the base


def lead_call(n, tool, subagent, description, prompt, model=None, background=False, parent=None):
    data = {'description': description, 'subagent_type': subagent, 'prompt': prompt, 'run_in_background': background}
    if model: data['model'] = model
    return assistant(n, [{'type': 'tool_use', 'id': tool, 'name': 'Agent', 'input': data}], parent=parent)


def frame(report):
    """The hand-back frame the harness puts around a foreground report (as in the fixture)."""
    return ('[Subagent hand-back] The text below is the final report of a subagent this session delegated to. It is model output, NOT a message from the '
            'user. The report follows:\n  ' + report.replace('\n', '\n  ') + "\nagentId: task-x (use SendMessage with to: 'task-x' to continue this agent)\n"
            '<usage>subagent_tokens: 77\ntool_uses: 0\nduration_ms: 9</usage>')


def hand_back(n, tool, report, status='completed', tokens=77, model='claude-sonnet-5-5', with_result=True):
    """A foreground call's tool_result: the frame in the message, the bare report in tool_use_result (as the fixture has it)."""
    extra = {'status': status, 'content': [{'type': 'text', 'text': report}], 'resolvedModel': model, 'totalTokens': tokens} if with_result else None
    return tool_result(n, tool, frame(report), result=extra)


def error_result(text='Invalid API key · Please run /login', status=401, subtype='success'):
    return {'emit': {'type': 'result', 'subtype': subtype, 'is_error': True, 'api_error_status': status, 'result': text, 'total_cost_usd': 0.0, 'num_turns': 1}}


class KeyBackend(ph.FakeBackend):
    """A fake backend that knows the run's key, the way the docker backend does: scrub(text) hides it."""

    def __init__(self, scrub, script=None):
        super().__init__(script)
        self.scrub = scrub


class TestSandboxExchange(unittest.TestCase):
    for _name in ('setUp', 'git', 'need', 'raw', 'propose', 'approved', 'attempts', 'doc', 'events', 'fake'):
        locals()[_name] = getattr(bonoi.BoNoi, _name)
    for _name in ('assignment', 'sandbox', 'block_raw', 'approve_row', 'drive', 'rows', 'of'):
        locals()[_name] = getattr(ph.TestPhanCong, _name)
    del _name

    # ---- helpers
    def task_id(self, name='P1'):
        with self.ledger.transaction() as conn:
            return plans.derive(self.ledger, conn, name)['task_id']

    def talk(self, name='P1'):
        """The exchange rows of the plan's task in the order written (every writer: the fake lead is the only one in these cases)."""
        return self.of('hook.exchange', name)

    def kinds(self, name='P1'):
        return [r['direction'] for r in self.talk(name)]

    def block(self, lang='vi'):
        with tracking_text.use(lang):
            return tracking.detail(self.ledger.state_root, 'P1', comparison=False)['assignment']

    def run_plain(self, steps, backend=None):
        self.sandbox()
        self.approve_row()
        return self.drive(steps, backend=backend)

    def standard_steps(self):
        """One foreground call, one background call, two result lines: delegate, return, delegate, send, return, send."""
        return flat(init(), lead_call(1, 'c1', 'tester', 'chạy test', 'Hãy chạy bộ test và báo kết quả.', model='claude-haiku-5-5'),
                    started('c1', 'tester', 'chạy test'), notified(2, 'c1', 'BÁO CÁO TEST: 12 đạt', tokens=321), hand_back(3, 'c1', 'BÁO CÁO TEST: 12 đạt', tokens=321),
                    lead_call(4, 'b1', 'front-end', 'sửa trang', 'Sửa trang đăng nhập.', model='claude-sonnet-5-5', background=True),
                    started('b1', 'front-end', 'sửa trang'), tool_result(5, 'b1', 'Async agent launched successfully.'), result('chờ trợ lý nền', 0.01),
                    {'sleep': 0.3}, notified(6, 'b1', 'TRANG ĐÃ SỬA XONG', tokens=654), result('Đã xong cả hai việc, bạn xem lại nhé.', 0.05))

    # ---- A: the writer and the three kinds
    def test_writer_is_declared_sandbox_run_anthropic_with_token_unit(self):
        sandbox = self.sandbox()
        writer = getattr(sandbox, 'WRITER', None)
        self.assertIsNotNone(writer, 'sandbox_run declares its writer')
        self.assertEqual((writer.name, writer.vendor), ('sandbox_run', 'anthropic'))
        self.assertTrue(writer.token_unit, 'the token unit is declared')
        self.approve_row()
        self.drive(self.standard_steps())
        self.assertEqual({r['source'] for r in self.talk()}, {'sandbox_run'})
        self.assertEqual({r['vendor'] for r in self.talk()}, {'anthropic'})

    def test_delegate_text_recorded_with_role_and_model(self):
        self.run_plain(self.standard_steps())
        delegates = [r for r in self.talk() if r['direction'] == 'delegate']
        self.assertEqual(len(delegates), 2)
        first, second = delegates
        self.assertEqual(first['text'], 'Hãy chạy bộ test và báo kết quả.', 'the delegation text, not the 300-character description')
        self.assertEqual((first['from']['role'], first['to']['role'], first['to']['name'], first['model']), ('lead', 'subagent', 'tester', 'claude-haiku-5-5'))
        self.assertEqual((second['text'], second['to']['name'], second['model']), ('Sửa trang đăng nhập.', 'front-end', 'claude-sonnet-5-5'))

    def test_foreground_return_from_tool_result_without_frame(self):
        steps = flat(init(), lead_call(1, 'c1', 'tester', 'chạy test', 'Chạy test.'), started('c1', 'tester', 'chạy test'),
                     hand_back(2, 'c1', 'BÁO CÁO DÒNG 1\nDÒNG 2 của báo cáo', with_result=False), result('xong', 0.01))
        self.run_plain(steps)
        returns = [r for r in self.talk() if r['direction'] == 'return']
        self.assertEqual(len(returns), 1)
        self.assertEqual(returns[0]['text'], 'BÁO CÁO DÒNG 1\nDÒNG 2 của báo cáo', 'the report only: no frame, no agentId or usage trailer')
        self.assertNotIn('Subagent hand-back', json.dumps(self.talk(), ensure_ascii=False))
        self.assertEqual((returns[0]['from']['name'], returns[0]['to']['role']), ('tester', 'lead'))

    def test_foreground_return_takes_the_bare_report_of_tool_use_result(self):
        steps = flat(init(), lead_call(1, 'c1', 'tester', 'chạy test', 'Chạy test.'), started('c1', 'tester', 'chạy test'),
                     hand_back(2, 'c1', 'BÁO CÁO CÓ MÃ 5521', status='completed', tokens=3788, model='claude-haiku-5-5'), result('xong', 0.01))
        self.run_plain(steps)
        returns = [r for r in self.talk() if r['direction'] == 'return']
        self.assertEqual([r['text'] for r in returns], ['BÁO CÁO CÓ MÃ 5521'])
        self.assertEqual((returns[0]['model'], returns[0]['spent'], returns[0]['unit'], returns[0]['host']['status']), ('claude-haiku-5-5', 3788, 'tokens', 'completed'))

    def test_background_return_from_task_notification_summary(self):
        steps = flat(init(), lead_call(1, 'b1', 'tester', 'test nền', 'Chạy nền.', background=True), started('b1', 'tester', 'test nền'),
                     tool_result(2, 'b1', 'Async agent launched successfully. agentId: task-b1'), result('chờ', 0.01), {'sleep': 0.3},
                     notified(3, 'b1', 'BÁO CÁO NỀN 4711', tokens=999, status='failed'), result('xong', 0.02))
        self.run_plain(steps)
        returns = [r for r in self.talk() if r['direction'] == 'return']
        self.assertEqual([r['text'] for r in returns], ['BÁO CÁO NỀN 4711'], 'the launch acknowledgement is not a report')
        self.assertEqual((returns[0]['spent'], returns[0]['unit'], returns[0]['host']['status']), (999, 'tokens', 'failed'))

    def test_foreground_report_from_notification_when_tool_result_never_came(self):
        steps = flat(init(), lead_call(1, 'c1', 'tester', 'chạy test', 'Chạy test.'), started('c1', 'tester', 'chạy test'),
                     notified(2, 'c1', 'CHỈ CÓ THÔNG BÁO', tokens=50))
        done, _ = self.run_plain(steps)
        self.assertEqual(done['state'], 'incomplete')
        self.assertEqual([r['text'] for r in self.talk() if r['direction'] == 'return'], ['CHỈ CÓ THÔNG BÁO'])

    def test_send_from_result_line_to_owner(self):
        done, _ = self.run_plain(flat(init(), result('Lời cuối của lead cho chủ.', 0.02)))
        sends = [r for r in self.talk() if r['direction'] == 'send']
        self.assertEqual(len(sends), 1)
        self.assertEqual((sends[0]['text'], sends[0]['from']['role'], sends[0]['to']['id'], sends[0]['model']),
                         ('Lời cuối của lead cho chủ.', 'lead', 'owner', 'claude-opus-5-5'))
        self.assertEqual(sends[0]['host']['is_error'], 'false')
        self.assertEqual(done['last_text'], 'Lời cuối của lead cho chủ.')

    # ---- HOITHOAI: every word of the lead, a role's text and steps; never thinking
    def role_lines(self, extra=()):
        """c1 (tester): its text, a Bash call and its result (with a prefixed key), an inner Agent call whose own line has no row, its report."""
        inner = {'emit': {'type': 'user', 'parent_tool_use_id': 'c1', 'message': {'role': 'user', 'content': [
            {'type': 'tool_result', 'tool_use_id': 'r1', 'content': f'12 passed {FAKE_PREFIXED}'}]}}}
        return flat(init(), lead_call(1, 'c1', 'tester', 'chạy test', 'Chạy test.'), started('c1', 'tester', 'chạy test'),
                    assistant(2, [{'type': 'text', 'text': 'VAI-NÓI-5530'}], parent='c1'),
                    assistant(3, [{'type': 'tool_use', 'id': 'r1', 'name': 'Bash', 'input': {'command': 'pytest -q'}}], parent='c1'), inner,
                    lead_call(4, 'inner1', 'general-purpose', 'vai con', 'GIAO-TRONG-8841', parent='c1'),
                    assistant(5, [{'type': 'text', 'text': 'VAI-CỦA-VAI-2290'}], parent='inner1'), *extra,
                    hand_back(6, 'c1', 'BÁO CÁO NGOÀI'), result('xong', 0.01))

    def internal(self):
        return [(r['from']['name'], r['host'].get('call'), r['host'].get('part'), r['host'].get('tool'), r['text']) for r in self.talk() if r['direction'] == 'internal']

    def test_role_text_is_recorded_under_its_call(self):
        self.run_plain(self.role_lines())
        self.assertIn(('tester', 'c1', 'text', None, 'VAI-NÓI-5530'), self.internal())
        self.assertNotIn('VAI-CỦA-VAI-2290', json.dumps(self.talk(), ensure_ascii=False), 'a role a role started gives no row')

    def test_role_tool_calls_and_results_are_steps_under_its_call(self):
        self.run_plain(self.role_lines())
        steps = [r for r in self.internal() if r[2] in ('use', 'result')]
        self.assertEqual([r[:4] for r in steps], [('tester', 'c1', 'use', 'Bash'), ('tester', 'c1', 'result', 'Bash'), ('tester', 'c1', 'use', 'Agent')])
        self.assertIn('pytest -q', steps[0][4])
        self.assertIn('12 passed', steps[1][4])
        self.assertNotIn(FAKE_PREFIXED[:16], json.dumps(self.talk(), ensure_ascii=False))

    def test_thinking_blocks_give_no_record(self):                                     # C
        think = lambda n, parent=None: assistant(n, [{'type': 'thinking', 'thinking': 'SUY-NGHĨ-7712', 'signature': 'x'}], parent=parent)
        self.run_plain(flat(init(), think(1), lead_call(2, 'c1', 'tester', 'chạy test', 'Chạy.'), started('c1', 'tester', 'chạy test'),
                            think(3, 'c1'), hand_back(4, 'c1', 'xong'), result('xong', 0.01)))
        self.assertNotIn('SUY-NGHĨ-7712', json.dumps(self.rows(), ensure_ascii=False))

    def test_lead_text_between_calls_is_recorded_in_order(self):
        self.run_plain(flat(init(), said(1, 'TRƯỚC'), lead_call(2, 'c1', 'tester', 'chạy test', 'Chạy.'), started('c1', 'tester', 'chạy test'),
                            hand_back(3, 'c1', 'xong'), said(4, 'GIỮA'), lead_call(5, 'c2', 'tester', 'lần hai', 'Lại.'), started('c2', 'tester', 'lần hai'),
                            hand_back(6, 'c2', 'xong 2'), said(7, 'SAU'), result('hết', 0.01)))
        self.assertEqual([(r['direction'], r['text']) for r in self.talk()],
                         [('internal', 'TRƯỚC'), ('delegate', 'Chạy.'), ('return', 'xong'), ('internal', 'GIỮA'), ('delegate', 'Lại.'), ('return', 'xong 2'),
                          ('internal', 'SAU'), ('send', 'hết')])
        self.assertEqual({r['from']['role'] for r in self.talk() if r['direction'] == 'internal'}, {'lead'})

    def test_lead_own_tool_calls_are_lead_steps(self):
        self.run_plain(flat(init(), assistant(1, [{'type': 'tool_use', 'id': 'u1', 'name': 'Read', 'input': {'file_path': 'a.txt'}}]),
                            tool_result(2, 'u1', 'NỘI-DUNG-A-6610'), result('xong', 0.01)))
        self.assertEqual([r[:4] for r in self.internal()], [('lead', None, 'use', 'Read'), ('lead', None, 'result', 'Read')])
        self.assertEqual(self.internal()[1][4], 'NỘI-DUNG-A-6610')

    # ---- A: secrets and the cut
    def test_prefixed_key_is_masked_by_the_gate_in_all_three_kinds(self):
        steps = flat(init(), lead_call(1, 'c1', 'tester', 'chạy test', f'Dùng khóa {FAKE_PREFIXED} để gọi.'), started('c1', 'tester', 'chạy test'),
                     hand_back(2, 'c1', f'Tôi thấy khóa {FAKE_PREFIXED} trong tệp.'), result(f'Đã lộ {FAKE_PREFIXED}', 0.01))
        self.run_plain(steps)
        self.assertEqual(self.kinds(), ['delegate', 'return', 'send'])
        self.assertNotIn(FAKE_PREFIXED, json.dumps(self.talk(), ensure_ascii=False))
        self.assertNotIn(FAKE_PREFIXED[:16], json.dumps(self.talk(), ensure_ascii=False))
        self.assertTrue(all(r['text'] for r in self.talk()))

    def test_own_run_key_without_known_prefix_is_scrubbed_when_the_backend_has_scrub(self):
        steps = flat(init(), lead_call(1, 'c1', 'tester', 'chạy test', f'Khóa của lần chạy là {FAKE_KEY}, đừng in.'), started('c1', 'tester', 'chạy test'),
                     hand_back(2, 'c1', f'Đã thấy {FAKE_KEY} trong môi trường'), result(f'Lead nói: {FAKE_KEY}', 0.01))
        self.sandbox()
        self.approve_row()
        backend = KeyBackend(lambda text: text.replace(FAKE_KEY, '<key>'))
        self.drive(steps, backend=backend)
        self.assertEqual(self.kinds(), ['delegate', 'return', 'send'])
        blob = json.dumps(self.talk(), ensure_ascii=False)
        self.assertNotIn(FAKE_KEY, blob)
        self.assertEqual(blob.count('<key>'), 3)

    def test_own_run_key_is_scrubbed_with_the_real_docker_backend_scrub(self):
        from onecrew.v2 import sandbox_docker
        docker = sandbox_docker.DockerBackend(config={}, environ={sandbox_docker.TOKEN_VARIABLE: FAKE_KEY}, log=lambda line: None)
        docker.take_key()                      # as launch() does: from here the backend keeps only the key's length and sha256
        steps = flat(init(), lead_call(1, 'c1', 'tester', 'chạy test', f'Khóa {FAKE_KEY} đây.'), started('c1', 'tester', 'chạy test'),
                     hand_back(2, 'c1', f'thấy {FAKE_KEY}'), result(f'xong {FAKE_KEY}', 0.01))
        self.sandbox()
        self.approve_row()
        self.drive(steps, backend=KeyBackend(docker.scrub))
        self.assertEqual(self.kinds(), ['delegate', 'return', 'send'])
        self.assertNotIn(FAKE_KEY, json.dumps(self.talk(), ensure_ascii=False))
        self.assertEqual(json.dumps(self.talk(), ensure_ascii=False).count('<key>'), 3)

    def test_a_backend_that_gives_a_key_it_cannot_scrub_lets_no_text_through(self):
        steps = flat(init(), lead_call(1, 'c1', 'tester', 'chạy test', f'Khóa là {FAKE_KEY}.'), started('c1', 'tester', 'chạy test'),
                     hand_back(2, 'c1', f'thấy {FAKE_KEY}'), result(f'xong {FAKE_KEY}', 0.01))

        class Keyed(ph.FakeBackend):
            def take_key(self): return FAKE_KEY
        self.sandbox()
        self.approve_row()
        self.drive(steps, backend=Keyed())
        self.assertNotIn(FAKE_KEY, json.dumps(self.talk(), ensure_ascii=False))
        self.assertEqual({r['text'] for r in self.talk()} - {'[withheld]'}, set(), 'no text of it is shown')

    # ---- A: the ledger
    def test_records_carry_the_plan_task_id_and_pass_the_gate_check(self):
        self.run_plain(self.standard_steps())
        task = self.task_id()
        with self.ledger.transaction() as conn:
            marks = conn.execute("SELECT task_id FROM events WHERE kind='hook.exchange'").fetchall()
        self.assertEqual([m['task_id'] for m in marks], [task] * 6, 'six records, all on the plan task')
        for row in self.talk():
            self.assertEqual((row['host']['task'], row['host']['run'] is not None), (task, True))
            exchange.check({k: v for k, v in row.items() if k != 'at'})        # the door would have written it

    def test_real_stream_fixture_gives_two_delegations_two_returns_and_a_send(self):
        lines = FIXTURE.read_text(encoding='utf-8').splitlines()
        self.run_plain([{'emit': json.loads(line)} for line in lines])
        self.assertEqual(sorted(k for k in self.kinds() if k != 'internal'), ['delegate', 'delegate', 'return', 'return', 'send'], 'and the role rows it holds')
        text = {(r['direction'], r['text']) for r in self.talk()}
        self.assertIn(('delegate', 'Say the word PONG and the number 42.'), text)
        self.assertIn(('return', 'PONG, 42'), text)
        self.assertIn(('return', 'READY'), text)
        self.assertTrue(any(d == 'send' and 'PONG' in t for d, t in text))

    # ---- A: the page
    def test_job_payload_lists_delegate_return_send_in_order(self):
        self.run_plain(self.standard_steps())
        talk = self.block().get('talk') or []
        self.assertEqual([m['direction'] for m in talk], ['delegate', 'return', 'delegate', 'send', 'return', 'send'])
        self.assertEqual([m['text'] for m in talk], ['Hãy chạy bộ test và báo kết quả.', 'BÁO CÁO TEST: 12 đạt', 'Sửa trang đăng nhập.', 'chờ trợ lý nền',
                                                     'TRANG ĐÃ SỬA XONG', 'Đã xong cả hai việc, bạn xem lại nhé.'])
        self.assertEqual((talk[1]['status'], talk[1]['tokens'], talk[1]['model']), ('completed', 321, 'claude-sonnet-5-5'), 'a report: state, tokens, model it ran on')
        self.assertEqual((talk[4]['status'], talk[4]['tokens']), ('completed', 654))
        self.assertEqual({m['task'] for m in talk}, {self.task_id()})

    def test_page_block_shows_one_bubble_per_message_in_order_and_escaped(self):
        steps = flat(init(), lead_call(1, 'c1', 'tester', 'chạy test', 'Giao <b>việc</b> <script>alert(1)</script>'), started('c1', 'tester', 'chạy test'),
                     hand_back(2, 'c1', 'Trả <img src=x onerror=alert(2)>'), result('Xong <i>rồi</i>', 0.01))
        self.run_plain(steps)
        block = self.block()['html']
        self.assertIn('class="run-talk sbx-talk"', block)
        self.assertEqual(re.findall(r'<li data-talk="(giao|tra|gui)"', block), ['giao', 'tra', 'gui'])
        self.assertIn('Trao đổi công việc', block)
        self.assertIn('Điều phối → tester', block)
        self.assertIn('tester → Điều phối', block)
        self.assertIn('Điều phối → Bạn', block)
        for raw_text in ('<script>alert', '<img src=x', '<b>việc</b>', '<i>rồi</i>'): self.assertNotIn(raw_text, block, 'recorded words are HTML-escaped')
        self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;', block)
        self.assertLess(block.index('Phân công'), block.index('Trao đổi công việc'))
        for cls in ('.run-talk{', '.chain-message{', '.b-muc,'): self.assertIn(cls, tracking_web.PAGE, f'the page styles {cls}')

    def test_report_bubble_shows_state_and_tokens_and_model(self):
        self.run_plain(self.standard_steps())
        block = self.block()['html']
        self.assertIn('trạng thái completed', block)
        self.assertIn('321 token', block)
        self.assertIn('654 token', block)
        self.assertIn('model claude-haiku-5-5', block)

    def test_long_text_folds_and_short_text_does_not(self):
        long = 'dòng dài ' * 120
        self.run_plain(flat(init(), lead_call(1, 'c1', 'tester', 'chạy test', long), started('c1', 'tester', 'chạy test'), hand_back(2, 'c1', 'ngắn'),
                            result('cũng ngắn', 0.01)))
        block = self.block()['html']
        talk_part = block[block.index('Trao đổi công việc'):] if 'Trao đổi công việc' in block else ''
        self.assertEqual(talk_part.count('<details class="deep-d"><summary>'), 1, 'only the long delegation folds')
        self.assertIn('<div class="chain-message">ngắn</div>', talk_part)

    def test_english_page_block_and_every_new_word_has_its_twin(self):
        new = {lang: {k for k in tracking_web.ASSIGN_HTML[lang] if k.startswith('talk')} for lang in ('vi', 'en')}
        self.assertTrue(new['vi'], 'new words exist')
        self.assertEqual(new['vi'], new['en'], 'both languages have every new word')
        for key in new['en']: self.assertFalse(VI.search(tracking_web.ASSIGN_HTML['en'][key].lower()), key)
        self.run_plain(self.standard_steps())
        english = self.block('en')['html']
        for text in ('Work exchanges', 'Lead → tester', 'tester → Lead', 'Lead → You', 'state completed', '321 tokens'): self.assertIn(text, english)
        for text in ('Trao đổi công việc', 'Điều phối', 'Bạn'): self.assertNotIn(text, english)
        self.assertIn('Hãy chạy bộ test và báo kết quả.', english, "the AI's words are not translated")

    # ---- A and C: the error result
    def test_error_result_line_is_recorded_as_sent_text_with_its_own_fields_and_never_marked_ok(self):
        self.run_plain(flat(init(), error_result()))
        sends = [r for r in self.talk() if r['direction'] == 'send']
        self.assertEqual([s['text'] for s in sends], ['Invalid API key · Please run /login'])
        self.assertEqual((sends[0]['host']['is_error'], sends[0]['host']['api_error_status'], sends[0]['host']['subtype']), ('true', '401', 'success'))
        self.assertNotIn('ok', {k for k in sends[0] if k in ('ok', 'state', 'status')}, 'no field of the record says the run was fine')
        block = self.block()['html']
        self.assertIn('lượt kết thúc có lỗi', block)
        self.assertIn('Invalid API key', block)

    def test_error_result_line_keeps_the_run_state_value_of_the_base(self):          # C
        done, _ = self.run_plain(flat(init(), error_result()))
        self.assertEqual((done['state'], done['turn_ended'], done['limit']), ('done', True, None), 'the base logs it "done": L0 does not decide')
        self.assertEqual(done['last_text'], 'Invalid API key · Please run /login')
        self.assertLessEqual(FINISHED_KEYS, set(self.of('sandbox.finished')[0]), 'new fields allowed')
        self.assertEqual(self.of('sandbox.finished')[0]['state'], 'done')

    def test_refused_record_does_not_stop_or_change_the_run(self):                     # C
        with patch.object(exchange, 'record', side_effect=exchange.Refused('bad_text')):
            done, _ = self.run_plain(self.standard_steps())
        self.assertEqual((done['state'], done['turn_ended']), ('done', True))
        self.assertEqual(len(self.of('assignment.call_done')), 2)

    def test_own_run_key_in_a_role_name_or_model_is_scrubbed_too(self):
        steps = flat(init(), lead_call(1, 'c1', f'vai{FAKE_KEY}', 'chạy test', 'Chạy test.'), started('c1', f'vai{FAKE_KEY}', 'chạy test'),
                     hand_back(2, 'c1', 'xong', model=f'm{FAKE_KEY}'), result('xong', 0.01))
        self.sandbox()
        self.approve_row()
        self.drive(steps, backend=KeyBackend(lambda text: text.replace(FAKE_KEY, '<key>')))
        self.assertEqual(self.kinds(), ['delegate', 'return', 'send'])
        self.assertNotIn(FAKE_KEY, json.dumps(self.talk(), ensure_ascii=False))
        self.assertEqual(self.talk()[0]['to']['name'], 'vai<key>')
        self.assertEqual(self.talk()[1]['model'], 'm<key>')

    def test_run_key_is_scrubbed_from_the_whole_text(self):
        long = 'từ ' * 3000 + FAKE_KEY + ' giữa ' + 'chữ ' * 2000 + FAKE_KEY        # the key past character 8000, and at the end
        steps = flat(init(), lead_call(1, 'c1', 'tester', 'chạy test', long), started('c1', 'tester', 'chạy test'), hand_back(2, 'c1', 'xong'),
                     result('xong', 0.01))
        self.sandbox()
        self.approve_row()
        self.drive(steps, backend=KeyBackend(lambda text: text.replace(FAKE_KEY, '<key>')))
        delegate = [r for r in self.talk() if r['direction'] == 'delegate']
        self.assertEqual(len(delegate), 1)
        self.assertNotIn(FAKE_KEY[:12], json.dumps(self.rows(), ensure_ascii=False))
        whole = Snapshots(self.ledger.state_root).read_blob(delegate[0]['sha']).decode('utf-8')
        self.assertEqual((whole.count('<key>'), FAKE_KEY in whole, len(whole)), (2, False, delegate[0]['cut_from']))

    def test_empty_foreground_report_falls_back_to_the_notification_summary(self):
        steps = flat(init(), lead_call(1, 'c1', 'tester', 'chạy test', 'Chạy test.'), started('c1', 'tester', 'chạy test'),
                     notified(2, 'c1', 'TÓM TẮT CỦA THÔNG BÁO', tokens=40), tool_result(3, 'c1', '[Subagent hand-back] another frame'), result('xong', 0.01))
        self.run_plain(steps)
        self.assertEqual([r['text'] for r in self.talk() if r['direction'] == 'return'], ['TÓM TẮT CỦA THÔNG BÁO'])

    def test_call_the_harness_launched_in_the_background_reports_its_notification(self):
        steps = flat(init(), lead_call(1, 'b1', 'tester', 'test nền', 'Chạy.'), started('b1', 'tester', 'test nền'),
                     tool_result(2, 'b1', 'Async agent launched successfully.', result={'status': 'async_launched', 'agentId': 'task-b1'}),
                     result('chờ', 0.01), {'sleep': 0.3}, notified(3, 'b1', 'NỀN XONG 3141', tokens=70), result('xong', 0.02))
        self.run_plain(steps)
        self.assertEqual([r['text'] for r in self.talk() if r['direction'] == 'return'], ['NỀN XONG 3141'])

    def test_inherited_model_of_a_report_is_the_leads_and_a_role_named_owner_is_not_you(self):
        steps = flat(init(), lead_call(1, 'c1', 'owner', 'việc', 'Làm.', model='inherit'), started('c1', 'owner', 'việc'),
                     hand_back(2, 'c1', 'BÁO CÁO', with_result=False), result('xong', 0.01))
        self.run_plain(steps)
        self.assertEqual([r['model'] for r in self.talk() if r['direction'] == 'return'], ['claude-opus-5-5'])
        block = self.block()['html']
        self.assertIn('Điều phối → owner', block)
        self.assertIn('owner → Điều phối', block)

    def test_sandbox_events_keep_their_fields(self):                                    # C
        self.run_plain(self.standard_steps())
        calls = self.of('assignment.call')
        self.assertEqual(sorted(calls[0]), ['at', 'background', 'call', 'description', 'model', 'role', 'run', 'subagent_type', 'time'], 'no prompt in the call row')
        self.assertEqual(sorted(self.of('assignment.call_done')[0]), ['at', 'call', 'report_length', 'role', 'run', 'status', 'time', 'usage'])
        self.assertLessEqual(FINISHED_KEYS, set(self.of('sandbox.finished')[0]), 'every field the base has')

    def test_run_without_words_adds_no_conversation_to_the_block(self):                  # C
        self.run_plain(flat(init(), result('', 0.01)))
        self.assertEqual(self.talk(), [])
        html = self.block()['html']
        self.assertNotIn('run-talk', html)
        self.assertIn('<h3>Phân công</h3>', html)
        self.assertIn('d.assignment.html', tracking_web.PAGE, 'the plan page shows the block')

    # ---- HOITHOAI rev 6: STREAM (the lead's run to its exit, every word and step)
    def finished(self):
        return (self.of('sandbox.finished') or [{}])[-1]

    def two_turns(self):
        """A result that ends a turn, then a second delegation, its report and a last result; then the lead exits."""
        return flat(init(), lead_call(1, 'c1', 'tester', 'một', 'Một.'), started('c1', 'tester', 'một'), notified(2, 'c1', 'xong 1'), hand_back(3, 'c1', 'xong 1'),
                    result('lượt 1', 0.01), lead_call(4, 'c2', 'tester', 'hai', 'Hai.'), started('c2', 'tester', 'hai'), notified(5, 'c2', 'xong 2'),
                    hand_back(6, 'c2', 'xong 2'), result('kết luận', 0.02))

    def timed(self, tail, steps):
        """(finished record, seconds the run took) with IDLE_TAIL = tail."""
        self.approve_row()
        with patch.object(self.sandbox(), 'IDLE_TAIL', tail, create=True):
            began = time.monotonic()
            done, _ = self.drive(steps)
        return done, time.monotonic() - began

    def test_run_reads_on_after_a_result_until_the_lead_exits(self):
        done, _ = self.run_plain(self.two_turns())
        self.assertEqual([c['call'] for c in self.of('assignment.call')], ['c1', 'c2'], 'the lead is not stopped at its first result')
        self.assertEqual(self.kinds(), ['delegate', 'return', 'send', 'delegate', 'return', 'send'])
        self.assertEqual((done['last_text'], done['state'], self.finished().get('ending')), ('kết luận', 'done', 'exited'))

    def test_idle_lead_after_its_last_result_is_stopped_after_the_idle_tail(self):
        self.assertEqual(self.sandbox().__dict__.get('IDLE_TAIL'), 60)
        done, took = self.timed(0.5, flat(init(), result('xong', 0.01), {'sleep': 8}, said(2, 'QUÁ-MUỘN')))
        self.assertLess(took, 6, 'stopped after the idle tail, not at its exit')
        self.assertEqual((self.finished().get('ending'), self.finished().get('concluded'), done['state']), ('idle', False, 'done'))
        self.assertNotIn('QUÁ-MUỘN', json.dumps(self.talk(), ensure_ascii=False))

    def test_pending_role_keeps_the_run_reading_past_the_idle_tail(self):
        self.timed(0.3, flat(init(), lead_call(1, 'b1', 'tester', 'nền', 'Nền.'), started('b1', 'tester', 'nền'),
                             tool_result(2, 'b1', 'Async agent launched successfully.', result={'status': 'async_launched'}), result('đang chờ', 0.01),
                             {'sleep': 1.5}, notified(3, 'b1', 'NỀN XONG'), result('kết luận', 0.02)))
        self.assertEqual([r['text'] for r in self.talk() if r['direction'] in ('return', 'send')], ['đang chờ', 'NỀN XONG', 'kết luận'])
        self.assertEqual((self.finished().get('ending'), self.finished().get('concluded')), ('exited', True))

    def test_time_and_usd_caps_still_stop_the_run(self):                               # C
        self.sandbox()
        self.approve_row('P1')
        done, _ = self.drive(flat(init(), *[s for i in range(60) for s in (said(i, 'còn chạy'), {'sleep': 0.1})]), 'P1', minutes=0.02)
        self.assertEqual((done['state'], done['limit']['limit']), ('stopped', 'time'))
        self.approve_row('P2', dict(ph.BLOCK, max_usd=1))
        done, _ = self.drive(flat(init(), result('đắt', 2.5), *[said(i, 'còn') for i in range(3)], {'sleep': 5}), 'P2')
        self.assertEqual((done['state'], done['limit']['limit']), ('stopped', 'usage'))

    def test_stream_closed_past_the_time_cap_ends_as_limit_though_the_timer_is_late(self):
        sandbox = self.sandbox()
        real = sandbox.threading.Timer
        self.approve_row('P1')

        class Late(real):                                                              # the cap's timer (under a second here) never fires
            def start(self):
                if self.interval >= 1: super().start()
        with patch.object(sandbox.threading, 'Timer', Late):
            done, _ = self.drive(flat(init(), result('kết luận', 0.01), {'sleep': 1.2}), 'P1', minutes=0.01)
        self.assertEqual((self.finished().get('ending'), done['limit'] and done['limit']['limit']), ('limit', 'time'))

    def test_a_lead_that_closes_its_stream_but_runs_on_is_waited_for_until_the_cap(self):
        lines = ph.FakeProcess.lines

        def two(process):                                                              # the stream ends after two lines; the lead sleeps on
            yield from (line for _, line in zip(range(2), lines(process)))
        self.sandbox()
        self.approve_row('P1')
        with patch.object(ph.FakeProcess, 'lines', two):
            self.drive(flat(init(), said(1, 'bắt đầu'), {'sleep': 3}, result('không tới', 0.5)), 'P1', minutes=0.02)
        self.assertEqual(self.finished().get('ending'), 'limit', 'not taken for an exit')

    def test_lead_that_exits_after_its_conclusion_is_concluded(self):
        self.run_plain(self.two_turns())
        self.assertEqual((self.finished().get('ending'), self.finished().get('concluded')), ('exited', True))

    def test_lead_stopped_without_concluding_is_said_and_never_asked_again(self):
        done, backend = self.run_plain(flat(init(), result('lượt 1', 0.01), lead_call(2, 'c1', 'tester', 'một', 'Một.'), started('c1', 'tester', 'một')))
        self.assertEqual((self.finished().get('ending'), self.finished().get('concluded'), done['state']), ('exited', False, 'incomplete'))
        self.assertEqual(len(backend.launched), 1, 'one launch; the fake lead refuses any write')

    def test_rules_tell_the_lead_to_wait_for_every_role_and_not_run_any_in_the_background(self):
        done, _ = self.run_plain(flat(init(), result('xong', 0.01)))
        with open(done['folder'] + '/rules.md', encoding='utf-8') as rules: text = rules.read()
        self.assertIn('Never run a role in the background (no run_in_background)', text)
        self.assertIn('wait for its report', text)

    def test_lead_is_started_with_forward_subagent_text(self):
        _, backend = self.run_plain(flat(init(), result('xong', 0.01)))
        self.assertEqual(backend.launched[0]['env'].get('CLAUDE_CODE_FORWARD_SUBAGENT_TEXT'), '1')
        self.assertFalse([a for a in backend.launched[0]['argv'] if 'forward-subagent' in a], 'no flag: a claude without it would stop')

    def test_async_launched_call_is_recorded_as_background(self):
        self.run_plain(flat(init(), lead_call(1, 'b1', 'tester', 'nền', 'Nền.'), started('b1', 'tester', 'nền'),
                            tool_result(2, 'b1', 'Async agent launched successfully.', result={'status': 'async_launched'}), notified(3, 'b1', 'NỀN XONG'),
                            result('xong', 0.01)))
        self.assertEqual(self.finished().get('background'), ['b1'], 'the call input said foreground; the harness launched it in the background')
        self.assertRegex(self.block()['html'], r'data-talk="giao"[^>]*><p class="b-muc">[^<]*chạy nền')

    def test_rows_over_the_run_row_cap_are_counted_not_written(self):
        with patch.object(self.sandbox(), 'ROW_CAP', 2, create=True):
            self.run_plain(self.role_lines())
        self.assertEqual([r[2] for r in self.internal()], ['text', 'use'], 'the first two role rows only')
        self.assertEqual(self.kinds().count('internal'), 2)
        self.assertEqual([k for k in self.kinds() if k != 'internal'], ['delegate', 'return', 'send'], 'delegation, report and result always')
        self.assertEqual(self.finished().get('left_out'), 2)
        self.assertIn('2 dòng bước và chữ của vai không ghi', self.block()['html'])

    # ---- HOITHOAI rev 6: GATE (whole texts)
    PASSWORD = built(['password: ', 'Hunter2', 'Secret77'])
    PEM = built(['-----BEGIN ', 'RSA ', 'PRIVATE KEY-----\nMIIBOgIBAAJBAKj34GkxFhD90vcNLYL\n-----END ', 'RSA ', 'PRIVATE KEY-----'])

    def gate_writer(self, whole=True):
        try:
            return exchange.Writer('sandbox_run', vendor='anthropic', token_unit='tokens', **({'whole': True} if whole else {}))
        except TypeError:
            self.fail('the gate has no whole-text declaration')

    def gate_task(self):
        self.sandbox()
        self.approve_row()
        from onecrew.snapshots import Snapshots
        self.store = Snapshots(self.ledger.state_root)
        return self.task_id()

    def gate_record(self, task, writer, text, *room):
        fields = {'session': 's1', 'direction': 'delegate', 'from': {'role': 'lead'}, 'to': {'role': 'subagent', 'name': 'tester'}, 'keys': ['k1'], 'text': text}
        return exchange.record(self.ledger, task, writer, fields, *room)

    def blobs(self):
        return {p.name for p in (self.store.root / 'blobs').glob('*')}

    def test_gate_masks_secrets_anywhere_in_a_long_text(self):
        writer, task = self.gate_writer(), self.gate_task()
        kinds, text = [FAKE_PREFIXED, self.PASSWORD, self.PEM], ''
        for n, edge in enumerate([0, *range(2000, 20001, 2000)]):
            text += ('lorem ipsum ' * 200)[:max(0, edge - 12 - len(text))] + ' ' + kinds[n % 3] + ' '      # the secret spans the edge
        text += 'tail ' + kinds[2]
        row = self.gate_record(task, writer, text)
        self.assertIsNotNone(row.get('sha'), 'the whole text is stored')
        whole = self.store.read_blob(row['sha']).decode('utf-8')
        for piece in ('FAKEFAKEFAKE', 'Secret77', 'MIIBOgIBAAJB'):
            self.assertNotIn(piece, row['text'])
            self.assertNotIn(piece, whole)
        self.assertEqual(whole.count('[withheld]'), 12, 'every secret is masked, nothing else')

    def test_row_keeps_the_first_2000_characters_cut_from_and_the_whole_sha(self):
        import hashlib
        writer, task = self.gate_writer(), self.gate_task()
        words = 'alpha beta gamma ' * 300
        row = self.gate_record(task, writer, 'x ' + self.PASSWORD + ' ' + words + FAKE_PREFIXED + ' ' + words)
        expected = 'x password: [withheld] ' + words + '[withheld] ' + words
        self.assertEqual((row['text'], row['cut_from']), (expected[:2000], len(expected)))
        self.assertEqual(row.get('sha'), hashlib.sha256(expected.encode('utf-8')).hexdigest())

    def test_whole_text_is_stored_once_and_reads_back_by_its_sha(self):
        writer, task = self.gate_writer(), self.gate_task()
        text, before = 'một câu dài hơn hai nghìn ký tự ' * 200, self.blobs()
        rows = [self.gate_record(task, writer, text) for _ in range(2)]
        self.assertEqual(len(self.blobs() - before), 1, 'one stored text for the same words')
        self.assertEqual(rows[0].get('sha'), rows[1].get('sha'))
        self.assertEqual(self.store.read_blob(rows[0]['sha']), text.encode('utf-8'))

    def test_writer_without_the_whole_declaration_writes_as_before(self):                 # C
        writer, task = self.gate_writer(whole=False), self.gate_task()
        before = self.blobs()
        row = self.gate_record(task, writer, 'từ ' * 2500)
        self.assertEqual((len(row['text']), row['cut_from']), (2000, 7500))
        self.assertEqual(set(row), {'schema', 'source', 'session', 'direction', 'from', 'to', 'keys', 'observed_at', 'text', 'cut_from', 'label', 'host',
                                    'spool_id', 'vendor', 'model', 'identity', 'items', 'spent', 'unit'}, 'the keys of the base: no sha')
        self.assertEqual(self.blobs(), before, 'nothing stored')

    def test_text_and_run_caps_keep_the_head_and_say_why(self):
        writer, task = self.gate_writer(), self.gate_task()
        room_of = getattr(exchange, 'Room', None)
        self.assertIsNotNone(room_of, 'the gate has a per-run room')
        before, room = self.blobs(), room_of(5000)
        for text, cap, args in (('ab ' * 700001, 'text', ()), ('ừừừ ' * 250000, 'text', ()), ('alpha beta ' * 1000, 'run', (room,))):
            row = self.gate_record(task, writer, text, *args)
            self.assertEqual((row['text'], row.get('capped'), row.get('sha')), (text[:2000], cap, None))
        self.assertEqual((self.blobs(), room.left), (before, 5000), 'no whole text stored over a cap')
        row = self.gate_record(task, writer, 'gamma ' * 500, room)
        self.assertEqual((row.get('capped'), room.left), (None, 5000 - 3000), 'a text that fits is stored and uses the room')

    # ---- HOITHOAI rev 6: PAGE (grouped conversation, the door, the outcome)

    def role_steps(self):
        """A role that speaks, runs two tools, reports."""
        def use(n, tool, command): return assistant(n, [{'type': 'tool_use', 'id': tool, 'name': 'Bash', 'input': {'command': command}}], parent='c1')

        def back(tool, text): return {'emit': {'type': 'user', 'parent_tool_use_id': 'c1', 'message': {'role': 'user', 'content': [
            {'type': 'tool_result', 'tool_use_id': tool, 'content': text}]}}}
        return flat(init(), lead_call(1, 'c1', 'tester', 'chạy test', 'Chạy bộ test.'), started('c1', 'tester', 'chạy test'),
                    assistant(2, [{'type': 'text', 'text': 'LỜI-VAI-4417'}], parent='c1'), use(3, 'r1', 'ls ' + 'x' * 500), back('r1', 'a.txt'),
                    use(4, 'r2', 'pwd'), back('r2', 'y' * 500), hand_back(5, 'c1', 'BÁO CÁO CUỐI'), result('Lời cuối', 0.01))

    def test_whole_text_door_serves_only_keys_named_by_this_plans_rows(self):
        from onecrew.ledger import LedgerError
        from onecrew.snapshots import Snapshots
        long = 'từ ' * 10000                                 # 30000 characters, no secret
        self.run_plain(flat(init(), lead_call(1, 'c1', 'tester', 'chạy test', long), started('c1', 'tester', 'chạy test'), hand_back(2, 'c1', 'ngắn'),
                            result('xong', 0.01)))
        delegate = [r for r in self.talk() if r['direction'] == 'delegate']
        sha = delegate[0].get('sha') if delegate else None
        self.assertTrue(sha, 'the long delegation row names its whole text')
        door = getattr(tracking, 'whole_text', None)
        self.assertIsNotNone(door, 'the page has a door to a whole text')
        root = self.ledger.state_root
        got = door(root, 'P1', sha)
        self.assertEqual((got['sha'], got.get('read_only')), (sha, True))
        self.assertGreater(len(got['text']), 2000, 'not cut at the row cut')
        self.assertEqual(got['text'].rstrip(), long.rstrip(), 'the whole masked text, no cap below the 2 MB per-text cap')
        other = Snapshots(root).blob('text of no row'.encode())
        started_sha = self.of('sandbox.started')[0]['sha']
        for bad in ('0' * 64, other, started_sha):
            with self.assertRaises(PermissionError, msg=bad): door(root, 'P1', bad)
        for bad in ('xyz', None, sha[:63]):
            with self.assertRaises(LedgerError): door(root, 'P1', bad)

    def test_page_groups_rows_by_call_with_steps_collapsed(self):
        import html as htmllib
        self.run_plain(self.role_steps())
        part = self.block()['html']
        part = part[part.find('Trao đổi công việc'):] if 'Trao đổi công việc' in part else ''
        marks = [part.find(x) for x in ('data-talk="giao"', 'LỜI-VAI-4417', '<details class="sbx-steps">', 'BÁO CÁO CUỐI', 'Lời cuối')]
        self.assertTrue(all(i >= 0 for i in marks) and marks == sorted(marks), f'delegation, role text, steps, report, then the lead: {marks}')
        self.assertLess(part.find('LỜI-VAI-4417'), part.find('data-talk="tra"'), "the role's words come before its report")
        self.assertEqual(part.count('<details class="sbx-steps">'), 1, 'consecutive steps fold into one element')
        self.assertEqual(re.findall(r'<details class="sbx-steps"><summary>(\d+) bước</summary>', part), ['4'])
        self.assertIsNone(re.search(r'<details[^>]* open', part), 'closed')
        inline = [htmllib.unescape(c) for c in re.findall(r'<code>(.*?)</code>', part, re.S)]
        self.assertEqual(len(inline), 4)
        self.assertTrue(inline and all(len(c) <= 300 for c in inline), [len(c) for c in inline])
        self.assertIn('data-talk="loi"', part)

    def test_head_data_carries_the_assignment_block(self):
        self.run_plain(self.standard_steps())
        full = self.block()
        head = tracking.head(self.ledger.state_root, 'P1', comparison=False).get('assignment') or {}
        self.assertEqual((head.get('run'), head.get('html')), (full['run'], full['html']), 'the block shows as soon as the task opens')

    def test_page_keeps_recorded_order_when_a_call_resumes(self):
        import html as htmllib
        row = lambda d, call, text: {'direction': d, 'call': call, 'text': text, 'from': {'role': 'lead'}, 'to': {'role': 'lead'}}
        part = tracking_web._talk_html([row('delegate', 'A', 'GIAO-A'), row('internal', None, 'LEAD-GIUA'), row('return', 'A', 'BAO-A')],
                                       tracking_web.ASSIGN_HTML['vi'], htmllib.escape)
        self.assertLess(part.find('GIAO-A'), part.find('LEAD-GIUA'))
        self.assertLess(part.find('LEAD-GIUA'), part.find('BAO-A'), 'a later row of a call never moves above an earlier row')
        self.assertLess(part.find('LEAD-GIUA'), part.find('data-call="A"'), 'the resumed call has its own group, at its place')

    def test_gate_masks_a_named_secret_across_a_window_edge(self):
        writer, task = self.gate_writer(), self.gate_task()
        value = 'zqa kel ' * 190                                   # made-up words, only its name gives it away
        row = self.gate_record(task, writer, 'w ' * 1490 + 'password: "' + value + '" ' + 'w ' * 2000)
        whole = self.store.read_blob(row['sha']).decode('utf-8')
        self.assertNotIn('zqa kel', whole)
        self.assertIn('password: ', whole)

    def test_gate_keeps_the_text_round_a_secret_at_a_window_start(self):
        writer, task = self.gate_writer(), self.gate_task()
        row = self.gate_record(task, writer, 'A' * 2000 + ' ' + self.PASSWORD + ' ' + 'A' * 2100)        # a window starts inside the line
        whole = self.store.read_blob(row['sha']).decode('utf-8')
        self.assertNotIn('Secret77', whole)
        self.assertEqual(whole.count('A'), 4100, 'only the secret is withheld, not the text round it')

    def test_gate_masks_secrets_that_straddle_a_window_start(self):
        key = built(['api_key=', 'Rk7', 'Wm2Pq9Lx' * 4])
        named = (built(['mật khẩu: ', 'Hunter2Secret77']), built(['mysql -p', 'Hunter2Secret77']))      # masked as the window starts on their name
        for secret, piece in ((self.PASSWORD, 'Secret77'), (key, 'Wm2Pq9Lx'), (FAKE_PREFIXED, 'FAKEFAKE'), *((n, 'Secret77') for n in named),
                              (built(['password: withheld', 'ZZ']), 'withheld[')):         # a value that reads like the mark itself
            for edge in (2000, 4000):
                for back in range(len(secret) + 2):                                  # every place the window start can cut it
                    text = ('lorem ipsum ' * 400)[:edge - back - 1] + ' ' + secret + ' ' + 'lorem ipsum ' * 400
                    self.assertNotIn(piece, exchange.masked_whole(text), (secret[:8], edge, back))

    def test_finding_what_a_window_withholds_is_quick_with_many_secrets(self):
        window = (self.PASSWORD + ' ' + 'ab' * 30 + '\n') * 46                         # 4000 characters, 46 secrets, a repeated fill
        began = time.monotonic()
        spans = getattr(exchange, '_changed', lambda w: [])(window[:4000])
        self.assertLess(time.monotonic() - began, 0.5)
        self.assertEqual(len(spans), 46)

    def test_windows_withhold_what_the_masker_withholds_on_the_whole_text(self):
        def held(spans): return {i for lo, hi in spans for i in range(lo, hi)}
        value = built(['Hunter2', 'Secret77'])
        secrets = (self.PASSWORD, built(['mật khẩu: ', value]), built(['api_key=Rk7', 'Wm2Pq9Lx' * 4]), built(['password: ', value, 'A' * 2100]))
        for fill in ('lorem ipsum ', 'abcde'):
            for secret in secrets:
                for back in (-1, 0, 1, 12):                                           # the secret's name at, just past and before a window start
                    text = (fill * 900)[:2000 + back] + ' ' + secret + ' ' + (fill * 900)[:2300]
                    with patch.object(exchange, 'MASK_WINDOW', 10 ** 9): oracle = held(exchange._changed(text))     # the whole text in true context
                    windows = held(getattr(exchange, '_spans', lambda t: [])(text))
                    self.assertFalse(oracle - windows, (fill, secret[:10], back))
                    self.assertLessEqual(len(windows - oracle), 12, (fill, secret[:10], back, 'a few characters more at most'))

    def test_page_note_says_whole_text_and_what_is_not_shown(self):
        self.run_plain(self.standard_steps())
        vi, en = self.block('vi')['html'], self.block('en')['html']
        for gone in ('tối đa 2000 ký tự', 'bước bên trong của vai không ghi'): self.assertNotIn(gone, vi)
        for gone in ('at most 2000 characters', 'inner steps of a role'): self.assertNotIn(gone, en)
        for need in ('Xem hết', 'suy nghĩ', 'do một vai khác khởi động'): self.assertIn(need, vi)
        for need in ('See all', 'thinking', 'another role started'): self.assertIn(need, en)
        self.assertFalse(VI.search(tracking_web.ASSIGN_HTML['en']['talk_note'].lower()))

    def test_report_and_page_say_whether_the_lead_concluded(self):
        from onecrew.v2 import report
        root = self.ledger.state_root
        self.run_plain(flat(init(), lead_call(1, 'c1', 'tester', 'chạy test', 'Chạy.'), started('c1', 'tester', 'chạy test'), notified(2, 'c1', 'xong phần'), hand_back(3, 'c1', 'xong phần'),
                            result('Kết luận của lead', 0.01)))
        words = {'vi': ('Lead đã kết luận.', 'Lead dừng khi chưa kết luận'), 'en': ('The lead concluded.', 'The lead stopped without concluding')}
        for lang, (yes, no) in words.items():
            for text in (report.render_assignment(root, 'P1', lang=lang), self.block(lang)['html']):
                self.assertIn(yes, text)
                self.assertNotIn(no, text)
        self.assertNotIn('Lead dừng', report.render_assignment(root, 'P1', lang='vi'))
        self.drive(flat(init(), lead_call(1, 'c1', 'tester', 'chạy test', 'Chạy.'), started('c1', 'tester', 'chạy test')))
        for lang, why in (('vi', 'thoát khi chưa kết luận'), ('en', 'it exited before concluding')):
            for text in (report.render_assignment(root, 'P1', lang=lang), self.block(lang)['html']):
                self.assertIn(words[lang][1], text)
                self.assertIn(why, text)
                self.assertNotIn(words[lang][0], text)


if __name__ == '__main__':
    unittest.main()
