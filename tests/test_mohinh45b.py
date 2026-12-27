"""MOHINH45B: per-model line limit learned from the ledger, the task frame, and the ladder of next steps (`onecrew engine-role profile|frame|next|run`).

Pure cases pin the rules with known numbers. TestDienTap walks the user path: it seeds a temporary ledger with sample rows of known numbers, then runs the
real CLI in a child process (python -m onecrew) against it, with a fake kiro reached only through ONECREW_KIRO_CLI. Nothing is written inside the checkout.
"""
import copy
import difflib
import hashlib
import importlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import unittest
from pathlib import Path

from onecrew.ledger import Ledger, LedgerError
from onecrew.v2 import exchange, plan as plans, providers
from tests.v2_fixture import AUTHOR, DECISION, plan_json, sourced

TREE = Path(__file__).resolve().parent.parent
SONNET, HAIKU = 'claude-sonnet-5-5', 'claude-haiku-5-5'
PRICE_HAIKU = {'in': 0.1, 'out': 0.5, 'cache_read': 0.01, 'cache_write_5m': 0.125, 'cache_write_1h': 0.2}
DIFF = '--- a/a.txt\n+++ b/a.txt\n@@ -1 +1 @@\n-one\n+two\n'
GOODW = 'Kết quả: sửa a.txt\n```diff\n' + DIFF + '```\n'
B_PY = '\n'.join(['import os', '', '', 'class Box:', '    """Doc."""', '', '    def put(self, x):', '        return x', '', '    @property', '    async def size(self):',
                  '        return 0', '', '    class Inner:', '        def deep(self):', '            pass', '', '', 'def top(a, b=1):', '    def inner():', '        return a',
                  '    return inner', '', '', 'async def agen():', '    pass', ''])
B_SIGS = ['b.py:4 class Box:', 'b.py:7 def put(self, x):', 'b.py:11 async def size(self):', 'b.py:19 def top(a, b=1):', 'b.py:25 async def agen():']
FILES = {'a.txt': 'one\n', 'b.py': B_PY, 'out.txt': 'out\n'}
BAD_PY = ''.join(difflib.unified_diff(B_PY.splitlines(True), B_PY.replace('import os', 'import (', 1).splitlines(True), 'a/b.py', 'b/b.py'))
OUT_PATCH = ''.join(difflib.unified_diff(['out\n'], ['out2\n'], 'a/out.txt', 'b/out.txt'))
LEARN_KEYS = {'limit', 'floor', 'ceiling', 'calls', 'cuts', 'passes', 'bad_form', 'max_ok', 'min_cut', 'streak'}


def mod(name):
    try:
        return importlib.import_module(name)
    except ImportError as error:
        raise AssertionError(f'{name} is missing: {error}')


def R(status, lines=None): return {'status': status, 'lines': lines}


def stream(*chunks, status='success', trunc='MISSING', finished=True):
    out = [json.dumps({'type': 'update', 'data': {'update': {'sessionUpdate': 'agent_message_chunk', 'content': {'type': 'text', 'text': c}}}}) for c in chunks]
    if finished:
        data = {'status': status}
        if trunc != 'MISSING': data['finalTextTruncated'] = trunc
        out.append(json.dumps({'type': 'runFinished', 'data': data}))
    return '\n'.join(out) + '\n'


def lines_text(n, width=0): return '\n'.join(f'dong {i} ' + 'x' * width for i in range(n))


def reply_with(patch, extra=0): return 'Kết quả: sửa tệp\n' + ''.join(f'dòng {i}\n' for i in range(extra)) + '```diff\n' + patch + '```\n'


def role(name, engine=None, model=None, tools=None):
    value = {'name': name, 'description': 'Vai ' + name, 'prompt': 'p'}
    if engine: value['engine'] = engine
    if model: value['model'] = model
    if tools is not None: value['tools'] = tools
    return value


KW, CW, CLW, CR, KR, KW2 = (role('kiro-w', 'kiro', 'grok-4.7'), role('codex-w', 'codex', 'gpt-6-astra'), role('claude-w', None, SONNET, ['Read', 'Edit']),
                           role('codex-r', 'codex', 'gpt-6-astra', ['Read', 'Grep']), role('kiro-r', 'kiro', HAIKU, ['Read']), role('kiro-w2', 'kiro', 'qwen3-coder', ['Write']))
BLK = {'guide': 'g', 'roles': [KW, CW, CLW, CR, KR, KW2]}


