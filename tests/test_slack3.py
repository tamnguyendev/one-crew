"""SLACK3B through run_once and the slack command, a real SlackClient on a fake Slack; only the ledger is faked. test_c_*: controls."""
import contextlib, io, json, os, socket, sys, tempfile, types, unittest, urllib.error
from pathlib import Path
from unittest.mock import patch

from onecrew.v2 import ownership, slack_cli, slack_config, slack_send, slack_turns

if sys.platform != 'win32': sys.modules.setdefault('msvcrt', types.SimpleNamespace(LK_NBLCK=2, LK_UNLCK=0, locking=lambda *a: None))
MAIN, USER, OTHER = 'C0MAIN0001', 'U0OWNER0001', 'C0THREAD01'
AT, NAME = '2026-12-21T%s:00+07:00', 'trang đăng nhập'
KEY = 'xoxb-' + '1' * 24


class Slack:
    def __init__(self):
        self.calls, self.sent, self.fail, self.where = [], {}, None, []

    def open(self, request, timeout=None):
        method, p = request.full_url.rsplit('/', 1)[-1], json.loads(request.data.decode('utf-8'))
        self.calls.append(method)
        self.where.append((method, p.get('channel')))
        error = self.fail(method, p) if self.fail else None
        if error == 'network': raise OSError('down')
        if error == 'refused': raise urllib.error.URLError(types.SimpleNamespace(unsent=True))
        if error == '429': raise urllib.error.HTTPError(request.full_url, 429, '', {'Retry-After': '5'}, None)
        answer = {'ok': False, 'error': error} if error else {'ok': True, 'channel': {'id': 'D0000000001'}, 'ts': '1700000000.%06d' % len(self.calls)}
        if not error and method == 'chat.postMessage': self.sent[answer['ts']] = dict(p)
        if not error and method == 'chat.update': self.sent[p['ts']]['text'] = p['text']
        return io.BytesIO(json.dumps(answer).encode('utf-8'))

    def threaded(self): return [m for m in self.sent.values() if m.get('thread_ts')]
    def rings(self): return [m for m in self.threaded() if m['text'].startswith('<@' + USER)]
    def dms(self): return [m for m in self.sent.values() if m['channel'].startswith('D')]
    def boards(self): return [m['text'] for m in self.sent.values() if m['text'].startswith('OneCrew ·')]
    def words(self): return '\n'.join(m['text'] for m in self.threaded())


def task(tid='A', name=NAME, kind=None, revision=1, at='09:00', steps=()):
    return {'id': tid, 'plan': tid, 'headline': name, 'owner_view': {'request': name, 'acceptance_steps': list(steps)}, 'contract_revision': revision,
            'root_status': 'approved', 'last_update': {'at': AT % at}, 'needs_user': [{'kind': kind, 'revision': revision, 'id': tid}] if kind else []}


def said(text, raw=False): return {'kind': 'reply', 'at': AT % '10:20', 'text': {'text': text, 'raw': raw}}
def give(role, label, *items): return {'kind': 'delegation', 'at': AT % '10:00', 'start': AT % '10:00', 'role': role, 'label': label, 'items': list(items)}
def message(side, to, text): return {'kind': 'message', 'at': AT % '10:41', 'side': side, 'from': 'phien-bi-mat', 'to': to, 'text': {'text': text, 'raw': True}}
def story(*entries): return {'plan': 'A', 'group': 'ai', 'turn': {'who': 'ai'}, 'rounds': [{'key': 'rev-1', 'entries': list(entries)}]}


