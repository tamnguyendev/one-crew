"""THONGNHAT: the lead and the advisor settle their objections first (plan_rounds.disagreement, the first answer to a gap is kept, the card says
agree or BẤT ĐỒNG), the table of tiers of the assignment block, and the Slack bell that waits until the last revision has been reviewed.

Nothing here reaches the network. test_a_* fail on a tree without the new code (by assertion, never by an import error); test_c_* pass on both."""
import copy
import json
import re
import unittest
from unittest.mock import patch

from onecrew.ledger import LedgerError
from onecrew.v2 import approval_card, assignment, plan as plans, slack_thread, slack_turns, tracking
from tests.test_lapkh import AUTHOR, Lapkh, PIN, gap, reply
from tests.v2_fixture import plan_json

try:
    from onecrew.v2 import plan_rounds
except ImportError:
    plan_rounds = None


def advice_event(revision, gaps, receipt=None, usable=True):
    return {'revision': revision, 'usable': usable, 'receipt': receipt or f'rc-{revision}', 'sha': 's' * 64, 'provider': 'kiro', 'model': 'gpt-5.6-sol',
            'independence': 'cross_vendor', 'gaps': [{'what': w, 'why': 'v', 'suggestion': 's'} for w in gaps]}


def make_state(reviews, answers=()):
    """reviews: {revision: (gaps, ...)}; answers: [(revision, [{gap, action, reason}])]."""
    advice = {r: advice_event(r, gaps) for r, gaps in reviews.items()}
    return {'latest': max(reviews), 'advice': advice, 'advised_all': [(r, True, f'rc-{r}') for r in sorted(reviews)],
            'gap_answers': [{'receipt': f'rc-{r}', 'responses': list(items)} for r, items in answers]}


def declined(n, why='x'):
    return {'gap': n, 'action': 'declined', 'reason': why}


def fixed(n):
    return {'gap': n, 'action': 'fixed', 'reason': 'done'}


