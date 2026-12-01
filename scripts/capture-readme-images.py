"""Capture the README pictures of the tracking page from an invented sample ledger.

    python scripts/capture-readme-images.py --out docs/images --work <scratch folder>

Everything shown is invented here (project "shop-app" and its tasks). The page is served by the code of this checkout, in this process, on
127.0.0.1; a headless Edge photographs it and Pillow joins the GIF frames. <out> receives four PNG, two GIF and dom/*.html (the DOM of every
captured page). Nothing is approved or accepted. The machine folders the page looks at and the browser profile live under --work; the sample
project and ledger live in a temporary folder at the root of the system drive, so that no user folder shows in a page. Both are removed at
the end; the server and the browser are stopped even when a step fails.
"""
import argparse
import base64
import datetime as dt
import hashlib
import io
import json
import os
import shutil
import socket
import sqlite3
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EDGE = (r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe', r'C:\Program Files\Microsoft\Edge\Application\msedge.exe')
WIDTH = 1280
GIF_WIDTH = 960
LEAD = '3f2a9c10-5b7e-4d21-9a64-1c8e7b2f4a90'
QA = '8d41e6b2-0a93-4c57-b1fe-62d9a0c7e315'


def isolate(work):
    """Point every per-user folder OneCrew or Git would read into `work`. Session markers of the caller are left as they are."""
    for name in ('LOCALAPPDATA', 'APPDATA', 'USERPROFILE', 'HOME', 'ONECREW_HOST_HOME', 'ONECREW_LEASE_HOME', 'CLAUDE_CONFIG_DIR'):
        folder = work / 'machine' / name.lower()
        folder.mkdir(parents=True, exist_ok=True)
        os.environ[name] = str(folder)
    for name in ('ONECREW_LANG', 'ONECREW_DESKTOP_HOME', 'CLAUDE_PROJECT_DIR'):
        os.environ.pop(name, None)
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')


def remove(folder):
    """Delete the folder this run created: Git marks its objects read-only, and a closing browser may hold a file for a moment."""
    def writable(function, path, _error):
        try:
            os.chmod(path, 0o700)
            function(path)
        except OSError:
            pass

    for _ in range(20):
        shutil.rmtree(folder, onerror=writable)
        if not folder.exists():
            return
        time.sleep(0.5)
    print('Left behind (still in use):', folder.name, file=sys.stderr)


# ---- the sample ledger ------------------------------------------------------------------------------------------------------------------

def ago(minutes):
    return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=minutes)).isoformat()


def git(project, *args):
    subprocess.run(['git', '-C', str(project), *args], check=True, capture_output=True)


def contract(title, goal, output, quote):
    return {'schema_version': 2, 'title': title, 'size': 'S', 'origin': {'by': 'owner', 'at': ago(180)[:10], 'quote': quote},
            'understanding': {'restated_goal': goal, 'target': {'repo': '.', 'ref': 'HEAD', 'paths': ['app.py']},
                              'assumptions': [], 'confidence': 'high', 'unknowns': []},
            'preconditions': [{'id': 'P1', 'check': 'path_exists', 'args': {'path': 'app.py'}, 'why': 'The file to change is there.'}],
            'output': [output], 'scope': {'owned': ['app.py']}, 'non_goals': ['No change to the public API.'],
            'items': [{'id': 'I1', 'title': output, 'tier': 'must', 'milestone': 'M1', 'source': 'origin'}],
            'milestones': [{'id': 'M1', 'title': 'The new test passes.', 'covers': ['O1'],
                            'verifier': {'type': 'command', 'config': {'argv': [sys.executable, '-c', 'print("ok")']}}}],
            'budget': {'max_calls': 40, 'time': 90}, 'attention': {'questions': 1}, 'profile_version': None}


