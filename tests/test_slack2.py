"""SLACK2 part 1 (machine lines). test_a_*: red by assert on the old code; test_c_*: green on both. No network, no real Slack or ledger."""
import contextlib
import copy
import importlib
import inspect
import io
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.getcwd())

from onecrew.ledger import LedgerError
from onecrew.v2 import ownership, slack_cli, slack_config, slack_send, slack_turns, tracking, tracking_rounds

CH, USER = 'C12345678', 'U12345678'
T = '2026-12-17T%s:00+07:00'
NAME = 'việc A'
START = 'Luồng bắt đầu từ lúc bật'
IRK = 'Soát độc lập (AI)'
STAMP = [0]


def mod(name):
    try:
        return importlib.import_module('onecrew.v2.' + name)
    except ImportError:
        return None



def entry(kind, at, **kw):
    return dict(kind=kind, at=T % at, **kw)


def story(entries=(), turn='owner', since='12:21'):
    return {'plan': 'p1', 'group': 'need' if turn == 'owner' else 'ai', 'sub': 'accept', 'subtitle': 'chờ bạn từ ' + since,
            'since': T % since, 'waiting_since': T % since,
            'turn': {'who': turn, 'what': 'CAUHOIBIMAT có muốn không?', 'since': T % since, 'how_to_test': ['MOITHUBIMAT'], 'note': ''},
            'rounds': [{'key': 'rev-1', 'kind': 'approved', 'revision': 1, 'number': 1, 'entries': list(entries)}]}


def ms(kind, at, m, result='pass', runs=1):
    return entry(kind, at, milestone=m, runs=runs, passes=int(result == 'pass'), failures=int(result != 'pass'), inconclusive=0, result=result, title='x')


def basic():
    return story([entry('approval', '09:30', revision=1, by='owner', text='ok LOIDUYETBIMAT D:\\x\\y.py'), ms('review', '11:05', 'MR'),
                  ms('verdict', '12:20', 'M1', 'fail', 2)])


def grow(st, n):
    st = copy.deepcopy(st)
    st['rounds'][0]['entries'] += [ms('verdict', '13:%02d' % (10 + i), 'M%d' % (i + 2)) for i in range(n)]
    return st


def finish(st):
    st = copy.deepcopy(st)
    st.update(group='done', sub='done', subtitle='xong lúc 17:05', since=T % '17:05')
    st['turn'] = {'who': None, 'what': '', 'since': T % '17:05', 'how_to_test': [], 'note': ''}
    return st


def mile(k):
    return 'Bước %d đạt' % k


def contract(mr=('kiro', 'gpt-5.6-sol')):
    return {'assignment': {'roles': []}, 'milestones': [{'id': i, 'verifier': {'type': 'reviewer', 'config': {'provider': p, 'model': m}}}
                                                         for i, p, m in (('MQ', 'codex', 'decoy-1'), ('MR', *mr))]}




class Net:
    """Fake opener behind the real SlackClient. fail(method, body) -> Slack error code, 'net' for a lost connection, or None; hook(method, body) runs first."""

    def __init__(self, fail=None, hook=None):
        self.calls, self.fail, self.hook = [], fail, hook

    def open(self, request, timeout=None):
        method, body = request.full_url.rsplit('/', 1)[-1], json.loads(request.data.decode('utf-8'))
        if self.hook: self.hook(method, body)
        err = self.fail(method, body) if self.fail else None
        STAMP[0] += 1
        ts = '1700000100.%06d' % STAMP[0]
        self.calls.append((method, body, err is None, ts))
        if err == 'net': raise OSError('net')
        if err: return io.BytesIO(json.dumps({'ok': False, 'error': err}).encode())
        if method == 'conversations.open': return io.BytesIO(b'{"ok": true, "channel": {"id": "D12345678"}}')
        return io.BytesIO(json.dumps({'ok': True, 'ts': ts, 'channel': CH}).encode())


def client(net):
    return slack_send.SlackClient('xoxb-gia-khong-that', base_url='http://127.0.0.1:9/api/', opener=net)


def posts(net, ok=True):
    return [c[1] for c in net.calls if c[0] == 'chat.postMessage' and (c[2] or not ok)]


def threaded(net, ok=True):
    return [p for p in posts(net, ok) if p.get('thread_ts')]


def heads(net):
    return [p for p in posts(net) if p.get('username') == 'Lead (AI)' and not p.get('thread_ts')]


def head_ts(net):
    return [c[3] for c in net.calls if c[0] == 'chat.postMessage' and c[2] and c[1].get('username') == 'Lead (AI)' and not c[1].get('thread_ts')]


def said(net, text):
    return sum(1 for p in threaded(net) if text in str(p.get('text')))


def quiet(fn):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = fn()
    return code, buf.getvalue()


