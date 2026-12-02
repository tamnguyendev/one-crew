"""TRAODOI (owner 1/12/2026: "toi muon lam b, va hay thiet ke theo huong sau nay co the quan ly cho ca codex va kiro, nhung uu tien thi làm truoc
cho claude"): the observe hook writes each exchange (what was given to a sub-agent and what it returned, messages sent to other or new sessions and
messages received from them) into the ledger as a source-neutral `hook.exchange` record, masked at write time and cut at 2000 characters; the
Sessions page of a picked session shows them from the ledger (a ledger copy too).

Black box at the hook entry point: fake Claude hook payloads go to session_observe.observe(event, key) on a temporary ledger. Two seams are
patched, nothing else: session_observe.accepted (the install key) and session_observe._binding (the session -> plan binding, which needs an
approved plan). So no plan is approved, no key file is written and no environment marker is touched. Stop imports the outbox. Pages come from the
tracking server on port 0, a session picked with session=<sha256 hex of its id>. Every text to look for ends in QTX (not hex)."""
import contextlib
import hashlib
import io
import json
import os
import re
import subprocess
import tempfile
import time
import unicodedata
import unittest
from pathlib import Path
from unittest.mock import patch

from onecrew.ledger import Ledger
from onecrew.v2 import plan as plans, session_observe, tracking_web
from tests.ngonngu_vi import keep_vietnamese
from tests.test_ui33_task_first import Served, milestone, plan_json

KEY = 'traodoi-test-key-' + 'k' * 24
KIND = 'hook.exchange'
PANEL = 'aria-label="Trao đổi"'
ITEM = re.compile(r'<li\b[^>]*\bdata-chieu="([a-z]+)"[^>]*>(.*?)</li>', re.S)
SECRETS = ('Hunter2secretPW', 'SECRETKEYabc123', 'SECRETghp456def', 'PEMSECRETLINE789', 'khachhang.secret', 'benhvien.example')
KEPT_PATH = 'C:' + '\\Users\\tester\\khach-hang-bimat\\ho-so.txt'     # the owner chose to keep file paths as written
MASKED_PROMPT = ('MASKCASE-QTX giao viec\npassword=Hunter2secretPW\nkey sk-ant-api03-SECRETKEYabc123 tiep\ntoken ghp_SECRETghp456def tiep\n'
                 '-----BEGIN RSA PRIVATE KEY-----\nPEMSECRETLINE789\n-----END RSA PRIVATE KEY-----\n'
                 'email khachhang.secret@benhvien.example het\npath ' + KEPT_PATH + ' het\nend')


class CopyServed(Served):
    """The page as a ledger copy serves it: comparison=False."""

    def __init__(self, state_root):
        self.server = tracking_web.make_server(state_root, interval=1.0, comparison=False)
        self.server.handle_error = lambda *a: None
        self.url = tracking_web.url_of(self.server)


def key(session):
    return hashlib.sha256(session.encode()).hexdigest()


def notification(call, agent, summary, result=None):
    return (f'<task-notification>\n<task-id>{agent}</task-id>\n<tool-use-id>{call}</tool-use-id>\n<status>completed</status>\n'
            f'<summary>{summary}</summary>\n' + (f'<result>{result}</result>\n' if result else '') + '</task-notification>')


