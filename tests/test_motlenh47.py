"""MOTLENH47, the part an AI session may run: no case here runs an owner verb or removes an AI-session mark (one case ADDS it)."""
import contextlib
import fnmatch
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from onecrew.ledger import LedgerError
from onecrew.v2 import findings as found
from onecrew.v2 import install, owner_cli, ownership, release
from onecrew.v2 import plan as plans

SHA, OTHER = 'a' * 40, 'b' * 64
ARGS = ['release-accept', 'REL', '--artifact-sha', SHA, '--status-sha', OTHER, '--reference', 'loi cua chu']


def work(plan, group, state='ready', shown=None, why=''):
    return {'plan': plan, 'group': group, 'state': state, 'shown': shown, 'why': why}


class Shape(unittest.TestCase):
    def test_owner_verb_is_mapped(self):
        module, argv = owner_cli.translate(owner_cli._parser().parse_args(ARGS))
        self.assertEqual((module, argv[:5]), ('release', ['release', 'accept', 'REL', '--by', 'owner']))

    def test_release_block_keeps_what_the_owner_saw(self):
        entry = {'plan': 'W1', 'commit': SHA, 'tree': SHA, 'need': 'accepted', 'shown_in_trial': 'Nút mới ở trang chính.'}
        out = release.normalize({'version': '1', 'works': [entry]}, [])
        self.assertEqual(out['works'][0]['shown_in_trial'], 'Nút mới ở trang chính.')
        with self.assertRaises(LedgerError):
            release.normalize({'version': '1', 'works': [dict(entry, shown_in_trial='x' * 301)]}, [])

    def test_every_work_is_named_in_its_group(self):
        lines = release.listed({'works': [work('W1', 'shown', shown='nút mới'), work('W2', 'internal'), work('W3', 'not_shown')]})
        self.assertEqual(len(lines), 3)
        self.assertIn('W1: bạn đã xem: nút mới', lines[0])
        self.assertIn('không có gì để xem, máy đã kiểm', lines[1])
        self.assertIn('CHƯA cho bạn xem', lines[2])


class BatchPage(unittest.TestCase):
    MINE = {('here', 'REL'): SHA, ('there', 'W2'): OTHER}

    def item(self, plan, artifact, kind='internal'):
        return {'plan': plan, 'artifact': artifact, 'type': kind}

    def test_membership_is_by_project_and_plan(self):
        self.assertEqual(release.page_blockers([self.item('W2', OTHER)], 'there', self.MINE), [])
        self.assertTrue(release.page_blockers([self.item('W2', OTHER)], 'here', self.MINE))
        self.assertTrue(release.page_blockers([self.item('REL', SHA)], 'there', self.MINE))
        self.assertTrue(release.page_blockers([self.item('W2', SHA)], 'there', self.MINE))
        self.assertTrue(release.page_blockers([self.item('W3', None, 'recorded')], 'there', self.MINE))


class RefusalsAskedFirst(unittest.TestCase):
    """What accept would refuse is asked by `release status`; the ledger reads are stood in for."""

    def ask(self, findings=(), delegation=None):
        class Reader:
            @contextlib.contextmanager
            def transaction(self):
                yield None

        with mock.patch.object(plans, 'anchor_events', lambda *a: {'task_id': 't', 'latest': 1}), \
                mock.patch.object(plans, 'load', lambda *a: ({}, 's')), \
                mock.patch.object(plans, '_refuse_undelegated', mock.Mock(side_effect=delegation)), \
                mock.patch.object(found, 'list_findings', lambda *a, **k: list(findings)):
            return release._accept_would_refuse(Reader(), 'W1')

    def test_open_finding_and_no_delegation_are_blockers(self):
        self.assertEqual(self.ask(), '')
        self.assertIn('F1', self.ask(findings=[{'id': 'F1'}]))
        self.assertIn('delegation', self.ask(delegation=LedgerError('0 role delegation')))