class Bomb:
    def __getattr__(self, name):
        raise AssertionError('token store used')


def tree_bytes(*dirs):
    return {str(p): p.read_bytes() for d in dirs for p in Path(d).rglob('*') if p.is_file()}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.local = str(Path(self.tmp.name) / 'local')
        os.makedirs(self.local)
        self.root = str(Path(self.tmp.name) / 'ledger')
        os.makedirs(self.root)
        for p in (patch.dict(os.environ, {'LOCALAPPDATA': self.local}), patch.object(slack_config, 'real_local', lambda: self.local),
                  patch.object(ownership, 'in_ai_session', lambda: False), patch.object(ownership, 'declared_ai_actor', lambda: False)):
            p.start()
            self.addCleanup(p.stop)
        self.th, self.sy = mod('slack_thread'), mod('slack_sync')

    def need(self, *names):
        for n in names or ('th', 'sy'):
            self.assertIsNotNone(getattr(self, n), 'new module missing: ' + n)

    def lines(self, st, c=None):
        self.need('th')
        return self.th.lines(copy.deepcopy(st), copy.deepcopy(c))

    def sync(self, st, net, now=T % '13:59', root=None, **kw):
        self.need()
        pauses, err = [], None
        job = {'task': 'p1', 'name': NAME, 'story': copy.deepcopy(st)}
        if kw.get('contract'): job['contract'] = copy.deepcopy(kw.pop('contract'))
        try:
            self.sy.sync(root or self.root, client(net), CH, [job], now=now, pause=pauses.append, **kw)
        except Exception as e:      # a common Slack error may be thrown or returned
            err = e
        return pauses, err

    def start(self):
        net = Net()
        self.sync(basic(), net)
        return net


class Lines(Base):
    def test_a_approval_line_has_number_not_typed_words(self):
        ls = [x for x in self.lines(basic()) if x['who'] == 'Điều phối (AI)' and 'bản 1' in x['text']]
        self.assertEqual(len(ls), 1)
        self.assertNotRegex(ls[0]['text'], r'LOIDUYETBIMAT|D:\\')

    def test_a_verifier_lines_name_the_milestone_and_the_try(self):
        st = basic()
        st['rounds'][0]['entries'] += [ms('verdict', '12:30', 'M1b', 'fail'), ms('verdict', '12:40', 'MR')]
        ver = [x['text'] for x in self.lines(st) if x['who'] == 'Máy kiểm']
        self.assertEqual(len(ver), 3)
        m1 = [t for t in ver if 'Bước 1 ' in t]
        self.assertTrue(m1 and 'trượt' in m1[0] and '2' in m1[0], ver)
        self.assertEqual([sum(k in t for t in ver) for k in ('Bước 1b', 'Bước soát')], [1, 1])

    def test_a_independent_reviewer_words_model_by_milestone(self):
        ok = [x for x in self.lines(basic(), contract()) if x['who'] == IRK]
        no = [x for x in self.lines(story([ms('review', '11:05', 'MR', 'fail')]), contract(mr=('claude', 'claude-haiku-7')))]
        self.assertEqual(no[0]['who'], 'Soát độc lập (AI)')
        self.assertTrue('không thấy lỗi' in ok[0]['text'] and 'thấy lỗi, phải sửa' in no[0]['text'] and 'không thấy' not in no[0]['text'])
        for x in ok + no:
            self.assertNotRegex(x['text'].casefold(), r'(?<!\w)(đạt|trượt)(?!\w)')

    def test_a_sender_name_from_contract(self):
        def rev(c):
            return [x['who'] for x in self.lines(basic(), c) if x['who'].startswith('Soát')]
        other = contract(mr=('codex', 'zeta-9.1'))
        self.assertEqual(rev(contract()), [IRK])
        self.assertEqual(rev(other), [IRK])          # no engine and no model in a name
        self.assertEqual(rev(None), [IRK])
        self.assertEqual([x['key'] for x in self.lines(basic(), contract())], [x['key'] for x in self.lines(basic(), other)] )

    def test_a_cumulative_verifier_lines(self):
        v = [x for x in self.lines(story([ms('verdict', '12:00', 'M1', 'fail'), ms('review', '12:10', 'MR'), ms('verdict', '12:20', 'M1', 'pass')]))
             if x['who'] == 'Máy kiểm']
        self.assertTrue(len(v) == 2 and v[0]['key'] != v[1]['key'] and 'Bước 1 trượt' in v[0]['text'] and 'lần 1' in v[0]['text'] and 'Bước 1 đạt (lần 2)' in v[1]['text'], v)

    def test_a_turn_line_has_the_kind_not_the_question(self):
        def turn(sub):
            return [x for x in self.lines(dict(basic(), sub=sub)) if x['text'].startswith('Tới lượt bạn')]
        a, b = turn('owner_try'), turn('accept')
        self.assertTrue(len(a) == len(b) == 1 and a[0]['key'] != b[0]['key'] and 'nghiệm thu' in b[0]['text'] and 'CAUHOIBIMAT' not in a[0]['text'] + b[0]['text'])

    def test_a_status_is_built_from_since_not_from_free_subtitle(self):
        self.need('th')
        s = self.th.status(dict(basic(), subtitle='chờ bạn từ 12:21 <@U1> C:\\x'), NAME)
        self.assertTrue('chờ bạn từ 12:21' in s and '<@' not in s and 'C:\\' not in s, s)
        self.assertIn('xong lúc 17:05', self.th.status(dict(finish(basic()), subtitle='xong <@U1>'), NAME))

    def test_a_status_has_name_and_not_the_turn_question(self):
        self.need('th')
        s = self.th.status(basic(), NAME)
        self.assertTrue(NAME in s and '\n' not in s and 'CAUHOIBIMAT' not in s)
        self.assertNotEqual(s, self.th.status(finish(basic()), NAME))


