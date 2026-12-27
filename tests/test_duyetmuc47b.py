"""DUYETMUC47B, pure rules (no ledger, no file written, no AI-session marker touched): who makes a model, and who is asked about a revision.
Each rule has its counter-case: a wrong vendor name, an incident only claimed, a weaker check, a wider scope."""
import copy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from onecrew.v2 import amend_gate, contract as contracts, goal_exchange, goal_gate, providers

CHECKS = goal_gate.CHECKS
QUESTION = 'Does the diff show a busy or unreadable ledger is refused? fail if not.'


def contract(amendments='record-minor'):
    return {'owner_gate': {'amendments': amendments, 'acceptance': 'visible'}, 'title': 'T',
            'understanding': {'restated_goal': 'Keep the ledger safe.'}, 'items': [{'id': 'I1', 'tier': 'must', 'title': 'safe ledger'}],
            'decisions': [{'id': 'D1', 'choice': 'a short wait'}], 'output': ['the fix'],
            'scope': {'owned': ['pkg/a.py', 'pkg/b.py']}, 'presentation': {'risk': ['may be slow'], 'user_sees': ['a message']},
            'budget': {'max_calls': 100, 'time': 120},
            'milestones': [
                {'id': 'M1', 'title': 'tests', 'verifier': {'type': 'command', 'config': {'argv': ['python', 'check.py'], 'max_minutes': 30}}},
                {'id': 'MR', 'title': 'review', 'verifier': {'type': 'reviewer', 'config': {
                    'provider': 'kiro', 'model': 'gpt-5.6-sol', 'max_minutes': 20, 'criteria': [{'id': 'R1', 'question': QUESTION}]}}},
                {'id': 'MD', 'title': 'second review', 'verifier': {'type': 'reviewer', 'config': {
                    'provider': 'kiro', 'model': 'gpt-5.6-terra', 'max_minutes': 20, 'criteria': [{'id': 'R1', 'question': QUESTION}]}}}]}


def changed(change, amendments='record-minor'):
    after = contract(amendments)
    change(after)
    return after


def config(c, mid='MR'):
    return next(m for m in c['milestones'] if m['id'] == mid)['verifier']['config']


OWNER = {                                        # always the owner's, whatever the advisor says
    'goal reworded': lambda c: c['understanding'].update(restated_goal='Keep the ledger mostly safe.'),
    'decision removed': lambda c: c.update(decisions=[]),
    'item removed': lambda c: c.update(items=[]),
    'item no longer a must': lambda c: c['items'][0].update(tier='should'),
    'item retitled': lambda c: c['items'][0].update(title='safer ledger'),
    'item replaced': lambda c: c['items'][0].update(id='I2', title='another thing'),
    'result reworded': lambda c: c.update(output=['the fix and its tests']),
    'result replaced, same count': lambda c: c.update(output=['another result']),
    'result reworded while one is added': lambda c: c.update(output=['the fix, mostly', 'its tests']),
    'result removed': lambda c: c.update(output=[]),
    'result added': lambda c: c['output'].append('its tests'),
    'what the owner sees': lambda c: c['presentation'].update(user_sees=['a log line']),
    'what the owner tries': lambda c: c['presentation'].update(acceptance_steps=['run two scripts']),
    'scope into rights': lambda c: c['scope']['owned'].append('pkg/auth.py'),
    'criterion replaced': lambda c: config(c)['criteria'][0].update(id='R2'),
    'criterion removed': lambda c: config(c).update(criteria=[]),
    'check removed': lambda c: c['milestones'].pop(0),
    'check program changed': lambda c: config(c, 'M1').update(argv=['cmd', 'check.py']),
    'more calls': lambda c: c['budget'].update(max_calls=200),
    'time over every ceiling': lambda c: config(c, 'M1').update(max_minutes=300),
    'request reworded': lambda c: c['presentation'].update(request='Keep it safe, please.'),
}

JUDGED = {                                       # recorded only when both agree
    'question narrowed': lambda c: config(c)['criteria'][0].update(question='Does the diff show a busy ledger is refused? fail if not.'),
    'question added': lambda c: config(c)['criteria'].append({'id': 'R2', 'question': 'Anything? fail if not.'}),
    'title reworded': lambda c: c.update(title='T2'),
    'decision reworded': lambda c: c['decisions'][0].update(choice='a short wait, then one message'),
    'decision added': lambda c: c['decisions'].append({'id': 'D2', 'choice': 'say which ledger'}),
    'item added': lambda c: c['items'].append({'id': 'I2', 'tier': 'should', 'title': 'a message too'}),
    'not doing added': lambda c: c.update(non_goals=['no new command']),
    'risk added': lambda c: c['presentation']['risk'].append('may lose data'),
    'file added': lambda c: c['scope']['owned'].append('pkg/c.py'),
    'scope narrowed': lambda c: c['scope'].update(owned=['pkg/a.py']),
    'checker changed': lambda c: config(c, 'M1').update(argv=['python', 'check2.py']),
    'more time': lambda c: config(c, 'M1').update(max_minutes=45),
}


def agreed(provider='codex', model='gpt-6-astra', judged=('milestones.M1', 'milestones.MR', 'items', 'scope.owned'), **checks):
    # `checks`: the answers that are not True
    return {'who': 'advisor', 'provider': provider, 'model': model, 'sha': 's', 'points': [], 'judged': list(judged),
            'checks': {c: checks.get(c, True) for c in CHECKS}}


def decide(change, turns=(), incidents=None, amendments='record-minor'):
    return goal_gate.decide(contract(amendments), changed(change, amendments), list(turns), sha='s', lead_vendor='claude', diff_complete=True,
                            known_providers=['codex', 'kiro'], incidents=incidents)


class Makers(unittest.TestCase):
    def test_known_makers(self):
        for model, vendor in (('claude-opus-5-5', 'claude'), ('gpt-5.6-sol', 'codex'), ('grok-4.7', 'xai'), ('qwen3-coder', 'alibaba'), ('glm-5', 'zhipu')):
            self.assertEqual(providers.model_vendor(model), vendor, model)

    def test_a_strange_name_is_unknown_never_another_vendor(self):
        for model in ('auto', 'm-9', 'grokking-model', 'my-gpt', 'not-claude'):
            self.assertIsNone(providers.model_vendor(model), model)
            self.assertIsNone(providers.reviewer_vendor('kiro', model), model)
            self.assertEqual(providers.independence('claude-sonnet-5-5', 'claude-sonnet-5-5', 'kiro', model)['level'], 'unknown_author_vendor', model)

    def test_the_gateway_is_not_a_maker(self):
        self.assertEqual(providers.independence('kiro', None, 'kiro', 'gpt-5.6-sol')['level'], 'unknown_author_vendor')

    def test_record_minor_refuses_a_role_change_with_an_unknown_lead(self):
        def block(model, lead):
            return dict(contract('record-minor'), assignment={'guide': 'g', 'lead': {'model': lead}, 'roles': [
                {'name': 'r', 'engine': 'kiro', 'model': model, 'fallback_models': ['gpt-5.6-terra'] if model != 'gpt-5.6-terra' else ['gpt-5.6-sol'],
                 'tools': ['Read']}]})
        review = {'verdict': 'ok', 'provider': 'codex', 'model': 'gpt-6-astra', 'reason': 'fine', 'evidence': True,
                  'checks': {c: True for c in amend_gate.ROLE_CHECKS}}
        got = amend_gate.classify(block('gpt-5.6-sol', 'm-9'), block('gpt-5.6-terra', 'm-9'), review)
        self.assertEqual(got['gate'], 'approve')


class Asked(unittest.TestCase):
    def test_what_is_always_the_owners_stays_so_when_both_agree(self):
        for amendments in goal_gate.GATES:
            for name, change in OWNER.items():
                with self.subTest(name, amendments=amendments):
                    self.assertEqual(decide(change, [agreed()], {'MR': 'quota'}, amendments)['gate'], 'approve')

    def test_the_rest_waits_for_the_advisor_and_is_recorded_when_it_agrees(self):
        for amendments in goal_gate.GATES:
            for name, change in JUDGED.items():
                with self.subTest(name, amendments=amendments):
                    self.assertEqual(decide(change, amendments=amendments)['gate'], 'exchange')
                    got = decide(change, [agreed()], amendments=amendments)
                    self.assertEqual((got['gate'], got['tier']), ('record', 'judge'))

    def test_an_advisor_that_sees_a_weaker_check_is_no_agreement(self):
        self.assertNotEqual(decide(JUDGED['question narrowed'], [agreed(proof_still_enough=False)])['gate'], 'record')

    def test_an_advisor_that_sees_another_goal_sends_it_to_the_owner(self):
        self.assertEqual(decide(JUDGED['question narrowed'], [agreed(goal_same=False)])['gate'], 'approve')

    def test_an_advisor_with_a_wrong_or_unknown_vendor_does_not_agree(self):
        for provider, model in (('codex', 'claude-opus-5-5'), ('claude', 'gpt-6-astra'), ('kiro', 'my-gpt'), ('kiro', 'claude-opus-5-5')):
            with self.subTest(model, provider=provider):
                self.assertEqual(decide(JUDGED['risk added'], [agreed(provider, model)])['gate'], 'approve')

    def test_approve_all_is_untouched(self):
        self.assertEqual(decide(JUDGED['risk added'], [agreed()], amendments='approve-all')['gate'], 'approve')


class Incident(unittest.TestCase):
    def swap(self, c):
        config(c).update(model='gpt-6-sol')          # the seat of the second review, as strong as the one refused

    def decide(self, change, incidents=None):
        before = changed(lambda c: config(c, 'MD').update(model='gpt-6-sol'))
        after = copy.deepcopy(before)
        change(after)
        return goal_gate.decide(before, after, [], sha='s', lead_vendor='claude', diff_complete=True, known_providers=['codex', 'kiro'], incidents=incidents)

    def test_the_swap_to_an_approved_model_after_a_receipt_needs_no_advisor(self):
        got = self.decide(self.swap, incidents={'MR': 'quota'})
        self.assertEqual((got['gate'], got['tier']), ('record', 'incident'))

    def test_a_model_the_owner_never_approved_is_the_owners(self):
        self.assertEqual(self.decide(lambda c: config(c).update(model='gpt-5.6-mini'), incidents={'MR': 'quota'})['gate'], 'approve')

    def test_a_claimed_incident_is_not_evidence(self):
        for incidents in (None, {}, {'M1': 'quota'}, {'MR': 'timeout'}, {'MR': 'unavailable'}, {'MR': 'said so'}):
            with self.subTest(incidents):
                self.assertEqual(self.decide(self.swap, incidents=incidents)['gate'], 'exchange')

        def claim(c):
            self.swap(c); c['incident'] = {'MR': 'quota'}
        self.assertEqual(self.decide(claim)['gate'], 'approve')

    def test_an_incident_covers_nothing_else(self):
        def more(c):
            self.swap(c); c['presentation']['user_sees'] = ['another thing']
        self.assertEqual(self.decide(more, incidents={'MR': 'quota'})['gate'], 'approve')


# KHOASO46, criterion R5: what the owner approved and what the machine recorded one revision later with nobody reading it
R5_APPROVED = ('Per D4, does a busy ledger on the hook path cost a short bounded wait, print ledger_busy to stderr and leave the notice for later, '
               'while no busy or unreadable ledger ever turns a block into an allow? Cite file:line. Fail if not.')
R5_NARROWED = ('Per D4, does a busy ledger on the hook path cost a short bounded wait, print ledger_busy to stderr and leave the notice for later, '
               'while a busy ledger never lets a Stop go that the usual block and STOP_BLOCK_CAP would hold? Intended: the plan file decides blocks; '
               'a ledger unreadable for another reason is handled as before. Cite file:line. Fail if not.')


class Khoaso46(unittest.TestCase):
    def setUp(self):
        self.approved, self.later = contract(), contract()
        config(self.approved)['criteria'][0]['question'] = R5_APPROVED
        config(self.later)['criteria'][0]['question'] = R5_NARROWED

    def decide(self, turn):
        return goal_gate.decide(self.approved, self.later, [turn], sha='s', lead_vendor='claude', diff_complete=True, known_providers=['codex', 'kiro'])

    def test_the_advisor_is_shown_the_approved_words_beside_the_latest(self):
        asked = goal_exchange.question(self.approved, self.later, {}, [], '')
        for text in (R5_APPROVED, R5_NARROWED, 'would have caught', 'nothing_weaker'):
            self.assertIn(text, asked)
        self.assertIn({'where': 'milestones.MR.R1', 'approved': R5_APPROVED, 'now': R5_NARROWED}, goal_gate.reworded(self.approved, self.later))

    def test_a_case_that_now_passes_is_never_recorded(self):
        self.assertNotEqual(self.decide(agreed(nothing_weaker=False))['gate'], 'record')

    def test_an_answer_that_skips_the_question_is_no_agreement(self):
        turn = agreed()
        del turn['checks']['nothing_weaker']
        self.assertNotEqual(self.decide(turn)['gate'], 'record')

    def test_a_choice_turned_round_is_never_recorded(self):
        self.assertNotEqual(self.decide(agreed(no_choice_reversed=False))['gate'], 'record')


