"""GOP38: after the merge of TDCHUNG (the shared door of the exchange records), BONOI (the parts runner) and TRACKING (the Sessions page), the
parts runner writes what it hands over and what comes back through the shared door, on the plan's anchor task, and its child tasks read right on
the tracking page. Reference test (it is copied to tests/test_gop38.py; module `tests.test_gop38`).

Set-up and fake: those of tests/test_bonoi.py (a temporary git project and state root, the fake adapter that runs a Python program instead of
a model, the plan's approval written straight into the temporary ledger). No provider is called, no owner verb is called.
Every A case fails BY ASSERTION on the merge result as it stands (a missing record, a status still 'queued', a title that is the brief); a C case
passes on it and must still pass after the change.

The title rule these cases state: the title the tracking page shows for a part's child task is `<part id> · ` followed by the brief (the page
cuts a title to its first line of words, so the part id leads); the check task is `check · ` followed by its sentence. The whole brief
(after that lead) stays the goal of the task, the assignment the task carries.
"""
import hashlib
import json
import re
import subprocess
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from onecrew.ledger import LedgerError
from onecrew.v2 import executors, plan as plans, tracking, tracking_activity, tracking_sessions
from tests import test_bonoi as bonoi       # the module, not its test class: a class imported by name would be run again here

CHECK, execution = bonoi.CHECK, bonoi.execution

SEP = ' · '
ITEM = re.compile(r'<li\b[^>]*\bdata-chieu="([a-z]+)"[^>]*>(.*?)</li>', re.S)
# a check that only needs a.txt: the second run of the title/status case has a part on c.txt and none on b.txt
CHECK_A = "import pathlib, sys; sys.exit(0 if pathlib.Path('a.txt').read_text().strip() == 'two' else 1)"


def key(session):
    return hashlib.sha256(session.encode()).hexdigest()


def order(tag, **more):
    return dict({'answer': f'TRA-{tag} xong', 'tag': f'GIAO-{tag}'}, **more)


