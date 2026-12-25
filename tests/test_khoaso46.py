"""KHOASO46, on a throw-away ledger. Owner verbs are skipped in an AI session."""
import contextlib
import io
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from onecrew import ledger as ledgers, process_core
from onecrew.ledger import Ledger, LedgerError
from onecrew.v2 import active_plan, contract as contracts, hook_cli, owner_results, ownership, plan as plans, report, verdict
from onecrew.v2.verifiers import command

AUTHOR = 'claude-opus-5-6'
SAID = 'throw-away ledger'
HOLDS = ('BEGIN', 'BEGIN EXCLUSIVE')


def contract(number=0):
    def milestone(mid, **extra):
        config = dict({'argv': [sys.executable, '-c', 'print(1)']}, **extra)
        return {'id': mid, 'title': 'Milestone ' + mid, 'covers': ['O1'], 'verifier': {'type': 'command', 'config': config}}
    return {'schema_version': 2, 'title': f'Sample {number}', 'size': 'S',
            'understanding': {'restated_goal': 'Do the sample and prove it.', 'target': {'repo': '.', 'ref': 'HEAD', 'paths': ['a.txt']},
                              'assumptions': [], 'confidence': 'high', 'unknowns': []},
            'preconditions': [{'id': 'P1', 'check': 'path_exists', 'args': {'path': 'a.txt'}, 'why': 'the file to work on is there'}],
            'output': ['The sample exists'], 'scope': {'owned': ['a.txt']}, 'non_goals': ['Nothing else'],
            'items': [{'id': 'I1', 'title': 'Do it', 'tier': 'must', 'milestone': 'M1'}],
            'milestones': [milestone('M1', inputs=['a.txt']), milestone('M2')], 'budget': {'max_calls': 100, 'time': 120},
            'attention': {'questions': 1}, 'profile_version': None}


class Faults:

    def __init__(self):
        self.point, self.kind = None, None

    @contextlib.contextmanager
    def at(self, point, kind):
        faults, real = self, sqlite3.connect

        def locked():
            raise sqlite3.OperationalError('database is locked')

        class Faulty(sqlite3.Connection):
            dirty = False

            def execute(self, sql, params=()):
                word = sql.split(None, 1)[0].upper()
                mine = word == 'INSERT' and not isinstance(params, dict) and faults.kind in [p for p in params if isinstance(p, str)]
                if ((faults.point == 'begin' and word == 'BEGIN') or (faults.point == 'read' and word == 'SELECT')
                        or (faults.point == 'write' and mine) or (faults.point == 'commit' and word == 'COMMIT' and self.dirty)):
                    locked()
                self.dirty = self.dirty or mine
                return super().execute(sql, params)

            def commit(self):
                if faults.point == 'commit' and self.dirty: locked()
                super().commit()

        self.point, self.kind = point, kind
        try:
            with patch.object(sqlite3, 'connect', lambda *a, **k: real(*a, factory=Faulty, **k)):
                yield
        finally:
            self.point = None


