"""INITWT (issue #101): a linked git worktree of a checkout that ran `onecrew init` finds that checkout's state root and hook.

Every case builds real git repositories, HOME, USERPROFILE, LOCALAPPDATA, APPDATA, CLAUDE_CONFIG_DIR and the ledger in a temporary folder. The AI session
is made by patching ownership.in_ai_session. No provider and no network is used."""
import contextlib
import datetime as dt
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from onecrew import cli
from onecrew.ledger import Ledger
from onecrew.v2 import chat_approval, hook_cli, install, ownership, plan as plans, where
from tests.v2_fixture import plan_json

WORDS = 'Toi dong y ban nay'
SESSION = 'sess-wt-1'
CLOCK = dt.datetime(2026, 1, 2, 3, 4, 5, tzinfo=dt.timezone.utc)
# init writes the owner rules into the state root, so a plan needs the owner part (lint.owner_view)
SHOWN = {'request': 'Làm thử một việc nhỏ.', 'user_sees': ['Bạn thấy việc nhỏ đã xong.'], 'acceptance_steps': ['Bạn xem kết quả và đồng ý.'],
         'not_doing': 'Không làm gì khác.'}


def contract():
    """The smallest plan that passes step 0 once the owner rules exist: the owner part, the origin and a source on every item."""
    value = plan_json(presentation=SHOWN, origin={'by': 'owner', 'at': '2026-01-02', 'quote': 'lam thu mot viec nho'})
    value['items'] = [dict(item, source='origin') for item in value['items']]
    return value


class Base(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True); self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.home, self.config = self.base / 'home', self.base / 'claude-config'
        self.home.mkdir(); self.config.mkdir()
        env = patch.dict(os.environ); env.start(); self.addCleanup(env.stop)
        os.environ.pop('ONECREW_LANG', None)
        os.environ.update(HOME=str(self.home), USERPROFILE=str(self.home), LOCALAPPDATA=str(self.base / 'local'), APPDATA=str(self.base / 'roaming'),
                          CLAUDE_CONFIG_DIR=str(self.config), CLAUDE_CODE_SESSION_ID=SESSION)
        self.exe, self.user_exe = self.stub(self.base / 'bin'), self.stub(self.base / 'userbin')
        self.ai = True
        for target, name, value in ((ownership, 'in_ai_session', lambda: self.ai), (ownership, 'declared_ai_actor', lambda: False),
                                    (ownership, 'started_by_check', lambda: False), (install, 'installed_exe', lambda: self.exe),
                                    (hook_cli, 'now', lambda: CLOCK.isoformat(timespec='seconds'))):
            patcher = patch.object(target, name, value); patcher.start(); self.addCleanup(patcher.stop)

    @staticmethod
    def stub(folder):
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / ('onecrew.cmd' if os.name == 'nt' else 'onecrew')
        path.write_bytes(b'@exit /b 0\r\n' if os.name == 'nt' else b'#!/bin/sh\nexit 0\n')
        path.chmod(0o755)
        return path

    def git(self, path, *args):
        return subprocess.check_output(['git', '-C', str(path), *args], stderr=subprocess.PIPE).decode().strip()

    def repo(self, name):
        path = self.base / name
        path.mkdir()
        for args in (('init', '-q'), ('config', 'user.name', 'T'), ('config', 'user.email', 't@localhost')): self.git(path, *args)
        (path / 'a.txt').write_text('one\n')
        self.git(path, 'add', '.'); self.git(path, 'commit', '-q', '-m', 'base')
        return path

    def worktree(self, main, name='wt'):
        self.git(main, 'worktree', 'add', '-q', str(self.base / name), '-b', name)
        return (self.base / name).resolve()

    def focus(self, path):
        os.environ['CLAUDE_PROJECT_DIR'] = str(path)

    def enter(self, path):
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(path)

    def write_json(self, path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value), encoding='utf-8')

    def user_hook(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), patch.object(ownership, 'claude_session', lambda: False):      # the owner installs it, not a session
            code = install.user_hook('install', self.config / 'settings.json', self.user_exe)
        self.assertEqual(code, 0, out.getvalue())
        self.assertEqual(install.check_user_hook()[0], 'PASS')

    def scene(self, user=True):
        """A main checkout that ran `onecrew init`, its state root S, and a linked worktree W of it."""
        self.main, self.S = self.repo('main'), self.base / 'state'
        self.focus(self.main)
        out = io.StringIO()
        self.ai = False
        with contextlib.redirect_stdout(out):
            code = install.init(project=self.main, state_root=self.S, yes=True, exe=self.exe, claude=lambda: ('ok', 'claude', ''), lang='en')
        self.ai = True
        self.assertIn(code, (0, 1), out.getvalue())
        self.assertTrue(where.config_file(self.main).is_file())
        self.assertTrue((self.main / '.claude' / 'settings.local.json').is_file())
        self.assertIsNotNone(where.registered_state_root(self.main))
        self.W = self.worktree(self.main)
        self.focus(self.W)
        if user: self.user_hook()
        else: (self.config / 'settings.json').unlink(missing_ok=True)

    def hook_line(self, project, state):
        for level, name, detail in install.doctor_facts(project, state, claude=None):
            if name == install.t('doctor.hook'): return level, detail
        self.fail('doctor has no hook line')

    def linked(self, path):
        found = getattr(where, 'linked_main', None)
        return found(path) if found else None

    def run_cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = cli.main(['--project', str(self.W), '--state-root', str(self.S), *args])
        return code, out.getvalue()