class Base(unittest.TestCase):
    threads = True

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / 'state'
        self.tasks, self.story, self.slack, self.minute = [], story(), Slack(), 0
        self.client = slack_send.SlackClient('xoxb-test-token', base_url='http://slack.invalid/api', opener=self.slack)
        for patcher in (patch.dict(os.environ, {'LOCALAPPDATA': temporary.name}), patch('time.sleep'),
                        patch('onecrew.v2.tracking.overview', lambda *a, **k: {'projects': [{'tasks': list(self.tasks)}]}),
                        patch('onecrew.v2.tracking_rounds.story', lambda *a, **k: self.story), patch('onecrew.v2.slack_thread.contract_for', lambda *a: None)):
            patcher.start()
            self.addCleanup(patcher.stop)
        slack_config.save(self.root, MAIN, USER)
        if self.threads: slack_config.set_threads(self.root, True)
        self.step()                                                     # the first run of a new table: nothing waits yet

    def step(self, *tasks):
        self.tasks, self.minute = list(tasks), self.minute + 1
        slack_turns.run_once(self.root, self.client, now=AT % ('14:%02d' % self.minute))

    def data(self, name): return slack_config.base_dir(self.root) / name

    def setup_slack(self, *words):
        with patch.object(ownership, 'in_ai_session', lambda: False), patch.object(slack_config, 'require_real_local'), contextlib.redirect_stdout(io.StringIO()):
            return slack_cli.main(['--state-root', str(self.root), 'slack', 'setup', *words], client=self.client)

    def read(self, *entries):
        self.step(task())
        self.story = story(*entries)
        self.step(task(at='11:00'))
        return self.slack.words()


class Reminder(Base):
    def test_rings_once_in_the_thread(self):
        self.step(task())
        for _ in (1, 2): self.step(task(kind='approve', at='10:00'))
        ring = self.slack.rings()
        self.assertEqual((len(ring), self.slack.dms()), (1, []))
        self.assertIn(NAME, self.slack.sent[ring[0]['thread_ts']]['text'])
        self.assertIn('duyệt bản 1 · ' + NAME, ring[0]['text'].split('\n')[0])

    def test_reminder_follows_the_answers(self):
        self.step(task())
        self.story = story(give('back-end', 'sửa lỗi đăng nhập', said('Đã sửa xong lỗi đăng nhập.')))
        self.step(task(kind='accept', at='10:30', steps=['1. Mở trang đăng nhập']))
        texts = [m['text'] for m in self.slack.threaded()]
        answer = [i for i, t in enumerate(texts) if 'Đã sửa xong lỗi' in t]
        ring = [i for i, t in enumerate(texts) if t.startswith('<@')]
        self.assertTrue(answer and ring and answer[0] < ring[0], texts)
        self.assertIn('\n1. Mở trang đăng nhập', texts[ring[0]])

    def test_old_reminders_are_edited(self):
        self.step(task())
        self.step(task(kind='approve', at='10:00'))
        self.step(task(kind='approve', revision=2, at='10:10'))
        self.assertEqual(len(self.slack.rings()), 1, self.slack.words())
        self.assertIn('Đã thay bằng bản 2', self.slack.words())
        self.step()                                                     # the ledger did not give this task
        self.assertNotIn('Đã xong', self.slack.words())
        self.step(task(revision=2, at='10:20'))
        self.assertIn('Đã xong, không còn chờ bạn', self.slack.words())
        self.assertEqual(self.slack.rings(), [])

    def test_refusing_thread_keeps_the_bell(self):
        self.step(task())
        self.slack.fail = lambda m, p: 'restricted_action' if p.get('thread_ts') else None
        self.step(task(kind='approve', at='10:00'))
        self.assertEqual(len(self.slack.dms()), 1)
        self.slack.fail = None
        self.step(task(kind='approve', at='10:00'))
        self.assertEqual((len(self.slack.dms()), self.slack.rings()), (1, []))