def it(kind, at, text, raw=False):
    return {'kind': kind, 'at': T % at, 'text': {'text': text, 'raw': raw}}


def deleg(at, role, label, items):
    return entry('delegation', at, role=role, label=label, start=T % at, end=items[-1]['at'], followups=0, replies=len(items), result=None, items=items)


def ai_story():
    give = it('delegate', '09:00', 'LOIGIAONGUYENVAN đọc D:\\r\\x.py', True)
    return story([entry('approval', '09:30', revision=1, by='owner', text='x'),
                  deleg('09:34', 'back-end', 'sửa lỗi', [give, it('reply', '10:20', 'Đã sửa sáu lỗi, ca mới đều đạt.'), it('followup', '10:33', 'NHANTHEMBIMAT xem lại ca hai', True),
                                                         it('reply', '10:41', 'Đã sửa lỗi kêu hai lần.')]),
                  deleg('10:50', 'front-end', 'giao diện', [give, it('reply', '11:00', 'Giao diện xong.')]),
                  deleg('10:22', 'reviewer', 'kiro read', [give, it('reply', '10:31', 'see D:\\a\\b.py <@U12345678> xoxb-123456789012345678901234 Codex gpt-6 http://x.y', True)]),
                  deleg('10:55', 'tester', 'chạy test', [give, it('reply', '10:58', 'Đã kiểm lại lỗi cũ.', True)]),
                  entry('message', '11:04', **{'from': 'Lead', 'to': 'Phiên khác', 'side': 'lead', 'text': {'text': 'LOIPMBIMAT báo tiến độ', 'raw': True}})])


def roles(dev=('kiro', 'grok-4.7')):
    c = contract()
    c['assignment']['roles'] = [{'name': 'back-end', 'engine': dev[0], 'model': dev[1]}, {'name': 'front-end', 'model': 'claude-sonnet-5-5'},
                                {'name': 'reviewer', 'engine': 'codex', 'model': 'gpt-5.6-sol'}, {'name': 'tester'}]
    return c


