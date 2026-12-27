"""DONRAC47: the scratch folder of a plan, what its cleanup removes and what it must never remove.

Runs inside an AI session: it calls no owner verb and hides no session marker. A finished plan is made by writing its `plan.accepted` / `plan.closed` event into a
throwaway ledger. The wiring of `accept` and `close` is in test_donrac47_nghiem_thu.py. Every deletion is checked to stay inside the test's own temp folder."""
import contextlib
import hashlib
import io
import json
import os
import shutil
import sqlite3
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import onecrew
from onecrew.ledger import Ledger, LedgerError
from onecrew.v2 import plan as plans, plan_cli, report

NAME = 'don-t1'


def contract():
    return {'schema_version': 2, 'title': 'Sample', 'size': 'S',
            'understanding': {'restated_goal': 'Do the sample and prove it.', 'target': {'repo': '.', 'ref': 'HEAD', 'paths': ['a.txt']},
                              'assumptions': [], 'confidence': 'high', 'unknowns': []},
            'preconditions': [{'id': 'P1', 'check': 'path_exists', 'args': {'path': 'a.txt'}, 'why': 'the file is there'}],
            'output': ['The sample exists'], 'scope': {'owned': ['a.txt']}, 'non_goals': ['Nothing else'],
            'items': [{'id': 'I1', 'title': 'Do it', 'tier': 'must', 'milestone': 'M1'}, {'id': 'W1', 'title': 'Never', 'tier': 'wont'}],
            'milestones': [{'id': 'M1', 'title': 'Milestone M1', 'covers': ['O1'],
                            'verifier': {'type': 'command', 'config': {'argv': [sys.executable, '-c', 'print("ok")']}}}],
            'budget': {'max_calls': 100, 'time': 120}, 'attention': {'questions': 1}, 'profile_version': None}


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), '-c', 'user.name=T', '-c', 'user.email=t@localhost', '-c', 'core.longpaths=true', *args],
                                   stderr=subprocess.PIPE).decode().strip()


def junction(target, at):
    if os.name == 'nt':
        import _winapi
        _winapi.CreateJunction(str(target), str(at))
    else:
        os.symlink(target, at, target_is_directory=True)


def long(path):
    return '\\\\?\\' + str(path) if os.name == 'nt' else str(path)


def put(path, text='x'):
    os.makedirs(long(Path(path).parent), exist_ok=True)
    with open(long(path), 'w', encoding='utf-8') as handle: handle.write(text)


def remove_tree(path):
    def again(function, item, _):
        os.chmod(item, stat.S_IWRITE | stat.S_IREAD); function(item)
    for _ in range(20):
        try: return shutil.rmtree(long(path), onerror=again)
        except OSError: time.sleep(0.1)


class Base(unittest.TestCase):
    def setUp(self):
        self.base = Path(os.path.realpath(tempfile.mkdtemp(prefix='dr47-')))
        self.addCleanup(remove_tree, self.base)
        env = patch.dict(os.environ, {'LOCALAPPDATA': str(self.base / 'la'), 'APPDATA': str(self.base / 'ra')})
        env.start(); self.addCleanup(env.stop)
        for key in ('ONECREW_SCRATCH_ROOT', 'ONECREW_NO_AUTO_CLEAN', 'ONECREW_MIN_FREE_GB', 'ONECREW_VERIFIER'): os.environ.pop(key, None)
        self.root = self.base / 'project'; self.root.mkdir()
        git(self.root, 'init', '-q'); put(self.root / 'a.txt', 'one\n'); git(self.root, 'add', '.'); git(self.root, 'commit', '-q', '-m', 'base')
        self.ledger = Ledger(self.root, self.base / 'state')
        plans.propose(self.ledger, NAME, contract(), 'claude')
        try:                                    # no test may delete outside its own temp folder
            from onecrew.v2 import donrac
            real = donrac._delete
            def guarded(path, errors):
                assert str(path).replace('\\\\?\\', '').casefold().startswith(str(self.base).casefold() + os.sep), 'delete outside the test folder: %s' % path
                return real(path, errors)
            guard = patch.object(donrac, '_delete', guarded); guard.start(); self.addCleanup(guard.stop)
        except ImportError:
            pass

    def donrac(self):
        try: from onecrew.v2 import donrac
        except ImportError: self.fail('onecrew.v2.donrac is missing')
        return donrac

    def cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try: code = plan_cli.main(['--project', str(self.root), '--state-root', str(self.ledger.state_root), *args])
            except SystemExit as stopped: code = stopped.code
        return code, out.getvalue(), err.getvalue()

    def folder(self, *extra):
        code, out, err = self.cli('plan', 'scratch', NAME, *extra)
        self.assertEqual(code, 0, out + err)
        return Path(json.loads(out)['path'])

    def finish(self, kind='plan.accepted'):
        data = {'plan': NAME, 'revision': 1, 'sha': 'x', 'by': 'fixture', 'reference': 'fixture', 'artifact_sha': 'x', 'closed_by': 'owner_close'}
        with self.ledger.transaction(write=True) as conn:
            plans.emit(self.ledger, conn, plans.anchor_events(self.ledger, conn, NAME)['task_id'], kind, data)

    def kinds(self):
        with self.ledger.transaction() as conn:
            task = plans.anchor_events(self.ledger, conn, NAME)['task_id']
        return [(e['kind'], e['payload']) for e in self.ledger.events(task)]

    def clean(self):
        return self.donrac().clean(self.ledger, NAME)

    def why(self, result, part):
        found = [k['why'] for k in result['kept'] if part.casefold() in k['path'].casefold()]
        self.assertTrue(found, result['kept'])
        return found[0]