class Backup(unittest.TestCase):
    def test_the_backups_are_approved_models_of_another_maker_than_the_writers(self):
        self.assertEqual(goal_exchange.seats(contract()), [('kiro', 'gpt-5.6-sol'), ('kiro', 'gpt-5.6-terra')])
        written = dict(contract(), assignment={'lead': {'model': 'claude-opus-5-5'}, 'roles': [
            {'name': 'dev', 'engine': 'kiro', 'model': 'gpt-5.6-sol', 'tools': ['Edit']}]})
        self.assertEqual(goal_exchange.seats(written), [])

    def test_a_reviewing_role_without_a_tool_list_is_not_counted_as_a_writer(self):
        block = {'roles': [{'name': 'dev', 'model': 'claude-sonnet-5-5', 'tools': ['Edit']}, {'name': 'reviewer', 'engine': 'codex', 'model': 'gpt-6-astra'}]}
        self.assertEqual(goal_gate.writers({'assignment': block}), {'claude'})

    def test_a_usage_limit_drops_a_seat_at_once_another_failure_the_second_time(self):
        def row(why, model='gpt-5.6-sol'):
            return {'failed': True, 'why': why, 'turn': {'provider': 'kiro', 'model': model}}
        self.assertEqual(goal_exchange.unreachable([row(providers.QUOTA + ': kiro')]), {('kiro', 'gpt-5.6-sol')})
        self.assertEqual(goal_exchange.unreachable([row('timeout')]), set())
        self.assertEqual(goal_exchange.unreachable([row('timeout'), row('timeout')]), {('kiro', 'gpt-5.6-sol')})

    def test_another_advisor_takes_over_only_when_the_machine_says_the_first_failed(self):
        first = dict(agreed('kiro', 'gpt-5.6-sol'), sha='old')
        second = agreed('codex', 'gpt-6-astra')
        spoken = lambda turn: goal_gate.exchange([first, turn], 's', 'claude', allowed=None)['state']
        self.assertEqual(spoken(second), 'owner')
        self.assertEqual(spoken(dict(second, after_failure=True)), 'accepted')

    def test_an_advisor_of_a_writers_maker_does_not_count(self):
        self.assertEqual(goal_gate.exchange([agreed()], 's', 'claude', written_by={'codex'}, allowed=None)['state'], 'owner')


class Line(unittest.TestCase):
    def test_the_line_says_what_changed_from_the_contracts(self):
        got = goal_gate.summary(contract(), changed(JUDGED['question narrowed']), ['milestones.MR'])
        self.assertEqual(got, 'MR: viết lại câu soát R1')


def lead(*ids):
    return {'who': 'lead', 'sha': 's', 'answers': [{'id': i, 'action': 'declined', 'reason': 'why'} for i in ids]}


def point(state='open'):
    return {'id': 'P1', 'state': state, 'text': 'a case'}


class TakenOut(unittest.TestCase):
    """Added after each rule was taken out in turn and no case above turned red."""

    def state_of(self, *turns, **kw):
        return decide(JUDGED['question narrowed'], list(turns), **kw)

    def test_the_rounds_end(self):
        first = dict(agreed(), points=[point()])
        self.assertEqual(self.state_of(*[first, lead('P1')] * 3, dict(agreed(), points=[point('accepted')]))['gate'], 'approve')

    def test_the_advisor_is_not_asked_again_before_the_answer(self):
        self.assertEqual(self.state_of(dict(agreed(), points=[point()]), dict(agreed(), points=[point('accepted')]))['gate'], 'approve')

    def test_agreement_on_an_earlier_text_does_not_record(self):
        self.assertNotEqual(self.state_of(dict(agreed(), sha='older'))['gate'], 'record')

    def test_a_touched_check_the_advisor_did_not_name_does_not_record(self):
        self.assertNotEqual(self.state_of(agreed(judged=()))['gate'], 'record')

    def test_a_goal_seen_to_change_does_not_wait_for_the_answer(self):
        self.assertEqual(self.state_of(dict(agreed(goal_same=False), points=[point()]))['gate'], 'approve')

    def decide_with(self, change, **kw):
        kw = dict({'sha': 's', 'lead_vendor': 'claude', 'diff_complete': True, 'known_providers': ['codex', 'kiro']}, **kw)
        return goal_gate.decide(contract(), changed(change), [agreed()], **kw)

    def test_after_five_records_the_owner_is_asked(self):
        self.assertEqual(self.decide_with(JUDGED['risk added'], records=4)['gate'], 'record')
        self.assertEqual(self.decide_with(JUDGED['risk added'], records=5)['gate'], 'approve')

    def test_a_check_file_that_cannot_be_shown_is_the_owners(self):
        self.assertEqual(self.decide_with(JUDGED['checker changed'], diff_complete=False)['gate'], 'approve')

    def test_the_owners_own_try_step_is_the_owners(self):
        before = contract()
        before['milestones'].append({'id': 'M9', 'title': 'you try it', 'verifier': {'type': 'owner-manual'}})
        after = copy.deepcopy(before)
        after['milestones'][-1]['title'] = 'nothing to try'
        got = goal_gate.decide(before, after, [agreed()], sha='s', lead_vendor='claude', diff_complete=True)
        self.assertEqual(got['gate'], 'approve')

    def test_code_sent_to_a_maker_the_contract_never_used_is_the_owners(self):
        add = lambda c: config(c).update(provider='codex', model='gpt-6-astra')
        self.assertEqual(self.decide_with(add, known_providers=[])['gate'], 'approve')

    def test_a_reviewer_swapped_to_the_leads_maker_is_the_owners(self):
        self.assertEqual(self.decide_with(lambda c: config(c).update(model='claude-opus-5-5'))['gate'], 'approve')

    def test_the_owners_quote_is_never_judged_by_an_advisor(self):
        before = dict(contract(), origin={'quote': 'keep it safe'})
        after = dict(contract(), origin={'quote': 'keep it mostly safe'})
        got = goal_gate.decide(before, after, [agreed()], sha='s', lead_vendor='claude', diff_complete=True)
        self.assertEqual((got['gate'], got['owner_paths']), ('approve', ['origin']))

    def test_an_advisor_of_the_leads_maker_does_not_count_even_when_another_maker_writes(self):
        self.assertEqual(goal_gate.exchange([agreed()], 's', 'codex', written_by={'claude'}, allowed=None)['state'], 'owner')

    def test_the_exchange_compares_with_what_the_owner_approved_not_with_a_later_record(self):
        from unittest.mock import patch
        from onecrew.v2 import plan as plans
        state = {'status': 'approved', 'latest': 3, 'approved': {'revision': 2}, 'owner_approved': {'revision': 1}, 'owner_approval_seq': 1,
                 'exchange': [], 'recorded': [], 'revisions': {3: {'gate': {'gate': 'exchange'}}}}
        with patch.object(plans, 'anchor_events', lambda *a: state), patch.object(plans, 'load', lambda ledger, st, revision: ({'revision': revision}, 'sha')):
            _, latest, approved, waiting = goal_exchange._waiting(None, None, 'P1')
        self.assertEqual((latest, approved['revision'], waiting['revision']), (3, 1, 3))



def with_roles(dev_model, review_model):
    roles = [{'name': 'dev', 'engine': 'codex', 'model': dev_model, 'tools': ['Edit']},
             {'name': 'reviewer', 'engine': 'kiro', 'model': review_model, 'tools': ['Read']}]
    return dict(contract(), assignment={'guide': 'g', 'lead': {'model': 'claude-opus-5-5'}, 'roles': roles})


class SecondReading(unittest.TestCase):
    """Cases from the independent reading of r8."""
    def tier(self, before, after, **kw):
        got = goal_gate.decide(before, after, [], sha='s', lead_vendor='claude', diff_complete=True, known_providers=['codex', 'kiro'], **kw)
        return got['gate'], got['tier']

    def test_a_quota_receipt_never_changes_how_the_reviewer_is_signed_in(self):
        after = contract(); config(after).update(model='gpt-5.6-terra', auth='api')
        self.assertNotEqual(self.tier(contract(), after, incidents={'MR': 'quota'})[1], 'incident')

    def test_a_quota_receipt_never_swaps_a_writer(self):
        before, after = with_roles('gpt-5.6-sol', 'gpt-5.6-sol'), with_roles('gpt-5.6-terra', 'gpt-5.6-sol')
        self.assertNotEqual(self.tier(before, after, incidents={'MR': 'quota'})[1], 'incident')

    def test_an_emptied_rehearsal_is_a_removed_check(self):
        full = {'steps': [{'id': 'S1'}], 'rehearses': [{'milestone': 'M1'}], 'scenarios': [{'step': 'S1'}]}
        empty = {'steps': [], 'rehearses': [], 'scenarios': []}
        self.assertEqual(self.tier(dict(contract(), rehearsal=full), dict(contract(), rehearsal=empty)), ('approve', 'owner'))

    def test_a_reworded_sentence_outside_the_usual_fields_stands_beside_the_approved_one(self):
        before = dict(contract(), understanding={'restated_goal': 'Keep the ledger safe.', 'assumptions': ['the disk is local']})
        after = dict(contract(), understanding={'restated_goal': 'Keep the ledger safe.', 'assumptions': ['the disk may be remote']})
        got = [(p['approved'], p['now']) for p in goal_gate.reworded(before, after)]
        self.assertIn(('the disk is local', 'the disk may be remote'), got)

    def test_a_writer_that_only_the_waiting_revision_names_bars_its_maker(self):
        waiting = with_roles('gpt-6-astra', 'gpt-5.6-sol')
        self.assertEqual(goal_exchange.seats(contract(), waiting), [])

    def test_two_places_with_the_same_words_are_both_compared(self):
        before = dict(contract(), understanding={'restated_goal': 'g', 'assumptions': ['the disk is local', 'the disk is local']})
        after = dict(contract(), understanding={'restated_goal': 'g', 'assumptions': ['the disk is local', 'the disk may be remote']})
        self.assertIn('the disk may be remote', [p['now'] for p in goal_gate.reworded(before, after)])

    def test_the_changed_line_says_added_or_removed_role(self):
        one, two = contract(), with_roles('gpt-5.6-sol', 'gpt-5.6-sol')
        self.assertIn('thêm vai dev', goal_gate.summary(one, two, ['assignment.roles.dev']))
        self.assertIn('bỏ vai dev', goal_gate.summary(two, one, ['assignment.roles']))


class LastReading(unittest.TestCase):
    """Cases from the last independent reading."""
    def with_options(self, *ids, word='way'):
        return lambda c: c.update(options={'recommended': ids[0], 'reason': 'r', 'items': [{'id': i, 'summary': f'{word} {i}'} for i in ids]})

    def test_a_removed_option_is_the_owners_and_a_reworded_one_is_shown(self):
        old = changed(self.with_options('A', 'B'))
        self.assertIn('options (a choice removed)', goal_gate.triage(old, changed(self.with_options('A'))).owner)
        new = changed(self.with_options('A', 'B', word='road'))
        self.assertEqual(goal_gate.triage(old, new).owner, [])
        self.assertIn('options.A', str(goal_gate.reworded(old, new)))

    def test_fewer_rights_are_still_read(self):
        old = changed(lambda c: c.update(authority={'edit_tests': True}))
        new = changed(lambda c: c.update(authority={'edit_tests': False}))
        t = goal_gate.triage(old, new)
        self.assertEqual((t.auto, t.judge), ([], ['authority']))

    def test_a_new_lead_of_another_maker_bars_that_maker_as_advisor(self):
        lead = lambda model: changed(lambda c: c.update(assignment={'lead': {'model': model}, 'roles': [
            {'name': 'impl', 'engine': 'kiro', 'model': 'grok-4.7', 'tools': ['Edit']}]}))
        old, new = lead('claude-opus-5'), lead('gpt-5.6-sol')
        makers = [goal_gate.maker(*s) for s in goal_exchange.seats(old, new)]
        self.assertNotIn(goal_gate.maker(None, 'gpt-5.6-sol'), makers)


class VersionInResultText(unittest.TestCase):
    def test_a_new_checker_version_in_the_words_of_a_result_is_still_the_owners(self):
        made = lambda n: changed(lambda c: (c['items'][0].update(title=f'proved by kiem-x.r{n}.py'), c.update(output=[f'report of kiem-x.r{n}.py'])))
        self.assertEqual(sorted(set(goal_gate.triage(made(5), made(6)).owner) & {'items', 'output'}), ['items', 'output'])


class Renamed(unittest.TestCase):
    def test_a_renamed_review_is_read_by_the_advisor(self):
        t = goal_gate.triage(contract(), changed(lambda c: c['milestones'][1].update(title='format check only')))
        self.assertEqual((t.auto, t.owner, 'milestones.MR' in t.judge), ([], [], True))


# The exchange rules of part A, on a change part B still lets the advisor judge.
def points(**states):
    return [{'id': i, 'state': s, 'text': f'case {i}'} for i, s in states.items()]


def answer(*ids, reason='why'):
    return {'who': 'lead', 'sha': 's', 'answers': [{'id': i, 'action': 'declined', 'reason': reason} for i in ids]}


def asked(**states):
    return dict(agreed(), points=points(**states))