class Ai(Base):
    def test_a_no_word_of_the_lead_or_a_path_leaks_and_safe_words_stay(self):
        ls = self.lines(ai_story(), roles())
        text = '\n'.join(x['text'] for x in ls)
        for bad in ('LOIGIAONGUYENVAN', 'NHANTHEMBIMAT', 'LOIPMBIMAT', 'D:\\', 'xoxb', '<@', 'http', 'Codex', 'Kiro', 'gpt-', 'grok'):
            self.assertNotIn(bad, text)
        by = lambda who: [x['text'] for x in ls if x['who'].startswith(who)]
        self.assertTrue(any('Giao Dev 1' in t and 'sửa lỗi' in t for t in by('Lead')) and any(t == 'Nhắn thêm Dev 1.' for t in by('Lead')))
        self.assertIn('Gửi phiên khác một tin.', by('Lead'))                        # a message is told, its words stay on the machine
        self.assertIn('Kết quả: Đã sửa sáu lỗi, ca mới đều đạt.', by('Dev 1'))
        self.assertIn('Đã trả lời; xem trên trang theo dõi.', by('Tester'))       # only a result line is copied
        self.assertEqual(by('Tech Lead'), [])                                      # a reply with a token is dropped whole: no empty line

    def test_a_machine_marks_and_model_names_are_not_sent_and_same_minute_messages_stay(self):
        d = deleg('09:34', 'back-end', 'sửa lỗi', [it('delegate', '09:34', 'x', True), it('reply', '10:20', 'Đã sửa xong (patch 3f9a1c2b7d4e) (soát 0a1b2c3d4e5f).'),
                                                   it('reply', '10:30', 'Đã chạy bằng zeta-9.1.')])
        msg = entry('message', '11:04', **{'from': 'Lead', 'to': 'Phiên khác', 'side': 'lead', 'text': {'text': 'LOIPMBIMAT', 'raw': True}})
        ls = self.lines(story([d, msg, dict(msg)]), roles(('codex', 'zeta-9.1')))
        dev = [x['text'] for x in ls if x['who'].startswith('Dev')]
        self.assertEqual(len(dev), 2)
        self.assertTrue('Đã sửa xong' in dev[0] and not re.search(r'[0-9a-f]{12}', dev[0]) and 'zeta' not in dev[1], dev)
        self.assertEqual(sum('Gửi phiên khác' in x['text'] for x in ls), 1)          # the same line twice in a round is posted once

    def test_a_no_engine_and_no_model_in_a_sender_name(self):
        c = contract()
        c['assignment']['roles'] = [{'name': 'back-end', 'model': 'zeta-9.1'}, {'name': 'front-end', 'model': 'claude-sonnet-5-5'}]
        who = {x['who'] for x in self.lines(ai_story(), c)}
        self.assertIn('Dev 2 (AI)', who)
        self.assertNotRegex(' '.join(who), r'zeta|claude|·')

    def test_a_same_group_roles_are_numbered(self):
        who = {x['who'] for x in self.lines(ai_story(), roles())}
        self.assertLessEqual({'Lead (AI)', 'Dev 1 (AI)', 'Dev 2 (AI)', 'Tester (AI)'}, who)

    def test_a_lines_keep_the_order_and_a_changed_model_resends_nothing(self):
        ls = self.lines(ai_story(), roles())
        t = [x['text'] for x in ls]
        idx = [next((i for i, x in enumerate(t) if w in x), -1) for w in ('bản 1', 'Giao Dev 1', 'Đã sửa sáu lỗi', 'Nhắn thêm', 'Đã sửa lỗi kêu')]
        self.assertTrue(idx[0] >= 0 and idx == sorted(idx), idx)
        self.assertEqual([x['key'] for x in ls], [x['key'] for x in self.lines(ai_story(), roles(('codex', 'zeta-9.1')))])
        part = ai_story()
        part['rounds'][0]['entries'] = part['rounds'][0]['entries'][:2]
        self.sync(part, Net(), contract=roles())
        self.sync(ai_story(), Net(), contract=roles())
        n = Net()
        self.sync(ai_story(), n, contract=roles(('codex', 'zeta-9.1')))
        self.assertEqual(n.calls, [])


class Send(Base):
    def call(self, fn, *a, **kw):
        net = Net()
        fn(client(net), *a, **kw)
        return net.calls[0][:2]

    def test_a_post_extras_only_when_given_and_update(self):
        self.assertTrue(hasattr(slack_send, 'update'))
        self.assertLessEqual({'thread_ts', 'username', 'icon_emoji'}, set(inspect.signature(slack_send.post).parameters))
        extra = {'thread_ts': '1700000000.000100', 'username': 'Lead (AI)', 'icon_emoji': ':compass:'}
        self.assertFalse((set(extra) | {'as_user', 'reply_broadcast'}) & set(self.call(slack_send.post, CH, 'chào')[1]))
        full = self.call(slack_send.post, CH, 'chào', **extra)[1]
        self.assertEqual({k: full.get(k) for k in extra}, extra)
        self.assertFalse({'as_user', 'reply_broadcast'} & set(full))
        method, up = self.call(slack_send.update, CH, '1700000000.000100', 'mới')
        self.assertEqual((method, up['channel'], up['ts'], up['text']), ('chat.update', CH, '1700000000.000100', 'mới'))


