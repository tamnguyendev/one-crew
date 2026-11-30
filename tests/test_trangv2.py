"""TRANGV2: the contract detail page shows what the v2 engine recorded (files of a node output with before/after SHA and a bounded diff, the
version each check looked at, the root budget, the granted/observed model), and a worker job's page has "Xem sâu".

Real temporary ledgers, Git and engine roots (tests.test_wf_candidate_handoff / _reviewer). Workers and the reviewer are fake; no provider.
A case of new behaviour fails BY ASSERTION on the base, so a new key is asserted present before it is read.
"""
import json
import os
import re
import sqlite3
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from unittest import mock

from onecrew import budget_core
from onecrew.common_verification import CandidateChecker
from onecrew.control import Control, migrate
from onecrew.ledger import canonical
from onecrew.snapshots import Snapshots
from onecrew.task_intake import submit
from onecrew.v2 import contract as contracts, engine as engine_mod, internal_plan, plan as plans, tracking, tracking_work
from onecrew.v2.verifiers import reviewer
from tests import dev31_page_js as page
from tests.test_v2_l1 import Fixture, milestone, plan_json
from tests.test_v2_reviewer import answer, reviewer_milestone, row
from tests.test_wf_candidate_reviewer import CRITERIA, CandidateReviewerFixture
from tests.test_wf_engine import node

VI = re.compile('[àáảãạăắằẳẵặâấầẩẫậđèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵ]')