class FolderTests(Base):
    def test_one_folder_beside_the_ledger_recorded_once(self):
        path = self.folder()
        self.assertEqual(path.parent, self.base / 'thu-tam'); self.assertTrue(path.name.startswith(NAME + '-'))
        self.assertTrue((path / '.onecrew-scratch.json').is_file())
        self.assertEqual(self.folder(), path)
        records = [p for k, p in self.kinds() if k == 'plan.scratch']
        self.assertEqual(len(records), 1)
        self.assertEqual((records[0]['plan'], records[0]['path'], records[0]['project'], records[0]['kind']), (NAME, str(path), str(self.root), 'home'))
        self.assertTrue(records[0]['at'])

    def test_a_ledger_inside_a_git_repository_puts_the_folder_in_temp(self):
        git(self.base, 'init', '-q')
        self.assertEqual(self.donrac().home(self.root, self.ledger.state_root), Path(os.path.realpath(tempfile.gettempdir())) / 'ocw-thu')

    def test_preview_writes_and_deletes_nothing_and_an_open_plan_is_not_cleaned(self):
        path = self.folder(); put(path / 'goi' / 'w.whl', 'w' * 2000)
        before = self.kinds()
        code, out, err = self.cli('plan', 'cleanup', NAME, '--dry-run')
        self.assertEqual(code, 0, out + err); self.assertIn('Xem trước', out); self.assertIn('goi', out)
        self.assertEqual(self.cli('plan', 'cleanup', NAME)[0], 2)
        self.assertTrue((path / 'goi' / 'w.whl').exists()); self.assertEqual(self.kinds(), before)
        self.assertEqual(sorted(p.name for p in path.iterdir()), ['.onecrew-scratch.json', 'goi'])

    def test_trial_copy_trial_ledger_long_and_odd_names_read_only_files_all_go(self):
        path = self.folder()
        put(path / 'ban thử số 1' / 'a.txt')                                               # names have spaces and marks
        Ledger(path / 'ban thử số 1', path / 'so-thu')
        deep = path / 'sau'
        while len(str(deep)) < 320: deep = deep / ('d' * 40)
        put(deep / 'tệp dài.txt', 'y' * 500)
        put(path / 'chi-doc.log', 'r'); os.chmod(path / 'chi-doc.log', stat.S_IREAD)
        self.finish()
        result = self.clean()
        self.assertEqual(result['kept'], []); self.assertFalse(path.exists()); self.assertGreater(result['freed_bytes'], 500)
        event = [p for k, p in self.kinds() if k == 'plan.cleaned']
        self.assertEqual((len(event), event[0]['kept_count']), (1, 0))
        self.assertIn('Đã dọn', self.donrac().render(result))

    def test_a_plan_without_a_folder_stays_silent_and_writes_nothing(self):
        donrac = self.donrac(); self.finish(); before = self.kinds()
        err = io.StringIO()
        with contextlib.redirect_stderr(err): donrac.after_end(self.ledger, NAME)
        self.assertEqual((err.getvalue(), self.kinds()), ('', before))

    def test_after_the_end_it_speaks_cleans_and_never_raises(self):
        donrac = self.donrac(); path = self.folder(); put(path / 'f.log'); self.finish('plan.closed')
        with patch.dict(os.environ, {'ONECREW_NO_AUTO_CLEAN': '1'}): donrac.after_end(self.ledger, NAME)
        self.assertTrue(path.exists())
        err = io.StringIO()
        with contextlib.redirect_stderr(err), patch.object(donrac, 'clean', side_effect=OSError('x')): donrac.after_end(self.ledger, NAME)
        self.assertIn('plan cleanup', err.getvalue())
        err = io.StringIO()
        with contextlib.redirect_stderr(err): donrac.after_end(self.ledger, NAME)
        self.assertIn('Đã dọn', err.getvalue()); self.assertFalse(path.exists())
        closed = io.StringIO(); closed.close()
        with contextlib.redirect_stderr(closed): donrac.after_end(self.ledger, NAME); donrac.say('x')
        self.assertEqual(self.cli('plan', 'scratch', NAME)[0], 2)