class Base(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / 'project'; self.root.mkdir()
        self.git('init', '-q'); self.git('config', 'user.name', 'T'); self.git('config', 'user.email', 't@localhost')
        (self.root / 'a.txt').write_text('one\n'); self.git('add', '.'); self.git('commit', '-q', '-m', 'base')
        env = patch.dict(os.environ, {'ONECREW_LEDGER_BUSY_SECONDS': '1'}); env.start(); self.addCleanup(env.stop)
        self.ledger = Ledger(self.root, self.base / 'state')
        self.quiet(plans.propose, self.ledger, 'P1', contract(), AUTHOR)

    def git(self, *args):
        subprocess.run(['git', '-C', str(self.root), *args], check=True, capture_output=True)

    def quiet(self, call, *args, **kwargs):
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            return call(*args, **kwargs)

    def outcome(self, call, *args, **kwargs):
        try:
            self.quiet(call, *args, **kwargs)
            return ''
        except Exception as error:
            return f'{type(error).__name__}: {error}'

    def state(self, name='P1'):
        with self.ledger.transaction() as conn:
            return plans.anchor_events(self.ledger, conn, name)

    def count(self, kind=None):
        conn = sqlite3.connect(self.ledger.path)
        try:
            return conn.execute('SELECT COUNT(*) FROM events' + (' WHERE kind=?' if kind else ''), (kind,) if kind else ()).fetchone()[0]
        finally:
            conn.close()

    @contextlib.contextmanager
    def held(self, how):
        other = sqlite3.connect(self.ledger.path, timeout=0, isolation_level=None)
        try:
            other.execute(how)
            other.execute('SELECT COUNT(*) FROM events').fetchone()
            yield
        finally:
            other.close()

    def amend(self, number, name='P1'):
        return plans.amend(self.ledger, name, contract(number), 'reworded', AUTHOR)

    def advise(self):
        state = self.state()
        with self.ledger.transaction(write=True) as conn:
            plans.emit(self.ledger, conn, state['task_id'], 'plan.advised',
                       {'plan': 'P1', 'revision': state['latest'], 'sha': state['revisions'][state['latest']]['sha'],
                        'usable': True, 'answers': [], 'gaps': [], 'receipt': None})

    def hook_plan(self, **fields):
        return {'plan': 'P1', 'anchor': 'P1', 'revision': 1, 'project': str(self.root), 'state_root': str(self.ledger.state_root),
                'status': 'approved', 'mode': 'enforce', **fields}

    @contextlib.contextmanager
    def stopping(self, plan):
        with patch.object(hook_cli, 'governing', lambda *a: (dict(plan), self.root, None, None)), \
                patch.object(hook_cli, 'read_stdin', lambda: ({'session_id': 'session-k', 'hook_event_name': 'Stop'}, None)):
            yield

    def other(self):
        state = self.state()
        with self.ledger.transaction(write=True) as conn:
            plans.emit(self.ledger, conn, state['task_id'], 'attention.exceeded', {'plan': 'P1'})

    def revision_file(self, revision, name='P1'):
        return contracts.revision_path(self.ledger, self.state(name)['selector'], revision)

    def title(self, revision, name='P1'):
        return contracts.read_revision(self.ledger, self.state(name)['selector'], revision)[0]['title']


class TestBusyLedger(Base):
    def test_only_a_lock_at_begin_is_a_ledger_error_and_nothing_is_left(self):
        task = self.state()['task_id']

        def write():
            with self.ledger.transaction(write=True) as conn:
                self.ledger._event(conn, task, 'test.ping', {})

        def read():
            with self.ledger.transaction() as conn:
                conn.execute('SELECT COUNT(*) FROM events').fetchone()

        # held by a reader: the write fails at COMMIT. Another writer: at BEGIN. Held alone: at the first statement, before BEGIN
        for how, call, at_begin in (('BEGIN', write, False), ('BEGIN IMMEDIATE', write, True), ('BEGIN EXCLUSIVE', write, False),
                                    ('BEGIN EXCLUSIVE', read, False)):
            with self.held(how):
                try:
                    call(); error = None
                except Exception as caught:
                    error = caught
            self.assertIsInstance(error, sqlite3.OperationalError)
            self.assertEqual(isinstance(error, LedgerError), at_begin, (how, call.__name__, error))
            self.assertIn('ledger_busy', str(error))
            self.assertIn('nothing was written', str(error))
        self.assertEqual(self.count('test.ping'), 0)

    def test_amend_twice_on_a_held_ledger_then_the_third_succeeds(self):
        """24/12 13:18: a failed COMMIT left v2.json and blocked every later amend."""
        path, leftovers = self.revision_file(2), []
        for number, how in enumerate(HOLDS, 1):
            with self.held(how):
                said = self.outcome(self.amend, number)
            self.assertIn('ledger_busy', said)
            if path.exists(): leftovers.append(path.read_bytes())
        self.assertEqual(self.count('plan.amended'), 0)
        self.assertEqual(self.outcome(self.amend, 3), '')
        self.assertEqual((self.state()['latest'], self.title(2)), (2, 'Sample 3'))
        kept = [p.read_bytes() for p in path.parent.iterdir() if '.bo-' in p.name]
        self.assertTrue(leftovers)
        self.assertTrue(all(body in kept for body in leftovers))

    def test_a_recorded_revision_is_never_replaced(self):
        first = self.revision_file(1); was = first.read_bytes()
        self.assertEqual(self.outcome(self.amend, 1), '')
        self.assertIn('already exists', self.outcome(plans.propose, self.ledger, 'P1', contract(9), AUTHOR))
        selector, other = self.state()['selector'], contracts.validate(contract(9))
        with self.assertRaises(FileExistsError):
            contracts.write_revision(self.ledger, selector, 1, other)

        def with_the_ledger():
            with self.ledger.transaction(write=True) as conn:
                contracts.write_revision(self.ledger, selector, 1, other, conn=conn)

        self.assertIn('already recorded', self.outcome(with_the_ledger))
        self.assertEqual([p.name for p in first.parent.iterdir() if '.bo-' in p.name], [])
        self.assertEqual(first.read_bytes(), was)

    def test_fault_matrix_of_amend_and_propose(self):
        faults, number = Faults(), 10
        for verb, kind in (('amend', 'plan.amended'), ('propose', 'plan.proposed')):
            for point in ('begin', 'read', 'write', 'commit'):
                number += 1
                name = 'P1' if verb == 'amend' else f'N{number}'
                go = ((lambda: self.amend(number)) if verb == 'amend'
                      else (lambda: plans.propose(self.ledger, name, contract(number), AUTHOR)))
                before = self.count(kind)
                with faults.at(point, kind):
                    said = self.outcome(go)
                self.assertIn('ledger_busy', said, (verb, point))
                self.assertEqual(self.count(kind), before, (verb, point))
                number += 1
                self.assertEqual(self.outcome(go), '', (verb, point))
                self.assertEqual(self.count(kind), before + 1, (verb, point))

    def test_a_leftover_that_cannot_be_renamed_writes_nothing(self):
        with Faults().at('commit', 'plan.amended'):
            self.assertIn('ledger_busy', self.outcome(self.amend, 1))

        def held(*args, **kwargs):
            raise PermissionError(13, 'the file is held')

        with patch.object(os, 'rename', held):
            said = self.outcome(self.amend, 2)
        self.assertIn('nothing was written', said)
        self.assertEqual(self.count('plan.amended'), 0)
        self.assertEqual(self.outcome(self.amend, 3), '')
        self.assertEqual(self.title(2), 'Sample 3')

    def test_verdict_run_and_record_say_ledger_busy(self):
        tree = command.artifact_sha(self.root)
        calls = (lambda: verdict.run(self.ledger, 'P1', 'M1'),
                 lambda: verdict.record(self.ledger, 'P1', 'M1', 'fail', 'claude', 'a' * 64, tree))
        for call in calls:
            for how in HOLDS:
                before = self.count()
                with self.held(how):
                    said = self.outcome(call)
                if said and 'ledger_busy' not in said and how == 'BEGIN':
                    self.assertIn('proposed', said)                 # nothing to write yet: the plan's refusal, as before
                else:
                    self.assertIn('ledger_busy', said, how)
                self.assertEqual(self.count(), before)

    def test_hook_owner_results_and_expired_export(self):
        os.environ['ONECREW_LEDGER_BUSY_SECONDS'] = '9'
        task = self.state()['task_id']
        owner_results.follow(self.ledger, 'P1', 1, 'claude', 'session-k')
        document = {'anchor': 'plan-ns:x', 'anchor_task': task, 'revision': 1, 'project': str(self.root),
                    'state_root': str(self.ledger.state_root), 'plan_sha': '0' * 64}
        event = {'session_id': 'session-k', 'hook_event_name': 'PreToolUse', 'tool_name': 'Bash', 'tool_use_id': 't1',
                 'tool_input': {'command': 'ls'}}
        store = next((self.ledger.state_root / 'notifications' / 'owner-results').rglob('*.json'))
        was, err = store.read_bytes(), io.StringIO()
        with patch.object(hook_cli, 'state_copy', lambda *a, **k: self.base / 'x.json'), \
                patch.object(hook_cli, 'load_plan', lambda *a, **k: (dict(document), None)), self.held('BEGIN EXCLUSIVE'):
            started = time.monotonic()
            try:
                with contextlib.redirect_stderr(err):
                    owner_results.hook(document, self.root, event, lambda text: None)
                raised = ''
            except Exception as error:
                raised = f'{type(error).__name__}: {error}'
            self.assertEqual(raised, '')
            self.assertIn('ledger_busy', err.getvalue())
            self.assertLess(time.monotonic() - started, 8)
            err, started = io.StringIO(), time.monotonic()
            with contextlib.redirect_stderr(err):
                released = active_plan.finished(document, self.root, self.ledger.state_root)
            self.assertFalse(released)
            self.assertIn('ledger_busy', err.getvalue())
            self.assertLess(time.monotonic() - started, 8)
        self.assertEqual(store.read_bytes(), was)      # the notice is still due: cursor and batches unchanged


    def test_one_stop_call_spends_one_waiting_budget(self):
        plan = self.hook_plan(capabilities=['sequential-engine'], waiting={},
                              milestones=[{'id': 'M1', 'title': 'Milestone M1', 'state': 'pending', 'runs': 0}])
        os.environ['ONECREW_LEDGER_BUSY_SECONDS'] = '30'
        out, err = io.StringIO(), io.StringIO()
        with self.stopping(plan), patch.object(hook_cli, 'session_mark', lambda *a: self.root / 'a.txt'), self.held('BEGIN EXCLUSIVE'):
            started = time.monotonic()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = hook_cli.main(['--project', str(self.root), '--state-root', str(self.ledger.state_root), 'hook', 'stop'])
            took = time.monotonic() - started
        for said in ('the plan file is used as it is', 'running checks not read', 'engine state not read'):
            self.assertIn(said, err.getvalue())
        self.assertIn('"block"', out.getvalue())
        self.assertEqual(code, 0)
        self.assertLess(took, 10)


    def test_a_reader_outside_a_hook_waits_as_before(self):
        err = io.StringIO()
        with self.held('BEGIN EXCLUSIVE'):
            started = time.monotonic()
            with contextlib.redirect_stderr(err), self.assertRaises(sqlite3.OperationalError) as caught:
                with report._Reader(self.ledger.state_root).transaction() as conn:
                    conn.execute('SELECT COUNT(*) FROM events').fetchone()
            took = time.monotonic() - started
        self.assertNotIsInstance(caught.exception, LedgerError)
        self.assertEqual(err.getvalue(), '')
        self.assertGreater(took, 9)


class TestStopOnABusyLedger(Base):

    def stop(self, status='approved', mode='enforce', held=True, counts=None, milestone='passed', worked=True):
        """-> (blocked, rules recorded)."""
        plan = self.hook_plan(status=status, mode=mode, milestones=[{'id': 'M1', 'title': 'Milestone M1', 'state': milestone}])
        out, rules, counts = io.StringIO(), [], {} if counts is None else counts

        def session_state(project, session, update=None):
            counts.update(update or {})
            return counts

        with self.stopping(plan), \
                patch.object(hook_cli, 'record', lambda root, plan, kind, tool, detail, rule, **more: rules.append(rule)), \
                patch.object(hook_cli, 'session_state', session_state), \
                patch.object(hook_cli, 'session_mark', lambda *a: self.root / ('a.txt' if worked else 'never')), \
                (self.held('BEGIN EXCLUSIVE') if held else contextlib.nullcontext()):
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                hook_cli.main(['hook', 'stop'])
        return '"block"' in out.getvalue(), rules

    def test_a_busy_ledger_holds_as_many_times_as_a_pending_milestone(self):
        usual = [True] * hook_cli.STOP_BLOCK_CAP + [False]
        for how in ({}, {'held': False, 'milestone': 'pending'}):
            counts = {}
            self.assertEqual([self.stop(counts=counts, **how)[0] for _ in usual], usual, how)

    def test_a_session_that_never_worked_on_the_plan_is_let_go(self):
        self.assertEqual(self.stop(worked=False), (False, []))

    def test_accepted_closed_log_mode_and_a_readable_ledger_are_let_go(self):
        self.assertEqual(self.stop(status='accepted'), (False, []))
        self.assertEqual(self.stop(status='closed'), (False, []))
        self.assertEqual(self.stop(held=False), (False, []))
        self.assertEqual(self.stop(mode='log'), (False, ['stop_ledger_busy']))


class TestObserverOnABusyLedger(Base):
    """The observer's Stop has 10 seconds: its ledger waits share the hook's budget, and a busy ledger leaves the outbox."""
    def test_the_waits_of_an_observer_call_are_cut_to_the_hook_budget(self):
        from onecrew.v2 import session_observe
        seen = []
        with patch.object(session_observe, 'accepted', return_value=True), \
                patch.object(hook_cli, 'read_stdin', return_value=({}, False)), \
                patch.object(session_observe, 'observe', lambda event, key: seen.append(ledgers.hook_wait(30.0))):
            self.assertEqual(hook_cli.main(['hook', 'observe', '--install-key', 'k']), 0)
        self.assertEqual(len(seen), 1)
        self.assertLessEqual(seen[0], ledgers.HOOK_WAIT)
        self.assertEqual(ledgers.hook_wait(30.0), 30.0)

    def test_a_busy_flush_leaves_the_outbox_for_the_next_call(self):
        from onecrew.v2 import session_observe
        folder = self.root.parent / 'outbox'
        folder.mkdir()
        line = b'{"kid":"x"}\n'
        (folder / 'pending.jsonl').write_bytes(line)
        with patch.object(session_observe, 'accepted', return_value='k'), \
                patch.object(session_observe, 'registered_keys', return_value={}), \
                patch.object(session_observe, '_outbox', return_value=folder):
            with self.held('BEGIN IMMEDIATE'), ledgers.hook_waits(), self.assertRaises(sqlite3.OperationalError):
                session_observe.flush(self.ledger, 'key')                   # no dedup index yet: nothing is moved
            self.assertEqual((folder / 'pending.jsonl').read_bytes(), line)
            self.assertTrue(session_observe._spool_index(self.ledger, time.monotonic() + 5))
            with self.held('BEGIN IMMEDIATE'), ledgers.hook_waits(), self.assertRaises(sqlite3.OperationalError):
                session_observe.flush(self.ledger, 'key')                   # the chunk's write is refused after the rename
        self.assertEqual([p.read_bytes() for p in folder.glob('*.batch')], [line])


class TestBusyIsNotAnAnswer(Base):
    """A handler of LedgerError must not read a busy ledger as an answer of the ledger."""
    BUSY = getattr(ledgers, 'LedgerBusy', sqlite3.OperationalError)

    def test_a_release_says_busy_not_that_the_run_is_not_held(self):
        waiting = [{'run_id': 'r1', 'revision': 1, 'milestone': 'M1'}]
        with patch.object(verdict.plans, 'anchor_events', return_value={'task_id': 'none'}), \
                patch.object(verdict, 'runs_to_hold', return_value=waiting), \
                patch.object(verdict, 'reconcile', side_effect=self.BUSY('ledger_busy')):
            with self.assertRaises(self.BUSY):
                verdict.release_run(self.ledger, 'sample', 'r1', 'checked')

    def test_a_reused_pass_is_not_dropped_when_the_ledger_is_busy(self):
        from onecrew.v2 import engine, review_dispatch
        milestone = {'id': 'M1', 'verifier': {'type': 'command', 'config': {}}}
        with patch.object(review_dispatch, 'prior_pass', return_value={'door': 'candidate', 'proof': 'p'}), \
                patch.object(engine, 'root_ready', return_value=True), \
                patch.object(engine, 'handoff_evidence', side_effect=self.BUSY('ledger_busy')), \
                patch.object(verdict.Snapshots, 'read_blob', return_value=b'{}'):
            with self.assertRaises(self.BUSY):
                verdict._reuse_candidate_pass(self.ledger, {'task_id': 'none', 'selector': 'sample'}, 1, 'sha', {}, milestone,
                                              self.root, ('request', 'tree'), None, None)


class TestStopOfAProcessTreeOnAHeldLedger(Base):
    """A lock at COMMIT is waited for once and records nothing more; a lock at BEGIN goes the way it always went."""
    def supervisor(self):
        """A Supervisor whose attempt writes are real writes of the throw-away ledger; `waits` holds the reason of each."""
        ledger, waits, task = self.ledger, [], self.state()['task_id']
        token = json.dumps({'worker': {}, 'supervisor': {}, 'job_name': 'j', 'job_contained': True, 'session': 1})

        class Control:
            def attempt(self, _):
                return {'status': 'running', 'identity': token, 'generation': 1, 'result': None}

            def unknown(self, _, reason):
                waits.append(reason)
                with ledger.transaction(write=True) as conn:
                    ledger._event(conn, task, 'test.unknown', {})

        class Job:
            closed = stopped = False

            def counts(self):
                return SimpleNamespace(active=1, total=1)

            def contains(self, _):
                return True

            def members(self):
                return []

            def stop(self, _):
                self.stopped = True

            def close(self):
                self.closed = True

        Control.ledger = ledger
        return process_core.Supervisor(Control()), Job(), waits

    def stopped(self, path, how):
        supervisor, job, waits = self.supervisor()
        row = supervisor.control.attempt('a1')
        due = {'due': True, 'trigger': 'stop_requested', 'since': 'then', 'grace_seconds': 1}
        with patch.object(supervisor, 'escalation', return_value=due), patch.object(process_core.Job, 'open', return_value=job), \
                patch.object(process_core, 'probe', return_value='dead'), patch.object(process_core, 'owns_job', return_value=True), \
                self.held(how), self.assertRaises(sqlite3.OperationalError):
            if path == 'terminate':
                supervisor.terminate('a1')
            else:
                supervisor._reconcile_job('a1', row, json.loads(row['identity']), 'dead')
        self.assertEqual((job.stopped, job.closed), (False, True))
        self.assertEqual(self.count('test.unknown'), 0)
        return waits

    def test_a_lock_at_commit_is_one_wait_and_no_unconfirmed_line(self):
        for path in ('terminate', 'reconcile'):
            waits = self.stopped(path, 'BEGIN')
            self.assertEqual(len(waits), 1, (path, waits))
            self.assertNotIn('unconfirmed', waits[0])

    def test_a_lock_at_begin_is_handled_as_before(self):
        for path in ('terminate', 'reconcile'):
            waits = self.stopped(path, 'BEGIN IMMEDIATE')
            self.assertEqual(len(waits), 2, (path, waits))
            self.assertIn('unconfirmed', waits[1])


class TestRouterOnAHeldLedger(Base):
    """The command prints the ledger_busy line where a lock at COMMIT would otherwise come out as a traceback."""
    def test_a_lock_at_commit_is_printed_as_the_error_of_the_command(self):
        from onecrew.v2 import cli, findings

        def commit(args):
            with self.ledger.transaction(write=True) as conn:
                self.ledger._event(conn, self.state()['task_id'], 'test.ping', {})

        out = io.StringIO()
        with patch.object(findings, 'main', commit), self.held('BEGIN'), contextlib.redirect_stdout(out):
            code = self.outcome_code(cli.route, ['findings', 'list'], 0)
        self.assertEqual(code, 2, out.getvalue())
        said = json.loads(out.getvalue())
        self.assertEqual((said['type'], self.count('test.ping')), ('LedgerBusy', 0))
        self.assertIn('ledger_busy', said['error'])

    def test_a_hook_event_keeps_its_own_exit(self):
        from onecrew.v2 import cli, hook_cli

        def busy(args):
            raise ledgers.LedgerBusy('ledger_busy')

        with patch.object(hook_cli, 'main', busy), self.assertRaises(ledgers.LedgerBusy):
            cli.route(['hook', 'check'], 0)

    def outcome_code(self, call, *args):
        try:
            return call(*args)
        except Exception as error:
            return f'{type(error).__name__}: {error}'


class TestJudgedWrite(Base):

    def drive(self, changes):
        self.assertTrue(hasattr(plans, 'judged_write'), 'the tree is still judged while the ledger is locked')
        seen, written = [], []

        def judge(state):
            seen.append(state['latest'])
            other = threading.Thread(target=lambda: (self.advise() if len(seen) <= changes else None))
            other.start(); other.join()
            return len(seen)

        def write(conn, state, judged):
            written.append(judged)
            return judged

        said = self.outcome(plans.judged_write, self.ledger, 'P1', 'Recording', judge, write)
        return said, len(seen), written

    def approval(self, change, times):
        """The write transaction of approve itself (no owner verb). `change` runs during the first `times` judgements."""
        self.assertTrue(hasattr(plans, '_approval_write'), 'approve cannot tell advice from other changes')
        first, runs = self.state(), []

        def judge(advice):
            runs.append(1)
            if len(runs) <= times: change()

        def write():
            with plans._approval_write(self.ledger, 'P1', 1, first, None, judge(None), judge):
                pass

        return self.outcome(write), len(runs)

    def test_approve_judges_again_for_advice_alone(self):
        self.assertEqual(self.approval(self.advise, 1), ('', 2))
        said, runs = self.approval(self.advise, 99)
        self.assertIn('new advice', said)
        self.assertEqual(runs, 3)

    def test_approve_refuses_advice_that_comes_with_another_change(self):
        said, runs = self.approval(lambda: (self.advise(), self.other()), 1)
        self.assertIn('plan changed', said)
        self.assertEqual(runs, 1)

    def test_quiet_plan_is_judged_once(self):
        self.assertEqual(self.drive(0), ('', 1, [1]))

    def test_one_change_is_judged_again_and_written_once(self):
        self.assertEqual(self.drive(1), ('', 2, [2]))

    def test_a_plan_that_keeps_changing_is_refused_after_three(self):
        said, judged, written = self.drive(99)
        self.assertIn('nothing was recorded', said)
        self.assertEqual((judged, written), (3, []))


class TestOwnerVerbs(Base):

    def setUp(self):
        super().setUp()
        if ownership.in_ai_session():
            self.skipTest('owner verbs: verdict only')

    def approve(self):
        return plans.approve(self.ledger, 'P1', 'owner', SAID)

    def run_both(self):
        self.quiet(self.approve)
        self.quiet(verdict.run, self.ledger, 'P1', 'M1')
        self.quiet(verdict.run, self.ledger, 'P1', 'M2')

    def tree(self):
        return verdict.artifact(self.ledger, 'P1')['artifact_sha']

    def accept(self, tree=None):
        return plans.accept(self.ledger, 'P1', 'owner', SAID, tree or self.tree())

    def race(self, kind, changes, change, call):
        """`change` runs after a judgement (of verdict.record for a verdict), `changes` times. -> (error, events added, judgements)."""
        real_views, real_emit, real_record = plans.milestone_views, plans.emit, verdict.record
        seen = {'views': 0, 'armed': kind != 'verdict.recorded'}

        def record(*args, **kwargs):
            seen['armed'] = True
            try:
                return real_record(*args, **kwargs)
            finally:
                seen['armed'] = False

        def views(contract_, state, revision, ledger=None, *args, **kwargs):
            out = real_views(contract_, state, revision, ledger, *args, **kwargs)
            if seen['armed'] and ledger is not None:
                seen['views'] += 1
                if seen['views'] <= changes:
                    seen['armed'] = False
                    try:
                        self.quiet(change)
                    finally:
                        seen['armed'] = True
            return out

        def emit(ledger, conn, task, what, payload, *args, **kwargs):
            if what == kind: seen['armed'] = False
            return real_emit(ledger, conn, task, what, payload, *args, **kwargs)

        before = self.count(kind)
        with patch.object(plans, 'milestone_views', views), patch.object(plans, 'emit', emit), patch.object(verdict, 'record', record):
            said = self.outcome(call)
        return said, self.count(kind) - before, seen['views']

    def test_approve_with_advice_in_between(self):
        from onecrew.v2 import step0
        real = step0.evaluate

        def racing(times, change):
            runs = []

            def evaluate(*args, **kwargs):
                out = real(*args, **kwargs)
                runs.append(1)
                if len(runs) <= times: self.quiet(change)
                return out

            with patch.object(step0, 'evaluate', evaluate):
                said = self.outcome(self.approve)
            return said, len(runs), self.count('plan.approved')

        said, runs, approvals = racing(1, lambda: self.amend(5))
        self.assertIn('changed', said)
        self.assertEqual(approvals, 0)
        said, runs, approvals = racing(1, lambda: (self.advise(), self.other()))
        self.assertIn('changed', said)
        self.assertEqual((runs, approvals), (1, 0))
        said, runs, approvals = racing(99, self.advise)
        self.assertIn('changed', said)
        self.assertEqual((runs, approvals), (3, 0))
        said, runs, approvals = racing(1, self.advise)
        self.assertEqual((said, runs, approvals), ('', 2, 1))

    def test_verdict_run_when_the_plan_changes_while_judged(self):
        self.quiet(self.approve)
        said, added, judged = self.race('verdict.recorded', 1, self.advise, lambda: verdict.run(self.ledger, 'P1', 'M1'))
        self.assertEqual((said, added, judged), ('', 1, 2))
        said, added, judged = self.race('verdict.recorded', 99, self.advise, lambda: verdict.run(self.ledger, 'P1', 'M2'))
        self.assertIn('nothing was recorded', said)
        self.assertEqual((added, judged), (0, 3))

    def test_accept_when_the_plan_changes_while_judged(self):
        self.run_both()
        tree = self.tree()
        accept = lambda: self.accept(tree)
        said, added, judged = self.race('plan.accepted', 99, self.advise, accept)
        self.assertIn('nothing was recorded', said)
        self.assertEqual((added, judged), (0, 3))
        said, added, judged = self.race('plan.accepted', 1, self.advise, accept)
        self.assertEqual((said, added, judged), ('', 1, 2))

    def test_accept_when_the_contract_is_amended_while_judged(self):
        self.run_both()
        tree = self.tree()
        said, added, _ = self.race('plan.accepted', 1, lambda: self.amend(6), lambda: self.accept(tree))
        self.assertIn('Cannot accept', said)
        self.assertEqual((added, self.state()['latest']), (0, 2))

    def test_approve_and_accept_on_a_held_ledger(self):
        for how in HOLDS:
            with self.held(how):
                self.assertIn('ledger_busy', self.outcome(self.approve))
        self.assertEqual(self.count('plan.approved'), 0)
        self.run_both()
        for how in HOLDS:
            with self.held(how):
                self.assertIn('ledger_busy', self.outcome(self.accept))
        self.assertEqual(self.count('plan.accepted'), 0)
        self.assertEqual(self.outcome(self.accept), '')

    def test_another_write_finishes_while_the_tree_is_hashed(self):
        self.quiet(plans.propose, self.ledger, 'P2', contract(1), AUTHOR)
        inside, waits = [], []
        real = command.artifact_sha

        def slow(*args, **kwargs):
            if not inside and len(waits) < 3:
                inside.append(1)
                try:
                    started = time.monotonic()
                    other = threading.Thread(target=lambda: waits.append(self.outcome(self.amend, 2 + len(waits), 'P2')))
                    other.start(); other.join(30)
                    self.assertLess(time.monotonic() - started, 20)
                finally:
                    inside.pop()
            return real(*args, **kwargs)

        with patch.object(command, 'artifact_sha', slow):
            self.run_both()
            self.quiet(self.accept)
        self.assertTrue(waits)
        self.assertEqual(set(waits), {''})


if __name__ == '__main__':
    unittest.main()
