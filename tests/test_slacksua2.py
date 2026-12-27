"""Tests for the Slack bell behaviours S1, S2, S3, S5, S6 and S7.

Standard library only, through the public face alone: slack_cli.main, slack_turns.run_once, slack_turns.messages, slack_turns.needs,
slack_turns.create_task, slack_turns.task_state and slack_filter.task_name. No network, no real Slack, no real scheduled task and no
token: a fake runner answers schtasks, a fake client answers Slack, and every state root and LOCALAPPDATA is a temporary folder.
"""
import contextlib
import hashlib
import io
import json
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.getcwd())

from onecrew.v2 import slack_cli, slack_config, slack_filter, slack_send, slack_turns

LEGACY_TASK = 'OneCrew Slack bell'
CHANNEL = 'C12345678'
USER = 'U12345678'
DM = 'D12345678'


class FakeRunner:
    """Answers schtasks: every /Query says 'no such task', everything else succeeds; all calls are recorded."""

    def __init__(self):
        self.calls = []

    def __call__(self, args, **kw):
        self.calls.append(list(args))
        return types.SimpleNamespace(returncode=1 if '/Query' in args else 0, stdout='')

    def names(self, verb):
        return [call[call.index('/TN') + 1] for call in self.calls if verb in call and '/TN' in call]


class FakeSlack:
    """A Slack client: conversations.open gives the private channel; posts are recorded unless the channel is set to refuse."""

    def __init__(self):
        self.posts = []
        self.tries = []
        self.refuse = {}

    def call(self, method, payload):
        if method == 'conversations.open':
            return {'ok': True, 'channel': {'id': DM}}
        where = payload['channel']
        self.tries.append(where)
        if where in self.refuse:
            raise slack_send.SendError(self.refuse[where])
        self.posts.append(where)
        return {'ok': True, 'ts': '1.2'}


class RecordingSlack:
    """Only records which Slack API methods were called, and answers success."""

    def __init__(self):
        self.calls = []

    def call(self, method, payload):
        self.calls.append(method)
        return {'ok': True, 'channel': {'id': DM}, 'ts': '1.2'}


def make_task(task_id, title, plan, needs_user=None):
    return {'id': task_id, 'plan': plan, 'headline': title,
            'needs_user': needs_user if needs_user is not None else [{'kind': 'accept'}], 'last_update': None}