class KeepTests(Base):
    def test_every_kind_of_git_repository_stays_whole(self):
        path = self.folder()
        def clone(name, *how): git(self.base, 'clone', '-q', *how, str(self.root), str(path / name))
        def trial(at): at.mkdir(parents=True); git(at, 'init', '-q'); put(at / 'z')
        clone('sach'); clone('do'); put(path / 'do' / 'moi')
        clone('tran', '--bare'); clone('chia', '--separate-git-dir', str(path / 'tach'))
        git(self.root, 'worktree', 'add', '-q', str(path / 'cay'))
        trial(path / 'me'); git(path / 'me', '-c', 'protocol.file.allow=always', 'submodule', '--quiet', 'add', str(self.root), 'phu')
        trial(path / 'sach' / 'long')                                          # nested in a repository: inside what stays
        trial(path / 'a' / 'b' / 'sau'); put(path / 'a' / 'b' / 'rac.log'); put(path / 'a' / 'x' / 'y')
        trial(path / 'hoa'); os.rename(path / 'hoa' / '.git', path / 'hoa' / '.GIT')
        (self.base / 'ngoai-git').mkdir(); (path / 'noi').mkdir(); junction(self.base / 'ngoai-git', path / 'noi' / '.git')
        put(path / 'khoa' / 'quy'); put(path / 'rac.log'); put(path / 'bo' / 'y')
        names = ['a/b/sau', 'cay', 'chia', 'do', 'hoa', 'me', 'noi', 'sach', 'tach', 'tran']
        def files(): return sorted(str(p) for name in names for p in (path / name).rglob('*'))
        before = files(); self.finish()
        donrac = self.donrac(); real = donrac._entries
        def entries(at):
            if os.path.basename(str(at)) == 'khoa': raise PermissionError('no')
            return real(at)
        with patch.object(donrac, '_entries', entries): result = self.clean()
        kept = {Path(k['path']).relative_to(path).as_posix(): k['why'] for k in result['kept']}
        self.assertEqual(sorted(kept), sorted(names + ['khoa']))
        for name in names: self.assertRegex(kept[name], r'kho git, giữ nguyên \(\d+\.\d [MG]B\)')
        self.assertIn('không kiểm được', kept['khoa'])
        self.assertEqual(files(), before); self.assertTrue((path / 'khoa' / 'quy').exists())
        self.assertFalse(any((path / gone).exists() for gone in ('rac.log', 'bo', 'a/b/rac.log', 'a/x')))
        self.assertIn('cay', git(self.root, 'worktree', 'list'))
        git(path, 'init', '-q')                                                # the scratch folder itself became a repository
        self.assertIn('kho git', self.why(self.clean(), path.name)); self.assertTrue((path / 'khoa' / 'quy').exists())

    def test_a_file_the_owner_left_stays_and_generated_files_go(self):
        path = self.folder()
        put(path / 'ghi-chu.txt'); put(path / '.xoa-cua-chu'); put(path / ('.xoa-' + '0' * 32)); put(path / 'verdict.out'); put(path / 'goi.tar'); self.finish()
        result = self.clean()
        for name in ('ghi-chu.txt', '.xoa-cua-chu', '.xoa-' + '0' * 32):
            self.assertIn('tệp để rời', self.why(result, name)); self.assertTrue((path / name).exists())
        self.assertFalse((path / 'verdict.out').exists() or (path / 'goi.tar').exists())

    def test_nothing_is_made_or_cleaned_inside_a_repository_ledger_or_kept_folder(self):
        donrac = self.donrac()
        git(self.base, 'init', '-q', str(self.base / 'kho'))
        for marker in ('so/ledger.sqlite3', 'giu/.onecrew-keep', 'tran/HEAD', 'tran/objects/o', 'tran/refs/r'): put(self.base / marker)
        for name in ('kho', 'so', 'giu', 'tran'):
            with self.assertRaises(LedgerError): donrac.scratch(self.ledger, NAME, str(self.base / name / 'sau' / 'moi'))
            self.assertFalse((self.base / name / 'sau').exists())
        later = self.base / 'sau-nay' / 'moi'
        self.folder('--add', str(later)); put(later / 'f.log'); git(self.base / 'sau-nay', 'init', '-q'); self.finish()
        self.assertIn('trong một kho git', self.why(self.clean(), 'sau-nay')); self.assertTrue((later / 'f.log').exists())

    def test_a_parent_that_becomes_a_repository_after_the_checks_stops_the_cleanup(self):
        donrac = self.donrac(); later = self.base / 'sau-nay' / 'moi'
        self.folder('--add', str(later)); put(later / 'f.log'); self.finish()
        real = donrac._Lock.__enter__
        def turn(lock):                              # passed the first look; the parent changes before the first delete
            git(self.base / 'sau-nay', 'init', '-q'); return real(lock)
        with patch.object(donrac._Lock, '__enter__', turn): result = self.clean()
        self.assertIn('đã đổi', self.why(result, 'sau-nay')); self.assertTrue((later / 'f.log').exists())

    def test_a_broken_git_link_above_counts_as_a_repository(self):
        donrac = self.donrac(); (self.base / 'dich').mkdir(); (self.base / 'hong').mkdir()
        junction(self.base / 'dich', self.base / 'hong' / '.git'); os.rmdir(self.base / 'dich')
        with self.assertRaises(LedgerError): donrac.scratch(self.ledger, NAME, str(self.base / 'hong' / 'moi'))
        self.assertFalse((self.base / 'hong' / 'moi').exists())
        self.assertEqual(donrac.home(self.root, self.base / 'hong' / 'so'), Path(os.path.realpath(tempfile.gettempdir())) / 'ocw-thu')

    def test_what_must_stay_and_appears_after_the_walk_is_kept(self):
        donrac = self.donrac(); path = self.folder(); put(path / 'bo' / 'x'); put(path / 'so' / 'y')
        other = self.base / 'du-an-khac'; other.mkdir(); self.finish(); real = donrac._sweep
        def late(folder, *args, **kw):
            if not (path / 'bo' / '.onecrew-keep').exists():
                put(path / 'bo' / '.onecrew-keep'); self.ledger_at(path / 'so' / 'moi', other, True)
            return real(folder, *args, **kw)
        with patch.object(donrac, '_sweep', late): self.clean()
        self.assertTrue((path / 'bo' / 'x').exists() and (path / 'so' / 'moi' / 'ledger.sqlite3').exists())

    def test_an_unreadable_registry_keeps_the_whole_folder(self):
        from onecrew.v2 import where
        path = self.folder(); put(path / 'f.log'); self.finish()
        put(where.registry_file(), '{')
        self.assertIn('danh sách', self.why(self.clean(), path.name)); self.assertTrue((path / 'f.log').exists())

    def test_links_go_and_their_targets_stay(self):
        path = self.folder()
        junction(self.root, path / 'toi-kho-that')
        (path / 'sub' / 'deep').mkdir(parents=True); junction(self.root, path / 'sub' / 'deep' / 'toi-kho')
        (path / 'thuong').mkdir(); junction(self.ledger.state_root, path / 'thuong' / 'toi-so')
        self.finish()
        result = self.clean()
        self.assertEqual(result['kept'], []); self.assertFalse(path.exists())
        self.assertEqual((self.root / 'a.txt').read_text(), 'one\n'); self.assertTrue((self.root / '.git' / 'HEAD').exists())
        self.assertTrue((self.ledger.state_root / 'ledger.sqlite3').exists())

    def test_a_scratch_folder_replaced_by_a_link_is_not_touched(self):
        path = self.folder()
        self.assertTrue(str(path).startswith(str(self.base))); remove_tree(path)
        junction(self.root, path); self.finish()
        result = self.clean()
        self.assertIn('liên kết', self.why(result, path.name)); self.assertTrue((self.root / 'a.txt').exists())

    def test_an_open_file_keeps_its_unit_whole_and_the_next_run_finishes(self):
        path = self.folder(); put(path / 'mo' / 'a'); put(path / 'mo' / 'b'); put(path / 'khac' / 'c'); self.finish()
        with open(path / 'mo' / 'b', 'rb'):
            result = self.clean()
        self.assertRegex(self.why(result, 'mo'), 'đang')
        self.assertTrue((path / 'mo' / 'a').exists() and (path / 'mo' / 'b').exists()); self.assertFalse((path / 'khac').exists())
        self.assertEqual(self.clean()['kept'], []); self.assertFalse(path.exists())

    def test_a_working_folder_and_a_running_program_are_kept(self):
        path = self.folder(); put(path / 'cwd' / 'a'); (path / 'exe').mkdir(); put(path / 'exe' / 'b')
        if os.name == 'nt':
            program = path / 'exe' / 'ping.exe'; shutil.copy(Path(os.environ['SystemRoot']) / 'System32' / 'ping.exe', program)
            running = [str(program), '-n', '30', '127.0.0.1']
        else:
            program = path / 'exe' / 'sleep'; shutil.copy('/bin/sleep', program); running = [str(program), '30']
        children = [subprocess.Popen([sys.executable, '-c', 'import time; print(1, flush=True); time.sleep(30)'], cwd=path / 'cwd', stdout=subprocess.PIPE),
                    subprocess.Popen(running, cwd=self.base, stdout=subprocess.DEVNULL)]
        try:
            children[0].stdout.readline(); time.sleep(0.5); self.finish()
            result = self.clean()
            self.why(result, 'cwd'); self.why(result, 'exe')
            self.assertTrue((path / 'cwd' / 'a').exists() and program.exists() and (path / 'exe' / 'b').exists())
        finally:
            for child in children:
                child.kill(); child.wait()
                if child.stdout: child.stdout.close()

    def test_a_process_of_this_user_that_cannot_be_looked_into_means_nothing_is_known(self):
        donrac = self.donrac(); proc = self.base / 'proc'
        put(proc / '42' / 'fd', 'not a folder: the open files cannot be listed')
        class Posix:                                 # the Linux side of _busy_paths, on any computer
            def __init__(self, real, **over): self.real = real; self.__dict__.update(over)
            def __getattr__(self, name): return getattr(self.real, name)
        path = Posix(os.path, isdir=lambda p: p == '/proc/self/fd' or os.path.isdir(p))
        def busy(owner, name='x'):
            put(proc / '42' / 'status', 'Name:\t%s\nUid:\t%d\t%d\t%d\t%d\n' % (name, owner, owner, owner, owner))
            with patch.object(donrac, 'os', Posix(os, name='posix', path=path, geteuid=lambda: 1000)), \
                    patch.object(donrac, 'Path', lambda p: proc if p == '/proc' else Path(p)):
                return donrac._busy_paths()
        self.assertEqual(busy(0), set())             # somebody else's: the accepted limit
        self.assertIsNone(busy(1000))                # ours, open files unknown
        for helper in ('(sd-pam)', 'sshd', 'sshd-session', 'ssh-agent'): self.assertEqual(busy(1000, helper), set(), helper)      # there in every SSH login
        for other in ('sshd-x', 'bash', 'sd-pam'): self.assertIsNone(busy(1000, other), other)
        os.unlink(proc / '42' / 'fd'); os.mkdir(proc / '42' / 'fd'); put(proc / '42' / 'cwd', 'not a link: cannot be read')
        self.assertIsNone(busy(1000))                # ours, one link unreadable

    def test_keep_mark_and_a_folder_that_lost_its_mark(self):
        path = self.folder(); put(path / 'giu' / 'sau' / '.onecrew-keep'); put(path / 'giu' / 'x'); put(path / 'bo' / 'y'); self.finish()
        result = self.clean()
        self.assertIn('đánh dấu giữ', self.why(result, path.name)); self.assertTrue((path / 'giu' / 'sau').exists() and (path / 'bo' / 'y').exists())
        (path / '.onecrew-scratch.json').write_text('{"id": "other"}'); put(path / 'moi.log')
        self.assertIn('dấu', self.why(self.clean(), path.name)); self.assertTrue((path / 'moi.log').exists())

    def test_a_keep_mark_inside_a_git_directory_keeps_the_whole_folder(self):
        path = self.folder(); git(self.base, 'clone', '-q', str(self.root), str(path / 'clone')); put(path / 'rac.log')
        put(path / 'clone' / '.git' / '.onecrew-keep'); self.finish()
        self.assertIn('đánh dấu giữ', self.why(self.clean(), path.name))
        self.assertTrue((path / 'clone' / 'a.txt').exists() and (path / 'rac.log').exists())

    def linked_file(self, donrac, at, target):
        """`at` becomes a link to `target`; where Windows refuses file links, the link test of the module says so for that one path."""
        if os.path.lexists(at): os.remove(at)
        try:
            os.symlink(target, at); return contextlib.nullcontext()
        except OSError:
            shutil.copyfile(target, at); real = donrac._linked
            return patch.object(donrac, '_linked', lambda p: os.path.normcase(str(p)) == os.path.normcase(str(at)) or real(p))

    def test_a_marker_that_is_a_link_is_no_marker(self):
        donrac = self.donrac(); path = self.folder(); put(path / 'f.log')
        shutil.copyfile(path / '.onecrew-scratch.json', self.base / 'dau-ngoai'); self.finish()
        with self.linked_file(donrac, path / '.onecrew-scratch.json', self.base / 'dau-ngoai'):
            result = self.clean()
        self.assertIn('dấu', self.why(result, path.name)); self.assertTrue((path / 'f.log').exists())

    def test_a_copied_marker_without_a_ledger_row_is_not_enough(self):
        path = self.folder(); other = self.base / 'cua-nguoi-khac'; put(other / 'quy')
        shutil.copyfile(path / '.onecrew-scratch.json', other / '.onecrew-scratch.json')
        self.folder('--add', str(other))
        self.assertEqual([p['kind'] for k, p in self.kinds() if k == 'plan.scratch'], ['home', 'listed'])
        self.finish(); self.clean()
        self.assertTrue((other / 'quy').exists())

    def test_a_lock_file_that_is_a_link_is_never_opened(self):
        donrac = self.donrac(); path = self.folder(); put(path / 'f.log'); put(self.base / 'ngoai-khoa'); self.finish()
        with self.linked_file(donrac, path / '.onecrew-lock', self.base / 'ngoai-khoa'):
            result = self.clean()
        self.assertIn('tệp khóa', self.why(result, path.name)); self.assertTrue((path / 'f.log').exists())

    def test_a_ledger_with_a_linked_file_beside_it_is_kept(self):
        donrac = self.donrac(); path = self.folder(); other = self.base / 'du-an-khac'; other.mkdir()
        self.ledger_at(path / 'so-thu', other, False); put(self.base / 'ngoai-so'); self.finish()
        with self.linked_file(donrac, path / 'so-thu' / 'ledger.sqlite3-shm', self.base / 'ngoai-so'):
            result = self.clean()
        self.assertIn('liên kết', self.why(result, 'so-thu')); self.assertTrue((path / 'so-thu' / 'ledger.sqlite3').exists())

    def test_an_entry_named_like_trash_is_probed_like_any_other(self):
        path = self.folder(); put(path / '.xoa-cua-toi' / 'a'); put(path / '.xoa-cua-toi' / 'b'); self.finish()
        with open(path / '.xoa-cua-toi' / 'b', 'rb'):
            result = self.clean()
        self.assertRegex(self.why(result, '.xoa-cua-toi'), 'đang')
        self.assertTrue((path / '.xoa-cua-toi' / 'a').exists())

    def ledger_at(self, where, project, approved):
        where.mkdir(parents=True)
        conn = sqlite3.connect(where / 'ledger.sqlite3')
        conn.executescript('CREATE TABLE tasks(id TEXT, project_path TEXT); CREATE TABLE events(task_id TEXT, kind TEXT)')
        conn.execute('INSERT INTO tasks VALUES (?,?)', ('t', str(project)))
        if approved: conn.execute("INSERT INTO events VALUES ('t','plan.approved')")
        conn.commit(); conn.close()

    def test_a_ledger_in_use_by_a_project_outside_is_kept(self):
        from onecrew.v2 import where
        path = self.folder()
        other = self.base / 'du-an-khac'; other.mkdir(); attached = self.base / 'du-an-gan'; attached.mkdir()
        self.ledger_at(path / 'so-duyet', other, True)
        self.ledger_at(path / 'so-gan', self.base / 'khong-co', False); where.register_project(attached, path / 'so-gan')
        self.ledger_at(path / 'so-config', other, False); put(other / '.onecrew' / 'config.json', json.dumps({'state_root': str(path / 'so-config')}))
        self.ledger_at(path / 'so-thu', other, False)
        self.ledger_at(path / 'so-vang', self.base / 'o-dia-chua-gan', True)
        put(path / 'so-hong' / 'ledger.sqlite3', 'not a database')
        self.finish()
        result = self.clean()
        self.assertIn('chủ đã duyệt', self.why(result, 'so-duyet')); self.assertIn('đang dùng', self.why(result, 'so-gan'))
        self.assertIn('đang dùng', self.why(result, 'so-config')); self.assertIn('không đọc được', self.why(result, 'so-hong'))
        self.assertFalse((path / 'so-thu').exists())
        self.assertIn('chủ đã duyệt', self.why(result, 'so-vang'))


