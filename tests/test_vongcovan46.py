"""VONGCOVAN46: each objection of the advisor has a code, the lead answers it, the advisor reads the answer (at most 3 times), what stays
disputed is the owner's A (the lead) or B (the advisor), and the approval and acceptance page shows the table. The model call is a stub.
test_a_* fail on a tree without the new code (by assertion); test_c_* pass on both."""
import json
import os
import shlex
import unicodedata
import unittest
from pathlib import Path
from unittest.mock import patch

from onecrew.ledger import LedgerError
from onecrew.v2 import plan as plans, report, tracking
from onecrew.v2.verifiers import advisor
from tests import test_approval_card as cards, test_chat_approval as chat
from tests.test_lapkh import AUTHOR, Lapkh, PIN, gap, reply
from tests.v2_fixture import OWNER_PART, milestone, plan_json

try:
    from onecrew.v2 import plan_rounds
except ImportError:
    plan_rounds = None

HEAD = 'Cố vấn nêu | Lead đã làm | Cố vấn chấp nhận?'
NO_PICK = 'your words pick no side for V1'                     # chat says this before the side check of the approval is reached


def told(gaps, replies=(), checks=None):
    body = json.loads(reply(gaps))
    if replies: body['replies'] = [{'code': c, 'verdict': v, 'note': n} for c, v, n in replies]
    if checks: body['checks'] = checks
    return json.dumps(body, ensure_ascii=False)


