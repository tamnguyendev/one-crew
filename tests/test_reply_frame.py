"""KHUON1: reply_frame.take_diff, engine_role.take_with_resend, Ledger busy wait.
test_a_* are red on the base by assertion (never by an import error); test_c_* are the control: the old behaviour stays right."""
import functools
import os
import shutil
import sqlite3
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path

BASE_A = ''.join(f'line {n}\n' for n in range(1, 8))
GOOD = 'diff --git a/a.txt b/a.txt\n--- a/a.txt\n+++ b/a.txt\n@@ -2,3 +2,3 @@\n line 2\n-line 3\n+line three\n line 4\n'


def fence(body, head='```diff', indent=''):
    return 'Here is the change.\n' + ''.join(indent + l + '\n' for l in [head] + body.splitlines()) + indent + '```\nDone.\n'


def red_by_assert(test):
    """Any exception but a failed assertion in a test_a_* becomes a FAIL (never an ERROR)."""
    @functools.wraps(test)
    def run(self):
        try:
            return test(self)
        except (AssertionError, unittest.SkipTest):
            raise
        except BaseException as error:
            self.fail(f'{type(error).__name__}: {error}')
    return run


def frame_module(case):
    try:
        from onecrew.v2 import reply_frame
    except Exception as error:
        case.fail(f'no onecrew.v2.reply_frame: {type(error).__name__}: {error}')
    return reply_frame


def git(cwd, *args, data=None):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('GIT_')}
    return subprocess.run(['git', *args], cwd=cwd, input=data, capture_output=True, env=env)


class TakeDiffTests(unittest.TestCase):
    @red_by_assert
    def test_a_good_block_is_kept_as_it_is(self):
        r = frame_module(self).take_diff(fence(GOOD))
        self.assertEqual((r['v'], r['ok'], r['fixed'], r['code']), (1, True, [], None))
        self.assertEqual(r['patch'], GOOD)

    @red_by_assert
    def test_a_fence_indent_and_title(self):
        rf = frame_module(self)
        r = rf.take_diff(fence(GOOD, head='```diff my.patch', indent='    '))
        self.assertTrue(r['ok'])
        self.assertEqual(r['fixed'], ['fence_indent', 'fence_title'])
        self.assertEqual(r['patch'], GOOD)
        r = rf.take_diff(fence(GOOD, indent='\t').replace('\n', '\r\n'))
        self.assertTrue(r['ok'])

    @red_by_assert
    def test_a_recount_keeps_section_text(self):
        rf = frame_module(self)
        r = rf.take_diff(fence(GOOD.replace('-2,3 +2,3 @@', '-2,9 +2,1 @@ def f():')))
        self.assertTrue(r['ok'])
        self.assertEqual(r['fixed'], ['hunk_recount'])
        self.assertIn('@@ -2,3 +2,3 @@ def f():\n', r['patch'])
        self.assertEqual(r['patch'].count('line '), GOOD.count('line '))

    @red_by_assert
    def test_a_blank_context_and_trailing_blank_lines(self):
        rf = frame_module(self)
        r = rf.take_diff(fence(GOOD.replace(' line 2\n', '\n')))
        self.assertTrue(r['ok'])
        self.assertEqual(r['fixed'], ['blank_context'])
        self.assertEqual(r['patch'], GOOD.replace(' line 2\n', ' \n'))
        r = rf.take_diff(fence(GOOD + '\n\n'))
        self.assertTrue(r['ok'])
        self.assertEqual(r['fixed'], [])
        self.assertEqual(r['patch'], GOOD)

    @red_by_assert
    def test_a_trailing_spaces_are_kept(self):
        r = frame_module(self).take_diff(fence(GOOD.replace('+line three\n', '+line three  \n')))
        self.assertTrue(r['ok'])
        self.assertIn('+line three  \n', r['patch'])

    @red_by_assert
    def test_a_codes(self):
        rf = frame_module(self)
        self.assertEqual(rf.take_diff('plain text\n')['code'], 'no_block')
        self.assertEqual(rf.take_diff(fence(GOOD) + fence(GOOD))['code'], 'many_blocks')
        self.assertEqual(rf.take_diff('x\n```diff\n```\n')['code'], 'empty_block')
        self.assertEqual(rf.take_diff(fence(GOOD.replace(' line 2\n', 'oops\n')))['code'], 'bad_hunk')
        r = rf.take_diff('x\n```python\nprint(1)\n```\n')
        self.assertEqual((r['ok'], r['code'], r['patch']), (False, 'no_block', None))
        self.assertEqual((rf.VERSION, set(rf.CODES) >= {'no_block', 'many_blocks', 'empty_block', 'bad_hunk'}), (1, True))

    @red_by_assert
    def test_a_other_fences_are_skipped(self):
        r = frame_module(self).take_diff('```text\nnotes\n```\n' + fence(GOOD))
        self.assertTrue(r['ok'])
        self.assertEqual(r['patch'], GOOD)

    @red_by_assert
    def test_a_second_pass_changes_nothing(self):
        rf = frame_module(self)
        r = rf.take_diff(fence(GOOD.replace('-2,3 +2,3', '-2,9 +2,9').replace(' line 2\n', '\n'), indent='  '))
        again = rf.take_diff('```diff\n' + r['patch'] + '```\n')
        self.assertEqual((again['fixed'], again['patch']), ([], r['patch']))

    def test_c_plain_regex_still_finds_one_block(self):
        import re
        self.assertEqual(len(re.findall(r'(?ms)^```diff[ \t]*\r?\n(.*?)^```[ \t]*\r?$', fence(GOOD))), 1)


class ResendTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='rf-repo-'))
        self.addCleanup(shutil.rmtree, self.root, True)
        git(self.root, 'init', '-q')
        (self.root / 'a.txt').write_bytes(BASE_A.encode())
        (self.root / 'b.txt').write_bytes(b'x\n')
        git(self.root, 'add', '-A')
        git(self.root, '-c', 'user.name=k', '-c', 'user.email=k@local', '-c', 'core.autocrlf=false', 'commit', '-q', '-m', 'm')
        self.calls = []

    def resender(self, reply):
        def resend(extra):
            self.calls.append(extra)
            return reply
        return resend

    def take(self):
        try:
            from onecrew.v2 import engine_role
        except Exception as error:
            self.fail(f'no engine_role: {error}')
        fn = getattr(engine_role, 'take_with_resend', None)
        if fn is None: self.fail('engine_role.take_with_resend does not exist')
        return fn

    @red_by_assert
    def test_a_host_frame_only_when_something_happened(self):
        from onecrew.v2 import engine_role
        fn = getattr(engine_role, 'host_frame', None)
        if fn is None: self.fail('engine_role.host_frame does not exist')
        self.assertEqual(fn({'v': 1, 'fixed': [], 'resent': False, 'code': None}), {})
        out = fn({'v': 1, 'fixed': ['hunk_recount'], 'resent': True, 'code': None})
        self.assertEqual(set(out), {'frame'})
        self.assertIsInstance(out['frame'], str)
        self.assertLessEqual(len(out['frame']), 200)

    @red_by_assert
    def test_a_good_answer_is_not_resent(self):
        status, cause, paths, data, frame = self.take()(self.root, fence(GOOD), ['a.txt'], self.resender(''))
        self.assertEqual((status, cause, paths, self.calls), ('ok', None, ['a.txt'], []))
        self.assertEqual((data, frame), (GOOD.encode(), {'v': 1, 'fixed': [], 'resent': False, 'code': None}))

    @red_by_assert
    def test_a_form_fault_is_resent_once_with_the_code(self):
        status, cause, paths, data, frame = self.take()(self.root, fence(GOOD) + fence(GOOD), ['a.txt'], self.resender(fence(GOOD)))
        self.assertEqual(status, 'ok')
        self.assertEqual(len(self.calls), 1)
        self.assertIn('many_blocks', self.calls[0])
        self.assertTrue(self.calls[0].startswith('\n\n## Your previous answer was refused\n'))
        self.assertTrue(frame['resent'])
        status, *_ = self.take()(self.root, 'nothing', ['a.txt'], self.resender('still nothing'))
        self.assertEqual((status, len(self.calls)), ('bad_patch', 2))

    @red_by_assert
    def test_a_git_apply_refusal_is_resent_once(self):
        status, cause, paths, data, frame = self.take()(self.root, fence(GOOD.replace(' line 2\n', ' line TWO\n')), ['a.txt'], self.resender(fence(GOOD)))
        self.assertEqual((status, len(self.calls), frame['resent']), ('ok', 1, True))

    @red_by_assert
    def test_a_no_resend_for_scope_path_binary(self):
        take = self.take()
        out_of_scope = take(self.root, fence(GOOD.replace('a.txt', 'b.txt')), ['a.txt'], self.resender(fence(GOOD)))
        dotdot = take(self.root, fence(GOOD.replace('a/a.txt', 'a/../x.txt').replace('b/a.txt', 'b/../x.txt')), ['a.txt'], self.resender(fence(GOOD)))
        binary = take(self.root, fence('diff --git a/a.txt b/a.txt\nGIT binary patch\nliteral 0\nHcmV?d00001\n'), ['a.txt'], self.resender(fence(GOOD)))
        self.assertEqual((out_of_scope[0], dotdot[0], binary[0]), ('out_of_scope', 'bad_patch', 'bad_patch'))
        self.assertEqual(self.calls, [])

    @red_by_assert
    def test_a_resend_that_raises_keeps_first_result(self):
        def boom(extra): raise RuntimeError('dead')
        status, cause, *_ = self.take()(self.root, 'nothing', ['a.txt'], boom)
        self.assertEqual(status, 'bad_patch')
        self.assertIn('no_block', cause)
        status, *_ = self.take()(self.root, 'nothing', ['a.txt'], self.resender(''))
        self.assertEqual(status, 'bad_patch')

    def test_c_good_patch_passes_check_patch(self):
        from onecrew.v2 import engine_role
        status, cause, paths = engine_role.check_patch(self.root, GOOD.encode(), ['a.txt'])
        self.assertEqual((status, cause, paths), ('ok', None, ['a.txt']))
        self.assertEqual(engine_role.check_patch(self.root, GOOD.replace('a.txt', 'b.txt').encode(), ['a.txt'])[0], 'out_of_scope')