class KeptFromPartA(unittest.TestCase):
    def after(self, *turns):
        return decide(JUDGED['question narrowed'], list(turns))

    def test_the_advisor_accepts_after_the_answer(self):
        self.assertEqual(self.after(asked(P1='open'), answer('P1'), asked(P1='accepted'))['gate'], 'record')

    def test_an_answer_of_the_lead_closes_nothing(self):
        got = self.after(asked(P1='open'), answer('P1'))
        self.assertEqual((got['gate'], got['exchange']['state']), ('exchange', 'advisor'))

    def test_an_empty_reason_is_not_an_answer(self):
        self.assertEqual(self.after(asked(P1='open'), answer('P1', reason=' '))['exchange']['state'], 'lead')

    def test_a_point_left_out_stays_open(self):
        got = self.after(asked(P1='open', P2='open'), answer('P1', 'P2'), asked(P1='accepted'))
        self.assertEqual([p['id'] for p in got['exchange']['open']], ['P2'])
        self.assertNotEqual(got['gate'], 'record')

    def test_after_three_turns_the_owner_gets_only_the_open_points_with_both_sides(self):
        got = self.after(asked(P1='open', P2='open'), answer('P1', 'P2'), asked(P1='open', P2='accepted'), answer('P1'), asked(P1='open'))
        self.assertEqual((got['gate'], got['exchange']['open']), ('approve', [{'id': 'P1', 'advisor': 'case P1', 'lead': 'why'}]))

    def test_an_advisor_that_did_not_look_at_the_check_has_not_agreed(self):
        self.assertNotEqual(self.after(dict(agreed(), judged=['items']))['gate'], 'record')


class ReviewOfTheFinalPatches(unittest.TestCase):
    def test_a_marker_given_to_pytest_is_a_selector(self):
        check = lambda word: [{'id': 'M1', 'verifier': {'type': 'command', 'config': {'argv': ['pytest', '-m', word]}}}]
        self.assertEqual(goal_gate.dropped_checks(check('all'), check('smoke')), ['milestones.M1.tests'])

    def test_a_reworded_role_sentence_is_shown_beside_the_approved_one(self):
        role = lambda text: {'assignment': {'roles': [{'name': 'tester', 'description': text, 'prompt': 'write the tests'}]}}
        got = goal_gate.reworded(role('every test runs on a fresh copy'), role('tests run on any copy'))
        self.assertEqual([(r['where'], r['approved']) for r in got], [('assignment.roles.tester.description', 'every test runs on a fresh copy')])

    def test_a_quota_receipt_of_another_reviewer_is_no_incident(self):
        state = {'owner_approved': {'revision': 1}, 'verdicts': [{'revision': 1, 'milestone': 'MR', 'result': 'inconclusive',
                 'provider_error': providers.QUOTA + ': x', 'provider': 'kiro', 'model': 'gpt-5.6-sol'}]}
        with patch.object(goal_exchange, '_silent', lambda *a: True):      # the receipt: AUsageLimitAfterAnAnswer of test_duyetmuc47c
            self.assertEqual(goal_exchange.incidents(None, state, contract()), {'MR': 'quota'})
            self.assertEqual(goal_exchange.incidents(None, state, changed(lambda c: config(c).update(model='gpt-5.6-terra'))), {})


class SecondReviewOfTheFinalPatches(unittest.TestCase):
    def test_a_role_left_with_no_model_is_not_a_remedy(self):
        role = {'name': 'reviewer', 'engine': 'kiro', 'model': 'gpt-5.6-sol', 'tools': ['Read']}
        before = changed(lambda c: c.update(assignment={'roles': [role]}))
        after = changed(lambda c: c.update(assignment={'roles': [{k: v for k, v in role.items() if k != 'model'}]}))
        self.assertFalse(goal_gate.remedies(before, after, 'assignment.roles.reviewer', {'MR': 'quota'}))

    def test_a_reworded_sentence_of_a_check_setting_is_shown_beside_the_approved_one(self):
        with_note = lambda text: changed(lambda c: config(c).update(note=text))
        got = goal_gate.reworded(with_note('read every changed line'), with_note('read what you like'))
        self.assertEqual([(r['where'], r['now']) for r in got], [('milestones.MR.config.note', 'read what you like')])

    def test_another_order_is_not_told_as_the_approved_text(self):
        swapped = changed(lambda c: c['scope'].update(owned=['pkg/b.py', 'pkg/a.py']))
        self.assertNotIn('trở về đúng bản', goal_gate.summary(contract(), swapped, []))
        self.assertIn('trở về đúng bản', goal_gate.summary(contract(), contract(), []))


class LeadDecisions(unittest.TestCase):
    def test_a_reviewer_never_moves_to_a_seat_approved_only_for_writing(self):
        writer = {'name': 'back-end', 'engine': 'kiro', 'model': 'gpt-5.6-mini', 'tools': ['Read', 'Edit']}
        reader = {'name': 'reviewer', 'engine': 'kiro', 'model': 'gpt-5.6-sol', 'tools': ['Read']}
        before = changed(lambda c: c.update(assignment={'roles': [writer, reader]}))
        check = changed(lambda c: (c.update(assignment={'roles': [writer, reader]}), config(c).update(model='gpt-5.6-mini')))
        role = changed(lambda c: c.update(assignment={'roles': [writer, dict(reader, model='gpt-5.6-mini')]}))
        self.assertFalse(goal_gate.remedies(before, check, 'milestones.MR', {'MR': 'quota'}))
        self.assertFalse(goal_gate.remedies(before, role, 'assignment.roles.reviewer', {'MR': 'quota'}))
        seated = changed(lambda c: (c.update(assignment={'roles': [writer, reader]}), config(c).update(model='gpt-5.6-terra')))
        self.assertTrue(goal_gate.remedies(before, seated, 'milestones.MR', {'MR': 'quota'}))

    def test_a_not_doing_sentence_is_dropped_or_rewritten_only_by_the_owner(self):
        base = changed(lambda c: (c.update(non_goals=['no push', 'no new command']), c['presentation'].update(not_doing='no push')))
        owners = lambda change: goal_gate.triage(base, (lambda c: (change(c), c)[1])(copy.deepcopy(base))).owner
        self.assertIn('non_goals', owners(lambda c: c.update(non_goals=['no push'])))
        self.assertIn('non_goals', owners(lambda c: c.update(non_goals=['no push', 'no new command for users'])))
        self.assertIn('presentation.not_doing', owners(lambda c: c['presentation'].update(not_doing='no push today')))
        self.assertEqual(owners(lambda c: c.update(non_goals=['no new command', 'no push', 'no tag'])), [])


class OnlyTheRefusedSeat(unittest.TestCase):
    """The receipt of MR refuses kiro gpt-5.6-sol: only that seat of a reading role moves unasked."""

    def gate(self, model, spare, spare_before='gpt-6-sol'):
        before = contract()
        role = lambda name, first, *rest: {'name': name, 'engine': 'kiro', 'model': first, 'fallback_models': list(rest), 'tools': ['Read']}
        before['assignment'] = {'roles': [role('reader', 'gpt-5.6-sol', spare_before), role('pool', 'gpt-7-sol', 'gpt-8-sol', 'gpt-6-sol')]}
        after = copy.deepcopy(before)
        after['assignment']['roles'][0].update(model=model, fallback_models=spare)
        got = goal_gate.decide(before, after, [], sha='s', lead_vendor='claude', diff_complete=True, known_providers=['codex', 'kiro'],
                               incidents={'MR': 'quota'})
        return got['gate'], got['tier']

    def test_the_refused_seat_kept_and_another_one_moved_is_not_recorded_unasked(self):
        self.assertEqual(self.gate('gpt-5.6-sol', ['gpt-7-sol']), ('exchange', 'judge'))

    def test_another_seat_moved_with_the_refused_one_is_not_recorded_unasked(self):
        for name, spare in (('moved', ['gpt-8-sol']), ('added', ['gpt-6-sol', 'gpt-8-sol']), ('dropped', [])):
            with self.subTest(name):
                self.assertEqual(self.gate('gpt-7-sol', spare), ('exchange', 'judge'))

    def test_the_refused_seat_alone_is_replaced_on_the_receipt(self):
        self.assertEqual(self.gate('gpt-7-sol', ['gpt-6-sol']), ('record', 'incident'))
        self.assertEqual(self.gate('gpt-7-sol', ['gpt-5.6-terra'], 'gpt-5.6-terra'), ('record', 'incident'))


class ThirdReviewOfTheFinalPatches(unittest.TestCase):
    def test_a_revision_recorded_after_the_exchange_says_what_changed(self):
        from unittest.mock import patch
        from onecrew.v2 import plan as plans
        state = {'owner_approval_seq': 7, 'revisions': {2: {'sha': 's'}}, 'owner_approved': {'revision': 1}, 'task_id': 't', 'name': 'P1'}
        view = {'gate': 'record', 'kinds': ['cung-muc-tieu'], 'tier': 'judge', 'paths': ['title'], 'changed': 'doi ten hop dong'}
        sent = []
        with patch.object(goal_exchange, '_waiting', lambda *a: (state, 2, {}, {})), patch.object(plans, '_amend_gate', lambda *a: view), \
             patch.object(goal_exchange, 'evaluate', lambda *a: ({'gate': 'record'}, 's', {}, None)), \
             patch.object(plans, 'emit', lambda ledger, conn, task, kind, payload: sent.append((kind, payload))):
            self.assertTrue(goal_exchange._record(None, None, 'P1', 7))
        self.assertEqual(dict(sent)[plans.RECORD_KIND].get('changed'), 'doi ten hop dong')

    def test_a_quota_of_one_tool_moves_no_role_of_another(self):
        def block(first):
            return changed(lambda c: c.update(assignment={'roles': [
                {'name': 'reviewer', 'engine': first[0], 'model': first[1], 'tools': ['Read']},
                {'name': 'second-review', 'engine': 'codex', 'model': 'gpt-5.6-terra', 'tools': ['Read']},
                {'name': 'kiro-review', 'engine': 'kiro', 'model': 'gpt-5.6-terra', 'tools': ['Read']}]}))
        path = 'assignment.roles.reviewer'
        self.assertFalse(goal_gate.remedies(block(('codex', 'gpt-5.6-sol')), block(('codex', 'gpt-5.6-terra')), path, {'MR': 'quota'}))
        self.assertTrue(goal_gate.remedies(block(('kiro', 'gpt-5.6-sol')), block(('kiro', 'gpt-5.6-terra')), path, {'MR': 'quota'}))


class AllowedAdvisor(unittest.TestCase):
    def test_an_advisor_the_approved_contract_does_not_allow_does_not_count(self):
        before = dict(contract(), models={'codex': ['gpt-6-astra'], 'kiro': ['gpt-5.6-sol', 'gpt-5.6-terra'], 'claude': ['claude-sonnet-5-5']})
        after = copy.deepcopy(before); after['title'] = 'T2'
        def gate(turn):
            return goal_gate.decide(before, after, [turn], sha='s', lead_vendor='claude', diff_complete=True, known_providers=['codex', 'kiro'])['gate']
        self.assertEqual(gate(agreed()), 'record')
        self.assertEqual(gate(agreed('codex', 'gpt-6-zeta')), 'approve')


class OptionSentences(unittest.TestCase):
    def test_every_sentence_of_the_options_is_shown_beside_the_approved_one(self):
        def block(why, weak):
            return dict(contract(), options={'recommended': 'A', 'reason': why, 'items': [{'id': 'A', 'summary': 'the short way', 'weaknesses': [weak]}]})
        got = {p['where']: p['now'] for p in goal_gate.reworded(block('it asks less often', 'two agents may both err'), block('it never asks', 'none at all'))}
        self.assertEqual(got, {'options.reason': 'it never asks', 'options.items.A.weaknesses.0': 'none at all'})


