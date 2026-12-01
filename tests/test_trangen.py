"""TRANGEN: the tracking pages in two languages (the page asks "Tiếng Việt" or "English" when it is opened; `lang=en` reads in English;
the Vietnamese pages stay as they were; what people wrote is never translated; the command line does not change).

Rule of these cases (contract TRANGEN, checker kiem-trangen.py): a case of new behaviour (A) fails BY ASSERTION on the base 5320fe6, so it
reaches the pages over HTTP with `lang=...` and never through a name only the new code has. The controls (C) hold sha256 constants taken on
the base. Real temporary ledgers and Git (tests.v2_fixture); the page is served by a real server on a free port; Node runs the page script.
"""
import hashlib
import json
import os
import re
import subprocess
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from unittest import mock

from onecrew.ledger import Ledger
from onecrew.snapshots import Snapshots
from onecrew.task_intake import submit
from onecrew.v2 import plan as plans, tracking, tracking_web
from tests import dev31_page_js as page
from tests import test_tracking_activity_chain as chain
from tests.v2_fixture import Fixture, OK, PY, milestone, plan_json

VI = re.compile('[àáảãạăắằẳẵặâấầẩẫậđèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵ]')
BLOCK = re.compile(r'<!--lang-choice-->.*?<!--/lang-choice-->|/\*lang-choice\*/.*?/\*/lang-choice\*/', re.S)
FAILING = [PY, '-c', 'print("meter check stopped at row seven"); raise SystemExit(3)']
CODE_KEYS = ('status', 'kind', 'tone', 'state', 'stage', 'execution', 'verification', 'result')
WORDS = {
    'en': {'p1': 'Read the water meter', 'p2': 'Write the install guide', 'p3': 'Ship the parser', 'goal': 'Prove the reading is right.',
           'output': 'The reading is recorded', 'question': 'Keep the readings for how long?', 'reason': 'The retention time has to be fixed.',
           'impact': 'The storage part waits for the answer.', 'a': '7 days', 'b': '30 days', 'job': 'Check the pump log', 'quote': 'Please read the meter'},
    'vi': {'p1': 'Đọc đồng hồ nước', 'p2': 'Viết hướng dẫn cài đặt', 'p3': 'Giao bộ phân tích', 'goal': 'Chứng minh số đọc là đúng.',
           'output': 'Số đọc được ghi lại', 'question': 'Giữ số đọc trong bao lâu?', 'reason': 'Cần chốt thời hạn lưu.',
           'impact': 'Phần lưu trữ chờ câu trả lời.', 'a': 'Bảy ngày', 'b': 'Ba mươi ngày', 'job': 'Kiểm nhật ký máy bơm', 'quote': 'Hãy đọc đồng hồ'},
}
# taken on the base 5320fe6 by running these cases there (a pass on the base proves them), on the machine empty_machine() gives them
BASE_VI = ('310e7fbc01c4a9c3 90ef06fd59e0d118 002a40e74a3842c0 f2a45ed16ed12ae3 ed5068951f4af349 de5b239d2edd9cfd 6b43d3661b85ffc5 '
           'df0dc17273b1acec 6f865978457952ef f3a10a0a974aefba')
BASE_CLI = 'c39fb005d3055704 d8b0deedf755a1c4 6b43d3661b85ffc5'
BASE_PAGE = '8fcc8eddf7e0d0a71fc9e8b07b20cadd1e82270bde4704e81d33c44d30e21acf'


def vi_spots(text):
    return ['…' + text[max(0, m.start() - 30):m.end() + 30].replace('\n', ' ') + '…' for m in list(VI.finditer(text.lower()))[:5]]


def strings(value):
    if isinstance(value, dict):
        for key, child in value.items():
            yield str(key)
            yield from strings(child)
    elif isinstance(value, list):
        for child in value:
            yield from strings(child)
    elif isinstance(value, str):
        yield value


def codes(value, path=''):
    """Every code value of an answer, with its place."""
    if isinstance(value, dict):
        for key, child in value.items():
            if key in CODE_KEYS and isinstance(child, str):
                yield path + '/' + key, child
            else:
                yield from codes(child, path + '/' + key)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from codes(child, f'{path}/{index}')


