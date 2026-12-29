"""The plan box records an approval only for a box asked in the same session.

The session transcript is written here in the line format of Claude Code: one JSON object per line, an assistant line holding the tool_use block of
the box, and later a user line holding its tool_result. The clock of the wait is the time module's, replaced here, so no case really waits."""
import datetime as dt
import json
import time
import unittest
from unittest.mock import patch

from onecrew.v2 import chat_approval
from tests.test_approval_card import CALL, SESSION, CardBase

FIELDS = ('call_seen_seconds', 'call_line_at', 'result_line_at')
CARD = 'OneCrew XIN DUYỆT: plan P1 bản 1 (sample)\nViệc làm: Ý đầu\ncard_sha: 0\n'


def stamp(at):
    return at.strftime('%Y-%m-%dT%H:%M:%S.000Z')


def when(text):
    """The time `text` names; None when it names none, so that a comparison fails as an assertion."""
    try: return dt.datetime.fromisoformat(str(text).replace('Z', '+00:00'))
    except ValueError: return None


def call_line(at, card, call=CALL, session=SESSION, name='ExitPlanMode', side=False):
    given = {} if card is None else {'plan': card, 'planFilePath': 'p.md'}
    return {'parentUuid': 'u-0', 'isSidechain': side, 'userType': 'external', 'sessionId': session, 'type': 'assistant', 'uuid': 'u-1',
            'timestamp': stamp(at), 'message': {'id': 'msg_1', 'type': 'message', 'role': 'assistant',
                                                'content': [{'type': 'tool_use', 'id': call, 'name': name, 'input': given}]}}


def result_line(at, call=CALL):
    return {'parentUuid': 'u-1', 'isSidechain': False, 'userType': 'external', 'sessionId': SESSION, 'type': 'user', 'uuid': 'u-2',
            'timestamp': stamp(at), 'message': {'role': 'user', 'content': [{'type': 'tool_result', 'tool_use_id': call,
                                                                              'content': 'User has approved your plan.'}]}}


def add_line(path, entry):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = entry if isinstance(entry, str) else json.dumps(entry, ensure_ascii=False, separators=(',', ':'))
    with open(path, 'a', encoding='utf-8') as handle: handle.write(text + '\n')


class Clock:
    """time.sleep and time.monotonic without waiting; `due` runs once, when `after` seconds were slept. `moves` is told every slept time (to move
    the hook's clock along); `tick` is what one reading of the time costs."""

    def __init__(self, after=None, due=None, moves=None, tick=0.0001):
        self.now, self.slept, self.after, self.due, self.moves, self.tick = 1000.0, 0.0, after, due, moves, tick

    def monotonic(self):
        self.now += self.tick
        return self.now

    def sleep(self, seconds):
        self.now += seconds
        self.slept += seconds
        if self.moves is not None: self.moves(seconds)
        if self.due is not None and self.slept >= self.after - 1e-9:
            due, self.due = self.due, None
            due()
        if self.slept > 120: raise RuntimeError('the wait does not end')

    def patched(self):
        return patch.multiple(time, sleep=self.sleep, monotonic=self.monotonic)


