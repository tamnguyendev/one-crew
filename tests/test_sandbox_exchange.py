"""L0: what the lead of a sandbox run and its roles tell each other is recorded through the shared exchange gate (onecrew/v2/exchange.py,
writer `sandbox_run`) and shown in the Phân công block of the plan page ("Trao đổi công việc", one bubble per message).

Kinds of case: A = new behaviour, fails BY ASSERTION on the base aa1669b (it asks the ledger or the page for what only the new code writes, never
through a name only the new code has: getattr with a default, then an assertion); C = control, passes on the base and must keep passing.

Fixture, fake backend and fake lead: tests/test_phancong.py (its helpers are borrowed by name, its cases are not run again). No provider, no docker, no
ssh, no real claude: the lead is a Python process that prints stream-json lines; the "Claude key" of the run is a made-up text.
"""
import json
import re
import unittest
from unittest.mock import patch

from onecrew.v2 import exchange, plan as plans, tracking, tracking_text, tracking_web
from tests import test_bonoi as bonoi
from tests import test_phancong as ph
from tests.test_phancong import FIXTURE, assistant, flat, init, notified, result, said, started, tool_result

VI = re.compile('[àáảãạăắằẳẵặâấầẩẫậđèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵ]')
FAKE_KEY = 'zq7Qw3NOPREFIXkeyV4lue9981kdj'      # a made-up Claude key of the run: no prefix any mask knows
FAKE_PREFIXED = 'sk-' + 'ant-api03-FAKEFAKEFAKEFAKE0000'  # a made-up key a mask knows by its prefix (built here: no key-shaped text in the file)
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

    # ---- helpers ---------------------------------------------------------------------------------------------------------------------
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
        """One foreground call, one background call, two result lines (the first ends a turn while the background call runs): delegate, return,
        delegate, send, return, send."""
        return flat(init(), lead_call(1, 'c1', 'tester', 'chạy test', 'Hãy chạy bộ test và báo kết quả.', model='claude-haiku-5-5'),
                    started('c1', 'tester', 'chạy test'), notified(2, 'c1', 'BÁO CÁO TEST: 12 đạt', tokens=321), hand_back(3, 'c1', 'BÁO CÁO TEST: 12 đạt', tokens=321),
                    lead_call(4, 'b1', 'front-end', 'sửa trang', 'Sửa trang đăng nhập.', model='claude-sonnet-5-5', background=True),
                    started('b1', 'front-end', 'sửa trang'), tool_result(5, 'b1', 'Async agent launched successfully.'), result('chờ trợ lý nền', 0.01),
                    {'sleep': 0.3}, notified(6, 'b1', 'TRANG ĐÃ SỬA XONG', tokens=654), result('Đã xong cả hai việc, bạn xem lại nhé.', 0.05))

    # ---- A: the writer and the three kinds -------------------------------------------------------------------------------------------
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

    # ---- A: what is not recorded --------------------------------------------------------------------------------------------------------
    def test_helper_inner_lines_with_parent_tool_use_id_are_not_recorded(self):
        steps = flat(init(), lead_call(1, 'c1', 'tester', 'chạy test', 'Chạy test.'), started('c1', 'tester', 'chạy test'),
                     lead_call(2, 'inner1', 'general-purpose', 'việc bên trong', 'LỜI-GIAO-BÊN-TRONG-8841', parent='c1'),
                     assistant(3, [{'type': 'text', 'text': 'BƯỚC-BÊN-TRONG-5530'}], parent='c1'),
                     {'emit': {'type': 'user', 'parent_tool_use_id': 'c1', 'message': {'role': 'user', 'content': [
                         {'type': 'tool_result', 'tool_use_id': 'inner1', 'content': 'KẾT-QUẢ-BÊN-TRONG-2290'}]}}},
                     hand_back(4, 'c1', 'BÁO CÁO NGOÀI'), result('xong', 0.01))
        self.run_plain(steps)
        self.assertEqual(self.kinds(), ['delegate', 'return', 'send'], "only the lead's own lines")
        blob = json.dumps(self.talk(), ensure_ascii=False)
        for inner in ('LỜI-GIAO-BÊN-TRONG-8841', 'BƯỚC-BÊN-TRONG-5530', 'KẾT-QUẢ-BÊN-TRONG-2290'): self.assertNotIn(inner, blob)

    def test_thinking_and_lead_working_text_are_not_recorded(self):
        steps = flat(init(), assistant(1, [{'type': 'thinking', 'thinking': 'SUY-NGHĨ-RIÊNG-7712', 'signature': 'x'}]),
                     said(2, 'LỜI-GIỮA-CHỪNG-3345'), lead_call(3, 'c1', 'tester', 'chạy test', 'Chạy test.'), started('c1', 'tester', 'chạy test'),
                     hand_back(4, 'c1', 'xong phần'), result('Lời cuối', 0.01))
        self.run_plain(steps)
        self.assertEqual(self.kinds(), ['delegate', 'return', 'send'])
        blob = json.dumps(self.talk(), ensure_ascii=False)
        for hidden in ('SUY-NGHĨ-RIÊNG-7712', 'LỜI-GIỮA-CHỪNG-3345'): self.assertNotIn(hidden, blob)

    # ---- A: secrets and the cut ----------------------------------------------------------------------------------------------------------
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

    def test_texts_are_cut_at_the_gates_2000_characters(self):
        long = 'từ ' * 2500                               # 7500 characters, no secret
        steps = flat(init(), lead_call(1, 'c1', 'tester', 'chạy test', long), started('c1', 'tester', 'chạy test'), hand_back(2, 'c1', long),
                     result(long, 0.01))
        self.run_plain(steps)
        self.assertEqual(self.kinds(), ['delegate', 'return', 'send'])
        for row in self.talk():
            self.assertEqual((len(row['text']), exchange.CUT), (2000, 2000))
            self.assertGreater(row['cut_from'] or 0, 2000, 'the record says it was cut')

    # ---- A: the ledger -------------------------------------------------------------------------------------------------------------------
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
        self.assertEqual(sorted(self.kinds()), ['delegate', 'delegate', 'return', 'return', 'send'])
        text = {(r['direction'], r['text']) for r in self.talk()}
        self.assertIn(('delegate', 'Say the word PONG and the number 42.'), text)
        self.assertIn(('return', 'PONG, 42'), text)
        self.assertIn(('return', 'READY'), text)
        self.assertTrue(any(d == 'send' and 'PONG' in t for d, t in text))

    # ---- A: the page -----------------------------------------------------------------------------------------------------------------------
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

    # ---- A and C: the error result -----------------------------------------------------------------------------------------------------------
    def test_error_result_line_is_recorded_as_sent_text_with_its_own_fields_and_never_marked_ok(self):
        self.run_plain(flat(init(), error_result()))
        sends = [r for r in self.talk() if r['direction'] == 'send']
        self.assertEqual([s['text'] for s in sends], ['Invalid API key · Please run /login'])
        self.assertEqual((sends[0]['host']['is_error'], sends[0]['host']['api_error_status'], sends[0]['host']['subtype']), ('true', '401', 'success'))
        self.assertNotIn('ok', {k for k in sends[0] if k in ('ok', 'state', 'status')}, 'no field of the record says the run was fine')
        block = self.block()['html']
        self.assertIn('lượt kết thúc có lỗi', block)
        self.assertIn('Invalid API key', block)

    def test_error_result_line_leaves_the_run_state_as_the_base_has_it(self):          # C
        done, _ = self.run_plain(flat(init(), error_result()))
        self.assertEqual((done['state'], done['turn_ended'], done['limit']), ('done', True, None), 'the base logs it "done": L0 does not decide')
        self.assertEqual(done['last_text'], 'Invalid API key · Please run /login')
        self.assertEqual(set(self.of('sandbox.finished')[0]), FINISHED_KEYS, 'no field added to the run record')
        self.assertEqual(self.of('sandbox.finished')[0]['state'], 'done')

    def test_refused_record_does_not_stop_or_change_the_run(self):                     # C
        with patch.object(exchange, 'record', side_effect=exchange.Refused('bad_text')):
            done, _ = self.run_plain(self.standard_steps())
        self.assertEqual((done['state'], done['turn_ended']), ('done', True))
        self.assertEqual(len(self.of('assignment.call_done')), 2)

    def test_failing_write_does_not_stop_or_change_the_run(self):
        with patch.object(exchange, 'record', side_effect=RuntimeError('the ledger is busy')):
            done, _ = self.run_plain(self.standard_steps())
        self.assertEqual((done['state'], done['turn_ended']), ('done', True))
        self.assertEqual(len(self.of('assignment.call_done')), 2)
        self.assertEqual(self.talk(), [])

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

    def test_piece_of_a_key_split_by_the_scrub_window_is_not_kept(self):
        many = (FAKE_KEY + ' ') * 300                    # 9000 characters: the scrub window ends inside a key, the scrubbed text is short
        steps = flat(init(), lead_call(1, 'c1', 'tester', 'chạy test', many), started('c1', 'tester', 'chạy test'), hand_back(2, 'c1', 'xong'),
                     result('xong', 0.01))
        self.sandbox()
        self.approve_row()
        self.drive(steps, backend=KeyBackend(lambda text: text.replace(FAKE_KEY, '<key>')))
        delegate = [r for r in self.talk() if r['direction'] == 'delegate']
        self.assertEqual(len(delegate), 1)
        self.assertTrue(delegate[0]['text'].startswith('<key> <key>'))
        self.assertNotIn(FAKE_KEY[:12], json.dumps(self.talk(), ensure_ascii=False))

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
        self.assertEqual(set(self.of('sandbox.finished')[0]), FINISHED_KEYS)

    def test_run_without_words_adds_no_conversation_to_the_block(self):                  # C
        self.run_plain(flat(init(), result('', 0.01)))
        self.assertEqual(self.talk(), [])
        html = self.block()['html']
        self.assertNotIn('run-talk', html)
        self.assertIn('<h3>Phân công</h3>', html)
        self.assertIn('d.assignment.html', tracking_web.PAGE, 'the plan page shows the block')


if __name__ == '__main__':
    unittest.main()