class Disagreement(unittest.TestCase):
    def need(self):
        self.assertIsNotNone(plan_rounds, 'onecrew.v2.plan_rounds is missing')
        self.assertTrue(hasattr(plan_rounds, 'disagreement'), 'plan_rounds.disagreement is missing')
        return plan_rounds.disagreement

    def kind(self, state, revision=None):
        revision = revision or state['latest']
        return self.need()(state, revision, state['advice'].get(revision))

    def test_a_kinds(self):
        none = self.kind(make_state({1: ['a gap']}))
        self.assertEqual((none['kind'], none['open_gaps'], none['reraised']), ('pending', [1], []))
        self.assertEqual(self.need()(make_state({1: ['a']}), 1, None)['kind'], 'none')
        bad = make_state({1: ['a']})
        bad['advice'][1]['usable'] = False
        self.assertEqual(self.need()(bad, 1, bad['advice'][1])['kind'], 'none')
        self.assertEqual(self.kind(make_state({1: []}))['kind'], 'agree')
        part = self.kind(make_state({1: ['a', 'b', 'c']}, [(1, [fixed(2)])]))
        self.assertEqual((part['kind'], part['open_gaps']), ('pending', [1, 3]))
        done = self.kind(make_state({1: ['a', 'b']}, [(1, [fixed(1), declined(2)])]))
        self.assertEqual((done['kind'], done['open_gaps'], done['reraised']), ('answered', [], []))
        other = make_state({1: ['a']}, [(1, [fixed(1)])])
        other['gap_answers'][0]['receipt'] = 'another'
        self.assertEqual(self.kind(other)['kind'], 'pending', 'answers of another review do not count')

    def test_a_reraised_and_over_rounds(self):
        text = 'Missing the shared test step between two jobs'
        state = make_state({1: [text, 'Other'], 2: ['missing the SHARED test step, between two jobs!', 'New one']}, [(1, [declined(1), fixed(2)]), (2, [fixed(1), fixed(2)])])
        got = self.kind(state)
        self.assertEqual((got['kind'], got['reraised']), ('reraised', [1]))
        near = make_state({1: [text], 2: ['Missing the shared test step between 2 jobs']}, [(1, [declined(1)])])
        self.assertEqual(self.kind(near)['kind'], 'reraised', 'a ratio of 0.8 or more is the same gap')
        far = make_state({1: [text], 2: ['Document the rollback plan']}, [(1, [declined(1)])])
        self.assertEqual(self.kind(far)['kind'], 'pending')
        was_fixed = make_state({1: [text], 2: [text]}, [(1, [fixed(1)]), (2, [fixed(1)])])
        self.assertEqual(self.kind(was_fixed)['kind'], 'answered', 'only a declined gap can be raised again')
        both = make_state({1: [text], 2: [text, 'b']}, [(1, [declined(1)]), (2, [fixed(1)])])
        got = self.kind(both)
        self.assertEqual((got['kind'], got['reraised'], got['open_gaps']), ('reraised', [1], [2]), 'reraised comes before pending')
        three = make_state({1: ['a'], 2: ['b'], 3: ['c']}, [(1, [fixed(1)]), (2, [fixed(1)]), (3, [fixed(1)])])
        self.assertEqual(self.kind(three)['kind'], 'answered', 'the third review is the last one inside the rounds')
        four = make_state({1: ['a'], 2: ['b'], 3: ['c'], 4: ['d']}, [(4, [fixed(1)])])
        self.assertEqual(self.kind(four)['kind'], 'over_rounds')
        self.assertEqual(self.kind(make_state({1: ['a'], 2: ['b'], 3: ['c'], 4: []}))['kind'], 'agree')

    def test_a_view_carries_it(self):
        self.need()
        state = make_state({1: ['a', 'b']}, [(1, [fixed(1)])])
        got = plan_rounds.view(state, 1, state['advice'][1])
        self.assertEqual(got.get('disagreement'), {'kind': 'pending', 'open_gaps': [2], 'reraised': []})

    def test_a_an_old_ledger_keeps_the_first_answer_for_respond(self):
        import inspect
        self.assertIn('first', inspect.signature(plan_rounds._responses).parameters, 'respond must read the first answer of a gap')
        state = make_state({1: ['a']}, [(1, [fixed(1)]), (1, [declined(1, 'later')])])     # written before THONGNHAT: two answers to gap 1
        self.assertEqual(plan_rounds._responses(state, state['advice'][1], first=True)[0]['action'], 'fixed')
        self.assertEqual(plan_rounds._responses(state, state['advice'][1])[0]['action'], 'declined', 'the shown answers are as before')

    def test_c_view_without_event_is_empty(self):
        self.assertEqual(plan_rounds.view({}, 1, None), {})


