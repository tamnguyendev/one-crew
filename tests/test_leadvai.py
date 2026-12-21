"""LEADVAI0: a plan with edits runs as lead + helper roles. onecrew.v2.delegation reads the rows of the plan anchor task; plan lint warns a plan
with edits and no role; with the owner's switch on, propose and amend refuse it and accept refuses work without delegation or an engine patch no
Claude role judged; plan report and plan present print the evidence.

Fixture: a temporary git project and state root. The rows are those the session hook and the shared exchange door build (nothing writes engine_role
rows yet: they are made to the shared shape); the owner's approval is the plan.approved row written straight into the temporary ledger. No
environment variable is removed, no provider or remote tool is called. The new module is loaded through need(), which fails BY ASSERTION while it
is missing.
"""
import importlib
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from onecrew.ledger import Ledger, LedgerError, content_hash
from onecrew.v2 import contract as contracts, exchange, lint, plan as plans, report, session_observe, verdict
from onecrew.v2.verifiers import command
from tests import test_bonoi as bonoi       # the module, not its class: a class imported by name would be run again here
from tests.v2_fixture import AUTHOR, DECISION, plan_json, sourced

CODE = 'lead_subagent_no_assignment'
ROLE = {'name': 'front-end', 'description': 'Sửa tệp', 'tools': ['Read', 'Edit'], 'model': 'claude-sonnet-5-5', 'prompt': 'Bạn sửa tệp.'}
LEAD = {'role': 'lead'}
PATCH, PATCH2, PATCH3 = '1f' * 32, '2e' * 32, '3d' * 32
NOT_OK = ('error', 'quota', 'timeout', 'bad_patch', 'out_of_scope')
BASE_FIELDS = {'schema_version', 'title', 'size', 'understanding', 'options', 'preconditions', 'output', 'scope', 'non_goals', 'items',
               'milestones', 'budget', 'attention', 'stop', 'profile_version', 'origin', 'decisions', 'presentation', 'authority',
               'review_policy', 'solution_ref', 'standing', 'owner_gate', 'advisor', 'models', 'execution', 'assignment', 'release', 'auto', 'rehearsal'}
BASE_REQUIRED = {'schema_version', 'title', 'size', 'understanding', 'preconditions', 'output', 'scope', 'items', 'milestones', 'budget'}


def said(patch_sha, word):
    return f'SOAT {patch_sha[:12]} {word}'


