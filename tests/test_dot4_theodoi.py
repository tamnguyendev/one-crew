"""Release 50: the background page takes a fixed port without asking, and one command that accepts several plans starts no token look per plan.
Nothing real is registered or called: schtasks, the port probe and the look itself are replaced. Where numbers are read, a throw-away ledger holds
the task rows and the token rows; no plan is approved or accepted."""
import ast
import contextlib
import http.client
import io
import json
import os
import shlex
import shutil
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.sax.saxutils import unescape

from onecrew.ledger import Ledger
from onecrew.v2 import adapters, cli as router, cost_report, namespaces, plan as plans, session_observe, tracking_web

try:
    from onecrew.v2 import cost_review, tracking_cost, tracking_service
except ImportError:                      # the base has no such modules: every case is red by assertion
    cost_review = tracking_cost = tracking_service = None

PACKAGE = Path(router.__file__).resolve().parent


class Base(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(tracking_service, 'onecrew.v2.tracking_service is missing')
        temp = tempfile.TemporaryDirectory(prefix='dot4 '); self.addCleanup(temp.cleanup)
        self.base = Path(os.path.realpath(temp.name)); (self.base / 'project').mkdir(); self.state = self.base / 'state'; self.state.mkdir()


class Port(Base):
    def on(self, *words, taken=False, ours=False):
        calls, out = [], io.StringIO()
        def fake(*args):
            calls.append(args); return 0, 'ok'
        health = {'server': 'OneCrewTrack/x'} if ours else None
        with patch.object(tracking_service, '_schtasks', fake), patch.object(tracking_web, '_port_taken', lambda host, port: taken), \
                patch.object(tracking_web, 'identity', lambda url, *a, **k: health), patch.object(tracking_web, '_same_root', lambda got, root: bool(got)), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = router.main(['--project', str(self.base / 'project'), '--state-root', str(self.state), 'track', 'service', *words])
        return code, out.getvalue(), [c[0] for c in calls]

    def saved(self):
        path = self.state / 'tracking.json'
        return json.loads(path.read_text(encoding='utf-8')) if path.exists() else None

    def test_on_without_a_port_takes_the_default_one_and_keeps_it(self):
        code, out, calls = self.on('on')
        self.assertEqual((code, calls), (0, ['/Create', '/Run']), out)
        self.assertEqual(self.saved(), {'port': 8746}); self.assertIn('http://127.0.0.1:8746/', out)

    def test_the_port_of_the_owner_wins_over_the_default(self):
        (self.state / 'tracking.json').write_text('{"port": 9001}', encoding='utf-8')
        code, out, _ = self.on('on')
        self.assertEqual((code, self.saved()), (0, {'port': 9001}), out)
        code, out, _ = self.on('on', '--port', '9002')
        self.assertEqual((code, self.saved()), (0, {'port': 9002}), out)

    def test_a_busy_port_says_how_to_change_it_and_writes_nothing(self):
        code, out, calls = self.on('on', taken=True)
        self.assertEqual((code, calls, self.saved()), (2, [], None), out)
        self.assertIn('8746', out); self.assertIn('track service on --port', out)

    def test_the_page_of_this_ledger_on_the_port_is_not_busy(self):
        code, out, calls = self.on('on', taken=True, ours=True)
        self.assertEqual((code, calls), (0, ['/Create', '/Run']), out)

    def test_the_task_serves_once_a_page_opened_by_hand_lets_the_port_go(self):
        # that page reads the same ledger, so `on` accepts the port; a task that returned here would leave nothing behind when it is closed
        xml = tracking_service.task_xml(Path('R'), self.state, 8746, user='T\\U')
        words = [w.strip('"') for w in shlex.split(unescape(xml.split('<Arguments>')[1].split('</Arguments>')[0]), posix=False)]
        words = words[words.index('onecrew.console') + 1:]
        held, at_serve = [True, True, False], []
        with patch.object(tracking_web, '_port_taken', lambda host, port: held.pop(0) if held else False), patch('time.sleep', lambda s: None), \
                patch.object(tracking_web, 'serve', lambda *a, **k: at_serve.append(list(held)) or 0):
            code = router.main(['--project', str(self.base / 'project'), *words])
        self.assertEqual((code, at_serve), (0, [[]]))          # served only after the port was free


class Look(Base):
    """One command that accepts several plans."""
    def setUp(self):
        super().setUp()
        self.ledger = type('L', (), {'state_root': self.state, 'project': self.base / 'project', 'project_id': 'p'})()
        self.looked = []
        view = lambda state_root, plan=None, project=None: {'tasks': [{'plan': 'A', 'tokens': {'total': 1}}, {'plan': 'B', 'tokens': {'total': 2}},
                                                                      {'plan': 'C', 'tokens': None, 'note': 'x'}]}
        for patcher in (patch.object(tracking_cost, 'view', view),
                        patch.object(cost_review, 'run', lambda ledger, plan, **k: self.looked.append(plan) or {'status': 'done', 'lessons': 0})):
            patcher.start(); self.addCleanup(patcher.stop)

    def test_one_acceptance_looks_as_before(self):
        with contextlib.redirect_stderr(io.StringIO()): cost_review.after_accept(self.ledger, 'A')
        self.assertEqual(self.looked, ['A'])

    def test_several_acceptances_in_one_command_look_at_none_and_say_how_to_look_later(self):
        once = getattr(cost_review, 'once', None)
        if once is None: self.fail('one command cannot hold the looks back: each plan would be looked at in turn')
        said = io.StringIO()
        with contextlib.redirect_stderr(said):
            with once():
                with once():                                  # the batch page inside the release acceptance
                    cost_review.after_accept(self.ledger, 'A')
                cost_review.after_accept(self.ledger, 'B'); cost_review.after_accept(self.ledger, 'C')
                self.assertEqual(said.getvalue(), '')
        self.assertEqual(self.looked, [])
        lines = said.getvalue().strip().split('\n')
        self.assertEqual(len(lines), 1, lines)
        self.assertIn('A, B', lines[0]); self.assertNotIn('C,', lines[0]); self.assertIn('track review', lines[0])
        with contextlib.redirect_stderr(io.StringIO()): cost_review.after_accept(self.ledger, 'A')     # the hold ends with the command
        self.assertEqual(self.looked, ['A'])

    def test_an_acceptance_under_the_prefixed_name_looks_and_is_named_too(self):
        with contextlib.redirect_stderr(io.StringIO()): cost_review.after_accept(self.ledger, 'plan-ns:A')
        self.assertEqual(self.looked, ['A'])
        said = io.StringIO()
        with contextlib.redirect_stderr(said), cost_review.once():
            cost_review.after_accept(self.ledger, 'plan-ns:B')
        self.assertIn('Chưa xem chi phí token của: B.', said.getvalue())

    def test_the_named_command_looks_at_one_plan(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try: code = router.main(['--project', str(self.base / 'project'), '--state-root', str(self.state), 'track', 'review', 'A'])
            except SystemExit as error: code = error.code
        self.assertEqual((code, self.looked), (0, ['A']), out.getvalue())

    def test_both_commands_that_accept_several_plans_hold_the_look(self):
        """Their owner verbs cannot run here; what is checked is that every accept() in them stands inside `with cost_review.once()`."""
        for name, function in (('release.py', 'accept_release'), ('plan.py', 'batch_confirm')):
            tree = ast.parse((PACKAGE / name).read_text(encoding='utf-8'))
            node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == function)
            held = [w for w in ast.walk(node) if isinstance(w, ast.With) and 'cost_review.once()' in ast.unparse(w.items[0])]
            self.assertTrue(held, f'{function} holds no look back')
            inside = ' '.join(ast.unparse(w) for w in held)
            self.assertIn('run_steps(' if function == 'accept_release' else 'accept(', inside, function)


SONNET, OPUS = 'claude-sonnet-5-5', 'claude-opus-5-5'
# the costs script of the page in a document of a few objects: what it draws, one line per row
DOM = r'''
const made=(tag)=>({tag,children:[],textContent:'',appendChild(c){this.children.push(c);return c},createCaption(){return this.appendChild(made('caption'))},
  insertRow(){return this.appendChild(made('tr'))}});
const body=made('body'); let ready;
global.document={body,createElement:made,addEventListener:(n,f)=>{ready=f}};
global.setInterval=()=>0;
global.fetch=async()=>({json:async()=>JSON.parse(process.argv[1])});
eval(require('fs').readFileSync(0,'utf8')); ready();
setTimeout(()=>{const [t,...after]=body.children[0].children;
  console.log([...t.children.map(r=>r.tag==='caption'?r.textContent:r.children.map(c=>c.textContent).join('|')),...after.map(a=>a.tag+':'+a.textContent)].join('\n'))},20);
'''


class Numbers(Base):
    def setUp(self):
        super().setUp()
        root = self.base / 'project'
        subprocess.run(['git', 'init', '-q', str(root)], check=True, capture_output=True)
        self.ledger = Ledger(root, self.state)

    def task(self, name):
        with self.ledger.transaction(write=True) as conn:
            conn.execute("INSERT INTO tasks VALUES(?, ?, ?, ?, 'r', '{}', '2026-01-01', '2036-01-01')",
                         (name, self.ledger.project_id, self.ledger.project_path, namespaces.NAMESPACED + name))

    def usage(self, name, session, model, tin):
        tokens = None if tin is None else {'input': tin, 'output': 0, 'cache_write': 0, 'cache_read': 0}
        with self.ledger.transaction(write=True) as conn:
            plans.emit(self.ledger, conn, name, 'hook.usage', {'session': session, 'model': model, 'unit': 'tokens', 'tokens': tokens})

    def two_tasks_one_session(self):
        for name in ('PA', 'PB'): self.task(name)
        self.usage('PA', 's1', SONNET, 500_000); self.usage('PB', 's1', SONNET, 1_000_000)
        self.usage('PA', 's2', OPUS, 500_000); self.usage('PA', 's2', None, None)        # its log has grown past what is read

    def served(self):
        server = tracking_web.make_server(self.state, port=0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (server.shutdown(), server.server_close()))
        return server.server_address[1]

    def test_a_session_of_two_tasks_is_given_to_neither(self):
        self.two_tasks_one_session()
        got = tracking_cost.view(self.state)
        self.assertEqual([(t['plan'], t['usd'], t.get('shared')) for t in got['tasks']], [('PA', 2.0, ['PB']), ('PB', None, ['PA'])])
        self.assertEqual([(g['plans'], g['usd']) for g in got['shared']], [(['PA', 'PB'], 2.0)])
        self.assertEqual(got['total_usd'], 4.0)
        alone = tracking_cost.view(self.state, plan='PB')                                  # asked for one task, the sharing is still seen
        self.assertEqual((alone['tasks'][0]['usd'], alone['shared'][0]['plans'], alone['total_usd']), (None, ['PA', 'PB'], 2.0))

    def test_the_page_says_what_the_numbers_are_not(self):
        self.two_tasks_one_session()
        page = tracking_web._costs_page(b'<main id="main">', self.state).decode('utf-8')
        code = page[page.index('>', page.index('<script data-costs')) + 1:page.index('</script>')]
        node = shutil.which('node') or r'C:\Program Files\nodejs\node.exe'
        done = subprocess.run([node, '-e', DOM, json.dumps(tracking_cost.view(self.state))], input=code, capture_output=True, text=True, encoding='utf-8', timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        lines = done.stdout.splitlines()
        for line in ('PA|chưa gồm phiên dùng chung; số cũ: nhật ký quá lớn hay đọc quá chậm|500.000|2.00', 'PB||dùng chung phiên, xem dòng dùng chung|',
                     'Dùng chung: PA, PB||1.000.000|2.00', 'Tổng phiên chính (mỗi phiên tính một lần)|||4.00'):
            self.assertIn(line, lines)
        self.assertIn('chưa gồm trợ lý và Codex/Kiro', lines[-1])
        for part in ("getElementById('listfoot')", '#costs tr{display:grid', 'text-align:right', '#costs table,#costs p{font-size:'):
            self.assertIn(part, page)                                       # under the list of tasks, rows that wrap, numbers on the right
        self.assertNotIn('margin-left:260px', page)
        english = tracking_web._costs_page(b'<main id="main">', self.state, True).decode('utf-8')
        self.assertIn("g,',')}", english)
        self.assertTrue(lines[-1].startswith('p:'), lines[-1])              # a paragraph that wraps: as a cell it pushed the USD column off the page

    def test_each_task_is_named_with_its_title(self):
        self.two_tasks_one_session()
        with self.ledger.transaction(write=True) as conn:
            plans.emit(self.ledger, conn, 'PA', 'plan.proposed', {'plan': 'PA', 'title': 'Đọc số đồng hồ nước'})
        view = tracking_cost.view(self.state)
        self.assertEqual([t['title'] for t in view['tasks']], ['Đọc số đồng hồ nước', None])
        page = tracking_web._costs_page(b'<main id="main">', self.state).decode('utf-8')
        code = page[page.index('>', page.index('<script data-costs')) + 1:page.index('</script>')]
        node = shutil.which('node') or r'C:\Program Files\nodejs\node.exe'
        done = subprocess.run([node, '-e', DOM, json.dumps(view)], input=code, capture_output=True, text=True, encoding='utf-8', timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('PA — Đọc số đồng hồ nước|chưa gồm', done.stdout)

    def test_a_log_past_the_read_limit_leaves_a_row_that_says_so(self):
        log = self.base / 'long.jsonl'
        log.write_text(json.dumps({'type': 'assistant', 'message': {'id': 'm', 'model': SONNET, 'usage': {'input_tokens': 5}}}) + '\n', encoding='utf-8')
        target = dict.fromkeys(('project', 'plan', 'revision', 'anchor', 'task'), 'x')
        with patch.object(adapters, 'LOG_LIMIT', 10):
            got = session_observe._usage({'transcript_path': str(log)}, 's', target)
        self.assertEqual([(r['tokens'], r['model']) for r in got], [(None, None)])

    def test_a_log_read_too_slowly_leaves_the_same_row(self):
        log = self.base / 'slow.jsonl'
        log.write_text(json.dumps({'type': 'assistant', 'message': {'id': 'm', 'model': SONNET, 'usage': {'input_tokens': 5}}}) + '\n', encoding='utf-8')
        target = dict.fromkeys(('project', 'plan', 'revision', 'anchor', 'task'), 'x')
        with patch.object(adapters, 'READ_SECONDS', 0.2), patch.object(adapters, '_log_usage', lambda path, deadline: time.sleep(1.5)):
            got = session_observe._usage({'transcript_path': str(log)}, 's', target)
        self.assertEqual([(r['tokens'], r['model']) for r in got], [(None, None)])
        log.write_text('{}\n', encoding='utf-8')                          # read in time and holding no usage: still no row
        self.assertEqual(session_observe._usage({'transcript_path': str(log)}, 's', target), [])

    def test_the_models_in_use_have_the_published_price(self):
        table, _, _ = cost_report.read_prices(self.state)
        for model, price in (('claude-opus-5-6', (4, 20)), ('claude-sonnet-5-6', (2, 10)), ('claude-fable-5-2', (8, 40))):
            found = cost_report.price_of(table, model)
            self.assertEqual((found['in'], found['out']) if found else None, price, model)
        self.assertIsNone(cost_report.price_of(table, 'claude-some-other-9'))

    def test_open_with_a_task_uses_the_page_that_serves_every_project(self):
        self.two_tasks_one_session()
        port = self.served()
        got = tracking_web.open_page(self.state, port=port, project_id=self.ledger.project_id, plan='PA', browser=False, spawn=True)
        self.assertNotIn('error', got, got)
        self.assertIn('plan=PA', got['task_url']); self.assertIn(self.ledger.project_id, got['task_url'])

    def test_a_request_under_another_host_name_is_refused(self):
        port = self.served()
        def status(path, host):
            conn = http.client.HTTPConnection('127.0.0.1', port, timeout=30)
            try:
                conn.request('GET', path, headers={'Host': host}); return conn.getresponse().status
            finally:
                conn.close()
        self.assertEqual([status(path, 'evil.example') for path in ('/api/costs', '/api/overview', '/')], [403, 403, 403])
        self.assertEqual([status('/api/health', host) for host in ('127.0.0.1', 'localhost:1234', '[::1]:8746')], [200, 200, 200])


class Task(Base):
    def install(self, state, port, identity=lambda *a, **k: None):
        calls = []
        def fake(*args):
            calls.append(args); return 0, 'ok'
        state.mkdir(exist_ok=True); (state / 'tracking.json').write_text(json.dumps({'port': port}), encoding='utf-8')
        with patch.object(tracking_service, '_schtasks', fake), patch.object(tracking_service, 'UP_SECONDS', 0, create=True), \
                patch.object(tracking_web, 'identity', identity):
            said = tracking_service.install(Path('R'), state)
        return said, {c[c.index('/TN') + 1] for c in calls}

    def test_each_ledger_has_its_own_task_and_off_leaves_the_other(self):
        one, two = self.state, self.base / 'other ledger'
        names = [self.install(state, port)[1] for state, port in ((one, 8746), (two, 8747))]
        self.assertEqual([len(n) for n in names], [1, 1]); self.assertNotEqual(*names)
        calls = []
        def fake(*args):
            calls.append(args); return 0, 'ok'
        with patch.object(tracking_service, '_schtasks', fake): tracking_service.uninstall(two)
        self.assertEqual({c[c.index('/TN') + 1] for c in calls}, names[1])

    def test_on_and_status_say_what_really_runs(self):
        said, _ = self.install(self.state, 8746)
        self.assertEqual((said['started'], said.get('listening')), (True, False), said)
        old = {'version': '0.0.old', 'state_root_id': tracking_web.root_id(self.state)}
        with patch.object(tracking_service, '_schtasks', lambda *a: (0, 'ok')), patch.object(tracking_web, 'identity', lambda *a, **k: old):
            got = tracking_service.status(self.state)
        self.assertEqual(got['listening'], False, got)                             # a page of another version is not this one
        self.assertIn('0.0.old', got.get('note', '')); self.assertIn('track service on', got.get('note', ''))

    def test_on_does_not_count_an_older_page_on_the_port(self):
        def page(version):
            return lambda *a, **k: {'version': version, 'state_root_id': tracking_web.root_id(self.state)}
        said, _ = self.install(self.state, 8746, page('0.0.old'))
        self.assertEqual((said['started'], said['listening']), (True, False), said)
        for word in ('0.0.old', tracking_web.version(), 'onecrew track stop', 'track service status'):
            self.assertIn(word, said.get('note', ''))
        said, _ = self.install(self.state, 8746, page(tracking_web.version()))
        self.assertEqual((said['listening'], said.get('note')), (True, None), said)


if __name__ == '__main__':
    unittest.main()