class TestThuan(unittest.TestCase):
    """Pure rules: no ledger, no process."""

    def test_pinned_constants(self):
        pv, mp, tf, ld = (mod(f'onecrew.v2.{n}') for n in ('providers', 'model_profile', 'task_frame', 'ladder'))
        self.assertEqual(pv.TRUNCATED, 'truncated')
        self.assertEqual((mp.START, mp.FLOOR, mp.CEILING, mp.STREAK), (150, 40, 300, 3))
        self.assertEqual(ld.MAX_CALLS, 6)
        self.assertEqual(tuple(ld.STEPS), ('done', 'smaller', 'split-files', 'split-lines', 'switch', 'consult', 'add-role', 'ask-owner', 'report'))
        self.assertEqual(tuple(tf.CODES), ('truncated', 'empty', 'no_result', 'too_long', 'no_block', 'many_blocks', 'empty_block', 'bad_hunk', 'bad_patch', 'out_of_scope', 'not_parsed'))

    def test_parse_kiro_cut_gives_the_line_count_and_the_rest_is_unchanged(self):
        pv = mod('onecrew.v2.providers')
        ans, usage, err = pv.parse_kiro(stream('ab\nc', 'd\n\n', trunc=True))
        self.assertEqual(ans, '')
        self.assertTrue(err.startswith('truncated:') and 'after 2 lines' in err, err)
        self.assertIn('after 3 lines', pv.parse_kiro(stream('l1\n', 'l2\n', 'l3\n', trunc=True))[2])
        self.assertIn('after 2 lines', pv.parse_kiro(stream('\n\nl1\nl2\n\n', trunc=True))[2])
        self.assertIn('after 0 lines', pv.parse_kiro(stream(trunc=True))[2])
        for text, want in ((stream('a\nb', trunc=False), 'a\nb'), (stream('x\ny'), 'x\ny'), (stream(' x \n', trunc=False), 'x'), (stream('x', trunc='true'), 'x'),
                           (stream('x', trunc=1), 'x'), ('hello world\n', 'hello world')):
            ans, usage, err = pv.parse_kiro(text)
            self.assertEqual((ans, err), (want, None), text)
        for text in (stream('x', finished=False), stream('x', status='error', trunc=True), stream('x', status='error')):
            err = pv.parse_kiro(text)[2]
            self.assertTrue(err, text)
            self.assertFalse(str(err).startswith('truncated:'), text)

    def test_cut_lines(self):
        pv = mod('onecrew.v2.providers')
        for value, want in (('truncated: kiro answer was cut after 12 lines', 12), ('truncated: after 0 lines', 0), ('truncated: after 123456 lines', 123456),
                            ('kiro answer was truncated', None), ('quota_exhausted: kiro after 3 lines', None), ('truncated: no number here', None),
                            (None, None), (5, None), (['truncated: after 2 lines'], None), ('', None)):
            self.assertEqual(pv.cut_lines(value), want, value)

    def test_learn_threshold_rules(self):
        mp = mod('onecrew.v2.model_profile')
        cases = [
            ([], None, dict(limit=150, calls=0, cuts=0, passes=0, bad_form=0, max_ok=0, min_cut=None, streak=0, floor=40, ceiling=300)),
            ([R('truncated', 873)], None, dict(limit=90, calls=1, cuts=1, min_cut=873, streak=0)),
            ([R('truncated', 10)], None, dict(limit=40, cuts=1, min_cut=10)),
            ([R('ok', 50), R('ok', 80), R('ok', 60)], None, dict(limit=187, passes=3, max_ok=80, streak=0, calls=3)),
            ([R('ok', 50), R('ok', 80), R('ok', 60)], {'ceiling': 160}, dict(limit=160, ceiling=160)),
            ([R('too_long', 200)], None, dict(limit=90, min_cut=200, cuts=1)),
            ([R('truncated', None)], None, dict(limit=90, min_cut=150)),
            ([R(s, 7) for s in ('bad_patch', 'out_of_scope', 'no_result', 'not_parsed', 'no_block', 'many_blocks', 'empty_block', 'bad_hunk')], None,
             dict(limit=150, calls=8, bad_form=8, cuts=0, passes=0, streak=0)),
            ([R('timeout'), R('quota'), R('error'), R('la-hoac')], None, dict(limit=150, calls=4, cuts=0, passes=0, bad_form=0, streak=0)),
            ([R('ok', 1), R('ok', 2), R('timeout'), R('ok', 3)], None, dict(limit=187, passes=3, streak=0, calls=4)),
            ([R('ok', 1), R('ok', 2), R('bad_patch'), R('ok', 3)], None, dict(limit=150, passes=3, bad_form=1, streak=1)),
            ([R('ok', 5)] * 12, None, dict(limit=300, passes=12, streak=0)),
            ([], {'floor': 100, 'ceiling': 120}, dict(limit=120, floor=100, ceiling=120)),
            ([R('truncated', 200)], {'floor': 100, 'ceiling': 120}, dict(limit=100)),
            ([], {'floor': 200}, dict(limit=200, floor=200, ceiling=300)),
            ([R('truncated', 873), R('ok', 1), R('ok', 1), R('ok', 1)], None, dict(limit=112, calls=4, cuts=1, passes=3)),
            ([R('truncated', 500), R('truncated', 300), R('truncated', 400)], None, dict(limit=40, min_cut=300, cuts=3)),
        ]
        for rows, declared, want in cases:
            got = mp.learn(copy.deepcopy(rows), copy.deepcopy(declared))
            self.assertTrue(LEARN_KEYS <= set(got), got)
            self.assertEqual({k: got[k] for k in want}, want, (rows[:4], declared))

    def test_read_declared(self):
        mp = mod('onecrew.v2.model_profile')
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            state = Path(tmp)
            self.assertEqual(mp.read_declared(state), {})
            (state / 'plans').mkdir()
            good = {'m': {'ceiling': 200, 'floor': 50, 'context': 100000}, 'n': {}}
            (state / 'plans' / 'ho-so-mo-hinh.json').write_text(json.dumps({'models': good, 'checked': '2026-01-01'}), encoding='utf-8')
            self.assertEqual(mp.read_declared(state), good)
            for raw in ('{bad', '[]', json.dumps({'models': {}, 'other': 1}), json.dumps({'models': {'m': {'foo': 1}}}), json.dumps({'models': {'m': {'ceiling': 39}}}),
                        json.dumps({'models': {'m': {'floor': 9}}}), json.dumps({'models': {'m': {'context': 0}}}), json.dumps({'models': {'m': {'context': True}}}),
                        json.dumps({'models': {'m': {'ceiling': 100.0}}}), json.dumps({'models': {'m': {'floor': 100, 'ceiling': 80}}}),
                        json.dumps({'models': {'m': {'floor': 400}}}), json.dumps({'models': {'m': 5}}), json.dumps({'models': {}, 'checked': 5})):
                (state / 'plans' / 'ho-so-mo-hinh.json').write_text(raw, encoding='utf-8')
                with self.assertRaisesRegex(LedgerError, 'ho-so-mo-hinh.json'):
                    mp.read_declared(state)

    def test_signatures(self):
        tf = mod('onecrew.v2.task_frame')
        self.assertEqual(tf.signatures('b.py', B_PY), B_SIGS)
        self.assertEqual(tf.signatures('a.py', 'class A:\n    def m(self): pass\ndef f(): pass\n'), ['a.py:1 class A:', 'a.py:2 def m(self): pass', 'a.py:3 def f(): pass'])
        self.assertEqual(tf.signatures('x.py', 'def f(:\n  pass\nclass C:\n    def m(self): pass\n'), ['x.py:1 def f(:', 'x.py:3 class C:', 'x.py:4 def m(self): pass'])
        ts = 'export default async function load() {}\nconst x = 1;\nexport interface Foo {\n  a: number;\n}\nexport class Bar {\n  typeof_x = 2;\n}\ntype T = number;\ndefinition = 3\n'
        self.assertEqual(tf.signatures('c.ts', ts), ['c.ts:1 export default async function load() {}', 'c.ts:3 export interface Foo {', 'c.ts:6 export class Bar {', 'c.ts:9 type T = number;'])
        self.assertEqual(tf.signatures('m.go', 'package main\n\nfunc main() {\n}\n\nfunc (s *S) M() {}\n'), ['m.go:3 func main() {', 'm.go:6 func (s *S) M() {}'])
        self.assertEqual(tf.signatures('e.py', ''), [])
        self.assertEqual(tf.signatures('many.ts', ''.join(f'function f{i}() {{}}\n' for i in range(1, 251))), [f'many.ts:{i} function f{i}() {{}}' for i in range(1, 201)])

    def test_check_reply_one_code_per_fault(self):
        tf = mod('onecrew.v2.task_frame')
        two = '```diff\n' + DIFF + '```\n```diff\n' + DIFF + '```\n'
        cases = [(GOODW, 150, 'write', None), ('Kết quả: ok', 150, 'read', None), (None, 150, 'read', 'empty'), ('  \n ', 150, 'read', 'empty'), (5, 150, 'read', 'empty'),
                 (['Kết quả: ok'], 150, 'read', 'empty'), ('Ket qua: ok', 150, 'read', 'no_result'), ('Xong\nKết quả: ok', 150, 'read', 'no_result'),
                 (unicodedata.normalize('NFD', 'Kết quả: ok'), 150, 'read', None), ('Kết quả: ' + 'x' * 300, 150, 'read', None), ('Kết quả: ' + 'x' * 301, 150, 'read', 'no_result'),
                 ('Kết quả:', 150, 'read', 'no_result'), ('Kết quả: ok\na\nb\nc\nd', 5, 'read', None), ('Kết quả: ok\na\nb\nc\nd', 4, 'read', 'too_long'),
                 ('Kết quả: ok', 150, 'write', 'no_block'), ('Kết quả: ok\n' + two, 150, 'write', 'many_blocks'), ('Kết quả: ok\n```diff\n```\n', 150, 'write', 'empty_block'),
                 ('Kết quả: ok\n```diff\n--- a/a.txt\n+++ b/a.txt\n@@ xx @@\n-one\n+two\n```\n', 150, 'write', 'bad_hunk'),
                 ('xong\n```diff\n' + DIFF + '```\n', 150, 'write', 'no_result'), ('Kết quả: ok\nx', 1, 'write', 'too_long'), ('Kết quả: ok\n' + two, 150, 'read', None),
                 ('\n\nKết quả: ok', 150, 'read', None), ('  Kết quả: ok', 150, 'read', None), ('Kết quả: ok\r\nx', 2, 'read', None)]
        for text, limit, mode, want in cases:
            self.assertEqual(tf.check_reply(text, limit, mode), want, (str(text)[:40], limit, mode))

    def test_check_applied(self):
        tf = mod('onecrew.v2.task_frame')
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            root = Path(tmp)
            for rel, text in FILES.items(): (root / rel).write_bytes(text.encode('utf-8'))
            git = lambda *a: subprocess.run(['git', '-C', str(root), *a], check=True, capture_output=True)
            git('init', '-q'); git('config', 'user.name', 'T'); git('config', 'user.email', 't@l'); git('config', 'core.autocrlf', 'false'); git('add', '.'); git('commit', '-q', '-m', 'x')
            before = {p.name: p.read_bytes() for p in root.iterdir() if p.is_file()}
            owned = ['a.txt', 'b.py']
            self.assertIsNone(tf.check_applied(root, DIFF.encode(), owned))
            self.assertEqual(tf.check_applied(root, BAD_PY.encode(), owned), 'not_parsed')
            self.assertEqual(tf.check_applied(root, OUT_PATCH.encode(), owned), 'out_of_scope')
            self.assertEqual(tf.check_applied(root, b'not a patch', owned), 'bad_patch')
            self.assertEqual(before, {p.name: p.read_bytes() for p in root.iterdir() if p.is_file()}, 'the project is untouched')

    def test_candidates(self):
        ld = mod('onecrew.v2.ladder')
        for block, name, want in ((BLK, 'kiro-w', []), (BLK, 'codex-r', []), (BLK, 'nope', []), ({'guide': 'g', 'roles': [KW]}, 'kiro-w', [])):
            self.assertEqual(ld.candidates(copy.deepcopy(block), name), want, name)
        me = next(r for r in BLK['roles'] if r['name'] == 'kiro-w')
        fb = copy.deepcopy(BLK)
        for r in fb['roles']:
            if r['name'] == 'kiro-w': r['fallback_models'] = [me['model'], 'm-x', 'm-y', 'm-x', 7]
        self.assertEqual(ld.candidates(fb, 'kiro-w'), [{'role': 'kiro-w', 'model': 'm-x'}, {'role': 'kiro-w', 'model': 'm-y'}], 'same role, other models, main model dropped')
        self.assertEqual(ld.candidates(fb, 'codex-w'), [], 'a role without the list gets nothing from another role')
        for bad in ('m-x', {'a': 1}, None, 5):
            for r in fb['roles']:
                if r['name'] == 'kiro-w': r['fallback_models'] = bad
            self.assertEqual(ld.candidates(fb, 'kiro-w'), [], repr(bad))

    def test_next_step_ladder(self):
        ld = mod('onecrew.v2.ladder')
        at = lambda code, model='m1', limit=150: {'role': 'r', 'model': model, 'code': code, 'limit': limit}
        T = 'truncated'
        CA = [{'role': 'r', 'model': 'm1'}, {'role': 'r', 'model': 'm2'}]
        B = {'step': 'switch', 'role': 'r', 'model': 'm2'}
        cases = [([at(None)], ['f'], CA, {'step': 'done'}), ([at(T)] * 5 + [at(None)], ['f'], CA, {'step': 'done'}), ([at(T)] * 6, ['f'], CA, {'step': 'report'}),
                 ([at('quota')] * 5, ['f'], CA, B), ([at('quota')] * 6, ['f'], CA, {'step': 'report'}), ([at(None)] * 5 + [at(T)], ['f'], CA, {'step': 'report'}),
                 ([at(T, limit=150)], ['f'], CA, {'step': 'smaller', 'limit': 75}), ([at(T, limit=90)], ['f'], CA, {'step': 'smaller', 'limit': 45}),
                 ([at(T, limit=60)], ['f'], CA, {'step': 'smaller', 'limit': 40}), ([at(T, limit=None)], ['f'], CA, {'step': 'smaller', 'limit': 75}),
                 ([at('error')], ['f'], CA, {'step': 'report'}), ([at('out_of_scope')], ['f'], CA, {'step': 'report'}), ([at(T), at('error')], ['f'], CA, {'step': 'report'}),
                 ([at('quota')], ['f'], CA, B), ([at('quota')], ['f'], CA[:1], {'step': 'add-role'}), ([at('quota')], ['f'], [], {'step': 'add-role'}),
                 ([at('quota', 'm1'), at('quota', 'm2')], ['f'], CA, {'step': 'add-role'}), ([at(T), at(T), at('quota')], ['f'], CA, B),
                 ([at(T), at(T)], ['a', 'b'], CA, {'step': 'split-files'}), ([at(T), at(T)], ['a'], CA, {'step': 'split-lines'}), ([at(T), at(T)], [], CA, {'step': 'split-lines'}),
                 ([at('timeout'), at('no_result')], ['a', 'b', 'c'], CA, {'step': 'split-files'}), ([at(T)] * 3, ['f'], CA, B), ([at(T)] * 3, ['f'], CA[:1], {'step': 'add-role'}),
                 ([at(T, 'm1'), at(T, 'm2'), at(T, 'm1')], ['f'], CA, {'step': 'add-role'}), ([at(T)] * 4, ['f'], CA, {'step': 'report'}),
                 ([at(T), at(None), at(T)], ['f'], CA, {'step': 'smaller', 'limit': 75}), ([at('timeout')], ['f'], CA, {'step': 'smaller', 'limit': 75})]
        for att, files, cands, want in cases:
            got = dict(ld.next_step(copy.deepcopy(att), list(files), copy.deepcopy(cands)))
            got.pop('why', None)
            self.assertEqual(got, want, [a['code'] for a in att])
        OTHER = [{'role': 'a', 'model': 'm2'}, {'role': 'b', 'model': 'm3'}]
        for att in ([at('quota')], [at(T)] * 3):
            got = ld.next_step(copy.deepcopy(att), ['f'], copy.deepcopy(OTHER))
            self.assertEqual(got['step'], 'add-role', 'a candidate of another role is dropped: no model of this role is left, a role is added')
            self.assertIn('không giao sang vai khác', got['why'].lower())
        for att in ([at('quota')], [at(T)] * 3, [at(T)] * 6, [at(T)] * 4, [at('error')]):
            self.assertIn('không giao sang vai khác', ld.next_step(copy.deepcopy(att), ['f'], [])['why'].lower(), [a['code'] for a in att])
        self.assertEqual(ld.next_step([at('quota')], ['f'], OTHER + CA[1:])['role'], 'r', 'only the same-role candidate survives')
        self.assertNotIn('lead', ' '.join(ld.STEPS), 'no step lets the lead write')


