"""COVAN (2026-12-01): the advisor stops calling every revision after the first "without a source in the owner's words".

A revision the owner approved (a plan.approved event for that revision and its sha) has a known source; so has one the machine recorded under
that approval (plan.amend_recorded that derive accepted). Question 1 compares with the last revision the owner approved, not always revision one.
The page names a machine-recorded revision for what it is. A note over 300 characters is cut, not a reason to throw the advice away.

Fixture: a temporary git project and state root; the owner's approval is a plan.approved event written into that temporary ledger (the payload
plan.approve writes), as tests/test_rm1_goal_origin.py writes hook.observed rows; no owner verb is called and no environment variable is removed.
The model call is replaced (advisor.call): no test spends a call.
"""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from onecrew.ledger import Ledger, LedgerError
from onecrew.v2 import goal_history, plan as plans, report, tracking, tracking_text
from onecrew.v2.verifiers import advisor
from tests.v2_fixture import AUTHOR, DECISION, answers, plan_json, sourced

Q2 = 'Does any decision, or the absence of a decision for an obvious default, contradict a rule in the owner-rules file? Name the rule id.'
Q3 = 'Is the order of items and milestones against a rule in the owner-rules file (for example a release before the trial)? Name the rule id.'
UNSOURCED = 'Bản sửa chưa rõ nguồn lời chủ: '


