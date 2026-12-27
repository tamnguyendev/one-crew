"""THEODOI46: the background tracking page (`track service`), tokens and dollars per task (/api/costs, the page), the token look after an
acceptance and its lessons. Temporary git projects and ledgers only; schtasks and the Claude CLI are always replaced, nothing real is
registered or called. A case of the new behaviour fails BY ASSERTION on the base (the missing module or verb is turned into self.fail)."""
import contextlib
import importlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import unittest
import urllib.request
from pathlib import Path
from unittest.mock import patch

from onecrew.v2 import cli as router, plan as plans, tracking_web, verdict
from tests.v2_fixture import Fixture, plan_json

REPO = Path(__file__).resolve().parents[1]
SONNET, OPUS = 'claude-sonnet-5-5', 'claude-opus-5-5'
# the work page's costs script in a page of a few objects: what it draws, one line per row
DOM = r'''
const made=(tag)=>({tag,children:[],textContent:'',appendChild(c){this.children.push(c);return c},createCaption(){return this.appendChild(made('caption'))},
  insertRow(){return this.appendChild(made('tr'))}});
const body=made('body'); let ready;
global.document={body,createElement:made,addEventListener:(n,f)=>{ready=f}};
global.setInterval=()=>0;
global.fetch=async(path)=>{if(path!=='/api/costs')throw new Error('path '+path);return{json:async()=>JSON.parse(process.argv[1])}};
eval(require('fs').readFileSync(0,'utf8')); ready();
setTimeout(()=>{const t=body.children[0].children[0];
  console.log([t.tag,...t.children.map(r=>r.tag==='caption'?r.textContent:r.children.map(c=>c.textContent).join('|'))].join('\n'))},20);
'''


class Base(Fixture):
    def need(self, name):
        try: return importlib.import_module('onecrew.v2.' + name)
        except ImportError: self.fail(f'there is no onecrew.v2.{name}')

    def usage(self, plan, session, model, tin, tout):
        with self.ledger.transaction(write=True) as conn:
            state = plans.derive(self.ledger, conn, plan)
            plans.emit(self.ledger, conn, state['task_id'], 'hook.usage', {'session': session, 'model': model, 'unit': 'tokens',
                       'tokens': {'input': tin, 'output': tout, 'cache_write': 0, 'cache_read': 0}})

    def owning(self, name, path):
        self.propose(name, plan_json(scope={'owned': [path]}))

    def state(self):
        root = Path(self.ledger.state_root); root.mkdir(parents=True, exist_ok=True)
        return root

    def cli(self, *words):
        done = subprocess.run([sys.executable, '-B', '-X', 'utf8', '-m', 'onecrew', '--project', str(self.root), '--state-root',
                               str(self.ledger.state_root), *words], capture_output=True, cwd=REPO, timeout=180, env=dict(os.environ, PYTHONUTF8='1'))
        return done.returncode, done.stdout.decode('utf-8', 'replace') + done.stderr.decode('utf-8', 'replace')

    def files(self):
        root = self.state()
        return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob('*') if p.is_file() and not p.name.startswith('ledger.')}


class TestService(Base):
    def service(self, answers=None):
        ts = self.need('tracking_service')
        calls = []
        def fake(*args):
            calls.append(args)
            return (answers or {}).get(args[0], (0, 'ok'))
        patcher = patch.object(ts, '_schtasks', fake); patcher.start(); self.addCleanup(patcher.stop)
        return ts, calls

    def test_task_runs_serve_of_this_ledger_on_loopback(self):
        ts, _ = self.service()
        xml = ts.task_xml(Path('R'), Path('a b'), 8746, user='T\\U')
        for part in ('<LogonTrigger>', '-m onecrew.console', '"a b" track serve --port 8746', '<UserId>T\\U</UserId>'):
            self.assertIn(part, xml)
        self.assertIn('--port 8746 --host 127.0.0.1 --wait-port<', xml); self.assertNotIn('0.0.0.0', xml)

    def test_install_and_uninstall_touch_only_the_track_task(self):
        ts, calls = self.service()
        state = self.state()
        with self.assertRaisesRegex(Exception, 'port'): ts.install(Path('R'), state)
        self.assertEqual(calls, [])
        (state / 'tracking.json').write_text('{"port": 8746}', encoding='utf-8')
        with patch.object(ts, 'UP_SECONDS', 0, create=True):
            self.assertTrue(ts.install(Path('R'), state)['started'])
        ts.uninstall(state)
        self.assertEqual([c[0] for c in calls], ['/Create', '/Run', '/End', '/Delete'])
        names = {c[c.index('/TN') + 1] for c in calls}
        self.assertEqual(names, {ts.task_name(state)}); self.assertTrue(min(names).startswith('OneCrew\\Track-'))

    def test_another_port_stops_the_old_page_and_off_removes_the_task_file(self):
        ts, calls = self.service()
        state = self.state()
        for port in (8746, 8747):
            (state / 'tracking.json').write_text(json.dumps({'port': port}), encoding='utf-8')
            calls.clear(); ts.install(Path('R'), state)
        self.assertEqual([c[0] for c in calls], ['/End', '/Create', '/Run'])
        ts.uninstall(state)
        self.assertFalse((state / 'track-task.xml').exists())

    def test_a_task_that_stays_is_never_called_removed(self):
        ts, _ = self.service({'/Delete': (1, 'ERROR: Access is denied.')})
        with self.assertRaisesRegex(Exception, 'Access is denied'): ts.uninstall()

    def test_removing_a_task_that_is_not_there(self):
        ts, _ = self.service({'/Delete': (1, 'ERROR: not found'), '/Query': (1, 'ERROR: not found')})
        self.assertEqual(ts.uninstall()['status'], 'not_installed')

    def test_status_without_a_port_names_no_address(self):
        ts, _ = self.service({'/Query': (1, '')})
        self.assertEqual(ts.status(self.state()), {'installed': False, 'port': 0, 'url': None, 'listening': False})