class Lookup(CardBase):
    """chat_approval.check_called(session, call, card, wait)."""

    def lookup(s, clock=None, card=CARD, **kw):
        found = getattr(chat_approval, 'check_called', None)
        s.assertIsNotNone(found, 'chat_approval.check_called is not there: the box is not looked up in the session')
        with (clock or Clock()).patched():
            return found(SESSION, CALL, card, **kw)

    def line(s, card=CARD, path=None, ago=None, **kw):
        add_line(path or s.tr, call_line(s.clock - (ago or dt.timedelta(seconds=10)), card, **kw))

    def no(s, clock=None, **kw):
        clock = clock or Clock()
        with s.assertRaises(chat_approval.Refused):
            s.lookup(clock, **kw)
        return clock

    def seen(s, got, result=None):
        s.eq(sorted(got), sorted(FIELDS))
        s.assertGreaterEqual(got['call_seen_seconds'], 0)
        s.eq(when(got['call_line_at']), s.clock - dt.timedelta(seconds=10))
        if result is None: s.assertIsNone(got['result_line_at'])
        else: s.eq(when(got['result_line_at']), result)

    def test_call_is_found_at_once(s):
        s.turn()
        add_line(s.tr, 'not a JSON line with ' + CALL)
        s.line()
        clock = Clock()
        got = s.lookup(clock)
        s.seen(got)
        s.assertLess(got['call_seen_seconds'], 0.5)
        s.assertLess(clock.slept, 0.5)

    def test_result_time_is_reported_when_it_is_there(s):
        s.line()
        at = s.clock - dt.timedelta(seconds=4)
        add_line(s.tr, result_line(at))
        s.seen(s.lookup(), at)

    def test_call_without_the_card_field_is_taken_by_id_and_name(s):
        s.line(None)
        s.seen(s.lookup())

    def test_call_in_another_project_folder_of_the_session_is_found(s):
        s.line(path=s.claude / 'projects' / 'other' / (SESSION + '.jsonl'))
        s.seen(s.lookup())

    def test_call_that_appears_during_the_wait_is_taken(s):
        s.turn()
        clock = Clock(after=0.5, due=s.line)
        got = s.lookup(clock)
        s.seen(got)
        s.assertGreaterEqual(got['call_seen_seconds'], 0.45)
        s.assertLessEqual(got['call_seen_seconds'], 5.0)

    def test_default_wait_ends_in_a_refusal_after_five_seconds(s):
        s.turn()
        clock = s.no()
        s.assertGreaterEqual(clock.slept, 4.5)
        s.assertLessEqual(clock.slept, 6.0)

    def test_given_wait_is_used(s):
        s.turn()
        clock = s.no(wait=1.0)
        s.assertGreaterEqual(clock.slept, 0.5)
        s.assertLessEqual(clock.slept, 2.0)

    def test_no_transcript_is_refused(s):
        s.no()

    def test_unreadable_transcript_is_refused(s):
        s.tr.mkdir(parents=True)
        s.no()

    def test_other_call_id_is_refused(s):
        s.line(call='toolu_01OtherCallId')
        s.no()

    def test_other_tool_with_the_id_is_refused(s):
        s.line(name='Bash')
        s.no()

    def test_side_branch_line_is_refused(s):
        s.line(side=True)
        s.no()

    def test_line_of_another_session_is_refused(s):
        s.line(session='sess-other')
        s.no()

    def test_file_of_another_session_is_not_read(s):
        s.turn()
        s.line(path=s.tr.with_name('sess-other.jsonl'))
        s.no()

    def test_id_only_named_in_text_is_refused(s):
        add_line(s.tr, {'type': 'assistant', 'isSidechain': False, 'sessionId': SESSION, 'timestamp': stamp(s.clock),
                        'message': {'role': 'assistant', 'content': [{'type': 'text', 'text': 'ExitPlanMode ' + CALL}]}})
        s.no()

    def test_user_line_holding_the_call_is_refused(s):
        add_line(s.tr, dict(call_line(s.clock, CARD), type='user'))
        s.no()

    def test_line_older_than_a_day_is_refused(s):
        s.line(ago=dt.timedelta(hours=25))
        s.no()

    def test_line_within_the_day_is_taken(s):
        s.line(ago=dt.timedelta(hours=23))
        got = s.lookup()
        s.eq(when(got['call_line_at']), s.clock - dt.timedelta(hours=23))

    def test_other_card_is_refused(s):
        s.line(CARD.replace('Ý đầu', 'Ý khác'))
        s.no()

    def test_any_line_of_the_id_with_another_card_is_refused(s):
        other = CARD.replace('Ý đầu', 'Ý khác')
        for label, cards in (('after', (CARD, other)), ('before', (other, CARD))):
            with s.subTest(label):
                if s.tr.exists(): s.tr.unlink()
                for card in cards: s.line(card)
                s.no()


