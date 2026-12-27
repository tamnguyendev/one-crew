"""NHUONGMAY47: while a command check runs, the machine is marked busy; a heavy shell command of any session is told who is checking and
since when. Nothing is ever blocked. A light command, an idle machine, a dead holder, a trial in the temporary folder or a broken store
say nothing.

The hook cases run the real hook command line (hook_cli.main) on a real git repository. HOME, LOCALAPPDATA, APPDATA, CLAUDE_CONFIG_DIR and
the lease folder are inside one temporary folder; "the temporary folder" of the code under test is its subfolder `tam`, so what stands
beside it counts as real. No Claude CLI, no provider, no network."""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import onecrew
from onecrew import resource_lease
from onecrew.v2 import hook_cli

LIGHT = ['git status', 'grep -rn pytest tests/', 'cat kiem-rel46.py', 'python -m py_compile a.py', 'python -c "print(1)"', 'python script.py',
         'echo "python -m unittest"', 'pytest --version', 'onecrew plan digest', 'Get-Content kiem-x.py', 'docker ps']
HEAVY = ['python -m unittest discover', 'for m in a b; do python -m unittest x; done', 'D:\\rt\\python.exe -B -X utf8 -m unittest tests.test_x', 'pytest -q',
         'nice -n 19 $P -B -m unittest tests.test_a 2>&1 | grep OK', 'cd /d/x && python -I -B -X utf8 kiem-x.r3.py M1 --goc g.json',
         'python scripts/xep-hang.py cmd', 'onecrew --project . verdict run P M1', 'git clone -q a b', 'npm run build', 'flutter test',
         'TEMP=x timeout 500 python -m pytest', './gradlew assembleDebug']


