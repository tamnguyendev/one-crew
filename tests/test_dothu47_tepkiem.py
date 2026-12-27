"""DOTHU47: a trial run never runs a check that the verdict run would refuse because a check file changed since it was judged.

No owner verb: the approved revision (plan.resolve), its gate and the copy of its check file (state pins) are stood in for, on a throwaway ledger.
The comparison itself is the product code, and the check file really changes."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from onecrew.ledger import Ledger, LedgerError
from onecrew.v2 import goal_exchange, plan as plans, verdict


class ChangedCheckFile(unittest.TestCase):
    def test_a_trial_of_a_changed_check_file_runs_nothing(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            root = base / 'project'; root.mkdir()
            for args in (('init', '-q'), ('config', 'user.name', 'T'), ('config', 'user.email', 't@localhost')): self.git(root, *args)
            (root / 'a.txt').write_text('one\n'); self.git(root, 'add', '.'); self.git(root, 'commit', '-q', '-m', 'base')
            ledger, mark = Ledger(root, base / 'state'), base / 'ran.txt'
            check = base / 'k.py'                       # outside the project: the kind of check file that is pinned
            check.write_text(f'open({str(mark)!r}, "w").write("ran")\n', encoding='utf-8')
            argv = [sys.executable, str(check)]
            contract = {'schema_version': 2, 'title': 'Sample', 'size': 'S',
                        'understanding': {'restated_goal': 'Do the sample and prove it.', 'target': {'repo': '.', 'ref': 'HEAD', 'paths': ['a.txt']},
                                          'assumptions': [], 'confidence': 'high', 'unknowns': []},
                        'preconditions': [{'id': 'P1', 'check': 'path_exists', 'args': {'path': 'a.txt'}, 'why': 'the file to work on is there'}],
                        'output': ['The sample exists'], 'scope': {'owned': ['a.txt']}, 'non_goals': ['Nothing else'],
                        'items': [{'id': 'I1', 'title': 'Do it', 'tier': 'must', 'milestone': 'M1'},
                                  {'id': 'S1', 'title': 'Nice to have', 'tier': 'should'}, {'id': 'W1', 'title': 'Never', 'tier': 'wont'}],
                        'milestones': [{'id': 'M1', 'title': 'Milestone M1', 'covers': ['O1'], 'verifier': {'type': 'command', 'config': {'argv': argv}}}],
                        'budget': {'max_calls': 100, 'time': 120}, 'attention': {'questions': 1}, 'profile_version': None}
            plans.propose(ledger, 'P1', contract, 'claude')
            pins, anchored, loaded = {1: goal_exchange.pin(ledger, contract)}, plans.anchor_events, plans.load

            def gated(*args):
                stored, sha = loaded(*args)
                return dict(stored, owner_gate={'amendments': goal_exchange.GATE}), sha
            self.assertTrue(pins[1]['M1'])
            check.write_text(check.read_text(encoding='utf-8') + '# changed after it was judged\n', encoding='utf-8')
            with patch.object(plans, 'resolve', return_value={'revision': 1, 'frozen': None}), \
                    patch.object(plans, 'anchor_events', lambda *a: dict(anchored(*a), pins=pins)), patch.object(plans, 'load', gated):
                with self.assertRaisesRegex(LedgerError, 'Check file changed'): verdict.trial(ledger, 'P1', 'M1')
            self.assertFalse(mark.exists())
            with ledger.transaction() as conn:
                task = plans.anchor_events(ledger, conn, 'P1')['task_id']
            self.assertEqual([e['kind'] for e in ledger.events(task) if e['kind'].startswith('verdict.')], [])

    def git(self, root, *args):
        subprocess.run(['git', '-C', str(root), *args], check=True, capture_output=True)


if __name__ == '__main__':
    unittest.main()
