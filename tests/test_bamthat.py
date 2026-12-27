"""BAMTHAT: minor amendments are recorded, the rest waits, a batch page is confirmed. No model: reviews use the fake CLI of tests.test_v2_reviewer."""
import copy
import importlib.util
import io
import json
import os
import sys
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path
from unittest.mock import patch

from onecrew.ledger import LedgerError
from onecrew.v2 import acceptance_diff, compat, contract as contracts, gate, goal_exchange, goal_gate, hook_cli, lint, ownership, plan as plans, plan_cli, report, verdict
from onecrew.v2.verifiers import advisor, command, reviewer
from tests.test_v2_l1 import BAD, OK, PY, Fixture, milestone, plan_json
from tests.test_v2_reviewer import CRITERIA, FAKE, answer, reviewer_milestone, row
from tests.v2_fixture import OWNER_PART, sourced

RECORD = {'amendments': 'record-minor', 'acceptance': 'internal'}
QUESTION = CRITERIA[0]['question']
REWORDED = 'Does the diff of a.txt add exactly the line "two" at the end? fail if it does not.'
LATER = REWORDED.replace('exactly', 'only')
REQUEST = 'Thêm dòng thứ hai vào tệp mẫu.'
ASK = 'Mở tệp mẫu, bạn có thấy dòng thứ hai không?'
OTHER = [PY, '-c', 'print("a different check")']
MANUAL = {'id': 'M2', 'title': 'Owner looks', 'covers': ['O1'], 'verifier': {'type': 'owner-manual'}}
DECISION = {'id': 'D2', 'choice': 'x', 'alternative': 'y', 'cost': 'z'}
second = lambda c: c['milestones'][1]
config = lambda c, i=1: c['milestones'][i]['verifier']['config']
criteria = lambda c: config(c)['criteria']


def review(mid='M2', question=QUESTION, **extra):
    value = reviewer_milestone(criteria=[{'id': 'R1', 'question': question}, dict(CRITERIA[1])])
    return dict(value, id=mid, title='Review ' + mid, **extra)


def gated(question=QUESTION, first=None, second=None, gate=RECORD, **extra):
    value = sourced(plan_json(milestones=[first or milestone('M1'), second or review(question=question)]),       # with an origin: the owner part asks for it
                    presentation=dict(OWNER_PART, request=REQUEST), **extra)
    if gate: value['owner_gate'] = dict(gate)
    return value


def wider():
    """A change that is still the owner's alone: a file in a guarded place."""
    value = gated(); value['scope']['owned'].append('.env')
    return value


LEAD = 'claude-opus-5-5'       # an advisor is never of the maker of the revision's author, so the amendments that are talked over name the lead


def agreement(*judged):
    """What an advisor that agrees answers: every check yes, `judged` looked at."""
    value = 'EXCHANGE ' + json.dumps({'checks': {c: True for c in goal_gate.CHECKS}, 'reasons': {c: 'unchanged' for c in goal_gate.CHECKS}, 'judged': list(judged), 'points': []})
    return value, {}, None, False, value.encode()


def new(test):
    """A case of new behaviour fails by assertion where the module is missing."""
    @wraps(test)
    def run(self):
        self.assertIsNotNone(importlib.util.find_spec('onecrew.v2.amend_gate'))
        test(self)
    return run


