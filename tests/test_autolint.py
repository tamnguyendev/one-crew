"""AUTOLINT: the four safety rules of the `auto` block (auto_no_assignment, auto_scope_wide, auto_scope_control, auto_record_minor) are refusals,
not only notes of `plan lint`: propose and amend refuse, approve (step 0) refuses, propose --reuse-existing refuses, and auto_run.run refuses
before it opens a session. A plan saved by an older build (the rules switched off while it was written) is built with mock.patch.
test_c_* are controls green on the base; every other case is red on the base by assertion (FAIL, never ERROR). Temporary ledger, no network."""
import contextlib
import copy
import os
import sys
import unittest
from unittest.mock import patch

from onecrew.ledger import LedgerError
from onecrew.v2 import auto_block, lint, plan as plans
from tests import test_bonoi as bonoi, test_phancong as pc

AUTO = {'lead_model': 'claude-opus-5-5', 'max_rounds': 1, 'max_hours': 2, 'max_usd': 5, 'checks_run_project_code': False}
AI_MARKERS = ('CLAUDE_CODE_CHILD_SESSION', 'CLAUDECODE', 'ONECREW_ACTOR')
CODES = ('auto_no_assignment', 'auto_scope_wide', 'auto_scope_control', 'auto_record_minor')


@contextlib.contextmanager
def human():
    with patch.dict(os.environ):
        for name in AI_MARKERS: os.environ.pop(name, None)
        yield


def off():
    """The rules as an older build had them: nothing is reported by lint_reasons."""
    return patch.object(auto_block, 'lint_reasons', lambda contract: [])


def tag(prefix, code):
    return prefix + code[5:8] + code[-2:]


