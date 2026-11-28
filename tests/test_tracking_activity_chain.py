"""A shared commit alone must never attach another job's QA to a task."""
import hashlib
import json
import sqlite3
import unittest

from onecrew import control_core, ledger
from tests import test_tracking_activity_jobs as jobs


COMMIT = 'a' * 40
LEAD = '12345678-1234-4234-8234-123456789abc'
QA = 'abcdabcd-1234-4234-8234-123456789abc'


class ActivityChainTest(unittest.TestCase):
    setUp = jobs.ActivityJobsTest.setUp
    add_task = jobs.ActivityJobsTest.add_task
    event = jobs.ActivityJobsTest.event
    result = jobs.ActivityJobsTest.result

    def blob(self, value):
        return self.store.blob(ledger.canonical(value).encode())

    def configure(self, job, cfg):
        self.db.execute("INSERT INTO executions(task_id,revision,status,configuration) VALUES(?,'r','completed',?)",
                        (job, json.dumps(cfg)))

    def attempt(self, task, key, operation):
        timestamp = '2026-01-01T00:00:00Z'
        self.db.execute(
            """INSERT INTO attempts(id,task_id,request_key,operation,operation_hash,generation,status,
                                    charged,result,created_at,updated_at)
               VALUES(?,?,?,?,?,1,'settled',1,?,?,?)""",
            (key, task, key, json.dumps(operation), ledger.content_hash(operation),
             '{"exit_code":0,"tree_stopped":true}', timestamp, timestamp))

    def build_root(self):
        for statement in control_core.SCHEMA:
            self.db.execute(statement)
        self.db.execute('PRAGMA user_version=2')
        self.workers = [{'provider': provider, 'file': provider + '.py', 'assignment': 'Implement ' + provider}
                        for provider in ('kiro', 'codex')]
        self.configure('t', {'mode': 'parallel_artifact_lab', 'units': self.workers, 'max_parallel': 2,
                             'profile': {'provider': 'claude'}, 'external_lead_session': LEAD})
        before = self.store.blob(b'old = True\n')
        self.base = self.store.save({'version': 1, 'head': None, 'parent': None, 'source': 'fixture',
                                     'files': {unit['file']: {'working': before, 'index': []} for unit in self.workers}})
        self.snapshot = self.base
        outputs = []
        self.packets = []
        self.qa_worker_refs = []
        for unit in self.workers:
            provider, path = unit['provider'], unit['file']
            text = f'result = "{provider}"\n'.encode()
            after = self.store.blob(text)
            self.snapshot = self.store.overlay(self.snapshot, {path: text}, [path])
            attempt = 'attempt-' + provider
            operation = {'unit': 'work:' + provider, 'stage': 'artifact-implementation',
                         'provider': provider, 'owned': [path], 'model': 'test', 'base_sha256': before}
            self.attempt('t', attempt, operation)
            receipt = {'root_task': 't', 'attempt': attempt, 'operation': operation, 'provider': provider,
                       'candidate_path': path, 'candidate_blob': after, 'candidate_sha256': after,
                       'from_sha256': before, 'tree_stopped': True, 'exit_code': 0,
                       'started_at': '2026-01-01T00:01:00Z', 'ended_at': '2026-01-01T00:02:00Z'}
            blob = self.blob(receipt)
            outputs.append({'revision': self.snapshot, 'base': self.base, 'stage': operation['unit'],
                            'attempt': attempt, 'file': path, 'provider': provider, 'file_sha256': after,
                            'receipt_blob': blob, 'summary': 'Recorded ' + path})
            envelope = dict(receipt, receipt_blob=blob)
            envelope_hash = hashlib.sha256(json.dumps(envelope, indent=2).encode()).hexdigest()
            self.packets.append({'provider': provider, 'attempt': attempt, 'sha256': envelope_hash, 'body': envelope})
            self.qa_worker_refs.append({'provider': provider, 'attempt': attempt, 'file': path,
                                        'source_sha256': after, 'receipt_sha256': envelope_hash})
        self.event('workflow.checkpoint', {'phase': 'completed', 'verification': 'passed', 'acceptance': 'not_requested',
                                          'mode': 'parallel_artifact_lab', 'snapshot': self.snapshot, 'outputs': outputs,
                                          'lab_receipts': {'merge_commit': COMMIT, 'merge_receipt_sha256': 'f' * 64}})

    def add_qa(self, task, *, recheck=False):
        self.db.execute("""INSERT INTO tasks SELECT ?,project_id,project_path,?,revision,payload,created_at,deadline
                           FROM tasks WHERE id='t'""", (task, task))
        hashes = [ref['sha256'] for ref in self.packets]
        if recheck:
            mode, verdict, action = 'qa_recheck_lab', 'PASS', 'record_qa_pass'
            cfg = {'mode': mode, 'implementation_task': 't', 'prior_qa_task': 'qa', 'commit': COMMIT,
                   'lead_session': LEAD, 'qa_session': QA, 'prior_qa_receipt_sha256': self.first_result}
            assignment = {'action': 'reassign_qa', 'assignment': 'Collect missing evidence', 'lead_session': LEAD,
                          'qa_session': QA, 'prior_qa_sha256': self.first_result, 'commit': COMMIT}
            reply = {'job': task, 'commit': COMMIT, 'session': QA, 'attempt': 'recheck-attempt',
                     'decision': {'commit': COMMIT, 'verdict': verdict, 'summary': 'Passed with evidence.'}}
            proofs = {'assignment.json': self.blob(assignment), 'qa-reply.json': self.blob(reply)}
            result_hash = proofs['qa-reply.json']
        else:
            mode, verdict, action = 'qa_round2_lab', 'INCONCLUSIVE', 'inconclusive'
            packet = self.blob({'task': 't', 'commit': COMMIT, 'lead_session': LEAD, 'receipts': self.packets})
            cfg = {'mode': mode, 'original_task': 't', 'merged_commit': COMMIT,
                   'lead_session': LEAD, 'packet_sha256': packet, 'worker_receipts': hashes}
            assignment = self.blob({'action': 'dispatch_qa', 'assignment': 'Check both files', 'commit': COMMIT,
                                    'packet_sha256': packet, 'receipt_sha256': hashes})
            reply = {'job': task, 'original_task': 't', 'commit': COMMIT, 'lead_session': LEAD, 'session': QA,
                     'verdict': verdict, 'status': 'completed', 'summary': 'Additional evidence needed.',
                     'receipt_sha256': hashes, 'receipts': self.qa_worker_refs,
                     'assignment_sha256': assignment, 'packet_sha256': packet}
            result_hash = self.blob(reply)
            self.first_result = result_hash
            proofs = {'packet.json': packet, 'assignment.json': assignment, 'qa-result.json': result_hash}
        self.configure(task, cfg)
        attempt = task + '-attempt'
        self.attempt(task, attempt, {'commit': COMMIT, 'session': QA, 'provider': 'claude',
                                     'assignment_sha256': proofs['assignment.json']})
        proofs['lead-return.json'] = self.blob({'status': 'received', 'decision': action, 'session': LEAD,
                                                'qa_session': QA, 'commit': COMMIT, 'qa_result_sha256': result_hash,
                                                'summary': 'Lead received the evidence.'})
        cp = {'phase': 'completed', 'mode': mode, 'snapshot': self.snapshot, 'candidate_commit': COMMIT,
              'qa_verdict': verdict, 'lead_decision': action, 'lab_receipts': proofs}
        if recheck:
            cp['qa_attempt'] = attempt
        else:
            cp['original_task'] = 't'
            cp['qa_attempts'] = {'verdict': {'attempt_id': attempt}}
        self.event('workflow.checkpoint', cp, task)
        return proofs

    def test_parallel_status_comes_from_latest_matching_attempt_without_a_checkpoint(self):
        self.build_root()
        project = self.root / 'project'
        project.mkdir()
        control_core.migrate(ledger.Ledger(project, self.root))
        self.db.execute("DELETE FROM events WHERE kind='workflow.checkpoint'")
        self.db.execute("UPDATE attempts SET status='running',result=NULL")

        def observed():
            view = self.result()
            return ({e['to']: e.get('attempt_status') for e in view['chain']['events']},
                    view['handoff']['chain_revision'])

        both, revision = observed()
        self.assertEqual(both, {'Kiro': 'running', 'Codex': 'running'})
        self.db.execute("UPDATE attempts SET status='unknown' WHERE id='attempt-kiro'")
        statuses, changed = observed()
        self.assertEqual(statuses, {'Kiro': 'unknown', 'Codex': 'running'})
        self.assertNotEqual(revision, changed)
        self.db.execute("UPDATE attempts SET status='reserved' WHERE id='attempt-kiro'")
        self.assertEqual(observed()[0]['Kiro'], 'reserved')
        self.db.execute("UPDATE attempts SET status='settled',result=? WHERE id='attempt-kiro'",
                        (json.dumps({'exit_code': 0, 'tree_stopped': True}),))
        self.attempt('t', 'wrong-file', {'provider': 'kiro', 'unit': 'work:kiro',
                     'stage': 'artifact-implementation', 'owned': ['elsewhere.py']})
        self.db.execute("UPDATE attempts SET status='running' WHERE id='wrong-file'")
        self.assertEqual(observed()[0], {'Kiro': 'returned', 'Codex': 'running'})

    def test_older_stores_and_ordinary_jobs_keep_the_original_history(self):
        self.event('entry.note', {'kind': 'decision', 'summary': 'An ordinary job',
                                  'provenance': {'source': 'claude'}})
        self.assertFalse(self.result().get('chain'))
        self.assertIn('An ordinary job', [item['summary'] for item in self.result()['items']])
        self.db.execute('CREATE TABLE executions(task_id TEXT,status TEXT,cancel_requested INTEGER)')
        self.db.execute('PRAGMA user_version=2')
        self.assertFalse(self.result().get('chain'))

    def test_verified_worker_diffs_and_both_qa_rounds_on_one_task(self):
        self.build_root()
        self.add_qa('qa')
        self.add_qa('recheck', recheck=True)
        chain = self.result()['chain']
        self.assertEqual(chain['commit'], COMMIT)
        by_path = {e['path']: e for e in chain['events'] if e['kind'] == 'work'}
        self.assertEqual(set(by_path), {'kiro.py', 'codex.py'})
        for provider in ('kiro', 'codex'):
            patch = str(by_path[provider + '.py']['diff'])
            self.assertIn('-old = True', patch)
            self.assertIn('+result =', patch)
            self.assertIn(provider, patch)
        self.assertEqual([e['verdict'] for e in chain['events'] if e['kind'] == 'qa'], ['INCONCLUSIVE', 'PASS'])
        self.assertEqual(chain['latest_verdict'], 'PASS')
        self.assertTrue(chain['lead_ack'])

    def test_cross_project_wrong_root_or_snapshot_cannot_contribute_qa(self):
        self.build_root()
        self.add_qa('qa')
        self.add_qa('recheck', recheck=True)
        original = sqlite3.connect(':memory:')
        self.addCleanup(original.close)
        self.db.backup(original)
        for query, expected in (
            ("UPDATE tasks SET project_id='foreign' WHERE id='recheck'", 'INCONCLUSIVE'),
            ("""UPDATE executions SET configuration=json_set(configuration,'$.implementation_task','other')
               WHERE task_id='recheck'""", 'INCONCLUSIVE'),
            ("""UPDATE events SET payload=json_set(payload,'$.snapshot',?) WHERE task_id='recheck'
               AND kind='workflow.checkpoint'""", None),
            ("""UPDATE executions SET configuration=json_set(configuration,'$.prior_qa_receipt_sha256',?)
               WHERE task_id='recheck'""", None),
            ("""UPDATE events SET payload=json_set(payload,'$.candidate_commit',?) WHERE task_id='recheck'
               AND kind='workflow.checkpoint'""", None),
        ):
            with self.subTest(query=query):
                original.backup(self.db)
                self.db.execute(query, ('b' * 64,) if '?' in query else ())
                chain = self.result()['chain']
                self.assertEqual(chain['latest_verdict'], expected)
                self.assertEqual([e['verdict'] for e in chain['events'] if e['kind'] == 'qa'], ['INCONCLUSIVE'])

    def test_new_qa_without_a_result_preserves_history_and_removes_previous_final_headline(self):
        self.build_root()
        self.add_qa('qa')
        self.add_qa('recheck', recheck=True)
        self.assertEqual(self.result()['chain']['latest_verdict'], 'PASS')
        self.db.execute("""INSERT INTO tasks SELECT 'z-next',project_id,project_path,'z-next',revision,payload,
                           '2026-02-01T00:00:00Z',deadline FROM tasks WHERE id='recheck'""")
        self.db.execute("""INSERT INTO executions(task_id,revision,status,configuration)
                           SELECT 'z-next',revision,'running',configuration FROM executions WHERE task_id='recheck'""")
        chain = self.result()['chain']
        self.assertIsNone(chain['latest_verdict'])
        self.assertFalse(chain['lead_ack'])
        self.assertEqual([e['verdict'] for e in chain['events'] if e['kind'] == 'qa'], ['INCONCLUSIVE', 'PASS'])

    def test_missing_worker_receipt_does_not_publish_a_diff_or_certify_a_merge(self):
        self.build_root()
        self.add_qa('qa')
        self.db.execute("""UPDATE events SET payload=json_set(payload,'$.outputs[0].receipt_blob',?)
                           WHERE task_id='t' AND kind='workflow.checkpoint'""", ('b' * 64,))
        chain = self.result()['chain']
        self.assertEqual([e['path'] for e in chain['events'] if e['kind'] == 'work'], ['codex.py'])
        self.assertIsNone(chain['commit'])
        self.assertIsNone(chain['latest_verdict'])

    def test_a_corrupt_ack_cannot_confirm_the_latest_qa(self):
        self.build_root()
        self.add_qa('qa')
        proofs = self.add_qa('recheck', recheck=True)
        before = self.result()
        self.assertEqual(before['handoff'], self.result()['handoff'])
        (self.store.root / 'blobs' / proofs['lead-return.json']).write_bytes(b'altered')
        after = self.result()
        self.assertEqual(before['items'], after['items'])
        # Old tabs compare handoff and root items. A child-only change must invalidate that comparison.
        self.assertNotEqual(before['handoff'], after['handoff'])
        self.assertFalse(self.result()['chain']['lead_ack'])