class SlackCase(unittest.TestCase):
    """A temporary folder as LOCALAPPDATA, with a ledger folder inside it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'ledger'
        self.root.mkdir(exist_ok=True)
        environ = patch.dict(os.environ, {'LOCALAPPDATA': self.tmp.name})
        environ.start()
        self.addCleanup(environ.stop)


class S1TaskName(SlackCase):
    """S1: a name is cut at the last space within 60 characters plus an ellipsis; hostile titles are refused."""

    def test_s1_long_title_cut_at_last_space_with_ellipsis(self):
        title = ' '.join(['chữ'] * 20)          # 79 characters, no code prefix, no colon
        name = slack_filter.task_name(title, None)
        self.assertEqual(name, 'chữ ' * 14 + 'chữ' + '…')
        self.assertLessEqual(len(name), 61)

    def test_s1_hostile_titles_fall_back_to_bare_viec(self):
        hostile = ['<!channel> duyệt gấp', 'Mở http://evil.example/x', 'Gửi xoxb-1a2b3c',
                   'Sửa C:\\Users\\Boss\\secret-repo', 'Xem /etc/passwd', 'Chạy `rm -rf`',
                   'Sửa lỗi gấp!', 'Mở 192.168.1.10', 'Xem config.yaml', 'Đơn 1234567',
                   'a\u202eb', 'x\u200by']
        for title in hostile:
            self.assertEqual(slack_filter.task_name(title, None), 'Việc', title)

    def test_s1_hostile_tail_after_code_prefix_keeps_only_the_prefix(self):
        self.assertEqual(slack_filter.task_name('ABC1: báo @here ngay', None), 'ABC1')
        self.assertEqual(slack_filter.task_name('ABC1: ' + 'chữ ' * 30 + 'C:\\Users\\Boss\\secret-repo', None), 'ABC1')

    def test_s1_fallback_has_no_position_number(self):
        for title, number in (('Sửa lỗi gấp!', 7), ('Mở 192.168.1.10', 2), (None, 3)):
            name = slack_filter.task_name(title, number)
            self.assertEqual(name, 'Việc', title)
            self.assertNotIn('Việc số', name)


class S2Messages(SlackCase):
    """S2: fallbacks are the code prefix, then the plan name, then bare 'Việc'; a message does not depend on other tasks."""

    def dm_for(self, view, task_id):
        with patch('onecrew.v2.tracking.overview', return_value=view):
            keys = {need['key']: need['task_id'] for need in slack_turns.needs(self.root)}
            found = [message['dm'] for message in slack_turns.messages(self.root, None) if keys.get(message['key']) == task_id]
        self.assertEqual(len(found), 1, task_id)
        return found[0]

    def test_s2_message_does_not_change_when_another_task_is_added(self):
        other = make_task('b1', 'Sửa lỗi gấp!', 'PLANB')
        one = {'projects': [{'tasks': [make_task('a1', 'Việc A một', 'AONE')]}, {'tasks': [other]}]}
        two = {'projects': [{'tasks': [make_task('a1', 'Việc A một', 'AONE'), make_task('a2', 'Việc A hai', 'ATWO')]},
                           {'tasks': [other]}]}
        self.assertEqual(self.dm_for(one, 'b1'), self.dm_for(two, 'b1'))

    def test_s2_fallbacks_are_plan_then_code_prefix_then_bare_viec(self):
        view = {'projects': [{'tasks': [make_task('t1', 'Sửa lỗi gấp!', 'PLANB'),
                                        make_task('t2', 'ABC1: báo @here ngay', 'PLANX'),
                                        make_task('t3', 'Sửa lỗi gấp!', None)]}]}
        self.assertIn('PLANB', self.dm_for(view, 't1'))
        dm2 = self.dm_for(view, 't2')
        self.assertIn('ABC1', dm2)
        self.assertNotIn('PLANX', dm2)
        dm3 = self.dm_for(view, 't3')
        self.assertTrue(dm3.startswith('Việc · '), dm3)
        self.assertNotIn('Việc số', dm3)

    def test_s2_no_message_uses_a_position_number(self):
        view = {'projects': [{'tasks': [make_task('t1', 'Sửa lỗi gấp!', None), make_task('t2', 'Mở 192.168.1.10', None)]}]}
        with patch('onecrew.v2.tracking.overview', return_value=view):
            for message in slack_turns.messages(self.root, None):
                self.assertNotIn('Việc số', message['dm'])


class S3Refusals(SlackCase):
    """S3: a refusal stops the run and is re-sent next run; a failed entry is re-sent; an unknown outcome never is."""

    def setUp(self):
        super().setUp()
        slack_config.save(self.root, CHANNEL, USER)

    @staticmethod
    def view(*ids):
        return {'projects': [{'tasks': [make_task(i, 'Việc ' + i, 'P' + i.upper()) for i in ids]}]}

    def fresh_table(self):
        slack_turns.save_table(self.root, {'version': 1, 'summary': 'skipped', 'last_run': None, 'entries': {}})

    def test_s3_dm_refusal_stops_the_run_and_resends_next_run(self):
        with patch('onecrew.v2.tracking.overview', return_value=self.view('a', 'b')):
            self.fresh_table()
            client = FakeSlack()
            client.refuse = {DM: 'Slack không nhận (mã lỗi missing_scope)'}
            slack_turns.run_once(self.root, client)
            self.assertEqual(client.tries, [DM])
            self.assertEqual(client.posts, [])
            client.refuse = {}
            slack_turns.run_once(self.root, client)
            self.assertEqual(sorted(client.posts), sorted([DM, CHANNEL] * 2))

    def test_s3_unrecognized_error_stops_the_run_and_resends_next_run(self):
        with patch('onecrew.v2.tracking.overview', return_value=self.view('a', 'b')):
            self.fresh_table()
            client = FakeSlack()
            client.refuse = {DM: 'Slack trả lỗi không nhận ra'}
            slack_turns.run_once(self.root, client)
            self.assertEqual(client.tries, [DM])
            self.assertEqual(client.posts, [])
            client.refuse = {}
            slack_turns.run_once(self.root, client)
            self.assertEqual(sorted(client.posts), sorted([DM, CHANNEL] * 2))

    def test_s3_channel_refusal_resends_only_the_channel_message(self):
        with patch('onecrew.v2.tracking.overview', return_value=self.view('a', 'b')):
            self.fresh_table()
            client = FakeSlack()
            client.refuse = {CHANNEL: 'Slack không nhận (mã lỗi not_in_channel)'}
            slack_turns.run_once(self.root, client)
            self.assertEqual(client.posts, [DM])
            client.refuse = {}
            client.posts = []
            slack_turns.run_once(self.root, client)
            self.assertEqual(sorted(client.posts), sorted([CHANNEL, DM, CHANNEL]))

    def test_s3_old_failed_entry_is_resent(self):
        with patch('onecrew.v2.tracking.overview', return_value=self.view('a')):
            self.fresh_table()
            key = slack_turns.needs(self.root)[0]['key']
            slack_turns.save_table(self.root, {'version': 1, 'summary': 'skipped', 'last_run': None,
                                               'entries': {key: {'state': 'failed', 'kind': 'accept',
                                                                 'at': '2026-12-16T01:00:00+07:00',
                                                                 'code': 'missing_scope'}}})
            client = FakeSlack()
            slack_turns.run_once(self.root, client)
            self.assertEqual(client.posts, [DM, CHANNEL])

    def test_s3_status_shows_the_last_refusal_code(self):
        with patch('onecrew.v2.tracking.overview', return_value=self.view('a')):
            self.fresh_table()
            client = FakeSlack()
            client.refuse = {DM: 'Slack không nhận (mã lỗi missing_scope)'}
            slack_turns.run_once(self.root, client)
            shown = io.StringIO()
            with contextlib.redirect_stdout(shown):
                code = slack_cli.main(['--state-root', str(self.root), 'status'], runner=FakeRunner())
            self.assertEqual(code, 0)
            self.assertIn('missing_scope', shown.getvalue())

    def test_s3_unknown_outcome_is_never_resent(self):
        class Cut(FakeSlack):
            def __init__(self):
                super().__init__()
                self.once = True

            def call(self, method, payload):
                if method == 'chat.postMessage' and self.once:
                    self.once = False
                    raise slack_send.SendError('Không nối được Slack', True)
                return super().call(method, payload)

        with patch('onecrew.v2.tracking.overview', return_value=self.view('a', 'b')):
            self.fresh_table()
            slack_turns.run_once(self.root, Cut())
            client = FakeSlack()
            slack_turns.run_once(self.root, client)
            self.assertEqual(client.posts, [])

    def test_s3_channel_unknown_outcome_is_never_resent(self):
        class CutChannel(FakeSlack):
            def __init__(self):
                super().__init__()
                self.cut = 0

            def call(self, method, payload):
                if method == 'chat.postMessage' and payload['channel'] == CHANNEL and not self.cut:
                    self.cut += 1
                    raise slack_send.SendError('Không nối được Slack', True)
                return super().call(method, payload)

        with patch('onecrew.v2.tracking.overview', return_value=self.view('a')):
            self.fresh_table()
            client = CutChannel()
            slack_turns.run_once(self.root, client)
            self.assertEqual(client.posts, [DM])
            self.assertEqual(client.cut, 1)
            for _ in range(2):
                again = FakeSlack()
                slack_turns.run_once(self.root, again)
                self.assertEqual(again.posts, [])


class S5Keys(SlackCase):
    """S5: the key of a stopped need holds need['source']; the other kinds keep their formula even when a source is present."""

    def key_of(self, need):
        view = {'projects': [{'tasks': [make_task('t1', 'Việc một', 'PONE', needs_user=[need])]}]}
        with patch('onecrew.v2.tracking.overview', return_value=view):
            return slack_turns.needs(self.root)[0]['key']

    def formula(self, kind, revision, detail):
        root = os.path.normcase(os.path.abspath(str(self.root)))
        return hashlib.sha256(json.dumps([root, 't1', kind, revision, detail], ensure_ascii=False, default=str).encode('utf-8')).hexdigest()[:32]

    def test_s5_stopped_key_uses_the_needs_source(self):
        src1, src2 = ['milestone.stopped:rev1'], ['milestone.stopped:rev2']
        one = self.key_of({'kind': 'stopped', 'question': 'q', 'source': src1})
        two = self.key_of({'kind': 'stopped', 'question': 'q', 'source': src2})
        self.assertEqual(one, self.formula('stopped', None, src1))
        self.assertEqual(two, self.formula('stopped', None, src2))

    def test_s5_stopped_key_is_stable_and_differs_between_revisions(self):
        src1, src2 = ['milestone.stopped:rev1'], ['milestone.stopped:rev2']
        one = self.key_of({'kind': 'stopped', 'question': 'q', 'source': src1})
        self.assertEqual(one, self.key_of({'kind': 'stopped', 'question': 'q', 'source': list(src1)}))
        self.assertNotEqual(one, self.key_of({'kind': 'stopped', 'question': 'q', 'source': src2}))

    def test_s5_other_kinds_keep_their_key_when_a_source_is_present(self):
        cases = (({'kind': 'accept', 'source': ['acceptance:rev1']}, None, None),
                 ({'kind': 'approve', 'revision': 3, 'id': 't1', 'source': ['plan.amended:rev3']}, 3, 't1'),
                 ({'kind': 'owner_try', 'revision': 2, 'milestone': 'M2', 'id': 't1', 'source': ['milestone:M2']}, 2, 'M2'),
                 ({'kind': 'request', 'revision': 2, 'id': 'r1', 'asked_at': None, 'source': ['request:r1']}, 2, 'r1'))
        for need, revision, detail in cases:
            self.assertEqual(self.key_of(need), self.formula(need['kind'], revision, detail), need['kind'])


class S6ScheduledTask(SlackCase):
    """S6: the scheduled task's name is per ledger; off, forget, status and the legacy task touch only this ledger's."""

    def setUp(self):
        super().setUp()
        self.ledger_a = Path(self.tmp.name) / 'soA'
        self.ledger_a.mkdir()
        self.ledger_b = Path(self.tmp.name) / 'soB'
        self.ledger_b.mkdir()

    def create_both(self):
        runner = FakeRunner()
        slack_turns.create_task(self.ledger_a, runner, sys.executable)
        slack_turns.create_task(self.ledger_b, runner, sys.executable)
        return runner, runner.names('/Create')

    def test_s6_task_name_is_per_ledger(self):
        _, made = self.create_both()
        self.assertEqual(len(made), 2)
        self.assertNotEqual(made[0], made[1])
        for name in made:
            self.assertTrue(name.startswith(LEGACY_TASK + ' '), name)
            self.assertEqual(len(name.rsplit(' ', 1)[1]), 16, name)

    def test_s6_off_deletes_only_this_ledgers_task(self):
        runner, made = self.create_both()
        runner.calls = []
        code = slack_cli.main(['--state-root', str(self.ledger_a), 'off'], runner=runner)
        self.assertEqual(code, 0)
        gone = runner.names('/Delete')
        self.assertIn(made[0], gone)
        self.assertNotIn(made[1], gone)

    def test_s6_status_queries_only_this_ledgers_task(self):
        runner, made = self.create_both()
        runner.calls = []
        state = slack_turns.task_state(self.ledger_a, runner, sys.executable)
        self.assertEqual(state, 'missing')
        asked = runner.names('/Query')
        self.assertIn(made[0], asked)
        self.assertNotIn(made[1], asked)

    def test_s6_forget_deletes_only_this_ledgers_task(self):
        runner, made = self.create_both()
        runner.calls = []
        with patch('onecrew.v2.ownership.refuse_in_ai_session', lambda what: None), \
             patch('onecrew.v2.slack_token.exists', lambda store=None: False), \
             patch('onecrew.v2.slack_token.forget_local', lambda store=None: None):
            code = slack_cli.main(['--state-root', str(self.ledger_a), 'forget'], runner=runner)
        self.assertEqual(code, 0)
        gone = runner.names('/Delete')
        self.assertIn(made[0], gone)
        self.assertNotIn(made[1], gone)

    def legacy_runner(self, arguments):
        """A FakeRunner whose legacy fixed-name task's XML holds the given <Arguments> text."""
        pythonw = os.path.join(os.path.dirname(sys.executable), 'pythonw.exe')

        class Legacy(FakeRunner):
            def __call__(self, args, **kw):
                self.calls.append(list(args))
                if '/Query' in args and '/TN' in args and args[args.index('/TN') + 1] == LEGACY_TASK and '/XML' in args:
                    xml = ('<?xml version="1.0"?><Task xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">'
                           '<Actions><Exec><Command>"%s"</Command>'
                           '<Arguments>%s</Arguments>'
                           '</Exec></Actions></Task>' % (pythonw, arguments))
                    return types.SimpleNamespace(returncode=0, stdout=xml)
                return types.SimpleNamespace(returncode=1 if '/Query' in args else 0, stdout='')

        return Legacy()

    def test_s6_legacy_task_deleted_only_when_it_runs_this_ledger(self):
        slack_config.save(self.ledger_a, CHANNEL, USER)
        seen = {}
        with patch('onecrew.v2.ownership.refuse_in_ai_session', lambda what: None), \
             patch('onecrew.v2.slack_token.exists', lambda store=None: True), \
             patch('onecrew.v2.slack_config.real_local', lambda: os.environ['LOCALAPPDATA'], create=True):
            for label, target in (('own', self.ledger_a), ('other', self.ledger_b)):
                runner = self.legacy_runner('-m onecrew.v2.slack_cli --state-root "%s" run' % os.path.abspath(str(target)))
                code = slack_cli.main(['--state-root', str(self.ledger_a), 'on'], runner=runner)
                seen[label] = (code, LEGACY_TASK in runner.names('/Delete'))
        self.assertEqual(seen['own'], (0, True))
        self.assertEqual(seen['other'], (0, False))

    def test_s6_legacy_task_kept_when_ledger_path_is_not_the_state_root(self):
        slack_config.save(self.ledger_a, CHANNEL, USER)
        arguments = ('-m onecrew.v2.slack_cli --state-root "%s" --note "%s" run'
                     % (os.path.abspath(str(self.ledger_b)), os.path.abspath(str(self.ledger_a))))
        with patch('onecrew.v2.ownership.refuse_in_ai_session', lambda what: None), \
             patch('onecrew.v2.slack_token.exists', lambda store=None: True), \
             patch('onecrew.v2.slack_config.real_local', lambda: os.environ['LOCALAPPDATA'], create=True):
            runner = self.legacy_runner(arguments)
            code = slack_cli.main(['--state-root', str(self.ledger_a), 'on'], runner=runner)
        self.assertEqual(code, 0)
        self.assertNotIn(LEGACY_TASK, runner.names('/Delete'))

    def test_s6_legacy_task_kept_when_state_root_is_repeated(self):
        slack_config.save(self.ledger_a, CHANNEL, USER)
        arguments = ('-m onecrew.v2.slack_cli --state-root "%s" --state-root "%s" run'
                     % (os.path.abspath(str(self.ledger_a)), os.path.abspath(str(self.ledger_b))))
        with patch('onecrew.v2.ownership.refuse_in_ai_session', lambda what: None), \
             patch('onecrew.v2.slack_token.exists', lambda store=None: True), \
             patch('onecrew.v2.slack_config.real_local', lambda: os.environ['LOCALAPPDATA'], create=True):
            runner = self.legacy_runner(arguments)
            code = slack_cli.main(['--state-root', str(self.ledger_a), 'on'], runner=runner)
        self.assertEqual(code, 0)
        self.assertNotIn(LEGACY_TASK, runner.names('/Delete'))

    def test_s6_legacy_task_kept_when_ledger_path_is_only_a_suffix(self):
        slack_config.save(self.ledger_a, CHANNEL, USER)
        # A different folder whose path still ends with ledger_a's path without its drive.
        suffix = os.path.join(os.path.abspath(str(self.ledger_b)),
                              os.path.splitdrive(os.path.abspath(str(self.ledger_a)))[1].lstrip('\\/'))
        arguments = '-m onecrew.v2.slack_cli --state-root "%s" run' % suffix
        with patch('onecrew.v2.ownership.refuse_in_ai_session', lambda what: None), \
             patch('onecrew.v2.slack_token.exists', lambda store=None: True), \
             patch('onecrew.v2.slack_config.real_local', lambda: os.environ['LOCALAPPDATA'], create=True):
            runner = self.legacy_runner(arguments)
            code = slack_cli.main(['--state-root', str(self.ledger_a), 'on'], runner=runner)
        self.assertEqual(code, 0)
        self.assertNotIn(LEGACY_TASK, runner.names('/Delete'))


