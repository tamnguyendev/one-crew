"""TESTTRUOC (V7): `onecrew testfirst cases|tests|red|green` in a temp repository, as a user runs it."""
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
CASES = '```cases\n[{"id": "C1", "kind": "behavior", "given": "add 2 3", "expect": "5"},\n {"id": "C2", "kind": "owner_terminal", "given": "run the tool in a real terminal", "expect": "prints 5"}]\n```\n'
TEST = 'import unittest\nfrom calc import add\n\n\nclass T(unittest.TestCase):\n    def test_add(self):\n        self.assertEqual(add(2, 3), 5)\n'
BUG, FIX = 'def add(a, b):\n    return a - b\n', 'def add(a, b):\n    return a + b\n'
UNIT = ('-B', '-m', 'unittest', 'tests.test_calc')
ONE = "unittest.main(None, argv=['x', 'tests.test_calc'])"


def env():
    e = {k: v for k, v in os.environ.items() if not k.upper().startswith(('GIT_', 'CLAUDE', 'ONECREW_'))}
    e['PYTHONPATH'] = str(ROOT)
    return e


def onecrew(cwd, *args):
    done = subprocess.run([PY, '-B', '-m', 'onecrew', 'testfirst', *args], cwd=cwd, capture_output=True, text=True, encoding='utf-8', env=env(), timeout=300)
    return done.returncode, done.stdout + done.stderr


def put(path, text):
    path.write_text(text, encoding='utf-8')
    return str(path)