class CoVan(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        self.root = base / 'project'
        self.root.mkdir()
        for args in (('init', '-q'), ('config', 'user.name', 'T'), ('config', 'user.email', 't@localhost')):
            subprocess.run(['git', '-C', str(self.root), *args], check=True, capture_output=True)
        (self.root / 'a.txt').write_text('one\n')
        subprocess.run(['git', '-C', str(self.root), 'add', '.'], check=True, capture_output=True)
        subprocess.run(['git', '-C', str(self.root), 'commit', '-q', '-m', 'base'], check=True, capture_output=True)
        self.ledger = Ledger(self.root, base / 'state')
        self.prompts, self.reply = [], answers()

        def fake(prompt, model, env, scratch, limit):
            self.prompts.append(prompt)
            return self.reply, {'num_turns': 1}, None, False, b'RAW'
        patcher = patch.object(advisor, 'call', fake)
        patcher.start()
        self.addCleanup(patcher.stop)
        advisor.init_rules(self.ledger)
        self.raw = sourced(plan_json(), decisions=[DECISION])

    # ---- helpers -----------------------------------------------------------------------------------------------------------
    def propose(self):
        plans.propose(self.ledger, 'P1', self.raw, AUTHOR)

    def amend(self, title, item=None, owned=None, sources=()):
        self.raw = dict(self.raw, title=title)
        if item:
            self.raw['items'] = self.raw['items'] + [dict(id=item, title='Added ' + item, tier='should', source='origin')]
        if owned:
            self.raw['scope'] = {'owned': self.raw['scope']['owned'] + [owned]}
        return plans.amend(self.ledger, 'P1', self.raw, 'change ' + title, AUTHOR, goal_sources=sources)

    def write(self, kind, payload_of):
        with self.ledger.transaction(write=True) as conn:
            state = plans.derive(self.ledger, conn, 'P1')
            plans.emit(self.ledger, conn, state['task_id'], kind, payload_of(state))
            return conn.execute('SELECT max(seq) FROM events WHERE task_id=?', (state['task_id'],)).fetchone()[0]

    def owner_approves(self, revision, sha=None):
        """The row plan.approve writes after the owner's approval in a terminal (plan.py:878-880), written straight into the temporary ledger."""
        return self.write('plan.approved', lambda s: {'plan': 'P1', 'revision': revision, 'sha': sha or s['revisions'][revision]['sha'], 'by': 'owner',
                                                      'reference': 'fixture: approved in the owner terminal', 'ticked': [], 'chosen': None,
                                                      'base_artifact': None})

    def machine_records(self, revision, owner_revision, owner_seq, kinds=('cau-soat',)):
        """The row plan.amend writes when the gate records a minor amendment under the owner's approval (plan.py:731-735)."""
        return self.write('plan.amend_recorded', lambda s: {'plan': 'P1', 'revision': revision, 'sha': s['revisions'][revision]['sha'],
                                                            'owner_revision': owner_revision, 'owner_approval_seq': owner_seq,
                                                            'kinds': list(kinds), 'reasons': [], 'by': 'machine'})

    def history(self, revision=None):
        return plans.show(self.ledger, 'P1', revision)['goal_history']

    def advice(self, revision):
        with self.ledger.transaction() as conn:
            return plans.derive(self.ledger, conn, 'P1')['advice'].get(revision)

    def context(self):
        return json.loads(self.prompts[-1].split('\nContract:\n', 1)[1])

    # ---- A: new behaviour --------------------------------------------------------------------------------------------------
    def test_owner_approved_revisions_are_not_unsourced(self):
        self.propose(); self.owner_approves(1)
        self.amend('Two'); self.owner_approves(2)
        self.amend('Three')
        view = self.history()
        self.assertEqual(view['unsourced_revisions'], [3], 'revision 2 was approved by the owner: it has a known source')
        self.assertEqual(view['owner_approved_revisions'], [1, 2])
        self.assertEqual(view['under_review'], 3)
        self.assertEqual(view['compared_with']['revision'], 2)
        self.assertEqual(self.history(2)['unsourced_revisions'], [])

    def test_machine_recorded_revision_is_sourced_and_named(self):
        self.propose(); seq = self.owner_approves(1)
        self.amend('Two'); self.machine_records(2, 1, seq)
        view = self.history()
        self.assertEqual(view['unsourced_revisions'], [], 'revision 2 was recorded under the approval of revision 1')
        self.assertEqual(view['recorded_revisions'], [{'revision': 2, 'based_on_owner_revision': 1, 'kinds': ['cau-soat']}])
        self.assertIn('Bản 2: máy ghi sổ theo lần duyệt bản 1 của bạn (loại: cau-soat)', goal_history.lines(view))
        with tracking_text.use('en'):
            english = tracking._goal_lines(view)
        self.assertIn('Revision 2: recorded by the machine under your approval of revision 1 (kinds: cau-soat)', english)

    def test_q1_compares_with_the_last_owner_approved_revision(self):
        self.propose(); self.owner_approves(1)
        self.amend('Two', item='I2'); self.owner_approves(2)
        self.amend('Three', item='I3', owned='c.txt')
        advisor.advise(self.ledger, 'P1', 'claude-opus-5-5')
        prompt = self.prompts[-1]
        self.assertIn('goal_history.compared_with', prompt, 'question 1 names the last revision the owner approved')
        self.assertIn('Which changes exceed that scope?', prompt)
        self.assertNotIn('If provenance is unknown, say so.', prompt)
        for text in (Q2, Q3): self.assertIn(text, prompt)
        history = self.context()['goal_history']
        self.assertEqual((history['compared_with']['revision'], history['under_review'], history['unsourced_revisions']), (2, 3, [3]))
        self.assertEqual(history['delta_since_approved']['items']['added'], ['I3'])
        self.assertEqual(history['delta_since_approved']['owned']['added'], ['c.txt'])
        self.assertEqual(history['delta']['items']['added'], ['I2', 'I3'])           # the delta from revision one is unchanged

    def test_a_long_note_is_cut_and_the_advice_counts(self):
        self.propose()
        self.reply = json.dumps({'answers': [{'id': 'Q1', 'verdict': 'objection', 'note': '  ' + 'n' * 450 + '  '},
                                             {'id': 'Q2', 'verdict': 'ok', 'note': 'fine'}, {'id': 'Q3', 'verdict': 'ok', 'note': 'fine'}]})
        advisor.advise(self.ledger, 'P1', 'claude-opus-5-5')
        event = self.advice(1)
        self.assertTrue(event['usable'], 'a long note is cut, the advice still counts')
        self.assertEqual(event['problems'], [])
        first = event['answers'][0]
        self.assertEqual((first['verdict'], len(first['note']), first['note'][:299], first['note'][-1], first['cut_from']),
                         ('objection', 300, 'n' * 299, '…', 450))
        self.assertNotIn('cut_from', event['answers'][1])
        self.assertNotIn('next_step', plans.show(self.ledger, 'P1'))

    def test_page_lines_list_only_revisions_you_never_approved(self):
        self.propose(); self.owner_approves(1)
        self.amend('Two'); seq = self.owner_approves(2)
        self.amend('Three'); self.machine_records(3, 2, seq)
        self.amend('Four')
        lines = goal_history.lines(self.history())
        self.assertIn(UNSOURCED + '4', lines, 'only revision 4, which waits for the owner, is listed')
        self.assertIn('Bản 3: máy ghi sổ theo lần duyệt bản 2 của bạn (loại: cau-soat)', lines)
        present = report.render_present(self.ledger.state_root, 'P1')
        self.assertIn(UNSOURCED + '4', present)
        self.assertNotIn(UNSOURCED + '2', present)
        card = next(n for n in tracking.detail(self.ledger.state_root, 'P1', comparison=False)['needs_user'] if n['kind'] == 'approve')
        self.assertIn(UNSOURCED + '4', card['goal_history_lines'])

    # ---- C: controls, green on the base too --------------------------------------------------------------------------------
    def test_a_revision_never_approved_stays_unsourced(self):
        self.propose(); self.amend('Two')
        view = self.history()
        self.assertEqual(view['unsourced_revisions'], [2])
        self.assertIn(UNSOURCED + '2', goal_history.lines(view))

    def test_session_words_and_approval_rows_cannot_source_a_change(self):
        self.propose()
        seq = self.write('hook.observed', lambda s: {'observation': 'owner_prompt', 'text': 'Thêm phần này.', 'session': 'fixture', 'revision': 1,
                                                    'source': 'claude_session'})
        view = self.amend('Two', sources=(seq,))['goal_history']
        self.assertEqual([s['kind'] for s in view['sources']], ['typed'])
        self.assertEqual(view['unsourced_revisions'], [2])
        approval = self.owner_approves(2)
        with self.assertRaises(LedgerError):
            self.amend('Three', sources=(approval,))

    def test_approval_or_record_of_another_sha_does_not_count(self):
        self.propose(); seq = self.owner_approves(1)
        self.amend('Two')
        self.machine_records(2, 1, seq + 999)                    # not the owner's approval of revision 1: derive ignores it
        self.owner_approves(2, sha='0' * 64)                     # an approval of other content than revision 2
        self.assertEqual(self.history()['unsourced_revisions'], [2])

    def test_other_garbled_answers_stay_inconclusive(self):
        self.propose()
        for reply in ('not json', answers('ok', 'ok'), json.dumps({'answers': [{'id': 'Q1', 'verdict': 'pass', 'note': 'x'},
                                                                               {'id': 'Q2', 'verdict': 'ok', 'note': 'x'}, {'id': 'Q3', 'verdict': 'ok', 'note': 'x'}]}),
                      json.dumps({'answers': [{'id': 'Q1', 'verdict': 'ok', 'note': 5}, {'id': 'Q2', 'verdict': 'ok', 'note': 'x'},
                                              {'id': 'Q3', 'verdict': 'ok', 'note': 'x'}]})):
            with self.subTest(reply=reply[:40]):
                self.reply = reply
                advisor.advise(self.ledger, 'P1', 'claude-opus-5-5')
                event = self.advice(1)
                self.assertFalse(event['usable'])
                self.assertTrue(event['problems'])

    def test_revision_one_advice_is_unchanged(self):
        self.propose()
        advisor.advise(self.ledger, 'P1', 'claude-opus-5-5')
        event = self.advice(1)
        self.assertTrue(event['usable'])
        self.assertEqual([a['id'] for a in event['answers']], ['Q1', 'Q2', 'Q3'])
        prompt = self.prompts[-1]
        for text in ('Which changes exceed that scope?', Q2, Q3): self.assertIn(text, prompt)
        history = self.context()['goal_history']
        for key in ('original', 'revision_one', 'sources', 'scope', 'delta', 'unsourced_revisions', 'presentation_stale'):
            self.assertIn(key, history)
        self.assertEqual(history['unsourced_revisions'], [])


if __name__ == '__main__':
    unittest.main()