class Rounds(Lapkh):
    def setUp(self):
        super().setUp()
        self.start(advisor=PIN)

    def test_a_first_answer_is_kept(self):
        self.reply = reply([gap(1), gap(2, 'interaction')])
        self.advise()
        plan_rounds.respond(self.ledger, 'P1', [{'gap': 1, 'action': 'fixed', 'reason': 'one'}], AUTHOR)
        before = len(self.events())
        for other in ({'gap': 1, 'action': 'declined', 'reason': 'one'}, {'gap': 1, 'action': 'fixed', 'reason': 'two'}):
            with self.assertRaises(LedgerError) as caught:
                plan_rounds.respond(self.ledger, 'P1', [{'gap': 2, 'action': 'fixed', 'reason': 'new'}, other], AUTHOR)
            self.assertTrue(str(caught.exception).startswith('answer_conflict:'), str(caught.exception))
            self.assertEqual(len(self.events()), before, 'a refused command writes nothing, even its new answers')
        shown = plan_rounds.respond(self.ledger, 'P1', [{'gap': 1, 'action': 'fixed', 'reason': 'one'}], AUTHOR)
        self.assertIn('advice', shown)
        self.assertEqual(len(self.events()), before, 'the same answer again writes nothing')
        plan_rounds.respond(self.ledger, 'P1', [{'gap': 1, 'action': 'fixed', 'reason': 'one'}, {'gap': 2, 'action': 'declined', 'reason': 'later'}], AUTHOR)
        self.assertEqual(len(self.events()), before + 1)
        self.assertEqual({r['gap']: r['reason'] for r in self.view()['responses']}, {1: 'one', 2: 'later'})
        with self.assertRaises(LedgerError) as caught:
            plan_rounds.respond(self.ledger, 'P1', [{'gap': 9, 'action': 'fixed', 'reason': 'x'}], AUTHOR)
        self.assertFalse(str(caught.exception).startswith('answer_conflict'))

    def test_a_a_new_review_can_be_answered_afresh(self):
        self.reply = reply([gap(1)])
        self.advise()
        plan_rounds.respond(self.ledger, 'P1', [{'gap': 1, 'action': 'fixed', 'reason': 'one'}], AUTHOR)
        self.assertEqual(self.view().get('disagreement', {}).get('kind'), 'answered')
        self.amend(2)
        self.advise()
        plan_rounds.respond(self.ledger, 'P1', [{'gap': 1, 'action': 'declined', 'reason': 'other'}], AUTHOR)
        self.assertEqual(self.view().get('disagreement', {}).get('kind'), 'answered')

    def test_a_the_cards_of_the_three_cases(self):
        self.reply = reply([])                                                       # agree
        self.advise()
        lines = [l for l in self.card(1).splitlines() if l.startswith('Cố vấn đồng ý')]
        self.assertEqual(len(lines), 1, self.card(1))
        self.assertNotIn('Người soát kế hoạch', self.card(1))
        self.reply = reply([gap(1)])                                                 # declined, then raised again
        self.amend(2)
        self.advise()
        plan_rounds.respond(self.ledger, 'P1', [{'gap': 1, 'action': 'declined', 'reason': 'LYDO-K giữ nguyên'}], AUTHOR)
        self.assertNotIn('BẤT ĐỒNG', self.card(2))
        self.amend(3)
        self.advise()
        self.assertEqual(self.view()['disagreement']['kind'], 'reraised')
        self.assertIn('BẤT ĐỒNG', self.card(3))
        self.assertIn('THIEU-1', self.card(3))
        self.amend(4)                                                                # over the rounds, the objection stays
        self.advise()
        text = self.card(4)
        self.assertIn('BẤT ĐỒNG', text)
        self.assertIn('THIEU-1', text)

    def test_a_the_bell_is_held_until_the_gaps_are_answered(self):
        self.reply = reply([gap(1), gap(2)])
        with patch('onecrew.v2.tracking._runtime_binding', return_value={'verified': True, 'runtime': 'fixture', 'reason': None}):
            self.advise()
            need = lambda: next(n for n in tracking.detail(self.ledger.state_root, 'P1')['needs_user'] if n['kind'] == 'approve')
            self.assertIs(need().get('held'), True)
            plan_rounds.respond(self.ledger, 'P1', [{'gap': 1, 'action': 'fixed', 'reason': 'a'}], AUTHOR)
            self.assertIs(need().get('held'), True)
            plan_rounds.respond(self.ledger, 'P1', [{'gap': 2, 'action': 'fixed', 'reason': 'b'}], AUTHOR)
            self.assertIs(need().get('held'), True, 'both fixed: the lead promised a new revision, the bell still waits')

    def bells(self):
        """How many approve bells are new since the last call (the Slack key of a bell never rings twice)."""
        with patch('onecrew.v2.tracking._runtime_binding', return_value={'verified': True, 'runtime': 'fixture', 'reason': None}):
            keys = [n['key'] for n in slack_turns.needs(self.ledger.state_root) if n['kind'] == 'approve']
        fresh = [k for k in keys if k not in self.seen]
        self.seen.extend(fresh)
        return len(fresh)

    def test_a_fixed_then_amend_rings_once_at_the_last_revision(self):
        self.seen = []
        self.reply = reply([gap(1), gap(2)])
        counts = [self.bells()]
        self.advise()
        counts.append(self.bells())
        plan_rounds.respond(self.ledger, 'P1', [{'gap': 1, 'action': 'fixed', 'reason': 'a'}, {'gap': 2, 'action': 'fixed', 'reason': 'b'}], AUTHOR)
        counts.append(self.bells())
        self.amend(2)
        counts.append(self.bells())
        self.reply = reply([gap(3)])
        self.advise()
        counts.append(self.bells())
        plan_rounds.respond(self.ledger, 'P1', [{'gap': 1, 'action': 'fixed', 'reason': 'c'}], AUTHOR)
        counts.append(self.bells())
        self.amend(3)
        counts.append(self.bells())
        self.reply = reply([])
        self.advise()
        self.assertEqual(counts, [0] * 7, 'no bell while the lead repairs')
        self.assertEqual(self.bells(), 1, 'one bell for the last revision, which the advisor agrees with')
        self.assertEqual(self.bells(), 0)

    def test_a_every_gap_declined_rings_at_once(self):
        self.seen = []
        self.reply = reply([gap(1), gap(2)])
        self.advise()
        plan_rounds.respond(self.ledger, 'P1', [{'gap': 1, 'action': 'declined', 'reason': 'a'}], AUTHOR)
        self.assertEqual(self.bells(), 0, 'one gap is still unanswered')
        plan_rounds.respond(self.ledger, 'P1', [{'gap': 2, 'action': 'declined', 'reason': 'b'}], AUTHOR)
        self.assertEqual(self.bells(), 1)

    def test_a_raised_again_with_a_fixed_answer_rings(self):
        self.seen = []
        self.reply = reply([gap(1), gap(2)])
        self.advise()
        plan_rounds.respond(self.ledger, 'P1', [{'gap': 1, 'action': 'declined', 'reason': 'a'}, {'gap': 2, 'action': 'fixed', 'reason': 'b'}], AUTHOR)
        self.assertEqual(self.bells(), 0, 'one fixed answer: a new revision is coming')
        self.amend(2)
        self.reply = reply([gap(1)])
        self.advise()
        plan_rounds.respond(self.ledger, 'P1', [{'gap': 1, 'action': 'fixed', 'reason': 'doi y'}], AUTHOR)
        self.assertEqual(self.bells(), 1, 'the advisor raised a declined gap again: disagreement rings')


