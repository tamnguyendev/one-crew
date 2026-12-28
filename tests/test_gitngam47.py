"""Two old faults: git ended by Windows was read as "no such ref", and a program that had just ended made processes_under answer "unknown"."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from onecrew import git_candidate_core, snapshots, work_contract
from onecrew.ledger import LedgerError
from onecrew.v2 import hotfix

CONTROL_C = 3221225786          # 0xC000013A: STATUS_CONTROL_C_EXIT


class GitCutShort(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.candidate = git_candidate_core.GitCandidate(SimpleNamespace(state_root=self.folder, project=self.folder), None)

    def callers(self):
        yield 'git_candidate_core', lambda **k: self.candidate.git('rev-parse', '--verify', 'refs/heads/x', **k)
        yield 'snapshots', lambda **k: snapshots.Snapshots.git(self.folder, 'rev-parse', '--verify', 'HEAD', **k)
        yield 'work_contract', lambda **k: work_contract.git(self.folder, 'rev-parse', '--verify', 'HEAD', **k)

    def answered(self, code):
        return mock.patch('subprocess.run', return_value=subprocess.CompletedProcess(['git'], code, b'out', b'why'))

    def test_git_cut_short_is_not_an_answer(self):
        for name, call in self.callers():
            for code in (CONTROL_C, -9):
                for allow in (False, True):
                    with self.subTest(name, code=code, allow_failure=allow), self.answered(code):
                        with self.assertRaises(LedgerError) as raised: call(allow_failure=allow)
                        self.assertIn('cut short', str(raised.exception))

    def test_an_ordinary_refusal_is_still_no_answer(self):
        for name, call in self.callers():
            for code in (1, 128, 129):
                with self.subTest(name, code=code), self.answered(code):
                    try: self.assertIsNone(call(allow_failure=True))
                    except LedgerError as error: self.fail(f'an ordinary code was refused: {error}')
                    with self.assertRaises(LedgerError) as raised: call()
                    self.assertNotIn('cut short', str(raised.exception))

    def test_a_good_answer_is_returned(self):
        for name, call in self.callers():
            with self.subTest(name), self.answered(0):
                self.assertEqual(call(), b'out')

    @unittest.skipUnless(os.name == 'nt', 'Windows only')
    def test_git_opens_no_window(self):
        for name, call in self.callers():
            with self.subTest(name), self.answered(0) as run:
                call()
                self.assertEqual(run.call_args.kwargs.get('creationflags'), 0x08000000)


class ProgramsOfARuntime(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.venv = Path(folder.name).resolve() / 'venv'
        (self.venv / 'Scripts').mkdir(parents=True)
        self.exe = self.venv / 'Scripts' / 'onecrew.exe'
        self.exe.write_bytes(b'')

    def seen(self, *lists, image):
        """processes_under with the given process lists, one per look."""
        looks = iter(lists)

        def listed():
            entries = next(looks)
            return entries and (entries, image)

        with mock.patch.object(hotfix, 'platform', lambda: 'nt'), mock.patch.object(hotfix, '_windows_processes', listed):
            return hotfix.processes_under(self.venv)

    ME = (os.getpid(), 0, 'python.exe')
    ONE = (999999, 1, 'onecrew.exe')

    def test_a_running_program_is_reported(self):
        self.assertEqual(self.seen([self.ME, self.ONE], image=lambda pid: str(self.exe)), [{'pid': 999999, 'image': str(self.exe)}])

    def test_a_program_that_ended_in_between_is_left_out(self):
        self.assertEqual(self.seen([self.ME, self.ONE], [self.ME], image=lambda pid: None), [])

    def test_a_running_program_that_cannot_be_read_is_unknown(self):
        self.assertIsNone(self.seen([self.ME, self.ONE], [self.ME, self.ONE], image=lambda pid: None))

    def test_no_second_list_is_unknown(self):
        self.assertIsNone(self.seen([self.ME, self.ONE], None, image=lambda pid: None))


if __name__ == '__main__':
    unittest.main()
