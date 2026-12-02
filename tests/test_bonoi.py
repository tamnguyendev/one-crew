"""BONOI: the contract says how the work runs (one session, parallel sessions, an agent team), the adapters say what they can do, and the runner
opens parallel unattended sessions through them on the old run machine (each part a child task of the approved plan, run by process_core.Supervisor).

The core asks an adapter's DECLARATION, never a vendor's name: a fake adapter that exists only in this test goes through the same core. A contract
without the block is byte-identical to before.

Fixture: a temporary git project and state root; plans are proposed, and the owner's approval is the plan.approved row written straight into the
temporary ledger (no owner verb is called, no environment variable is removed); no model is called. A module only the new code has is imported
inside a case through need(), which fails BY ASSERTION when it is missing.
"""
import copy
import importlib
import io
import json
import os
import re
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from onecrew.ledger import Ledger, LedgerError, content_hash
from onecrew import process_core
from onecrew.control_core import Control
from onecrew.v2 import cli, compat, contract as contracts, executors, lint, managed_executor, ownership, plan as plans, report, step0, tracking, tracking_text
from tests.v2_fixture import AUTHOR, DECISION, plan_json, sourced

FACTS = {'same_files': {'answer': False, 'why': 'the two parts touch different files'},
         'agree_midway': {'answer': False, 'why': 'no interface is settled while working'},
         'checks_per_part': {'answer': True, 'why': 'each part has its own test module'},
         'heavy_build': {'answer': True, 'why': 'the test suite takes about forty minutes'},
         'unattended': {'answer': True, 'why': 'it runs at night without the owner'}}
PLAIN_SHA = 'cc0e29a3d1790a5882f610b6fe538cdd569f530611e26d05a70d9a02264ec0cb'   # validate(sourced(plan_json(), decisions=[DECISION])) on a8ae4d1
LINE_VI = ('Cách làm: nhiều phiên song song (3 phiên), bộ nối claude-code; máy khuyên: nhiều phiên song song; '
           'dự kiến tốn khoảng 1,5 lần một phiên.')
LINE_EN = ('How it runs: parallel sessions (3), adapter claude-code; the machine recommends: parallel sessions; '
           'expected cost about 1.5 times one session.')
OWNED = ['a.txt', 'b.txt', 'c.txt']
CHECK = "import pathlib, sys; sys.exit(0 if pathlib.Path('a.txt').read_text().strip() == 'two' and pathlib.Path('b.txt').exists() else 1)"
VENDORS = re.compile(r'\b(claude|codex|kiro|grok|anthropic|openai|gemini|xai)\b', re.I)
# The part program of the fake adapter: the brief (JSON) says what to write, whether to start a grandchild, how long to sleep, where to stamp.
FAKE = r'''
import json, os, subprocess, sys, time
order = json.loads(sys.stdin.read())
if order.get('stamp'): open(order['stamp'], 'a', encoding='utf-8').write('start %r\n' % time.time())
if order.get('env_file'): open(order['env_file'], 'w', encoding='utf-8').write(json.dumps(sorted(k.upper() for k in os.environ)))
for name, text in order.get('write', {}).items():
    open(name, 'w', encoding='utf-8').write(text)
if order.get('child_pid_file'):
    child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(600)'])
    open(order['child_pid_file'], 'w').write(str(child.pid))
time.sleep(order.get('sleep', 0))
if order.get('stamp'): open(order['stamp'], 'a', encoding='utf-8').write('end %r\n' % time.time())
print(json.dumps({'answer': order.get('answer', 'done'), 'credits': 7}))
'''


def execution(shape='parallel', lead='claude-code', workers='claude-code', count=3, **extra):
    value = {'shape': shape, 'facts': copy.deepcopy(FACTS), 'lead': {'adapter': lead, 'model': 'claude-opus-5-5'},
             'workers': {'adapter': workers, 'model': 'claude-sonnet-5-5', 'count': count},
             'limits': {'max_parallel': 3, 'cost_multiple': 1.5, 'fallback': 'single'}}
    value.update(extra)
    return value


def parse_fake(text):
    body = json.loads(text)
    return {'text': body['answer'], 'spent': body['credits']}


def folded(text):
    """The page wraps long lines; a sentence is compared with its whitespace folded."""
    return ' '.join(text.split())


