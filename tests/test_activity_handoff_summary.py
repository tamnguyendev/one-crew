import sqlite3
import unittest

from onecrew.v2.tracking_activity_handoff import owner_action, summarize


def edit(step, sha, path='code.py'):
    return {'id': f'edit:{step}', 'kind': 'edit', 'path': path, 'candidate': sha,
            'at': f'2026-11-28T01:{step:02}:00Z'}


def review(when, requested, sha, verdict='PASS', **extra):
    return {'id': f'review:{when}', 'kind': 'review', 'actor': 'codex', 'candidate': sha,
            'requested_at': f'2026-11-28T01:{requested:02}:00Z',
            'at': f'2026-11-28T01:{when:02}:00Z', 'status': 'completed', 'verdict': verdict, 'verdict_code': verdict,
            'stale': False, **extra}


def headline(items):
    return summarize(items, 'A task', 'paused', {}, 'Chưa có việc cần bạn xử lý')['headline']


class HandoffSummaryTests(unittest.TestCase):
    def test_each_changed_file_needs_a_current_review(self):
        edits = [edit(1, 'a', 'a.py'), edit(2, 'b', 'b.py')]
        b_pass = review(6, 5, 'b', path='b.py')
        self.assertIn('chưa có kết quả', headline([*edits, b_pass]))
        a_fail = review(4, 3, 'a', 'FAIL', path='a.py')
        self.assertIn('chưa đạt', headline([*edits, a_fail, b_pass]))
        self.assertTrue(a_fail['current'] and b_pass['current'])
        a_pass = review(8, 7, 'a', path='a.py')
        self.assertEqual(headline([*edits, a_fail, b_pass, a_pass]), 'Codex đã review đạt')
        self.assertFalse(a_fail['current'])
        self.assertTrue(a_fail['current_edit'])

    def test_late_pass_and_revert_do_not_certify_new_edit(self):
        first = edit(1, 'a')
        last = review(5, 2, 'a', path='code.py')
        items = [first, edit(3, 'b'), edit(4, 'a'), last]
        self.assertIn('chưa có kết quả', headline(items))
        self.assertEqual(last['edit_id'], first['id'])
        self.assertFalse(last['current'])

    def test_fail_fix_retry_and_new_review_are_distinct(self):
        failed = review(3, 2, 'a', 'FAIL')
        changed = [edit(1, 'a'), failed]
        self.assertIn('chưa đạt', headline(changed))
        changed.extend([edit(4, 'b'), review(6, 5, 'b', status='running', verdict='')])
        self.assertIn('đang review', headline(changed))
        passed = review(8, 7, 'b')
        self.assertEqual(headline([*changed, passed]), 'Codex đã review đạt')
        self.assertFalse(failed['current'])
        self.assertTrue(passed['current'])

    def test_ambiguous_path_stale_and_unreadable_receipt_never_imply_current_pass(self):
        for result in [review(4, 3, 'a'), review(4, 3, 'a', path='other.py'),
                       review(4, 3, 'a', path='b.py', stale=True)]:
            with self.subTest(result=result):
                self.assertIn('chưa có', headline([edit(1, 'a'), edit(2, 'a', 'b.py'), result]))
                self.assertFalse(result['current'])
        unreadable = {'id': 'edit:5', 'kind': 'edit', 'status': 'evidence_unavailable'}
        self.assertIn('chưa xác định', headline([edit(1, 'a'), review(4, 3, 'a'), unreadable]))

    def test_only_corroborated_unique_note_is_presented_as_a_dispatch(self):
        def note(key):
            return {'id': 'decision:'+key, 'kind':'assignment', '_note_sha256':key, 'actor':'Claude'}
        system = {'id':'assignment:1', 'kind':'assignment', 'worker':'Kiro'}
        confirm = review(4, 3, 'a', dispatch_note_sha256='confirmed')
        a, b = note('confirmed'), note('other')
        headline([system, a, b, edit(1,'a'), confirm])
        self.assertEqual(a['assignee'], 'Kiro')
        self.assertNotIn('assignee', b)
        self.assertNotIn('_note_sha256', a)
        self.assertNotIn('dispatch_note_sha256', confirm)

    def test_user_action_uses_actual_pending_request_and_acceptance(self):
        conn = sqlite3.connect(':memory:')
        self.addCleanup(conn.close)
        conn.row_factory = sqlite3.Row
        conn.execute('CREATE TABLE requests(id,task_id,state,payload,created_at)')
        conn.execute("""INSERT INTO requests VALUES(1,'other','pending','{}','today')""")
        self.assertIn('Chưa có việc', owner_action(conn, 'task', {}))
        conn.execute("""INSERT INTO requests VALUES(2,'task','pending','{"question":"Chọn bản nào?"}','today')""")
        self.assertIn('Chọn bản nào?', owner_action(conn, 'task', {}))
        conn.execute("UPDATE requests SET state='answered'")
        self.assertIn('nghiệm thu', owner_action(conn, 'task', {'acceptance':'pending'}))