class Exchange(Lapkh):
    def setUp(self):
        super().setUp()
        self.start(advisor=PIN)

    def cli(self, *args):
        # The child reads its temporary folder from TEMP when it starts. Lapkh points TEMP into its sandbox, which does not hold the fixture ledger,
        # so under a check (ONECREW_VERIFIER) the child would take that ledger for a real one.
        real = str(Path(self.temp.name).parent)
        with patch.dict(os.environ, TEMP=real, TMP=real, TMPDIR=real):
            return super().cli(*args)

    def first(self, *gaps, checks=None):
        self.reply = told(list(gaps) or [gap(1), gap(2, 'interaction')], checks=checks)
        return self.advise()

    def respond(self, *answers):
        items = [{'gap': n, 'action': a, 'reason': f'LYDO-{n}', **({'ref': r} if r else {})} for n, a, r in answers]
        return plan_rounds.respond(self.ledger, 'P1', items, AUTHOR)

    def page(self):
        return ' '.join(report.render_present(self.ledger.state_root, 'P1').split())

    def rows(self):
        return {r['code']: r for r in self.view().get('issues') or ()}

    def approve(self, *side):
        return plans.approve(self.ledger, 'P1', 'owner', 'dong y', **({'side': list(side)} if side else {}))

    def approved(self):
        return [p for k, p in self.events() if k == 'plan.approved']

    def approved_with_nothing_open(self):
        self.reply = told([])
        self.advise()
        self.approve()

    def refused_again(self, *side):
        with self.assertRaises(LedgerError) as caught: self.approve(*side)
        self.assertIn('already_approved', str(caught.exception))
        self.assertIn('still stands', str(caught.exception))
        self.assertEqual(len(self.approved()), 1, 'nothing new in the ledger')
        return str(caught.exception)

    def test_a_an_approval_said_again_with_nothing_new_passes(self):
        self.approved_with_nothing_open()
        self.approve()
        self.assertEqual(len(self.approved()), 1)

    def test_a_an_approval_said_again_after_a_new_disagreement_is_refused_and_names_it(self):
        self.approved_with_nothing_open()
        self.first(gap(1))
        self.assertIn('V1', self.refused_again())
        self.refused_again('V1=lead')

    def test_a_an_approval_said_again_with_the_advisor_side_is_refused(self):
        self.approved_with_nothing_open()
        self.refused_again('V1=covan')

    def test_a_codes_table_and_what_is_missing(self):
        self.first(checks={'user_sees': 'USER-SEES-X', 'effort': 'EFFORT-Y'})
        self.assertEqual(sorted(self.rows()), ['V1', 'V2'])
        self.respond((1, 'fixed', None))
        page = self.page()
        for text in (HEAD, 'V1 THIEU-1', 'đã sửa: LYDO-1', 'CHƯA TRẢ LỜI', 'CÒN THIẾU: V1 thiếu chỗ sửa; V2 lead chưa trả lời', 'USER-SEES-X', 'EFFORT-Y', 'đã đọc trả lời 0/3'):
            self.assertIn(text, page)
        self.assertIn('two fixed checks', self.prompts[0][0])

    def not_agreed(self, *replies):
        """Both issues said fixed, then a review with no new gap and these replies: neither card nor table may say they agree."""
        self.first()
        self.respond((1, 'fixed', 'a.py:3'), (2, 'fixed', 'b.py:9'))
        self.reply = told([], replies)
        self.advise()
        self.assertNotIn('Cố vấn đồng ý', self.card(1))
        self.assertNotEqual(self.view()['disagreement']['kind'], 'agree')
        page = self.page()
        self.assertIn('2 việc lead nói đã sửa, cố vấn chưa xem lại', page)
        self.assertNotIn('| có', page)
        self.reply = 'not json'                                   # an unusable review after it: still nobody has read them
        self.advise()
        self.assertIn('2 việc lead nói đã sửa, cố vấn chưa xem lại', self.page())
        self.assertEqual(self.view()['disagreement'].get('unread'), 2)

    def test_a_no_reply_is_not_agreement(self):
        self.not_agreed()

    def test_a_a_broken_reply_is_not_agreement(self):
        self.not_agreed(('V1', 'accept', None), ('V2', 'yes', 'n'))

    def test_a_a_new_answer_after_accept_is_not_agreement(self):
        row = {'code': 'V1', 'what': 'THIEU-1', 'why': 'v', 'suggestion': 's', 'angle': None, 'action': 'fixed', 'reason': 'old', 'ref': 'a',
               'seen': True, 'verdict': 'accept', 'note': None, 'held': 'cross_vendor'}
        event = {'revision': 1, 'usable': True, 'receipt': 'rc', 'independence': 'cross_vendor', 'gaps': [{'what': 'THIEU-1'}], 'codes': ['V1'], 'issues': [row]}
        state = {'advice': {1: event}, 'reviews': [event], 'advised_all': [(1, True, 'rc')],
                 'gap_answers': [{'receipt': 'rc', 'responses': [{'gap': 1, 'action': 'fixed', 'reason': 'NEW', 'ref': 'b'}]}]}
        table = '\n'.join(plan_rounds.table_lines(state, 1))
        self.assertNotIn('| có', table)
        self.assertIn('1 việc lead nói đã sửa, cố vấn chưa xem lại', table)
        self.assertNotEqual(plan_rounds.disagreement(state, 1, event)['kind'], 'agree')
        self.assertNotEqual(plan_rounds.disagreement(dict(state, advice={1: dict(event, gaps=[])}), 1, dict(event, gaps=[]))['kind'], 'agree')

    def test_c_every_issue_accepted_is_agreement(self):
        self.first()
        self.respond((1, 'fixed', 'a.py:3'), (2, 'fixed', 'b.py:9'))
        self.reply = told([], [('V1', 'accept', ''), ('V2', 'accept', '')])
        self.advise()
        self.assertIn('Cố vấn đồng ý', self.card(1))
        self.assertNotIn('chưa xem lại', self.page())

    def test_a_advisor_reads_answers_and_accepts_or_keeps(self):
        self.first()
        self.respond((1, 'fixed', 'a.py:3'), (2, 'declined', 'b.py:9'))
        self.reply = told([], [('V1', 'accept', ''), ('V2', 'keep', 'KEEP-NOTE')])
        self.advise()
        self.assertIn('your_earlier_issues', self.prompts[-1][0])
        self.assertIn('b.py:9', self.prompts[-1][0])
        rows = self.rows()
        self.assertEqual((rows['V1']['verdict'], rows['V2']['verdict']), ('accept', 'keep'))
        self.assertEqual(len(self.view()['gaps']), 1, 'only the kept issue stays open')
        page = self.page()
        self.assertIn('| có', page)
        self.assertIn('KHÔNG: KEEP-NOTE', page)
        self.assertIn('CHỌN V2: "V2 theo lead" (được duyệt) = LYDO-2 | "V2 theo cố vấn" (chưa duyệt, lead sửa rồi trình lại) = DE-2', page)
        self.assertNotIn('CHỌN V1', page)

    def test_a_at_most_three_readings(self):
        self.first(gap(1))
        for turn in range(4):
            self.assertTrue(self.view().get('gaps'), 'the kept issue is still open')
            self.respond((1, 'declined', f'c.py:{turn}'))
            self.reply = told([], [('V1', 'keep', 'no')])
            self.advise()
        self.assertEqual(['your_earlier_issues' in p[0] for p in self.prompts], [False, True, True, True, False])
        self.assertIn('đã đọc trả lời 3/3', self.page())
        self.assertEqual(self.rows()['V1']['verdict'], 'keep')

    def test_a_approval_never_picks_a_side_by_itself(self):
        self.first(gap(1))
        self.respond((1, 'declined', 'b.py:9'))
        for side, code in (((), 'side_required'), (('V1=covan',), 'side_advisor'), (('V7=lead', 'V1=lead'), 'side_unknown'), (('V1=C',), 'side_invalid')):
            with self.assertRaises(LedgerError) as caught:
                self.approve(*side)
            self.assertIn(code, str(caught.exception))
        self.assertEqual(self.approved(), [])
        self.approve('V1=lead')
        self.assertEqual(self.approved()[-1]['sides'], {'V1': 'lead'})
        self.assertIn(HEAD, self.page(), 'the acceptance page keeps the table')
        self.assertIn(HEAD, report.render_report(self.ledger.state_root, 'P1'))

    def test_a_cli_refuses_the_advisor_side(self):
        self.first(gap(1))
        self.respond((1, 'declined', 'b.py:9'))
        refused = self.cli('owner', 'approve', 'P1', '--reference', 'dong y', '--side', 'V1=covan')
        self.assertIn('side_advisor', refused.stdout + refused.stderr)

    def test_a_chat_reads_the_words_of_a_side(self):
        from onecrew.v2 import chat_approval
        self.assertTrue(hasattr(chat_approval, 'word_sides'))
        self.assertEqual(chat_approval.word_sides('duyet, V1 theo lead; v2 theo cố vấn', []), ['V1=lead', 'V2=covan'])
        with self.assertRaises(chat_approval.Refused):
            chat_approval.word_sides('duyet', ['V1=lead'])

    def test_a_an_answer_is_read_three_times_and_an_unusable_call_does_not_count(self):
        self.first(gap(1))
        self.respond((1, 'declined', 'b.py:9'))
        for self.reply in ('', 'sorry I cannot answer', 'sorry I cannot answer', 'sorry I cannot answer'):
            self.advise()                                # nothing usable came back: not a round
        self.assertIn('đã đọc trả lời 0/3', self.page())
        garbled = json.dumps(dict(json.loads(told([])), replies='x', checks=5))    # the rest is usable: a round
        for self.reply in (garbled, told([]), told([]), told([])):
            self.advise()
            self.assertEqual(len(self.view().get('gaps')), 1, 'silence closes nothing')
        self.assertEqual(['your_earlier_issues' in p[0] for p in self.prompts], [False] + [True] * 7 + [False])
        self.assertIn('đã đọc trả lời 3/3', self.page())
        with self.assertRaises(LedgerError) as caught:
            self.approve()
        self.assertIn('side_required', str(caught.exception))

    def test_a_a_reply_of_any_other_shape_closes_nothing_and_the_review_stays_usable(self):
        self.assertTrue(plan_rounds and hasattr(plan_rounds, 'MAX_EXCHANGE'))
        self.first(gap(1))
        self.respond((1, 'declined', 'b.py:9'))
        yes = {'code': 'V1', 'verdict': 'accept', 'note': 'ok'}
        forms = {'no note': [{'code': 'V1', 'verdict': 'accept'}], 'null note': [dict(yes, note=None)], 'number note': [dict(yes, note=1)],
                 'list note': [dict(yes, note=['ok'])], 'blank note': [dict(yes, note='  ')], 'keep without why': [dict(yes, verdict='keep', note='')],
                 'capital verdict': [dict(yes, verdict='Accept')], 'other verdict': [dict(yes, verdict='agree')], 'list verdict': [dict(yes, verdict=['accept'])],
                 'unknown code': [dict(yes, code='V9')], 'number code': [dict(yes, code=1)], 'extra key': [dict(yes, also='keep')],
                 'code twice': [dict(yes, verdict='keep'), yes], 'code twice alike': [yes, yes], 'code twice one broken': [{'code': 'V1'}, yes],
                 'not a list': {'V1': yes}, 'not an object': ['V1 accept']}
        texts = {name: json.dumps(dict(json.loads(told([])), replies=value, checks=['x'])) for name, value in forms.items()}
        texts['key twice'] = told([])[:-1] + ', "replies": [{"code": "V1", "verdict": "keep", "verdict": "accept", "note": "ok"}]}'
        texts['replies twice'] = told([])[:-1] + ', "replies": [], "replies": [%s]}' % json.dumps(yes)
        with patch.object(plan_rounds, 'MAX_EXCHANGE', 99):
            for name, self.reply in texts.items():
                self.advise()
                view = self.view()
                self.assertEqual((view['usable'], len(view['gaps']), self.rows()['V1']['verdict']), (True, 1, None), name)
                self.assertNotIn('inconclusive', [a['verdict'] for a in view['answers']], name)
        self.assertIn('note must be present and be a string', self.prompts[-1][0])

    def during_the_call(self, act):
        """Runs `act` once, while the next advise waits for the model."""
        real, done = advisor.call, []

        def waiting(*args, **kwargs):
            if not done:
                done.append(None); done[0] = act()
            return real(*args, **kwargs)
        with patch.object(advisor, 'call', waiting):
            self.advise()
        return done[0]

    def test_a_a_second_advise_waits_outside_no_model_call_no_record(self):
        self.first(gap(1))

        def second():
            try:
                self.advise()
            except LedgerError as refused:
                return str(refused)
            return 'it ran'
        before = len(self.prompts), [k for k, _ in self.events()].count('plan.advised')
        self.assertIn('advise_running', self.during_the_call(second))
        self.assertEqual((len(self.prompts), [k for k, _ in self.events()].count('plan.advised')), (before[0] + 1, before[1] + 1))

        def broken():
            raise RuntimeError('model process died')
        with self.assertRaises(RuntimeError):
            self.during_the_call(broken)
        self.advise()                                    # the lock of the failed call is free

    def test_a_a_round_is_never_recorded_past_the_limit(self):
        self.first(gap(1))
        self.respond((1, 'declined', 'b.py:9'))
        self.reply = told([])
        self.advise()
        self.advise()

        def another_writer():                            # an OneCrew without the lock records the third round meanwhile
            with self.ledger.transaction(write=True) as conn:
                state = plans.derive(self.ledger, conn, 'P1')
                plans.emit(self.ledger, conn, state['task_id'], 'plan.advised',
                           {'plan': 'P1', 'revision': 1, 'sha': state['revisions'][1]['sha'], 'usable': True, 'asked': ['V1']})
        self.during_the_call(another_writer)
        self.assertIn('đã đọc trả lời 3/3', self.page())
        with self.ledger.transaction(write=True) as conn:           # an unusable record with `asked` is no round (D2)
            state = plans.derive(self.ledger, conn, 'P1')
            plans.emit(self.ledger, conn, state['task_id'], 'plan.advised',
                       {'plan': 'P1', 'revision': 1, 'sha': state['revisions'][1]['sha'], 'usable': False, 'asked': ['V1']})
        self.assertIn('đã đọc trả lời 3/3', self.page())

    def test_a_an_amended_plan_and_a_late_answer_keep_the_disagreement(self):
        from onecrew.v2 import step0
        self.first(gap(1))
        self.respond((1, 'fixed', 'a.py:3'))
        real, ran = step0.evaluate, []

        def late(*args, **kwargs):
            if not ran:                                  # the advisor's "keep" lands while step 0 runs
                ran.append(1)
                self.reply = told([], [('V1', 'keep', 'no')])
                self.advise()
            return real(*args, **kwargs)
        with patch.object(step0, 'evaluate', late), self.assertRaises(LedgerError):
            self.approve()                               # the plan changed under it: nothing written
        with self.assertRaises(LedgerError) as caught:
            self.approve()
        self.assertIn('side_required', str(caught.exception))
        self.amend(2)
        for side in ((), ('V1=covan', 'V1=lead')):
            with self.assertRaises(LedgerError):
                self.approve(*side)
        self.assertEqual(self.approved(), [])

    def test_a_a_side_given_before_the_words_changed_chooses_nothing(self):
        from onecrew.v2 import step0
        self.first(gap(1))
        self.respond((1, 'declined', 'a.py:3'))
        real, ran = step0.evaluate, []

        def late(*args, **kwargs):
            if not ran:                                  # a new argument under V1 lands while step 0 runs
                ran.append(1)
                self.reply = told([], [('V1', 'keep', 'NEW ARGUMENT')])
                self.advise()
            return real(*args, **kwargs)
        with patch.object(step0, 'evaluate', late), self.assertRaises(LedgerError) as caught:
            self.approve('V1=lead')
        self.assertIn('side_required', str(caught.exception))
        self.assertEqual(self.approved(), [])
        self.approve('V1=lead' + plan_rounds.side_hint(self.state_now(), 1, 'V1'))
        self.assertEqual(self.approved()[-1]['sides'], {'V1': 'lead'})

    def state_now(self):
        with self.ledger.transaction() as conn:
            return plans.derive(self.ledger, conn, 'P1')

    def test_a_no_text_fills_another_column_and_a_ref_can_be_added_once(self):
        self.first(gap(1))
        items = [{'gap': 1, 'action': 'fixed', 'reason': 'xong | có'}]
        self.assertTrue(plan_rounds and hasattr(plan_rounds, 'table_lines'))
        plan_rounds.respond(self.ledger, 'P1', items, AUTHOR)
        self.assertNotIn('| có', self.page())
        self.assertIn('thiếu chỗ sửa', self.page())
        plan_rounds.respond(self.ledger, 'P1', [dict(items[0], ref='a.py:1')], AUTHOR)
        self.assertIn('[a.py:1]', self.page())
        with self.assertRaises(LedgerError) as caught:
            plan_rounds.respond(self.ledger, 'P1', [dict(items[0], ref='a.py:2')], AUTHOR)
        self.assertIn('answer_conflict', str(caught.exception))

    def test_a_only_the_answer_that_was_sent_is_judged_and_independence_holds(self):
        self.assertTrue(hasattr(plan_rounds, 'advance'))
        rows = [dict(plan_rounds._row('V1', gap(1)), action='declined', reason='r', seen=False, held='cross_vendor')]
        state = {'reviews': [{'revision': 1, 'receipt': 'x', 'gaps': [gap(1)], 'codes': ['V1'], 'issues': rows}]}
        yes = {'V1': ('accept', '')}
        for asked, level in (([], 'cross_vendor'), ([dict(rows[0], reason='old')], 'cross_vendor'), (rows, 'same_vendor_other_model')):
            self.assertEqual(plan_rounds.advance(state, 1, [], yes, asked, level)['codes'], ['V1'])
        self.assertEqual(plan_rounds.advance(state, 1, [], yes, rows, 'cross_vendor')['codes'], [])
        older = {'reviews': state['reviews'] + [{'revision': 1, 'receipt': 'y', 'gaps': []}]}
        self.assertEqual([r['code'] for r in plan_rounds.open_sides(older, 1)], ['V1'], 'a review without codes drops nothing')
        again = plan_rounds.advance(state, 1, [gap(1)], yes, rows, 'cross_vendor')
        self.assertEqual((again['codes'], again['issues'][0]['verdict']), (['V1'], 'keep'), 'accepted then raised again is open')

    def silent_refused(self, code):
        before = len(self.events())
        with self.assertRaises(LedgerError) as caught:
            self.approve()
        for part in ('answer_required', code, 'plan respond'):
            self.assertIn(part, str(caught.exception))
        self.assertEqual((len(self.events()), self.approved()), (before, []), 'nothing written')

    def test_a_an_unanswered_issue_blocks_and_a_missing_ref_only_warns(self):
        self.first()
        self.respond((1, 'fixed', 'a.py:3'))
        self.silent_refused('V2')
        self.respond((2, 'fixed', None))
        self.assertIn('1 việc thiếu chỗ sửa hoặc bằng chứng', self.card(1))
        self.approve()
        self.assertEqual(len(self.approved()), 1)

    def test_a_a_broken_advisor_locks_nothing(self):
        self.first(gap(1))
        self.reply = 'not json'
        self.advise()
        self.silent_refused('V1')                                 # the lead can still answer, so it still blocks
        self.respond((1, 'fixed', 'a.py:3'))
        self.approve()
        self.assertEqual(len(self.approved()), 1)

    def test_a_a_new_revision_nobody_reviewed_says_what_is_open(self):
        self.first(gap(1))
        self.amend(2)
        card = self.card(2)
        for part in ('1 việc lead chưa trả lời', 'cố vấn chưa xem bản này'):
            self.assertIn(part, card)
        self.assertNotIn('không thấy thiếu', card)
        with self.assertRaises(LedgerError) as caught:            # this contract has decisions: it needs a review of the new revision first
            self.approve()
        self.assertIn('advice_missing', str(caught.exception))
        self.assertNotIn('answer_required', str(caught.exception))
        self.assertEqual(self.approved(), [])

    def test_a_after_the_next_review_the_old_issue_blocks_again(self):
        self.first(gap(1))
        self.amend(2)
        self.reply = told([])
        self.advise()
        self.silent_refused('V1')

    def need(self):
        with patch('onecrew.v2.tracking._runtime_binding', return_value={'verified': True, 'runtime': 'fixture', 'reason': None}):
            return next(n for n in tracking.detail(self.ledger.state_root, 'P1')['needs_user'] if n['kind'] == 'approve')

    def test_a_the_copied_web_command_says_the_choice_and_writes_nothing_without_it(self):
        self.first(gap(1))
        self.assertIsNone(self.need()['reply_command'], 'unanswered: no command to copy')
        self.assertIn('plan respond', self.need()['reason'])
        self.respond((1, 'declined', 'b.py:9'))
        need = self.need()
        self.assertIn('--side V1=lead', need['reason'])
        words = shlex.split(need['reply_command'].split(' owner approve ', 1)[1].replace('<', '').replace('>', ''))
        before = len(self.events())
        done = self.cli('owner', 'approve', *[w for w in words if w != '--human'])
        self.assertNotEqual(done.returncode, 0)
        self.assertIn('side_required', done.stdout + done.stderr)
        self.assertEqual((len(self.events()), self.approved()), (before, []), 'nothing written')

    def test_a_cli_takes_the_side(self):
        self.first(gap(1))
        self.respond((1, 'declined', 'b.py:9'))
        refused = self.cli('owner', 'approve', 'P1', '--reference', 'dong y', '--side', 'V1=covan')
        self.assertIn('side_advisor', refused.stdout + refused.stderr)

    def test_a_words_of_the_chat_carry_the_side(self):
        from onecrew.v2 import chat_approval
        self.assertEqual(chat_approval.word_sides('duyet, V1 theo lead; v2 theo cố vấn', []), ['V1=lead', 'V2=covan'])
        with self.assertRaises(chat_approval.Refused):
            chat_approval.word_sides('duyet', ['V1=lead'])

    def test_c_accepted_or_fixed_only_approves_as_before(self):
        self.first(gap(1))
        if plan_rounds: plan_rounds.respond(self.ledger, 'P1', [{'gap': 1, 'action': 'fixed', 'reason': 'x'}], AUTHOR)
        self.approve()
        self.assertEqual(len(self.approved()), 1)
        self.assertNotIn('sides', self.approved()[0])


