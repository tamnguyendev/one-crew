"""TDCHUNG (coordinator brief GIAO-VIEC-HOPDONG-MOHINH2.md item (c); owner 1/12/2026 22:33: "tôi nghĩ 1 lead nhiều phiên claude, chưa cần
phải codex, chỉ cần kiến trúc phải có adapter để sau này gắn theo cho dễ"): one shared door, onecrew/v2/exchange.py, checks, masks, cuts and
writes an exchange record for ANY writer. The writer declares itself (its name is the record's source, the vendor it speaks for, the unit of the
tokens it reports, whether it observes identity) and the door refuses what it did not declare. The Claude hook writes through the same door, and
its records look as before plus the new fields. The Sessions page names the writer of each record, shows a part's model, contract items and
tokens spent, and lists a session that has only exchange records (a run that no hook saw).

Black box: a temporary git project and ledger, one plan proposed and derived (never approved). The hook path patches the two seams of
tests/test_traodoi.py (session_observe.accepted and session_observe._binding). A fake writer, only in this file, records through
exchange.record(). Pages come from the tracking server on port 0. A case that needs the new module asks need(), which fails BY ASSERTION when
the module is missing, so every A case is red by assertion on the base (9d9dad2). Every text to look for ends in QTX."""
import ast
import contextlib
import hashlib
import io
import json
import math
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from onecrew.ledger import Ledger, LedgerError
from onecrew.v2 import executors, plan as plans, session_observe, tracking_sessions
from tests.ngonngu_vi import keep_vietnamese
from tests.test_ui33_task_first import Served, milestone, plan_json

KEY = 'tdchung-test-key-' + 'k' * 24
KIND = 'hook.exchange'
PANEL = 'aria-label="Trao đổi"'
ITEM = re.compile(r'<li\b[^>]*\bdata-chieu="([a-z]+)"[^>]*>(.*?)</li>', re.S)
VENDORS = re.compile(r'(?<![A-Za-z0-9])(claude|codex|kiro|grok|anthropic|openai|gemini|xai)(?![A-Za-z0-9])', re.I)
HOOK_MODULES = ('session_observe', 'hook_cli', 'claude_cli', 'session_transcript', 'artifact_provider_core')


def key(session):
    return hashlib.sha256(session.encode()).hexdigest()


