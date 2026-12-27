"""test_slack4 (SLACK3C): what the owner types in a task's Slack thread reaches that task's lead as a note. Driven the way it is used: `slack setup`, run_once
with a fake Slack that speaks the real request format, and the lead's `hook prompt`. A test_c_* case also passes on the base."""
import contextlib
import io
import json
import os
import sys
import tempfile
import types
import unittest
import urllib.parse
from pathlib import Path
from unittest.mock import patch

if sys.platform != 'win32' and 'msvcrt' not in sys.modules:        # run_once locks a file with msvcrt
    _stub = types.ModuleType('msvcrt')
    _stub.LK_NBLCK, _stub.LK_UNLCK, _stub.locking = 2, 0, lambda *a: None
    sys.modules['msvcrt'] = _stub

from onecrew.v2 import hook_cli, ownership, slack_cli, slack_config, slack_send, slack_turns

OWNER, MAIN = 'U0OWNER0001', 'C0MAIN0001'


class Fake:
    """chat.postMessage, chat.update, pins and conversations.replies; `typed` are the messages of people in a thread; fail(method, payload) gives an error."""

    def __init__(self):
        self.calls, self.sent, self.typed, self.fail, self.n = [], {}, [], None, 0

    def stamp(self):
        self.n += 1
        return '1700000000.%06d' % self.n

    def open(self, request, timeout=None):
        address = urllib.parse.urlsplit(request.full_url)
        method = address.path.rsplit('/', 1)[-1]
        payload = json.loads(request.data.decode('utf-8')) if request.data else dict(urllib.parse.parse_qsl(address.query))
        self.calls.append((method, payload, request.get_method()))
        error = self.fail(method, payload) if self.fail else None
        answer = {'ok': False, 'error': error} if error else {'ok': True}
        if not error and method == 'conversations.open': answer['channel'] = {'id': 'D0000000001'}
        if not error and method == 'chat.postMessage':
            answer['ts'] = self.stamp()
            self.sent[answer['ts']] = dict(payload)
        if not error and method == 'chat.update': self.sent[payload['ts']]['text'] = payload['text']
        if not error and method == 'conversations.replies':
            answer['messages'] = [m for m in self.typed if m['thread_ts'] == payload['ts'] and float(m['ts']) > float(payload['oldest'])]
        return io.BytesIO(json.dumps(answer).encode('utf-8'))

    def type(self, head, text, user=OWNER, **more):
        self.typed.append(dict({'type': 'message', 'user': user, 'text': text, 'ts': self.stamp(), 'thread_ts': head}, **more))

    def said(self, head):
        return [m['text'] for m in self.sent.values() if m.get('thread_ts') == head]

    def answers(self, head):
        return [t for t in self.said(head) if t.startswith(('Đã ghi ', 'Đã chuyển cho lead', 'Việc này đã'))]


