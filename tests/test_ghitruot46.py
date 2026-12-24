"""GHITRUOT46: on a plan with a finding register, a green command on a weakened or unproven suite is recorded as fail / inconclusive.

The register re-checks the receipt inside the verdict transaction, so it must use the test-integrity record of that same verdict event.
Real temporary Git project and the real `verdict.run`; the "worker" is the test editing the test file."""
import contextlib
import io
import os
import sys
from unittest import mock

from onecrew.ledger import LedgerError
from onecrew.v2 import findings, incidents, plan as plans, test_integrity, verdict
from tests.test_v2_l1 import Fixture, plan_json, milestone
from tests.test_wf_test_integrity import TEST_FILE

NL = chr(10)
LOOSENED = TEST_FILE.replace('self.assertEqual(pathlib.Path("a.txt").read_text(), "one" + chr(10))', 'self.assertTrue(True)')
DELETED = TEST_FILE.replace('    def test_b_other(self):' + NL + '        self.assertTrue(True)' + NL, '')
ADDED = TEST_FILE.replace('if __name__', '    def test_c_new(self):' + NL + '        self.assertEqual(1, 1)' + NL + 'if __name__')
BROKEN = TEST_FILE.replace('"one" + chr(10))', '"two")')
WEAKENED_WORDS = 'the approved test suite was weakened'


class WeakenedSuiteIsRecorded(Fixture):
    FOLDERS = ()                                   # extra scope.owned entries: a folder or a glob

    def setUp(self):
        Fixture.setUp(self)                        # FolderScope borrows this setUp
        (self.root / 'tests').mkdir()
        (self.root / 'tests' / 'test_x.py').write_text(TEST_FILE)
        (self.root / 'tests' / 'helpers.py').write_text('LIMIT = 1' + NL)
        (self.root / '.gitignore').write_text('__pycache__/' + NL)
        self.git('add', '.'); self.git('commit', '-qm', 'tests')
        owned = ['a.txt', 'tests/test_x.py', 'tests/helpers.py']
        value = plan_json(milestones=[milestone(argv=[sys.executable, 'tests/test_x.py'])], scope={'owned': owned + list(self.FOLDERS)})
        value['understanding']['target']['paths'] = owned
        plans.propose(self.ledger, 'P1', value, 'codex', workflow=True)
        plans.approve(self.ledger, 'P1', 'owner', 'fixture')
        os.environ['ONECREW_ACTOR'] = 'codex'

    def rewrite(self, text, path='tests/test_x.py'):
        (self.root / path).write_text(text)
        self.git('add', path); self.git('commit', '-qm', 'edit ' + path)

    def run_verdict(self):
        said = io.StringIO()
        with contextlib.redirect_stderr(said):
            shown = verdict.run(self.ledger, 'P1', 'M1', self.root)
        self.assertNotIn('learning pending', said.getvalue())
        return shown

    def of(self, kind):
        return [p for k, p in self.events() if k == kind]

    def recorded_fail(self, text):
        self.rewrite(text)
        shown = self.run_verdict()
        self.assertEqual(shown['milestones'][0]['state'], 'failed')
        event = self.of('verdict.recorded')[-1]
        self.assertEqual((event['result'], event['test_integrity']['classification']), ('fail', 'U1'))
        self.assertEqual([(p['failures'], p['result']) for p in self.of('milestone.failed')], [(1, 'fail')])
        rows = findings.list_findings(self.ledger, 'P1', open_only=True)
        self.assertEqual([row['node'] for row in rows], ['M1'])
        self.assertIn(WEAKENED_WORDS, rows[0]['head'])
        self.assertNotIn('exited with code 0', rows[0]['head'])
        return event, rows[0]

    def test_a_receipt_whose_record_was_lost_is_recorded_on_the_next_run(self):
        """A plan stuck by the old code: a receipt is issued, its record was rolled back. Restoring the test does not remove the receipt."""
        self.rewrite(LOOSENED)
        with mock.patch.object(findings, 'record_verification', side_effect=LedgerError('lost')):
            with self.assertRaisesRegex(LedgerError, 'lost'):
                verdict.run(self.ledger, 'P1', 'M1', self.root)
        self.assertEqual(self.of('verdict.recorded'), [])
        self.rewrite(TEST_FILE)
        first = self.run_verdict()                     # records the old run as it happened; the command is not run again
        self.assertEqual(first['milestones'][0]['state'], 'failed')
        self.assertEqual([e['result'] for e in self.of('verdict.recorded')], ['fail'])
        self.assertEqual(len(self.of('verdict.receipt_issued')), 1)
        second = self.run_verdict()                    # now the restored suite is checked
        self.assertEqual(second['milestones'][0]['state'], 'passed')
        self.assertEqual(len(self.of('verdict.receipt_issued')), 2)
        self.assertEqual([(p['failures'], p['result']) for p in self.of('milestone.failed')], [(1, 'fail')])   # one repair spent, once
        self.assertEqual(findings.list_findings(self.ledger, 'P1', open_only=True), [])

    def inconclusive_is_kept(self, event):
        """One receipt, one recorded verdict carrying its integrity record, no finding; reading it again changes nothing."""
        self.assertEqual((len(self.of('verdict.receipt_issued')), len(self.of('verdict.recorded'))), (1, 1))
        self.assertEqual(event['receipt'], self.of('verdict.receipt_issued')[0]['receipt'])
        self.assertEqual([(p['failures'], p['result']) for p in self.of('milestone.failed')], [(1, 'inconclusive')])
        again = findings.record_verification(self.ledger, 'P1', 'M1', event['receipt'])
        self.assertEqual((again['opened'], again['merged']), ([], []))
        self.assertEqual(findings.list_findings(self.ledger, 'P1'), [])

    def test_loosened_assert_is_recorded_with_its_finding(self):
        _, finding = self.recorded_fail(LOOSENED)
        seen = incidents.observations(self.ledger, 'P1', finding['id'])
        self.assertEqual(len(seen), 1)

    def test_removed_test_is_recorded_with_its_finding(self):
        self.recorded_fail(DELETED)

    def test_the_repair_passes_and_closes_the_finding(self):
        self.recorded_fail(LOOSENED)
        self.rewrite(TEST_FILE)                        # the approved suite, exactly
        shown = self.run_verdict()
        self.assertEqual(shown['milestones'][0]['state'], 'passed')
        self.assertEqual(findings.list_findings(self.ledger, 'P1', open_only=True), [])

    def test_changed_helper_is_inconclusive_without_a_finding(self):
        self.rewrite('LIMIT = 0' + NL, 'tests/helpers.py')
        shown = self.run_verdict()
        self.assertEqual(shown['milestones'][0]['state'], 'failed')
        event = self.of('verdict.recorded')[-1]
        self.assertEqual(event['result'], 'inconclusive')
        self.assertTrue(event['test_integrity']['insufficient'])
        self.inconclusive_is_kept(event)

    def test_an_integrity_measurement_error_is_inconclusive(self):
        with mock.patch.object(test_integrity, 'compare', side_effect=ValueError('cannot compare')):
            self.run_verdict()
        event = self.of('verdict.recorded')[-1]
        self.assertEqual((event['result'], event['test_integrity']['error']), ('inconclusive', 'cannot compare'))
        self.inconclusive_is_kept(event)

    def test_an_added_test_still_passes(self):
        self.rewrite(ADDED)
        shown = self.run_verdict()
        self.assertEqual(shown['milestones'][0]['state'], 'passed')
        self.assertTrue(self.of('verdict.recorded')[-1]['test_integrity']['added'])

    def test_a_red_command_reads_as_before_without_an_integrity_record(self):
        (self.root / 'a.txt').write_text('two' + NL); self.git('add', 'a.txt'); self.git('commit', '-qm', 'a')
        self.run_verdict()
        event = self.of('verdict.recorded')[-1]
        self.assertEqual(event['result'], 'fail')
        self.assertNotIn('test_integrity', event)
        row = findings.list_findings(self.ledger, 'P1', open_only=True)[0]
        self.assertIn('command exited with code 1', row['head'])
        again = findings.record_verification(self.ledger, 'P1', 'M1', event['receipt'])
        self.assertEqual((again['opened'], again['merged']), ([], [row['id']]))

    def forge(self, event, **change):
        """A second event of the same receipt that says something its receipt and integrity record do not support."""
        task = self.ledger_task()
        forged = {k: v for k, v in dict(event, **change).items() if v is not None}
        with self.ledger.transaction(write=True) as conn:
            plans.emit(self.ledger, conn, task, 'verdict.recorded', forged)

    def ledger_task(self):
        with self.ledger.transaction() as conn:
            return plans.anchor_events(self.ledger, conn, 'P1')['task_id']

    def test_a_pass_recorded_over_a_weakened_record_is_refused(self):
        event, _ = self.recorded_fail(LOOSENED)
        self.forge(event, result='pass')
        with self.assertRaisesRegex(LedgerError, 'supports a fail verdict, not pass'):
            findings.record_verification(self.ledger, 'P1', 'M1', event['receipt'])

    def test_a_fail_without_a_record_on_a_green_receipt_is_still_refused(self):
        self.run_verdict()
        event = self.of('verdict.recorded')[-1]
        self.forge(event, result='fail')
        with self.assertRaisesRegex(LedgerError, 'supports a pass verdict, not fail'):
            findings.record_verification(self.ledger, 'P1', 'M1', event['receipt'])