class TestAutolint(unittest.TestCase):
    git = bonoi.BoNoi.git
    need = bonoi.BoNoi.need
    block_raw = pc.TestPhanCong.block_raw

    def setUp(self):
        bonoi.BoNoi.setUp(self)

    def rows(self, name):
        """The rows of a plan; [] for a plan that was never written (derive gives None for it)."""
        with self.ledger.transaction() as conn:
            if plans.derive(self.ledger, conn, name) is None: return []
        return pc.TestPhanCong.rows(self, None, name)

    def raw(self, code=None):
        value = self.block_raw(None, ['a.txt', 'b.txt', 'docs'])
        value['assignment']['max_usd'] = 4
        value['auto'] = copy.deepcopy(AUTO)
        value['milestones'] = [{'id': 'M1', 'title': 'Read only check', 'verifier': {'type': 'command', 'config': {'argv': [sys.executable, '-c', 'print(1)']}}, 'covers': ['O1']},
                               {'id': 'M2', 'title': 'Owner', 'verifier': {'type': 'owner-manual', 'config': {}}, 'covers': ['O1']}]
        if code == 'auto_no_assignment': del value['assignment']
        if code == 'auto_scope_wide': value['scope'] = {'owned': ['.']}
        if code == 'auto_scope_control': value['scope'] = {'owned': ['a.txt', 'pyproject.toml']}
        if code == 'auto_record_minor':
            value['owner_gate'] = {'amendments': 'record-minor', 'acceptance': 'visible'}
            value['presentation']['acceptance_steps'] = ['Ban thay noi dung moi, dung khong?']
        return value

    def lint_codes(self, raw):
        return [c for c, _ in lint.check(lint.ReadOnlyLedger(self.root, self.ledger.state_root), raw, pc.AUTHOR)[0]]

    def attempt(self, fn):
        """The text of the LedgerError fn raised; a call that goes through, or fails another way, fails by assertion."""
        try: fn()
        except LedgerError as error: return str(error)
        except Exception as error: self.fail(f'not refused: {type(error).__name__}: {error}')
        self.fail('not refused: the call went through')

    def propose_cmd(self, raw, name='P1', **kw):
        return plans.propose(self.ledger, name, raw, pc.AUTHOR, check_form=True, **kw)

    def saved_old(self, code, name='P1', approved=False):
        """A plan of a build before AUTOLINT: written with the rules off (and approved by the owner's row, as the owner's terminal would)."""
        with off():
            self.propose_cmd(self.raw(code), name)
            if approved: self.approve_row_of(name)

    def approve_row_of(self, name):
        with self.ledger.transaction(write=True) as conn:
            state = plans.derive(self.ledger, conn, name)
            plans.emit(self.ledger, conn, state['task_id'], 'plan.approved', {'plan': name, 'revision': state['latest'], 'sha': state['revisions'][state['latest']]['sha'],
                                                                              'by': 'owner', 'reference': 'fixture', 'ticked': [], 'chosen': None,
                                                                              'base_artifact': plans._base_artifact(self.ledger), 'base_tracked': plans._base_tracked(self.ledger, walk=True)})

    def has_code(self, text, code):
        self.assertIn(f'[{code}]', text, f'refusal without [{code}]: {text[:300]}')

    # ---- controls (green on the base) ----------------------------------------------------------------------------------------------
    def test_c_valid_auto_plan_propose_is_accepted_and_lint_is_quiet(self):
        self.assertEqual([c for c in self.lint_codes(self.raw()) if c.startswith('auto')], [])
        self.propose_cmd(self.raw())
        self.assertTrue(self.rows('P1'))

    def test_c_plan_lint_reports_each_code_exactly_once(self):
        for code in CODES:
            with self.subTest(code=code):
                found = self.lint_codes(self.raw(code))
                self.assertEqual(found.count(code), 1, found)
                self.assertEqual([c for c in found if c.startswith('auto') and c != code], [])

    def test_c_reuse_existing_of_a_valid_auto_plan_goes_through(self):
        self.propose_cmd(self.raw())
        self.propose_cmd(self.raw(), reuse_existing=True)

    # ---- propose and amend refuse -------------------------------------------------------------------------------------------------
    def test_a_propose_refuses_auto_no_assignment_auto_scope_wide_auto_scope_control_auto_record_minor(self):
        for code in CODES:
            name = tag('R', code)
            with self.subTest(code=code):
                self.has_code(self.attempt(lambda: self.propose_cmd(self.raw(code), name)), code)
                self.assertEqual(self.rows(name), [], 'refuse must write nothing')

    def test_a_propose_library_call_refuses_too(self):
        for code in CODES:
            with self.subTest(code=code):
                self.has_code(self.attempt(lambda: plans.propose(self.ledger, tag('L', code), self.raw(code), pc.AUTHOR)), code)

    def test_a_amend_refuses_auto_no_assignment_auto_scope_wide_auto_scope_control_auto_record_minor(self):
        self.propose_cmd(self.raw())
        before = self.rows('P1')
        for code in CODES:
            with self.subTest(code=code):
                text = self.attempt(lambda: plans.amend(self.ledger, 'P1', self.raw(code), 'make it unsafe', pc.AUTHOR, check_form=True))
                self.has_code(text, code)
                self.assertEqual(self.rows('P1'), before, 'refuse must write nothing')

    # ---- approve (step 0) refuses -------------------------------------------------------------------------------------------------
    def test_a_approve_refuses_a_saved_plan_with_auto_no_assignment_auto_scope_wide_auto_scope_control_auto_record_minor(self):
        for code in CODES:
            name = tag('A', code)
            self.saved_old(code, name)
            with self.subTest(code=code), human():
                self.has_code(self.attempt(lambda: plans.approve(self.ledger, name, 'owner', 'fixture')), code)
                self.assertNotIn('plan.approved', [k for k, _ in self.rows(name)])

    def test_a_approve_step0_contract_rules_report_every_code(self):
        from onecrew.v2 import contract as contracts, step0
        for code in CODES:
            with self.subTest(code=code):
                reasons = [c for c, _ in step0.contract_rules(self.ledger, contracts.validate(self.raw(code)))]
                self.assertIn(code, reasons)

    # ---- propose --reuse-existing refuses -----------------------------------------------------------------------------------------
    def test_a_propose_reuse_existing_refuses_a_saved_plan_with_each_code(self):
        for code in CODES:
            name = tag('U', code)
            self.saved_old(code, name)
            with self.subTest(code=code):
                self.has_code(self.attempt(lambda: self.propose_cmd(self.raw(code), name, reuse_existing=True)), code)

    # ---- auto_run refuses before a session is opened ------------------------------------------------------------------------------
    def test_a_auto_run_refuses_an_approved_saved_plan_with_each_code(self):
        auto_run = self.need('onecrew.v2.auto_run')
        for code in CODES:
            name = tag('X', code)
            self.saved_old(code, name, approved=True)
            with self.subTest(code=code), human():
                text = self.attempt(lambda: auto_run.run(self.ledger, name, None))
                if code == 'auto_no_assignment': self.assertTrue('sandbox_no_assignment' in text or 'auto_unsafe' in text, text[:300])
                else:
                    self.assertIn('auto_unsafe', text)
                    self.has_code(text, code)


if __name__ == '__main__':
    unittest.main()