class AmendBeforeAnswer(Lapkh):
    first, respond, approve = Exchange.first, Exchange.respond, Exchange.approve

    def setUp(self):
        super().setUp()
        # visible acceptance needs an owner-manual milestone and exactly one question
        self.start(advisor=PIN, owner_gate={'amendments': 'record-minor', 'acceptance': 'visible'},
                   milestones=[milestone(), {'id': 'M2', 'title': 'Owner looks', 'covers': ['O1'], 'verifier': {'type': 'owner-manual'}}],
                   presentation=dict(OWNER_PART, acceptance_steps=['Mở tệp mẫu, bạn có thấy nội dung không?']))

    def test_a_an_amend_before_the_lead_answered_is_refused_then_passes(self):
        self.reply = told([])
        self.advise()
        self.approve()
        self.first(gap(1))
        with self.assertRaises(LedgerError) as caught:
            self.amend(2)
        self.assertIn('answer_required', str(caught.exception))
        self.assertNotIn('plan.amended', [k for k, _ in self.events()])
        self.respond((1, 'fixed', 'a.py:3'))
        self.amend(2)


class UnreadCard(cards.CardBase):
    """The card the plan box really builds and checks, while the lead says fixed and the advisor has not read it."""

    def seed(self, broken=False, **over):
        item = dict(gap(1), code='V1', action='fixed', reason='r', ref='a.py:3', seen=False, verdict=None, note=None, held='cross_vendor')
        item.update(over)
        self.prop()
        with self.led.transaction(write=True) as conn:
            state = plans.derive(self.led, conn, 'P1')
            base = {'plan': 'P1', 'revision': 1, 'sha': state['revisions'][1]['sha'], 'provider': 'kiro', 'model': 'gpt-test', 'answers': []}
            plans.emit(self.led, conn, state['task_id'], 'plan.advised',
                       dict(base, usable=True, receipt='x', independence='cross_vendor', gaps=[], codes=[], issues=[item]))
            if broken:
                plans.emit(self.led, conn, state['task_id'], 'plan.advised', dict(base, usable=False, receipt='y', independence='cross_vendor', gaps=[]))

    def test_a_a_new_revision_nobody_reviewed_still_says_so(self):
        self.seed()
        self.amend('P1', plan_json(title='Sample, second'))
        card = self.ctext('P1', 2)
        self.assertIn('1 việc lead nói đã sửa, cố vấn chưa xem lại', card)
        self.assertNotIn('không thấy thiếu', card)
        self.assertNotIn('Cố vấn đồng ý', card)
        self.human()
        self.assertEqual(self.pre(card)[1].strip(), '')

    def check_card(self):
        card = self.ctext()
        self.assertIn('1 việc lead nói đã sửa, cố vấn chưa xem lại', card)
        self.assertNotIn('không thấy thiếu', card)
        self.assertNotIn('Cố vấn đồng ý', card)
        page = ' '.join(report.render_present(self.state, 'P1').split())
        self.assertIn('1 việc lead nói đã sửa, cố vấn chưa xem lại', page)
        self.assertNotIn('không thấy thiếu', page)
        self.human()
        self.assertEqual(self.pre(card)[1].strip(), '', 'the box accepts the card it rebuilds from the ledger')
        self.later(card)
        self.assertEqual(len(self.appr()), 1)

    def test_a_an_unanswered_issue_of_an_old_revision_is_said_and_locks_nothing(self):
        self.seed(action=None, reason=None, ref=None)
        self.amend('P1', plan_json(title='Sample, second'))
        card = self.ctext('P1', 2)
        for part in ('1 việc lead chưa trả lời', 'cố vấn chưa xem bản này'):
            self.assertIn(part, card)
        self.assertNotIn('không thấy thiếu', card)
        self.human()
        self.assertEqual(self.pre(card)[1].strip(), '')
        self.later(card)
        self.assertEqual(len(self.appr()), 1)

    def test_a_the_box_card_says_the_unread_fix(self):
        self.seed()
        self.check_card()

    def test_a_a_broken_review_after_it_still_says_so(self):
        self.seed(broken=True)
        self.check_card()


