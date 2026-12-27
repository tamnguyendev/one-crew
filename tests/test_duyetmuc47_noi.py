"""DUYETMUC47 part A, wiring: the amend gate, the exchange of the lead and the advisor, the check-file copies, the owner's way back, and writer
and reviewer of different makers. No model: advisor.call is replaced. No check is run except in the refusal test, which must refuse before running."""
import copy
import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

from onecrew.ledger import LedgerError
from onecrew.v2 import goal_gate, plan as plans, verdict
from onecrew.v2.verifiers import advisor, command
from tests.test_v2_l1 import PY, Fixture, plan_json
from tests.v2_fixture import OWNER_PART, sourced

GATE = {'amendments': 'record-same-goal', 'acceptance': 'visible'}
CHECKS = goal_gate.CHECKS


def said(points=(), judged=('milestones.M1',), **checks):
    value = {'checks': {c: checks.get(c, True) for c in CHECKS}, 'reasons': {c: 'unchanged' for c in CHECKS}, 'judged': list(judged),
             'points': [{'id': i, 'state': s, 'text': 'point ' + i} for i, s in points]}
    return 'EXCHANGE ' + json.dumps(value)


class Wiring(Fixture):
    def setUp(self):
        super().setUp()
        clock = patch.object(command, 'MIN_SECONDS', 0.0); clock.start(); self.addCleanup(clock.stop)
        folder = Path(self.temp.name) / 'checks'; folder.mkdir()
        self.check = folder / 'chk.py'; self.check.write_text('raise SystemExit(0)\n', encoding='utf-8')
        self.answers, self.prompts = [], []
        fake = patch.object(advisor, 'call', self.call); fake.start(); self.addCleanup(fake.stop)

    def call(self, prompt, *args, **kwargs):
        self.prompts.append(prompt)
        answer = self.answers.pop(0)
        return (answer, {}, None, False, answer.encode()) if answer is not None else ('', {}, 'provider down', False, b'')

    def value(self, argv=(), minutes=15, **extra):
        check = {'id': 'M1', 'title': 'Milestone M1', 'covers': ['O1'], 'verifier': {'type': 'command', 'config': {
            'argv': [PY, str(self.check), *argv], 'env_inputs': [str(self.check)], 'max_minutes': minutes, **extra}}}
        look = {'id': 'M2', 'title': 'Owner looks', 'covers': ['O1'], 'verifier': {'type': 'owner-manual'}}
        out = sourced(plan_json(milestones=[check, look]), presentation=dict(OWNER_PART, acceptance_steps=['Do you see it?']))
        out['owner_gate'] = dict(GATE)
        return out

    def start(self):
        plans.propose(self.ledger, 'P1', self.value(), 'claude')
        plans.approve(self.ledger, 'P1', 'owner', 'said yes in chat')

    def amend(self, value):
        return plans.amend(self.ledger, 'P1', value, 'how it runs', 'claude')

    def exchange(self, *answers):
        from onecrew.v2 import goal_exchange
        self.answers += list(answers)
        return goal_exchange.ask(self.ledger, 'P1')

    def reply(self, *ids):
        from onecrew.v2 import goal_exchange
        return goal_exchange.answer(self.ledger, 'P1', [{'id': i, 'action': 'declined', 'reason': 'same proof'} for i in ids])

    def state(self):
        with self.ledger.transaction() as conn:
            return plans.derive(self.ledger, conn, 'P1')

    def test_exchange_records_after_accept(self):
        self.start()
        view = self.amend(self.value(argv=['--jobs', '2']))
        self.assertEqual(view['amend_gate']['gate'], 'exchange')
        self.assertNotIn('plan.amend_recorded', self.kinds())
        self.assertEqual(self.exchange(said())['state'], 'recorded')
        state = self.state()
        self.assertEqual((state['approved']['revision'], state['approved']['by'], state['owner_approved']['revision']), (2, 'machine', 1))
        self.assertEqual(state['recorded'][0]['confirmed_by']['provider'], 'kiro')

    def test_open_points_reach_owner(self):
        self.start()
        self.amend(self.value(argv=['--jobs', '2']))
        self.exchange(said([('P1', 'open')]))
        self.reply('P1'); self.exchange(said([('P1', 'open')]))
        self.reply('P1'); self.assertEqual(self.exchange(said([('P1', 'open')]))['state'], 'owner')
        self.assertNotIn('plan.amend_recorded', self.kinds())
        with self.assertRaises(LedgerError): self.exchange(said())
        self.assertEqual(self.amend(self.value(argv=['--jobs', '3']))['amend_gate']['gate'], 'approve')

    def test_lead_written_turn_does_not_count(self):
        self.start()
        self.amend(self.value(argv=['--jobs', '2']))
        self.exchange(said([('P1', 'open')]))
        self.reply('P1')
        self.assertNotIn('plan.amend_recorded', self.kinds())
        with self.assertRaises(LedgerError): self.reply('P9')
        self.assertEqual(self.state()['approved']['revision'], 1)

    def test_changed_check_file_refused_at_verdict(self):
        self.start()
        self.check.write_text('raise SystemExit(0)  # weaker\n', encoding='utf-8')
        with self.assertRaisesRegex(LedgerError, 'Check file changed'):
            verdict.run(self.ledger, 'P1', 'M1')

    def test_missing_pin_asks_owner(self):
        self.check.unlink()
        self.start()
        self.check.write_text('raise SystemExit(0)\n', encoding='utf-8')
        self.assertEqual(self.amend(self.value(argv=['--jobs', '2']))['amend_gate']['gate'], 'approve')

    def test_revert_record_returns_owner_text(self):
        self.start()
        self.amend(self.value(argv=['--jobs', '2'])); self.exchange(said())
        plans.revert_record(self.ledger, 'P1', 'owner', 'go back')
        state = self.state()
        self.assertEqual((state['latest'], state['approved']['revision'], state['owner_approved']['revision']), (3, 3, 3))
        self.assertEqual(state['revisions'][3]['sha'], state['revisions'][1]['sha'])
        self.assertFalse(state['approved'].get('recorded'))

    def test_revert_refused_in_ai_session(self):
        self.start()
        self.amend(self.value(argv=['--jobs', '2'])); self.exchange(said())
        with patch.dict(os.environ, {'CLAUDE_CODE_CHILD_SESSION': '1'}):
            with self.assertRaises(LedgerError): plans.revert_record(self.ledger, 'P1', 'owner', 'go back')
        with self.assertRaises(LedgerError): plans.revert_record(self.ledger, 'P1', 'claude', 'go back')
        self.assertEqual(self.state()['latest'], 2)

    def test_auto_tier_records_at_amend(self):
        self.start()
        self.assertEqual(self.amend(self.value(minutes=10))['amend_gate']['gate'], 'record')
        self.assertEqual((self.state()['approved']['revision'], self.prompts), (2, []))

    def test_scope_change_stays_with_owner(self):
        self.start()
        value = self.value(); value['scope']['owned'].append('.github/ci.yml')     # a guarded path; a plain file is the advisor's
        self.assertEqual(self.amend(value)['amend_gate']['gate'], 'approve')
        self.assertEqual(self.prompts, [])

    def test_failed_advisor_is_retried_once_then_owner(self):
        self.start()
        self.amend(self.value(argv=['--jobs', '2']))
        self.assertEqual(self.exchange(None)['state'], 'failed, run again')
        self.assertEqual(self.exchange(None)['state'], 'owner')          # the second failure of the only seat: nobody left to ask
        self.assertNotIn('plan.amend_recorded', self.kinds())