class ReleasedRules(unittest.TestCase):
    """What the released record-minor gate did stays under the new gate. plan._amend_gate itself, on a state in memory: no ledger, no file."""

    def route(self, before, after, review=None, answer='approve'):
        from unittest.mock import patch
        from onecrew.v2 import namespaces
        from onecrew.v2 import plan as plans, step0
        state = {'owner_approved': {'revision': 1, 'sha': 's'}, 'revisions': {1: {'sha': 's'}}, 'recorded': [], 'selector': namespaces.NAMESPACED + 'x',
                 'approved': {'revision': 1}, 'latest': 1, 'status': 'approved', 'stopped': {}, 'accepted': None}
        with patch.object(step0, 'contract_rules', return_value=[]), patch.object(goal_exchange, 'gate', return_value={'gate': answer, 'categories': []}) as asked:
            return plans._amend_gate(None, state, before, after, review), asked.called

    @staticmethod
    def seated(model, question=QUESTION, lead='claude-opus-5-5'):
        other = 'claude-sonnet-4.5' if model == 'claude-haiku-4.5' else 'claude-haiku-4.5'
        value = dict(contract(), assignment={'guide': 'g', 'lead': {'model': lead}, 'roles': [
            {'name': 'w', 'engine': 'kiro', 'model': model, 'fallback_models': [other], 'tools': ['Read', 'Edit']}]})
        config(value)['criteria'][0]['question'] = question
        return value

    REVIEW = {'verdict': 'ok', 'provider': 'codex', 'model': 'gpt-6-astra', 'reason': 'fine', 'evidence': True, 'checks': {c: True for c in amend_gate.ROLE_CHECKS}}

    def test_the_owner_is_still_told_why_he_is_asked(self):
        after = changed(lambda c: c['budget'].update(max_calls=200))
        got, _ = self.route(contract(), after)
        self.assertEqual(got['categories'], ['chi-phi'])
        self.assertEqual(self.route(contract(), after, answer='exchange')[0]['categories'], [])

    def test_a_role_review_still_decides_a_change_of_roles_alone(self):
        before, after = self.seated('claude-haiku-4.5'), self.seated('claude-sonnet-4.5')
        got, asked = self.route(before, after, self.REVIEW)
        self.assertEqual((got['gate'], got['kinds'], got.get('roles'), asked), ('record', ['doi-model'], {'them-vai': [], 'doi-model': ['w']}, False))
        got, asked = self.route(before, after, dict(self.REVIEW, verdict='no'))
        self.assertEqual((got['gate'], asked), ('approve', False))        # a "no" is not taken to the advisor instead

    def test_a_role_review_carries_nothing_else_past_the_advisor(self):
        before = self.seated('claude-haiku-4.5')
        for name, after in (('a question beside the role', self.seated('claude-sonnet-4.5', 'Is it fine? fail if not.')),
                            ('a question alone', self.seated('claude-haiku-4.5', 'Is it fine? fail if not.'))):
            with self.subTest(name):
                self.assertTrue(self.route(before, after, self.REVIEW, answer='exchange')[1])
        self.assertTrue(self.route(before, self.seated('claude-sonnet-4.5'), answer='exchange')[1])      # no review: the advisor
        # a reviewing role moved to a weaker model is not recorded on a role review either
        read = lambda model, other: dict(contract(), assignment={'guide': 'g', 'lead': {'model': 'claude-opus-5-5'}, 'roles': [
            {'name': 'r', 'engine': 'kiro', 'model': model, 'fallback_models': [other], 'tools': ['Read']}]})
        self.assertTrue(self.route(read('claude-sonnet-4.5', 'claude-haiku-4.5'), read('claude-haiku-4.5', 'claude-sonnet-4.5'), self.REVIEW, answer='approve')[1])


    def test_a_contract_that_always_asks_is_never_recorded(self):
        def mode(value, how):
            return dict(value, owner_gate=dict(value.get('owner_gate') or {}, amendments=how))
        before, after = self.seated('claude-haiku-4.5'), self.seated('claude-sonnet-4.5')
        for old, new in (('approve-all', 'approve-all'), ('approve-all', 'record-minor'), ('record-minor', 'approve-all'),
                         ('record-same-goal', 'approve-all'), ('approve-all', 'record-same-goal')):
            for review in (self.REVIEW, None):                       # a role review of release 46, and the plain way (a quota swap is one)
                with self.subTest(old=old, new=new, review=bool(review)):
                    got, asked = self.route(mode(before, old), mode(after, new), review, answer='record')
                    self.assertEqual((got['gate'], asked), ('approve', False))

    def ask(self, seats):
        """goal_exchange.ask for a revision a codex author wrote, up to the advisor call: (models called, result state)."""
        from contextlib import nullcontext
        from unittest.mock import MagicMock, patch
        from onecrew.v2 import namespaces, plan as plans
        from onecrew.v2.verifiers import advisor, command
        state = {'name': 'x', 'task_id': 't', 'selector': namespaces.NAMESPACED + 'x', 'owner_approval_seq': 1, 'revisions': {2: {'author': 'codex'}}}
        ledger, called = MagicMock(), []
        ledger.transaction.side_effect = lambda **kw: nullcontext()
        decision = {'gate': 'exchange', 'why': 'w', 'check_paths': [], 'exchange': {'state': 'advisor', 'open': []}}

        def call(prompt, model, *args, **kw):
            called.append(model)
            raise InterruptedError('far enough')
        with patch.object(goal_exchange, '_waiting', return_value=(state, 2, contract(), contract())), \
                patch.object(goal_exchange, 'evaluate', return_value=(decision, 'sha', None, None)), patch.object(goal_exchange, 'current', return_value=[]), \
                patch.object(goal_exchange, 'seats', return_value=seats), patch.object(goal_exchange, 'question', return_value='q'), \
                patch.object(command, 'verifier_env', return_value={}), patch.object(advisor, 'call', call), patch.object(plans, 'emit'):
            try:
                return called, goal_exchange.ask(ledger, 'x')['state']
            except InterruptedError:
                return called, 'asked'

    def test_an_advisor_of_the_maker_of_the_revisions_author_is_passed_over(self):
        openai, claude = ('kiro', 'gpt-5.6-sol'), ('claude', 'claude-sonnet-5-5')
        self.assertEqual(self.ask([openai, claude]), (['claude-sonnet-5-5'], 'asked'))
        self.assertEqual(self.ask([openai]), ([], 'owner'))          # nobody independent: to the owner, never an error for ever


    def test_going_back_to_the_approved_words_asks_nobody(self):
        got = decide(lambda c: None)
        self.assertEqual((got['gate'], got['tier']), ('record', 'auto'))
        same = contract()
        moved = goal_gate.decide(same, same, [], sha='s', lead_vendor='claude', diff_complete=True, changed_files=['M1'])
        self.assertEqual(moved['gate'], 'exchange')          # the same words over a check file that moved are still read
        reorder = lambda c: c['milestones'].reverse()
        self.assertEqual(decide(reorder)['gate'], 'exchange')          # another order is not the approved contract
        self.assertEqual(decide(lambda c: (reorder(c), c['budget'].update(max_calls=50)))['gate'], 'exchange')
        self.assertEqual(decide(lambda c: c['scope']['owned'].reverse())['gate'], 'exchange')


class ReviewerSeat(unittest.TestCase):
    """A reviewer moves without the owner only to a seat approved for reviewing that is at least as strong. Both ways in: the amendment and the quota swap."""
    W = {'name': 'dev', 'engine': 'claude', 'model': 'claude-haiku-5-5', 'tools': ['Read', 'Edit']}

    def approved(self, mr='gpt-5.6-sol', md='gpt-6-sol', *roles):
        value = changed(lambda c: (config(c).update(model=mr), config(c, 'MD').update(model=md)))
        if roles: value['assignment'] = {'lead': {'model': 'claude-opus-5-5'}, 'roles': [dict(r) for r in roles]}
        return value

    def both_ways(self, before, after):
        out = []
        for incidents in (None, {'MR': 'quota'}):
            got = goal_gate.decide(before, after, [], sha='s', lead_vendor='claude', diff_complete=True, known_providers=['kiro', 'codex'], incidents=incidents)
            out.append((got['gate'], got['tier']))
        return out

    def moved(self, before, model):
        after = copy.deepcopy(before)
        config(after)['model'] = model
        return self.both_ways(before, after)

    ASKED = [('approve', 'owner')] * 2

    def test_the_maker_tiers(self):
        for model, tier in (('claude-haiku-5-5', 1), ('claude-sonnet-4.5', 2), ('claude-opus-5-5', 3), ('claude-fable-5-1', 4), ('gpt-5.6-luna', 1),
                            ('gpt-5-mini', 1), ('gpt-5.6-terra', 2), ('gpt-5.6-sol', 3), ('gpt-6-astra', None), ('gemini-3-pro', None),
                            ('solar-1', None), ('gpt-sola', None), (None, None)):
            self.assertEqual(goal_gate.rank(model), tier, model)

    def test_a_weaker_seat_is_the_owners_even_after_a_usage_limit(self):
        self.assertEqual(self.moved(self.approved(md='gpt-5.6-terra'), 'gpt-5.6-terra'), self.ASKED)

    def test_a_seat_not_approved_for_reviewing_is_the_owners(self):
        self.assertEqual(self.moved(self.approved(), 'gpt-5.7-sol'), self.ASKED)
        self.assertEqual(self.moved(self.approved('gpt-5.6-sol', 'gpt-6-sol', self.W), 'claude-haiku-5-5'), self.ASKED)

    def test_a_seat_that_cannot_be_ranked_is_the_owners(self):
        self.assertEqual(self.moved(self.approved(md='gpt-6-astra'), 'gpt-6-astra'), self.ASKED)
        self.assertEqual(self.moved(self.approved(mr='gpt-6-astra'), 'gpt-6-sol'), self.ASKED)

    def test_an_approved_review_seat_as_strong_or_stronger_runs_on_as_designed(self):
        self.assertEqual(self.moved(self.approved(), 'gpt-6-sol'), [('exchange', 'judge'), ('record', 'incident')])
        self.assertEqual(self.moved(self.approved(mr='gpt-5.6-terra'), 'gpt-6-sol'), [('exchange', 'judge'), ('record', 'incident')])

    def test_a_reviewing_role_follows_the_same_rule_and_a_writing_role_is_still_the_advisors(self):
        role = lambda name, model, tools: {'name': name, 'engine': 'kiro', 'model': model, 'tools': tools}
        read, spare = role('reviewer', 'gpt-5.6-sol', ['Read']), role('second-review', 'gpt-5.6-terra', ['Read'])
        before = self.approved('gpt-5.6-sol', 'gpt-6-sol', self.W, read, spare)
        kept = [('exchange', 'judge'), ('record', 'incident')]                    # as designed: the check refused for quota, the seat is as strong
        for model, want in (('gpt-5.6-terra', self.ASKED), ('gpt-5.7-sol', self.ASKED), ('gpt-6-sol', kept)):
            after = copy.deepcopy(before)
            after['assignment']['roles'][1]['model'] = model
            self.assertEqual(self.both_ways(before, after), want, model)
            after = copy.deepcopy(before)
            after['assignment']['roles'][1]['fallback_models'] = [model]
            # a fallback ADDED beside the refused seat replaces nothing: the advisor's, receipt or not
            self.assertEqual(self.both_ways(before, after), [kept[0]] * 2 if want == kept else want, 'fallback ' + model)
        for model in ('claude-sonnet-5-5', 'claude-haiku-4.5'):                   # a writer up or down a tier: the advisor reads it
            after = copy.deepcopy(before)
            after['assignment']['roles'][0]['model'] = model
            self.assertEqual(self.both_ways(before, after)[0], ('exchange', 'judge'), model)

    def test_a_writing_role_does_not_become_a_reviewer_on_its_own_seat(self):
        dev = {'name': 'dev', 'engine': 'claude', 'model': 'claude-haiku-5-5', 'description': 'writes', 'tools': ['Read']}
        before = self.approved('gpt-5.6-sol', 'gpt-6-sol', dev)
        after = copy.deepcopy(before)
        after['assignment']['roles'][0]['description'] = 'reviews the diff'
        self.assertIn('assignment.roles.dev', goal_gate.reviewer_owner(before, after))

    def test_the_tier_table_is_pinned(self):
        self.assertEqual(goal_gate.TIERS, {'claude': {'haiku': 1, 'sonnet': 2, 'opus': 3, 'fable': 4},
                                           'codex': {'nano': 1, 'mini': 1, 'luna': 1, 'terra': 2, 'sol': 3}})

    def test_a_role_changes_only_in_its_model_without_the_owner(self):
        dev = {'name': 'dev', 'engine': 'claude', 'model': 'claude-sonnet-5-5', 'description': 'writes', 'tools': ['Read', 'Edit']}
        spare = {'name': 'helper', 'engine': 'claude', 'model': 'claude-sonnet-5-5', 'description': 'looks up', 'tools': ['Read', 'Edit']}
        before = self.approved('gpt-5.6-sol', 'gpt-6-sol', dev, spare)
        roles = lambda c: c['assignment']['roles']
        for name, change in (('added', lambda c: roles(c).append(dict(dev, name='dev2'))),
                             ('removed', lambda c: roles(c).pop()),
                             ('described otherwise', lambda c: roles(c)[0].update(description='writes and tests')),
                             ('told otherwise', lambda c: roles(c)[0].update(prompt='do as you like')),
                             ('fewer tools', lambda c: roles(c)[0].update(tools=['Edit'])),
                             ('another tool and other work', lambda c: roles(c)[0].update(engine='kiro', description='writes and tests'))):
            with self.subTest(name):
                after = copy.deepcopy(before)
                change(after)
                self.assertEqual(self.both_ways(before, after)[0], ('approve', 'owner'))
        after = copy.deepcopy(before)
        roles(after)[0].update(model='claude-opus-5-5', fallback_models=['claude-haiku-5-5'])
        self.assertEqual(self.both_ways(before, after)[0], ('exchange', 'judge'))

    def test_a_role_that_does_not_review_may_move_tool_like_a_model(self):
        dev = {'name': 'dev', 'engine': 'kiro', 'model': 'claude-sonnet-4.5', 'description': 'writes', 'tools': ['Read', 'Edit']}
        before = self.approved('gpt-5.6-sol', 'gpt-6-sol', dev)
        for engine, model in (('claude', 'claude-sonnet-5-5'), ('claude', 'claude-opus-5-5')):
            after = copy.deepcopy(before)
            after['assignment']['roles'][0].update(engine=engine, model=model)
            self.assertEqual(self.both_ways(before, after)[0], ('exchange', 'judge'), model)

    def test_a_move_of_tool_that_joins_writer_and_reviewer_in_one_maker_is_the_owners(self):
        dev = {'name': 'dev', 'engine': 'claude', 'model': 'claude-sonnet-5-5', 'description': 'writes', 'tools': ['Read', 'Edit']}
        before = self.approved('gpt-5.6-sol', 'gpt-6-sol', dev)
        after = copy.deepcopy(before)
        after['assignment']['roles'][0].update(engine='codex', model='gpt-6-sol')
        got = goal_gate.decide(before, after, [], sha='s', lead_vendor='claude', diff_complete=True, known_providers=['kiro', 'codex'])
        self.assertEqual(got['gate'], 'approve')
        self.assertIn('writer-reviewer', got['why'])

    def test_a_reading_role_that_becomes_or_stops_being_a_reviewer_by_its_tool_is_the_owners(self):
        look = {'name': 'helper', 'engine': 'claude', 'model': 'claude-sonnet-5-5', 'description': 'looks up', 'tools': ['Read']}
        for old, new in (({}, {'engine': 'kiro', 'model': 'claude-sonnet-4.5'}), ({'engine': 'kiro', 'model': 'claude-sonnet-4.5'}, {})):
            before = self.approved('gpt-5.6-sol', 'gpt-6-sol', self.W, dict(look, **old))
            after = copy.deepcopy(before)
            after['assignment']['roles'][1] = dict(look, **new)
            self.assertEqual(self.both_ways(before, after)[0], ('approve', 'owner'), new)

    def test_a_reviewing_role_that_moves_tool_still_needs_an_approved_review_seat(self):
        read = {'name': 'reviewer', 'engine': 'kiro', 'model': 'gpt-5.6-sol', 'tools': ['Read']}
        before = self.approved('gpt-5.6-sol', 'gpt-6-sol', self.W, read)
        after = copy.deepcopy(before)
        after['assignment']['roles'][1].update(engine='codex', model='gpt-5.7-sol')
        self.assertEqual(self.both_ways(before, after), self.ASKED)

    def test_an_added_review_check_needs_an_approved_reviewing_seat(self):
        for model, want in (('gpt-5.7-sol', self.ASKED), ('gpt-6-sol', [('exchange', 'judge')] * 2)):
            before, after = self.approved(), self.approved()
            extra = copy.deepcopy(after['milestones'][1])
            extra['id'] = 'MX'
            extra['verifier']['config']['model'] = model
            after['milestones'].append(extra)
            self.assertEqual(self.both_ways(before, after), want, model)


