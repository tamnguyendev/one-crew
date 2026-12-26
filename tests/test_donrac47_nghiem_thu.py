"""DONRAC47: the owner's accept and close run the cleanup by themselves.

These call owner verbs on a throwaway ledger, so the fixture hides the AI-session marker: run by `verdict run` or by the owner's command, never by an AI session."""
import contextlib
import io
import unittest
from pathlib import Path
from unittest.mock import patch

from tests.v2_fixture import Fixture
from onecrew.v2 import plan as plans, verdict


class EndTests(Fixture):
    def made(self, name='P1'):
        try: from onecrew.v2 import donrac
        except ImportError: self.fail('onecrew.v2.donrac is missing')
        path = Path(donrac.scratch(self.ledger, name)['path']); (path / 'f.log').write_text('x' * 2048)
        return donrac, path

    def quiet(self, call):
        err = io.StringIO()
        with contextlib.redirect_stderr(err): out = call()
        return out, err.getvalue()

    def accept(self):
        verdict.run(self.ledger, 'P1', 'M1', self.root)
        return self.quiet(lambda: plans.accept(self.ledger, 'P1', 'owner', 'r', self.tree()))

    def test_accept_removes_the_folder_and_says_so(self):
        self.approved(); _, path = self.made()
        done, err = self.accept()
        self.assertEqual(done['status'], 'accepted'); self.assertFalse(path.exists()); self.assertIn('Đã dọn', err)
        self.assertIn('plan.cleaned', self.kinds())

    def test_owner_close_removes_the_folder_and_a_dry_run_does_not(self):
        self.approved(); _, path = self.made()
        self.quiet(lambda: plans.close(self.ledger, 'P1', 'owner', 'r', dry_run=True))
        self.assertTrue(path.exists())
        _, err = self.quiet(lambda: plans.close(self.ledger, 'P1', 'owner', 'r'))
        self.assertFalse(path.exists()); self.assertIn('Đã dọn', err)

    def test_a_failing_cleanup_never_undoes_the_acceptance(self):
        self.approved(); donrac, path = self.made()
        with patch.object(donrac, 'clean', side_effect=OSError('locked')): done, err = self.accept()
        self.assertEqual(done['status'], 'accepted'); self.assertIn('plan.accepted', self.kinds()); self.assertIn('plan cleanup', err)
        self.assertTrue(path.exists())

    def test_without_a_folder_the_acceptance_prints_what_it_always_printed(self):
        self.approved()
        _, err = self.accept()
        self.assertEqual(err, ''); self.assertNotIn('plan.cleaned', self.kinds())


if __name__ == '__main__':
    unittest.main()
