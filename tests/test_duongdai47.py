"""DUONGDAI47: a project whose path is long still gets its evidence pins, and the owner's own Git keeps working there."""
import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from onecrew.ledger import Ledger, LedgerError
from onecrew.v2 import ownership, retention
from onecrew.v2 import plan as plans
from tests.v2_fixture import plan_json        # the data only: its Fixture class unsets AI-session markers and is not used

LONG = 170                      # characters of the project folder: beyond the ~121 where a loose evidence ref no longer fits


def _writable(function, path, _):
    os.chmod(path, stat.S_IWRITE); function(path)


@unittest.skipUnless(os.name == 'nt', 'Windows path limit')
class Base(unittest.TestCase):
    length = LONG

    def setUp(self):
        base = Path(tempfile.mkdtemp(prefix='dd')).resolve()
        self.addCleanup(shutil.rmtree, '\\\\?\\' + str(base), onerror=_writable)
        self.root = base / ('p' * max(8, self.length - len(str(base)) - 1)); self.root.mkdir()
        # the owner's machine as found: no long-path setting anywhere but what the code passes itself
        clean = {k: v for k, v in os.environ.items() if not k.upper().startswith('GIT_')}     # Git's own variables only
        self.env = dict(clean, GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull)
        self.git('init', '-q'); self.git('config', 'user.name', 'T'); self.git('config', 'user.email', 't@localhost')
        (self.root / 'a.txt').write_text('one\n'); self.git('add', '.'); self.git('commit', '-q', '-m', 'base')
        self.git('config', 'core.longpaths', 'false')    # outranks a machine-wide setting for OneCrew's own Git too; only -c outranks it
        self.ledger = Ledger(self.root, base / 'state')

    def git(self, *args, data=None):
        return subprocess.run(['git', '-C', str(self.root), *args], input=data, capture_output=True, check=True, env=self.env).stdout.decode().strip()

    def tree(self, text):
        blob = self.git('hash-object', '-w', '--stdin', data=text.encode())
        return self.git('mktree', data=f'100644 blob {blob}\tf\n'.encode())

    def plain_refs(self):
        return dict(line.split() for line in self.git('for-each-ref', '--format=%(refname) %(objectname)', retention.PREFIX).splitlines())


class LongPath(Base):

    def test_pins_are_recorded_and_plain_git_sees_them(self):
        first, second = self.tree('1'), self.tree('2')
        refs = retention.pin_trees(self.ledger, 'P1', first, second)
        self.assertEqual(retention.list_refs(self.ledger, 'P1'), self.plain_refs())
        self.assertEqual(sorted(self.plain_refs()), sorted(refs))
        self.assertEqual(sorted(self.plain_refs().values()), sorted((first, second)))

    def test_the_owners_git_gc_still_works_and_keeps_the_trees(self):
        tree = self.tree('1')
        retention.pin_trees(self.ledger, 'P1', tree)
        self.git('gc', '-q', '--prune=now')
        self.assertEqual(self.git('cat-file', '-t', tree), 'tree')

    def test_pinning_again_and_adding_a_tree(self):
        first, second = self.tree('1'), self.tree('2')
        once = retention.pin_trees(self.ledger, 'P1', first)
        self.assertEqual(retention.pin_trees(self.ledger, 'P1', first), once)
        retention.pin_trees(self.ledger, 'P1', first, second)
        self.assertEqual(sorted(retention.list_refs(self.ledger, 'P1').values()), sorted((first, second)))


class ShortPath(Base):
    length = 0

    def test_a_short_project_is_left_as_before(self):
        tree = self.tree('1')
        (ref,) = retention.pin_trees(self.ledger, 'P1', tree)
        if len(str(self.root)) > 90:
            self.skipTest('the temporary folder of this machine is itself long')
        self.assertTrue((self.root / '.git' / Path(ref)).is_file())            # still a loose ref
        self.assertFalse((self.root / '.git' / 'packed-refs').exists())


class LongPathApprove(Base):

    def setUp(self):
        super().setUp()                                     # opens the temporary ledger first: a check may then act on it
        if ownership.in_ai_session():
            self.skipTest('owner verb: verdict only')
        plans.propose(self.ledger, 'P1', plan_json(), 'claude')

    def approve(self):
        return plans.approve(self.ledger, 'P1', 'owner', 'said yes in chat')

    def seen(self):
        with self.ledger.transaction() as conn:
            state = plans.derive(self.ledger, conn, 'P1')
        return state['status'], [e['kind'] for e in self.ledger.events(state['task_id'])]

    def test_approve_records_on_a_long_path(self):
        self.approve()
        self.assertEqual(self.seen()[0], 'approved')
        self.assertTrue(self.plain_refs())

    def test_a_pin_that_fails_leaves_the_plan_unapproved(self):
        before = self.seen()
        with patch.object(retention, 'pin_trees', side_effect=LedgerError('git update-ref failed: Filename too long')):
            self.assertRaisesRegex(LedgerError, 'Filename too long', self.approve)
        self.assertEqual(self.seen(), before)
        self.approve()                                      # the same command works once the cause is gone
        self.assertEqual(self.seen()[0], 'approved')


class LongPathCleanup(Base):

    def test_cleanup_removes_long_pins(self):
        if ownership.in_ai_session():
            self.skipTest('owner verb: verdict only')
        retention.pin_trees(self.ledger, 'P1', self.tree('1'))
        self.assertEqual(len(retention.cleanup(self.ledger, 'P1', 'owner')['removed']), 1)
        self.assertEqual((retention.list_refs(self.ledger, 'P1'), self.plain_refs()), ({}, {}))


if __name__ == '__main__':
    unittest.main()
