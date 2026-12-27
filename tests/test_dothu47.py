"""DOTHU47: a trial run of an approved command milestone is written down and is never a verdict. No owner verb here: nothing is approved."""
import argparse
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from onecrew.ledger import Ledger, LedgerError
from onecrew.v2 import compat, plan as plans, verdict
from onecrew.v2.verifiers import command
from tests.v2_fixture import PY, milestone, plan_json

PROBE = [PY, '-c', "import os,sys,json; print(json.dumps([sys.argv, os.path.basename(os.getcwd()), {k: v for k, v in os.environ.items() if not k.upper().startswith(('TEMP','TMP'))}], sort_keys=True))"]


class Proposed(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        base = Path(self.temp.name)
        self.root = base / 'project'; self.root.mkdir()
        for args in (('init', '-q'), ('config', 'user.name', 'T'), ('config', 'user.email', 't@localhost')): self.git(*args)
        (self.root / 'a.txt').write_text('one\n'); self.git('add', '.'); self.git('commit', '-q', '-m', 'base')
        self.ledger = Ledger(self.root, base / 'state')
        self.mark = base / 'ran.txt'
        argv = [PY, '-c', f'open({str(self.mark)!r}, "w").write("ran")']
        plans.propose(self.ledger, 'P1', plan_json([milestone(argv=argv)]), 'claude')

    def git(self, *args):
        subprocess.run(['git', '-C', str(self.root), *args], check=True, capture_output=True)

    def kinds(self):
        with self.ledger.transaction() as conn:
            task = plans.anchor_events(self.ledger, conn, 'P1')['task_id']
        return [e['kind'] for e in self.ledger.events(task)]

    def test_both_new_kinds_are_neutral_for_an_older_reader(self):
        self.assertEqual([compat.event_class(k) for k in ('verdict.trial_started', 'verdict.trial_finished')], ['A', 'A'])

    def test_the_command_line_knows_verdict_trial(self):
        from onecrew.v2 import plan_cli
        try: args = plan_cli._parser().parse_args(['verdict', 'trial', '--plan', 'P1', '--milestone', 'M1'])
        except SystemExit: self.fail('verdict trial is not a command')
        self.assertEqual((args.group, args.command, args.plan, args.milestone), ('verdict', 'trial', 'P1', 'M1'))

    def test_a_plan_nobody_approved_is_not_run(self):
        self.assertTrue(hasattr(verdict, 'trial'), 'verdict.trial is missing')
        before = self.kinds()
        with self.assertRaisesRegex(LedgerError, 'no approved revision'): verdict.trial(self.ledger, 'P1', 'M1')
        self.assertEqual(self.kinds(), before)
        self.assertFalse(self.mark.exists())

    def test_a_trial_receipt_has_the_same_command_and_environment_and_record_cannot_take_it(self):
        check = milestone(argv=PROBE); check['verifier']['config']['max_minutes'] = 2
        plain_blob, plain = command.run(self.ledger, 'P1', 1, 'x' * 64, check, self.root)
        try: blob, tried = command.run(self.ledger, 'P1', 1, 'x' * 64, check, self.root, receipt_kind='trial-receipt')
        except TypeError: self.fail('command.run cannot write another receipt kind')
        self.assertEqual((plain['kind'], tried['kind']), ('command-receipt', 'trial-receipt'))
        for field in ('argv', 'cwd', 'artifact_sha', 'exit_code'): self.assertEqual(plain[field], tried[field], field)
        self.assertEqual(verdict._blob(self.ledger, plain['stdout']), verdict._blob(self.ledger, tried['stdout']))
        with self.assertRaisesRegex(LedgerError, 'not a command-receipt'):
            verdict._check_receipt(self.ledger, 'P1', 1, 'x' * 64, check, 'pass', 'command', tried['artifact_sha'], blob, {(1, 'M1', blob)})

    def test_the_tracking_line_of_a_green_trial_says_it_does_not_count(self):
        from onecrew.v2 import tracking
        line = tracking._summary('verdict.trial_finished', {'milestone': 'M1', 'trial_result': 'pass'})
        self.assertIn('không tính là đạt', line or '')


if __name__ == '__main__':
    unittest.main()