def keys(value, path=''):
    if isinstance(value, dict):
        for key, child in value.items():
            yield path + '/' + key
            yield from keys(child, path + '/' + key)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from keys(child, f'{path}/{index}')


class TestTrangEn(Fixture):
    # ---- helpers -----------------------------------------------------------------------------------------------------------------------

    def empty_machine(self):
        # The overview lists what the machine knows (the hook registry under LOCALAPPDATA, host and lease folders under the home folder).
        # A case that compares with base constants reads an empty machine inside its own temporary folder, so the constants do not depend on
        # who runs the test. Fixture's patch.dict(os.environ) restores all of it.
        machine = Path(self.temp.name) / 'machine'
        for name in ('LOCALAPPDATA', 'APPDATA', 'USERPROFILE', 'HOME', 'ONECREW_HOST_HOME', 'ONECREW_LEASE_HOME'):
            folder = machine / name.lower()
            folder.mkdir(parents=True)
            os.environ[name] = str(folder)
        for name in ('ONECREW_LANG', 'ONECREW_DESKTOP_HOME'):
            os.environ.pop(name, None)

    def judge(self, name, mid, artifact, output=None):
        """A command milestone's verdict as verdict.run records it (receipt announced, then the verdict), without running the command;
        `output`: a failed run (exit code 3) whose last output line this is."""
        with self.ledger.transaction() as conn:
            state = plans.anchor_events(self.ledger, conn, name)
        revision = state['approved']['revision']
        contract, plan_sha = plans.load(self.ledger, state, revision)
        stone = next(m for m in contract['milestones'] if m['id'] == mid)
        store = Snapshots(self.ledger.state_root)
        root = {'plan': name, 'revision': revision, 'milestone': mid}
        run = dict(root, run_id=hashlib.sha256(f'{name} {mid}'.encode()).hexdigest()[:12])
        evidence = dict(root, plan_sha=plan_sha, artifact_sha=artifact)
        body = dict(evidence, kind='command-receipt', argv=stone['verifier']['config']['argv'], exit_code=3 if output else 0, error=None,
                    timed_out=False, artifact_sha_after=artifact, stdout=store.blob((output or 'ok').encode() + b'\n'), stderr=None)
        key = store.blob(json.dumps(body, sort_keys=True).encode())
        with self.ledger.transaction(write=True) as conn:
            task = state['task_id']
            plans.emit(self.ledger, conn, task, 'verdict.run_started', dict(run, kind='command'))
            plans.emit(self.ledger, conn, task, 'verdict.receipt_issued', dict(run, receipt=key))
            plans.emit(self.ledger, conn, task, 'verdict.recorded', dict(evidence, receipt=key, result='fail' if output else 'pass', by='command'))

    def sample(self, language='en'):
        """A ledger with: a running plan (one milestone passed, one failed), a proposed plan with an owner question, an accepted plan and
        a worker job. Every word a person wrote is in `language`."""
        w = WORDS[language]

        def contract(title, milestones=None):
            value = plan_json(milestones, title=title, origin={'by': 'owner', 'at': '2026-11-01', 'quote': w['quote']})
            value['understanding']['restated_goal'] = w['goal']
            value['output'] = [w['output']]
            value['non_goals'] = [w['impact']]
            value['preconditions'][0]['why'] = w['reason']
            for item in value['items']:
                item['title'] = w['output']
                item['source'] = 'origin'
            for stone in value['milestones']:
                stone['title'] = w['goal']
            return value

        self.approved('P1', contract(w['p1'], [milestone('M1', OK), milestone('M2', FAILING)]))
        artifact = self.tree()
        self.judge('P1', 'M1', artifact)
        self.judge('P1', 'M2', artifact, output='meter check stopped at row seven')
        self.propose('P2', contract(w['p2']))
        with self.ledger.transaction() as conn:
            anchor = plans.anchor_events(self.ledger, conn, 'P2')['task_id']
        self.ledger.create_request(anchor, 'retention', {
            'schema_version': 1, 'question': w['question'], 'reason': w['reason'], 'impact': w['impact'],
            'options': [{'id': 'seven', 'label': w['a']}, {'id': 'thirty', 'label': w['b']}], 'recommendation': 'seven',
            'action': {'type': 'clarify_retention', 'parameters': {'unit': 'days'}}})
        self.approved('P3', contract(w['p3']))
        self.judge('P3', 'M1', artifact)
        plans.accept(self.ledger, 'P3', 'owner', 'fixture acceptance', artifact)
        self.job = submit(self.ledger, w['job'], 'job')
        return w

    def served(self, **kw):
        return page.Served(self.ledger.state_root, **kw)

    def ask(self, server, path, method='GET'):
        request = urllib.request.Request(server.url.rstrip('/') + path, method=method, data=b'' if method == 'POST' else None)
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.status, response.read().decode('utf-8')
        except urllib.error.HTTPError as error:
            return error.code, error.read().decode('utf-8')

    def answer(self, server, path, status=200):
        got, body = self.ask(server, path)
        self.assertEqual(got, status, path + ': ' + body[:300])
        return json.loads(body)

    def tasks(self, server):
        value = self.answer(server, '/api/overview')
        return {t['plan']: t for group in value['projects'] for t in group['tasks']}

    def where(self, server, plan='P1'):
        task = self.tasks(server)[plan]
        return urllib.parse.urlencode({'plan': task['selector'], 'project_id': task['project_id']})

    def english_page(self, server, path):
        status, body = self.ask(server, path)
        self.assertEqual(status, 200, path)
        self.assertIn('<html lang="en"', body, path)
        self.assertEqual(vi_spots(BLOCK.sub('', body)), [], path)
        return body

    def english_strings(self, value, where):
        found = [s for s in strings(value) if VI.search(s.lower())]
        self.assertEqual(found[:5], [], where)

    def receipt_key(self, milestone_id='M2', name='P1'):
        return next(p['receipt'] for kind, p in self.events(name) if kind == 'verdict.recorded' and p['milestone'] == milestone_id)

    def script(self, html, expression, extra=''):
        """Run the script of a served page under Node (the same stub as tests.dev31_page_js) and read `expression` as JSON."""
        self.assertIsNotNone(page.node(), 'Node is needed to run the page script')
        body = html[html.index('<script>') + 8:html.rindex('</script>')].replace('(function(){', '', 1)
        body = body[:body.rindex('})();')]
        result = subprocess.run([page.node(), '-'], input=page.STUB + body + extra + '\nconsole.log(JSON.stringify(' + expression + '));',
                                text=True, encoding='utf-8', capture_output=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])
        return json.loads(result.stdout.strip().splitlines()[-1])

    def chain_ledger(self):
        """The activity fixture of a job with two workers and a review (tests.test_tracking_activity_chain)."""
        case = chain.ActivityChainTest('setUp')
        case.setUp()
        self.addCleanup(case.doCleanups)
        case.build_root()
        case.add_qa('qa')
        return case

    # ---- I1: the question --------------------------------------------------------------------------------------------------------------

    def test_chooser_on_every_page_opened_without_lang(self):
        self.sample()
        with self.served() as server:
            where = self.where(server)
            for path in ('/', '/overview', '/sessions', '/direction', '/sessions?' + where, '/direction?' + where):
                with self.subTest(path=path):
                    status, body = self.ask(server, path)
                    self.assertEqual(status, 200)
                    blocks = [m.group(0) for m in BLOCK.finditer(body)]
                    asking = [b for b in blocks if all(x in b for x in ('data-lang-choice="vi"', 'data-lang-choice="en"', 'Tiếng Việt', 'English'))]
                    self.assertTrue(asking, f'{path}: no question ({len(blocks)} lang-choice blocks)')
                    self.assertNotIn('<div hidden id="lang-choice"', body)

    def chooser(self, search, stored=None, pick=None):
        """Run the question's script of the served Vietnamese page under Node with both storages; what it did."""
        with self.served() as server:
            status, body = self.ask(server, '/')
        block = next((m.group(0) for m in BLOCK.finditer(body) if m.group(0).startswith('/*lang-choice*/')), None)
        self.assertIsNotNone(block, 'no question script')
        stub = """
var wrote={session:{},local:{},cookie:false},store=function(kind){return {getItem:function(k){return Object.prototype.hasOwnProperty.call(wrote[kind],k)?wrote[kind][k]:(k==='onecrew-lang'?STORED[kind]:null)},
  setItem:function(k,v){wrote[kind][k]=String(v)}}};
var STORED={session:%s,local:null};
var sessionStorage=store('session'),localStorage=store('local'),went=null,box={hidden:false},click=null;
var location={search:%s,pathname:'/overview',hash:'#phien',replace:function(u){went=u}};
var document={getElementById:function(){return box},addEventListener:function(n,f){click=f}};
Object.defineProperty(document,'cookie',{set:function(){wrote.cookie=true},get:function(){return ''}});
""" % (json.dumps(stored), json.dumps(search))
        press = ''
        if pick:
            press = ("click&&click({target:{closest:function(){return {getAttribute:function(){return %s}}}}});" % json.dumps(pick))
        source = stub + block + press + 'console.log(JSON.stringify({hidden:box.hidden,went:went,wrote:wrote}));'
        self.assertIsNotNone(page.node())
        result = subprocess.run([page.node(), '-'], input=source, text=True, encoding='utf-8', capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])
        return json.loads(result.stdout.strip().splitlines()[-1])

    def test_chooser_choice_is_kept_in_the_tab(self):
        asked = self.chooser('')
        self.assertEqual((asked['hidden'], asked['went']), (False, None))
        self.assertEqual(asked['wrote'], {'session': {}, 'local': {}, 'cookie': False})
        vi = self.chooser('', pick='vi')
        self.assertEqual((vi['hidden'], vi['went']), (True, None))
        self.assertEqual(vi['wrote'], {'session': {'onecrew-lang': 'vi'}, 'local': {}, 'cookie': False})
        en = self.chooser('?plan=P1', pick='en')
        self.assertEqual(en['went'], '/overview?plan=P1&lang=en#phien')
        self.assertEqual(en['wrote'], {'session': {'onecrew-lang': 'en'}, 'local': {}, 'cookie': False})
        kept_en = self.chooser('?plan=P1', stored='en')
        self.assertEqual(kept_en['went'], '/overview?plan=P1&lang=en#phien')
        kept_vi = self.chooser('', stored='vi')
        self.assertEqual((kept_vi['hidden'], kept_vi['went']), (True, None))
        named = self.chooser('?lang=en', stored='vi')
        self.assertEqual((named['hidden'], named['went']), (True, None))
        other = self.chooser('?lang=fr')
        self.assertEqual(other['hidden'], False)

    def test_chooser_choice_is_kept_in_the_browser(self):
        self.skipTest('the owner chose nho-trong-the (TRANGEN revision 2): the choice is kept in the tab (sessionStorage), not in the browser')

    # ---- I2-I4: English pages and answers ----------------------------------------------------------------------------------------------

    def test_en_main_page_has_no_vietnamese_frame(self):
        with self.served() as server:
            self.english_page(server, '/?lang=en')

    def test_en_answers_are_english(self):
        self.sample('en')
        with self.served() as server:
            where = self.where(server)
            key = self.receipt_key()
            paths = ['/api/overview', '/api/overview?list=1', f'/api/task?{where}&part=head', f'/api/task?{where}',
                     f'/api/activity?task_id={self.job["id"]}', f'/api/evidence?{where}&key={key}', '/api/task?' + self.where(server, 'P2'),
                     '/api/task?' + self.where(server, 'P3')]
            for path in paths:
                with self.subTest(path=path):
                    plain = self.answer(server, path)
                    english = self.answer(server, path + ('&' if '?' in path else '?') + 'lang=en')
                    self.english_strings(english, path)
                    self.assertEqual(sorted(keys(english)), sorted(keys(plain)))
                    code = {k: v for k, v in codes(plain) if not VI.search(v.lower())}     # a phrase under such a key is shown text, not a code
                    self.assertEqual({k: v for k, v in codes(english) if k in code}, code)
            status, body = self.ask(server, f'/api/evidence?{where}&key={key}&format=text&lang=en')
            self.assertEqual(status, 200)
            self.assertEqual(vi_spots(body), [])

    def test_en_server_pages_are_english(self):
        self.sample('en')
        with self.served() as server:
            where = self.where(server)
            for path in ('/overview', '/sessions', '/direction', '/sessions?' + where, '/direction?' + where,
                         '/direction?' + where + '&view=all', '/direction?' + where + '&view=turns', '/sessions?' + self.where(server, 'P3')):
                with self.subTest(path=path):
                    self.english_page(server, path + ('&' if '?' in path else '?') + 'lang=en')
            for path, method, status in (('/nothing?lang=en', 'GET', 404), ('/api/task?lang=en', 'GET', 400), ('/?lang=en', 'POST', 405),
                                         ('/api/task?plan=missing&lang=en', 'GET', 404)):
                with self.subTest(path=path, method=method):
                    got, body = self.ask(server, path, method)
                    self.assertEqual(got, status, body[:300])
                    self.english_strings(json.loads(body), path)

    def test_en_job_pages_are_english(self):
        case = self.chain_ledger()
        with page.Served(case.root) as server:
            report = self.answer(server, '/api/activity?task_id=t&lang=en')
            for key in ('headline', 'action'):
                value = (report.get('handoff') or {}).get(key)
                self.assertTrue(value, report.get('handoff'))
                self.assertFalse(VI.search(value.lower()), value)
            status, html = self.ask(server, '/?lang=en')
        jobs = [{'id': 'TASK-1', 'project_id': 'p1', 'project': 'C:\\work\\alpha', 'title': 'Pump log', 'key': 'job-1', 'execution': state,
                 'needs_owner': False, 'created_at': '2026-11-01T00:00:00+00:00', 'updated_at': '2026-11-01T00:00:00+00:00'}
                for state in ('running', 'failed', 'completed', 'queued')]
        events = [{'kind': 'dispatch', 'actor': 'Claude', 'to': 'Kiro', 'attempt_status': 'failed'},
                  {'kind': 'dispatch', 'actor': 'Claude', 'to': 'Codex', 'attempt_status': 'returned'}]
        stub = ("var box={hidden:false,innerHTML:'',value:'',options:[],style:{},setAttribute:function(){},querySelector:function(){return box}};"
                "$=function(s){return s==='#activityjobs'||s==='#detail'?box:{value:'',options:[],setAttribute:function(){}}};"
                "last={untracked:{other_tasks:%s}};var CHAIN=%s;var REPORT=%s;"
                % (json.dumps(jobs), json.dumps({'events': events, 'latest_status': 'recorded', 'latest_verdict': None, 'lead_ack': False, 'commit': None}),
                   json.dumps(report)))
        headline = self.script(html, "chainOutcome(CHAIN,{headline:'x',tone:'neutral'},{execution:'running'})", extra=stub)
        self.english_strings(headline, 'chainOutcome')
        for name, expression in (('chips', 'chipsHtml()'), ('jobs', '(paintJobs(),box.innerHTML)'),
                                 ('detail', '(renderJobActivity(REPORT),box.innerHTML)')):
            with self.subTest(name=name):
                got = self.script(html, expression, extra=stub)
                self.assertTrue(got)
                self.assertEqual(vi_spots(got), [], name)
        for number in range(10):
            submit(self.ledger, f'Pump log {number}', f'job-{number}')
        with self.served() as server:
            body = self.english_page(server, '/overview?lang=en')
        self.assertIn('Other tasks: 2', body)

    def test_en_merged_and_copy_views_are_english(self):
        self.sample('en')
        other = Ledger(self.root, Path(self.temp.name) / 'dev-ledger')
        plans.propose(other, 'D1', plan_json(), 'claude')
        with self.served(so=[str(other.state_root)]) as server:
            body = self.english_page(server, '/?lang=en')
            self.assertIn('gop', body)
            value = self.answer(server, '/api/overview?lang=en')
            self.assertGreaterEqual(len(value.get('ledgers') or []), 2)
            self.english_strings(value, 'merged overview')
        with self.served(comparison=False) as server:
            where = self.where(server)
            for path in ('/?lang=en', '/overview?lang=en', '/sessions?lang=en&' + where):
                with self.subTest(path=path):
                    self.english_page(server, path)
            self.english_strings(self.answer(server, '/api/overview?lang=en'), 'copy overview')

    def test_en_links_and_fetches_keep_the_language(self):
        self.sample('en')
        with self.served() as server:
            where = self.where(server)
            for path in ('/overview', '/sessions', '/direction', '/sessions?' + where, '/direction?' + where, '/'):
                with self.subTest(path=path):
                    body = self.english_page(server, path + ('&' if '?' in path else '?') + 'lang=en')
                    markup = BLOCK.sub('', re.sub(r'<script.*?</script>', '', body, flags=re.S))
                    links = [x for x in re.findall(r'(?:href|action)="([^"]*)"', markup) if x.startswith('/')]
                    missing = [x for x in links if 'lang=en' not in x and not re.search(r'<form[^>]*action="' + re.escape(x), markup)]
                    self.assertEqual(missing, [], path)
                    for form in re.findall(r'<form[^>]*action="/[^"]*"[^>]*>.*?</form>', markup, re.S):
                        self.assertIn('name="lang" value="en"', form)
            status, html = self.ask(server, '/?lang=en')
        script = BLOCK.sub('', html[html.index('<script>') + 8:html.rindex('</script>')])
        literals = re.findall(r'''['"](/(?:api/[a-z]+|sessions|direction|overview)[^'"]*)['"]''', script)
        self.assertTrue(literals)
        calls = self.script(html, 'CALLS', extra=(
            "var CALLS=[];fetch=function(u){CALLS.push(String(u));return new Promise(function(){})};"
            "var el={hidden:false,innerHTML:'',value:'',options:[],style:{},className:'',textContent:'',setAttribute:function(){},querySelector:function(){return el},add:function(){}};"
            "$=function(){return el};var sel={plan:'plan-ns:P1',project:'p1',so:''};selected=sel;"
            "loadHead(sel);try{loadDetail('select')}catch(e){CALLS.push('ERR '+e)}try{fetchList()}catch(e){}try{poll()}catch(e){}"
            "var job={job:true,plan:'TASK-1',project:'p1',so:''};selected=job;try{loadDetail('select')}catch(e){}"
            "CALLS.push(urlOf(sel));CALLS.push(urlOf(job));CALLS.push(urlOf(null));"))
        self.assertGreaterEqual(len(calls), 6, calls)
        self.assertEqual([c for c in calls if 'lang=en' not in c], [])

    def test_labels_from_other_modules_are_english(self):
        self.sample('en')
        value = plan_json(title='Review the parser')
        plans.propose(self.ledger, 'F1', value, 'claude', workflow=True, capabilities=['finding-register'])
        plans.approve(self.ledger, 'F1', 'owner', 'fixture approval')
        with self.ledger.transaction(write=True) as conn:
            task = plans.anchor_events(self.ledger, conn, 'P1')['task_id']
            for observation, source in (('owner_prompt', 'claude_code'), ('owner_choice', 'claude_machine')):
                plans.emit(self.ledger, conn, task, 'hook.observed',
                           {'session': 's1', 'observation': observation, 'source': source, 'text': 'Read it again', 'hook': 'UserPromptSubmit',
                            'recorded_at': '2026-11-01T00:00:00+00:00'})
        receipts = [{'kind': kind, 'detail': '', 'stage': stage, 'host': None, 'session': None, 'event': 1} for kind, stage in
                    zip(('plan.approved', 'plan.accepted', 'verdict.recorded', 'request.answered', 'hook.mode_recorded'),
                        ('recorded', 'sending', 'delivered', 'acknowledged', 'resumed'))]
        with mock.patch('onecrew.v2.owner_results.status', return_value=receipts), \
                mock.patch('onecrew.v2.findings.list_findings', return_value=[{'id': 'F-7'}]), self.served() as server:
            for path in ('/sessions?lang=en&' + self.where(server), '/direction?lang=en&view=all&' + self.where(server)):
                with self.subTest(path=path):
                    self.english_page(server, path)
            detail = self.answer(server, '/api/task?lang=en&' + self.where(server))
            self.english_strings(detail, 'P1 detail')
            text = json.dumps(detail, ensure_ascii=False)
            self.assertIn('meter check stopped at row seven', text)
            self.assertRegex(text, r'(?i)command exited with code 3')
            found = self.answer(server, '/api/task?lang=en&' + self.where(server, 'F1'))
            self.english_strings(found, 'F1 detail')
            self.assertIn('F-7', json.dumps(found))

    def test_en_unfilled_reference_stays_unrunnable(self):
        """The owner's command templates: `owner ... --human` refuses only the Vietnamese words of an unfilled --reference, so the English
        template leaves its place unquoted (PowerShell cannot parse '<'); the Vietnamese templates keep the quoted place."""
        self.sample('en')
        bound = {'verified': True, 'runtime': 'onecrew', 'reason': None}           # templates are shown for a verified install only
        with mock.patch('onecrew.v2.tracking._runtime_binding', return_value=bound), self.served() as server:
            where = self.where(server, 'P2')
            plain = [s for s in strings(self.answer(server, '/api/task?' + where)) if '--reference ' in s and ' --project ' in s]
            english = [s for s in strings(self.answer(server, '/api/task?lang=en&' + where)) if '--reference ' in s and ' --project ' in s]
        self.assertTrue(plain)
        self.assertEqual(len(english), len(plain))
        for command in plain:
            self.assertIn("--reference '<", command)
        for command in english:
            self.assertIn('--reference <your reason or evidence, in single quotes>', command)

    # ---- I5: what stays ----------------------------------------------------------------------------------------------------------------

    def test_author_text_is_not_translated(self):
        words = self.sample('vi')
        with self.served() as server:
            overview = json.dumps(self.answer(server, '/api/overview?lang=en'), ensure_ascii=False)
            detail = json.dumps([self.answer(server, '/api/task?lang=en&' + self.where(server, name)) for name in ('P1', 'P2')], ensure_ascii=False)
            status, body = self.ask(server, '/overview?lang=en')
        for name in ('p1', 'p2', 'question', 'a', 'b'):
            with self.subTest(name=name):
                self.assertIn(words[name], overview + detail)
        for text in (words['p1'], words['goal'], words['quote']):
            self.assertIn(text, detail)
        self.assertIn(words['job'], body)

    def normal(self, text):
        """What two runs of the same sample share: lang-choice blocks, the temporary path, ids, the server's instance and digits removed."""
        text = BLOCK.sub('', text)
        for base in {self.temp.name, os.path.realpath(self.temp.name)}:
            for form in (base, base.replace('\\', '\\\\'), base.replace('\\', '/'), urllib.parse.quote_plus(base), urllib.parse.quote_plus(os.path.normcase(base))):
                text = re.sub(re.escape(form), '<T>', text, flags=re.I)
        text = re.sub(r'(?i)<T>[^"\'<> ]*', lambda m: m.group(0).lower(), text)
        text = re.sub(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', 'H', text)
        text = re.sub(r'[0-9a-f]{64}|[0-9a-f]{40}', 'H', text)           # project ids and git hashes, also right after "%0A" in a link
        text = re.sub(r'(?<![A-Za-z])[0-9a-f]{7,}(?![A-Za-z])', 'H', text)
        text = re.sub(r'(?<!\w)(?:\d+h)?(?:\d+m)?\d+s(?!\w)', 'Ds', text)                    # an elapsed time: its shape follows the clock
        return re.sub(r'\d+', '0', text)

    def stable(self, value):
        """An answer without what the machine adds, lists in a fixed order."""
        if isinstance(value, dict):
            return {k: self.stable(v) for k, v in value.items() if k not in ('server', 'host_work', 'shared_resources')}
        if isinstance(value, list):
            return sorted((self.stable(v) for v in value), key=lambda v: self.normal(json.dumps(v, ensure_ascii=False, sort_keys=True)))
        return value

    def test_vi_pages_and_answers_match_the_base(self):
        self.empty_machine()
        self.sample('vi')
        parts = []
        with self.served() as server:
            where = self.where(server)
            pages = ['/', '/overview', '/sessions', '/direction', '/sessions?' + where, '/direction?' + where]
            answers = ['/api/overview', '/api/overview?list=1', '/api/task?' + where, f'/api/activity?task_id={self.job["id"]}']
            for path in pages + answers:
                plain = self.ask(server, path)
                named = self.ask(server, path + ('&' if '?' in path else '?') + 'lang=vi')
                seen = []
                for status, body in (plain, named):
                    self.assertEqual(status, 200, path)
                    if path in answers:
                        body = json.dumps(self.stable(json.loads(body)), ensure_ascii=False, sort_keys=True, indent=0)
                    body = self.normal(body)
                    # the question is hidden when the address names the language; that is inside the removed blocks
                    seen.append(hashlib.sha256('\n'.join(sorted(body.splitlines())).encode('utf-8')).hexdigest())
                self.assertEqual(seen[0], seen[1], path + ': lang=vi differs from no lang')
                parts.append(seen[0][:16])
        self.assertEqual(' '.join(parts), BASE_VI)

    def test_cli_output_is_unchanged(self):
        self.empty_machine()
        self.sample('vi')
        value = tracking.overview(self.ledger.state_root)
        detail = tracking.detail(self.ledger.state_root, 'P1')
        parts = [tracking.render_overview(value), tracking.render_detail(detail),
                 json.dumps(self.stable(json.loads(json.dumps(value, default=str))), ensure_ascii=False, sort_keys=True, indent=0)]
        got = [hashlib.sha256('\n'.join(sorted(self.normal(p).splitlines())).encode('utf-8')).hexdigest()[:16] for p in parts]
        self.assertEqual(' '.join(got), BASE_CLI)

    def test_unknown_lang_is_ignored(self):
        self.sample('en')
        with self.served() as server:
            where = self.where(server)
            for path in ('/', '/overview', '/sessions', '/direction', '/direction?' + where, '/api/overview', '/api/task?' + where):
                status, plain = self.ask(server, path)
                for value in ('fr', 'EN', '', '"><script>zq'):
                    with self.subTest(path=path, value=value):
                        other = path + ('&' if '?' in path else '?') + 'lang=' + urllib.parse.quote(value)
                        got, body = self.ask(server, other)
                        self.assertEqual(got, status)
                        self.assertNotIn('<script>zq', body)
                        if path.startswith('/api/'):
                            same = [json.dumps(self.stable(json.loads(b)), ensure_ascii=False, sort_keys=True) for b in (plain, body)]
                        else:
                            same = [plain, body]
                        self.assertEqual(self.normal(same[1]), self.normal(same[0]))

    def test_vietnamese_pages_have_no_new_words(self):
        text = BLOCK.sub('', tracking_web.PAGE)
        self.assertEqual(hashlib.sha256(text.encode('utf-8')).hexdigest(), BASE_PAGE)

    # ---- I6: the table -----------------------------------------------------------------------------------------------------------------

    def test_text_table_is_complete(self):
        from onecrew.v2 import tracking_text
        self.assertGreater(len(tracking_text.TEXT), 500)
        names = re.compile(r'\{[A-Za-z_]\w*(?:![rsa])?(?::[^{}]*)?\}')
        for key, entry in tracking_text.TEXT.items():
            with self.subTest(key=key[:80]):
                self.assertEqual(sorted(entry), ['en', 'vi'])
                self.assertTrue(entry['vi'] and entry['en'])
                self.assertFalse(VI.search(entry['en'].lower()), entry['en'])
                if not key.startswith('page:'):
                    self.assertEqual(sorted(names.findall(entry['en'])), sorted(names.findall(entry['vi'])))
        sources = BLOCK.sub('', tracking_web.PAGE) + tracking_web._CONNECTION
        from onecrew.v2 import tracking_dashboard, tracking_direction, tracking_gop, tracking_sessions
        sources += (tracking_gop.STYLE + tracking_gop.SCRIPT + tracking_dashboard.SHELL_STYLE + tracking_dashboard.SHELL_SCRIPT
                    + tracking_dashboard.document('X', 'overview', '').decode('utf-8') + tracking_direction.STYLE + tracking_sessions.STYLE
                    + tracking_sessions.SCRIPT)
        self.assertEqual([k[:80] for k in tracking_text.PAGE if k not in sources], [], 'page fragments that match nothing')


if __name__ == '__main__':
    unittest.main()