class TestFirst(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='tt-'))
        self.repo, self.here = self.tmp / 'repo', self.tmp / 'here'
        for top in (self.repo, self.here):      # a package, or the checkout's `tests` wins
            (top / 'tests').mkdir(parents=True); (top / 'tests' / '__init__.py').touch()
        self.git('init', '-q'); self.git('config', 'user.name', 'T'); self.git('config', 'user.email', 't@l')
        put(self.repo / 'calc.py', BUG)
        self.git('add', '.'); self.git('commit', '-q', '-m', 'base')
        self.base = self.git('rev-parse', 'HEAD').strip()

    def tearDown(self): shutil.rmtree(self.tmp, ignore_errors=True)

    def git(self, *a):
        return subprocess.run(['git', '-C', str(self.repo), *a], check=True, capture_output=True, env=env()).stdout.decode()

    def answer(self, verb, text):
        return onecrew(self.tmp, verb, '--file', put(self.tmp / 'answer.txt', text))

    def red(self, *cmd, test=TEST, tests=('tests/test_calc.py',)):
        if test: put(self.here / 'tests' / 'test_calc.py', test)
        named = [a for t in tests for a in ('--tests', t)]
        return onecrew(self.here, 'red', '--repo', str(self.repo), '--base', self.base, *named, '--', *(cmd or (PY, *UNIT)))

    def green(self, *cmd):
        return onecrew(self.here, 'green', '--', *(cmd or (PY, *UNIT)))

    def refused(self, code, got):
        self.assertEqual((got[0], f'[{code}]' in got[1]), (1, True), got[1])

    def not_a_test_file(self, got):
        self.assertEqual((got[0], 'not a test file under' in got[1]), (2, True), got[1])

    def test_cases_refuse_and_take(self):
        rc, out = self.answer('cases', CASES)
        self.assertEqual(rc, 0, out); self.assertIn('owner_terminal 1', out)
        self.refused('no_owner_case', self.answer('cases', CASES.replace('owner_terminal', 'edge')))
        self.assertIn('[no_block]', self.answer('cases', 'no block')[1])

    def test_tests_patch_only_under_tests(self):
        patch = '```diff\ndiff --git a/calc.py b/calc.py\n--- a/calc.py\n+++ b/calc.py\n@@ -1,2 +1,2 @@\n def add(a, b):\n-    return a - b\n+    return a + b\n```\n'
        self.refused('outside_tests', self.answer('tests', patch))

    def test_tests_patch_headers_as_git_reads_them(self):
        head = '```diff\ndiff --git a/tests/test_a.py b/tests/test_a.py\n'
        tail = '+def test_a(): pass\n```\n'
        rc, out = self.answer('tests', head + '--- a/tests/test_a.py\n+++ b/tests/test_a.py\n@@ -1,2 +1,2 @@\n--- an old comment\n x = 1\n' + tail)
        self.assertEqual((rc, out.strip().split(' (')[0]), (0, 'tests tests/test_a.py'), out)
        bare = '```diff\n--- tests/calc.py\n+++ tests/calc.py\n@@ -1 +1 @@\n-x\n' + tail
        moved = head + 'rename from tests/test_a.py\nrename to calc.py\n@@ -1 +1 @@\n-x\n' + tail
        link = head + 'new file mode 120000\n--- /dev/null\n+++ b/tests/test_a.py\n@@ -0,0 +1 @@\n' + tail
        for patch in (bare, moved, link, link.replace('120000', '0120000'), link.replace('120000', '120777')):
            self.refused('outside_tests', self.answer('tests', patch))

    def test_red_on_base_by_assert_then_green(self):
        put(self.here / 'calc.py', FIX)         # the fix beside the tests is not what red runs
        rc, out = self.red()
        self.assertEqual(rc, 0, out); self.assertIn('red ran=1 failures=1 errors=0', out)
        rc, out = self.green()
        self.assertEqual(rc, 0, out)

    def test_red_by_error_and_not_red_refused(self):
        self.refused('red_by_error', self.red(test='import no_such_module\n' + TEST))
        self.refused('not_red', self.red(test=TEST.replace('5)', '-1)')))

    def two_suites(self):
        put(self.here / 'tests' / 'test_calc.py', TEST)
        put(self.here / 'tests' / 'test_e.py', 'import no_such_module\n')
        return PY, '-B', '-c', "import unittest; [unittest.main(None, argv=['x', m], exit=False) for m in ('tests.test_e', 'tests.test_calc')]"

    def test_red_reads_every_summary(self):
        got = self.red(*self.two_suites(), test=None, tests=('tests/test_e.py', 'tests/test_calc.py'))
        self.refused('red_by_error', got)
        self.assertIn('error ran=2 failures=1 errors=1', got[1])

    def test_green_reads_every_summary(self):
        put(self.here / 'calc.py', FIX)
        got = self.green(*self.two_suites())
        self.refused('not_green', got)
        self.assertIn('error ran=2 failures=0 errors=1', got[1])

    def test_green_needs_a_clean_exit(self):
        self.refused('not_green', self.green(PY, '-c', "print('Ran 1 test in 0.1s\\n\\nOK'); raise SystemExit(3)"))

    def test_green_needs_a_test_that_ran(self):
        put(self.here / 'calc.py', BUG)
        for mark in ('skip("x")', 'expectedFailure'):
            put(self.here / 'tests' / 'test_calc.py', TEST.replace('    def', f'    @unittest.{mark}\n    def'))
            self.refused('not_green', self.green())

    def test_red_needs_a_failing_exit_and_a_last_failed_summary(self):
        for tail in ('os._exit(0)', "print('Ran 1 test in 0s\\n\\nOK', file=sys.stderr, flush=True); os._exit(1)"):
            run = f'import os, sys, unittest; {ONE[:-1]}, exit=False); {tail}'
            self.refused('red_by_error', self.red(PY, '-B', '-c', run))

    def test_red_refuses_modules_it_cannot_check(self):
        self.refused('working_code', self.red(PY, '-I', '-B', '-c', f"import sys, unittest; sys.path.insert(0, '.'); {ONE}"))

    def test_red_takes_test_files_of_tests_only(self):
        put(self.here / 'calc.py', TEST)
        self.not_a_test_file(self.red(test=None, tests=('calc.py',)))

    def refused_link(self, at, target, rel):
        if os.name == 'nt' and target.is_dir():
            if subprocess.run(['cmd', '/c', 'mklink', '/J', str(at), str(target)], capture_output=True).returncode: self.skipTest('no junction here')
        else:
            try: os.symlink(os.path.relpath(target, at.parent), at)
            except OSError as error: self.skipTest(f'no symlink here: {error}')
        self.not_a_test_file(self.red(test=None, tests=(rel,)))

    def outside(self):
        out = self.tmp / 'outside'; out.mkdir(); put(out / 'test_o.py', TEST)
        return out

    def test_red_refuses_a_linked_test_file(self):
        self.refused_link(self.here / 'tests' / 'test_o.py', self.outside() / 'test_o.py', 'tests/test_o.py')

    def test_red_refuses_a_linked_folder_under_tests(self):
        self.refused_link(self.here / 'tests' / 'sub', self.outside(), 'tests/sub/test_o.py')

    def test_red_refuses_a_linked_tests_folder(self):
        shutil.rmtree(self.here / 'tests')
        self.refused_link(self.here / 'tests', self.outside(), 'tests/test_o.py')

    def test_red_refuses_a_link_in_the_base_tree(self):
        from onecrew.v2 import reply_frame
        put(self.here / 'tests' / 'test_calc.py', TEST)
        real = os.path.realpath

        def linked(path, **more):       # as if the base tree held tests/test_calc.py as a link to its calc.py
            if Path(path).parts[-3:] == ('tree', 'tests', 'test_calc.py'): path = Path(path).parents[1] / 'calc.py'
            return real(path, **more)
        with mock.patch('os.path.realpath', linked), self.assertRaisesRegex(ValueError, 'base tree'):
            reply_frame.run_on_base(self.repo, self.base, ['tests/test_calc.py'], [PY, '-c', 'pass'], here=self.here)

    def test_time_limit_holds_when_a_grandchild_keeps_the_output(self):
        from onecrew.v2 import reply_frame
        run = "import subprocess, sys, time; subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(40)']); time.sleep(40)"
        start = time.monotonic()
        got, _ = reply_frame.run_tests([PY, '-c', run], str(self.tmp), 0.05)
        self.assertEqual((got['state'], time.monotonic() - start < 25), ('error', True))

    def editable(self, layout):
        """red with a .pth venv (an editable install); the fix is only in the working tree."""
        (self.repo / layout).mkdir()
        os.replace(self.repo / 'calc.py', self.repo / layout / 'calc.py')
        self.git('add', '-A'); self.git('commit', '-q', '-m', layout)
        put(self.repo / layout / 'calc.py', FIX)
        self.base, venv = 'HEAD', self.tmp / 'venv'
        subprocess.run([PY, '-m', 'venv', '--without-pip', str(venv)], check=True, capture_output=True, env=env())
        site = venv / 'Lib' / 'site-packages' if os.name == 'nt' else next(venv.glob('lib/python*/site-packages'))
        put(site / 'editable.pth', str(self.repo / layout) + '\n')
        return self.red(str(venv / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')), *UNIT)

    def test_red_runs_the_base_src_ahead_of_an_editable_install(self):
        rc, out = self.editable('src')
        self.assertEqual(rc, 0, out)
        self.assertIn('red ran=1 failures=1 errors=0', out)

    def test_red_refuses_a_module_of_the_working_tree(self):
        got = self.editable('lib')
        self.refused('working_code', got)
        self.assertIn('calc.py', got[1])


if __name__ == '__main__':
    unittest.main()