class TestLeadVai(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        self.root = base / 'project'
        self.root.mkdir()
        for args in (('init', '-q'), ('config', 'user.name', 'T'), ('config', 'user.email', 't@localhost')):
            self.git(*args)
        (self.root / 'a.txt').write_text('one\n')
        self.git('add', '.')
        self.git('commit', '-q', '-m', 'base')
        self.ledger = Ledger(self.root, base / 'state')
        self.serial = 0

    # ---- helpers -----------------------------------------------------------------------------------------------------------
    def git(self, *args):
        subprocess.run(['git', '-C', str(self.root), *args], check=True, capture_output=True)

    def need(self):
        try:
            return importlib.import_module('onecrew.v2.delegation')
        except ImportError as error:
            self.fail(f'onecrew.v2.delegation is missing: {error}')

    def evidence(self, *rows):
        return self.need().evidence(rows)

    def check(self, rows, **expected):
        found = self.evidence(*rows)
        self.assertEqual({k: found[k] for k in expected}, expected, found)

    def hook(self, tool, hook='PostToolUse', call=None, revision=1):
        """The hook.observed row the session hook builds for one tool event."""
        self.serial += 1
        event = {'hook_event_name': hook, 'tool_name': tool, 'tool_use_id': call or f't{self.serial}', 'tool_input': {}, 'cwd': str(self.root)}
        target = {'project': self.ledger.project_path, 'plan': 'P1', 'revision': revision, 'anchor': 'plan-ns:P1', 'task': 'T1',
                  'state_root': self.ledger.state_root}
        (row,) = session_observe._rows(event, 'S1', target)
        return 'hook.observed', row

    def agent(self, tool='Agent', **kw):
        return self.hook(tool, 'PreToolUse', **kw)

    def exchanged(self, source, direction, sender, receiver, text, key=None, host=None):
        self.serial += 1
        record = exchange.prepare(exchange.Writer(source, vendor='codex' if source == 'engine_role' else 'claude'), {
            'session': 'S1', 'direction': direction, 'from': sender, 'to': receiver, 'keys': [key or f'call:{self.serial}'], 'text': text,
            'host': host})
        return 'hook.exchange', record

    def engine(self, status='ok', mode='read', sha=None, key=None, direction='return'):
        role = {'role': 'subagent', 'id': 'coder', 'name': 'coder'}
        sender, receiver = (role, LEAD) if direction == 'return' else (LEAD, role)
        host = dict({'status': status, 'engine': 'codex', 'mode': mode}, **({'patch': sha} if sha else {}))
        return self.exchanged('engine_role', direction, sender, receiver, 'report', key, host)

    def review(self, text, source='claude', direction='return', role='subagent'):
        return self.exchanged(source, direction, {'role': role, 'id': 'r1'}, LEAD, text)

    def raw(self, roles=None, edit=True):
        value = sourced(plan_json(), decisions=[DECISION])
        if edit is not None: value['authority'] = {'edit': edit}
        if roles is not None: value['assignment'] = {'guide': '# Việc\n', 'roles': roles}
        return value

    def switch(self, text='{"require": true}'):
        path = self.ledger.state_root / 'plans' / 'lead-subagent.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')

    def lint_codes(self, raw):
        reasons, warnings = lint.check(lint.ReadOnlyLedger(self.root, self.ledger.state_root), raw, AUTHOR)
        return [code for code, _ in reasons], [code for code, _ in warnings]

    def propose(self, raw, name='P1', **kw):
        try:
            return plans.propose(self.ledger, name, raw, AUTHOR, **kw)
        except LedgerError as error:
            self.fail(f'propose refused: {error}')

    def put(self, name, *rows):
        with self.ledger.transaction(write=True) as conn:
            task = plans.derive(self.ledger, conn, name)['task_id']
            for kind, payload in rows: plans.emit(self.ledger, conn, task, kind, payload)

    def planned(self, name='P1', edit=True, *rows):
        """A proposed plan without roles (the library is not refused) holding `rows`."""
        self.propose(self.raw(edit=edit), name)
        self.put(name, *rows)

    def passed(self, name='P1', edit=True, *rows):
        """planned(), approved by the row plan.approve writes, its one milestone run and passed."""
        self.planned(name, edit, *rows)
        with self.ledger.transaction() as conn:
            sha = plans.derive(self.ledger, conn, name)['revisions'][1]['sha']
        self.put(name, ('plan.approved', {'plan': name, 'revision': 1, 'sha': sha, 'by': 'owner',
                                          'reference': 'fixture: approved in the owner terminal', 'ticked': [], 'chosen': None,
                                          'base_artifact': None}))
        verdict.run(self.ledger, name, 'M1')

    def accept(self, name='P1'):
        # the owner guard refuses any AI session, which may be running this test: patched around this one call, on the temporary ledger
        with patch.object(plans, 'require_owner', lambda by, what: self.assertEqual(by, 'owner')):
            return plans.accept(self.ledger, name, 'owner', 'fixture acceptance', command.artifact_sha(self.root))

    def refused(self, name='P1'):
        with self.assertRaises(LedgerError) as caught:
            self.accept(name)
        with self.ledger.transaction() as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM events WHERE kind='plan.accepted'").fetchone()[0], 0, 'nothing accepted')
        return str(caught.exception)

    def accepted(self, name='P1'):
        try:
            self.assertEqual(self.accept(name)['status'], 'accepted')
        except LedgerError as error:
            self.fail(f'accept refused: {error}')

    def pages(self, name='P1'):
        """plan report and plan present, whitespace folded (the pages wrap long lines)."""
        return [' '.join(render(self.ledger.state_root, name).split()) for render in (report.render_report, report.render_present)]

    # ---- A: the evidence ---------------------------------------------------------------------------------------------------
    def test_state_ok_when_edit_and_one_agent_call(self):
        self.need()
        self.check([self.hook('Edit'), self.hook('Edit'), self.agent()], state='ok', work_rows=2, delegations=1, observed_rows=3)

    def test_state_ok_when_task_tool_counts(self):
        self.need()
        self.check([self.hook('Edit'), self.hook('Edit'), self.agent('Task')], state='ok', work_rows=2, delegations=1)

    def test_state_none_when_edit_and_zero_delegations(self):
        self.need()
        self.check([self.hook(t) for t in ('Edit', 'Write', 'MultiEdit', 'NotebookEdit')], state='none', work_rows=4, delegations=0)

    def test_state_no_work_when_only_reads(self):
        self.need()
        self.check([self.hook('Read'), self.hook('Grep'), self.hook('Edit', 'PreToolUse')], state='no_work', work_rows=0, observed_rows=3)

    def test_state_blind_when_no_rows_and_no_sandbox(self):
        self.need()
        self.check([], state='blind', observed_rows=0, delegations=0)
        self.check([self.review('xong')], state='blind')

    def test_bash_edits_do_not_count_as_work(self):
        self.need()
        self.check([self.hook('Bash'), self.hook('PowerShell')], state='no_work', work_rows=0)

    def test_subagent_start_rows_alone_do_not_count(self):
        self.need()
        self.check([self.hook('Edit'), self.hook(None, 'SubagentStart'), self.hook(None, 'SubagentStop'), self.hook('Agent')],
                   state='none', delegations=0, work_rows=1)

    def test_rows_of_every_revision_are_counted(self):
        self.need()
        self.check([self.hook('Edit', revision=1), self.agent(revision=2)], state='ok', delegations=1)
        self.check([self.agent(revision=1), self.hook('Edit', revision=2)], state='ok', delegations=1)
        self.check([self.hook('Edit', revision=1), self.hook('Edit', revision=2)], state='none', work_rows=2)
        self.check([self.hook('Edit'), self.agent(call='c1'), self.agent(call='c1', revision=2)], state='ok', delegations=1)

    def test_sandbox_call_counts_as_delegation(self):
        self.need()
        self.check([('sandbox.finished', {'run': 'r1'}), ('assignment.call', {'run': 'r1', 'call': 'g1', 'role': 'front-end'})],
                   state='ok', sandbox_runs=1, sandbox_calls=1, observed_rows=0)

    def test_sandbox_run_without_calls_is_none(self):
        self.need()
        self.check([('sandbox.finished', {'run': 'r1'})], state='none', sandbox_runs=1, sandbox_calls=0)

    def test_engine_return_ok_counts_as_delegation(self):
        self.need()
        self.check([self.hook('Edit'), self.engine()], state='ok', delegations=1, work_rows=1)
        self.check([self.hook('Edit'), self.engine(key='engine-role:a'), self.engine(key='engine-role:a')], state='ok', delegations=1)

    def test_engine_return_not_ok_does_not_count(self):
        self.need()
        errors = [self.engine(status) for status in NOT_OK]
        sandbox = self.exchanged('sandbox_run', 'return', {'role': 'subagent'}, LEAD, 'xong', host={'status': 'ok', 'mode': 'write'})
        self.check([self.hook('Edit'), *errors, self.engine(direction='delegate'), sandbox], state='none', delegations=0, work_rows=1)
        self.check(errors, state='no_work', work_rows=0, delegations=0)
        self.check([self.engine(direction='delegate', mode='write', sha=PATCH)], state='blind', delegations=0, work_rows=0)
        self.check([self.engine('error', 'write', PATCH)], state='no_work', work_rows=0, patches={})

    def test_engine_write_counts_as_work(self):
        self.need()
        self.check([self.engine(mode='write', sha=PATCH), self.review(said(PATCH, 'DAT'))], state='ok', work_rows=1, delegations=1)
        twice = [self.engine(mode='write', sha=PATCH, key='engine-role:a') for _ in range(2)]
        self.check([*twice, self.review(said(PATCH, 'DAT'))], state='ok', work_rows=1, delegations=1)
        self.check([self.engine()], state='no_work', work_rows=0)
        for sha in (None, 'abc123'):
            with self.subTest(sha=sha):
                self.check([self.engine(mode='write', sha=sha)], state='ok', work_rows=1, delegations=1, patches={})

    def test_unreviewed_when_no_review_line(self):
        self.need()
        self.check([self.hook('Edit'), self.agent(), self.engine(mode='write', sha=PATCH)], state='unreviewed', patches={PATCH: None})

    def test_dat_and_khong_both_count_as_reviewed(self):
        self.need()
        write = self.engine(mode='write', sha=PATCH)
        for word in ('DAT', 'KHONG'):
            line = said(PATCH, word)
            for text in (f'Đã xem bản vá.\n{line}\nHết.', f'   {line}', f'{line}\r\nxong', f'{line}   '):
                with self.subTest(text=text):
                    self.check([write, self.review(text)], state='ok', patches={PATCH: word})
        for first, last in (('DAT', 'KHONG'), ('KHONG', 'DAT')):
            self.check([write, self.review(said(PATCH, first)), self.review(said(PATCH, last))], state='ok', patches={PATCH: last})
        self.check([write, self.engine(mode='write', sha=PATCH2), self.review(said(PATCH, 'DAT'))],
                   state='unreviewed', patches={PATCH: 'DAT', PATCH2: None})
        self.check([write, self.review(said(PATCH, 'DAT')), write], state='ok', patches={PATCH: 'DAT'})   # one return, imported twice

    def test_review_line_rules(self):
        self.need()
        write, dat = self.engine(mode='write', sha=PATCH), said(PATCH, 'DAT')
        cases = {'a row of the sandbox run': [write, self.review(dat, source='sandbox_run')],
                 'the lead giving the review': [write, self.exchanged('claude', 'delegate', LEAD, {'role': 'subagent'}, dat)],
                 'from the lead': [write, self.review(dat, role='lead')],
                 'before the patch': [self.review(dat), write],
                 'another prefix': [write, self.review(said(PATCH2, 'DAT'))],
                 'inside a longer line': [write, self.review(f'Kết luận: {dat}\n{dat} nhé')],
                 'both lines in one reply': [write, self.review(f'{dat}\n{said(PATCH, "KHONG")}')],
                 'both lines after a verdict': [write, self.review(dat), self.review(f'{dat}\n{said(PATCH, "KHONG")}')],
                 'the patch returned again after its review': [write, self.review(dat), self.engine(mode='write', sha=PATCH)]}
        for name, rows in cases.items():
            with self.subTest(name):
                self.check(rows, state='unreviewed', patches={PATCH: None})

    # ---- A: the switch, lint, propose, amend -------------------------------------------------------------------------------
    def test_switch_file_missing_or_bad_is_off(self):
        delegation = self.need()
        self.assertIs(delegation.required(self.ledger.state_root), False)
        for text in ('{', '[{"require": true}]', '{"require": false}', '{"require": "true"}', '{"require": 1}', ''):
            with self.subTest(text=text):
                self.switch(text)
                self.assertIs(delegation.required(self.ledger.state_root), False)

    def test_switch_true_is_on(self):
        delegation = self.need()
        for text in ('{"require": true}', '﻿{"require": true}'):
            self.switch(text)
            self.assertIs(delegation.required(self.ledger.state_root), True)

    def test_lint_warns_edit_plan_without_assignment(self):
        self.need()
        for on in (False, True):
            if on: self.switch()
            reasons, warnings = self.lint_codes(self.raw())
            self.assertEqual(reasons, [], 'a warning only: plan lint keeps its exit code')
            self.assertIn(CODE, warnings)

    def test_lint_warns_when_roles_empty(self):
        self.need()
        reasons, warnings = self.lint_codes(self.raw(roles=[]))
        self.assertEqual(reasons, [])
        self.assertIn(CODE, warnings)

    def test_propose_warns_but_accepts_when_switch_off(self):
        self.need()
        shown = self.propose(self.raw(), check_form=True)
        self.assertIn(CODE, [code for code, _ in shown.get('warnings', [])])
        self.assertEqual(plans.show(self.ledger, 'P1')['status'], 'proposed')

    def test_propose_refuses_when_switch_on_and_no_assignment(self):
        self.need()
        self.switch()
        for roles in (None, []):
            with self.assertRaises(LedgerError) as caught:
                plans.propose(self.ledger, 'P1', self.raw(roles=roles), AUTHOR, check_form=True)
            self.assertIn(CODE, str(caught.exception))
        with self.assertRaises(LedgerError):
            plans.show(self.ledger, 'P1')                                                           # nothing was written

    def test_amend_refuses_when_switch_on_and_no_assignment(self):
        self.need()
        self.switch()
        self.propose(self.raw(roles=[ROLE]), check_form=True)
        for roles in (None, []):
            with self.assertRaises(LedgerError) as caught:
                plans.amend(self.ledger, 'P1', self.raw(roles=roles), 'no role', AUTHOR, check_form=True)
            self.assertIn(CODE, str(caught.exception))
        self.assertEqual(plans.show(self.ledger, 'P1')['latest_revision'], 1)

    def test_no_warning_for_read_only_plan(self):
        delegation = self.need()
        self.switch()
        for name, edit in (('P1', False), ('P2', None)):
            self.assertNotIn(CODE, self.lint_codes(self.raw(edit=edit))[1])
            shown = self.propose(self.raw(edit=edit), name, check_form=True)
            self.assertNotIn(CODE, [code for code, _ in shown.get('warnings', [])])
        # an empty scope.owned is refused by the contract itself, so it never reaches propose: the rule is asked directly
        empty = dict(self.raw(), scope={'owned': []})
        self.assertNotIn(CODE, self.lint_codes(empty)[1])
        self.assertFalse(delegation.has_edits(empty))

    def test_no_warning_when_a_role_exists(self):
        self.need()
        self.switch()
        self.assertNotIn(CODE, self.lint_codes(self.raw(roles=[ROLE]))[1])
        shown = self.propose(self.raw(roles=[ROLE]), check_form=True)
        self.assertNotIn(CODE, [code for code, _ in shown.get('warnings', [])])

    # ---- A: accept ---------------------------------------------------------------------------------------------------------
    def test_accept_refused_on_none_when_switch_on(self):
        self.need()
        self.passed('P1', True, self.hook('Edit'), self.hook('Edit'))
        self.switch()
        text = self.refused()
        for part in ('2 file edit(s)', '0 role delegations', 'Give the work to one role', 'accept again', 'turns the switch off'):
            self.assertIn(part, text)
        self.put('P1', self.agent())                                                                # the way out it names
        self.accepted()

    def test_accept_not_refused_on_none_when_switch_off(self):
        self.need()
        self.passed('P1', True, self.hook('Edit'), self.hook('Edit'))
        self.accepted()

    def test_accept_not_refused_on_ok_blind_or_no_work(self):
        self.need()
        self.switch()
        for name, state, rows in (('P1', 'ok', [self.hook('Edit'), self.agent()]), ('P2', 'blind', []),
                                  ('P3', 'no_work', [self.hook('Read')])):
            with self.subTest(state):
                self.check(rows, state=state)
                self.passed(name, True, *rows)
                self.accepted(name)

    def test_accept_refused_on_unreviewed_when_switch_on(self):
        self.need()
        self.passed('P1', True, self.hook('Edit'), self.agent(), self.engine(mode='write', sha=PATCH))
        self.switch()
        text = self.refused()
        for part in (PATCH[:12], 'A Claude role reviews it', 'turns the switch off'):
            self.assertIn(part, text)
        self.assertNotIn(PATCH[:13], text)
        self.put('P1', self.review(said(PATCH, 'DAT')))
        self.accepted()

    def test_accept_not_refused_for_read_only_plan(self):
        self.need()
        self.switch()
        for name, edit in (('P1', False), ('P2', None)):
            self.passed(name, edit, self.hook('Write'), self.hook('Write'))
            self.accepted(name)

    def test_accept_not_refused_on_unreviewed_when_switch_off(self):
        self.need()
        rows = [self.hook('Edit'), self.agent(), self.engine(mode='write', sha=PATCH)]
        self.passed('P1', True, *rows)
        self.accepted('P1')
        self.switch()
        self.passed('P2', True, *rows, self.review(said(PATCH, 'KHONG')))
        self.accepted('P2')

    # ---- A: report and present ---------------------------------------------------------------------------------------------
    def test_report_line_says_ok_none_blind_no_work_vi_and_en(self):
        self.need()
        for name, state, words, rows, counts in (
                ('P1', 'ok', 'đã giao vai / delegated', [self.hook('Edit'), self.agent()], (1, 1, 2)),
                ('P2', 'none', 'có sửa mà chưa giao vai / edits without delegation', [self.hook('Edit')], (1, 0, 1)),
                ('P3', 'blind', 'không quan sát được / not observed', [], (0, 0, 0)),
                ('P4', 'no_work', 'không thấy việc sửa / no edits seen', [self.hook('Read')], (0, 0, 1))):
            self.planned(name, True, *rows)
            for page in self.pages(name):
                with self.subTest(state=state, page=page[:20]):
                    self.assertEqual(page.count('Giao vai / delegation:'), 1)
                    self.assertIn(f'Giao vai / delegation: {state} ({words}); sửa tệp / edits: {counts[0]}; giao vai / delegations: '
                                  f'{counts[1]}; lượt sandbox / sandbox runs: 0; lời gọi vai / role calls: 0; dòng quan sát / observed rows: '
                                  f'{counts[2]}.', page)

    def test_report_line_says_unauthenticated(self):
        self.need()
        self.planned('P1', True, self.hook('Edit'), self.agent())
        for page in self.pages():
            self.assertIn('Chưa xác thực / unauthenticated', page)

    def test_report_lists_engine_patches(self):
        self.need()
        self.planned('P1', True, self.engine(mode='write', sha=PATCH), self.review(said(PATCH, 'DAT')),
                     self.engine(mode='write', sha=PATCH2), self.review(said(PATCH2, 'KHONG')), self.engine(mode='write', sha=PATCH3))
        for page in self.pages():
            for part in ('unreviewed (có bản vá của vai ngoài chưa soát / engine patch not reviewed)',
                         f'Bản vá / patch {PATCH[:12]}: DAT (đạt / passed)', f'Bản vá / patch {PATCH2[:12]}: KHONG (không đạt / failed)',
                         f'Bản vá / patch {PATCH3[:12]}: chưa soát / not reviewed'):
                self.assertIn(part, page)

    # ---- C: controls, green on the base too --------------------------------------------------------------------------------
    def test_plan_without_assignment_is_byte_identical_sha(self):
        validated = contracts.validate(sourced(plan_json(), decisions=[DECISION]))
        self.assertNotIn('assignment', validated)
        self.assertEqual(content_hash(validated), bonoi.PLAIN_SHA)

    def test_contract_has_no_new_required_field(self):
        self.assertEqual(contracts.FIELDS, BASE_FIELDS)
        raw, required = sourced(plan_json(), decisions=[DECISION]), set()
        for key in raw:
            try:
                contracts.validate({k: v for k, v in raw.items() if k != key})
            except LedgerError:
                required.add(key)
        self.assertEqual(required, BASE_REQUIRED)
        self.assertNotIn('assignment', contracts.validate(self.raw()))


if __name__ == '__main__':
    unittest.main()