class Sync(Base):
    def test_a_first_enable_head_start_line_no_backfill(self):
        net = Net()
        pauses, err = self.sync(basic(), net)
        self.assertIsNone(err)
        t = threaded(net)
        self.assertEqual((len(heads(net)), len(posts(net)), len(t)), (1, 2, 1))
        self.assertIn('Luồng bắt đầu từ lúc bật', t[0]['text'])
        self.assertEqual(t[0]['thread_ts'], head_ts(net)[0])
        self.assertTrue(pauses and all(p >= 1.1 for p in pauses))
        self.assertEqual(said(net, 'Bước 1 trượt'), 0)

    def test_a_limit_20_per_run_pause_and_each_line_once(self):
        self.start()
        big = grow(basic(), 25)
        n1, n2, n3 = Net(), Net(), Net()
        p1, e1 = self.sync(big, n1)
        self.sync(big, n2)
        self.sync(big, n3)
        self.assertTrue(e1 is None and 1 <= len(threaded(n1)) <= 20)
        self.assertTrue(len(p1) >= len(posts(n1)) - 1 and all(p >= 1.1 for p in p1))
        self.assertEqual([said(n1, mile(i + 1)) + said(n2, mile(i + 1)) for i in range(1, 26)], [1] * 25)    # also: only new lines, none twice
        self.assertEqual(n3.calls, [])

    def test_a_sending_written_first_unknown_not_resent(self):
        self.start()
        self.need()
        key, text = [x['key'] for x in self.lines(grow(basic(), 1)) if mile(2) in x['text']][0], lambda p: mile(2) in str(p.get('text'))
        table = next(Path(self.local).rglob('threads.json'))
        seen = []
        n = Net(fail=lambda m, p: 'net' if text(p) else None,
                hook=lambda m, p: seen.append(key in table.read_text(encoding='utf-8')) if text(p) else None)
        self.sync(grow(basic(), 1), n)
        self.assertEqual(seen, [True])
        n2 = Net()
        self.sync(grow(basic(), 1), n2)
        self.assertEqual(said(n2, mile(2)), 0)
        self.assertEqual(self.sy.counts(self.root)['unknown'], 1)

    def test_a_common_error_stops_and_next_run_resends(self):
        self.start()
        first = [True]

        def refuse(m, p):
            if m == 'chat.postMessage' and p.get('thread_ts') and first[0]:
                first[0] = False
                return 'invalid_auth'
        st = grow(basic(), 3)
        n1, n2 = Net(refuse), Net()
        self.sync(st, n1)
        self.assertEqual(threaded(n1), [])
        self.sync(st, n2)
        self.assertEqual([said(n1, mile(i + 1)) + said(n2, mile(i + 1)) for i in (1, 2, 3)], [1, 1, 1])

    def test_a_one_line_error_marks_failed_and_goes_on(self):
        self.start()
        st = grow(basic(), 3)
        n1, n2 = Net(lambda m, p: 'msg_too_long' if mile(3) in str(p.get('text')) else None), Net()
        self.assertIsNone(self.sync(st, n1)[1])
        self.assertEqual((said(n1, mile(2)), said(n1, mile(4))), (1, 1))
        self.sync(st, n2)
        self.assertEqual(n2.calls, [])
        self.assertEqual(self.sy.counts(self.root)['failed'], 1)

    def renewed(self, net):
        new = head_ts(net)
        self.assertEqual(len(new), 1)
        self.assertTrue(any('Luồng mới' in str(p['text']) and p['thread_ts'] == new[0] for p in threaded(net)))
        return new[0]

    def test_a_head_older_than_85_days_opens_a_new_thread(self):
        self.start()
        n84, n86 = Net(), Net()
        self.sync(grow(basic(), 1), n84, now='2027-03-11T13:59:00+07:00')
        self.assertEqual(heads(n84), [])
        self.sync(grow(basic(), 2), n86, now='2027-03-13T13:59:00+07:00')
        self.assertEqual([p['thread_ts'] for p in threaded(n86) if mile(3) in str(p['text'])], [self.renewed(n86)])

    def test_a_gone_thread_or_message_opens_new_thread(self):
        old = head_ts(self.start())[0]
        gone = Net(lambda m, p: 'thread_not_found' if m == 'chat.postMessage' and p.get('thread_ts') == old else None)
        self.assertIsNone(self.sync(grow(basic(), 2), gone)[1])
        new = self.renewed(gone)
        self.assertEqual([[p['thread_ts'] for p in threaded(gone) if mile(i + 1) in str(p['text'])] for i in (1, 2)], [[new], [new]])
        n2 = Net(lambda m, p: 'message_not_found' if m == 'chat.update' else None)
        self.sync(finish(basic()), n2)
        self.assertEqual(len(heads(n2)), 1)

    def test_a_first_enable_many_tasks_at_most_20_messages_a_run(self):
        self.need()
        jobs = [{'task': 'T%d' % i, 'name': 'việc %d' % i, 'story': dict(basic(), plan='T%d' % i)} for i in range(15)]
        opened = notes = 0
        for _ in range(6):
            n = Net()
            try:
                self.sy.sync(self.root, client(n), CH, copy.deepcopy(jobs), now=T % '13:59', pause=lambda s: None)
            except Exception as e:
                self.fail(repr(e))
            self.assertLessEqual(len(posts(n)), 20)
            opened, notes = opened + len(head_ts(n)), notes + said(n, START)
        self.assertEqual((opened, notes), (15, 15))

    def test_a_head_lost_on_the_net_is_not_posted_again(self):
        n1, n2 = Net(lambda m, p: 'net' if p.get('username') == 'Lead (AI)' and not p.get('thread_ts') else None), Net()
        self.sync(basic(), n1)
        self.sync(basic(), n2)
        self.need()
        self.assertEqual(heads(n2), [])
        self.assertGreaterEqual(self.sy.counts(self.root)['unknown'], 1)

    def test_a_status_claim_before_update_unknown_not_repeated_and_cap_no_new_head(self):
        old = head_ts(self.start())[0]
        table = next(Path(self.local).rglob('threads.json'))
        before, seen = table.read_text(encoding='utf-8'), []
        self.sync(finish(basic()), Net(fail=lambda m, p: 'net' if m == 'chat.update' else None, hook=lambda m, p: seen.append(table.read_text(encoding='utf-8')) if m == 'chat.update' else None))
        self.assertTrue(seen and seen[0] != before)
        n2 = Net()
        self.sync(finish(basic()), n2)
        self.assertEqual([c for c in n2.calls if c[0] == 'chat.update'], [])
        n3 = Net(lambda m, p: 'thread_not_found' if p.get('thread_ts') == old else None)
        self.sync(grow(finish(basic()), 3), n3, limit=1)
        self.assertEqual((head_ts(n3), len(posts(n3, ok=False)) <= 1), ([], True))

    def test_a_status_edited_in_place_when_text_changes(self):
        first = head_ts(self.start())[0]
        n1, n2 = Net(), Net()
        self.sync(finish(basic()), n1)
        self.assertEqual([(c[1]['channel'], c[1]['ts']) for c in n1.calls if c[0] == 'chat.update'], [(CH, first)])
        self.sync(finish(basic()), n2)
        self.assertEqual(n2.calls, [])


