"""BAOVETEST (option chan-khi-loi): a failed read of git is not "there are no tests to protect".

Reading HEAD says ok / no_repo / no_commit / error. An export made while git cannot be read says frozen_tests_unknown and is never taken over by the
next export; plan lint warns owned_tests_unknown; the hook refuses a file that looks like a test (rule existing_test_unknown) until an export reads
HEAD. Outside git and before the first commit stay quiet.

Rule of these cases (checker kiem-baovetest.py): a case of new behaviour fails BY ASSERTION on the base 2.5.0.dev35 (18633f6). git is broken only
for the module that reads HEAD (onecrew.v2.lint) and only for the duration of one export or lint.
"""
import contextlib
import json
import os
import subprocess
import sys
import tempfile
import types
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))          # test_v2_l2 imports test_v2_l1 by its plain name
from test_v2_l2 import HookFixture, owned_plan                    # noqa: E402

from onecrew.ledger import Ledger                                   # noqa: E402
from onecrew.v2 import active_plan, hook_cli, lint, namespaces      # noqa: E402
from onecrew.v2 import plan as plans                                # noqa: E402
from tests.v2_fixture import AUTHOR, plan_json, sourced             # noqa: E402

WARNING = 'owned_tests_unknown'
KNOWN = 'owned_covers_existing_tests'
RULE = 'existing_test_unknown'
GRANT = {'edit': True, 'commands': True, 'edit_tests': True, 'self_decide': ['Q1', 'Q2', 'Q3', 'Q4', 'Q5', 'Q9', 'Q12']}
OWNED = ['a.txt', 'src/', 'tests/']
KINDS = ('oserror', 'timeout', 'exit128')


@contextlib.contextmanager
def broken_git(kind):
    """While active, the git calls of lint that read HEAD fail: oserror (git cannot be started), timeout, or exit128 (ls-tree only: the repository
    and its commit are real). Every other command, and every other module, runs for real."""
    real = subprocess.run

    def fake(argv, *args, **kwargs):
        words = [str(word) for word in argv]
        reads = words[0] == 'git' and ('ls-tree' in words or 'rev-parse' in words)
        if reads and kind == 'oserror': raise FileNotFoundError('git')
        if reads and kind == 'timeout': raise subprocess.TimeoutExpired(words, 120)
        if reads and kind == 'exit128' and 'ls-tree' in words: return subprocess.CompletedProcess(words, 128, b'', b'fatal: unable to read')
        return real(argv, *args, **kwargs)

    proxy = types.SimpleNamespace(run=fake, SubprocessError=subprocess.SubprocessError, TimeoutExpired=subprocess.TimeoutExpired,
                                  CompletedProcess=subprocess.CompletedProcess)
    with mock.patch.object(lint, 'subprocess', proxy):
        yield


