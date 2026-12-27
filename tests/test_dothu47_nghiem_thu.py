"""DOTHU47 on an approved plan of a throwaway ledger.

These call owner verbs there, so they are skipped in an AI session: `verdict run` or the owner runs them."""
import copy
import datetime as dt
import json
import os
import re
import subprocess
import sys
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from onecrew.ledger import Ledger, LedgerError
from onecrew.v2 import ownership, plan as plans, report, verdict
from tests.v2_fixture import BAD, OK, PY, Fixture, milestone, plan_json
from tests.test_dothu47 import PROBE

SLOW = [PY, '-c', 'import time; time.sleep(5); print("ok")']
OLD = """
import json, sys
from onecrew.ledger import Ledger
from onecrew.v2 import plan as plans, verdict
ledger = Ledger(sys.argv[1], sys.argv[2])
before = plans.show(ledger, 'P1')
after = verdict.run(ledger, 'P1', 'M1', sys.argv[1])
print(json.dumps([before['status'], before['milestones'][0]['state'], before['stop']['repairs_used'], after['milestones'][0]['state']]))
"""


# asked once, before any fixture runs; a graded check carries neither sign, so the file runs there
AI_SESSION = any(name in os.environ for name in ('CLAUDECODE', *ownership.AI_MARKERS)) or ownership.declared_ai_actor()