class Sample:
    """The invented ledger: two proposed plans (one with a question, one with an observed lead session) and two worker jobs."""

    def __init__(self, work):
        from onecrew import control_core, ledger as core
        from onecrew.ledger import Ledger
        from onecrew.snapshots import Snapshots
        from onecrew.v2 import plan as plans
        self.core, self.plans = core, plans
        self.project = work / 'shop-app'
        self.project.mkdir(parents=True)
        git(self.project, 'init', '-q')
        git(self.project, 'config', 'user.name', 'Sample')
        git(self.project, 'config', 'user.email', 'sample')
        (self.project / 'app.py').write_text('def login(user):\n    return user.name\n', encoding='utf-8')
        git(self.project, 'add', '.')
        git(self.project, 'commit', '-q', '-m', 'base')
        self.state = work / 'ledger'
        self.ledger = Ledger(self.project, self.state)
        self.store = Snapshots(self.state)

        plans.propose(self.ledger, 'order-export', contract(
            'Add CSV export to the orders page', 'Let the shop download its orders as a CSV file.',
            'A CSV file with one row per order', 'I want to download the orders as a spreadsheet.'), 'claude')
        self.ledger.create_request(self.task_of('order-export'), 'columns', {
            'schema_version': 1, 'question': 'Which columns should the export contain?', 'reason': 'The file format must be fixed first.',
            'impact': 'The export step waits for your answer.',
            'options': [{'id': 'short', 'label': 'Order number, date and total'}, {'id': 'full', 'label': 'Every order field'}],
            'recommendation': 'short', 'action': {'type': 'owner-choice', 'parameters': {}}})
        plans.propose(self.ledger, 'search-speed', contract(
            'Speed up product search', 'Make product search answer quickly with a large catalog.',
            'Search results in under one second', 'Product search feels slow.'), 'claude')
        self.observe('search-speed')

        control_core.migrate(self.ledger)
        self.db = sqlite3.connect(self.state / 'ledger.sqlite3', isolation_level=None)
        try:
            self.checkout_job()
            self.login_job()
        finally:
            self.db.close()
        (self.state / 'tracking.json').write_text(json.dumps({'lang': 'en'}), encoding='utf-8')

    def task_of(self, name):
        with self.ledger.transaction() as conn:
            return self.plans.anchor_events(self.ledger, conn, name)['task_id']

    def observe(self, name):
        """The hook observations of one lead session with three sub-agents and a background command."""
        task, session = self.task_of(name), 'search-speed-session'

        def row(minutes, observation, **fields):
            with self.ledger.transaction(write=True) as conn:
                self.plans.emit(self.ledger, conn, task, 'hook.observed',
                                dict(fields, observation=observation, session=session, recorded_at=ago(minutes)))

        def tool(minutes, name_, **fields):
            row(minutes, 'tool_call', tool=name_, hook='PreToolUse', tool_use_id=f'{name_}-{minutes}', **fields)

        def start(minutes, agent, kind, summary):
            tool(minutes + 0.1, 'Agent', summary=summary)
            row(minutes, 'subagent_start', agent_id=agent, agent_type=kind)

        row(52, 'session_start')
        tool(50, 'Read')
        tool(48, 'Grep')
        start(46, 'explorer', 'Explore', 'Find where product search is slow')
        tool(44, 'Read', agent_id='explorer', agent_type='Explore')
        tool(41, 'Grep', agent_id='explorer', agent_type='Explore')
        row(38, 'subagent_stop', agent_id='explorer', agent_type='Explore')
        tool(36, 'Edit')
        start(33, 'tester', 'general-purpose', 'Write a timing test for search')
        tool(31, 'Write', agent_id='tester', agent_type='general-purpose')
        tool(28, 'Bash', agent_id='tester', agent_type='general-purpose')
        row(26, 'background_shell', tool='Bash', label='Run the search timing test')
        row(22, 'subagent_stop', agent_id='tester', agent_type='general-purpose')
        tool(18, 'Edit')
        start(12, 'reviewer', 'general-purpose', 'Review the new search index')
        tool(9, 'Read', agent_id='reviewer', agent_type='general-purpose')
        tool(5, 'Bash')

    # -- worker jobs: the same records a parallel run and its QA leave behind --

    def blob(self, value):
        return self.store.blob(self.core.canonical(value).encode())

    def add_task(self, task, title, minutes):
        payload = {'title': title, 'owned_execution': {'provider': 'claude', 'contract': {
            'goal': title, 'authorized_by': {'source': 'request relayed by Claude'}}}}
        self.db.execute('INSERT INTO tasks(id,project_id,project_path,request_key,revision,payload,created_at,deadline) VALUES(?,?,?,?,?,?,?,?)',
                        (task, self.ledger.project_id, self.ledger.project_path, task, 'r', json.dumps(payload), ago(minutes), ago(-600)))

    def event(self, task, kind, payload, minutes):
        self.db.execute('INSERT INTO events(task_id,kind,payload,created_at) VALUES(?,?,?,?)', (task, kind, json.dumps(payload), ago(minutes)))

    def configure(self, task, cfg, status='completed'):
        self.db.execute('INSERT INTO executions(task_id,revision,status,configuration) VALUES(?,?,?,?)', (task, 'r', status, json.dumps(cfg)))

    def attempt(self, task, key, operation, minutes, status='settled'):
        result = '{"exit_code":0,"tree_stopped":true}' if status == 'settled' else None
        self.db.execute('INSERT INTO attempts(id,task_id,request_key,operation,operation_hash,generation,status,charged,result,created_at,updated_at) '
                        'VALUES(?,?,?,?,?,1,?,1,?,?,?)', (key, task, key, json.dumps(operation), self.core.content_hash(operation), status,
                                                           result, ago(minutes), ago(minutes)))

    def checkout_job(self):
        """A job whose worker is still running."""
        title = 'Update the checkout page layout'
        self.add_task('job-checkout', title, 25)
        self.configure('job-checkout', {'mode': 'artifact_lab', 'profile': {'provider': 'claude'}}, 'running')
        self.event('job-checkout', 'entry.note', {'kind': 'decision', 'summary': 'Keep the current payment form fields.',
                                                   'provenance': {'source': 'claude'}}, 20)
        self.event('job-checkout', 'workflow.checkpoint', {'phase': 'running', 'verification': 'pending', 'acceptance': 'not_requested',
                                                            'worker': {'provider': 'claude'}, 'receipts': []}, 18)

    def login_job(self):
        """A finished job: two workers, their diffs, the merge and two QA rounds."""
        task, commit = 'job-login', hashlib.sha1(b'shop-app sample merge').hexdigest()
        self.add_task(task, 'Fix the login error', 95)
        units = [{'provider': 'claude', 'file': 'login.py', 'assignment': 'Handle an unknown user without crashing.',
                  'summary': 'Return nothing for an unknown user'},
                 {'provider': 'claude', 'file': 'test_login.py', 'assignment': 'Add a test for the unknown user case.',
                  'summary': 'Test the unknown user case'}]
        texts = {'login.py': (b'def login(user):\n    return user.name\n',
                              b'def login(user):\n    if user is None:\n        return None\n    return user.name\n'),
                 'test_login.py': (b'from login import login\n',
                                   b'from login import login\n\ndef test_unknown_user():\n    assert login(None) is None\n')}
        self.configure(task, {'mode': 'parallel_artifact_lab', 'units': units, 'max_parallel': 2,
                              'profile': {'provider': 'claude'}, 'external_lead_session': LEAD})
        before = {name: self.store.blob(old) for name, (old, _new) in texts.items()}
        base = self.store.save({'version': 1, 'head': None, 'parent': None, 'source': 'sample',
                                'files': {name: {'working': key, 'index': []} for name, key in before.items()}})
        snapshot, outputs, packets, refs = base, [], [], []
        for number, unit in enumerate(units):
            provider, path = unit['provider'], unit['file']
            new = texts[path][1]
            after = self.store.blob(new)
            snapshot = self.store.overlay(snapshot, {path: new}, [path])
            attempt = f'attempt-{number}-{provider}'          # both workers are Claude, so the number keeps the two apart
            operation = {'unit': f'work:{number}', 'stage': 'artifact-implementation', 'provider': provider, 'owned': [path],
                         'model': 'sample', 'base_sha256': before[path]}
            self.attempt(task, attempt, operation, 90 - number)
            receipt = {'root_task': task, 'attempt': attempt, 'operation': operation, 'provider': provider, 'candidate_path': path,
                       'candidate_blob': after, 'candidate_sha256': after, 'from_sha256': before[path], 'tree_stopped': True,
                       'exit_code': 0, 'started_at': ago(88 - number), 'ended_at': ago(75 - number)}
            key = self.blob(receipt)
            outputs.append({'revision': snapshot, 'base': base, 'stage': operation['unit'], 'attempt': attempt, 'file': path,
                            'provider': provider, 'file_sha256': after, 'receipt_blob': key,
                            'summary': unit['summary']})
            envelope = dict(receipt, receipt_blob=key)
            digest = hashlib.sha256(json.dumps(envelope, indent=2).encode()).hexdigest()
            packets.append({'provider': provider, 'attempt': attempt, 'sha256': digest, 'body': envelope})
            refs.append({'provider': provider, 'attempt': attempt, 'file': path, 'source_sha256': after, 'receipt_sha256': digest})
        self.event(task, 'workflow.checkpoint', {'phase': 'completed', 'verification': 'passed', 'acceptance': 'not_requested',
                                                  'mode': 'parallel_artifact_lab', 'snapshot': snapshot, 'outputs': outputs,
                                                  'lab_receipts': {'merge_commit': commit, 'merge_receipt_sha256': 'f' * 64}}, 70)
        first = self.first_qa(task, commit, snapshot, packets, refs)
        self.second_qa(task, commit, snapshot, packets, first)

    def first_qa(self, root, commit, snapshot, packets, refs):
        job, hashes = 'job-login-qa', [p['sha256'] for p in packets]
        self.add_task(job, 'Check the login fix', 65)
        packet = self.blob({'task': root, 'commit': commit, 'lead_session': LEAD, 'receipts': packets})
        assignment = self.blob({'action': 'dispatch_qa', 'assignment': 'Check both files and run the login test.', 'commit': commit,
                                'packet_sha256': packet, 'receipt_sha256': hashes})
        summary = 'The test run output is missing. Please attach it.'
        result = self.blob({'job': job, 'original_task': root, 'commit': commit, 'lead_session': LEAD, 'session': QA,
                            'verdict': 'INCONCLUSIVE', 'status': 'completed', 'summary': summary, 'receipt_sha256': hashes,
                            'receipts': refs, 'assignment_sha256': assignment, 'packet_sha256': packet})
        self.finish_qa(job, {'mode': 'qa_round2_lab', 'original_task': root, 'merged_commit': commit, 'lead_session': LEAD,
                             'packet_sha256': packet, 'worker_receipts': hashes}, commit, snapshot,
                       {'packet.json': packet, 'assignment.json': assignment, 'qa-result.json': result}, result,
                       'INCONCLUSIVE', 'inconclusive', 55, {'original_task': root})
        return result

    def second_qa(self, root, commit, snapshot, packets, first):
        job = 'job-login-recheck'
        self.add_task(job, 'Check the login fix again', 45)
        assignment = {'action': 'reassign_qa', 'assignment': 'Run the login test and attach its output.', 'lead_session': LEAD,
                      'qa_session': QA, 'prior_qa_sha256': first, 'commit': commit}
        reply = {'job': job, 'commit': commit, 'session': QA, 'attempt': job + '-attempt',
                 'decision': {'commit': commit, 'verdict': 'PASS', 'summary': 'The login test passes on the merged result.'}}
        proofs = {'assignment.json': self.blob(assignment), 'qa-reply.json': self.blob(reply)}
        self.finish_qa(job, {'mode': 'qa_recheck_lab', 'implementation_task': root, 'prior_qa_task': 'job-login-qa', 'commit': commit,
                             'lead_session': LEAD, 'qa_session': QA, 'prior_qa_receipt_sha256': first}, commit, snapshot, proofs,
                       proofs['qa-reply.json'], 'PASS', 'record_qa_pass', 35, None)

    def finish_qa(self, job, cfg, commit, snapshot, proofs, result, verdict, action, minutes, extra):
        attempt = job + '-attempt'
        self.configure(job, cfg)
        self.attempt(job, attempt, {'commit': commit, 'session': QA, 'provider': 'claude',
                                    'assignment_sha256': proofs['assignment.json']}, minutes + 5)
        proofs['lead-return.json'] = self.blob({'status': 'received', 'decision': action, 'session': LEAD, 'qa_session': QA,
                                                'commit': commit, 'qa_result_sha256': result, 'summary': 'The lead received the evidence.'})
        checkpoint = {'phase': 'completed', 'mode': cfg['mode'], 'snapshot': snapshot, 'candidate_commit': commit, 'qa_verdict': verdict,
                      'lead_decision': action, 'lab_receipts': proofs}
        if extra:
            checkpoint.update(extra, qa_attempts={'verdict': {'attempt_id': attempt}})
        else:
            checkpoint['qa_attempt'] = attempt
        self.event(job, 'workflow.checkpoint', checkpoint, minutes)