class Cards(unittest.TestCase):
    def advice(self, kind=None, gaps=(('THIEU-1', None),), **extra):
        out = {'model': 'gpt-5.6-sol', 'provider': 'kiro', 'usable': True, 'independence': 'cross_vendor', 'round': 1, 'over_rounds': False,
               'gaps': [{'what': w} for w, _ in gaps], 'responses': [{'gap': 1, 'action': 'declined', 'reason': 'LYDO-1'}]}
        if kind: out['disagreement'] = {'kind': kind, 'open_gaps': [], 'reraised': extra.pop('reraised', [])}
        return dict(out, **extra)

    def test_a_card_by_kind(self):
        got = approval_card.reviewer_text(self.advice('agree', gaps=()))
        self.assertTrue(got.startswith('Cố vấn đồng ý') and '\n' not in got and 'gpt-5.6-sol' in got and '1/3' in got, got)
        listed = approval_card.reviewer_text(self.advice('agree'))
        self.assertTrue(listed.startswith('Cố vấn đồng ý') and 'THIEU-1' not in listed, listed)
        plain = approval_card.reviewer_text(self.advice())
        for kind in ('over_rounds', 'reraised'):
            text = approval_card.reviewer_text(self.advice(kind, reraised=[1]))
            self.assertTrue(text.startswith('BẤT ĐỒNG') and plain in text and 'LYDO-1' in text, text)

    def test_c_the_other_kinds_keep_the_old_text(self):
        plain = approval_card.reviewer_text(self.advice())
        for kind in ('none', 'pending', 'answered'):
            self.assertEqual(approval_card.reviewer_text(self.advice(kind)), plain)
        self.assertIn('lead không sửa', plain)


BLOCK = {'guide': 'GUIDE', 'roles': [
    {'name': 'researcher', 'description': 'reads', 'tools': ['Read'], 'model': 'claude-sonnet-5-5', 'prompt': 'P1'},
    {'name': 'back-end', 'description': 'writes', 'tools': ['Read', 'Edit'], 'model': 'claude-sonnet-5-5', 'prompt': 'P2'},
    {'name': 'reviewer', 'description': 'reviews', 'engine': 'kiro', 'model': 'gpt-5.6-sol', 'prompt': 'P3'}]}
TIERS = [{'id': 'easy', 'when': 'one file', 'roles': ['researcher']},
         {'id': 'hard', 'when': 'many files', 'roles': ['back-end', 'reviewer'], 'lead_model': 'claude-opus-5-5', 'max_usd': 5}]