class TestBamThat(Fixture):
    def setUp(self):
        super().setUp()
        clock = patch.object(command, 'MIN_SECONDS', 0.0); clock.start(); self.addCleanup(clock.stop)

    def start(self, name='P1', value=None):
        plans.propose(self.ledger, name, value or gated(), 'codex')
        return plans.approve(self.ledger, name, 'owner', 'said yes in chat')

    def amend(self, value, name='P1', reason='clearer question'):
        return plans.amend(self.ledger, name, value, reason, 'codex')

    def reword(self, value, name='P1', reason='clearer question'):
        """A reworded review question: it waits first, nothing is recorded; then the advisor agrees and the machine records it."""
        before = len(self.of('plan.amend_recorded', name))
        shown = plans.amend(self.ledger, name, value, reason, LEAD)
        self.assertEqual((shown['status'], shown['amend_gate']['gate']), ('proposed', 'exchange'), shown.get('amend_gate'))
        self.assertEqual(len(self.of('plan.amend_recorded', name)), before)
        with patch.object(advisor, 'call', return_value=agreement('milestones.M2')):
            self.assertIs(goal_exchange.ask(self.ledger, name)['recorded'], True)
        self.assertEqual(len(self.of('plan.amend_recorded', name)), before + 1)
        return plans.show(self.ledger, name)

    def recorded(self):
        self.start()
        return self.reword(gated(REWORDED))

    def of(self, kind, name='P1'):
        return [p for k, p in self.events(name) if k == kind]

    def no_record(self):
        self.assertNotIn('plan.amend_recorded', self.kinds())

    def state(self, name='P1'):
        with self.ledger.transaction() as conn:
            return plans.derive(self.ledger, conn, name)

    def classify(self, before, after):
        from onecrew.v2 import amend_gate
        return amend_gate.classify(before, after)

    def judge(self, change):
        before = gated(second=review(), decisions=[{'id': 'D1', 'choice': 'text', 'alternative': 'json', 'cost': 'none'}])
        before['presentation']['risk'] = ['Một rủi ro.']
        after = copy.deepcopy(before)
        change(after)
        return self.classify(contracts.validate(before), contracts.validate(after))

    def assert_record(self, change, kinds):
        got = self.judge(change)
        self.assertEqual((got['gate'], got['kinds'], got['reasons']), ('record', kinds, []))

    def assert_needs(self, change, category):
        got = self.judge(change)
        self.assertEqual(got['gate'], 'approve', got)
        self.assertIn(category, [r['category'] for r in got['reasons']], got)

    # classifier
    @new
    def test_gate_classifies_a_reworded_criterion_as_record(self):
        for question in (REWORDED, REWORDED.replace('fail if', 'Fail If')):
            self.assert_record(lambda c: criteria(c)[0].update(question=question), ['cau-soat'])

    @new
    def test_gate_classifies_review_rounds_as_record(self):
        for more in (1, 2):
            with self.subTest(more=more):
                self.assert_record(lambda c: second(c).update(max_repairs=1 + more), ['luot-soat'])
        # the default total written out is not a change of it
        self.assert_record(lambda c: (second(c).update(max_repairs=3), c.update(stop={'max_repairs_total': 8})), ['luot-soat'])
        self.assert_record(lambda c: criteria(c).append({'id': 'R3', 'question': 'Does the diff of a.txt keep line one? fail if not.'}), ['luot-soat'])
        self.assert_record(lambda c: c['milestones'].append(review('M3')), ['luot-soat'])

    @new
    def test_changing_the_total_of_repairs_is_never_only_recorded(self):
        for more, total in ((0, 9), (1, 9), (2, 10), (2, 9), (2, 7)):
            with self.subTest(more=more, total=total):
                self.assert_needs(lambda c: (second(c).update(max_repairs=1 + more), c.update(stop={'max_repairs_total': total})), 'chi-phi')

    @new
    def test_gate_classifies_appended_facts_as_record(self):
        self.assert_record(lambda c: c['presentation']['risk'].append('Rủi ro mới.'), ['su-viec'])
        self.assert_record(lambda c: second(c).update(title='Soát lại'), ['su-viec'])
        self.assert_needs(lambda c: c['decisions'].append(dict(DECISION)), 'phuong-an')

    @new
    def test_gate_names_the_category_of_every_other_change(self):
        cases = {'quyen': {
            'owned widened': lambda c: c['scope']['owned'].append('b.txt'),
            'authority': lambda c: c.update(authority={'edit': True}),
            'owner_gate': lambda c: c.update(owner_gate=dict(RECORD, amendments='approve-all'))}, 'pham-vi': {
            'non_goals': lambda c: c['non_goals'].append('No more'),
            'items': lambda c: c['items'][0].update(title='Do something else'),
            'output': lambda c: c['output'].__setitem__(0, 'Another result')}, 'chi-phi': {
            'budget': lambda c: c['budget'].update(max_calls=101),
            'stop': lambda c: c.update(stop={'max_repairs_total': 9}),
            'max_stuck': lambda c: c.update(stop={'max_stuck': 4}),
            'max_minutes': lambda c: config(c).update(max_minutes=6),
            'model': lambda c: config(c).update(model='claude-sonnet-5-5'),
            'three more rounds': lambda c: second(c).update(max_repairs=4),
            'command rounds': lambda c: c['milestones'][0].update(max_repairs=2)}, 'phuong-an': {
            'argv': lambda c: config(c, 0).update(argv=OTHER),
            'inputs': lambda c: config(c, 0).update(inputs=['a.txt']),
            'title': lambda c: c.update(title='Another title'),
            'added decision': lambda c: c['decisions'].append(dict(DECISION)),
            'changed decision': lambda c: c['decisions'][0].update(choice='other'),
            'covers': lambda c: second(c).update(covers=[]),
            'milestone order': lambda c: c['milestones'].reverse(),
            'milestone removed': lambda c: c['milestones'].pop(),
            'command added': lambda c: c['milestones'].append(milestone('M3')),
            'review inserted first': lambda c: c['milestones'].insert(0, review('M3')),
            'user_sees': lambda c: c['presentation'].update(user_sees=['Khác.']),
            'risk rewritten': lambda c: c['presentation'].update(risk=['Khác.'])}}
        for category, group in cases.items():
            for name, change in group.items():
                with self.subTest(name): self.assert_needs(change, category)
        plain = contracts.validate(gated())
        got = self.classify(plain, dict(plain, something_new=True))
        self.assertEqual((got['gate'], got['reasons'][0]['category']), ('approve', 'phuong-an'))
        self.assertIn('does not know', got['reasons'][0]['why'])

    @new
    def test_gate_needs_approval_when_a_criterion_loses_fail_if_is_dropped_or_reordered(self):
        self.assert_needs(lambda c: criteria(c)[0].update(question='Does the diff of a.txt add the line "two"?'), 'phuong-an')
        self.assert_needs(lambda c: criteria(c).pop(), 'phuong-an')
        self.assert_needs(lambda c: criteria(c).reverse(), 'phuong-an')
        self.assert_needs(lambda c: criteria(c).append({'id': 'R3', 'question': 'Does the diff of a.txt keep line one?'}), 'phuong-an')
        before = contracts.validate(gated())
        after = copy.deepcopy(before)
        criteria(after).append(dict(criteria(after)[0]))                   # an id given twice (validate refuses it, the classifier too)
        self.assertEqual(self.classify(before, after)['gate'], 'approve')

    @new
    def test_mixed_amendment_needs_approval_and_lists_every_reason(self):
        def change(c):
            criteria(c)[0]['question'] = REWORDED
            c['scope']['owned'].append('b.txt'); c['budget']['time'] = 121
        got = self.judge(change)
        self.assertEqual((got['gate'], got['kinds']), ('approve', ['cau-soat']))
        self.assertEqual(sorted((r['category'], r['path']) for r in got['reasons']), [('chi-phi', 'budget'), ('quyen', 'scope.owned')])

    # recording
    @new
    def test_recorded_amendment_runs_on_without_a_new_approval(self):
        shown = self.recorded()
        self.assertEqual((shown['status'], shown['latest_revision'], shown['recorded_revision'], shown['based_on_owner_revision']), ('approved', 2, 2, 1))
        self.assertEqual((shown['approved_revision'], shown['owner_approved_revision']), (1, 1))      # approved is the owner's revision only
        self.assertIs(shown['approved_by_owner'], False)
        self.assertEqual([p['kinds'] for p in self.of('plan.amend_recorded')], [['cung-muc-tieu']])
        self.assertNotIn('frozen', shown)
        verdict.run(self.ledger, 'P1', 'M1', self.root)
        self.assertEqual([(v['revision'], v['milestone'], v['result']) for v in self.state()['verdicts']], [(2, 'M1', 'pass')])
        exported = json.loads((Path(self.root) / '.onecrew' / 'active-plan.json').read_text(encoding='utf-8'))
        self.assertEqual((exported['revision'], exported['status']), (2, 'approved'))

    @new
    def test_recorded_amendment_writes_no_owner_approval(self):
        self.recorded()
        self.assertEqual([(p['revision'], p['by']) for p in self.of('plan.approved')], [(1, 'owner')])
        self.assertEqual([(p['revision'], p['owner_revision'], p['by'], p['kinds'], p['reasons']) for p in self.of('plan.amend_recorded')],
                         [(2, 1, 'machine', ['cung-muc-tieu'], [])])
        self.assertNotIn('plan.accepted', self.kinds())
        self.assertEqual((compat.event_class('plan.amend_recorded'), compat.event_class('plan.batch_seen')), ('B', 'B'))
        with self.assertRaises(LedgerError): compat.check_write('plan.amend_recorded', {}, 'plan:old')
        state = self.state()
        running = state['approved']
        self.assertEqual((state['owner_approved']['revision'], running['recorded'], running['by'], running['based_on_owner_revision']), (1, True, 'machine', 1))
        self.assertNotIn('reference', running)                                  # none of the owner's words or session travel to the record
        self.assertFalse([k for k in running if 'session' in k])
        self.assertNotIn('said yes in chat', json.dumps(running, ensure_ascii=False))

    @new
    def test_amendment_that_needs_approval_waits_and_names_categories(self):
        self.start()
        shown = self.amend(wider())
        self.assertEqual((shown['status'], shown['amend_gate']['gate'], shown['amend_gate']['categories']), ('proposed', 'approve', ['quyen']))
        self.no_record()
        self.assertEqual(self.of('plan.amended')[-1]['gate'], {'gate': 'approve', 'kinds': [], 'categories': ['quyen']})

    @new
    def test_a_plain_file_added_to_scope_waits_for_the_advisor_not_the_owner(self):
        self.start()
        value = gated(); value['scope']['owned'].append('b.txt')
        shown = self.amend(value, reason='one more file')
        self.assertEqual((shown['status'], shown['amend_gate']['gate'], shown['approved_revision']), ('proposed', 'exchange', 1))
        self.no_record()

    @new
    def test_recorded_chain_is_compared_with_the_owner_approved_revision(self):
        self.start()
        self.assertEqual(self.amend(gated(second=review(max_repairs=3)))['status'], 'approved')
        shown = self.amend(gated(second=review(max_repairs=4)))
        self.assertEqual((shown['status'], shown['amend_gate']['categories']), ('proposed', ['chi-phi']))
        self.assertEqual([p['revision'] for p in self.of('plan.amend_recorded')], [2])
        self.assertEqual(self.of('plan.amended')[-1]['acceptance_diff']['compared_with'], 1)

    @new
    def test_a_recorded_baseline_keeps_the_tree_and_not_who(self):
        self.start()
        payload = {'plan': 'P1', 'revision': 1, 'from_commit': 'c' * 40, 'tree': 'd' * 40, 'source': 'owner-recorded baseline',
                   'by': 'owner', 'reference': 'said yes to the base', 'actor': 'owner-terminal'}
        task = self.state()['task_id']
        with self.ledger.transaction(write=True) as conn:
            plans.emit(self.ledger, conn, task, plans.BASELINE_KIND, payload)
        self.reword(gated(REWORDED))
        state = self.state()
        self.assertEqual(sorted(state['approved']['baseline']), ['from_commit', 'plan', 'revision', 'source', 'tree'])
        self.assertEqual(state['owner_approved']['baseline']['reference'], 'said yes to the base')      # the owner's own approval is untouched

    @new
    def test_no_record_while_a_revision_waits_for_the_owner(self):
        self.start()
        self.assertEqual(self.amend(wider())['status'], 'proposed')
        shown = self.amend(gated(REWORDED))                                     # minor against the owner's revision, but revision 2 still waits
        self.assertEqual((shown['status'], shown['amend_gate']['gate'], shown['amend_gate']['behind']), ('proposed', 'approve', 2))
        self.no_record()
        self.assertIn('bản 2 trước đó còn chờ bạn duyệt', ' '.join(self.present().split()))

    @new
    def test_an_added_review_needs_an_approved_reviewer(self):
        before = contracts.validate(gated(second=milestone('M2')))              # the owner approved no review at all
        after = copy.deepcopy(before)
        after['milestones'].append(contracts.validate(gated(second=review('M3')))['milestones'][1])
        got = self.classify(before, after)
        self.assertEqual((got['gate'], [r['category'] for r in got['reasons']]), ('approve', ['chi-phi']))

    @new
    def test_the_page_sha_binds_revision_contract_and_artifact_in_full(self):
        item = {'type': 'internal', 'anchor': 'plan-ns:N1', 'revision': 1, 'sha': 'a' * 64, 'artifact': 'b' * 40, 'line': 'x'}
        for key, other in (('revision', 2), ('sha', 'a' * 63 + 'b'), ('artifact', 'b' * 39 + 'c')):
            with self.subTest(key):
                self.assertNotEqual(report.page_sha([item]), report.page_sha([dict(item, **{key: other})]))

    @new
    def test_a_record_does_not_give_repair_rounds_back(self):
        first = milestone('M1', BAD, max_repairs=1)
        self.start(value=gated(first=first))
        verdict.run(self.ledger, 'P1', 'M1', self.root)
        shown = self.reword(gated(REWORDED, first=first))
        self.assertEqual((shown['status'], shown['milestones'][0]['failures'], shown['milestones'][0]['repairs_left']), ('approved', 1, 0))
        self.assertEqual(verdict.run(self.ledger, 'P1', 'M1', self.root)['status'], 'stopped_with_report')

    @new
    def test_never_records_on_a_stopped_plan(self):
        first = milestone('M1', BAD, max_repairs=0)
        self.start(value=gated(first=first))
        self.assertEqual(verdict.run(self.ledger, 'P1', 'M1', self.root)['status'], 'stopped_with_report')
        shown = self.amend(gated(REWORDED, first=first))
        self.assertEqual((shown['status'], shown['amend_gate']['gate']), ('proposed', 'approve'))
        self.assertEqual(self.amend(gated(LATER, first=first))['status'], 'proposed')      # the pending revision does not unlock it
        self.no_record()

    @new
    def test_owner_approval_of_a_recorded_revision_is_a_real_approval(self):
        self.recorded()
        self.assertEqual(len(report.batch_items(self.ledger.state_root, self.ledger.project_id)), 1)
        shown = plans.approve(self.ledger, 'P1', 'owner', 'I read it')
        self.assertEqual((shown['approved_revision'], shown['owner_approved_revision'], shown['approved_by_owner']), (2, 2, True))
        self.assertEqual([p['revision'] for p in self.of('plan.approved')], [1, 2])
        self.assertEqual(report.batch_items(self.ledger.state_root, self.ledger.project_id), [])
        self.assertNotIn('recorded', self.state()['approved'])

    @new
    def test_rule_follows_the_contract_the_owner_approved(self):
        self.start(value=gated(gate=None))
        shown = self.amend(gated(REWORDED))
        self.assertEqual((shown['status'], shown['amend_gate']['categories']), ('proposed', ['quyen']))
        plans.approve(self.ledger, 'P1', 'owner', 'yes, record minor changes')
        self.assertEqual(self.reword(gated(LATER))['status'], 'approved')

    @new
    def test_contract_with_approve_all_never_records(self):
        gate = dict(RECORD, amendments='approve-all')
        self.start(value=gated(gate=gate))
        shown = self.amend(gated(REWORDED, gate=gate))
        self.assertEqual((shown['status'], shown['amend_gate']['gate']), ('proposed', 'approve'))
        self.no_record()

    # batch page
    def fake_reviewer(self):
        fake = Path(self.temp.name) / 'fake'; fake.mkdir()
        (fake / 'claude.py').write_text(FAKE, encoding='utf-8')
        (fake / 'answer.txt').write_text(answer(row('R1'), row('R2')), encoding='utf-8')
        patcher = patch.object(reviewer, 'cli_argv', lambda env: [sys.executable, str(fake / 'claude.py')])
        patcher.start(); self.addCleanup(patcher.stop)

    def finished_internal(self, name='N1'):
        self.fake_reviewer()
        self.start(name, gated(first=review('M1'), second=milestone('M2')))
        (self.root / 'a.txt').write_text('one\ntwo\n')
        verdict.run(self.ledger, name, 'M1', self.root)
        shown = verdict.run(self.ledger, name, 'M2', self.root)
        self.assertEqual([m['state'] for m in shown['milestones']], ['passed', 'passed'])

    def waiting(self):
        """A finished internal plan N1, a recorded amendment on P1 (internal, unfinished) and a visible plan V1 whose milestones all passed."""
        self.finished_internal()
        visible = gated(first=milestone('M1'), second=MANUAL, gate=dict(RECORD, acceptance='visible'))
        visible['presentation']['acceptance_steps'] = [ASK]
        self.start('V1', visible)
        verdict.run(self.ledger, 'V1', 'M1', self.root)
        verdict.record(self.ledger, 'V1', 'M2', 'pass', 'owner', None, self.tree(), b'seen', 'looked')
        self.recorded()

    def page(self):
        return report.render_batch(self.ledger.state_root, self.ledger.project_id, self.ledger.project)

    def sha(self):
        return self.page().splitlines()[-1].split()[-1]

    def confirm_command(self, sha):
        """The command itself: (exit code, calls of sync_refusals, output)."""
        with patch.object(gate, 'sync_refusals') as sync, redirect_stdout(io.StringIO()) as out:
            code = plan_cli.main(['--project', str(self.ledger.project), '--state-root', str(self.ledger.state_root),
                                  'plan', 'batch-confirm', '--by', 'owner', '--reference', 'seen', '--page-sha', sha])
        return code, sync.call_count, out.getvalue()

    def event_count(self):
        with self.ledger.transaction() as conn:
            return conn.execute('SELECT COUNT(*) FROM events').fetchone()[0]

    @new
    def test_batch_lists_one_line_per_recorded_amendment_and_finished_internal_plan(self):
        self.start('E1', gated())                                               # a plan with nothing recorded and nothing finished
        self.assertIn('Không có gì chờ', self.page())
        self.waiting()
        before = len(self.events('N1')) + len(self.events('P1'))
        lines = self.page().splitlines()
        self.assertEqual(len(lines), 4, lines)                                  # title, two items, page-sha
        recorded = next(l for l in lines if 'ghi sổ' in l)
        for words in ('P1', 'bản 1 → 2', 'mục đích không đổi, lead và cố vấn đồng ý', 'clearer question', QUESTION, REWORDED):
            self.assertIn(words, recorded)
        internal = next(l for l in lines if 'nội bộ' in l)
        for words in ('N1', REQUEST, 'M1, M2'):
            self.assertIn(words, internal)
        self.assertFalse([l for l in lines[1:] if 'V1' in l])
        self.assertRegex(lines[-1], r'^page-sha: [0-9a-f]{64}$')
        self.assertEqual(len(self.events('N1')) + len(self.events('P1')), before)    # reading writes nothing

    @new
    def test_batch_confirm_is_an_owner_verb(self):
        for form in (('plan', 'batch-confirm'), ('owner', 'batch-confirm')):
            self.assertIn(form, ownership.OWNER_VERBS)
            self.assertIn(' '.join(form), hook_cli.OWNER_DENY)
        with self.assertRaises(LedgerError): plans.batch_confirm(self.ledger, 'claude', 'r', 'a' * 64)
        with patch.dict(os.environ, {'CLAUDE_CODE_CHILD_SESSION': '1'}):
            with self.assertRaises(LedgerError) as caught: plans.batch_confirm(self.ledger, 'owner', 'r', 'a' * 64)
        self.assertIn('refused', str(caught.exception))

    @new
    def test_batch_confirm_refuses_a_page_sha_that_differs_and_writes_nothing(self):
        self.waiting()
        old = self.sha()
        self.reword(gated(LATER))                                               # the page changed after the owner read it
        before = (self.kinds('P1'), self.kinds('N1'))
        for sha in (old, 'a' * 64):
            with self.assertRaises(LedgerError): plans.batch_confirm(self.ledger, 'owner', 'seen', sha)
        self.assertEqual((self.kinds('P1'), self.kinds('N1')), before)
        count = self.event_count()
        code, synced, out = self.confirm_command(old)                           # refused before any sync
        self.assertEqual((code, synced, self.event_count()), (2, 0, count))
        self.assertIn('Nothing was written', out)

    @new
    def test_batch_confirm_refuses_a_page_that_changes_before_the_write(self):
        self.waiting()
        sha, real, calls, after_amend = self.sha(), report.batch_items, [], []

        def interleaved(*args):
            items = real(*args)
            calls.append(1)
            if len(calls) == 2:         # the command checked, batch_confirm checked once; another writer comes before the write transaction
                self.reword(gated(LATER))
                after_amend.append(self.event_count())
            return items

        with patch.object(report, 'batch_items', interleaved):
            code, synced, out = self.confirm_command(sha)
        self.assertEqual((code, len(calls), synced), (2, 3, 0))                 # refused by the third check, inside the transaction
        self.assertIn('Nothing was written', out)
        self.assertEqual([self.event_count()], after_amend)
        self.assertNotIn('plan.batch_seen', self.kinds('P1'))
        self.assertNotIn('plan.accepted', self.kinds('N1'))

    @new
    def test_a_null_or_unknown_key_is_never_only_recorded(self):
        base = contracts.validate(gated(second=review()))
        added = copy.deepcopy(contracts.validate(gated(second=review('M3')))['milestones'][1])
        add = lambda **extra: lambda c: c['milestones'].append(dict(added, **extra))
        verifier = lambda **extra: add(verifier=dict(added['verifier'], **extra))
        changes = {'presentation': lambda c: c['presentation'].update(extra=None),
                   'presentation null': lambda c: c.update(presentation=None),
                   'scope': lambda c: c['scope'].update(extra=None),
                   'stop': lambda c: c.update(stop=dict(c.get('stop') or {}, extra=None)),
                   'milestone': lambda c: second(c).update(extra=None),
                   'verifier': lambda c: second(c)['verifier'].update(extra=None),
                   'config': lambda c: config(c).update(extra=None),
                   'added milestone': add(extra=None),
                   'added verifier null': verifier(extra=None),
                   'added verifier value': verifier(extra='x'),
                   'added config null': verifier(config=dict(added['verifier']['config'], auth=None))}
        control = copy.deepcopy(base); control['milestones'].append(copy.deepcopy(added))
        self.assertEqual(self.classify(base, control)['gate'], 'record')                # the same added review without the stray key
        for name, change in changes.items():
            with self.subTest(name):
                after = copy.deepcopy(base)
                change(after)
                self.assertEqual(self.classify(base, after)['gate'], 'approve')

    @new
    def test_batch_confirm_records_seen_and_accepts_internal_plans(self):
        self.waiting()
        sha = self.sha()
        got = plans.batch_confirm(self.ledger, 'owner', 'release dev37', sha)
        self.assertEqual((got['seen'], [a['plan'] for a in got['accepted']], got['refused']), ([{'plan': 'P1', 'revision': 2}], ['N1'], []))
        self.assertEqual([(p['revision'], p['page_sha'], p['reference'], p['by']) for p in self.of('plan.batch_seen')], [(2, sha, 'release dev37', 'owner')])
        self.assertEqual([(p['by'], p['reference']) for p in self.of('plan.accepted', 'N1')], [('owner', 'gộp: release dev37')])
        self.assertNotIn('plan.accepted', self.kinds('P1'))
        self.assertIn('Không có gì chờ', self.page())

    # plan lint
    def codes(self, value):
        reasons, warnings = lint.check(self.ledger, value)
        return [c for c, _ in reasons], [c for c, _ in warnings]

    @new
    def test_lint_internal_plan_refuses_an_owner_step_and_needs_review(self):
        self.assertIn('owner_gate_internal_owner_manual', self.codes(gated(first=review('M1'), second=MANUAL))[0])
        self.assertIn('owner_gate_internal_no_review', self.codes(gated(second=milestone('M2')))[0])
        self.assertEqual(self.codes(gated())[0], [])
        with self.assertRaises(LedgerError) as caught: plans.propose(self.ledger, 'P9', gated(second=milestone('M2')), 'codex')
        self.assertIn('owner_gate_internal_no_review', str(caught.exception))

    @new
    def test_lint_visible_plan_needs_an_owner_step_and_one_question(self):
        def value(steps, last=MANUAL):
            out = gated(second=last, gate=dict(RECORD, acceptance='visible')); out['presentation']['acceptance_steps'] = steps
            return out
        self.assertIn('owner_gate_visible_no_owner_step', self.codes(value(['Bạn thấy không?'], review()))[0])
        for steps in (['Bạn thấy không?', 'Còn gì không?'], ['Mở tệp mẫu.']):
            self.assertIn('owner_gate_visible_question', self.codes(value(steps))[0])
        self.assertEqual(self.codes(value([ASK]))[0], [])

    @new
    def test_lint_warns_owner_gate_missing_only_with_owner_rules(self):
        value = sourced(plan_json())
        self.assertNotIn('owner_gate_missing', self.codes(value)[1])
        advisor.init_rules(self.ledger)
        reasons, warnings = self.codes(value)
        self.assertEqual(reasons, [])
        self.assertIn('owner_gate_missing', warnings)

    # pages
    def present(self, name='P1'):
        return report.render_present(self.ledger.state_root, name, project_id=self.ledger.project_id)

    def digest(self):
        return report.render_digest(self.ledger.state_root).splitlines()

    def line(self, start):
        return next(l for l in self.digest() if l.startswith(start))

    @new
    def test_present_says_recorded_and_waits_for_batch(self):
        self.recorded()
        page = ' '.join(self.present().split())
        for words in ('GHI SỔ', 'mục đích không đổi, lead và cố vấn đồng ý', 'theo lời duyệt bản 1', 'chờ xem gộp lúc phát hành', 'Bản đã duyệt: 1', 'bản 1 → bản 2'):
            self.assertIn(words, page)
        needs = next(l for l in self.present().splitlines() if l.startswith('Cần bạn làm'))
        self.assertNotIn('duyệt', needs)
        self.assertIn('máy ghi sổ, chạy theo lời duyệt bản 1', self.present().splitlines()[0])      # the heading too
        self.assertNotIn('trạng thái approved', page)
        self.assertIn('máy ghi sổ, chạy theo lời duyệt bản 1', self.line('P1'))
        self.assertNotIn('approved', self.line('P1'))
        value = gated(REWORDED); value['scope']['owned'].append('.env')         # a change that waits, on top of the record
        shown = self.amend(value)
        self.assertEqual((shown['approved_revision'], shown['recorded_revision'], shown['frozen']['approved_revision'], shown['frozen']['recorded_revision']),
                         (1, 2, 1, 2))
        page = ' '.join(self.present().split())
        for words in ('ĐỔI SO VỚI BẢN ĐÃ DUYỆT (bản 1 → bản 3)', 'trên bản 2 (máy ghi sổ, chạy theo lời duyệt bản 1)'):
            self.assertIn(words, page)

    @new
    def test_present_names_the_categories_of_a_waiting_amendment(self):
        self.start()
        value = wider(); value['budget']['time'] = 121
        self.amend(value)
        page = ' '.join(self.present().split())
        self.assertIn('cần bạn duyệt vì: quyền / chi phí', page)
        self.assertIn('Cần bạn làm: duyệt bản 2', page)

    @new
    def test_digest_counts_the_batch_and_internal_plans_wait_for_it(self):
        self.finished_internal()
        self.recorded()
        self.assertIn('xem gộp lúc phát hành', self.line('N1'))
        self.assertNotIn('nghiệm thu', self.line('N1'))
        self.assertEqual(self.digest()[-1], 'Chờ xem gộp lúc phát hành: 1 bản sửa ghi sổ, 1 việc nội bộ')

    # controls: what must not change
    def test_without_owner_gate_every_amendment_waits_as_before(self):
        self.start(value=gated(gate=None))
        shown = self.amend(gated(REWORDED, gate=None))
        self.assertEqual((shown['status'], shown['approved_revision']), ('proposed', 1))
        self.assertNotIn('amend_gate', shown)
        self.no_record()
        self.assertNotIn('gate', self.of('plan.amended')[0])

    def test_classify_contract_still_counts_a_reworded_criterion_as_acceptance(self):
        before = contracts.validate(gated(gate=None))
        after = contracts.validate(gated(REWORDED, gate=None))
        self.assertEqual(acceptance_diff.classify_contract(before, after)['classification'], 'U1')

    def test_visible_plan_without_owner_gate_still_asks_for_acceptance(self):
        self.start(value=plan_json())
        verdict.run(self.ledger, 'P1', 'M1', self.root)
        self.assertIn('nghiệm thu', self.line('P1'))
        self.assertFalse([l for l in self.digest() if 'xem gộp' in l])

    def test_plain_contract_validates_without_owner_gate(self):
        self.assertNotIn('owner_gate', contracts.validate(plan_json()))