# ---- the browser (DevTools protocol over a websocket on 127.0.0.1) -----------------------------------------------------------------------

class Browser:
    def __init__(self, profile):
        exe = next((path for path in EDGE if Path(path).is_file()), None)
        if not exe:
            raise SystemExit('Microsoft Edge was not found.')
        self.sock = None
        self.number = 0
        self.process = subprocess.Popen(
            [exe, '--headless=new', '--remote-debugging-address=127.0.0.1', '--remote-debugging-port=0', f'--user-data-dir={profile}',
             '--no-first-run', '--no-default-browser-check', '--disable-background-networking', '--disable-component-update',
             '--disable-sync', '--disable-extensions', '--no-proxy-server', '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1',
             '--hide-scrollbars', '--force-device-scale-factor=1', 'about:blank'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            self._connect(Path(profile) / 'DevToolsActivePort')
        except BaseException:
            self.close()
            raise

    def _connect(self, marker):
        end = time.monotonic() + 60
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        target = None
        while target is None:
            if time.monotonic() > end:
                raise SystemExit('The browser did not open its debugging port.')
            try:
                port = int(marker.read_text().split()[0])
                with opener.open(f'http://127.0.0.1:{port}/json/list', timeout=5) as answer:
                    target = next((t for t in json.load(answer) if t['type'] == 'page'), None)
            except (OSError, ValueError, IndexError):
                pass
            time.sleep(0.2)
        path = '/' + target['webSocketDebuggerUrl'].split('/', 3)[3]
        self.sock = socket.create_connection(('127.0.0.1', port), timeout=60)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall((f'GET {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
                           f'Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n').encode())
        self.stream = self.sock.makefile('rb')
        if b'101' not in self.stream.readline():
            raise SystemExit('The browser refused the debugging connection.')
        while self.stream.readline() not in (b'\r\n', b''):
            pass

    def _send(self, data, opcode=1):
        mask = os.urandom(4)
        n = len(data)
        head = bytes([0x80 | opcode])
        head += bytes([0x80 | n]) if n < 126 else (bytes([0xFE]) + struct.pack('>H', n) if n < 65536 else bytes([0xFF]) + struct.pack('>Q', n))
        self.sock.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def _receive(self):
        message = b''
        while True:
            head = self.stream.read(2)
            if len(head) < 2:
                raise SystemExit('The browser closed the debugging connection.')
            n = head[1] & 0x7F
            if n == 126:
                n = struct.unpack('>H', self.stream.read(2))[0]
            elif n == 127:
                n = struct.unpack('>Q', self.stream.read(8))[0]
            data = self.stream.read(n)
            opcode = head[0] & 0x0F
            if opcode == 9:
                self._send(data, 10)
                continue
            if opcode == 8:
                raise SystemExit('The browser closed the debugging connection.')
            if opcode in (0, 1):
                message += data
                if head[0] & 0x80:
                    return json.loads(message)

    def call(self, method, **params):
        self.number += 1
        self._send(json.dumps({'id': self.number, 'method': method, 'params': params}).encode())
        while True:
            answer = self._receive()
            if answer.get('id') == self.number:
                if 'error' in answer:
                    raise SystemExit(f'{method}: {answer["error"]}')
                return answer.get('result', {})

    def js(self, expression):
        answer = self.call('Runtime.evaluate', expression=expression, returnByValue=True)
        if 'exceptionDetails' in answer:
            raise SystemExit(f'Page script failed: {expression}')
        return answer['result'].get('value')

    def wait(self, expression, seconds=60):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if self.js(f'document.readyState==="complete"&&!!({expression})'):
                time.sleep(0.6)
                return
            time.sleep(0.2)
        raise SystemExit(f'The page never showed: {expression}')

    def size(self, height):
        self.call('Emulation.setDeviceMetricsOverride', width=WIDTH, height=height, deviceScaleFactor=1, mobile=False)

    def open(self, url, ready):
        self.call('Page.navigate', url=url)
        time.sleep(0.3)
        self.wait(ready)

    def shot(self):
        from PIL import Image
        data = base64.b64decode(self.call('Page.captureScreenshot', format='png')['data'])
        return Image.open(io.BytesIO(data)).convert('RGB')

    def dom(self):
        return self.js('document.documentElement.outerHTML')

    def centre(self, element):
        """Scroll nothing; the middle of the element the expression returns, in page pixels."""
        return self.js(f'(function(){{var r=({element}).getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]}})()')

    def close(self):
        try:
            if self.sock:
                self.sock.settimeout(10)
                self.call('Browser.close')
        except (OSError, SystemExit, ValueError):
            pass
        finally:
            if self.sock:
                self.sock.close()
            try:
                self.process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                subprocess.run(['taskkill', '/PID', str(self.process.pid), '/T', '/F'], capture_output=True)
                self.process.wait(timeout=15)


# ---- pictures ----------------------------------------------------------------------------------------------------------------------------

def save_png(image, path):
    image.save(path, optimize=True)
    if path.stat().st_size > 390_000:
        image.quantize(colors=256).save(path, optimize=True)


def pointer(image, at):
    from PIL import ImageDraw
    picture = image.copy()
    x, y = at
    shape = [(x, y), (x, y + 24), (x + 6, y + 18), (x + 11, y + 29), (x + 16, y + 27), (x + 11, y + 16), (x + 19, y + 16)]
    ImageDraw.Draw(picture).polygon(shape, fill=(255, 255, 255), outline=(0, 0, 0), width=2)
    return picture


def ring(image, at):
    from PIL import ImageDraw
    picture = image.copy()
    x, y = at
    ImageDraw.Draw(picture).ellipse((x - 22, y - 22, x + 22, y + 22), outline=(230, 120, 0), width=4)
    return pointer(picture, at)


def glide(image, start, end, steps=5):
    """(frame, milliseconds) of a pointer moving to `end` and clicking there."""
    frames = []
    for n in range(1, steps + 1):
        at = (start[0] + (end[0] - start[0]) * n / steps, start[1] + (end[1] - start[1]) * n / steps)
        frames.append((pointer(image, at), 130))
    frames.append((ring(image, end), 350))
    return frames


def save_gif(frames, path):
    from PIL import Image
    pictures = [image.resize((GIF_WIDTH, round(image.height * GIF_WIDTH / image.width)), Image.LANCZOS)
                .quantize(colors=128, dither=Image.Dither.NONE) for image, _ in frames]
    pictures[0].save(path, save_all=True, append_images=pictures[1:], duration=[ms for _, ms in frames], loop=0, optimize=True)


def capture(browser, url, out):
    doms = out / 'dom'
    doms.mkdir(parents=True, exist_ok=True)

    def snap(name):
        """A screenshot together with the DOM of the page as it is at that moment: the only way a picture is taken."""
        image = browser.shot()
        (doms / f'{name}.html').write_text(browser.dom(), encoding='utf-8')
        return image

    listed = 'document.querySelector("#list").children.length && document.querySelector("#activityjobs").textContent.includes("Fix the login error")'
    job_link = ('Array.from(document.querySelectorAll("#activityjobs a,#activityjobs button,#activityjobs [role=button],#activityjobs li"))'
                '.find(e=>e.textContent.includes("Fix the login error"))')
    job_page = 'document.querySelector("#task-activity .chain-flow")'
    corner = (WIDTH * 0.6, 500)

    # the work list
    browser.size(860)
    browser.open(url + '?lang=en', listed)
    listing = snap('jobs-tab')
    save_png(listing, out / 'jobs-tab.png')

    # open a job, then look deeper
    target = browser.centre(job_link)
    frames = [(listing, 900)] + glide(listing, corner, target)
    browser.js(f'({job_link}).click()')
    browser.wait(job_page)
    page = snap('job-page')
    frames.append((page, 1100))
    diff = 'Array.from(document.querySelectorAll("#task-activity details>summary")).find(e=>e.textContent.includes("login.py"))'
    spot = browser.centre(diff)
    frames += glide(page, target, spot)
    browser.js(f'({diff}).click()')
    time.sleep(0.8)
    frames.append((pointer(snap('job-diff-open'), spot), 1800))
    save_gif(frames, out / 'open-job-deep-view.gif')
    browser.size(1360)                      # a taller view for the still picture: the outcome, the dispatch and the diff together
    browser.js('window.scrollTo(0,0)')
    time.sleep(0.8)
    save_png(snap('job-deep-view'), out / 'job-deep-view.png')

    # the lead session and its sub-agents
    browser.size(1000)
    browser.open(url + 'sessions?plan=search-speed&lang=en', 'document.querySelector(".gantt, [data-lanes] svg")')
    save_png(snap('sessions-subagents'), out / 'sessions-subagents.png')

    # the language switch
    browser.size(860)
    browser.open(url + '?lang=en', listed)
    english = snap('language-start')
    to_vi = 'document.querySelector("[data-lang=vi]")'
    vi_at = browser.centre(to_vi)
    frames = [(english, 900)] + glide(english, corner, vi_at)
    browser.js(f'({to_vi}).click()')
    time.sleep(0.5)
    browser.wait(listed + '&&location.search.includes("lang=vi")')
    vietnamese = snap('language-vietnamese')
    save_png(vietnamese, out / 'language-switch.png')
    frames.append((pointer(vietnamese, vi_at), 1700))
    to_en = 'document.querySelector("[data-lang=en]")'
    en_at = browser.centre(to_en)
    frames += glide(vietnamese, vi_at, en_at, 3)
    browser.js(f'({to_en}).click()')
    time.sleep(0.5)
    browser.wait(listed + '&&location.search.includes("lang=en")&&document.documentElement.lang==="en"')
    frames.append((pointer(snap('language-english'), en_at), 1400))
    save_gif(frames, out / 'language-switch.gif')


def main():
    parser = argparse.ArgumentParser(description='Capture the README pictures from an invented sample ledger.')
    parser.add_argument('--out', required=True)
    parser.add_argument('--work', required=True)
    opts = parser.parse_args()
    out, base = Path(opts.out).resolve(), Path(opts.work).resolve()
    out.mkdir(parents=True, exist_ok=True)
    base.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix='capture-', dir=base))
    neutral = None
    try:
        isolate(work)
        sys.path.insert(0, str(ROOT))
        from onecrew.v2 import tracking_web
        # The pages carry the paths of the project and the ledger (also in parts that are not on screen), so these two do not go under
        # --work, which may sit in a user folder: they get a temporary folder of their own with a neutral name, removed below.
        neutral = Path(tempfile.mkdtemp(prefix='sample-', dir=os.environ.get('SystemDrive', 'C:') + os.sep))
        sample = Sample(neutral)
        server = tracking_web.make_server(sample.state, host='127.0.0.1', port=0)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            browser = Browser(work / 'browser')
            try:
                capture(browser, tracking_web.url_of(server), out)
            finally:
                browser.close()
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=10)
    finally:
        if neutral:
            remove(neutral)
        remove(work)
    print('Captured:', ', '.join(sorted(p.name for p in out.glob('*.png')) + sorted(p.name for p in out.glob('*.gif'))))
    return 0


if __name__ == '__main__':
    sys.exit(main())