class TestDienTap(Base):
    """The user path: the CLI, the running tracking server, the page's script and an acceptance."""

    def service_cli(self, *words):
        """`onecrew track service ...` through the CLI router, in this process: a call of schtasks is recorded, none reaches Windows."""
        ts = self.need('tracking_service')
        calls, out = [], io.StringIO()
        def fake(*args):
            calls.append(args); return 0, 'ok'
        with patch.object(ts, '_schtasks', fake), patch.object(ts, 'busy', lambda *_: False), contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = router.main(['--project', str(self.root), '--state-root', str(self.ledger.state_root), 'track', 'service', *words])
        return code, out.getvalue(), calls

    def test_track_service_on_dry_run_writes_nothing(self):
        before = self.files()
        code, out, calls = self.service_cli('on', '--port', '8747', '--dry-run')
        self.assertEqual((code, calls), (0, []), out)
        self.assertIn('http://127.0.0.1:8747/', out); self.assertIn('<LogonTrigger>', out)
        self.assertEqual(self.files(), before)

    def test_track_service_refuses_and_writes_nothing(self):
        state = self.state()
        code, out, calls = self.service_cli('on', '--port', '0')
        self.assertEqual((code, calls), (2, []), out); self.assertIn('--port', out)
        self.assertFalse((state / 'tracking.json').exists())
        code, out, calls = self.service_cli('off', '--dry-run')              # never a real `off` when a trial was asked
        self.assertEqual((code, calls), (2, []), out); self.assertIn('--dry-run', out)
        (state / 'tracking.json').write_text('{"so": [', encoding='utf-8')    # the owner's file, half written: kept as it is
        code, out, calls = self.service_cli('on', '--port', '8747')
        self.assertEqual((code, calls), (2, []), out); self.assertIn('tracking.json', out)
        self.assertEqual((state / 'tracking.json').read_text(encoding='utf-8'), '{"so": [')

    def test_track_service_on_keeps_the_port_and_installs(self):
        state = self.state()
        (state / 'tracking.json').write_text('{"lang": "vi"}', encoding='utf-8')
        code, out, calls = self.service_cli('on', '--port', '8747')
        self.assertEqual((code, [c[0] for c in calls]), (0, ['/Create', '/Run']), out)
        self.assertEqual(json.loads((state / 'tracking.json').read_text(encoding='utf-8')), {'lang': 'vi', 'port': 8747})

    def seeded(self):
        self.owning('PA', 'onecrew/v2/a.py'); self.owning('PZ', 'docs/y.md')
        self.usage('PA', 's1', SONNET, 10, 10)                   # an older total of the same session: replaced, not added
        self.usage('PA', 's1', SONNET, 1_000_000, 100_000)       # 3.00 USD
        self.usage('PA', 's2', OPUS, 500_000, 50_000)            # 3.00 USD

    def served(self):
        server = tracking_web.make_server(self.ledger.state_root, port=0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (server.shutdown(), server.server_close()))
        url = tracking_web.url_of(server)
        def get(path):
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            try:
                with opener.open(url + path, timeout=30) as r: return r.read().decode('utf-8')
            except OSError as error: self.fail(f'GET /{path}: {error}')
        return get

    def test_api_costs_and_page_on_a_running_server(self):
        self.owning('P0', 'a.txt')
        get = self.served()
        self.assertNotIn('/api/costs', get(''))                  # a ledger without a number: the page as it was
        self.seeded()
        data = json.loads(get('api/costs'))
        rows = {t['plan']: t for t in data['tasks']}
        self.assertEqual((rows['PA']['tokens']['total'], round(rows['PA']['usd'], 2)), (1_650_000, 6.0))
        self.assertEqual((rows['PZ']['note'], rows['PZ']['usd']), ('chưa có số', None))
        self.assertEqual(round(data['total_usd'], 2), 6.0)
        self.assertEqual([t['plan'] for t in json.loads(get('api/costs?plan=PA'))['tasks']], ['PA'])
        self.assertIn('/api/costs', get(''))

    def drawn(self):
        """The rows the page's own script draws from this ledger's costs, under Node."""
        script = getattr(tracking_web, '_costs_page', None)
        if script is None: self.fail('the page has no table of tokens')
        page = script(b'<main id="main">', self.ledger.state_root).decode('utf-8')
        code = page[page.index('>', page.index('<script data-costs')) + 1:page.index('</script>')]
        node = shutil.which('node') or r'C:\Program Files\nodejs\node.exe'
        data = json.dumps(self.need('tracking_cost').view(self.ledger.state_root))
        done = subprocess.run([node, '-e', DOM, data], input=code, capture_output=True, text=True, encoding='utf-8', timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        return [re.sub(r'^(P\w+) — [^|]*', r'\1', line) for line in done.stdout.splitlines()]     # the titles: test_dot4_theodoi

    def test_the_page_draws_a_table(self):
        self.seeded()
        self.usage('PA', 's3', 'some-new-model', 7, 0)
        lines = self.drawn()
        self.assertEqual(lines[:3], ['table', 'Token và tiền theo từng việc', 'Việc|Mô hình|Token|USD'])
        for line in ('PA||1.650.007|6.00 + chưa có giá', f'|{OPUS}|550.000|3.00', '|some-new-model|7|chưa có giá', 'PZ||chưa có số|',
                     'Tổng phiên chính (mỗi phiên tính một lần)|||6.00 + chưa có giá'):
            self.assertIn(line, lines)

    def test_no_price_is_never_drawn_as_zero(self):
        self.owning('PA', 'a.txt')
        self.usage('PA', 's1', 'some-new-model', 7, 0)
        lines = self.drawn()
        for line in ('PA||7|chưa có giá', 'Tổng phiên chính (mỗi phiên tính một lần)|||chưa có giá'):
            self.assertIn(line, lines)

    def test_a_session_of_two_tasks_is_counted_once_in_the_total(self):
        costs = self.need('tracking_cost')
        self.owning('PA', 'a.txt'); self.owning('PB', 'b.txt')
        self.usage('PA', 's1', SONNET, 500_000, 0)               # 1.00 USD at that time
        self.usage('PB', 's1', SONNET, 1_000_000, 0)             # the same session later: its newest total is 2.00 USD
        got = costs.view(self.ledger.state_root)
        self.assertEqual([(t['usd'], t['tokens'], t['shared']) for t in got['tasks']], [(None, None, ['PB']), (None, None, ['PA'])])   # never the whole session on each
        self.assertEqual([(g['plans'], g['usd']) for g in got['shared']], [(['PA', 'PB'], 2.0)])
        self.assertEqual((got['total_usd'], got['total_unpriced']), (2.0, []))
        alone = costs.view(self.ledger.state_root, plan='PB')                    # asked for one task, the sharing is still seen
        self.assertEqual((alone['tasks'][0]['usd'], alone['shared'][0]['plans'], alone['total_usd']), (None, ['PA', 'PB'], 2.0))

    def accepted(self, backend):
        review = self.need('cost_review')
        self.owning('PB', 'b.txt'); self.owning('PD', 'docs/z.md')
        self.approved('P1')
        self.usage('P1', 's1', SONNET, 1_000_000, 100_000); self.usage('PB', 's2', OPUS, 500_000, 0)
        self.usage('PD', 's3', OPUS, 9, 9)
        verdict.run(self.ledger, 'P1', 'M1')
        said = io.StringIO()
        with patch.object(review, 'default_backend', backend), contextlib.redirect_stderr(said):
            shown = plans.accept(self.ledger, 'P1', 'owner', 'fixture acceptance', self.tree())
        self.assertEqual(shown['status'], 'accepted')
        return said.getvalue()

    def test_accept_looks_once_and_the_lessons_reach_similar_tasks(self):
        seen = []
        def backend(model, prompt, max_usd):
            seen.append((model, prompt, max_usd))
            return f'thử\n- BAI-HOC: đọc ít tệp hơn\nBAI-HOC:\nBAI-HOC: {"x" * 700}\nBAI-HOC: ba\nBAI-HOC: bốn\n'
        said = self.accepted(backend)
        with patch.object(self.need('cost_review'), 'default_backend', backend):
            again = plans.accept(self.ledger, 'P1', 'owner', 'again', self.tree())          # the same artifact: nothing new to look at
        self.assertEqual((again['status'], len(seen)), ('accepted', 1))
        self.assertIn('Đang soát token', said)
        model, prompt, cap = seen[0]
        self.assertEqual((model, cap), (SONNET, 0.5))
        self.assertIn('P1: 1100000 token, 3.00 USD', prompt); self.assertIn('PB: 500000 token, 2.00 USD', prompt)
        self.assertNotIn('PD:', prompt)                          # another folder
        self.assertIn('done, 3 bài học', said)
        code, out = self.cli('lesson', 'list', '--label', 'token', '--similar-to', 'PB')
        self.assertEqual(code, 0, out)
        self.assertEqual([len(e['text']) for e in json.loads(out)['entries']], [len('đọc ít tệp hơn'), 600, 2])
        code, out = self.cli('lesson', 'list', '--label', 'token', '--similar-to', 'PD')
        self.assertEqual((code, json.loads(out)['entries']), (0, []), out)
        code, out = self.cli('lesson', 'list', '--similar-to', 'PB')
        self.assertNotEqual(code, 0, out)

    def test_a_failing_look_does_not_block_the_acceptance(self):
        def backend(*_): raise RuntimeError('mạng đứt')
        said = self.accepted(backend)
        self.assertIn('mạng đứt', said); self.assertIn('error, 0 bài học', said)

    def test_ctrl_c_during_the_look_keeps_the_acceptance(self):
        def backend(*_): raise KeyboardInterrupt
        try: said = self.accepted(backend)
        except KeyboardInterrupt: self.fail('Ctrl+C left the acceptance as a traceback')
        self.assertIn('Đã bỏ qua soát token của P1', said)
        self.assertEqual(plans.show(self.ledger, 'P1')['status'], 'accepted')


class TestReview(Base):
    def test_after_accept_never_raises(self):
        review = self.need('cost_review')
        said = io.StringIO()
        with patch.object(review, 'run', side_effect=RuntimeError('x')), contextlib.redirect_stderr(said):
            self.assertEqual(review.after_accept(self.ledger, 'P1'), {'status': 'error', 'lessons': 0})
        self.assertIn('P1: error', said.getvalue())

    def test_a_task_without_usage_makes_no_call(self):
        review = self.need('cost_review')
        self.owning('PZ', 'docs/y.md')
        got = review.run(self.ledger, 'PZ', backend=lambda *_: self.fail('called'))
        self.assertEqual(got, {'status': 'no_data', 'lessons': 0})

    def test_over_the_cap_no_call_is_made(self):
        review = self.need('cost_review')
        self.owning('PA', 'a.txt'); self.usage('PA', 's1', SONNET, 10, 10)
        got = review.run(self.ledger, 'PA', backend=lambda *_: self.fail('called'), cap_usd=1e-9)
        self.assertEqual(got, {'status': 'over_cap', 'lessons': 0})

    def test_an_unpriced_model_reaches_the_prompt_as_unpriced(self):
        review = self.need('cost_review')
        self.owning('PA', 'a.txt'); self.usage('PA', 's1', 'some-new-model', 7, 0)
        seen = []
        got = review.run(self.ledger, 'PA', backend=lambda model, prompt, cap: seen.append(prompt) or '')
        self.assertEqual(got['status'], 'done')
        self.assertIn('PA: 7 token, chưa có giá', seen[0]); self.assertNotIn('USD', seen[0])

    def test_the_real_backend_never_passes_an_api_key_and_caps_the_cost(self):
        review = self.need('cost_review')
        seen = {}
        def run(argv, **kw):
            seen.update(argv=argv, **kw)
            return subprocess.CompletedProcess(argv, 0, json.dumps({'result': 'BAI-HOC: x'}), '')
        with patch.object(review.claude_cli, 'cli_argv', lambda env: ['claude']), patch.object(subprocess, 'run', run), \
                patch.dict(os.environ, {'ANTHROPIC_API_KEY': 'k', 'ANTHROPIC_BASE_URL': 'u'}):
            self.assertEqual(review.default_backend(SONNET, 'hỏi', 0.5), 'BAI-HOC: x')
        self.assertEqual([k for k in seen['env'] if k.upper().startswith('ANTHROPIC_')], [])
        self.assertEqual(seen['argv'][seen['argv'].index('--max-budget-usd') + 1], '0.5')
        self.assertEqual(seen['argv'][seen['argv'].index('--tools') + 1], '')
        self.assertNotEqual(Path(seen['cwd']).resolve(), self.root.resolve())


if __name__ == '__main__':
    unittest.main()