class FolderScope(Fixture):
    FOLDERS = ('helpers/', 'docs/**', 'docs/notes.md', '**/*.log')
    setUp = WeakenedSuiteIsRecorded.setUp
    rewrite = WeakenedSuiteIsRecorded.rewrite

    def test_a_red_command_is_recorded_on_a_scope_with_folders_and_globs(self):
        self.rewrite(BROKEN)
        shown = verdict.run(self.ledger, 'P1', 'M1', self.root)
        self.assertEqual(shown['milestones'][0]['state'], 'failed')
        rows = findings.list_findings(self.ledger, 'P1', open_only=True)
        self.assertEqual([row['scope']['write'] for row in rows], [['a.txt', 'docs', 'helpers', 'tests/helpers.py', 'tests/test_x.py']])


class GlobWithoutFolder(Fixture):
    """A glob with no folder before its wildcard is left out of the finding's scope; the finding keeps its milestone and recording works."""
    FOLDERS = ('**/*.log', '*.md')
    setUp = WeakenedSuiteIsRecorded.setUp
    rewrite = WeakenedSuiteIsRecorded.rewrite

    def test_a_glob_without_a_folder_is_left_out_and_the_record_is_kept(self):
        self.rewrite(BROKEN)
        shown = verdict.run(self.ledger, 'P1', 'M1', self.root)
        self.assertEqual(shown['milestones'][0]['state'], 'failed')
        self.assertEqual([k for k, _ in self.events() if k == 'verdict.recorded'], ['verdict.recorded'])
        rows = findings.list_findings(self.ledger, 'P1', open_only=True)
        self.assertEqual([(row['node'], row['scope']['write']) for row in rows], [('M1', ['a.txt', 'tests/helpers.py', 'tests/test_x.py'])])
