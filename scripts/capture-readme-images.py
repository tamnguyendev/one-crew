"""Capture the README pictures of the tracking page from an invented sample ledger.

    python scripts/capture-readme-images.py --out docs/images --work <scratch folder>

Everything shown is invented here (project "shop-app" and its tasks), and only what an ordinary user of the hooks has: plans under contract
and observed sessions, no `sandbox run` job. The page is served by the code of this checkout, in this process, on 127.0.0.1; a headless Edge photographs it and Pillow joins the GIF frames. <out> receives three PNG, two GIF (open-job-deep-view.gif, and the shorter
tracking-page.gif of the README: two tasks that need you, one question, the Claude sessions) and dom/*.html (the DOM of every
captured page). Nothing is approved or accepted. The machine folders the page looks at and the browser profile live under --work; the sample
project and ledger live in a temporary folder at the root of the system drive, so that no user folder shows in a page. Both are removed at
the end; the server and the browser are stopped even when a step fails.
"""
import argparse
import base64
import datetime as dt
import io
import json
import os
import shutil
import socket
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
SHORT_GIF_WIDTH = 1000


def isolate(work):
    """Point every per-user folder OneCrew or Git would read into `work`. Session markers of the caller are left as they are."""
    for name in ('LOCALAPPDATA', 'APPDATA', 'USERPROFILE', 'HOME', 'ONECREW_HOST_HOME', 'ONECREW_LEASE_HOME', 'CLAUDE_CONFIG_DIR'):
        folder = work / 'machine' / name.lower()
        folder.mkdir(parents=True, exist_ok=True)
        os.environ[name] = str(folder)
    # Edge refuses its debugging port when Windows finds no local app data folder under USERPROFILE.
    (work / 'machine' / 'userprofile' / 'AppData' / 'Local').mkdir(parents=True, exist_ok=True)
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
    """The invented ledger: two proposed plans, one with a question and one with an observed lead session."""

    def __init__(self, work):
        from onecrew.ledger import Ledger
        from onecrew.v2 import plan as plans
        self.plans = plans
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
        (self.state / 'tracking.json').write_text(json.dumps({'lang': 'en'}), encoding='utf-8')

    def task_of(self, name):
        with self.ledger.transaction() as conn:
            return self.plans.anchor_events(self.ledger, conn, name)['task_id']

    def observe(self, name):
        """The hook observations of one lead session with three sub-agents and a background command. The plan still waits for approval, so
        they only investigate: they read, search and measure, and edit nothing."""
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
        tool(36, 'Read')
        start(33, 'timer', 'general-purpose', 'Measure how long search takes today')
        tool(31, 'Read', agent_id='timer', agent_type='general-purpose')
        tool(28, 'Bash', agent_id='timer', agent_type='general-purpose')
        row(26, 'background_shell', tool='Bash', label='Time the current search on a large catalog')
        row(22, 'subagent_stop', agent_id='timer', agent_type='general-purpose')
        tool(18, 'Grep')
        start(12, 'reader', 'general-purpose', 'Read how the catalog is indexed today')
        tool(9, 'Read', agent_id='reader', agent_type='general-purpose')
        tool(5, 'Bash')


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


def glide(image, start, end, steps=5, ms=130):
    """(frame, milliseconds) of a pointer moving to `end` and clicking there."""
    frames = []
    for n in range(1, steps + 1):
        at = (start[0] + (end[0] - start[0]) * n / steps, start[1] + (end[1] - start[1]) * n / steps)
        frames.append((pointer(image, at), ms))
    frames.append((ring(image, end), 350))
    return frames


def save_gif(frames, path, width=GIF_WIDTH, keys=(0, -1)):
    """Join the frames; the shared palette is taken from the frames of `keys` (default: the first and the last)."""
    from PIL import Image
    pictures = [image.resize((width, round(image.height * width / image.width)), Image.LANCZOS) for image, _ in frames]
    # One palette for all frames: the most used colours of the first and the last screen that are not near one already taken. The flat
    # backgrounds stay exact and the small coloured marks of the last screen keep their colours (a per-frame median cut loses them).
    both = Image.new('RGB', (width, sum(pictures[k].height for k in keys)))
    top = 0
    for k in keys:
        both.paste(pictures[k], (0, top))
        top += pictures[k].height
    chosen = []
    for _, colour in sorted(both.getcolors(both.width * both.height), reverse=True):
        if all(sum((a - b) ** 2 for a, b in zip(colour, other)) > 40 for other in chosen):
            chosen.append(colour)
            if len(chosen) == 256:
                break
    palette = Image.new('P', (1, 1))
    palette.putpalette([value for colour in chosen for value in colour])
    pictures = [picture.quantize(palette=palette, dither=Image.Dither.NONE) for picture in pictures]
    pictures[0].save(path, save_all=True, append_images=pictures[1:], duration=[ms for _, ms in frames], loop=0, optimize=True)


