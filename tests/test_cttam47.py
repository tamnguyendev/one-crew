"""CTTAM47: `onecrew init` puts no program from the temporary folder into the hooks of a repository that lives outside it: cleaning the
temporary folder would leave the hooks pointing at nothing. A program that stays, or a repository that is itself temporary, installs as before.

Every case runs the real command line (onecrew.cli.main) on real git repositories in a temporary folder, with HOME, LOCALAPPDATA, APPDATA,
CLAUDE_CONFIG_DIR and CLAUDE_PROJECT_DIR pointed there. "The temporary folder" of init is a subfolder `tam` of that folder, so a repository
beside it counts as one that stays. No Claude CLI, no provider, no network."""
import contextlib
import io
import json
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


class InitTempProgramTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True); self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        env = patch.dict(os.environ); env.start(); self.addCleanup(env.stop)
        os.environ.pop('ONECREW_LANG', None)
        for name in ('home', 'local', 'roaming', 'claude', 'away', 'tam', 'tam-khac', 'giu'): (self.base / name).mkdir()
        os.environ.update(HOME=str(self.base / 'home'), USERPROFILE=str(self.base / 'home'), LOCALAPPDATA=str(self.base / 'local'),
                          APPDATA=str(self.base / 'roaming'), CLAUDE_CONFIG_DIR=str(self.base / 'claude'), CLAUDE_PROJECT_DIR=str(self.base / 'away'))
        self.program = self.stub('giu')
        for target, name, value in ((install, 'installed_exe', lambda: self.program), (claude_cli, 'cli_argv', no_claude),
                                    (tempfile, 'tempdir', str(self.base / 'tam'))):
            patcher = patch.object(target, name, value); patcher.start(); self.addCleanup(patcher.stop)
        cwd = os.getcwd(); os.chdir(self.base / 'away'); self.addCleanup(os.chdir, cwd)
        self.state = self.base / 'state'
        self.repo = self.new_repo('repo')

    def stub(self, folder):
        exe = self.base / folder / ('onecrew.cmd' if os.name == 'nt' else 'onecrew')
        exe.parent.mkdir(parents=True, exist_ok=True); exe.write_text('stub\n'); exe.chmod(0o755)
        return exe

    def new_repo(self, name):
        path = self.base / name; path.mkdir()
        def git(*args): subprocess.run(['git', '-C', str(path), '-c', 'user.name=T', '-c', 'user.email=t@localhost', '-c', 'commit.gpgsign=false', *args],
                                       check=True, capture_output=True)
        git('init', '-q'); (path / 'a.txt').write_text('one\n'); git('add', '.'); git('commit', '-q', '-m', 'base')
        return path

    def init(self, project=None, *, yes=True, answer='y'):
        out = io.StringIO()
        args = ['--project', str(project or self.repo), '--state-root', str(self.state), 'init', *(['--yes'] if yes else [])]
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out), patch('builtins.input', lambda *a: (out.write(a[0] if a else ''), answer)[1]), \
                patch('sys.stdin', io.StringIO(answer + '\n')):
            try: code = cli.main(args)
            except SystemExit as stop: code = stop.code
        return code, out.getvalue()

    def tree(self):
        return sorted((str(p.relative_to(self.base)), p.read_bytes() if p.is_file() else None) for p in self.base.rglob('*'))

    def refused(self, **kwargs):
        before = self.tree()
        code, out = self.init(**kwargs)
        self.assertEqual(code, 2, out)
        self.assertEqual(self.tree(), before, 'init wrote something:\n' + out)
        self.assertIn(f'"{self.program}"', out)
        return out

    def written(self, project=None):
        root = project or self.repo
        code, out = self.init(root)
        self.assertIn(code, (0, 1), out)                      # 1: done, only the Claude CLI is missing
        data = json.loads((root / '.claude' / 'settings.local.json').read_text(encoding='utf-8'))
        commands = {h['command'] for entries in data['hooks'].values() for entry in entries for h in entry['hooks']}
        self.assertEqual(commands, {str(Path(self.program).resolve())}, out)      # the full path: every stub has the same name

    def test_a_temporary_program_is_refused_and_nothing_is_written(self):
        self.program = self.stub('tam')
        self.refused()

    def test_a_program_deep_in_the_temporary_folder_is_refused(self):
        self.program = self.stub('tam/run-1/venv/Scripts')
        self.refused()

    def test_without_yes_it_is_refused_before_any_question(self):
        self.program = self.stub('tam')
        self.assertNotIn('y/N', self.refused(yes=False))

    def test_hooks_that_stay_are_not_replaced_by_a_temporary_program(self):
        self.written()
        self.program = self.stub('tam')
        self.refused()

    def test_the_refusal_speaks_vietnamese_when_asked(self):
        os.environ['ONECREW_LANG'] = 'vi'
        self.program = self.stub('tam')
        out = self.refused()
        self.assertIn('Chưa ghi gì', out); self.assertIn('thư mục tạm', out)
        if os.environ.get('CTTAM47_NHIN'):
            import sys
            print('\nNHIN ' + out.strip().replace(str(self.base), '<thu>'), file=sys.__stderr__)

    def test_a_program_that_stays_installs(self):
        self.written()

    def test_a_folder_that_only_starts_like_the_temporary_one_installs(self):
        self.program = self.stub('tam-khac')
        self.written()

    def test_a_temporary_repository_takes_a_temporary_program(self):
        self.program = self.stub('tam')
        self.written(self.new_repo('tam/repo'))


if __name__ == '__main__':
    unittest.main()