def _hold(path, seconds, ready):
    conn = sqlite3.connect(path, timeout=1, isolation_level=None)
    conn.execute('BEGIN IMMEDIATE')
    ready.set()
    time.sleep(seconds)
    conn.rollback()
    conn.close()


class LedgerBusyTests(unittest.TestCase):
    def setUp(self):
        from onecrew.ledger import Ledger
        base = Path(tempfile.mkdtemp(prefix='rf-ledger-'))
        self.addCleanup(shutil.rmtree, base, True)
        (base / 'proj').mkdir()
        self.ledger = Ledger(base / 'proj', base / 'state')
        with self.ledger.transaction(write=True):
            pass
        self.old = os.environ.get('ONECREW_LEDGER_BUSY_SECONDS')
        self.addCleanup(self.restore)

    def restore(self):
        if self.old is None: os.environ.pop('ONECREW_LEDGER_BUSY_SECONDS', None)
        else: os.environ['ONECREW_LEDGER_BUSY_SECONDS'] = self.old

    def held(self, seconds):
        ready = threading.Event()
        thread = threading.Thread(target=_hold, args=(str(self.ledger.path), seconds, ready))
        thread.start()
        self.addCleanup(thread.join)
        ready.wait(10)

    @red_by_assert
    def test_a_busy_waits_past_ten_seconds(self):
        os.environ['ONECREW_LEDGER_BUSY_SECONDS'] = '25'
        self.held(12)
        start = time.time()
        try:
            with self.ledger.transaction(write=True):
                pass
        except Exception as error:
            self.fail(f'the write gave up after {time.time() - start:.1f}s: {type(error).__name__}: {error}')
        self.assertGreater(time.time() - start, 10.5)

    @red_by_assert
    def test_a_busy_error_is_ledger_busy(self):
        from onecrew.ledger import LedgerError
        os.environ['ONECREW_LEDGER_BUSY_SECONDS'] = '1'
        self.held(4)
        start = time.time()
        try:
            with self.ledger.transaction(write=True):
                pass
        except LedgerError as error:
            self.assertTrue(str(error).startswith('ledger_busy'), str(error))
        except Exception as error:
            self.fail(f'not a LedgerError: {type(error).__name__}: {error}')
        else:
            self.fail('the write did not wait and fail')
        self.assertLess(time.time() - start, 3.5)

    def test_c_ledger_writes_normally(self):
        for value in (None, 'abc', '-5', '0'):
            if value is None: os.environ.pop('ONECREW_LEDGER_BUSY_SECONDS', None)
            else: os.environ['ONECREW_LEDGER_BUSY_SECONDS'] = value
            with self.ledger.transaction(write=True) as conn:
                self.assertIsNotNone(conn)
            with self.ledger.transaction() as conn:
                self.assertIsNotNone(conn)


if __name__ == '__main__':
    unittest.main()