class AddAndReportTests(Base):
    def test_a_folder_that_existed_is_only_listed_and_a_new_one_is_cleaned(self):
        old = self.base / 'co-san'; put(old / 'quy.txt'); new = self.base / 'moi tạo'
        self.assertEqual(self.folder('--add', str(old)), old); self.folder('--add', str(new)); put(new / 'f.log')
        self.assertEqual([p['kind'] for k, p in self.kinds() if k == 'plan.scratch'], ['listed', 'owned'])
        self.assertFalse((old / '.onecrew-scratch.json').exists())
        self.finish()
        result = self.clean()
        self.assertIn('chỉ liệt kê', self.why(result, 'co-san')); self.assertTrue((old / 'quy.txt').exists()); self.assertFalse(new.exists())

    def test_a_listed_folder_inside_the_scratch_folder_stays(self):
        donrac = self.donrac(); path = self.folder(); put(path / 'con' / 'co-san' / 'quy'); put(path / 'con' / 'rac')
        self.assertEqual(donrac.scratch(self.ledger, NAME, str(path / 'con'))['kind'], 'home')       # inside: nothing to add
        with self.ledger.transaction(write=True) as conn:
            plans.emit(self.ledger, conn, plans.anchor_events(self.ledger, conn, NAME)['task_id'], 'plan.scratch',
                       {'plan': NAME, 'path': str(path / 'con' / 'co-san'), 'kind': 'listed', 'project': str(self.root)})
        self.finish()
        self.assertIn('liệt kê', self.why(self.clean(), 'co-san'))
        self.assertTrue((path / 'con' / 'co-san' / 'quy').exists()); self.assertFalse((path / 'con' / 'rac').exists())

    def test_a_listed_folder_reached_through_a_link_keeps_the_whole_folder(self):
        path = self.folder(); put(path / 'that' / 'co-san' / 'quy'); put(path / 'rac.log')
        junction(path / 'that', self.base / 'loi')
        with self.ledger.transaction(write=True) as conn:
            plans.emit(self.ledger, conn, plans.anchor_events(self.ledger, conn, NAME)['task_id'], 'plan.scratch',
                       {'plan': NAME, 'path': str(self.base / 'loi' / 'co-san'), 'kind': 'listed', 'project': str(self.root)})
        self.finish()
        self.assertIn('qua liên kết', self.why(self.clean(), path.name))
        self.assertTrue((path / 'that' / 'co-san' / 'quy').exists() and (path / 'rac.log').exists())

    def test_a_scratch_home_that_is_a_link_is_never_a_place_to_write(self):
        from onecrew.v2 import active_plan
        donrac = self.donrac(); (self.base / 'noi-khac').mkdir(); junction(self.base / 'noi-khac', self.base / 'thu-tam')
        with self.ledger.transaction() as conn:
            task = plans.anchor_events(self.ledger, conn, NAME)['task_id']
        self.assertEqual(active_plan._plan_folder(self.root, self.ledger.state_root, task, NAME), [])
        self.assertIsNone(donrac.hook_note({'plan': NAME, 'state_root': str(self.ledger.state_root), 'project': str(self.root), 'anchor_task': task}, self.root))
        with self.assertRaises(LedgerError): donrac.scratch(self.ledger, NAME)
        self.assertEqual(list((self.base / 'noi-khac').iterdir()), [])

    def test_a_parent_swapped_after_the_checks_stops_the_cleanup(self):
        donrac = self.donrac(); path = self.folder(); put(path / 'f.log'); self.finish()
        real = donrac._Lock.__enter__
        def swap(lock):                              # the folder stays the same one, its parent does not
            self.assertTrue(str(path).startswith(str(self.base)))
            os.rename(path.parent, self.base / 'cha-cu'); path.parent.mkdir(); os.rename(self.base / 'cha-cu' / path.name, path)
            return real(lock)
        with patch.object(donrac._Lock, '__enter__', swap): result = self.clean()
        self.assertIn('đã đổi', self.why(result, path.name)); self.assertTrue((path / 'f.log').exists())

    def test_a_computer_that_cannot_tell_who_uses_what_keeps_everything(self):
        donrac = self.donrac(); path = self.folder(); put(path / 'f.log'); self.finish()
        with patch.object(donrac, '_busy_paths', return_value=None): result = self.clean()
        self.assertIn('không kiểm được', self.why(result, path.name)); self.assertTrue((path / 'f.log').exists())

    def test_a_folder_made_by_somebody_else_meanwhile_is_not_taken(self):
        donrac = self.donrac(); real = donrac._refusal
        with self.ledger.transaction() as conn:
            task = plans.anchor_events(self.ledger, conn, NAME)['task_id']
        path = donrac.folder_for(self.root, self.ledger.state_root, task, NAME)
        def meanwhile(ledger, folder):               # asked after the folder was seen to be absent, before it is made
            put(path / 'cua-ai-do'); return real(ledger, folder)
        with patch.object(donrac, '_refusal', meanwhile), self.assertRaises(LedgerError): donrac.scratch(self.ledger, NAME)
        self.assertEqual(sorted(p.name for p in path.iterdir()), ['cua-ai-do'])
        self.assertEqual([k for k, p in self.kinds() if k == 'plan.scratch'], [])

    def test_a_folder_attached_after_the_checks_is_not_emptied(self):
        from onecrew.v2 import where
        donrac = self.donrac(); path = self.folder(); put(path / 'f.log'); self.finish()
        real = donrac._Lock.__enter__
        def attach(lock):
            where.register_project(path, self.base / 'so-khac'); return real(lock)
        with patch.object(donrac._Lock, '__enter__', attach): result = self.clean()
        self.assertIn('đã đổi', self.why(result, path.name)); self.assertTrue((path / 'f.log').exists())

    def test_places_it_refuses_to_make(self):
        donrac = self.donrac()
        for bad in (self.root / 'trong-du-an', self.ledger.state_root / 'trong-so'):
            self.assertEqual(self.cli('plan', 'scratch', NAME, '--add', str(bad))[0], 2); self.assertFalse(bad.exists())
        junction(self.root, self.base / 'lien-ket')
        with self.assertRaises(LedgerError): donrac.scratch(self.ledger, NAME, str(self.base / 'lien-ket'))
        self.assertTrue(donrac._refusal(self.ledger, self.base))
        self.assertTrue(donrac._refusal(self.ledger, Path.home())); self.assertTrue(donrac._refusal(self.ledger, tempfile.gettempdir()))

    def test_digest_and_tracking_page_say_what_is_left_until_it_is_gone(self):
        from onecrew.v2 import tracking_list
        path = self.folder(); put(path / 'giu' / '.onecrew-keep')
        self.assertNotIn('Còn rác', report.render_digest(self.ledger.state_root))           # an open plan: work in progress
        self.finish(); self.clean()
        line = report.render_digest(self.ledger.state_root)
        self.assertIn(f'Còn rác: {NAME} (1 mục)', line)
        self.assertIn('Còn rác', tracking_list.page(self.ledger.state_root)['list'].get('leftover', ''))
        (path / 'giu' / '.onecrew-keep').unlink(); self.clean()
        self.assertNotIn('Còn rác', report.render_digest(self.ledger.state_root))
        self.assertNotIn('leftover', tracking_list.page(self.ledger.state_root)['list'])

    def test_one_cleanup_at_a_time(self):
        donrac = self.donrac(); path = self.folder()
        for i in range(150): put(path / f'd{i}' / 'f')
        self.finish()
        with donrac._Lock(path) as mine:
            self.assertTrue(mine)
            self.assertIn('lệnh dọn khác', self.why(self.clean(), path.name)); self.assertTrue((path / 'd0' / 'f').exists())
        command = [sys.executable, '-X', 'utf8', '-c', 'import sys; from onecrew.v2 import plan_cli; sys.exit(plan_cli.main(sys.argv[1:]))',
                   '--project', str(self.root), '--state-root', str(self.ledger.state_root), 'plan', 'cleanup', NAME]
        env = dict(os.environ, PYTHONPATH=str(Path(onecrew.__file__).resolve().parents[1]))
        both = [subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env) for _ in range(2)]
        for one in both:
            out, err = one.communicate(timeout=120)
            self.assertEqual(one.returncode, 0, (out + err).decode('utf-8', 'replace'))
        self.assertFalse(path.exists()); self.assertEqual(sorted(p.name for p in path.parent.iterdir()), [])        # nothing is left beside it

    def test_low_disk_is_one_line_and_never_a_refusal(self):
        donrac = self.donrac()
        with patch.dict(os.environ, {'ONECREW_MIN_FREE_GB': '1000000'}): line = donrac.low_disk(self.root)
        self.assertIn('ổ sắp đầy', line); self.assertNotIn('\n', line)
        with patch.dict(os.environ, {'ONECREW_MIN_FREE_GB': '0'}): self.assertEqual(donrac.low_disk(self.root), '')

    def test_the_lead_is_told_where_and_may_write_there(self):
        from onecrew.v2 import active_plan, hook_cli
        donrac = self.donrac()
        plan = {'plan': NAME, 'state_root': str(self.ledger.state_root), 'project': str(self.root)}
        with self.ledger.transaction() as conn:
            plan['anchor_task'] = plans.anchor_events(self.ledger, conn, NAME)['task_id']
        self.assertIsNone(donrac.hook_note(plan, self.root, only_existing=True))
        path = self.folder()
        self.assertIn(str(path), donrac.hook_note(plan, self.root, only_existing=True))
        judged = dict(plan, owned=['a.txt'], non_goals=[], protected=list(active_plan.DEFAULT_PROTECTED), revision=1)
        with patch.object(active_plan.tempfile, 'gettempdir', return_value=str(self.base / 'other-temp')):
            judged['scratch'] = active_plan.scratch_places(self.root) + active_plan._plan_folder(self.root, self.ledger.state_root, plan['anchor_task'], NAME)
        self.assertIsNone(hook_cli.judge_path(judged, self.root, path / 'thu.py', 'Write'))
        self.assertEqual(hook_cli.judge_path(judged, self.root, self.base / 'cho-khac' / 'thu.py', 'Write')[0], 'outside_owned')

    def test_an_occupied_folder_without_the_mark_is_not_named_to_the_lead(self):
        donrac = self.donrac()
        with self.ledger.transaction() as conn:
            task = plans.anchor_events(self.ledger, conn, NAME)['task_id']
        plan = {'plan': NAME, 'state_root': str(self.ledger.state_root), 'project': str(self.root), 'anchor_task': task}
        path = donrac.folder_for(self.root, self.ledger.state_root, task, NAME)
        self.assertIn(str(path), donrac.hook_note(plan, self.root))             # nothing there yet: the lead is told where
        put(path / 'cua-ai-do')
        self.assertIsNone(donrac.hook_note(plan, self.root))

    def test_the_two_events_are_neutral_records(self):
        from onecrew.v2 import compat
        self.assertEqual([compat.event_class(k) for k in ('plan.scratch', 'plan.cleaned')], ['A', 'A'])


