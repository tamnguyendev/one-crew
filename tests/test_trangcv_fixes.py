"""TRANGCV: the findings of the independent review of the worker task page (PR #64), each locked by a case, and the points it found right as controls.

Page-script cases run the shipped page script under Node (tests.dev31_page_js); the others call the product functions on real temporary ledgers.
A case of new behaviour fails BY ASSERTION on the PR tree.
"""
import datetime as dt
import json
import os
import tomllib
import unittest
from pathlib import Path

from onecrew.task_intake import submit
from onecrew.v2 import tracking, tracking_dashboard
from onecrew.v2.tracking_activity import activity
from onecrew.v2.tracking_activity_handoff import summarize
from onecrew.v2.tracking_activity_reviews import display_outcome
from tests import dev31_page_js as page
from tests.test_activity_handoff_summary import edit, review
from tests.v2_fixture import Fixture

ROOT = Path(__file__).resolve().parents[1]
STATUSES = ('running', 'recovering', 'queued', 'created', 'paused', 'waiting', 'waiting_input', 'completed', 'failed', 'blocked', 'cancelled', 'cancelling')


def now(days=0, minutes=0):
    return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days, minutes=minutes)).isoformat(timespec='seconds')


def job(number, title=None, execution='completed', project='D:\\work\\alpha', days=0, needs_owner=False):
    return {'id': f'TASK-{number:04d}', 'project_id': f'p{len(project)}', 'project': project, 'title': title or f'Việc số {number:02d}',
            'key': f'job-{number}', 'execution': execution, 'needs_owner': needs_owner, 'created_at': now(days, number), 'updated_at': now(days, number)}


