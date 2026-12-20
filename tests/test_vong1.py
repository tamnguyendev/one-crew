"""VONG1: `onecrew auto run <PLAN>` runs ONE round of an owner-approved plan: a FAKE lead through a FAKE sandbox (the helpers of tests/test_phancong.py),
the safe carry home, then the milestones in order while the checks only read; a code task stops before them. No provider, no real key, no owner verb.
A module only the new code has is imported through need(), which fails BY ASSERTION when it is missing; test_a_* are red on the base (FAIL, never ERROR),
test_c_* are controls green on the base."""
import base64
import contextlib
import copy
import io
import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from onecrew.ledger import LedgerError, content_hash
from onecrew.v2 import amend_gate, cli, compat, contract as contracts, lint, plan as plans
from tests import test_bonoi as bonoi, test_phancong as pc
from tests.v2_fixture import AUTHOR, DECISION, plan_json, sourced

KEY = 'sk-ant-api03-' + 'A1b2C3d4' * 4
AUTO = {'lead_model': 'claude-opus-5-5', 'max_rounds': 1, 'max_hours': 2, 'max_usd': 5, 'checks_run_project_code': False}
OWNED = ['a.txt', 'b.txt', 'docs']
STAMP_CODE = "import pathlib, sys; print('checked a.txt'); open({stamp!r}, 'a').write('x'); sys.exit(0 if pathlib.Path('a.txt').read_text().strip() == 'two' else 1)"
AI_MARKERS = ('CLAUDE_CODE_CHILD_SESSION', 'CLAUDECODE', 'ONECREW_ACTOR')


class HookSession(pc.FakeSession):
    def fetch(self, into):
        super().fetch(into)
        if self.owner.after_fetch: self.owner.after_fetch()


class HookBackend(pc.FakeBackend):
    after_fetch = None

    def open(self, workdir, readonly_files):
        self.opened.append((Path(workdir), dict(readonly_files)))
        return HookSession(self, workdir, readonly_files)


@contextlib.contextmanager
def human():
    """A process of the owner's terminal: the AI markers are not there (as tests/v2_fixture.py does)."""
    with patch.dict(os.environ):
        for name in AI_MARKERS: os.environ.pop(name, None)
        yield


def lead(*files, text='done', cost=0.1):
    steps = [pc.init()]
    for n, (rel, body) in enumerate(files, 1): steps += pc.write(n, f'w{n}', rel, body)
    return pc.flat(*steps, pc.result(text, cost))


def failing(status, text):
    return [pc.init(), {'emit': {'type': 'result', 'subtype': 'error', 'is_error': True, 'api_error_status': status, 'result': text, 'total_cost_usd': 0}}]