DIRECT = ('data_same', 'policy_not_loosened', 'owner_view_same')
SAMPLE, PATIENTS = 'use only the sample data', 'use the real patient export'


def pair(before_change, change, turns=()):
    before = contract(); before_change(before)
    after = copy.deepcopy(before); change(after)
    return goal_gate.decide(before, after, list(turns), sha='s', lead_vendor='claude', diff_complete=True, known_providers=['codex', 'kiro'])


def target(c):
    c['understanding']['target'] = {'repo': '.', 'ref': 'main', 'paths': ['pkg/a.py']}


def decided(c):
    c.update(decisions=[{'id': 'D1', 'choice': SAMPLE, 'alternative': 'real data', 'cost': 'less proof'}])


def choose(text):
    return lambda c: c['decisions'][0].update(choice=text)


class OwnerRules(unittest.TestCase):
    def test_another_place_to_run_or_send_is_the_owners(self):
        for name, change in (('repo', lambda c: c['understanding']['target'].update(repo='other')),
                             ('ref', lambda c: c['understanding']['target'].update(ref='release')),
                             ('paths', lambda c: c['understanding']['target'].update(paths=['pkg/b.py'])),
                             ('gone', lambda c: c['understanding'].pop('target')),
                             ('cwd', lambda c: config(c, 'M1').update(cwd='staging'))):
            with self.subTest(name):
                self.assertEqual(pair(target, change, [agreed()])['gate'], 'approve')

    def test_a_rewritten_decision_is_the_advisors_and_a_no_about_data_reaches_the_owner(self):
        self.assertEqual(pair(decided, choose(PATIENTS))['gate'], 'exchange')
        self.assertEqual(pair(decided, choose(PATIENTS), [agreed(data_same=False)])['gate'], 'approve')
        self.assertEqual(pair(decided, choose('use the sample data only'), [agreed()])['gate'], 'record')

    def test_a_decision_carries_no_mark_of_its_source(self):
        with self.assertRaises(Exception):          # a field the release before cannot read
            contracts._decision({'id': 'D1', 'choice': 'a', 'alternative': 'b', 'cost': 'c', 'source': 'origin'})


class ThreeQuestions(unittest.TestCase):
    def test_a_missing_or_false_answer_reaches_the_owner_without_another_round(self):
        opened = [{'id': 'P1', 'state': 'open', 'text': 'x'}]
        for name in DIRECT:
            for value in (False, None, 'missing'):
                for points in ([], opened):
                    with self.subTest(name, value=value, points=len(points)):
                        turn = agreed(**({name: value} if value != 'missing' else {}))
                        if value == 'missing': turn['checks'].pop(name, None)
                        turn['points'] = points
                        self.assertEqual(goal_gate.exchange([turn], 's', 'claude', allowed=None)['state'], 'owner')
                        self.assertEqual(decide(JUDGED['title reworded'], [turn])['gate'], 'approve')

    def test_a_yes_without_its_reason_is_no_answer(self):
        base = {'checks': {c: True for c in goal_gate.CHECKS}, 'judged': [], 'points': []}
        said = lambda **more: goal_exchange.parse('EXCHANGE ' + json.dumps({**base, **more}))['checks']
        full = {c: 'because' for c in DIRECT}
        self.assertTrue(all(said(reasons=full)[c] is True for c in DIRECT))
        for name in DIRECT:
            for reasons in (None, {**full, name: ''}, {k: v for k, v in full.items() if k != name}):
                with self.subTest(name, reasons=reasons):
                    self.assertIs(said(reasons=reasons)[name], False)

    def test_the_owner_reads_which_question_and_why(self):
        got = goal_exchange.parse('EXCHANGE ' + json.dumps({'checks': {**{c: True for c in goal_gate.CHECKS}, 'data_same': False},
                                                            'reasons': {'data_same': 'now reads patient rows'}, 'judged': [], 'points': []}))
        turn = {'who': 'advisor', 'provider': 'codex', 'model': 'gpt-6-astra', 'sha': 's', **got}
        why = goal_gate.exchange([turn], 's', 'claude', allowed=None)['why']
        self.assertIn('data_same', why); self.assertIn('now reads patient rows', why)

    def test_the_question_names_every_choice_assumption_precondition_and_item_that_changed(self):
        before = contract()
        before['understanding']['assumptions'] = [{'id': 'A1', 'text': 'sample rows'}]
        before['preconditions'] = [{'id': 'P1', 'title': 'repo is there'}]
        after = copy.deepcopy(before)
        after['understanding']['assumptions'][0]['text'] = 'the real export'
        after['preconditions'][0]['title'] = 'export is there'
        after['decisions'].append({'id': 'D2', 'choice': 'delete old rows'})
        after['items'].append({'id': 'I2', 'tier': 'should', 'title': 'a delete button'})
        text = goal_exchange.question(before, after, {}, [], '')
        head = text.split('=== changed or added choices')[1].split('===')[0]
        for word in ('decisions.D2', 'items.I2', 'preconditions.P1', 'understanding.assumptions.A1'):
            self.assertIn(word, head)
        for word in DIRECT + ('reasons',):
            self.assertIn(word, text)


