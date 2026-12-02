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
import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from onecrew.ledger import Ledger, LedgerError, content_hash
from onecrew import process_core
from onecrew.v2 import contract as contracts, executors, lint, plan as plans, report, step0, tracking, tracking_text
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
        self.assertIn('claude-code', [row['executor'] for row in executors.listing()])

    def test_fake_adapter_goes_through_the_same_core(self):
        adapters = self.need('onecrew.v2.adapters')
        declaration, session = self.fake()
        with patch.dict(adapters.TABLE, {'fake-credits': session}):
            raw = self.raw(execution(workers='fake-credits'))
            self.assertEqual([code for code, _ in self.lint(raw)], [])
            self.propose(raw)
            self.assertIn('bộ nối fake-credits', folded(report.render_present(self.ledger.state_root, 'P1')))
            row = next(r for r in executors.listing() if r['executor'] == 'fake-credits')
            self.assertEqual((row['token_unit'], row['features']), ('credits', ['observe_events', 'token_report', 'unattended']))
            dispatcher = executors.Dispatcher()
            launch = dispatcher.send(session, 'open_unattended', {'run': 'r1', 'part': 'p1', 'workdir': str(self.root), 'brief': '{}', 'files': ['a.txt'],
                                                                  'model': 'm', 'minutes': 1})
            self.assertEqual((launch['argv'][0], launch['parse']('{"answer": "x", "credits": 3}')), (process_core.native_python(), {'text': 'x', 'spent': 3}))
            self.assertEqual([(s['executor'], s['command']) for s in dispatcher.sent], [('fake-credits', 'open_unattended')])
        self.assertNotIn('fake-credits', [row['executor'] for row in executors.listing()], 'the table is back as it was')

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
        text = Path(self.need('onecrew.v2.execution').__file__).read_text(encoding='utf-8')
        self.assertEqual(VENDORS.findall(text), [], 'the core asks declarations, never a vendor')
        table = Path(self.need('onecrew.v2.adapters').__file__).read_text(encoding='utf-8')
        self.assertTrue(VENDORS.search(table), 'the adapter table is where a vendor is named (the scan does find one)')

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
