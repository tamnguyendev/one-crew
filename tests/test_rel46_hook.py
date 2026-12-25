"""REL46 (HOOKPS #106): `onecrew hook check` trusts a PowerShell variable only when the whole command fits the small grammar. The cases come from the
HOOKPS hand-over (XONG-ma A-F, GHI-CHU): each change between the assignment and the write is "cannot tell"; the plain uses still pass."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAFE = 'D:\\x\\tam\\thong-tin.xml'
SET = f"$p = '{SAFE}'\n"
WRITE = "\n'a' | Out-File $p"


class Rel46HookVariable(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name) / 'home'
        self.project = Path(self.tmp.name) / 'proj'
        self.home.mkdir(); self.project.mkdir()
        self.jsonl = self.home / '.claude' / 'projects' / 'p1' / 's1.jsonl'

    def tearDown(self):
        self.tmp.cleanup()

    def check(self, command):
        env = {k: v for k, v in os.environ.items() if not k.startswith(('CLAUDE', 'ONECREW_'))}
        env.update(HOME=str(self.home), USERPROFILE=str(self.home), PYTHONPATH=str(ROOT), PYTHONUTF8='1')
        event = {'tool_name': 'PowerShell', 'tool_input': {'command': command}, 'cwd': str(self.project), 'tool_use_id': 'toolu_t'}
        done = subprocess.run([sys.executable, '-B', '-m', 'onecrew', '--project', str(self.project), '--state-root', str(Path(self.tmp.name) / 'state'),
                               'hook', 'check', '--scope', 'user'], input=json.dumps(event).encode('utf-8'), capture_output=True, env=env, cwd=self.project, timeout=120)
        return done.returncode, done.stderr.decode('utf-8', 'replace')

    def unresolved(self, changes, write=WRITE):
        for change in changes:
            with self.subTest(change=change):
                code, err = self.check(SET + change + write)
                self.assertEqual(code, 2, err)
                self.assertIn('cannot tell', err)

    def test_a_list_assignment(self):
        j = str(self.jsonl)
        self.unresolved((f"$p,\n$q = '{j}', 1", f"$p, # c\n$q = '{j}', 1", f"$p,\n\n$q = '{j}', 1", f"$script:p,\n$q = '{j}', 1", f"if ($true) {{\n$p,\n$q = '{j}', 1\n}}"))

    def test_b_built_names_and_providers(self):
        self.unresolved(("$d = 'vaXiable:p' -ireplace 'X','r'\nsc $d x", "$d = 'vaXiable:p' -creplace 'X','r'\nni $d -Force", "$d = 'variable:p' -isplit ','\nsc $d x",
                         '$d = Get-Content d.txt\nsc $d x', '$d = Get-Content d.txt\nni $d -Force', '$d = Get-Content d.txt\nsl $d\nsc p x',
                         'gi (Get-Content d.txt) | sc -Value x', 'Get-Content d.txt | Set-Content -Value x', 'cd $d\nSet-Content p x', "sc 'variable:p' x",
                         "Set-Content 'env:PATH' x\ngit status"))

    def test_c_unfinished_lines_and_a_second_assignment(self):
        self.unresolved(("$p = 'D:\\other'", "$q = 'a' +", 'Write-Output x |', 'git status `', 'Write-Host (', "Set-Content 'a' -Value $p,"))

    def test_d_a_next_line_that_continues_the_assignment(self):
        self.unresolved(('| Join-Path x y', '|% { $_ }', '&& git status', '.Trim()', '[0]', "-replace 'safe','x'", '-f 1', "+ '.jsonl'", ", 'x'", "?? 'x'"))

    def test_e_changes_of_the_variable(self):
        self.unresolved(('$p--', '-- $p', '--$p', '($p)--', '$p++', '$p -= 1', '$p.x = 1', '$p[0] = 1', '$using:p = 1', '"$($p)"', 'Write-Host "$($p)"', '$p.Trim()',
                         'Get-Date -OutVar p', "Write-Output 'b' -OutVar p"))

    def test_reserved_names_are_not_trusted(self):
        for name in ('HOME', 'PSHOME', 'PWD', 'true', 'PROFILE', 'ErrorActionPreference', 'OFS', 'script:Home'):
            with self.subTest(name=name):
                code, err = self.check(f"${name} = '{SAFE}'\n'a' | Out-File ${name}")
                self.assertEqual(code, 2, err)

    def test_wildcards_providers_and_other_line_separators(self):
        self.unresolved(("cd 'D:\\x\\*'", "Set-Content 'Variabl?::p' x", "cd 'FileSystem::D:\\x'", "Write-Host 'a'\u2028$p = 'x'", "Write-Host 'a'\u2029$p = 'x'",
                         "Write-Host 'a'\x85$p = 'x'"))

    def test_removing_the_parent_of_a_projects_file(self):
        code, err = self.check(f"$p = '{self.jsonl}'\nRemove-Item -Recurse -Force (Split-Path $p)")
        self.assertEqual(code, 2, err)

    def test_f_plain_uses_still_pass(self):
        for command in (SET + '\n# luu\nGet-Date | Export-Clixml $p', SET + "$q = 'D:\\x\\b.txt'" + WRITE,
                        SET.replace('\n', '\r\n') + "git status --porcelain 2>&1 # xem\r\n'a' | Out-File $p",
                        SET + "if (Test-Path $p) { Remove-Item -Force $p }\n'a' >> $p"):
            with self.subTest(command=command):
                code, err = self.check(command)
                self.assertEqual(code, 0, err)


if __name__ == '__main__':
    unittest.main()