class TestBaoVeTest(HookFixture):
    def setUp(self):
        super().setUp()
        (self.root / 'tests').mkdir()
        (self.root / 'tests' / 'test_a.py').write_text('def test_a():\n    assert True\n', encoding='utf-8')
        self.git('add', '.'); self.git('commit', '-qm', 'existing tests')

    # ---- helpers ------------------------------------------------------------------------------------------------------------------
    def value(self, **extra):
        return owned_plan(**dict({'scope': {'owned': OWNED}}, **extra))

    def enforce_broken(self, kind='oserror', mode='enforce', **extra):
        with broken_git(kind):
            self.enforce(value=self.value(**extra), mode=mode)

    def copies(self):
        return [self.root / '.onecrew' / 'active-plan.json', namespaces.active_file(self.ledger, 'P1')]

    def documents(self):
        return [json.loads(Path(path).read_text(encoding='utf-8')) for path in self.copies()]

    def check(self, rel):
        return self.run_hook('check', self.edit(rel))

    def lint_codes(self, project=None, state=None, **extra):
        reader = lint.ReadOnlyLedger(project or self.root, state or self.ledger.state_root)
        reasons, warnings = lint.check(reader, sourced(plan_json(scope={'owned': ['a.txt', 'tests/']}, **extra)), AUTHOR)
        return reasons, dict(warnings)

    def assert_unknown(self, flag=True):
        for document in self.documents():
            if flag:
                self.assertIs(document.get('frozen_tests_unknown'), True, document.get('frozen_tests'))
                self.assertEqual(document.get('frozen_tests'), [])
            else:
                self.assertNotIn('frozen_tests_unknown', document)

    # ---- the four states --------------------------------------------------------------------------------------------------------------
    def test_head_state_names_four_states(self):
        self.assertTrue(hasattr(lint, 'head_state'), 'reading HEAD has no state')
        state, files = lint.head_state(self.root)
        self.assertEqual(state, 'ok')
        self.assertIn('tests/test_a.py', files)
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder) / 'p'; project.mkdir()
            self.assertEqual(lint.head_state(project), ('no_repo', []))
            subprocess.run(['git', '-C', str(project), 'init', '-q'], check=True)
            self.assertEqual(lint.head_state(project), ('no_commit', []))
        for kind in KINDS:
            with self.subTest(kind=kind), broken_git(kind):
                self.assertEqual(lint.head_state(self.root), ('error', []))
        self.assertEqual(lint.head_files(self.root), files)

    def test_head_that_cannot_be_read_in_a_repository_with_commits_is_an_error(self):
        branch = self.git('symbolic-ref', '--short', 'HEAD')
        ref = self.root / '.git' / 'refs' / 'heads' / branch
        saved = ref.read_bytes()
        ref.write_bytes(b'')                                                    # a ref torn by a crash
        self.assertEqual(lint.head_state(self.root)[0], 'error')
        ref.write_bytes(saved)
        self.git('switch', '-q', '--orphan', 'empty')                          # HEAD names no commit, but the repository holds some
        self.assertEqual(lint.head_state(self.root)[0], 'error')
        tip = self.git('rev-parse', branch)
        self.git('branch', '-q', '-D', branch)                                  # no ref left at all: the commits are still in the repository
        self.assertEqual(lint.head_state(self.root), ('error', []))
        self.git('branch', branch, tip)
        self.git('switch', '-q', branch)
        (self.root / '.git' / 'HEAD').write_bytes(b'garbage\n')                 # git refuses the repository: not "outside git"
        self.assertEqual(lint.head_state(self.root)[0], 'error')
        with tempfile.TemporaryDirectory() as folder:
            bare = Path(folder) / 'bare.git'                                   # a bare repository has no .git entry
            subprocess.run(['git', 'init', '--bare', '-q', str(bare)], check=True)
            self.assertEqual(lint.head_state(bare), ('no_commit', []))
            (bare / 'config').write_bytes(b'[core\n')                            # git refuses it; its layout is still a repository's
            self.assertEqual(lint.head_state(bare), ('error', []))
            self.assertEqual(lint.head_state(bare / 'objects'), ('error', []))   # a folder inside it
            plain = Path(folder) / 'plain'                                       # folders named objects and refs are not a repository,
            (plain / 'objects').mkdir(parents=True); (plain / 'refs').mkdir(); (plain / 'tests').mkdir()
            self.assertEqual(lint.head_state(plain), ('no_repo', []))
            (plain / 'HEAD').write_text('how to head a letter\n', encoding='utf-8')   # not even with an ordinary file named HEAD
            self.assertEqual(lint.head_state(plain), ('no_repo', []))
            self.assertEqual(lint.head_state(plain / 'tests'), ('no_repo', []))
            (plain / 'HEAD').write_bytes(b'0' * 40 + b'\n')                      # what git itself would write there is
            self.assertEqual(lint.head_state(plain / 'tests'), ('error', []))

    def test_commits_in_a_pack_without_its_index_are_not_no_commit(self):
        branch = self.git('symbolic-ref', '--short', 'HEAD')
        self.git('repack', '-q', '-a', '-d')
        packs = self.root / '.git' / 'objects' / 'pack'
        for index in packs.glob('*.idx'):
            os.chmod(index, 0o600); index.unlink()
        self.assertTrue(list(packs.glob('*.pack')), 'the commits are in a pack')
        (self.root / '.git' / 'refs' / 'heads' / branch).write_bytes(b'')       # and the branch ref is torn
        self.assertEqual(lint.head_state(self.root), ('error', []))

    def test_a_new_repository_with_staged_files_is_still_no_commit(self):
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder) / 'p'; project.mkdir()
            subprocess.run(['git', '-C', str(project), 'init', '-q'], check=True)
            (project / 'test_a.py').write_text('x = 1\n', encoding='utf-8')
            subprocess.run(['git', '-C', str(project), 'add', '.'], check=True)
            self.assertEqual(lint.head_state(project), ('no_commit', []))
            (project / '.git' / 'refs' / 'heads' / 'left').write_bytes(b'')    # a ref, even torn, means there was a commit
            self.assertEqual(lint.head_state(project), ('error', []))

    def test_a_place_that_cannot_be_looked_into_shows_no_repository_mark(self):
        class Denied:                                                          # lint's view of `os`: looking for a .git is refused
            def __getattr__(self, name):
                return getattr(os, name)

            def lstat(self, path):
                if str(path).endswith('.git'): raise PermissionError(13, 'denied', str(path))
                return os.lstat(path)

        with tempfile.TemporaryDirectory() as folder:
            plain = Path(folder) / 'plain'; plain.mkdir()
            with mock.patch.object(lint, 'os', Denied()):
                with broken_git('oserror'):
                    self.assertEqual(lint.head_state(plain), ('no_repo', []))   # a plain folder is not flagged
                    self.assertEqual(lint.head_state(self.root), ('no_repo', []))   # the price: a real one passes as outside git, never reused
                with broken_git('exit128'):
                    self.assertEqual(lint.head_state(self.root), ('error', []))     # git had already said there is a repository

    def refusing(self, ends):
        """lint's view of `os`, where listing a folder whose path ends so fails as a disk error would."""
        class Failing:
            def __getattr__(self, name):
                return getattr(os, name)

            def scandir(self, path):
                if str(path).replace('\\', '/').endswith(ends): raise OSError(5, 'input/output error', str(path))
                return os.scandir(path)

        return mock.patch.object(lint, 'os', Failing())

    def test_objects_git_did_not_list_or_could_not_be_read_are_not_no_commit(self):
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder) / 'p'; project.mkdir()
            subprocess.run(['git', '-C', str(project), 'init', '-q'], check=True)
            (project / 'a.txt').write_text('one\n')
            subprocess.run(['git', '-C', str(project), 'add', '.'], check=True)
            self.assertEqual(lint.head_state(project), ('no_commit', []))
            real = subprocess.run

            def silent(argv, *args, **kwargs):                                   # git lists nothing although a loose object is there
                if 'cat-file' in argv: return subprocess.CompletedProcess(argv, 0, b'', b'')
                return real(argv, *args, **kwargs)

            proxy = types.SimpleNamespace(run=silent, SubprocessError=subprocess.SubprocessError, TimeoutExpired=subprocess.TimeoutExpired,
                                          CompletedProcess=subprocess.CompletedProcess)
            with mock.patch.object(lint, 'subprocess', proxy):
                self.assertEqual(lint.head_state(project), ('error', []))
            loose = next(p.name for p in (project / '.git' / 'objects').iterdir() if len(p.name) == 2)
            with self.refusing('objects/' + loose):
                self.assertEqual(lint.head_state(project), ('error', []))

    def test_refs_that_cannot_be_read_are_not_no_refs(self):
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder) / 'p'; project.mkdir()
            subprocess.run(['git', '-C', str(project), 'init', '-q'], check=True)
            for ends in ('.git/refs', '.git/refs/heads'):
                with self.subTest(folder=ends), self.refusing(ends):
                    self.assertEqual(lint.head_state(project), ('error', []))
            self.assertEqual(lint.head_state(project), ('no_commit', []))

    def test_a_head_naming_a_ref_git_would_not_accept_is_not_a_repository(self):
        with tempfile.TemporaryDirectory() as folder:
            plain = Path(folder) / 'plain'
            (plain / 'objects').mkdir(parents=True); (plain / 'refs').mkdir()
            with broken_git('oserror'):                                          # git gives no answer: the files decide
                for name in ('refs/heads/a..b', 'refs/heads/a@{1}', 'refs/heads/a~1', 'refs/heads/x.lock', 'refs/heads/.hidden',
                             'refs/heads/end.', 'refs//heads', 'refs/heads/a:b'):
                    with self.subTest(ref=name):
                        (plain / 'HEAD').write_text('ref: ' + name + '\n', encoding='utf-8')
                        self.assertEqual(lint.head_state(plain), ('no_repo', []))
                (plain / 'HEAD').write_text('ref: refs/heads/feature/one.two-3_x\n', encoding='utf-8')
                self.assertEqual(lint.head_state(plain), ('error', []))
                for written in (b'ref:refs/heads/main\n', b'ref:\trefs/heads/main\n', b'ref:  refs/heads/main\n', b'ref: refs/heads/main \n',
                                b'ref: refs/heads/main\n\n', b'0' * 40 + b' \n'):          # git writes none of these
                    with self.subTest(head=written):
                        (plain / 'HEAD').write_bytes(written)
                        self.assertEqual(lint.head_state(plain), ('no_repo', []))
                for written in (b'ref: refs/heads/main', b'ref: refs/heads/main\n', b'0' * 64 + b'\n'):
                    with self.subTest(head=written):
                        (plain / 'HEAD').write_bytes(written)
                        self.assertEqual(lint.head_state(plain), ('error', []))

    def test_the_common_folder_git_names_is_taken_as_written(self):
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder) / 'p'; project.mkdir()
            subprocess.run(['git', '-C', str(project), 'init', '-q'], check=True)
            for name in (' side', 'side'):
                (project / name / 'objects' / 'pack').mkdir(parents=True); (project / name / 'refs').mkdir()
            (project / ' side' / 'objects' / 'pack' / 'pack-1.pack').write_bytes(b'PACK')     # the folder git names holds a pack; its look-alike not
            real = subprocess.run
            named = {'value': b' side\n'}

            def fake(argv, *args, **kwargs):
                if '--git-common-dir' in argv: return subprocess.CompletedProcess(argv, 0, named['value'], b'')
                return real(argv, *args, **kwargs)

            proxy = types.SimpleNamespace(run=fake, SubprocessError=subprocess.SubprocessError, TimeoutExpired=subprocess.TimeoutExpired,
                                          CompletedProcess=subprocess.CompletedProcess)
            with mock.patch.object(lint, 'subprocess', proxy):
                self.assertEqual(lint.head_state(project), ('error', []))
                named['value'] = b'gone\n'                                       # a folder that is not there was not looked into
                self.assertEqual(lint.head_state(project), ('error', []))
                named['value'] = b'side\n'
                self.assertEqual(lint.head_state(project), ('no_commit', []))

    def test_a_missing_or_slow_git_outside_any_repository_is_not_flagged(self):
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder) / 'p'; (project / 'tests').mkdir(parents=True)
            (project / 'a.txt').write_text('one\n')
            Ledger(project, Path(folder) / 'state')
            for kind in ('oserror', 'timeout'):
                with self.subTest(kind=kind), broken_git(kind):
                    self.assertEqual(lint.head_state(project), ('no_repo', []))
                    _, warnings = self.lint_codes(project=project, state=Path(folder) / 'state')
                    self.assertNotIn(WARNING, warnings)

    def test_a_head_file_longer_than_the_limit_is_not_a_repository(self):
        with tempfile.TemporaryDirectory() as folder:
            plain = Path(folder) / 'plain'
            (plain / 'objects').mkdir(parents=True); (plain / 'refs').mkdir()
            (plain / 'HEAD').write_bytes(b'ref: refs/heads/main\n' + b' ' * 5000 + b'and then something else\n')
            with broken_git('oserror'):                                          # git gives no answer: the files decide
                self.assertEqual(lint.head_state(plain), ('no_repo', []))
                (plain / 'HEAD').write_bytes(b'ref: refs/heads/main\n')
                self.assertEqual(lint.head_state(plain), ('error', []))

    def test_a_dot_git_link_whose_target_is_gone_is_an_error(self):
        with tempfile.TemporaryDirectory() as folder:
            target, project = Path(folder) / 'moved-away', Path(folder) / 'p'
            target.mkdir(); project.mkdir()
            if os.name == 'nt':                                                  # a junction needs no privilege on Windows
                import _winapi
                _winapi.CreateJunction(str(target), str(project / '.git'))
            else:
                os.symlink(target, project / '.git', target_is_directory=True)
            os.rmdir(target)
            self.assertEqual(lint.head_state(project), ('error', []))
            os.rmdir(project / '.git') if os.name == 'nt' else os.unlink(project / '.git')

    def test_only_a_list_recorded_as_read_is_reused(self):
        self.enforce(value=self.value())
        for document in self.documents(): self.assertEqual(document.get('frozen_tests_state'), 'ok')
        os.rename(self.root / '.git', Path(self.temp.name) / 'git-away')        # an export that finds no repository ...
        namespaces.active_file(self.ledger, 'P1').unlink()
        active_plan.export(self.ledger, 'P1', strict=True)
        self.assertEqual([(d['frozen_tests'], d['frozen_tests_state']) for d in self.documents()], [([], 'no_repo')] * 2)
        os.rename(Path(self.temp.name) / 'git-away', self.root / '.git')        # ... is read again by the next export of the same revision
        active_plan.export(self.ledger, 'P1', strict=True)
        for document in self.documents(): self.assertEqual(document['frozen_tests'], ['tests/test_a.py'])

    def test_a_list_taken_before_the_first_commit_is_kept(self):
        self.enforce(value=self.value())
        os.rename(self.root / '.git', Path(self.temp.name) / 'git-away')
        subprocess.run(['git', '-C', str(self.root), 'init', '-q'], check=True)  # a new repository: no commit object at all
        namespaces.active_file(self.ledger, 'P1').unlink()
        active_plan.export(self.ledger, 'P1', strict=True)
        self.assertEqual([(d['frozen_tests'], d['frozen_tests_state']) for d in self.documents()], [([], 'no_commit')] * 2)
        self.git('config', 'user.name', 'T'); self.git('config', 'user.email', 't@localhost')
        self.git('add', '.'); self.git('commit', '-qm', 'the first commit, with the test the work wrote')
        active_plan.export(self.ledger, 'P1', strict=True)                      # a later export of the same revision keeps the empty list
        self.assertEqual([(d['frozen_tests'], d['frozen_tests_state']) for d in self.documents()], [([], 'no_commit')] * 2)
        code, out, err = self.check('tests/test_a.py')
        self.assertEqual(code, 0, out + err)

    def test_an_export_written_before_the_state_was_recorded_is_read_again(self):
        self.enforce(value=self.value())
        for path in self.copies():                                              # what the base wrote when git failed: [] and nothing else
            document = json.loads(Path(path).read_text(encoding='utf-8'))
            document.pop('frozen_tests_state', None)
            document['frozen_tests'] = []
            Path(path).write_text(json.dumps(document), encoding='utf-8')
        active_plan.export(self.ledger, 'P1', strict=True)
        for document in self.documents():
            self.assertEqual((document['frozen_tests'], document.get('frozen_tests_state')), (['tests/test_a.py'], 'ok'))

    # ---- the export ---------------------------------------------------------------------------------------------------------------
    def test_export_marks_unreadable_head_and_lists_nothing(self):
        self.enforce_broken()
        self.assert_unknown()

    def test_each_kind_of_read_failure_is_unreadable(self):
        self.enforce(value=self.value())
        for kind in KINDS:
            with self.subTest(kind=kind):
                namespaces.active_file(self.ledger, 'P1').unlink()              # no earlier list to take over: this export reads
                with broken_git(kind):
                    active_plan.export(self.ledger, 'P1', strict=True)
                self.assert_unknown()

    def test_unreadable_first_export_is_not_reused(self):
        self.enforce_broken()
        self.assert_unknown()
        active_plan.export(self.ledger, 'P1', strict=True)                      # git works again: the same revision reads HEAD
        self.assert_unknown(False)
        for document in self.documents(): self.assertEqual(document['frozen_tests'], ['tests/test_a.py'])

    def test_a_new_approved_revision_reads_head_again_after_error(self):
        self.enforce_broken()
        self.assert_unknown()
        plans.amend(self.ledger, 'P1', self.value(scope={'owned': OWNED + ['more.txt']}), 'need more.txt', 'claude')
        plans.approve(self.ledger, 'P1', 'owner', 'yes again')
        document = self.documents()[0]
        self.assertEqual((document['revision'], document['frozen_tests']), (2, ['tests/test_a.py']))
        self.assert_unknown(False)

    def test_export_outside_git_and_without_commit_is_quiet(self):
        self.enforce(value=self.value())
        os.rename(self.root / '.git', Path(self.temp.name) / 'git-away')
        for commits in (False, True):                                           # no repository; then a repository with no commit
            with self.subTest(repository=commits):
                if commits: subprocess.run(['git', '-C', str(self.root), 'init', '-q'], check=True)
                namespaces.active_file(self.ledger, 'P1').unlink()
                active_plan.export(self.ledger, 'P1', strict=True)
                self.assert_unknown(False)
                for document in self.documents(): self.assertEqual(document['frozen_tests'], [])
                code, out, err = self.check('tests/test_a.py')
                self.assertEqual(code, 0, out + err)

    def test_a_list_that_was_read_is_still_reused_after_a_later_error(self):
        self.enforce(value=self.value())
        with broken_git('oserror'):
            active_plan.export(self.ledger, 'P1', strict=True)
        for document in self.documents(): self.assertEqual(document['frozen_tests'], ['tests/test_a.py'])
        self.assert_unknown(False)

    def test_edit_tests_granted_exports_no_flag_even_when_git_fails(self):
        self.enforce_broken(authority=dict(GRANT))
        for document in self.documents(): self.assertEqual(document.get('frozen_tests'), [])
        self.assert_unknown(False)
        with broken_git('oserror'):
            _, warnings = self.lint_codes(authority=dict(GRANT))
        self.assertNotIn(WARNING, warnings)

    # ---- plan lint ------------------------------------------------------------------------------------------------------------------
    def test_lint_warns_when_head_unreadable(self):
        for kind in KINDS:
            with self.subTest(kind=kind):
                with broken_git(kind):
                    reasons, warnings = self.lint_codes()
                self.assertIn(WARNING, warnings)
                self.assertIn('git không đọc được', warnings[WARNING])
                self.assertEqual(reasons, [], 'the warning must not be a refusal')
                self.assertNotIn(KNOWN, warnings)

    def test_lint_quiet_outside_git_and_without_commit(self):
        for git in (False, True):
            with self.subTest(git=git), tempfile.TemporaryDirectory() as folder:
                project = Path(folder) / 'p'; project.mkdir()
                (project / 'a.txt').write_text('one\n'); (project / 'tests').mkdir()
                (project / 'tests' / 'test_a.py').write_text('x = 1\n')
                if git: subprocess.run(['git', '-C', str(project), 'init', '-q'], check=True)
                state = Path(folder) / 'state'
                Ledger(project, state)
                _, warnings = self.lint_codes(project=project, state=state)
                self.assertNotIn(WARNING, warnings)
                self.assertNotIn(KNOWN, warnings)

    # ---- the hook -----------------------------------------------------------------------------------------------------------------
    def test_hook_refuses_test_looking_files_when_head_unreadable(self):
        self.enforce_broken()
        for rel in ('tests/test_a.py', 'tests/test_new.py', 'src/b_test.py'):     # one that exists, and ones that do not
            with self.subTest(path=rel):
                code, out, err = self.check(rel)
                self.assertEqual(code, 2, rel + ' was allowed: ' + out + err)
                self.assertIn('git', err)
                self.assertEqual(self.violations()[-1]['rule'], RULE)
        self.assertEqual(self.run_hook('check', self.shell('echo x > tests/test_a.py'))[0], 2)

    def test_hook_allows_files_that_do_not_look_like_tests_when_head_unreadable(self):
        self.enforce_broken()
        for rel in ('a.txt', 'src/x.py'):
            with self.subTest(path=rel):
                code, out, err = self.check(rel)
                self.assertEqual(code, 0, out + err)

    def test_hook_allows_tests_when_edit_tests_granted_and_head_unreadable(self):
        self.enforce_broken(authority=dict(GRANT))
        code, out, err = self.check('tests/test_a.py')
        self.assertEqual(code, 0, out + err)

    def test_refusal_ends_at_the_next_export_that_reads_head(self):
        self.enforce_broken()
        self.assertEqual(self.check('tests/test_new.py')[0], 2)
        active_plan.export(self.ledger, 'P1', strict=True)
        code, out, err = self.check('tests/test_new.py')
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.check('tests/test_a.py')[0], 2)
        self.assertEqual(self.violations()[-1]['rule'], 'existing_test')

    def test_log_mode_records_unknown_and_allows(self):
        self.enforce_broken(mode='log')
        code, out, err = self.check('tests/test_a.py')
        self.assertEqual(code, 0, out + err)
        lines = [(v['rule'], v['event']) for v in self.violations()]
        self.assertIn((RULE, 'logged'), lines)

    def test_tampered_when_unknown_flag_dropped(self):
        copy = {'plan': 'P1', 'revision': 1, 'frozen_tests': [], 'frozen_tests_unknown': True}
        self.assertTrue(hook_cli.tampered({'plan': 'P1', 'revision': 1, 'frozen_tests': []}, copy), 'a copy without the flag is not the same plan')
        self.assertFalse(hook_cli.tampered(dict(copy), copy))
        self.enforce_broken()
        inside = self.copies()[0]
        document = json.loads(inside.read_text(encoding='utf-8')); document.pop('frozen_tests_unknown', None)
        inside.write_text(json.dumps(document), encoding='utf-8')
        code, out, err = self.check('src/x.py')
        self.assertEqual(code, 2, 'the project copy dropped the flag and the hook still trusted it: ' + out + err)

    def test_hook_still_refuses_known_existing_test_when_head_readable(self):
        self.enforce(value=self.value())
        self.assertEqual(self.check('tests/test_a.py')[0], 2)
        self.assertEqual(self.violations()[-1]['rule'], 'existing_test')
        code, out, err = self.check('tests/test_new.py')
        self.assertEqual(code, 0, out + err)
