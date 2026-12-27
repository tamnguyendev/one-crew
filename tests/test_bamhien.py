"""BAMHIEN: a revision the machine recorded is never shown as the owner's approval, and accept refuses one the owner has not seen.
No model: reviews use the fake CLI of tests.test_v2_reviewer. The fixture is copied from tests.test_bamthat; it leaves the process
environment as it finds it, so the cases that approve or accept need the verdict environment."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from onecrew.ledger import Ledger, LedgerError
from onecrew.v2 import goal_exchange, goal_gate, plan as plans, report, resume_pack, tracking, tracking_list, verdict
from onecrew.v2.verifiers import advisor, command, reviewer
from tests.test_v2_reviewer import CRITERIA, FAKE, answer, reviewer_milestone, row
from tests.v2_fixture import OWNER_PART, milestone, plan_json, sourced

INTERNAL = {'amendments': 'record-minor', 'acceptance': 'internal'}
VISIBLE = dict(INTERNAL, acceptance='visible')
QUESTION = CRITERIA[0]['question']
REWORDED = 'Does the diff of a.txt add exactly the line "two" at the end? fail if it does not.'
REQUEST = 'Thêm dòng thứ hai vào tệp mẫu.'
ASK = 'Mở tệp mẫu, bạn có thấy dòng thứ hai không?'
SAID = 'said yes in chat'
MANUAL = {'id': 'M2', 'title': 'Owner looks', 'covers': ['O1'], 'verifier': {'type': 'owner-manual'}}


def review(mid, question):
    value = reviewer_milestone(criteria=[{'id': 'R1', 'question': question}, dict(CRITERIA[1])])
    return dict(value, id=mid, title='Review ' + mid)


def contract(question=QUESTION, visible=False):
    """M1 is the review whose question an amendment rewords; M2 is the owner's own look (visible) or a command (internal)."""
    value = sourced(plan_json(milestones=[review('M1', question), dict(MANUAL) if visible else milestone('M2')]),
                    presentation=dict(OWNER_PART, request=REQUEST))
    if visible: value['presentation']['acceptance_steps'] = [ASK]
    value['owner_gate'] = dict(VISIBLE if visible else INTERNAL)
    return value


