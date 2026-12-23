"""HOOKPS (#106): `onecrew hook check` and a PowerShell write to a path held in a variable. The hook input goes in on stdin, as Claude Code sends it."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAIN = r'D:\x\tam\thong-tin.xml'
WRITE = "\n'a' | Out-File $p"


class HookPowerShellVariable(unittest.TestCase):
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

    def refused_as_unresolved(self, commands):
        for command in commands:
            with self.subTest(command=command):
                code, err = self.check(command)
                self.assertEqual(code, 2, err)
                self.assertIn('cannot tell', err)
                self.assertNotIn('is a Claude session transcript', err)

    def test_variable_set_to_a_plain_file_is_let_through(self):
        for command in (f"$p = '{PLAIN}'\nGet-Date | Export-Clixml $p\nRemove-Item -Recurse -Force (Split-Path $p)",
                        r"$script:SlackLuu = 'D:\x\y.xml'" + "\n'a' | Export-Clixml $script:SlackLuu",
                        r'$f = "D:\x\y.txt"' + "\nSet-Content -Path $f -Value a",
                        f"# luu thong tin\n$f = '{PLAIN}'   # tep tam\nif (Test-Path $f) {{ Remove-Item $f }}\ngit status 2>&1\n'a' > $f\nWrite-Host \"da luu $f\""):
            with self.subTest(command=command):
                code, err = self.check(command)
                self.assertEqual(code, 0, err)

    def test_variable_set_to_a_transcript_names_the_real_path(self):
        code, err = self.check(f"$f = '{self.jsonl}'\n'a' | Out-File $f")
        self.assertEqual(code, 2)
        self.assertIn(str(self.jsonl), err)
        self.assertNotIn('cannot tell', err)

    def test_unreadable_variable_is_blocked_without_calling_it_a_transcript(self):
        self.refused_as_unresolved(("$p = Read-Host 'path'" + WRITE, "'a' | Out-File $env:SOME_PATH"))

    def test_a_file_or_block_run_with_the_call_or_dot_operator_leaves_variables_unresolved(self):
        one = f"$p = '{PLAIN}'\n"
        self.refused_as_unresolved(one + run + WRITE for run in (
            r'& .\set.ps1', r"& 'D:\x\set.ps1'", '& $block', "& { $global:p = 'x' }", '& (Get-Item x)',
            r'. .\set.ps1', '. $block', ". { $p = 1 }", r".'D:\x\set.ps1'", r'if ($x) { . .\set.ps1 }', r'return . .\set.ps1', r'$null = . .\set.ps1',
            r'Get-Date | . $block', r'.\set.ps1', r'D:\x\set.ps1', r'7z.ps1'))

    def test_other_ways_to_change_the_variable_leave_it_unresolved(self):
        one = f"$p = '{PLAIN}'\n"
        other = f"'{self.jsonl}'"
        self.refused_as_unresolved(one + change + WRITE for change in (
            f'$P = {other}', f'$script:p = {other}', f'${{p}} = {other}', f'$p, $q = {other}, 1', f'($p), $q = {other}, 1', f'($p) = {other}',
            f'$p <# c #> = {other}', f'$p `\n= {other}', f'sv p {other}', f'set p {other}', f"sv ('P'.ToLower()) {other}", f'sv ([char]112) {other}',
            f'S`V p {other}', f'sal zz Set-Variable\nzz p {other}', f'$variable:p = {other}', f"Set-Item variable:p {other}", f"Set-Content * {other}\nsv x 1",
            f'Write-Output {other} -ov p', f'{other} | Tee-Object -Variable p', f'Write-Output {other} -PipelineVariable p', f'ni ($d + $n) -Value {other}',
            f"{other} | New-Item $d", f'ni "$d$n" -Target {other}', f'gi "$d$n" | % set_Value {other}', 'data p { 1 }', '2>$null . $x',
            '$a = \'vari\'; $b = \'able:\'; sl "$a$b"; sc -Pat * 1', "$a = 'vari'; $b = 'able:'; sc -Pat $a$b -Value 1", '$x = @{OutVariable = 1}', '$ExecutionContext.InvokeCommand.InvokeScript($t)', "$s.'Invoke'()",
            '[scriptblock]::Create($t).Invoke()', 'Invoke-Expression $t', 'iex $t', 'ipmo D:\\x\\m.psm1', 'Set-Content function:Get-Date $t',
            f"powershell -c 'sv p 1'", f'$x = "a\\"; sv ([char]112) {other}; "b"', f'Write-Host x# \'\nsv q 1 # \'', '$x = \u2019a\u2019'))

    def test_a_variable_changed_again_is_not_trusted(self):
        for command in (f"$p = 'D:\\x\\y.xml'\n$p = '{self.jsonl}'" + WRITE,
                        "$p = 'D:\\x\\y'\n$p += '.jsonl'" + WRITE,
                        f"foreach ($f in 'D:\\x\\y.xml', '{self.jsonl}') {{ 'a' | Out-File $f }}",
                        f"$p = 'D:\\x\\y.xml'\nfunction ghi($p) {{ 'a' > $p }}\nghi '{self.jsonl}'"):
            with self.subTest(command=command):
                self.assertEqual(self.check(command)[0], 2)

    def test_literal_transcript_path_stays_blocked(self):
        code, err = self.check(f"'a' | Out-File '{self.jsonl}'")
        self.assertEqual(code, 2)
        self.assertIn(str(self.jsonl), err)


if __name__ == '__main__':
    unittest.main()