@unittest.skipIf(AI_SESSION, 'owner verbs of a sample ledger: not run inside an AI session; `verdict run` or the owner runs this file')
class Trials(Fixture):
    def start(self, *argvs, **kw):
        self.assertTrue(hasattr(verdict, 'trial'), 'verdict.trial is missing')
        many = [milestone(f'M{n}', argv=a) for n, a in enumerate(argvs or (OK,), 1)]
        self.approved(value=plan_json(many, **kw))

    def views(self):
        shown = plans.show(self.ledger, 'P1')
        return shown['status'], shown['milestones'], shown['stop'], verdict.status(self.ledger, 'P1')['runs']

    def pages(self):
        # the report prints the minutes since the proposal to two places: both readings are taken at one fixed later time
        if not hasattr(self, 'clock'): self.clock = dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=10)
        text = report.render_report(self.ledger.state_root, 'P1', now=self.clock) + report.render_present(self.ledger.state_root, 'P1')
        return re.sub(r'\d{4}-\d\d-\d\d[T ]?[\d:.+]*|\d\d:\d\d(:\d\d)?', '#', text)

    def open_trial(self, pid):
        now = dt.datetime.now(dt.timezone.utc)
        with self.ledger.transaction(write=True) as conn:
            task = plans.anchor_events(self.ledger, conn, 'P1')['task_id']
            plans.emit(self.ledger, conn, task, 'verdict.trial_started',
                       {'plan': 'P1', 'revision': 1, 'milestone': 'M1', 'run_id': 'other', 'pid': pid, 'host': verdict.this_host(),
                        'started': now.isoformat(), 'max_minutes': 5, 'deadline': (now + dt.timedelta(minutes=5)).isoformat()})

    def test_a_green_trial_is_never_read_as_passed(self):
        self.start()
        views, pages, kinds = self.views(), self.pages(), self.kinds()
        done = verdict.trial(self.ledger, 'P1', 'M1')
        self.assertEqual((done['trial_result'], done['counts_as_pass']), ('pass', False))
        self.assertEqual(self.kinds()[len(kinds):], ['verdict.trial_started', 'verdict.trial_finished'])
        self.assertEqual(self.views(), views)
        self.assertEqual(self.pages(), pages)
        self.assertEqual(plans.show(self.ledger, 'P1')['trials']['M1']['green'], 1)
        with self.assertRaises(LedgerError): plans.accept(self.ledger, 'P1', 'owner', 'r', self.tree())
        with self.assertRaises(LedgerError):
            verdict.record(self.ledger, 'P1', 'M1', 'pass', 'command', done['trial_receipt'], done['artifact_sha'])
        self.assertEqual(self.views(), views)

    def test_red_trials_cost_no_repair_and_stop_at_three(self):
        self.start(BAD)
        stop = plans.show(self.ledger, 'P1')['stop']
        for _ in range(3): self.assertEqual(verdict.trial(self.ledger, 'P1', 'M1')['trial_result'], 'fail')
        with self.assertRaisesRegex(LedgerError, 'limit 3'): verdict.trial(self.ledger, 'P1', 'M1')
        self.assertEqual(plans.show(self.ledger, 'P1')['stop'], stop)
        self.assertFalse({'milestone.failed', 'milestone.stopped', 'verdict.recorded', 'verdict.receipt_issued'} & set(self.kinds()))

    def test_a_plan_is_tried_ten_times_at_most(self):
        self.start(OK, OK, OK, OK)
        for name in ('M1', 'M2', 'M3'):
            for _ in range(3): verdict.trial(self.ledger, 'P1', name)
        verdict.trial(self.ledger, 'P1', 'M4')                              # the tenth; milestone order is not asked of a trial
        with self.assertRaisesRegex(LedgerError, 'limit 10'): verdict.trial(self.ledger, 'P1', 'M4')

    def test_an_open_trial_holds_off_both_a_trial_and_a_verdict(self):
        self.start()
        self.open_trial(os.getpid())
        with self.assertRaisesRegex(LedgerError, 'running'): verdict.trial(self.ledger, 'P1', 'M1')
        with self.assertRaisesRegex(LedgerError, 'trial run'): verdict.run(self.ledger, 'P1', 'M1', self.root)

    def test_a_dead_trial_holds_nothing_off_and_still_counts(self):
        self.start()
        gone = subprocess.Popen([PY, '-c', 'pass']); gone.wait()
        self.open_trial(gone.pid)
        self.assertEqual(verdict.trial(self.ledger, 'P1', 'M1')['used'], {'milestone': 2, 'plan': 2})
        self.assertEqual(plans.show(self.ledger, 'P1')['trials']['M1']['unfinished'], 1)

    def test_two_trials_at_the_same_time_run_once(self):
        self.start(SLOW)
        gate, got = threading.Barrier(2), []

        def one():
            ledger = Ledger(self.root, self.ledger.state_root)
            gate.wait()
            try: got.append(verdict.trial(ledger, 'P1', 'M1')['trial_result'])
            except LedgerError as error: got.append('refused: ' + str(error))

        both = [threading.Thread(target=one) for _ in range(2)]
        for t in both: t.start()
        for t in both: t.join(120)
        self.assertEqual(sorted(g.split(':')[0] for g in got), ['pass', 'refused'], got)
        self.assertEqual(self.kinds().count('verdict.trial_started'), 1)

    def test_the_verdict_after_a_trial_runs_the_same_command_in_the_same_environment(self):
        self.start(PROBE)
        tried = verdict.trial(self.ledger, 'P1', 'M1')
        verdict.run(self.ledger, 'P1', 'M1', self.root)
        payload = next(p for k, p in self.events() if k == 'verdict.receipt_issued')
        blob = (json.loads(payload) if isinstance(payload, str) else payload)['receipt']
        real = json.loads(verdict._blob(self.ledger, blob))
        seen = json.loads(verdict._blob(self.ledger, tried['trial_receipt']))
        self.assertEqual(real['kind'], 'command-receipt')
        for field in ('argv', 'cwd', 'artifact_sha', 'program'): self.assertEqual(real[field], seen[field], field)
        self.assertEqual(verdict._blob(self.ledger, real['stdout']), verdict._blob(self.ledger, seen['stdout']))
        self.assertEqual(plans.show(self.ledger, 'P1')['milestones'][0]['state'], 'passed')

    def test_a_command_waiting_for_the_owner_is_not_run(self):
        self.start()
        changed = copy.deepcopy(plan_json([milestone(argv=[PY, '-c', 'print("new")'])]))
        plans.amend(self.ledger, 'P1', changed, 'another command', 'claude')
        with self.assertRaises(LedgerError): verdict.trial(self.ledger, 'P1', 'M1')
        self.assertNotIn('verdict.trial_started', self.kinds())

    def test_refused_inside_a_check(self):
        self.start()
        with patch('onecrew.v2.ownership.started_by_check', return_value=True):
            with self.assertRaisesRegex(LedgerError, 'inside a OneCrew check'): verdict.trial(self.ledger, 'P1', 'M1')

    def test_the_previous_version_reads_the_ledger_and_still_runs_its_verdict(self):
        base = os.environ.get('DOTHU47_NEN')
        if not base: self.skipTest('DOTHU47_NEN (tree of the base version) is not set')
        self.start()
        verdict.trial(self.ledger, 'P1', 'M1')
        done = subprocess.run([sys.executable, '-B', '-X', 'utf8', '-c', OLD, str(self.root), str(self.ledger.state_root)], cwd=base,
                              env=dict(os.environ, PYTHONPATH=base), capture_output=True, timeout=300)
        self.assertEqual(done.returncode, 0, done.stderr.decode('utf-8', 'replace')[-2000:])
        self.assertEqual(json.loads(done.stdout.decode().strip().splitlines()[-1]), ['approved', 'pending', 0, 'passed'])


if __name__ == '__main__':
    unittest.main()