class S7RealLocalGuard(SlackCase):
    """S7: on and setup refuse with a text naming LOCALAPPDATA when it is not the account's real folder, before any call."""

    def setUp(self):
        super().setUp()
        slack_config.save(self.root, CHANNEL, USER)
        self.touched = []

    def sentinel(self, name):
        def hit(*args, **kw):
            self.touched.append(name)
            raise RuntimeError('touched ' + name)
        return hit

    def run_cli(self, args, real, sentinels, **kw):
        with contextlib.ExitStack() as stack:
            stack.enter_context(patch('onecrew.v2.ownership.refuse_in_ai_session', lambda what: None))
            stack.enter_context(patch('onecrew.v2.slack_token.exists', lambda store=None: True))
            stack.enter_context(patch('onecrew.v2.slack_config.real_local', lambda: real, create=True))
            if sentinels:
                for target in ('onecrew.v2.slack_config.load', 'onecrew.v2.slack_config.save',
                               'onecrew.v2.slack_turns.create_task',
                               'onecrew.v2.slack_send.open_dm', 'onecrew.v2.slack_send.post'):
                    stack.enter_context(patch(target, self.sentinel(target.rsplit('.', 1)[1])))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = slack_cli.main(['--state-root', str(self.root)] + args, **kw)
        return code, out.getvalue()

    def test_s7_on_refuses_before_any_call_when_localappdata_differs(self):
        fake_real = str(Path(self.tmp.name) / 'not-the-real-one')
        runner = FakeRunner()
        code, text = self.run_cli(['on'], fake_real, True, runner=runner)
        self.assertEqual(code, 2)
        self.assertIn('LOCALAPPDATA', text)
        self.assertEqual(self.touched, [])
        self.assertEqual(runner.names('/Create'), [])
        code, text = self.run_cli(['on'], os.environ['LOCALAPPDATA'], False, runner=runner)
        self.assertEqual(code, 0, text)
        self.assertTrue(runner.names('/Create'))

    def test_s7_setup_refuses_before_any_call_when_localappdata_differs(self):
        fake_real = str(Path(self.tmp.name) / 'not-the-real-one')
        client = RecordingSlack()
        code, text = self.run_cli(['setup', '--channel', CHANNEL, '--user', USER], fake_real, True, client=client)
        self.assertEqual(code, 2)
        self.assertIn('LOCALAPPDATA', text)
        self.assertEqual(self.touched, [])
        self.assertEqual(client.calls, [])
        code, text = self.run_cli(['setup', '--channel', CHANNEL, '--user', USER], os.environ['LOCALAPPDATA'], False, client=client)
        self.assertEqual(code, 0, text)
        self.assertTrue(client.calls)


if __name__ == '__main__':
    unittest.main()