class BoxOfTheSession(CardBase):
    """The same through `owner card` and `hook box`, the way the app calls them."""

    # this class writes the call line itself in each case, so its events and its `pre` write nothing into the transcript
    def event(s, kind, card, call, **over):
        post, path = kind == 'PostToolUse', str(s.claude / 'plans' / 'p.md')
        e = dict(session_id=SESSION, transcript_path=str(s.tr), cwd=str(s.root), permission_mode='auto' if post else 'plan', hook_event_name=kind,
                 tool_name='ExitPlanMode', tool_use_id=call)
        if post: e.update(tool_input={'_targetMode': 'auto'}, tool_response={'plan': card, 'isAgent': False, 'filePath': path})
        else: e['tool_input'] = {'plan': card, 'planFilePath': path}
        return dict(e, **over)

    def pre(s, card, call=CALL, **over):
        return s.hook('box', s.event('PreToolUse', card, call, **over))

    def shown(s):
        s.prop()
        card = s.ctext()
        s.turn()
        code, out, err = s.pre(card)
        s.eq((code, out), (0, ''), err)
        return card

    def accept(s, card, clock=None, **over):
        with (clock or Clock()).patched():
            code, out, err = s.later(card, **over)
        s.eq(code, 0, out + err)
        return out

    def used(s):
        return [json.loads(s.rd(p)) for p in s.sent('*.json.used')]

    def recorded(s, out, result=None):
        s.has('APPROVED by the plan box', out)
        s.eq(len(s.appr()), 1)
        used = s.used()
        s.eq(len(used), 1, 'the box does not leave exactly one used record')
        record = used[0]
        s.eq([k for k in FIELDS if k not in record], [], 'the used record of the box does not say when the call was seen')
        s.assertGreaterEqual(record['call_seen_seconds'], 0)
        s.assertIsNotNone(record['call_line_at'])
        if result is None: s.assertIsNone(record['result_line_at'])
        else: s.eq(when(record['result_line_at']), result)
        return record

    def nothing(s, card, **over):
        before = s.snap()
        out = s.accept(card, **over)
        s.has('NOTHING was recorded', out)
        s.eq(s.appr(), [])
        s.eq(s.snap(), before)
        s.eq(s.used(), [])
        s.assertTrue(s.asked(CALL), 'the asked record was used up by a refusal')

    def test_box_of_this_session_is_recorded_with_what_was_seen(s):
        card = s.shown()
        at = s.clock
        add_line(s.tr, call_line(at, card))
        record = s.recorded(s.accept(card))
        s.eq(when(record['call_line_at']), at)

    def test_result_time_is_recorded_when_it_is_there(s):
        card = s.shown()
        add_line(s.tr, call_line(s.clock, card))
        at = s.clock + dt.timedelta(seconds=20)
        add_line(s.tr, result_line(at))
        s.recorded(s.accept(card), at)

    def test_box_without_the_card_field_is_recorded(s):
        card = s.shown()
        add_line(s.tr, call_line(s.clock, None))
        s.recorded(s.accept(card))

    def test_call_line_written_during_the_wait_is_recorded(s):
        card = s.shown()
        at = s.clock
        record = s.recorded(s.accept(card, Clock(after=0.5, due=lambda: add_line(s.tr, call_line(at, card)))))
        s.assertGreaterEqual(record['call_seen_seconds'], 0.45)

    # ---- the two seconds a box stays open before an Accept counts: waiting for the line is not time the box was open --------

    def late(s, card, after):
        """The line of the call shows up `after` seconds into the wait, and the hook's clock runs while it is waited for."""
        at = s.clock
        return Clock(after=after, due=lambda: add_line(s.tr, call_line(at, card)), moves=lambda seconds: s.adv(seconds=seconds))

    def test_accept_at_once_with_a_late_line_is_refused(s):
        card = s.shown()
        before = s.snap()
        clock = s.late(card, 3.0)
        out = s.accept(card, clock, seconds=0)
        s.assertGreaterEqual(clock.slept, 3.0, 'the line that shows up late was not waited for')
        s.has('NOTHING was recorded', out)
        s.has('less than 2 seconds', out)
        s.eq(s.appr(), [])
        s.eq(s.snap(), before)
        # the asked record is used once: a second Accept of the same box records nothing either
        s.has('NOTHING was recorded', s.accept(card))
        s.eq(s.appr(), [])
        s.eq(s.snap(), before)

    def test_box_open_for_two_seconds_with_the_line_there_is_recorded(s):
        card = s.shown()
        add_line(s.tr, call_line(s.clock, card))
        # each reading of the time costs a few milliseconds: they are not taken off the two seconds
        s.recorded(s.accept(card, Clock(tick=0.005), seconds=2))

    def test_box_open_for_four_seconds_with_a_line_one_second_late_is_recorded(s):
        card = s.shown()
        record = s.recorded(s.accept(card, s.late(card, 1.0), seconds=4))
        s.assertGreaterEqual(record['call_seen_seconds'], 0.95)

    def test_box_never_asked_in_the_session_records_nothing_and_stays_open(s):
        card = s.shown()
        s.nothing(card)
        add_line(s.tr, call_line(s.clock, card))
        s.recorded(s.accept(card))

    def test_call_of_another_tool_records_nothing(s):
        card = s.shown()
        add_line(s.tr, call_line(s.clock, card, name='Bash'))
        s.nothing(card)

    def test_call_of_a_side_branch_records_nothing(s):
        card = s.shown()
        add_line(s.tr, call_line(s.clock, card, side=True))
        s.nothing(card)

    def test_call_of_another_session_records_nothing(s):
        card = s.shown()
        add_line(s.tr, call_line(s.clock, card, session='sess-other'))
        s.nothing(card)

    def test_call_with_another_card_records_nothing(s):
        card = s.shown()
        add_line(s.tr, call_line(s.clock, card.replace('Việc làm:', 'Việc khác:')))
        s.nothing(card)

    def test_path_given_by_the_event_is_not_read(s):
        card = s.shown()
        elsewhere = s.base / 'elsewhere' / (SESSION + '.jsonl')
        add_line(elsewhere, call_line(s.clock, card))
        s.nothing(card, transcript_path=str(elsewhere))

    def test_missing_transcript_records_nothing(s):
        card = s.shown()
        s.tr.unlink()
        s.nothing(card)

    def test_unreadable_transcript_records_nothing(s):
        card = s.shown()
        s.tr.unlink()
        s.tr.mkdir()
        s.nothing(card)


if __name__ == '__main__':
    unittest.main()
