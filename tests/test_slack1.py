"""Phần 1 của chuông Slack: kiểm thử bằng máy chủ giả trên 127.0.0.1, kho giả và runner giả. Không mạng ngoài."""
import contextlib
import datetime
import hashlib
import importlib
import io
import json
import os
import socket
import sys
import tempfile
import threading
import types
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from onecrew.ledger import LedgerError
from onecrew.v2 import cli, hook_cli, ownership

FAKE = 'xoxb-' + '1' * 12 + '-' + 'a' * 12
CHANNEL_ID = 'C0123456789'
USER_ID = 'U0123456789'
DM_ID = 'D9876543210'
ASKED = '2024-05-06T08:30:00+00:00'
STOPPED_AT = '2024-05-06T09:05:00+00:00'
REPO = Path(__file__).resolve().parents[1]


def load(case, *names):
    """Nạp từng mô-đun trong onecrew.v2; thiếu thì ca đỏ bằng assertion."""
    found = []
    for name in names:
        try:
            found.append(importlib.import_module('onecrew.v2.' + name))
        except ImportError:
            case.fail('thiếu mô-đun ' + name)
    return found


def local_clock(iso_text):
    return datetime.datetime.fromisoformat(iso_text).astimezone().strftime('%H:%M')


def run(main, argv, **kwargs):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv, **kwargs)
    return code, out.getvalue(), err.getvalue()


def parse(text):
    return json.loads(text.strip().splitlines()[-1])


class FakeStore:
    def __init__(self, value=None):
        self.value = value
        self.reads = self.writes = self.deletes = 0

    def read(self):
        self.reads += 1
        return self.value

    def write(self, value):
        self.writes += 1
        self.value = value

    def delete(self):
        self.deletes += 1
        had = self.value is not None
        self.value = None
        return had


class BoomStore:
    def __init__(self):
        self.calls = 0

    def read(self):
        self.calls += 1
        raise AssertionError('kho bị đụng (đọc)')

    def write(self, value):
        self.calls += 1
        raise AssertionError('kho bị đụng (ghi)')

    def delete(self):
        self.calls += 1
        raise AssertionError('kho bị đụng (xoá)')


class FakeRunner:
    def __init__(self, returncode=0):
        self.returncode = returncode
        self.calls = []

    def __call__(self, args, **kwargs):
        self.calls.append((list(args), kwargs))
        return types.SimpleNamespace(returncode=self.returncode)


def default_script(entry):
    path = entry['path']
    if path == '/api/conversations.open': return 200, {}, {'ok': True, 'channel': {'id': DM_ID}}
    if path == '/api/chat.postMessage': return 200, {}, {'ok': True, 'ts': '1700000000.000100'}
    if path == '/api/auth.revoke': return 200, {}, {'ok': True, 'revoked': True}
    return 404, {}, {'ok': False}


class FakeSlack:
    """Máy chủ Slack giả: ghi lại mỗi yêu cầu, trả theo script(entry) -> (status, headers, thân)."""

    def __init__(self, script=None):
        self.script = script or default_script
        self.requests = []
        self.url = None
        self._server = None
        self._thread = None

    def start(self):
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                raw = self.rfile.read(int(self.headers.get('Content-Length') or 0))
                try:
                    body = json.loads(raw)
                except ValueError:
                    body = None
                entry = {'path': self.path, 'auth': self.headers.get('Authorization'), 'body': body, 'raw': raw}
                outer.requests.append(entry)
                status, headers, payload = outer.script(entry)
                if status is None:              # the script asks to drop the connection with no answer at all
                    self.close_connection = True
                    return
                if not isinstance(payload, bytes): payload = json.dumps(payload).encode('utf-8')
                self.send_response(status)
                for key, value in headers.items(): self.send_header(key, value)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(payload)))
                self.send_header('Connection', 'close')
                self.end_headers()
                self.wfile.write(payload)

            do_GET = do_POST            # a redirect followed as a GET is recorded too, so a followed redirect cannot go unseen

            def log_message(self, *args):
                pass

        self._server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.url = 'http://127.0.0.1:%d/api/' % self._server.server_address[1]
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    def stop(self):
        if self._server is None: return
        server, self._server = self._server, None
        server.shutdown()
        server.server_close()
        self._thread.join(5)

    def paths(self):
        return [r['path'] for r in self.requests]


def closed_url(case):
    """Địa chỉ của một cổng vừa đóng: không ai nghe."""
    dead = FakeSlack()
    dead.start()
    url = dead.url
    dead.stop()
    return url


def make_overview():
    secret_path = 'C:\\Users\\Boss\\secret-repo'
    return {'projects': [
        {'project': secret_path, 'goal': 'GOALTEXT', 'tasks': [
            {'id': 't1', 'headline': 'ABC1: Trang theo dõi theo mẫu E3: chi tiết dài', 'last_update': {'at': None},
             'goal': 'GOALTEXT', 'project': secret_path, 'secret': FAKE,
             'needs_user': [
                 {'kind': 'approve', 'revision': 2, 'id': 't1', 'question': 'QUESTIONTEXT', 'reason': 'REASONTEXT',
                  'owner_ask': 'OWNERASKTEXT', 'goal': 'GOALTEXT'},
                 {'kind': 'accept', 'reason': 'REASONTEXT', 'owner_ask': 'OWNERASKTEXT'}]},
            {'id': 't2', 'headline': 'Gửi báo cáo C:\\Users\\Boss\\secret-repo', 'last_update': {'at': None}, 'goal': 'GOALTEXT',
             'needs_user': [{'kind': 'request', 'id': 'r1', 'asked_at': ASKED, 'question': 'QUESTIONTEXT', 'reason': 'REASONTEXT'}]}]},
        {'project': secret_path, 'tasks': [
            {'id': 't3', 'headline': 'ABC3: Thử tính năng', 'last_update': {'at': None}, 'goal': 'GOALTEXT',
             'needs_user': [{'kind': 'owner_try', 'milestone': 'M1', 'owner_ask': 'OWNERASKTEXT'}]},
            {'id': 't4', 'headline': 'Sửa lỗi', 'last_update': {'at': STOPPED_AT}, 'secret': FAKE,
             'needs_user': [{'kind': 'stopped', 'reason': 'REASONTEXT', 'question': 'QUESTIONTEXT'}]}]}]}


DANGER = ('QUESTIONTEXT', 'REASONTEXT', 'OWNERASKTEXT', 'GOALTEXT', 'Boss', 'secret-repo', FAKE)


def expected_dms():
    return [
        'Tới lượt bạn: nghiệm thu · Trang theo dõi theo mẫu E3',
        'Tới lượt bạn: duyệt bản 2 · Trang theo dõi theo mẫu E3',
        'Tới lượt bạn: trả lời câu hỏi · Việc · chờ từ ' + local_clock(ASKED),
        'Tới lượt bạn: thử rồi ghi kết quả mốc M1 · Thử tính năng',
        'Tới lượt bạn: việc dừng cần bạn xem · Sửa lỗi · chờ từ ' + local_clock(STOPPED_AT),
    ]