class Inherits(Base):
    def setUp(self):
        super().setUp()
        self.scene()

    def test_a1_worktree_inherits_state_root(self):
        self.assertEqual(where.configured_state_root(self.W), self.S)

    def test_a2_hook_state_root_and_plan_copy_restored(self):
        plans.propose(Ledger(self.W, self.S), 'P1', contract(), 'claude')
        self.ai = False
        for argv in (('approve', 'P1', '--reference', 'owner terminal'), ('enforce', 'P1')):
            code, out = self.run_cli('owner', *argv)
            self.assertEqual(code, 0, out)
        self.ai = True
        exported = self.W / '.onecrew' / 'active-plan.json'
        self.assertTrue(exported.is_file())
        shutil.rmtree(self.W / '.onecrew')
        self.enter(self.W)
        args = types.SimpleNamespace(project=str(self.W), state_root=None)
        self.assertEqual(hook_cli.hook_state_root(args, self.W), self.S)
        self.assertEqual(hook_cli.govern(*hook_cli.locate(args, {}))[3], 'restored')
        self.assertTrue(exported.is_file())

    def test_a3_doctor_hook_pass_with_user_hook(self):
        self.assertEqual(self.hook_line(self.W, self.S)[0], 'PASS')

    def test_a4_check_settings_and_doctor_accept_main_ask(self):
        self.enter(self.W)                  # the cwd is searched too: only W and the temporary main may hold the ask rule
        try:
            chat_approval.check_settings(self.W)
        except chat_approval.Refused as error:
            self.fail(f'check_settings refused the worktree: {error}')
        try:
            chat_approval.check_doctor(self.W, self.S)
        except chat_approval.Refused as error:
            self.fail(f'check_doctor refused the worktree: {error}')

    def test_a5_state_root_for_matches_main(self):
        self.assertEqual(where.state_root_for(self.W), self.S)

    def test_a6_chat_approval_succeeds_in_worktree(self):
        self.enter(self.W)
        ledger = Ledger(self.W, self.S)
        plans.propose(ledger, 'P1', contract(), 'claude')
        stamp = (CLOCK - dt.timedelta(minutes=2)).isoformat(timespec='milliseconds').replace('+00:00', 'Z')
        entry = {'type': 'user', 'timestamp': stamp, 'sessionId': SESSION, 'promptSource': 'sdk', 'turnOrigin': 'human',
                 'message': {'role': 'user', 'content': WORDS}}
        for folder in (self.home / '.claude', self.config):
            transcript = folder / 'projects' / 'proj' / (SESSION + '.jsonl')
            transcript.parent.mkdir(parents=True, exist_ok=True)
            transcript.write_text(json.dumps(entry) + '\n', encoding='utf-8')
        command = (f'onecrew --project "{self.W.as_posix()}" --state-root "{self.S.as_posix()}" owner approve P1 '
                   f'--revision 1 --reference "{WORDS}"')
        event = json.dumps({'session_id': SESSION, 'tool_use_id': 'toolu_1', 'cwd': str(self.W), 'tool_name': 'Bash', 'tool_input': {'command': command}})
        stdin = type('In', (), {'buffer': io.BytesIO(event.encode('utf-8'))})()
        with patch.object(sys, 'stdin', stdin), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            hook_cli.main(['hook', 'check'])
        code, out = self.run_cli('owner', 'approve', 'P1', '--revision', '1', '--reference', WORDS)
        self.assertEqual(code, 0, out)
        with ledger.transaction() as conn:
            task = plans.derive(ledger, conn, 'P1')['task_id']
        approved = [e['payload'] for e in ledger.events(task) if e['kind'] == 'plan.approved']
        self.assertEqual([p['by'] for p in approved], ['owner'])


