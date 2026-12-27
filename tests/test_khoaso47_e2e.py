"""KHOASO47, the two whole paths: acceptance that records a reuse basis, and the batch confirmation command. Owner verbs on temporary
ledgers, so they run in the verdict only: in a session that carries an AI-session marker every case skips before any fixture is set up."""
import io
import os
import sqlite3
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from onecrew.v2 import engine, namespaces, ownership, plan as plans, plan_cli, report, verdict
from onecrew.v2 import verification_evidence as evidence
from onecrew.v2.verifiers import command

from tests import test_bamthat as bam          # the module, not its classes: its own cases are not collected again here
from tests.test_v2_l1 import Fixture, milestone, plan_json


def marked():
    return any(name in os.environ for name in ('CLAUDECODE', *ownership.AI_MARKERS))


class Whole(Fixture):
    def setUp(self):
        if marked():
            self.skipTest('owner verbs: verdict only')          # at run time, before Fixture.setUp, which would unset markers
        super().setUp()
        clock = patch.object(command, 'MIN_SECONDS', 0.0); clock.start(); self.addCleanup(clock.stop)

    def free(self):
        other = sqlite3.connect(self.ledger.path, timeout=0, isolation_level=None)
        try:
            other.execute('BEGIN IMMEDIATE'); other.execute('ROLLBACK')
            return True
        except sqlite3.OperationalError:
            return False
        finally:
            other.close()


class TestAcceptRecordsTheReuse(Whole):

    def test_accept_after_a_neutral_change(self):
        (self.root / 'interface.txt').write_text('interface A')
        self.git('add', '.'); self.git('commit', '-qm', 'interface')
        value = plan_json(scope={'owned': ['a.txt'], 'neutral': ['docs/**']})
        value['milestones'].append(milestone('M2'))
        value['understanding']['target']['paths'] = ['a.txt', 'interface.txt']
        plans.propose(self.ledger, 'P1', value, 'fixture', workflow=True, capabilities=list(namespaces.CAPABILITIES))
        plans.approve(self.ledger, 'P1', 'owner', 'temporary fixture')
        verdict.run(self.ledger, 'P1', 'M1'); verdict.run(self.ledger, 'P1', 'M2')
        (self.root / 'docs').mkdir(); (self.root / 'docs' / 'note.md').write_text('Neutral note')
        self.git('add', '.'); self.git('commit', '-qm', 'neutral')
        verdict.run(self.ledger, 'P1', 'M2')                                # the delivery milestone runs on the whole tree
        self.assertNotIn('evidence.reuse', self.kinds())
        real_record, real_identity, inside, free = evidence.record_reuse, evidence.artifacts.identity, [], []

        def record(*args, **kwargs):
            inside.append(1)
            try:
                return real_record(*args, **kwargs)
            finally:
                inside.pop()

        def identity(project):
            if inside: free.append(self.free())
            return real_identity(project)

        # the engine's handoff proof is not the subject here (same substitute as test_khoaso46)
        with patch.object(engine, 'root_ready', return_value=True), patch.object(evidence, 'record_reuse', record), \
                patch.object(evidence.artifacts, 'identity', identity):
            plans.accept(self.ledger, 'P1', 'owner', 'works', self.tree())
        kinds = self.kinds()
        self.assertEqual((kinds.count('evidence.reuse'), kinds.count('plan.accepted')), (1, 1))
        self.assertLess(kinds.index('evidence.reuse'), kinds.index('plan.accepted'))
        self.assertTrue(free)
        self.assertEqual(set(free), {True})                                 # hashed with no write lock held


class TestBatchConfirmCommand(Whole):
    # the fixtures of test_bamthat, borrowed as plain functions
    for _name in ('fake_reviewer', 'start', 'amend', 'reword', 'recorded', 'finished_internal', 'waiting', 'page', 'sha', 'of', 'events'):
        if hasattr(bam.TestBamThat, _name): locals()[_name] = getattr(bam.TestBamThat, _name)
    del _name

    def command(self, sha):
        with redirect_stdout(io.StringIO()) as out:
            code = plan_cli.main(['--project', str(self.ledger.project), '--state-root', str(self.ledger.state_root),
                                  'plan', 'batch-confirm', '--by', 'owner', '--reference', 'seen', '--page-sha', sha])
        return code, out.getvalue()

    def watched(self, sha, after=None):
        """The command, noting at each building of the page whether another process could write; `after(n)` runs behind the n-th one."""
        real, free, busy = report.batch_items, [], []

        def items(*args):
            if busy: return real(*args)
            out = real(*args)
            free.append(self.free())
            if after:
                busy.append(1)
                try: after(len(free))
                finally: busy.pop()
            return out

        with patch.object(report, 'batch_items', items):
            return self.command(sha), free

    def test_the_command_records_the_page_and_never_builds_it_under_the_lock(self):
        self.waiting()
        (code, out), free = self.watched(self.sha())
        self.assertEqual(code, 0, out)
        self.assertEqual(set(free), {True})
        self.assertIn('plan.accepted', self.kinds('N1'))
        self.assertIn('plan.batch_seen', self.kinds('P1'))

    def test_a_page_that_changes_while_it_is_judged_writes_nothing(self):
        self.waiting()
        sha = self.sha()
        (code, out), free = self.watched(sha, lambda n: n == 2 and self.reword(bam.gated(bam.LATER)))
        self.assertEqual(code, 2, out)
        self.assertIn('Nothing was written', out)
        self.assertEqual(set(free), {True})
        self.assertNotIn('plan.accepted', self.kinds('N1'))
        self.assertNotIn('plan.batch_seen', self.kinds('P1'))


if __name__ == '__main__':
    unittest.main()
