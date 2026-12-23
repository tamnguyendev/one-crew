"""TESTTRUOC (V7): tests first. The user path: `onecrew testfirst cases|tests|red|green` in a temp repository."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
CASES = '```cases\n[{"id": "C1", "kind": "behavior", "given": "add 2 3", "expect": "5"},\n {"id": "C2", "kind": "owner_terminal", "given": "run the tool in a real terminal", "expect": "prints 5"}]\n```\n'
TEST = 'import unittest\nfrom calc import add\n\n\nclass T(unittest.TestCase):\n    def test_add(self):\n        self.assertEqual(add(2, 3), 5)\n'


def env():
    e = {k: v for k, v in os.environ.items() if not k.upper().startswith(('GIT_', 'CLAUDE', 'ONECREW_'))}
    e['PYTHONPATH'] = str(ROOT)
    return e


def onecrew(cwd, *args):
    done = subprocess.run([PY, '-B', '-m', 'onecrew', 'testfirst', *args], cwd=cwd, capture_output=True, text=True, encoding='utf-8', env=env(), timeout=300)
    return done.returncode, done.stdout + done.stderr


class TestFirst(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='tt-'))
        self.repo, self.here = self.tmp / 'repo', self.tmp / 'here'
        for top in (self.repo, self.here):      # a package, or the checkout's `tests` wins
            (top / 'tests').mkdir(parents=True); (top / 'tests' / '__init__.py').touch()
        g = lambda *a: subprocess.run(['git', '-C', str(self.repo), *a], check=True, capture_output=True, env=env())
        g('init', '-q'); g('config', 'user.name', 'T'); g('config', 'user.email', 't@l')
        (self.repo / 'calc.py').write_text('def add(a, b):\n    return a - b\n', encoding='utf-8')
        g('add', '.'); g('commit', '-q', '-m', 'base')
        self.base = g('rev-parse', 'HEAD').stdout.decode().strip()

    def tearDown(self): shutil.rmtree(self.tmp, ignore_errors=True)

    def answer(self, text):
        p = self.tmp / 'answer.txt'; p.write_text(text, encoding='utf-8'); return str(p)

    def test_cases_refuse_and_take(self):
        rc, out = onecrew(self.tmp, 'cases', '--file', self.answer(CASES))
        self.assertEqual(rc, 0, out); self.assertIn('owner_terminal 1', out)
        rc, out = onecrew(self.tmp, 'cases', '--file', self.answer(CASES.replace('owner_terminal', 'edge')))
        self.assertEqual((rc, '[no_owner_case]' in out), (1, True), out)
        rc, out = onecrew(self.tmp, 'cases', '--file', self.answer('no block'))
        self.assertIn('[no_block]', out)

    def test_tests_patch_only_under_tests(self):
        patch = '```diff\ndiff --git a/calc.py b/calc.py\n--- a/calc.py\n+++ b/calc.py\n@@ -1,2 +1,2 @@\n def add(a, b):\n-    return a - b\n+    return a + b\n```\n'
        rc, out = onecrew(self.tmp, 'tests', '--file', self.answer(patch))
        self.assertEqual((rc, '[outside_tests]' in out), (1, True), out)

    def red(self, test_text):
        (self.here / 'tests' / 'test_calc.py').write_text(test_text, encoding='utf-8')
        return onecrew(self.here, 'red', '--repo', str(self.repo), '--base', self.base, '--tests', 'tests/test_calc.py', '--', PY, '-B', '-m', 'unittest', 'tests.test_calc')

    def test_red_on_base_by_assert_then_green(self):
        (self.here / 'calc.py').write_text('def add(a, b):\n    return a + b\n', encoding='utf-8')     # the fix beside the tests is not what red runs
        rc, out = self.red(TEST)
        self.assertEqual(rc, 0, out); self.assertIn('red ran=1 failures=1 errors=0', out)
        rc, out = onecrew(self.here, 'green', '--', PY, '-B', '-m', 'unittest', 'tests.test_calc')
        self.assertEqual(rc, 0, out)

    def refused_link(self, at, target, rel):
        if os.name == 'nt' and target.is_dir():
            if subprocess.run(['cmd', '/c', 'mklink', '/J', str(at), str(target)], capture_output=True).returncode: self.skipTest('no junction here')
        else:
            try: os.symlink(os.path.relpath(target, at.parent), at)
            except OSError as error: self.skipTest(f'no symlink here: {error}')
        rc, out = onecrew(self.here, 'red', '--repo', str(self.repo), '--base', self.base, '--tests', rel, '--', PY, '-c', 'pass')
        self.assertEqual((rc, 'not a test file under' in out), (2, True), out)

    def outside(self):
        out = self.tmp / 'outside'; out.mkdir(); (out / 'test_o.py').write_text(TEST, encoding='utf-8'); return out

    def test_red_refuses_a_linked_test_file(self):
        self.refused_link(self.here / 'tests' / 'test_o.py', self.outside() / 'test_o.py', 'tests/test_o.py')

    def test_red_refuses_a_linked_folder_under_tests(self):
        self.refused_link(self.here / 'tests' / 'sub', self.outside(), 'tests/sub/test_o.py')

    def test_red_refuses_a_linked_tests_folder(self):
        shutil.rmtree(self.here / 'tests')
        self.refused_link(self.here / 'tests', self.outside(), 'tests/test_o.py')

    def two_suites(self, verb, first, *options):
        (self.here / 'tests' / 'test_calc.py').write_text(TEST, encoding='utf-8')
        (self.here / 'tests' / f'{first}.py').write_text('import no_such_module\n', encoding='utf-8')
        run = f"import unittest; [unittest.main(None, argv=['x', m], exit=False) for m in ('tests.{first}', 'tests.test_calc')]"
        return onecrew(self.here, verb, *options, '--', PY, '-B', '-c', run)

    def test_red_reads_every_summary(self):
        rc, out = self.two_suites('red', 'test_e', '--repo', str(self.repo), '--base', self.base, '--tests', 'tests/test_e.py', '--tests', 'tests/test_calc.py')
        self.assertEqual((rc, '[red_by_error] error ran=2 failures=1 errors=1' in out), (1, True), out)

    def test_green_reads_every_summary(self):
        (self.here / 'calc.py').write_text('def add(a, b):\n    return a + b\n', encoding='utf-8')
        rc, out = self.two_suites('green', 'test_e')
        self.assertEqual((rc, '[not_green] error ran=2 failures=0 errors=1' in out), (1, True), out)

    def test_tests_patch_headers_as_git_reads_them(self):
        head = '```diff\ndiff --git a/tests/test_a.py b/tests/test_a.py\n'
        removed = head + '--- a/tests/test_a.py\n+++ b/tests/test_a.py\n@@ -1,2 +1,2 @@\n--- an old comment\n x = 1\n+def test_a(): pass\n```\n'
        rc, out = onecrew(self.tmp, 'tests', '--file', self.answer(removed))
        self.assertEqual((rc, out.strip().split(' (')[0]), (0, 'tests tests/test_a.py'), out)
        bare = '```diff\n--- tests/calc.py\n+++ tests/calc.py\n@@ -1 +1 @@\n-x\n+def test_a(): pass\n```\n'
        moved = head + 'rename from tests/test_a.py\nrename to calc.py\n@@ -1 +1 @@\n-x\n+def test_a(): pass\n```\n'
        link = head + 'new file mode 120000\n--- /dev/null\n+++ b/tests/test_a.py\n@@ -0,0 +1 @@\n+def test_a(): pass\n```\n'
        for patch in (bare, moved, link):
            rc, out = onecrew(self.tmp, 'tests', '--file', self.answer(patch))
            self.assertEqual((rc, '[outside_tests]' in out), (1, True), out)

    def test_green_needs_a_clean_exit(self):
        fake = "print('Ran 1 test in 0.1s\\n\\nOK'); raise SystemExit(3)"
        rc, out = onecrew(self.tmp, 'green', '--', PY, '-c', fake)
        self.assertEqual((rc, '[not_green]' in out), (1, True), out)

    def editable(self, layout):
        """red with a .pth venv (an editable install); the fix is only in the working tree."""
        (self.repo / layout).mkdir()
        os.replace(self.repo / 'calc.py', self.repo / layout / 'calc.py')
        g = lambda *a: subprocess.run(['git', '-C', str(self.repo), *a], check=True, capture_output=True, env=env())
        g('add', '-A'); g('commit', '-q', '-m', layout)
        (self.repo / layout / 'calc.py').write_text('def add(a, b):\n    return a + b\n', encoding='utf-8')
        venv = self.tmp / 'venv'
        subprocess.run([PY, '-m', 'venv', '--without-pip', str(venv)], check=True, capture_output=True, env=env())
        site = venv / 'Lib' / 'site-packages' if os.name == 'nt' else next(venv.glob('lib/python*/site-packages'))
        (site / 'editable.pth').write_text(str(self.repo / layout) + '\n', encoding='utf-8')
        (self.here / 'tests' / 'test_calc.py').write_text(TEST, encoding='utf-8')
        python = venv / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
        return onecrew(self.here, 'red', '--repo', str(self.repo), '--base', 'HEAD', '--tests', 'tests/test_calc.py', '--',
                       str(python), '-B', '-m', 'unittest', 'tests.test_calc')

    def test_red_runs_the_base_src_ahead_of_an_editable_install(self):
        rc, out = self.editable('src')
        self.assertEqual(rc, 0, out)
        self.assertIn('red ran=1 failures=1 errors=0', out)
        self.assertNotIn('not checked', out)

    def test_red_refuses_a_module_of_the_working_tree(self):
        rc, out = self.editable('lib')
        self.assertEqual((rc, '[working_code]' in out, 'calc.py' in out), (1, True, True), out)

    def test_red_by_error_and_not_red_refused(self):
        rc, out = self.red('import unittest\nimport no_such_module\n\n\nclass T(unittest.TestCase):\n    def test_x(self):\n        self.assertTrue(True)\n')
        self.assertEqual((rc, '[red_by_error]' in out), (1, True), out)
        rc, out = self.red(TEST.replace('5)', '-1)'))
        self.assertEqual((rc, '[not_red]' in out), (1, True), out)


if __name__ == '__main__':
    unittest.main()