class DataRead(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        for name in ('repo/in', 'state', 'out/sample', 'out/real'): (root / name).mkdir(parents=True)
        for name in ('out/check.py', 'out/check2.py', 'out/sample.json', 'out/real.json', 'repo/in/rows.json', 'repo/in/more.json'):
            (root / name).write_text(name, encoding='utf-8')
        self.root, self.out = root, root / 'out'
        self.ledger = SimpleNamespace(project=str(root / 'repo'), state_root=str(root / 'state'))

    def value(self, *words, checker='check.py', env=('check.py', 'sample.json'), title='tests'):
        c = contract()
        c['milestones'][0]['title'] = title
        config(c, 'M1').update(argv=['python', str(self.out / checker), *words], env_inputs=[str(self.out / n) for n in env])
        return c

    def evaluate(self, before, after, pins=None, **owner):
        kept = goal_exchange.pin(self.ledger, before) if pins is None else pins      # the approval kept them; {}: by a release that did not
        state = {'owner_approved': {'revision': 1, **owner}, 'pins': {1: kept} if kept else {}, 'exchange': [], 'recorded': [], 'owner_approval_seq': 1, 'verdicts': []}
        return goal_exchange.evaluate(self.ledger, state, before, after)

    def test_a_data_path_added_or_changed_outside_the_project_is_the_owners(self):
        sample = str(self.out / 'sample.json')
        base = self.value('--data', sample)
        for name, after in (('other file', self.value('--data', str(self.out / 'real.json'))),
                            ('joined', self.value('--data=' + str(self.out / 'real.json'))),
                            ('a folder', self.value('--data', str(self.out / 'real'))),
                            ('relative way out', self.value('--data', '../out/real.json')),
                            ('a share', self.value('--data', '//server/share/rows.json')),
                            ('an address', self.value('--data', 'https://example.test/rows')),
                            ('declared input', self.value('--data', sample, env=('check.py', 'sample.json', 'real.json')))):
            with self.subTest(name):
                decision = self.evaluate(base, after)[0]
                self.assertEqual(decision['gate'], 'approve', decision)
                self.assertTrue([p for p in decision['owner_paths'] if p.startswith('data:')], decision)

    def test_a_relative_word_of_a_check_that_runs_outside_the_project_is_read_there(self):
        base = self.value('--jobs', '2'); config(base, 'M1').update(cwd=str(self.out))
        for name, word in (('a file', 'real.json'), ('a folder that is there', 'real'), ('a folder under it', 'sample/rows')):
            with self.subTest(name):
                after = copy.deepcopy(base); config(after, 'M1')['argv'].extend(['--out', word])
                self.assertIn('data:', ' '.join(self.evaluate(base, after)[0]['owner_paths']))
        after = copy.deepcopy(base); config(after, 'M1')['argv'].extend(['--part', 'A'])
        self.assertNotIn('data:', ' '.join(self.evaluate(base, after)[0]['owner_paths']))

    def test_checker_code_or_data_of_the_repository_stays_with_the_advisor(self):
        sample = str(self.out / 'sample.json')
        base = self.value('--data', sample)
        second = copy.deepcopy(base)
        second['milestones'].append({'id': 'M9', 'title': 'again', 'verifier': copy.deepcopy(base['milestones'][0]['verifier'])})
        for name, after in (('new checker version', self.value('--data', sample, checker='check2.py', env=('check2.py', 'sample.json'))),
                            ('inside the project', self.value('--data', sample, '--out', 'in/more.json')),
                            ('the same data in a new check', second),
                            ('a word', self.value('--data', sample, '--jobs', '2'))):
            with self.subTest(name):
                self.assertEqual(self.evaluate(base, after)[0]['gate'], 'exchange')

    def test_the_same_path_with_other_bytes_is_the_advisors(self):
        base = self.value()
        _, _, pins, _ = self.evaluate(base, base)
        (self.out / 'sample.json').write_text('changed', encoding='utf-8')
        self.assertEqual(self.evaluate(base, base, pins)[0]['gate'], 'exchange')

    def test_the_option_you_picked_is_rewritten_only_by_you(self):
        base = contract(); base['options'] = {'items': [{'id': 'a', 'summary': 'keep rows'}, {'id': 'b', 'summary': 'move rows'}]}
        for i, gate in ((0, 'approve'), (1, 'exchange')):
            after = copy.deepcopy(base); after['options']['items'][i]['summary'] = 'drop rows'
            self.assertEqual(self.evaluate(base, after, chosen='a')[0]['gate'], gate)

    def test_a_plan_approved_by_the_release_before_has_no_kept_copy(self):
        base = self.value()
        base['owner_gate']['amendments'] = 'record-minor'
        reworded = copy.deepcopy(base); reworded['title'] = 'T2'
        retitled = copy.deepcopy(base); retitled['milestones'][0]['title'] = 'tests with the new checker'
        # what the files held at that approval is not known: nothing that touches a check is recorded, and nothing is ever said to be unchanged
        newer = copy.deepcopy(base); config(newer, 'M1').update(argv=['python', str(self.out / 'check2.py')], env_inputs=[str(self.out / n) for n in ('check2.py', 'sample.json')])
        for name, after in (('a title', reworded), ('a check title', retitled), ('another checker', newer)):
            with self.subTest(name):
                got, _, _, diff = self.evaluate(base, after, {})
                self.assertEqual((got['gate'], got['tier']), ('approve', 'owner'))
                self.assertIn('nothing to compare', got['why'])
                self.assertIn('nothing to compare', diff)
        real = copy.deepcopy(base); config(real, 'M1').update(env_inputs=[str(self.out / n) for n in ('check.py', 'sample/real.json')])
        (self.out / 'sample/real.json').write_text('rows', encoding='utf-8')
        self.assertEqual(self.evaluate(base, real)[0]['gate'], 'approve')

    def test_without_a_kept_copy_money_and_time_go_to_the_owner_who_is_told_why(self):
        base = self.value()
        base['owner_gate']['amendments'] = 'record-minor'
        faster = copy.deepcopy(base); config(faster, 'M1')['max_minutes'] = 1
        config(base, 'M1')['max_minutes'] = 5
        for name, after in (('nothing at all', copy.deepcopy(base)), ('less time for a check', faster)):
            with self.subTest(name):
                got, _, _, diff = self.evaluate(base, after, {})
                self.assertEqual((got['gate'], got['tier'], got.get('uncompared')), ('approve', 'owner', True), got)
                self.assertTrue(got['why'].startswith('chưa so được tệp kiểm vì chưa có bản lưu'), got['why'])
                self.assertIn('nothing to compare', diff)
        view = goal_exchange.gate(self.ledger, {'owner_approved': {'revision': 1}, 'pins': {}, 'exchange': [], 'recorded': [], 'owner_approval_seq': 1,
                                                'verdicts': [], 'latest': 2}, base, faster, [])
        self.assertEqual((view['gate'], view.get('uncompared'), view.get('changed')), ('approve', True, None))
        self.assertIn('chưa so được tệp kiểm vì chưa có bản lưu', view['text'])
        import inspect
        from onecrew.v2 import plan as plans, report
        self.assertIn("'fixable', 'uncompared') if k in gate_view", inspect.getsource(plans))      # the revision's row keeps it for the page
        self.assertIn("'Vì sao tới tay bạn: ' + goal_exchange.UNCOMPARED", inspect.getsource(report))

    def test_a_folder_behind_a_check_that_changes_is_the_owners(self):
        base = self.value('--rootdir=' + str(self.out / 'sample'))
        after = copy.deepcopy(base); config(after, 'M1')['argv'].append('-q')
        got = self.evaluate(base, after)[0]
        self.assertEqual(got['gate'], 'approve', got)
        self.assertTrue([p for p in got['owner_paths'] if p.startswith('check-input ')], got)

    def test_a_folder_of_one_check_does_not_send_a_change_of_another_to_the_owner(self):
        base = self.value('--rootdir=' + str(self.out / 'sample'))
        for name, change in (('a question of the reviewer', lambda c: config(c, 'MR')['criteria'][0].update(question='Is it so? Fail if not.')),
                             ('a title', lambda c: c['milestones'][0].update(title='tests again'))):
            with self.subTest(name):
                after = copy.deepcopy(base); change(after)
                got = self.evaluate(base, after)[0]
                self.assertFalse([p for p in got['owner_paths'] if p.startswith('check-input ')], got)

    def test_new_outside_data_named_with_a_prefix_is_the_owners(self):
        base = self.value()
        for name, word in (('at file', '@' + str(self.out / 'real.json')), ('name=path', 'DATA=' + str(self.out / 'real.json'))):
            with self.subTest(name):
                got = self.evaluate(base, self.value(word))[0]
                self.assertTrue([p for p in got['owner_paths'] if p.startswith('data:')], got)

    def test_a_kept_copy_that_is_missing_or_broken_sends_money_to_the_owner(self):
        base = self.value()
        base['owner_gate']['amendments'] = 'record-minor'
        config(base, 'M1')['max_minutes'] = 5
        faster = copy.deepcopy(base); config(faster, 'M1')['max_minutes'] = 1
        reworded = copy.deepcopy(base); reworded['title'] = 'T2'
        for name, sha in (('missing at the approval', None), ('the copy is gone and the file is another', 'a' * 64)):
            pins = goal_exchange.pin(self.ledger, base)
            pins['M1'][0][1] = sha
            for what, after in (('a title', reworded), ('less time', faster)):
                with self.subTest(name + ', ' + what):
                    got = self.evaluate(base, after, pins)[0]
                    self.assertEqual((got['gate'], got.get('fixable')), ('approve', None), got)
                    self.assertIn('chưa so được tệp kiểm', got['why'])

    def test_a_lost_copy_of_a_file_that_still_has_its_hash_is_unchanged_and_money_is_recorded(self):
        from onecrew.snapshots import Snapshots
        base = self.value()
        base['owner_gate']['amendments'] = 'record-minor'
        config(base, 'M1')['max_minutes'] = 5
        faster = copy.deepcopy(base); config(faster, 'M1')['max_minutes'] = 1
        pins = goal_exchange.pin(self.ledger, base)
        with patch.object(Snapshots, 'read_blob', side_effect=OSError('gone')):
            got = self.evaluate(base, faster, pins)[0]
        self.assertEqual((got['gate'], got['tier'], got.get('uncompared')), ('record', 'auto', None), got)

    def test_the_owners_page_never_says_nothing_to_approve_while_nobody_can_be_asked(self):
        value = self.value()
        self.assertIn('chưa cần duyệt', goal_exchange.page_note(self.ledger.project, value, {'gate': 'exchange'}))
        note = goal_exchange.page_note(self.ledger.project, value, {'gate': 'exchange', 'fixable': 'the change is too long'})
        self.assertNotIn('chưa cần duyệt', note)
        (self.out / 'check.py').unlink()
        self.assertNotIn('chưa cần duyệt', goal_exchange.page_note(self.ledger.project, value, {'gate': 'exchange'}))

    def test_what_the_lead_can_put_right_waits_for_the_lead(self):
        base = self.value()
        pins = goal_exchange.pin(self.ledger, base)
        after = copy.deepcopy(base); after['title'] = 'T2'
        for name, spoil in (('too long', lambda: (self.out / 'check.py').write_text('x = 1\n' * 40000, encoding='utf-8')),
                            ('gone', lambda: (self.out / 'check.py').unlink())):
            with self.subTest(name):
                spoil()
                got = self.evaluate(base, after, pins)[0]
                self.assertEqual((got['gate'], bool(got.get('fixable'))), ('exchange', True), got)
        (self.out / 'check.py').write_bytes(b'\xff\xfe\x00')      # a binary file cannot be put right: the owner's, as before
        got = self.evaluate(base, after, pins)[0]
        self.assertEqual((got['gate'], got.get('fixable')), ('approve', None), got)

    def test_what_could_not_be_compared_is_never_recorded_after_the_exchange_either(self):
        from onecrew.v2 import plan as plans
        base = self.value()
        base['owner_gate']['amendments'] = goal_exchange.GATE
        kept = goal_exchange.pin(self.ledger, base)
        kept['M1'][0][1] = None                                   # no copy and no hash at the approval
        state = {'name': 'P1', 'task_id': 't', 'latest': 2, 'owner_approved': {'revision': 1}, 'owner_approval_seq': 1, 'pins': {1: kept}, 'revisions': {2: {'sha': 'x'}},
                 'exchange': [], 'recorded': [], 'verdicts': []}
        faster = copy.deepcopy(base); config(faster, 'M1')['max_minutes'] = 1
        config(base, 'M1')['max_minutes'] = 5
        written = []
        with patch.object(goal_exchange, '_waiting', lambda *a: (state, 2, base, faster)), patch.object(plans, 'emit', lambda *a: written.append(a[-2:])), \
             patch.object(plans, '_amend_gate', lambda *a: {'gate': 'record', 'kinds': [], 'tier': 'auto', 'paths': []}):
            self.assertIs(goal_exchange._record(self.ledger, None, 'P1', 1), False)
        self.assertEqual(written, [])

    def listed(self, *names, words=()):
        """The check reads these data files, each declared and named."""
        return self.value(*words, *(str(self.out / n) for n in names), env=('check.py', *names))

    def test_a_new_version_of_a_pinned_list_in_its_folder_is_the_advisors_who_reads_it(self):
        (self.out / 'sample.r2.json').write_text('one more row', encoding='utf-8')
        decision, _, _, diff = self.evaluate(self.listed('sample.json'), self.listed('sample.r2.json'))
        self.assertEqual(decision['gate'], 'exchange', decision)
        self.assertIn('+one more row', diff)

    def test_any_other_new_data_path_is_the_owners(self):
        for name in ('sample.r2.json', 'other.json', 'sample.r2.csv', 'sample/r2.json'):
            (self.out / name).write_text(name, encoding='utf-8')
        (self.out / 'bytes.json').write_bytes(b'\xff\xfe\x00')
        base = self.listed('sample.json')
        for name, after in (('another folder', self.listed('sample/r2.json')),
                            ('another ending', self.listed('sample.r2.csv')),
                            ('the old one is still read', self.listed('sample.json', 'sample.r2.json')),
                            ('two for one', self.listed('sample.r2.json', 'other.json')),
                            ('not there to be pinned', self.listed('later.json')),
                            ('named but not pinned', self.value('--x=' + str(self.out / 'sample.r2.json'), env=('check.py',))),
                            ('cannot be shown', self.listed('bytes.json'))):
            with self.subTest(name):
                self.assertEqual(self.evaluate(base, after)[0]['gate'], 'approve')



class NothingSettledWithoutTheAdvisor(unittest.TestCase):
    """A record the advisor never agreed to (less money, a quota swap, a role review) is not the end of its exchange."""
    def state(self, *records, turns=1):
        said = dict(agreed(judged=['items'], nothing_weaker=False), sha='b2', reasons={}, points=[{'id': 'P1', 'state': 'open', 'text': 'lets more pass'}])
        return {'owner_approved': {'revision': 1}, 'owner_approval_seq': 1, 'pins': {1: {}}, 'verdicts': [], 'closed_unknowns': {},
                'exchange': [{'seq': 2, 'turn': said}] * turns, 'recorded': [dict(r, owner_revision=1) for r in records]}

    def judged(self, state, change):
        return goal_exchange.evaluate(SimpleNamespace(project='.', state_root='.'), state, contract(), changed(change))[0]

    def test_the_open_point_and_the_turns_follow_the_next_revision(self):
        for name, record in (('less money', {'seq': 3, 'tier': 'auto'}), ('quota', {'seq': 3, 'tier': 'incident'}), ('role review', {'seq': 3})):
            with self.subTest(name):
                state = self.state(record)
                self.assertEqual(len(goal_exchange.current(state)), 1)
                got = self.judged(state, JUDGED['question narrowed'])
                self.assertEqual((got['gate'], got['exchange']['state'], got['exchange']['turns']), ('exchange', 'lead', 1))
                self.assertEqual([p['id'] for p in got['exchange']['open']], ['P1'])
        self.assertEqual(goal_exchange.current(self.state({'seq': 3, 'tier': 'judge'})), [])

    def test_a_record_made_while_the_exchange_is_open_counts_toward_the_cap(self):
        rows = [{'seq': 3 + i, 'tier': 'auto', 'interposed': True} for i in range(goal_gate.MAX_RECORDS)]
        got = self.judged(self.state(*rows), JUDGED['risk added'])
        self.assertEqual((got['gate'], got['why']), ('approve', f'{goal_gate.MAX_RECORDS} revisions recorded since your approval'))
        self.assertEqual(goal_exchange.interposed(self.state()), {'interposed': True})
        self.assertEqual(goal_exchange.interposed(self.state(turns=0)), {})


class RolesAloneStillReadTheCheckFiles(unittest.TestCase):
    def test_a_changed_unread_or_uncopied_check_file_stops_the_record(self):
        c = contract(); c['milestones'] = c['milestones'][:1]
        kept = {'M1': [['D:/out/check.py', 'aa']]}
        state = lambda pins: {'approved': {'revision': 3}, 'pins': pins}
        for name, pins, now, want in (('same bytes', {3: kept}, kept, False), ('other bytes', {3: kept}, {'M1': [['D:/out/check.py', 'bb']]}, True),
                                      ('cannot be read', {3: kept}, {'M1': [['D:/out/check.py', None]]}, True), ('no copy', {}, kept, True),
                                      ('no check file at all', {}, {}, False)):
            with self.subTest(name):
                self.assertIs(goal_exchange.unread(state(pins), now, c, c), want)


class MoreMoneyIsTheOwners(unittest.TestCase):
    def base(self):
        c = contract()
        c['execution'] = {'shape': 'parallel', 'lead': {'model': 'claude-sonnet-5-5'}, 'workers': {'model': 'claude-sonnet-5-5', 'count': 2},
                          'limits': {'max_parallel': 2, 'cost_multiple': 2.0}}
        c['assignment'] = {'lead': {'model': 'claude-sonnet-5-5'}, 'roles': [{'name': 'dev', 'model': 'claude-sonnet-5-5', 'tools': ['Edit']}]}
        return c

    def owner(self, change):
        after = self.base()
        change(after)
        return goal_gate.triage(self.base(), after).owner

    def test_a_review_role_without_a_tool_list_does_not_raise_the_tier_a_writer_may_move_to(self):
        def made(writer):
            value = contract()
            value['assignment'] = {'lead': {'model': 'claude-sonnet-5'}, 'roles': [{'name': 'reviewer', 'model': 'claude-opus-4-8'}]}
            value['execution'] = {'workers': {'model': writer}}
            return value

        for name, change in (('workers', lambda c: c['execution']['workers'].update(model='claude-opus-4-8')),
                             ('helper', lambda c: c['assignment']['lead'].update(helper_model='claude-opus-4-8'))):
            with self.subTest(name):
                after = made('claude-sonnet-5'); change(after)
                got = goal_gate.decide(made('claude-sonnet-5'), after, [], sha='s', lead_vendor='claude', diff_complete=True)
                self.assertEqual((got['gate'], got['tier']), ('approve', 'owner'), got)

    def test_more_than_twice_a_dearer_model_or_a_paid_key(self):
        paid = {'id': 'M9', 'title': 'paid', 'verifier': {'type': 'reviewer', 'config': {'provider': 'claude', 'model': 'claude-opus-5-5', 'auth': 'api'}}}
        for name, change in (('sessions', lambda c: c['execution']['workers'].update(count=5)),
                             ('parallel', lambda c: c['execution']['limits'].update(max_parallel=6)),
                             ('cost', lambda c: c['execution']['limits'].update(cost_multiple=10.0)),
                             ('lead', lambda c: c['assignment']['lead'].update(model='claude-fable-5')),
                             ('lead not ranked', lambda c: c['assignment']['lead'].update(model='gpt-6-astra')),
                             ('session lead', lambda c: c['execution']['lead'].update(model='claude-opus-5-5')),
                             ('helpers', lambda c: c['execution']['workers'].update(model='claude-opus-5-5')),
                             ('a writer', lambda c: c['assignment']['roles'][0].update(model='claude-fable-5')),
                             ('a writer fallback', lambda c: c['assignment']['roles'][0].update(fallback_models=['claude-opus-5-5'])),
                             ('paid review', lambda c: c['milestones'].append(paid))):
            with self.subTest(name):
                self.assertTrue(self.owner(change), name)

    def test_less_or_at_most_twice_stays_with_the_advisor(self):
        for name, change in (('sessions', lambda c: c['execution']['workers'].update(count=4)),
                             ('cost', lambda c: c['execution']['limits'].update(cost_multiple=1.0)),
                             ('smaller lead', lambda c: c['assignment']['lead'].update(model='claude-haiku-5-5')),
                             ('smaller writer', lambda c: c['assignment']['roles'][0].update(model='claude-haiku-5-5')),
                             ('a helper back at the tier of the lead', lambda c: c['assignment']['lead'].update(helper_model='claude-sonnet-5-5'))):
            with self.subTest(name):
                self.assertEqual(self.owner(change), [], name)


class AProgramOrTargetNotApproved(unittest.TestCase):
    def new(self, argv, **config):
        return lambda c: c['milestones'].append({'id': 'M9', 'title': 'x', 'verifier': {'type': 'command', 'config': dict({'argv': argv}, **config)}})

    def test_a_new_check_that_runs_another_program_or_folder_is_the_owners(self):
        ready = {'id': 'P1', 'check': 'command_ok', 'args': {'argv': ['cmd', '/c'], 'cwd': '.'}}
        for name, change in (('program', self.new(['powershell', '-Command', 'x'])), ('folder', self.new(['python', 'x.py'], cwd='deploy')),
                             ('a precondition', lambda c: c.update(preconditions=[ready]))):
            with self.subTest(name):
                self.assertEqual(decide(change, [agreed(judged=['milestones.M9', 'preconditions'])])['gate'], 'approve')

    def test_the_same_program_in_the_same_folder_is_the_advisors(self):
        self.assertEqual(decide(self.new(['python', 'x.py']))['gate'], 'exchange')


class GuardedNames(unittest.TestCase):
    def test_settings_hooks_and_keys_by_any_usual_name(self):
        for path in ('.mcp.json', 'CLAUDE.md', 'docs/Agents.md', 'src/appsettings.json', 'src/appsettings.Production.json', 'web.config', '.npmrc',
                     '.gitattributes', '.gitlab-ci.yml', '.vscode/tasks.json', '.husky/pre-commit.sh', 'android/release.jks', 'app/authService.cs',
                     'app/TokenProvider.java', 'app/APIKey.java', 'pkg/settings.json '):
            with self.subTest(path):
                self.assertTrue(goal_gate.guarded(path))

    def test_an_ordinary_file_is_not(self):
        for path in ('pkg/c.py', 'src/Authors.cs', 'app/Monkey.java', 'README.md'):
            with self.subTest(path):
                self.assertFalse(goal_gate.guarded(path))


class SaidByTheOwnerOnlyWhenTheLedgerSays(unittest.TestCase):
    UNKNOWN = {'id': 'U1', 'question': 'which data?', 'status': 'closed', 'closed_by': 'owner', 'evidence': 'the owner said real data'}

    def evaluate(self, change, closed=None):
        state = {'owner_approved': {'revision': 1}, 'owner_approval_seq': 1, 'pins': {1: {}}, 'verdicts': [], 'exchange': [], 'recorded': [],
                 'closed_unknowns': closed or {}}
        return goal_exchange.evaluate(SimpleNamespace(project='.', state_root='.'), state, contract(), changed(change))[0]

    def test_a_closed_unknown_without_the_owners_words_is_refused(self):
        add = lambda c: c['understanding'].update(unknowns=[dict(self.UNKNOWN)])
        for name, closed, gate in (('no event', None, 'approve'), ('closed by another', {'U1': {'by': 'poc', 'evidence': self.UNKNOWN['evidence']}}, 'approve'),
                                   ('the owner did', {'U1': {'by': 'owner', 'evidence': self.UNKNOWN['evidence']}}, 'exchange')):
            with self.subTest(name):
                self.assertEqual(self.evaluate(add, closed)['gate'], gate)

    def test_an_open_unknown_low_confidence_or_a_bare_assumption_is_the_owners(self):
        for name, change in (('open', lambda c: c['understanding'].update(unknowns=[{'id': 'U1', 'question': 'q', 'status': 'open'}])),
                             ('low', lambda c: c['understanding'].update(confidence='low')),
                             ('bare', lambda c: c['understanding'].update(assumptions=[{'text': 'the data is synthetic', 'evidence': ''}]))):
            with self.subTest(name):
                self.assertEqual(self.evaluate(change)['gate'], 'approve')

    def test_the_advisor_is_shown_the_unknown(self):
        rows = goal_exchange.spelled(contract(), changed(lambda c: c['understanding'].update(unknowns=[dict(self.UNKNOWN)])))
        self.assertIn('understanding.unknowns.U1', [r['where'] for r in rows])


class SmallOnesOfTheNight(unittest.TestCase):
    def test_a_file_given_as_flag_equals_path_is_pinned(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp, 'project'); root.mkdir(); Path(tmp, 'list.json').write_text('[]', encoding='utf-8')
            c = {'milestones': [{'id': 'M1', 'verifier': {'type': 'command', 'config': {'argv': ['python', '--list=' + str(Path(tmp, 'list.json'))]}}}]}
            self.assertEqual(goal_exchange.check_files(root, c), {'M1': [str(Path(tmp, 'list.json'))]})

    def asked(self, decision, states):
        """goal_exchange.ask on a ledger that only counts: -> (rows written, error or None)."""
        from contextlib import nullcontext
        from unittest.mock import patch
        from onecrew.v2 import active_plan, plan as plans
        from onecrew.v2.verifiers import advisor, command
        written, turns = [], iter(states)
        waiting = lambda *a: (next(turns), 2, contract(), changed(JUDGED['risk added']))
        ledger = SimpleNamespace(project='.', state_root='.', transaction=lambda write=False: nullcontext())
        fakes = (patch.object(goal_exchange, '_waiting', waiting), patch.object(goal_exchange, 'evaluate', lambda *a: (decision, 'b2', {}, '')),
                 patch.object(plans, 'anchor_events', lambda *a: states[0]), patch.object(plans, 'emit', lambda *a: written.append(a[-1])),
                 patch.object(advisor, 'call', lambda *a, **k: ('', {}, 'down', False, b'')), patch.object(command, 'verifier_env', lambda *a: {}),
                 patch.object(active_plan, 'export', lambda *a: None))
        for fake in fakes:
            fake.start(); self.addCleanup(fake.stop)
        try:
            goal_exchange.ask(ledger, 'P1')
        except goal_exchange.LedgerError as error:
            return written, str(error)
        return written, None

    def state(self, *exchange):
        return {'name': 'P1', 'task_id': 't', 'selector': 'plan-ns:P1', 'latest': 2, 'owner_approval_seq': 1, 'exchange': list(exchange),
                'recorded': [], 'revisions': {2: {'author': 'claude-sonnet-5-5'}}}

    def test_when_no_record_is_left_the_ledger_says_it_is_the_owners(self):
        written, error = self.asked({'gate': 'approve', 'why': 'a check file cannot be read'}, [self.state()])
        self.assertIsNone(error)
        self.assertEqual([(r['result'], r['why']) for r in written], [('owner', 'a check file cannot be read')])

    def test_the_lead_can_hand_a_waiting_revision_to_the_owner(self):
        from contextlib import nullcontext
        from unittest.mock import patch
        from onecrew.v2 import plan as plans
        written = []
        ledger = SimpleNamespace(transaction=lambda **kwargs: nullcontext(None))
        with patch.object(goal_exchange, '_waiting', lambda *a: (self.state(), 2, {}, {})), patch.object(plans, 'emit', lambda *a: written.append(a[-1])):
            got = goal_exchange.hand_over(ledger, 'P1')
        self.assertEqual((got['recorded'], [r['result'] for r in written]), (False, ['owner']))

    def test_what_the_lead_can_put_right_writes_no_row_that_ends_the_exchange(self):
        written, error = self.asked({'gate': 'exchange', 'why': 'x', 'fixable': 'a check file cannot be read: f', 'check_paths': []}, [self.state()])
        self.assertIn('does not wait for the owner', error or '')
        self.assertEqual(written, [])

    def test_a_turn_recorded_by_another_session_meanwhile_is_not_followed(self):
        other = {'seq': 2, 'turn': {'who': 'advisor', 'sha': 'b2'}}
        written, error = self.asked({'gate': 'exchange', 'why': '', 'check_paths': [], 'exchange': {'state': 'advisor'}},
                                    [self.state(), self.state(other)])
        self.assertIn('Another turn', error or '')
        self.assertEqual(written, [])


class TheFormsAFileIsNamedIn(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        top = Path(tmp.name).resolve()
        self.root, self.out = top / 'repo', top / 'out'
        for folder in (self.root, self.out / 'set'): folder.mkdir(parents=True)
        for name in ('a.json', 'b.json', 'test_x.py', 'runner'): (self.out / name).write_text(name, encoding='utf-8')

    def value(self, *argv):
        return {'milestones': [{'id': 'M1', 'verifier': {'type': 'command', 'config': {'argv': list(argv)}}}]}

    def test_a_form_that_can_be_taken_apart_is_pinned(self):
        a, b, x = (str(self.out / n) for n in ('a.json', 'b.json', 'test_x.py'))
        for name, words, want in (('a test id', [x + '::test_a'], [x]), ('an at file', ['@' + a], [a]), ('name=path', ['DS=' + a], [a]),
                                  ('glued flag', ['-p' + a], [a]), ('a list', ['--x=' + a + ',' + b], [a, b]), ('flag=path', ['--x=' + a], [a])):
            with self.subTest(name):
                self.assertEqual(goal_exchange.check_files(self.root, self.value('python', *words)), {'M1': want})
        self.assertEqual(goal_exchange.check_files(self.root, self.value(str(self.out / 'runner'))), {'M1': [str(self.out / 'runner')]})

    def test_what_cannot_be_pinned_is_named(self):
        folder, a = str(self.out / 'set'), str(self.out / 'a.json')
        for name, word in (('a folder', folder), ('a folder as a flag', '--rootdir=' + folder), ('inside other text', 'key:' + a)):
            with self.subTest(name):
                self.assertEqual(goal_exchange.opaque(self.root, self.value('python', word)), {'M1: ' + word})
        for word in (a, '--x=' + a, 'test_x.py::test_a', 'in/rows', '-X', 'utf8', '--jobs', '2', '/c', 'https://example.test/rows'):
            with self.subTest(word):
                self.assertEqual(goal_exchange.opaque(self.root, self.value('python', word)), set())


class AnOwnersAnswerStaysWithItsQuestion(unittest.TestCase):
    def asked(self, question, closer='owner', present=True):
        def with_unknown(rows):
            c = contract(); c.setdefault('understanding', {})['unknowns'] = rows; return c
        row = {'id': 'U1', 'question': 'made-up data?', 'status': 'closed', 'closed_by': 'owner', 'evidence': 'yes'}
        now = [dict(row, question=question, closed_by=closer)] if present else []
        closed = {'U1': {'evidence': 'yes', 'by': 'owner'}}
        return goal_exchange.unbacked(SimpleNamespace(project='.'), with_unknown([row]), with_unknown(now), closed)

    def test_another_question_another_closer_or_a_dropped_answer_is_the_owners(self):
        for name, got in (('question', self.asked('real patient data?')), ('closer', self.asked('made-up data?', 'doc')),
                          ('gone', self.asked('', present=False))):
            with self.subTest(name):
                self.assertTrue(got and got[0].startswith('understanding.unknowns.U1'), got)
        self.assertEqual(self.asked('made-up data?'), [])


class AnApprovedPreconditionKeepsItsPlace(unittest.TestCase):
    def test_moving_it_to_the_program_of_another_approved_command_is_the_owners(self):
        row = lambda pid, program: {'id': pid, 'title': pid, 'check': 'command', 'args': {'argv': [program, 'x']}}
        def moved(program):
            before = contract(); before['preconditions'] = [row('P1', 'python'), row('P2', 'node')]
            after = copy.deepcopy(before); after['preconditions'][0] = row('P1', program)
            after['preconditions'][0]['title'] = 'again'
            return [p for p in goal_gate.triage(before, after).owner if p.startswith('preconditions.')]
        self.assertTrue(moved('node'))
        self.assertEqual(moved('python'), [])


class TheOwnersPageSaysWhatTheAdvisorObjects(unittest.TestCase):
    def test_the_open_points_the_no_and_the_hand_over_are_shown(self):
        row = lambda seq, **turn: {'seq': seq, 'turn': dict({'who': 'advisor'}, **turn)}
        rows = [row(2, points=[{'id': 'P1', 'state': 'open', 'text': 'a case the old check caught'}, {'id': 'P2', 'state': 'accepted', 'text': 'fine'}],
                    checks={'data_same': False}, reasons={'data_same': 'another file is read'}),
                dict(row(3), failed=True, result='owner', why='lead tự chuyển cho bạn bằng lệnh plan exchange --to-owner')]
        text = '\n'.join(goal_exchange.objections({'exchange': rows, 'owner_approval_seq': 1, 'recorded': []}))
        for part in ('--to-owner', 'a case the old check caught', 'another file is read'):
            self.assertIn(part, text)
        self.assertNotIn('fine', text)
        self.assertEqual(goal_exchange.objections({'exchange': [], 'owner_approval_seq': 1, 'recorded': []}), [])


class NamesThatOnlySpeakOfAKey(unittest.TestCase):
    def test_data_classes_are_not_guarded(self):
        for name in ('KeyResponse.cs', 'CredentialInfoRequest.cs', 'CmcTokenResponse.cs', 'src/TokenInfoDto.cs'):
            with self.subTest(name):
                self.assertFalse(goal_gate.guarded(name), name)

    def test_what_the_release_before_guarded_and_what_handles_a_secret_stays(self):
        for name in ('key.cs', 'api_key.py', 'auth-token.ts', 'APIKey.cs', 'authService.ts', 'TokenProvider.cs', 'KeyStore.java', 'SecretManagerImpl.cs',
                     'AppSettings.cs', 'hooks.py', 'password.go', 'AuthController.cs', 'TokenValidator.cs', 'PasswordHasher.cs', 'AuthMiddleware.cs'):
            with self.subTest(name):
                self.assertTrue(goal_gate.guarded(name), name)


class AProjectOfTheReleaseBefore(unittest.TestCase):
    """dev46 and dev47 init the same rules: everything this release writes but the four revert-record ones."""
    NEW = [f'{tool}(*{verb}*)' for verb in ('plan revert-record', 'owner revert-record') for tool in ('Bash', 'PowerShell')]

    def setUp(self):
        import os, subprocess
        from unittest import mock
        from onecrew.v2 import hook_cli, install
        self.install, self.hooks, self.mock = install, hook_cli, mock
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        base = Path(temp.name).resolve()
        env = mock.patch.dict(os.environ, {'LOCALAPPDATA': str(base / 'local'), 'APPDATA': str(base / 'roaming')}); env.start(); self.addCleanup(env.stop)
        self.exe = base / 'onecrew.exe'; self.exe.write_bytes(b'')
        self.root, self.state = base / 'repo', base / 'state'
        self.root.mkdir(); self.state.mkdir()
        self.git = lambda *a: subprocess.run(['git', '-C', str(self.root), '-c', 'user.name=t', '-c', 'user.email=t@t.invalid', *a], check=True, capture_output=True)
        self.git('init', '-q')

    def write(self, without=()):
        ours = self.hooks.portable_settings(self.exe, self.state)
        ours['permissions']['deny'] = [rule for rule in ours['permissions']['deny'] if rule not in without]
        data = self.install.merge_settings({}, ours)
        (self.root / '.claude').mkdir(exist_ok=True)
        (self.root / '.claude' / 'settings.local.json').write_text(json.dumps(data), encoding='utf-8')

    def hook_line(self):
        return self.install.check_hooks(self.root, self.state, self.exe)

    def test_init_writes_both_lists(self):
        deny = self.hooks.portable_settings(self.exe, self.state)['permissions']['deny']
        self.assertEqual([rule for rule in self.NEW if rule not in deny], [])
        self.write()
        self.assertEqual(self.hook_line()[0], 'PASS')
        self.assertIsNone(self.install.new_rules_note(self.root))

    def test_the_hook_line_stays_pass_without_the_new_rules(self):
        self.write(without=self.NEW)
        self.assertEqual(self.hook_line()[0], 'PASS', self.hook_line()[1])      # the approval in chat, its box and the tracking page read this

    def test_doctor_names_the_new_rules_on_their_own_line(self):
        self.write(without=self.NEW)
        lines = self.install.doctor_facts(self.root, self.state, exe=self.exe, claude=None)
        hook = [level for level, name, _ in lines if name == self.install.t('doctor.hook')]
        self.assertEqual(hook, ['PASS'])
        new = [(level, detail) for level, name, detail in lines if name == self.install.t('doctor.new_rules')]
        self.assertEqual(len(new), 1)
        self.assertEqual(new[0][0], 'WARN')
        self.assertIn('revert-record', new[0][1]); self.assertIn('onecrew init', new[0][1])

    def test_a_linked_worktree_is_not_failed_by_the_new_rules(self):
        self.write(without=self.NEW)
        (self.root / 'a.txt').write_text('a', encoding='utf-8'); self.git('add', 'a.txt'); self.git('commit', '-q', '-m', 'a')
        other = self.root.parent / 'wt'; self.git('worktree', 'add', '-q', '--detach', str(other))
        with self.mock.patch.object(self.install, 'check_user_hook', return_value=('PASS', 'user')):
            level, detail = self.install.worktree_hooks(other, self.state, self.exe)
        self.assertEqual(level, 'PASS', detail)
        self.assertIn('revert-record', self.install.new_rules_note(other))

    def test_a_rule_of_the_release_before_still_warns(self):
        self.write(without=[*self.NEW, 'Bash(git push:*)'])
        level, detail = self.hook_line()
        self.assertEqual(level, 'WARN')
        self.assertIn('git push', detail)


class ThreeFaultsOfTheLastReading(unittest.TestCase):
    """Claude is not a maker the owner approved when the contract names another lead; a read-only role raises no writer's ceiling; fewer questions to
    the owner is read by the advisor; a lead named in execution or in a tier is a lead; no advisor is offered while a maker is unknown."""

    def made(self, lead='gpt-5.6-sol', **assignment):
        value = contract()
        value['assignment'] = {'lead': {'model': lead} if lead else {}, 'roles': [], **assignment}
        value['execution'] = {}
        return value

    def changed(self, before, change):
        after = copy.deepcopy(before); change(after)
        return after

    def gate(self, before, change):
        got = goal_gate.decide(before, self.changed(before, change), [], sha='s', lead_vendor=goal_exchange.lead_vendor(before), diff_complete=True)
        return got['gate'], got['tier']

    def test_claude_is_the_owners_when_the_contract_names_another_lead(self):
        for name, change in (('lead', lambda c: c['assignment']['lead'].update(model='claude-haiku-5-5')),
                             ('helper', lambda c: c['assignment']['lead'].update(helper_model='claude-haiku-5-5')),
                             ('workers', lambda c: c['execution'].update(workers={'model': 'claude-haiku-5-5'}))):
            with self.subTest(name):
                self.assertTrue(goal_gate.vendor_owner(self.made(), self.changed(self.made(), change)))
                self.assertEqual(self.gate(self.made(), change), ('approve', 'owner'))

    def test_with_no_lead_model_named_claude_is_still_the_advisors(self):
        before = self.made(lead=None)
        before['execution'] = {'workers': {'model': 'claude-sonnet-5'}}
        change = lambda c: c['execution']['workers'].update(model='claude-haiku-5-5')
        self.assertEqual(goal_gate.vendor_owner(before, self.changed(before, change)), [])
        self.assertEqual(self.gate(before, change)[0], 'exchange')

    def test_a_read_only_role_raises_no_writers_ceiling(self):
        roles = [{'name': 'dev', 'model': 'claude-haiku-5-5', 'tools': ['Read', 'Edit']},
                 {'name': 'researcher', 'model': 'claude-opus-5-5', 'tools': ['Read', 'Grep']}]
        before = self.made(lead='claude-sonnet-5', roles=roles)
        for name, change in (('a writer', lambda c: c['assignment']['roles'][0].update(model='claude-opus-5-5')),
                             ('helper', lambda c: c['assignment']['lead'].update(helper_model='claude-opus-5-5'))):
            with self.subTest(name):
                self.assertEqual(self.gate(before, change), ('approve', 'owner'))

    def test_fewer_questions_is_read_by_the_advisor_more_is_the_owners(self):
        for was, now, want in ((3, 1, 'exchange'), (1, 3, 'approve')):
            with self.subTest(was=was, now=now):
                before = self.made(); before['attention'] = {'questions': was}
                got = self.gate(before, lambda c: c.update(attention={'questions': now}))
                self.assertEqual(got[0], want, got)
        said = goal_gate.summary(before, before, ['attention'])
        self.assertIn('số câu máy được hỏi bạn', said)
        self.assertNotIn('attention', said)

    def test_a_lead_named_in_execution_or_in_a_tier_bars_its_makers_advisor(self):
        for name, change in (('execution', lambda c: c['execution'].update(lead={'model': 'gpt-5.6-sol'})),
                             ('a tier', lambda c: c['assignment'].update(tiers=[{'id': 'T1', 'lead_model': 'gpt-5.6-sol'}]))):
            with self.subTest(name):
                value = self.made(lead='claude-sonnet-5')
                theirs = goal_gate.maker(None, 'gpt-5.6-sol')
                value['advisor'] = {'provider': 'kiro', 'model': 'gpt-5.6-sol'}
                self.assertIn(('kiro', 'gpt-5.6-sol'), goal_exchange.seats(value))
                change(value)
                self.assertIn(theirs, goal_gate.writers(value))
                self.assertNotIn(('kiro', 'gpt-5.6-sol'), goal_exchange.seats(value))

    def test_no_seat_while_the_maker_of_the_lead_is_unknown(self):
        value = self.made(lead='mystery-model')
        value['advisor'] = {'provider': 'kiro', 'model': 'gpt-5.6-sol'}
        self.assertEqual(goal_exchange.seats(value), [])


class AReviewRoleWithNoToolList(unittest.TestCase):
    """It may write and it does review: it stands on both sides, never against itself or another of its kind; with no certain writer the lead writes."""
    C, X = 'claude-sonnet-5-5', 'gpt-6-astra'

    def role(self, name, model, tools=None, engine='claude'):
        return {'name': name, 'model': model, 'engine': engine, 'description': 'x', **({'tools': tools} if tools else {})}

    def made(self, roles, lead='claude-opus-5-5', mr=None):
        value = contract()
        value['milestones'] = value['milestones'][:1] + ([dict(value['milestones'][1])] if mr else [])
        if mr: value['milestones'][1]['verifier'] = {'type': 'reviewer', 'config': {'provider': 'codex', 'model': mr, 'criteria': []}}
        value['assignment'] = {'lead': {'model': lead}, 'roles': roles}
        return value

    def test_who_collides(self):
        dev = self.role('dev', self.C, ['Read', 'Edit'])
        gdev = self.role('dev', self.X, ['Read', 'Edit'], 'codex')
        unclear = self.role('reviewer', self.X, engine='codex')
        for name, value, want in (('claude writes, unclear gpt, no check', self.made([dev, unclear]), False),
                                  ('claude writes, unclear gpt, a gpt check', self.made([dev, unclear], mr=self.X), True),
                                  ('gpt writes, unclear gpt', self.made([gdev, unclear]), True),
                                  ('claude leads, only an unclear gpt', self.made([unclear]), False),
                                  ('claude leads, only an unclear claude', self.made([self.role('reviewer', self.C)]), True),
                                  ('two unclear of one maker', self.made([dev, unclear, dict(unclear, name='review-2')]), False),
                                  ('claude writes, a read-only gpt reviewer', self.made([dev, self.role('reviewer', self.X, ['Read'], 'codex')], mr=self.X), False)):
            with self.subTest(name):
                self.assertEqual(bool(goal_gate.mixed(value)), want, goal_gate.mixed(value))

    def test_changing_who_writes_beside_an_unclear_role_of_another_maker_is_not_the_owners(self):
        before = self.made([self.role('dev', self.C, ['Read', 'Edit']), self.role('reviewer', self.X, engine='codex')])
        after = copy.deepcopy(before); after['assignment']['roles'][0]['model'] = 'claude-haiku-5-5'
        got = goal_gate.decide(before, after, [], sha='s', lead_vendor='claude', diff_complete=True)
        self.assertEqual(got['gate'], 'exchange', got)

    def test_a_lead_named_only_in_execution_moving_to_claude_is_the_owners(self):
        before = contract(); before['assignment'] = {'roles': []}; before['execution'] = {'lead': {'model': self.X}}
        after = copy.deepcopy(before); after['execution']['lead']['model'] = self.C
        self.assertTrue(goal_gate.vendor_owner(before, after))

    def test_with_no_lead_named_claude_counts_as_approved(self):
        before = contract(); before['assignment'] = {'roles': []}; before['execution'] = {'workers': {'model': self.X}}
        after = copy.deepcopy(before); after['execution']['workers']['model'] = self.C
        self.assertEqual(goal_gate.vendor_owner(before, after), [])

    def test_the_seat_check_of_an_exchange_is_never_left_out(self):
        import inspect
        with self.assertRaises(TypeError): goal_gate.exchange([], 's', 'claude')
        self.assertIn('allowed=lambda p, m: contracts.model_allowed(approved, p, m)', inspect.getsource(goal_exchange.ask))


if __name__ == '__main__':
    unittest.main()
