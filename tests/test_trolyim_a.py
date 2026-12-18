"""TROLYIMA part A: the last words of a session become one `return` line, read only from trusted transcript places."""
import itertools
import json
import os
from pathlib import Path

from tests.test_obs3_observe import Observe

_COUNTER = itertools.count(1)


def _line(text):
    return json.dumps({'type': 'assistant', 'sessionId': 'session-1',
                       'message': {'role': 'assistant', 'content': [{'type': 'text', 'text': text}]}}) + '\n'


def _cost_line():
    return json.dumps({'type': 'cost-state', 'sessionId': 'sessionnine', 'totalCostUSD': 0.5, 'startTime': 1765900000000}) + '\n'


class TroLyImA(Observe):
    def returns(self):
        task = self.project.state('P1')['task_id']
        return [e['payload'] for e in self.ledger.events(task)
                if e['kind'] == 'hook.exchange' and e['payload'].get('direction') == 'return']

    def with_mark(self, mark):
        return [r for r in self.returns() if mark in (r.get('text') or '')]

    def seen(self, mark):
        return any(mark in json.dumps(r, ensure_ascii=False) for r in self.returns())

    def stop_with(self, path):
        self.call('PreToolUse', tool_name='Bash', tool_use_id='tool-%d' % next(_COUNTER), tool_input={'command': 'git status'})
        self.call('Stop', transcript_path=str(path))

    def transcript(self, relative, mark, base=None):
        path = Path(base or os.environ['CLAUDE_CONFIG_DIR']) / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_line('Result: ' + mark), encoding='utf-8')
        return path

    def test_report_is_one_return_line_from_session_to_lead(self):
        """A Stop with last words is one return line, session to lead."""
        self.bind()
        self.call('Stop', last_assistant_message='Result: MARK-A1')
        got = self.with_mark('MARK-A1')
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0]['from']['role'], 'session')
        self.assertEqual(got[0]['to']['role'], 'lead')

    def test_once_identical_stops_are_one_line(self):
        """Identical Stops give one line; other words of the same session give another."""
        self.bind()
        for _ in range(2):
            self.call('Stop', last_assistant_message='Result: MARK-O1')
        self.assertEqual(len(self.with_mark('MARK-O1')), 1)
        self.call('Stop', last_assistant_message='Result: MARK-O2')
        self.assertEqual(len(self.with_mark('MARK-O1')), 1)
        self.assertEqual(len(self.with_mark('MARK-O2')), 1)

    def test_fallback_reads_transcript_path(self):
        """Without last_assistant_message the text comes from transcript_path under <config>/projects."""
        self.bind()
        self.stop_with(self.transcript('projects/p/s.jsonl', 'MARK-F1'))
        self.assertEqual(len(self.with_mark('MARK-F1')), 1)

    def test_mask_hides_email(self):
        """The line is written, with the email masked."""
        self.bind()
        self.call('Stop', last_assistant_message='Result: MARK-M1 nguyen.van@vi-du.example')
        self.assertTrue(self.seen('MARK-M1'))
        self.assertFalse(self.seen('nguyen.van@vi-du.example'))

    def test_outside_config_folder_not_read(self):
        """A transcript outside the Claude folders is ignored (control: a valid one is recorded)."""
        self.bind()
        self.stop_with(self.transcript('projects/p/s.jsonl', 'MARK-OK'))
        self.assertTrue(self.seen('MARK-OK'))
        self.stop_with(self.transcript('x/y.jsonl', 'MARK-OUT', base=os.environ['USERPROFILE'] + '/elsewhere'))
        self.assertFalse(self.seen('MARK-OUT'))

    def test_sibling_of_projects_not_read(self):
        """A file in the config folder but outside projects/ is ignored (control: a valid one is recorded)."""
        self.bind()
        self.stop_with(self.transcript('projects/p/s.jsonl', 'MARK-OK'))
        self.assertTrue(self.seen('MARK-OK'))
        self.stop_with(self.transcript('plugins/x/y.jsonl', 'MARK-SIB'))
        self.assertFalse(self.seen('MARK-SIB'))

    def test_link_not_followed(self):
        """A link or junction under projects/ pointing out is not followed (control: a valid one is recorded)."""
        self.bind()
        self.stop_with(self.transcript('projects/p/s.jsonl', 'MARK-OK'))
        self.assertTrue(self.seen('MARK-OK'))
        far = Path(os.environ['USERPROFILE']) / 'far-away'
        far.mkdir(parents=True, exist_ok=True)
        (far / 'n.jsonl').write_text(_line('Result: MARK-LINK'), encoding='utf-8')
        link = Path(os.environ['CLAUDE_CONFIG_DIR']) / 'projects' / 'p-link'
        try:
            import _winapi
            _winapi.CreateJunction(str(far), str(link))
        except Exception:
            os.symlink(str(far), str(link), target_is_directory=True)
        self.stop_with(link / 'n.jsonl')
        self.assertFalse(self.seen('MARK-LINK'))

    def test_unbound_session_writes_nothing(self):
        """A session never bound to the plan writes nothing (control: the bound session is recorded)."""
        self.bind()
        self.call('Stop', last_assistant_message='Result: MARK-U0')
        self.assertTrue(self.seen('MARK-U0'))
        self.call('Stop', session_id='session-free', last_assistant_message='Result: MARK-U1')
        self.assertFalse(self.seen('MARK-U1'))

    def test_transcript_found_in_default_folder(self):
        """session_transcript.read sees a log under ~/.claude even when CLAUDE_CONFIG_DIR is another account."""
        from onecrew.v2 import session_transcript
        folder = Path(os.environ['USERPROFILE']) / '.claude' / 'projects' / 'p1'
        folder.mkdir(parents=True, exist_ok=True)
        (folder / 'sessionnine.jsonl').write_text(_cost_line(), encoding='utf-8')
        other = Path(os.environ['USERPROFILE']) / 'account-2'
        (other / 'projects').mkdir(parents=True, exist_ok=True)
        os.environ['CLAUDE_CONFIG_DIR'] = str(other)
        self.assertEqual(session_transcript.read('sessionnine', []).note, '')

    def test_duplicate_transcript_is_noted(self):
        """The same session id in two Claude folders is reported in the note."""
        from onecrew.v2 import session_transcript
        for folder in (Path(os.environ['USERPROFILE']) / '.claude', Path(os.environ['USERPROFILE']) / 'account-2'):
            (folder / 'projects' / 'p').mkdir(parents=True, exist_ok=True)
            (folder / 'projects' / 'p' / 'sessionnine.jsonl').write_text(_cost_line(), encoding='utf-8')
        os.environ['CLAUDE_CONFIG_DIR'] = str(Path(os.environ['USERPROFILE']) / 'account-2')
        self.assertNotEqual(session_transcript.read('sessionnine', []).note, '')
