"""Capture the README picture "a call outside the plan is refused" from an invented sample project.

    python scripts/capture-readme-benefits.py --out docs/images --work <scratch folder>

Everything shown is invented here: project "shop-app", plan "login-fix" that lets Claude change login.py only, and a call in which Claude asks
to edit payments.py. The plan is a dictionary built in memory, in the state the hooks read it (a plan under way, mode enforce); nothing is
approved, accepted or recorded in any ledger, and no real ledger is read. The call is judged by `hook_cli.judge_call` of this checkout and the
text it prints on its error stream is kept as it is: <out>/benefit-blocked.txt holds it verbatim and <out>/benefit-blocked.png shows it in a
terminal-like window (a headless Edge photographs a small page that only wraps the text; this script adds one dim caption line of its own).
<out> receives these two files and nothing else. The machine folders the hook looks at and the browser profile live under --work; the sample
project lives in a temporary folder at the root of the system drive with a neutral name, so that no user folder shows anywhere. Both are
removed at the end; the browser is stopped even when a step fails.
"""
import argparse
import base64
import contextlib
import html
import io
import json
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
EDGE = (r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe', r'C:\Program Files\Microsoft\Edge\Application\msedge.exe')
WIDTH = 1200
PROJECT, PLAN, ALLOWED, ASKED = 'shop-app', 'login-fix', 'login.py', 'payments.py'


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
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1', PYTHONDONTWRITEBYTECODE='1')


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


def git(project, *args):
    subprocess.run(['git', '-C', str(project), *args], check=True, capture_output=True)


# ---- the sample call, judged by the hook of this checkout -------------------------------------------------------------------------------

def blocked_message(neutral):
    """Build the sample project and judge the call of Claude on it; returns (exit code, the text the hook printed on its error stream)."""
    from onecrew.v2 import active_plan, hook_cli
    project = neutral / PROJECT
    project.mkdir(parents=True)
    git(project, 'init', '-q')
    git(project, 'config', 'user.name', 'Sample')
    git(project, 'config', 'user.email', 'sample')
    (project / ALLOWED).write_text('def login(user):\n    return user.name\n', encoding='utf-8')
    (project / ASKED).write_text('def pay(order):\n    return order.total\n', encoding='utf-8')
    git(project, 'add', '.')
    git(project, 'commit', '-q', '-m', 'base')
    state = neutral / 'ledger'
    state.mkdir()
    plan = {'schema_version': 1, 'plan': PLAN, 'revision': 1, 'status': 'approved', 'mode': 'enforce', 'title': 'Fix the login name',
            'owned': [ALLOWED], 'non_goals': ['No change to the public API.'], 'frozen_tests': [],
            'protected': list(active_plan.DEFAULT_PROTECTED) + [str(state / 'plans'), str(state)],
            'scratch': active_plan.scratch_places(project), 'bash_deny': list(active_plan.DEFAULT_BASH_DENY),
            'project': str(project), 'state_root': str(state)}
    event = {'session_id': 'sample-session', 'cwd': str(project), 'hook_event_name': 'PreToolUse', 'tool_name': 'Edit', 'tool_use_id': 'toolu_sample1',
             'tool_input': {'file_path': str(project / ASKED), 'old_string': 'return order.total', 'new_string': 'return order.total * 2'}}
    hook_cli.note_call(event)
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = hook_cli.judge_call(plan, project, None, 'project', event, None)
    return code, err.getvalue()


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

    def show(self, page, ready):
        """Load a page given as text (a data address: the browser reaches no host) and wait until `ready` holds."""
        self.call('Page.navigate', url='data:text/html;charset=utf-8;base64,' + base64.b64encode(page.encode('utf-8')).decode())
        time.sleep(0.3)
        self.wait(ready)

    def shot(self):
        from PIL import Image
        data = base64.b64decode(self.call('Page.captureScreenshot', format='png')['data'])
        return Image.open(io.BytesIO(data)).convert('RGB')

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


# ---- the picture -------------------------------------------------------------------------------------------------------------------------

def save_png(image, path):
    image.save(path, optimize=True)
    if path.stat().st_size > 390_000:
        image.quantize(colors=256).save(path, optimize=True)


PAGE = '''<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;background:#e9edf2}
body{padding:28px 32px;font-family:Consolas,"Cascadia Mono","Courier New",monospace}
#window{background:#14181f;border-radius:10px;overflow:hidden;box-shadow:0 6px 22px rgba(0,0,0,.25)}
#bar{background:#262c36;padding:11px 16px;display:flex;align-items:center;gap:8px;font:14px "Segoe UI",Arial,sans-serif;color:#aab3c0}
.dot{width:12px;height:12px;border-radius:50%;display:inline-block}
#body{padding:22px 26px 26px}
#ask{color:#7f8a9a;font-size:18px;line-height:1.5;white-space:pre-wrap;word-break:break-word;margin-bottom:16px}
#ask b{color:#c9d1dc;font-weight:600}
#text{color:#ffb4a8;font-size:23px;line-height:1.5;white-space:pre-wrap;word-break:break-word}
</style></head><body><div id="window"><div id="bar"><span class="dot" style="background:#ff5f57"></span><span class="dot" style="background:#febc2e"></span>
<span class="dot" style="background:#28c840"></span><span style="margin-left:10px">__TITLE__</span></div>
<div id="body"><div id="ask">__ASK__</div><div id="text">__TEXT__</div></div></div></body></html>'''


def picture(browser, text):
    ask = (f'<b>Claude</b> asks to edit <b>{html.escape(ASKED)}</b>. Plan <b>{html.escape(PLAN)}</b> '
           f'lets it change <b>{html.escape(ALLOWED)}</b> only. The hook answers with:')
    page = PAGE.replace('__TITLE__', html.escape(f'{PROJECT}  -  the hook refuses the call')).replace('__ASK__', ask)
    page = page.replace('__TEXT__', html.escape(text.rstrip('\n')))
    browser.size(400)
    browser.show(page, 'document.querySelector("#text").textContent.length>0')
    browser.size(browser.js('Math.ceil(document.querySelector("#window").getBoundingClientRect().bottom+scrollY)') + 28)
    time.sleep(0.5)
    return browser.shot()


def main():
    parser = argparse.ArgumentParser(description='Capture the README picture of a refused call from an invented sample project.')
    parser.add_argument('--out', default=str(ROOT / 'docs' / 'images'))
    parser.add_argument('--work', default=tempfile.gettempdir())
    opts = parser.parse_args()
    out, base = Path(opts.out).resolve(), Path(opts.work).resolve()
    out.mkdir(parents=True, exist_ok=True)
    base.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix='capture-', dir=base))
    neutral = None
    try:
        isolate(work)
        sys.path.insert(0, str(ROOT))
        # The project and the ledger path appear in the plan the hook reads, so they do not go under --work, which may sit in a user folder:
        # they get a temporary folder of their own with a neutral name, removed below.
        neutral = Path(tempfile.mkdtemp(prefix='sample-', dir=os.environ.get('SystemDrive', 'C:') + os.sep))
        code, text = blocked_message(neutral)
        lines = text.splitlines()
        if code != 2 or not 1 <= len(lines) <= 40 or ' plan (' not in text:
            raise SystemExit(f'The hook did not refuse the sample call as expected (exit {code}).')
        with open(out / 'benefit-blocked.txt', 'w', encoding='utf-8', newline='\n') as handle:
            handle.write(text)
        browser = Browser(work / 'browser')
        try:
            image = picture(browser, text)
        finally:
            browser.close()
        save_png(image, out / 'benefit-blocked.png')
    finally:
        if neutral:
            remove(neutral)
        remove(work)
    print('Captured: benefit-blocked.png, benefit-blocked.txt')
    return 0


if __name__ == '__main__':
    sys.exit(main())
