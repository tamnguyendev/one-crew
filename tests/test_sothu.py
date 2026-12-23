"""SOTHU (#67): the temporary folder of a test process and the ledgers of test_soatso. Each case runs in processes of its own, as two checks side by side do."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOATSO = 'tests.test_soatso.TestSoatsoSkill.test_skill_unapproved_refused_then_runs_after_approval'
PRINT_TEMP = ('import os, tempfile, json, tests\nfrom pathlib import Path\nkept = Path(tempfile.gettempdir(), f"read-only-{os.getpid()}")\n'
              'kept.write_text("x")\nos.chmod(kept, 0o444)\nprint(json.dumps([tempfile.gettempdir()]))')
SHORT = '''import json, os, unittest
from pathlib import Path
from onecrew.v2 import ownership
from tests import sothu
cases = [unittest.FunctionTestCase(lambda: None) for _ in range(2)]
folders = [sothu.short_parent(case, limit=0) for case in cases]
inside, beside = folders[0] / "state", Path(str(folders[0]) + "-beside")
for root in (inside, beside): ownership.note_state_root(root)
(folders[0] / "read-only").write_text("x")
os.chmod(folders[0] / "read-only", 0o444)
for case in cases: case.doCleanups()
kept = [ownership._real(root) in ownership._OPENED for root in (inside, beside)]
print(json.dumps([len(set(folders)), [folder.exists() for folder in folders], kept]))
'''
ASK = ('import os, sys, unittest\nfrom onecrew.v2 import ownership\n'
       'res = unittest.TextTestRunner(stream=open(os.devnull, "w")).run(unittest.defaultTestLoader.loadTestsFromName(sys.argv[1]))\n'
       'print(json.dumps([res.testsRun, len(res.failures) + len(res.errors), [r for r in ownership._OPENED if not ownership._disposable(r)]]))')


class SothuTemp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='sothu-long-name-')
        self.temp = Path(self.tmp.name) / 'tmp'
        self.temp.mkdir()
        self.addCleanup(self.tmp.cleanup)

    def run_code(self, code, *args, **extra):
        env = {k: v for k, v in os.environ.items() if not k.startswith(('CLAUDE', 'ONECREW_'))}
        # all three: tempfile and ownership read TMPDIR before TEMP and TMP, so an inherited TMPDIR (a Linux server) would win over the two others
        env.update(TMPDIR=str(self.temp), TEMP=str(self.temp), TMP=str(self.temp), PYTHONPATH=os.pathsep.join([str(ROOT), str(ROOT / 'tests')]), ONECREW_VERIFIER='1', **extra)
        return subprocess.run([sys.executable, '-B', '-c', code, *args], capture_output=True, cwd=ROOT, env=env, timeout=300)

    def test_each_process_has_its_own_temporary_folder_inside_temp(self):
        procs = [self.run_code(PRINT_TEMP) for _ in range(2)]
        self.assertEqual([p.returncode for p in procs], [0, 0], procs[-1].stderr.decode(errors='replace'))
        folders = [json.loads(p.stdout.decode().strip().splitlines()[-1])[0] for p in procs]
        self.assertEqual(len(set(folders)), 2)
        for folder in folders:
            self.assertEqual(Path(folder).parent, self.temp)
            self.assertFalse(Path(folder).exists(), 'removed when the process ends, its read-only file included')

    def test_shared_temp_switch_keeps_temp_and_its_files(self):
        code = ('import os, tempfile, tests\nfrom pathlib import Path\n'
                'Path(tempfile.gettempdir(), "kept").write_text("x")\nprint(tempfile.gettempdir())')
        done = self.run_code('import os\nos.environ["ONECREW_TEST_SHARED_TEMP"] = "1"\n' + code)
        self.assertEqual(os.path.normcase(done.stdout.decode().strip().splitlines()[-1]), os.path.normcase(str(self.temp)), done.stderr.decode())
        self.assertTrue((self.temp / 'kept').exists())

    def test_shared_temp_switch_set_to_an_empty_value_keeps_temp(self):
        done = self.run_code('import os, tempfile, tests\nprint(repr(os.environ.get("ONECREW_TEST_SHARED_TEMP")))\nprint(tempfile.gettempdir())',
                             ONECREW_TEST_SHARED_TEMP='')
        seen, folder = done.stdout.decode().strip().splitlines()[-2:]
        self.assertEqual(seen, "''", 'the child process got the variable, empty')
        self.assertEqual(os.path.normcase(folder), os.path.normcase(str(self.temp)))

    @unittest.skipUnless(os.name == 'nt', 'the short parent is a Windows path-length measure')
    def test_short_parent_is_unique_removed_and_forgets_only_its_own_roots(self):
        done = self.run_code(SHORT)
        self.assertEqual(done.returncode, 0, done.stderr.decode(errors='replace'))
        self.assertEqual(json.loads(done.stdout.decode().strip().splitlines()[-1]), [2, [False, False], [False, True]])

    def test_soatso_skill_case_leaves_no_ledger_outside_temp(self):
        done = self.run_code('import json\n' + ASK, SOATSO)
        ran, bad, outside = json.loads(done.stdout.decode().strip().splitlines()[-1])
        self.assertEqual((ran, bad), (1, 0), done.stdout.decode())
        self.assertEqual(outside, [], 'a state root left outside TEMP (osk folder next to the drive root)')


if __name__ == '__main__':
    unittest.main()
