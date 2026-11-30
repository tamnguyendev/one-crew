"""BAMTHAT: the owner clicks only for a real decision. A minor amendment is recorded and runs on under the owner's earlier approval, anything else
waits and names its category, internal plans and recorded amendments are confirmed on one batch page. No model is called: where a review has to
have passed, the Claude CLI is the fake script of tests.test_v2_reviewer. Every case of new behaviour first asserts that the new module exists."""
import copy
import importlib.util
import io
import json
import os
import sys
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from onecrew.ledger import LedgerError
from onecrew.v2 import acceptance_diff, compat, contract as contracts, gate, hook_cli, lint, ownership, plan as plans, plan_cli, report, verdict
from onecrew.v2.verifiers import advisor, command, reviewer
from tests.test_v2_l1 import BAD, OK, PY, Fixture, milestone, plan_json
from tests.test_v2_reviewer import CRITERIA, FAKE, answer, reviewer_milestone, row
from tests.v2_fixture import OWNER_PART, sourced

RECORD = {'amendments': 'record-minor', 'acceptance': 'internal'}
QUESTION = CRITERIA[0]['question']
REWORDED = 'Does the diff of a.txt add exactly the line "two" at the end? fail if it does not.'
REQUEST = 'Thêm dòng thứ hai vào tệp mẫu.'
OTHER = [PY, '-c', 'print("a different check")']


def review(mid='M2', question=QUESTION, **extra):
    value = reviewer_milestone(criteria=[{'id': 'R1', 'question': question}, dict(CRITERIA[1])])
    return dict(value, id=mid, title='Review ' + mid, **extra)


def gated(question=QUESTION, first=None, second=None, gate=RECORD, **extra):
    value = sourced(plan_json(milestones=[first or milestone('M1'), second or review(question=question)]),       # with an origin: the owner part asks for it
                    presentation=dict(OWNER_PART, request=REQUEST), **extra)
    if gate: value['owner_gate'] = dict(gate)
    return value