class TdChung(unittest.TestCase):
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
        cls.target = {'project': cls.ledger.project_path, 'state_root': os.path.normcase(str(cls.state.resolve())), 'plan': made['name'],
                      'anchor': made['anchor'], 'task': made['task_id'], 'revision': 1}
        for seam in (patch.object(session_observe, 'accepted', session_observe.key_id),
                     patch.object(session_observe, '_binding', lambda event, session: cls.target)):
            seam.start()
            cls.addClassCleanup(seam.stop)
        s, hook = 'sess-hook', cls.hook
        hook(s, 'SessionStart', source='startup')
        ask = {'description': 'Viec hook', 'subagent_type': 'general-purpose', 'prompt': 'GIAO-HOOK-QTX lam viec'}
        hook(s, 'PreToolUse', tool_name='Agent', tool_use_id='tu-hook', tool_input=ask)
        hook(s, 'SubagentStop', agent_id='a-hook', agent_type='general-purpose', last_assistant_message='TRA-HOOK-QTX xong')
        hook(s, 'PostToolUse', tool_name='Agent', tool_use_id='tu-hook', tool_input=ask,
             tool_response={'status': 'completed', 'agentId': 'a-hook', 'content': [{'type': 'text', 'text': 'TRA-HOOK-QTX xong'}]})
        hook(s, 'Stop')
        with cls.ledger.transaction(write=True) as conn:          # a session recorded before exchanges existed: hook.observed rows only
            for i, kind in enumerate(('session_start', 'tool_call', 'turn_end')):
                plans.emit(cls.ledger, conn, cls.task, 'hook.observed', {'observation': kind, 'session': 'sess-old', 'hook': 'PreToolUse',
                                                                          'recorded_at': f'2026-11-19T09:0{i}:00+00:00'})
        keep_vietnamese(cls.state)
        cls.server = Served(cls.state)
        cls.server.__enter__()
        cls.addClassCleanup(cls.server.__exit__, None, None, None)
        cls.index = '/sessions?plan=PLAN&project_id=' + cls.ledger.project_id

    # ---- helpers -------------------------------------------------------------------------------------------------------------------------------
    @staticmethod
    def hook(session, name, **fields):
        session_observe.observe(dict({'hook_event_name': name, 'session_id': session, 'cwd': os.getcwd()}, **fields), KEY)

    def need(self):
        try:
            from onecrew.v2 import exchange
        except ImportError as error:
            self.fail(f'onecrew/v2/exchange.py, the shared door for exchange records, is missing: {error}')
        for name in ('Writer', 'writer_of', 'Refused', 'prepare', 'check', 'write', 'record', 'masked', 'SECRET_MASKS', 'KIND', 'CUT'):
            self.assertTrue(hasattr(exchange, name), f'exchange.{name} is missing')
        return exchange

    def fake(self, ex, **declared):
        """The fake writer of this file: not the hook, no vendor, tokens in credits, observes identity (unless told otherwise)."""
        return ex.Writer(**dict({'name': 'fake-credits', 'token_unit': 'credits', 'observes_identity': True}, **declared))

    def part(self, session, n='p1', spent=12, **more):
        """What a runner tells part `n` and what the part answers, as two field sets (the shape BONOI's runner will hand the door)."""
        worker = {'role': 'worker', 'id': n, 'name': 'Phan ' + n}
        told = dict({'session': session, 'direction': 'delegate', 'from': {'role': 'lead'}, 'to': worker, 'keys': [f'run:{session}:{n}'],
                     'text': f'GIAO-{n.upper()}-QTX lam phan {n}', 'label': 'Phan ' + n, 'model': 'model-qtx-1', 'identity': 'declared',
                     'items': ['I1', 'I2'], 'once': [n, 'told']}, **more)
        answered = dict(told, direction='return', **{'from': worker, 'to': {'role': 'lead'}}, text=f'TRA-{n.upper()}-QTX xong phan {n}',
                        spent=spent, unit='credits', once=[n, 'answered'])
        return told, answered

    def events(self, kind=None):
        with self.ledger.transaction() as conn:
            rows = conn.execute('SELECT seq, kind, payload FROM events ORDER BY seq').fetchall()
        return [(r['seq'], r['kind'], json.loads(r['payload'])) for r in rows if kind is None or r['kind'] == kind]

    def exchanges(self, session):
        return [p for _, _, p in self.events(KIND) if p.get('session') == session]

    def page(self, path):
        status, body = self.server.get(path)
        self.assertEqual(status, 200, body[:300])
        return body.decode('utf-8')

    def panel(self, html):
        self.assertTrue(PANEL in html, 'the Sessions page of a picked session has no "Trao đổi" panel')
        at = html.index(PANEL)
        return html[html.rindex('<section', 0, at):html.index('</section>', at)]

    def refused(self, ex, code, writer, fields):
        before = len(self.events())
        with self.assertRaises(ex.Refused, msg=code) as caught:
            ex.record(self.ledger, self.task, writer, fields)
        self.assertEqual(getattr(caught.exception, 'code', None), code, str(caught.exception))
        self.assertIsInstance(caught.exception, LedgerError)
        self.assertEqual(len(self.events()), before, f'{code}: a refused record wrote something')

    # ---- (iv) the door names no vendor and does not lean on the hook ------------------------------------------------------------------------
    def test_shared_door_names_no_vendor_and_imports_no_hook_module(self):
        ex = self.need()
        source = Path(ex.__file__).read_text(encoding='utf-8')
        self.assertEqual(VENDORS.findall(source), [], 'exchange.py names a vendor')
        names = set()
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.Import): names.update(a.name.split('.')[-1] for a in node.names)
            if isinstance(node, ast.ImportFrom): names.update([(node.module or '').split('.')[-1], *(a.name for a in node.names)])
        self.assertEqual(sorted(names & set(HOOK_MODULES)), [], 'exchange.py imports a module of one host: the door must not lean on it')

    def test_masking_lives_in_the_shared_door(self):
        ex = self.need()
        self.assertIs(session_observe._masked, ex.masked, 'the hook must mask through the door, not a copy')
        self.assertIs(session_observe.SECRET_MASKS, ex.SECRET_MASKS)
        self.assertEqual(ex.CUT, 2000)
        self.assertEqual(ex.masked('password: Hunter2QTX LEAK')[0], 'password: [withheld] LEAK')

    # ---- (i)(ii) a writer that is not the hook records through the same door -------------------------------------------------------------
    def test_fake_writer_records_through_the_shared_door(self):
        ex = self.need()
        writer = self.fake(ex)
        told, answered = self.part('parts-a3')
        told['text'] = 'GIAO-P1-QTX\npassword: Hunter2QTX\n' + 'q' * 2600
        first, second = ex.record(self.ledger, self.task, writer, told), ex.record(self.ledger, self.task, writer, answered)
        self.assertTrue(first and second, 'record() returns the written record')
        records = self.exchanges('parts-a3')
        self.assertEqual([r['direction'] for r in records], ['delegate', 'return'])
        for r in records:
            self.assertEqual((r['schema'], r['source'], r['vendor'], r['model'], r['identity'], r['items']),
                             (1, 'fake-credits', None, 'model-qtx-1', 'declared', ['I1', 'I2']))
            self.assertEqual(sorted(r['from']), ['id', 'name', 'role'])
            self.assertEqual(sorted(r['to']), ['id', 'name', 'role'])
            self.assertTrue(isinstance(r['spool_id'], str) and r['spool_id'])
        give, back = records
        self.assertNotIn('Hunter2QTX', json.dumps(give), 'the door writes masked text only')
        self.assertTrue(give['text'].startswith('GIAO-P1-QTX\npassword: [withheld]'), give['text'][:60])
        self.assertEqual(len(give['text']), 2000)
        self.assertGreater(give['cut_from'], 2000)
        self.assertEqual((give['spent'], give['unit']), (None, None))
        self.assertEqual((back['spent'], back['unit'], back['to']['role'], back['from']['id']), (12, 'credits', 'lead', 'p1'))

    def test_same_record_twice_is_written_once(self):
        ex = self.need()
        told, _ = self.part('parts-once')
        self.assertTrue(ex.record(self.ledger, self.task, self.fake(ex), told))
        self.assertIsNone(ex.record(self.ledger, self.task, self.fake(ex), told), 'the same `once` again writes nothing')
        self.assertEqual(len(self.exchanges('parts-once')), 1)

    # ---- (iii) the door refuses what the writer did not declare ---------------------------------------------------------------------------
    def test_door_refuses_what_the_writer_did_not_declare(self):
        ex = self.need()
        told, answered = self.part('parts-a4')
        self.refused(ex, 'token_not_declared', self.fake(ex, token_unit=None), answered)
        self.refused(ex, 'unit_mismatch', self.fake(ex), dict(answered, unit='usd'))
        self.refused(ex, 'identity_not_declared', self.fake(ex, observes_identity=False), dict(told, identity='observed'))
        self.refused(ex, 'vendor_not_declared', self.fake(ex), dict(told, vendor='acme'))
        self.refused(ex, 'vendor_not_declared', self.fake(ex, vendor='acme'), dict(told, vendor='other'))
        self.assertTrue(ex.record(self.ledger, self.task, self.fake(ex, vendor='acme'), dict(told, identity='observed')))
        self.assertEqual(self.exchanges('parts-a4')[-1]['vendor'], 'acme', 'a writer that declares a vendor fills it in')

    def test_bad_records_are_refused_and_nothing_written(self):
        ex = self.need()
        told, answered = self.part('parts-a5')
        writer = self.fake(ex)
        for code, fields in (('unknown_field', dict(told, colour='red')), ('bad_session', dict(told, session='')),
                             ('bad_direction', dict(told, direction='sideways')), ('bad_party', dict(told, to={'role': 'boss'})),
                             ('no_keys', dict(told, keys=[])), ('no_keys', dict(told, keys=[''])), ('bad_text', dict(told, text=7)),
                             ('bad_text', dict(told, text='   ')), ('bad_model', dict(told, model='m' * 121)),
                             ('bad_items', dict(told, items=['I 1'])), ('bad_items', dict(told, items=[])),
                             ('bad_spent', dict(answered, spent=-1)), ('bad_spent', dict(answered, spent=math.nan)),
                             ('bad_spent', dict(answered, spent=True)), ('bad_spent', dict(told, unit='credits')),
                             ('bad_host', dict(told, host={'k': 3}))):
            with self.subTest(code=code, fields=sorted(k for k in fields if fields.get(k) != told.get(k))):
                self.refused(ex, code, writer, fields)
        with self.assertRaises(ex.Refused) as caught:
            ex.Writer('Fake Credits')
        self.assertEqual(caught.exception.code, 'bad_writer')

    def test_writer_is_read_from_an_adapter_declaration(self):
        ex = self.need()
        hook = ex.writer_of(executors.REGISTRY['claude-code-hook'])
        self.assertEqual((hook.name, hook.vendor, hook.token_unit, hook.observes_identity), ('claude-code-hook', None, None, False))
        features = {'token_report', 'identity_observed'}
        declared = SimpleNamespace(name='fake-x', provider='acme', token_unit='credits', features=frozenset(features), has=features.__contains__)
        got = ex.writer_of(declared)
        self.assertEqual((got.name, got.vendor, got.token_unit, got.observes_identity), ('fake-x', 'acme', 'credits', True))
        quiet = SimpleNamespace(name='fake-y', provider=None, token_unit='credits', features=frozenset(), has=lambda f: False)
        got = ex.writer_of(quiet)
        self.assertEqual((got.token_unit, got.observes_identity), (None, False), 'a unit without token_report is not a promise')

    # ---- the hook goes through the door --------------------------------------------------------------------------------------------------
    def test_hook_records_carry_the_vendor_they_declare(self):
        records = self.exchanges('sess-hook')
        self.assertTrue(records, 'the hook wrote no exchange record')
        for r in records:
            with self.subTest(direction=r.get('direction')):
                self.assertEqual((r.get('vendor'), r.get('identity'), r.get('model'), r.get('items'), r.get('spent'), r.get('unit')),
                                 ('claude', 'declared', None, None, None, None))
                self.assertIsInstance(r.get('host'), dict)

    def test_hook_flush_refuses_an_outbox_line_the_door_would_not_write(self):
        real = session_observe._exchanges
        bent = lambda event, session, target: [dict(r, direction='sideways') for r in real(event, session, target)]
        with patch.object(session_observe, '_exchanges', bent):
            self.hook('sess-bent', 'PreToolUse', tool_name='Agent', tool_use_id='tu-bent',
                      tool_input={'description': 'Viec cong', 'prompt': 'BENT-QTX lam viec'})
        self.hook('sess-bent', 'Stop')
        self.assertEqual([r for _, _, r in self.events(KIND) if r.get('direction') == 'sideways'], [],
                         'flush wrote an exchange line the shared check refuses')

    # ---- the page ---------------------------------------------------------------------------------------------------------------------------
    def test_page_names_the_writer_of_the_records(self):
        ex = self.need()
        for fields in self.part('parts-a10'):
            ex.record(self.ledger, self.task, self.fake(ex), fields)
        url = self.index + '&session=' + key('parts-a10')
        self.assertIn('Fake-credits ghi lại, chưa xác thực', self.panel(self.page(url)))
        self.assertIn('Recorded by Fake-credits, unverified', self.page(url + '&lang=en'))
        self.assertNotIn('Claude ghi lại', self.panel(self.page(url)), 'records of another writer are not said to be Claude\'s')

    def test_page_shows_a_part_its_model_items_and_spent(self):
        ex = self.need()
        for fields in self.part('parts-a11', n='p7', spent=0.25):
            ex.record(self.ledger, self.task, self.fake(ex), fields)
        items = [(m[1], m[2]) for m in ITEM.finditer(self.panel(self.page(self.index + '&session=' + key('parts-a11'))))]
        give, = [body for kind, body in items if 'GIAO-P7-QTX' in body]
        back, = [body for kind, body in items if 'TRA-P7-QTX' in body]
        for body in (give, back):
            self.assertIn('Phần việc · Phan p7', body)
            self.assertIn('model-qtx-1', body)
            self.assertIn('I1, I2', body)
        self.assertIn('0.25 credits', back)
        self.assertNotIn('credits', give, 'nothing spent is shown on a hand-over')

    def test_a_session_with_only_exchange_records_is_listed_and_opens(self):
        ex = self.need()
        before = tracking_sessions.observed(self.state, 'PLAN', self.ledger.project_id)
        for fields in self.part('parts-a12'):
            ex.record(self.ledger, self.task, self.fake(ex), fields)
        self.assertIn('session=' + key('parts-a12'), self.page(self.index), 'the picker does not list a run that no hook saw')
        self.assertIn('GIAO-P1-QTX', self.panel(self.page(self.index + '&session=' + key('parts-a12'))))
        self.assertEqual(tracking_sessions.observed(self.state, 'PLAN', self.ledger.project_id), before,
                         'the overview card still reads the latest hook session')

    # ---- controls (green on the base too) ---------------------------------------------------------------------------------------------
    def test_hook_records_keep_their_fields(self):
        records = self.exchanges('sess-hook')
        self.assertEqual(sorted(r['direction'] for r in records), sorted(['delegate', 'return', 'return']))
        for r in records:
            self.assertEqual((r['schema'], r['source']), (1, 'claude'))
            for side in ('from', 'to'):
                self.assertEqual(sorted(r[side]), ['id', 'name', 'role'])
                self.assertIn(r[side]['role'], ('lead', 'subagent'))
            self.assertTrue(r['keys'] and all(isinstance(k, str) and k for k in r['keys']))
            self.assertFalse({'tool', 'tool_use_id', 'agent_id', 'agent_type', 'hook', 'observation'} & set(r))

    def test_claude_session_panel_reads_as_before(self):
        panel = self.panel(self.page(self.index + '&session=' + key('sess-hook')))
        for value in ('Claude ghi lại, chưa xác thực', 'GIAO-HOOK-QTX', 'TRA-HOOK-QTX'):
            self.assertIn(value, panel)

    def test_session_without_exchanges_has_no_panel(self):
        html = self.page(self.index + '&session=' + key('sess-old'))
        self.assertNotIn('data-chieu=', html)
        self.assertIn('Claude đã làm gì', html)


if __name__ == '__main__':
    unittest.main()
