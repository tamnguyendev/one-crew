import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from onecrew import ledger
from onecrew.snapshots import Snapshots
from onecrew.v2.tracking_activity import activity


class ActivityJobsTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.store = Snapshots(self.root)
        self.db = sqlite3.connect(self.root / 'ledger.sqlite3', isolation_level=None)
        self.addCleanup(self.db.close)
        for statement in ledger.DDL:
            self.db.execute(statement)
        self.db.execute(f'PRAGMA application_id={ledger.APP_ID}')
        self.db.execute('PRAGMA user_version=1')
        self.add_task('t', 'project')
        self.add_task('other', 'other-project')

    def add_task(self, task, project):
        contract = {'goal': 'Implement on the branch. password=sample-secret',
                    'authorized_by': {'source': 'request relayed by Claude'}}
        payload = {'title': 'Job', 'owned_execution': {'provider': 'kiro', 'contract': contract}}
        self.db.execute('INSERT INTO tasks VALUES(?,?,?,?,?,?,?,?)',
                        (task, project, 'lab', 'job', 'r', json.dumps(payload), '2026-01-01T00:00:00Z',
                         '2026-01-02T00:00:00Z'))

    def event(self, kind, payload, task='t'):
        self.db.execute('INSERT INTO events(task_id,kind,payload,created_at) VALUES(?,?,?,?)',
                        (task, kind, json.dumps(payload), ledger.utcnow()))

    def checkpoint(self, receipts=(), task='t'):
        self.event('workflow.checkpoint', {'phase': 'running', 'verification': 'pending',
                                          'acceptance': 'not_requested', 'worker': {'provider': 'kiro'},
                                          'receipts': list(receipts)}, task)

    def result(self):
        return activity(self.root, 't', project_id='project')

    def test_paused_execution_wins_over_old_running_checkpoint(self):
        self.db.execute('PRAGMA user_version=2')
        self.db.execute('CREATE TABLE executions(task_id TEXT, status TEXT, cancel_requested INTEGER)')
        self.db.execute("INSERT INTO executions VALUES('t','running',0)")
        self.checkpoint()
        self.assertEqual(self.result()['execution'], 'running')
        self.db.execute("UPDATE executions SET status='paused' WHERE task_id='t'")
        self.event('execution.pause_requested', {})
        report = self.result()
        self.assertEqual((report['execution'], report['checkpoint']), ('paused', 'running'))
        self.assertEqual(report['updated_at'], self.db.execute('SELECT created_at FROM events ORDER BY seq DESC LIMIT 1').fetchone()[0])
        self.assertEqual((report['verification'], report['acceptance']), ('pending', 'not_requested'))

    def test_old_schema_pending_request_or_unstarted(self):
        self.assertEqual(self.result()['execution'], 'queued')
        self.db.execute("""INSERT INTO requests VALUES('req','t','key','sha','rev',NULL,1,'{}','pending',NULL,'','')""")
        self.assertEqual(self.result()['execution'], 'waiting')

    def test_contract_and_note_sources_do_not_invent_a_lead(self):
        for source, note, task in [(None, 'unattributed', 't'), ('claude', 'Repair NaN', 't'),
                                   ('claude', 'foreign note', 'other')]:
            self.event('entry.note', {'kind': 'decision', 'summary': note, 'provenance': {'source': source}}, task)
        items = self.result()['items']
        self.assertEqual([(i['actor'], i['summary']) for i in items],
                         [('OneCrew', 'Giao việc cho Kiro'), ('Claude', 'Repair NaN')])
        self.assertEqual(items[0]['source'], 'request relayed by Claude')
        self.assertNotIn('sample-secret', str(items))
        with self.assertRaises(ledger.LedgerError):
            activity(self.root, 't', project_id='other-project')

    def test_edits_require_a_valid_matching_blob_and_are_not_repeated(self):
        def receipt(index, action='edit', path='code.py'):
            key = self.store.blob(json.dumps({'action': action, 'result':
                                  {'path': path, 'sha256': 'a' * 64}}).encode())
            return {'index': index, 'action': 'edit', 'successful': True, 'blob': key}

        valid = receipt(1)
        broken = receipt(2, path='corrupt.py')
        (self.store.root / 'blobs' / broken['blob']).write_bytes(b'wrong bytes')
        unrelated = receipt(3, action='read', path='private.py')
        self.checkpoint([valid])
        self.checkpoint([valid, broken, unrelated])
        self.checkpoint([valid, broken, unrelated])
        self.checkpoint([receipt(1, path='other-project.py')], task='other')
        edits = [i for i in self.result()['items'] if i['kind'] == 'edit']
        self.assertEqual(len(edits), 3)
        self.assertEqual((edits[0]['actor'], edits[0]['path'], edits[0]['candidate']), ('Kiro', 'code.py', 'a' * 64))
        for item in edits[1:]:
            self.assertEqual(item['status'], 'evidence_unavailable')
            self.assertNotIn('candidate', item)
            self.assertNotIn('path', item)

    def test_bounded_checkpoints_do_not_redate_historical_receipts(self):
        missing = {'index': 0, 'action': 'edit', 'successful': True, 'blob': '0' * 64}
        for _ in range(4):
            self.checkpoint([missing])
        with patch('onecrew.v2.tracking_activity.CHECKPOINT_LIMIT', 2):
            value = self.result()
        self.assertTrue(value['truncated'])
        self.assertFalse(any(item['kind'] == 'edit' for item in value['items']))

    def test_timeout_history_requires_a_new_worker_launch_on_this_task(self):
        self.db.execute("CREATE TABLE attempts(id TEXT PRIMARY KEY, task_id, operation)")
        for aid, tid, stage in [('a', 't', 'owned'), ('b', 't', 'owned'),
                                ('c', 'other', 'owned'), ('r', 't', 'review')]:
            self.db.execute("INSERT INTO attempts VALUES(?,?,?)", (aid, tid, json.dumps({'stage': stage})))
        timeout = {'reason': 'timeout', 'seconds': 180.051, 'tree_stopped': True}
        self.event('attempt.settled', {'id': 'a', 'result': timeout})
        self.checkpoint()
        self.checkpoint()
        self.event('attempt.launched', {'id': 'c'}, 'other')
        self.event('attempt.launched', {'id': 'r'})
        self.event('attempt.reserved', {'id': 'b'})
        def observed():
            return [(item['kind'], item['attempt']) for item in self.result()['items'] if 'attempt' in item]
        self.assertEqual(observed(), [('timeout', 'a')])
        self.event('attempt.launched', {'id': 'b'})
        self.assertEqual(observed(), [('timeout', 'a'), ('retry', 'b')])