class Config(Base):
    def test_a_set_threads_on_off_file_when_off(self):
        slack_config.save(self.root, CH, USER)
        self.assertTrue(hasattr(slack_config, 'set_threads') and not slack_config.load(self.root).get('threads'))
        slack_config.set_threads(self.root, True)
        self.assertIs(slack_config.load(self.root).get('threads'), True)
        slack_config.set_threads(self.root, False)
        self.assertFalse(slack_config.load(self.root).get('threads'))
        self.assertEqual(json.loads(slack_config.config_path(self.root).read_text(encoding='utf-8')), {'channel': CH, 'user': USER})


class Sources(Base):
    def setUp(self):
        super().setUp()
        self.tasks, self.stories, self.reads, self.contract = {}, {}, [], None
        patches = [patch.object(tracking, 'overview', lambda root, *a, **k: {'projects': [{'path': 'D:/x', 'tasks': copy.deepcopy(list(self.tasks.values()))}]}),
                   patch.object(tracking_rounds, 'story', self.story)]
        if self.th is not None: patches.append(patch.object(self.th, 'contract_for', lambda root, plan, *a, **k: copy.deepcopy(self.contract) if plan in self.tasks else None))
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        slack_config.save(self.root, CH, USER)

    def story(self, root, plan, project_id=None, **k):
        self.reads.append(plan)
        if plan == 'BAD': raise LedgerError('ambiguous')
        if project_id != (self.tasks.get(plan) or {}).get('project_id'): return None      # like the real one: plan name and project; TASK-... finds nothing
        st = copy.deepcopy(self.stories.get(plan) or basic())
        st['plan'] = plan
        return st

    def task(self, tid, status, at, needs=(), **extra):
        self.tasks[tid] = {**extra, 'id': 'TASK-' + tid, 'plan': tid, 'project_id': 'p1', 'headline': 'việc ' + tid, 'root_status': status, 'last_update': {'at': at}, 'needs_user': [dict(n) for n in needs]}

    def go(self, now, n=None):
        n = n or Net()
        try:
            slack_turns.run_once(self.root, client(n), now=now)
        except Exception as e:
            self.fail('run_once raised ' + repr(e))
        return n