def capture(browser, url, out):
    doms = out / 'dom'
    doms.mkdir(parents=True, exist_ok=True)

    def snap(name):
        """A screenshot together with the DOM of the page as it is at that moment: the only way a picture is taken."""
        image = browser.shot()
        (doms / f'{name}.html').write_text(browser.dom(), encoding='utf-8')
        return image

    listed = 'document.querySelector("#list").children.length && document.querySelector("#activityagents").textContent.includes("search-speed")'
    row = 'Array.from(document.querySelectorAll("#list [data-k]")).find(e=>e.textContent.includes("search-speed:"))'
    contract_page = 'document.querySelector("#detail [data-cac-ben]") && document.querySelector("#detail .deep")'
    timeline = 'document.querySelector(".gantt, [data-lanes] svg")'
    corner = (WIDTH * 0.6, 500)

    def section(label):
        return f'Array.from(document.querySelectorAll("#detail .deep summary")).find(e=>e.textContent.includes("{label}"))'

    def scroll(frames, element, top, hold):
        """Scroll the page in three steps until the element is `top` pixels under the top of the window, then hold that frame."""
        start = browser.js('window.scrollY')
        end = browser.js('Math.round(Math.max(0,Math.min(document.documentElement.scrollHeight-innerHeight,'
                         f'({element}).getBoundingClientRect().top+scrollY-{top})))')
        for n in range(1, 4):
            browser.js(f'window.scrollTo(0,{start + (end - start) * n / 3})')
            time.sleep(0.3)
            frames.append((snap('contract-scroll'), hold if n == 3 else 120))

    def click(frames, element, ready, name):
        """Move the pointer to the element, click it, and add the page it leads to with the pointer still on the spot."""
        spot = browser.centre(element)
        frames += glide(frames[-1][0], corner, spot)
        browser.js(f'({element}).click()')
        browser.wait(ready)
        frames.append((pointer(snap(name), spot), 700))

    # the work list
    browser.size(860)
    browser.open(url + '?lang=en', listed)
    listing = snap('jobs-tab')
    save_png(listing, out / 'jobs-tab.png')

    # open a contract and read it from what needs you down to the Claude sessions that worked on it
    frames = [(listing, 1200)]
    click(frames, row, contract_page, 'contract-page')
    frames[-1] = (snap('contract-page'), 2600)                      # what needs you and the next step, without the pointer
    scroll(frames, 'document.querySelector("#detail [data-cac-ben]")', 70, 2400)
    checks = section('Milestones and checks')
    scroll(frames, checks, 300, 700)
    click(frames, checks, f'({checks}).parentElement.innerText.includes("Milestones of the task")', 'contract-checks')
    scroll(frames, checks, 90, 2600)
    sessions = section('Claude sessions that worked on it')
    link = 'document.querySelector("#detail .deep a.golink[href*=sessions]")'
    scroll(frames, sessions, 420, 500)
    click(frames, sessions, f'{link} && {link}.getBoundingClientRect().height>0', 'contract-sessions')
    scroll(frames, sessions, 420, 1800)
    click(frames, link, timeline, 'contract-timeline')
    frames[-1] = (snap('contract-timeline'), 2800)
    save_gif(frames, out / 'open-job-deep-view.gif')

    # the short animation of the README: what needs you (the list, one question), then what Claude and its sub-agents did
    browser.size(860)
    browser.open(url + '?lang=en', listed)
    quick, keys = [(snap('tracking-list'), 1400)], [0]
    text = 'document.querySelector("#detail").innerText'

    def go(element, ready, name, hold):
        spot = browser.centre(element)
        quick.extend(glide(quick[-1][0], corner, spot, steps=3, ms=90))
        browser.js(f'({element}).click()')
        browser.wait(ready)
        keys.append(len(quick))
        quick.append((snap(name), hold))

    go(row.replace('search-speed', 'order-export'), f'{text}.includes("Which columns")', 'tracking-question', 2800)
    go(row, f'{text}.includes("Speed up product search") && !{text}.includes("could not be read yet")', 'tracking-approve', 2000)
    go('Array.from(document.querySelectorAll("#detail a")).find(a=>a.textContent.trim()==="Claude sessions")', timeline, 'tracking-sessions', 3000)
    save_gif(quick, out / 'tracking-page.gif', SHORT_GIF_WIDTH, keys)

    # the still picture: the whole contract page, with its milestones and checks open
    browser.size(860)
    browser.open(url + '?lang=en', listed)
    browser.js(f'({row}).click()')
    browser.wait(contract_page)
    browser.js(f'({checks}).click()')
    browser.wait(f'({checks}).parentElement.innerText.includes("Milestones of the task")')
    browser.size(browser.js('Math.ceil(document.querySelector("#detail").getBoundingClientRect().bottom+scrollY)') + 16)
    browser.js('window.scrollTo(0,0)')
    time.sleep(0.8)
    save_png(snap('job-deep-view'), out / 'job-deep-view.png')

    # the lead session and its sub-agents
    browser.size(1000)
    browser.open(url + 'sessions?plan=search-speed&lang=en', timeline)
    save_png(snap('sessions-subagents'), out / 'sessions-subagents.png')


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