class TestBamHien(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        base = Path(self.temp.name)
        self.root = base / 'project'; self.root.mkdir()
        self.git('init', '-q'); self.git('config', 'user.name', 'T'); self.git('config', 'user.email', 't@localhost')
        (self.root / 'a.txt').write_text('one\n'); self.git('add', '.'); self.git('commit', '-q', '-m', 'base')
        self.ledger = Ledger(self.root, base / 'state')
        clock = patch.object(command, 'MIN_SECONDS', 0.0); clock.start(); self.addCleanup(clock.stop)

    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.root), *args], stderr=subprocess.PIPE).decode().strip()

    def kinds(self, name='P1'):
        with self.ledger.transaction() as conn:
            task = plans.derive(self.ledger, conn, name)['task_id']
        return [e['kind'] for e in self.ledger.events(task)]

    def tree(self):
        return command.artifact_sha(self.root)

    def start(self, name='P1', visible=False):
        plans.propose(self.ledger, name, contract(visible=visible), 'codex')
        return plans.approve(self.ledger, name, 'owner', SAID)

    def recorded(self, name='P1', visible=False):
        self.start(name, visible)
        # the advisor is never of the maker of the revision's author, so the amendment names the lead
        shown = plans.amend(self.ledger, name, contract(REWORDED, visible), 'clearer question', 'claude-opus-5-5')
        self.assertEqual((shown['status'], shown['amend_gate']['gate']), ('proposed', 'exchange'), shown.get('amend_gate'))
        self.assertNotIn('plan.amend_recorded', self.kinds(name))
        said = 'EXCHANGE ' + json.dumps({'checks': {c: True for c in goal_gate.CHECKS}, 'reasons': {c: 'unchanged' for c in goal_gate.CHECKS}, 'judged': ['milestones.M1'], 'points': []})
        with patch.object(advisor, 'call', return_value=(said, {}, None, False, said.encode())):
            self.assertIs(goal_exchange.ask(self.ledger, name)['recorded'], True)
        shown = plans.show(self.ledger, name)
        self.assertEqual((shown['status'], shown['recorded_revision']), ('approved', 2))

    def state(self, name='P1'):
        with self.ledger.transaction() as conn:
            return plans.derive(self.ledger, conn, name)

    def pack(self):
        return resume_pack.build(self.ledger, 'P1')

    def listed(self):
        state = self.state()
        return tracking_list.origin(state, plans.load(self.ledger, state, state['latest'])[0])['approval']

    def solution(self):
        return tracking.detail(self.ledger.state_root, 'P1')['work']['solution']

    def fake_reviewer(self):
        fake = Path(self.temp.name) / 'fake'; fake.mkdir()
        (fake / 'claude.py').write_text(FAKE, encoding='utf-8')
        (fake / 'answer.txt').write_text(answer(row('R1'), row('R2')), encoding='utf-8')
        patcher = patch.object(reviewer, 'cli_argv', lambda env: [sys.executable, str(fake / 'claude.py')])
        patcher.start(); self.addCleanup(patcher.stop)

    def finish(self, name='P1', visible=False):
        """Every milestone of the running revision passes."""
        self.fake_reviewer()
        (self.root / 'a.txt').write_text('one\ntwo\n')
        verdict.run(self.ledger, name, 'M1', self.root)
        if visible: verdict.record(self.ledger, name, 'M2', 'pass', 'owner', None, self.tree(), b'seen', 'looked')
        else: verdict.run(self.ledger, name, 'M2', self.root)
        with self.ledger.transaction() as conn:
            state = plans.derive(self.ledger, conn, name)
        shown = plans.show(self.ledger, name)
        self.assertEqual((state['status'], [m['state'] for m in shown['milestones']]), ('approved', ['passed', 'passed']))

    def accept(self, name='P1'):
        return plans.accept(self.ledger, name, 'owner', 'works', self.tree())

    def confirm(self):
        page = report.render_batch(self.ledger.state_root, self.ledger.project_id, self.ledger.project)
        return plans.batch_confirm(self.ledger, 'owner', 'seen', page.splitlines()[-1].split()[-1])

    # the resume pack
    def test_resume_pack_decided_is_the_owner_approval(self):
        self.recorded()
        pack = self.pack()
        approved = pack['decided']['approved']
        self.assertEqual((approved['revision'], approved['by'], approved['reference']), (1, 'owner', SAID))
        self.assertEqual(pack['approved_revision'], 1)

    def test_resume_pack_names_the_running_recorded_revision(self):
        self.recorded()
        pack = self.pack()
        self.assertIn('running', pack)
        self.assertEqual(pack['running'], {'revision': 2, 'recorded': True, 'based_on_owner_revision': 1})
        text = resume_pack.render(pack)
        self.assertIn(f'Đã duyệt bản 1 · tham chiếu «{SAID}»', text)
        self.assertIn('Máy ghi sổ bản 2, chạy theo lời duyệt bản 1', text)
        self.assertNotIn('«None»', text)

    # the list
    def test_list_approval_is_the_owner_approval(self):
        self.recorded()
        approval = self.listed()
        self.assertEqual((approval['revision'], approval['by'], approval['source']), (1, 'owner', 'plan.approved:rev1'))
        self.assertNotIn('machine', approval['label'])

    def test_list_approval_carries_the_running_recorded_revision(self):
        self.recorded()
        approval = self.listed()
        self.assertIn('running', approval)
        self.assertEqual(approval['running'], {'revision': 2, 'based_on_owner_revision': 1, 'source': 'plan.amend_recorded:rev2'})

    # the work view
    def test_work_view_approved_revision_is_the_owner_one(self):
        self.recorded()
        solution = self.solution()
        self.assertEqual(solution['approved_revision'], 1)
        self.assertEqual((solution['approval']['revision'], solution['approval']['by']), (1, 'owner'))
        self.assertEqual(solution['running_revision'], 2)

    # controls and the acceptance
    def test_owner_approved_plan_unchanged(self):
        self.start()
        pack = self.pack()
        approved = pack['decided']['approved']
        self.assertEqual((approved['revision'], approved['by'], approved['reference'], pack['approved_revision']), (1, 'owner', SAID, 1))
        self.assertNotIn('running', pack)
        text = resume_pack.render(pack)
        self.assertIn(f'Đã duyệt bản 1 · tham chiếu «{SAID}»', text)
        self.assertNotIn('Máy ghi sổ', text)
        approval = self.listed()
        self.assertEqual((approval['revision'], approval['by'], approval['source']), (1, 'owner', 'plan.approved:rev1'))
        self.assertNotIn('running', approval)
        solution = self.solution()
        self.assertEqual((solution['approved_revision'], solution['approval']['revision'], solution['effective_revision']), (1, 1, 1))
        self.assertNotIn('running_revision', solution)     # an owner-approved plan answers with the same keys as before

    def test_batch_confirm_still_accepts_internal_plan(self):
        self.recorded('N1')
        self.finish('N1')
        got = self.confirm()
        self.assertEqual((got['seen'], [a['plan'] for a in got['accepted']], got['refused']), ([{'plan': 'N1', 'revision': 2}], ['N1'], []))
        self.assertEqual(self.state('N1')['status'], 'accepted')

    def test_accept_refuses_unseen_recorded_revision(self):
        self.recorded(visible=True)
        self.finish(visible=True)
        before = self.kinds()
        with self.assertRaises(LedgerError) as caught: self.accept()
        for words in ('onecrew plan batch', 'onecrew owner batch-confirm --reference', '--page-sha'):
            self.assertIn(words, str(caught.exception))
        self.assertEqual(self.kinds(), before)
        self.assertNotIn('plan.accepted', self.kinds())

    def test_accept_after_batch_confirm_works(self):
        self.recorded(visible=True)
        self.finish(visible=True)
        self.assertEqual(self.confirm()['seen'], [{'plan': 'P1', 'revision': 2}])
        self.assertEqual(self.accept()['status'], 'accepted')

    def test_accept_of_owner_approved_revision_unchanged(self):
        self.start(visible=True)
        self.finish(visible=True)
        self.assertEqual(self.accept()['status'], 'accepted')
        self.assertIn('plan.accepted', self.kinds())