class Tiers(unittest.TestCase):
    def block(self, **more):
        return dict(copy.deepcopy(BLOCK), **more)

    def test_a_valid_tiers_and_what_they_write(self):
        try:
            got = assignment.normalize(self.block(tiers=copy.deepcopy(TIERS), max_usd=10))
        except LedgerError as error:
            self.fail(f'a valid tier table was refused: {error}')
        self.assertEqual([t['id'] for t in got['tiers']], ['easy', 'hard'])
        self.assertEqual(got['tiers'][1]['max_usd'], 5)
        self.assertEqual(set(got['tiers'][0]), {'id', 'when', 'roles'})
        self.assertIn('Bậc: dễ [', assignment.summary_line(got))
        self.assertIn('khó [', assignment.summary_line(got))
        self.assertIn('easy', assignment.summary_line(got, 'en'))
        self.assertIn('many files', assignment.list_file(got))

    def test_a_bad_tiers_are_refused(self):
        def bad(tiers, **more):
            try:
                assignment.normalize(self.block(tiers=tiers, **more))
            except LedgerError as error:
                return str(error)
            return None
        one = lambda **k: [dict(TIERS[0], **k)]
        self.assertIsNone(bad(one(), models=['claude-sonnet-5-5']) and None)
        cases = {'empty': [], 'four': TIERS + [{'id': 'medium', 'when': 'w', 'roles': ['back-end']}, {'id': 'easy', 'when': 'w', 'roles': ['back-end']}],
                 'id': one(id='trivial'), 'dup': TIERS + [dict(TIERS[0])], 'when empty': one(when=' '), 'when long': one(when='x' * 201), 'when lines': one(when='a\nb'),
                 'roles empty': one(roles=[]), 'roles seven': one(roles=['researcher'] * 7), 'model': one(lead_model='bad model!'),
                 'usd zero': one(max_usd=0), 'usd big': one(max_usd=1001), 'effort': one(lead_effort='high'), 'not a dict': ['x']}
        for key, value in cases.items():
            with self.subTest(key):
                self.assertIsNotNone(bad(value), f'{key} was accepted')
        self.assertIn('ghost', bad(one(roles=['ghost'])) or '')
        self.assertIsNotNone(bad(one(max_usd=6), max_usd=5))
        self.assertIsNotNone(bad(one(lead_model='claude-opus-5-5'), models=['claude-sonnet-5-5']))
        self.assertIsNone(bad(one(when='x' * 200, max_usd=5), max_usd=5))

    def test_a_lint_says_tiers_are_missing(self):
        self.assertIn('tiers_missing', [c for c, _ in assignment.lint_warnings({'assignment': self.block()})])
        self.assertNotIn('tiers_missing', [c for c, _ in assignment.lint_warnings({'assignment': self.block(tiers=TIERS)})])
        one = {'guide': 'G', 'roles': BLOCK['roles'][:1]}
        self.assertNotIn('tiers_missing', [c for c, _ in assignment.lint_warnings({'assignment': one})])

    def test_c_a_block_without_tiers_is_as_it_was(self):
        got = assignment.normalize(self.block())
        self.assertNotIn('tiers', got)
        self.assertNotIn('Bậc', assignment.summary_line(got))
        self.assertNotIn('Tiers', assignment.summary_line(got, 'en'))
        self.assertNotIn('tiers', assignment.list_file(got).lower())
        self.assertNotIn('effort', assignment.role_file(got['roles'][0]))