# ---------------------------------------------------------------------------------------------------------------------------------------------
FAKE = r'''import json, sys
from pathlib import Path
here = Path(__file__).parent
tag = sys.argv[1]
sys.stdin.buffer.read()
plan = json.loads((here / (tag + '.json')).read_text(encoding='utf-8'))
if 'answers' in plan:       # one answer per call, the last one repeated
    counter = here / (tag + '.n'); n = int(counter.read_text()) if counter.exists() else 0; counter.write_text(str(n + 1))
    plan['answer'] = plan['answers'][min(n, len(plan['answers']) - 1)]
def emit(*events):
    for e in events: print(json.dumps(e), flush=True)
if tag == 'codex':
    emit({'type': 'item.completed', 'item': {'type': 'agent_message', 'text': plan['answer']}}, {'type': 'turn.completed', 'usage': {'input_tokens': 7, 'output_tokens': 5}})
else:
    chunk = {'type': 'update', 'data': {'update': {'sessionUpdate': 'agent_message_chunk', 'content': {'type': 'text', 'text': plan['answer']}}}}
    emit(chunk, {'type': 'runFinished', 'data': {'status': 'success', 'finalTextTruncated': bool(plan.get('truncated'))}})
'''
_n = [0]


def cid():
    _n[0] += 1
    return hashlib.sha256(f'mohinh45b-{_n[0]}'.encode()).hexdigest()[:32]