class TestTrangV2(CandidateReviewerFixture):
    owned = ['a.txt']
    extra = {}
    with_reviewer = False

    def setUp(self):
        self.build()

    def build(self):
        Fixture.setUp(self)
        self.engine, self.ip = engine_mod, internal_plan
        self.engine_caps = ['namespaced-storage', 'root-budget', 'internal-plan', 'sequential-engine']
        check = [sys.executable, '-c', 'from pathlib import Path; print("candidate tested")']
        selected = [milestone('M1', argv=check)]
        if self.with_reviewer:                              # the reviewer is a fixture function (no provider); its producer must be known
            selected.append(dict(reviewer_milestone(criteria=CRITERIA), id='M2'))
        self.check_ids = [m['id'] for m in selected]
        value = plan_json(milestones=selected, scope={'owned': list(self.owned)}, authority={
            'edit': True, 'commands': True, 'apply_to_project': True, 'unconfined_commands': True,
            'self_decide': ['Q1', 'Q2', 'Q3', 'Q4', 'Q5', 'Q9', 'Q12']}, **self.extra)
        plans.propose(self.ledger, 'P1', value, 'codex', workflow=True, capabilities=self.engine_caps)
        plans.approve(self.ledger, 'P1', 'owner', 'fixture approved command and apply')
        os.environ['ONECREW_ACTOR'] = 'codex'
        self.store = Snapshots(self.ledger.state_root)
        migrate(self.ledger)
        self.control = Control(self.ledger)
        self.production_checker = CandidateChecker(self.ledger, 'P1')
        self.after = {'a.txt': b'candidate\n'}

    def rebuild(self, owned=None, extra=None, with_reviewer=False):
        self.owned = owned or type(self).owned
        self.extra = extra or {}
        self.with_reviewer = with_reviewer
        self.build()

    # ---- helpers ------------------------------------------------------------------------------------------------------------------------
    def nodes(self, goal=None):
        paths = list(self.owned)
        first = node('C', write=paths)
        first['read'] = paths
        if goal: first['goal'] = goal
        nodes = [first, node('I', ['C'], integration=True, write=())]
        for item in nodes:
            item['checks'] = [{'id': c, 'spec': 'The exact approved root command ' + c} for c in self.check_ids]
        return nodes

    def execute(self, ledger, control, task, item, attempt):
        control.launched(attempt['id'], attempt['generation'], {'fixture': True})
        paths = list(self.owned)
        base = self.store.capture(self.root, paths)
        artifact = self.store.overlay(base, self.after, paths)
        receipt = self.store.blob(canonical({'kind': 'fixture-producer', 'artifact': artifact}).encode())
        control.finish(attempt['id'], attempt['generation'], {'artifact': artifact})
        return {'artifact': artifact, 'receipt': receipt}

    def disk(self, name, data):
        (self.root / name).write_bytes(data)

    def run_step(self):
        return self.step(self.execute)

    def verify_c(self):
        with mock.patch.object(reviewer, 'call', side_effect=lambda *a, **k: (answer(row('R1')), {}, None, False, b'fixture')):
            return self.engine.verify(self.ledger, 'P1', 'C', self.production_checker)

    def work(self, **kw):
        return tracking.detail(self.ledger.state_root, 'plan-ns:P1', **kw)['work']

    def node_outputs(self, work):
        return [o for o in work['outputs'] if o['node'] == 'C' and o['source']['kind'] == 'node.produced']

    def payloads(self, kind):
        return [p for k, p in self.events('P1') if k == kind and p.get('node') == 'C']

    def files_of(self, output):
        self.assertIn('files', output)
        return {f['path']: f for f in output['files']}

    def manifest_working(self, key, path):
        return self.store.load(key)['files'][path]['working']

    def full_run(self):
        """editor, review, integration: one metered call each (the integration reuses nothing it must call a provider for)."""
        self.produce()
        self.verify_c()
        def factory(control, provider):
            class Worker:
                def capability(self): return {'provider': provider, 'mode': 'fixture-tools-disabled'}
                def run(self, attempt, prompt, schema, profile):
                    control.launched(attempt['id'], attempt['generation'], {'fixture': True})
                    control.finish(attempt['id'], attempt['generation'], {'exit_code': 0})
                def result(self, attempt):
                    return {'summary': 'integration report', 'evidence': []}, []
            return Worker()
        from onecrew import cli
        import contextlib
        import io
        with mock.patch('onecrew.artifact_provider_core.make_worker', side_effect=factory):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = cli.main(['--project', str(self.root), '--state-root', str(self.ledger.state_root), 'engine', 'step', 'plan-ns:P1'])
            self.assertEqual(code, 0, out.getvalue())

    def script(self, expression, extra):
        self.assertIsNotNone(page.node(), 'Node is needed to run the page script')
        return page.run(expression, extra)

    def english_script(self, html, expression, extra):
        self.assertIsNotNone(page.node(), 'Node is needed to run the page script')
        body = html[html.index('<script>') + 8:html.rindex('</script>')].replace('@@INTERVAL@@', '2000').replace('(function(){', '', 1)
        body = body[:body.rindex('})();')]
        result = subprocess.run([page.node(), '-'], input=page.STUB + body + extra + '\nconsole.log(JSON.stringify(' + expression + '));',
                                text=True, encoding='utf-8', capture_output=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])
        return json.loads(result.stdout.strip().splitlines()[-1])

    def render(self, work_detail):
        return self.script('workResults(D,D.work)', 'var D=' + json.dumps(work_detail) + ';')

    def get(self, server, path):
        with urllib.request.urlopen(server.url.rstrip('/') + path, timeout=60) as response:
            return response.status, response.read().decode('utf-8')

    def job_page(self, answer_value):
        stub = ("var box={hidden:false,innerHTML:'',value:'',options:[],style:{},setAttribute:function(){},querySelector:function(){return box}};"
                "$=function(){return box};var REPORT=%s;selected={job:true,plan:REPORT.task_id,project:REPORT.project_id,so:''};" % json.dumps(answer_value))
        return self.script('(renderJobActivity(REPORT),box.innerHTML)', stub)

    # ---- I1, I2: files -------------------------------------------------------------------------------------------------------------------
    def test_files_before_after_sha(self):
        self.disk('a.txt', b'base\n')
        self.revise(self.nodes())
        self.run_step()
        row_ = self.files_of(self.node_outputs(self.work())[0])['a.txt']
        started, produced = self.payloads('node.started')[0], self.payloads('node.produced')[0]
        self.assertEqual(row_['sha_truoc'], self.manifest_working(started['source'], 'a.txt'))
        self.assertEqual(row_['sha_sau'], self.manifest_working(produced['artifact'], 'a.txt'))
        self.assertEqual(row_['kind'], 'changed')
        self.assertIn('-base', row_['diff'])
        self.assertIn('+candidate', row_['diff'])
        self.assertFalse(row_['cat'])

    def test_before_sha_of_the_same_attempt(self):
        self.disk('a.txt', b'base-one\n')
        self.revise(self.nodes())
        self.run_step()
        self.disk('a.txt', b'base-two\n')
        self.revise(self.nodes('Produce evidence for O1 again'))
        self.run_step()
        outputs = self.node_outputs(self.work())
        self.assertEqual(len(outputs), 2)
        rows = [self.files_of(o)['a.txt'] for o in outputs]
        started = self.payloads('node.started')
        self.assertEqual([r['sha_truoc'] for r in rows], [self.manifest_working(p['source'], 'a.txt') for p in started])
        self.assertNotEqual(rows[0]['sha_truoc'], rows[1]['sha_truoc'])
        self.assertIn('-base-one', rows[0]['diff'])
        self.assertIn('-base-two', rows[1]['diff'])
        self.disk('a.txt', b'changed after the run\n')
        again = [self.files_of(o)['a.txt'] for o in self.node_outputs(self.work())]
        self.assertEqual(again, rows)

    def test_no_snapshot_says_absent(self):
        self.disk('a.txt', b'base\n')
        self.revise(self.nodes())
        with mock.patch.object(engine_mod, '_source_capture', return_value=(None, 'fixture: no capture')):
            self.run_step()
        value = self.work()
        row_ = self.files_of(self.node_outputs(value)[0])['a.txt']
        self.assertIsNone(row_['sha_truoc'])
        self.assertEqual(row_['note'], 'không có bản gốc')
        self.assertEqual(row_['diff'], [])
        self.assertTrue(value['solution'] and value['actors'])

    def test_no_snapshot_says_absent_when_the_blob_is_gone(self):
        self.disk('a.txt', b'base\n')
        self.revise(self.nodes())
        self.run_step()
        before = self.manifest_working(self.payloads('node.started')[0]['source'], 'a.txt')
        (self.ledger.state_root / 'snapshots' / 'blobs' / before).unlink()
        value = self.work()
        row_ = self.files_of(self.node_outputs(value)[0])['a.txt']
        self.assertIsNone(row_['sha_truoc'])
        self.assertEqual(row_['note'], 'không còn bản gốc')
        self.assertTrue(value['solution'])

    def test_long_diff_cut_and_binary(self):
        self.rebuild(owned=['a.txt', 'b.bin', 'c.txt', 'd.txt'])
        self.disk('a.txt', ''.join(f'old {i}\n' for i in range(500)).encode())
        self.disk('b.bin', b'\x00\x01\x02')
        self.disk('d.txt', b'goes away\n')
        self.after = {'a.txt': ''.join(f'new {i}\n' for i in range(500)).encode(), 'b.bin': b'\xff\xfe\x00\x03\x04',
                      'c.txt': b'brand new\n', 'd.txt': None}
        self.revise(self.nodes())
        self.run_step()
        files = self.files_of(self.node_outputs(self.work())[0])
        long = files['a.txt']
        self.assertTrue(long['cat'])
        self.assertLessEqual(len(long['diff']), 200)
        self.assertIn('đã cắt', long['note'])
        binary = files['b.bin']
        self.assertEqual((binary['diff'], binary['binary'], binary['size_truoc'], binary['size_sau']), ([], True, 3, 5))
        self.assertTrue(binary['sha_truoc'] and binary['sha_sau'])
        self.assertEqual(files['c.txt']['kind'], 'added')
        self.assertIsNone(files['c.txt']['sha_truoc'])
        self.assertEqual(files['d.txt']['kind'], 'removed')
        self.assertIsNone(files['d.txt']['sha_sau'])

    # ---- I3: checks bound to the version -----------------------------------------------------------------------------------------------
    def test_review_bound_to_sha(self):
        self.revise(self.nodes())
        self.run_step()
        self.verify_c()
        self.revise(self.nodes('Produce evidence for O1 again'))
        self.after = {'a.txt': b'candidate two\n'}
        self.run_step()
        value = self.work()
        runs = [r for r in value['checks']['runs'] if r['node'] == 'C']
        self.assertEqual(len(runs), 1)
        self.assertIn('ban_truoc', runs[0])
        old, new_output = self.node_outputs(value)
        self.assertTrue(runs[0]['ban_truoc'])
        self.assertEqual(runs[0]['ban_truoc_chu'], 'bản trước')
        self.assertEqual(runs[0]['sha_kiem'], old['artifact'])
        self.assertTrue(runs[0]['cay_kiem'])
        self.assertNotIn(runs[0]['id'], new_output['verification'])
        self.assertEqual(new_output['level'], 'produced')
        self.verify_c()
        value = self.work()
        latest = [r for r in value['checks']['runs'] if r['node'] == 'C'][-1]
        current = self.node_outputs(value)[-1]
        self.assertFalse(latest['ban_truoc'])
        self.assertEqual(latest['sha_kiem'], current['artifact'])
        self.assertEqual(self.files_of(current)['a.txt']['sha_sau'], self.manifest_working(latest['sha_kiem'], 'a.txt'))

    def checked_page(self):
        detail = tracking.detail(self.ledger.state_root, 'plan-ns:P1')
        run = [r for r in detail['work']['checks']['runs'] if r['node'] == 'C'][-1]
        self.assertIn('ban_truoc', run)
        self.assertEqual(run['status'], 'pass')
        return detail['work'], run, self.render(detail)

    def current_then_next_generation(self, after):
        """Same candidate and generation: pass colour, no mark. After a new generation producing `after`: mark, no pass colour."""
        self.revise(self.nodes())
        self.run_step()
        self.verify_c()
        _, run, html = self.checked_page()
        self.assertFalse(run['ban_truoc'])
        self.assertIn('work-row wpass', html)
        self.assertNotIn('data-ban-truoc', html)
        self.revise(self.nodes('Produce evidence for O1 again'))
        self.after = {'a.txt': after}
        self.run_step()
        work, run, html = self.checked_page()
        self.assertTrue(run['ban_truoc'])
        self.assertIn('data-ban-truoc="1"', html)
        self.assertNotIn('work-row wpass', html)
        return [o for o in work['outputs'] if o['node'] == 'C' and o['source']['kind'] == 'node.produced']

    def test_check_of_an_old_candidate_has_no_pass_colour(self):
        old, new = self.current_then_next_generation(b'candidate two\n')
        self.assertNotEqual(old['artifact'], new['artifact'])

    def test_check_of_an_old_generation_has_no_pass_colour(self):
        old, new = self.current_then_next_generation(b'candidate\n')
        self.assertEqual(old['artifact'], new['artifact'])                    # same bytes: only the generation differs
        self.assertNotEqual(old['generation'], new['generation'])

    def test_check_without_a_checked_candidate_is_marked(self):
        self.revise(self.nodes())
        self.run_step()
        self.verify_c()
        (self.ledger.state_root / 'snapshots' / 'blobs' / self.payloads('node.verification')[0]['receipt']).unlink()
        detail = tracking.detail(self.ledger.state_root, 'plan-ns:P1')
        run = [r for r in detail['work']['checks']['runs'] if r['node'] == 'C'][-1]
        self.assertIn('ban_truoc', run)
        self.assertIsNone(run['sha_kiem'])
        self.assertTrue(run['ban_truoc'])
        self.assertEqual(run['ban_truoc_chu'], 'chưa chứng nhận / bản trước')
        html = self.render(detail)
        self.assertIn('data-ban-truoc="1"', html)
        self.assertIn('chưa chứng nhận / bản trước', html)
        self.assertNotIn('work-row wpass', html)

    # ---- I4, I5: budget -----------------------------------------------------------------------------------------------------------------
    def test_budget_box_matches_group(self):
        self.rebuild(with_reviewer=True)
        self.full_run()
        value = self.work()
        self.assertIn('budget', value)
        box = value['budget']
        with self.ledger.transaction() as conn:
            root = plans.anchor_events(self.ledger, conn, 'P1')['task_id']
            group = budget_core.group(conn, root)
        for key in ('max_calls', 'used_calls', 'reserved_calls', 'remaining_calls', 'deadline'):
            self.assertEqual(box[key], group[key], key)
        self.assertEqual(sorted(r['vai'] for r in box['rows']), ['ghep', 'nguoi_soat', 'nguoi_sua'])
        self.assertEqual(sum(r['used_calls'] for r in box['rows']), box['used_calls'])

    def test_lead_outside_measurement(self):
        self.revise(self.nodes())
        self.run_step()
        value = self.work()
        self.assertIn('budget', value)
        lead = value['budget']['lead']
        self.assertIn('lead', lead)
        self.assertIn('ngoài phạm vi đo', lead)
        self.assertIsNone(re.search(r'\d', lead))
        self.assertNotIn('lead', [r.get('vai') for r in value['budget']['rows']])

    def test_budget_hides_tasks_of_another_project(self):
        self.revise(self.nodes())
        self.run_step()
        before = self.work()
        self.assertIn('budget', before)
        self.assertTrue(before['budget']['rows'])
        self.assertNotIn('other_note', before['budget'])
        with self.ledger.transaction() as conn:                               # the plan-root group itself keeps one project's tasks only
            shared = budget_core.group(conn, plans.anchor_events(self.ledger, conn, 'P1')['task_id'])
        with self.ledger.transaction(write=True) as conn:                     # temporary ledger: the spending child now belongs elsewhere
            for row_ in before['budget']['rows']:
                conn.execute('UPDATE tasks SET project_id=? WHERE id=?', ('another-project', row_['task']))
        with mock.patch.object(budget_core, 'group', return_value=shared):     # a goal budget may keep members of several projects
            box = self.work()['budget']
        self.assertEqual(box['rows'], [])
        self.assertIn('dự án khác', box['other_note'])
        self.assertEqual(box['used_calls'], before['budget']['used_calls'])

    def test_unreadable_old_definition_claims_no_files(self):
        self.disk('a.txt', b'base\n')
        self.revise(self.nodes())
        self.run_step()
        self.revise(self.nodes('Produce evidence for O1 again'))
        self.run_step()
        first = next(p for k, p in self.events('P1') if k == 'plan.revised')
        (self.ledger.state_root / 'snapshots' / 'blobs' / first['definition']).unlink()
        old, new = self.node_outputs(self.work())
        self.assertIn('files', old)
        self.assertEqual(old['files'], [])
        self.assertIn('không đoán phạm vi ghi', old['files_note'])
        self.assertTrue(self.files_of(new))

    # ---- I6: models ----------------------------------------------------------------------------------------------------------------------
    def test_model_columns_absent(self):
        self.rebuild(with_reviewer=True)
        self.produce()
        self.verify_c()
        actors = self.work()['actors']
        self.assertTrue(actors)
        for actor in actors:
            self.assertIn('duoc_cap', actor)
            self.assertEqual(actor['duoc_cap'], 'chưa có danh sách', actor['role'])
            self.assertEqual(actor['quan_sat'], 'chưa quan sát được', actor['role'])
        self.assertIn('gpt-6.1-sol', [a['model'] for a in actors])          # a pin is there, yet it is not an observation

    def test_model_granted_from_list(self):
        if 'models' not in contracts.FIELDS:
            self.skipTest('chưa có danh sách model ở gốc')
        self.rebuild(extra={'models': {'codex': ['gpt-6.1-sol'], 'claude': ['claude-haiku-5-5']}}, with_reviewer=True)
        self.produce()
        self.verify_c()
        actors = self.work()['actors']
        assigned = [a for a in actors if a['role'] == 'assigned' and a['provider'] == 'codex']
        self.assertEqual(assigned[0]['duoc_cap'], 'gpt-6.1-sol')
        self.assertNotIn('claude-haiku-5-5', assigned[0]['duoc_cap'])

    # ---- I7: the page ---------------------------------------------------------------------------------------------------------------------
    def old_and_new(self):
        self.disk('a.txt', b'base\n')
        self.revise(self.nodes())
        self.run_step()
        self.verify_c()
        self.revise(self.nodes('Produce evidence for O1 again'))
        self.after = {'a.txt': b'candidate\n', }
        self.disk('a.txt', b'base-again\n')
        self.run_step()
        return tracking.detail(self.ledger.state_root, 'plan-ns:P1')

    def test_page_renders_diff_budget_lead_model(self):
        detail = self.old_and_new()
        work = detail['work']
        self.assertIn('budget', work)
        html = self.render(detail)
        row_ = self.files_of(self.node_outputs(work)[-1])['a.txt']
        for part in ('a.txt', row_['sha_truoc'][:12], row_['sha_sau'][:12], '+candidate', 'bản trước', 'Ngân sách gốc',
                     'đã dùng ' + str(work['budget']['used_calls']), 'còn lại ' + str(work['budget']['remaining_calls']),
                     'ngoài phạm vi đo', 'Model chủ cấp', 'Model quan sát', 'chưa có danh sách', 'chưa quan sát được'):
            self.assertIn(part, html, part)

    # ---- I12: English ---------------------------------------------------------------------------------------------------------------------
    def test_en_new_parts_are_english(self):
        self.old_and_new()
        with page.Served(self.ledger.state_root) as server:
            _, listed = self.get(server, '/api/overview?lang=en')
            task = next(t for g in json.loads(listed)['projects'] for t in g['tasks'] if t['plan'] == 'P1')
            _, body = self.get(server, f'/api/task?plan={urllib.parse.quote(task["selector"])}&project_id={task["project_id"]}&lang=en')
            _, html = self.get(server, '/?lang=en')
        detail = json.loads(body)
        work = detail['work']
        self.assertIn('budget', work)
        strings = [work['budget']['lead']] + [str(f['note']) for o in work['outputs'] for f in o.get('files', [])] + [
            a.get('duoc_cap', '') + a.get('quan_sat', '') for a in work['actors']] + [str(r.get('ban_truoc_chu')) for r in work['checks']['runs']]
        self.assertEqual([s for s in strings if VI.search(s.lower())], [])
        rendered = self.english_script(html, 'workResults(D,D.work)', 'var D=' + json.dumps(detail) + ';')
        for part in ('Root budget', 'earlier version', 'outside measurement', 'Model observed', 'Before SHA'):
            self.assertIn(part, rendered, part)
        self.assertEqual(VI.findall(rendered.lower())[:5], [], rendered[:3000])
        deep = self.english_script(html, "jobDeep({contract_link:null})+jobDeep({contract_link:{plan:'P1',selector:'plan-ns:P1',project_id:'x'}})", '')
        self.assertIn('belongs to no contract', deep)
        self.assertIn('lang=en', deep)
        self.assertEqual(VI.findall(deep.lower())[:5], [])

    # ---- I11: the worker job's "Xem sâu" ---------------------------------------------------------------------------------------------------
    def test_worker_job_detail_has_deep_view(self):
        self.revise(self.nodes())
        self.run_step()
        child = self.payloads('node.started')[0]['child']
        with page.Served(self.ledger.state_root) as server:
            _, body = self.get(server, f'/api/activity?task_id={child}')
            value = json.loads(body)
            self.assertIn('contract_link', value)
            self.assertEqual(value['contract_link']['plan'], 'P1')
            html = self.job_page(value)
            self.assertIn('Xem sâu', html)
            for part in ('yêu cầu và phạm vi', 'mốc và lần kiểm', 'bằng chứng', 'thời gian và ai chờ ai', 'phiên đã làm'):
                self.assertIn(part, html)
            found = re.search(r'data-job-contract="1" href="([^"]*)"', html)
            self.assertIsNotNone(found, html)
            href = found.group(1).replace('&amp;', '&')
            self.assertIn('plan=plan-ns%3AP1', href)
            self.assertEqual(self.get(server, '/' + href)[0], 200)
            self.assertEqual(self.get(server, '/api/task' + href)[0], 200)

    def test_worker_job_without_contract_says_so(self):
        job = submit(self.ledger, 'Check the pump log', 'job-alone')
        with page.Served(self.ledger.state_root) as server:
            _, body = self.get(server, f'/api/activity?task_id={job["id"]}')
        value = json.loads(body)
        html = self.job_page(value)
        self.assertNotIn('data-job-contract="1"', html)
        self.assertNotIn('?plan=', html)
        if 'contract_link' in value:                       # the base has no such part at all: nothing to say there, and no link either
            self.assertIsNone(value['contract_link'])
            self.assertIn('không thuộc hợp đồng', html)

    # ---- controls ------------------------------------------------------------------------------------------------------------------------
    def ledger_counts(self):
        db = self.ledger.path
        conn = sqlite3.connect(db.as_uri() + '?mode=ro', uri=True)
        try:
            tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
            return {t: conn.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in tables}, db.stat().st_mtime_ns
        finally:
            conn.close()

    def test_page_read_only(self):
        self.revise(self.nodes())
        self.run_step()
        self.verify_c()
        before = self.ledger_counts()
        refuse = AssertionError('the work part must not start a process or capture the working tree')
        original, seen = tracking_work.project, []
        def guarded(*args, **kwargs):                # the work part of the page: all it reads comes from the ledger and the blob store
            with mock.patch.object(Snapshots, 'capture', side_effect=refuse), mock.patch.object(subprocess, 'run', side_effect=refuse), \
                    mock.patch.object(subprocess, 'Popen', side_effect=refuse):
                seen.append(True)
                return original(*args, **kwargs)
        with mock.patch.object(tracking_work, 'project', side_effect=guarded):
            value = tracking.detail(self.ledger.state_root, 'plan-ns:P1', comparison=False)
        self.assertTrue(seen)
        self.assertTrue(value['work']['outputs'])
        self.assertEqual(self.ledger_counts(), before)

    def test_plain_root_keys_unchanged(self):
        plans.propose(self.ledger, 'PLAIN', plan_json(), 'claude')
        os.environ['ONECREW_ACTOR'] = 'codex'
        plain = tracking.detail(self.ledger.state_root, 'PLAIN')['work']
        self.assertNotIn('budget', plain)
        self.assertEqual(plain['outputs'], [])
        self.assertEqual(plain['actors'], [])
        self.revise(self.nodes())
        empty = self.work()
        self.assertEqual([o for o in empty['outputs'] if o.get('files')], [])
        for key in ('schema_version', 'solution', 'nodes', 'changes', 'outputs', 'checks', 'findings', 'finding_register', 'repairs',
                    'actors', 'limitations', 'history_complete', 'read_only'):
            self.assertIn(key, empty)
        assigned = [a for a in empty['actors'] if a['role'] == 'assigned']
        self.assertEqual([(a['node'], a['provider'], a['model'], a['status']) for a in assigned],
                         [('C', None, None, 'unknown'), ('I', None, None, 'unknown')])