def snapshot(folder):
    """{relative path: 'thu muc' or the sha256 of the file}: two equal snapshots mean nothing was created, changed or removed."""
    found = {}
    for here, dirs, files in os.walk(folder):
        for name in dirs: found[os.path.relpath(os.path.join(here, name), folder)] = 'thu muc'
        for name in files:
            with open(os.path.join(here, name), 'rb') as handle: found[os.path.relpath(os.path.join(here, name), folder)] = hashlib.sha256(handle.read()).hexdigest()
    return found


class LockFileTests(Base):
    """A folder that has to stay is not touched at all by the cleanup, its lock file included (ported from the trial script of the lock fix)."""

    def prepared(self, *steps):
        path = self.folder()
        put(path / 'rac.log'); put(path / 'bo' / 'sau' / 'y')
        for step in steps: step(path)
        return path

    def processes_readable(self):
        if self.donrac()._busy_paths() is None: self.skipTest('this machine cannot read its processes: the cleanup keeps everything')

    def kept_untouched(self, path, *, busy=False, unlisted=False, never_locks=True):
        donrac, locked = self.donrac(), []
        enter, entries = donrac._Lock.__enter__, donrac._entries

        def counted(lock):
            locked.append(1); return enter(lock)

        def refusing(at):
            if os.path.normcase(str(at)) == os.path.normcase(str(path)): raise PermissionError('no')
            return entries(at)

        patches = [patch.object(donrac._Lock, '__enter__', counted)]
        if busy: patches.append(patch.object(donrac, '_busy_paths', return_value={donrac._norm(path)}))
        if unlisted: patches.append(patch.object(donrac, '_entries', refusing))
        self.finish()
        before = snapshot(path)
        for one in patches: one.start()
        try: result = self.clean()
        finally:
            for one in reversed(patches): one.stop()
        self.assertTrue(result['kept'])
        self.assertEqual(snapshot(path), before)
        if never_locks: self.assertEqual(locked, [], 'the lock file was opened')

    def test_a_git_directory_is_not_touched(self):
        self.kept_untouched(self.prepared(lambda p: git(p, 'init', '-q')))

    def test_a_git_file_is_not_touched(self):
        self.kept_untouched(self.prepared(lambda p: put(p / '.git', 'gitdir: ../cho-khac\n')))

    def test_a_bare_shaped_folder_is_not_touched(self):
        self.kept_untouched(self.prepared(lambda p: put(p / 'HEAD', 'ref: x\n'), lambda p: (p / 'objects').mkdir(), lambda p: (p / 'refs').mkdir()))

    def test_a_keep_mark_at_the_root_leaves_no_lock_file(self):
        self.kept_untouched(self.prepared(lambda p: put(p / '.onecrew-keep')))

    def test_a_keep_mark_deep_inside_leaves_no_lock_file(self):
        self.kept_untouched(self.prepared(lambda p: put(p / 'a' / 'b' / 'c' / 'd' / '.onecrew-keep')))

    def test_a_root_that_cannot_be_listed_is_not_touched(self):
        self.kept_untouched(self.prepared(), unlisted=True)

    def test_a_folder_in_use_is_not_changed(self):
        self.kept_untouched(self.prepared(), busy=True, never_locks=False)

    def test_a_folder_a_listed_one_reaches_into_is_not_changed(self):
        path = self.prepared()
        junction(path / 'bo', self.base / 'loi')              # a junction on Windows, a symbolic link elsewhere
        with self.ledger.transaction(write=True) as conn:
            plans.emit(self.ledger, conn, plans.anchor_events(self.ledger, conn, NAME)['task_id'], 'plan.scratch',
                       {'plan': NAME, 'path': str(self.base / 'loi' / 'sau'), 'kind': 'listed', 'project': str(self.ledger.project)})
        self.kept_untouched(path, never_locks=False)

    def test_an_existing_lock_file_of_a_folder_that_stays_is_left_as_it_is(self):
        self.kept_untouched(self.prepared(lambda p: put(p / '.onecrew-keep'), lambda p: put(p / '.onecrew-lock', 'co san')))

    def test_an_existing_lock_file_of_a_folder_in_use_is_left_as_it_is(self):
        self.kept_untouched(self.prepared(lambda p: put(p / '.onecrew-lock', 'co san')), busy=True, never_locks=False)

    def test_the_lock_of_another_cleanup_is_left_to_it(self):
        self.processes_readable()
        donrac, path = self.donrac(), self.prepared()
        self.finish()
        other = donrac._Lock(path)
        self.assertTrue(other.__enter__())
        names = sorted(os.listdir(path))
        try: result = self.clean()
        finally: other.__exit__()
        self.assertTrue(result['kept'])
        self.assertEqual(sorted(os.listdir(path)), names)

    def test_an_ordinary_folder_goes_whole_with_its_lock_file(self):
        self.processes_readable()
        path = self.prepared()
        self.finish()
        self.assertEqual(self.clean()['kept'], [])
        self.assertFalse(path.exists())

    def test_two_cleanups_at_once_both_end_well_and_leave_nothing(self):
        self.processes_readable()
        path = self.prepared()
        for n in range(150): put(path / f'd{n}' / 'f')
        self.finish()
        code = ('import sys; sys.path.insert(0, sys.argv[1]); from onecrew.ledger import Ledger; from onecrew.v2 import donrac; '
                'donrac.clean(Ledger(sys.argv[2], sys.argv[3]), sys.argv[4])')
        tree = str(Path(onecrew.__file__).resolve().parents[1])
        both = [subprocess.Popen([sys.executable, '-B', '-X', 'utf8', '-c', code, tree, str(self.ledger.project), str(self.ledger.state_root), NAME],
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE) for _ in range(2)]
        for one in both:
            out, err = one.communicate(timeout=120)
            self.assertEqual(one.returncode, 0, (out + err).decode('utf-8', 'replace')[-400:])
        self.assertFalse(path.exists())
        self.assertEqual(os.listdir(path.parent), [])


if __name__ == '__main__':
    unittest.main()