class Cells(unittest.TestCase):
    """r6: the cells of the three ways to approve; every refusal writes nothing."""

    def seed(self, **over):
        row = dict(gap(1), code='V1', action='declined', reason='r', ref=None, seen=True, verdict='keep', note=None, held='cross_vendor')
        row.update(over)
        self.propose()
        with self.ledger.transaction(write=True) as conn:
            state = plans.derive(self.ledger, conn, 'P1')
            plans.emit(self.ledger, conn, state['task_id'], 'plan.advised',
                       {'plan': 'P1', 'revision': 1, 'sha': state['revisions'][1]['sha'], 'usable': True, 'receipt': 'x', 'independence': 'cross_vendor',
                        'gaps': [gap(1)], 'codes': ['V1'], 'issues': [row], 'answers': []})

    def refused(self, call, word):
        before = [k for k, _ in self.events()]
        code, out = call()
        self.assertEqual(code, 2, out)
        self.assertIn(word, out)
        self.assertEqual([k for k, _ in self.events()], before, 'nothing written')

    def chat(self, words):
        def call():
            self.turn(words)
            self.shell(self.command(words))
            return self.owner_approve(words)
        return call

    def terminal(self, *side):
        def call():
            self.ai = False                                   # the owner's own terminal, on this trial ledger
            try: return self.cli('owner', 'approve', 'P1', '--reference', 'trial', *side)
            except SystemExit as stopped: return stopped.code, 'the command does not take --side'
            finally: self.ai = True
        return call

    def test_a_chat_b_writes_nothing(self):
        self.seed()
        self.refused(self.chat('toi dong y, V1=covan'), 'side_advisor')

    def test_a_chat_without_a_side_writes_nothing(self):
        self.seed()
        self.refused(self.chat('toi dong y'), NO_PICK)

    def test_a_chat_following_the_advisor_when_no_code_is_asked_writes_nothing(self):
        self.seed(action='fixed', verdict=None, seen=False)         # fixed and not read again: nothing is asked, the advisor side is no choice
        self.refused(self.chat('Đồng ý, theo cố vấn hết.'), 'nothing is approved')

    def test_a_command_without_a_side_or_with_b_writes_nothing(self):
        self.seed()
        self.refused(self.terminal(), 'side_required')
        self.refused(self.terminal('--side', 'V1=covan'), 'side_advisor')

    def test_a_the_box_makes_no_card_while_unanswered(self):
        self.seed(action=None, reason=None, verdict=None, seen=False)
        self.refused(lambda: self.cli('owner', 'card', 'P1', '--revision', '1'), 'answer_required')
        self.assertEqual(list((self.state / 'chat-approval').glob('ready-*.json')), [])


