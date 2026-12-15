"""Phần 1 của chuông Slack: kiểm thử bằng máy chủ giả trên 127.0.0.1, kho giả và runner giả. Không mạng ngoài."""
import contextlib
import datetime
import hashlib
import importlib
import io
import json
import os
import socket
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
        'Tới lượt bạn: trả lời câu hỏi · Việc số 2 · chờ từ ' + local_clock(ASKED),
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
        self.assertEqual(cli.GROUPS[-1], 'slack')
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
            ('Sửa lỗi gấp!', 7, 'Việc số 7'),
            ('ABC1: Có duyệt tăng lương không?', 1, 'Việc số 1'),
            ('Mở 192.168.1.10', 2, 'Việc số 2'),
            ('Mở vídụ.公司', 3, 'Việc số 3'),
            ('Duyệt\nngay', 4, 'Duyệt ngay'),
            ('Đơn 12345', 8, 'Đơn 12345'),
            (words12 + 'x', 9, words12 + 'x'),
            (words12 + 'xy', 9, 'Việc số 9'),
            ('Sửa file src/app', 1, 'Việc số 1'),
            ('Sửa C:\\dir', 2, 'Việc số 2'),
            ('Chạy `ls`', 3, 'Việc số 3'),
            ('Việc A: xem /etc/passwd', 4, 'Việc số 4'),
            ('Đơn 123456', 5, 'Việc số 5'),
            ('Gửi xoxb-123456-abcdef', 6, 'Việc số 6'),
            ('Mở http://evil.example/x', 7, 'Việc số 7'),
            ('www.example', 8, 'Việc số 8'),
            ('Mở trang.com', 9, 'Việc số 9'),
            ('Xem x.vn', 10, 'Việc số 10'),
            ('Update .env', 1, 'Việc số 1'),
            ('Sửa .gitignore', 2, 'Việc số 2'),
            ('Mở .github', 3, 'Việc số 3'),
            ('.env', 4, 'Việc số 4'),
            ('Sửa (.env)', 5, 'Việc số 5'),
            ('Xem config.yaml', 6, 'Việc số 6'),
            ('Sửa main.c', 7, 'Việc số 7'),
            ('Xem a.7z', 8, 'Việc số 8'),
            ('Chép ~/x', 9, 'Việc số 9'),
            ('Chép ~x', 1, 'Việc số 1'),
            ('Bản 2.5', 2, 'Bản 2.5'),
            ('Bản 1.2.3', 3, 'Bản 1.2.3'),
            ('Bản 2.5.', 4, 'Bản 2.5.'),                    # the dot that ends a sentence is kept out of the word: the name stays
            ('Xong...', 5, 'Xong...'),
            ('Gói (2.5), mới', 6, 'Gói (2.5), mới'),
            ('Nén report1.7z', 7, 'Việc số 7'),
            ('Bản v2.5', 8, 'Việc số 8'),
            ('Bản 2.5a', 9, 'Việc số 9'),
            ('Mã a1.b2', 1, 'Việc số 1'),
            ('Mã x.1', 2, 'Việc số 2'),
            ('Mã 1.x', 3, 'Việc số 3'),
            ('Xem main.c.', 4, 'Việc số 4'),
            ('Xem 2.5.x', 5, 'Việc số 5'),
            ('Xem 2..5', 6, 'Việc số 6'),
            ('Xem 1.2.3.4', 7, 'Việc số 7'),                # four numbers with dots read as an address
            ('Mã ghp_abcdef', 1, 'Việc số 1'),
            ('Dùng sk-live', 2, 'Việc số 2'),
            ('Mã AKIAIOSFODNN', 3, 'Việc số 3'),
            ('Mã ' + 'Ab12' * 5, 4, 'Việc số 4'),
            (None, 7, 'Việc số 7'),
            ('', 8, 'Việc số 8'),
            ('   ', 9, 'Việc số 9'),
            (12345, 3, 'Việc số 3'),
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
            self.assertEqual(slack_filter.task_name(title, n), 'Việc số %d' % n)
        expected = ['Tới lượt bạn: nghiệm thu · Việc số %d' % n for n in range(1, len(titles) + 1)]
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
        delete_call = ['schtasks', '/Delete', '/TN', 'OneCrew Slack bell', '/F']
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
        delete_call = ['schtasks', '/Delete', '/TN', 'OneCrew Slack bell', '/F']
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


if __name__ == '__main__':
    unittest.main()
