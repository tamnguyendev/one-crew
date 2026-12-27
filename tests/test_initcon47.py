"""INITCON47: `onecrew init` writes only when the folder it is asked for IS the root of a git repository; from any folder below a root it
writes nothing and names both ways out. A root, a linked worktree and a subfolder with its own .git work as before; doctor still finds the root.

Every case runs the real command line (onecrew.cli.main) on real git repositories in a temporary folder, with HOME, LOCALAPPDATA, APPDATA,
CLAUDE_CONFIG_DIR and CLAUDE_PROJECT_DIR pointed there. No Claude CLI, no provider, no network."""
import contextlib
import io
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from onecrew import cli
from onecrew.ledger import LedgerError
from onecrew.v2 import claude_cli, install


def no_claude(*args, **kwargs): raise LedgerError('no Claude CLI in this test')


class InitFolderTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True); self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        env = patch.dict(os.environ); env.start(); self.addCleanup(env.stop)
        os.environ.pop('ONECREW_LANG', None)
        for name in ('home', 'local', 'roaming', 'claude', 'bin', 'away'): (self.base / name).mkdir()
        os.environ.update(HOME=str(self.base / 'home'), USERPROFILE=str(self.base / 'home'), LOCALAPPDATA=str(self.base / 'local'),
                          APPDATA=str(self.base / 'roaming'), CLAUDE_CONFIG_DIR=str(self.base / 'claude'), CLAUDE_PROJECT_DIR=str(self.base / 'away'))
        exe = self.base / 'bin' / ('onecrew.cmd' if os.name == 'nt' else 'onecrew')
        exe.write_text('stub\n'); exe.chmod(0o755)
        for target, name, value in ((install, 'installed_exe', lambda: exe), (claude_cli, 'cli_argv', no_claude)):
            patcher = patch.object(target, name, value); patcher.start(); self.addCleanup(patcher.stop)
        cwd = os.getcwd(); os.chdir(self.base / 'away'); self.addCleanup(os.chdir, cwd)
        self.state = self.base / 'state'
        self.repo = self.new_repo('repo')
        self.sub = self.repo / 'app' / 'deep'; self.sub.mkdir(parents=True)

    def git(self, path, *args):
        subprocess.run(['git', '-C', str(path), '-c', 'user.name=T', '-c', 'user.email=t@localhost', '-c', 'commit.gpgsign=false', *args],
                       check=True, capture_output=True)

    def new_repo(self, name):
        path = self.base / name; path.mkdir()
        self.git(path, 'init', '-q'); (path / 'a.txt').write_text('one\n'); self.git(path, 'add', '.'); self.git(path, 'commit', '-q', '-m', 'base')
        return path

    def run_cli(self, *args, answer='y'):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out), patch('builtins.input', lambda *a: (out.write(a[0] if a else ''), answer)[1]), \
                patch('sys.stdin', io.StringIO(answer + '\n')):
            try: code = cli.main(list(args))
            except SystemExit as stop: code = stop.code
        return code, out.getvalue()

    def init(self, project, *extra, yes=True):
        where_ = ['--project', str(project)] if project is not None else []
        return self.run_cli(*where_, '--state-root', str(self.state), 'init', *(['--yes'] if yes else []), *extra)

    def tree(self):
        return sorted((str(p.relative_to(self.base)), p.read_bytes() if p.is_file() else None)
                      for p in self.base.rglob('*'))                      # .git included: a refusal writes nothing there either

    def refused(self, project, shown, **kwargs):
        before = self.tree()
        code, out = self.init(project, **kwargs)
        self.assertEqual(code, 2, out)
        self.assertEqual(self.tree(), before, 'init wrote something:\n' + out)
        for text in (str(shown), str(self.repo), 'git init', '--project'): self.assertIn(text, out)

    def written(self, project, root, **kwargs):
        code, out = self.init(project, **kwargs)
        self.assertIn(code, (0, 1), out)                      # 1: done, only the Claude CLI is missing
        for rel in ('.claude/settings.local.json', '.onecrew/config.json'): self.assertTrue((root / rel).is_file(), out)

    def test_a_subfolder_is_refused_and_nothing_is_written(self):
        self.refused(self.sub, self.sub)

    def test_a_folder_that_does_not_exist_is_refused(self):
        self.refused(self.repo / 'typo', self.repo / 'typo')

    def test_without_project_the_session_folder_is_judged_the_same_way(self):
        os.environ['CLAUDE_PROJECT_DIR'] = str(self.sub)
        self.refused(None, self.sub)

    def test_without_yes_it_is_refused_before_any_question(self):
        self.refused(self.sub, self.sub, yes=False)

    def test_a_repository_already_set_up_is_not_touched_from_below(self):
        self.written(self.repo, self.repo)
        self.refused(self.sub, self.sub)

    def test_the_root_is_accepted_in_any_spelling(self):
        self.written(str(self.sub) + os.sep + '..' + os.sep + '..' + os.sep, self.repo)

    def test_a_linked_worktree_root_is_accepted(self):
        self.git(self.repo, 'worktree', 'add', '-q', str(self.base / 'wt'), '-b', 'wt')
        self.written(self.base / 'wt', self.base / 'wt')
        self.assertFalse((self.repo / '.claude').exists())

    def test_a_subfolder_with_its_own_repository_is_its_own_project(self):
        self.git(self.sub, 'init', '-q')
        self.written(self.sub, self.sub)
        self.assertFalse((self.repo / '.claude').exists()); self.assertFalse((self.repo / '.onecrew').exists())

    def test_doctor_still_finds_the_root_from_below(self):
        self.written(self.repo, self.repo)
        def doctor(project): return self.run_cli('--project', str(project), '--state-root', str(self.state), 'doctor')
        self.assertEqual(doctor(self.sub), doctor(self.repo))

    def test_the_refusal_speaks_vietnamese_when_asked(self):
        os.environ['ONECREW_LANG'] = 'vi'
        code, out = self.init(self.sub)
        self.assertEqual(code, 2, out); self.assertIn('Chưa ghi gì', out); self.assertIn('git init', out)


if __name__ == '__main__':
    unittest.main()