class BoNoi(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / 'project'
        self.root.mkdir()
        for args in (('init', '-q'), ('config', 'user.name', 'T'), ('config', 'user.email', 't@localhost')):
            subprocess.run(['git', '-C', str(self.root), *args], check=True, capture_output=True)
        (self.root / 'a.txt').write_text('one\n')
        self.git('add', '.')
        self.git('commit', '-q', '-m', 'base')
        self.head = self.git('rev-parse', 'HEAD')
        self.ledger = Ledger(self.root, self.base / 'state')

    # ---- helpers -----------------------------------------------------------------------------------------------------------
    def git(self, *args, cwd=None):
        return subprocess.run(['git', '-C', str(cwd or self.root), *args], check=True, capture_output=True, text=True).stdout.strip()

    def need(self, name):
        try:
            return importlib.import_module(name)
        except ImportError as error:
            self.fail(f'{name} is missing: {error}')

    def raw(self, block=None):
        value = sourced(plan_json(), decisions=[DECISION])
        if block is not None: value['execution'] = block
        return value

    def lint(self, raw):
        return lint.lint(lint.ReadOnlyLedger(self.root, self.ledger.state_root), raw, AUTHOR)

    def propose(self, raw, name='P1'):
        try:
            return plans.propose(self.ledger, name, raw, AUTHOR)
        except LedgerError as error:
            self.fail(f'propose refused: {error}')

    def approved(self, block, name='P1'):
        """Propose a contract (scope a.txt, b.txt, c.txt) and write the row plan.approve writes after the owner's approval in a terminal
        (plan.py:878-882) straight into the temporary ledger."""
        raw = self.raw(block)
        raw['scope'] = {'owned': list(OWNED)}
        self.propose(raw, name)
        with self.ledger.transaction(write=True) as conn:
            state = plans.derive(self.ledger, conn, name)
            plans.emit(self.ledger, conn, state['task_id'], 'plan.approved', {
                'plan': name, 'revision': 1, 'sha': state['revisions'][1]['sha'], 'by': 'owner', 'reference': 'fixture: approved in the owner terminal',
                'ticked': [], 'chosen': None, 'base_artifact': None})

    def attempts(self):
        """(task request key, attempt request key, attempt status, attempt id) of every Control attempt in the temporary ledger."""
        with self.ledger.transaction() as conn:
            if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='attempts'").fetchone(): return []
            return [(r['tkey'], r['request_key'], r['status'], r['id']) for r in conn.execute(
                'SELECT t.request_key AS tkey, a.request_key, a.status, a.id FROM attempts a JOIN tasks t ON t.id=a.task_id ORDER BY a.created_at')]

    def doc(self, *parts, minutes=0.5, check=CHECK):
        return {'parts': [{'id': pid, 'files': files, 'brief': json.dumps(order)} for pid, files, order in parts],
                'check': [process_core.native_python(), '-c', check], 'part_minutes': minutes, 'check_minutes': 1}

    def events(self):
        with self.ledger.transaction() as conn:
            return [(row['kind'], json.loads(row['payload'])) for row in
                    conn.execute("SELECT kind, payload FROM events WHERE kind LIKE 'parts.%' ORDER BY seq")]

    def nothing_created(self):
        self.assertFalse((self.ledger.state_root / 'parts').exists(), 'no worktree folder')
        self.assertEqual(self.events(), [], 'no parts.* event')
        self.assertEqual(self.git('worktree', 'list', '--porcelain').count('worktree '), 1, 'no worktree')
        self.assertNotIn('onecrew-parts', self.git('branch', '--list'), 'no branch')
        self.assertEqual(self.attempts(), [], 'no Control attempt')
        with self.ledger.transaction() as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM tasks WHERE request_key LIKE 'wf:%'").fetchone()[0], 0, 'no child task')

    def fake(self, name='fake-credits', capabilities=('open_unattended',), features=('unattended', 'observe_events', 'token_report'), provider=None):
        """The adapter of this test only: other features than the shipped one, token unit credits, a Python program instead of a model. Like
        the shipped row it only says HOW to open a session (argv, result reader); the runner runs it under the old machine's Supervisor."""
        declaration = executors.Declaration(name, 'session', capabilities, (), features=features, provider=provider, token_unit='credits')

        class FakeSession(executors.Executor):
            def __init__(self):
                self.declaration, self.opened = declaration, []

            def open_unattended(self, spec):
                self.opened.append(spec)
                return {'argv': [process_core.native_python(), '-c', FAKE], 'parse': parse_fake}
        return declaration, FakeSession()

    # ---- A: new behaviour --------------------------------------------------------------------------------------------------
    def test_execution_block_is_checked_and_kept(self):
        self.assertEqual([code for code, _ in self.lint(self.raw(execution()))], [], 'a contract with a valid execution block lints clean')
        kept = contracts.validate(self.raw(execution()))['execution']
        self.assertEqual((kept['shape'], kept['workers']['count'], kept['limits']['cost_multiple']), ('parallel', 3, 1.5))
        self.assertNotIn('deviation', kept)
        with self.assertRaises(LedgerError) as caught:
            contracts.validate(self.raw(execution(shape='single', count=1)))
        self.assertIn('deviation', str(caught.exception))
        self.assertEqual(contracts.validate(self.raw(execution(shape='single', count=1, deviation='the owner wants one session first')))['execution']['deviation'],
                         'the owner wants one session first')
        for bad in (execution(shape='single', count=2, deviation='x' * 10), execution(count=4), execution(limits={'max_parallel': 7, 'cost_multiple': 1.5, 'fallback': 'single'}),
                    execution(shape='swarm'), dict(execution(), facts={k: v for k, v in FACTS.items() if k != 'unattended'})):
            with self.subTest(bad=str(bad)[:60]), self.assertRaises(LedgerError):
                contracts.validate(self.raw(bad))
        single = self.raw(execution(shape='single', count=1))                                      # the refusal reaches lint, propose and amend
        self.assertIn('deviation', dict(self.lint(single))['schema'])
        with self.assertRaises(LedgerError) as caught:
            plans.propose(self.ledger, 'P1', single, AUTHOR)
        self.assertIn('deviation', str(caught.exception))
        with self.assertRaises(LedgerError):
            plans.show(self.ledger, 'P1')                                                           # nothing was written
        self.propose(self.raw(execution()))
        with self.assertRaises(LedgerError) as caught:
            plans.amend(self.ledger, 'P1', single, 'one session', AUTHOR)
        self.assertIn('deviation', str(caught.exception))

    def test_machine_rule_recommends_a_shape(self):
        engine = self.need('onecrew.v2.execution')

        def facts(**answers):
            return {k: {'answer': answers.get(k, v['answer']), 'why': v['why']} for k, v in FACTS.items()}
        self.assertEqual(engine.recommend(facts(), 'S'), ('parallel', 'parallel-split'))
        self.assertEqual(engine.recommend(facts(heavy_build=False), 'S'), ('single', 'single-default'))
        self.assertEqual(engine.recommend(facts(heavy_build=False), 'M'), ('parallel', 'parallel-split'))
        self.assertEqual(engine.recommend(facts(same_files=True), 'L'), ('single', 'single-default'))
        self.assertEqual(engine.recommend(facts(agree_midway=True, unattended=False), 'S'), ('team', 'team-agree'))
        self.assertEqual(engine.recommend(facts(agree_midway=True), 'S'), ('parallel', 'parallel-split'))

    def test_owner_sees_the_method_line_at_approval(self):
        self.propose(self.raw(execution()))
        self.assertIn(LINE_VI, folded(report.render_present(self.ledger.state_root, 'P1')))
        card = next(n for n in tracking.detail(self.ledger.state_root, 'P1', comparison=False)['needs_user'] if n['kind'] == 'approve')
        self.assertIn(LINE_VI, card['goal_history_lines'])
        with tracking_text.use('en'):
            card = next(n for n in tracking.detail(self.ledger.state_root, 'P1', comparison=False)['needs_user'] if n['kind'] == 'approve')
        self.assertIn(LINE_EN, card['goal_history_lines'])
        deviant = execution(shape='single', count=1, deviation='the owner wants one session first')
        self.assertIn('Lý do chọn khác máy: the owner wants one session first', self.need('onecrew.v2.execution').owner_line(contracts.validate(self.raw(deviant)), 'vi'))

    def test_claude_adapter_declares_what_it_has(self):
        table = self.need('onecrew.v2.adapters').TABLE
        self.assertEqual(executors.declaration_of(table['claude-code']).view(), {
            'executor': 'claude-code', 'kind': 'session', 'capabilities': ['open_unattended'], 'measures': [], 'provider': 'claude',
            'token_unit': 'usd',
            'features': ['identity_observed', 'observe_events', 'peer_messaging', 'pre_tool_block', 'subagents', 'token_report', 'unattended']})
        self.assertIn('claude-code', [row['executor'] for row in executors.listing(True)])
        self.assertNotIn('claude-code', [row['executor'] for row in executors.listing()], '`executor list` without the flag prints what it always did')
        for flags, wanted in (([], False), (['--adapters'], True)):
            with patch('sys.stdout', new=io.StringIO()) as out:
                self.assertEqual(executors.main(['executor', 'list', *flags]), 0)
            self.assertEqual('claude-code' in [row['executor'] for row in json.loads(out.getvalue())], wanted)

    def test_fake_adapter_goes_through_the_same_core(self):
        adapters = self.need('onecrew.v2.adapters')
        declaration, session = self.fake()
        with patch.dict(adapters.TABLE, {'fake-credits': session}):
            raw = self.raw(execution(workers='fake-credits'))
            self.assertEqual([code for code, _ in self.lint(raw)], [])
            self.propose(raw)
            self.assertIn('bộ nối fake-credits', folded(report.render_present(self.ledger.state_root, 'P1')))
            row = next(r for r in executors.listing(True) if r['executor'] == 'fake-credits')
            self.assertEqual((row['token_unit'], row['features']), ('credits', ['observe_events', 'token_report', 'unattended']))
            dispatcher = executors.Dispatcher()
            launch = dispatcher.send(session, 'open_unattended', {'run': 'r1', 'part': 'p1', 'workdir': str(self.root), 'brief': '{}', 'files': ['a.txt'],
                                                                  'model': 'm', 'minutes': 1})
            self.assertEqual((launch['argv'][0], launch['parse']('{"answer": "x", "credits": 3}')), (process_core.native_python(), {'text': 'x', 'spent': 3}))
            self.assertEqual([(s['executor'], s['command']) for s in dispatcher.sent], [('fake-credits', 'open_unattended')])
        self.assertNotIn('fake-credits', [row['executor'] for row in executors.listing(True)], 'the table is back as it was')

    def test_core_refuses_what_the_adapter_did_not_declare(self):
        adapters = self.need('onecrew.v2.adapters')
        declaration, session = self.fake()
        _, bare = self.fake('fake-bare', features=('observe_events',))
        with patch.dict(adapters.TABLE, {'fake-credits': session, 'fake-bare': bare}):
            team = self.raw(execution(shape='team', lead='fake-credits', count=2, deviation='the owner asked for a team',
                                      facts=dict(copy.deepcopy(FACTS), unattended={'answer': False, 'why': 'the owner sits with it'})))
            found = dict(self.lint(team))
            self.assertIn('execution_capability_missing', found, 'a team needs peer_messaging, which the fake lead did not declare')
            self.assertIn('peer_messaging', found['execution_capability_missing'])
            with self.assertRaises(LedgerError) as caught:
                plans.propose(self.ledger, 'P1', team, AUTHOR)
            self.assertIn('execution_capability_missing', str(caught.exception))
            with self.assertRaises(LedgerError):
                plans.show(self.ledger, 'P1')                                     # nothing was written
            # parallel sessions (the first), and an unattended run (the second: the fact is true), need the workers to declare unattended
            quiet = dict(copy.deepcopy(FACTS), unattended={'answer': False, 'why': 'the owner sits with it'})
            for block in (execution(workers='fake-bare', facts=quiet),
                          execution(shape='single', count=1, workers='fake-bare', deviation='one session first')):
                with self.subTest(shape=block['shape']):
                    self.assertIn('unattended', dict(self.lint(self.raw(block))).get('execution_capability_missing', ''))
            # the models list of the contract: the adapter's provider must list the model
            models = self.raw(execution(workers='fake-credits'))
            models['models'] = {'claude': ['claude-opus-5-5', 'claude-sonnet-5-5']}
            self.assertIn('execution_model_not_allowed', dict(self.lint(models)), 'an adapter that declares no provider is not under the list')
        unknown = self.raw(execution(workers='nobody'))
        self.assertIn('execution_adapter_unknown', dict(self.lint(unknown)))
        listed = self.raw(execution())
        listed['models'] = {'claude': ['claude-haiku-5-5']}
        self.assertIn('execution_model_not_allowed', dict(self.lint(listed)))
        listed['models'] = {'claude': ['claude-opus-5-5', 'claude-sonnet-5-5']}
        self.assertEqual([code for code, _ in self.lint(listed)], [])
        # the same refusal at propose, amend and approve
        with self.assertRaises(LedgerError) as caught:
            plans.propose(self.ledger, 'P1', unknown, AUTHOR)
        self.assertIn('execution_adapter_unknown', str(caught.exception))
        self.propose(self.raw(execution()))
        with self.assertRaises(LedgerError) as caught:
            plans.amend(self.ledger, 'P1', unknown, 'another adapter', AUTHOR)
        self.assertIn('execution_adapter_unknown', str(caught.exception))
        with patch.dict(adapters.TABLE):                                          # the adapter leaves the table after the proposal
            del adapters.TABLE['claude-code']
            contract = contracts.validate(self.raw(execution()))
            reasons = step0.evaluate(self.ledger, 'P1', 1, content_hash(contract), contract, {}, run=False)['reasons']
            self.assertIn('execution_adapter_unknown', [code for code, _ in reasons], 'approve meets the same rule')
        with self.assertRaises(executors.CapabilityMissing):
            executors.Dispatcher().send(adapters.TABLE['claude-code'], 'resume_session', 'x')
        with self.assertRaises(LedgerError):
            executors.Declaration('bad-unit', 'session', features=('token_report',), token_unit='unknown')
        with self.assertRaises(LedgerError):
            executors.Declaration('bad-coins', 'session', token_unit='coins')
        with self.assertRaises(LedgerError):
            executors.Dispatcher().send(declaration, 'subagents')                # a feature is declared, never sent

    def test_core_file_names_no_vendor(self):
        for name in ('onecrew.v2.execution', 'onecrew.v2.session_runner'):
            text = Path(self.need(name).__file__).read_text(encoding='utf-8')
            self.assertEqual(VENDORS.findall(text), [], f'{name}: the core asks declarations, never a vendor')
        table = Path(self.need('onecrew.v2.adapters').__file__).read_text(encoding='utf-8')
        self.assertTrue(VENDORS.search(table), 'the adapter table is where a vendor is named (the scan does find one)')

    def test_runner_opens_merges_checks_and_records_with_the_fake_adapter(self):
        runner, adapters = self.need('onecrew.v2.session_runner'), self.need('onecrew.v2.adapters')
        declaration, session = self.fake()
        stamp, env_file = self.base / 'stamp.txt', self.base / 'env.json'
        with patch.dict(adapters.TABLE, {'fake-credits': session}):
            self.approved(execution(workers='fake-credits'))
            doc = self.doc(('p1', ['a.txt'], {'write': {'a.txt': 'two\n'}, 'sleep': 1.5, 'stamp': str(stamp), 'answer': 'a.txt is two',
                                              'env_file': str(env_file)}),
                           ('p2', ['b.txt'], {'write': {'b.txt': 'new\n'}, 'sleep': 1.5, 'stamp': str(stamp), 'answer': 'b.txt added'}))
            result = runner.run(self.ledger, 'P1', doc)
        self.assertEqual((result['state'], result['advanced']), ('done', True))
        self.assertEqual([(p['id'], p['state'], p['spent'], p['unit']) for p in result['parts']], [('p1', 'done', 7, 'credits'), ('p2', 'done', 7, 'credits')])
        self.assertEqual(sorted(result['merged']), ['p1', 'p2'])
        self.assertEqual(result['check']['state'], 'passed')
        # opened at once (max_parallel 3, the machine runs two): each part started before the other ended
        lines = stamp.read_text(encoding='utf-8').splitlines()
        starts = [float(line.split()[1]) for line in lines if line.startswith('start')]
        ends = [float(line.split()[1]) for line in lines if line.startswith('end')]
        self.assertEqual((len(starts), len(ends)), (2, 2))
        self.assertLess(max(starts), min(ends), 'the two parts ran at the same time')
        # the merge reached the project's branch
        self.assertEqual((self.root / 'a.txt').read_text().strip(), 'two')
        self.assertTrue((self.root / 'b.txt').exists())
        self.assertNotEqual(self.git('rev-parse', 'HEAD'), self.head)
        self.assertEqual(self.git('status', '--porcelain'), '')
        # a part ran with the environment of this process plus the check marker: nothing removed
        wanted = {k.upper() for k in ownership.child_env(dict(os.environ))}
        self.assertEqual(wanted - set(json.loads(env_file.read_text(encoding='utf-8'))), set())
        self.assertEqual(len(session.opened), 2)
        # each part is a child task of the plan with one Control attempt on the old machine, settled, that its recovery path accepts
        rows = [r for r in self.attempts() if r[0].startswith('wf:')]
        self.assertEqual(len(rows), 3, 'two parts and the check')
        self.assertEqual({(r[1], r[2]) for r in rows}, {('node-run', 'settled')})
        control = Control(self.ledger)
        self.assertTrue(all(managed_executor.engine_node_attempt(control, control.attempt(r[3])) for r in rows))
        self.assertEqual({p['attempt'] for p in result['parts']} | {result['check']['attempt']}, {r[3] for r in rows})
        # the ledger holds what each part was told and what it answered
        events = self.events()
        kinds = [k for k, _ in events]
        self.assertEqual((kinds[0], kinds[-1]), ('parts.started', 'parts.finished'))
        from onecrew.v2 import exchange     # GOP38: the runner writes them through the shared door
        with self.ledger.transaction() as conn:
            records = [json.loads(r['payload']) for r in conn.execute('SELECT payload FROM events WHERE kind=? ORDER BY seq', (exchange.KIND,))]
        told = {p['to']['id']: p for p in records if p['direction'] == 'delegate'}
        answered = {p['from']['id']: p for p in records if p['direction'] == 'return'}
        self.assertEqual(json.loads(told['p1']['text'])['answer'], 'a.txt is two')
        self.assertEqual((answered['p2']['text'], answered['p2']['spent'], answered['p2']['unit'], answered['p2']['label'], answered['p2']['source']),
                         ('b.txt added', 7, 'credits', 'declared', 'fake-credits'))
        self.assertEqual(next(p for k, p in events if k == 'parts.checked')['state'], 'passed')
        self.assertEqual(sorted(p['state'] for k, p in events if k == 'parts.part_finished'), ['done', 'done'])

    def test_runner_stops_the_whole_tree_of_a_part_over_its_time(self):
        runner, adapters = self.need('onecrew.v2.session_runner'), self.need('onecrew.v2.adapters')
        declaration, session = self.fake()
        pid_file = self.base / 'grandchild.pid'
        with patch.dict(adapters.TABLE, {'fake-credits': session}):
            self.approved(execution(workers='fake-credits'))
            doc = self.doc(('p1', ['a.txt'], {'write': {'a.txt': 'two\n'}, 'child_pid_file': str(pid_file), 'sleep': 600}),
                           ('p2', ['b.txt'], {'write': {'b.txt': 'new\n'}}), minutes=0.05)
            began = time.monotonic()
            result = runner.run(self.ledger, 'P1', doc)
        self.assertLess(time.monotonic() - began, 60, 'the part over its time was stopped, not waited for')
        states = {p['id']: (p['state'], p['reason']) for p in result['parts']}
        self.assertEqual(states, {'p1': ('stopped', 'timeout'), 'p2': ('done', None)})
        grandchild = int(pid_file.read_text())
        for _ in range(50):
            if process_core.exists(grandchild) == 'dead': break
            time.sleep(0.1)
        self.assertEqual(process_core.exists(grandchild), 'dead', 'the part\'s own child process was stopped too')
        self.assertEqual(result['merged'], ['p2'])
        self.assertEqual((result['state'], result['advanced']), ('partial', False))
        self.assertEqual(self.git('rev-parse', 'HEAD'), self.head, 'a partial run does not move the project\'s branch')
        self.assertEqual(len(session.opened), 2, 'no part is opened twice')
        self.assertEqual({r[2] for r in self.attempts()}, {'settled'}, 'the Supervisor settled the stopped part too')

    def test_runner_runs_two_parts_at_once_and_a_third_waits(self):
        runner, adapters = self.need('onecrew.v2.session_runner'), self.need('onecrew.v2.adapters')
        declaration, session = self.fake()
        stamp = self.base / 'stamp.txt'
        with patch.dict(adapters.TABLE, {'fake-credits': session}):
            self.approved(execution(workers='fake-credits'))                      # max_parallel 3, count 3
            doc = self.doc(*[(pid, [name], {'write': {name: text}, 'sleep': 1.5, 'stamp': str(stamp)})
                             for pid, name, text in (('p1', 'a.txt', 'two\n'), ('p2', 'b.txt', 'new\n'), ('p3', 'c.txt', 'new\n'))])
            result = runner.run(self.ledger, 'P1', doc)
        self.assertEqual((result['state'], result['advanced']), ('done', True))
        lines = stamp.read_text(encoding='utf-8').splitlines()
        starts = sorted(float(l.split()[1]) for l in lines if l.startswith('start'))
        ends = sorted(float(l.split()[1]) for l in lines if l.startswith('end'))
        self.assertLess(starts[1], ends[0], 'two parts ran at the same time')
        self.assertGreaterEqual(starts[2], ends[0], 'the third part waited for a free slot (the old machine runs two at once)')
        self.assertEqual(next(p for k, p in self.events() if k == 'parts.started')['max_parallel'], 2, 'the ledger says how many ran at once')

    def test_runner_keeps_a_change_outside_the_part_out_of_the_merge(self):
        runner, adapters = self.need('onecrew.v2.session_runner'), self.need('onecrew.v2.adapters')
        declaration, session = self.fake()
        with patch.dict(adapters.TABLE, {'fake-credits': session}):
            self.approved(execution(workers='fake-credits'))
            result = runner.run(self.ledger, 'P1', self.doc(('p1', ['a.txt'], {'write': {'a.txt': 'two\n', 'b.txt': 'not mine\n'}})))
        part = result['parts'][0]
        self.assertEqual((part['state'], part['outside']), ('outside_scope', ['b.txt']))
        self.assertEqual((result['merged'], result['check'], result['state'], result['advanced']), ([], None, 'failed', False))
        self.assertEqual(self.git('rev-parse', 'HEAD'), self.head)
        self.assertFalse((self.root / 'b.txt').exists())

    def test_runner_refuses_before_it_creates_anything(self):
        runner, adapters = self.need('onecrew.v2.session_runner'), self.need('onecrew.v2.adapters')
        _, session = self.fake()
        _, noopen = self.fake('fake-noopen', capabilities=())
        team = execution(shape='team', count=2, deviation='the owner asked for a team',
                         facts=dict(copy.deepcopy(FACTS), unattended={'answer': False, 'why': 'the owner sits with it'}))
        two = self.doc(('p1', ['a.txt'], {}), ('p2', ['b.txt'], {}))
        with patch.dict(adapters.TABLE, {'fake-credits': session, 'fake-noopen': noopen}):
            self.approved(execution(workers='fake-credits', count=2, limits={'max_parallel': 2, 'cost_multiple': 1.5, 'fallback': 'single'}), 'P1')
            self.approved(execution(workers='fake-noopen'), 'P2')
            self.approved(team, 'P3')
            self.approved(None, 'P4')
            self.propose(dict(self.raw(execution(workers='fake-credits')), scope={'owned': list(OWNED)}), 'P5')
            self.approved(execution(workers='fake-credits'), 'P6')
        cases = [
            ('P2', two, 'parts_capability_missing', 'open_unattended'),
            ('P3', two, 'parts_team_is_interactive', None),
            ('P4', two, 'parts_no_execution', None),
            ('P5', two, 'parts_plan_not_approved', None),
            ('P1', self.doc(('p1', ['a.txt'], {}), ('p2', ['b.txt'], {}), ('p3', ['c.txt'], {})), 'parts_too_many', None),
            ('P1', self.doc(('p1', ['a.txt'], {}), ('p2', ['a.txt'], {})), 'parts_overlap', None),
            ('P1', self.doc(('p1', ['d.txt'], {})), 'parts_outside_scope', None),
            ('P1', dict(two, check=None), 'parts_bad_input', None),
            ('P1', dict(two, part_minutes=0), 'parts_bad_input', None),
            ('P1', self.doc(('p1', ['*.txt'], {})), 'parts_bad_input', None),
            ('P1', dict(two, check=['python', '-c', 'pass']), 'parts_bad_input', None),     # the old machine runs an absolute .exe only
        ]
        with patch.dict(adapters.TABLE, {'fake-credits': session, 'fake-noopen': noopen}):
            for plan, doc, code, word in cases:
                with self.subTest(code=code, plan=plan), self.assertRaises(runner.RunRefused) as caught:
                    runner.run(self.ledger, plan, doc)
                self.assertIn(code, str(caught.exception))
                if word: self.assertIn(word, str(caught.exception))
            (self.root / 'a.txt').write_text('dirty\n')
            with self.assertRaises(runner.RunRefused) as caught:
                runner.run(self.ledger, 'P1', two)
            self.assertIn('parts_dirty_project', str(caught.exception))
            (self.root / 'a.txt').write_text('one\n')
        with self.assertRaises(runner.RunRefused) as caught:                    # the adapter left the table after the approval
            runner.run(self.ledger, 'P6', two)
        self.assertIn('parts_adapter_unknown', str(caught.exception))
        self.assertEqual((session.opened, noopen.opened), ([], []))
        self.nothing_created()

    def test_an_unconfirmed_stop_is_unknown_and_never_rerun(self):
        runner, adapters = self.need('onecrew.v2.session_runner'), self.need('onecrew.v2.adapters')
        declaration, session = self.fake()
        with patch.dict(adapters.TABLE, {'fake-credits': session}):
            self.approved(execution(workers='fake-credits'))
            # the Job's stop cannot be confirmed: the Supervisor marks the attempt unknown (process_core.py:422-437)
            with patch.object(process_core.Job, 'stop', side_effect=OSError('stop not confirmed (test)')):
                result = runner.run(self.ledger, 'P1', self.doc(('p1', ['a.txt'], {'sleep': 600}), minutes=0.03))
        self.assertEqual([p['state'] for p in result['parts']], ['unknown'])
        self.assertEqual(len(session.opened), 1, 'opened once, nothing run again')
        self.assertEqual((result['state'], result['advanced']), ('failed', False))
        self.assertEqual([p['state'] for k, p in self.events() if k == 'parts.part_finished'], ['unknown'])
        self.assertEqual([r[2] for r in self.attempts() if r[0].startswith('wf:')], ['unknown'])

    def test_a_crashed_run_is_recovered_by_one_command(self):
        runner, adapters = self.need('onecrew.v2.session_runner'), self.need('onecrew.v2.adapters')
        declaration, session = self.fake()
        where = ['--project', str(self.root), '--state-root', str(self.ledger.state_root)]
        pid_file = self.base / 'grandchild.pid'
        with patch.dict(adapters.TABLE, {'fake-credits': session}):
            self.approved(execution(workers='fake-credits'))
        doc = self.doc(('p1', ['a.txt'], {'write': {'a.txt': 'two\n'}, 'child_pid_file': str(pid_file), 'sleep': 600}), minutes=5)
        # the controller is another process (this test's environment, nothing removed); it adds the same fake adapter, then runs the parts
        script = self.base / 'controller.py'
        script.write_text(
            'import json, sys\n'
            f'sys.path.insert(0, {str(Path(executors.__file__).resolve().parents[2])!r})\n'
            'from onecrew.ledger import Ledger\n'
            'from onecrew import process_core\n'
            'from onecrew.v2 import adapters, executors, session_runner\n'
            f'FAKE = {FAKE!r}\n'
            "declaration = executors.Declaration('fake-credits', 'session', ('open_unattended',), (), features=('unattended', 'observe_events', 'token_report'), token_unit='credits')\n"
            'class FakeSession(executors.Executor):\n'
            '    def __init__(self): self.declaration = declaration\n'
            "    def open_unattended(self, spec): return {'argv': [process_core.native_python(), '-c', FAKE], 'parse': json.loads}\n"
            "adapters.TABLE['fake-credits'] = FakeSession()\n"
            f'session_runner.run(Ledger({str(self.root)!r}, {str(self.ledger.state_root)!r}), "P1", {doc!r})\n', encoding='utf-8')
        controller = subprocess.Popen([process_core.native_python(), '-B', str(script)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(lambda: controller.poll() is None and controller.kill())
        for _ in range(300):
            if pid_file.exists() and pid_file.read_text().strip(): break
            time.sleep(0.1)
        grandchild = int(pid_file.read_text())
        controller.kill()                                                       # the lead's run dies mid-run
        controller.wait(timeout=30)
        for _ in range(50):
            if process_core.exists(grandchild) == 'dead': break
            time.sleep(0.1)
        self.assertEqual(process_core.exists(grandchild), 'dead', 'the part\'s tree died with its controller: no session runs on unwatched')
        self.assertEqual([r[2] for r in self.attempts() if r[0].startswith('wf:')], ['running'], 'the ledger still shows the part open')
        with patch.dict(adapters.TABLE, {'fake-credits': session}):
            with self.assertRaises(runner.RunRefused) as caught:
                runner.run(self.ledger, 'P1', self.doc(('p2', ['b.txt'], {'write': {'b.txt': 'new\n'}})))
            self.assertIn('parts_unsettled', str(caught.exception))
            self.assertIn('parts recover', str(caught.exception))
            with patch('sys.stdout', new=io.StringIO()) as out:
                code = runner.main([*where, 'parts', 'recover', 'P1'])
            self.assertEqual(code, 0, out.getvalue()[-500:])
            self.assertEqual([r[2] for r in self.attempts() if r[0].startswith('wf:')], ['settled'])
            kinds = [k for k, _ in self.events()]
            self.assertIn('parts.recovered', kinds)
            self.assertEqual(next(p for k, p in self.events() if k == 'parts.finished')['state'], 'interrupted')
            self.assertEqual(self.git('rev-parse', 'HEAD'), self.head, 'an interrupted run never moves the project\'s branch')
            self.assertEqual(runner.recover(self.ledger, 'P1')['runs'], [], 'nothing left open: recover has nothing to do')
            again = runner.run(self.ledger, 'P1', self.doc(('p2', ['b.txt'], {'write': {'b.txt': 'new\n'}}), check=CHECK.replace("'two'", "'one'")))
        self.assertEqual(again['parts'][0]['state'], 'done', 'after recovery the plan runs again')

    def test_parts_command_runs_and_shows(self):
        runner, adapters = self.need('onecrew.v2.session_runner'), self.need('onecrew.v2.adapters')
        self.assertIn('parts', cli.GROUPS)
        self.assertEqual({compat.event_class(f'parts.{k}') for k in ('started', 'exchange', 'part_finished', 'merged', 'checked', 'finished', 'recovered')}, {'A'})
        declaration, session = self.fake()
        doc = self.base / 'parts.json'
        doc.write_text(json.dumps(self.doc(('p1', ['a.txt'], {'write': {'a.txt': 'two\n'}}), ('p2', ['b.txt'], {'write': {'b.txt': 'new\n'}}))), encoding='utf-8')
        where = ['--project', str(self.root), '--state-root', str(self.ledger.state_root)]
        with patch.dict(adapters.TABLE, {'fake-credits': session}):
            self.approved(execution(workers='fake-credits'))
            with patch('sys.stdout', new=io.StringIO()) as out:
                code = runner.main([*where, 'parts', 'run', 'P1', '--file', str(doc)])
        self.assertEqual(code, 0, out.getvalue()[-500:])
        run = json.loads(out.getvalue())['run']
        with patch('sys.stdout', new=io.StringIO()) as out:
            self.assertEqual(runner.main([*where, 'parts', 'show', 'P1']), 0)
        shown = json.loads(out.getvalue())
        self.assertEqual([r['run'] for r in shown], [run])
        self.assertEqual({p['id']: (p['state'], p['spent'], p['unit'], p['attempt_status']) for p in shown[0]['parts']},
                         {'p1': ('done', 7, 'credits', 'settled'), 'p2': ('done', 7, 'credits', 'settled')})
        self.assertEqual([p['answer'] for p in shown[0]['parts']], ['done', 'done'])
        with patch('sys.stdout', new=io.StringIO()) as out:
            self.assertEqual(runner.main([*where, 'parts', 'recover', 'P1']), 0, 'nothing left open: recover has nothing to do')
        self.assertEqual([k for k, _ in self.events() if k == 'parts.recovered'], [], 'recover records nothing when nothing was open')
        with patch('sys.stdout', new=io.StringIO()) as out:                      # a refusal prints its code and exits 2
            self.assertEqual(runner.main([*where, 'parts', 'run', 'Nobody', '--file', str(doc)]), 2)
        self.assertIn('error', json.loads(out.getvalue()))

    def test_claude_adapter_opens_an_unattended_session(self):
        adapters = self.need('onecrew.v2.adapters')
        spec = {'run': 'r1', 'part': 'p1', 'workdir': str(self.base / 'wt'), 'brief': 'add b.txt', 'files': ['b.txt'], 'model': 'claude-sonnet-5-5',
                'minutes': 5}
        with patch.object(adapters.claude_cli, 'cli_argv', return_value=['cli-stand-in']) as made:
            launch = executors.Dispatcher().send(adapters.TABLE['claude-code'], 'open_unattended', spec)
        self.assertEqual(made.call_count, 1)
        self.assertEqual(made.call_args.args[0], dict(os.environ), 'the CLI is found from this process\'s environment, unchanged')
        argv = launch['argv']
        self.assertEqual(argv[0], 'cli-stand-in')
        self.assertIn('-p', argv)
        self.assertEqual(argv[argv.index('--model') + 1], 'claude-sonnet-5-5')
        self.assertEqual(argv[argv.index('--output-format') + 1], 'json')
        self.assertEqual(argv[argv.index('--permission-mode') + 1], 'acceptEdits')
        self.assertNotIn('add b.txt', argv, 'the brief goes through stdin, not the command line')
        self.assertEqual(launch['parse']('{"result": "ok", "total_cost_usd": 0.42}'), {'text': 'ok', 'spent': 0.42})
        for bad in ('not json', '{"is_error": true, "result": "limit"}'):
            with self.subTest(bad=bad), self.assertRaises(LedgerError):
                launch['parse'](bad)
        with self.assertRaises(LedgerError):                     # stopping the tree is the old machine's Job, never a vendor command
            executors.Dispatcher().send(adapters.TABLE['claude-code'], 'stop_tree', 'x')

    # ---- C: controls, green on the base too --------------------------------------------------------------------------------
    def test_old_executors_are_unchanged(self):
        self.assertEqual(executors.REGISTRY['claude-code-hook'].view(), {'executor': 'claude-code-hook', 'kind': 'external_hook', 'capabilities': [], 'measures': []})
        self.assertEqual(executors.REGISTRY['command-verifier'].view(), {'executor': 'command-verifier', 'kind': 'verifier', 'capabilities': ['measure'], 'measures': ['time']})
        with self.assertRaises(executors.CapabilityMissing):
            executors.Dispatcher().send(executors.HookAdapter(), 'stop')
        self.assertEqual(executors.hold_plan(executors.HookAdapter())['action'], 'revoke_write')

    def test_contract_without_execution_is_unchanged(self):
        validated = contracts.validate(self.raw())
        self.assertNotIn('execution', validated)
        self.assertEqual(content_hash(validated), PLAIN_SHA)
        self.assertEqual([code for code, _ in self.lint(self.raw())], [])

    def test_page_without_execution_has_no_method_line(self):
        self.propose(self.raw())
        self.assertNotIn('Cách làm:', report.render_present(self.ledger.state_root, 'P1'))
        card = next(n for n in tracking.detail(self.ledger.state_root, 'P1', comparison=False)['needs_user'] if n['kind'] == 'approve')
        self.assertFalse([line for line in card['goal_history_lines'] if line.startswith('Cách làm:')])

    def test_unknown_fields_are_still_refused(self):
        with self.assertRaises(LedgerError) as caught:
            contracts.validate(dict(self.raw(), executionx={}))
        self.assertIn('unknown fields', str(caught.exception))


if __name__ == '__main__':
    unittest.main()
