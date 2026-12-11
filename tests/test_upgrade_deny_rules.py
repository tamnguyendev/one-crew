"""#99: scripts/upgrade-onecrew.ps1 -Apply on a profile made before the Claude-settings deny rules (a 2.5.0.dev37-style user settings
file: the user hook, the observation deny rules, no Edit rule) finishes, and the deny rules it adds are the ones `hook user install` declares.
The profile is a temp folder (USERPROFILE, HOME, LOCALAPPDATA, APPDATA, TEMP); the settings file sits outside it (-SettingsFile)."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'upgrade-onecrew.ps1'


def version():
    import tomllib
    return tomllib.loads((ROOT / 'pyproject.toml').read_text(encoding='utf-8'))['project']['version']


@unittest.skipUnless(os.name == 'nt' and shutil.which('powershell'), 'Windows PowerShell only')
class UpgradeDenyRules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix='upgdeny-'))
        src, out = cls.tmp / 'src', cls.tmp / 'wheel'
        shutil.copytree(ROOT / 'onecrew', src / 'onecrew', ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        for name in ('pyproject.toml', 'README.md'): shutil.copyfile(ROOT / name, src / name)
        out.mkdir()
        built = subprocess.run([sys.executable, '-c', 'import sys; from setuptools import build_meta as b; print(b.build_wheel(sys.argv[1]))', str(out)],
                               cwd=str(src), capture_output=True, text=True, timeout=600)
        if built.returncode != 0: raise unittest.SkipTest('no wheel could be built here: ' + built.stderr[-300:])
        cls.wheel = out / built.stdout.strip().splitlines()[-1]
        cls.sha = hashlib.sha256(cls.wheel.read_bytes()).hexdigest()
        cls.install_root = cls.tmp / 'install'
        cls.home = cls.tmp / 'home'
        for d in (cls.home / '.claude', cls.tmp / 'local', cls.tmp / 'roaming', cls.tmp / 'temp'): d.mkdir(parents=True)
        cls.env = {k: v for k, v in os.environ.items() if k not in ('CLAUDE_CONFIG_DIR', 'PYTHONPATH')}
        cls.env.update(USERPROFILE=str(cls.home), HOME=str(cls.home), LOCALAPPDATA=str(cls.tmp / 'local'), APPDATA=str(cls.tmp / 'roaming'),
                       TEMP=str(cls.tmp / 'temp'), TMP=str(cls.tmp / 'temp'))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def upgrade(self, name, settings):
        folder = self.tmp / name
        folder.mkdir()
        path = folder / 'settings.json'
        path.write_text(json.dumps(settings, indent=2), encoding='utf-8')
        done = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(SCRIPT), '-Version', version(),
                               '-InstallRoot', str(self.install_root), '-SettingsFile', str(path), '-WheelFile', str(self.wheel), '-Sha256', self.sha,
                               '-PythonExe', sys.executable, '-Apply'], capture_output=True, text=True, env=self.env, timeout=900)
        return done, path

    def declared(self, path):
        python = self.install_root / ('runtime-' + version()) / 'Scripts' / 'python.exe'
        code = 'import json, os, sys; from pathlib import Path; from onecrew.v2 import hook_cli; print(json.dumps(hook_cli.user_deny_rules(Path(os.path.realpath(sys.argv[1])))))'
        return json.loads(subprocess.run([str(python), '-I', '-c', code, str(path)], capture_output=True, text=True, env=self.env, check=True).stdout)

    def test_a_dev37_profile_without_edit_rules_upgrades(self):
        observation = [f'{tool}(*hook {verb}*)' for tool in ('Bash', 'PowerShell') for verb in ('observe', 'sync')]
        old = r'C:\onecrew-old\runtime-2.5.0.dev37\Scripts\onecrew.exe'
        before = {'model': 'kept', 'permissions': {'allow': ['Read(*)'], 'deny': ['Bash(git push:*)', *observation]},
                  'hooks': {'PreToolUse': [{'matcher': '*', 'hooks': [{'type': 'command', 'command': old, 'args': ['hook', 'check', '--scope', 'user'], 'timeout': 30}]}]}}
        done, path = self.upgrade('dev37', before)
        said = done.stdout + done.stderr
        self.assertEqual(done.returncode, 0, said[-1500:])
        self.assertIn('DONE: OneCrew ' + version(), said)
        self.assertNotIn('an unexpected deny rule', said)
        after = json.loads(path.read_text(encoding='utf-8'))
        added = [r for r in after['permissions']['deny'] if r not in before['permissions']['deny']]
        self.assertTrue(any(r.startswith('Edit(') and r.endswith('/dev-mods/**)') for r in added), added)
        self.assertEqual(sorted(added), sorted(r for r in self.declared(path) if r not in before['permissions']['deny']))
        self.assertEqual(after['model'], 'kept')

    def test_b_first_install_adds_exactly_the_declared_rules(self):
        done, path = self.upgrade('again', {'permissions': {'deny': ['Bash(git push:*)']}})
        self.assertEqual(done.returncode, 0, (done.stdout + done.stderr)[-1500:])
        first = json.loads(path.read_text(encoding='utf-8'))['permissions']['deny']
        self.assertEqual(sorted(set(first) - {'Bash(git push:*)'}), sorted(self.declared(path)))


if __name__ == '__main__':
    unittest.main()