class Turns(Sources):
    def test_a_flag_on_bell_first_open_tasks_turn_line_no_mention(self):
        self.need()
        slack_config.set_threads(self.root, True)
        self.task('A', 'active', T % '13:00')
        self.task('B', 'accepted', '2026-12-15T07:00:00+07:00')
        self.stories['A'] = story(basic()['rounds'][0]['entries'], turn='ai')
        n1 = self.go(T % '13:59')
        self.assertEqual(len(heads(n1)), 1)
        self.assertNotIn('B', self.reads)
        self.assertEqual(said(n1, 'Luồng bắt đầu từ lúc bật'), 1)
        self.task('A', 'active', T % '14:05', [{'kind': 'approve', 'revision': 1}])
        self.contract = contract()
        self.stories['A'] = story(basic()['rounds'][0]['entries'] + [ms('review', '14:00', 'MQ')], turn='owner', since='14:05')
        n2 = self.go(T % '14:06')
        self.assertIn(IRK, {p.get('username') for p in threaded(n2)})
        self.assertNotIn('conversations.open', [c[0] for c in n2.calls])
        mine = [p for p in threaded(n2) if 'Tới lượt bạn' in str(p['text'])]
        self.assertEqual([p.get('username') for p in mine], ['Lead (AI)'])
        self.assertTrue(mine[0]['text'].startswith('<@'))
        self.assertEqual([p for p in posts(n2) if '<@' in str(p['text'])], mine)          # the only mention is that reminder
        n3 = self.go(T % '14:07')
        self.assertEqual([c for c in n3.calls if (c[1].get('thread_ts') or c[0] == 'chat.update') and not str(c[1].get('text', '')).startswith('OneCrew ·')], [])      # the board edit is not a thread line

    def test_a_manual_milestone_line_and_repairs_left(self):
        self.need()
        slack_config.set_threads(self.root, True)
        self.contract = {'assignment': {'roles': []}, 'milestones': [{'id': 'M2', 'verifier': {'type': 'owner-manual'}}]}
        self.task('A', 'active', T % '13:00', milestones=[{'id': 'M2', 'state': 'pending'}])
        self.stories['A'] = story(basic()['rounds'][0]['entries'][:1], turn='ai')
        self.go(T % '13:59')
        self.stories['A'] = basic()
        self.task('A', 'active', T % '14:05', milestones=[{'id': 'M2', 'state': 'passed'}], situation={'repairs': {'used': 1, 'max': 2, 'left': 1, 'milestone': 'M1'}})
        n = self.go(T % '14:06')
        self.assertEqual((said(n, 'Bạn đã ghi bước 2 đạt'), said(n, 'còn được sửa 1 lần')), (1, 1))

    def test_a_one_bad_story_spares_others(self):
        self.need()
        slack_config.set_threads(self.root, True)
        for t in 'A', 'BAD', 'C':
            self.task(t, 'active', T % '13:00', [{'kind': 'approve', 'revision': 1}])
        n = self.go(T % '13:59')
        self.assertTrue([c for c in n.calls if c[0] == 'conversations.open'])
        self.assertEqual([p['text'][:6] for p in heads(n)], ['việc A', 'việc C'])

    def test_a_cap_after_head_start_line_once(self):
        self.need()
        slack_config.set_threads(self.root, True)
        self.task('A', 'active', T % '13:00')
        self.go(T % '13:59', Net(lambda m, p: 'ratelimited' if p.get('thread_ts') else None))
        self.assertEqual(said(self.go(T % '14:00'), START), 1)
        self.assertEqual(said(self.go(T % '14:01'), START), 0)

    def test_a_stopped_turn_one_line_since_changes(self):
        self.need()
        slack_config.set_threads(self.root, True)
        self.task('A', 'active', T % '13:00')
        self.stories['A'] = story(turn='ai')
        self.go(T % '13:59')
        total = 0
        for at in '14:05', '14:10', '14:15':
            self.task('A', 'active', T % at, [{'kind': 'stopped', 'source': 'M1'}])
            self.stories['A'] = dict(story(since=at), sub='stopped')
            total += said(self.go(T % at), 'Tới lượt bạn')
        self.assertEqual(total, 1)