def seats(writer, reviewer, lead='claude-opus-5-5'):
    return {'owner_gate': {'amendments': 'record-same-goal'}, 'milestones': [],
            'assignment': {'lead': {'model': lead}, 'roles': [dict(name='back-end', tools=['Read', 'Edit'], **writer),
                                                              dict(name='reviewer', tools=['Read'], **reviewer)]}}


class Makers(unittest.TestCase):
    """Writer and reviewer of different makers, judged by who makes the model, never by the tool that runs it."""
    BEFORE = seats({'model': 'claude-sonnet-5-5'}, {'engine': 'kiro', 'model': 'gpt-5.6-sol'})

    def decide(self, after, turns=(), lead_vendor='claude'):
        from onecrew.v2 import goal_gate
        return goal_gate.decide(copy.deepcopy(self.BEFORE), after, list(turns), sha='s', lead_vendor=lead_vendor,
                                known_providers=['codex', 'kiro'], diff_complete=True)

    def owner(self, after):
        got = self.decide(after)
        self.assertEqual(got['gate'], 'approve')
        self.assertIn('writer-reviewer', got['why'])

    def test_same_maker_through_two_tools(self):
        self.owner(seats({'engine': 'codex', 'model': 'gpt-6-astra'}, {'engine': 'kiro', 'model': 'gpt-5.6-sol'}))

    def test_same_maker_only_in_a_fallback_model(self):
        self.owner(seats({'model': 'claude-sonnet-5-5'}, {'engine': 'kiro', 'model': 'gpt-5.6-sol', 'fallback_models': ['claude-opus-5-5']}))

    def test_unknown_maker(self):
        self.owner(seats({'engine': 'kiro', 'model': 'm-9'}, {'engine': 'kiro', 'model': 'gpt-5.6-sol'}))

    def test_different_makers_go_to_the_exchange(self):
        got = self.decide(seats({'model': 'claude-opus-5-5'}, {'engine': 'kiro', 'model': 'gpt-5.6-sol'}))
        self.assertEqual(got['gate'], 'exchange')

    def test_advisor_of_the_leads_maker_or_unknown_maker_does_not_count(self):
        after = seats({'model': 'claude-opus-5-5'}, {'engine': 'kiro', 'model': 'gpt-5.6-sol'})
        for model in ('claude-opus-5-5', 'm-9'):
            turn = {'who': 'advisor', 'provider': 'kiro', 'model': model, 'sha': 's', 'points': [], 'judged': [], 'checks': {c: True for c in CHECKS}}
            self.assertEqual(self.decide(copy.deepcopy(after), [turn])['gate'], 'approve')

    def test_unknown_maker_of_the_lead(self):
        got = self.decide(seats({'model': 'claude-opus-5-5'}, {'engine': 'kiro', 'model': 'gpt-5.6-sol'}), lead_vendor=None)
        self.assertEqual(got['gate'], 'approve')
