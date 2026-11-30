"""MODELCAP: a contract's `models` list is enforced before any call, and independence through Kiro is judged by the model's vendor.

No provider and no network: every model call is a fake. This module changes no environment variable; the cases that approve a temporary
root therefore pass only where the owner verbs are allowed on a temporary ledger (the environment of a OneCrew check).
"""
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from onecrew import budget_core, qc_gate
from onecrew.ledger import Ledger, LedgerError, content_hash
from onecrew.snapshots import Snapshots
from onecrew.v2 import contract as contracts, engine, internal_plan, lint, plan as plans
from onecrew.v2.metered_verifier import ProviderCall
from onecrew.v2.verifiers import advisor, reviewer
from tests.test_v2_reviewer import reviewer_milestone
from tests.test_wf_engine import node
from tests.v2_fixture import plan_json, sourced

AUTHOR = 'claude-fable-5-1'
LIST = {'codex': ['gpt-5.1', 'gpt-4.9'], 'claude': ['claude-sonnet-5-5']}
CRITERIA = [{'id': 'R1', 'question': 'Does a.txt change a line? Fail if it does not.'}]
CAPS = ['namespaced-storage', 'root-budget', 'internal-plan', 'sequential-engine']


def pinned(nid, dependencies=(), provider='codex', model='gpt-5.1', integration=False):
    item = node(nid, dependencies, integration=integration, write=() if integration else ('a.txt',))
    if model is not None: item['executor'] = {'role': 'worker', 'provider': provider, 'model': model}
    return item


def pair(**pin):
    return [pinned('C', **pin), pinned('I', ['C'], integration=True)]