class Machine(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True); self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        env = patch.dict(os.environ); env.start(); self.addCleanup(env.stop)
        for name in ('home', 'local', 'roaming', 'claude', 'tam', 'so', 'repo'): (self.base / name).mkdir()
        self.store = self.base / 'kho'
        os.environ.update(HOME=str(self.base / 'home'), USERPROFILE=str(self.base / 'home'), LOCALAPPDATA=str(self.base / 'local'),
                          APPDATA=str(self.base / 'roaming'), CLAUDE_CONFIG_DIR=str(self.base / 'claude'), ONECREW_LEASE_HOME=str(self.store),
                          CLAUDE_PROJECT_DIR=str(self.base / 'repo'), ONECREW_LANG='vi')
        patcher = patch.object(tempfile, 'tempdir', str(self.base / 'tam')); patcher.start(); self.addCleanup(patcher.stop)
        self.repo = self.base / 'repo'
        subprocess.run(['git', '-C', str(self.repo), 'init', '-q'], check=True, capture_output=True)

    def holders(self):
        return resource_lease.Leases(self.store, domain=[resource_lease.GRADING]).status(resource_lease.GRADING)['resources'][0]['holders']

    def mark(self, plan='P M1', state=None, pid=None):
        resource_lease.Leases(self.store, domain=[resource_lease.GRADING]).claim(
            resource_lease.GRADING, mode='read', plan=plan, state_root=state or self.base / 'so', project=self.base / 'du-an', ttl=3600, pid=pid)

    def hook(self, command, tool='Bash'):
        event = {'hook_event_name': 'PreToolUse', 'tool_name': tool, 'tool_input': {'command': command}, 'cwd': str(self.repo),
                 'session_id': 's1', 'tool_use_id': 't1'}
        stdin = type('In', (), {'buffer': io.BytesIO(json.dumps(event).encode('utf-8'))})()
        out, err = io.StringIO(), io.StringIO()
        with patch('sys.stdin', stdin), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = hook_cli.main(['--project', str(self.repo), 'hook', 'check'])
        return code, out.getvalue() + err.getvalue()

    def told(self, out): return 'máy đang chấm' in out

    def test_light_and_heavy_lines_are_told_apart(self):
        self.assertEqual([c for c in LIGHT if hook_cli.heavy(c)], [])
        self.assertEqual([c for c in HEAVY if not hook_cli.heavy(c)], [])

    def test_a_heavy_command_while_the_machine_is_marked_is_told_who_and_is_not_blocked(self):
        self.mark()
        for tool in ('Bash', 'PowerShell'):
            code, out = self.hook('python -m unittest discover', tool)
            self.assertEqual(code, 0, out)
            for text in ('máy đang chấm', 'P M1', 'du-an'): self.assertIn(text, out)
        if os.environ.get('NHUONGMAY47_NHIN'): print('\nNHIN ' + out.strip(), file=sys.__stderr__)

    def test_a_light_command_during_a_check_is_silent(self):
        self.mark()
        code, out = self.hook('git status')
        self.assertEqual((code, self.told(out)), (0, False), out)

    def test_an_idle_machine_says_nothing_and_no_store_is_made(self):
        self.assertTrue(hook_cli.heavy('pytest -q'))
        code, out = self.hook('pytest -q')
        self.assertEqual((code, self.told(out), self.store.exists()), (0, False, False), out)

    def test_a_holder_whose_process_is_gone_is_not_named(self):
        child = subprocess.Popen([sys.executable, '-I', '-c', 'import sys; sys.stdin.read()'], stdin=subprocess.PIPE)
        self.addCleanup(lambda: child.poll() is None and child.kill())
        self.mark(pid=child.pid)
        self.assertTrue(self.told(self.hook('pytest -q')[1]))
        child.stdin.close(); child.wait(timeout=30)
        self.assertFalse(self.told(self.hook('pytest -q')[1]))

    def test_a_trial_in_the_temporary_folder_is_not_named(self):
        self.mark(state=self.base / 'tam' / 'so')
        self.assertFalse(self.told(self.hook('pytest -q')[1]))

    def test_a_broken_store_blocks_nothing_and_says_nothing(self):
        self.assertTrue(hook_cli.heavy('pytest -q'))
        self.store.mkdir(); (self.store / 'leases.json').write_text('{', encoding='utf-8')
        code, out = self.hook('pytest -q')
        self.assertEqual((code, self.told(out)), (0, False), out)

    def test_a_reminder_that_cannot_load_or_fails_is_silent_and_blocks_stay(self):
        self.assertTrue(hook_cli.heavy('pytest -q'))
        self.mark()
        written = (self.base / 'claude' / 'projects' / 'p' / 's.jsonl').as_posix()
        kept = onecrew.resource_lease
        with patch.dict(sys.modules, {'onecrew.resource_lease': None}):          # the import inside the hook now raises
            del onecrew.resource_lease
            try:
                code, out = self.hook('pytest -q')
                self.assertEqual((code, self.told(out)), (0, False), out)
                code, out = self.hook(f'pytest -q > "{written}"')
                self.assertEqual(code, 2, out)
                self.assertIn('Blocked by OneCrew', out)
            finally: onecrew.resource_lease = kept
        with patch.object(resource_lease, 'busy_note', side_effect=RuntimeError('broken')):
            self.assertEqual(self.hook('pytest -q'), (0, ''))

    def test_a_reminder_that_is_too_slow_is_dropped(self):
        self.assertTrue(hook_cli.heavy('pytest -q'))
        gate = threading.Event(); self.addCleanup(gate.set)
        with patch.object(hook_cli, 'BUSY_SECONDS', 0.2), patch.object(resource_lease, 'busy_note', lambda project: gate.wait(20) and 'máy đang chấm'):
            started = time.monotonic()
            code, out = self.hook('pytest -q')
        self.assertEqual((code, self.told(out)), (0, False), out)
        self.assertLess(time.monotonic() - started, 10)

    def test_the_reminder_guard_does_not_hide_the_error_of_another_check(self):
        self.assertTrue(hook_cli.heavy('pytest -q'))
        with patch.object(hook_cli, 'transcript_written', side_effect=RuntimeError('another check')):
            with self.assertRaisesRegex(RuntimeError, 'another check'): self.hook('pytest -q')

        def guard(): raise RuntimeError('the hook guard')
        with self.assertRaisesRegex(RuntimeError, 'the hook guard'):
            hook_cli.busy_reminder({'tool_name': 'Bash', 'tool_input': {'command': 'pytest -q'}}, guard)

    def test_a_check_marks_the_machine_while_it_runs_and_clears_it_after(self):
        with resource_lease.grading(self.base / 'so', 'P', 'M1', 5, project=self.base / 'du-an'):
            self.assertEqual([h['plan'] for h in self.holders()], ['P M1'])
        self.assertEqual(self.holders(), [])
        with self.assertRaises(KeyError):
            with resource_lease.grading(self.base / 'so', 'P', 'M1', 5): raise KeyError('the check failed to run')
        self.assertEqual(self.holders(), [])

    def test_a_second_check_runs_and_is_told_about_the_first(self):
        self.mark('Q M2')
        err = io.StringIO()
        with contextlib.redirect_stderr(err), resource_lease.grading(self.base / 'so', 'P', 'M1', 5):
            self.assertEqual(len(self.holders()), 2)
        self.assertIn('Q M2', err.getvalue())

    def test_the_grading_run_marks_the_machine_around_the_command(self):
        from onecrew.v2 import donrac, goal_exchange, verdict
        ledger = type('L', (), {'state_root': self.base / 'so', 'project': self.base / 'du-an'})()
        milestone = {'id': 'M1', 'verifier': {'type': 'command', 'config': {'max_minutes': 5}}}
        judged = ({'name': 'P', 'selector': 'P'}, 1, {'milestones': [milestone]}, 'sha', {}, None, None)
        seen = []

        def ran(*args, **kwargs):
            seen.extend(h['plan'] for h in self.holders())
            raise KeyError('stop after the check')

        stubs = [(donrac, 'low_disk', None), (verdict, '_resume_closure', None), (verdict.plans, 'mark_epoch', None),
                 (verdict.plans, 'judged_write', judged), (verdict.plans, '_inputs_unsupported', None), (goal_exchange, 'refuse_changed_files', None),
                 (verdict, '_directory', self.base), (verdict.namespaces, 'has_capability', False), (verdict, 'reconcile', None),
                 (verdict, '_check_request', None), (verdict, '_begin_run', 'r1'), (verdict, '_mark', None), (verdict, '_abandon_own', None),
                 (verdict.contracts, 'delivery_milestone', 'MD'), (verdict.contracts, 'verifier_inputs', [])]
        for owner, name, value in stubs:
            patcher = patch.object(owner, name, return_value=value); patcher.start(); self.addCleanup(patcher.stop)
        with patch.object(verdict.command, 'run', side_effect=ran), self.assertRaisesRegex(KeyError, 'stop after'):
            verdict.run(ledger, 'P', 'M1')
        self.assertEqual(seen, ['P M1'])
        self.assertEqual(self.holders(), [])

    def test_a_trial_check_marks_nothing(self):
        with resource_lease.grading(self.base / 'tam' / 'so', 'P', 'M1', 5): pass
        self.assertFalse(self.store.exists())

    def test_a_check_runs_as_without_the_mark_when_the_mark_is_broken(self):
        from onecrew.v2 import verdict
        ledger = type('L', (), {'state_root': self.base / 'so', 'project': self.base / 'du-an'})()
        ran = []

        def check(label):
            with verdict._grading_mark(ledger, 'P', 'M1', 5): ran.append(label)

        def own_error_passes():
            with self.assertRaisesRegex(KeyError, 'own'):
                with verdict._grading_mark(ledger, 'P', 'M1', 5): raise KeyError('own')

        kept = onecrew.resource_lease
        with patch.dict(sys.modules, {'onecrew.resource_lease': None}):          # the import now raises
            del onecrew.resource_lease
            try: check('no module'); own_error_passes()
            finally: onecrew.resource_lease = kept
        for name in ('grading', 'Leases', '_grading_holders'):
            with patch.object(resource_lease, name, side_effect=RuntimeError('broken')): check(name); own_error_passes()
        with patch.object(resource_lease.Leases, 'release', side_effect=RuntimeError('broken')): check('release'); own_error_passes()
        self.assertEqual(ran, ['no module', 'grading', 'Leases', '_grading_holders', 'release'])
        self.store.joinpath('leases.json').unlink(missing_ok=True)
        with verdict._grading_mark(ledger, 'P', 'M1', 5): self.assertEqual([h['plan'] for h in self.holders()], ['P M1'])
        self.assertEqual(self.holders(), [])

    def test_a_broken_store_never_stops_the_check(self):
        self.store.mkdir(); (self.store / 'leases.json').write_text('{', encoding='utf-8')
        ran = []
        with resource_lease.grading(self.base / 'so', 'P', 'M1', 5): ran.append(True)
        self.assertEqual(ran, [True])


if __name__ == '__main__':
    unittest.main()