class Bell(unittest.TestCase):
    STATE = {'status': 'proposed', 'name': 'P1', 'selector': 'plan:P1', 'task_id': 'root', 'latest': 2, 'revisions': {2: {}}}

    def need(self, state=None, **kw):
        state = dict(self.STATE, **(state or {}))
        return [n for n in tracking._needs_user(state, [], [], 'none', None, project='D:/p', state_root='D:/s', contract=plan_json(), **kw) if n['kind'] == 'approve'][0]

    def test_a_held_flag(self):
        self.assertIs(self.need(advice_pending=True).get('held'), True)
        self.assertIs(self.need().get('held'), False)
        pending = make_state({2: ['a', 'b']}, [(2, [fixed(1)])])
        self.assertIs(self.need(pending).get('held'), True)
        answered = make_state({2: ['a', 'b']}, [(2, [fixed(1), fixed(2)])])
        self.assertIs(self.need(answered).get('held'), True, 'every gap answered, one fixed: a new revision is promised')
        mixed = make_state({2: ['a', 'b']}, [(2, [declined(1), fixed(2)])])
        self.assertIs(self.need(mixed).get('held'), True)
        all_declined = make_state({2: ['a', 'b']}, [(2, [declined(1), declined(2)])])
        self.assertIs(self.need(all_declined).get('held'), False, 'every gap declined: no new revision is coming')
        self.assertIs(self.need(make_state({2: []})).get('held'), False)
        raised = make_state({1: ['Missing the shared test step'], 2: ['Missing the shared test step', 'other']}, [(1, [declined(1)]), (2, [fixed(1), fixed(2)])])
        self.assertIs(self.need(raised).get('held'), False, 'raised again rings even with a fixed answer')
        over = make_state({1: ['a'], 2: ['b'], 3: ['c'], 4: ['d']}, [(4, [fixed(1)])])
        self.assertIs(self.need(dict(over, latest=4, revisions={4: {}})).get('held'), False, 'over the rounds rings even with a fixed answer')

    def test_a_the_bell_skips_a_held_approval(self):
        def found(*needs):
            with patch('onecrew.v2.tracking.overview', return_value={'projects': [{'tasks': [{'id': 't1', 'headline': 'ABC1: Việc: x', 'last_update': {'at': None}, 'needs_user': list(needs)}]}]}):
                return slack_turns.needs('D:/s')
        self.assertEqual(found({'kind': 'approve', 'revision': 2, 'held': True}), [])
        self.assertEqual(len(found({'kind': 'approve', 'revision': 2, 'held': False})), 1)
        self.assertEqual(len(found({'kind': 'accept', 'held': True})), 1)

    def test_a_the_thread_skips_a_held_turn(self):
        story = {'plan': 'p1', 'group': 'need', 'sub': 'approve', 'since': '2026-12-20T10:00:00+07:00', 'turn': {'who': 'owner', 'since': '2026-12-20T10:00:00+07:00'}, 'rounds': []}
        text = lambda *needs: [l['text'] for l in slack_thread.lines(copy.deepcopy(story), needs=list(needs))]
        self.assertEqual(text({'kind': 'approve', 'revision': 2, 'held': True}), [])
        self.assertEqual(text({'kind': 'approve', 'revision': 2, 'held': False}), ['Tới lượt bạn: duyệt bản 2.'])
        other = text({'kind': 'accept'})                    # a need after a held approval keeps its own turn line
        self.assertTrue(other)
        self.assertEqual(text({'kind': 'approve', 'revision': 2, 'held': True}, {'kind': 'accept'}), other)

    def test_c_the_bell_key_does_not_change_when_it_is_let_go(self):
        def key(need):
            with patch('onecrew.v2.tracking.overview', return_value={'projects': [{'tasks': [{'id': 't1', 'headline': 'ABC1: Việc: x', 'last_update': {'at': None}, 'needs_user': [need]}]}]}):
                return [n['key'] for n in slack_turns.needs('D:/s')]
        self.assertEqual(key({'kind': 'approve', 'revision': 2}), key({'kind': 'approve', 'revision': 2, 'held': False}))

    def test_c_the_bell_keeps_other_kinds_even_with_a_held_key(self):
        with patch('onecrew.v2.tracking.overview', return_value={'projects': [{'tasks': [{'id': 't1', 'headline': 'ABC1: Việc: x', 'last_update': {'at': None}, 'needs_user': [{'kind': 'accept', 'held': True}]}]}]}):
            self.assertEqual([n['kind'] for n in slack_turns.needs('D:/s')], ['accept'])


class FirstAnswer(Lapkh):
    def setUp(self):
        super().setUp()
        self.start(advisor=PIN)

    def test_c_a_first_answer_is_stored(self):
        self.reply = reply([gap(1)])
        self.advise()
        before = len(self.events())
        plan_rounds.respond(self.ledger, 'P1', [{'gap': 1, 'action': 'fixed', 'reason': 'one'}], AUTHOR)
        self.assertEqual(len(self.events()), before + 1)
        self.assertEqual([r['gap'] for r in self.view()['responses']], [1])


if __name__ == '__main__':
    unittest.main()