class Base(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.tmp = Path(holder.name)
        self.local = self.tmp / 'local'
        self.root = self.tmp / 'ledger'
        self.proj = self.tmp / 'proj'
        self.local.mkdir()
        self.root.mkdir()
        self.proj.mkdir()
        key = hashlib.sha256(os.path.normcase(os.path.realpath(str(self.root))).encode('utf-8')).hexdigest()[:16]
        self.home = self.local / 'OneCrew' / 'slack' / key
        env = patch.dict(os.environ, {'LOCALAPPDATA': str(self.local), 'NO_PROXY': '127.0.0.1,localhost',
                                      'no_proxy': '127.0.0.1,localhost'})
        env.start()
        self.addCleanup(env.stop)
        real = patch('onecrew.v2.slack_config.real_local', lambda: str(self.local))
        real.start()
        self.addCleanup(real.stop)

    def argv(self, *words):
        return ['--project', str(self.proj), '--state-root', str(self.root), 'slack', *words]

    def server(self, script=None):
        fake = FakeSlack(script)
        fake.start()
        self.addCleanup(fake.stop)
        return fake

    def ai(self, value):
        return patch.object(ownership, 'in_ai_session', return_value=value)

    def overview(self, value):
        return patch('onecrew.v2.tracking.overview', return_value=value)


class SlackPartOneTests(Base):
    def test_slack_group_last_and_help(self):
        # the groups auto (VONG1 35c70391) and rehearsal (DIENTAPB 000662f8) were appended after slack
        self.assertEqual(cli.GROUPS[-3:], ('slack', 'auto', 'rehearsal'))
        self.assertEqual(cli.GROUPS[28], 'engine-role')
        self.assertNotIn('slack', cli.GROUPS[:29])
        lines = cli.help_lines()
        text = lines if isinstance(lines, str) else '\n'.join(lines)
        self.assertIn('slack', text)
        with self.overview({'projects': []}):
            code, out, err = run(cli.main, ['--state-root', str(self.root), 'slack', 'preview'])
        self.assertEqual(code, 0)
        self.assertEqual(parse(out), {'messages': []})

    def test_owner_verbs_refused_in_ai_session(self):
        slack_cli, slack_token = load(self, 'slack_cli', 'slack_token')
        fake = FakeStore()
        extras = {'setup': ['--channel', CHANNEL_ID, '--user', USER_ID]}
        with self.ai(True), patch.object(slack_token, 'STORE', fake):
            for v in ('token', 'setup', 'forget', 'on'):
                with self.subTest(verb=v):
                    code, out, err = run(cli.main, self.argv(v, *extras.get(v, [])))
                    self.assertEqual(code, 2)
                    self.assertIn('refused', parse(out)['error'])
        self.assertEqual((fake.reads, fake.writes, fake.deletes), (0, 0, 0))
        with self.ai(False):
            ok = FakeStore()
            code, out, err = run(slack_cli.main, self.argv('token'), getpass=lambda prompt: FAKE, store=ok)
            self.assertEqual(code, 0)
            self.assertEqual(ok.writes, 1)
            self.assertEqual(parse(out), {'saved': True})
            bad = FakeStore()
            code, out, err = run(slack_cli.main, self.argv('token'), getpass=lambda prompt: 'abc', store=bad)
            self.assertEqual(code, 2)
            self.assertEqual(bad.writes, 0)
            self.assertNotIn('abc', out + err)

    def test_owner_verbs_in_deny_rules(self):
        for v in ('token', 'setup', 'on', 'forget'):
            with self.subTest(verb=v):
                self.assertIn(('slack', v), ownership.OWNER_VERBS)
                self.assertIn('slack ' + v, hook_cli.OWNER_DENY)
        rules = hook_cli.deny_rules(str(self.tmp))
        for v in ('token', 'setup', 'on', 'forget'):
            for tool in ('Bash', 'PowerShell'):
                self.assertIn('%s(*slack %s*)' % (tool, v), rules)
        self.assertEqual([r for r in rules if 'slack' in r and ' off' in r or 'slack preview' in r], [])
        self.assertNotIn(('slack', 'off'), ownership.OWNER_VERBS)
        self.assertNotIn(('slack', 'preview'), ownership.OWNER_VERBS)

    def test_token_never_leaves_store(self):
        slack_cli, slack_send = load(self, 'slack_cli', 'slack_send')
        server = self.server()
        client = slack_send.SlackClient(FAKE, base_url=server.url)
        self.assertNotIn(FAKE, repr(client))
        fake, runner, seen = FakeStore(), FakeRunner(), []
        setup_args = self.argv('setup', '--channel', CHANNEL_ID, '--user', USER_ID)
        with self.ai(False):
            code, out, err = run(slack_cli.main, self.argv('token'), getpass=lambda prompt: FAKE, store=fake)
            self.assertEqual(code, 0)
            seen += [out, err]
            code, out, err = run(slack_cli.main, self.argv('token'), getpass=lambda prompt: 'abc', store=FakeStore())
            self.assertEqual(code, 2)
            seen += [out, err]
            code, out, err = run(slack_cli.main, setup_args, client=client, store=fake)
            self.assertEqual(code, 0)
            seen += [out, err]
            self.assertTrue(self.home.joinpath('config.json').is_file())
            self.scan_files(seen)
            server.script = lambda entry: (200, {}, {'ok': False, 'error': 'invalid_auth'})
            code, out, err = run(slack_cli.main, setup_args, client=client, store=fake)
            self.assertEqual(code, 2)
            seen += [out, err]
            with self.assertRaises(slack_send.SendError) as caught:
                slack_send.open_dm(client, USER_ID)
            seen += [str(caught.exception), repr(caught.exception)]
            self.assertEqual(str(caught.exception), 'Slack không nhận (mã lỗi invalid_auth)')
            server.script = lambda entry: (200, {}, {'ok': True, 'ts': '1', 'echo': FAKE})
            with self.assertRaises(slack_send.SendError) as echoed:
                client.call('chat.postMessage', {'channel': CHANNEL_ID, 'text': 'x'})
            self.assertEqual(str(echoed.exception), 'Slack trả lời không đọc được')
            seen += [str(echoed.exception), repr(echoed.exception)]
            server.script = default_script
            code, out, err = run(slack_cli.main, self.argv('forget'), client=client, runner=runner, store=fake)
            self.assertEqual(code, 0)
            seen += [out, err]
        self.scan_files(seen)
        self.assertNotIn(FAKE, repr(runner.calls))          # the scheduler runner got no secret in its argv or keywords
        for text in seen:
            self.assertNotIn(FAKE, text)
        for value in os.environ.values():
            self.assertNotIn(FAKE, value)
        self.assertTrue(server.requests)
        for entry in server.requests:
            self.assertEqual(entry['auth'], 'Bearer ' + FAKE)
            self.assertNotIn(FAKE, entry['raw'].decode('utf-8', 'replace'))
        self.assertIsNone(fake.value)

    def scan_files(self, seen):
        for folder, _, names in os.walk(self.tmp):
            for name in names:
                data = (Path(folder) / name).read_bytes()
                self.assertNotIn(FAKE.encode('utf-8'), data)
                seen.append(data.decode('utf-8', 'replace'))

    def test_task_name_allowlist_and_fallback(self):
        slack_filter, = load(self, 'slack_filter')
        words12 = ' '.join(['abcd'] * 12)
        table = [
            ('ABC1: Trang theo dõi theo mẫu E3: chi tiết dài', 1, 'Trang theo dõi theo mẫu E3'),
            ('ABC1: Sửa lỗi đăng nhập', 2, 'Sửa lỗi đăng nhập'),
            ('Thêm trang chủ', 3, 'Thêm trang chủ'),
            ('Đăng ký: chi tiết', 4, 'Đăng ký'),
            ('  ABC1:   Trang   chủ  ', 5, 'Trang chủ'),
            ('Cha\u0300o ba\u0323n', 6, 'Chào bạn'),
            ('Sửa lỗi (nhỏ), gấp', 7, 'Sửa lỗi (nhỏ), gấp'),
            ('Sửa lỗi gấp!', 7, 'Việc'),
            ('ABC1: Có duyệt tăng lương không?', 1, 'ABC1'),
            ('Mở 192.168.1.10', 2, 'Việc'),
            ('Mở vídụ.公司', 3, 'Việc'),
            ('Duyệt\nngay', 4, 'Duyệt ngay'),
            ('Đơn 12345', 8, 'Đơn 12345'),
            (words12 + 'x', 9, words12 + 'x'),
            (words12 + 'xy', 9, ' '.join(['abcd'] * 11) + '…'),
            ('Sửa file src/app', 1, 'Việc'),
            ('Sửa C:\\dir', 2, 'Việc'),
            ('Chạy `ls`', 3, 'Việc'),
            ('Việc A: xem /etc/passwd', 4, 'Việc'),
            ('Đơn 123456', 5, 'Việc'),
            ('Gửi xoxb-1a2', 6, 'Việc'),
            ('Mở http://evil.example/x', 7, 'Việc'),
            ('www.example', 8, 'Việc'),
            ('Mở trang.com', 9, 'Việc'),
            ('Xem x.vn', 10, 'Việc'),
            ('Update .env', 1, 'Việc'),
            ('Sửa .gitignore', 2, 'Việc'),
            ('Mở .github', 3, 'Việc'),
            ('.env', 4, 'Việc'),
            ('Sửa (.env)', 5, 'Việc'),
            ('Xem config.yaml', 6, 'Việc'),
            ('Sửa main.c', 7, 'Việc'),
            ('Xem a.7z', 8, 'Việc'),
            ('Chép ~/x', 9, 'Việc'),
            ('Chép ~x', 1, 'Việc'),
            ('Bản 2.5', 2, 'Bản 2.5'),
            ('Bản 1.2.3', 3, 'Bản 1.2.3'),
            ('Bản 2.5.', 4, 'Bản 2.5.'),                    # the dot that ends a sentence is kept out of the word: the name stays
            ('Xong...', 5, 'Xong...'),
            ('Gói (2.5), mới', 6, 'Gói (2.5), mới'),
            ('Nén report1.7z', 7, 'Việc'),
            ('Bản v2.5', 8, 'Việc'),
            ('Bản 2.5a', 9, 'Việc'),
            ('Mã a1.b2', 1, 'Việc'),
            ('Mã x.1', 2, 'Việc'),
            ('Mã 1.x', 3, 'Việc'),
            ('Xem main.c.', 4, 'Việc'),
            ('Xem 2.5.x', 5, 'Việc'),
            ('Xem 2..5', 6, 'Việc'),
            ('Xem 1.2.3.4', 7, 'Việc'),                # four numbers with dots read as an address
            ('Mã ghp_abcdef', 1, 'Việc'),
            ('Dùng sk-live', 2, 'Việc'),
            ('Mã AKIAIOSFODNN', 3, 'Việc'),
            ('Mã ' + 'Ab12' * 5, 4, 'Việc'),
            (None, 7, 'Việc'),
            ('', 8, 'Việc'),
            ('   ', 9, 'Việc'),
            (12345, 3, 'Việc'),
            (None, None, 'Việc'),
        ]
        for title, number, expected in table:
            with self.subTest(title=title, number=number):
                self.assertEqual(slack_filter.task_name(title, number), expected)

    def test_message_has_no_free_text(self):
        slack_cli, = load(self, 'slack_cli')
        with self.overview(make_overview()) as overview:
            code, out, err = run(slack_cli.main, self.argv('preview'))
        self.assertEqual(code, 0)
        self.assertEqual(overview.call_count, 1)
        self.assertIs(overview.call_args.kwargs.get('comparison'), False)     # the project tree is never hashed for a bell
        self.assertEqual(len(out.strip().splitlines()), 1)
        self.assertEqual(parse(out)['messages'], [{'dm': d, 'channel': d} for d in expected_dms()])
        for text in DANGER:
            self.assertNotIn(text, out + err)

    def test_mentions_and_specials_neutralised(self):
        slack_cli, slack_filter, slack_config = load(self, 'slack_cli', 'slack_filter', 'slack_config')
        titles = ['Báo <!channel> khẩn', '<@U9999999999> xem', 'Gọi @here', 'Gọi @everyone', 'Xem <#C0123456789>', 'Tom & Jerry',
                  'a < b', 'a > b', 'Tất cả <!channel> <@U9999999999> @here @everyone <#C0123456789> & < >']
        tasks = [{'id': 'k%d' % n, 'headline': title, 'last_update': {'at': None}, 'needs_user': [{'kind': 'accept'}]}
                 for n, title in enumerate(titles, 1)]
        for n, title in enumerate(titles, 1):
            self.assertEqual(slack_filter.task_name(title, n), 'Việc')
        expected = ['Tới lượt bạn: nghiệm thu · Việc' for n in range(1, len(titles) + 1)]
        slack_config.save(self.root, CHANNEL_ID, USER_ID)
        with self.overview({'projects': [{'tasks': tasks}]}):
            code, out, err = run(slack_cli.main, self.argv('preview'))
        self.assertEqual(code, 0)
        messages = parse(out)['messages']
        self.assertEqual([m['dm'] for m in messages], expected)
        self.assertEqual([m['channel'] for m in messages], ['<@' + USER_ID + '> ' + d for d in expected])
        for m in messages:
            for text in ('@here', '@channel', '@everyone', '<!', '<#', '&', '>'):
                self.assertNotIn(text, m['dm'])
            self.assertEqual(m['channel'].count('<@'), 1)
            self.assertTrue(m['channel'].startswith('<@' + USER_ID + '> '))
            for text in ('@here', '@channel', '@everyone', '<!', '<#', '9999999999'):
                self.assertNotIn(text, m['channel'])
        self.assertEqual(slack_filter.escape('a <@U1234567890> & @here <b>'), 'a  &amp;  &lt;b&gt;')
        self.assertEqual(slack_filter.escape('@he@herere'), '')
        self.assertEqual(slack_filter.escape('@HERE <!channel> <#C0123456789>'), '  ')
        self.assertEqual(slack_filter.escape('Tom & Jerry'), 'Tom &amp; Jerry')
        self.assertEqual(slack_filter.line('accept', 'A & B <b>'), 'Tới lượt bạn: nghiệm thu · A &amp; B &lt;b&gt;')
        self.assertEqual(slack_filter.channel_line(USER_ID, 'x'), '<@' + USER_ID + '> x')

    def test_no_redirect_and_fixed_errors(self):
        slack_send, = load(self, 'slack_send')
        self.assertEqual(slack_send.BASE_URL, 'https://slack.com/api/')
        self.assertEqual(slack_send.TIMEOUT, 15)
        server = self.server()
        client = slack_send.SlackClient(FAKE, base_url=server.url)

        def attempt(script, target=client, watch=server):
            watch.script = script
            before = len(watch.requests)
            try:
                target.call('chat.postMessage', {'channel': CHANNEL_ID, 'text': 'x'})
            except slack_send.SendError as error:
                return error, len(watch.requests) - before
            self.fail('không báo lỗi')

        error, count = attempt(lambda e: (302, {'Location': '/api/followed'}, b''))
        self.assertEqual(str(error), 'Slack chuyển hướng yêu cầu, đã từ chối')
        self.assertIn('chuyển hướng', str(error))
        self.assertFalse(error.unknown_outcome)
        self.assertEqual(count, 1)
        self.assertNotIn('/api/followed', server.paths())

        for header, wait in (('7', 7), ('99999', 3600)):
            error, count = attempt(lambda e, h=header: (429, {'Retry-After': h}, b'{}'))
            self.assertIsInstance(error, slack_send.RateLimited)
            self.assertEqual(error.retry_after, wait)
            self.assertEqual(count, 1)

        error, count = attempt(lambda e: (500, {}, b'SECRETBODY noi dung bi mat'))
        self.assertTrue(error.unknown_outcome)
        self.assertEqual(str(error), 'Slack trả lời không như mong đợi')
        self.assertNotIn('SECRETBODY', str(error) + repr(error))
        self.assertEqual(count, 1)

        error, count = attempt(lambda e: (400, {}, b'{}'))
        self.assertFalse(error.unknown_outcome)
        self.assertEqual(count, 1)

        error, count = attempt(lambda e: (200, {}, {'ok': False, 'error': 'tu_do_SECRETCODE'}))
        self.assertEqual(str(error), 'Slack trả lỗi không nhận ra')
        self.assertNotIn('SECRETCODE', str(error) + repr(error))
        self.assertEqual(count, 1)

        error, count = attempt(lambda e: (200, {}, {'ok': False, 'error': 'channel_not_found'}))
        self.assertEqual(str(error), 'Slack không nhận (mã lỗi channel_not_found)')
        self.assertFalse(error.unknown_outcome)
        self.assertEqual(count, 1)

        dead = slack_send.SlackClient(FAKE, base_url=closed_url(self))
        try:
            dead.call('chat.postMessage', {'channel': CHANNEL_ID, 'text': 'x'})
        except slack_send.SendError as refused:
            self.assertEqual(str(refused), 'Không nối được Slack')
            self.assertTrue(refused.unknown_outcome)
        else:
            self.fail('không báo lỗi')
        self.assertNotIn('/api/followed', server.paths())

    def test_preview_exact_strings_no_network(self):
        slack_token, slack_config = load(self, 'slack_token', 'slack_config')
        self.assertIn('slack', cli.GROUPS)
        boom = BoomStore()

        def preview(ai):
            with self.ai(ai), patch.object(slack_token, 'STORE', boom), self.overview(make_overview()), \
                    patch('socket.socket.connect', side_effect=AssertionError('mạng')), \
                    patch('socket.getaddrinfo', side_effect=AssertionError('mạng')):
                return run(cli.main, self.argv('preview'))

        dms = expected_dms()
        for ai in (True, False):
            code, out, err = preview(ai)
            self.assertEqual(code, 0, out)
            self.assertEqual(parse(out), {'messages': [{'dm': d, 'channel': d} for d in dms]})
        slack_config.save(self.root, CHANNEL_ID, USER_ID)
        for ai in (True, False):
            code, out, err = preview(ai)
            self.assertEqual(code, 0, out)
            self.assertEqual(parse(out), {'messages': [{'dm': d, 'channel': '<@' + USER_ID + '> ' + d} for d in dms]})
        self.assertEqual(boom.calls, 0)

    def test_off_and_forget(self):
        slack_cli, slack_send, slack_config = load(self, 'slack_cli', 'slack_send', 'slack_config')
        delete_call = ['schtasks', '/Delete', '/TN', 'OneCrew Slack bell ' + self.home.name, '/F']
        slack_config.save(self.root, CHANNEL_ID, USER_ID)
        config_file = self.home / 'config.json'
        fake, runner = FakeStore(FAKE), FakeRunner()
        with self.ai(True):
            code, out, err = run(slack_cli.main, self.argv('off'), runner=runner, store=fake)
        self.assertEqual(code, 0)
        self.assertEqual(parse(out), {'off': True, 'token_kept': True})
        self.assertEqual(runner.calls[0][0], delete_call)
        self.assertEqual(runner.calls[0][0][0], 'schtasks')
        self.assertEqual(fake.value, FAKE)
        self.assertEqual((fake.reads, fake.writes, fake.deletes), (0, 0, 0))
        self.assertTrue(config_file.is_file())

        server = self.server()
        client = slack_send.SlackClient(FAKE, base_url=server.url)
        fake, runner = FakeStore(FAKE), FakeRunner()
        with self.ai(False):
            code, out, err = run(slack_cli.main, self.argv('forget'), client=client, runner=runner, store=fake)
        self.assertEqual(code, 0)
        self.assertEqual(parse(out), {'forgotten': True, 'revoked': True})
        self.assertEqual(server.paths(), ['/api/auth.revoke'])
        self.assertEqual(server.requests[0]['auth'], 'Bearer ' + FAKE)
        self.assertEqual(fake.deletes, 1)
        self.assertIsNone(fake.value)
        self.assertEqual(runner.calls[0][0], delete_call)
        self.assertFalse(config_file.exists())

        failing = self.server(lambda entry: (200, {}, {'ok': False, 'error': 'invalid_auth'}))
        for target in (slack_send.SlackClient(FAKE, base_url=failing.url), slack_send.SlackClient(FAKE, base_url=closed_url(self))):
            slack_config.save(self.root, CHANNEL_ID, USER_ID)
            fake, runner = FakeStore(FAKE), FakeRunner()
            with self.ai(False):
                code, out, err = run(slack_cli.main, self.argv('forget'), client=target, runner=runner, store=fake)
            self.assertEqual(code, 0)
            self.assertEqual(parse(out), {'forgotten': True, 'revoked': False})
            self.assertEqual(fake.deletes, 1)
            self.assertEqual(runner.calls[0][0], delete_call)
            self.assertFalse(config_file.exists())

        slack_config.save(self.root, CHANNEL_ID, USER_ID)
        fake, runner = FakeStore(FAKE), FakeRunner()
        with self.ai(True):
            code, out, err = run(slack_cli.main, self.argv('forget'), client=client, runner=runner, store=fake)
        self.assertEqual(code, 2)
        self.assertEqual((fake.reads, fake.writes, fake.deletes), (0, 0, 0))
        self.assertEqual(runner.calls, [])
        self.assertTrue(config_file.is_file())

    def test_forget_runs_every_step_when_the_store_cannot_be_read(self):
        slack_cli, slack_send, slack_config = load(self, 'slack_cli', 'slack_send', 'slack_config')

        class Unreadable(FakeStore):
            def __init__(self, delete_fails):
                super().__init__(FAKE)
                self.delete_fails = delete_fails

            def read(self):
                self.reads += 1
                raise LedgerError('kho đọc lỗi')

            def delete(self):
                self.deletes += 1
                if self.delete_fails: raise LedgerError('kho xoá lỗi')
                return True

        server = self.server()
        client = slack_send.SlackClient(FAKE, base_url=server.url)
        delete_call = ['schtasks', '/Delete', '/TN', 'OneCrew Slack bell ' + self.home.name, '/F']
        for delete_fails in (False, True):
            slack_config.save(self.root, CHANNEL_ID, USER_ID)
            store, runner = Unreadable(delete_fails), FakeRunner()
            with self.ai(False):
                code, out, err = run(slack_cli.main, self.argv('forget'), client=client, runner=runner, store=store)
            self.assertEqual(server.requests, [])
            self.assertEqual((store.deletes, runner.calls[0][0]), (1, delete_call))
            self.assertFalse((self.home / 'config.json').exists())
            if delete_fails:
                self.assertEqual(code, 2)
                self.assertEqual(parse(out)['error'], 'kho xoá lỗi')
            else:
                self.assertEqual(code, 0, out)
                self.assertEqual(parse(out), {'forgotten': True, 'revoked': False})

    def test_state_folder_cannot_be_moved_by_a_variable(self):
        slack_config, = load(self, 'slack_config')
        elsewhere = self.tmp / 'elsewhere'
        with patch.dict(os.environ, {'ONECREW_SLACK_HOME': str(elsewhere), 'ONECREW_SLACK_DIR': str(elsewhere)}):
            self.assertEqual(slack_config.base_dir(self.root), self.home)
            slack_config.save(self.root, CHANNEL_ID, USER_ID)
        self.assertFalse(elsewhere.exists())
        self.assertTrue((self.home / 'config.json').is_file())

    def test_ledger_never_written(self):
        slack_cli, slack_send = load(self, 'slack_cli', 'slack_send')
        server = self.server()
        client = slack_send.SlackClient(FAKE, base_url=server.url)

        def listing():
            found = []
            for folder, dirs, names in os.walk(self.root):
                found += [str(Path(folder, name)) for name in dirs + names]
            return sorted(found)

        self.assertEqual(listing(), [])
        fake, runner = FakeStore(FAKE), FakeRunner()
        with self.ai(False), self.overview(make_overview()), \
                patch('onecrew.v2.plan.emit', side_effect=AssertionError('sổ bị ghi')) as emit, \
                patch('onecrew.ledger.Ledger.__init__', side_effect=AssertionError('sổ bị mở')) as opened:
            steps = [(self.argv('preview'), {}),
                     (self.argv('off'), {'runner': runner}),
                     (self.argv('setup', '--channel', CHANNEL_ID, '--user', USER_ID), {'client': client, 'store': fake}),
                     (self.argv('forget'), {'client': client, 'runner': runner, 'store': fake}),
                     (self.argv('token'), {'getpass': lambda prompt: FAKE, 'store': fake})]
            for argv, kwargs in steps:
                code, out, err = run(slack_cli.main, argv, **kwargs)
                self.assertEqual(code, 0, out)
        self.assertEqual(emit.call_count, 0)
        self.assertEqual(opened.call_count, 0)
        self.assertEqual(listing(), [])

    def test_send_refused_in_ai_session_before_store_read(self):
        slack_cli, slack_send, slack_token = load(self, 'slack_cli', 'slack_send', 'slack_token')
        server = self.server()
        client = slack_send.SlackClient(FAKE, base_url=server.url)
        setup_args = self.argv('setup', '--channel', CHANNEL_ID, '--user', USER_ID)
        fake = FakeStore(FAKE)
        with self.ai(True):
            with self.assertRaises(LedgerError):
                slack_token.read(store=fake)
            with self.assertRaises(LedgerError):
                slack_token.exists(store=fake)
            self.assertEqual(fake.reads, 0)
            code, out, err = run(slack_cli.main, setup_args, client=client, store=fake)
            self.assertEqual(code, 2)
            self.assertEqual(fake.reads, 0)
            self.assertEqual(server.requests, [])
        fake = FakeStore(FAKE)
        with self.ai(False):
            self.assertEqual(slack_token.read(store=fake), FAKE)
            self.assertEqual(fake.reads, 1)
            code, out, err = run(slack_cli.main, setup_args, client=client, store=fake)
        self.assertEqual(code, 0)
        self.assertEqual(parse(out), {'saved': True, 'dm': True, 'channel': True})
        self.assertEqual(server.paths(), ['/api/conversations.open', '/api/chat.postMessage', '/api/chat.postMessage'])
        opened, to_dm, to_channel = (r['body'] for r in server.requests)
        self.assertEqual(opened['users'], USER_ID)
        self.assertEqual(to_dm['channel'], DM_ID)
        self.assertEqual(to_dm['text'], 'Thử OneCrew: tin riêng nhận được.')
        self.assertEqual(to_channel['channel'], CHANNEL_ID)
        self.assertEqual(to_channel['text'], '<@' + USER_ID + '> Thử OneCrew: tin kênh có gắn tên bạn.')
        self.assertTrue(to_channel['text'].startswith('<@' + USER_ID + '> '))
        saved = json.loads((self.home / 'config.json').read_text(encoding='utf-8'))
        self.assertEqual(saved, {'channel': CHANNEL_ID, 'user': USER_ID})


PINNED = {
    'onecrew/v2/exceptions.py': '3a6b026bca82a26d5357a3f80c8081abbc4cbcb8cefb03157f50506619f54a99',
    'onecrew/v2/notification_cli.py': 'e749898afc61ce964ca0b9ab094ee734552246ad3d8d03f01350f67e629453d7',
    'onecrew/v2/notification_window.py': '135f5938a65a1dd299e3ee3dcacae2bb171381b01082132d4d7822830715e105',
    'onecrew/desktop_notifications.py': 'e3c2f8eaed6a6113ae2e927ba404999679858ed156a9b5a17e47c843cf526b4e',
    'onecrew/desktop_core.py': 'fa151e3198184e208cf869aaeb04bd6ac3d35a0c998fee330f7019b39a44ebdb',
    'onecrew/desktop_window.py': '3b8c72322719ab1ff5578777e5f0632a8bd1718e8274109981682b11f2ac3877',
    'onecrew/notifications.py': '25c7a99a7475e1ac40d71ebfb97b81b37b367741efe8e4ee76b061c80e776279',
}


class NotificationFilesTests(unittest.TestCase):
    def test_notification_files_untouched(self):
        for name, digest in PINNED.items():
            with self.subTest(file=name):
                data = (REPO / name).read_bytes().replace(b'\r\n', b'\n')
                self.assertEqual(hashlib.sha256(data).hexdigest(), digest)
                self.assertNotIn('slack', data.decode('utf-8', 'replace').lower())


SKIPPED = 'ski' + 'pped'
NS = 'http://schemas.microsoft.com/windows/2004/02/mit/task'
EMPTY = {'projects': []}
COUNTS = {'sent': 0, 'summary': False, 'dropped': 0, 'unknown': 0, 'failed': 0, 'rate_limited': False}


def bell_task(tid, name, *needs):
    return {'id': tid, 'headline': 'ABC1: %s: chi tiết' % name, 'last_update': {'at': None}, 'needs_user': list(needs)}


def bell_overview(*tasks):
    return {'projects': [{'tasks': list(tasks)}]}


class TaskRunner:
    def __init__(self, returncode=0, stdout=''):
        self.returncode, self.stdout, self.calls = returncode, stdout, []

    def __call__(self, args, **kwargs):
        self.calls.append((list(args), kwargs))
        return types.SimpleNamespace(returncode=self.returncode, stdout=self.stdout)


class SlackPartTwoTests(Base):
    def bell(self, slack_cli, client, value):
        with self.ai(False), self.overview(value):
            code, out, err = run(slack_cli.main, self.argv('run'), client=client)
        self.assertEqual(code, 0, out + err)
        return parse(out)

    def sent_table(self):
        return json.loads((self.home / 'sent.json').read_text(encoding='utf-8'))

    def texts(self, server, start=0):
        return [(r['body']['channel'], r['body']['text']) for r in server.requests[start:] if r['path'] == '/api/chat.postMessage']

    def pairs(self, *dms):
        return [pair for dm in dms for pair in ((DM_ID, dm), (CHANNEL_ID, '<@' + USER_ID + '> ' + dm))]

    def ledger_listing(self):
        found = []
        for folder, dirs, names in os.walk(self.root):
            found += [str(Path(folder, name)) for name in dirs + names]
        return sorted(found)

    def test_bell_for_each_need_kind(self):
        slack_cli, slack_send, slack_config = load(self, 'slack_cli', 'slack_send', 'slack_config')
        slack_config.save(self.root, CHANNEL_ID, USER_ID)
        server = self.server()
        client = slack_send.SlackClient(FAKE, base_url=server.url)
        self.assertEqual(self.bell(slack_cli, client, EMPTY), COUNTS)
        self.assertEqual(server.requests, [])
        self.assertEqual(self.sent_table()['summary'], SKIPPED)
        tasks = [bell_task('t1', 'Việc một', {'kind': 'approve', 'revision': 2}),
                 bell_task('t2', 'Việc hai', {'kind': 'request', 'id': 'r1'}),
                 bell_task('t3', 'Việc ba', {'kind': 'owner_try', 'milestone': 'M1'}),
                 bell_task('t4', 'Việc bốn', {'kind': 'accept'}),
                 bell_task('t5', 'Việc năm', {'kind': 'stopped'})]
        result = self.bell(slack_cli, client, bell_overview(*tasks))
        self.assertEqual(result, dict(COUNTS, sent=5))
        self.assertEqual(server.paths(), ['/api/conversations.open'] + ['/api/chat.postMessage'] * 10)
        self.assertEqual(server.requests[0]['body']['users'], USER_ID)
        self.assertEqual(self.texts(server), self.pairs(
            'Tới lượt bạn: duyệt bản 2 · Việc một',
            'Tới lượt bạn: trả lời câu hỏi · Việc hai',
            'Tới lượt bạn: thử rồi ghi kết quả mốc M1 · Việc ba',
            'Tới lượt bạn: nghiệm thu · Việc bốn',
            'Tới lượt bạn: việc dừng cần bạn xem · Việc năm'))
        self.assertEqual([e['state'] for e in self.sent_table()['entries'].values()], ['sent'] * 5)

    def test_bell_once_per_need(self):
        slack_cli, slack_send, slack_config = load(self, 'slack_cli', 'slack_send', 'slack_config')
        slack_config.save(self.root, CHANNEL_ID, USER_ID)
        server = self.server()
        client = slack_send.SlackClient(FAKE, base_url=server.url)
        self.bell(slack_cli, client, EMPTY)

        def step(*tasks):
            start = len(server.requests)
            result = self.bell(slack_cli, client, bell_overview(*tasks))
            return result['sent'], len(server.requests) - start, self.texts(server, start)
        approve = {'kind': 'approve', 'revision': 2}
        one, two = bell_task('t1', 'Việc một', approve), bell_task('t2', 'Việc hai', {'kind': 'accept'})
        self.assertEqual(step(one)[0], 1)
        self.assertEqual(step(one), (0, 0, []))
        sent, _, texts = step(one, two)
        self.assertEqual((sent, texts), (1, self.pairs('Tới lượt bạn: nghiệm thu · Việc hai')))
        one = bell_task('t1', 'Việc một', approve, {'kind': 'accept'})
        sent, _, texts = step(one, two)
        self.assertEqual((sent, texts), (1, self.pairs('Tới lượt bạn: nghiệm thu · Việc một')))
        one = bell_task('t1', 'Việc một', {'kind': 'approve', 'revision': 3}, {'kind': 'accept'})
        sent, _, texts = step(one, two)
        self.assertEqual((sent, texts), (1, self.pairs('Tới lượt bạn: duyệt bản 3 · Việc một')))
        entries = self.sent_table()['entries']
        self.assertEqual(len(entries), 4)
        self.assertEqual({e['state'] for e in entries.values()}, {'sent'})

    def test_need_gone_before_send_dropped(self):
        slack_cli, slack_send, slack_config = load(self, 'slack_cli', 'slack_send', 'slack_config')
        slack_config.save(self.root, CHANNEL_ID, USER_ID)
        server = self.server()
        client = slack_send.SlackClient(FAKE, base_url=server.url)
        self.bell(slack_cli, client, EMPTY)
        need = bell_overview(bell_task('t1', 'Việc một', {'kind': 'accept'}))
        with self.ai(False), patch('onecrew.v2.tracking.overview', side_effect=[need, EMPTY]):
            code, out, err = run(slack_cli.main, self.argv('run'), client=client)
        self.assertEqual(code, 0, out)
        self.assertEqual(server.requests, [])
        self.assertEqual(parse(out), dict(COUNTS, dropped=1))
        self.assertEqual([e['state'] for e in self.sent_table()['entries'].values()], ['dropped'])

    def test_unknown_outcome_never_resent(self):
        slack_cli, slack_send, slack_config, slack_turns = load(self, 'slack_cli', 'slack_send', 'slack_config', 'slack_turns')
        slack_config.save(self.root, CHANNEL_ID, USER_ID)
        def silent(entry):
            if entry['path'] == '/api/chat.postMessage': return None, {}, {}
            return default_script(entry)
        server = self.server(silent)
        client = slack_send.SlackClient(FAKE, base_url=server.url)
        self.bell(slack_cli, client, EMPTY)
        need = bell_overview(bell_task('t1', 'Việc một', {'kind': 'accept'}))
        result = self.bell(slack_cli, client, need)
        self.assertEqual(result, dict(COUNTS, unknown=1))
        self.assertEqual(server.paths(), ['/api/conversations.open', '/api/chat.postMessage'])
        self.assertEqual([e['state'] for e in self.sent_table()['entries'].values()], ['unknown'])
        server.script = default_script
        seen = len(server.requests)
        self.assertEqual(self.bell(slack_cli, client, need), COUNTS)
        self.assertEqual(len(server.requests), seen)
        with self.ai(True), self.overview(need):
            code, out, err = run(slack_cli.main, self.argv('status'), runner=TaskRunner(1))
        self.assertEqual(code, 0, out)
        self.assertEqual((parse(out)['unknown'], parse(out)['sent'], parse(out)['waiting']), (1, 0, 0))
        with self.overview(need):
            found = slack_turns.needs(self.root)
        self.assertEqual(len(found), 1)
        table = {'version': 1, 'summary': SKIPPED, 'last_run': None, 'entries': {found[0]['key']: {'state': 'sending', 'kind': 'accept', 'at': ASKED}}}
        (self.home / 'sent.json').write_text(json.dumps(table), encoding='utf-8')
        self.assertEqual(self.bell(slack_cli, client, need), COUNTS)
        self.assertEqual(len(server.requests), seen)
        with self.ai(True), self.overview(need):
            code, out, err = run(slack_cli.main, self.argv('status'), runner=TaskRunner(1))
        self.assertEqual(parse(out)['unknown'], 1)

    def test_rate_limit_stops_run_keeps_pending(self):
        slack_cli, slack_send, slack_config = load(self, 'slack_cli', 'slack_send', 'slack_config')
        slack_config.save(self.root, CHANNEL_ID, USER_ID)
        hit = []

        def limited(entry):
            if entry['path'] == '/api/chat.postMessage' and not hit:
                hit.append(1)
                return 429, {'Retry-After': '5'}, b'{}'
            return default_script(entry)

        server = self.server(limited)
        client = slack_send.SlackClient(FAKE, base_url=server.url)
        self.bell(slack_cli, client, EMPTY)
        both = bell_overview(bell_task('t1', 'Việc một', {'kind': 'accept'}), bell_task('t2', 'Việc hai', {'kind': 'accept'}))
        self.assertEqual(self.bell(slack_cli, client, both), {'rate_limited': True, 'retry_after': 5})
        self.assertEqual(server.paths(), ['/api/conversations.open', '/api/chat.postMessage'])
        self.assertEqual(self.sent_table()['entries'], {})
        seen = len(server.requests)
        self.assertEqual(self.bell(slack_cli, client, both), dict(COUNTS, sent=2))
        self.assertEqual(len(self.texts(server, seen)), 4)
        self.assertEqual([e['state'] for e in self.sent_table()['entries'].values()], ['sent', 'sent'])

    def test_need_gone_while_sending_is_checked_before_each_message(self):
        slack_cli, slack_send, slack_config = load(self, 'slack_cli', 'slack_send', 'slack_config')
        slack_config.save(self.root, CHANNEL_ID, USER_ID)
        holder = {'value': EMPTY}

        def live(*args, **kwargs):
            return holder['value']

        def go(client):
            with self.ai(False), patch('onecrew.v2.tracking.overview', side_effect=live):
                code, out, err = run(slack_cli.main, self.argv('run'), client=client)
            self.assertEqual(code, 0, out + err)
            return parse(out)

        def vanish_on(path):
            def script(entry):
                if entry['path'] == path: holder['value'] = EMPTY
                return default_script(entry)
            return script

        quiet = self.server()
        go(slack_send.SlackClient(FAKE, base_url=quiet.url))                      # the first run: nothing waits, so later needs are new ones
        # 1) the need goes away while the private channel is being opened: nothing is sent
        opening = self.server(vanish_on('/api/conversations.open'))
        holder['value'] = bell_overview(bell_task('t1', 'Việc một', {'kind': 'accept'}))
        self.assertEqual(go(slack_send.SlackClient(FAKE, base_url=opening.url)), dict(COUNTS, dropped=1))
        self.assertEqual(opening.paths(), ['/api/conversations.open'])
        self.assertEqual([e['state'] for e in self.sent_table()['entries'].values()], ['dropped'])
        # 2) it goes away after the private message: the channel message is not sent, the private one counts as sent
        posting = self.server(vanish_on('/api/chat.postMessage'))
        holder['value'] = bell_overview(bell_task('t2', 'Việc hai', {'kind': 'accept'}))
        self.assertEqual(go(slack_send.SlackClient(FAKE, base_url=posting.url)), dict(COUNTS, sent=1, channel_dropped=1))
        self.assertEqual(posting.paths(), ['/api/conversations.open', '/api/chat.postMessage'])
        self.assertEqual(self.texts(posting), [(DM_ID, 'Tới lượt bạn: nghiệm thu · Việc hai')])
        self.assertEqual(sorted(e['state'] for e in self.sent_table()['entries'].values()), ['dropped', 'sent'])
        # 3) it stays: both messages go out and no channel_dropped shows up
        steady = self.server()
        holder['value'] = bell_overview(bell_task('t3', 'Việc ba', {'kind': 'accept'}))
        self.assertEqual(go(slack_send.SlackClient(FAKE, base_url=steady.url)), dict(COUNTS, sent=1))
        self.assertEqual(self.texts(steady), self.pairs('Tới lượt bạn: nghiệm thu · Việc ba'))

    def test_first_summary_is_counted_again_right_before_it_goes_out(self):
        slack_cli, slack_send, slack_config = load(self, 'slack_cli', 'slack_send', 'slack_config')
        slack_config.save(self.root, CHANNEL_ID, USER_ID)
        three = bell_overview(*[bell_task('t%d' % n, 'Việc %d' % n, {'kind': 'accept'}) for n in (1, 2, 3)])
        one = bell_overview(bell_task('t1', 'Việc 1', {'kind': 'accept'}))
        holder = {'value': three}

        def live(*args, **kwargs):
            return holder['value']

        def go(change):
            def script(entry):
                if entry['path'] == '/api/conversations.open': holder['value'] = change
                return default_script(entry)
            server = self.server(script)
            holder['value'] = three
            client = slack_send.SlackClient(FAKE, base_url=server.url)
            with self.ai(False), patch('onecrew.v2.tracking.overview', side_effect=live):
                code, out, err = run(slack_cli.main, self.argv('run'), client=client)
            self.assertEqual(code, 0, out + err)
            return server, parse(out)

        server, result = go(EMPTY)                      # everything went away while the private channel was opening: nothing is sent
        self.assertEqual(result, COUNTS)
        self.assertEqual(server.paths(), ['/api/conversations.open'])
        table = self.sent_table()
        self.assertEqual((table['summary'], [e['state'] for e in table['entries'].values()]), ('dropped', ['seeded'] * 3))
        seen = len(server.requests)
        holder['value'] = three                         # a dropped summary is final: the old needs are not announced one by one later
        with self.ai(False), patch('onecrew.v2.tracking.overview', side_effect=live):
            code, out, err = run(slack_cli.main, self.argv('run'), client=slack_send.SlackClient(FAKE, base_url=server.url))
        self.assertEqual(parse(out), COUNTS)
        self.assertEqual(len(server.requests), seen)
        (self.home / 'sent.json').unlink()
        server, result = go(one)                        # three became one: the text says 1
        self.assertEqual(result, dict(COUNTS, summary=True))
        self.assertEqual(self.texts(server), [(DM_ID, 'Đang có 1 việc cần bạn')])

    def test_delete_task_is_gone_only_when_the_list_proves_it(self):
        slack_turns, slack_cli = load(self, 'slack_turns', 'slack_cli')

        class Scripted:
            def __init__(self, *answers):
                self.answers, self.calls = list(answers), []

            def __call__(self, args, **kwargs):
                self.calls.append((list(args), kwargs))
                code, text = self.answers.pop(0)
                return types.SimpleNamespace(returncode=code, stdout=text)

        shown = '"\\OneCrew Slack bell ' + self.home.name + '","N/A","Ready"\n"\\Other task","N/A","Ready"\n'
        others = '"\\Other task","N/A","Ready"\n'
        for answers, expected, calls in (((0, ''),), True, 1), (((1, ''), (0, others)), True, 2), (((1, ''), (0, shown)), False, 2), \
                                          (((1, ''), (1, '')), False, 2), (((1, ''), (0, '')), True, 2):
            runner = Scripted(*answers)
            self.assertIs(slack_turns.delete_task(self.root, runner), expected, answers)
            self.assertEqual(len(runner.calls), calls)
            self.assertEqual(runner.calls[0][0], ['schtasks', '/Delete', '/TN', 'OneCrew Slack bell ' + self.home.name, '/F'])
            for args, kwargs in runner.calls:
                self.assertEqual(kwargs.get('creationflags'), 0x08000000)
        with self.ai(False):
            code, out, err = run(slack_cli.main, self.argv('off'), runner=Scripted((1, ''), (1, '')))
        self.assertEqual(code, 2)
        self.assertEqual(parse(out)['error'], 'Không xoá được tác vụ hẹn giờ Slack')

    def test_channel_refused_after_private_sent_is_retried_alone(self):
        slack_cli, slack_send, slack_config = load(self, 'slack_cli', 'slack_send', 'slack_config')
        slack_config.save(self.root, CHANNEL_ID, USER_ID)
        posts = []

        def script(entry):
            if entry['path'] == '/api/chat.postMessage':
                posts.append(1)
                if len(posts) == 2: return 429, {'Retry-After': '7'}, b'{}'
            return default_script(entry)

        server = self.server(script)
        client = slack_send.SlackClient(FAKE, base_url=server.url)
        self.bell(slack_cli, client, EMPTY)
        one = bell_overview(bell_task('t1', 'Việc một', {'kind': 'accept'}))
        self.assertEqual(self.bell(slack_cli, client, one), {'rate_limited': True, 'retry_after': 7})
        self.assertEqual([e['state'] for e in self.sent_table()['entries'].values()], ['partial'])
        seen = len(server.requests)
        self.assertEqual(self.bell(slack_cli, client, one), dict(COUNTS, sent=1))
        self.assertEqual(self.texts(server, seen), [(CHANNEL_ID, '<@' + USER_ID + '> Tới lượt bạn: nghiệm thu · Việc một')])
        self.assertEqual([e['state'] for e in self.sent_table()['entries'].values()], ['sent'])
        seen = len(server.requests)
        self.assertEqual(self.bell(slack_cli, client, one), COUNTS)
        self.assertEqual(len(server.requests), seen)

    def test_need_gone_between_claim_and_channel_retry_sends_nothing(self):
        slack_cli, slack_send, slack_config = load(self, 'slack_cli', 'slack_send', 'slack_config')
        slack_config.save(self.root, CHANNEL_ID, USER_ID)
        posts = []

        def script(entry):
            if entry['path'] == '/api/chat.postMessage':
                posts.append(1)
                if len(posts) == 2: return 429, {'Retry-After': '7'}, b'{}'
            return default_script(entry)

        server = self.server(script)
        client = slack_send.SlackClient(FAKE, base_url=server.url)
        self.bell(slack_cli, client, EMPTY)
        one = bell_overview(bell_task('t1', 'Việc một', {'kind': 'accept'}))
        self.assertEqual(self.bell(slack_cli, client, one), {'rate_limited': True, 'retry_after': 7})
        self.assertEqual([e['state'] for e in self.sent_table()['entries'].values()], ['partial'])
        seen, asked = len(server.requests), []

        def vanishing(*args, **kwargs):
            asked.append(1)
            return one if len(asked) == 1 else EMPTY            # the first look finds the need, the look after the claim does not

        with self.ai(False), patch('onecrew.v2.tracking.overview', side_effect=vanishing):
            code, out, err = run(slack_cli.main, self.argv('run'), client=client)
        self.assertEqual(code, 0, out + err)
        self.assertEqual(parse(out), dict(COUNTS, channel_dropped=1))
        self.assertEqual(len(server.requests), seen)
        self.assertEqual([e['state'] for e in self.sent_table()['entries'].values()], ['sent'])

    def test_claim_is_saved_before_the_message_goes_out(self):
        slack_cli, slack_send, slack_config = load(self, 'slack_cli', 'slack_send', 'slack_config')
        slack_config.save(self.root, CHANNEL_ID, USER_ID)
        seen_states = []

        def script(entry):
            if entry['path'] == '/api/chat.postMessage':
                seen_states.append([e['state'] for e in self.sent_table()['entries'].values()])
            return default_script(entry)

        server = self.server(script)
        client = slack_send.SlackClient(FAKE, base_url=server.url)
        self.bell(slack_cli, client, EMPTY)
        self.bell(slack_cli, client, bell_overview(bell_task('t1', 'Việc một', {'kind': 'accept'})))
        self.assertEqual(seen_states, [['sending'], ['sending']])

    def test_run_skipped_while_another_run_holds_the_lock(self):
        slack_turns, slack_send, slack_config = load(self, 'slack_turns', 'slack_send', 'slack_config')
        slack_config.save(self.root, CHANNEL_ID, USER_ID)
        server = self.server()
        client = slack_send.SlackClient(FAKE, base_url=server.url)
        holder = slack_turns._RunLock(slack_config.sent_path(self.root).with_name(slack_turns.LOCK))
        self.assertTrue(holder.take())
        try:
            with self.overview(bell_overview(bell_task('t1', 'Việc một', {'kind': 'accept'}))):
                self.assertEqual(slack_turns.run_once(self.root, client), {'skipped': 'busy'})
        finally:
            holder.release()
        self.assertEqual(server.requests, [])
        self.assertFalse((self.home / 'sent.json').exists())

    def test_table_that_is_not_ours_is_refused_and_kept(self):
        slack_turns, slack_config = load(self, 'slack_turns', 'slack_config')
        self.home.mkdir(parents=True, exist_ok=True)
        table = self.home / 'sent.json'
        good = {'version': 1, 'summary': 'sent', 'last_run': None, 'entries': {}}
        for bad in (dict(good, summary='none', entries={'k': {'state': 'sent', 'kind': 'accept', 'at': ASKED}}),
                    dict(good, last_run='C:\\secret'), dict(good, summary='weird'), dict(good, version=9),
                    dict(good, entries={'k': {'state': 'weird'}}), dict(good, entries=[])):
            table.write_text(json.dumps(bad), encoding='utf-8')
            before = table.read_bytes()
            with self.assertRaises(slack_turns.LedgerError):
                slack_turns.load_table(self.root)
            self.assertEqual(table.read_bytes(), before)
        table.write_text(json.dumps(good), encoding='utf-8')
        self.assertEqual(slack_turns.load_table(self.root), good)

    def test_at_most_ten_new_needs_per_run(self):
        slack_cli, slack_send, slack_config = load(self, 'slack_cli', 'slack_send', 'slack_config')
        slack_config.save(self.root, CHANNEL_ID, USER_ID)
        server = self.server()
        client = slack_send.SlackClient(FAKE, base_url=server.url)
        self.bell(slack_cli, client, EMPTY)
        twelve = bell_overview(*[bell_task('t%d' % n, 'Việc %d' % n, {'kind': 'accept'}) for n in range(12)])
        self.assertEqual(self.bell(slack_cli, client, twelve), dict(COUNTS, sent=10))
        self.assertEqual(self.bell(slack_cli, client, twelve), dict(COUNTS, sent=2))
        self.assertEqual(self.bell(slack_cli, client, twelve), COUNTS)

    def test_status_counts_a_failed_summary_and_waiting_channel_message(self):
        slack_turns, = load(self, 'slack_turns')
        self.home.mkdir(parents=True, exist_ok=True)
        entry = {'state': 'partial', 'kind': 'accept', 'at': ASKED}
        (self.home / 'sent.json').write_text(json.dumps({'version': 1, 'summary': 'failed', 'last_run': ASKED, 'entries': {'k': entry}}), encoding='utf-8')
        with self.overview(EMPTY):
            report = slack_turns.status(self.root, TaskRunner(1))
        self.assertEqual((report['failed'], report['waiting'], report['sent']), (1, 1, 0))

    def test_first_on_sends_one_summary(self):
        slack_cli, slack_send, slack_config = load(self, 'slack_cli', 'slack_send', 'slack_config')
        slack_config.save(self.root, CHANNEL_ID, USER_ID)
        server = self.server()
        client = slack_send.SlackClient(FAKE, base_url=server.url)
        three = [bell_task('t%d' % n, name, {'kind': 'accept'}) for n, name in ((1, 'Việc một'), (2, 'Việc hai'), (3, 'Việc ba'))]
        folder = self.tmp / 'py'
        folder.mkdir()
        for name in ('python.exe', 'pythonw.exe'):
            (folder / name).write_bytes(b'')
        runner = TaskRunner()
        with self.ai(False), patch.object(sys, 'executable', str(folder / 'python.exe')):      # the user's way in: the on command, with a stand-in for schtasks
            code, out, err = run(slack_cli.main, self.argv('on'), runner=runner, store=FakeStore(FAKE))
        self.assertEqual(code, 0, out + err)
        self.assertEqual(parse(out), {'on': True, 'every_minutes': 1})
        self.assertEqual([call[0][:3] for call in runner.calls], [['schtasks', '/Create', '/TN'], ['schtasks', '/Query', '/TN']])      # the create, then the look at the old fixed-name task
        self.assertEqual(server.requests, [])                  # on itself sends nothing: the first run of the task does
        result = self.bell(slack_cli, client, bell_overview(*three))
        self.assertEqual(result, dict(COUNTS, summary=True))
        self.assertEqual(server.paths(), ['/api/conversations.open', '/api/chat.postMessage'])
        self.assertEqual(self.texts(server), [(DM_ID, 'Đang có 3 việc cần bạn')])
        table = self.sent_table()
        self.assertEqual((table['summary'], [e['state'] for e in table['entries'].values()]), ('sent', ['seeded'] * 3))
        seen = len(server.requests)
        self.assertEqual(self.bell(slack_cli, client, bell_overview(*three)), COUNTS)
        self.assertEqual(len(server.requests), seen)
        four = bell_task('t4', 'Việc bốn', {'kind': 'accept'})
        self.assertEqual(self.bell(slack_cli, client, bell_overview(*three, four)), dict(COUNTS, sent=1))
        self.assertEqual(self.texts(server, seen), self.pairs('Tới lượt bạn: nghiệm thu · Việc bốn'))
        self.assertEqual(self.sent_table()['summary'], 'sent')
        (self.home / 'sent.json').unlink()
        seen = len(server.requests)
        self.assertEqual(self.bell(slack_cli, client, EMPTY), COUNTS)
        self.assertEqual(len(server.requests), seen)
        self.assertEqual(self.sent_table()['summary'], SKIPPED)

    def test_scheduled_task_hidden_and_no_secret_in_command(self):
        slack_cli, slack_config, slack_turns, slack_token = load(self, 'slack_cli', 'slack_config', 'slack_turns', 'slack_token')
        runner, store = TaskRunner(), FakeStore(FAKE)
        with self.ai(True):
            code, out, err = run(slack_cli.main, self.argv('on'), runner=runner, store=store)
        self.assertEqual(code, 2)
        with self.ai(False):
            code, out, err = run(slack_cli.main, self.argv('on'), runner=runner, store=FakeStore(FAKE))
        self.assertEqual(code, 2)
        slack_config.save(self.root, CHANNEL_ID, USER_ID)
        with self.ai(True):
            code, out, err = run(slack_cli.main, self.argv('on'), runner=runner, store=store)
        self.assertEqual(code, 2)
        self.assertEqual((runner.calls, store.reads, store.writes, store.deletes), ([], 0, 0, 0))
        folder, bare = self.tmp / 'py', self.tmp / 'bare'
        folder.mkdir()
        bare.mkdir()
        for path in (folder / 'python.exe', folder / 'pythonw.exe', bare / 'python.exe'):
            path.write_bytes(b'')
        with self.ai(False), patch.object(slack_turns.sys, 'executable', str(folder / 'python.exe')):
            code, out, err = run(slack_cli.main, self.argv('on'), runner=runner, store=FakeStore(FAKE))
        self.assertEqual(code, 0, out)
        self.assertEqual(parse(out), {'on': True, 'every_minutes': 1})
        self.assertEqual(len(runner.calls), 2)       # the create, then the look at the old fixed-name task
        args, kwargs = runner.calls[0]
        self.assertEqual(args[:9], ['schtasks', '/Create', '/TN', 'OneCrew Slack bell ' + self.home.name, '/SC', 'MINUTE', '/MO', '1', '/TR'])
        self.assertEqual((len(args), args[10]), (11, '/F'))
        self.assertEqual(kwargs.get('creationflags'), 0x08000000)
        self.assertIs(kwargs.get('capture_output'), True)
        command = args[9]
        for text in ('-m onecrew.v2.slack_cli', '--state-root'):
            self.assertIn(text, command)
        self.assertTrue(command.endswith(' run'))
        for text in (FAKE, 'xoxb'):
            self.assertNotIn(text, command)
        self.assertNotIn(FAKE, repr(runner.calls))
        custom = TaskRunner()
        slack_turns.create_task(self.root, custom, python=folder / 'python.exe')
        command = custom.calls[0][0][9]
        self.assertTrue(command.startswith('"' + str(folder / 'pythonw.exe') + '" -m onecrew.v2.slack_cli'))
        self.assertTrue(command.endswith(' --state-root "' + os.path.abspath(str(self.root)) + '" run'))
        with self.assertRaises(Exception):
            slack_turns.create_task(self.root, custom, python=bare / 'python.exe')
        self.assertEqual(len(custom.calls), 2)       # the create, then the look at the old fixed-name task
        head, tail = slack_turns.task_command(self.root, folder / 'python.exe').split(' -m ', 1)
        def listed(returncode, text):
            with self.overview(EMPTY):
                return slack_turns.status(self.root, TaskRunner(returncode, text), python=folder / 'python.exe')['task']
        def xml(command, arguments):
            from xml.sax.saxutils import escape
            return '<Task xmlns="%s"><Actions><Exec><Command>%s</Command><Arguments>%s</Arguments></Exec></Actions></Task>' % (NS, escape(command), escape(arguments))
        self.assertEqual(listed(1, ''), 'missing')
        self.assertEqual(listed(0, xml(head, '-m ' + tail)), 'present')
        self.assertEqual(listed(0, xml(head.upper(), '-m ' + tail)), 'present')
        self.assertEqual(listed(0, xml('C:\\Other\\pythonw.exe', '-m ' + tail)), 'stale')
        query = TaskRunner(1, '')
        with self.overview(EMPTY):
            slack_turns.status(self.root, query, python=folder / 'python.exe')
        self.assertEqual(query.calls[0][0], ['schtasks', '/Query', '/TN', 'OneCrew Slack bell ' + self.home.name, '/XML'])
        self.assertEqual((query.calls[0][1].get('capture_output'), query.calls[0][1].get('text')), (True, True))
        boom = BoomStore()
        with self.ai(True), patch.object(slack_token, 'STORE', boom), self.overview(EMPTY):
            code, out, err = run(slack_cli.main, self.argv('status'), runner=TaskRunner(1))
        self.assertEqual(code, 0, out)
        report = parse(out)
        self.assertEqual((report['configured'], report['task'], report['sent'], report['waiting']), (True, 'missing', 0, 0))
        self.assertEqual(boom.calls, 0)
        table = self.home / 'sent.json'
        table.write_text(json.dumps({'version': 1, 'summary': 'sent', 'last_run': None, 'entries': {'k1': {'state': 'sent', 'kind': 'accept', 'at': ASKED}}}), encoding='utf-8')
        before = table.read_bytes()
        again = TaskRunner()
        with self.ai(False):
            code, out, err = run(slack_cli.main, self.argv('on'), runner=again, store=FakeStore(FAKE))
        self.assertEqual(code, 0, out)
        self.assertEqual((len(again.calls), table.read_bytes()), (2, before))

    def test_owner_try_rings_without_comparison(self):
        slack_cli, slack_send, slack_config = load(self, 'slack_cli', 'slack_send', 'slack_config')
        slack_config.save(self.root, CHANNEL_ID, USER_ID)
        server = self.server()
        client = slack_send.SlackClient(FAKE, base_url=server.url)
        calls = []

        def go(value):
            with self.ai(False), self.overview(value) as mock:
                code, out, err = run(slack_cli.main, self.argv('run'), client=client)
            calls.extend(mock.call_args_list)
            self.assertEqual(code, 0, out)
            return parse(out)

        self.assertEqual(go(EMPTY), COUNTS)
        result = go(bell_overview(bell_task('t3', 'Việc ba', {'kind': 'owner_try', 'milestone': 'M1'})))
        self.assertEqual(result, dict(COUNTS, sent=1))
        self.assertEqual(self.texts(server), self.pairs('Tới lượt bạn: thử rồi ghi kết quả mốc M1 · Việc ba'))
        self.assertTrue(calls)
        for call in calls:
            self.assertIs(call.kwargs.get('comparison'), False)

    def test_ledger_not_written_by_run_on_status(self):
        slack_cli, slack_send, slack_config = load(self, 'slack_cli', 'slack_send', 'slack_config')
        slack_config.save(self.root, CHANNEL_ID, USER_ID)
        server = self.server()
        client = slack_send.SlackClient(FAKE, base_url=server.url)
        self.assertEqual(self.ledger_listing(), [])
        runner, fake = TaskRunner(), FakeStore(FAKE)
        with self.ai(False), self.overview(make_overview()), \
                patch('onecrew.v2.plan.emit', side_effect=AssertionError('sổ bị ghi')) as emit, \
                patch('onecrew.ledger.Ledger.__init__', side_effect=AssertionError('sổ bị mở')) as opened:
            steps = [(self.argv('run'), {'client': client}), (self.argv('on'), {'runner': runner, 'store': fake}),
                     (self.argv('status'), {'runner': TaskRunner(1)})]
            for argv, kwargs in steps:
                code, out, err = run(slack_cli.main, argv, **kwargs)
                self.assertEqual(code, 0, out)
        self.assertEqual((emit.call_count, opened.call_count), (0, 0))
        self.assertEqual(self.ledger_listing(), [])

    def test_run_refused_in_ai_session_before_store_read(self):
        slack_cli, slack_config = load(self, 'slack_cli', 'slack_config')
        slack_config.save(self.root, CHANNEL_ID, USER_ID)
        fake = FakeStore(FAKE)
        with self.ai(True), self.overview(make_overview()), patch('socket.socket.connect', side_effect=AssertionError('mạng')) as connect:
            code, out, err = run(slack_cli.main, self.argv('run'), store=fake)
        self.assertEqual(code, 2)
        self.assertEqual((fake.reads, fake.writes, fake.deletes, connect.call_count), (0, 0, 0, 0))
        self.assertFalse((self.home / 'sent.json').exists())
        self.assertNotIn(FAKE, out + err)


if __name__ == '__main__':
    unittest.main()