class Repo(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        self.root = base / 'project'; self.root.mkdir()
        self.git('init', '-q'); self.git('config', 'user.name', 'T'); self.git('config', 'user.email', 't@localhost')
        (self.root / 'a.txt').write_text('one\n'); self.git('add', '.'); self.git('commit', '-q', '-m', 'base')
        self.ledger = Ledger(self.root, base / 'state')

    def git(self, *args):
        subprocess.check_output(['git', '-C', str(self.root), *args], stderr=subprocess.PIPE)

    def ok(self, call, *args, **kwargs):
        """A failure, not an error, where the code without the feature raises."""
        try:
            return call(*args, **kwargs)
        except Exception as error:
            self.fail(f'{type(error).__name__}: {error}')

    def refused(self, words, call, *args, **kwargs):
        try:
            call(*args, **kwargs)
        except LedgerError as error:
            self.assertIn(words, str(error))
            return error
        self.fail('not refused')

    def count(self, table, where='1'):
        with self.ledger.transaction() as conn:      # None on a ledger nothing has been written to
            if conn is None or not conn.execute("SELECT 1 FROM sqlite_master WHERE name=?", (table,)).fetchone(): return 0
            return conn.execute(f'SELECT COUNT(*) FROM {table} WHERE {where}').fetchone()[0]

    def approved_root(self, models=LIST):
        value = plan_json(scope={'owned': ['a.txt', 'b.txt']}, authority={
            'edit': True, 'commands': True, 'edit_tests': True, 'self_decide': ['Q1', 'Q2', 'Q3', 'Q4', 'Q5', 'Q9', 'Q12']},
            **({} if models is None else {'models': models}))
        self.ok(plans.propose, self.ledger, 'P1', value, 'codex', workflow=True, capabilities=CAPS)
        plans.approve(self.ledger, 'P1', 'owner', 'temporary fixture approval')
        return value

    def revise(self, nodes):
        return internal_plan.revise(self.ledger, 'P1', nodes, reason='Split work inside the approved scope', evidence=['a.txt:1'])


class ModelListContractTests(Repo):
    def value(self, **extra):
        return plan_json(milestones=[reviewer_milestone('gpt-5.1', criteria=CRITERIA, provider='codex')], **extra)

    def test_contract_keeps_a_normalized_list(self):
        listed = {'codex': ['gpt-5.1', 'gpt-4.9'], 'kiro': ['auto']}
        self.assertEqual(self.ok(contracts.validate, self.value(models=listed))['models'], listed)
        self.ok(plans.propose, self.ledger, 'P1', self.value(models=listed), AUTHOR)

    def test_list_shape_is_checked(self):
        self.ok(contracts.validate, plan_json(models={'claude': ['m%d' % n for n in range(20)]}))
        wrong = {'empty object': {}, 'not an object': ['gpt-5.1'], 'null': None, 'unknown provider': {'jev': ['jev-latest']},
                 'empty list': {'codex': []}, 'not a list': {'codex': 'gpt-5.1'}, 'twice': {'codex': ['gpt-5.1', 'gpt-5.1']},
                 'bad id': {'codex': ['--all']}, 'not text': {'codex': [5]}, 'too many': {'codex': ['m%d' % n for n in range(21)]}}
        for label, listed in wrong.items():
            with self.subTest(label):
                error = self.refused('models', contracts.validate, plan_json(models=listed))
                self.assertNotIn('unknown fields', str(error))

    def test_reviewer_outside_the_list_is_refused_at_propose(self):
        value = plan_json(milestones=[reviewer_milestone('gpt-9-nope', criteria=CRITERIA, provider='codex')], models=LIST)
        self.refused('gpt-9-nope', plans.propose, self.ledger, 'P1', value, AUTHOR)
        self.assertEqual(self.count('events'), 0)

    def test_advisor_outside_the_list_is_refused_at_propose(self):
        value = self.value(models=LIST, advisor={'provider': 'codex', 'model': 'gpt-9-nope'})
        self.refused('gpt-9-nope', plans.propose, self.ledger, 'P1', value, AUTHOR)
        self.assertEqual(self.count('events'), 0)

    def lint(self, value):
        return self.ok(lint.lint, lint.ReadOnlyLedger(self.root, self.ledger.state_root), value, AUTHOR)

    def test_lint_names_the_model_outside_the_list(self):
        value = sourced(plan_json(milestones=[reviewer_milestone('gpt-9-nope', criteria=CRITERIA, provider='codex')]), models=LIST)
        self.assertTrue(any('gpt-9-nope' in text for _, text in self.lint(value)))

    def test_lint_is_clean_for_a_consistent_list(self):
        self.assertEqual(self.lint(sourced(self.value(), models=LIST)), [])

    def test_helpers_read_the_list(self):
        allowed_models = getattr(contracts, 'allowed_models', None)
        model_allowed = getattr(contracts, 'model_allowed', None)
        self.assertTrue(allowed_models and model_allowed)
        listed, plain = contracts.validate(self.value(models=LIST)), contracts.validate(self.value())
        self.assertEqual(allowed_models(listed), LIST)
        self.assertIsNone(allowed_models(plain))
        self.assertTrue(model_allowed(listed, 'codex', 'gpt-5.1'))
        self.assertFalse(model_allowed(listed, 'codex', 'GPT-5.1'))
        self.assertFalse(model_allowed(listed, 'claude', 'gpt-5.1'))
        self.assertFalse(model_allowed(listed, 'kiro', 'gpt-5.1'))
        self.assertTrue(model_allowed(plain, 'kiro', 'anything'))

    def test_contract_without_a_list_is_unchanged(self):
        value = plan_json(milestones=[reviewer_milestone('gpt-9-nope', criteria=CRITERIA, provider='codex')])
        normalized = contracts.validate(value)
        self.assertNotIn('models', normalized)
        self.assertEqual(content_hash(normalized), content_hash(contracts.validate(normalized)))
        plans.propose(self.ledger, 'P1', value, AUTHOR)


class ModelListReviseTests(Repo):
    def assert_nothing_written(self, words, nodes):
        before = (self.count('events'), self.count('tasks'), internal_plan.current(self.ledger, 'P1')['internal_revision'])
        self.refused(words, self.revise, nodes)
        self.assertEqual((self.count('events'), self.count('tasks'), internal_plan.current(self.ledger, 'P1')['internal_revision']), before)

    def test_revise_refuses_a_node_outside_the_list(self):
        self.approved_root()
        self.assert_nothing_written('gpt-9-nope', pair(provider='kiro', model='gpt-9-nope'))

    def test_model_is_refused_before_any_acceptance_decision(self):
        self.approved_root()
        changed = {'acceptance_changed': True, 'changes': [], 'summary': 'fixture change'}
        with patch.object(internal_plan, '_finish_initial', return_value=changed), patch.object(internal_plan, 'decide') as decided:
            self.refused('gpt-9-nope', self.revise, pair(provider='kiro', model='gpt-9-nope'))
        decided.assert_not_called()

    def test_revise_refuses_an_unpinned_node(self):
        self.approved_root()
        self.assert_nothing_written('node C', [pinned('C', model=None), pinned('I', ['C'], integration=True)])

    def test_match_is_exact(self):
        self.approved_root()
        for provider, model in (('codex', 'GPT-5.1'), ('codex', 'x-gpt-5.1'), ('codex', 'gpt-5.1-x'), ('codex', 'gpt-5-1'),
                                ('codex', 'claude-sonnet-5-5'), ('kiro', 'gpt-5.1')):
            with self.subTest(provider=provider, model=model):
                self.assert_nothing_written(f'model {model} of provider {provider}', pair(provider=provider, model=model))

    def test_revise_accepts_nodes_in_the_list(self):
        self.approved_root()
        nodes = [pinned('C'), pinned('I', ['C'], provider='claude', model='claude-sonnet-5-5', integration=True)]
        self.assertEqual(self.ok(self.revise, nodes)['internal_revision'], 1)

    def test_amend_removing_a_model_blocks_dispatch_until_revise(self):
        from onecrew.control import Control, migrate
        value = self.approved_root()
        nodes = pair(model='gpt-4.9')
        self.ok(self.revise, nodes)
        plans.amend(self.ledger, 'P1', dict(value, models={'codex': ['gpt-5.1']}), 'drop a model', 'codex')
        plans.approve(self.ledger, 'P1', 'owner', 'temporary fixture approval of the amendment')
        migrate(self.ledger)
        before = self.count('tasks')

        def never(*args):
            raise AssertionError('dispatched')
        self.refused('Revise the internal plan', engine.step, self.ledger, 'P1', never, control=Control(self.ledger))
        self.assertEqual(self.count('tasks'), before)
        self.assert_nothing_written('model gpt-4.9 of provider codex', nodes)

    def test_root_without_a_list_revises_any_model(self):
        self.approved_root(models=None)
        self.assertEqual(self.revise(pair(provider='kiro', model='gpt-9-nope'))['internal_revision'], 1)
        self.assertEqual(self.revise([node('C'), node('I', ['C'], integration=True, write=())])['internal_revision'], 2)


class ModelListCallTests(Repo):
    def setUp(self):
        super().setUp()
        self.calls = []

    def fake(self, prompt, config, env, scratch, limit):
        self.calls.append(config['model'])
        return 'answer', {}, None, False, b'fixture'

    def used(self):
        with self.ledger.transaction() as conn:
            return budget_core.group(conn, plans.anchor_events(self.ledger, conn, 'P1')['task_id'])['used_calls']

    def send(self, provider, model, **kwargs):
        port = ProviderCall(self.ledger, 'P1', 'M1', call=self.fake, **kwargs)
        return port('prompt', {'provider': provider, 'model': model}, {}, self.root.parent, 1)

    def test_metered_call_outside_the_list_is_refused_before_submit(self):
        self.approved_root()
        before = (self.count('tasks'), self.used())
        error = self.refused('gpt-9-nope', self.send, 'codex', 'gpt-9-nope')
        self.assertIs(error.verifier_started, False)
        self.assertEqual(self.calls, [])
        self.assertEqual((self.count('tasks'), self.used()), before)

    def test_metered_call_in_the_list_runs(self):
        self.approved_root()
        used = self.used()
        self.ok(self.send, 'codex', 'gpt-5.1')
        self.assertEqual((self.calls, self.used()), (['gpt-5.1'], used + 1))

    def test_labelled_jev_call_is_refused(self):
        self.approved_root()
        before = (self.count('tasks'), self.used())
        error = self.refused('model jev-latest of provider jev', self.send, 'jev', 'jev-latest', label='jev')
        self.assertIs(error.verifier_started, False)
        self.assertEqual(self.calls, [])
        self.assertEqual((self.count('tasks'), self.used()), before)

    def test_label_does_not_exempt_a_job_provider(self):
        self.approved_root()
        before = (self.count('tasks'), self.used())
        error = self.refused('gpt-9-nope', self.send, 'codex', 'gpt-9-nope', label='jev')
        self.assertIs(error.verifier_started, False)
        self.assertEqual(self.calls, [])
        self.assertEqual((self.count('tasks'), self.used()), before)

    def test_root_without_a_list_calls_any_model(self):
        self.approved_root(models=None)
        self.send('codex', 'gpt-9-nope')
        self.assertEqual(self.calls, ['gpt-9-nope'])

    def test_advise_outside_the_list_is_refused_before_the_call(self):
        advisor.init_rules(self.ledger)
        self.ok(plans.propose, self.ledger, 'P1', sourced(plan_json(), models=LIST), AUTHOR)      # the rules file asks for the owner part
        events = self.count('events')
        with patch.object(advisor, 'call', side_effect=AssertionError('the advisor was called')) as called:
            self.refused('gpt-9-nope', advisor.advise, self.ledger, 'P1', 'gpt-9-nope', 'codex')
        called.assert_not_called()
        self.assertEqual(self.count('events'), events)
        self.assertEqual(self.count('events', "kind='plan.advised'"), 0)


class KiroIndependenceTests(unittest.TestCase):
    def judge(self, author, author_model, provider, model):
        event = {'author': author, **({'author_model': author_model} if author_model else {})}
        return reviewer.check_independence(event, {'provider': provider, 'model': model})

    def level(self, *args):
        try:
            return self.judge(*args)['level']
        except LedgerError:
            return 'refused'

    def test_kiro_author_running_gpt_is_same_vendor_as_codex_reviewer(self):
        self.assertEqual(self.level('kiro', 'gpt-5.1', 'codex', 'gpt-6-astra'), 'same_vendor_other_model')

    def test_kiro_author_running_claude_is_same_vendor_as_claude_reviewer(self):
        self.assertEqual(self.level('kiro', 'claude-sonnet-5', 'claude', 'claude-opus-5-5'), 'same_vendor_other_model')

    def test_kiro_author_with_the_reviewer_model_is_refused(self):
        self.assertEqual(self.level('kiro', 'gpt-6-astra', 'codex', 'gpt-6-astra'), 'refused')
        self.assertEqual(self.level('kiro', 'claude-opus-5-5', 'claude', 'claude-opus-5-5'), 'refused')

    def test_kiro_author_with_an_unknown_model_is_unknown(self):
        for model in ('auto', None):
            with self.subTest(model=model):
                self.assertEqual(self.level('kiro', model, 'codex', 'gpt-6-astra'), 'unknown_author_vendor')
        self.assertEqual(self.level('kiro', 'auto', 'claude', 'claude-opus-5-5'), 'unknown_author_vendor')

    def test_kiro_reviewer_auto_is_not_cross_vendor(self):
        result = self.judge('claude-opus-5-5', None, 'kiro', 'auto')
        self.assertEqual((result['level'], result['reviewer_vendor']), ('unknown_author_vendor', None))
        self.assertIn('reviewer', result['note'])

    def test_the_weakest_of_two_authors_is_recorded(self):
        event = {'author': 'claude-opus-5-5', 'content_author': 'kiro'}
        result = reviewer.check_independence(event, {'provider': 'codex', 'model': 'gpt-6-astra'})
        self.assertEqual(result['level'], 'unknown_author_vendor')

    def test_codex_author_codex_reviewer_other_model_unchanged(self):
        self.assertEqual(self.level('codex', 'gpt-5.1', 'codex', 'gpt-6-astra'), 'same_vendor_other_model')

    def test_kiro_reviewer_with_a_named_vendor_unchanged(self):
        self.assertEqual(self.level('codex', None, 'kiro', 'claude-haiku-4.5'), 'cross_vendor')
        self.assertEqual(self.level('claude-opus-5-5', None, 'kiro', 'claude-haiku-4.5'), 'same_vendor_other_model')

    def test_claude_author_codex_reviewer_is_cross_vendor(self):
        self.assertEqual(self.level('claude-opus-5-5', None, 'codex', 'gpt-6-astra'), 'cross_vendor')

    def test_same_vendor_without_author_model_still_refused(self):
        self.assertEqual(self.level('codex', None, 'codex', 'gpt-6-astra'), 'refused')

    def test_qc_gate_independence_unchanged(self):
        self.assertEqual(qc_gate.independence('x', 'kiro', None, 'claude', 'sonnet')['level'], 'cross_vendor')


if __name__ == '__main__':
    unittest.main()
