"""KHOASO47, on a throw-away ledger: no write lock while the trees are hashed. No owner verb, no approval, nothing about the session is faked."""
import contextlib
import sqlite3
import unittest
from unittest.mock import patch

from onecrew.ledger import LedgerError
from onecrew.v2 import plan as plans, retention, verification_evidence as evidence

from tests.test_khoaso46 import Base

TREE = 'a' * 40


class Lock(Base):
    def free(self):
        """Can another process take the write lock right now?"""
        other = sqlite3.connect(self.ledger.path, timeout=0, isolation_level=None)
        try:
            other.execute('BEGIN IMMEDIATE')
            other.execute('ROLLBACK')
            return True
        except sqlite3.OperationalError:
            return False
        finally:
            other.close()


class TestReuseBasis(Lock):
    @contextlib.contextmanager
    def reusable(self, hashed):
        """One approved plan with a passing receipt, as record_reuse reads it; the plan's readers are stubs, the ledger is real."""
        state = {'task_id': self.state()['task_id'], 'name': 'P1', 'issued': {(1, 'M1', 'r')},
                 'verdicts': [{'milestone': 'M1', 'revision': 1, 'result': 'pass', 'receipt': 'r', 'artifact_sha': 'b' * 40}]}
        found = {'reusable': True, 'requires_record': True, 'reasons': [], 'reuse_key': 'k', 'reuse_basis': 'neutral', 'binding': {}}
        with patch.object(plans, 'anchor_events', lambda *a: dict(state)), \
                patch.object(plans, 'resolve', lambda *a: {'revision': 1, 'frozen': None}), \
                patch.object(plans, 'load', lambda *a: ({'milestones': [{'id': 'M1'}]}, 'sha')), \
                patch.object(evidence, 'receipt_assessment', lambda *a, **k: dict(found)), \
                patch.object(evidence.artifacts, 'identity', hashed), \
                patch.object(retention, 'pin_trees', lambda *a: None):
            yield

    def record(self):
        return evidence.record_reuse(self.ledger, 'P1', 'M1', 'r', TREE)

    def test_another_session_can_write_while_the_tree_is_hashed(self):
        free = []
        with self.reusable(lambda project: free.append(self.free()) or TREE):
            self.record()
            self.record()
        self.assertEqual(set(free), {True})
        self.assertEqual(self.count('evidence.reuse'), 1)

    def test_a_tree_that_moves_between_the_two_looks_writes_nothing(self):
        seen = iter([TREE, 'c' * 40])
        with self.reusable(lambda project: next(seen)), self.assertRaisesRegex(LedgerError, 'changed while'):
            self.record()
        self.assertEqual(self.count('evidence.reuse'), 0)


class TestBatchPage(Lock):
    def judged(self, moves):
        self.assertTrue(hasattr(plans, '_judged_batch'), 'the batch page is still built under the write lock')
        task, free, written = self.state()['task_id'], [], []

        def judge():
            free.append(self.free())
            if len(free) <= moves:
                with self.ledger.transaction(write=True) as conn:
                    plans.emit(self.ledger, conn, task, 'plan.advised', {'plan': 'P1', 'revision': 1})
            return 'page'
        try:
            got = plans._judged_batch(self.ledger, judge, lambda conn, page: written.append(page) or page)
        except LedgerError as error:
            got = str(error)
        return got, free, written

    def test_the_page_is_built_with_the_ledger_free(self):
        self.assertEqual(self.judged(0), ('page', [True], ['page']))

    def test_a_plan_that_moved_once_is_judged_again(self):
        self.assertEqual(self.judged(1), ('page', [True, True], ['page']))

    def test_a_plan_that_keeps_moving_is_refused_and_nothing_is_written(self):
        got, free, written = self.judged(99)
        self.assertIn('nothing was written', got)
        self.assertEqual((len(free), written), (plans.JUDGE_ATTEMPTS, []))


if __name__ == '__main__':
    unittest.main()