class Slack4Tests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        home = Path(folder.name)
        self.root, self.project = home / 'state', home / 'repo'
        (self.project / '.onecrew').mkdir(parents=True)
        for name in ('LOCALAPPDATA', 'APPDATA', 'HOME', 'USERPROFILE', 'CLAUDE_CODE_ENTRYPOINT'):
            patcher = patch.dict(os.environ, {name: 'cli' if name.startswith('CLAUDE') else str(home / name)})
            patcher.start()
            self.addCleanup(patcher.stop)
        self.task = {'id': 'A', 'plan': 'A', 'headline': 'trang đăng nhập', 'owner_view': {'request': 'trang đăng nhập'}, 'contract_revision': 1,
                     'last_update': {'at': '2026-12-24T09:00:00'}, 'needs_user': []}
        for target, value in (('onecrew.v2.tracking.overview', lambda *a, **k: {'projects': [{'path': str(self.project), 'tasks': [dict(self.task)]}]}),
                              ('onecrew.v2.tracking_rounds.story', lambda r, plan, **k: {'plan': plan, 'group': 'ai', 'turn': {'who': 'ai'}, 'rounds': []}),
                              ('onecrew.v2.slack_thread.contract_for', lambda r, plan: None),
                              ('onecrew.v2.ownership.in_ai_session', lambda: False), ('onecrew.v2.slack_config.require_real_local', lambda: None)):
            patcher = patch(target, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.fake = Fake()
        self.client = slack_send.SlackClient('xoxb-test-token', base_url='http://slack.invalid/api', opener=self.fake)
        slack_config.save(self.root, MAIN, OWNER)
        slack_config.set_threads(self.root, True)
        self.run_once()
        self.run_once()
        self.head = next(ts for ts, m in self.fake.sent.items() if not m.get('thread_ts') and m.get('username'))

    def run_once(self):
        return slack_turns.run_once(self.root, self.client, now='2026-12-24T10:15:00')

    def command(self, *words):
        with contextlib.redirect_stdout(io.StringIO()):
            return slack_cli.main(['--state-root', str(self.root), 'slack', *words], client=self.client)

    def on(self):
        self.assertEqual(self.command('setup', '--replies', 'on'), 0)

    def hook(self, verb='prompt', task='A', **event):
        plan = {'plan': task, 'revision': 1, 'anchor_task': task, 'state_root': str(self.root), 'project': str(self.project), 'status': 'approved', 'mode': 'log',
                'owned': [], 'milestones': []}
        (self.project / '.onecrew' / 'active-plan.json').write_text(json.dumps(plan), encoding='utf-8')
        event = dict({'session_id': 's1', 'prompt': 'làm tiếp', 'hook_event_name': 'SessionStart' if verb == 'session' else 'UserPromptSubmit'}, **event)
        out = io.StringIO()
        with patch('sys.stdin', types.SimpleNamespace(buffer=io.BytesIO(json.dumps(event).encode('utf-8')))), contextlib.redirect_stdout(out):
            self.assertEqual(hook_cli.main(['--project', str(self.project), 'hook', verb]), 0)
        text = out.getvalue().strip()
        return json.loads(text)['hookSpecificOutput']['additionalContext'] if text else ''

    def test_c_off_reads_nothing(self):
        self.fake.type(self.head, 'nhớ kiểm trên điện thoại')
        self.run_once()
        self.assertNotIn('conversations.replies', [m for m, _, _ in self.fake.calls])
        self.assertNotIn('nhớ kiểm', self.hook())

    def test_c_bell_still_rings(self):
        self.task.update(needs_user=[{'kind': 'approve', 'revision': 1, 'id': 'A'}], last_update={'at': '2026-12-24T09:30:00'})
        self.run_once()
        self.assertTrue(any(t.startswith('<@' + OWNER + '>') for t in self.fake.said(self.head)))

    def test_note_reaches_the_lead_once_and_the_thread_follows(self):
        self.on()
        self.fake.type(self.head, 'nhớ kiểm trên điện thoại &lt;thật&gt;')
        self.run_once()
        self.assertEqual(len(self.fake.answers(self.head)), 1)
        self.assertIn('Chưa ai đọc', self.fake.answers(self.head)[0])
        self.assertEqual(self.hook(task='B'), '')                       # another task's lead gets nothing
        self.assertNotIn('nhớ kiểm', self.hook(agent_id='helper'))
        context = self.hook()
        self.assertIn('nhớ kiểm trên điện thoại <thật>', context)
        self.assertIn('DỮ LIỆU', context)
        self.assertNotIn('nhớ kiểm', self.hook())
        self.run_once()
        self.run_once()
        self.assertEqual(len(self.fake.answers(self.head)), 1)
        self.assertTrue(self.fake.answers(self.head)[0].startswith('Đã chuyển cho lead'))
        self.assertIn(('conversations.replies', 'GET'), [(m, how) for m, _, how in self.fake.calls])

    def test_only_the_owner_new_replies(self):
        self.fake.type(self.head, 'tin cũ trước khi bật')
        self.on()
        self.fake.type(self.head, 'người khác', user='U0OTHER0001')
        self.fake.type(self.head, 'của bot', bot_id='B1')
        self.fake.type(self.head, 'sửa trước khi đọc', edited={'ts': '1'})
        self.fake.type(self.head, 'kèm ảnh', subtype='file_share')
        self.fake.type(self.head, '<@U0BOT000001> nhờ xem giúp')
        self.fake.type(self.head, 'tin hệ thống', subtype='channel_join')
        self.fake.type(self.head, 'gửi cả ra kênh', subtype='thread_broadcast')
        self.run_once()
        context = self.hook(verb='session')
        for kept in ('gửi cả ra kênh', 'sửa trước khi đọc', 'kèm ảnh', 'nhờ xem giúp'):
            self.assertIn(kept, context)
        for hidden in ('tin cũ', 'người khác', 'của bot', 'tin hệ thống'):
            self.assertNotIn(hidden, context)

    def test_a_run_that_dies_midway_keeps_one_note(self):
        self.on()
        self.fake.type(self.head, 'một')
        self.fake.type(self.head, 'hai')
        real, seen = os.replace, []

        def dies(source, target):                                       # the second note cannot be written: the run ends before the cursor moves
            if 'slack-inbox' in str(target):
                seen.append(target)
                if len(seen) == 2: raise OSError('mất điện')
            return real(source, target)
        with patch('os.replace', dies):
            self.run_once()
        self.run_once()
        self.run_once()
        context = self.hook()
        self.assertEqual((context.count('"một"'), context.count('"hai"'), len(self.fake.answers(self.head))), (1, 1, 1))

    def test_typed_consent_is_answered_with_the_machine_way(self):
        self.on()
        self.task.update(needs_user=[{'kind': 'approve', 'revision': 1, 'id': 'A'}], last_update={'at': '2026-12-24T09:30:00'})
        self.fake.type(self.head, 'đồng ý')
        self.run_once()
        answer = self.fake.answers(self.head)[0]
        self.assertIn('không phải lời duyệt', answer)
        self.assertIn('phải làm trên máy', answer)
        self.assertIn('KHÔNG dùng làm lời duyệt', self.hook())
        reminder = next(t for t in self.fake.said(self.head) if t.startswith('<@'))
        self.assertIn('chỉ là lời nhắn cho lead', reminder)
        self.assertNotIn('không tới được', reminder)

    def test_finished_task_says_no_lead(self):
        self.on()
        self.task.update(root_status='accepted', last_update={'at': '2026-12-24T09:40:00'})
        self.fake.type(self.head, 'thêm ý này')
        self.run_once()
        self.assertTrue(self.fake.answers(self.head)[0].startswith('Việc này đã xong'))

    def test_missing_scope_is_told_once_and_the_bell_goes_on(self):
        self.on()
        self.fake.fail = lambda method, p: 'missing_scope' if method == 'conversations.replies' else None
        self.run_once()
        self.run_once()
        self.task.update(needs_user=[{'kind': 'approve', 'revision': 1, 'id': 'A'}], last_update={'at': '2026-12-24T09:30:00'})
        self.run_once()
        told = [m['text'] for m in self.fake.sent.values() if 'groups:history' in m['text']]
        self.assertEqual(len(told), 1)
        self.assertTrue(any(t.startswith('<@' + OWNER + '>') for t in self.fake.said(self.head)))

    def pull(self, *words):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = slack_cli.main(['--project', str(self.project), '--state-root', str(self.root), 'slack', 'replies', *words])
        return code, json.loads(out.getvalue())

    def test_only_the_lead_session_reads_with_the_command_once(self):
        self.on()
        self.hook()                                                     # the lead's hook has served the task: its session id (s1) is now written beside the notes
        self.fake.type(self.head, 'đọc bằng lệnh')
        self.run_once()
        code, value = self.pull('--plan', 'A')                          # the owner's own terminal: the note is shown and nothing is marked handed over
        self.assertEqual((code, value.get('notes')), (0, 1))
        self.assertIn('đọc bằng lệnh', value['text'])
        self.assertIn('KHÔNG dùng làm lời duyệt', value['text'])
        self.assertEqual(self.pull('--plan', 'A')[1]['notes'], 1)
        self.run_once()
        self.assertTrue(self.fake.answers(self.head)[0].startswith('Đã ghi '))
        calls = len(self.fake.calls)
        with patch('onecrew.v2.ownership.in_ai_session', lambda: True):
            for session in ('s2', ''):                                  # another session, or one that does not say who it is
                with patch.dict(os.environ, {'CLAUDE_CODE_SESSION_ID': session}):
                    code, value = self.pull('--plan', 'A')
                self.assertEqual(code, 2)
                self.assertIn('Chỉ phiên lead', value['error'])
            with patch.dict(os.environ, {'CLAUDE_CODE_SESSION_ID': 's1'}):
                code, value = self.pull('--plan', 'A')
                self.assertEqual((code, value.get('notes')), (0, 1))
                self.assertIn('đọc bằng lệnh', value['text'])
                self.assertEqual(self.pull('--plan', 'A')[1]['notes'], 0)           # handed over once
                self.assertEqual(self.pull('--plan', 'A', '--again')[1]['notes'], 1)
        self.assertEqual(len(self.fake.calls), calls)                   # the command never calls Slack
        self.assertEqual(self.pull()[1]['notes'], 0)
        self.assertNotIn('đọc bằng lệnh', self.hook())
        self.run_once()
        self.assertTrue(self.fake.answers(self.head)[0].startswith('Đã chuyển cho lead'))
        self.assertEqual(self.pull('--plan', 'KHONGCO')[0], 2)

    def test_command_finds_nothing_after_the_hook(self):
        self.on()
        self.fake.type(self.head, 'hook lấy trước')
        self.run_once()
        self.assertIn('hook lấy trước', self.hook())
        self.assertEqual(self.pull()[1], {'notes': 0, 'text': ''})

    def test_headless_session_does_not_take_the_note(self):
        self.on()
        self.fake.type(self.head, 'chỉ phiên chính')
        self.run_once()
        with patch.dict(os.environ, {'CLAUDE_CODE_ENTRYPOINT': 'sdk-cli'}):
            self.assertNotIn('chỉ phiên chính', self.hook())
        self.assertIn('chỉ phiên chính', self.hook())

    def test_a_key_is_neither_kept_nor_forwarded(self):
        self.on()
        for typed in ('token là xoxb-1111111111-2222222222-AbCdEfGhIjKl', 'a' * 30 + '1 đây', 'gửi về ai@example.com'):
            self.fake.type(self.head, typed)
        self.run_once()
        stored = ''.join(p.read_text(encoding='utf-8') for p in self.root.rglob('*.json') if p.name != 'active-plan.json')
        context = self.hook()
        for leak in ('xoxb-1111', 'aaaaaaaa', 'example.com'):
            self.assertNotIn(leak, stored + context)
        self.assertEqual(context.count('chữ không được lưu'), 3)
        self.assertIn('nên xóa tin đó', self.fake.answers(self.head)[0])

    def test_switching_on_again_loses_nothing(self):
        self.on()
        self.fake.type(self.head, 'gõ trước lần bật lại')
        self.on()
        self.run_once()
        self.assertIn('gõ trước lần bật lại', self.hook())

    def test_missing_scope_keeps_the_switch_off(self):
        self.fake.fail = lambda method, p: 'missing_scope' if method == 'conversations.replies' else None
        self.assertEqual(self.command('setup', '--replies', 'on'), 2)
        self.assertNotIn('replies', slack_config.load(self.root))

    def test_the_read_scope_is_tried_on_a_test_message_before_slack_is_told(self):
        self.on()
        last = self.fake.calls[-3:]
        self.assertEqual([m for m, _, _ in last], ['chat.postMessage', 'conversations.replies', 'chat.update'])
        self.assertTrue(last[0][1]['text'].startswith('Thử OneCrew'))
        self.assertTrue(self.fake.sent[last[2][1]['ts']]['text'].startswith('OneCrew đang bật đọc lời bạn gõ'))
        self.assertEqual(self.command('setup', '--replies', 'off'), 0)
        self.fake.fail = lambda method, p: 'missing_scope' if method == 'conversations.replies' else None
        self.assertEqual(self.command('setup', '--replies', 'on'), 2)
        last = self.fake.calls[-3:]
        self.assertEqual([m for m, _, _ in last], ['chat.postMessage', 'conversations.replies', 'chat.update'])
        self.assertTrue(self.fake.sent[last[2][1]['ts']]['text'].startswith('Chưa bật được đọc lời gõ'))
        self.assertNotIn('replies', slack_config.load(self.root))

    def test_a_long_batch_waits_and_a_tool_call_takes_nothing(self):
        self.on()
        for i in range(5):
            self.fake.type(self.head, 'đoạn %d ' % i + 'chữ ' * 450)
        self.run_once()
        plan = {'plan': 'A', 'anchor_task': 'A', 'state_root': str(self.root)}
        with contextlib.redirect_stdout(io.StringIO()) as out:
            hook_cli.owner_context(plan, str(self.project), {'session_id': 's1'}, 'PreToolUse')
        self.assertEqual(out.getvalue(), '')
        first, second = self.hook(), self.hook()
        self.assertLess(len(first), 9000)
        self.assertEqual([(first + second).count('đoạn %d' % i) for i in range(5)], [1] * 5)

    def test_naming_a_reply_folder_is_the_owners_own_command(self):
        from onecrew.v2 import slack_inbox
        self.on()
        with patch('onecrew.v2.ownership.owner_refused', lambda *a: True):
            self.assertEqual(self.command('setup', '--reply-folder', str(self.project)), 2)
        self.assertIsNone(slack_inbox.extra(self.root))

    def test_switch_is_kept_and_needs_threads(self):
        self.on()
        self.assertEqual(self.command('setup', '--threads', 'off'), 0)
        self.assertEqual(self.command('setup', '--threads', 'on'), 0)
        self.assertIs(slack_config.load(self.root).get('replies'), True)
        self.assertEqual(self.command('setup', '--replies', 'off'), 0)
        self.assertNotIn('replies', slack_config.load(self.root))
        self.assertEqual(self.command('setup', '--threads', 'off'), 0)
        self.assertEqual(self.command('setup', '--replies', 'on'), 2)


if __name__ == '__main__':
    unittest.main()