class Readable(Base):
    def test_who_gives_and_who_answers(self):
        text = self.read(give('back-end', 'sửa lỗi đăng nhập', said('Đã khoá sau 5 lần sai.')),
                         give('front-end', 'làm màn hình báo khoá', said('Kết quả: xong màn hình, xem ở src/ui/app.css rồi nhé', True)),
                         message('lead', 'front-end', 'Nhớ thử chữ tiếng Việt có dấu.'), message('other', 'Lead', 'Máy chủ thử đã sẵn sàng.'))
        by = {(m.get('username'), m['text']) for m in self.slack.threaded()}
        for line in (('Lead (AI)', 'Giao Dev 1: sửa lỗi đăng nhập'), ('Dev 1 (AI)', 'Kết quả: Đã khoá sau 5 lần sai.'),
                     ('Lead (AI)', 'Gửi Dev 2 một tin.'), ('Phiên khác (AI)', 'Gửi Lead một tin.')):
            self.assertIn(line, by)
        for bad in ('Kết quả: Kết quả', 'phien-bi-mat', 'app.css'):
            self.assertNotIn(bad, text)

    def test_nothing_private_reaches_the_thread(self):
        text = self.read(give('back-end', 'sửa theo D:\\Kho Rieng\\Nguyen Van An\\cau hinh\\a.txt cho gọn', said(f'Khoá là {KEY} nhé bạn.'),
                              said('Gửi cho ai.do@example.com rồi nhé.'), said('Đã hỏi @annguyen về phiên 550e8400-e29b-41d4-a716-446655440000 rồi.')))
        self.assertIn('Đã hỏi', text)
        for bad in ('Nguyen', 'Kho Rieng', 'xoxb', 'Khoá là', 'example', 'Gửi cho', 'annguyen', '550e8400'):
            self.assertNotIn(bad, text)

    def test_words_filtered(self):
        bad = ('config/secrets', 'etc/passwd', '.env', '“src/auth”', '1234567', 'deadbeefdeadbeef', 'and/or', 'hồ/sơ/mật', 'lib/khoa')
        shown = self.read(give('back-end', 'sửa', *(said(f'Đã xem {x} nhé') for x in bad), said(f'Đã đọc {bad[-1]} rồi.'), said('“đạt/trượt” 3/5 ngày 24/12 14:05 ✅ rồi')))
        self.assertIn('“đạt/trượt” 3/5 ngày 24/12 14:05 rồi', shown)
        self.assertEqual([x for x in bad if x.strip('.“”') in shown], [], shown)

    def test_no_name_survives_a_spaced_path(self):
        paths = (r'D:\Du Lieu\Benh Nhan Tran Thi Binh\ho so', r'C:\Users\Nguyen Van An\x', 'D:/Du Lieu/Tran Thi Binh/x', r'\\may\Ho So\Tran Thi Binh',
                 'file:///D:/Ho So/Tran Thi Binh', '/home/Nguyen Van An/x', r'Du Lieu\Tran Thi Binh\x', r'"\\may\Ho So\Tran Thi Binh"')
        shown = self.read(give('back-end', 'sửa', *(said(f'Đã xem {path} nhé bạn') for path in paths), said(r'Đã sửa D:\kho\a.py rồi nhé')))
        self.assertIn('rồi nhé', shown)
        self.assertEqual([n for n in ('Nhan', 'Tran', 'Thi', 'Binh', 'Nguyen', 'Van', 'An') if n in shown.split()], [], shown)

    def test_a_key_in_a_cut_part_drops_the_line(self):
        shown = self.read(give('back-end', f'làm màn hình engine-role:{KEY}'), give('front-end', 'sửa lỗi đăng nhập'),
                          message('lead', 'front-end', f'Đã gắn xong chuông (patch {KEY})'))
        self.assertIn('sửa lỗi đăng nhập', shown)
        self.assertEqual([x for x in ('làm màn hình', 'gắn xong chuông') if x in shown], [], shown)

    def test_contract_models_are_hidden(self):
        with patch('onecrew.v2.slack_thread.contract_for', lambda *a: {'assignment': {'roles': [{'model': 'zetamodel'}, {'model': 'claude kappa ultra'}]}}):
            self.step(task(name='trang zetamodel mới', kind='accept', steps=['Chạy zetamodel thử lại', 'Nhờ Claude Kappa-Ultra xem lại']))
        shown = '\n'.join(m['text'] for m in self.slack.sent.values()).casefold()
        self.assertNotIn('zetamodel', shown)
        self.assertNotIn('kappa', shown)