class AssistantCannotRun(unittest.TestCase):
    """Counter-example: inside an AI session every door refuses, and no ledger appears."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        patch = mock.patch.dict(os.environ, {'CLAUDECODE': '1', 'CLAUDE_CODE_CHILD_SESSION': '1'})
        patch.start()
        self.addCleanup(patch.stop)

    def quiet(self, function, *args):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return function(*args)

    def test_both_spellings_are_refused(self):
        self.assertEqual(self.quiet(ownership.refuse_argv, ['owner', *ARGS]), 2)
        self.assertEqual(self.quiet(ownership.refuse_argv, ['release', 'accept', 'REL', '--by', 'owner']), 2)

    def test_chat_exemption_does_not_lift_it(self):
        with ownership.chat_approval_exemption(), self.assertRaises(LedgerError):
            release.accept_release(None, 'REL', 'owner', 'x', SHA, OTHER)

    def test_refusal_says_to_open_a_separate_window(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            ownership.refuse_argv(['owner', *ARGS])
        self.assertIn('PowerShell riêng', json.loads(out.getvalue())['error'])

    def test_release_main_writes_nothing(self):
        state = self.base / 'state'
        code = self.quiet(release.main, ['--project', str(self.base), '--state-root', str(state), 'release', 'accept', 'REL', '--by', 'owner',
                                         '--reference', 'x', '--artifact-sha', SHA, '--status-sha', OTHER])
        self.assertEqual(code, 2)
        self.assertFalse(state.exists() and any(state.iterdir()))

    def test_function_refuses_before_reading(self):
        with self.assertRaises(LedgerError):
            release.accept_release(None, 'REL', 'owner', 'x', SHA, OTHER)


def matches(command):
    """Does a deny rule of the release acceptance match this command, in either shell?"""
    return {rule.split('(', 1)[0] for rule in install.RELEASE_DENY if fnmatch.fnmatchcase(command, rule.split('(', 1)[1][:-1])}


class DenyRule(unittest.TestCase):
    """A real `init` in a temporary repository, every per-user folder moved into the temporary directory."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name).resolve()
        folders = {name: str(base / name) for name in ('HOME', 'USERPROFILE', 'LOCALAPPDATA', 'APPDATA', 'CLAUDE_CONFIG_DIR')}
        for folder in folders.values():
            Path(folder).mkdir()
        patch = mock.patch.dict(os.environ, folders)
        patch.start()
        self.addCleanup(patch.stop)
        self.root, self.state, self.exe = base / 'project', base / 'state', base / 'onecrew.exe'
        self.root.mkdir()
        self.exe.write_bytes(b'x')
        subprocess.run(['git', '-C', str(self.root), 'init', '-q'], check=True, capture_output=True)
        self.settings = self.root / '.claude' / 'settings.local.json'
        self.init()

    def init(self):
        with contextlib.redirect_stdout(io.StringIO()):
            code = install.init(self.root, self.state, yes=True, exe=self.exe, claude=lambda: ('ok', 'claude', ''), lang='en')
        self.assertIn(code, (0, 1))

    def deny(self):
        return json.loads(self.settings.read_text(encoding='utf-8'))['permissions']['deny']

    def make_old(self, extra=()):
        data = json.loads(self.settings.read_text(encoding='utf-8'))
        data['permissions']['deny'] = [r for r in data['permissions']['deny'] if r not in install.RELEASE_DENY] + list(extra)
        self.settings.write_text(json.dumps(data), encoding='utf-8')
        return data['permissions']['deny']

    def test_luat_sinh_co_release_accept(self):
        self.assertTrue(set(install.RELEASE_DENY) <= set(self.deny()))
        for command in ('onecrew owner release-accept REL --reference x', 'onecrew --project p owner release-accept REL',
                        'onecrew release accept REL --by owner', 'onecrew owner --human release-accept REL', 'onecrew owner  release-accept REL',
                        "onecrew owner 'release-accept' REL", 'onecrew release --project p accept REL --by owner',
                        'onecrew release --state-root=s accept REL --by owner'):
            self.assertEqual(matches(command), {'Bash', 'PowerShell'}, command)

    def test_release_status_khong_bi_chan(self):
        for command in ('onecrew release status REL --artifact-sha a', 'onecrew release check REL', 'onecrew release --project p status REL --artifact-sha a'):
            self.assertEqual(matches(command), set(), command)

    def test_du_an_luat_cu_bi_tu_choi(self):
        self.make_old()
        self.assertIn('onecrew init', release.rule_problem([self.root]))
        self.settings.write_text('{', encoding='utf-8')
        self.assertTrue(release.rule_problem([self.root]))
        self.settings.unlink()
        self.assertTrue(release.rule_problem([self.root]))

    def test_cai_lai_thi_chay(self):
        self.make_old()
        self.init()
        self.assertEqual(release.rule_problem([self.root]), '')

    def test_luat_cu_con_nguyen(self):
        old = self.make_old(extra=['Bash(my own rule*)'])
        self.init()
        now = self.deny()
        self.assertEqual(now[:len(old)], old)
        self.assertEqual(now[len(old):], install.RELEASE_DENY)


if __name__ == '__main__':
    unittest.main()
