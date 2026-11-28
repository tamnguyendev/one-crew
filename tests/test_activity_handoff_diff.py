"""The task page may display only a change proven by the native read, intent and successful edit."""
import hashlib
import json
import unittest

from onecrew.ledger import content_hash
from tests import test_tracking_activity_jobs as jobs, test_tracking_activity_reviews as reviews


def sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


class RecordedDiffTests(unittest.TestCase):
    setUp = jobs.ActivityJobsTest.setUp
    add_task = jobs.ActivityJobsTest.add_task
    event = jobs.ActivityJobsTest.event
    checkpoint = jobs.ActivityJobsTest.checkpoint
    result = jobs.ActivityJobsTest.result

    def receipt(self, index, action, result):
        record = {'action': action, 'result': result}
        return {'index': index, 'action': action, 'successful': True,
                'blob': self.store.blob(json.dumps(record).encode())}

    def record_edit(self, *, before='header\nold\nfooter\n', old='old', new='new', path='src/sample.py',
                    read_task='t', read_path=None, read_text=None, returned_sha=None, intent_hash=None,
                    two_appends=False, preceding=None):
        receipts = list(preceding or [])
        read = self.receipt(len(receipts), 'read', {'path': read_path or path, 'text': before if read_text is None else read_text,
                            'sha256': sha(before), 'view': 'workspace'})
        self.checkpoint(receipts + [read], task=read_task)
        if read_task == 't':
            receipts.append(read)
        args = {'path': path, 'old': old, 'new': new, 'expected_sha256': sha(before)}
        self.event('workflow.checkpoint', {'phase': 'running', 'worker': {'provider': 'kiro'},
                   'receipts': receipts, 'work': {'intent': {'action': 'edit', 'arguments': intent_hash or content_hash(args)}},
                   'response': {'action': 'edit', 'arguments': json.dumps(args)}})
        edit = self.receipt(len(receipts), 'edit', {'path': path, 'sha256': returned_sha or sha(before.replace(old, new))})
        after = receipts + [edit]
        if two_appends:
            after.append(self.receipt(len(after), 'edit', {'path': path, 'sha256': sha(before.replace(old, new))}))
        self.checkpoint(after)
        return after

    def projected_edits(self):
        return [i for i in self.result()['items'] if i['kind'] == 'edit']

    def test_full_or_partial_replacement_is_verified_without_a_review_or_a_checkout(self):
        first = self.record_edit()
        # Same path on the next edit: each displayed change must use its own intent and resulting digest.
        self.record_edit(preceding=first, before='header\nnew\nfooter\n', old='new', new='final')
        edits = self.projected_edits()
        self.assertEqual(len(edits), 2)
        self.assertIn('-old\n+new\n', edits[0]['diff'])
        self.assertIn('-new\n+final\n', edits[1]['diff'])
        self.assertNotIn('final', edits[0]['diff'])
        self.assertEqual(edits[0]['candidate'], sha('header\nnew\nfooter\n'))

    def test_missing_read_can_use_an_exact_full_file_intent(self):
        self.record_edit(before='old\n', old='old\n', new='new\n', read_task='other')
        self.assertIn('-old\n+new\n', self.projected_edits()[0]['diff'])

    def test_foreign_read_wrong_file_or_missing_images_do_not_produce_a_diff(self):
        for kwargs in ({'read_task':'other'}, {'read_path':'another.py'}, {'read_text':'old\n'},
                       {'returned_sha':'a'*64}, {'intent_hash':'b'*64}, {'two_appends':True},
                       {'before':'old\nold\n'}, {'path':'../external.py'}, {'path':'.env'}):
            with self.subTest(kwargs=kwargs):
                self.db.execute('DELETE FROM events')
                self.record_edit(**kwargs)
                edits = self.projected_edits()
                self.assertTrue(edits)
                self.assertTrue(all('diff' not in item for item in edits))

    def test_sensitive_content_outside_the_hunk_and_oversized_inputs_remain_unavailable(self):
        for before in ('password=private-value\nold\n',
                       '-----BEGIN PRIVATE KEY-----\nopaque-body\nold\n-----END PRIVATE KEY-----\n',
                       'old\n' + 'line\n'*700):
            with self.subTest(before=before[:24]):
                self.db.execute('DELETE FROM events')
                self.record_edit(before=before)
                self.assertNotIn('diff', self.projected_edits()[0])
                self.assertNotIn('opaque-body', str(self.result()))


class PinnedReviewTests(unittest.TestCase):
    setUp = reviews.TaskReviewsTest.setUp
    add_review = reviews.TaskReviewsTest.add_review
    items = reviews.TaskReviewsTest.items

    def packet(self, **changes):
        body = {'task':'task', 'path':'code.py', 'candidate_sha256':sha('after\n'), 'candidate_source':'after\n',
                'claude_dispatch':'Do the work.', 'claude_original_note':'Do the work.'}
        return json.dumps(dict(body, **changes))

    def test_path_note_and_request_time_from_the_frozen_request(self):
        self.add_review('first', self.packet())
        self.add_review('different_note', self.packet(claude_dispatch='Someone else.'))
        second, first = self.items()
        self.assertEqual(first['path'], 'code.py')
        self.assertEqual(first['dispatch_note_sha256'], sha('Do the work.'))
        self.assertNotIn('dispatch_note_sha256', second)
        self.assertLess(first['requested_at'], first['at'])

    def test_conflicting_packet_cannot_supply_the_target_for_a_verdict(self):
        self.add_review('wrong_hash', self.packet(candidate_source='another candidate'))
        self.add_review('bad_path', self.packet(path='../../other.py'))
        self.add_review('bad_type', self.packet(path=0))
        self.assertEqual(self.items(), [])