class Board(Base):
    def test_one_pinned_board_edited_on_change_only(self):
        for _ in (1, 2): self.step(task(kind='approve'), task('B', 'in đơn thuốc'))
        boards = self.slack.boards()
        self.assertEqual((len(boards), self.slack.calls.count('pins.add')), (1, 1))
        lines = boards[0].split('\n')
        self.assertLessEqual(len(lines), 8)
        head = self.slack.rings()[0]['thread_ts'].replace('.', '')
        self.assertTrue(any(NAME in x and f'/archives/{MAIN}/p{head}|mở luồng>' in x for x in lines), lines)
        before = len(self.slack.calls)
        self.step(task(kind='approve'), task('B', 'in đơn thuốc'))
        self.assertEqual([m for m in self.slack.calls[before:] if m.startswith(('chat.', 'pins.'))], [])

    def test_the_time_alone_is_no_edit(self):
        self.step()
        self.assertEqual((len(self.slack.boards()), self.slack.calls.count('chat.update')), (1, 0))

    def test_new_channel_after_the_old_pin_is_off(self):
        slack_config.save(self.root, OTHER, USER)
        self.slack.fail = lambda m, p: 'restricted_action' if m == 'pins.remove' else None
        self.step()
        self.assertEqual((len(self.slack.boards()), self.slack.calls.count('pins.remove')), (1, 1))
        self.slack.fail = lambda m, p: 'not_in_channel' if m == 'pins.remove' else None
        self.step()
        self.assertEqual(len(self.slack.boards()), 2)
        self.assertEqual([w for w in self.slack.where if w[0].startswith('pins.')][-2:], [('pins.remove', MAIN), ('pins.add', OTHER)])

    def test_an_unclear_edit_error_posts_no_second_board(self):
        self.slack.fail = lambda m, p: 'invalid_ts' if m == 'chat.update' else None
        self.step(task(kind='approve'))
        self.assertEqual(len(self.slack.boards()), 1)

    def pins(self, error, again):
        self.setUp()
        self.data('board.json').unlink(missing_ok=True)
        self.slack.calls.clear()
        self.slack.fail = lambda m, p: error if m == 'pins.add' else None
        self.step()
        self.slack.fail = None
        for _ in (1, 2): self.step()
        self.assertEqual(self.slack.calls.count('pins.add'), again, error)

    def test_only_a_refused_pin_is_given_up(self):
        for error, calls in (('429', 2), ('network', 2), ('missing_scope', 1)): self.pins(error, calls)

    def test_a_lost_board_post_is_tried_again(self):
        for errors, tries, boards in ((['refused'] * 3, 4, 1), (['network'] * 3, 2, 0), (['network', 'refused', 'refused'], 4, 1)):
            self.setUp()
            self.data('board.json').unlink(missing_ok=True)
            self.slack.sent.clear()
            posts, down = [], errors + [None]
            self.slack.fail = lambda m, p: (posts.append(m) or down.pop(0)) if p.get('text', '').startswith('OneCrew ·') else None
            for _ in range(4): self.step()
            self.assertEqual((len(posts), len(self.slack.boards())), (tries, boards), errors)

    def test_an_unreadable_board_table_posts_nothing(self):
        self.data('board.json').write_text('{', encoding='utf-8')
        self.step(task(kind='approve'))
        self.assertEqual(len(self.slack.boards()), 1)

    def unsent(self, port, host='127.0.0.1'):
        with patch.object(slack_send, 'TIMEOUT', 3), self.assertRaises(slack_send.SendError) as raised:
            slack_send.SlackClient('xoxb-test', base_url=f'http://{host}:{port}/').call('chat.postMessage', {})
        return getattr(raised.exception, 'unsent', None)

    def test_only_a_failed_opening_is_unsent(self):
        with socket.socket() as server:
            server.bind(('127.0.0.1', 0))
            port = server.getsockname()[1]
            self.assertIs(self.unsent(port), True)
            server.listen()
            self.assertIs(self.unsent(port), False)
        self.assertIs(self.unsent(80, 'onecrew.invalid'), True)


