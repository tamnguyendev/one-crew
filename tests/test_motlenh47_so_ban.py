"""MOTLENH47: every write of the release acceptance is tied to the revision `release status` showed, and a stop says what was written.
The ledger is stood in for: no case opens a real one or runs an owner command."""
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from onecrew.ledger import Ledger, LedgerBusy, LedgerError
from onecrew.v2 import plan as plans
from onecrew.v2 import lint, release, report, verdict

TREE, OTHER = 'a' * 40, 'b' * 40
WORK = {'plan': 'W1', 'revision': 3, 'tree': TREE, 'need': 'accepted', 'project': None, 'owner_milestones': ['M2']}


INTERNAL = {'amendments': 'record-minor', 'acceptance': 'internal'}
VISIBLE = {'amendments': 'record-minor', 'acceptance': 'visible'}
ORIGIN = {'by': 'owner', 'at': '2026-10-19', 'quote': 'Add the sample file and prove it works.'}
OWNER_PART = {'request': 'Thêm tệp mẫu và chứng minh nó dùng được.', 'user_sees': ['Tệp mẫu có trong dự án.'],
              'acceptance_steps': ['Bạn thấy đúng chưa?'], 'not_doing': 'Không sửa phần nào khác.'}


def sample(gate, block=None):
    """The contracts of the owner-run acceptance cases (test_motlenh47_nghiem_thu): held here so that their shape is checked where an AI
    session may run. A visible one has the owner step and the one question approve asks for."""
    step = lambda mid, kind, config: {'id': mid, 'title': 'Milestone ' + mid, 'verifier': {'type': kind, 'config': config}, 'covers': ['O1']}
    value = {'schema_version': 2, 'title': 'Sample', 'size': 'S',
             'understanding': {'restated_goal': 'Do the sample and prove it.', 'target': {'repo': '.', 'ref': 'HEAD', 'paths': ['a.txt']},
                               'assumptions': [], 'confidence': 'high', 'unknowns': []},
             'preconditions': [{'id': 'P1', 'check': 'path_exists', 'args': {'path': 'a.txt'}, 'why': 'the file to work on is there'}],
             'output': ['The sample exists'], 'scope': {'owned': ['a.txt']}, 'non_goals': ['Nothing else'],
             'items': [{'id': 'I1', 'title': 'Do it', 'tier': 'must', 'milestone': 'M1'}, {'id': 'W1', 'title': 'Never', 'tier': 'wont'}],
             'milestones': [step('M1', 'command', {'argv': [sys.executable, '-c', 'print("ok")']})],
             'budget': {'max_calls': 100, 'time': 120}, 'attention': {'questions': 1}, 'profile_version': None, 'owner_gate': gate}
    if gate == VISIBLE:
        value['milestones'].append(step('M2', 'owner-manual', {}))
        value['items'].append({'id': 'I2', 'title': 'Try it', 'tier': 'must', 'milestone': 'M2'})
        value.update(origin=dict(ORIGIN), presentation=dict(OWNER_PART))
        value['items'] = [dict(item, source='origin') for item in value['items']]
    if block: value['release'] = block
    return value


def without_internal_review_rule():
    """The internal sample has no reviewer milestone (that rule has its own tests); every other rule stays."""
    rules = lint.owner_gate_rules
    return mock.patch.object(lint, 'owner_gate_rules', lambda contract: [r for r in rules(contract) if r[0] != 'owner_gate_internal_no_review'])


class SampleContracts(unittest.TestCase):
    def test_the_three_contracts_of_the_owner_run_cases_can_be_proposed(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder).resolve()
            root = base / 'project'
            root.mkdir()
            git = lambda *a: subprocess.check_output(['git', '-C', str(root), *a], stderr=subprocess.PIPE).decode().strip()
            git('init', '-q')
            git('config', 'user.name', 'T')
            git('config', 'user.email', 't@localhost')
            (root / 'a.txt').write_text('one\n')
            git('add', '.')
            git('commit', '-q', '-m', 'base')
            sha, tree = git('rev-parse', 'HEAD'), git('rev-parse', 'HEAD^{tree}')
            works = [{'plan': name, 'commit': sha, 'tree': tree, 'need': 'accepted'} for name in ('W1', 'W2')]
            block = {'version': '1', 'trial_milestone': 'M2', 'works': works}
            with mock.patch.dict(os.environ, {'LOCALAPPDATA': str(base / 'local'), 'APPDATA': str(base / 'roaming')}), without_internal_review_rule():
                ledger = Ledger(root, base / 'state')
                for name, value in (('W1', sample(VISIBLE)), ('W2', sample(INTERNAL)), ('REL', sample(VISIBLE, block))):
                    plans.propose(ledger, name, value, 'claude')          # raises on a rule approve applies


