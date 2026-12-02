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
import subprocess
import tempfile
import unittest
from pathlib import Path

from onecrew.ledger import Ledger, LedgerError, content_hash
from onecrew.v2 import contract as contracts, lint, plan as plans, report, tracking, tracking_text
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


def execution(shape='parallel', lead='claude-code', workers='claude-code', count=3, **extra):
    value = {'shape': shape, 'facts': copy.deepcopy(FACTS), 'lead': {'adapter': lead, 'model': 'claude-opus-5-5'},
             'workers': {'adapter': workers, 'model': 'claude-sonnet-5-5', 'count': count},
             'limits': {'max_parallel': 3, 'cost_multiple': 1.5, 'fallback': 'single'}}
    value.update(extra)
    return value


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

    # ---- C: controls, green on the base too --------------------------------------------------------------------------------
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