class TestTrangCV(Fixture):
    # ---- helpers -----------------------------------------------------------------------------------------------------------------------

    def script(self, expression, extra=''):
        self.assertIsNotNone(page.node(), 'Node is needed to run the page script')
        return page.run(expression, extra=extra)

    def headline(self, workers, fallback=None, execution='running'):
        """chainOutcome of a chain that only holds the dispatch of each (worker, attempt status)."""
        events = [{'kind': 'dispatch', 'actor': 'Claude', 'to': who, 'attempt_status': status} for who, status in workers]
        chain = {'events': events, 'latest_status': 'recorded', 'latest_verdict': None, 'lead_ack': False, 'commit': None}
        return self.script("chainOutcome(CHAIN, %s, {execution:%s})" % (json.dumps(fallback or {'headline': 'x', 'tone': 'neutral'}), json.dumps(execution)),
                           extra='var CHAIN=%s;' % json.dumps(chain))

    def jobs_script(self, jobs, expression):
        return self.script(expression, extra="var box={hidden:false,innerHTML:''};$=function(s){return s==='#activityjobs'?box:{value:''}};"
                                             "last={untracked:{other_tasks:%s}};" % json.dumps(jobs))

    def summary(self, verdict, findings=''):
        code = display_outcome(verdict, findings)
        return summarize([edit(1, 'a'), review(4, 3, 'a', verdict, verdict_code=code)], 'A task', 'paused', {}, '')

    # ---- F1: a failed or unknown worker is named ---------------------------------------------------------------------------------------

    def test_f1_failed_worker_makes_the_headline_attention(self):
        got = self.headline([('Kiro', 'failed'), ('Codex', 'running')])
        self.assertEqual(got['tone'], 'attention', got)
        self.assertEqual(got['headline'], 'Kiro gặp lỗi · Codex đang chạy')
        paused = self.headline([('Kiro', 'failed')], fallback={'headline': 'Worker đang tạm dừng', 'tone': 'neutral'}, execution='paused')
        self.assertEqual((paused['headline'], paused['tone']), ('Kiro gặp lỗi', 'attention'))

    def test_f1_unknown_worker_makes_the_headline_attention(self):
        got = self.headline([('Kiro', 'unknown'), ('Codex', 'running')])
        self.assertEqual(got['tone'], 'attention', got)
        self.assertIn('Kiro chưa rõ kết quả', got['headline'])
        both = self.headline([('Kiro', 'failed'), ('Codex', 'unknown')])
        self.assertEqual(both['headline'], 'Kiro gặp lỗi và Codex chưa rõ kết quả')

    def test_f1_failed_worker_with_the_other_returned_is_attention(self):
        got = self.headline([('Kiro', 'failed'), ('Codex', 'returned')])
        self.assertEqual((got['headline'], got['tone']), ('Kiro gặp lỗi', 'attention'))

    def test_f1_failed_worker_is_named_when_the_job_already_needs_attention(self):
        """Review of c31fa63 (R1): a failed, blocked or unverified job kept its own headline and dropped the worker's name."""
        failed = {'headline': 'Lượt chạy gặp lỗi', 'tone': 'attention'}
        for others in ([], [('Claude', 'running')], [('Claude', 'returned')]):
            for execution in ('failed', 'blocked', 'cancelled', 'cancelling', 'paused', 'waiting_input'):
                with self.subTest(execution=execution, others=others):
                    got = self.headline([('Codex', 'failed'), *others], fallback=failed, execution=execution)
                    self.assertIn('Codex gặp lỗi', got['headline'])
                    self.assertTrue(got['headline'].endswith(' · Lượt chạy gặp lỗi'), got)
                    self.assertEqual(got['tone'], 'attention')
        waiting = self.headline([('Codex', 'unknown')], fallback={'headline': 'Worker đang tạm dừng', 'tone': 'neutral'}, execution='paused')
        self.assertEqual((waiting['headline'], waiting['tone']), ('Codex chưa rõ kết quả', 'attention'))
        quiet = self.headline([('Codex', 'returned')], fallback=failed, execution='failed')
        self.assertEqual(quiet, failed)

    def test_f1_accepted_job_keeps_its_headline(self):
        accepted = {'headline': 'Đã nghiệm thu', 'tone': 'positive'}
        got = self.script("chainOutcome({events:[{kind:'dispatch',to:'Codex',attempt_status:'failed'}],commit:null},%s,{acceptance:'accepted'})"
                          % json.dumps(accepted))
        self.assertEqual(got, accepted)

    # ---- F2 and P3 a -------------------------------------------------------------------------------------------------------------------

    def test_f2_version_is_the_version_of_main(self):
        project = tomllib.loads((ROOT / 'pyproject.toml').read_text(encoding='utf-8'))
        self.assertRegex(project['project']['version'], r'^\d+\.\d+\.\d+\.dev\d+$')     # REL36 D8: a dev build of any line (as A1A2 D1)
        modules = project['tool']['setuptools']['py-modules']
        for name in ('', '_chain', '_diff', '_handoff', '_reviews'):
            self.assertIn('onecrew.v2.tracking_activity' + name, modules)

    def test_a_two_returned_workers_do_not_read_as_just_assigned(self):
        got = self.headline([('Kiro', 'returned'), ('Codex', 'returned')])
        self.assertIn('đã trả kết quả', got['headline'])
        self.assertNotIn('Đã giao việc', got['headline'])
        self.assertEqual(got['tone'], 'neutral')

    # ---- P3 b: the project name when titles are equal ----------------------------------------------------------------------------------

    def test_b_overview_names_the_project_when_two_tasks_share_a_title(self):
        html = tracking_dashboard.worker_tasks_html([job(1, 'Sửa đồng hồ'), job(2, 'Sửa đồng hồ', project='/srv/work/beta')], None)
        self.assertIn('Sửa đồng hồ · alpha', html)
        self.assertIn('Sửa đồng hồ · beta', html)
        self.assertNotIn('srv', html)

    def test_b_job_list_names_the_project_when_two_jobs_share_a_title(self):
        jobs = [job(1, 'Sửa đồng hồ'), job(2, 'Sửa đồng hồ', project='/srv/work/beta'), job(3, 'Việc riêng')]
        html = self.jobs_script(jobs, '(paintJobs(),box.innerHTML)')
        self.assertIn('Sửa đồng hồ · alpha', html)
        self.assertIn('Sửa đồng hồ · beta', html)
        self.assertNotIn('Việc riêng ·', html)
        self.assertNotIn('srv', html)

    def test_b_activity_reports_the_project_name(self):
        task = submit(self.ledger, 'Đọc đồng hồ', 'job')
        got = activity(self.ledger.state_root, task['id'], project_id=self.ledger.project_id)
        self.assertIn('project_name', got)
        self.assertEqual(got['project_name'], Path(os.path.normcase(str(self.ledger.project))).name)

    def test_b_detail_page_shows_the_project_name(self):
        detail = {'task_id': 'TASK-1', 'title': 'Việc', 'project_name': 'kho-ten-rieng', 'execution': 'running', 'items': [], 'handoff': {}}
        html = self.script('(renderJobActivity(%s),box.innerHTML)' % json.dumps(detail), extra="var box={innerHTML:''};$=function(){return box};")
        self.assertIn('kho-ten-rieng', html)

    def test_b_unique_titles_get_no_project_name(self):
        html = tracking_dashboard.worker_tasks_html([job(1, 'Việc một'), job(2, 'Việc hai', project='/srv/work/beta')], None)
        self.assertIn('Việc một', html)
        self.assertNotIn('alpha', html)
        self.assertNotIn('beta</span>', html)

    # ---- P3 c: adverse conclusions are adverse ------------------------------------------------------------------------------------------

    def test_c_lone_changes_requested_is_a_failed_review(self):
        self.assertEqual(display_outcome('CHANGES REQUESTED', ''), 'FAIL')
        self.assertEqual(display_outcome('Changes requested.', ''), 'FAIL')

    def test_c_pass_with_final_verdict_fail_is_a_failed_review(self):
        self.assertEqual(display_outcome('PASS — unit tests passed', 'Final verdict: FAIL'), 'FAIL')
        self.assertNotEqual(display_outcome('PASS — unit tests passed', 'Final verdict: FAIL was withdrawn'), 'PASS')

    def test_c_adverse_review_headline_is_attention(self):
        for words in (('CHANGES REQUESTED', ''), ('PASS — unit tests passed', 'Final verdict: FAIL')):
            with self.subTest(words=words):
                got = self.summary(*words)
                self.assertEqual(got['tone'], 'attention', got)
                self.assertIn('chưa đạt', got['headline'])

    def test_c_unclear_and_clear_reviews_keep_their_result(self):
        self.assertIsNone(display_outcome('unit tests passed', 'Review is still pending'))
        self.assertIsNone(display_outcome('PASS — unit tests passed', 'Review is still pending'))
        self.assertEqual(display_outcome('PASS', ''), 'PASS')
        self.assertEqual(display_outcome('FAIL', ''), 'FAIL')
        self.assertNotEqual(display_outcome('No changes requested', ''), 'FAIL')

    # ---- P3 d: every job status has a chip ----------------------------------------------------------------------------------------------

    def test_d_stopped_failed_and_waiting_jobs_belong_to_a_chip(self):
        wanted = {'failed': 'need', 'blocked': 'need', 'paused': 'doing', 'waiting': 'doing', 'cancelled': 'done', 'cancelling': 'done'}
        got = self.script('%s.map(function(s){return jobGroup({execution:s})})' % json.dumps(list(wanted)))
        for status, group in zip(wanted, got):
            with self.subTest(status=status):
                self.assertEqual(group, wanted[status])

    def test_d_chip_counts_add_up_to_all(self):
        jobs = [job(i, execution=status) for i, status in enumerate(STATUSES + ('chua-biet',))]
        counts = self.jobs_script(jobs, 'groupCounts()')
        self.assertEqual(counts['all'], len(jobs))
        self.assertEqual(sum(counts[k] for k in ('need', 'doing', 'check', 'todo', 'done')), counts['all'], counts)

    def test_d_known_job_groups_do_not_change(self):
        rows = [{'execution': 'running'}, {'execution': 'queued'}, {'execution': 'created'}, {'execution': 'completed'},
                {'execution': 'paused', 'acceptance': 'accepted'}, {'execution': 'completed', 'needs_owner': True}]
        self.assertEqual(self.script('%s.map(jobGroup)' % json.dumps(rows)), ['doing', 'todo', 'todo', 'done', 'done', 'need'])

    # ---- P3 e: the overview is bounded --------------------------------------------------------------------------------------------------

    def test_e_overview_limits_the_worker_rows(self):
        html = tracking_dashboard.worker_tasks_html([job(i) for i in range(1, 13)], None)
        self.assertEqual(html.count('task_id='), 8)
        self.assertIn('4 việc khác', html)
        late = tracking_dashboard.worker_tasks_html([job(i) for i in range(1, 12)] + [job(40, 'Đang chạy cũ', 'running', days=3),
                                                                                    job(41, 'Cần chủ cũ', needs_owner=True, days=3)], None)
        for title in ('Đang chạy cũ', 'Cần chủ cũ', 'Việc số 01'):
            self.assertIn(title, late)

    def test_e_overview_leaves_out_old_finished_jobs(self):
        jobs = [job(1, 'Xong đã lâu', days=30), job(2, 'Hủy đã lâu', 'cancelled', days=30), job(3, 'Chạy đã lâu', 'running', days=30),
                job(4, 'Chờ chủ đã lâu', days=30, needs_owner=True), job(5, 'Xong gần đây', days=2), job(6, 'Lỗi đã lâu', 'failed', days=30)]
        html = tracking_dashboard.worker_tasks_html(jobs, None)
        self.assertNotIn('Xong đã lâu', html)
        self.assertNotIn('Hủy đã lâu', html)
        for title in ('Chạy đã lâu', 'Chờ chủ đã lâu', 'Xong gần đây', 'Lỗi đã lâu'):
            self.assertIn(title, html)

    def test_e_a_few_recent_jobs_are_all_listed(self):
        html = tracking_dashboard.worker_tasks_html([job(i) for i in range(1, 4)], None)
        self.assertEqual(html.count('task_id='), 3)
        self.assertNotIn('việc khác', html)

    def test_e_owner_request_count_ignores_the_row_limit(self):
        stamp = now()
        for number in range(10):
            task = submit(self.ledger, f'Câu hỏi {number}', f'ask-{number}')
            with self.ledger.transaction(write=True) as db:
                db.execute("INSERT INTO requests VALUES(?,?,?,'hash','rev',null,1,?,'pending',null,?,?)",
                           (f'q{number}', task['id'], f'q{number}', json.dumps({'question': 'Chọn gì?'}), stamp, stamp))
        html = tracking_dashboard.page(self.ledger.state_root, self.ledger.project_id, comparison=False).decode()
        self.assertIn('data-attn="need" data-count="10"', html)

    # ---- P3 f: the command line ----------------------------------------------------------------------------------------------------------

    def cli_text(self):
        task = submit(self.ledger, 'Việc ngoài plan', 'khoa-viec')
        value = tracking.overview(self.ledger.state_root, project_id=self.ledger.project_id, comparison=False)
        return task, value, tracking.render_overview(value)

    def test_f_cli_line_has_no_web_only_sentence(self):
        _, value, text = self.cli_text()
        self.assertNotIn('Mở Hoạt động', text)
        self.assertIn('Mở Hoạt động', value['untracked']['other_tasks'][0]['note'])          # the page keeps the sentence in its data

    def test_f_cli_line_keeps_task_key_and_phase(self):
        task, value, text = self.cli_text()
        row = value['untracked']['other_tasks'][0]
        self.assertIn(f"task {task['id'][:12]} ({row['key']}) phase {row['phase']}", text)

    # ---- what the review found right ----------------------------------------------------------------------------------------------------

    def test_pr_failed_review_beside_a_passed_one_is_not_passed(self):
        items = [edit(1, 'a', 'a.py'), edit(2, 'b', 'b.py'), review(4, 3, 'a', 'FAIL', path='a.py'), review(6, 5, 'b', path='b.py')]
        got = summarize(items, 'A task', 'paused', {}, '')
        self.assertEqual((got['headline'], got['tone']), ('Codex đánh giá bản sửa chưa đạt', 'attention'))

    def test_pr_running_workers_headline_stays(self):
        self.assertEqual(self.headline([('Kiro', 'running'), ('Codex', 'running')])['headline'], 'Kiro và Codex đang chạy')
        self.assertEqual(self.headline([('Kiro', 'returned'), ('Codex', 'running')])['headline'], 'Codex đang chạy')

    def test_pr_qa_pass_with_lead_receipt_headline_stays(self):
        chain = {'events': [{'kind': 'lead'}], 'latest_status': 'recorded', 'latest_verdict': 'PASS', 'lead_ack': True, 'commit': 'abc'}
        got = self.script("chainOutcome(CHAIN, {headline:'x',tone:'neutral'}, {execution:'completed'})", extra='var CHAIN=%s;' % json.dumps(chain))
        self.assertEqual((got['headline'], got['tone']), ('QA đã kiểm đạt · Lead đã nhận', 'positive'))


if __name__ == '__main__':
    unittest.main()