class TestVong1(unittest.TestCase):
    git = bonoi.BoNoi.git
    need = bonoi.BoNoi.need
    propose = bonoi.BoNoi.propose
    block_raw = pc.TestPhanCong.block_raw
    approve_row = pc.TestPhanCong.approve_row
    drive = pc.TestPhanCong.drive
    name = 'P1'

    def rows(self, kind=None):
        return pc.TestPhanCong.rows(self, kind, self.name)

    def of(self, kind):
        return [p for _, p in self.rows(kind)]

    def setUp(self):
        bonoi.BoNoi.setUp(self)
        self.base_head = self.git('rev-parse', 'HEAD')

    def sandbox(self):
        return self.need('onecrew.v2.sandbox_run')

    def modules(self):
        return self.need('onecrew.v2.auto_run'), self.need('onecrew.v2.auto_carry'), self.need('onecrew.v2.auto_block')

    def raw(self, auto=AUTO, owned=OWNED, stamp=None):
        value = self.block_raw(None, owned)
        value['assignment']['max_usd'] = 4                  # the money ceiling of the block: at most auto.max_usd
        if auto is not None: value['auto'] = copy.deepcopy(auto)
        code = STAMP_CODE.format(stamp=str(stamp or self.base / 'stamp.txt'))
        value['milestones'] = [{'id': 'M1', 'title': 'Read only check', 'verifier': {'type': 'command', 'config': {'argv': [sys.executable, '-c', code]}}, 'covers': ['O1']},
                               {'id': 'M2', 'title': 'Owner', 'verifier': {'type': 'owner-manual', 'config': {}}, 'covers': ['O1']}]
        return value

    def approve(self, raw=None, name='P1', by='owner'):
        self.propose(raw or self.raw(), name)
        with self.ledger.transaction(write=True) as conn:
            state = plans.derive(self.ledger, conn, name)
            plans.emit(self.ledger, conn, state['task_id'], 'plan.approved', {'plan': name, 'revision': state['latest'], 'sha': state['revisions'][state['latest']]['sha'],
                                                                              'by': by, 'reference': 'fixture', 'ticked': [], 'chosen': None,
                                                                              'base_artifact': plans._base_artifact(self.ledger), 'base_tracked': plans._base_tracked(self.ledger, walk=True)})

    def go(self, steps, raw=None, backend=None, **kw):
        self.approve(raw, self.name)
        script = self.base / 'script.json'
        script.write_text(json.dumps(steps, ensure_ascii=False), encoding='utf-8')
        backend = backend or HookBackend(script)
        backend.script = script
        auto_run = self.need('onecrew.v2.auto_run')
        with human():
            return auto_run.run(self.ledger, self.name, backend, **kw), backend

    def stamp(self):
        return (self.base / 'stamp.txt').exists()

    def tip(self):
        return self.git('rev-parse', 'HEAD')

    def again(self):
        """The next round of one test: a new plan name, the project back at its base commit, no stamp."""
        self.name = 'Q' + self.name.lstrip('PQ') + '1'
        self.git('reset', '-q', '--hard', self.base_head)
        self.git('clean', '-q', '-fd')
        (self.base / 'stamp.txt').unlink(missing_ok=True)

    # ---- the block, lint, gate, compat ------------------------------------------------------------------------------------------------
    def test_a_block_is_optional_and_validated(self):
        self.modules()
        kept = contracts.validate(self.raw())['auto']
        self.assertEqual((kept['lead_model'], kept['max_rounds'], kept['checks_run_project_code']), ('claude-opus-5-5', 1, False))
        for change in ({'max_rounds': 2}, {'max_usd': 51}, {'max_hours': 9}, {'extra': 1}, {'checks_run_project_code': None}, {'lead_model': ''}):
            with self.subTest(change=change), self.assertRaises(LedgerError):
                contracts.validate(self.raw(dict(AUTO, **change)))
        self.assertNotIn('auto', contracts.validate(self.raw(None)))
        reasons = dict(lint.check(lint.ReadOnlyLedger(self.root, self.ledger.state_root), self.raw(dict(AUTO, max_usd=51)), AUTHOR)[0])
        self.assertIn('schema', reasons)

    def test_c_contract_without_auto_keeps_its_bytes(self):
        self.assertEqual(content_hash(contracts.validate(sourced(plan_json(), decisions=[DECISION]))), pc.PLAIN_SHA_BASE)

    def test_a_lint_refuses_a_contract_unfit_to_run_unseen(self):
        self.modules()
        def codes(raw): return [c for c, _ in lint.check(lint.ReadOnlyLedger(self.root, self.ledger.state_root), raw, AUTHOR)[0]]
        self.assertEqual([c for c in codes(self.raw()) if c.startswith('auto')], [])
        wide, control, minor, bare = self.raw(owned=['.']), self.raw(owned=['a.txt', 'pyproject.toml']), self.raw(), self.raw()
        minor['owner_gate'] = {'amendments': 'record-minor', 'acceptance': 'visible'}
        del bare['assignment']
        for raw, code in ((wide, 'auto_scope_wide'), (control, 'auto_scope_control'), (minor, 'auto_record_minor'), (bare, 'auto_no_assignment')):
            with self.subTest(code=code): self.assertIn(code, codes(raw))

    def test_a_lint_checks_what_the_command_runs_not_what_it_reads(self):
        self.modules()
        def codes(raw): return [c for c, _ in lint.check(lint.ReadOnlyLedger(self.root, self.ledger.state_root), raw, AUTHOR)[0]]
        reads = self.raw(owned=['docs/x.md'])
        reads['milestones'][0]['verifier']['config']['inputs'] = ['docs']
        runs = self.raw(owned=['tests'])
        runs['milestones'][0]['verifier']['config']['argv'] = [sys.executable, 'tests/conftest.py']
        for raw, want, absent in ((reads, None, 'auto_scope_control'), (runs, 'auto_scope_control', None), (self.raw(owned=['**/*']), 'auto_scope_wide', None)):
            with self.subTest(want=want, absent=absent):
                if want: self.assertIn(want, codes(raw))
                else: self.assertNotIn(absent, codes(raw))

    def test_a_changing_the_auto_block_needs_the_owner(self):
        self.modules()
        before, after = contracts.validate(self.raw()), contracts.validate(self.raw(dict(AUTO, max_usd=9)))
        self.assertEqual(amend_gate.classify(before, after)['gate'], 'approve')

    def test_a_auto_events_are_class_a(self):
        self.modules()
        for kind in ('auto.started', 'auto.intent', 'auto.closed', 'auto.reply_dropped'): self.assertEqual(compat.event_class(kind), 'A', kind)
        self.assertIsNone(compat.check_write('auto.started', {'plan': 'x'}, 'plan:x'))

    def test_a_square_brackets_in_a_name_match_the_scope(self):
        _, carry, _ = self.modules()
        self.assertTrue(carry.in_scope('docs/[slug].tsx', ['docs']))
        self.assertTrue(carry.in_scope('a.txt', ['a.txt']))
        self.assertFalse(carry.in_scope('c.txt', ['a.txt', 'docs']))

    # ---- the round --------------------------------------------------------------------------------------------------------------------
    def test_a_read_only_task_runs_the_checks_and_waits_for_the_owner(self):
        done, backend = self.go(lead(('a.txt', 'two\n'), ('docs/[slug].md', 'page\n')))
        self.assertEqual((done['status'], done['passed']), ('waiting_owner', ['M1']))
        self.assertTrue(self.stamp())
        self.assertEqual((self.root / 'a.txt').read_text(), 'two\n')
        self.assertEqual((self.root / 'docs/[slug].md').read_text(), 'page\n')
        self.assertEqual(self.git('log', '-1', '--format=%an|%ae|%cn'), 'onecrew-auto|onecrew-auto@localhost|onecrew-auto')
        self.assertEqual(self.git('rev-parse', 'HEAD'), done['commit'])
        self.assertEqual(sorted(self.git('show', '--name-only', '--format=', 'HEAD').splitlines()), ['a.txt', 'docs/[slug].md'])
        argv = backend.launched[0]['argv']
        self.assertEqual(argv[argv.index('--model') + 1], 'claude-opus-5-5')
        self.assertEqual((self.git('tag'), self.git('remote')), ('', ''))
        kinds = [k for k, _ in self.rows()]
        self.assertEqual([k for k in kinds if k.startswith('auto.')], ['auto.started', 'auto.intent', 'auto.closed'])
        self.assertEqual(kinds.count('plan.approved'), 1)
        self.assertNotIn('plan.accepted', kinds)
        for kind in kinds:
            if kind.startswith('auto.'): self.assertEqual(compat.event_class(kind), 'A', kind)

    def test_a_code_task_stops_before_the_checks(self):
        done, _ = self.go(lead(('a.txt', 'two\n')), self.raw(dict(AUTO, checks_run_project_code=True)))
        self.assertEqual((done['status'], done['passed']), ('waiting_check', []))
        self.assertFalse(self.stamp(), 'no milestone command ran')
        self.assertEqual(self.git('rev-parse', 'HEAD'), done['commit'])
        self.again()
        raw = self.raw(dict(AUTO, checks_run_project_code=True))
        raw['milestones'].reverse()                          # the owner milestone first: nothing to run before the owner
        done, _ = self.go(lead(('a.txt', 'two\n')), raw)
        self.assertEqual(done['status'], 'waiting_owner')
        self.assertEqual((self.git('rev-parse', 'HEAD'), self.stamp()), (done['commit'], False))

    def test_a_failing_check_stops_the_round(self):
        done, _ = self.go(lead(('a.txt', 'three\n')))
        self.assertEqual(done['status'], 'failed')
        self.assertIn('M1', done['reason'])

    def test_a_lead_that_changes_nothing_stops(self):
        done, _ = self.go(lead())
        self.assertEqual((done['status'], done['commit'], self.stamp()), ('stopped', None, False))

    def test_a_key_in_a_file_or_in_the_last_words_is_not_carried(self):
        url = ''.join('%%%02x' % b for b in KEY.encode())
        for files, text in (((('a.txt', f'two\n# {KEY}\n'),), 'done'), ((('a.txt', 'two\n'),), f'I used {KEY}'),
                            ((('a.txt', 'two\n'), ('b.txt', base64.b64encode(KEY.encode()).decode())), 'done'),
                            ((('a.txt', 'two\n'), ('b.txt', KEY.encode().hex())), 'done'),
                            ((('a.txt', 'two\n'), ('b.txt', 'https://x.test/?k=' + url)), 'done'),
                            ((('a.txt', 'two\n'), ('b.txt', 'a' + KEY.encode().hex())), 'done')):
            with self.subTest(text=text[:12], files=len(files)):
                self.again()
                before = self.tip()
                done, _ = self.go(lead(*files, text=text))
                self.assertEqual(done['status'], 'stopped')
                self.assertTrue(done['reason'].startswith('key_may_have_leaked'), done['reason'])
                self.assertEqual((self.tip(), done['commit'], self.stamp()), (before, None, False))
                self.assertEqual((self.root / 'a.txt').read_text(), 'one\n')

    def test_a_a_sk_proj_key_with_dashes_is_not_carried(self):
        before = self.tip()
        done, _ = self.go(lead(('a.txt', 'two\n# sk-proj-' + 'aB3_x-9Z' * 8 + '\n')))
        self.assertEqual((done['status'], self.tip(), done['commit']), ('stopped', before, None))
        self.assertTrue(done['reason'].startswith('key_may_have_leaked'), done['reason'])

    def test_a_a_file_you_changed_and_did_not_commit_is_not_overwritten(self):
        (self.root / 'a.txt').write_text('mine\n')
        before = self.tip()
        done, _ = self.go(lead(('a.txt', 'two\n')))
        self.assertEqual((done['status'], self.tip(), done['commit'], self.stamp()), ('stopped', before, None, False))
        self.assertTrue(done['reason'].startswith('dirty_path'), done['reason'])
        self.assertEqual((self.root / 'a.txt').read_text(), 'mine\n')

    def test_a_a_success_result_with_status_401_is_refused(self):
        before = self.tip()
        steps = pc.flat(pc.init(), *pc.write(1, 'w1', 'a.txt', 'two\n'),
                        {'emit': {'type': 'result', 'subtype': 'success', 'api_error_status': 401, 'result': 'Invalid API key', 'total_cost_usd': 0}})
        done, _ = self.go(steps)
        self.assertEqual((done['status'], done['commit'], self.tip(), self.stamp()), ('refused', None, before, False))

    def test_a_the_money_ceiling_of_the_lead_is_the_lower_of_block_and_auto(self):
        self.modules()
        for change, want in ((None, 5), (10, 5), (4, 4)):
            with self.subTest(max_usd=change):
                self.again()
                raw = self.raw()
                if change is None: del raw['assignment']['max_usd']
                else: raw['assignment']['max_usd'] = change
                done, backend = self.go(lead(('a.txt', 'two\n')), raw)
                self.assertEqual(done['status'], 'waiting_owner', done)
                argv = backend.launched[0]['argv']
                self.assertEqual(float(argv[argv.index('--max-budget-usd') + 1]), want)

    def test_a_forbidden_or_foreign_path_is_not_carried(self):
        for rel in ('docs/.Github/ci.yml', 'docs/sub/.GIT/config', 'docs/.Claude/x.json', 'c.txt'):
            with self.subTest(rel=rel):
                self.again()
                before = self.tip()
                done, _ = self.go(lead(('a.txt', 'two\n'), (rel, 'x\n')))
                self.assertEqual((done['status'], self.tip(), (self.root / 'a.txt').read_text()), ('stopped', before, 'one\n'))
                self.assertTrue(done['reason'].startswith(('forbidden_path', 'outside_scope')), done['reason'])

    def test_a_conftest_in_an_owned_tests_folder_is_not_carried(self):
        before = self.tip()
        done, _ = self.go(lead(('a.txt', 'two\n'), ('tests/conftest.py', 'x = 1\n')), self.raw(owned=OWNED + ['tests']))
        self.assertEqual((done['status'], self.tip(), done['commit'], self.stamp()), ('stopped', before, None, False))
        self.assertTrue(done['reason'].startswith('forbidden_path'), done['reason'])
        self.assertEqual((self.root / 'a.txt').read_text(), 'one\n')

    def test_a_an_untracked_file_the_lead_removed_is_not_carried(self):
        class Dropping(HookSession):
            def fetch(self, into):
                super().fetch(into)
                if self.owner.drop: (Path(into) / 'notes.txt').unlink()

        class Backend(HookBackend):
            drop = False

            def open(self, workdir, readonly_files):
                self.opened.append((Path(workdir), dict(readonly_files)))
                return Dropping(self, workdir, readonly_files)

        for drop, reason in ((True, 'untracked_removed'), (False, 'untracked_changed')):    # removed, or overwritten by the lead
            with self.subTest(reason=reason):
                self.again()
                (self.root / 'notes.txt').write_text('mine\n')
                before, backend = self.tip(), Backend()
                backend.drop = drop
                steps = lead(('a.txt', 'two\n')) if drop else lead(('a.txt', 'two\n'), ('notes.txt', 'lead\n'))
                done, _ = self.go(steps, self.raw(owned=OWNED + ['notes.txt']), backend=backend)
                self.assertEqual((done['status'], self.tip(), done['commit'], self.stamp()), ('stopped', before, None, False))
                self.assertTrue(done['reason'].startswith(reason), done['reason'])
                self.assertEqual((self.root / 'notes.txt').read_text(), 'mine\n')

    def test_a_what_you_staged_stays_out_of_the_commit(self):
        (self.root / 'staged.txt').write_text('mine\n')
        self.git('add', 'staged.txt')
        done, _ = self.go(lead(('a.txt', 'two\n')))
        self.assertEqual(done['status'], 'waiting_owner')
        self.assertEqual(self.git('show', '--name-only', '--format=', 'HEAD'), 'a.txt')
        self.assertEqual(self.git('diff', '--cached', '--name-only'), 'staged.txt', 'your index still holds your file and no phantom change')

    def test_a_branch_stays_when_head_moved_meanwhile(self):
        self.modules()
        def move():
            (self.root / 'y.txt').write_text('y\n')
            self.git('add', 'y.txt'); self.git('commit', '-q', '-m', 'during the round')
        backend = HookBackend()
        backend.after_fetch = move
        done, _ = self.go(lead(('a.txt', 'two\n')), backend=backend)
        self.assertEqual(done['status'], 'stopped')
        self.assertEqual(self.git('log', '-1', '--format=%s'), 'during the round')
        self.assertEqual((self.root / 'a.txt').read_text(), 'one\n')
        self.assertEqual(self.git('tag'), '')

    def test_a_a_lead_that_is_refused_or_out_of_quota_is_not_done(self):
        for status, text, want in ((401, 'Invalid API key', 'refused'), (429, 'usage limit reached', 'quota'), (None, 'You have hit your usage limit', 'quota')):
            with self.subTest(want=want, status=status):
                self.again()
                done, _ = self.go(failing(status, text))
                self.assertEqual((done['status'], self.stamp(), done['commit']), (want, False, None))
                self.assertEqual(self.of('sandbox.finished')[-1]['state'], want)

    def test_a_untracked_files_reach_the_sandbox(self):
        (self.root / 'notes.txt').write_text('mine\n')
        (self.root / '.gitignore').write_text('skip.log\n'); self.git('add', '.gitignore'); self.git('commit', '-q', '-m', 'ignore')
        (self.root / 'skip.log').write_text('noise\n')
        _, backend = self.go(lead(('a.txt', 'two\n')))
        work = backend.opened[0][0]
        self.assertTrue((work / 'notes.txt').is_file())
        self.assertFalse((work / 'skip.log').exists())

    def test_a_needs_question_stops_and_says_so(self):
        run, *_ = self.modules()
        self.assertIn('needs_question', run.STATES)
        done, _ = self.go(lead(text='NEEDS_QUESTION: which page do you mean?'))
        self.assertEqual((done['status'], self.stamp(), done['commit']), ('needs_question', False, None))
        self.assertIn('which page', done['reason'])

    def test_a_a_reply_of_a_closed_call_is_dropped(self):
        run, *_ = self.modules()
        for state in ('waiting_owner', 'waiting_check', 'failed', 'refused', 'quota', 'stopped'): self.assertIn(state, run.STATES)
        other_id = self.need('onecrew.v2.engine_role').new_call_id()
        done, _ = self.go(lead(('a.txt', 'two\n')))
        late = run.take_reply(self.ledger, self.name, done['call_id'], 'a late answer')
        self.assertEqual((late['ok'], late['code']), (False, 'stale_call'))
        self.assertEqual([p['code'] for p in self.of('auto.reply_dropped')], ['stale_call'])
        self.assertNotEqual(run.take_reply(self.ledger, self.name, other_id, 'x')['code'], 'stale_call')

    # ---- the command and its refusals -------------------------------------------------------------------------------------------------
    def command(self, *args):
        out = io.StringIO()
        with human(), contextlib.redirect_stdout(out):
            code = cli.main(['--project', str(self.root), '--state-root', str(self.ledger.state_root), 'auto', 'run', 'P1', '--backend', 'fake', *args])
        return code, out.getvalue()

    def fake_backend(self, steps):
        self.need('onecrew.v2.auto_run')
        script = self.base / 'script.json'
        script.write_text(json.dumps(steps), encoding='utf-8')
        backend = HookBackend(script)
        sandbox_run = self.sandbox()
        sandbox_run.register_backend('fake', lambda: backend)
        self.addCleanup(sandbox_run.REGISTRY.pop, 'fake', None)
        return backend

    def test_a_the_command_runs_one_round(self):
        self.approve()
        self.fake_backend(lead(('a.txt', 'two\n')))
        code, out = self.command()
        self.assertEqual(code, 0, out)
        self.assertEqual(json.loads(out)['status'], 'waiting_owner')
        self.assertTrue(self.stamp())

    def test_a_the_command_exits_3_when_the_lead_needs_a_question(self):
        self.approve()
        self.fake_backend(lead(text='NEEDS_QUESTION: which one?'))
        code, out = self.command()
        self.assertEqual((code, json.loads(out)['status']), (3, 'needs_question'))

    def test_a_the_command_refuses_a_backend_other_than_the_block_names(self):
        self.approve(self.raw(dict(AUTO, sandbox='fake')))
        backend = self.fake_backend(lead(('a.txt', 'two\n')))
        sandbox_run = self.sandbox()
        sandbox_run.register_backend('other', lambda: backend)
        self.addCleanup(sandbox_run.REGISTRY.pop, 'other', None)
        buffer = io.StringIO()
        with human(), contextlib.redirect_stdout(buffer):
            code = cli.main(['--project', str(self.root), '--state-root', str(self.ledger.state_root), 'auto', 'run', 'P1', '--backend', 'other'])
        self.assertEqual((code, backend.opened, self.stamp()), (2, [], False), buffer.getvalue())

    def test_a_it_is_refused_in_an_ai_session_and_for_a_plan_not_yet_approved(self):
        self.modules()
        self.propose(self.raw())
        backend = self.fake_backend(lead(('a.txt', 'two\n')))
        code, out = self.command()
        self.assertEqual(code, 2, 'the plan is only proposed')
        self.approve(self.raw(), 'P2')
        buffer = io.StringIO()
        with human(), patch.dict(os.environ, {'CLAUDE_CODE_CHILD_SESSION': '1'}), contextlib.redirect_stdout(buffer):
            code = cli.main(['--project', str(self.root), '--state-root', str(self.ledger.state_root), 'auto', 'run', 'P2', '--backend', 'fake'])
        self.assertEqual(code, 2)
        self.assertEqual((backend.opened, self.stamp()), ([], False))
        run, *_ = self.modules()
        for marker, value in (('CLAUDE_CODE_CHILD_SESSION', '1'), ('ONECREW_ACTOR', 'onecrew')):    # the two real marks, from a clean environment
            with self.subTest(marker=marker), human(), patch.dict(os.environ, {marker: value}), self.assertRaises(LedgerError):
                run.run(self.ledger, 'P2', backend)
        self.assertEqual((backend.opened, self.stamp()), ([], False))

    def test_a_a_plan_without_the_block_or_approved_by_a_machine_is_refused(self):
        run, *_ = self.modules()
        self.approve(self.raw(None))
        with human(), self.assertRaises(LedgerError): run.run(self.ledger, 'P1', pc.FakeBackend(self.base / 's.json'))
        self.approve(self.raw(), 'P2', by='machine')
        with human(), self.assertRaises(LedgerError): run.run(self.ledger, 'P2', pc.FakeBackend(self.base / 's.json'))
        self.assertEqual(self.tip(), self.base_head)

    # ---- sandbox_run: new parameters and controls -------------------------------------------------------------------------------------
    def test_a_sandbox_run_takes_model_and_untracked(self):
        self.approve_row('P1')
        script = self.base / 's.json'
        script.write_text(json.dumps(lead(('a.txt', 'two\n'))), encoding='utf-8')
        backend = pc.FakeBackend(script)
        (self.root / 'notes.txt').write_text('mine\n')
        try:
            with human(): self.sandbox().run(self.ledger, 'P1', backend, model='claude-opus-5-5', untracked=True)
        except TypeError as error:
            self.fail(f'sandbox_run.run lacks a new parameter: {error}')
        argv = backend.launched[0]['argv']
        self.assertEqual(argv[argv.index('--model') + 1], 'claude-opus-5-5')
        self.assertTrue((backend.opened[0][0] / 'notes.txt').is_file())

    def test_c_sandbox_run_without_the_new_parameters_copies_as_before(self):
        self.approve_row('P1')
        record, backend = self.drive(lead(('a.txt', 'two\n')))
        self.assertEqual((record['state'], record['applied'], (self.root / 'a.txt').read_text()), ('done', True, 'two\n'))
        self.assertNotIn('--model', backend.launched[0]['argv'])

    def test_c_sandbox_run_without_carry_logs_an_error_result_done_as_before(self):
        self.approve_row('P1')
        record, _ = self.drive(failing(401, 'Invalid API key'))
        self.assertEqual(record['state'], 'done', 'the base logs it done; only `auto run` tells it apart')


if __name__ == '__main__':
    unittest.main()
