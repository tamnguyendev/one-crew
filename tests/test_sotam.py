"""SOTAM: the shared fixture (test_workflow.WorkflowTests) keeps its test ledgers in the temporary folder, never in the code tree.

A ledger outside the temporary folder is remembered by onecrew.v2.ownership for the whole process: under the marker of a OneCrew check, every later
owner decision in that process is then refused, which turned the cases of other modules falsely red when they shared one process.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import test_workflow as fixtures
from onecrew.v2 import ownership

ROOT = Path(__file__).resolve().parents[1]

# argv: the repository root, its tests folder. Builds one test ledger and says whether the check marker now counts.
CHILD = '''
import sys
sys.path[:0] = sys.argv[1:3]
import test_workflow
from onecrew.v2 import ownership
fixture = test_workflow.WorkflowTests()
fixture.setUp()
try:
    print(ownership.started_by_check())
finally:
    fixture.tearDown()
'''


def onecrew_paths():
    return sorted(path.relative_to(ROOT).as_posix() for path in (ROOT / '.onecrew').rglob('*'))


class TestSoTam(unittest.TestCase):
    def fixture(self):
        fixture = fixtures.WorkflowTests()
        fixture.setUp()
        self.addCleanup(fixture.tearDown)
        return fixture

    def test_fixture_ledgers_live_in_the_temporary_folder(self):
        base = self.fixture().base
        temporary = Path(tempfile.gettempdir()).resolve()
        self.assertTrue(base.is_relative_to(temporary), f'{base} is not under {temporary}')
        self.assertFalse(base.is_relative_to(ROOT), f'{base} is inside the code tree {ROOT}')

    def test_check_marker_stays_clear_after_a_fixture_ledger(self):
        # a process of its own: what a ledger leaves behind in ownership lasts as long as the process
        done = subprocess.run([sys.executable, '-I', '-B', '-c', CHILD, str(ROOT), str(ROOT / 'tests')],
                              env=dict(os.environ, **{ownership.VERIFIER_MARKER: '1'}), cwd=str(ROOT),
                              capture_output=True, text=True, errors='replace', timeout=120)
        self.assertEqual(done.returncode, 0, done.stderr[-2000:])
        self.assertEqual(done.stdout.strip(), 'False', 'a test ledger of the fixture made the check marker count')

    def test_fixture_run_leaves_the_tree_unchanged(self):
        before = onecrew_paths()
        self.fixture()
        self.assertEqual(onecrew_paths(), before)


if __name__ == '__main__':
    unittest.main()
