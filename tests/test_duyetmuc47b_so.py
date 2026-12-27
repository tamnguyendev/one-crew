"""DUYETMUC47B on a temporary ledger (the fixture removes the AI-session marker: run by the verdict only). The reviewer call is replaced."""
from unittest.mock import patch

from onecrew.v2 import plan as plans, verdict
from onecrew.v2.verifiers import reviewer
from tests.test_v2_l1 import Fixture, plan_json
from tests.v2_fixture import OWNER_PART, sourced

QUESTION = 'Does the diff add a line? fail if not.'


class Incident(Fixture):
    def value(self, model, question=QUESTION):
        review = {'id': 'M1', 'title': 'Review', 'covers': ['O1'], 'verifier': {'type': 'reviewer', 'config': {
            'provider': 'kiro', 'model': model, 'max_minutes': 5, 'criteria': [{'id': 'R1', 'question': question}]}}}
        look = {'id': 'M2', 'title': 'Owner looks', 'covers': ['O1'], 'verifier': {'type': 'owner-manual'}}
        other = {'id': 'M3', 'title': 'Second review', 'covers': ['O1'], 'verifier': {'type': 'reviewer', 'config': {
            'provider': 'kiro', 'model': 'gpt-6-sol', 'max_minutes': 5, 'criteria': [{'id': 'R1', 'question': QUESTION}]}}}   # an approved seat, as strong
        out = sourced(plan_json(milestones=[review, other, look]), presentation=dict(OWNER_PART, acceptance_steps=['Do you see it?']))
        out['owner_gate'] = {'amendments': 'record-same-goal', 'acceptance': 'visible'}
        return out

    def start(self):
        plans.propose(self.ledger, 'P1', self.value('gpt-5.6-sol'), 'claude-sonnet-5-5')
        plans.approve(self.ledger, 'P1', 'owner', 'said yes in chat')

    def gate(self, value):
        return plans.amend(self.ledger, 'P1', value, 'reviewer out of quota', 'claude-sonnet-5-5')['amend_gate']

    def test_without_a_receipt_the_swap_is_not_recorded_by_evidence(self):
        self.start()
        self.assertEqual(self.gate(self.value('gpt-6-sol'))['gate'], 'exchange')

    def test_after_a_quota_receipt_the_swap_is_recorded(self):
        self.start()
        (self.root / 'a.txt').write_text('one\ntwo\n')
        with patch.object(reviewer, 'call', lambda *a, **k: ('', {}, 'quota_exhausted: kiro: limit reached', False, b'')):
            verdict.run(self.ledger, 'P1', 'M1')
        got = self.gate(self.value('gpt-6-sol'))
        self.assertEqual((got['gate'], got['tier']), ('record', 'incident'))

    def test_a_seat_not_approved_for_reviewing_is_the_owners_even_after_a_receipt(self):
        self.start()
        (self.root / 'a.txt').write_text('one\ntwo\n')
        with patch.object(reviewer, 'call', lambda *a, **k: ('', {}, 'quota_exhausted: kiro: limit reached', False, b'')):
            verdict.run(self.ledger, 'P1', 'M1')
        self.assertEqual(self.gate(self.value('gpt-5.6-terra'))['gate'], 'approve')