class Bell(Base):
    def head(self, error):
        self.slack.fail = lambda m, p: error if m == 'chat.postMessage' and p.get('username') and not p.get('thread_ts') else None
        self.step(task(kind='approve'))

    def bells(self): return (len(self.slack.dms()), len(self.slack.rings()), len(self.slack.sent) - len(self.slack.boards()))

    def test_limited_head_rings_in_the_thread_later(self):
        for error in ('429', 'ratelimited'):
            self.head(error)
            self.assertEqual(self.bells(), (0, 0, 0), error)
        self.head(None)
        self.assertEqual(self.bells(), (0, 1, 3))

    def test_refused_or_unknown_head_goes_private_once(self):
        for error in ('restricted_action', 'network'):
            with self.subTest(error):
                self.setUp()
                for _ in (1, 2): self.head(error)
                self.assertEqual(self.bells(), (1, 0, 1))

    def test_limited_reply_stays_in_the_thread(self):
        self.slack.fail = lambda m, p: 'ratelimited' if p.get('thread_ts') else None
        self.step(task(kind='approve'))
        self.slack.fail = None
        self.step(task(kind='approve'))
        self.assertEqual(self.bells()[:2], (0, 1))

    def test_unrecordable_reminder_goes_private(self):
        with patch.object(slack_turns, '_save_reminders', create=True, side_effect=slack_turns.LedgerError('x')), contextlib.suppress(slack_turns.LedgerError):
            self.step(task(kind='approve'))
        self.assertEqual(self.bells(), (1, 0, 3))


    def test_unreadable_reminder_table_is_kept(self):
        self.step(task(kind='approve'))
        self.assertEqual(len(self.slack.rings()), 1)
        table, read = self.data('remind.json').read_bytes(), Path.read_text

        def locked(path, *a, **k):
            if path.name == 'remind.json': raise PermissionError('locked')
            return read(path, *a, **k)

        both = (task(kind='approve'), task('B', 'in đơn thuốc', 'approve'))
        with patch.object(Path, 'read_text', locked): self.step(*both)
        self.assertEqual((self.data('remind.json').read_bytes(), len(self.slack.rings()), len(self.slack.dms())), (table, 1, 1))
        self.step(*both)
        self.assertEqual((len(self.slack.rings()), len(self.slack.dms())), (1, 1))

    def test_a_locked_thread_table_rings_in_private(self):
        self.slack.fail = lambda m, p: 'thread_not_found' if p.get('text', '').startswith('<@') else None
        with patch('onecrew.v2.slack_sync.forget', create=True, side_effect=OSError('locked')): self.step(task(kind='approve'))
        self.assertEqual(self.bells()[:2], (1, 0))
        self.slack.fail = None
        self.step(task(kind='approve'))
        self.assertEqual(self.bells()[:2], (1, 0))


class Command(Base):
    def test_old_thread_does_not_follow_a_new_setup(self):
        self.step(task())
        table = json.loads(self.data('threads.json').read_text(encoding='utf-8'))
        table.get('A', {}).pop('channel', None)
        self.data('threads.json').write_text(json.dumps(table), encoding='utf-8')
        self.setup_slack('--channel', OTHER, '--user', USER)
        self.step(task(kind='approve', at='10:00'))
        self.assertEqual([(m['channel'], self.slack.sent[m['thread_ts']]['channel']) for m in self.slack.rings()], [(OTHER, OTHER)])

    def test_thread_channel_is_kept_and_needs_threads_on(self):
        self.assertEqual(self.setup_slack('--threads', 'on', '--threads-channel', OTHER), 0)
        self.assertEqual((self.setup_slack('--threads', 'off'), self.setup_slack('--threads', 'on')), (0, 0))
        self.assertEqual(slack_config.load(self.root).get('threads_channel'), OTHER)
        self.assertNotEqual(self.setup_slack('--threads', 'off', '--threads-channel', MAIN), 0)
        self.assertNotEqual(self.setup_slack('--channel', MAIN, '--user', USER, '--threads-channel', MAIN), 0)
        self.step(task())
        self.step(task(kind='approve', at='10:00'))
        self.assertEqual([m['channel'] for m in self.slack.rings()], [OTHER])


class Off(Base):
    threads = False

    def test_c_threads_off_still_sends_a_private_and_a_channel_message(self):
        self.step(task(kind='approve'))
        self.assertEqual((len(self.slack.dms()), len(self.slack.sent), self.slack.threaded()), (1, 2, []))


if __name__ == '__main__':
    unittest.main()