class OneRing(Sources):
    """Threads on: one need rings once, in its thread or else in one private message. test_a_*: a file of this machine must not silence the bell."""

    def ready(self):
        self.need()
        slack_config.set_threads(self.root, True)
        self.task('A', 'active', T % '13:00')
        self.go(T % '13:59')                # the first run happens with nothing waiting
        self.task('A', 'active', T % '14:05', [{'kind': 'approve', 'revision': 1}])

    @staticmethod
    def rings(*nets):
        return ['thread' if p.get('thread_ts') else 'private' for n in nets for p in posts(n)
                if (p.get('thread_ts') and '<@' in str(p['text'])) or p['channel'] == 'D12345678']

    def test_c_run_that_dies_right_after_the_thread_post_rings_once(self):
        self.ready()
        first, real = Net(), slack_send.post

        def post(client_, channel, text, **kw):
            ts = real(client_, channel, text, **kw)
            if kw.get('thread_ts') and '<@' in text: raise KeyboardInterrupt()      # dies with the message out and nothing recorded after it
            return ts
        with patch.object(slack_send, 'post', post), self.assertRaises(KeyboardInterrupt):
            slack_turns.run_once(self.root, client(first), now=T % '14:06')
        later = [self.go(T % '14:07'), self.go(T % '14:08')]
        self.assertEqual(self.rings(first, *later), ['thread'])

    def test_c_retry_is_only_for_a_need_that_has_not_reached_slack(self):
        for where in ('reminder', 'thread', 'edit_line'):
            with self.subTest(where=where):
                self.setUp()
                self.ready()

                def limited(m, p):
                    reminder = bool(p.get('thread_ts')) and '<@' in str(p.get('text'))
                    hit = reminder if where == 'reminder' else m == 'chat.postMessage' and not reminder and (where == 'thread' or bool(p.get('thread_ts')))
                    return 'ratelimited' if hit else None
                nets = [self.go(T % '14:06', Net(limited)), self.go(T % '14:07'), self.go(T % '14:08')]
                self.assertEqual(self.rings(*nets), ['thread'])

    def test_a_thread_table_that_is_a_folder_rings_in_private(self):
        self.ready()
        path = self.sy._path(self.root)
        path.unlink(missing_ok=True)
        path.mkdir()
        nets = [self.go(T % '14:06'), self.go(T % '14:07')]
        self.assertEqual(self.rings(*nets), ['private'])
        self.assertTrue(path.is_dir())

    def test_a_thread_table_that_cannot_be_written_rings_in_private(self):
        self.ready()

        def full(*a):
            raise OSError('disk')
        with patch.object(self.sy, '_save', full):
            nets = [self.go(T % '14:06'), self.go(T % '14:07')]
        self.assertEqual(self.rings(*nets), ['private'])

    def test_a_reminder_table_that_cannot_be_opened_rings_in_private_and_is_kept(self):
        self.ready()
        path = slack_turns._remind_path(self.root)
        path.parent.mkdir(parents=True, exist_ok=True)
        kept = b'{"other": {"task": "x", "ts": "1.000001"}}'
        path.write_bytes(kept)
        real = Path.read_text

        def read_text(this, *a, **k):
            if this.name == 'remind.json': raise PermissionError('locked')
            return real(this, *a, **k)
        with patch.object(Path, 'read_text', read_text):
            nets = [self.go(T % '14:06'), self.go(T % '14:07')]
        self.assertEqual((self.rings(*nets), path.read_bytes()), (['private'], kept))

    def test_a_gone_thread_that_cannot_be_forgotten_rings_in_private(self):
        self.ready()

        def cannot(*a):
            raise OSError('locked')
        gone = lambda m, p: 'thread_not_found' if p.get('thread_ts') and '<@' in str(p.get('text')) else None
        with patch.object(self.sy, 'forget', cannot):
            nets = [self.go(T % '14:06', Net(gone)), self.go(T % '14:07', Net(gone))]
        self.assertEqual(self.rings(*nets), ['private'])


class Cli(Sources):
    def setUp(self):
        super().setUp()
        self.task('A', 'active', T % '13:00')
        self.contract = contract()

    def main(self, *args, net=None):
        return quiet(lambda: slack_cli.main(['--state-root', self.root, *args], client=client(net) if net else None, store=Bomb()))

    def test_a_preview_threads_no_network_no_write(self):
        self.need()
        slack_config.set_threads(self.root, True)
        before = tree_bytes(self.root, self.local)
        n = Net()
        code, out = self.main('preview', '--threads', net=n)
        self.assertEqual((code, n.calls), (0, []))
        self.assertTrue('Bước 1 trượt' in out and IRK in out)
        self.assertNotRegex(out, r'LOIDUYETBIMAT|CAUHOIBIMAT|D:\\\\')
        self.assertEqual(tree_bytes(self.root, self.local), before)

    def test_a_failed_test_thread_turns_the_switch_off(self):
        self.need()
        slack_config.set_threads(self.root, True)
        code, _ = self.main('setup', '--threads', 'on', net=Net(lambda m, p: 'msg_too_long' if p.get('thread_ts') else None))
        self.assertTrue(code and slack_config.load(self.root).get('threads') is False)

    def test_a_threads_off_then_on_sends_nothing_back(self):
        self.need()
        slack_config.set_threads(self.root, True)
        self.go(T % '13:59')
        self.main('setup', '--threads', 'off', net=Net())
        self.stories['A'] = grow(basic(), 1)
        self.task('A', 'active', T % '14:05')
        self.assertEqual([c for c in self.go(T % '14:06').calls if c[1].get('thread_ts')], [])
        self.main('setup', '--threads', 'on', net=Net())
        self.task('A', 'active', T % '14:10')
        self.assertEqual(said(self.go(T % '14:11'), mile(2)), 0)

    def test_a_setup_threads_refused_in_ai_and_on_missing_scope(self):
        self.need()
        n = Net()
        with patch.object(ownership, 'in_ai_session', lambda: True):
            code, _ = self.main('setup', '--threads', 'on', net=n)
        self.assertTrue(code and not n.calls and not slack_config.load(self.root).get('threads'))
        code, out = self.main('setup', '--threads', 'on', net=Net(lambda m, p: 'missing_scope'))      # missing_scope: names the scope, stays off
        self.assertTrue(code and 'chat:write.customize' in out and not slack_config.load(self.root).get('threads'))

    def test_a_setup_threads_on_sends_test_thread_then_enables(self):
        self.need()
        n = Net()
        code, _ = self.main('setup', '--threads', 'on', net=n)
        self.assertEqual((code, len(heads(n)), len(threaded(n)), slack_config.load(self.root).get('threads')), (0, 1, 1, True))