class Controls(Base):
    def test_c1_own_config_wins(self):
        self.scene()
        s2 = self.base / 'state2'
        self.write_json(where.config_file(self.W), {'state_root': str(s2)})
        where.register_project(self.W, s2)
        self.write_json(self.W / '.claude' / 'settings.local.json', install.merge_settings({}, hook_cli.portable_settings(self.exe, s2)))
        self.assertEqual(where.configured_state_root(self.W), s2)
        detail = self.hook_line(self.W, s2)[1].replace('\\', '/').lower()
        self.assertIn(self.W.as_posix().lower(), detail)
        self.assertNotIn(self.main.as_posix().lower(), detail)

    def test_c2_plain_repo_without_config_unchanged(self):
        plain = self.repo('plain')
        self.focus(plain); self.user_hook()
        self.assertIsNone(where.configured_state_root(plain))
        self.assertEqual(self.hook_line(plain, self.base / 'state')[0], 'FAIL')

    def test_c3_worktree_of_uninitialised_main(self):
        main = self.repo('uninit')
        wt = self.worktree(main, 'wt-u')
        self.focus(wt); self.user_hook()
        self.assertIsNone(where.configured_state_root(wt))
        self.assertEqual(self.hook_line(wt, self.base / 'state')[0], 'FAIL')

    def test_c4_no_inheritance_across_repositories(self):
        self.scene()
        other = self.repo('other')
        wt = self.worktree(other, 'wt-b')
        self.assertIsNone(where.configured_state_root(wt))
        self.assertIsNone(where.state_root_for(wt))
        self.assertTrue((wt / '.git').is_file())                                  # a real linked worktree, of B
        expected = other.resolve() if getattr(where, 'linked_main', None) else None  # the base has no linked_main: no inheritance at all there
        self.assertEqual(self.linked(wt), expected)                                 # B's main checkout, never A's
        self.assertNotEqual(self.linked(wt), self.main)

    def test_c5_forged_and_odd_git_files(self):
        self.scene()
        forged, odd, separate, bare = (self.base / name for name in ('forged', 'odd', 'separate', 'bare.git'))
        for folder in (forged, odd, separate, bare): folder.mkdir()
        (forged / '.git').write_text((self.W / '.git').read_text(encoding='utf-8'), encoding='utf-8')     # the gitdir of a real worktree, whose gitdir file names another .git
        (self.base / 'odd-gitdir').mkdir()
        (self.base / 'odd-gitdir' / 'HEAD').write_text('ref: refs/heads/x\n')
        (odd / '.git').write_text(f'gitdir: {self.base / "odd-gitdir"}\n', encoding='utf-8')       # no commondir, as in a submodule
        self.git(separate, 'init', '-q', '--separate-git-dir', str(self.base / 'separate-gitdir'))
        self.git(bare, 'init', '-q', '--bare')
        for folder in (forged, odd, separate, bare):
            with self.subTest(folder=folder.name):
                self.assertIsNone(self.linked(folder))
                self.assertIsNone(where.configured_state_root(folder))

    def test_c6_registry_mismatch_blocks_inheritance(self):
        self.scene()
        where.registry_file().unlink()
        self.assertIsNone(where.configured_state_root(self.W))
        where.register_project(self.main, self.base / 'elsewhere')
        self.assertIsNone(where.configured_state_root(self.W))

    def assert_denied(self):
        self.assertEqual(self.hook_line(self.W, self.S)[0], 'FAIL')
        with self.assertRaises(chat_approval.Refused):
            chat_approval.check_doctor(self.W, self.S)

    def test_c7_user_hook_missing_or_broken_still_fails(self):
        self.scene(user=False)
        self.assert_denied()
        (self.config / 'settings.json').write_text('{not json', encoding='utf-8')
        self.assert_denied()

    def test_c8_stale_main_hook_and_broken_worktree_settings_fail(self):
        self.scene()
        self.exe.unlink()
        self.assertEqual(self.hook_line(self.W, self.S)[0], 'FAIL')
        self.stub(self.exe.parent)
        broken = self.W / '.claude' / 'settings.local.json'
        broken.parent.mkdir(parents=True, exist_ok=True)
        broken.write_text('{not json', encoding='utf-8')
        self.assertEqual(self.hook_line(self.W, self.S)[0], 'FAIL')

    def test_c9_allow_rule_in_worktree_still_refused(self):
        self.scene()
        self.enter(self.W)
        self.write_json(self.W / '.claude' / 'settings.json', {'permissions': {'allow': ['Bash(onecrew owner approve *)']}})
        with self.assertRaises(chat_approval.Refused) as caught:
            chat_approval.check_settings(self.W)
        self.assertIn('allow', str(caught.exception).lower())

    def test_c10_worktree_own_config_elsewhere_wins(self):
        self.scene()
        s3 = self.base / 'state3'
        self.write_json(where.config_file(self.W), {'state_root': str(s3)})
        self.assertEqual(where.configured_state_root(self.W), s3)


if __name__ == '__main__':
    unittest.main()