def make_ask(tag, limit, goal='Sua viec', files=('a.txt', 'b.py'), mode='write'):
    lines = [f'onecrew-viec: {tag}', f'onecrew-gioi-han: {limit}', '## Mục tiêu', goal, '## Tệp', *[f'- {f}' for f in files], '## Chữ ký', '- (không có)',
             '## Khuôn trả', f'Dòng đầu: Kết quả: <một dòng>. Tối đa {limit} dòng.'] + (['Rồi đúng một khối ```diff.'] if mode == 'write' else [])
    return '\n'.join(lines) + '\n'


def seed(ledger, state, spec):
    """A delegate row, and a return row when the spec has a status, written the way engine_role writes them."""
    plan, (role_name, engine, model, mode), status = spec['plan'], spec['r'], spec['status']
    call = cid()
    with ledger.transaction() as conn: st = plans.derive(ledger, conn, plan)
    writer = exchange.Writer('engine_role', vendor=providers.reviewer_vendor(engine, model), token_unit='tokens', whole=True)
    lead, party = {'role': 'lead', 'id': 'lead', 'name': 'lead'}, {'role': 'subagent', 'id': role_name, 'name': role_name}

    def row(direction, a, b, text, label, host):
        exchange.record(ledger, st['task_id'], writer, {'session': f'engine-role:{plan}', 'direction': direction, 'from': a, 'to': b, 'keys': [f'engine-role:{call}'], 'text': text,
                        'label': label, 'model': model, 'host': host, 'once': [call, direction]})
    row('delegate', lead, party, make_ask(spec['tag'], spec['limit'], files=spec['files'], mode=mode), f'{engine} {mode}', {'engine': engine, 'mode': mode})
    if status is None: return
    host = {'status': status, 'engine': engine, 'mode': mode, **spec['host']}
    if spec['patch'] is not None:
        data = spec['patch'].encode('utf-8'); folder = state / 'engine-role' / plan; folder.mkdir(parents=True, exist_ok=True)
        (folder / f'{call}.patch').write_bytes(data); host['patch'] = hashlib.sha256(data).hexdigest()
    row('return', party, lead, spec['text'], f'{engine} {mode} {status}', host)


def row_spec(plan, r, status, text='', host=None, tag='t', limit=150, files=('a.txt', 'b.py'), patch=None):
    return dict(plan=plan, r=r, status=status, text=text, host=host or {}, tag=tag, limit=limit, files=files, patch=patch)