for _name in ('setUp', 'git', 'install_hooks', 'write_json', 'records', 'propose', 'events', 'glob', 'cli', 'owner_approve', 'command', 'hook', 'shell', 'turn'):
    setattr(Cells, _name, getattr(chat.ChatApproval, _name))


class ChatSides(unittest.TestCase):
    """The approval in chat with an open disagreement: the side comes from the words the owner typed."""

    def seed(self):
        row = dict(gap(1), code='V1', action='declined', reason='r', ref=None, seen=True, verdict='keep', note=None, held='cross_vendor')
        self.propose()
        with self.ledger.transaction(write=True) as conn:
            state = plans.derive(self.ledger, conn, 'P1')
            plans.emit(self.ledger, conn, state['task_id'], 'plan.advised',
                       {'plan': 'P1', 'revision': 1, 'sha': state['revisions'][1]['sha'], 'usable': True, 'receipt': 'x', 'independence': 'cross_vendor',
                        'gaps': [gap(1)], 'codes': ['V1'], 'issues': [row], 'answers': []})

    def disputed(self, words):
        self.seed()
        self.turn(words)
        self.shell(self.command(words))
        return self.owner_approve(words)

    def test_a_the_plan_box_makes_no_card_while_disputed(self):
        self.seed()
        code, out = self.cli('owner', 'card', 'P1', '--revision', '1')
        self.assertEqual(code, 2, out)
        self.assertIn('the box cannot carry your choice', out)
        self.assertEqual(list((self.state / 'chat-approval').glob('ready-*.json')), [])

    def test_a_the_owner_terminal_records_the_side(self):
        self.seed()
        self.ai = False                                  # the owner's own terminal, on this trial ledger
        try:
            code, out = self.cli('owner', 'approve', 'P1', '--reference', 'trial', '--side', 'V1=lead')
        except SystemExit as refused:                    # a tree without --side: the parser stops
            code, out = refused.code, 'the command does not take --side'
        self.assertEqual(code, 0, out)
        self.assertEqual([p.get('sides') for k, p in self.events() if k == 'plan.approved'], [{'V1': 'lead'}])

    def test_a_no_side_in_the_words_approves_nothing(self):
        code, out = self.disputed('toi dong y')
        self.assertEqual(code, 2, out)
        self.assertIn(NO_PICK, out)
        self.assertEqual([k for k, _ in self.events() if k == 'plan.approved'], [])

    def test_a_the_typed_side_is_recorded(self):
        code, out = self.disputed('toi dong y, V1=lead')
        self.assertEqual(code, 0, out)
        self.assertEqual([p.get('sides') for k, p in self.events() if k == 'plan.approved'], [{'V1': 'lead'}])

    def test_a_a_side_is_never_read_from_a_vietnamese_word(self):
        from onecrew.v2 import chat_approval
        self.assertTrue(hasattr(chat_approval, 'word_sides'))
        self.assertEqual(chat_approval.word_sides(unicodedata.normalize('NFD', 'V1 à, V2a'), []), [])


for _name in ('setUp', 'git', 'install_hooks', 'write_json', 'records', 'propose', 'events', 'glob', 'cli', 'owner_approve', 'command', 'hook', 'shell', 'turn'):
    setattr(ChatSides, _name, getattr(chat.ChatApproval, _name))


if __name__ == '__main__':
    unittest.main()
