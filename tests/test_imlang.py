"""IMLANG: a session or sub-agent that stops in the middle of a turn is reported on the task page and by the Slack bell, once."""
import datetime as dt
import unittest
import uuid
from pathlib import Path
from unittest import mock

from onecrew.v2 import plan as plans, session_observe, slack_filter, slack_turns, tracking
from tests.test_obs3_observe import Observe
from tests.test_ui33_task_first import milestone

def watch():
    """The silent-session functions live in tracking; they are looked up inside each test, so that a missing one fails the test and not the loading of this file."""
    import importlib
    return importlib.import_module('onecrew.v2.tracking')


def clock(minutes=0):
    """The time `minutes` from now, read when asked: a slow run does not move a case across the threshold."""
    return dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=minutes)


QUIET = ([], [[]], 0)                                                       # nothing from silent(), no need on the page, no bell
LEAD = ([('session-1', None)], [['worker_silent']], 1)


class Imlang(Observe):
    def task(self, plan='P1'):
        return self.project.state(plan)['task_id']

    def emit(self, session, observation, minutes, agent=None, plan='P1', zone=0):
        at = clock(-minutes).astimezone(dt.timezone(dt.timedelta(hours=zone)))
        with self.ledger.transaction(write=True) as conn:
            plans.emit(self.ledger, conn, self.task(plan), 'hook.observed',
                       {'plan': plan, 'session': session, 'agent_id': agent, 'tool_use_id': None, 'source': 'claude', 'hook': 'x', 'observation': observation,
                        'tool': None, 'recorded_at': at.isoformat(), 'spool_id': uuid.uuid4().hex})

    def found(self, plan='P1', **more):
        self.assertTrue(hasattr(watch(), 'silent'), 'tracking.silent is missing')
        return watch().silent(self.ledger, plan, **more)

    def who(self, plan='P1', **more):
        return sorted(x['session'] for x in self.found(plan, **more))

    def page(self):
        tasks = [t for p in tracking.overview(self.ledger.state_root, comparison=False)['projects'] for t in p['tasks']]
        return [[n['kind'] for n in t['needs_user']] for t in tasks]

    def bells(self):
        return [n for n in slack_turns.needs(self.ledger.state_root) if n['kind'] == 'worker_silent']

    def hook(self, name, **extra):
        """One real hook call whose lines stay in the outbox: the import that Stop and SessionEnd start does not get to them (late or locked)."""
        with mock.patch.object(session_observe, 'flush', lambda *a, **k: 0): self.call(name, **extra)

    def running(self):
        """A session in the middle of a command, with no Stop after it."""
        self.bind()
        self.hook('PreToolUse', tool_name='Bash', tool_use_id='b1', tool_input={'command': 'python long.py'})

    def shown(self):
        """What is told 40 minutes from now about lines that are all still in the outbox: (silent() pairs, the page's need kinds, the number of bells)."""
        later = clock(40)
        with mock.patch.object(tracking, '_now', lambda value=None: later):
            result = ([(x['session'], x['agent']) for x in self.found(now=later)], self.page(), len(self.bells()))
        self.assertEqual(self.observed(), [], 'the lines must not have been imported')
        return result

    def test_silent_session_killed_before_stop_is_found_in_the_outbox(self):
        self.running()
        self.assertEqual(self.shown(), LEAD)
        self.assertEqual(self.who(now=clock(5)), [])

    def test_ended_turn_in_the_outbox_is_not_silent(self):
        self.running()
        self.assertEqual(self.shown(), LEAD)
        self.hook('Stop', last_assistant_message='Ket qua: xong')
        self.assertEqual(self.shown(), QUIET)

    def test_ended_session_in_the_outbox_ends_its_lead_and_agent(self):
        self.running()
        self.hook('SubagentStart', agent_id='a1', agent_type='x')
        self.hook('SessionEnd')
        self.assertEqual(self.shown(), QUIET)

    def test_question_in_the_outbox_is_not_silent(self):
        self.running()
        self.hook('PreToolUse', tool_name='AskUserQuestion', tool_use_id='q1', tool_input={'questions': [{'question': 'Which?', 'options': [{'label': 'A'}]}]})
        self.assertEqual(self.shown(), QUIET)

    def test_agent_in_the_outbox_is_reported_until_it_stops(self):
        self.bind()
        self.hook('SubagentStart', agent_id='a1', agent_type='x')
        self.hook('Stop', last_assistant_message='Ket qua: cho tro ly con')
        self.assertEqual(self.shown(), ([('session-1', 'a1')], [['worker_silent']], 1))
        self.hook('SubagentStop', agent_id='a1', agent_type='x')
        self.assertEqual(self.shown(), QUIET)

    def test_closed_plan_with_lines_in_the_outbox_is_not_reported(self):
        self.running()
        self.assertEqual(self.shown(), LEAD)
        with mock.patch('onecrew.v2.ownership.refuse_in_ai_session', lambda *a, **k: None):
            plans.close(self.ledger, 'P1', 'owner', 'dong viec')
        self.assertEqual(self.shown(), QUIET)

    def test_accepted_plan_with_lines_in_the_outbox_is_not_reported(self):
        self.running()
        self.assertEqual(self.shown(), LEAD)
        self.project.emit('P1', 'plan.accepted', {'revision': 1, 'artifact_sha': '0' * 40, 'by': 'owner', 'reference': 'nghiem thu', 'at': clock().isoformat()})
        self.assertEqual(self.project.state('P1')['status'], 'accepted')
        self.assertEqual(self.shown()[::2], ([], 0))
        self.assertNotIn('worker_silent', sum(self.page(), []))

    def test_outbox_is_only_read(self):
        self.running()
        folder = Path(self.ledger.state_root) / 'claude-observations'
        before = {str(p): p.read_bytes() for p in folder.rglob('*') if p.is_file()}
        count = len(self.ledger.events(self.task()))
        self.who(now=clock(40))
        self.assertEqual(before, {str(p): p.read_bytes() for p in folder.rglob('*') if p.is_file()})
        self.assertEqual(count, len(self.ledger.events(self.task())))

    def test_batch_being_imported_with_half_written_line_is_read(self):
        self.running()
        pending, = (Path(self.ledger.state_root) / 'claude-observations').rglob('pending.jsonl')
        batch = pending.with_name(uuid.uuid4().hex + '.batch')
        pending.rename(batch)
        with batch.open('ab') as stream: stream.write(b'{"partial": ')
        self.assertEqual(self.who(now=clock(40)), ['session-1'])

    def test_ended_turn_session_and_agent_are_not_silent(self):
        self.emit('s-turn', 'tool_call', 50); self.emit('s-turn', 'turn_end', 45)
        self.emit('s-end', 'tool_call', 50); self.emit('s-end', 'session_end', 45)
        self.emit('s-agent', 'subagent_start', 70, agent='a1'); self.emit('s-agent', 'subagent_stop', 65, agent='a1')
        self.emit('s-idle', 'session_start', 60)
        self.assertEqual(self.who(), [])

    def test_stop_after_a_killed_start_ends_the_report(self):
        self.running()
        self.call('Stop', last_assistant_message='Ket qua: xong')
        self.assertEqual(self.who(now=clock(40)), [])

    def test_question_waiting_for_the_owner_is_not_silent(self):
        self.emit('s-ask', 'ai_question', 45)
        self.emit('s-answered', 'ai_question', 50); self.emit('s-answered', 'owner_choice', 45)
        self.assertEqual(self.who(), ['s-answered'])

    def test_agent_started_and_not_stopped_is_reported_by_agent(self):
        self.emit('s4', 'subagent_start', 60, agent='ag-9'); self.emit('s4', 'turn_end', 10)
        self.assertEqual([(x['session'], x['agent'], x['kind']) for x in self.found()], [('s4', 'ag-9', 'agent')])
        self.assertEqual(self.found(minutes=75), [])

    def test_agent_at_work_keeps_the_waiting_lead_alive(self):
        self.emit('s9', 'tool_call', 45); self.emit('s9', 'subagent_start', 44, agent='a9'); self.emit('s9', 'tool_call', 3, agent='a9')
        self.assertEqual(self.found(), [])

    def test_silent_agent_is_reported_once_not_also_its_waiting_lead(self):
        self.emit('s10', 'tool_call', 50); self.emit('s10', 'tool_call', 45, agent='a10')
        self.assertEqual([(x['session'], x['agent']) for x in self.found()], [('s10', 'a10')])

    def test_older_silent_agent_does_not_hide_a_silent_lead(self):
        self.emit('s11', 'tool_call', 90, agent='a11'); self.emit('s11', 'tool_call', 45)
        self.assertEqual([x['agent'] for x in self.found()], ['a11', None])

    def test_ended_session_ends_its_agents_also_after_a_resume(self):
        self.emit('s12', 'tool_call', 60, agent='a12'); self.emit('s12', 'session_end', 50)
        self.assertEqual(self.who(), [])
        self.emit('s12', 'session_start', 45)
        self.assertEqual(self.who(), [])

    def test_ended_turn_stays_ended_when_an_older_line_is_imported_later(self):
        self.emit('s13', 'turn_end', 45); self.emit('s13', 'tool_call', 50)
        self.emit('s14', 'tool_call', 45)
        self.assertEqual(self.who(), ['s14'])

    def test_ended_turn_is_newest_by_time_not_by_text_of_another_zone(self):
        # 60 minutes ago written at +01:00 reads like "now" and sorts after 45 minutes ago written at +00:00; the second is the later one.
        self.emit('s16', 'tool_call', 60, zone=1); self.emit('s16', 'turn_end', 45)
        self.emit('s17', 'turn_end', 60, zone=1); self.emit('s17', 'tool_call', 45)
        self.assertEqual(self.who(), ['s17'])

    def test_agent_finished_after_the_lead_line_dates_the_silence_of_the_lead(self):
        self.emit('s15', 'tool_call', 90); self.emit('s15', 'subagent_stop', 40, agent='a15')
        item, = self.found()
        self.assertIsNone(item['agent'])
        self.assertAlmostEqual(dt.datetime.fromisoformat(item['last_at']).timestamp(), clock(-40).timestamp(), delta=60)

    def test_outbox_line_that_is_not_a_record_is_skipped(self):
        self.running()
        pending, = (Path(self.ledger.state_root) / 'claude-observations').rglob('pending.jsonl')
        with pending.open('ab') as stream: stream.write(b'[1]\n{"plan": "P1", "session": "x", "observation": {}}\n')
        self.assertEqual(self.who(now=clock(40)), ['session-1'])

    def test_silent_session_is_on_the_page_last_and_on_the_bell(self):
        self.emit('s2', 'tool_call', 45)
        self.assertEqual(self.page(), [['worker_silent']])
        self.assertEqual(len(self.bells()), 1)
        line = slack_filter.line('worker_silent', 'Sua tai lieu', None, None, clock().isoformat())
        self.assertIn('im lặng', line); self.assertFalse(line.startswith('Tới lượt bạn')); self.assertNotIn('s2', line)

    def test_bell_rings_once_while_the_silence_goes_on(self):
        self.emit('s2', 'tool_call', 45)

        def at(minutes):
            later = clock(minutes)
            with mock.patch.object(tracking, '_now', lambda value=None: later):
                question, = [n['question'] for p in tracking.overview(self.ledger.state_root, comparison=False)['projects'] for t in p['tasks']
                             for n in t['needs_user']]
                return question, [n['key'] for n in self.bells()]
        self.assertEqual(len(self.bells()), 1)
        early, late = at(1), at(31)
        self.assertNotEqual(early[0], late[0])          # the minutes on the page grew
        self.assertEqual(early[1], late[1])             # the key of the bell did not
        self.emit('s2', 'tool_call', 35)                # the session worked and fell silent again: another silence, another key
        self.assertNotEqual(at(1)[1], early[1])

    def test_closed_plan_is_not_reported(self):
        self.emit('s2', 'tool_call', 45)
        self.assertEqual(self.who(), ['s2'])
        with mock.patch('onecrew.v2.ownership.refuse_in_ai_session', lambda *a, **k: None):
            plans.close(self.ledger, 'P1', 'owner', 'dong viec')
        self.assertEqual((self.who(), self.bells(), self.page()), ([], [], [[]]))

    def test_accepted_plan_is_not_reported(self):
        self.project.plan('P2', [milestone()])
        self.emit('s7', 'tool_call', 45, plan='P2')
        self.assertEqual(self.who('P2'), ['s7'])
        self.project.emit('P2', 'plan.accepted', {'revision': 1, 'artifact_sha': '0' * 40, 'by': 'owner', 'reference': 'nghiem thu', 'at': clock().isoformat()})
        self.assertEqual(self.project.state('P2')['status'], 'accepted')
        self.assertEqual((self.who('P2'), self.bells()), ([], []))


def load_tests(loader, tests, pattern):
    """Only the cases written here: the observation fixture's own cases are run by its own module."""
    return unittest.TestSuite(Imlang(name) for name in vars(Imlang) if name.startswith('test_'))