class TestTraoDoi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        base = Path(temp.name)
        env = patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': str(base / 'profile'), 'LOCALAPPDATA': str(base / 'local'), 'APPDATA': str(base / 'roaming')})
        env.start()
        cls.addClassCleanup(env.stop)
        cls.state = base / 'state'
        root = base / 'project'
        root.mkdir()
        git = lambda *a: subprocess.run(['git', '-C', str(root), *a], check=True, capture_output=True)
        git('init', '-q'); git('config', 'user.name', 'T'); git('config', 'user.email', 't@localhost')
        (root / 'a.txt').write_text('one\n', encoding='utf-8'); git('add', '.'); git('commit', '-q', '-m', 'base')
        cls.ledger = Ledger(root, cls.state)
        with contextlib.redirect_stderr(io.StringIO()):
            plans.propose(cls.ledger, 'PLAN', plan_json([milestone()]), 'claude', workflow=True)
        with cls.ledger.transaction() as conn:
            made = plans.derive(cls.ledger, conn, 'PLAN')
        cls.task = made['task_id']
        target = {'project': cls.ledger.project_path, 'state_root': os.path.normcase(str(cls.state.resolve())), 'plan': made['name'],
                  'anchor': made['anchor'], 'task': made['task_id'], 'revision': 1}
        for seam in (patch.object(session_observe, 'accepted', session_observe.key_id),
                     patch.object(session_observe, '_binding', lambda event, session: target)):
            seam.start()
            cls.addClassCleanup(seam.stop)
        cls.feed_main()
        cls.feed_cap()
        cls.feed_other()
        with cls.ledger.transaction(write=True) as conn:          # a session recorded before this feature: hook.observed rows only
            for i, kind in enumerate(('session_start', 'tool_call', 'turn_end')):
                plans.emit(cls.ledger, conn, cls.task, 'hook.observed', {'observation': kind, 'session': 'sess-old', 'hook': 'PreToolUse',
                                                                          'recorded_at': f'2026-11-19T09:0{i}:00+00:00'})
        keep_vietnamese(cls.state)
        cls.server = Served(cls.state)
        cls.server.__enter__()
        cls.addClassCleanup(cls.server.__exit__, None, None, None)
        cls.index = '/sessions?plan=PLAN&project_id=' + cls.ledger.project_id
        cls.main, cls.cap, cls.old, cls.other = (cls.index + '&session=' + key(s) for s in ('sess-main', 'sess-cap', 'sess-old', 'sess-other'))

    @staticmethod
    def hook(session, name, **fields):
        session_observe.observe(dict({'hook_event_name': name, 'session_id': session, 'cwd': os.getcwd()}, **fields), KEY)

    @classmethod
    def tool(cls, session, tool, call, inputs, response=None):
        cls.hook(session, 'PreToolUse', tool_name=tool, tool_use_id=call, tool_input=inputs)
        cls.hook(session, 'PostToolUse', tool_name=tool, tool_use_id=call, tool_input=inputs, tool_response=response)

    @classmethod
    def feed_main(cls):
        s, hook, tool = 'sess-main', cls.hook, cls.tool
        hook(s, 'SessionStart', source='startup')
        hook(s, 'UserPromptSubmit', prompt='Loi chu go OWNERWORDS-PLAIN lam tiep')
        # a foreground sub-agent: its reply comes by SubagentStop and again in PostToolUse (one item on the page)
        sync = {'description': 'Mo ta dong bo', 'subagent_type': 'general-purpose', 'prompt': 'GIAO-SYNC-QTX lam viec dong bo'}
        hook(s, 'PreToolUse', tool_name='Agent', tool_use_id='tu-sync', tool_input=sync)
        hook(s, 'SubagentStart', agent_id='a-sync', agent_type='general-purpose')
        hook(s, 'SubagentStop', agent_id='a-sync', agent_type='general-purpose', last_assistant_message='TRA-SYNC-QTX xong viec')
        hook(s, 'PostToolUse', tool_name='Agent', tool_use_id='tu-sync', tool_input=sync,
             tool_response={'status': 'completed', 'agentId': 'a-sync', 'content': [{'type': 'text', 'text': 'TRA-SYNC-QTX xong viec'}]})
        tool(s, 'SendMessage', 'tu-send', {'to': 'local_peer01', 'summary': 'Bao tien do', 'message': 'GUI-PEER-QTX tin gui phien khac'},
             {'success': True, 'message': 'SENT-ACK-QTX'})
        tool(s, 'mcp__ccd_session__start_session', 'tu-start', {'title': 'Phien moi kiem', 'prompt': 'GUI-MOI-QTX loi mo phien moi'},
             'STARTED-ACK-QTX local_new01')
        hook(s, 'UserPromptSubmit', prompt='<cross-session-message from="local_peer01" from-name="phien-ban-kiem">\nNHAN-PEER-QTX tin tu phien khac\n'
                                           '</cross-session-message>')
        # two background sub-agents: A launched first, B finishes first; A's reply comes twice (SubagentStop, then the notification)
        for name in ('A', 'B'):
            inputs = {'description': f'Viec nen {name}', 'subagent_type': 'Explore', 'prompt': f'GIAO-BG{name}-QTX', 'run_in_background': True}
            tool(s, 'Agent', f'tu-bg{name}', inputs, {'status': 'async_launched', 'agentId': f'a-bg{name}', 'prompt': f'GIAO-BG{name}-QTX'})
        hook(s, 'UserPromptSubmit', prompt=notification('tu-bgB', 'a-bgB', 'Agent "Viec nen B" completed', 'TRA-BGB-QTX ket qua B'))
        hook(s, 'SubagentStop', agent_id='a-bgA', agent_type='Explore', last_assistant_message='TRA-BGA-QTX ket qua A')
        hook(s, 'UserPromptSubmit', prompt=notification('tu-bgA', 'a-bgA', 'Agent "Viec nen A" completed', 'TRA-BGA-QTX ket qua A'))
        # secrets in a prompt; one long message
        hook(s, 'PreToolUse', tool_name='Agent', tool_use_id='tu-mask', tool_input={'description': 'Viec che', 'prompt': MASKED_PROMPT})
        hook(s, 'PreToolUse', tool_name='SendMessage', tool_use_id='tu-cut',
             tool_input={'to': 'local_peer01', 'summary': 'Tin dai', 'message': 'q' * 2000 + 'Z' * 500})
        hook(s, 'Stop')

    @classmethod
    def feed_cap(cls):
        cls.hook('sess-cap', 'SessionStart', source='startup')
        for n in range(1, 251):
            cls.hook('sess-cap', 'PreToolUse', tool_name='SendMessage', tool_use_id=f'tu-cap-{n}',
                     tool_input={'to': 'local_peer01', 'summary': f'Tin {n}', 'message': f'CAPMSG-{n:03d}-QTX'})
        cls.hook('sess-cap', 'Stop')

    @classmethod
    def feed_other(cls):
        """A secret that straddles the 2000th character, the app's send_message, a sub-agent's own message and a notification without a result."""
        s, hook = 'sess-other', cls.hook
        hook(s, 'SessionStart', source='startup')
        hook(s, 'PreToolUse', tool_name='mcp__ccd_session_mgmt__send_message', tool_use_id='tu-app',
             tool_input={'session_id': 'local_peer02', 'message': 'APPSEND-QTX ' + 'y' * 1980 + ' ghp_' + 'STRADDLE' * 5})
        hook(s, 'PreToolUse', tool_name='SendMessage', tool_use_id='tu-up', agent_id='a-nested', agent_type='Explore',
             tool_input={'to': 'main', 'content': 'UPWARD-QTX khach.rieng@benhvien.example'})
        hook(s, 'UserPromptSubmit', prompt=notification('tu-shell', 'b-shell', 'Background command "Chay thu" completed SHELLNOTE-QTX'))
        hook(s, 'Stop')

    # ---- helpers -------------------------------------------------------------------------------------------------------------------------------
    def page(self, path, server=None):
        status, body = (server or self.server).get(path)
        self.assertEqual(status, 200, body[:300])
        return body.decode('utf-8')

    def panel(self, html):
        self.assertTrue(PANEL in html, 'the Sessions page of a picked session has no "Trao đổi" panel')
        at = html.index(PANEL)
        return html[html.rindex('<section', 0, at):html.index('</section>', at)]

    def items(self, panel):
        return [(m[1], m[2]) for m in ITEM.finditer(panel)]

    def item(self, items, marker):
        found = [(kind, body) for kind, body in items if marker in body]
        self.assertEqual(len(found), 1, f'{marker}: {len(found)} items hold it')
        return found[0]

    def events(self, kind=None):
        with self.ledger.transaction() as conn:
            rows = conn.execute('SELECT seq, kind, payload FROM events ORDER BY seq').fetchall()
        return [(r['seq'], r['kind'], json.loads(r['payload'])) for r in rows if kind is None or r['kind'] == kind]

    def exchanges(self, session):
        return [p for _, _, p in self.events(KIND) if p.get('session') == session]

    # ---- new behaviour -------------------------------------------------------------------------------------------------------------------------
    def test_exchange_records_are_source_neutral(self):
        records = self.exchanges('sess-main')
        self.assertTrue(records, 'no hook.exchange record was written for the session')
        for r in records:
            with self.subTest(direction=r.get('direction'), text=str(r.get('text'))[:40]):
                self.assertEqual((r.get('schema'), r.get('source')), (1, 'claude'))
                self.assertIn(r.get('direction'), ('delegate', 'return', 'send', 'receive', 'internal'))
                for side in ('from', 'to'):
                    self.assertIsInstance(r.get(side), dict)
                    self.assertEqual(sorted(r[side]), ['id', 'name', 'role'])
                    self.assertIn(r[side]['role'], ('lead', 'subagent', 'session', 'new_session'))
                self.assertTrue(isinstance(r.get('keys'), list) and r['keys'] and all(isinstance(k, str) and k for k in r['keys']))
                self.assertIsInstance(r.get('observed_at'), str)
                self.assertTrue(isinstance(r.get('text'), str) and len(r['text']) <= 2000)
                self.assertTrue(r.get('cut_from') is None or type(r.get('cut_from')) is int)
                self.assertFalse({'tool', 'tool_use_id', 'agent_id', 'agent_type', 'hook', 'observation'} & set(r), 'host names belong under "host"')
        cut, = [r for r in records if r.get('text', '').startswith('qqq')]
        self.assertEqual((cut['text'], cut['cut_from']), ('q' * 2000, 2500))
        self.assertEqual(len(self.exchanges('sess-cap')), 250, 'every message is written; only the page keeps the newest 200')

    def test_four_kinds_with_direction_in_time_order(self):
        panel = self.panel(self.page(self.main))
        items = self.items(panel)
        expected = [('GIAO-SYNC-QTX', 'giao'), ('TRA-SYNC-QTX', 'tra'), ('GUI-PEER-QTX', 'gui'), ('GUI-MOI-QTX', 'gui'), ('NHAN-PEER-QTX', 'nhan')]
        for marker, kind in expected:
            self.assertEqual(self.item(items, marker)[0], kind, marker)
        places = [panel.index(marker) for marker, _ in expected]
        self.assertEqual(places, sorted(places), 'items are not in time order')
        self.assertIn('phiên mới', self.item(items, 'GUI-MOI-QTX')[1])
        self.assertIn('phien-ban-kiem', self.item(items, 'NHAN-PEER-QTX')[1])
        self.assertIn('Mo ta dong bo', self.item(items, 'TRA-SYNC-QTX')[1])
        self.assertFalse('SENT-ACK-QTX' in panel or 'STARTED-ACK-QTX' in panel, 'the result of SendMessage or start_session is shown')

    def test_background_results_matched_and_shown_once(self):
        panel = self.panel(self.page(self.main))
        items = self.items(panel)
        self.assertEqual(self.item(items, 'GIAO-BGA-QTX')[0], 'giao')
        self.assertEqual(self.item(items, 'GIAO-BGB-QTX')[0], 'giao')
        kind_a, body_a = self.item(items, 'TRA-BGA-QTX')
        kind_b, body_b = self.item(items, 'TRA-BGB-QTX')
        self.assertEqual((kind_a, kind_b), ('tra', 'tra'))
        self.assertIn('Viec nen A', body_a); self.assertNotIn('TRA-BGB', body_a)
        self.assertIn('Viec nen B', body_b); self.assertNotIn('TRA-BGA', body_b)
        self.assertLess(panel.index('TRA-BGB-QTX'), panel.index('TRA-BGA-QTX'))

    def test_messages_from_the_app_are_exchanges_not_owner_words(self):
        records = self.exchanges('sess-main')
        directions = {r.get('direction') for r in records if 'NHAN-PEER-QTX' in str(r.get('text'))}
        self.assertEqual(directions, {'receive'})
        prompts = [p.get('text') or '' for _, _, p in self.events('hook.observed') if p.get('observation') == 'owner_prompt']
        for marker in ('NHAN-PEER-QTX', 'TRA-BGB-QTX', 'TRA-BGA-QTX', 'SHELLNOTE-QTX'):
            self.assertFalse(any(marker in t for t in prompts), f'{marker} is recorded as words typed in the session')
        self.assertTrue(any('OWNERWORDS-PLAIN' in t for t in prompts), 'a plain prompt is still recorded as before')

    def test_secrets_masked_before_the_ledger(self):
        records = [r for r in self.exchanges('sess-main') if 'MASKCASE-QTX' in str(r.get('text'))]
        self.assertEqual(len(records), 1, 'the prompt with secrets is not recorded as one exchange')
        self.assertTrue('[withheld]' in records[0]['text'] or '[đã che' in records[0]['text'], records[0]['text'][:300])
        stored = json.dumps([p for _, _, p in self.events()], ensure_ascii=False)
        files = ''.join(p.read_bytes().decode('utf-8', 'replace') for p in self.state.rglob('*')
                        if p.is_file() and p.suffix in ('.jsonl', '.batch', '.rejected'))
        html = self.page(self.main)
        for secret in SECRETS:
            with self.subTest(secret=secret):
                self.assertFalse(secret in stored, 'in the ledger')
                self.assertFalse(secret in files, 'in the outbox')
                self.assertFalse(secret in html, 'on the page')
        self.assertIn(KEPT_PATH, records[0]['text'], 'the file path is not kept verbatim in the record')
        self.assertIn(KEPT_PATH, html, 'the file path is not shown verbatim on the page')

    def test_long_item_cut_at_2000_with_note(self):
        html = self.page(self.main)
        kind, body = self.item(self.items(self.panel(html)), 'q' * 2000)
        self.assertEqual(kind, 'gui')
        self.assertNotIn('q' * 2001, body)
        self.assertFalse('qZ' in html or 'ZZZ' in html, 'a character after the first 2000 is on the page')
        self.assertIn('đã cắt, còn 500 ký tự', body)

    def test_at_most_200_items_newest_kept(self):
        panel = self.panel(self.page(self.cap))
        self.assertEqual(len(self.items(panel)), 200)
        for marker in ('CAPMSG-051-QTX', 'CAPMSG-250-QTX'):
            self.assertIn(marker, panel)
        for marker in ('CAPMSG-001-QTX', 'CAPMSG-050-QTX'):
            self.assertNotIn(marker, panel)
        self.assertLess(panel.index('CAPMSG-051-QTX'), panel.index('CAPMSG-250-QTX'))

    def test_content_labelled_recorded_by_claude_unverified(self):
        self.assertIn('Claude ghi lại, chưa xác thực', self.panel(self.page(self.main)))

    def test_ledger_copy_shows_the_exchanges(self):
        with CopyServed(self.state) as copy:
            panel = self.panel(self.page(self.main, copy))
        self.assertEqual(self.item(self.items(panel), 'GIAO-SYNC-QTX')[0], 'giao')

    def test_masked_whole_before_the_cut_and_other_messages(self):
        records = self.exchanges('sess-other')
        app, = [r for r in records if r['text'].startswith('APPSEND-QTX')]
        self.assertEqual((app['direction'], app['to']['id'], len(app['text']), app['cut_from']), ('send', 'local_peer02', 2000, 2003))
        self.assertFalse('ghp_' in app['text'] or 'STRADDLE' in app['text'], 'part of a key is left at the cut')
        up, = [r for r in records if r['text'].startswith('UPWARD-QTX')]
        self.assertEqual((up['from']['role'], up['from']['id'], up['to']['role']), ('subagent', 'a-nested', 'lead'))
        self.assertNotIn('khach.rieng', json.dumps(records, ensure_ascii=False))
        # blank space and a byte-order mark before the tag: still the app's message; behind a <system-reminder> it stays the owner's words
        peer = '<cross-session-message from="local_peer03">{}</cross-session-message>'
        self.hook('sess-wrap', 'UserPromptSubmit', prompt=chr(0xFEFF) + ' \r\n' + peer.format('BOMPEER-QTX'))
        self.hook('sess-wrap', 'UserPromptSubmit', prompt='<system-reminder>x</system-reminder>\n' + peer.format('BEHIND-QTX'))
        self.hook('sess-wrap', 'Stop')
        self.assertEqual([(r['direction'], r['text']) for r in self.exchanges('sess-wrap')], [('receive', 'BOMPEER-QTX')])
        owner = [p['text'] for _, _, p in self.events('hook.observed') if p.get('session') == 'sess-wrap' and p.get('observation') == 'owner_prompt']
        self.assertTrue(len(owner) == 1 and 'BEHIND-QTX' in owner[0], owner)
        kind, body = self.item(self.items(self.panel(self.page(self.other))), 'SHELLNOTE-QTX')
        self.assertEqual(kind, 'tra')
        self.assertIn('Tác vụ nền', body)

    def test_long_unbroken_text_is_written_fast_and_masked(self):
        token = 'ghp_' + 'LONGSECRET' * 4
        made = lambda size: 'a.' * 500 + token + '.' + 'a.' * ((size - 1045) // 2) + '＠'      # the worst shape: one run without a space

        def written(size, run):
            started = time.perf_counter()
            self.hook('sess-long', 'PreToolUse', tool_name='SendMessage', tool_use_id=f'tu-long-{size}-{run}',
                      tool_input={'to': 'local_peer01', 'message': made(size)})
            return time.perf_counter() - started

        # RELATIVE, so a busy machine does not decide it: ten times the text must not cost much more (a whole-text mask costs about 100 times)
        t40, t400 = (min(written(size, run) for run in (1, 2)) for size in (40000, 400000))
        self.hook('sess-long', 'Stop')
        taken = f't40 = {t40:.2f} s, t400 = {t400:.2f} s'
        self.assertLess(t400, 3 * t40 + 0.5, taken)
        # a safety net only: it does NOT prove the hook's limit of 10 seconds
        self.assertLess(t400, 30.0, taken)
        records = self.exchanges('sess-long')
        self.assertEqual(len(records), 4)
        for record, size in zip(records, (40000, 40000, 400000, 400000)):
            self.assertFalse('LONGSECRET' in record['text'], 'a key in the first 2000 characters is not masked')
            self.assertTrue(record['text'].startswith('a.a.') and '[withheld]' in record['text'], record['text'][990:1030])
            self.assertTrue(len(record['text']) <= 2000)
            self.assertTrue(len(made(size)) - 100 < record['cut_from'] <= len(made(size)), record['cut_from'])

    def test_a_secret_at_the_edge_of_the_masked_window_is_not_kept(self):
        # the window ends inside an address, which then no longer looks like one; masking shrank the head, which must not bring it into view
        key_run = ('ghp_' + 'A' * 96 + ' ') * 30                             # 3030 characters that mask down to a few hundred
        text = key_run + 'x' * (4000 - len(key_run) - 21) + ' edge.person@benhvien.example va tiep'
        self.hook('sess-edge', 'PreToolUse', tool_name='SendMessage', tool_use_id='tu-edge', tool_input={'to': 'local_peer01', 'message': text})
        self.hook('sess-edge', 'Stop')
        record, = self.exchanges('sess-edge')
        self.assertFalse('edge.person' in record['text'], 'a part of an address split by the window is kept')
        self.assertTrue(record['cut_from'] and record['cut_from'] > len(record['text']))

    def test_vietnamese_password_masked(self):
        said = ('VNPASS-QTX mật khẩu: Abc123xyz\nmat khau=Abc123xyz\nMật Khẩu : "Abc123xyz"\n**Mật khẩu**: Abc123xyz\nmatkhau=Abc123xyz\n'
                'mật khẩu:\n  Abc123xyz\n\nmat khau: Zz*9`q"7Abc123xyz\nnhớ đổi mật khẩu định kỳ')
        self.hook('sess-pass', 'PreToolUse', tool_name='SendMessage', tool_use_id='tu-pass', tool_input={'to': 'local_peer01', 'message': said})
        self.hook('sess-pass', 'Stop')
        record, = self.exchanges('sess-pass')
        self.assertFalse('Abc123xyz' in record['text'], record['text'])
        self.assertEqual(record['text'].count('[withheld]'), 7, record['text'])
        self.assertFalse('Zz*9' in record['text'], record['text'])
        self.assertIn('nhớ đổi mật khẩu định kỳ', record['text'])

    def test_quoted_password_masked_whatever_the_escaping(self):
        said = ['mật khẩu: "ab\\"LEAK"', "mat khau='x\\'LEAK2'", 'mật khẩu: "ab""LEAK3" xong', 'mat khau: "ab`"LEAK4"',
                'mật khẩu: "ab\ncd LEAK5"', '{\\"matkhau\\": \\"ab LEAK6\\"}', 'mật khẩu: “ab LEAK7”', 'mat khau:\n\n```\nLEAK8\n```',
                'mật khẩu: "ab LEAK9', 'mật khẩu:\n```text\nLEAK22\n```']
        for n, text in enumerate(said):
            self.hook('sess-quote', 'PreToolUse', tool_name='SendMessage', tool_use_id=f'tu-quote-{n}',
                      tool_input={'to': 'local_peer01', 'message': f'QUOTE{n}-QTX {text}'})
        stored = lambda: ''.join(p.read_bytes().decode('utf-8', 'replace') for p in self.state.rglob('*')
                                 if p.is_file() and p.suffix in ('.jsonl', '.batch', '.rejected'))
        self.assertFalse('LEAK' in stored(), 'in the outbox')
        self.hook('sess-quote', 'Stop')
        records = self.exchanges('sess-quote')
        self.assertEqual(len(records), len(said))
        self.assertEqual([r['text'] for r in records if 'LEAK' in r['text']], [])
        self.assertFalse('LEAK' in json.dumps([p for _, _, p in self.events()], ensure_ascii=False), 'in the ledger')
        panel = self.panel(self.page(self.index + '&session=' + key('sess-quote')))
        self.assertEqual(len(self.items(panel)), len(said))
        self.assertFalse('LEAK' in panel, 'on the page')

    def test_quoted_english_credential_leaves_no_part(self):
        said = ['password="ab""LEAK7"', "api_key='x''LEAK8'", 'token = "ab`" cd LEAK9"',
                # the value lines below the name: in a ``` block (with or without a language), after blank lines
                'password:\n```\nLEAK21\n```', 'secret:\n```text\nLEAK23\n```', 'token:\n\n"x\\"LEAK25"', 'token:\n\nBearer LEAK27abcdef']
        for n, text in enumerate(said):
            self.hook('sess-english', 'PreToolUse', tool_name='SendMessage', tool_use_id=f'tu-en-{n}',
                      tool_input={'to': 'local_peer01', 'message': f'ENQUOTE{n}-QTX {text}\n\nhet'})
        stored = lambda: ''.join(p.read_bytes().decode('utf-8', 'replace') for p in self.state.rglob('*')
                                 if p.is_file() and p.suffix in ('.jsonl', '.batch', '.rejected'))
        self.assertFalse('LEAK' in stored(), 'in the outbox')
        self.hook('sess-english', 'Stop')
        records = self.exchanges('sess-english')
        self.assertEqual(len(records), len(said))
        self.assertEqual([r['text'] for r in records if 'LEAK' in r['text'] or '[withheld]' not in r['text'] or not r['text'].endswith('\nhet')], [])
        self.assertFalse('LEAK' in json.dumps([p for _, _, p in self.events()], ensure_ascii=False), 'in the ledger')
        self.assertFalse('LEAK' in self.panel(self.page(self.index + '&session=' + key('sess-english'))), 'on the page')

    def withheld(self, session, said):
        """Each text of `said` as one message: no LEAK in the outbox, the records, the ledger or the page; what follows a blank line stays."""
        for n, text in enumerate(said):
            self.hook(session, 'PreToolUse', tool_name='SendMessage', tool_use_id=f'{session}-{n}',
                      tool_input={'to': 'local_peer01', 'message': f'HOLE{n}-QTX {text}\n\nhet'})
        files = ''.join(p.read_bytes().decode('utf-8', 'replace') for p in self.state.rglob('*') if p.is_file() and p.suffix in ('.jsonl', '.batch'))
        self.assertFalse('LEAK' in files, 'in the outbox')
        self.hook(session, 'Stop')
        records = self.exchanges(session)
        self.assertEqual(len(records), len(said))
        self.assertEqual([r['text'] for r in records if 'LEAK' in r['text'] or '[withheld]' not in r['text'] or not r['text'].endswith('\nhet')], [])
        self.assertFalse('LEAK' in json.dumps([p for _, _, p in self.events()], ensure_ascii=False), 'in the ledger')
        self.assertFalse('LEAK' in self.panel(self.page(self.index + '&session=' + key(session))), 'on the page')

    def test_a_curly_quoted_value_over_lines(self):
        self.withheld('sess-curly', ['password: “ab\ncd LEAK1”', 'mật khẩu: “ab\ncd LEAK2”', 'mat khau: «ab\ncd LEAK13»'])

    def test_a_tilde_block_and_a_yaml_block(self):
        self.withheld('sess-block', ['password:\n~~~\nLEAK3\n~~~', 'password: |\n  LEAK4\n  LEAK5', 'password: >-\n  LEAK6',
                                     'mật khẩu: |\n  LEAK11\n\n  LEAK14'])

    def test_words_between_the_vietnamese_name_and_the_colon(self):
        self.withheld('sess-words', ['Mật khẩu mới: LEAK7', 'mật khẩu admin = LEAK8', 'mật mã: LEAK9', 'mat ma: LEAK12', 'mật khẩu của tôi là: LEAK39',
                                     # on a line below, behind a list or quote mark: the whole line goes, under either language
                                     'mật khẩu:\n- LEAK36', 'mật khẩu:\n> LEAK37', 'mật khẩu:\n1. LEAK38', 'password:\n- LEAK41',
                                     # lines below: all of them up to the next blank line
                                     'password:\n- "ab\ncd LEAK42"', 'mật khẩu:\n- a\n- LEAK43', 'token:\n  x\n  LEAK44\n\nnext: ok',
                                     # plural and spaced names, no-break spaces, ':=' and '=>', suffixes, a list broken by blank lines, a long name
                                     'Passwords:\n- LEAK50\n- LEAK51', 'tokens: LEAK52', 'secrets: "LEAK53"', 'API key: "LEAK54"',
                                     'Secret access key: "LEAK55"', 'Password for admin: "LEAK56"', 'Private key:\nLEAK57',
                                     'mật khẩu:\u00a0LEAK58', 'mật\u00a0khẩu: LEAK59', 'password:\u00a0"ab LEAK60"', "'password' => 'LEAK61'",
                                     'password := "LEAK62"', 'mat_khau_admin: "LEAK63"', 'matkhau1=LEAK64', 'Mật khẩu:\n\n- LEAK65\n\n- LEAK66',
                                     'Mật khẩu đăng nhập hệ thống HIS của khoa nội: "LEAK67"'])
        self.assertTrue(any('\n\nnext: ok\n\nhet' in r['text'] for r in self.exchanges('sess-words')), 'what follows the blank line is gone')

    def test_a_decomposed_vietnamese_name(self):
        said = unicodedata.normalize('NFD', 'mật khẩu: LEAK10')
        self.assertNotEqual(said, unicodedata.normalize('NFC', said))
        self.withheld('sess-nfd', [said])

    def test_a_doubled_or_open_quote_goes_to_the_closing_one_or_the_blank_line(self):
        # the rest of the line after a closing quote may hold a quote that opens another value: it goes to its closing quote, or (none) to the
        # next blank line or the end of the text
        self.withheld('sess-open', ['password: "ab""\nLEAK1', 'mật khẩu: "ab""\ncd LEAK2"', 'password: "ab""LEAK3"', "api_key='ab''\nLEAK4'",
                                    'token: `ab``\nLEAK5`', 'secret: "ab"" cd\nLEAK6', 'mat khau: "ab""\nLEAK7 va tiep', 'password: "x" y "z\nLEAK8'])
        for text, rest in (('password: "ab""\nLEAK', ''), ('password: "a" ok "b" fine\nnext line "q"', '\nnext line "q"'),
                           ('password: “ab”“\nLEAK', ''), ('password: “a” ok “b” fine\nnext line “q”', '\nnext line “q”'),
                           ('password: “ab”“cd\nLEAK\n\nhet', '\n\nhet')):
            self.assertEqual(session_observe._masked(text)[0], 'password: [withheld]' + rest)
        self.withheld('sess-open-curly', ['mật khẩu: “ab”“\nLEAK1', 'password: ‘ab’‘\nLEAK2', 'password: “ab”“cd\nLEAK3', 'mật khẩu: “ab”“cd\nef LEAK4”'])

    # The probe of the coordinator and the forms of the reviews: each text holds a LEAK that _masked must not leave, the way it is written
    # (D9 promised more than 80 forms, checked by machine).
    LEAKING = [
        'mật khẩu: "ab\\"LEAK1"', "mat khau='x\\'LEAK2'", 'mật khẩu: “abc LEAK3”', 'mật khẩu:\n\nLEAK5', 'password="ab\\"LEAK6"',
        'password="ab""LEAK7"', "password='ab\\'LEAK8'", 'password=`ab\\`LEAK9`', 'password=LEAK11', '"password": "LEAK12"', 'token=LEAK13',
        'secret: "LEAK14"', 'api_key="LEAK15"', 'PASSWORD = "ab\\"LEAK16"', 'Authorization: Bearer LEAK17abcdefghijklmnop', 'pwd=LEAK18',
        'passwd: "LEAK19"', '{"password":"ab\\"LEAK20"}', 'password:\n```\nLEAK21\n```', 'mật khẩu:\n```\nLEAK22\n```', "api_key='x''LEAK23'",
        'token: `ab cd LEAK24`', 'password: “ab\ncd LEAK25”', 'mật khẩu: “ab\ncd LEAK26”', 'password:\n~~~\nLEAK27\n~~~',
        'password: |\n  LEAK28\n  LEAK29', 'password: >-\n  LEAK30', 'Mật khẩu mới: LEAK31', 'mật khẩu admin = LEAK32', 'mật mã: LEAK33',
        unicodedata.normalize('NFD', 'mật khẩu: LEAK34'), 'secret: |\n  LEAK35\nnext: ok', 'mật khẩu:\n- LEAK36', 'mật khẩu:\n> LEAK37',
        'mật khẩu:\n1. LEAK38', 'mật khẩu của tôi là: LEAK39', 'mật' + chr(0xA0) + 'khẩu: LEAK40', 'password:\n- LEAK41',
        'password:\n- "ab\ncd LEAK42"', 'mật khẩu:\n- a\n- LEAK43', 'token:\n  x\n  LEAK44\n\nnext: ok', 'Passwords:\n- LEAK50\n- LEAK51',
        'tokens: LEAK52', 'secrets: "LEAK53"', 'API key: "LEAK54"', 'Secret access key: "LEAK55"', 'Password for admin: "LEAK56"',
        'Private key:\nLEAK57', 'mật khẩu:' + chr(0xA0) + 'LEAK58', 'mật' + chr(0xA0) + 'khẩu: LEAK59', 'password:' + chr(0xA0) + '"ab LEAK60"',
        "'password' => 'LEAK61'", 'password := "LEAK62"', 'mat_khau_admin: "LEAK63"', 'matkhau1=LEAK64', 'Mật khẩu:\n\n- LEAK65\n\n- LEAK66',
        'Mật khẩu đăng nhập hệ thống HIS của khoa nội: "LEAK67"', 'mật khẩu: -----BEGIN PRIVATE KEY-----\nLEAK68\n-----END PRIVATE KEY-----',
        'password=-----BEGIN RSA PRIVATE KEY-----\nLEAK69\n-----END RSA PRIVATE KEY-----', 'token: ghp_LEAK70abc',
        'lien he nguyễn.LEAK71@benhvien.vn nhe', 'khoa gho_LEAK72abcdef0123', 'dung sk-proj-LEAK73abcdefghij0123456789 nhe',
        'mật khẩu: -----BEGIN CERTIFICATE-----\nLEAK74\n-----END CERTIFICATE-----', 'Authorization: Bearer LEAK80abc', 'token: Basic LEAK81xyz',
        'khoa AKIALEAK82ABCDEFGHIJ', 'xoxb-LEAK83-abc', 'AIzaLEAK84abcdefghijklmnopqrstuvwxyz0123', "o'LEAK85@x.com", 'a/LEAK86@x.com',
        'alice@example.xn--LEAK87p1ai', 'bob@mail.co.LEAK88uk', 'c@sub-1.LEAK89.example.com', 'd@[10.0.0.LEAK90]',
        # a doubled or open quote after the value: it goes to its closing quote, or to the next blank line or the end of the text
        'password: "ab""\nLEAK91', 'mật khẩu: "ab""\ncd LEAK92"', 'password: "ab""LEAK93"', "api_key='ab''\nLEAK94'", 'token: `ab``\nLEAK95`',
        'secret: "ab"" cd\nLEAK96\n\nhet', 'password: "x" y "z\nLEAK97\n\nhet', 'mat khau: "a" b "c" d "e\nLEAK98',
        # the same with curly and angle quotes: the opening quote met again after the closing one opens another value
        'mật khẩu: “ab”“\nLEAK109', 'password: ‘ab’‘\nLEAK110', 'password: “ab”“cd\nLEAK111\n\nhet', 'mật khẩu: «ab»«\nLEAK112',
        'password: “ab”“cd LEAK113”', 'mật khẩu: “ab”“cd\nef LEAK114”\n\nhet', 'token: ‘ab’ x ‘y\nLEAK115',
        # more prefixes of keys, and more addresses
        'ghu_LEAK100abc', 'ghr_LEAK101abc', 'github_pat_LEAK102abc', 'sk-ant-LEAK103abc', 'xoxp-LEAK104-abc', 'e.LEAK105@a.b.c.vn',
        'Dùng sk-' + 'LEAK106' * 4 + ' nhé', 'api key = "ab""\nLEAK107', 'access-key: LEAK108']
    # the texts that are not secrets stay as they are
    STAYING = ['Doc ky huong dan nay roi lam theo. KHONG-CHE-1', 'Mot cau binh thuong co chu sk-learn va task-list. KHONG-CHE-2',
               'version 1.2.3 tai file a.b. KHONG-CHE-3', 'nhớ đổi mật khẩu định kỳ', 'duong dan D:/a/b.py:12']

    def test_every_form_of_a_secret_is_masked(self):
        self.assertGreater(len(set(self.LEAKING)), 80)
        for text in self.LEAKING:
            with self.subTest(text=text):
                masked = session_observe._masked(text)[0]
                self.assertNotIn('LEAK', masked)
                self.assertNotEqual(masked, text)
        for text in self.STAYING:
            with self.subTest(text=text):
                self.assertEqual(session_observe._masked(text)[0], text)

    def test_known_limits_stay_as_recorded(self):
        # Risks written in the contract, asserted as they are so that a change shows: an unquoted value with spaces loses its first word only,
        # and a name that is on no list is not seen
        self.assertEqual(session_observe._masked('mật khẩu: abc LEAK4')[0], 'mật khẩu: [withheld] LEAK4')
        self.assertEqual(session_observe._masked('password: hunter2 LEAK10')[0], 'password: [withheld] LEAK10')
        for name in ('pin', 'passphrase'):
            self.assertEqual(session_observe._masked(name + ': LEAK')[0], name + ': LEAK')

    def test_a_key_block_is_masked_before_any_name(self):
        block = '-----BEGIN PRIVATE KEY-----\nU0VDUkVU\n-----END PRIVATE KEY-----'
        said = [f'mật khẩu: {block}', f'password={block}', f'token:\n{block}', block, 'mật khẩu: ' + block.replace('PRIVATE KEY', 'CERTIFICATE')]
        for n, text in enumerate(said):
            self.hook('sess-pem', 'PreToolUse', tool_name='SendMessage', tool_use_id=f'tu-pem-{n}',
                      tool_input={'to': 'local_peer01', 'message': f'PEM{n}-QTX {text}'})
        files = ''.join(p.read_bytes().decode('utf-8', 'replace') for p in self.state.rglob('*') if p.is_file() and p.suffix in ('.jsonl', '.batch'))
        self.assertFalse('U0VDUkVU' in files, 'in the outbox')
        self.hook('sess-pem', 'Stop')
        records = self.exchanges('sess-pem')
        self.assertEqual(len(records), len(said))
        self.assertEqual([r['text'] for r in records if 'U0VDUkVU' in r['text'] or '-----END' in r['text']], [])
        self.assertFalse('U0VDUkVU' in json.dumps([p for _, _, p in self.events()], ensure_ascii=False), 'in the ledger')
        self.assertFalse('U0VDUkVU' in self.panel(self.page(self.index + '&session=' + key('sess-pem'))), 'on the page')
        # the list on its own, as the merged page uses it: the block goes before the name takes its first word
        listed = 'mật khẩu: -----BEGIN RSA PRIVATE KEY-----\nBODYX\n-----END RSA PRIVATE KEY-----'
        for pattern, word in session_observe.SECRET_MASKS: listed = pattern.sub(word, listed)
        self.assertNotIn('BODYX', listed)
        # an address with marked letters; more key prefixes; a word that only holds "sk-" stays
        word = 'task-forwarding-the-report-to-the-coordinator'
        shapes = ('SHAPES-QTX nguyễn.secret@x.vn nguyễn.secret＠x.vn gho_LEAKabc ghs_LEAKabc sk-proj-' + 'LEAKproj' * 4 + ' sk-' + 'LEAKbare' * 3
                  # a scheme and its key after a name; more key shapes; more characters before the "@"
                  + '\nAuthorization: Bearer LEAK80\ntoken: Basic LEAK81\nmật khẩu: Basic LEAK87'
                  + '\nAKIALEAK82ABCDEFGHIJ xoxb-LEAK83-abc AIzaLEAK84' + 'a' * 29
                  + "\no'LEAK85@x.com a/LEAK86@x.com"
                  # every kind of domain goes whole; a sentence with dots and no "@" stays
                  + '\nalice@example.xn--p1ai bob@mail.co.uk c@sub-1.example.com d@[10.0.0.1]\nversion 1.2.3 tai file a.b\n' + word)
        pieces = ('alice', 'p1ai', 'mail.co.uk', 'sub-1', '10.0.0.1')
        self.hook('sess-shapes', 'PreToolUse', tool_name='SendMessage', tool_use_id='tu-shapes', tool_input={'to': 'local_peer01', 'message': shapes})
        files = ''.join(p.read_bytes().decode('utf-8', 'replace') for p in self.state.rglob('*') if p.is_file() and p.suffix in ('.jsonl', '.batch'))
        self.assertEqual([x for x in pieces if x in files], [], 'in the outbox')
        self.hook('sess-shapes', 'Stop')
        record, = self.exchanges('sess-shapes')
        self.assertFalse('LEAK' in record['text'] or 'nguyễn' in record['text'], record['text'])
        stored = json.dumps([p for _, _, p in self.events()], ensure_ascii=False)
        shown = self.panel(self.page(self.index + '&session=' + key('sess-shapes')))
        self.assertEqual([x for x in pieces if x in stored or x in shown], [], record['text'])
        self.assertNotIn('bob', record['text'])
        self.assertIn('version 1.2.3 tai file a.b', record['text'])
        self.assertIn(word, record['text'])

    def test_long_identifiers_that_share_a_start_stay_apart(self):
        calls, agents = (['toolu_' + 'k' * 214 + end * 30 for end in 'AB'], ['a' + 'm' * 219 + end * 30 for end in 'AB'])
        for n in (1, 2):
            self.hook('sess-longid', 'PreToolUse', tool_name='Agent', tool_use_id=calls[n - 1],
                      tool_input={'description': f'Viec dai {n}', 'prompt': f'LONGGIVE{n}-QTX'})
            self.hook('sess-longid', 'PostToolUse', tool_name='Agent', tool_use_id=calls[n - 1], tool_input={},
                      tool_response={'status': 'async_launched', 'agentId': agents[n - 1]})
        for n in (2, 1):
            self.hook('sess-longid', 'SubagentStop', agent_id=agents[n - 1], last_assistant_message=f'LONGREPLY{n}-QTX')
        self.hook('sess-longid', 'Stop')
        items = self.items(self.panel(self.page(self.index + '&session=' + key('sess-longid'))))
        self.assertEqual([kind for kind, _ in items], ['giao', 'giao', 'tra', 'tra'])
        for n, other in ((1, 2), (2, 1)):
            body = self.item(items, f'LONGREPLY{n}-QTX')[1]
            self.assertIn(f'Viec dai {n}', body)
            self.assertNotIn(f'Viec dai {other}', body)
        self.assertIn('claude:call:tu-sync', [k for r in self.exchanges('sess-main') for k in r['keys']], 'a short identifier is kept')
        shaped = 'ghp_' + 'TASKIDSECRET' * 2                  # an identifier shaped like a key never stands in a key as it is
        self.hook('sess-keyid', 'UserPromptSubmit', prompt=notification('tu-keyid', shaped, 'xong', 'KEYID-QTX'))
        self.hook('sess-keyid', 'Stop')
        record, = self.exchanges('sess-keyid')
        self.assertNotIn('TASKIDSECRET', json.dumps(record))
        self.assertTrue(any(k.startswith('claude:agent:sha256:') for k in record['keys']), record['keys'])

    def test_english_page_names_the_panel_in_english(self):
        html = self.page(self.main + '&lang=en')
        self.assertIn('aria-label="Exchanges"', html)
        self.assertIn('Recorded by Claude, unverified', html)
        self.assertIn('cut, characters not shown: 500', html)

    # ---- controls ------------------------------------------------------------------------------------------------------------------------------
    def test_hand_over_rows_keep_summary_only(self):
        observed = [p for _, _, p in self.events('hook.observed')]
        give, = [p for p in observed if p.get('tool_use_id') == 'tu-sync' and p.get('hook') == 'PreToolUse']
        self.assertEqual(give.get('summary'), 'Mo ta dong bo')
        text = json.dumps(observed, ensure_ascii=False)
        for marker in ('GIAO-SYNC-QTX', 'GUI-PEER-QTX', 'GUI-MOI-QTX', 'MASKCASE-QTX', 'CAPMSG-', 'TRA-SYNC-QTX', 'qqqqqqqqqq'):
            self.assertFalse(marker in text, f'{marker} is in a hook.observed row')

    def test_all_sessions_view_shows_no_content(self):
        html = self.page(self.index)
        for marker in ('GIAO-SYNC-QTX', 'GUI-PEER-QTX', 'GUI-MOI-QTX', 'MASKCASE-QTX', 'CAPMSG-', 'TRA-SYNC-QTX', 'q' * 100):
            self.assertFalse(marker in html, f'{marker} on the page of all sessions')

    def test_ledger_without_exchanges_renders_as_before(self):
        html = self.page(self.old)
        self.assertFalse('data-chieu=' in html, 'an exchange item on a session that has none')
        for value in ('Claude đã làm gì', '<h3>Phiên chính</h3>'):
            self.assertTrue(value in html, value + ' is missing')

    def test_opening_pages_adds_no_ledger_rows(self):
        before = [(s, k, json.dumps(p, sort_keys=True)) for s, k, p in self.events()]
        for path in (self.main, self.cap, self.old, self.index):
            self.page(path)
        self.assertEqual(before, [(s, k, json.dumps(p, sort_keys=True)) for s, k, p in self.events()])

    def test_existing_session_page_still_holds(self):
        html = self.page(self.main)
        for value in ('Claude đã làm gì', '<h3>Phiên chính</h3>', '<h3>Agent con · a-sync</h3>'):
            self.assertTrue(value in html, value + ' is missing')
        self.assertTrue('Ghi nhận trong phiên Claude (chưa xác thực)' in html or 'Máy gửi trong phiên Claude' in html, 'the typed prompt is not labelled')


if __name__ == '__main__':
    unittest.main()