class Gop38(unittest.TestCase):
    # the fixture and the helpers of BONOI's test, borrowed by name so that its test cases are not run again here
    setUp = bonoi.BoNoi.setUp
    git = bonoi.BoNoi.git
    need = bonoi.BoNoi.need
    raw = bonoi.BoNoi.raw
    propose = bonoi.BoNoi.propose
    approved = bonoi.BoNoi.approved
    attempts = bonoi.BoNoi.attempts
    doc = bonoi.BoNoi.doc
    events = bonoi.BoNoi.events
    fake = bonoi.BoNoi.fake

    # ---- helpers -----------------------------------------------------------------------------------------------------------
    def door(self):
        try:
            from onecrew.v2 import exchange
        except ImportError as error:
            self.fail(f'onecrew/v2/exchange.py is missing: {error}')
        return exchange

    def anchor(self):
        with self.ledger.transaction() as conn:
            return plans.derive(self.ledger, conn, 'P1')['task_id']

    def run_parts(self, *parts, check=CHECK):
        """Run the fake adapter's parts on an approved plan P1 and return (result, declaration)."""
        runner, adapters = self.need('onecrew.v2.session_runner'), self.need('onecrew.v2.adapters')
        declaration, session = self.fake()
        with patch.dict(adapters.TABLE, {'fake-credits': session}):
            with self.ledger.transaction() as conn:
                known = plans.derive(self.ledger, conn, 'P1') is not None
            if not known: self.approved(execution(workers='fake-credits'))
            return runner.run(self.ledger, 'P1', self.doc(*parts, check=check)), declaration

    def records(self, task=None):
        """The exchange records (the door's kind) of a task, or of the plan's anchor task, oldest first."""
        exchange = self.door()
        with self.ledger.transaction() as conn:
            return [json.loads(r['payload']) for r in conn.execute('SELECT payload FROM events WHERE task_id=? AND kind=? ORDER BY seq',
                                                                   (task or self.anchor(), exchange.KIND))]

    def child_tasks(self, run):
        """{part (or 'check'): (task id, execution status or None)} of the child tasks of one run."""
        with self.ledger.transaction() as conn:
            rows = conn.execute("SELECT t.id, t.request_key, e.status FROM tasks t LEFT JOIN executions e ON e.task_id=t.id "
                                "WHERE t.request_key LIKE ?", (f'wf:%:parts-{run}-%',)).fetchall()
        found = {}
        for r in rows:
            found[re.search(r'parts-r[0-9a-f]{8}-([a-z][a-z0-9-]*):g1$', r['request_key']).group(1)] = (r['id'], r['status'])
        return found

    def goal_of(self, task_id):
        with self.ledger.transaction() as conn:
            return json.loads(conn.execute('SELECT payload FROM tasks WHERE id=?', (task_id,)).fetchone()['payload'])['goal']

    def activity(self, task_id):
        try:
            return tracking_activity.activity(self.ledger.state_root, task_id)
        except LedgerError as error:
            self.fail(f'the tracking page does not read task {task_id}: {error}')

    # ---- A: new behaviour --------------------------------------------------------------------------------------------------
    def test_part_exchanges_are_written_through_the_shared_door(self):
        exchange = self.door()
        result, declaration = self.run_parts(('p1', ['a.txt'], order('P1', write={'a.txt': 'two\n'})),
                                             ('p2', ['b.txt'], order('P2', write={'b.txt': 'new\n'})))
        run = result['run']
        try:
            writer = exchange.writer_of(declaration)
        except exchange.Refused as error:
            self.fail(f'the door does not accept the adapter\'s declaration: {error}')
        found = [r for r in self.records() if r['session'] == run]
        self.assertEqual(len(found), 4, 'per part one hand-over and one reply on the plan\'s anchor task')
        for part in ('p1', 'p2'):
            mine = [r for r in found if r['keys'] == [f'{run}:{part}']]
            self.assertEqual(sorted(r['direction'] for r in mine), ['delegate', 'return'], part)
            give, back = (next(r for r in mine if r['direction'] == d) for d in ('delegate', 'return'))
            self.assertEqual((give['from']['role'], give['to']['role'], give['to']['id']), ('lead', 'worker', part))
            self.assertEqual((back['from']['role'], back['from']['id'], back['to']['role']), ('worker', part, 'lead'))
            self.assertIn(f'GIAO-{part.upper()}', give['text'])
            self.assertEqual(back['text'], f'TRA-{part.upper()} xong')
            self.assertEqual((back['spent'], back['unit']), (7, declaration.token_unit))
            self.assertEqual((give['spent'], give['unit']), (None, None), 'nothing is spent on a hand-over')
            self.assertEqual({r['source'] for r in mine}, {writer.name})
            self.assertEqual({r['model'] for r in mine}, {'claude-sonnet-5-5'})
            self.assertEqual({r['identity'] for r in mine}, {'declared'})
        self.assertEqual([k for k, _ in self.events() if k == 'parts.exchange'], [], 'the runner no longer writes its own parts.exchange event')
        with self.ledger.transaction() as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM events WHERE kind='parts.exchange'").fetchone()[0], 0, 'none on any task')

    def test_sessions_page_lists_the_run_with_its_parts(self):
        result, _ = self.run_parts(('p1', ['a.txt'], order('P1', write={'a.txt': 'two\n'})),
                                   ('p2', ['b.txt'], order('P2', write={'b.txt': 'new\n'})))
        run = result['run']
        try:
            listed = tracking_sessions._read(self.ledger.state_root, 'P1', self.ledger.project_id)[2]
            html = tracking_sessions.page(self.ledger.state_root, 'P1', self.ledger.project_id, key(run))
        except LedgerError as error:
            self.fail(f'the plan\'s Sessions page does not list or open the run {run}: {error}')
        self.assertIn(run, [r['sid'] for r in listed], 'the run is one of the sessions of the plan')
        html = html.decode('utf-8') if isinstance(html, bytes) else html
        items = [(m.group(1), m.group(2)) for m in ITEM.finditer(html)]
        for part in ('p1', 'p2'):
            give = [body for mark, body in items if mark == 'giao' and f'GIAO-{part.upper()}' in body]
            back = [body for mark, body in items if mark == 'tra' and f'TRA-{part.upper()} xong' in body]
            self.assertEqual((len(give), len(back)), (1, 1), f'{part}: its hand-over and its reply are on the page')
            self.assertIn(part, give[0], 'the hand-over names the part')
            self.assertIn('7 credits', back[0], 'the reply shows what it cost')

    def test_part_task_execution_is_closed_with_its_outcome(self):
        # run 1: p1 ends done, p2 writes a file that is not its own (outside_scope); the check on the merge fails
        first, _ = self.run_parts(('p1', ['a.txt'], order('P1', write={'a.txt': 'two\n'})),
                                  ('p2', ['b.txt'], order('P2', write={'b.txt': 'new\n', 'c.txt': 'not mine\n'})))
        self.assertEqual({p['id']: p['state'] for p in first['parts']}, {'p1': 'done', 'p2': 'outside_scope'})
        self.assertEqual(first['check']['state'], 'failed')
        # run 2 on the same plan: both parts done, the check passes
        second, _ = self.run_parts(('p1', ['a.txt'], order('P1', write={'a.txt': 'two\n'})),
                                   ('p3', ['c.txt'], order('P3', write={'c.txt': 'new\n'})), check=CHECK_A)
        self.assertEqual((second['state'], second['check']['state']), ('done', 'passed'))
        wanted = {first['run']: {'p1': 'completed', 'p2': 'failed', 'check': 'failed'},
                  second['run']: {'p1': 'completed', 'p3': 'completed', 'check': 'completed'}}
        for run, expected in wanted.items():
            tasks = self.child_tasks(run)
            self.assertEqual(set(tasks), set(expected), f'the child tasks of {run}')
            self.assertEqual({name: status for name, (_, status) in tasks.items()}, expected, f'execution status of the tasks of {run}')
            for name, (task_id, status) in tasks.items():
                self.assertNotEqual(status, 'queued', f'{run}/{name} stays queued')
                self.assertEqual(self.activity(task_id)['execution'], expected[name], f'the tracking page of {run}/{name}')

    def test_part_task_is_named_by_its_part(self):
        parts = (('p1', ['a.txt'], order('P1', write={'a.txt': 'two\n'})), ('p2', ['b.txt'], order('P2', write={'b.txt': 'new\n'})))
        result, _ = self.run_parts(*parts)
        briefs = {pid: json.dumps(o) for pid, _, o in parts}
        tasks = self.child_tasks(result['run'])
        for part in ('p1', 'p2', 'check'):
            seen = self.activity(tasks[part][0])
            self.assertTrue(seen['title'].startswith(part + SEP), f'{part}: the title is {seen["title"]!r}, not led by the part id')
            if part != 'check':
                self.assertNotEqual(seen['title'][:len(briefs[part])], briefs[part], 'the title is not the brief\'s first words')
                self.assertEqual(self.goal_of(tasks[part][0]), f'{part}{SEP}{briefs[part]}', f'{part}: the whole brief stays in the goal of its task (its assignment)')
        # the overview lists the same task under the same title
        listed = {t['id']: t['title'] for t in tracking._overview(self.ledger.state_root, project_id=self.ledger.project_id)['untracked']['other_tasks']}
        for part in ('p1', 'p2'):
            self.assertTrue(listed.get(tasks[part][0], '').startswith(part + SEP), f'{part}: the overview lists the task as {listed.get(tasks[part][0])!r}')

    # ---- C: as on the merge result, and still after the change --------------------------------------------------------------
    def test_show_still_gives_brief_answer_and_spent(self):
        runner = self.need('onecrew.v2.session_runner')
        parts = (('p1', ['a.txt'], order('P1', write={'a.txt': 'two\n'})), ('p2', ['b.txt'], order('P2', write={'b.txt': 'new\n'})))
        result, _ = self.run_parts(*parts)
        shown = runner.show(self.ledger, 'P1')
        self.assertEqual([r['run'] for r in shown], [result['run']])
        got = {p['id']: p for p in shown[0]['parts']}
        for (pid, _files, o), done in zip(parts, result['parts']):
            self.assertEqual((got[pid]['brief'], got[pid]['answer']), (json.dumps(o), f'TRA-{pid.upper()} xong'), pid)
            self.assertEqual((got[pid]['spent'], got[pid]['unit'], got[pid]['state'], got[pid]['attempt'], got[pid]['attempt_status']),
                             (7, 'credits', 'done', done['attempt'], 'settled'), pid)

    def test_show_gives_the_attempt_of_an_open_part(self):
        # a run that was cut short: the part was handed over (the record names its attempt) and no parts.part_finished row was written
        runner, exchange = self.need('onecrew.v2.session_runner'), self.door()
        result, declaration = self.run_parts(('p1', ['a.txt'], order('P1', write={'a.txt': 'two\n'})))
        known = result['parts'][0]['attempt']
        root, run = self.anchor(), 'r0badcafe'
        with self.ledger.transaction(write=True) as conn:
            plans.emit(self.ledger, conn, root, 'parts.started', {'run': run, 'plan': 'P1', 'base': result['base'], 'adapter': 'fake-credits',
                                                                  'parts': [{'id': 'p9', 'files': ['c.txt']}]})
        exchange.record(self.ledger, root, exchange.writer_of(declaration), dict(
            session=run, direction='delegate', keys=[f'{run}:p9'], text='GIAO-P9', model='claude-sonnet-5-5', identity='declared',
            host={'attempt': known}, once=['p9', 'delegate', 'sent'], **{'from': {'role': 'lead'}, 'to': {'role': 'worker', 'id': 'p9', 'name': 'p9'}}))
        shown = {r['run']: r for r in runner.show(self.ledger, 'P1')}
        part = shown[run]['parts'][0]
        self.assertEqual((part['id'], part['state'], part['brief'], part['attempt'], part['attempt_status']), ('p9', 'open', 'GIAO-P9', known, 'settled'))

    def test_recover_closes_the_task_of_an_interrupted_part(self):
        # the lead's process dies while a part runs: its attempt stays open and its task is not closed; `recover` settles the attempt, and the task
        # of a part that has no result is closed as failed
        runner, adapters = self.need('onecrew.v2.session_runner'), self.need('onecrew.v2.adapters')
        process_core = self.need('onecrew.process_core')
        declaration, session = self.fake()
        with patch.dict(adapters.TABLE, {'fake-credits': session}):
            self.approved(execution(workers='fake-credits'))
        pid_file = self.base / 'grandchild.pid'
        doc = self.doc(('p1', ['a.txt'], {'write': {'a.txt': 'two\n'}, 'child_pid_file': str(pid_file), 'sleep': 600}), minutes=5)
        script = self.base / 'controller.py'
        script.write_text(
            'import json, sys\n'
            f'sys.path.insert(0, {str(Path(executors.__file__).resolve().parents[2])!r})\n'
            'from onecrew.ledger import Ledger\n'
            'from onecrew import process_core\n'
            'from onecrew.v2 import adapters, executors, session_runner\n'
            f'FAKE = {bonoi.FAKE!r}\n'
            "declaration = executors.Declaration('fake-credits', 'session', ('open_unattended',), (), features=('unattended', 'observe_events', 'token_report'), token_unit='credits')\n"
            'class FakeSession(executors.Executor):\n'
            '    def __init__(self): self.declaration = declaration\n'
            "    def open_unattended(self, spec): return {'argv': [process_core.native_python(), '-c', FAKE], 'parse': json.loads}\n"
            "adapters.TABLE['fake-credits'] = FakeSession()\n"
            f'session_runner.run(Ledger({str(self.root)!r}, {str(self.ledger.state_root)!r}), "P1", {doc!r})\n', encoding='utf-8')
        controller = subprocess.Popen([process_core.native_python(), '-B', str(script)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(lambda: controller.poll() is None and controller.kill())
        for _ in range(300):
            if pid_file.exists() and pid_file.read_text().strip(): break
            time.sleep(0.1)
        grandchild = int(pid_file.read_text())
        controller.kill()
        controller.wait(timeout=30)
        for _ in range(50):
            if process_core.exists(grandchild) == 'dead': break
            time.sleep(0.1)
        self.assertEqual(process_core.exists(grandchild), 'dead')
        run = re.search(r'parts-(r[0-9a-f]{8})-', next(r[0] for r in self.attempts() if r[0].startswith('wf:'))).group(1)
        task, before = self.child_tasks(run)['p1']
        self.assertNotIn(before, ('completed', 'failed'), 'an open attempt leaves its task for `recover`')
        with patch.dict(adapters.TABLE, {'fake-credits': session}):
            settled = runner.recover(self.ledger, 'P1')
        self.assertEqual((settled['open'], [p['state'] for r in settled['runs'] for p in r['parts']]), (0, ['settled']))
        self.assertEqual(self.child_tasks(run)['p1'][1], 'failed')
        self.assertEqual(self.activity(task)['execution'], 'failed', 'the tracking page of the interrupted part')

    def test_claude_code_declaration_is_accepted_by_the_door(self):
        exchange, adapters = self.door(), self.need('onecrew.v2.adapters')
        declaration = executors.declaration_of(adapters.TABLE['claude-code'])
        try:
            writer = exchange.writer_of(declaration)
            record = exchange.prepare(writer, {'session': 'r00000000', 'direction': 'return', 'from': {'role': 'worker', 'id': 'p1', 'name': 'p1'},
                                               'to': {'role': 'lead'}, 'keys': ['r00000000:p1'], 'text': 'done', 'model': 'claude-sonnet-5-5',
                                               'identity': 'declared', 'spent': 0.5, 'unit': declaration.token_unit})
        except exchange.Refused as error:
            self.fail(f'the door refuses the claude-code adapter: {error.code}: {error}')
        self.assertEqual((writer.name, writer.token_unit, record['spent'], record['unit']), ('claude-code', 'usd', 0.5, 'usd'))


if __name__ == '__main__':
    unittest.main()