class TestBamThat(Fixture):
    def setUp(self):
        super().setUp()
        clock = patch.object(command, 'MIN_SECONDS', 0.0); clock.start(); self.addCleanup(clock.stop)

    def new_module(self):
        self.assertIsNotNone(importlib.util.find_spec('onecrew.v2.amend_gate'))

    def start(self, name='P1', value=None):
        plans.propose(self.ledger, name, value or gated(), 'codex')
        return plans.approve(self.ledger, name, 'owner', 'said yes in chat')

    def amend(self, value, name='P1', reason='clearer question'):
        return plans.amend(self.ledger, name, value, reason, 'codex')

    def state(self, name='P1'):
        with self.ledger.transaction() as conn:
            return plans.derive(self.ledger, conn, name)

    def judge(self, change):
        from onecrew.v2 import amend_gate
        before = gated(second=review(), decisions=[{'id': 'D1', 'choice': 'text', 'alternative': 'json', 'cost': 'none'}])
        before['presentation']['risk'] = ['Một rủi ro.']
        after = copy.deepcopy(before)
        change(after)
        return amend_gate.classify(contracts.validate(before), contracts.validate(after))

    def assert_record(self, change, kinds):
        got = self.judge(change)
        self.assertEqual((got['gate'], got['kinds'], got['reasons']), ('record', kinds, []))

    def assert_needs(self, change, category):
        got = self.judge(change)
        self.assertEqual(got['gate'], 'approve', got)
        self.assertIn(category, [r['category'] for r in got['reasons']], got)

    # ---- the classifier --------------------------------------------------------------------------------------------------
    def test_gate_classifies_a_reworded_criterion_as_record(self):
        self.new_module()
        self.assert_record(lambda c: c['milestones'][1]['verifier']['config']['criteria'][0].update(question=REWORDED), ['cau-soat'])
        self.assert_record(lambda c: c['milestones'][1]['verifier']['config']['criteria'][0].update(question=REWORDED.replace('fail if', 'Fail If')), ['cau-soat'])

    def test_gate_classifies_review_rounds_as_record(self):
        self.new_module()
        for more in (1, 2):
            with self.subTest(more=more):
                self.assert_record(lambda c: c['milestones'][1].update(max_repairs=1 + more), ['luot-soat'])
        # the default total written out is not a change of it
        self.assert_record(lambda c: (c['milestones'][1].update(max_repairs=3), c.update(stop={'max_repairs_total': 8})), ['luot-soat'])
        self.assert_record(lambda c: c['milestones'][1]['verifier']['config']['criteria'].append(
            {'id': 'R3', 'question': 'Does the diff of a.txt keep line one? fail if not.'}), ['luot-soat'])
        self.assert_record(lambda c: c['milestones'].append(review('M3')), ['luot-soat'])

    def test_changing_the_total_of_repairs_is_never_only_recorded(self):
        self.new_module()
        for more, total in ((0, 9), (1, 9), (2, 10), (2, 9), (2, 7)):
            with self.subTest(more=more, total=total):
                self.assert_needs(lambda c: (c['milestones'][1].update(max_repairs=1 + more), c.update(stop={'max_repairs_total': total})), 'chi-phi')

    def test_gate_classifies_appended_facts_as_record(self):
        self.new_module()
        self.assert_record(lambda c: c['presentation']['risk'].append('Rủi ro mới.'), ['su-viec'])
        self.assert_record(lambda c: c['milestones'][1].update(title='Soát lại'), ['su-viec'])
        self.assert_needs(lambda c: c['decisions'].append({'id': 'D2', 'choice': 'x', 'alternative': 'y', 'cost': 'z'}), 'phuong-an')

    def test_gate_names_the_category_of_every_other_change(self):
        self.new_module()
        config = lambda c, i=1: c['milestones'][i]['verifier']['config']
        cases = {
            'owned widened': (lambda c: c['scope']['owned'].append('b.txt'), 'quyen'),
            'authority': (lambda c: c.update(authority={'edit': True}), 'quyen'),
            'owner_gate': (lambda c: c.update(owner_gate=dict(RECORD, amendments='approve-all')), 'quyen'),
            'non_goals': (lambda c: c['non_goals'].append('No more'), 'pham-vi'),
            'items': (lambda c: c['items'][0].update(title='Do something else'), 'pham-vi'),
            'output': (lambda c: c['output'].__setitem__(0, 'Another result'), 'pham-vi'),
            'budget': (lambda c: c['budget'].update(max_calls=101), 'chi-phi'),
            'stop': (lambda c: c.update(stop={'max_repairs_total': 9}), 'chi-phi'),
            'max_stuck': (lambda c: c.update(stop={'max_stuck': 4}), 'chi-phi'),
            'max_minutes': (lambda c: config(c).update(max_minutes=6), 'chi-phi'),
            'model': (lambda c: config(c).update(model='claude-sonnet-5-5'), 'chi-phi'),
            'three more rounds': (lambda c: c['milestones'][1].update(max_repairs=4), 'chi-phi'),
            'command rounds': (lambda c: c['milestones'][0].update(max_repairs=2), 'chi-phi'),
            'argv': (lambda c: config(c, 0).update(argv=OTHER), 'phuong-an'),
            'inputs': (lambda c: config(c, 0).update(inputs=['a.txt']), 'phuong-an'),
            'title': (lambda c: c.update(title='Another title'), 'phuong-an'),
            'added decision': (lambda c: c['decisions'].append({'id': 'D2', 'choice': 'x', 'alternative': 'y', 'cost': 'z'}), 'phuong-an'),
            'changed decision': (lambda c: c['decisions'][0].update(choice='other'), 'phuong-an'),
            'covers': (lambda c: c['milestones'][1].update(covers=[]), 'phuong-an'),
            'milestone order': (lambda c: c['milestones'].reverse(), 'phuong-an'),
            'milestone removed': (lambda c: c['milestones'].pop(), 'phuong-an'),
            'command added': (lambda c: c['milestones'].append(milestone('M3')), 'phuong-an'),
            'review inserted first': (lambda c: c['milestones'].insert(0, review('M3')), 'phuong-an'),
            'user_sees': (lambda c: c['presentation'].update(user_sees=['Khác.']), 'phuong-an'),
            'risk rewritten': (lambda c: c['presentation'].update(risk=['Khác.']), 'phuong-an'),
        }
        for name, (change, category) in cases.items():
            with self.subTest(name): self.assert_needs(change, category)
        from onecrew.v2 import amend_gate
        plain = contracts.validate(gated())
        got = amend_gate.classify(plain, dict(plain, something_new=True))
        self.assertEqual((got['gate'], got['reasons'][0]['category']), ('approve', 'phuong-an'))
        self.assertIn('does not know', got['reasons'][0]['why'])

    def test_gate_needs_approval_when_a_criterion_loses_fail_if_is_dropped_or_reordered(self):
        self.new_module()
        criteria = lambda c: c['milestones'][1]['verifier']['config']['criteria']
        self.assert_needs(lambda c: criteria(c)[0].update(question='Does the diff of a.txt add the line "two"?'), 'phuong-an')
        self.assert_needs(lambda c: criteria(c).pop(), 'phuong-an')
        self.assert_needs(lambda c: criteria(c).reverse(), 'phuong-an')
        self.assert_needs(lambda c: criteria(c).append({'id': 'R3', 'question': 'Does the diff of a.txt keep line one?'}), 'phuong-an')
        from onecrew.v2 import amend_gate
        before = contracts.validate(gated())
        after = copy.deepcopy(before)
        criteria(after).append(dict(criteria(after)[0]))                   # an id given twice (validate refuses it, the classifier too)
        self.assertEqual(amend_gate.classify(before, after)['gate'], 'approve')

    def test_mixed_amendment_needs_approval_and_lists_every_reason(self):
        self.new_module()
        def change(c):
            c['milestones'][1]['verifier']['config']['criteria'][0]['question'] = REWORDED
            c['scope']['owned'].append('b.txt'); c['budget']['time'] = 121
        got = self.judge(change)
        self.assertEqual((got['gate'], got['kinds']), ('approve', ['cau-soat']))
        self.assertEqual(sorted((r['category'], r['path']) for r in got['reasons']), [('chi-phi', 'budget'), ('quyen', 'scope.owned')])

    # ---- recording -------------------------------------------------------------------------------------------------------
    def test_recorded_amendment_runs_on_without_a_new_approval(self):
        self.new_module()
        self.start()
        shown = self.amend(gated(REWORDED))
        self.assertEqual((shown['status'], shown['latest_revision'], shown['recorded_revision'], shown['based_on_owner_revision']), ('approved', 2, 2, 1))
        self.assertEqual((shown['approved_revision'], shown['owner_approved_revision']), (1, 1))      # approved is the owner's revision only
        self.assertIs(shown['approved_by_owner'], False)
        self.assertEqual((shown['amend_gate']['gate'], shown['amend_gate']['kinds']), ('record', ['cau-soat']))
        self.assertNotIn('frozen', shown)
        verdict.run(self.ledger, 'P1', 'M1', self.root)
        self.assertEqual([(v['revision'], v['milestone'], v['result']) for v in self.state()['verdicts']], [(2, 'M1', 'pass')])
        with open(Path(self.root) / '.onecrew' / 'active-plan.json', encoding='utf-8') as stream:
            exported = json.load(stream)
        self.assertEqual((exported['revision'], exported['status']), (2, 'approved'))

    def test_recorded_amendment_writes_no_owner_approval(self):
        self.new_module()
        self.start()
        self.amend(gated(REWORDED))
        approvals = [p for k, p in self.events() if k == 'plan.approved']
        self.assertEqual([(p['revision'], p['by']) for p in approvals], [(1, 'owner')])
        records = [p for k, p in self.events() if k == 'plan.amend_recorded']
        self.assertEqual([(p['revision'], p['owner_revision'], p['by'], p['kinds'], p['reasons']) for p in records], [(2, 1, 'machine', ['cau-soat'], [])])
        self.assertNotIn('plan.accepted', self.kinds())
        self.assertEqual((compat.event_class('plan.amend_recorded'), compat.event_class('plan.batch_seen')), ('B', 'B'))
        with self.assertRaises(LedgerError): compat.check_write('plan.amend_recorded', {}, 'plan:old')
        state = self.state()
        running = state['approved']
        self.assertEqual((state['owner_approved']['revision'], running['recorded'], running['by'], running['based_on_owner_revision']), (1, True, 'machine', 1))
        self.assertNotIn('reference', running)                                  # none of the owner's words or session travel to the record
        self.assertFalse([k for k in running if 'session' in k])
        self.assertNotIn('said yes in chat', json.dumps(running, ensure_ascii=False))

    def test_amendment_that_needs_approval_waits_and_names_categories(self):
        self.new_module()
        self.start()
        value = gated(); value['scope']['owned'].append('b.txt')
        shown = self.amend(value)
        self.assertEqual((shown['status'], shown['amend_gate']['gate'], shown['amend_gate']['categories']), ('proposed', 'approve', ['quyen']))
        self.assertNotIn('plan.amend_recorded', self.kinds())
        amended = [p for k, p in self.events() if k == 'plan.amended'][-1]
        self.assertEqual(amended['gate'], {'gate': 'approve', 'kinds': [], 'categories': ['quyen']})

    def test_recorded_chain_is_compared_with_the_owner_approved_revision(self):
        self.new_module()
        self.start()
        self.assertEqual(self.amend(gated(second=review(max_repairs=3)))['status'], 'approved')
        shown = self.amend(gated(second=review(max_repairs=4)))
        self.assertEqual((shown['status'], shown['amend_gate']['categories']), ('proposed', ['chi-phi']))
        self.assertEqual([p['revision'] for k, p in self.events() if k == 'plan.amend_recorded'], [2])
        amended = [p for k, p in self.events() if k == 'plan.amended'][-1]
        self.assertEqual(amended['acceptance_diff']['compared_with'], 1)

    def test_a_recorded_baseline_keeps_the_tree_and_not_who(self):
        self.new_module()
        self.start()
        payload = {'plan': 'P1', 'revision': 1, 'from_commit': 'c' * 40, 'tree': 'd' * 40, 'source': 'owner-recorded baseline',
                   'by': 'owner', 'reference': 'said yes to the base', 'actor': 'owner-terminal'}
        task = self.state()['task_id']
        with self.ledger.transaction(write=True) as conn:
            plans.emit(self.ledger, conn, task, plans.BASELINE_KIND, payload)
        self.amend(gated(REWORDED))
        state = self.state()
        self.assertEqual(sorted(state['approved']['baseline']), ['from_commit', 'plan', 'revision', 'source', 'tree'])
        self.assertEqual(state['owner_approved']['baseline']['reference'], 'said yes to the base')      # the owner's own approval is untouched

    def test_no_record_while_a_revision_waits_for_the_owner(self):
        self.new_module()
        self.start()
        wider = gated(); wider['scope']['owned'].append('b.txt')
        self.assertEqual(self.amend(wider)['status'], 'proposed')
        shown = self.amend(gated(REWORDED))                                     # minor against the owner's revision, but revision 2 still waits
        self.assertEqual((shown['status'], shown['amend_gate']['gate'], shown['amend_gate']['behind']), ('proposed', 'approve', 2))
        self.assertNotIn('plan.amend_recorded', self.kinds())
        self.assertIn('bản 2 trước đó còn chờ bạn duyệt', ' '.join(self.present().split()))

    def test_an_added_review_needs_an_approved_reviewer(self):
        self.new_module()
        from onecrew.v2 import amend_gate
        before = contracts.validate(gated(second=milestone('M2')))              # the owner approved no review at all
        after = copy.deepcopy(before)
        after['milestones'].append(contracts.validate(gated(second=review('M3')))['milestones'][1])
        got = amend_gate.classify(before, after)
        self.assertEqual((got['gate'], [r['category'] for r in got['reasons']]), ('approve', ['chi-phi']))

    def test_the_page_sha_binds_revision_contract_and_artifact_in_full(self):
        self.new_module()
        item = {'type': 'internal', 'anchor': 'plan-ns:N1', 'revision': 1, 'sha': 'a' * 64, 'artifact': 'b' * 40, 'line': 'x'}
        for key, other in (('revision', 2), ('sha', 'a' * 63 + 'b'), ('artifact', 'b' * 39 + 'c')):
            with self.subTest(key):
                self.assertNotEqual(report.page_sha([item]), report.page_sha([dict(item, **{key: other})]))

    def test_a_record_does_not_give_repair_rounds_back(self):
        self.new_module()
        self.start(value=gated(first=milestone('M1', BAD, max_repairs=1)))
        verdict.run(self.ledger, 'P1', 'M1', self.root)
        shown = self.amend(gated(REWORDED, first=milestone('M1', BAD, max_repairs=1)))
        self.assertEqual((shown['status'], shown['milestones'][0]['failures'], shown['milestones'][0]['repairs_left']), ('approved', 1, 0))
        self.assertEqual(verdict.run(self.ledger, 'P1', 'M1', self.root)['status'], 'stopped_with_report')

    def test_never_records_on_a_stopped_plan(self):
        self.new_module()
        first = milestone('M1', BAD, max_repairs=0)
        self.start(value=gated(first=first))
        self.assertEqual(verdict.run(self.ledger, 'P1', 'M1', self.root)['status'], 'stopped_with_report')
        shown = self.amend(gated(REWORDED, first=first))
        self.assertEqual((shown['status'], shown['amend_gate']['gate']), ('proposed', 'approve'))
        again = self.amend(gated(REWORDED.replace('exactly', 'only'), first=first))      # the pending revision does not unlock it
        self.assertEqual(again['status'], 'proposed')
        self.assertNotIn('plan.amend_recorded', self.kinds())

    def test_owner_approval_of_a_recorded_revision_is_a_real_approval(self):
        self.new_module()
        self.start()
        self.amend(gated(REWORDED))
        self.assertEqual(len(report.batch_items(self.ledger.state_root, self.ledger.project_id)), 1)
        shown = plans.approve(self.ledger, 'P1', 'owner', 'I read it')
        self.assertEqual((shown['approved_revision'], shown['owner_approved_revision'], shown['approved_by_owner']), (2, 2, True))
        self.assertEqual([p['revision'] for k, p in self.events() if k == 'plan.approved'], [1, 2])
        self.assertEqual(report.batch_items(self.ledger.state_root, self.ledger.project_id), [])
        self.assertNotIn('recorded', self.state()['approved'])

    def test_rule_follows_the_contract_the_owner_approved(self):
        self.new_module()
        self.start(value=gated(gate=None))
        shown = self.amend(gated(REWORDED))
        self.assertEqual((shown['status'], shown['amend_gate']['categories']), ('proposed', ['quyen']))
        plans.approve(self.ledger, 'P1', 'owner', 'yes, record minor changes')
        again = self.amend(gated(REWORDED.replace('exactly', 'only')))
        self.assertEqual((again['status'], again['amend_gate']['gate']), ('approved', 'record'))

    def test_contract_with_approve_all_never_records(self):
        self.new_module()
        gate = dict(RECORD, amendments='approve-all')
        self.start(value=gated(gate=gate))
        shown = self.amend(gated(REWORDED, gate=gate))
        self.assertEqual((shown['status'], shown['amend_gate']['gate']), ('proposed', 'approve'))
        self.assertNotIn('plan.amend_recorded', self.kinds())

    # ---- the batch page --------------------------------------------------------------------------------------------------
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
        visible = gated(first=milestone('M1'), second={'id': 'M2', 'title': 'Owner looks', 'covers': ['O1'], 'verifier': {'type': 'owner-manual'}},
                        gate=dict(RECORD, acceptance='visible'))
        visible['presentation']['acceptance_steps'] = ['Mở tệp mẫu, bạn có thấy dòng thứ hai không?']
        self.start('V1', visible)
        verdict.run(self.ledger, 'V1', 'M1', self.root)
        verdict.record(self.ledger, 'V1', 'M2', 'pass', 'owner', None, self.tree(), b'seen', 'looked')
        self.start('P1')
        self.amend(gated(REWORDED))

    def page(self):
        return report.render_batch(self.ledger.state_root, self.ledger.project_id, self.ledger.project)

    def test_batch_lists_one_line_per_recorded_amendment_and_finished_internal_plan(self):
        self.new_module()
        self.start('E1', gated())                                               # a plan with nothing recorded and nothing finished
        self.assertIn('Không có gì chờ', self.page())
        self.waiting()
        before = len(self.events('N1')) + len(self.events('P1'))
        lines = self.page().splitlines()
        self.assertEqual(len(lines), 4, lines)                                  # title, two items, page-sha
        recorded = next(l for l in lines if 'ghi sổ' in l)
        for words in ('P1', 'bản 1 → 2', 'chỉ câu soát', 'clearer question', QUESTION, REWORDED):
            self.assertIn(words, recorded)
        internal = next(l for l in lines if 'nội bộ' in l)
        for words in ('N1', REQUEST, 'M1, M2'):
            self.assertIn(words, internal)
        self.assertFalse([l for l in lines[1:] if 'V1' in l])
        self.assertRegex(lines[-1], r'^page-sha: [0-9a-f]{64}$')
        self.assertEqual(len(self.events('N1')) + len(self.events('P1')), before)    # reading writes nothing

    def sha(self):
        return self.page().splitlines()[-1].split()[-1]

    def test_batch_confirm_is_an_owner_verb(self):
        self.new_module()
        for form in (('plan', 'batch-confirm'), ('owner', 'batch-confirm')):
            self.assertIn(form, ownership.OWNER_VERBS)
            self.assertIn(' '.join(form), hook_cli.OWNER_DENY)
        with self.assertRaises(LedgerError): plans.batch_confirm(self.ledger, 'claude', 'r', 'a' * 64)
        with patch.dict(os.environ, {'CLAUDE_CODE_CHILD_SESSION': '1'}):
            with self.assertRaises(LedgerError) as caught: plans.batch_confirm(self.ledger, 'owner', 'r', 'a' * 64)
        self.assertIn('refused', str(caught.exception))

    def test_batch_confirm_refuses_a_page_sha_that_differs_and_writes_nothing(self):
        self.new_module()
        self.waiting()
        old = self.sha()
        self.amend(gated(REWORDED.replace('exactly', 'only')))                  # the page changed after the owner read it
        before = (self.kinds('P1'), self.kinds('N1'))
        for sha in (old, 'a' * 64):
            with self.assertRaises(LedgerError): plans.batch_confirm(self.ledger, 'owner', 'seen', sha)
        self.assertEqual((self.kinds('P1'), self.kinds('N1')), before)
        count = self.event_count()
        with patch.object(gate, 'sync_refusals') as sync, redirect_stdout(io.StringIO()) as out:         # the command itself: refused before any sync
            code = plan_cli.main(['--project', str(self.ledger.project), '--state-root', str(self.ledger.state_root),
                                  'plan', 'batch-confirm', '--by', 'owner', '--reference', 'seen', '--page-sha', old])
        self.assertEqual((code, sync.call_count, self.event_count()), (2, 0, count))
        self.assertIn('Nothing was written', out.getvalue())

    def test_batch_confirm_refuses_a_page_that_changes_before_the_write(self):
        self.new_module()
        self.waiting()
        sha, real, calls, after_amend = self.sha(), report.batch_items, [], []

        def interleaved(*args):
            items = real(*args)
            calls.append(1)
            if len(calls) == 2:         # the command checked, batch_confirm checked once; another writer comes before the write transaction
                self.amend(gated(REWORDED.replace('exactly', 'only')))
                after_amend.append(self.event_count())
            return items

        with patch.object(report, 'batch_items', interleaved), patch.object(gate, 'sync_refusals') as sync, redirect_stdout(io.StringIO()) as out:
            code = plan_cli.main(['--project', str(self.ledger.project), '--state-root', str(self.ledger.state_root),
                                  'plan', 'batch-confirm', '--by', 'owner', '--reference', 'seen', '--page-sha', sha])
        self.assertEqual((code, len(calls), sync.call_count), (2, 3, 0))        # refused by the third check, inside the transaction
        self.assertIn('Nothing was written', out.getvalue())
        self.assertEqual([self.event_count()], after_amend)
        self.assertNotIn('plan.batch_seen', self.kinds('P1'))
        self.assertNotIn('plan.accepted', self.kinds('N1'))

    def event_count(self):
        with self.ledger.transaction() as conn:
            return conn.execute('SELECT COUNT(*) FROM events').fetchone()[0]

    def test_a_null_or_unknown_key_is_never_only_recorded(self):
        self.new_module()
        from onecrew.v2 import amend_gate
        base = contracts.validate(gated(second=review()))
        added = copy.deepcopy(contracts.validate(gated(second=review('M3')))['milestones'][1])
        changes = {'presentation': lambda c: c['presentation'].update(extra=None),
                   'presentation null': lambda c: c.update(presentation=None),
                   'scope': lambda c: c['scope'].update(extra=None),
                   'stop': lambda c: c.update(stop=dict(c.get('stop') or {}, extra=None)),
                   'milestone': lambda c: c['milestones'][1].update(extra=None),
                   'verifier': lambda c: c['milestones'][1]['verifier'].update(extra=None),
                   'config': lambda c: c['milestones'][1]['verifier']['config'].update(extra=None),
                   'added milestone': lambda c: c['milestones'].append(dict(added, extra=None)),
                   'added verifier null': lambda c: c['milestones'].append(dict(added, verifier=dict(added['verifier'], extra=None))),
                   'added verifier value': lambda c: c['milestones'].append(dict(added, verifier=dict(added['verifier'], extra='x'))),
                   'added config null': lambda c: c['milestones'].append(
                       dict(added, verifier=dict(added['verifier'], config=dict(added['verifier']['config'], auth=None))))}
        control = copy.deepcopy(base); control['milestones'].append(copy.deepcopy(added))
        self.assertEqual(amend_gate.classify(base, control)['gate'], 'record')          # the same added review without the stray key
        for name, change in changes.items():
            with self.subTest(name):
                after = copy.deepcopy(base)
                change(after)
                self.assertEqual(amend_gate.classify(base, after)['gate'], 'approve')

    def test_batch_confirm_records_seen_and_accepts_internal_plans(self):
        self.new_module()
        self.waiting()
        sha = self.sha()
        got = plans.batch_confirm(self.ledger, 'owner', 'release dev37', sha)
        self.assertEqual((got['seen'], [a['plan'] for a in got['accepted']], got['refused']), ([{'plan': 'P1', 'revision': 2}], ['N1'], []))
        seen = [p for k, p in self.events('P1') if k == 'plan.batch_seen']
        self.assertEqual([(p['revision'], p['page_sha'], p['reference'], p['by']) for p in seen], [(2, sha, 'release dev37', 'owner')])
        accepted = [p for k, p in self.events('N1') if k == 'plan.accepted']
        self.assertEqual([(p['by'], p['reference']) for p in accepted], [('owner', 'gộp: release dev37')])
        self.assertNotIn('plan.accepted', self.kinds('P1'))
        self.assertIn('Không có gì chờ', self.page())

    # ---- plan lint -------------------------------------------------------------------------------------------------------
    def codes(self, value):
        reasons, warnings = lint.check(self.ledger, value)
        return [c for c, _ in reasons], [c for c, _ in warnings]

    def test_lint_internal_plan_refuses_an_owner_step_and_needs_review(self):
        self.new_module()
        manual = {'id': 'M2', 'title': 'Owner looks', 'covers': ['O1'], 'verifier': {'type': 'owner-manual'}}
        reasons, _ = self.codes(gated(first=review('M1'), second=manual))
        self.assertIn('owner_gate_internal_owner_manual', reasons)
        reasons, _ = self.codes(gated(second=milestone('M2')))
        self.assertIn('owner_gate_internal_no_review', reasons)
        self.assertEqual(self.codes(gated())[0], [])
        with self.assertRaises(LedgerError) as caught: plans.propose(self.ledger, 'P9', gated(second=milestone('M2')), 'codex')
        self.assertIn('owner_gate_internal_no_review', str(caught.exception))

    def test_lint_visible_plan_needs_an_owner_step_and_one_question(self):
        self.new_module()
        gate = dict(RECORD, acceptance='visible')
        manual = {'id': 'M2', 'title': 'Owner looks', 'covers': ['O1'], 'verifier': {'type': 'owner-manual'}}
        def value(steps, second=manual):
            out = gated(second=second, gate=gate); out['presentation']['acceptance_steps'] = steps
            return out
        self.assertIn('owner_gate_visible_no_owner_step', self.codes(value(['Bạn thấy không?'], review()))[0])
        for steps in (['Bạn thấy không?', 'Còn gì không?'], ['Mở tệp mẫu.']):
            self.assertIn('owner_gate_visible_question', self.codes(value(steps))[0])
        self.assertEqual(self.codes(value(['Mở tệp mẫu, bạn có thấy dòng thứ hai không?']))[0], [])

    def test_lint_warns_owner_gate_missing_only_with_owner_rules(self):
        self.new_module()
        value = sourced(plan_json())
        self.assertNotIn('owner_gate_missing', self.codes(value)[1])
        advisor.init_rules(self.ledger)
        reasons, warnings = self.codes(value)
        self.assertEqual(reasons, [])
        self.assertIn('owner_gate_missing', warnings)

    # ---- the pages -------------------------------------------------------------------------------------------------------
    def present(self, name='P1'):
        return report.render_present(self.ledger.state_root, name, project_id=self.ledger.project_id)

    def test_present_says_recorded_and_waits_for_batch(self):
        self.new_module()
        self.start()
        self.amend(gated(REWORDED))
        page = ' '.join(self.present().split())
        for words in ('GHI SỔ', 'chỉ câu soát', 'theo lời duyệt bản 1', 'chờ xem gộp lúc phát hành', 'Bản đã duyệt: 1', 'bản 1 → bản 2'):
            self.assertIn(words, page)
        needs = next(l for l in self.present().splitlines() if l.startswith('Cần bạn làm'))
        self.assertNotIn('duyệt', needs)
        self.assertIn('máy ghi sổ, chạy theo lời duyệt bản 1', self.present().splitlines()[0])      # the heading too
        self.assertNotIn('trạng thái approved', page)
        digest = next(l for l in report.render_digest(self.ledger.state_root).splitlines() if l.startswith('P1'))
        self.assertIn('máy ghi sổ, chạy theo lời duyệt bản 1', digest)
        self.assertNotIn('approved', digest)
        value = gated(REWORDED); value['scope']['owned'].append('b.txt')        # a change that waits, on top of the record
        shown = self.amend(value)
        self.assertEqual((shown['approved_revision'], shown['recorded_revision'], shown['frozen']['approved_revision'], shown['frozen']['recorded_revision']),
                         (1, 2, 1, 2))
        page = ' '.join(self.present().split())
        for words in ('ĐỔI SO VỚI BẢN ĐÃ DUYỆT (bản 1 → bản 3)', 'trên bản 2 (máy ghi sổ, chạy theo lời duyệt bản 1)'):
            self.assertIn(words, page)

    def test_present_names_the_categories_of_a_waiting_amendment(self):
        self.new_module()
        self.start()
        value = gated(); value['scope']['owned'].append('b.txt'); value['budget']['time'] = 121
        self.amend(value)
        page = ' '.join(self.present().split())
        self.assertIn('cần bạn duyệt vì: quyền / chi phí', page)
        self.assertIn('Cần bạn làm: duyệt bản 2', page)

    def test_digest_counts_the_batch_and_internal_plans_wait_for_it(self):
        self.new_module()
        self.finished_internal()
        self.start('P1')
        self.amend(gated(REWORDED))
        lines = report.render_digest(self.ledger.state_root).splitlines()
        internal = next(l for l in lines if l.startswith('N1'))
        self.assertIn('xem gộp lúc phát hành', internal)
        self.assertNotIn('nghiệm thu', internal)
        self.assertEqual(lines[-1], 'Chờ xem gộp lúc phát hành: 1 bản sửa ghi sổ, 1 việc nội bộ')

    # ---- controls: what must not change ----------------------------------------------------------------------------------
    def test_without_owner_gate_every_amendment_waits_as_before(self):
        self.start(value=gated(gate=None))
        shown = self.amend(gated(REWORDED, gate=None))
        self.assertEqual((shown['status'], shown['approved_revision']), ('proposed', 1))
        self.assertNotIn('amend_gate', shown)
        self.assertNotIn('plan.amend_recorded', self.kinds())
        self.assertNotIn('gate', [p for k, p in self.events() if k == 'plan.amended'][0])

    def test_classify_contract_still_counts_a_reworded_criterion_as_acceptance(self):
        before = contracts.validate(gated(gate=None))
        after = contracts.validate(gated(REWORDED, gate=None))
        self.assertEqual(acceptance_diff.classify_contract(before, after)['classification'], 'U1')

    def test_visible_plan_without_owner_gate_still_asks_for_acceptance(self):
        self.start(value=plan_json())
        verdict.run(self.ledger, 'P1', 'M1', self.root)
        lines = report.render_digest(self.ledger.state_root).splitlines()
        self.assertIn('nghiệm thu', next(l for l in lines if l.startswith('P1')))
        self.assertFalse([l for l in lines if 'xem gộp' in l])

    def test_plain_contract_validates_without_owner_gate(self):
        self.assertNotIn('owner_gate', contracts.validate(plan_json()))