class Fake:
    """One plan: its revision, the passes recorded for it and its acceptance. A write refuses a revision other than the current one."""

    def __init__(self, revision=3):
        self.revision, self.status, self.passed = revision, 'approved', {}
        self.records, self.accepts, self.busy, self.moves_after_show = [], [], False, False

    def show(self, ledger, plan):
        view = {'revision': self.revision, 'status': self.status,
                'milestones': [{'id': 'M2', 'state': 'passed' if 'M2' in self.passed else 'pending',
                                'last_verdict': {'artifact_sha': self.passed.get('M2')}}]}
        if self.moves_after_show: self.revision += 1
        return view

    def record(self, ledger, plan, milestone, result, by, receipt, tree, data=None, reference=None, *, expected_revision=None):
        if expected_revision != self.revision: raise LedgerError('the pass was not asked for the current revision')
        self.records.append((milestone, tree, expected_revision))
        self.passed[milestone] = tree

    def accept(self, ledger, plan, by, reference, tree, *, expected_revision=None):
        if expected_revision != self.revision: raise LedgerError('acceptance was not asked for the current revision')
        if self.busy: raise LedgerError('sổ bận')
        self.accepts.append(expected_revision)
        self.status = 'accepted'


class Faked(unittest.TestCase):
    def fake(self, **kw):
        state = Fake(**kw)
        for owner, name, value in ((plans, 'show', state.show), (plans, 'accept', state.accept), (verdict, 'record', state.record)):
            patch = mock.patch.object(owner, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        return state


class Work(Faked):
    def go(self, wrote):
        release._accept_work(None, dict(WORK), 'REL', 'owner', 'loi', wrote)

    def test_pass_and_acceptance_carry_the_shown_revision(self):
        state, wrote = self.fake(), []
        self.go(wrote)
        self.assertEqual((state.records, state.accepts), ([('M2', TREE, 3)], [3]))
        self.assertEqual(wrote, ['lượt đạt W1 M2', 'nghiệm thu W1'])

    def test_a_rerun_reuses_the_recorded_pass(self):
        state, wrote = self.fake(), []
        state.busy = True
        with self.assertRaises(LedgerError):
            self.go(wrote)
        self.assertEqual(wrote, ['lượt đạt W1 M2'])
        state.busy, again = False, []
        self.go(again)
        self.assertEqual((len(state.records), state.accepts, again), (1, [3], ['nghiệm thu W1']))

    def test_a_new_revision_uses_no_earlier_pass_and_writes_nothing(self):
        state = self.fake(revision=4)
        state.passed['M2'] = TREE
        wrote = []
        with self.assertRaisesRegex(LedgerError, 'bản'):
            self.go(wrote)
        self.assertEqual((state.records, state.accepts, wrote), ([], [], []))

    def test_a_move_between_the_look_and_the_write_is_refused_by_the_write(self):
        state, wrote = self.fake(), []
        state.moves_after_show = True
        with self.assertRaises(LedgerError):
            self.go(wrote)
        self.assertEqual((state.records, state.accepts, wrote), ([], [], []))


class ReleasePlan(Faked):
    VIEW = {'plan': 'REL', 'revision': 3, 'trial_milestone': 'M2'}

    def test_release_plan_carries_the_shown_revision(self):
        state, wrote = self.fake(), []
        release._accept_release_plan(None, self.VIEW, TREE, 'owner', 'loi', wrote)
        self.assertEqual((state.records, state.accepts), ([('M2', TREE, 3)], [3]))
        self.assertEqual(wrote, ['lượt đạt REL M2', 'nghiệm thu REL'])

    def test_release_plan_that_moved_writes_nothing(self):
        state = self.fake(revision=4)
        with self.assertRaisesRegex(LedgerError, 'bản'):
            release._accept_release_plan(None, self.VIEW, TREE, 'owner', 'loi', [])
        self.assertEqual((state.records, state.accepts), ([], []))


class Verdict(unittest.TestCase):
    """verdict.record itself, up to the point where it would read the contract of the revision."""

    class Reached(Exception):
        pass

    def record(self, latest, **kw):
        state = {'latest': latest, 'status': 'approved'}
        with mock.patch.object(plans, 'mark_epoch', lambda *a: None), \
                mock.patch.object(plans, 'resolve', lambda *a: {'revision': latest, 'frozen': None}), \
                mock.patch.object(plans, 'load', mock.Mock(side_effect=self.Reached)), \
                mock.patch.object(plans, 'judged_write', lambda ledger, name, what, judge, write: write(None, state, [])):
            verdict.record(None, 'W1', 'M2', 'pass', 'chk', None, TREE, **kw)

    def test_another_revision_is_refused_before_anything_is_read_or_written(self):
        with self.assertRaisesRegex(LedgerError, 'expected revision 3'):
            self.record(4, expected_revision=3)

    def test_the_same_revision_and_no_expectation_go_on_as_before(self):
        for kw in ({'expected_revision': 3}, {}):
            with self.assertRaises(self.Reached):
                self.record(3, **kw)


class BatchPage(unittest.TestCase):
    ITEM = {'type': 'internal', 'plan': 'W2', 'anchor': 'k', 'revision': 5, 'sha': 's', 'artifact': TREE, 'line': '- W2'}

    def test_a_page_item_of_another_revision_blocks(self):
        mine = {('here', 'W2'): TREE}
        self.assertEqual(release.page_blockers([self.ITEM], 'here', mine, {('here', 'W2'): 5}), [])
        self.assertTrue(release.page_blockers([self.ITEM], 'here', mine, {('here', 'W2'): 4}))

    def confirm(self, now, refused=()):
        page = {'project': None, 'lines': ['- W2'], 'page_sha': report.page_sha([self.ITEM])}
        answer = {'seen': [], 'accepted': [{'plan': 'W2', 'revision': 5}], 'refused': list(refused)}
        wrote = []
        ledger = mock.Mock(state_root='s', project_id='p')
        with mock.patch.object(report, 'batch_items', lambda *a: now), \
                mock.patch.object(plans, 'batch_confirm', mock.Mock(return_value=answer)) as confirm:
            try:
                release._confirm_page(ledger, page, 'owner', 'loi', wrote)
                error = ''
            except LedgerError as raised:
                error = str(raised)
        return confirm, page, wrote, error

    def test_the_shown_page_is_what_gets_confirmed(self):
        confirm, page, wrote, error = self.confirm([self.ITEM])
        self.assertEqual((confirm.call_args.args[3], wrote, error), (page['page_sha'], ['nghiệm thu W2 (trang gộp)'], ''))

    def test_same_lines_on_another_revision_confirm_nothing(self):
        confirm, _page, wrote, error = self.confirm([dict(self.ITEM, revision=6)])
        self.assertFalse(confirm.called)
        self.assertEqual(wrote, [])
        self.assertIn('changed', error)

    def test_a_page_that_emptied_after_it_was_shown_is_refused(self):
        confirm, _page, wrote, error = self.confirm([])
        self.assertFalse(confirm.called)
        self.assertEqual(wrote, [])
        self.assertIn('changed', error)

    def test_what_the_page_did_accept_is_named_when_another_item_is_refused(self):
        _confirm, _page, wrote, error = self.confirm([self.ITEM], refused=[{'plan': 'W3', 'why': 'moved'}])
        self.assertEqual(wrote, ['nghiệm thu W2 (trang gộp)'])
        self.assertIn('W3', error)


class ExtraSpaces(unittest.TestCase):
    def test_init_denies_the_direct_form_with_extra_spaces(self):
        from fnmatch import fnmatchcase
        from onecrew.v2 import install
        for tool in ('Bash', 'PowerShell'):
            for command in ('onecrew release accept R', 'onecrew release  accept R', 'onecrew release    accept R'):
                self.assertTrue(any(fnmatchcase(f'{tool}({command})', rule) for rule in install.RELEASE_DENY), command)
            self.assertFalse(any(fnmatchcase(f'{tool}(onecrew release status R)', rule) for rule in install.RELEASE_DENY))


class StatusPin(unittest.TestCase):
    """The sha the owner repeats pins block, tree and revisions, not progress: items leaving the batch page do not stop the same command from resuming."""

    def sha(self, items, **facts):
        shown = {'status': 'approved', 'revision': 1, 'contract': {'release': {'works': [{'plan': 'W1'}], 'version': 'v'}, 'milestones': []}}
        work = {'plan': 'W1', 'project': None, 'tree': 't', 'revision': 1, 'state': 'ready', 'group': 'internal', 'why': '', 'need': 'accepted', **facts}
        reader = mock.Mock(project_id='p', project='.')
        with mock.patch.object(release, '_reader', lambda *a, **k: reader), mock.patch.object(plans, 'show', lambda *a: shown), \
                mock.patch.object(release, '_work_facts', lambda *a: dict(work)), mock.patch.object(release, '_not_ready', lambda *a: ''), \
                mock.patch.object(release, '_accept_would_refuse', lambda *a: ''), mock.patch.object(report, 'batch_items', lambda *a: items), \
                mock.patch.object(release, 'page_blockers', lambda *a: []):
            return release.status(mock.Mock(state_root='s', project_id='p', project='.'), 'R1', 't')['status_sha']

    def test_a_confirmed_page_keeps_the_sha(self):
        self.assertEqual(self.sha([BatchPage.ITEM]), self.sha([]))

    def test_a_machine_only_work_that_reached_the_page_after_the_look_changes_the_sha(self):
        item = dict(BatchPage.ITEM, type='internal', plan='W1')
        before, shown = self.sha([], need='passed', state='machine_only'), self.sha([item], need='passed', state='machine_only')
        self.assertNotEqual(before, shown)
        self.assertEqual(shown, self.sha([], need='passed', state='machine_only', done=True))      # confirmed by this command: the rerun goes on

    def test_a_work_left_out_at_the_look_and_internal_later_changes_the_sha(self):
        self.assertNotEqual(self.sha([], group='not_shown', state='not_ready'), self.sha([], group='internal'))
        self.assertEqual(self.sha([]), self.sha([], state='accepted', done=True))      # accepted by this command: the rerun goes on

    def test_a_revision_the_machine_recorded_after_the_look_changes_the_sha(self):
        self.assertNotEqual(self.sha([]), self.sha([], recorded=1))


class BusyLedger(unittest.TestCase):
    """A ledger held in the middle of the acceptance stops it like any other failure: what was written is named, never a traceback."""

    def busy(self, *args, **kwargs):
        raise LedgerBusy('the ledger is held')

    def test_a_busy_ledger_at_a_work_step_names_what_was_written(self):
        wrote = []

        def first():
            wrote.append('nghiệm thu W1')

        done, rest, error = release.run_steps([('nghiệm thu W1', first), ('nghiệm thu W2', self.busy)], wrote)
        self.assertEqual((done, rest), (['nghiệm thu W1'], ['nghiệm thu W2']))
        for part in ('Stopped at: nghiệm thu W2', 'Written in this run: nghiệm thu W1.', 'more may have been written', '`release status`'):
            self.assertIn(part, error)

    def test_a_busy_ledger_on_the_batch_page_stops_the_same_way(self):
        items = [BatchPage.ITEM]
        page = {'project': None, 'lines': ['- W2'], 'page_sha': report.page_sha(items)}
        ledger, wrote = mock.Mock(state_root='s', project_id='p'), []
        with mock.patch.object(report, 'batch_items', lambda *a: items), mock.patch.object(plans, 'batch_confirm', self.busy):
            step = lambda: release._confirm_page(ledger, page, 'owner', 'loi', wrote)
            done, rest, error = release.run_steps([('xác nhận trang gộp', step)], wrote)
        self.assertEqual((done, rest), ([], ['xác nhận trang gộp']))
        for part in ('Stopped at: xác nhận trang gộp', 'more may have been written', '`release status`'):
            self.assertIn(part, error)

    def test_a_full_disk_at_a_step_names_what_was_written(self):
        def full():
            raise sqlite3.OperationalError('database or disk is full')

        done, rest, error = release.run_steps([('nghiệm thu W1', lambda: None), ('nghiệm thu W2', full)], ['nghiệm thu W1'])
        self.assertEqual((done, rest), (['nghiệm thu W1'], ['nghiệm thu W2']))
        for part in ('Written in this run: nghiệm thu W1.', 'more may have been written'):
            self.assertIn(part, error)

    def test_a_busy_second_item_of_the_batch_page_keeps_the_first_in_the_list(self):
        items = [{'type': 'internal', 'plan': name, 'revision': 1, 'artifact': TREE, 'anchor': name} for name in ('W1', 'W2')]

        def accept_one(item):
            if item['plan'] == 'W2': self.busy()

        accepted, refused = plans._accept_items(items, accept_one)
        self.assertEqual([row['plan'] for row in accepted], ['W1'])
        self.assertEqual([(row['plan'], row.get('ledger')) for row in refused], [('W2', True)])

    def test_a_held_ledger_inside_the_batch_page_still_warns(self):
        items, wrote = [BatchPage.ITEM], []
        page = {'project': None, 'lines': ['- W2'], 'page_sha': report.page_sha(items)}
        ledger = mock.Mock(state_root='s', project_id='p')
        result = {'seen': [], 'accepted': [{'plan': 'W1'}], 'refused': [{'plan': 'W2', 'why': 'held', 'ledger': True}]}
        with mock.patch.object(report, 'batch_items', lambda *a: items), mock.patch.object(plans, 'batch_confirm', lambda *a: result):
            step = lambda: release._confirm_page(ledger, page, 'owner', 'loi', wrote)
            done, rest, error = release.run_steps([('xác nhận trang gộp', step)], wrote)
        for part in ('nghiệm thu W1 (trang gộp)', 'more may have been written'):
            self.assertIn(part, error)

    def test_steps_that_all_pass_say_so(self):
        self.assertEqual(release.run_steps([('a', lambda: None)], []), (['a'], [], None))


class StopMessage(unittest.TestCase):
    def test_it_says_what_was_written_and_how_to_go_on(self):
        text = release.stop_message('nghiệm thu W1', 'sổ bận', ['xác nhận trang gộp'], ['nghiệm thu W1'], ['lượt đạt W1 M2'])
        for part in ('Stopped at: nghiệm thu W1: sổ bận.', 'Done: xác nhận trang gộp.', 'Not done: nghiệm thu W1.',
                     'Written in this run: lượt đạt W1 M2.', 'Run the same command again', 'reuses a recorded owner pass', '--status-sha'):
            self.assertIn(part, text)
        self.assertIn('Written in this run: nothing.', release.stop_message('x', 'y', [], ['x'], []))


class OwnerSeesWhatIsRecorded(unittest.TestCase):
    """What the owner reads before approving says whether the machine may record later revisions, and which changes still ask."""

    def said(self, contract):
        return ' '.join(' '.join(report._record_lines({'contract': contract, 'state': {'status': 'proposed'}})).split())

    def test_a_recording_contract_names_what_is_recorded_and_what_asks(self):
        for amendments in ('record-minor', 'record-same-goal'):
            text = self.said({'owner_gate': {'amendments': amendments, 'acceptance': 'visible'}})
            self.assertIn('cho máy tự ghi bản sửa không đụng mục đích', text)
            self.assertIn('vẫn hỏi bạn', text)

    def test_a_contract_that_does_not_record_says_every_revision_asks(self):
        for contract in ({}, {'owner_gate': {'amendments': 'approve-all', 'acceptance': 'visible'}}):
            text = self.said(contract)
            self.assertIn('Máy tự ghi: không.', text)
            self.assertNotIn('cho máy tự ghi', text)


class GateKept(unittest.TestCase):
    """An amendment that says nothing about approval keeps what was there; the default is only for a contract that never had one."""
    ASK_ALL = {'amendments': 'approve-all', 'acceptance': 'visible'}

    def gate(self, raw, *kept):
        with mock.patch.object(plans.contracts, 'validate', lambda value: value), mock.patch('onecrew.v2.lint.owner_gate_rules', lambda value: []):
            return plans.with_default_gate(raw, *kept).get('owner_gate')

    def test_the_gate_of_the_revision_before_is_kept(self):
        self.assertEqual(self.gate({}, {'owner_gate': self.ASK_ALL}, False), self.ASK_ALL)
        self.assertEqual(self.gate({}, {'owner_gate': self.ASK_ALL}, True), self.ASK_ALL)

    def test_a_plan_the_owner_approved_without_a_gate_gets_none(self):
        self.assertIsNone(self.gate({}, {}, True))

    def test_a_plan_never_approved_and_never_gated_gets_the_default(self):
        self.assertEqual(self.gate({}, {}, False), plans.DEFAULT_OWNER_GATE)
        self.assertEqual(self.gate({}), plans.DEFAULT_OWNER_GATE)

    def amend_passes(self, owner_approved):
        """What `plan amend` hands to the default: the contract of the owner-approved revision, else of the latest one."""
        state = {'owner_approved': owner_approved, 'latest': 3}
        ledger = mock.MagicMock()
        with mock.patch.object(plans, 'anchor_events', lambda *a: state), mock.patch.object(plans, 'load', lambda l, s, r: ({'revision': r}, 'sha')), \
                mock.patch.object(plans, 'with_default_gate', side_effect=StopIteration) as default, self.assertRaises(StopIteration):
            plans.amend(ledger, 'P1', {}, 'why', 'claude', check_form=True)
        return default.call_args.args[1:]

    def test_amend_reads_the_owner_approved_revision_first(self):
        self.assertEqual(self.amend_passes({'revision': 1}), ({'revision': 1}, True))
        self.assertEqual(self.amend_passes(None), ({'revision': 3}, False))


class GateReadThenMoved(unittest.TestCase):
    def test_an_amendment_is_refused_when_the_plan_moved_after_its_gate_was_read(self):
        import contextlib
        from unittest import mock
        from onecrew.v2 import plan
        ledger = mock.Mock()
        ledger.transaction = lambda write=False: contextlib.nullcontext()
        states = [{'latest': 1, 'status': 'approved', 'owner_approved': {'revision': 1}},
                  {'latest': 2, 'status': 'approved', 'owner_approved': {'revision': 2}}]
        with mock.patch.object(plan, 'anchor_events', side_effect=states), mock.patch.object(plan, 'load', return_value=({}, 'sha')), \
                mock.patch.object(plan.contracts, 'validate', side_effect=lambda raw: raw), mock.patch.object(plan, '_env_inputs_outside'), \
                mock.patch.object(plan, 'refuse_form'), self.assertRaisesRegex(plan.LedgerError, 'moved while'):
            plan.amend(ledger, 'P', {'title': 't'}, 'why', 'lead', check_form=True)

class AProjectOfRelease46(unittest.TestCase):
    """MOTLENH47: portable_settings holds every deny rule init writes, a second init never widens what runs without asking, and one flag takes it back."""

    def setUp(self):
        import os, tempfile
        from pathlib import Path
        from unittest import mock
        from onecrew.v2 import hook_cli, install
        self.install, self.hooks = install, hook_cli
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        base = Path(temp.name).resolve()
        env = mock.patch.dict(os.environ, {'LOCALAPPDATA': str(base / 'local'), 'APPDATA': str(base / 'roaming')}); env.start(); self.addCleanup(env.stop)
        self.exe, self.root, self.state = base / 'onecrew.exe', base / 'repo', base / 'state'
        self.exe.write_bytes(b''); self.root.mkdir(); self.state.mkdir()

    def of_release_46(self):
        """The settings.local.json the release 46 init wrote: these rules without the ones added since, and no allow."""
        data = self.install.merge_settings({}, self.hooks.portable_settings(self.exe, self.state))
        new = [*self.install.ADDED_DENY]
        data['permissions']['deny'] = [rule for rule in data['permissions']['deny'] if rule not in new]
        return data

    def test_init_again_keeps_permissions_one_flag_turns_them_on_and_one_takes_them_back(self):
        import json, subprocess
        from unittest import mock
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        path = self.root / '.claude' / 'settings.local.json'
        path.parent.mkdir()
        old = self.of_release_46()
        old['permissions']['allow'] = ['Bash(ls:*)']
        path.write_text(json.dumps(old), encoding='utf-8')

        def init(profile):
            said = []
            with mock.patch.object(self.install, 'say', said.append):
                code = self.install.init(self.root, self.state, yes=True, exe=self.exe, claude=lambda: ('ok', 'claude', ''), lang='en', allow_profile=profile)
            self.assertEqual(code, 0, said)
            return json.loads(path.read_text(encoding='utf-8'))['permissions']

        permissions = init(None)
        self.assertEqual(permissions['allow'], ['Bash(ls:*)'])
        self.assertEqual([rule for rule in self.install.ADDED_DENY if rule not in permissions['deny']], [])
        self.assertIsNone(self.install.new_rules_note(self.root))
        self.assertIn('--allow-profile common', self.install.allow_note(self.root))
        self.assertIn('Edit(/**)', init('common')['allow'])
        self.assertIn('--allow-profile remove', self.install.allow_note(self.root))
        self.assertIn('Edit(/**)', init(None)['allow'])                    # kept, as it was
        permissions = init('remove')
        self.assertEqual(permissions['allow'], ['Bash(ls:*)'])
        self.assertEqual([rule for rule in self.hooks.allow_guard_rules('common') if rule not in permissions['deny']], [])
        self.assertIn('--allow-profile common', self.install.allow_note(self.root))

    def init_said(self, profile=None):
        said = []
        with mock.patch.object(self.install, 'say', said.append):
            code = self.install.init(self.root, self.state, yes=True, exe=self.exe, claude=lambda: ('ok', 'claude', ''), lang='en', allow_profile=profile)
        self.assertEqual(code, 0, said)
        return said

    def allowed(self):
        import json
        path = self.root / '.claude' / 'settings.local.json'
        return json.loads(path.read_text(encoding='utf-8'))['permissions'].get('allow', [])

    def test_a_project_the_registry_knows_is_not_new(self):
        import shutil, subprocess
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        self.init_said('none')
        for name in ('.onecrew', '.claude'): shutil.rmtree(self.root / name)          # what `git clean -xdf` takes
        self.init_said()
        self.assertEqual(self.allowed(), [])

    def test_init_names_the_rules_it_has_just_turned_on(self):
        import subprocess
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        said = self.init_said()
        self.assertTrue([line for line in said if 'Edit(/**)' in line and '--allow-profile remove' in line], said)
        self.assertFalse([line for line in self.init_said() if 'Edit(/**)' in line])

    def test_doctor_says_when_rules_without_a_record_are_in_effect(self):
        import json, shutil, subprocess
        from onecrew.v2.messages import t
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        self.init_said()
        count = len(self.allowed())
        self.assertEqual(self.install.allow_note(self.root), t('doctor.allow_on', count=count))
        shutil.rmtree(self.root / '.onecrew')
        self.init_said()
        self.assertEqual((len(self.allowed()), self.install.allow_note(self.root)), (count, t('doctor.allow_unrecorded', count=count)))
        path = self.root / '.claude' / 'settings.local.json'
        data = json.loads(path.read_text(encoding='utf-8'))
        del data['permissions']['allow']
        path.write_text(json.dumps(data), encoding='utf-8')
        self.assertEqual(self.install.allow_note(self.root), t('doctor.allow_off'))

    def test_init_says_that_a_shared_settings_project_gets_no_allow_rule(self):
        import subprocess
        from onecrew.v2.messages import t
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        shared = []
        with mock.patch.object(self.install, 'say', shared.append):
            self.assertEqual(self.install.init(self.root, self.state, shared=True, yes=True, exe=self.exe, claude=lambda: ('ok', 'claude', ''), lang='en'), 0)
        said = t('init.allow_shared', path=self.root.resolve() / '.claude' / 'settings.json')
        self.assertIn(said, shared)
        self.assertFalse((self.root / '.claude' / 'settings.local.json').exists())
        import json
        written = json.loads((self.root / '.claude' / 'settings.json').read_text(encoding='utf-8'))
        self.assertIn('hooks', written)
        self.assertNotIn('allow', written['permissions'])

    def test_a_shared_settings_project_is_not_told_to_run_a_flag_that_writes_nothing(self):
        import subprocess
        from onecrew.v2.messages import t
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        def again(**kw):
            said = []
            with mock.patch.object(self.install, 'say', said.append):
                self.assertEqual(self.install.init(self.root, self.state, yes=True, exe=self.exe, claude=lambda: ('ok', 'claude', ''), lang='en', **kw), 0)
            return said
        again(shared=True)
        said = again()
        self.assertEqual([line for line in said if '--allow-profile common' in line], [])
        self.assertIn(t('init.allow_shared', path=self.root.resolve() / '.claude' / 'settings.json'), said)
        note = self.install.allow_note(self.root)
        self.assertEqual(note, t('doctor.allow_shared'))
        self.assertNotIn('--allow-profile', note)
        lead = self.root / '.claude' / 'agents' / 'onecrew-lead.md'
        lead.parent.mkdir(exist_ok=True)
        lead.write_text('lead', encoding='utf-8')
        again(lead_agent=True)      # its own hook goes into settings.local.json; init still writes no allow rule there
        self.assertEqual(self.install.allow_note(self.root), t('doctor.allow_shared'))

    def test_none_on_a_project_with_the_rules_on_says_that_it_turns_nothing_off(self):
        import subprocess
        from onecrew.v2.messages import t
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        self.init_said()
        count = len(self.allowed())
        said = self.init_said('none')
        self.assertEqual(len(self.allowed()), count)
        self.assertIn(t('init.allow_none', detail=t('doctor.allow_on', count=count)), said)

    def test_a_first_init_keeps_the_users_ask_rule_ahead_of_ours(self):
        import json, subprocess
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        path = self.root / '.claude' / 'settings.local.json'
        path.parent.mkdir()
        path.write_text(json.dumps({'permissions': {'ask': ['Bash(make:*)']}}), encoding='utf-8')
        self.init_said()
        self.assertEqual(json.loads(path.read_text(encoding='utf-8'))['permissions']['ask'],
                         ['Bash(make:*)', *self.hooks.ask_rules(), *self.hooks.allow_ask_rules('common')])

    def test_pytest_flags_that_point_outside_the_project_ask_again(self):
        import fnmatch
        asked = lambda **kw: self.hooks.portable_settings(self.exe, self.state, **kw)['permissions']['ask']
        common = asked(allow=self.hooks.allow_rules('common'))
        for tool in ('Bash', 'PowerShell'):
            for command in ('pytest', 'python -m pytest', 'py -3 -m pytest'):
                for flag in ('--basetemp', '--rootdir', '--confcutdir'):
                    line = f'{tool}({command} -q {flag}=C:/elsewhere)'
                    self.assertTrue([rule for rule in common if fnmatch.fnmatchcase(line, rule)], line)
            self.assertFalse([rule for rule in common if fnmatch.fnmatchcase(f'{tool}(pytest -q tests)', rule)])
        self.assertFalse([rule for rule in asked() if 'pytest' in rule])

    def test_portable_settings_holds_the_release_rules_before_the_guard_rules(self):
        deny = self.hooks.portable_settings(self.exe, self.state, allow=self.hooks.allow_rules('common'))['permissions']['deny']
        self.assertEqual([rule for rule in self.install.RELEASE_DENY if rule not in deny], [])
        self.assertLess(deny.index(self.install.RELEASE_DENY[-1]), deny.index(self.hooks.allow_guard_rules('common')[0]))

    def test_extra_spaces_between_the_words_are_still_denied(self):
        import fnmatch
        patterns = [rule[rule.index('(') + 1:-1] for rule in self.install.RELEASE_DENY]
        for command in ('onecrew release accept R', 'onecrew release  accept R', 'onecrew release    accept R', 'onecrew release --project p accept R'):
            self.assertTrue([p for p in patterns if fnmatch.fnmatchcase(command, p)], command)
        self.assertFalse([p for p in patterns if fnmatch.fnmatchcase('onecrew release status R', p)])

    def test_release_46_keeps_the_hook_line_and_gets_a_line_of_its_own(self):
        import json
        path = self.root / '.claude' / 'settings.local.json'
        path.parent.mkdir(); path.write_text(json.dumps(self.of_release_46()), encoding='utf-8')
        level, detail = self.install.check_hooks(self.root, self.state, self.exe)
        self.assertEqual(level, 'PASS', detail)
        self.assertIsNotNone(self.install.new_rules_note(self.root))

    def test_without_the_flag_a_project_onecrew_is_in_keeps_its_permissions(self):
        self.assertEqual(self.install.chosen_allow(None, False), 'common')
        self.assertEqual(self.install.chosen_allow(None, True), 'none')
        self.assertEqual(self.install.chosen_allow('common', True), 'common')

    def test_remove_takes_out_what_was_added_and_nothing_the_user_wrote(self):
        before = self.of_release_46()
        before['permissions']['allow'] = ['Bash(git status:*)', 'Bash(ls:*)']
        merged = self.install.merge_settings(before, self.hooks.portable_settings(self.exe, self.state, allow=self.hooks.allow_rules('common')))
        record = self.install.added_rules(before, merged, None)
        self.assertNotIn('Bash(git status:*)', record['allow'])
        after = self.install.without_added(merged, record)
        self.assertEqual(after['permissions']['allow'], ['Bash(git status:*)', 'Bash(ls:*)'])
        self.assertEqual(after['permissions']['deny'], merged['permissions']['deny'])      # no deny rule is taken out
        self.assertEqual([rule for rule in self.install.RELEASE_DENY if rule not in after['permissions']['deny']], [])

    def test_a_record_cannot_take_out_a_protecting_rule(self):
        data = self.of_release_46()
        after = self.install.without_added(data, {'allow': [], 'deny': list(data['permissions']['deny'])})
        self.assertEqual(after['permissions']['deny'], data['permissions']['deny'])


if __name__ == '__main__':
    unittest.main()