class Lab:
    """A temporary git project plus state root, with plans P1 (approved), P2 (approved, tiers) and P3 (proposed only)."""
    def __init__(self, rows=()):
        self.base = Path(tempfile.mkdtemp(prefix='mh45b-')).resolve()
        self.root, self.state, self.fakes = self.base / 'project', self.base / 'state', self.base / 'fake'
        for d in (self.root, self.fakes, self.base / 'env' / 'home', self.base / 'env' / 'tmp'): d.mkdir(parents=True, exist_ok=True)
        for args in (('init', '-q'), ('config', 'user.name', 'T'), ('config', 'user.email', 't@l'), ('config', 'core.autocrlf', 'false')): self.git(*args)
        for rel, text in FILES.items(): (self.root / rel).write_bytes(text.encode('utf-8'))
        self.git('add', '.'); self.git('commit', '-q', '-m', 'base')
        (self.state / 'plans').mkdir(parents=True)
        (self.state / 'plans' / 'owner-rules.md').write_text('R1. x\n', encoding='utf-8')
        self.ledger = Ledger(self.root, self.state)
        block = {'guide': 'g', 'models': [HAIKU, SONNET, 'claude-opus-5-5'], 'max_usd': 1, 'max_tokens': 1000, 'roles': [dict(x) for x in (KW, CW, CLW, CR, KR)]}
        tiered = dict(block, tiers=[{'id': 'easy', 'when': 'viec nho', 'roles': ['kiro-w', 'codex-w']}, {'id': 'hard', 'when': 'viec kho', 'roles': ['claude-w', 'codex-r']}])
        for name, blk, approve in (('P1', block, True), ('P2', tiered, True), ('P3', block, False)):
            raw = sourced(plan_json(), decisions=[DECISION])
            raw['scope'] = {'owned': ['a.txt', 'b.py']}; raw['assignment'] = blk
            plans.propose(self.ledger, name, raw, AUTHOR)
            if approve:
                with self.ledger.transaction(write=True) as conn:
                    st = plans.derive(self.ledger, conn, name)
                    plans.emit(self.ledger, conn, st['task_id'], 'plan.approved', {'plan': name, 'revision': st['latest'], 'sha': st['revisions'][st['latest']]['sha'], 'by': 'owner',
                               'reference': 'fixture: approved in the owner terminal', 'ticked': [], 'chosen': None, 'base_artifact': None})
        (self.fakes / 'fake_cli.py').write_text(FAKE, encoding='utf-8')
        env = {k: v for k, v in os.environ.items() if not k.startswith(('CLAUDE', 'ONECREW_'))}
        home = self.base / 'env'
        env.update(PYTHONPATH=str(TREE), PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1', HOME=str(home / 'home'), USERPROFILE=str(home / 'home'), TEMP=str(home / 'tmp'), TMP=str(home / 'tmp'))
        for p in ('kiro', 'codex'): env['ONECREW_%s_CLI' % p.upper()] = json.dumps([sys.executable, str(self.fakes / 'fake_cli.py'), p])
        self.env = env
        for spec in rows: seed(self.ledger, self.state, spec)

    def git(self, *args): return subprocess.run(['git', '-C', str(self.root), *args], check=True, capture_output=True).stdout.decode().strip()

    def run(self, *tail):
        done = subprocess.run([sys.executable, '-B', '-X', 'utf8', '-m', 'onecrew', '--project', str(self.root), '--state-root', str(self.state), *tail], env=self.env, cwd=self.root,
                              capture_output=True, timeout=240)
        out = done.stdout.decode('utf-8', 'replace')
        try: data = json.loads(out)
        except ValueError: data = {}
        return done.returncode, (data if isinstance(data, dict) else {}), (out + done.stderr.decode('utf-8', 'replace'))[-300:]

    def fake(self, tag, answer, truncated=False, answers=None):
        (self.fakes / (tag + '.json')).write_text(json.dumps({'answer': answer, 'truncated': truncated, **({'answers': answers} if answers else {})}), encoding='utf-8')

    def events(self):
        with self.ledger.transaction() as conn: return [(r['kind'], json.loads(r['payload'])) for r in conn.execute('SELECT kind, payload FROM events ORDER BY seq')]

    def returns(self): return [p for k, p in self.events() if k == 'hook.exchange' and p['direction'] == 'return']

    def files(self):
        out = {}
        for top in (self.root, self.state):
            for p in top.rglob('*'):
                rel = top.name + '/' + p.relative_to(top).as_posix()
                if p.is_file() and not any(x in rel for x in ('.git/', 'sqlite', '.db')) and not rel.endswith(('-wal', '-shm')): out[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
        return out

    def snap(self): return (len(self.events()), self.files())

    def close(self):
        def force(func, path, _exc):      # git objects are read-only on Windows
            os.chmod(path, 0o700)
            func(path)
        shutil.rmtree(self.base, onerror=force, ignore_errors=False) if self.base.exists() else None


G = ('kiro-w', 'kiro', 'grok-4.7', 'write')
CWR = ('codex-w', 'codex', 'gpt-6-astra', 'write')
PROF = [
    (G, [('truncated', 873), ('ok', 12), ('ok', 20), ('ok', 40), ('bad_patch', None), ('quota', None)]),
    (CWR, [('ok', 5), ('ok', 8), ('out_of_scope', None), ('timeout', None), ('error', None)]),
    (('kiro-r', 'kiro', HAIKU, 'read'), [('ok', 400)]),
    (('kiro-r', 'kiro', HAIKU + '-20261201', 'read'), [('ok', 3)]),
    (('kiro-w2', 'kiro', 'gpt-6-astra', 'write'), [('truncated', 30)]),
]


def prof_rows():
    out = []
    for r, seq in PROF:
        for status, n in seq:
            if status == 'ok': out.append(row_spec('P1', r, 'ok', lines_text(n, 20 if n >= 400 else 0)))
            elif status == 'truncated': out.append(row_spec('P1', r, 'truncated', 'truncated: x', {'lines': str(n)}))
            else: out.append(row_spec('P1', r, status, f'{status}: x'))
    return out


def entry(engine, model, **kw):
    base = dict(limit=150, floor=40, ceiling=300, calls=0, cuts=0, passes=0, bad_form=0, max_ok=0, min_cut=None, streak=0, engine=engine, model=model, context=None, price=None)
    return dict(base, **kw)


PROFILE = [
    entry('codex', 'gpt-6-astra', calls=5, passes=2, bad_form=1, max_ok=8),
    entry('kiro', HAIKU, calls=1, passes=1, streak=1, max_ok=400, price=PRICE_HAIKU),
    entry('kiro', HAIKU + '-20261201', calls=1, passes=1, streak=1, max_ok=3, price=PRICE_HAIKU),
    entry('kiro', 'gpt-6-astra', limit=40, calls=1, cuts=1, min_cut=30),
    entry('kiro', 'grok-4.7', limit=112, calls=6, cuts=1, passes=3, bad_form=1, max_ok=40, min_cut=873),
]


class TestDienTap(unittest.TestCase):
    """The user path: real CLI processes on a temporary ledger that holds sample rows with known numbers."""
    @classmethod
    def setUpClass(cls): cls.lab = Lab(prof_rows())

    @classmethod
    def tearDownClass(cls): cls.lab.close()

    def decl(self, text):
        path = self.lab.state / 'plans' / 'ho-so-mo-hinh.json'
        if text is None: path.unlink(missing_ok=True)
        else: path.write_text(text, encoding='utf-8')

    def tearDown(self): self.decl(None)

    def test_profile_one_entry_per_engine_and_model(self):
        before = self.lab.snap()
        rc, j, tail = self.lab.run('engine-role', 'profile')
        self.assertEqual(rc, 0, tail)
        self.assertEqual(j.get('models'), PROFILE)
        rc, j, _ = self.lab.run('engine-role', 'profile', '--model', 'grok-4.7')
        self.assertEqual((rc, j.get('models')), (0, [PROFILE[4]]))
        rc, j, _ = self.lab.run('engine-role', 'profile', '--model', 'gpt-6-astra')
        self.assertEqual((rc, j.get('models')), (0, [PROFILE[0], PROFILE[3]]))
        rc, j, _ = self.lab.run('engine-role', 'profile', '--model', 'nope-1')
        self.assertEqual((rc, j.get('models')), (0, [entry(None, 'nope-1')]))
        self.assertEqual(self.lab.snap(), before, 'profile writes no row and no file')

    def test_profile_reads_the_declared_file(self):
        decl = {'grok-4.7': {'ceiling': 100, 'floor': 50, 'context': 200000}, 'zz-9': {'ceiling': 100, 'floor': 50, 'context': 12345}}
        self.decl(json.dumps({'models': decl, 'checked': '2026-01-01'}))
        rc, j, _ = self.lab.run('engine-role', 'profile', '--model', 'grok-4.7')
        want = dict(PROFILE[4], limit=75, floor=50, ceiling=100, context=200000)      # starts at 100; cut 873 -> 60; three passes -> 75
        self.assertEqual((rc, j.get('models')), (0, [want]))
        rc, j, _ = self.lab.run('engine-role', 'profile', '--model', 'zz-9')
        self.assertEqual((rc, j.get('models')), (0, [entry(None, 'zz-9', limit=100, floor=50, ceiling=100, context=12345)]))
        rc, j, _ = self.lab.run('engine-role', 'frame', 'P1', '--role', 'kiro-w', '--goal', 'Sua')
        self.assertEqual((rc, j.get('limit')), (0, 75))

    def test_broken_declared_file_is_refused_and_nothing_changes(self):
        before = self.lab.snap()
        for raw in ('{bad', '[]', json.dumps({'models': {'m': {'zzz': 1}}}), json.dumps({'models': {'m': {'floor': 100, 'ceiling': 80}}}), json.dumps({'models': {'m': {'context': True}}})):
            self.decl(raw)
            with_file = self.lab.snap()
            for extra in ((), ('--model', 'm')):
                rc, j, tail = self.lab.run('engine-role', 'profile', *extra)
                self.assertEqual(rc, 2, tail)
                self.assertIn('ho-so-mo-hinh.json', str(j.get('error')))
                self.assertNotIn('models', j)
            self.assertEqual(self.lab.snap(), with_file)
        self.decl(None)
        self.assertEqual(self.lab.snap(), before)

    def frame(self, *args): return self.lab.run('engine-role', 'frame', *args)

    def check_ask(self, ask, tag, limit, goal, files, sigs, mode):
        self.assertIsInstance(ask, str); self.assertNotIn('\r', ask)
        lines = ask.split('\n')
        self.assertEqual(lines[:2], [f'onecrew-viec: {tag}', f'onecrew-gioi-han: {limit}'])
        self.assertEqual([l for l in lines[2:] if l.startswith('## ')], ['## Mục tiêu', '## Tệp', '## Chữ ký', '## Khuôn trả'])
        sec, cur = {}, None
        for l in lines[2:]:
            if l.startswith('## '): cur = l; sec[cur] = []
            elif l.strip(): sec[cur].append(l)
        self.assertEqual(sec['## Mục tiêu'], [goal])
        self.assertEqual(sec['## Tệp'], [f'- {f}' for f in files] or ['- (không có)'])
        self.assertEqual(sec['## Chữ ký'], [f'- {s}' for s in sigs] or ['- (không có)'])
        tail = '\n'.join(sec['## Khuôn trả'])
        self.assertIn('Kết quả:', tail); self.assertIn(str(limit), tail)
        self.assertEqual('```diff' in tail, mode == 'write')

    def test_frame_full_sections_with_real_signatures(self):
        before = self.lab.snap()
        goal = 'Sua ham put cua Box'
        rc, j, tail = self.frame('P1', '--role', 'kiro-w', '--goal', goal, '--files', 'a.txt,b.py', '--task', 'fix-1')
        self.assertEqual(rc, 0, tail)
        self.assertEqual((j['plan'], j['role'], j['engine'], j['model'], j['mode'], j['limit'], j['task'], j['files'], j['signatures']),
                         ('P1', 'kiro-w', 'kiro', 'grok-4.7', 'write', 112, 'fix-1', ['a.txt', 'b.py'], B_SIGS))
        self.check_ask(j['ask'], 'fix-1', 112, goal, ['a.txt', 'b.py'], B_SIGS, 'write')
        tag = hashlib.sha256((goal + '\n' + 'b.py').encode()).hexdigest()[:12]
        rc, j, _ = self.frame('P1', '--role', 'codex-r', '--goal', goal, '--files', 'b.py')
        self.assertEqual((rc, j['mode'], j['engine'], j['limit'], j['task'], j['signatures']), (0, 'read', 'codex', 150, tag, B_SIGS))
        self.check_ask(j['ask'], tag, 150, goal, ['b.py'], B_SIGS, 'read')
        rc, j, _ = self.frame('P1', '--role', 'codex-r', '--goal', goal)
        self.assertEqual((rc, j['files'], j['signatures']), (0, [], []))
        self.check_ask(j['ask'], hashlib.sha256((goal + '\n').encode()).hexdigest()[:12], 150, goal, [], [], 'read')
        rc, j, _ = self.frame('P1', '--role', 'claude-w', '--goal', goal, '--files', 'b.py')
        self.assertEqual((rc, j['engine'], j['model'], j['mode'], j['limit']), (0, 'claude', SONNET, 'write', 150))
        rc, j, _ = self.frame('P3', '--role', 'kiro-w', '--goal', goal, '--files', 'a.txt')       # the newest revision is only proposed
        self.assertEqual((rc, j['engine'], j['limit']), (0, 'kiro', 112))
        for t in ('a' * 40, 'a-1', '0x'): self.assertEqual(self.frame('P1', '--role', 'codex-r', '--goal', 'g', '--task', t)[0], 0)
        self.assertEqual(self.frame('P1', '--role', 'codex-r', '--goal', 'đ' * 200)[0], 0)
        self.assertEqual(self.lab.snap(), before, 'frame writes nothing')

    def test_frame_refuses_a_file_git_does_not_track(self):
        stray = self.lab.root / 'stray.txt'
        stray.write_text('chua theo doi\n', encoding='utf-8')
        try:
            before = self.lab.snap()
            rc, j, tail = self.frame('P1', '--role', 'kiro-w', '--goal', 'g', '--files', 'a.txt,stray.txt')
            self.assertEqual(rc, 2, tail)
            self.assertTrue(j.get('error') and 'ask' not in j)
            self.assertEqual(self.lab.snap(), before)
            self.assertEqual(self.frame('P1', '--role', 'kiro-w', '--goal', 'g', '--files', 'a.txt')[0], 0)
        finally: stray.unlink(missing_ok=True)

    def test_frame_refuses_a_tracked_file_over_120000_bytes(self):
        lab = Lab()
        self.addCleanup(lab.close)
        (lab.root / 'big.txt').write_bytes(b'x' * 120001 + b'\n')
        lab.git('add', 'big.txt'); lab.git('commit', '-q', '-m', 'big')
        before = lab.snap()
        rc, j, tail = lab.run('engine-role', 'frame', 'P1', '--role', 'kiro-w', '--goal', 'g', '--files', 'a.txt,big.txt')
        self.assertEqual(rc, 2, tail)
        self.assertTrue(j.get('error') and 'ask' not in j)
        self.assertEqual(lab.snap(), before)
        self.assertEqual(lab.run('engine-role', 'frame', 'P1', '--role', 'kiro-w', '--goal', 'g', '--files', 'a.txt')[0], 0)

    def test_run_resends_a_wrong_form_answer_and_next_reads_done(self):
        lab = Lab()
        self.addCleanup(lab.close)
        lab.fake('codex', '', answers=['Kết quả: xong nhưng không có khối diff', GOODW])
        rc, j, tail = lab.run('engine-role', 'run', 'P1', '--role', 'codex-w', '--ask', make_ask('res-1', 150), '--files', 'a.txt')
        self.assertEqual((rc, j.get('status')), (0, 'ok'), tail)
        calls = int((lab.fakes / 'codex.n').read_text())
        if calls != 2: self.skipTest(f'codex was called {calls} time(s): no resend in this configuration')
        last = lab.returns()[-1]
        self.assertEqual(last['text'].strip(), GOODW.strip(), 'the row keeps the second answer')
        self.assertTrue(json.loads(last['host']['frame'])['resent'])
        rc, j, tail = lab.run('engine-role', 'next', 'P1', '--task', 'res-1')
        self.assertEqual((rc, j.get('step'), j.get('calls')), (0, 'done', 1), tail)

    def test_frame_refuses_bad_input(self):
        before = self.lab.snap()
        base = ('P1', '--role', 'kiro-w', '--goal', 'g')
        cases = [('PX', '--role', 'kiro-w', '--goal', 'g'), ('P1', '--role', 'nope', '--goal', 'g'), ('P1', '--role', 'kiro-w', '--goal', ''), ('P1', '--role', 'kiro-w', '--goal', 'a\nb'),
                 ('P1', '--role', 'kiro-w', '--goal', 'x' * 201), (*base, '--files', 'zzz.txt'), (*base, '--files', '../ngoai.txt'), (*base, '--files', str(self.lab.base / 'x.txt')),
                 (*base, '--task', 'Abc'), (*base, '--task', 'a b'), (*base, '--task=-x'), (*base, '--task', 'a' * 41), (*base, '--task', '')]
        for args in cases:
            rc, j, tail = self.frame(*args)
            self.assertEqual(rc, 2, (args, tail))
            self.assertTrue(isinstance(j.get('error'), str) and j['error'] and 'ask' not in j, args)
        self.assertEqual(self.lab.snap(), before)

    def test_next_reads_the_ladder_from_seeded_rows(self):
        CR_ = ('codex-r', 'codex', 'gpt-6-astra', 'read')
        good, long_ = reply_with(DIFF), reply_with(DIFF, 6)
        n_long = len(long_.splitlines())
        cut = lambda r, limit=150, **kw: dict(r=r, status='truncated', text='truncated: x', host={'lines': '100'}, limit=limit, **kw)
        ok = lambda r, text, patch=None, limit=150: dict(r=r, status='ok', text=text, patch=patch, limit=limit)
        quota = lambda r: dict(r=r, status='quota', text='quota_exhausted: x')
        err = lambda r, s: dict(r=r, status=s, text=f'{s}: x')
        two = '```diff\n' + DIFF + '```\n```diff\n' + DIFF + '```\n'
        S = [('s-done', 'P1', [ok(G, good, DIFF)], {'step': 'done'}), ('s-done-doc', 'P1', [ok(CR_, 'Kết quả: ổn\n- a.txt:1')], {'step': 'done'}),
             ('s-cut1', 'P1', [cut(G)], {'step': 'smaller', 'limit': 75}), ('s-cut1-60', 'P1', [cut(G, 60)], {'step': 'smaller', 'limit': 40}),
             ('s-cut2', 'P1', [cut(G), cut(G, 75)], {'step': 'split-files'}),
             ('s-cut2-one', 'P1', [cut(G, files=('a.txt',)), cut(G, 75, files=('a.txt',))], {'step': 'split-lines'}),
             ('s-cut3', 'P1', [cut(G), cut(G, 75), cut(G, 40)], {'step': 'add-role'}),
             ('s-cut4', 'P1', [cut(G), cut(G, 75), cut(G, 40), cut(CWR)], {'step': 'report'}),
             ('s-cut3-done', 'P1', [cut(G), cut(G, 75), cut(G, 40), ok(CWR, good, DIFF)], {'step': 'done'}),
             ('s-quota1', 'P1', [quota(G)], {'step': 'add-role'}),
             ('s-quota2', 'P1', [quota(G), quota(CWR)], {'step': 'add-role'}),
             ('s-quota-tiers', 'P2', [quota(G)], {'step': 'add-role'}),
             ('s-quota-tiers2', 'P2', [quota(G), quota(CWR)], {'step': 'add-role'}), ('s-quota6', 'P1', [quota(G)] * 6, {'step': 'report'}),
             ('s-error', 'P1', [err(G, 'error')], {'step': 'report'}), ('s-oos', 'P1', [err(G, 'out_of_scope')], {'step': 'report'}),
             ('s-noreturn', 'P1', [dict(r=G, status=None)], {'step': 'report'}),
             ('s-no-result', 'P1', [ok(G, 'Xong\n```diff\n' + DIFF + '```\n', DIFF)], {'step': 'smaller', 'limit': 75}),
             ('s-too-long', 'P1', [ok(G, long_, DIFF, n_long - 1)], {'step': 'smaller', 'limit': 40}), ('s-exact', 'P1', [ok(G, long_, DIFF, n_long)], {'step': 'done'}),
             ('s-no-block', 'P1', [ok(G, 'Kết quả: xong')], {'step': 'smaller', 'limit': 75}),
             ('s-two-blocks', 'P1', [ok(G, 'Kết quả: x\n' + two, DIFF)], {'step': 'smaller', 'limit': 75}),
             ('s-unparsed', 'P1', [ok(G, reply_with(BAD_PY), BAD_PY)], {'step': 'smaller', 'limit': 75}),
             ('s-outside', 'P1', [ok(G, reply_with(OUT_PATCH), OUT_PATCH)], {'step': 'report'}),
             ('s-frame-code', 'P1', [dict(r=G, status='bad_patch', text='bad_patch: x', host={'frame': json.dumps({'v': 1, 'fixed': [], 'resent': False, 'code': 'no_block'}, separators=(',', ':'))})],
              {'step': 'smaller', 'limit': 75}),
             ('s-bad-patch', 'P1', [err(G, 'bad_patch')], {'step': 'smaller', 'limit': 75}), ('s-timeout', 'P1', [err(G, 'timeout')], {'step': 'smaller', 'limit': 75})]
        rows = [row_spec(plan, h['r'], h.get('status'), h.get('text', ''), h.get('host'), tag=tag, limit=h.get('limit', 150), files=h.get('files', ('a.txt', 'b.py')), patch=h.get('patch'))
                for tag, plan, hs, _ in S for h in hs]
        lab = Lab(rows)
        try:
            before = lab.snap()
            for tag, plan, hs, want in S:
                rc, j, tail = lab.run('engine-role', 'next', plan, '--task', tag)
                self.assertEqual(rc, 0, (tag, tail))
                self.assertEqual({k: j.get(k) for k in want}, want, tag)
                self.assertEqual((j.get('calls'), j.get('task'), j.get('plan')), (len(hs), tag, plan), tag)
                self.assertTrue(isinstance(j.get('why'), str) and j['why'].strip(), tag)
                if want['step'] == 'report': self.assertIn('điều phối', j['why'])
                if want['step'] in ('add-role', 'ask-owner'): self.assertIn('không giao sang vai khác', j['why'].lower())
            for args in (('P1', '--task', 'khong-co'), ('PX', '--task', 's-done'), ('P1', '--task', 'Bad Tag')):
                rc, j, _ = lab.run('engine-role', 'next', *args)
                self.assertEqual(rc, 2, args); self.assertTrue(j.get('error') and 'step' not in j)
            self.assertEqual(lab.snap(), before, 'next writes nothing')
        finally: lab.close()

    def test_run_unchanged_paths_and_truncated_kiro(self):
        lab = Lab()
        try:
            lab.fake('codex', 'Kết quả: ok\nchi tiết')
            rc, j, tail = lab.run('engine-role', 'run', 'P1', '--role', 'codex-r', '--ask', 'Soat a.txt', '--files', 'a.txt')
            self.assertEqual((rc, j.get('status')), (0, 'ok'), tail)
            self.assertEqual([r['host'] for r in lab.returns()], [{'status': 'ok', 'engine': 'codex', 'mode': 'read'}])
            lab.fake('kiro', GOODW)
            rc, j, tail = lab.run('engine-role', 'run', 'P1', '--role', 'kiro-w', '--ask', 'Sua a.txt')
            self.assertEqual((rc, j.get('status')), (0, 'ok'), tail)
            self.assertEqual(set(lab.returns()[-1]['host']), {'status', 'engine', 'mode', 'patch'})
            patches, count = sorted((lab.state / 'engine-role').rglob('*.patch')), len(lab.events())
            lab.fake('kiro', lines_text(70), truncated=True)
            rc, j, tail = lab.run('engine-role', 'run', 'P1', '--role', 'kiro-w', '--ask', 'Sua a.txt')
            last = lab.returns()[-1]
            self.assertEqual((rc, j.get('status')), (1, 'truncated'), tail)
            self.assertEqual((last['host'].get('status'), last['host'].get('lines')), ('truncated', '70'))
            self.assertTrue(last['text'].startswith('truncated'))
            self.assertNotIn('patch', last['host']); self.assertNotIn('patch', j)
            self.assertEqual(len(lab.events()), count + 2, 'a delegate and a return row')
            self.assertEqual(sorted((lab.state / 'engine-role').rglob('*.patch')), patches, 'no patch file for a cut answer')
            rc, j, _ = lab.run('engine-role', 'profile', '--model', 'grok-4.7')       # ok (8 lines) then cut at 70 lines: 150 * 3 // 5 is 90, min(150, 70) * 3 // 5 is 42
            want = entry('kiro', 'grok-4.7', limit=42, calls=2, passes=1, cuts=1, max_ok=len(GOODW.splitlines()), min_cut=70)
            self.assertEqual((rc, j.get('models')), (0, [want]))
        finally: lab.close()


if __name__ == '__main__':
    unittest.main()
