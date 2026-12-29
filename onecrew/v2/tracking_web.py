"""OBS-1: the local read-only tracking page (stdlib http.server on 127.0.0.1) over onecrew/v2/tracking.py.

GET only: `/` (the page, one file, no external resource), `/api/health`, `/api/overview`, `/api/task?plan=…`, `/api/evidence?plan=…&key=…`.
OBS-2C: `/api/overview?list=1&…` answers one page of the work list (tracking_list.page: stable order by creation seq, `floor`/`more` paging,
search and filters judged on the ledger, coverage); without a list parameter it is the full overview as before (the CLI, older pages).
Any other method is 405: the page has no control, and no request here can approve, answer, pause or resume a task. Each request reads the ledger
anew (sqlite read-only, no transaction kept between polls), so the page rebuilds from the durable source on every poll: a reconnect, a reopened
tab or a restarted server shows the same truth without a cursor to lose and without duplicating an event (the ledger's seq is the identity).

Closing the page or the server never stops a worker: workers are other processes that do not know this one exists. The server started by
`track open` runs detached; on a free port of the system (`--port 0`) it exits by itself after `idle_exit` seconds without a request.

Fixed address (URL9692, 25/11/2026; rev 3, owner 21:56 option 1): `track open` and `track serve` listen on `default_port(state_root)` unless
`--port` is given: the `port` of `<state root>/tracking.json` ({"port": N}) when that file has one, else DEFAULT_PORT (0: a free port of the
system, exactly as before URL9692; the real ledger gets 9692 by its own tracking.json). A server on a fixed port (not 0) started by
`track open` does not exit when idle (it stays until `track stop` or the machine stops). A fixed port that is already taken is never replaced
by another port: when what answers there is this ledger's own tracking server (same state root, wheel version and scope, asked on
/api/health) it is reused; anything else (another program, a tracking server of another ledger or version) is reported with the port and
the command stops (`busy_message`).

Server identity (P2 of 03/11): every server carries an `instance` nonce, its wheel version, its state root and its project scope in `/api/health`
and in the marker `<state_root>/tracking/server.json` that `track serve --announce` writes. `track open` reuses a server only when the marker's
URL answers with the SAME instance, version, state root and scope (`reusable`): a marker of an older wheel, a port taken over by another process
or a server of another ledger is never "opened successfully", and no process is ever killed to make room. Concurrent `track open` calls serialise
on `tracking/open.lock`, so one server is started and the marker is not lost. `track stop` stops only the server whose health matches the marker.

Page (UX of 03/11, docs/obs1/UX-OBS-1.vi.md): overview → task detail → timeline grouped by phần việc/attempt → evidence of one step; the detail is
rebuilt only when the ledger seq moved, and open sections, focus and scroll positions survive a rebuild; the project filter, the selection and the
URL agree; the status words of the model (tracking.OUTCOME_WORDS) are the badges; nothing on the page runs a command — the reply commands are
text to copy.

Detail state per selection (R4 of 03/11, Codex release review): the detail data is kept together with the selection it was fetched for
(`detailFor`) and is shown, repainted, copied from or used for evidence links only while that selection is the current one. Selecting another
task shows that task's heading with "đang tải chi tiết…" at once, never the previous task's content. A failed detail request (network error or
HTTP error status) of a task never loaded shows the selected task's heading, the error and no reply command; of the task already shown keeps its
data with a freshness warning next to the heading and marks every reply template as from that time. The header shows the overview connection
(#conn) and, separately, the freshness of the selected task's detail (#dconn). The out-of-order guard (detailToken + selection) covers the
success and the failure paths.

Detail reads (P2 of Codex's review of dev12): one read at a time for the selected task. A poll, or the same task selected again, waits for the
read in flight instead of replacing it (dev12 replaced a read older than 20 s, so answers slower than that were thrown away on every poll and
the pane said "đang tải" for ever). Each read is awaited up to DETAIL_TIMEOUT (45 s; the loading line counts the seconds); then it is
cancelled and the failure says so; after DETAIL_TRIES (3) timeouts with no answer shown in between, the page stops reading by itself and
offers a "Thử lại" button. Only an answer the page shows ends a series; a click on a task (the same one too) or the button starts a new one, and so does a reconnection of
the overview, once until an answer or such a click (so a connection that keeps dropping cannot put the button off for ever). Opening a row of
"Xem sâu" (again, or another one) is such a click too; a redraw that puts an already open row back is not, so it never starts a read. Quick failures
(network, HTTP) neither count nor end a series and are retried after the next overview poll as before. While a retry is in flight the status line and the header say "đang thử lại" with the seconds waited. Selecting another task or
closing the selection cancels the read in flight (a new selection never inherits a nearly expired read). The overview read is awaited up to
OVERVIEW_TIMEOUT (5 minutes): a slow overview keeps working as before, one that never answers turns the badge to "MẤT KẾT NỐI" instead of
leaving it green while nothing updates.

UIMOCK (plan of 23/11, the mockup approved on 19/11): the page is the shell (tracking_dashboard: four destinations with icons, i / ? / theme)
around a list on the left (one-line rows: status icon, short name, milestone cells, time since the last change; six status chips with
counts; the older filter form stays in the page, hidden, so an old filter link still opens) and the task on the right (title, a short line
with icons, four tiles Đầu ra / Còn tin được? / Bước tiếp / Bạn quyết, the reader's decisions, "Xem sâu" as eleven one-line rows). D4: a
selected task shows its tiles from the list row or from `/api/task?part=head` (tracking.head: no timeline, evidence, work or comparison
with the project); the full read (`/api/task`, with everything below) starts only when the reader opens a row of "Xem sâu", and from then
on it is polled and kept as described below. The light read is awaited up to DETAIL_TIMEOUT too: with nothing from the list to show, one that
fails or never answers gives way to the full read, with its tries and its "Thử lại" button. One light read at a time for a selection: a
poll waits for it (a newer one would throw its answer away). With the list's row shown, a failed light read is asked again after the next
polls, DETAIL_TRIES failures in all; the row stays shown meanwhile and after. While the page loads, the server imports the modules a first read uses (tracking.prewarm).

Evidence on the page (R1): the page never maps a blob key to one entry. An event in the log lists the occurrences of THAT event (seq, key); the
step pane lists the occurrences of that attempt (outputs, other evidence) and, apart, what it inherits with the source occurrence of each key;
a mark shows that event's occurrences; the evidence list groups the uses of each blob. `evidence_index` comes from the full history, so an
event older than the loaded log window keeps its evidence, and the log says how many older events are not loaded. Every row (current or old)
shows what it inherits, read from the history (review round 2). Only a blob in the store is counted and opened; an identifier is not
evidence, and an output whose blob is gone stays listed as such without an open button; the door answers 404 for both.
"""
import contextvars
import copy
import html
import http.client
import json
import os
import re
import secrets
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from ..ledger import LedgerError, utcnow
from . import (tracking, tracking_activity, tracking_dashboard, tracking_direction, tracking_gop, tracking_host_web, tracking_list, tracking_sessions,
               tracking_text)

DEFAULT_PORT = 0                                 # URL9692 rev 3 (D1): a ledger without tracking.json keeps a free port, as 191a58f
PORT_FILE = 'tracking.json'                      # <state root>/tracking.json: {"port": N}, this ledger's own fixed port (URL9692 D1)
MARKER = 'tracking/server.json'
LOCK = 'tracking/open.lock'
MARKER_DIR_ENV = 'ONECREW_TRACK_MARKER_DIR'      # set: the marker and lock live under <dir>/<sha256 of the state root>[:16]/ instead of inside the state root


def marker_paths(state_root):
    """(marker, lock) of this state root: inside it (`tracking/`) unless ONECREW_TRACK_MARKER_DIR names a folder to keep them elsewhere — for a real
    ledger that must not be written at all, not even a server marker."""
    state_root = Path(state_root).resolve()
    outside = os.environ.get(MARKER_DIR_ENV)
    if outside:
        import hashlib
        base = Path(outside).resolve() / hashlib.sha256(os.path.normcase(str(state_root)).encode('utf-8')).hexdigest()[:16]
        return base / 'server.json', base / 'open.lock'
    return state_root / MARKER, state_root / LOCK


def root_id(state_root):
    """The identity of a state root on the wire (R5 round 5): sha256 of its normcase'd resolved path. /api/health passes the R3 outbound guard,
    which masks a path that looks like it holds a secret ('token=1', 'Visual Basic Projects'), and two masked paths can be the same text; this
    fingerprint is exact, reveals nothing and is left as it is by the guard (plain hex)."""
    import hashlib
    return hashlib.sha256(os.path.normcase(str(Path(state_root).resolve())).encode('utf-8')).hexdigest()


def default_port(state_root):
    """The port `track open` and `track serve` use without --port (URL9692): `port` of <state root>/tracking.json when the file exists, else
    DEFAULT_PORT (0, a free port: rev 3). The file is only read. A file that is not a JSON object with an integer port 1-65535 is an error
    (never a silent fallback: the owner wrote that file to get a fixed address), except an object without "port" that is empty, holds only
    "lang", or names merged ledgers, proposals or folders (tracking_gop.KEYS): DEFAULT_PORT."""
    path = Path(state_root) / PORT_FILE
    if not path.exists():
        return DEFAULT_PORT
    try:
        value = json.loads(path.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError) as error:
        raise LedgerError(f'{PORT_FILE} của sổ không đọc được ({type(error).__name__}): cần {{"port": N}}, N từ 1 đến 65535.') from None
    if isinstance(value, dict) and 'port' not in value and (any(k in value for k in tracking_gop.KEYS) or set(value) <= {'lang'}):
        return DEFAULT_PORT                      # TRANGGOP, NGONNGU: it names ledgers, proposals or folders, or nothing but the language
    port = value.get('port') if isinstance(value, dict) else None
    if not isinstance(port, int) or isinstance(port, bool) or not 1 <= port <= 65535:
        raise LedgerError(f'{PORT_FILE} của sổ phải có dạng {{"port": N}}, N từ 1 đến 65535 (đang là {str(port if isinstance(value, dict) else value)[:40]!r}).')
    return port


def _url_at(host, port):
    host = '127.0.0.1' if host == 'localhost' else host
    return f'http://[{host}]:{port}/' if ':' in host else f'http://{host}:{port}/'


def _port_taken(host, port):
    """Is (host, port) already held? Tried as the server binds (SO_EXCLUSIVEADDRUSE on Windows), and released at once."""
    try:
        family = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)[0][0]
    except OSError:
        family = socket.AF_INET
    probe = socket.socket(family, socket.SOCK_STREAM)
    try:
        if os.name == 'nt':
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        probe.bind((host, port))
        return False
    except OSError:
        return True
    finally:
        probe.close()


def so_ids(so):
    """The identity of the extra ledgers a server was started with (`--so`), as /api/health reports them."""
    return sorted({tracking_gop.ledger_id(path) for path in so or ()})


def holder(host, port, state_root, project_id, here=None, so=()):
    """(kind, health, why) of what holds a fixed port: 'same' = this ledger's own tracking server with the same wheel version and scope (it may
    be reused), 'tracker' = a OneCrew tracking server that may not be reused (`why` says why), 'other' = anything else."""
    health = identity(_url_at(host, port))
    if not health or not str(health.get('server', '')).startswith('OneCrewTrack/'):
        return 'other', None, None
    if not _same_root(health, state_root):
        return 'tracker', health, 'server theo dõi OneCrew của sổ khác'
    if health.get('version') != (here or version()):
        return 'tracker', health, f"server theo dõi của chính sổ này nhưng phiên bản khác ({health.get('version')}); trang chạy nền thì chạy lại `onecrew track service on`"
    if (health.get('project_id') or None) != (project_id or None):
        return 'tracker', health, 'server theo dõi của chính sổ này nhưng phạm vi dự án khác'
    if (health.get('so') or []) != so_ids(so):
        return 'tracker', health, 'server theo dõi của chính sổ này nhưng sổ thêm (--so) khác'
    return 'same', health, None


def busy_message(port, why=None):
    """What a taken fixed port is reported as (URL9692 a1): the port, who holds it if known, and that no other port was opened."""
    if why:
        return (f'cổng {port} đang do {why} giữ: không mở cổng khác. Dừng server đó (`onecrew track stop` với sổ của nó) rồi mở lại, '
                f'hay đặt cổng khác cho sổ này trong {PORT_FILE} của sổ ({{"port": N}}) hoặc dùng --port.')
    return (f'cổng {port} đang bị chương trình khác giữ: không mở cổng khác. Đặt cổng khác cho sổ này trong {PORT_FILE} của sổ '
            f'({{"port": N}}) hoặc dùng --port.')


def _adopted(health, url, state_root):
    """A marker record for this ledger's own server found on its fixed port without a marker naming it (its fields from its /api/health)."""
    return {'url': url, 'pid': health.get('pid'), 'instance': health.get('instance'), 'version': health.get('version'),
            **({'so': health['so']} if health.get('so') else {}), 'state_root': str(Path(state_root).resolve()), 'state_root_id': health.get('state_root_id'), 'project_id': health.get('project_id'),
            'poll_seconds': health.get('poll_seconds'), 'read_only': True, 'started_at': health.get('started_at')}
SERVER_NAME = 'OneCrewTrack/2'
LOCK_STALE_SECONDS = 60


def version():
    """The wheel version this process runs (importlib.metadata), else the checkout's pyproject version marked `+checkout`, else `unknown`."""
    try:
        import importlib.metadata
        return importlib.metadata.version('onecrew')
    except Exception:         # PackageNotFoundError or a broken metadata: fall through to the checkout
        pass
    try:
        text = (Path(__file__).resolve().parents[2] / 'pyproject.toml').read_text(encoding='utf-8', errors='replace')
        found = re.search(r'(?m)^version = "([^"]+)"', text)
        return (found.group(1) + '+checkout') if found else 'unknown'
    except OSError:
        return 'unknown'


# THEODOI46: the table of tokens and dollars per task. A script of its own, added when the page is served: PAGE and its script stay as they are.
# It stands before the page's own <script> and has an attribute: what the page tests cut out (first `<script>` to last `</script>`) stays the same.
# the table stands in the list pane, right under the list of tasks; each row wraps, so a narrow screen needs no sideways scroll
COSTS_SCRIPT = '''<style data-costs="1">#costs{padding:12px 16px 16px;max-width:760px}#costs table,#costs p{font-size:13px}#costs tr>:nth-child(n+3){text-align:right}
#costs table,#costs tbody,#costs caption{display:block}#costs caption{text-align:left;font-weight:650;padding:0 0 4px}
#costs tr{display:grid;grid-template-columns:minmax(0,1fr) auto auto;column-gap:12px;padding:3px 0}#costs tr.c-head,#costs tr.c-task{border-top:1px solid var(--rule)}
#costs th,#costs td{grid-row:1;border:0;padding:0;min-width:0;white-space:normal;overflow-wrap:anywhere}#costs td:empty,#costs th:empty,#costs th:nth-child(2){display:none}
#costs tr>:nth-child(1),#costs tr>:nth-child(2){grid-column:1}#costs tr>:nth-child(3){grid-column:2;white-space:nowrap}#costs tr>:nth-child(4){grid-column:3;min-width:8ch}
#costs tr.c-model{color:var(--ink2)}#costs tr.c-model>:nth-child(2){padding-left:12px}#costs tr.c-task{font-weight:600}
#costs tr.c-task>:nth-child(2),#costs tr.c-note>:nth-child(3){grid-column:1/-1;grid-row:2;font-weight:400;color:var(--ink2);white-space:normal;text-align:left}</style><script data-costs="1">
document.addEventListener('DOMContentLoaded',function(){
  var box=document.createElement('div');box.id='costs';var foot=document.getElementById&&document.getElementById('listfoot');
  if(foot)foot.after(box);else document.body.appendChild(box);
  function row(table,cells,tag,kind){var tr=table.insertRow();tr.className=kind||'';cells.forEach(function(c){var td=document.createElement(tag||'td');td.textContent=c;tr.appendChild(td)})}
  function num(n){return String(n).replace(/\\B(?=(\\d{3})+$)/g,'@@SEP@@')}
  function usd(v,open){return v===null?'@@UNPRICED@@':v.toFixed(2)+(open&&open.length?' + @@UNPRICED@@':'')}
  function marks(t){return [t.shared&&t.shared.length?'@@PARTLY@@':'',t.stale?'@@OLD@@':''].filter(Boolean).join('; ')}
  function draw(signal){return fetch('/api/costs',{cache:'no-store',signal:signal}).then(function(r){return r.json()}).then(function(j){
    var table=document.createElement('table');table.createCaption().textContent='@@TITLE@@';
    row(table,['@@TASK@@','@@MODEL@@','Token','USD'],'th','c-head');
    (j.tasks||[]).forEach(function(t){var name=t.title?t.plan+' — '+t.title:t.plan;
      if(t.note){row(table,[name,'',t.shared&&t.shared.length?'@@SHARED@@':t.stale?'@@TOOBIG@@':'@@NONE@@'||t.note,''],'td','c-task c-note');return}
      row(table,[name,marks(t),num(t.tokens.total),usd(t.usd,t.unpriced)],'td','c-task');
      t.models.forEach(function(m){row(table,['',m.model,num(m.tokens.total),usd(m.usd)],'td','c-model')})});
    (j.shared||[]).forEach(function(g){row(table,['@@TOGETHER@@ '+g.plans.join(', '),g.stale?'@@OLD@@':'',g.tokens?num(g.tokens.total):'@@TOOBIG@@',g.tokens?usd(g.usd,g.unpriced):''],'td',g.tokens?'c-task':'c-task c-note')});
    row(table,['@@TOTAL@@','','',usd(j.total_usd,j.total_unpriced)],'th','c-task');
    var note=document.createElement('p');note.textContent='@@LIMITS@@';       // a table cell never wraps: in one, the long sentence pushed USD out of sight
    box.textContent='';box.appendChild(table);box.appendChild(note)}).catch(function(){})}
  var busy=false;      // TRANGNHE: one round at a time, every 30 s; none in a hidden tab, one at once when it is shown again
  function look(){if(document.hidden||busy)return;busy=true;draw(AbortSignal.timeout?AbortSignal.timeout(120000):undefined).then(function(){busy=false})}
  look();setInterval(look,30000);document.addEventListener('visibilitychange',look)});
</script>'''
COSTS_WORDS = {'vi': {'TITLE': 'Token và tiền theo từng việc', 'TASK': 'Việc', 'MODEL': 'Mô hình', 'TOTAL': 'Tổng phiên chính (mỗi phiên tính một lần)', 'NONE': '', 'UNPRICED': 'chưa có giá',
                      'SHARED': 'dùng chung phiên, xem dòng dùng chung', 'PARTLY': 'chưa gồm phiên dùng chung', 'TOGETHER': 'Dùng chung:', 'OLD': 'số cũ: nhật ký quá lớn hay đọc quá chậm',
                      'TOOBIG': 'nhật ký quá lớn hay đọc quá chậm, không đọc được số',
                      'SEP': '.', 'LIMITS': 'Số ước tính, chỉ phiên chính: chưa gồm trợ lý và Codex/Kiro. Phiên làm nhiều việc không chia được. Cả phiên tính theo giá model dùng cuối, ghi bộ đệm theo giá 5 phút.'},
               'en': {'TITLE': 'Tokens and dollars per task', 'TASK': 'Task', 'MODEL': 'Model', 'TOTAL': 'Main sessions total (each once)', 'NONE': 'no number yet', 'UNPRICED': 'no price',
                      'SHARED': 'shared session, see the shared line', 'PARTLY': 'shared sessions not included', 'TOGETHER': 'Shared:', 'OLD': 'old number: log too large or too slow to read',
                      'TOOBIG': 'log too large or too slow to read, no number',
                      'SEP': ',', 'LIMITS': 'Estimates, main sessions only: helpers and Codex/Kiro are not included. A session of several tasks cannot be split. A whole session is priced by its last model, cache writes at the 5-minute price.'}}


def _costs_page(page, state_root, english=False):
    """The work page with the table of tokens per task, only for a ledger that holds a number (hook.usage); else the page as it was, byte for byte."""
    from . import tracking_cost
    if not tracking_cost.has_numbers(state_root): return page
    script = COSTS_SCRIPT
    for key, word in COSTS_WORDS['en' if english else 'vi'].items(): script = script.replace(f'@@{key}@@', word)
    return page.replace(b'<main id="main"', script.encode('utf-8') + b'<main id="main"', 1)


def _page(interval, comparison=True, language=None, carry=None):
    """The work page in `language`; `carry` 'en' is the English page whose links keep lang=en."""
    with tracking_text.use(language, carry):
        label = tracking_text.t('Sổ công việc') if comparison else tracking_text.t('Bản sao sổ')
        base = (PAGE_EN if carry else PAGE_EN_PLAIN) if tracking_text.en() else PAGE
    # NGONNGU: "/" takes the shared header (_assemble -> tracking_dashboard.header_html, whose _header_vi holds SWITCH_MARK); PAGE_EN and
    # PAGE_EN_PLAIN are built from that same header, so the English pages carry the switch too.
    return (base.replace('@@INTERVAL@@', str(int(max(0.5, float(interval)) * 1000)))
            .replace('@@LEDGER_LABEL@@', label)
            .replace(tracking_text.SWITCH_MARK, tracking_text.switch_html('/'), 1))       # the server puts the request's address here


COPY_NOTE = 'Bản sao sổ · Chỉ đọc · Đã tắt so với bản hiện tại'


TREE_SECONDS, TREE_LIMIT = 60, 600


def _hash_child(project, directory):
    """S11, in the child (`python -m onecrew.v2.tracking_web --tree-hash P D`): the identity of P, its throw-away objects kept in D (the server
    removes D), printed as JSON with the stores the read borrows."""
    import types
    from .verifiers import artifact as identities, command
    state = {'temp': types.SimpleNamespace(name=directory, cleanup=lambda: None), 'directories': {}, 'stores': {}, 'failure': None}
    command._read_only.set(state)
    try:
        answer = {'sha': identities.identity(project)}
        if state['failure']: raise command.ReadIsolationFailed(*state['failure'])
    except Exception as error:
        answer = {'error': isinstance(error, LedgerError), 'text': str(error)[:300]}
    print(json.dumps(dict(answer, directories=state['directories'], stores=state['stores'])))


if __name__ == '__main__' and sys.argv[1:2] == ['--tree-hash']:      # S11: the child of tree_hash (the pages below are never built)
    _hash_child(*sys.argv[2:4])
    raise SystemExit(0)


def tree_hash(project, directory):
    """S11: the hash made by a child process (same interpreter), so its Python never holds the server's GIL -> (sha, lent stores). It starts
    in `directory` (no onecrew of the server's folder is imported). A child that fails or runs past TREE_LIMIT (killed with its git) raises
    OSError here, as a failed hash did in S8."""
    from .verifiers import command
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(Path(__file__).resolve().parents[2]), *filter(None, [os.environ.get('PYTHONPATH')])]))
    child = subprocess.Popen([sys.executable, '-m', 'onecrew.v2.tracking_web', '--tree-hash', os.path.abspath(str(project)), directory], cwd=directory, env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, creationflags=0x08000000 if os.name == 'nt' else 0)
    try: out, err = child.communicate(timeout=TREE_LIMIT)
    except subprocess.TimeoutExpired:
        command._kill_tree(child)
        raise OSError(f'tree hash ran past {TREE_LIMIT} s')
    lines = out.decode('utf-8', 'replace').strip().splitlines()
    try: answer = json.loads(lines[-1]) if not child.returncode and lines else None
    except ValueError: answer = None
    if not isinstance(answer, dict): raise OSError(f'tree hash exited with {child.returncode}: ' + err.decode('utf-8', 'replace')[-300:])
    if 'error' in answer: raise (LedgerError if answer['error'] else OSError)(answer['text'])
    return answer['sha'], {'directories': answer['directories'], 'stores': answer['stores']}


class Trees:
    """SONAP S8: the working-tree hash of each project an overview read asked for, made by ONE background thread (S11: in a child process,
    `hash`), again at most every TREE_SECONDS while reads ask for it; a read never waits for git. Each hash keeps its throw-away object store
    until two newer ones exist, and lends it to the read that uses the hash, so git there still finds the tree. A project not
    hashed yet or a hash older than two periods raises tracking.Comparing ("đang so") and makes it due now. One older than `since` is
    returned if it equals `recorded`, else Comparing; never remade sooner (R5). A hash that failed is raised again in the read (a copy), as when it was made in place."""

    def __init__(self, every=TREE_SECONDS, hash=None):
        self.every, self.kept, self.lock, self.hash = every, {}, threading.Lock(), hash or tree_hash
        self.wake, self.stop, self.thread = threading.Event(), threading.Event(), None
        self.waits = self.turn = 0      # TRANGNHE: reads that found no hash yet; hashes that changed

    def identity(self, project, since=None, recorded=None):
        from .verifiers import command
        key, now = os.path.normcase(str(Path(project).resolve())), time.monotonic()
        with self.lock:
            entry = self.kept.setdefault(key, {'path': str(project), 'got': None, 'at': None, 'made': None, 'asked': now, 'scopes': []})
            entry['asked'] = now
            made, after = tracking._at(entry['made']), tracking._at(since)
            late = entry['at'] is not None and now - entry['at'] > 2 * self.every
            if late: entry['at'] = None
            stale = bool(made and after and made < after)
            if entry['got'] is None or late or (stale and entry['got'] != ('ok', recorded)):
                self.wake.set()
                if self.thread is None:      # a thread of its own context: never the read's object store
                    self.thread = threading.Thread(target=contextvars.Context().run, args=(self._run,), name='onecrew-trees', daemon=True)
                    self.thread.start()
                self.waits += 1
                raise tracking.Comparing(project)
            got, lent = entry['got'], entry['scopes'][-1][1]
        state = command._read_only.get()
        if state is not None and lent:
            for part in ('directories', 'stores'):
                for name, value in lent[part].items(): state[part].setdefault(name, value)
        if got[0] == 'raise': raise copy.copy(got[1])
        return got[1]

    def _run(self):
        import tempfile
        try:
            while not self.stop.is_set():
                self.wake.clear()
                with self.lock:
                    due = [(k, v['path']) for k, v in self.kept.items() if v['at'] is None or (time.monotonic() - v['at'] >= self.every and v['asked'] > v['at'])]
                for key, path in due:
                    if self.stop.is_set(): return
                    temp, lent = tempfile.TemporaryDirectory(prefix='onecrew-read-', ignore_cleanup_errors=True), None
                    try: sha, lent = self.hash(path, temp.name); got = ('ok', sha)
                    except Exception as error: got = ('raise', error)
                    with self.lock:
                        entry = self.kept[key]
                        if repr(entry['got']) != repr(got): self.turn += 1
                        entry.update(got=got, at=time.monotonic(), made=utcnow())
                        entry['scopes'].append((temp, lent))
                        old, entry['scopes'] = entry['scopes'][:-2], entry['scopes'][-2:]
                    self._drop(old)
                with self.lock: ages = [time.monotonic() - v['at'] for v in self.kept.values() if v['at'] is not None]
                self.wake.wait(max(1.0, self.every - max(ages, default=0)) if ages else None)
        finally:
            with self.lock: old = [s for v in self.kept.values() for s in v['scopes']]
            self._drop(old)

    @staticmethod
    def _drop(scopes):
        for temp, _ in scopes: temp.cleanup()

    def close(self):
        self.stop.set(); self.wake.set()


# TRANGNHE: an answer built from the ledger is kept while the files of the shown ledgers are unchanged, but never used again once AGE_MAX
# seconds have passed since its stamp was taken (what is read outside the ledger moves unseen). After a change it is built again no sooner
# than HOLD_FACTOR times the time the last build took after that build, unless the change is more than an observation; that wait is never
# more than HOLD_MAX seconds, whatever the poll interval.
AGE_MAX, HOLD_FACTOR, HOLD_MAX, KEEP = 40.0, 3.0, 15.0, 32


def ledger_stamp(roots):
    """(mtime, size, inode) of the ledger and its -wal file of every root. `stat` only, never opened: on POSIX closing a file of this
    process drops the sqlite locks the process holds on it."""
    out = []
    for root in roots:
        for name in ('ledger.sqlite3', 'ledger.sqlite3-wal'):
            try: s = (Path(root) / name).stat(); out.append((s.st_mtime_ns, s.st_size, s.st_ino))
            except OSError: out.append(None)
    return tuple(out)


# What the page shows as "needs you" must not wait for the hold. Only these two kinds are records of what a session did; every other event,
# and a question asked, changed or answered (table requests), counts as news.
_MARK = 'SELECT (SELECT MAX(seq) FROM events), (SELECT COUNT(*) FROM requests), (SELECT MAX(updated_at) FROM requests)'
_NEWS = ("SELECT EXISTS(SELECT 1 FROM events WHERE seq>? AND kind NOT IN ('hook.observed','hook.usage')), "
         "(SELECT COUNT(*) FROM requests), (SELECT MAX(updated_at) FROM requests)")


def ledger_mark(roots):
    """Where each ledger stands (read-only), or None when one cannot be read now: the hold alone then decides."""
    from . import report
    out = []
    try:
        for root in roots:
            with report._Reader(root).transaction() as conn: out.append(None if conn is None else tuple(conn.execute(_MARK).fetchone()))
    except Exception: return None
    return tuple(out)


def ledger_news(roots, mark):
    """Is there more than an observation in a ledger since `mark`? A ledger that cannot be read now is not news: the hold decides."""
    from . import report
    try:
        for root, old in zip(roots, mark):
            if old is None: continue
            with report._Reader(root).transaction() as conn:
                if conn is None: return True
                row = tuple(conn.execute(_NEWS, (old[0] or 0,)).fetchone())
                if row[0] or row[1:] != old[1:]: return True
    except Exception: return False
    return False


def _broken(row):
    """A task that could not be read whole, by the marks tracking itself sets: the adapter of tracking._unreadable, the 'error' of a failed
    _measure or _holds. No other 'error' field is looked at (a run of the plan that failed is a fact read from the ledger)."""
    return ((row.get('tracking') or {}).get('adapter') == tracking.UNKNOWN or 'error' in (row.get('measure') or {})
            or any('error' in hold for hold in row.get('holds') or ()))


def _live(value):
    """How long an answer may stand in for a new build. 'bad': the ledger or a task of it was not read, one poll interval like an answer not
    yet compared. True: it moves with the clock, or a shown ledger could not be read, so it is built again after the hold even with unchanged files."""
    source = value.get('source') if isinstance(value.get('source'), dict) else {}
    rows = [value] + [row for project in value.get('projects') or () for row in project['tasks']]      # a task page is its own row
    if source.get('status', 'ok') != 'ok' or (value.get('list') or {}).get('unreadable') or any(map(_broken, rows)): return 'bad'
    gantt = value.get('gantt') if isinstance(value.get('gantt'), dict) else {}
    return bool((gantt.get('axis') or {}).get('extends_to_now') or value.get('ledger_notes'))


class Shared:
    """SONAP S10: reads with one key share one computation: a read that comes while it runs waits for it and gets its result, however long
    it took. Without a `stamp` the result serves the reads of the next `every` seconds (one poll interval). With a `stamp` (taken before the
    computation) see AGE_MAX and HOLD_MAX: a later read never gets a result AGE_MAX or more old, a changed stamp is followed by a new
    computation at most HOLD_MAX after the last one ended, and a result `live` calls 'bad', or one computed while `pending` moved ("đang so"),
    stays for one interval (again at most HOLD_MAX). A failure is raised to the reads that waited, never kept. Each read gets its own copy of
    the top level, with `_age_ms`: how long ago its computation began."""

    def __init__(self, every):
        self.every, self.lock, self.runs = every, threading.Lock(), {}

    def get(self, key, make, stamp=None, live=None, pending=None, mark=None, news=None):
        taken = time.monotonic()      # the age of an answer counts from here, not from the end of its computation
        current = stamp() if stamp else None
        urgent = None
        if news:                      # asked outside the lock: it opens the ledger
            with self.lock: seen = self.runs.get(key)
            if seen is not None and seen['at'] is not None and seen['stamp'] != current and seen['mark'] is not None and news(seen['mark']): urgent = seen
        with self.lock:
            now = time.monotonic()
            for old in [k for k, r in self.runs.items() if r['at'] is not None and (now - r['taken'] >= AGE_MAX if stamp else now - r['at'] >= self.every)]: del self.runs[old]
            run = self.runs.get(key)
            if run is not None and run['at'] is not None:
                since = now - run['at']
                if stamp is None:
                    if since >= self.every: run = None
                else:
                    hold = min(HOLD_MAX, self.every if run['pending'] else max(self.every, run['took'] * HOLD_FACTOR))
                    if run is urgent or (since >= hold and (run['live'] or run['pending'] or run['stamp'] != current)): run = None
            mine = run is None
            if mine:
                self.runs.pop(key, None)
                while len(self.runs) >= KEEP: del self.runs[next(iter(self.runs))]      # the oldest; its waiting reads still hold it
                run = self.runs[key] = {'done': threading.Event(), 'at': None, 'got': ('raise', OSError('no result')), 'stamp': current,
                                        'taken': taken, 'mark': None, 'took': 0.0, 'live': False, 'pending': False}
        if mine:
            began, waited = time.monotonic(), pending() if pending else 0
            try:
                if mark: run['mark'] = mark()      # before the computation: what comes during it is news to the next read
                value = make()
                run['live'] = live(value) if live else False
                run['got'] = ('ok', value)
            except Exception as error: run['got'] = ('raise', error)
            finally:
                run['pending'] = bool(run['live'] == 'bad' or pending and pending() != waited)
                run['at'] = time.monotonic()
                run['took'] = run['at'] - began
                if run['got'][0] == 'raise':
                    with self.lock:
                        if self.runs.get(key) is run: del self.runs[key]
                run['done'].set()
        run['done'].wait()
        if run['got'][0] == 'raise': raise run['got'][1]
        return dict(run['got'][1], _age_ms=int((time.monotonic() - run['taken']) * 1000))


class _ViewerServer(ThreadingHTTPServer):
    track_trees = None

    def server_close(self):
        if self.track_trees: self.track_trees.close()
        super().server_close()

    def server_bind(self):
        if os.name == 'nt':
            # SO_REUSEADDR on Windows can bind a second listener to an occupied port.
            self.allow_reuse_address = False
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def handle_error(self, request, client_address):
        # owner 23/11 ("sua not"): a browser that goes away (tab closed, fetch aborted, an idle keep-alive connection dropped) while this
        # server reads a request or waits for the next one is not an error of the viewer: no traceback on the owner's console. Any other
        # exception is still printed as before.
        if isinstance(sys.exc_info()[1], (ConnectionAbortedError, ConnectionResetError, BrokenPipeError)):
            return
        super().handle_error(request, client_address)


def _gop_page(page, view):
    """TRANGGOP: the work page with the ledger switch and the merged Phiên Claude section (hash #phien); #viec is the work list itself."""
    switch, section = tracking_gop.render(view)
    styles, script = tracking_gop.STYLE, tracking_gop.SCRIPT
    if tracking_text.en():
        styles, script = tracking_text.page(styles), tracking_text.page(script)
    text = page.decode('utf-8')
    text = text.replace('</style></head>', styles + '</style></head>', 1)
    text = text.replace('<main id="main"', switch + section + '<main id="main"', 1)
    text = text.replace(f'href="{tracking_text.href("/sessions")}" data-nav="sessions"', 'href="#phien" data-nav="sessions"', 1)
    text = text.replace(f'href="{tracking_text.href("/")}" data-nav="work"', 'href="#viec" data-nav="work"', 1)
    text = text.replace('</body></html>', '<script>' + script + '</script></body></html>', 1)
    return text.encode('utf-8')


def make_server(state_root, *, host='127.0.0.1', port=0, project_id=None, interval=2.0, idle_exit=None, instance=None, comparison=True, so=(), tree_hash=None):
    state_root = Path(state_root).resolve()
    so = tuple(str(Path(path).resolve()) for path in so or ())
    for path in so:
        if not (Path(path) / 'ledger.sqlite3').is_file():
            raise LedgerError(f'--so {Path(path).name}: không có sổ ở thư mục đó (thiếu tệp sổ); không mở trang.')
    identity = {'instance': instance or secrets.token_hex(8), 'version': version(), 'state_root': str(state_root), 'state_root_id': root_id(state_root),
                'project_id': project_id, 'pid': os.getpid()}
    if so:
        identity['so'] = so_ids(so)
    if not comparison:
        identity.update(comparison='off', note=COPY_NOTE)
    stats = {'requests': 0, 'last_read_ms': None, 'last_request': time.monotonic(), 'started_at': utcnow(), 'errors': 0}
    pages = {key: _page(interval, comparison, *key).encode('utf-8') for key in (('vi', None), ('en', None), ('en', 'en'))}
    trees, shared = Trees(hash=tree_hash) if comparison else None, Shared(interval)      # tree_hash: tests only (S11)
    threading.Thread(target=tracking.prewarm, daemon=True).start()   # UIMOCK: the modules a first read needs, imported while the page loads (no ledger read, nothing cached); the server answers at once

    class Handler(BaseHTTPRequestHandler):
        server_version = SERVER_NAME
        protocol_version = 'HTTP/1.1'

        def log_message(self, format, *args):      # quiet: the console is the owner's, not a request log
            pass

        def _send(self, status, body, content_type='application/json; charset=utf-8'):
            # R3: every JSON body (model, health, error) passes the outbound guard; the model was already guarded, so that part is a no-op
            data = body if isinstance(body, bytes) else json.dumps(tracking.outward(body), ensure_ascii=False, default=str).encode('utf-8')
            try:
                self.send_response(status)
                self.send_header('Content-Type', content_type)
                self.send_header('Content-Length', str(len(data)))
                self.send_header('Cache-Control', 'no-store')
                self.send_header('X-Content-Type-Options', 'nosniff')
                self.send_header('Content-Security-Policy', "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src 'self'; frame-ancestors 'self'")
                self.end_headers()
                self.wfile.write(data)
            except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
                # the browser went away mid-answer (tab closed, fetch aborted): not a source error, so no traceback on the owner's console,
                # no count in stats['errors'] and no 503 on a connection that is already closed
                self.close_connection = True

        def _html(self, body):
            if not comparison:
                banner = f'</header><p role="status">{tracking_text.t(COPY_NOTE)}</p>'.encode('utf-8')
                body = body.replace(b'</header>', banner, 1)
            switch = tracking_text.switch_html(self.path).encode('utf-8')
            for place in (tracking_text.SWITCH_MARK, tracking_text.switch_html('/')):      # a server page; the work page
                body = body.replace(place.encode('utf-8'), switch, 1)
            return self._send(HTTPStatus.OK, body, 'text/html; charset=utf-8')

        def _refuse(self):
            # the request body is read first (up to 8 MiB): on Windows a socket closed with unread data is reset, and the client then sees
            # WinError 10053 instead of this 405; a larger body is not read and the connection is closed after the answer
            try:
                length = max(int(self.headers.get('Content-Length') or 0), 0)
            except ValueError:
                length = 0
            left = min(length, 1 << 23)
            while left > 0:
                chunk = self.rfile.read(min(left, 65536))
                if not chunk: break
                left -= len(chunk)
            if length > (1 << 23) or left > 0: self.close_connection = True
            with tracking_text.use(*self._language()):
                self._send(HTTPStatus.METHOD_NOT_ALLOWED, {'error': tracking_text.t('read-only: trang theo dõi chỉ nhận GET; không duyệt, trả lời, dừng hay tiếp tục task ở đây'),
                                                           'read_only': True})

        def _language(self):
            """(language, link language) of this request (NGONNGU): `lang` of the address, else the cookie onecrew-lang, else "lang" of the
            ledger's tracking.json (read again), else English; each only when exactly 'vi' or 'en'. Links name the address's language; a
            Vietnamese one only where the view would otherwise not be Vietnamese."""
            asked = tracking_text.chosen((urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get('lang') or [None])[0])
            cookies = (part.strip().partition('=') for part in (self.headers.get('Cookie') or '').split(';'))
            kept = next((value for name, _, value in cookies if name == 'onecrew-lang' and value in tracking_text.LANGS), None)
            other = kept or tracking_text.chosen(tracking_gop.read_file(state_root).get('lang')) or 'en'
            return asked or other, None if asked == 'vi' and other == 'vi' else asked

        do_POST = do_PUT = do_DELETE = do_PATCH = _refuse

        def _local(self):
            host = urllib.parse.urlsplit('//' + self.headers.get('Host', '')).hostname
            return self.client_address[0] in ('127.0.0.1', '::1') and host in ('localhost', '127.0.0.1', '::1')

        def _view(self):
            """TRANGGOP: the merged view of this request (tracking.json is read again), or None: the page of one ledger, as before."""
            if not comparison or not self._local():
                return None
            view = tracking_gop.settings(state_root, so)
            return view if view['active'] else None

        def do_GET(self):
            with tracking_text.use(*self._language()):
                if self.server.server_address[0] in ('127.0.0.1', '::1') and not self._local():     # another site's name led to this machine
                    return self._send(HTTPStatus.FORBIDDEN, {'error': 'Host: only localhost, 127.0.0.1 or [::1].', 'read_only': True})
                return self._get()

        def _get(self):
            stats['requests'] += 1; stats['last_request'] = time.monotonic()
            url = urllib.parse.urlsplit(self.path)
            if stats.get('refuse_api') and url.path.startswith('/api/'):   # tests only: in-process flag, never settable over HTTP
                self.close_connection = True; self.connection.close(); return
            q = {k: v[0] for k, v in urllib.parse.parse_qs(url.query).items()}
            extra = q.get('so') if q.get('so') != tracking_gop.ledger_id(state_root) else None   # TRANGGOP: another shown ledger
            if project_id and not extra and q.get('project_id') and q['project_id'] != project_id:       # P2-04: a query may narrow the server's scope, never widen it
                return self._send(HTTPStatus.FORBIDDEN, {'error': tracking_text.t('ngoài phạm vi: server này chỉ theo dõi project {project}…; project_id khác không được mở').format(project=project_id[:12]),
                                                         'read_only': True, 'project_id': project_id})
            scope = q.get('project_id') or (None if extra else project_id)
            try:
                root = state_root
                if extra:
                    view = self._view()
                    if view is None:
                        return self._send(HTTPStatus.FORBIDDEN, {'error': tracking_text.t('Sổ khác chỉ mở trên trang gộp của máy này.'), 'read_only': True})
                    root = tracking_gop.ledger_root(view, extra)       # only a shown ledger: a request never names a folder
                if url.path in ('/sessions', '/direction'):
                    if not self._local():
                        return self._send(HTTPStatus.FORBIDDEN, {'error': tracking_text.t('Chỉ mở lịch sử của việc trên máy này.')})
                    if not q.get('plan'):              # UIMOCK: the shell's "Phiên Claude" / "Hướng đi" with no task: pick one
                        body = tracking_sessions.picker_page(root, scope, url.path)
                    elif url.path == '/direction':
                        body = tracking_direction.page(root, q['plan'], scope, q)
                        if tracking_text.carried() != 'en':      # its search form names lang=en: not a choice of the reader
                            body = body.replace(b'<input type="hidden" name="lang" value="en">', b'', 1)
                    else:
                        body = tracking_sessions.page(root, q['plan'], scope, q.get('session'), comparison=comparison, runs=q.get('runs'), part=q.get('part'))
                    if extra:                           # the links of these pages stay on the same ledger
                        for path in (b'/sessions?', b'/direction?'):
                            so = b'so=' + extra.encode('ascii') + b'&amp;'
                            body = body.replace(b'href="' + path, b'href="' + path + so)
                            named = b'lang=' + (tracking_text.carried() or 'en').encode('ascii') + b'"'
                            body = body.replace(b'href="' + path + so + named, b'href="' + path + named)   # the shell's own links with a language
                    return self._html(body)
                if url.path == '/overview':
                    return self._html(tracking_dashboard.page(root, scope, comparison=comparison, ledger_id=extra))
                if url.path in ('/', '/index.html'):
                    view = self._view()
                    language, carry = tracking_text.lang(), 'en' if tracking_text.carried() == 'en' else None
                    page = pages[language, carry]
                    if view is not None:
                        with tracking_text.use(language, carry):      # the merged page finds its links as the work page has them
                            page = _gop_page(page, view)
                    with tracking_text.use(language, carry): english = tracking_text.en()
                    return self._html(_costs_page(page, root, english))
                if url.path == '/api/health':
                    shown = dict(identity, note=tracking_text.t(identity['note'])) if 'note' in identity else identity
                    return self._send(HTTPStatus.OK, {'ok': True, 'generated_at': utcnow(), 'poll_seconds': interval, 'read_only': True, 'server': SERVER_NAME, **shown,
                                                      **{k: stats[k] for k in ('requests', 'last_read_ms', 'started_at', 'errors')}})
                def kept(key, make, roots=None, live=_live):      # TRANGNHE: one computation per route and query, kept while the ledgers are unchanged
                    shown = roots or [root]
                    return shared.get((url.path, str(root), scope, tracking_text.lang(), tracking_text.carried(), tuple(sorted(q.items()))) + key, make,
                                      stamp=lambda: (ledger_stamp(shown), trees.turn if trees else 0), live=live,
                                      pending=(lambda: trees.waits) if trees else None,
                                      mark=lambda: ledger_mark(shown), news=lambda mark: ledger_news(shown, mark))

                if url.path == '/api/overview':
                    started = time.perf_counter()
                    view = None if extra else self._view()
                    if view is not None:                                      # TRANGGOP: one list of every shown ledger, whole (no paging)
                        def merged():
                            value = tracking_gop.overview(view, project_id=scope, reuse_seconds=tracking.REUSE_SECONDS, comparison=False)
                            return tracking_host_web.attach(value, state_root) if comparison else value
                        value = kept(tuple((l['id'], l['label']) for l in view['ledgers']), merged, [l['root'] for l in view['ledgers']])      # S10: the shown ledgers in the key
                    else:
                        listed = any(k in q for k in tracking_list.LIST_KEYS)          # OBS-2C: one page of the list (stable order, filters on the ledger)
                        if listed:
                            try: tracking_list.params(q)
                            except ValueError as error: return self._send(HTTPStatus.BAD_REQUEST, {'error': str(error), 'read_only': True})

                        def make():
                            with tracking.kept_trees(trees):        # SONAP S8: the project's tree hash as the server keeps it
                                if not listed:
                                    value = tracking.overview(root, project_id=scope, reuse_seconds=tracking.REUSE_SECONDS, comparison=comparison)
                                else:
                                    value = tracking_list.page(root, q, project_id=scope, reuse_seconds=tracking.REUSE_SECONDS, comparison=comparison)
                                    agents = tracking.subagents(root, project_id=scope)        # PHIENWT: the sub-agents of the whole scope, not of this page
                                    if agents: value['subagents'] = agents
                            return tracking_host_web.attach(value, state_root) if comparison else value
                        value = kept((), make)      # S10
                    stats['last_read_ms'] = round((time.perf_counter() - started) * 1000, 1)
                    value['server'] = {'pid': os.getpid(), 'instance': identity['instance'], 'version': identity['version'], 'read_ms': stats['last_read_ms'],
                                       'poll_seconds': interval, 'started_at': stats['started_at'], 'requests': stats['requests'], 'project_id': project_id,
                                       'age_ms': value.pop('_age_ms')}
                    return self._send(HTTPStatus.OK, value)
                if url.path == '/api/activity':
                    if not q.get('task_id'):
                        return self._send(HTTPStatus.BAD_REQUEST, {'error': tracking_text.t('thiếu task_id')})
                    value = kept((), lambda: tracking_activity.activity(root, q['task_id'], project_id=scope))
                    value.pop('_age_ms')
                    return self._send(HTTPStatus.OK, value)
                if url.path == '/api/task':
                    if not q.get('plan'): return self._send(HTTPStatus.BAD_REQUEST, {'error': tracking_text.t('thiếu plan')})
                    limit = int(q.get('timeline') or 200)
                    if not 1 <= limit <= 5000: return self._send(HTTPStatus.BAD_REQUEST, {'error': 'timeline: 1-5000'})
                    started = time.perf_counter()
                    def task():
                        if q.get('part') == 'head':        # UIMOCK D4: the four tiles first; the timeline, evidence and comparison come with "Xem sâu"
                            return tracking.head(root, q['plan'], project_id=scope, reuse_seconds=tracking.REUSE_SECONDS, comparison=comparison)
                        return tracking.detail(root, q['plan'], project_id=scope, timeline_limit=limit,
                                               reuse_seconds=tracking.REUSE_SECONDS, comparison=comparison)
                    value = kept((), task)
                    value['server'] = {'pid': os.getpid(), 'instance': identity['instance'], 'read_ms': round((time.perf_counter() - started) * 1000, 1), 'poll_seconds': interval,
                                       'age_ms': value.pop('_age_ms')}
                    return self._send(HTTPStatus.OK, value)
                if url.path == '/api/costs':           # THEODOI46: tokens and dollars per task, from hook.usage (read-only)
                    from . import tracking_cost
                    value = kept((), lambda: tracking_cost.view(root, plan=q.get('plan'), project=scope))
                    value.pop('_age_ms')
                    return self._send(HTTPStatus.OK, value)
                if url.path == '/api/story':           # TRANGE3: the turn, steps, who gave what to whom and the rounds of one plan (read-only)
                    if not q.get('plan'): return self._send(HTTPStatus.BAD_REQUEST, {'error': tracking_text.t('thiếu plan')})
                    from . import tracking_rounds
                    value = kept((), lambda: {'story': tracking_rounds.story(root, q['plan'], project_id=scope, reuse_seconds=tracking.REUSE_SECONDS, comparison=comparison)},
                                 live=lambda v: 'bad' if v['story'] is None else _live(v['story']))['story']      # "no such plan" is not kept like a good answer
                    if value is None:
                        return self._send(HTTPStatus.NOT_FOUND, {'error': tracking_text.t('Không có plan {selector} trong sổ này').format(selector=q['plan']) + '.'})
                    return self._send(HTTPStatus.OK, value)
                if url.path == '/api/reviews':
                    if not q.get('plan'): return self._send(HTTPStatus.BAD_REQUEST, {'error': tracking_text.t('thiếu plan')})
                    value = kept((), lambda: tracking.reviews(root, q['plan'], project_id=scope))
                    value.pop('_age_ms')
                    return self._send(HTTPStatus.OK, value)
                if url.path == '/api/evidence':
                    if not q.get('plan') or not q.get('key'): return self._send(HTTPStatus.BAD_REQUEST, {'error': tracking_text.t('thiếu plan hoặc key')})
                    value = tracking.evidence(root, q['plan'], q['key'], project_id=scope)
                    if q.get('format') == 'text':
                        word = tracking_text.t
                        head = (f"# {word('ảnh chụp') if value.get('kind') == 'manifest' else 'blob'} {value['key']} ({value['bytes']} bytes"
                                + (word(', {files} tệp').format(files=value.get('files')) if value.get('kind') == 'manifest' else '')
                                + f"{word(', cắt') if value['truncated'] else ''}); {word('lọc bí mật')}: {value['redaction']['rule']}\n\n")
                        return self._send(HTTPStatus.OK, (head + value['text']).encode('utf-8'), 'text/plain; charset=utf-8')
                    return self._send(HTTPStatus.OK, value)
                if url.path == '/api/whole':          # HOITHOAI: one recorded message of a sandbox run, whole, plain text
                    if not q.get('plan') or not q.get('sha'): return self._send(HTTPStatus.BAD_REQUEST, {'error': tracking_text.t('thiếu plan hoặc key')})
                    return self._send(HTTPStatus.OK, tracking.whole_text(root, q['plan'], q['sha'], project_id=scope)['text'].encode('utf-8'), 'text/plain; charset=utf-8')
                return self._send(HTTPStatus.NOT_FOUND, {'error': tracking_text.t('không có đường dẫn này'), 'paths': ['/', '/api/health', '/api/overview', '/api/task?plan=', '/api/story?plan=', '/api/activity?task_id=', '/api/evidence?plan=&key=', '/api/whole?plan=&sha=']})
            except PermissionError as error:
                return self._send(HTTPStatus.FORBIDDEN, {'error': str(error), 'read_only': True})
            except LedgerError as error:
                return self._send(HTTPStatus.NOT_FOUND, {'error': str(error)})
            except (OSError, ValueError, KeyError, TypeError) as error:
                stats['errors'] += 1
                return self._send(HTTPStatus.SERVICE_UNAVAILABLE, {'error': tracking_text.t('nguồn lỗi') + ': ' + tracking.clean(str(error), 300), 'generated_at': utcnow()})

    server = _ViewerServer((host, port), Handler)
    server.daemon_threads = True
    server.track_stats = stats
    server.track_identity = identity
    server.track_trees = trees
    if idle_exit:
        def watch():
            while True:
                time.sleep(5)
                if time.monotonic() - stats['last_request'] > idle_exit:
                    server.shutdown(); return
        threading.Thread(target=watch, daemon=True).start()
    return server


def url_of(server):
    host, port = server.server_address[:2]
    return f'http://{host}:{port}/'


def _write_marker(path, record):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.' + secrets.token_hex(4) + '.tmp')
    tmp.write_text(json.dumps(record, ensure_ascii=False), encoding='utf-8')
    os.replace(tmp, path)


def _read_marker(path):
    try:
        record = json.loads(Path(path).read_text(encoding='utf-8'))
        return record if isinstance(record, dict) and record.get('url') else None
    except (OSError, ValueError):
        return None


def serve(state_root, *, host='127.0.0.1', port=0, project_id=None, interval=2.0, announce=None, idle_exit=None, comparison=True, browser=False, so=()):
    """Run in this process until Ctrl+C. Prints one JSON line with the URL first; with `announce`, also writes it to that marker file (atomically).
    URL9692: a fixed port already held by this ledger's own server is reported as that server's address (`reused`, exit 0, nothing started);
    held by anything else, it is a LedgerError naming the port (no other port is tried)."""
    try:
        server = make_server(state_root, host=host, port=port, project_id=project_id, interval=interval, idle_exit=idle_exit, comparison=comparison, so=so)
    except OSError:
        if not port:
            raise
        kind, health, why = holder(host, port, state_root, project_id, so=so)
        if kind == 'same' and comparison:
            print(json.dumps(dict(_adopted(health, _url_at(host, port), state_root), reused=True,
                                  note=f'cổng {port} đã có server theo dõi của chính sổ này: dùng địa chỉ đó, không mở server thứ hai.'), ensure_ascii=False), flush=True)
            return 0
        raise LedgerError(busy_message(port, why)) from None
    record = {'url': url_of(server), 'pid': os.getpid(), 'instance': server.track_identity['instance'], 'version': server.track_identity['version'],
              'state_root': str(Path(state_root).resolve()), 'state_root_id': server.track_identity['state_root_id'], 'project_id': project_id, 'poll_seconds': interval,
              'read_only': True, 'started_at': utcnow(), 'note': 'Ctrl+C hay đóng cửa sổ này chỉ đóng trang theo dõi; worker không dừng.'}
    if not comparison:
        record.update(comparison='off', note=COPY_NOTE)
    if so:
        record['so'] = server.track_identity['so']
    try:
        print(json.dumps(record, ensure_ascii=False), flush=True)
        if announce:
            _write_marker(announce, record)
        if browser:
            import webbrowser
            threading.Thread(target=webbrowser.open, args=(record['url'],), daemon=True).start()
        server.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        if announce:
            current = _read_marker(announce)
            if current and current.get('instance') == record['instance']:     # only our own marker: a newer server's marker is left alone
                try: Path(announce).unlink()
                except OSError: pass
    return 0


def identity(url, timeout=1.5):
    """The /api/health record of whatever answers at `url`, or None. Asked directly, never through a proxy (R5 round 5): urllib's default opener
    sends 127.0.0.1 to HTTP(S)_PROXY / a manual system proxy, which would hide every local viewer from open, status and stop."""
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url + 'api/health', timeout=timeout) as r:
            value = json.loads(r.read().decode('utf-8'))
            return value if isinstance(value, dict) and value.get('ok') is True else None
    except (OSError, ValueError, http.client.HTTPException):      # not HTTP at all, e.g. a closed port connected to itself
        return None


def _same_root(health, state_root):
    """Does the server that sent `health` read `state_root`? By the fingerprint `state_root_id` (root_id) when it sends one: its `state_root`
    passed the R3 outbound guard, so a path that looks like a secret arrives masked, and masked paths can be equal for two ledgers (R5 round 5).
    A server without the fingerprint (an older wheel) is compared by its path, as before."""
    if health.get('state_root_id'): return health.get('state_root_id') == root_id(state_root)
    return os.path.normcase(str(health.get('state_root') or '')) == os.path.normcase(str(Path(state_root).resolve()))


def reusable(record, health, state_root, project_id, here=None, so=()):
    """(ok, reason): may `track open` reuse the server the marker `record` names, given what its URL answered (`health`)? Only when the server
    is the very one the marker was written for (instance), runs the same wheel, reads the same state root and has the same project scope."""
    here = here or version()
    if not record: return False, 'không có marker'
    if not record.get('instance'): return False, 'marker không có định danh (server của wheel cũ): không dùng lại'
    if not health: return False, 'server trong marker không trả lời'
    if health.get('instance') != record['instance']: return False, 'định danh khác: cổng trong marker đang do tiến trình khác trả lời; không dùng lại, không dừng tiến trình đó'
    if health.get('version') != here: return False, f"version khác: server chạy {health.get('version')}, lệnh này là {here}"
    if not _same_root(health, state_root): return False, 'state-root khác'
    if (health.get('project_id') or None) != (project_id or None): return False, 'phạm vi project khác'
    if (health.get('so') or []) != so_ids(so): return False, 'sổ thêm (--so) khác'
    if health.get('pid') != record.get('pid'): return False, 'PID khác với marker'
    return True, None


# ---- process identity (R5 round 4, 03/11) -----------------------------------------------------------------------------------------------------
# A pid alone is not an identity: Windows reuses pids. Every decision below holds the process by HANDLE first (no other process can get that pid
# while a handle to it is open), tells a recycled pid from the server by creation time (a server writes its own `started_at` after its process
# was created, so a process created later is another one) and terminates through that same handle. Elsewhere the pid is used as is (os.kill)
# and a creation time is unknown.
_LOOPBACK_URL = re.compile(r'http://(?:127\.0\.0\.1|localhost|\[::1\]):[0-9]{1,5}/')
_INSTANCE = re.compile(r'[0-9a-f]{8,64}')
_K32 = None


def _int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _parse_time(value):
    """An ISO 8601 time with its zone (as `utcnow()` writes `started_at`) as an aware datetime; None for anything else."""
    import datetime as _dt
    if not isinstance(value, str) or not value.strip(): return None
    try:
        when = _dt.datetime.fromisoformat(value.strip().replace('Z', '+00:00'))
    except ValueError:
        return None
    return when if when.tzinfo else None


def _k32():
    """kernel32 with the signatures used here, and the PROCESSENTRY32W structure (Windows only)."""
    global _K32
    if _K32 is None:
        import ctypes
        from ctypes import wintypes
        k = ctypes.WinDLL('kernel32', use_last_error=True)

        class Entry(ctypes.Structure):
            _fields_ = [('dwSize', wintypes.DWORD), ('cntUsage', wintypes.DWORD), ('th32ProcessID', wintypes.DWORD), ('th32DefaultHeapID', ctypes.c_void_p),
                        ('th32ModuleID', wintypes.DWORD), ('cntThreads', wintypes.DWORD), ('th32ParentProcessID', wintypes.DWORD),
                        ('pcPriClassBase', wintypes.LONG), ('dwFlags', wintypes.DWORD), ('szExeFile', wintypes.WCHAR * 260)]
        for name, res, args in (('OpenProcess', wintypes.HANDLE, (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)),
                                ('GetProcessTimes', wintypes.BOOL, (wintypes.HANDLE,) + (ctypes.POINTER(wintypes.FILETIME),) * 4),
                                ('TerminateProcess', wintypes.BOOL, (wintypes.HANDLE, wintypes.UINT)),
                                ('WaitForSingleObject', wintypes.DWORD, (wintypes.HANDLE, wintypes.DWORD)),
                                ('CloseHandle', wintypes.BOOL, (wintypes.HANDLE,)),
                                ('CreateToolhelp32Snapshot', wintypes.HANDLE, (wintypes.DWORD, wintypes.DWORD)),
                                ('Process32FirstW', wintypes.BOOL, (wintypes.HANDLE, ctypes.POINTER(Entry))),
                                ('Process32NextW', wintypes.BOOL, (wintypes.HANDLE, ctypes.POINTER(Entry)))):
            fn = getattr(k, name); fn.restype = res; fn.argtypes = args
        _K32 = (k, Entry)
    return _K32


class _Proc:
    """One process, held. On Windows by a HANDLE opened before any check, so its pid cannot pass to another process while we decide."""
    QUERY, SYNC, TERMINATE = 0x1000, 0x00100000, 0x0001          # PROCESS_QUERY_LIMITED_INFORMATION, SYNCHRONIZE, PROCESS_TERMINATE

    def __init__(self, pid, handle=None, can_terminate=True):
        self.pid, self.handle, self.can_terminate = pid, handle, can_terminate

    @classmethod
    def open(cls, pid):
        """The process that has `pid` now, held; None when no process has it (or one we may not even query: never a server of ours)."""
        pid = _int(pid)
        if not pid or pid <= 0: return None
        if os.name != 'nt':
            try:
                os.kill(pid, 0)
            except OSError:
                return None
            return cls(pid)
        k = _k32()[0]
        handle = k.OpenProcess(cls.QUERY | cls.SYNC | cls.TERMINATE, False, pid)
        if handle: return cls(pid, handle)
        handle = k.OpenProcess(cls.QUERY | cls.SYNC, False, pid)            # e.g. an elevated server seen from a normal shell: identified, not stoppable
        return cls(pid, handle, can_terminate=False) if handle else None

    def alive(self):
        if os.name != 'nt':
            try:
                os.kill(self.pid, 0); return True
            except OSError:
                return False
        return bool(self.handle) and _k32()[0].WaitForSingleObject(self.handle, 0) == 0x102     # WAIT_TIMEOUT: still running

    def created(self):
        """When the process was created (aware UTC datetime); None where unknown."""
        if os.name != 'nt' or not self.handle: return None
        import ctypes
        import datetime as _dt
        from ctypes import wintypes
        times = [wintypes.FILETIME() for _ in range(4)]
        if not _k32()[0].GetProcessTimes(self.handle, *(ctypes.byref(t) for t in times)): return None
        ticks = (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime
        return _dt.datetime(1601, 1, 1, tzinfo=_dt.timezone.utc) + _dt.timedelta(microseconds=ticks // 10)

    def terminate(self):
        if os.name != 'nt':
            try:
                os.kill(self.pid, signal.SIGTERM); return True
            except OSError:
                return False
        return bool(self.handle and self.can_terminate and _k32()[0].TerminateProcess(self.handle, 15))

    def wait(self, seconds):
        """True once the process has exited (waiting at most `seconds`)."""
        if os.name != 'nt':
            end = time.monotonic() + seconds
            while self.alive() and time.monotonic() < end: time.sleep(0.1)
            return not self.alive()
        return bool(self.handle) and _k32()[0].WaitForSingleObject(self.handle, int(max(0.0, seconds) * 1000)) == 0

    def close(self):
        if os.name == 'nt' and self.handle:
            _k32()[0].CloseHandle(self.handle)
        self.handle = None


def _same_process(proc, since):
    """True: `proc` runs and was created no later than `since` (the start stamp a server wrote itself), so it IS that server's process.
    False: it does not run, could not be held (no such pid), or is a newer process that got the pid. None: cannot tell (no stamp/creation time)."""
    if proc is None or not proc.alive(): return False
    if since is None: return None
    created = proc.created()
    if created is None: return None
    return created <= since


def _answer(url, proc=None, since=None, quick=2.0, patient=(5.0, 10.0)):
    """/api/health of `url`, asked again with longer timeouts while the process that should answer is exactly still the one that wrote `since`
    (R5 round 4: a server slowed down by load is not a dead server). A pid that no longer runs needs no second try."""
    health = identity(url, timeout=quick)
    for timeout in patient:
        if health is not None or _same_process(proc, since) is not True: break
        time.sleep(0.3)
        health = identity(url, timeout=timeout)
    return health


def _descendants(root, depth=4):
    """Windows: the processes `root` created (and theirs), held. A process counts only when its recorded parent pid is the parent's AND it was
    created no earlier than that parent: a process whose recorded parent pid is a recycled number is older than the parent and is left alone."""
    if os.name != 'nt' or root is None: return []
    import ctypes
    k, Entry = _k32()
    snap = k.CreateToolhelp32Snapshot(0x2, 0)                               # TH32CS_SNAPPROCESS
    if not snap or snap == ctypes.c_void_p(-1).value: return []
    pairs = []
    try:
        entry = Entry(); entry.dwSize = ctypes.sizeof(Entry)
        more = k.Process32FirstW(snap, ctypes.byref(entry))
        while more:
            pairs.append((entry.th32ProcessID, entry.th32ParentProcessID))
            more = k.Process32NextW(snap, ctypes.byref(entry))
    finally:
        k.CloseHandle(snap)
    found, level = [], [root]
    for _ in range(depth):
        nxt = []
        for parent in level:
            born = parent.created()
            for pid, ppid in pairs:
                if ppid != parent.pid or pid in (parent.pid, root.pid) or any(p.pid == pid for p in found + nxt): continue
                kid = _Proc.open(pid)
                if kid is None: continue
                created = kid.created()
                if born is None or created is None or created < born:
                    kid.close(); continue
                nxt.append(kid)
        found += nxt; level = nxt
        if not nxt: break
    return found


def _brief(health):
    return {k: health.get(k) for k in ('server', 'instance', 'pid', 'state_root', 'version', 'project_id')} if health else None


def _marker_now(marker):
    current = _read_marker(marker)
    return {k: current.get(k) for k in ('url', 'pid', 'instance', 'project_id', 'started_at')} if current else None


def _remove_marker_of(marker, lock, instance):
    """Remove the marker only when it names `instance` — under the open lock, so a marker another `track open` writes meanwhile is never lost.
    No marker naming it: nothing is touched (not even the lock, so a stop never creates the tracking folder)."""
    first = _read_marker(marker)
    if first is None or first.get('instance') != instance: return False
    end = time.monotonic() + 3.0
    fd = _lock(lock)
    while fd is None and time.monotonic() < end:
        time.sleep(0.1); fd = _lock(lock)
    if fd is None: return False
    try:
        current = _read_marker(marker)
        if current is None or current.get('instance') != instance: return False
        try:
            Path(marker).unlink(); return True
        except OSError:
            return False
    finally:
        _unlock(fd, lock)


def _end(proc, url, instance, wait):
    """Terminate the held process, then wait until it has exited and `url` no longer answers as `instance`. Returns (stopped, reason)."""
    if proc is None: return False, 'không giữ được tiến trình đó để dừng'
    if not proc.terminate() and proc.alive():                         # a server that exited by itself meanwhile is simply over
        return False, 'không gửi được tín hiệu dừng (tiến trình chạy với quyền khác)'
    proc.wait(wait)
    still = identity(url, timeout=0.5)
    stopped = not proc.alive() and not (still and still.get('instance') == instance)
    return stopped, None if stopped else 'server vẫn trả lời sau tín hiệu dừng'


def _abandon(child, marker, old_instance):
    """Undo a `track open` that fails after starting a server (R5 round 4): the whole tree it started ends — our own Popen and what it created
    (on Windows the venv launcher runs the real python as its child) — and the marker is removed only when that tree wrote it, or when it names a
    server whose process is gone. Runs under the open lock (no other `track open` writes the marker meanwhile)."""
    root = _Proc.open(child.pid) if child.poll() is None else None      # the same process: Popen holds its handle, its pid is not reusable
    tree = _descendants(root)
    if root: root.close()
    if child.poll() is None:
        try:
            child.kill()
        except OSError:
            pass
    try:
        child.wait(timeout=10)
    except subprocess.TimeoutExpired:
        pass
    ended, running = ([child.pid], []) if child.poll() is not None else ([], [child.pid])
    for proc in tree:                                    # the venv launcher's job usually ends them with it; made sure through the handles taken before
        if proc.alive(): proc.terminate()
        (ended if proc.wait(10) else running).append(proc.pid)
        proc.close()
    record, removed = _read_marker(marker), False
    if record and record.get('instance') != old_instance and record.get('pid') not in running:
        held = _Proc.open(record.get('pid')) if record.get('pid') not in ended else None
        try:
            gone = record.get('pid') in ended or _same_process(held, _parse_time(record.get('started_at'))) is False
        finally:
            if held: held.close()
        if gone:
            try:
                marker.unlink(); removed = True
            except OSError:
                pass
    return {'ended': ended, 'still_running': running, 'marker_removed': removed}


def _lock(path):
    """Create the open lock exclusively; a lock older than LOCK_STALE_SECONDS is a leftover and is taken over. Returns the fd or None."""
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(2):
        try:
            return os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            try:
                if time.time() - path.stat().st_mtime > LOCK_STALE_SECONDS: path.unlink(); continue
            except OSError:
                continue
            return None
    return None


def _unlock(fd, path):
    try: os.close(fd)
    except OSError: pass
    try: Path(path).unlink()
    except OSError: pass


_IDLE_AUTO = object()
IDLE_EXIT_FREE_PORT = 1800


def open_page(state_root, *, host='127.0.0.1', port=0, project_id=None, interval=2.0, project=None, explicit_state_root=None, idle_exit=_IDLE_AUTO,
              browser=True, spawn=True, wait=30.0, plan=None, so=()):
    """Reuse the live detached server of this state root when its identity matches (see `reusable`), else start one; then open the page.
    `spawn=False` only reports (no server is started). Concurrent calls serialise on the open lock.
    R5 round 4: the marker's server is asked again with longer timeouts while its process is exactly still running (a slow server is reused,
    not replaced); a started server has `wait` seconds (30: a loaded machine needs 4-10 s) to answer with its identity; and a failed open never
    leaves a server running — on a timeout, an early exit or an error the tree it started is ended and a marker that tree wrote is removed.
    R5 round 5: under the lock the marker is read again (a concurrent open may have handed over a reusable server meanwhile: reuse it) and only
    the marker that failed is removed; the child gets absolute paths; a failure note says which pids could not be ended, if any.
    URL9692: `idle_exit` left out is IDLE_EXIT_FREE_PORT (1800 s) for port 0 and none for a fixed port (the server stays); a fixed port that is
    taken is reused when it is this ledger's own server (its marker is written again), else reported and nothing is started (no other port)."""
    if idle_exit is _IDLE_AUTO:
        idle_exit = None if port else IDLE_EXIT_FREE_PORT
    state_root = Path(state_root).resolve()
    marker, lock = marker_paths(state_root)
    here = version()
    if plan and (not project_id or host not in ('localhost', '127.0.0.1')):
        raise ValueError('Mở lại việc cần đúng dự án và địa chỉ loopback.')

    linked = project_id                        # the project the address of the task names
    if plan and port:                          # a page of this ledger that serves every project (the background one) shows this task as well
        held = identity(_url_at(host, port))
        if held and not held.get('project_id') and _same_root(held, state_root): project_id = None

    def check(patient=False):
        record = _read_marker(marker)
        health = None
        if plan and record and not _LOOPBACK_URL.fullmatch(str(record.get('url', ''))):
            return record, None, False, 'URL ngoài loopback'
        if record and patient:
            proc = _Proc.open(record.get('pid'))
            try:
                health = _answer(record['url'], proc, _parse_time(record.get('started_at')))
            finally:
                if proc: proc.close()
        elif record:
            health = identity(record['url'])
        ok, why = reusable(record, health, state_root, project_id, here, so=so)
        if ok and port and urllib.parse.urlsplit(record['url']).port != port:
            return record, health, False, 'cổng khác với cổng yêu cầu'
        return record, health, ok, why

    def opened(record, reused, **more):
        url = record['url']
        if plan:
            url += '?' + urllib.parse.urlencode({'plan': plan, 'project_id': linked})
            more['task_url'] = url
        if browser:
            import webbrowser; webbrowser.open(url)
        return dict(record, reused=reused, version_here=here, **more)

    record, health, ok, why = check(patient=True)
    if ok: return opened(record, True)
    refused = {'marker': record, 'reason': why}
    fd = _lock(lock)
    if fd is None:                                   # another `track open` is starting a server right now: wait for its marker instead of a second server
        end = time.monotonic() + wait + 4
        while time.monotonic() < end:
            record, health, ok, why = check()
            if ok: return opened(record, True, waited_for_other_open=True)
            time.sleep(0.2)
        return {'error': 'một lần `track open` khác đang chạy và chưa để lại server dùng lại được', 'refused': refused}
    try:
        current = _read_marker(marker)               # R5 round 5: the marker may have changed between the check above and this lock (another open finished)
        if (current or {}).get('instance') != (record or {}).get('instance') or (current is None) != (record is None):
            record, health, ok, why = check(patient=True)
            if ok: return opened(record, True, waited_for_other_open=True)
            refused = {'marker': record, 'reason': why}
        if not spawn:
            return {'error': 'không có server dùng lại được', 'refused': refused, 'version_here': here}
        if port and record and health and urllib.parse.urlsplit(record['url']).port == port:
            return {'error': busy_message(port, f'một trang theo dõi có định danh khác, không dùng lại được ({why})'), 'port': port, 'busy': True, 'refused': refused}
        if port and _port_taken(host, port):         # URL9692 a1: a taken fixed port is reused (this ledger's own server) or reported; never another port
            kind, held, why = holder(host, port, state_root, project_id, here, so=so)
            if kind == 'same':
                adopted = _adopted(held, _url_at(host, port), state_root)
                _write_marker(marker, adopted)       # the lock is held: `track status`/`track stop` find this server from now on
                return opened(adopted, True, found_on_port=True)
            return {'error': busy_message(port, why), 'port': port, 'busy': True, 'holder': _brief(held), 'refused': refused}
        old_instance = (record or {}).get('instance')
        current = _read_marker(marker)               # the lock is held: only a server can write it now; remove exactly the marker that failed `reusable`
        if (current is None and marker.exists()) or (not health and current is not None and record is not None and current.get('instance') == old_instance):
            try: marker.unlink()
            except OSError: pass
        # R5 round 5: the child runs with cwd=TEMP, so it gets absolute paths (a relative --state-root/--project would name a folder under TEMP);
        # it always serves the state root resolved here, which the marker, the lock and the identity checks of this call are computed from
        args = [sys.executable, '-X', 'utf8', '-m', 'onecrew.v2.tracking_cli', '--project', str(Path(project).resolve() if project else Path.cwd().resolve())]
        args += ['--state-root', str(state_root)]
        args += ['track', 'serve', '--host', host, '--port', str(port), '--interval', str(interval), '--announce', str(marker)]
        if project_id: args.append('--project-only')
        for path in so or ():
            args += ['--so', str(Path(path).resolve())]
        flags = (subprocess.CREATE_NEW_PROCESS_GROUP | getattr(subprocess, 'DETACHED_PROCESS', 0)) if os.name == 'nt' else 0
        env = dict(os.environ, ONECREW_TRACK_IDLE_EXIT=str(idle_exit) if idle_exit else '', PYTHONSAFEPATH='1')     # `-m` must not pick a stray `onecrew` from the caller's cwd; '' = no idle exit
        import tempfile
        child = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True, creationflags=flags, env=env,
                                 cwd=tempfile.gettempdir())
        try:
            end = time.monotonic() + wait
            while True:
                record, health, ok, why = check()
                if record and record.get('instance') and record['instance'] != old_instance and ok:
                    return opened(record, False, idle_exit_seconds=idle_exit, refused=refused if refused['marker'] else None)
                if child.poll() is not None:
                    failure = {'error': 'server theo dõi thoát ngay khi khởi động', 'exit_code': child.returncode, 'refused': refused}
                    break
                if time.monotonic() >= end:
                    failure = {'error': f'server theo dõi không trả lời đúng định danh trong {wait:g} giây', 'pid': child.pid, 'last_reason': why, 'refused': refused}
                    break
                time.sleep(0.1)
        except BaseException:
            _abandon(child, marker, old_instance)
            raise
        undone = failure['undone'] = _abandon(child, marker, old_instance)
        if undone['still_running']:                  # R5 round 5: say what is really left, never "nothing left" when the tree could not be ended
            failure['note'] = ('track open thất bại và KHÔNG dừng được tiến trình nó vừa khởi động: pid ' + ', '.join(str(p) for p in undone['still_running'])
                               + ' vẫn chạy; marker do nó ghi (nếu có) được giữ để `track stop` (hoặc `track stop --url --instance --pid`) tìm thấy nó')
        else:
            failure['note'] = 'track open thất bại không để lại server nào: cây tiến trình nó vừa khởi động đã dừng; marker do cây đó ghi (nếu có) đã xóa'
        return failure
    finally:
        _unlock(fd, lock)


def status_page(state_root):
    """What `track open` would find: the marker, what its URL answers, and whether that is reusable (and why not)."""
    state_root = Path(state_root).resolve()
    marker, lock = marker_paths(state_root)
    record = _read_marker(marker)
    health = identity(record['url']) if record else None
    ok, why = reusable(record, health, state_root, (record or {}).get('project_id'), None)
    if why == 'sổ thêm (--so) khác' and (health or {}).get('so') == (record or {}).get('so'):     # status has no --so of its own: the marker's
        ok, why = True, None
    return {'state_root': str(state_root), 'marker_file': str(marker), 'marker': record, 'health': health, 'reusable': ok, 'reason': why, 'version_here': version(),
            'lock': lock.exists()}


def _same_server(record, health, state_root):
    """For `track stop`: the process the marker names is the one answering (same pid and state root; same instance when the marker has one)."""
    return bool(record and health and health.get('pid') == record.get('pid') and str(health.get('server', '')).startswith('OneCrewTrack/')
                and _same_root(health, state_root)
                and (not record.get('instance') or health.get('instance') == record['instance']))


def stop_page(state_root, wait=10.0):
    """Stop the detached tracking server of this state root — only the process whose /api/health matches the marker. Never another process.
    A marker whose URL answers with another identity, or does not answer while its process is gone, is removed as stale (a file of ours;
    nothing is killed). R5 round 4: a server that does not answer while its process exactly still runs (the marker's pid, created before the
    marker's `started_at`) is slow, not dead — nothing is stopped and its marker is kept; the process is held by handle from before the check
    to the termination, so its pid cannot pass to another process in between."""
    state_root = Path(state_root).resolve()
    marker, lock = marker_paths(state_root)
    record = _read_marker(marker)
    if not record:
        return {'stopped': False, 'reason': 'không có marker: không có server nào được `track open` mở cho sổ này (server của `track serve` dừng bằng Ctrl+C)'}
    proc = _Proc.open(record.get('pid'))
    try:
        since = _parse_time(record.get('started_at'))
        health = _answer(record['url'], proc, since)
        if not _same_server(record, health, state_root):
            if health is None and _same_process(proc, since) is True:
                return {'stopped': False, 'reason': 'server trong marker không trả lời /api/health (đã hỏi lại lâu hơn) nhưng tiến trình của nó vẫn chạy: '
                                                    'không dừng gì, giữ marker; thử lại sau', 'marker_removed': False, 'marker': record, 'health': None}
            removed = _remove_marker_of(marker, lock, record.get('instance'))
            why = 'server trong marker không trả lời' if not health else 'tiến trình trả lời ở cổng đó không phải server của marker này (định danh/PID/sổ khác): không dừng tiến trình lạ'
            return {'stopped': False, 'reason': why, 'marker_removed': removed, 'marker': record, 'health': health}
        stopped, why = _end(proc, record['url'], record.get('instance'), wait)
        if stopped: _remove_marker_of(marker, lock, record.get('instance'))
        return {'stopped': stopped, 'pid': record['pid'], 'url': record['url'], 'instance': record.get('instance'), 'version': record.get('version'),
                'note': 'chỉ trang theo dõi dừng; worker không bị ảnh hưởng' if stopped else why}
    finally:
        if proc: proc.close()


def _is_target(health, state_root, instance, pid):
    if not health: return False, 'không có server nào trả lời /api/health ở url đó (đã hỏi lại lâu hơn khi tiến trình còn chạy)'
    if not str(health.get('server', '')).startswith('OneCrewTrack/'): return False, 'url đó không phải server theo dõi OneCrew'
    if not _same_root(health, state_root): return False, 'server ở url đó đọc sổ khác, không phải sổ này'
    if health.get('instance') != instance: return False, f"định danh khác: url đó do server instance {health.get('instance')} trả lời"
    if health.get('pid') != pid: return False, f"PID khác: server ở url đó báo pid {health.get('pid')}"
    return True, None


def stop_target(state_root, url, instance, pid, started_at=None, wait=10.0):
    """`track stop --url U --instance I --pid P [--started-at T]` (R5 round 4): stop exactly the tracking server that answers at U as instance I
    with pid P for THIS state root, even when the marker of the state root names another server; nothing else. P is held (Windows: by handle)
    BEFORE /api/health is asked, so the pid cannot pass to another process between the check and the stop. U must answer as a OneCrewTrack
    server of this state root with instance I and pid P (asked again with longer timeouts while P is exactly still the process that started at
    T); then P is terminated and U must stop answering as I. The marker is removed only when it names I. Anything else stops nothing and says
    why. `gone` (for a caller holding a pin): True = that server is certainly over (P no longer runs, or now belongs to a process created after
    T), False = its process still runs, None = cannot tell (P runs and no T is known: neither --started-at nor a marker naming I)."""
    state_root = Path(state_root).resolve()
    marker, lock = marker_paths(state_root)
    target = {'url': url, 'instance': instance, 'pid': pid}

    def refuse(reason, **more):
        return dict({'stopped': False, 'reason': reason, **target, 'gone': None, 'marker_removed': False}, **more)

    if not isinstance(url, str) or not _LOOPBACK_URL.fullmatch(url):
        return refuse('--url phải là http://127.0.0.1:<cổng>/ (hoặc localhost, [::1]) của một server theo dõi: không dừng gì')
    if not isinstance(instance, str) or not _INSTANCE.fullmatch(instance):
        return refuse('--instance phải là định danh hex (8-64 ký tự) mà server báo ở /api/health: không dừng gì')
    pid = _int(pid)
    if not pid or pid <= 0:
        return refuse('--pid phải là số dương: không dừng gì')
    target['pid'] = pid
    since = _parse_time(started_at) if started_at else None
    if started_at and since is None:
        return refuse('--started-at phải là thời điểm ISO 8601 có múi giờ (started_at mà server tự ghi): không dừng gì')
    record = _read_marker(marker)
    if since is None and record and record.get('instance') == instance and record.get('pid') == pid:
        since = _parse_time(record.get('started_at'))
    proc = _Proc.open(pid)
    try:
        health = _answer(url, proc, since)
        ok, why = _is_target(health, state_root, instance, pid)
        if not ok:
            same = _same_process(proc, since)
            gone = None if same is None else not same
            removed = bool(gone and record and record.get('instance') == instance and _remove_marker_of(marker, lock, instance))
            return refuse(why + ': không dừng gì', gone=gone, marker_removed=removed, health=_brief(health), marker_now=_marker_now(marker))
        created, reported = (proc.created() if proc else None), _parse_time(health.get('started_at'))
        if proc is None or (created and reported and created > reported):
            return refuse('tiến trình đang mang PID đó không phải server vừa trả lời ở url (không mở được, hoặc tạo sau khi server đó khởi động): không dừng gì',
                          marker_now=_marker_now(marker))
        stopped, why = _end(proc, url, instance, wait)
        removed = bool(stopped and _remove_marker_of(marker, lock, instance))
        return {'stopped': stopped, 'gone': True if stopped else None, **target, 'version': health.get('version'), 'project_id': health.get('project_id'),
                'marker_removed': removed, 'marker_now': _marker_now(marker), 'reason': why,
                'note': 'chỉ đúng server theo dõi này dừng; worker không bị ảnh hưởng' if stopped else why}
    finally:
        if proc: proc.close()


PAGE = r'''<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>OneCrew — theo dõi (chỉ đọc)</title>
<style>
:root{--bg:var(--paper);--fg:var(--ink);--mut:var(--ink2);--card:var(--sheet);--line:var(--rule);--blk:var(--fail);--acc:var(--ok);--ver:#0b7a75;--cls:var(--idle);--unk:#5b4a86;--need:var(--pen-bg);--needfg:var(--pen)}

*{box-sizing:border-box}html,body{margin:0}body{background:var(--bg);color:var(--fg);font:14px/1.45 system-ui,"Segoe UI",sans-serif;min-width:0}
body[data-view=list]{min-height:var(--list-return-height,0px)}
:focus-visible{outline:3px solid var(--focus);outline-offset:2px}
header{padding:8px 16px;border-bottom:1px solid var(--line);background:var(--card)}
.bar{display:flex;gap:10px;align-items:center;flex-wrap:wrap}h1{font-size:16px;margin:0}
#conn{padding:2px 8px;border-radius:12px;font-size:12px;border:1px solid var(--line);max-width:100%}
#conn.ok{background:#e6f4ea;color:#1e4620}#conn.bad{background:#fde2e2;color:#7a1f1f}#conn.src{background:#fff3cd;color:#5c4400}
.tools{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-top:6px}.tools label{font-size:12px;color:var(--mut);display:flex;gap:4px;align-items:center;min-width:0;max-width:100%}
input,select,button{font:inherit;padding:4px 8px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--fg);max-width:100%;min-width:0}
select{text-overflow:ellipsis}#chips{display:flex;gap:6px;flex-wrap:wrap;align-items:center}#chips button{font-size:12px;padding:2px 8px;border-radius:12px}#chips button[aria-pressed=true]{background:var(--sel);border-color:var(--run);font-weight:600}
.dsum{display:flex;gap:8px 14px;flex-wrap:wrap;margin:6px 0;align-items:baseline}.dsum .step{font-weight:600}.dsum a{color:var(--needfg);background:var(--need);padding:1px 8px;border-radius:10px;text-decoration:none;font-weight:600}
details.need{margin:6px 0}details.need>summary{color:var(--needfg);font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}details.need[open]>summary{white-space:normal}.need .q{font-weight:600;margin-top:4px}mark.ph{background:#ffd666;color:#3b2a00;padding:0 3px;border-radius:3px}
.dur{display:inline-block;height:8px;background:var(--run);border-radius:4px;vertical-align:middle;margin-right:6px}.st .g{margin-right:4px;font-size:11px}
li.task,.r2 span,.dhead,.dsum,#detail,#untracked{overflow-wrap:anywhere}.r2 span{min-width:0}
.gantt{margin:10px 0;border:1px solid var(--line);border-radius:8px;padding:8px;display:grid;grid-template-columns:minmax(0,1fr);gap:8px}.gantt>*{min-width:0}.gscroll{min-width:0}
.gtop{display:flex;gap:10px 14px;flex-wrap:wrap;align-items:center;font-size:12px;color:var(--mut)}.gtop select{padding:2px 6px;font-size:12px}
.legend{display:flex;gap:4px 12px;flex-wrap:wrap}.legend span{display:inline-flex;align-items:center;gap:4px;white-space:nowrap}.sw{display:inline-block;width:16px;height:8px;border-radius:2px}
.sw.execution,.seg.execution{background:var(--run)}.sw.reserved,.seg.reserved{background:repeating-linear-gradient(45deg,#9fb0cc 0 3px,#e3e9f3 3px 6px)}
.sw.wait,.seg.wait{background:var(--wait)}.sw.verification,.seg.verification{background:var(--ver)}
.sw.to_now,.seg.to_now{background:repeating-linear-gradient(-45deg,#c3c9d2 0 3px,#f2f4f7 3px 6px);border:1px dashed var(--mut);box-sizing:border-box}
.gscroll{overflow-x:auto;overflow-y:hidden}.gbody{display:grid;grid-template-columns:170px minmax(0,1fr)}
.gstale{color:var(--blk);font-weight:600}
.gaxis{height:22px;position:relative;border-bottom:1px solid var(--line);font-size:11px;color:var(--mut)}.gaxis span{position:absolute;top:3px;transform:translateX(-50%);white-space:nowrap}.gaxis span.first{transform:none}.gaxis span.last{transform:translateX(-100%)}.gchart{padding-right:8px;box-sizing:border-box}.gaxis i{position:absolute;top:0;bottom:0;border-left:1px solid var(--line)}
.grow{position:relative;height:28px;border-top:1px solid var(--line);box-sizing:border-box}.gtree .grow{padding:5px 6px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:12px}
.gtree .gh0{height:22px;border-top:0;color:var(--mut);font-size:11px;text-transform:uppercase;letter-spacing:.04em;padding:4px 6px}
.gtree .nodehead{font-weight:600;cursor:pointer}.gtree .att{padding-left:24px}.gtree .hist{padding-left:24px;color:var(--mut);cursor:pointer}.gtree .cur{color:var(--run)}
.gtree button.tg{border:0;background:none;padding:0 4px 0 0;cursor:pointer;color:inherit;font:inherit}
.gchart .grow{background:repeating-linear-gradient(90deg,transparent 0 calc(10% - 1px),var(--line) calc(10% - 1px) 10%)}
.seg{position:absolute;top:8px;height:12px;border-radius:3px;cursor:pointer;min-width:2px}.seg.wait{top:20px;height:5px}.seg.verification{top:3px;height:5px}
.seg:focus-visible,.mk:focus-visible{outline:3px solid var(--focus)}.seg.sel,.mk.sel{outline:2px solid var(--fg);outline-offset:1px}
.grow.old .seg,.grow.old .mk{opacity:.45}.mk{position:absolute;top:4px;transform:translateX(-50%);font-size:13px;line-height:1;cursor:pointer;color:var(--fg)}.mk.held{color:var(--blk)}.mk.pass{color:var(--ver)}.mk.fail{color:var(--blk)}.mk.plan{color:var(--mut)}
.nowline{position:absolute;top:0;bottom:0;border-left:2px dashed var(--mut);pointer-events:none}
.gside{border:1px solid var(--line);border-radius:8px;padding:8px;font-size:13px;min-width:0}.gside h4{margin:0 0 4px}.gside dl{display:grid;grid-template-columns:auto 1fr;gap:2px 10px;margin:4px 0;font-size:12px}.gside dt{color:var(--mut)}.gside dd{margin:0;overflow-wrap:anywhere}
.stale-need{background:#fde2e2;color:#7a1f1f;padding:6px 8px;border-radius:6px;margin:6px 0;font-size:12px}
#dconn{padding:2px 8px;border-radius:12px;font-size:12px;border:1px solid var(--line);max-width:100%;overflow-wrap:anywhere}#dconn.ok{color:var(--mut)}#dconn.bad{background:#fde2e2;color:#7a1f1f}#dconn.wait{color:var(--mut);border-style:dashed}
.dstatus{padding:6px 8px;border-radius:6px;margin:6px 0;font-size:12px;background:var(--sel)}.dstatus.err,.dstatus.stale{background:#fde2e2;color:#7a1f1f}.stale-tpl{background:#fde2e2;color:#7a1f1f;padding:2px 6px;border-radius:4px;margin-top:4px}.stale-need button{margin-left:8px;font-size:12px;padding:1px 6px}
@media (min-width:1400px){.gantt{grid-template-columns:minmax(0,1fr) 300px}.gside{align-self:start;max-height:60vh;overflow:auto}}
button{cursor:pointer}button.pri{background:var(--run);color:#fff;border-color:var(--run)}
.small{font-size:12px}.mut{color:var(--mut)}.note{margin:6px 0 0}code{font-family:ui-monospace,Consolas,monospace;font-size:12px;background:rgba(120,140,180,.14);padding:0 4px;border-radius:3px;word-break:break-all}
main{padding:12px 16px;display:grid;grid-template-columns:minmax(300px,2fr) minmax(360px,3fr);gap:12px;align-items:start}
section.pane{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px 12px;min-width:0}
#detailpane{position:sticky;top:8px;max-height:calc(100vh - 16px);overflow:auto}
h2{font-size:13px;margin:0 0 8px;color:var(--mut);text-transform:uppercase;letter-spacing:.04em}h3{font-size:13px;margin:14px 0 6px}h4{font-size:13px;margin:0}
#list{list-style:none;margin:0;padding:0}.task{padding:8px 8px;border-top:1px solid var(--line);cursor:pointer;border-left:4px solid transparent}
.task:first-child{border-top:0}.task:hover{background:rgba(120,140,180,.08)}.task[aria-selected=true]{background:var(--sel);border-left-color:var(--run)}.task.last{border-left-color:var(--line)}
.r1{display:flex;gap:8px;align-items:baseline;flex-wrap:wrap}.name{font-weight:600}.ttl{flex:1 1 180px;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.r2{display:flex;gap:10px;flex-wrap:wrap;margin-top:2px}.r3{margin-top:2px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.st{display:inline-block;padding:1px 8px;border-radius:10px;color:#fff;font-size:12px;white-space:nowrap}
.st.running{background:var(--run)}.st.waiting{background:var(--wait)}.st.blocked{background:var(--blk)}.st.unknown{background:var(--unk)}
.st.done{background:var(--cls)}.st.done.accepted{background:var(--acc)}.st.done.verified{background:var(--ver)}.st.done.closed{background:var(--cls)}
.needb{background:var(--need);color:var(--needfg);padding:1px 7px;border-radius:10px;font-size:12px;font-weight:600}
.need{background:var(--need);color:var(--needfg);padding:8px 10px;border-radius:8px;margin:8px 0}.need .q{font-weight:600}.opt{margin:6px 0 0;padding:6px 8px;border:1px solid rgba(0,0,0,.08);border-radius:6px;background:rgba(255,255,255,.35)}
.opt .cmd{display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin-top:3px}.copied{font-size:12px;margin-top:4px}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:6px;margin:8px 0}.tile{border:1px solid var(--line);border-radius:8px;padding:6px 8px;min-width:0}
.tile .l{font-size:11px;text-transform:uppercase;letter-spacing:.04em;color:var(--mut)}.tile .v{font-weight:600;margin-top:2px;overflow-wrap:anywhere}.tile .s{font-size:12px;color:var(--mut);overflow-wrap:anywhere}
.scroll{overflow:auto;max-width:100%}table{border-collapse:collapse;font-size:13px;min-width:100%}th,td{text-align:left;vertical-align:top;padding:4px 6px;border-top:1px solid var(--line);white-space:nowrap}th{color:var(--mut);font-weight:600;border-top:0}td.wrap{white-space:normal}
.grp{border:1px solid var(--line);border-radius:8px;padding:6px 8px;margin:6px 0}.grp .gh{display:flex;gap:8px;align-items:baseline;flex-wrap:wrap}
ol.ev{list-style:none;margin:4px 0 0;padding:0}.ev li{padding:3px 4px;border-top:1px solid var(--line);cursor:pointer;border-radius:4px}.ev li:hover{background:rgba(120,140,180,.08)}.ev li[aria-expanded=true]{background:var(--sel)}
.ev .t{color:var(--mut);font-size:12px;margin-right:6px;font-variant-numeric:tabular-nums}.ev .k{color:var(--mut);font-size:11px;margin-left:6px}.ev .clip{margin-left:6px;font-size:12px;color:var(--run)}
ul.uses{margin:2px 0 6px 14px;padding:0}ul.uses li{margin:1px 0}
.stale{opacity:.7}.evbox{margin:4px 0 4px 10px;padding:6px 8px;border-left:3px solid var(--line);font-size:13px}.evbox pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:40vh;overflow:auto;background:rgba(120,140,180,.08);padding:6px;border-radius:6px;font-size:12px;margin:4px 0 0}
details{margin:6px 0}summary{cursor:pointer;color:var(--mut)}summary:focus-visible{outline:3px solid var(--focus)}
.dhead{display:flex;gap:8px;align-items:center;flex-wrap:wrap}.dhead h2{margin:0;text-transform:none;letter-spacing:0;font-size:16px;color:var(--fg)}
#back{display:none}#empty,#nodetail{padding:8px;color:var(--mut)}.err{color:var(--blk)}.note .brief{display:none}
@media (min-width:900px){main[data-view=detail]{grid-template-columns:minmax(220px,1fr) minmax(420px,3.4fr)}main[data-view=detail] .task .r3{display:none}main[data-view=detail] .task{padding:6px 8px}}
@media (max-width:899px){main{display:block}main[data-view=list] #detailpane{display:none}main[data-view=detail] #listpane{display:none}#detailpane{position:static;max-height:none}#back{display:inline-block}
  .ttl{white-space:normal}.r3{white-space:normal}header{padding:6px 12px}main{padding:8px 12px}.note .long,#src{display:none}.note .brief{display:inline}.tools label span{display:none}
  .gbody{grid-template-columns:150px minmax(380px,1fr);min-width:540px}.gtree .grow{font-size:12px}.gaxis span.t1,.gaxis span.t3{display:none}}
@@WORK_STYLE@@

.gantt{padding:16px;gap:16px}.gantt:not(.has-selection){grid-template-columns:minmax(0,1fr)}.gside[hidden]{display:none}
.gintro b{font-size:17px}.gintro p{font-size:15px;margin:5px 0}.gintro>span,.ganchor,.gexplain{font-size:12px;color:var(--mut)}.ganchor{margin:7px 0 10px}.gexplain{line-height:1.5;margin:8px 0}
.gtop{font-size:13px;margin-top:12px}.legend{font-size:12px;margin:10px 0}.gbody{grid-template-columns:280px minmax(0,1fr)}
.gaxis{height:32px;font-size:12px}.gaxis span{top:6px}.gtree .gh0{height:32px;font-size:12px;padding:7px}
.grow{height:60px}.grow.nodehead{height:110px}.gtree .grow{white-space:normal;font-size:13px;padding:8px;overflow:hidden}.gtree .nodehead{display:flex;align-items:flex-start;gap:6px}
.gnselect{border:0;background:none;color:var(--fg);padding:0;text-align:left;flex:1;min-width:0;line-height:1.4}.gnselect strong{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;font-size:14px}.gnselect span,.gnselect small{display:block;font-size:12px;margin-top:4px;color:var(--mut)}.gnselect[aria-pressed=true]{color:var(--run)}.gtree .tg{min-width:24px;min-height:28px}
.grow.att small{display:block;font-size:11px;color:var(--mut)}.grow.hist,.grow.planrow{height:38px}.gchart .grow{background:none}.ggrid{position:absolute;top:0;bottom:0;border-left:1px solid var(--line);pointer-events:none}.goutput{padding:8px 0;border-bottom:1px solid var(--line)}.goutput>b{display:block;margin-bottom:5px}.gside>details{margin-top:12px}
.seg{top:28px;height:16px;min-width:3px}.seg:after{content:'';position:absolute;inset:-6px -3px}.seg.wait{top:49px;height:7px}.seg.verification{top:10px;height:7px}.nodehead .seg{top:48px}.nodehead .seg.wait{top:70px}.nodehead .seg.verification{top:28px}.nodehead .mk{top:8px}.gside{font-size:14px;padding:14px}.gside h4{font-size:16px}
@media(max-width:1100px){.gbody{grid-template-columns:240px minmax(0,1fr)}.gantt.has-selection{grid-template-columns:minmax(0,1fr)}}
@media(max-width:600px){.gantt{padding:10px}.gbody{grid-template-columns:190px minmax(300px,1fr);min-width:510px}.gaxis span{display:block!important}.gnselect strong{font-size:13px}.grow.nodehead{height:120px}}

@@SHELL_STYLE@@
/* ---- UIMOCK: the mockup's frame for the work page (after the older rules, which stay for the parts under "Xem sâu") ---- */
body{background:var(--paper);color:var(--ink);font:15px/1.45 "Segoe UI Variable Text","Segoe UI",system-ui,-apple-system,"Noto Sans",Roboto,sans-serif}
header.shell{padding:0 16px}header.shell h1{font-size:15px;margin:0}
main#main{display:grid;grid-template-columns:minmax(0,380px) minmax(0,1fr);gap:0;padding:0;align-items:start}
#main>section.pane{background:transparent;border:0;border-radius:0;padding:12px 16px 24px;min-width:0}
#main>#listpane{border-right:1px solid var(--rule);min-height:calc(100vh - 48px)}
#main>#detailpane{position:static;max-height:none;overflow:visible;max-width:none;margin:0}
@media (min-width:900px){main#main[data-view] #listpane,main#main[data-view] #detailpane{display:block}}
@media (max-width:899px){main#main{display:block}main#main[data-view=list] #detailpane{display:none}main#main[data-view=detail] #listpane{display:none}#main>#listpane{border-right:0;min-height:0}}
#main h2,#main h3{text-transform:none;letter-spacing:normal}
#listpane .vhead h2{font-size:20px;font-weight:650;letter-spacing:-.01em;color:var(--ink);margin:0}
.glance{display:flex;align-items:center;gap:10px;margin:2px 0 8px}
.hero{display:flex;align-items:center;gap:8px;font-size:15px;font-weight:600;color:var(--ink2);min-width:0}.hero b{font-size:30px;line-height:1;color:var(--ink)}
.need-names{list-style:none;margin:4px 0 0;padding:0;font-size:13.5px;color:var(--ink2);overflow-wrap:anywhere}.need-names b{color:var(--pen)}
.run-at{padding:12px 18px 0}.run-talk{list-style:none;margin:0;padding:8px 18px}
.hero.has-need,.hero.has-need b{color:var(--pen)}
.badges{display:flex;gap:6px;margin-left:auto}
details.badge{position:relative;margin:0;padding:0;border:0;background:transparent;border-radius:0}
details.badge>summary{display:flex;align-items:center;gap:4px;height:30px;padding:0 8px;border:1px solid var(--rule);border-radius:8px;background:var(--sheet);cursor:pointer;list-style:none;font-size:13px;font-weight:400;white-space:nowrap;color:var(--ink)}
details.badge>summary::-webkit-details-marker{display:none}details.badge>summary b{font-size:14px}
.badge-body{position:absolute;right:0;top:34px;z-index:4;width:340px;max-width:calc(100vw - 32px);max-height:60vh;overflow:auto;padding:8px 12px;border:1px solid var(--rule);border-radius:8px;background:var(--sheet);box-shadow:0 8px 24px rgba(20,27,39,.15);font-size:13.5px;overflow-wrap:anywhere}
#sbar .sbar{margin:0 0 8px}#sbar .sb{border:0;padding:0;min-height:0;height:14px;cursor:pointer}
#chips.fchips{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 8px}
#chips .fchip{display:inline-flex;align-items:center;gap:5px;font-size:13px;padding:3px 8px;min-height:0;border-radius:8px;border:1px solid var(--rule);background:var(--sheet);cursor:pointer;color:var(--ink)}
#chips .fchip .swatch{width:8px;height:8px;border-radius:50%}#chips .fchip b{font-weight:600}
#chips .fchip.hot{border-color:var(--pen);color:var(--pen)}#chips .fchip[aria-pressed=true]{background:var(--ink);border-color:var(--ink);color:var(--paper)}
.lsearch{display:flex;align-items:center;gap:6px;margin:0 0 6px;color:var(--ink2)}
.lsearch input{flex:1 1 auto;min-width:0;height:32px;min-height:0;padding:0 10px;border:1px solid var(--rule);border-radius:8px;background:var(--sheet);font-size:13.5px}
#factive{margin:0 0 6px}#empty{padding:6px 0;color:var(--ink2);font-size:13.5px}#empty:empty{display:none}
.lskel{display:block}.lskel i{display:block;height:44px;margin:0 0 6px;border-radius:6px;background:var(--line);opacity:.45}.lskel b{display:block;margin:0 0 8px;font-weight:400;font-size:13px;color:var(--mut)}   /* UIMOCK rev 9: the list's first read, as three grey rows: the task tiles paint from their own light read without waiting for it. 23/11: the rows say in words that the list is still being read, so neither a person nor a screenshot takes the empty rows for the list */
#list ul.lrows{list-style:none;margin:6px -16px 0;padding:0;border:0;border-radius:0;overflow:visible;background:linear-gradient(90deg,transparent 27px,var(--margin) 27px,var(--margin) 28px,transparent 28px)}
#list li.grp{margin:0;padding:12px 16px 2px 40px;font-size:13px;font-weight:600;color:var(--ink2);list-style:none;border:0}
#list li.task{display:grid;grid-template-columns:28px minmax(0,1fr) auto;align-items:center;gap:0;min-height:44px;padding:0 16px 0 0;margin:0;border:0;border-bottom:1px solid var(--rule);border-left:0;border-radius:0;background:transparent;cursor:pointer;overflow-wrap:normal}
#list li.task:first-child{border-top:0}#list li.task:hover{background:var(--sel)}
#list li.task[aria-selected=true]{background:var(--sel);box-shadow:inset 3px 0 0 var(--ink)}#list li.task.last{box-shadow:inset 3px 0 0 var(--ink2)}
.gut{display:flex;justify-content:center}.sline{display:flex;align-items:center;gap:10px;min-width:0;padding:0 10px 0 12px}
.tname{flex:1 1 auto;min-width:0;overflow:hidden;white-space:nowrap;text-overflow:ellipsis;font-size:14.5px}
.mini{display:flex;flex:none;gap:2px;height:6px}.mini i{width:10px;height:6px;border-radius:1px;flex:none}
.rmeta{display:flex;align-items:center;gap:6px;font-size:12.5px;color:var(--ink2);white-space:nowrap}
.rx{display:none!important}
.listfoot{font-size:12.5px;color:var(--ink2);margin:10px 0 4px}.listfoot .cov{margin:2px 0}
#untrackedbox{font-size:12.5px;color:var(--ink2);margin:6px 0}
#dconn{display:block;font-size:12.5px;color:var(--ink2);margin:0 0 6px}#dconn[hidden]{display:none}#dconn.bad{color:var(--fail)}
.pick{color:var(--ink2);padding:40px 0;text-align:center}
.thead{margin:0 0 4px}.ttop{display:none;align-items:center;gap:8px}@media (max-width:899px){.ttop{display:flex}}.ttop .tsp{flex:1 1 auto}
#detail #back{display:none;align-items:center;gap:4px;font-size:14px;padding:4px 10px;min-height:0;margin:0 0 4px;border-radius:6px;border:1px solid var(--rule);background:var(--sheet);color:var(--ink);cursor:pointer;font-weight:600}
@media (max-width:899px){#detail #back{display:inline-flex}}
#activityjobs .grp-run{font-size:12.5px;font-weight:600;color:var(--ink2);margin:10px 0 2px}
/* TRANGTHAT: a plan with runs takes the whole width, as the mockup's direction B */
@media (min-width:900px){main#main[data-view=detail][data-runs="1"]{grid-template-columns:minmax(0,1fr)}main#main[data-view=detail][data-runs="1"] #listpane{display:none}
main#main[data-runs="1"] #detail{max-width:1120px;margin:0 auto}main#main[data-runs="1"] #detail .ttop{display:flex}main#main[data-runs="1"] #detail #back{display:inline-flex}}
.b-dau{display:flex;flex-wrap:wrap;gap:16px 32px;margin:8px 0 24px;padding:0 0 16px;border-bottom:1px solid var(--rule)}.b-say{flex:1 1 520px;min-width:0;overflow-wrap:anywhere}
.b-line{margin:0 0 12px;font-size:18px;line-height:1.4}.b-ai{font-size:15px}.b-muc,.b-lead,.b-def{margin:0 0 12px;max-width:76ch;color:var(--ink2)}.b-kq{display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px;margin:0 0 12px}
.b-can{flex:0 1 300px;display:flex;flex-direction:column;justify-content:center;gap:4px;padding:12px 18px;border-radius:0 12px 12px 0;background:var(--pen-bg);box-shadow:inset 3px 0 0 var(--pen);color:var(--ink);text-decoration:none}.b-can .h{font-size:18px;font-weight:650;color:var(--pen)}
.b-sec{margin:0 0 24px}#detail .b-h{font-size:18px;font-weight:650;margin:0 0 8px;color:var(--ink)}.b-sec .lnk{display:inline-flex;align-items:center;gap:4px;min-height:36px;color:var(--run);font-weight:600;font-size:13px}
.rst{display:inline-block;padding:1px 9px;border-radius:6px;font-size:13px;font-weight:600;white-space:nowrap}.rst.ok{background:var(--ok-bg);color:var(--ok)}.rst.fail{background:var(--fail-bg);color:var(--fail)}.rst.stop{background:var(--pen-bg);color:var(--pen)}.rst.idle{background:var(--idle-bg);color:var(--ink2)}
.b-relay{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,2.2fr);gap:0 28px;list-style:none;margin:0;padding:0}.b-relay>li{display:flex;flex-direction:column;align-items:flex-start;gap:4px;min-width:0;padding:12px 0;border-top:3px solid var(--ink2)}
.r-who{font-weight:650}.r-parts{list-style:none;align-self:stretch;margin:0;padding:0}.r-parts>li{display:flex;flex-wrap:wrap;align-items:center;gap:0 12px;padding:6px 0 0;border-bottom:1px solid var(--rule);overflow-wrap:anywhere}.r-parts>li:last-child{border-bottom:0}.r-parts b{flex:1 1 60%}.money{font-weight:650;font-variant-numeric:tabular-nums}
.b-parties{list-style:none;margin:0;padding:0}.b-parties>li{display:flex;flex-direction:column;align-items:flex-start;gap:4px;min-width:0;padding:8px 0 10px 14px;border-left:3px solid var(--ink2);overflow-wrap:anywhere}.p-st{display:inline-flex;align-items:center;gap:4px}.p-talk,.p-list{list-style:none;align-self:stretch;margin:0;padding:0}.p-talk{max-height:420px;overflow:auto}
.rv-qa{margin:0 0 16px;padding:4px 0 4px 14px;border-left:3px solid var(--ink2);overflow-wrap:anywhere}.rv-qa code{margin-right:8px}.rv-raw{margin:16px 0}#task-review pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:420px;overflow:auto;margin:6px 0}.rv-nav{display:flex;flex-wrap:wrap;gap:4px 24px}.rv-near{margin:0}
.mx-wrap{overflow-x:auto}table.mx{width:100%;border-collapse:collapse;font-size:13px}table.mx th,table.mx td{padding:10px 12px;border-bottom:1px solid var(--rule);text-align:left;vertical-align:top}
table.mx thead th{font-size:12px;color:var(--ink2);border-bottom:1px solid var(--ink2)}table.mx thead th span{display:block;font-weight:400}table.mx thead th.stop span{color:var(--pen)}table.mx td .c{display:flex;flex-wrap:wrap;align-items:center;gap:2px 8px}
table.mx td.t,table.mx th.t{text-align:right}table.mx td.bad{background:var(--fail-bg)}table.mx tfoot th,table.mx tfoot td{border-bottom:0}table.mx tfoot tr.k th,table.mx tfoot tr.k td{border-top:1px solid var(--ink2)}
.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
@media (max-width:899px){.b-line{font-size:15px}.b-can{flex:1 1 100%}.b-relay{grid-template-columns:minmax(0,1fr)}.b-relay>li{border-top:0;border-left:3px solid var(--ink2);padding:8px 0 12px 14px}
.mx-wrap{overflow:visible}table.mx,table.mx tbody,table.mx tfoot,table.mx tr,table.mx th,table.mx td{display:block}table.mx thead{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
table.mx tr{padding:8px 0;border-bottom:1px solid var(--rule)}table.mx th,table.mx td{padding:2px 0;border:0}table.mx td.e{display:none}table.mx td.t{text-align:left}table.mx td[data-th]::before{content:attr(data-th);display:block;font-size:12px;font-weight:600;color:var(--ink2)}}
.xbtn{display:inline-flex;align-items:center;justify-content:center;width:30px;height:30px;min-height:0;padding:0;border-radius:6px;border:1px solid var(--rule);background:transparent;color:var(--ink2);cursor:pointer}
#detail .thead h2{font-size:22px;line-height:1.25;font-weight:650;letter-spacing:-.01em;margin:2px 0 6px;overflow-wrap:anywhere;color:var(--ink)}
.tmeta{display:flex;flex-wrap:wrap;align-items:center;gap:6px 12px;margin:0 0 10px;font-size:13px;color:var(--ink2)}
.tmeta>span,.tmeta>a{display:inline-flex;align-items:center;gap:5px}.tmeta a{color:var(--run)}.tmeta .src{font-size:12.5px}
#detail .tiles4{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:0;margin:0;background:var(--sheet);border:1px solid var(--rule);border-radius:10px;overflow:hidden}
#detail .tile4{border:0;border-radius:0;background:transparent;padding:12px 14px;min-width:0;min-height:150px;border-bottom:1px solid var(--rule);overflow-wrap:anywhere}
#detail .tile4:nth-child(odd){border-right:1px solid var(--rule)}#detail .tile4:nth-child(n+3){border-bottom:0}
#detail .tile4 h3{margin:0 0 6px;font-size:12.5px;font-weight:600;color:var(--ink2);text-transform:none;letter-spacing:0}
#detail .tile4.tneed{background:linear-gradient(90deg,var(--pen) 0,var(--pen) 3px,transparent 3px)}
.val{display:flex;align-items:center;gap:10px;margin:0 0 6px;font-size:20px;font-weight:650;line-height:1.2}.val small{font-size:14px;font-weight:500;color:var(--ink2)}
#detail .tile4 .next-act{font-size:14px;font-weight:600;color:var(--ink);margin:0 0 4px;overflow:hidden;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}
.line{display:flex;flex-wrap:wrap;align-items:center;gap:4px 6px;margin:4px 0 0;font-size:13px;color:var(--ink2);min-width:0}.line.run{color:var(--run)}
.line .ev-open,.line a.small{font-size:12.5px}.line button.ev-open{min-height:0;padding:1px 8px}
.mbar{display:flex;gap:2px;margin:0 0 6px}.mbar i{flex:1 1 0;height:10px;border-radius:2px}
.pulse{flex:none;width:8px;height:8px;border-radius:50%;background:var(--run);animation:pulse 1.6s ease-in-out infinite}@keyframes pulse{50%{opacity:.25}}
.dots{display:inline-flex;gap:3px;align-items:center}.dots i{width:9px;height:9px;border-radius:50%;border:1.5px solid var(--fail)}.dots i.used{background:var(--fail)}
#detail .tile4 .declist{margin:4px 0}#detail .tile4 .declist li{margin:2px 0;list-style:none}
#detail button.linkish{display:inline-flex;align-items:center;gap:4px;color:var(--run);font-size:13px;min-height:0}
#detail .tile4 .why-missing{font-size:13px}
#needs{font-size:13px;font-weight:600;color:var(--ink2);margin:16px 0 4px}
.deep{margin:18px 0 0}.deep>h3{margin:0 0 4px;font-size:13px;font-weight:600;color:var(--ink2)}
#detail details.deep-d{border:0;border-top:1px solid var(--rule);border-radius:0;background:transparent;padding:0;margin:0}#detail details.deep-d:last-child{border-bottom:1px solid var(--rule)}
#detail .deep-d>summary{display:flex;align-items:center;gap:10px;padding:9px 2px;cursor:pointer;list-style:none;font-weight:600;color:var(--ink);min-height:0}
.deep-d>summary::-webkit-details-marker{display:none}
.deep-d>summary::after{content:"";flex:none;width:7px;height:7px;margin-left:4px;border-right:2px solid var(--ink2);border-bottom:2px solid var(--ink2);transform:rotate(-45deg);transition:transform .15s}
.deep-d[open]>summary::after{transform:rotate(45deg)}.deep-d>summary>span:nth-of-type(2){flex:1 1 auto;min-width:0}
#detail .deep-d .cnt{font-size:12.5px;font-weight:400;color:var(--ink2);white-space:nowrap}
.deep-body{min-width:0;padding:2px 2px 14px 28px;font-size:14px;overflow-wrap:anywhere}.deep-wait{display:flex;align-items:center;gap:6px}
.golink{display:inline-flex;align-items:center;gap:6px;margin-top:8px;padding:5px 10px;border:1px solid var(--rule);border-radius:8px;background:var(--sheet);font-size:13.5px;font-weight:600;text-decoration:none;color:var(--ink)}
@media (max-width:560px){#detail .tiles4{grid-template-columns:minmax(0,1fr)}#detail .tile4{border-right:0!important;border-bottom:1px solid var(--rule)!important;min-height:0}#detail .tile4:last-child{border-bottom:0!important}}
@media (max-width:640px){#main>section.pane{padding:10px 12px 24px}#list ul.lrows{margin:6px -12px 0}}
@media (max-width:340px){#detail .tiles4{grid-template-columns:minmax(0,1fr)}#detail .tile4{border-right:0!important;border-bottom:1px solid var(--rule)!important}}
.tlist{margin:4px 0 14px;padding:12px 16px 4px;border:1px solid var(--rule);border-radius:12px;background:var(--sheet)}
.tlist h3,#main .tlist h3{margin:0 0 4px;font:600 12px/1.4 ui-monospace,Consolas,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink2)}
.tlist ol{list-style:none;margin:0;padding:0}.tlist li{display:flex;justify-content:space-between;align-items:flex-start;gap:14px;padding:11px 0;border-top:1px solid var(--rule)}.tlist li:first-child{border-top:0}
.tl-name{min-width:0;font-size:15px;line-height:1.4;overflow-wrap:anywhere;color:var(--ink)}.tl-name b{font-weight:700}.tl-name span{font-weight:600}
.tlist code.tl-role{display:block;margin:3px 0 0;padding:0;background:none;border-radius:0;font:13px/1.3 ui-monospace,Consolas,monospace;color:var(--ink2);word-break:normal}
.tl-st{flex:none;font:13px/1.4 ui-monospace,Consolas,monospace;white-space:nowrap;text-align:right;padding-top:1px}
.tl-st.ok{color:var(--ok)}.tl-st.run{color:var(--wait)}.tl-st.wait{color:var(--idle)}.tl-st.bad{color:var(--fail)}.tl-out{margin-top:3px;font-size:12.5px;color:var(--fail)}
.tl-sum{margin:0 0 6px;font-size:13.5px;line-height:1.5;color:var(--ink2);overflow-wrap:anywhere}.tl-sum b{color:var(--ink);font-weight:600}
.tlist details.tl-open{margin:0}.tlist .tl-open>summary{cursor:pointer;list-style:none;color:var(--ink)}.tl-open>summary::-webkit-details-marker{display:none}.tl-open>summary:hover>span{text-decoration:underline}
table.pv td.pv-name{white-space:normal;min-width:11em;max-width:26em;overflow-wrap:anywhere}table.pv details.pv-open{margin:0}table.pv .pv-open>summary{cursor:pointer;list-style:none;color:var(--ink)}
.tl-goal{margin:6px 0 2px;font-size:13.5px;line-height:1.5;color:var(--ink2);white-space:pre-wrap;overflow-wrap:anywhere}
.act-job{display:flex;align-items:baseline;justify-content:space-between;gap:1rem;text-decoration:none;color:inherit;border-bottom:1px solid var(--rule);padding:.8rem 0;overflow-wrap:anywhere}.act-job:hover strong,.act-job:focus-visible strong{text-decoration:underline}
.act-state{font-size:.875rem;white-space:nowrap}#activityjobs h2{margin:.65rem 0}
#activityjobs .act-job{padding:.65rem .55rem;border-radius:.4rem;align-items:flex-start;gap:.6rem}#activityjobs .act-job strong{font-weight:550;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
#activityjobs .act-job[aria-current="page"]{background:var(--band);box-shadow:inset 3px 0 var(--run)}#activityjobs .act-state{font-size:.78rem}
#activityagents h2{margin:.65rem 0}#activityagents .act-job{padding:.65rem .55rem;border-radius:.4rem;align-items:flex-start;gap:.6rem}#activityagents .act-job strong{font-weight:550;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}#activityagents .act-state{font-size:.78rem}
#task-activity{max-width:56rem;background:var(--sheet);color:var(--ink);border:1px solid var(--rule);border-radius:12px;overflow-wrap:anywhere}
#task-activity .thead{padding:16px 18px 0;margin:0}#task-activity #dtitle{margin:0}
.act-outcome{position:sticky;top:0;z-index:2;display:flex;align-items:baseline;flex-wrap:wrap;gap:2px 12px;padding:9px 18px 12px;background:var(--sheet);border-bottom:1px solid var(--rule)}
#handoff-result{display:inline-flex;align-items:center;gap:6px;font-size:16px}#handoff-result[data-tone=positive]{color:var(--ok)}#handoff-result[data-tone=attention]{color:var(--pen)}#handoff-action,.act-facts,.act-time,.act-unavailable{color:var(--ink2);font-size:13px}
.act-mode{display:flex;gap:15px;padding:0 18px;border-bottom:1px solid var(--rule)}
.act-mode button{background:transparent;color:var(--ink2);border:0;border-bottom:2px solid transparent;border-radius:0;padding:8px 0;font:inherit;font-weight:600}
.act-mode button[aria-pressed=true]{color:var(--ink);border-color:var(--run)}
.act-feed{margin:0;padding:14px 18px;list-style:none}.act-feed>li{display:grid;grid-template-columns:28px minmax(0,1fr);gap:10px;position:relative;padding:0}
.act-feed>li:not(:last-child)::before{content:"";position:absolute;left:13px;top:28px;bottom:0;border-left:1px solid var(--rule)}
.act-feed>li:not(:last-child) .act-content{padding-bottom:18px}.act-mark{width:28px;height:28px;display:grid;place-items:center;background:var(--band);border-radius:50%;color:var(--ink2)}
.act-mark.good{color:var(--ok);background:var(--ok-bg)}.act-mark.bad{color:var(--fail);background:var(--fail-bg)}
.act-who{display:flex;align-items:baseline;flex-wrap:wrap;gap:3px 6px;min-height:27px;padding-top:2px}.act-time{margin-left:auto;font-variant-numeric:tabular-nums}
.act-content p{margin:2px 0}.act-content details{margin:3px 0 0}.act-content summary{width:fit-content;max-width:100%;padding:3px 0;color:var(--run);font-size:14px}
.act-content details>div{background:var(--band);padding:8px 12px;margin:2px 0;border-radius:6px;white-space:pre-wrap}
#task-activity code{white-space:pre-wrap;overflow-wrap:anywhere}.act-diff{margin:2px 0;background:var(--band);padding:8px 12px;max-height:none;white-space:pre-wrap;overflow-wrap:anywhere;color:var(--ink);line-height:1.5}
.act-diff .add{color:var(--ok)}.act-diff .del{color:var(--fail)}.act-basis{font-size:12.5px;color:var(--ink2)}
.act-raw{padding:10px 18px}.act-raw ol{list-style:none;padding:0;margin:0}.act-raw li{border-bottom:1px solid var(--rule);padding:8px 0}.act-raw li:last-child{border:0}.act-raw time{margin-right:7px}
.act-facts{display:flex;flex-wrap:wrap;gap:2px 14px;padding:9px 18px;background:var(--band);border-radius:0 0 12px 12px}
#task-activity .act-empty{padding:8px 18px}
#task-activity.chain-view{width:100%;max-width:74rem;box-sizing:border-box;container-type:inline-size}
#task-activity.chain-view .thead{padding-bottom:5px}
.chain-view .thead details{margin:4px 0 2px}.chain-view .thead summary{color:var(--run);font-size:14px;width:fit-content;cursor:pointer;padding:3px 0}
.chain-view .act-outcome{align-items:center;justify-content:space-between;gap:6px 16px}
.chain-view .act-outcome #handoff-result{gap:8px}
.chain-view .act-outcome #handoff-action{font-size:14px}
.chain-actions{display:flex;align-items:center;gap:6px 16px;flex-wrap:wrap}
.qa-jump{border:0;background:none;color:var(--run);font:inherit;padding:3px 0;text-decoration:underline;text-underline-offset:.18em;cursor:pointer}
.chain-grid .chain-row[data-worker=kiro]{border-inline-start:3px solid var(--run)}
.chain-grid .chain-row[data-worker=codex]{border-inline-start:3px solid var(--ok)}
.chain-flow{margin:0;list-style:none;padding:4px 20px 8px}
.chain-stage{position:relative;display:grid;grid-template-columns:1.8rem minmax(0,1fr);column-gap:12px;padding:14px 0 2px}
.chain-stage:not(:last-child)::before{content:"";position:absolute;left:.88rem;top:42px;bottom:-14px;border-left:1px solid var(--rule)}
.chain-node{position:relative;display:grid;place-items:center;width:1.8rem;height:1.8rem;border-radius:50%;color:var(--run);background:var(--band);border:1px solid var(--rule);box-sizing:border-box}
.chain-stage.last-ok .chain-node{color:var(--ok);background:var(--ok-bg)}
.chain-block{min-width:0;padding-bottom:8px}
.chain-block h3{margin:2px 0 8px;font-size:16px;line-height:1.5;color:var(--ink)}
.chain-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(15rem,100%),1fr));gap:9px}
.chain-row{min-width:0;padding:8px 0 4px}
.chain-row+.chain-row{margin-top:6px;border-top:1px solid var(--rule)}
.chain-grid .chain-row{margin:0;padding:10px 12px 9px;border:1px solid var(--rule);border-radius:8px}
.chain-route{display:flex;align-items:baseline;flex-wrap:wrap;gap:4px 7px}
.chain-route strong{font-weight:650}.chain-arrow{color:var(--ink2)}.chain-route time{font-size:12px}
.chain-caption{margin:4px 0;font-size:15px;line-height:1.45}.chain-row summary{width:fit-content;max-width:100%;cursor:pointer;color:var(--run);padding:4px 0;font-size:14px}
.chain-message{white-space:pre-wrap;overflow-wrap:anywhere;max-height:26rem;overflow-y:auto;line-height:1.55;margin:2px 0 8px;padding:8px 12px;border-left:2px solid var(--rule);background:var(--band)}
.chain-rev{font-size:12px;color:var(--ink2);padding:2px 0}.chain-rev code{font-size:inherit}.chain-row .act-diff{max-height:26rem;overflow:auto}
.chain-verdict{display:inline-block;border-radius:4px;padding:0 .4rem;font-size:12px;line-height:1.6;font-weight:650;color:var(--pen);background:var(--band)}
.chain-verdict[data-code=PASS]{color:var(--ok);background:var(--ok-bg)}.chain-verdict[data-code=FAIL]{color:var(--fail);background:var(--fail-bg)}
@container (max-width:41rem){.chain-flow{padding-left:12px;padding-right:12px}.chain-stage{column-gap:8px}.chain-grid{grid-template-columns:minmax(0,1fr)}.chain-view .act-time{margin-left:auto}}
@media(pointer:coarse){.chain-row summary{min-height:44px;align-content:center}}
@media(max-width:500px){#task-activity .thead{padding:12px 12px 0}.act-outcome,.act-mode,.act-feed,.act-raw,.act-facts{padding-left:12px;padding-right:12px}.act-who{column-gap:4px}.act-time{margin-left:0}#handoff-action{flex-basis:100%}}
@media(pointer:coarse){.act-mode button,.act-content summary{min-height:44px;align-content:center}}
@media(max-width:560px){details.need>summary{white-space:normal}body #st-steps li{flex:1 1 auto;min-width:min-content;overflow-wrap:normal}}
</style></head><body data-view="list">
@@SPRITE@@
@@HEADER@@
<main id="main" data-view="list">
<section class="pane" id="listpane" aria-label="Danh sách công việc"><div class="vhead"><h2>Công việc</h2><span class="src" title="@@LEDGER_LABEL@@ · Chỉ đọc, đã lọc bí mật">@@LOCK@@@@LEDGER_LABEL@@ · Chỉ đọc</span></div>
<div class="glance"><div id="hero"></div><div class="badges">@@HOST_HTML@@</div></div>
<div id="sbar"></div>
<nav id="chips" class="fchips" role="group" aria-label="Lọc việc theo trạng thái"></nav>
<div id="factive" role="status" hidden></div>
<label class="lsearch">@@SEARCH@@<input id="q" type="search" placeholder="Tìm việc theo tên, mục tiêu, bước…" aria-label="Tìm theo tên việc, mục tiêu, bước"></label>
<div id="oldfilters" hidden><div id="viewsw" role="group" aria-label="Cách xem danh sách"><button type="button" data-list-mode="list" aria-pressed="true">Danh sách</button><button type="button" data-list-mode="board" aria-pressed="false">Bảng</button></div>
<details id="filters" data-k="filters"><summary>Bộ lọc <span id="fcount" class="small mut"></span></summary><div class="fbody">
<label>Dự án <select id="proj"><option value="">tất cả</option></select></label>
<label>Trạng thái <select id="kind"><option value="">tất cả</option><option value="need">Cần bạn quyết định</option><option value="running">Đang có lượt chạy</option><option value="idle">Im hơn 3 ngày</option><option value="inconclusive">Chưa kết luận</option><option value="recheck">Cần kiểm lại (việc đã so với bản hiện tại)</option><option value="todo">Chưa bắt đầu</option><option value="doing">Đang thực hiện</option><option value="fix">Cần sửa</option><option value="check">Chờ kiểm</option><option value="accept">Chờ nghiệm thu</option><option value="done">Hoàn tất</option><option value="stopped">Đã dừng</option><option value="unknown">Chưa xác định</option><option value="closed">Đã đóng</option><option value="ended">Đã kết thúc (nghiệm thu hoặc đóng)</option><option value="g_doing">Đang làm</option><option value="g_check">Chờ kiểm</option><option value="g_todo">Chưa bắt đầu</option><option value="g_done">Xong</option></select></label>
<label>Nguồn <select id="origin"><option value="">tất cả</option><option value="owner">Chủ giao</option><option value="ai">AI giao</option><option value="unknown">Chưa rõ nguồn</option><option value="spawned">Có việc AI phát sinh (việc sửa, việc con)</option></select></label>
<label>Thời gian <select id="tfield"><option value="created">Ngày tạo</option><option value="updated">Cập nhật cuối</option><option value="ended">Ngày kết thúc</option></select></label>
<label>Từ <input id="since" type="date" aria-label="Từ ngày"></label><label>Đến hết <input id="until" type="date" aria-label="Đến hết ngày"></label>
<label>Sắp xếp <select id="sort"><option value="attention">Cần xử lý trước</option><option value="updated">Cập nhật gần nhất</option><option value="created">Ngày tạo (cũ trước)</option><option value="deadline">Hạn hoàn thành (nếu có)</option></select></label>
</div></details></div>
<div id="sample" class="sample-banner" hidden>Các thẻ đang xem có nhãn “dữ liệu thử” trong tên. Kiểm tra đúng dự án và sổ trước khi chạy lệnh.</div>
<div id="empty"><span class="lskel" role="status" aria-busy="true" aria-label="Đang lấy danh sách việc từ sổ"><b>Đang đọc danh sách việc từ sổ…</b><i></i><i></i><i></i></span></div>
<div id="list" role="group" aria-label="Bảng công việc"></div>
<section id="activityjobs" aria-label="Công việc có hoạt động worker" hidden></section>
<section id="activityagents" aria-label="Agent con của phiên lead" hidden></section>
<div id="listfoot" class="listfoot" aria-live="polite"></div>
<details id="untrackedbox" data-k="untracked"><summary>Chưa được theo dõi</summary><div id="untracked" class="small"></div></details><span id="count" hidden></span></section>
<section class="pane" id="detailpane" aria-label="Chi tiết task"><span id="dconn" role="status" hidden></span><div id="detail"><div id="nodetail" class="pick">Chọn một việc trong danh sách.</div></div></section>
</main>
<script>
(function(){
var INTERVAL=@@INTERVAL@@, last=null, lastOk=null, lostSince=null, selected=null, lastViewed=null, detailData=null, detailSeq=null, detailToken=0, detailInflight=null, listSig=null, selEv=null, evState={}, copied=null;
var selStep=null, gRange='current', gPinnedWindow=null, gFold={}, staleNotes=[], knownNeeds={};
var detailFor=null, detailError=null, detailOkAt=null;   // R4: the selection detailData was fetched for; the current failure streak {since,last,message}; when it last loaded
var DETAIL_TIMEOUT=45000, DETAIL_TRIES=3, OVERVIEW_TIMEOUT=300000, detailTimeouts=0, detailRevived=false;   // P2 (Codex, dev12): a detail read is awaited up to 45 s, never replaced by a poll; after 3 timeouts with no answer shown in between the page stops retrying and offers a retry button; an overview read is awaited up to 5 minutes (a slow overview keeps working as before; one that never answers is reported)
var TECH=['attempt.','executor.managed','decision.recorded','execution.configured','budget.group','precondition.recorded','task.submitted','knowledge.delivered','estimate.','plan.step0_closed'];
var $=function(s){return document.querySelector(s)};
function shellInit(){@@SHELL_JS@@}
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function hms(s){if(typeof s!=='number')return 'chưa xác định';if(s>0&&s<1)return 'dưới 1s';s=Math.floor(s);var h=Math.floor(s/3600),m=Math.floor(s%3600/60),x=s%60;return h?h+'h'+String(m).padStart(2,'0')+'m':m?m+'m'+String(x).padStart(2,'0')+'s':x+'s'}
var TF={hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false},DF={day:'2-digit',month:'2-digit',year:'numeric'};
function when(t){if(!t)return '—';var d=new Date(t);return isNaN(d)?esc(t):d.toLocaleTimeString('vi-VN',TF)+' '+d.toLocaleDateString('vi-VN',DF)}
function clock(t){if(!t)return '—';var d=new Date(t);return isNaN(d)?esc(t):d.toLocaleTimeString('vi-VN',TF)}
function relText(t){var d=new Date(t);if(isNaN(d))return esc(t);var s=Math.round((Date.now()-d.getTime())/1000);if(s<5)return 'vừa xong';if(s<60)return s+' giây trước';if(s<3600)return Math.floor(s/60)+' phút trước';if(s<86400)return Math.floor(s/3600)+' giờ trước';return Math.floor(s/86400)+' ngày trước'}
function rel(t){return t?'<time data-rel="'+esc(t)+'" title="'+when(t)+'">'+relText(t)+'</time>':'—'}
function tick(){document.querySelectorAll('time[data-rel]').forEach(function(e){e.textContent=relText(e.getAttribute('data-rel'))});document.querySelectorAll('time[data-ago]').forEach(function(e){var v=agoShort(e.getAttribute('data-ago'));if(e.textContent!==v)e.textContent=v});   // repair 2 of 14/11 (OBS-2C): only the <time> elements rel() writes; any other element with a data attribute is never rewritten
  document.querySelectorAll('[data-live]').forEach(function(e){var s=parseFloat(e.getAttribute('data-live')),at=parseFloat(e.getAttribute('data-live-at'));if(!isNaN(s)&&!isNaN(at))e.textContent=hms(s+(Date.now()-at)/1000)})}
var GLYPH={running:'▶',waiting:'◔',blocked:'■',unknown:'?',done:'□',accepted:'✔',verified:'✓',closed:'□'};
function st(t){var g=t.outcome?GLYPH[t.outcome]:GLYPH[t.kind];return '<span class="st '+esc(t.kind)+(t.outcome?' '+esc(t.outcome):'')+'"><span class="g" aria-hidden="true">'+(g||'')+'</span>'+esc(t.label)+'</span>'}
var PHASE={pending:'chờ đến lượt',running:'đang chạy',held:'bị giữ',complete:'xong'},NSTATE={none:'chưa có đầu ra',produced:'đã tạo',verified:'đã kiểm',accepted:'đã nghiệm thu'};
function word(map,k){return '<span title="'+esc(k)+'">'+esc(map[k]||k||'—')+'</span>'}
function short(p){p=String(p||'');var parts=p.split(/[\\\/]/).filter(Boolean);return parts.length>2?'…'+parts.slice(-2).join('\\'):p}
function conn(cls,text){var c=$('#conn');c.className=cls;c.textContent=text;var h=$('#health');h.className='hstat '+cls;h.textContent=cls==='ok'?'':text}   // UIMOCK: the header says something only when the connection is not OK; the full line is under "i"
function narrow(){return window.matchMedia('(max-width:899px)').matches}
function setView(){var v=selected?'detail':'list';$('#main').setAttribute('data-view',v);document.body.setAttribute('data-view',v);navScope()}   // 13/11: the list's search and filters step aside on the detail page (kept, not reset)
function sameSel(a,b){return !!a&&!!b&&!!a.job===!!b.job&&a.plan===b.plan&&(a.project||'')===(b.project||'')&&(a.so||'')===(b.so||'')&&(a.review||'')===(b.review||'')}
function soOf(t){return t&&t.so&&!t.so.own?t.so.id:''}   // TRANGGOP: the ledger of a row of the merged list ('' = the page's own ledger)
function soq(sel){return sel&&sel.so?'&so='+encodeURIComponent(sel.so):''}
function urlOf(sel){return sel?(sel.job?'?task_id=':'?plan=')+encodeURIComponent(sel.plan)+(sel.project?'&project_id='+encodeURIComponent(sel.project):'')+soq(sel)+(sel.review?'&soat='+encodeURIComponent(sel.review):''):location.pathname}
function mine(){return detailData&&sameSel(detailFor,selected)?detailData:null}   // R4: the detail data only while it belongs to the CURRENT selection
function detailState(){return !selected?'none':mine()?(detailError?'stale':'ok'):!deepWanted?'head':(detailError?'error':'loading')}   // 'head': the four tiles only (UIMOCK D4)
function taskOf(sel){return sel&&!sel.job&&!sel.review?tasks().find(function(t){return t.selector===sel.plan&&(!sel.project||t.project_id===sel.project)&&(sel.so||'')===soOf(t)})||null:null}
function nameOf(sel){var t=taskOf(sel);return t?t.plan:String(sel.plan||'').replace(/^plan(-ns)?:/,'')}
function clockMs(ms){return ms?new Date(ms).toLocaleTimeString('vi-VN',TF):'?'}
function iso(ms){return ms?new Date(ms).toISOString():null}
function dind(){var e=$('#dconn'),k=detailState();if(k==='none'||k==='head'){e.hidden=true;e.className='';e.textContent='';return}   // the detail freshness, apart from the overview badge
  var n=nameOf(selected);e.hidden=false;
  if(k==='loading'){e.className='wait';e.textContent='chi tiết '+n+': đang lấy từ sổ…'}
  else if(k==='ok'){e.className='ok';e.textContent='chi tiết '+n+': cập nhật lúc '+clockMs(detailOkAt)}
  else{e.className='bad';e.textContent='chi tiết '+n+': lỗi tải từ '+clockMs(detailError.since)+(k==='stale'?' · đang hiện dữ liệu lúc '+clockMs(detailOkAt):' · chưa có dữ liệu')
    +(reading()?' · đang thử lại':detailTimeouts>=DETAIL_TRIES?' · đã ngừng tự thử (bấm Thử lại)':'')}}   // P2: a read in flight or the stop, also in the header
function crumbs(title,tab){return '<nav class="crumbs" aria-label="Đường dẫn"><button type="button" id="back">← Tất cả công việc</button><span class="sep" aria-hidden="true">›</span><span class="here">'+esc(title)+'</span>'+(tab?'<span class="sep" aria-hidden="true">›</span><span id="crumbtab">'+esc(tab)+'</span>':'')+'</nav>'}
function pendingPane(sel){var t=taskOf(sel),e=detailError;   // the selected task's own heading while its detail is loading or failed; nothing of any other task
  var h='<div class="thead"><div class="ttop"><button type="button" id="back">‹ Quay lại</button><span class="tsp"></span><button type="button" id="close" class="xbtn" title="Đóng việc này" aria-label="Đóng việc này">'+ic('x','sm')+'</button></div>'
    +'<h2 id="dtitle" data-k="dtitle" tabindex="-1">'+esc(t?fullName(t):nameOf(sel))+'</h2></div>';
  var since=detailInflight&&sameSel(detailInflight.sel,sel)?detailInflight.since:Date.now();
  h+=e?'<div id="dstatus" class="dstatus err" role="status" data-state="error" data-k="dstatus" tabindex="-1">Không tải được chi tiết task này ('+esc(e.message)+') từ '+clockMs(e.since)+', lần thử gần nhất <span id="dlast">'+clockMs(e.last)+'</span>; <span id="dnote">'+noteHtml()+'</span>. Chưa có dữ liệu chi tiết nào của task này nên không có câu hỏi hay mẫu lệnh nào để hiện.</div>'
      :'<div id="dstatus" class="dstatus" role="status" data-state="loading" data-k="dstatus" tabindex="-1">đang tải chi tiết… <span class="mut">(đã chờ <span data-live="0" data-live-at="'+since+'">0s</span>, tối đa '+DETAIL_TIMEOUT/1000+' s)</span></div>';
  $('#detail').innerHTML=h}
// ---- UIMOCK: the chips and the task head (the row helpers live with the work script)
var FCHIPS=[['need','Cần bạn','need'],['g_doing','Đang làm','doing'],['g_check','Chờ kiểm','check'],['g_todo','Chưa bắt đầu','todo'],['g_done','Xong','done'],['','Tất cả','all']];
function groupCounts(){var L=last&&last.list,g=L&&L.groups,c={need:0,doing:0,check:0,todo:0,done:0,all:0};
  if(g){['need','doing','check','todo','done'].forEach(function(k){c[k]=g[k]||0});c.all=g.all||0}
  else tasks().forEach(function(t){c[groupOf(t)]++;c.all++});
  activityJobs().filter(function(t){return jobVisible(t,true)}).forEach(function(t){var k=jobGroup(t);if(k)c[k]++;c.all++});return c}
function chipsHtml(){var kind=$('#kind').value,c=groupCounts();
  var onlyJobs=!(last&&last.list&&last.list.total)&&tasks().length===0&&activityJobs().length>0;
  return FCHIPS.map(function(f){var n=f[0]?c[f[2]]:c.all;return '<button type="button" class="fchip'+(f[0]==='need'&&n?' hot':'')+'" data-fchip="'+f[0]+'" aria-pressed="'+(kind===f[0])+'">'
    +(f[0]?'<span class="swatch sb-'+f[2]+'"></span>':ic('list','sm'))+esc(onlyJobs&&f[0]==='g_done'?'Đã chạy xong':f[1])+' <b>'+n+'</b></button>'}).join('')}
// TRANGTHAT: under the count, each loaded task that needs the reader, by name, with what to do about it (the server's rule: tracking_parts.needs_you)
function needWord(code){var m={approve:RW.nApprove,accept:RW.nAccept,request:RW.nRequest,stopped:RW.nStopped,owner_try:RW.nTry,stuck:RW.nStuck};return m[code]||RW.rwNeed}
function needRows(){return tasks().filter(function(t){return (t.needs_user||[]).length}).map(function(t){return [fullName(t),needWord(t.needs_user[0].kind)]})
  .concat(activityJobs().filter(function(t){return jobVisible(t,true)&&jobGroup(t)==='need'}).map(function(t){return [t.title||t.key||t.id,needWord(t.needs_owner?(t.acceptance==='pending'?'accept':'request'):'stuck')]}))}
function heroHtml(){var n=groupCounts().need,rows=n?needRows():[];return '<div class="hero'+(n?' has-need':'')+'">'+ic(n?'need':'ok','lg',n?'need':'ok')+'<span><b>'+n+'</b> việc cần bạn trong sổ</span></div>'
  +(rows.length?'<ul class="need-names" data-can-ban>'+rows.slice(0,8).map(function(r){return '<li>'+esc(r[0])+' · <b>'+esc(r[1])+'</b></li>'}).join('')+(rows.length>8?'<li>…</li>':'')+'</ul>':'')}
function sbarHtml(){var c=groupCounts();return '<div class="sbar" role="img" aria-label="'+esc(FCHIPS.slice(0,5).map(function(f){return f[1]+' '+c[f[2]]}).join(', '))+'">'
  +FCHIPS.slice(0,5).filter(function(f){return c[f[2]]}).map(function(f){return '<button type="button" class="sb sb-'+f[2]+'" data-fchip="'+f[0]+'" style="flex-grow:'+c[f[2]]+'" title="'+esc(f[1]+': '+c[f[2]])+'" aria-label="'+esc(f[1]+': '+c[f[2]])+'"></button>'}).join('')+'</div>'}
var headData=null,headFor=null,headToken=0,headSig=null,deepWanted=false,headBusy=null,headFails=0;
function headOf(sel){if(!sel)return null;var t=taskOf(sel),h=headData&&sameSel(headFor,sel)?headData:null;return h&&(h.parts||h.parties||!t)?h:t}      // TRANGTHAT: the light answer wins over the list row once it carries the runs / the parties (the list row has neither)
function viewData(){return mine()||(selected?headOf(selected):null)}
function paintHead(first){var h=headOf(selected);if(!h||mine())return;var s=first?null:snapshot();headSig=JSON.stringify(h);renderDetail(h);if(s)restore(s);if(first)afterSelect()}
function loadHead(sel){if(headBusy){if(sameSel(headBusy,sel))return;headBusy.ctl.abort()}      // TRANGDAU47: one light read at a time, as loadDetail has: the same selection waits for it, another one cancels it
  var tok=++headToken,ctl=new AbortController(),busy=headBusy={ctl:ctl,plan:sel.plan,project:sel.project,so:sel.so,job:sel.job,review:sel.review},tm=setTimeout(function(){ctl.abort()},DETAIL_TIMEOUT);      // TRANGDAU47: a limit, as every other detail read has. UIMOCK D4: the root as the list reads it, no timeline / evidence / comparison: the four tiles in well under a second
  fetch('/api/task?plan='+encodeURIComponent(sel.plan)+(sel.project?'&project_id='+encodeURIComponent(sel.project):'')+soq(sel)+'&part=head',{cache:'no-store',signal:ctl.signal})
  .then(function(r){return r.json().then(function(j){return [r.ok,j]})}).then(function(x){if(tok!==headToken||!sameSel(sel,selected))return;
    if(!x[0]||!x[1]||x[1].error){headFails++;headGone(sel);return}      // no head: the full read, as before
    var first=!headOf(sel);headFails=0;headData=x[1];headFor={plan:sel.plan,project:sel.project,so:sel.so};if(!mine()&&(first||JSON.stringify(headOf(sel))!==headSig))paintHead(first)})
  .catch(function(){if(tok!==headToken||!sameSel(sel,selected))return;headFails++;headGone(sel)})
  .then(function(){clearTimeout(tm);if(headBusy===busy)headBusy=null})}
function headGone(sel){if(headOf(sel)||mine())return;deepWanted=true;loadDetail('select');var s=snapshot();pendingPane(sel);restore(s)}   // nothing to show: the full read; its loading line counts from now, not from the read given up
function wantDeep(){if(!selected||mine())return;detailTimeouts=0;detailRevived=false;if(deepWanted&&reading())return;deepWanted=true;var v=viewData();if(v){var s=snapshot();renderDetail(v);restore(s)}dind();loadDetail('deep')}
function thead(d){var u=updatedOf(d),q=urlOf({plan:d.selector,project:d.project_id,so:selected&&selected.so});
  return '<div class="thead"><div class="ttop">'+(d.parts?'<button type="button" id="back">‹ Công việc</button>':'<button type="button" id="back">‹ Quay lại</button>')+'<span class="tsp"></span><button type="button" id="close" class="xbtn" title="Đóng việc này" aria-label="Đóng việc này">'+ic('x','sm')+'</button></div>'
    +'<h2 id="dtitle" data-k="dtitle" tabindex="-1">'+esc(fullName(d))+'</h2>'
    +'<p class="tmeta"><span data-state="'+stateKey(d)+'">'+stateIcon(d,'sm')+esc(statusWord(d))+'</span><span title="'+esc(d.project||'')+'">'+ic('box','sm')+esc(projName(d.project))+'</span>'
    +(u?'<span title="Cập nhật '+when(u)+'">'+ic('clock','sm','','Cập nhật')+'<time data-ago="'+esc(u)+'">'+agoShort(u)+'</time></span>':'')
    +'<span class="src" title="@@LEDGER_LABEL@@ · Chỉ đọc, đã lọc bí mật">'+ic('lock','sm')+'@@LEDGER_LABEL@@ · Chỉ đọc</span>'
    +'<a href="/sessions'+esc(q)+'">'+ic('robot','sm')+'Phiên Claude</a><a href="/direction'+esc(q)+'">'+ic('turn','sm')+'Hướng đi</a></p></div>'}
function navScope(){var q=selected?urlOf(selected):'',gop=!!(document.getElementById&&document.getElementById('gop-phien'));['sessions','direction'].forEach(function(k){var a=document.querySelector('[data-nav="'+k+'"]');if(a&&a.setAttribute)a.setAttribute('href',gop&&k==='sessions'&&!selected?'#phien':'/'+k+(selected&&selected.job?'':q))});
  var w=document.querySelector('[data-nav="work"]');if(w&&w.setAttribute)w.setAttribute('href',gop&&!selected?'#viec':'/'+q)}
function tasks(){var out=[];(last&&last.projects||[]).forEach(function(p){p.tasks.forEach(function(t){out.push(t)})});return out}
function ended(t){return t.root_status==='accepted'||t.root_status==='closed'}
function isRecheck(t){return (t.validity||{}).kind==='recheck'||sit(t).label==='Cần kiểm lại'}     // UI58 MC: the same rule as the server's stage filter (tracking_list._stage_ok)
function visible(){var cur=$('#proj').value,kind=$('#kind').value,src=$('#origin').value,raw=($('#q').value||'').trim(),q=raw.toLowerCase(),lf=last&&last.list&&last.list.filters,byServer=!!lf&&(lf.q||'')===raw;   // OBS-2C: the server already searched every root for this text (the client keeps filtering the loaded rows at once)
  return workOrder(tasks().filter(function(t){if(window.gopSo&&t.so&&t.so.id!==window.gopSo)return false;
    if(cur&&!(cur.startsWith('repo:')?cur.slice(5).split(',').includes(t.project_id):t.project===cur))return false;
    if(kind.indexOf('g_')===0&&groupOf(t)!==kind.slice(2))return false;if(kind==='need'&&!(t.needs_user||[]).length)return false;if(kind==='running'&&!(sit(t).activity||{}).running)return false;
    if(kind==='recheck'&&!isRecheck(t))return false;
    if(kind==='inconclusive'){if(sit(t).label!=='Chưa kết luận')return false}
    else if(kind==='idle'){var age=Date.parse(last.generated_at)-Date.parse((t.last_update||{}).at||t.created_at);if(!(age>3*86400000)||['done','closed'].includes(workStage(t)))return false}
    else if(kind==='ended'){if(!ended(t))return false}else if(kind&&kind.indexOf('g_')!==0&&kind!=='need'&&kind!=='running'&&kind!=='recheck'&&workStage(t)!==kind)return false;
    if(src==='spawned'){if(!((t.list||{}).links||{}).spawned)return false}else if(src&&(t.origin||{}).source!==src)return false;
    if(q&&!byServer&&workSearch(t).indexOf(q)<0)return false;return true}),$('#sort').value)}
// OBS-2C: the list is read a page at a time in the ledger's stable order (creation seq, newest first). `listFloor` is the creation seq of the
// last loaded row: every poll reads the same region again (rows created meanwhile come on top), "Xem thêm" asks for LIST_PAGE more below it.
// A change of filter starts a new list (listGen); an answer to an older request is never shown.
var LIST_PAGE=50,listGen=0,listFloor=null,listMore=0,qTimer=null;
function dayAt(v,plus){var m=/^(\d{4})-(\d{2})-(\d{2})$/.exec(v||'');if(!m)return null;return new Date(+m[1],+m[2]-1,+m[3]+(plus||0)).toISOString()}   // the reader's local midnight, as an instant
function listQuery(){var p={list:'1',limit:String(LIST_PAGE)},raw=($('#q').value||'').trim(),s=dayAt($('#since').value),u=dayAt($('#until').value,1);
  if(raw)p.q=raw;if($('#proj').value)p.project=$('#proj').value;if($('#kind').value)p.stage=$('#kind').value;if($('#origin').value)p.source=$('#origin').value;
  if(s||u){p.time=$('#tfield').value||'created';if(s)p.since=s;if(u)p.until=u}
  if(listFloor!==null)p.floor=String(listFloor);if(listMore)p.more=String(listMore);
  return Object.keys(p).map(function(k){return k+'='+encodeURIComponent(p[k])}).join('&')}
function relist(){reserveListScroll(0);listGen++;listFloor=null;listMore=0;render(true);fetchList()}
function loadMore(){listGen++;listMore=LIST_PAGE;var b=$('#more');if(b){b.disabled=true;b.textContent='đang tải thêm…'}fetchList()}
function footHtml(){var L=last&&last.list;if(!L)return '';
  var separateJobs=activityJobs().length;if(separateJobs&&!L.total)return '';
  var h='<p class="cov" id="coverage"><b>'+(L.complete?'Đã tải đủ':'Đang hiện một phần')+':</b> '+L.shown+' việc đã tải · tổng '+L.total+' việc trong sổ'
    +(L.matched_exact?(L.matched!==L.total?' · '+L.matched+' việc khớp bộ lọc':''):' · bộ lọc trạng thái xét từng việc: đã xét '+L.scanned+', thấy '+L.shown+' khớp')
    +(L.remaining?' · còn '+L.remaining+' việc '+(L.matched_exact?'khớp bộ lọc ':'')+'chưa '+(L.matched_exact?'tải':'xét'):'')+(separateJobs?' (phần kế hoạch)':'')+'.</p>';
  if(!L.complete)h+='<button type="button" id="more" data-k="more">Xem thêm '+Math.min(LIST_PAGE,L.remaining)+' việc</button>';
  if(L.leftover)h+='<p class="small" id="leftover">'+esc(L.leftover)+'</p>';
  if(L.unreadable)h+='<p class="small err">'+L.unreadable+' việc không đọc được: vẫn được đếm và hiện là chưa xác định.</p>';
  var V=L.validity||{};if(V.not_compared)h+='<div class="small" id="notcompared"><b>'+V.not_compared+' việc chưa so kết quả kiểm với bản hiện tại</b> · số “Cần kiểm lại” chỉ gồm việc đã so '+infoBox('notcompared',[esc(V.note||'')])+'</div>';   // UIMOCK: one line; the why behind (i)
  var ao=L.attention_outside||{};if(ao.count)h+='<p class="needout" id="needout">Ngoài phần đã tải còn '+ao.count+' việc đang chờ bạn: '+(ao.items||[]).map(function(x){return esc(x.plan)+' ('+esc(x.why)+')'}).join(', ')+(ao.count>(ao.items||[]).length?', …':'')+'. Chọn lọc “Cần bạn quyết định” để đọc đủ.</p>';
  return h+'<details class="small mut" data-k="listcov" id="listcov"><summary>Thứ tự và phạm vi của danh sách</summary><p>'+esc(L.order_basis)+'</p><p>'+esc(L.coverage)+'</p><p>'+esc(L.not_tracked)+'</p></details>'}
function paintFoot(){var f=$('#listfoot'),h=footHtml();if(f.innerHTML===h)return;var a=document.activeElement,had=a&&a.id==='more',cov=$('#listcov'),open=cov&&cov.open;f.innerHTML=h;if(open&&$('#listcov'))$('#listcov').open=true;if(had&&$('#more'))$('#more').focus({preventScroll:true})}
function row(t){var me={plan:t.selector,project:t.project_id,so:soOf(t)},sel=sameSel(selected,me),lastv=!sel&&sameSel(lastViewed,me);
  return '<li class="task'+(lastv?' last':'')+'" role="option" tabindex="0" aria-selected="'+sel+'" aria-label="'+esc(rowLabel(t))+'" title="'+esc(fullName(t))+'" data-plan="'+esc(t.selector)+'" data-project="'+esc(t.project_id)+'"'+(soOf(t)?' data-ledger="'+esc(soOf(t))+'"':'')+' data-stage="'+esc(workStage(t))+'" data-group="'+groupOf(t)+'" data-k="task:'+esc(t.project_id)+':'+esc(t.selector)+(soOf(t)?':'+esc(soOf(t)):'')+'">'
    +rowLine(t)+'<span class="rx" hidden>'+workItem(t)+'</span></li>'}
var listMode='list';   // UIMOCK D5: one list of one-line rows (the board left the default screen; workBoard stays for an old link)
function setMode(m){listMode=m==='board'?'board':'list';try{localStorage.setItem('onecrew-track-mode',listMode)}catch(e){}render(true)}
function filterSummary(){var parts=[],k=$('#kind'),p=$('#proj'),o=$('#origin'),q=($('#q').value||'').trim(),s=$('#since').value,u=$('#until').value,tf=$('#tfield');if(p.value)parts.push(p.value.startsWith('repo:')?'Các worktree của repo đã chọn':'dự án '+short(p.value));if(k.value&&FCHIPS.every(function(f){return f[0]!==k.value}))parts.push(k.options[k.selectedIndex].text);
  if(o.value)parts.push('nguồn: '+o.options[o.selectedIndex].text);if(s||u)parts.push(tf.options[tf.selectedIndex].text.toLowerCase()+(s?' từ '+s:'')+(u?' đến hết '+u:''));if(q)parts.push('tìm “'+q+'”');return parts}
function jobStatus(value){
  var labels={running:'Đang chạy',paused:'Tạm dừng',queued:'Đợi chạy',pending:'Đang chờ',waiting:'Đang chờ',created:'Đã tạo',completed:'Đã chạy xong',failed:'Có lỗi',cancelled:'Đã hủy',cancelling:'Đang hủy',blocked:'Bị chặn',passed:'Đạt',verified:'Đã kiểm',accepted:'Đã nghiệm thu',unverified:'Chưa kiểm',unaccepted:'Chưa nghiệm thu',unknown:'Chưa xác định',not_started:'Chưa bắt đầu',not_requested:'Chưa yêu cầu',recorded:'Đã ghi nhận',waiting_input:'Chờ thông tin',evidence_unavailable:'Thiếu biên nhận',pass:'Đạt',fail:'Không đạt'};
  return Object.prototype.hasOwnProperty.call(labels,value)?labels[value]:(value||'Chưa xác định')}
function activityJobs(){return ((last&&last.untracked||{}).other_tasks||[]).filter(function(t){return t.id&&t.project_id&&t.execution})}
function jobGroup(t){if(t.needs_owner)return 'need';if(t.acceptance==='accepted'||t.execution==='completed')return 'done';
  var groups={running:'doing',recovering:'doing',paused:'doing',waiting:'doing',waiting_input:'doing',queued:'todo',created:'todo',pending:'todo',cancelled:'done',cancelling:'done'};   // every status has a chip
  return Object.prototype.hasOwnProperty.call(groups,t.execution)?groups[t.execution]:t.need===null?'done':'need'}   // failed, blocked and a status this page does not know: the owner looks (TRANGTHAT: unless the server says a part of a run asks nothing: need null)
function jobVisible(t,ignoreStage){
  var cur=$('#proj').value,q=($('#q').value||'').trim().toLowerCase(),kind=ignoreStage?'':$('#kind').value,src=$('#origin').value;
  if(window.gopSo&&(!t.so||t.so.id!==window.gopSo))return false;
  if(cur&&!(cur.startsWith('repo:')?cur.slice(5).split(',').includes(t.project_id):t.project===cur))return false;
  if(q&&![t.title,t.id,t.key,t.project].some(function(v){return String(v||'').toLowerCase().includes(q)}))return false;
  if(src&&src!=='unknown')return false;
  var field=$('#tfield').value||'created',stamp=Date.parse(t[field+'_at']),start=dayAt($('#since').value),end=dayAt($('#until').value,1);
  if((start||end)&&(!Number.isFinite(stamp)||(start&&stamp<Date.parse(start))||(end&&stamp>=Date.parse(end))))return false;
  if(!kind)return true;if(kind.startsWith('g_'))return jobGroup(t)===kind.slice(2);
  if(kind==='stopped')return t.execution==='paused'||t.execution==='cancelled';
  return kind==='running'?t.execution==='running':kind===jobGroup(t)}
function activityHref(t,label,caption){
  var so=soOf(t),sel={plan:t.id,project:t.project_id,so:so,job:true};
  return '<a class="act-job"'+(sameSel(sel,selected)?' aria-current="page"':'')+' data-activity-job="'+esc(t.id)+'" data-project="'+esc(t.project_id)+'" data-ledger="'+esc(so)+'" data-k="task:'+esc(t.project_id)+':'+esc(t.id)+(so?':'+esc(so):'')+'" href="'+esc(urlOf(sel))+'"><strong title="'+esc(label)+'">'+esc(label)+'</strong>'+(caption?'<span class="act-state">'+esc(caption)+'</span>':'')+'</a>'}
function paintJobs(){
  var jobs=activityJobs().filter(function(t){return jobVisible(t,false)}),box=$('#activityjobs');
  var sort=$('#sort').value;if(sort==='created'||sort==='updated')jobs.sort(function(a,b){return sort==='created'?String(a.created_at||'').localeCompare(String(b.created_at||'')):String(b.updated_at||'').localeCompare(String(a.updated_at||''))});
  var names={};jobs.forEach(function(t){var n='$'+(t.title||t.key||t.id);names[n]=(names[n]||0)+1});
  function jobLabel(t){var n=t.title||t.key||t.id,where=String(t.project||'').split(/[\\\/]/).filter(Boolean).pop();return names['$'+n]>1&&where?n+' · '+where:n}   // equal titles: the project's folder name, never the path
  function row(t){return activityHref(t,jobLabel(t),t.needs_owner?'Cần bạn':jobStatus(t.execution))}
  // TRANGTHAT: the tasks of a run sit together under its number and start time, in the order of the runs; every other task is listed as before
  var plain=jobs.filter(function(t){return !t.run}),groups={},order=[];
  jobs.forEach(function(t){if(!t.run)return;var k=t.run.root+':'+t.run.number;if(!groups[k]){groups[k]={run:t.run,rows:[],project:String(t.project||'').split(/[\\\/]/).filter(Boolean).pop()};order.push(k)}groups[k].rows.push(t)});
  var firstAt={};order.forEach(function(k){var r=groups[k].run;if(!firstAt[r.root]||String(r.at)<firstAt[r.root])firstAt[r.root]=String(r.at)});
  order.sort(function(a,b){var x=groups[a].run,y=groups[b].run;return firstAt[x.root].localeCompare(firstAt[y.root])||x.root.localeCompare(y.root)||x.number-y.number});
  var roots=Object.keys(firstAt).length;
  var html=jobs.length?'<h2>Công việc của agent</h2>'+plain.map(row).join('')+order.map(function(k){var g=groups[k];
    g.rows.sort(function(a,b){return String(a.title||'').localeCompare(String(b.title||''))});
    return '<div data-nhom-luot="'+esc(g.run.number)+'"><h3 class="grp-run">'+RW.rwRunCap+esc(g.run.number)+' · '+esc(clock(g.run.at))+(roots>1&&g.project?' · '+esc(g.project):'')+'</h3>'+g.rows.map(row).join('')+'</div>'}).join(''):'';
  box.hidden=!jobs.length;if(box.innerHTML!==html)box.innerHTML=html;return jobs.length}
function agentPaths(){var map={};((last.list&&last.list.projects)||[]).forEach(function(p){if(p.project_id)map[p.project_id]=p.path});
  (last.projects||[]).forEach(function(p){(p.tasks||[]).forEach(function(t){if(t.project_id)map[t.project_id]=p.path})});return map}
function agentVisible(a,path){
  var cur=$('#proj').value,q=($('#q').value||'').trim().toLowerCase(),own=(last.ledgers||[]).filter(function(l){return l.own})[0];
  if(window.gopSo&&(!own||own.id!==window.gopSo))return false;   // the list holds the sub-agents of the page's own ledger
  if(cur&&!(cur.startsWith('repo:')?cur.slice(5).split(',').includes(a.project_id):path===cur))return false;
  return !q||[a.plan,a.agent_type,a.summary,a.agent_id,path].some(function(v){return String(v||'').toLowerCase().includes(q)})}
function agentRow(a){
  var states={running:'Đang chạy',done:'Xong',unknown:'Không rõ'},label=[a.agent_type||'Agent con',a.summary,a.plan].filter(Boolean).join(' · ');
  var href='/sessions?plan='+encodeURIComponent(a.plan)+'&project_id='+encodeURIComponent(a.project_id)+'&session='+encodeURIComponent(a.session);
  return '<a class="act-job" href="'+esc(href)+'"><strong title="'+esc(label)+'">'+esc(label)+'</strong><span class="act-state">'+esc(states[a.state]||states.unknown)+'</span></a>'}
function paintAgents(){
  var box=$('#activityagents'),paths=agentPaths(),list=((last&&last.subagents)||[]).filter(function(a){return agentVisible(a,paths[a.project_id])});
  var html=list.length?'<h2>Agent con của phiên lead</h2>'+list.map(agentRow).join(''):'';
  box.hidden=!list.length;if(box.innerHTML!==html)box.innerHTML=html;return list.length}
function render(force){
  if(!last)return;var ps=$('#proj'),cur=ps.value,opts='<option value="">tất cả</option>';
  if(cur.startsWith('repo:'))opts+='<option selected value="'+esc(cur)+'">Các worktree của repo đã chọn</option>';
  var paths=new Set(((last.list&&last.list.projects)||last.projects||[]).map(function(p){return p.path}));activityJobs().forEach(function(t){if(t.project)paths.add(t.project)});
  paths.forEach(function(path){opts+='<option value="'+esc(path)+'"'+(path===cur?' selected':'')+'>'+esc(short(path))+'</option>'});if(ps.innerHTML!==opts)ps.innerHTML=opts;
  var vis=visible(),all=tasks(),need=all.filter(function(t){return (t.needs_user||[]).length}).length,L=last.list,part=L&&!L.complete;
  $('#count').textContent=L?'Đang hiện '+vis.length+(vis.length!==all.length?' (đã tải '+all.length+')':'')+' / '+L.total+' công việc':all.length+' công việc'+(vis.length!==all.length?' · hiện '+vis.length:'');
  var chips=chipsHtml(),hero=heroHtml(),sb=sbarHtml();if($('#hero').innerHTML!==hero)$('#hero').innerHTML=hero;if($('#sbar').innerHTML!==sb)$('#sbar').innerHTML=sb;   // UIMOCK D5: six chips with counts
  document.querySelectorAll('#viewsw [data-list-mode]').forEach(function(b){b.setAttribute('aria-pressed',String(b.getAttribute('data-list-mode')===listMode))});
  var fs=filterSummary(),fa=$('#factive');fa.hidden=!fs.length;var fh=fs.length?'<b>Đang lọc:</b> '+esc(fs.join(' · '))+' <button type="button" id="fclear">Bỏ lọc</button>':'';if(fa.innerHTML!==fh)fa.innerHTML=fh;$('#fcount').textContent=fs.length?'('+fs.length+' đang áp dụng)':'';
  if($('#chips').innerHTML!==chips)$('#chips').innerHTML=chips;
  var sig=String(showProject())+JSON.stringify(vis.map(function(t){return [t.selector,t.project_id,t.status.label,JSON.stringify(t.situation||null),JSON.stringify(t.validity||null),t.last_update&&t.last_update.seq,(t.needs_user||[]).length,t.title]}))+'|'+$('#sort').value+'|'+listMode+'|'+(selected?selected.plan+selected.project:'')+(lastViewed?lastViewed.plan:'');
  if(sig!==listSig||force){var foc=document.activeElement&&document.activeElement.getAttribute&&document.activeElement.getAttribute('data-k');
    $('#list').setAttribute('data-mode',listMode);$('#list').innerHTML=vis.length?(listMode==='board'?workBoard(vis):workRows(vis)):'';listSig=sig;
    if(foc){var again=document.querySelector('[data-k="'+foc.replace(/"/g,'\\"')+'"]');if(again)again.focus({preventScroll:true})}}
  paintAgents();var jobsShown=paintJobs();$('#empty').textContent=vis.length||jobsShown?'':(all.length||activityJobs().length?'Không có task nào khớp bộ lọc.':L&&L.total?'Không có task nào khớp bộ lọc'+(L.complete?'.':' trong phần đã xét; bấm “Xem thêm” để xét tiếp.'):'Không có plan nào trong sổ này.');
  paintFoot();paintHost();
  var u=last.untracked||{},other=(u.other_tasks||[]).filter(function(t){return !t.id||!t.project_id||!t.execution}),parts=['<div>'+esc(u.statement||'')+'</div>'],n=other.length+(u.registry_projects_without_plan||[]).length+(u.hook_sessions||[]).length;
  other.slice(0,10).forEach(function(o){parts.push('<div>· task <code>'+esc(o.id.slice(0,12))+'</code> '+esc(o.key)+' phase '+esc(o.phase)+' — '+esc(o.note)+'</div>')});
  (u.registry_projects_without_plan||[]).slice(0,10).forEach(function(r){parts.push('<div>· '+esc(r.project)+' — '+esc(r.note)+'</div>')});
  (u.hook_sessions||[]).slice(0,10).forEach(function(s){parts.push('<div>· phiên hook '+esc(s.session)+' @ '+esc(s.project)+' — '+esc(s.note)+'</div>')});
  var shown=selected?[taskOf(selected)].filter(Boolean):vis;$('#sample').hidden=!shown.length||!shown.every(function(t){return /dữ liệu thử/i.test(t.goal||t.title||'')});
  var ub=parts.join('');if($('#untracked').innerHTML!==ub)$('#untracked').innerHTML=ub;$('#untrackedbox').querySelector('summary').textContent='Chưa được theo dõi ('+n+')';
}
function cmdHtml(c,ph){var t=esc(c);(Array.isArray(ph)?ph:[ph]).filter(Boolean).forEach(function(v){var p=esc(v);t=t.split(p).join('<mark class="ph">'+p+'</mark>')});return t}
function needTitle(n){if(n.owner_ask&&(n.kind==='approve'||n.kind==='accept'||n.kind==='owner_try'))return n.owner_ask;return n.kind==='request'?'Câu hỏi: '+(n.question||'').slice(0,90)+((n.question||'').length>90?'…':''):n.kind==='approve'?'Duyệt kế hoạch':n.kind==='accept'?'Nghiệm thu':n.kind==='stopped'?'Quyết định sau khi dừng':(n.question||n.kind)}
function needKey(n){return 'need:'+n.kind+':'+(n.id||'')+':'+(n.revision||'')}
function commandBox(command,ph,label){return '<div class="command-box cmd"><div class="command-head"><span>PowerShell · '+esc(label||'Lệnh dành cho bạn')+'</span><button type="button" class="copy" data-copy="'+esc(command)+'">Sao chép lệnh</button></div><pre><code>'+cmdHtml(command,ph)+'</code></pre></div>'}
function needCard(n,i){var ph=n.reference_placeholder,nk=needKey(n),command=n.human_command||n.reply_command,hasCommand=!!command||(n.options||[]).some(function(o){return !!(o.human_command||o.reply_command)}),marks=(n.placeholders||[]).map(function(k){return k==='reference'?ph:'<'+k+'>'});if(!marks.length&&ph)marks=[ph];
  var h='<details data-k="'+esc(nk)+'" class="need" data-need-id="'+esc(n.id||'')+'" data-need-rev="'+esc(n.revision||'')+'"'+(n.kind==='request'?' open':'')+'><summary>'+esc(needTitle(n))+(n.kind==='approve'?' · bản '+esc(n.revision)+' — xem nội dung và lệnh':'')+'</summary>'
    +(n.source_label?'<span class="dsrc">'+esc(n.source_label)+(n.asked_at?' · hỏi lúc '+when(n.asked_at):'')+'</span>':'')+'<div class="q">'+esc(n.kind==='approve'?(n.title||'Phương án đang chờ quyết định'):(n.question||n.kind))+'</div>';
  if(n.kind==='approve')h+=(n.goal_history_lines||[]).map(function(line){return '<p>'+esc(line)+'</p>'}).join('');
  if(n.reason)h+='<p><b>Vì sao:</b> '+esc(n.reason)+'</p>';if(n.impact)h+='<p><b>Ảnh hưởng:</b> '+esc(n.impact)+'</p>';
  if((n.steps||[]).length)h+='<p><b>Cách thử:</b> '+esc(n.steps.join('; '))+'</p>';     // UI58 MC: an owner-manual milestone, with the contract's own acceptance steps
  if(n.kind==='approve')h+=(n.reason?'':'<p>Bản này chưa có quyết định duyệt trong sổ.</p>')+(n.impact?'':'<p class="small">Chưa có mô tả ảnh hưởng riêng. Hãy đối chiếu nội dung trước / sau.</p>')+'<button type="button" data-work-tab="changes">Xem thay đổi trước khi duyệt</button>';
  if(detailError){var pinned=[command].concat((n.options||[]).map(function(o){return o.human_command||o.reply_command})).some(function(c){return /--revision/.test(c||'')});h+='<p class="stale-tpl" '+(pinned?'data-stale-template="1"':'data-stale-data="1"')+'>Dữ liệu cũ từ '+clockMs(detailOkAt)+'. Đợi cập nhật hoặc kiểm lại trạng thái.'+(pinned?' Lệnh ghim --revision cũ sẽ bị từ chối nếu bản đã đổi. Sao chép không xác nhận yêu cầu còn hiệu lực.':'')+'</p>';}
  if(hasCommand){h+='<p><b>Mở PowerShell của bạn trên máy này.</b> Không dán vào ô chat để nhờ AI duyệt.</p>';
    if(ph)h+='<p class="small">Thay phần <mark class="ph">'+esc(ph)+'</mark> bằng lý do xác nhận của bạn trước khi chạy. Mẫu chưa điền không phải quyết định đã duyệt.</p>';}
  if(hasCommand&&(n.placeholders||[]).indexOf('option-id')>=0)h+='<p><b>Cần điền thêm:</b> thay <mark class="ph">&lt;option-id&gt;</mark> bằng ID phương án anh chọn trong danh sách bên dưới. Không tự chọn thay anh.</p>';
  (n.options||[]).forEach(function(o){h+=optHtml(n,o,marks)});
  if(!(n.options||[]).length&&command)h+=commandBox(command,marks,n.kind==='approve'?'Duyệt bản '+n.revision:'Ghi nhận quyết định');
  if(!hasCommand){h+='<p>'+esc(n.binding_reason||n.note||'Chưa có mẫu lệnh đủ dữ liệu để thực hiện an toàn.')+'</p>';if(n.inspect_command)h+=commandBox(n.inspect_command,null,'Chỉ xem trạng thái, chưa duyệt');}
  if((n.plan_choices||[]).length)h+='<p><b>Cần chọn phương án:</b> '+n.plan_choices.map(function(o){return esc(o.id)+' — '+esc(o.title||o.summary||'Chưa có mô tả')}).join('; ')+'</p>';
  if((n.optional_items||[]).length)h+='<details><summary>Hạng mục tùy chọn — chưa tự chọn</summary><p>'+n.optional_items.map(function(o){return esc(o.id)+' — '+esc(o.title||'Chưa có mô tả')}).join('; ')+'</p></details>';
  if(hasCommand)h+='<p class="small">Sao chép chưa phải duyệt. Chạy lệnh thành công mới ghi quyết định; trang cập nhật khi đọc được kết quả từ sổ.</p>';
  if(hasCommand&&n.reply_note)h+='<details><summary>Chi tiết lệnh và quyền</summary><p>'+esc(n.reply_note)+'</p></details>';
  if(hasCommand&&copied&&copied.k===nk){if(copied.ok)h+='<div class="copied" role="status" data-copied="'+esc(copied.text)+'">Đã sao chép lệnh. Chưa ghi nhận quyết định.</div>';
    else h+='<div class="copied err" role="status" data-copy-failed="1">Không sao chép được; chọn khối lệnh để sao chép thủ công.<textarea readonly rows="3" style="width:100%">'+esc(copied.text)+'</textarea></div>';}
  return h+'</details>'}

function kindWord(k){return k.replace('executor.observed','quan sát').replace('node.','phần việc: ').replace('plan.','plan: ').replace('attempt.','attempt: ').replace('request.','câu hỏi: ').replace('verdict.','verdict: ').replace('milestone.','mốc: ')}
function prov(d){if(d.__prov)return d.__prov;var bySeq={},byKey={},keys=[];      // R1: occurrences (seq, key) of the model, never key -> one entry
  (d.evidence_index||[]).forEach(function(x){if(typeof x.seq==='number')(bySeq[x.seq]=bySeq[x.seq]||[]).push(x);if(!byKey[x.key]){byKey[x.key]=[];keys.push(x.key)}byKey[x.key].push(x)});
  Object.defineProperty(d,'__prov',{value:{bySeq:bySeq,byKey:byKey,keys:keys},enumerable:false});return d.__prov}
function occMeta(x){return esc(x.kind||'')+(x.role?' · '+esc(x.role):'')+(typeof x.generation==='number'?' · thế hệ '+x.generation:' · thế hệ chưa xác định')+(x.attempt?' · lượt '+esc(String(x.attempt).slice(4,12)):' · lượt chưa xác định')+' · '+(x.at?when(x.at):'thời điểm chưa rõ')}
function occLine(x){return '<b>'+esc(x.label||'bằng chứng')+'</b> <span class="small mut">'+occMeta(x)+' · <code>'+x.key.slice(0,12)+'…</code></span>'}
function openBtn(k){var o=evState[k];return ' <button type="button" class="ev-open" data-key="'+k+'">'+(o?'ẩn nội dung':'xem nội dung')+'</button> <a class="small" target="_blank" href="'+evHref(k)+'">mở tab mới</a>'+(o?'<pre>'+esc(o.text)+'</pre>':'')}
function openOr(x){return x.blob===false?' <span class="small mut nob">không có trong kho: không mở được</span>':(x.stored==='manifest'?' <span class="small mut">ảnh chụp</span>':'')+openBtn(x.key)}     // R1 round 2: only a blob in the store opens
function occDiv(x){return '<div class="small" data-k="evk:'+x.key+':'+(typeof x.seq==='number'?x.seq:'s')+'">'+occLine(x)+openOr(x)+'</div>'}
function evLi(e,P){var exp=selEv===e.seq,occ=P.bySeq[e.seq]||[],n=occ.length||(e.evidence||[]).length;var h='<li tabindex="0" role="button" aria-expanded="'+exp+'" data-seq="'+e.seq+'" data-k="ev:'+e.seq+'" class="'+((e.stale_generation||e.stale_attempt)?'stale':'')+'"><span class="t" title="'+when(e.at)+'">'+clock(e.at)+(e.observed_at&&e.observed_at!==e.at?' (quan sát '+clock(e.observed_at)+')':'')+'</span>'
    +esc(e.summary)+(e.task!=='root'?' <span class="k">(task con)</span>':'')+(n?'<span class="clip">bằng chứng '+n+'</span>':'')+'<span class="k">#'+e.seq+' '+esc(e.kind)+'</span>'+(e.note?' <b class="small">['+esc(e.note)+']</b>':'');
  if(exp){h+='<div class="evbox" data-k="evbox:'+e.seq+'">';if(!n)h+='<span class="mut">bước này không nêu bằng chứng nào</span>';
    occ.forEach(function(x){h+='<div data-k="evk:'+x.key+':'+e.seq+'">'+occLine(x)+openOr(x)+'</div>'});h+='</div>'}      // each key with THIS event's own occurrence
  return h+'</li>'}
function evHref(k){var d=mine();if(!d)return '#';return '/api/evidence?plan='+encodeURIComponent(d.selector)+'&project_id='+encodeURIComponent(d.project_id)+soq(selected)+'&key='+k+'&format=text'}
function groups(d){var g={},order=[];function add(key,title,e){if(!g[key]){g[key]={title:title,cur:[],old:[],tech:[]};order.push(key)}var tech=TECH.some(function(p){return e.kind.indexOf(p)===0});
    if(e.stale_generation||e.stale_attempt)g[key].old.push(e);else if(tech)g[key].tech.push(e);else g[key].cur.push(e)}
  add('plan','Plan '+d.plan,{kind:'',seq:-1,summary:''});g.plan.cur=[];
  Object.keys(d.nodes||{}).forEach(function(id){var n=d.nodes[id];add('n:'+id,'phần việc '+id,{kind:'',seq:-1,summary:''});g['n:'+id].cur=[];g['n:'+id].node=n});
  (d.timeline||[]).forEach(function(e){var n=e.node||e.node_of_attempt;if(n)add('n:'+n,'phần việc '+n,e);else add('plan','Plan '+d.plan,e)});return {g:g,order:order}}
@@WORK_SCRIPT@@
var handoffView='feed';
function activityActor(name){var known={claude:'Claude',kiro:'Kiro',codex:'Codex'},key=String(name||'').toLowerCase();return Object.prototype.hasOwnProperty.call(known,key)?known[key]:name||'Worker'}
function activityTime(e){return Number.isFinite(Date.parse(e.at))?'<time class="act-time" datetime="'+esc(e.at)+'" title="'+when(e.at)+'">'+clock(e.at)+'</time>':''}
function activityDisclosure(e,part,label,body){
  return '<details data-part="'+part+'" data-k="activity:'+part+':'+esc(e.id)+'"><summary>'+esc(label)+'</summary>'+body+'</details>'}
function activityDiff(diff){
  return '<pre class="act-diff"><code>'+diff.split('\n').map(function(line){
    var change=line[0]==='+'?'add':line[0]==='-'?'del':'';
    return change?'<span class="'+change+'">'+esc(line)+'</span>':esc(line);
  }).join('\n')+'</code></pre>'}
function activityEntry(e,editById){
  var actor=activityActor(e.actor),label='',body='',icon='sign',mark='',hash=e.candidate,detail=e.detail||'';
  var basis=hash?'<code>'+esc(hash.slice(0,12))+'</code>':'';
  if(e.kind==='edit'){
    icon='box';label=e.path?'đã sửa <code>'+esc(e.path)+'</code>':esc(e.summary);
    body=e.diff?activityDisclosure(e,'diff','Xem thay đổi'+(e.path?' trong '+e.path:''),activityDiff(e.diff))
               :'<p class="act-unavailable">Chưa có diff đã đối chiếu cho lần sửa này.</p>';
    if(basis)body+='<small class="act-basis">Bản sửa '+basis+'</small>';
  }else if(e.kind==='review'){
    icon='shield';var linked=e.matches_edit&&e.edit_id?editById.get(e.edit_id):null;
    var target=linked&&hash&&linked.candidate===hash?linked:null,terminal=!!e.verdict;
    label=terminal&&target?'đã review bản '+esc(activityActor(target.actor))+' sửa':esc(e.summary||'Review');
    if(e.verdict){label+=' · <b>'+esc(e.verdict_code||'Chưa rõ kết luận')+'</b>';mark=e.verdict_code==='PASS'?'good':e.verdict_code==='FAIL'?'bad':''}
    if(basis)body+='<p class="act-basis">'+(target?(e.current?'Đúng bản sửa hiện tại':e.current_edit?'Lượt review trước trên cùng bản sửa':'Bản sửa trước'):'Bản gửi review · chưa đối chiếu với lần sửa')+' '+basis+'</p>';
    else body+='<p class="act-basis">Chưa xác định bản tệp tương ứng.</p>';
    if(detail)body+=activityDisclosure(e,'review','Xem nhận xét của reviewer','<div>'+esc(detail)+'</div>');
    else if(terminal)body+='<p class="act-unavailable">Biên nhận chưa ghi nội dung nhận xét.</p>';
  }else if(e.kind==='assignment'){
    label=e.assignee?'giao '+esc(activityActor(e.assignee))+' thực hiện':e.source==='entry.note'?'ghi quyết định cho công việc':esc(e.summary);
    if(e.source==='entry.note')body='<p>'+esc(e.summary)+'</p>';
    if(detail&&detail!==e.summary)body+=activityDisclosure(e,'assignment',e.assignee?'Xem lời giao đầy đủ':'Xem nội dung đầy đủ','<div>'+esc(detail)+'</div>');
  }else{
    icon=e.kind==='retry'?'refresh':'hourglass';label=esc(e.summary);
  }
  return '<li class="act-event" data-activity-kind="'+esc(e.kind)+'" data-candidate="'+esc(hash||'')+'" data-current="'+(e.current===true)+'">'
    +'<span class="act-mark '+mark+'" aria-hidden="true">'+ic(icon,'sm')+'</span><div class="act-content"><div class="act-who"><strong>'+esc(actor)+'</strong> <span>'+label+'</span>'+activityTime(e)+'</div>'+body+'</div></li>'}
function activityLog(e){
  var actor=activityActor(e.actor);
  return '<li>'+activityTime(e)+'<strong>'+esc(actor)+'</strong> · '+esc(e.summary)+(e.verdict?' · '+esc(e.verdict):'')
    +(e.candidate?'<div class="act-basis">SHA-256 <code>'+esc(e.candidate)+'</code></div>':'')
    +(e.kind==='assignment'&&e.detail&&e.detail!==e.summary?activityDisclosure(e,'record','Xem nội dung đã ghi','<div>'+esc(e.detail)+'</div>'):'')+'</li>'}
var chainStages={
  dispatch:['dispatch','Giao việc','sign'],work:['work','Bản sửa của worker','box'],
  merge:['merge','Ghép kết quả','box'],qa_dispatch:['qa','Kiểm tra bản ghép','shield'],
  qa:['qa','Kiểm tra bản ghép','shield'],lead:['lead','Lead nhận kết quả','sign']
};
function chainRecord(e){
  var id={id:'chain-'+encodeURIComponent(e.id)},actor=activityActor(e.actor),to=e.to?activityActor(e.to):'';
  var route='<strong>'+esc(actor)+'</strong>'+(to&&to!==actor?' <span class="chain-arrow" aria-label="gửi cho">→</span> <strong>'+esc(to)+'</strong>':'');
  var verdict=e.verdict||'',title=e.title||e.path||'',body='';
  if(verdict&&title.endsWith(' · '+verdict))title=title.slice(0,-(verdict.length+3));
  if(e.diff)body+=activityDisclosure(id,'diff','Xem diff'+(e.path?' · '+e.path:''),activityDiff(e.diff));
  if(e.detail){
    var label=e.kind==='qa'?'Nhận xét của QA':e.kind==='lead'?'Lời xác nhận của lead':
              e.kind==='dispatch'||e.kind==='qa_dispatch'?'Lời giao đầy đủ':'Nội dung đã ghi';
    body+=activityDisclosure(id,'message',label,'<div class="chain-message">'+esc(e.detail)+'</div>');
  }
  var refs=[[e.kind==='work'?'SHA-256 của tệp':'Commit',e.sha],['Biên nhận',e.receipt],['Phiên',e.session],['Công việc',e.job_id]].filter(function(v){return !!v[1]});
  if(refs.length)body+=activityDisclosure(id,'refs','Căn cứ'+(e.sha?' · '+e.sha.slice(0,e.kind==='work'?12:7):''),
    refs.map(function(v){return '<div class="chain-rev">'+esc(v[0])+' <code>'+esc(v[1])+'</code></div>'}).join(''));
  var state={running:'Đang chạy',reserved:'Chờ khởi chạy',returned:'Đã trả kết quả',failed:'Lượt chạy gặp lỗi',unknown:'Chưa rõ kết quả',not_started:'Chưa khởi chạy'}[e.attempt_status];
  var worker=e.kind==='dispatch'?to:e.kind==='work'?actor:'';
  var timestamp=activityTime({at:e.time});
  if(timestamp&&e.time_source==='recorded')timestamp=timestamp.replace('title="','title="Ghi vào sổ lúc ');
  return '<div class="chain-row" data-chain-kind="'+esc(e.kind)+'" data-worker="'+esc(worker.toLowerCase())+'"><div class="chain-route">'+route+
    (verdict?' <span class="chain-verdict" data-code="'+esc(verdict)+'">'+esc(verdict)+'</span>':'')+timestamp+
    '</div><p class="chain-caption">'+esc(title)+(state?' · <strong data-attempt-status="'+esc(e.attempt_status)+'">'+esc(state)+'</strong>':'')+'</p>'+body+'</div>';
}
function chainFeed(chain){
  var stages=[];
  chain.events.forEach(function(e){
    var def=chainStages[e.kind]||['other','Hoạt động','sign'],last=stages[stages.length-1];
    if(!last||last.def[0]!==def[0]){last={def:def,events:[]};stages.push(last)}
    last.events.push(e);
  });
  return '<ol class="chain-flow" aria-label="Trao đổi theo thứ tự thời gian">'+stages.map(function(stage,index){
    var key=stage.def[0],grid=(key==='dispatch'||key==='work')&&stage.events.length>1;
    var finalOk=key==='lead'&&index===stages.length-1&&chain.latest_verdict==='PASS'&&chain.lead_ack;
    return '<li class="chain-stage'+(finalOk?' last-ok':'')+'"><span class="chain-node" aria-hidden="true">'+ic(finalOk?'ok':stage.def[2],'sm')+'</span><div class="chain-block"><h3>'+esc(stage.def[1])+'</h3>'+
      '<div'+(grid?' class="chain-grid"':'')+'>'+stage.events.map(chainRecord).join('')+'</div></div></li>';
  }).join('')+'</ol>';
}
function chainWorkers(chain,status){return [...new Set(chain.events.filter(e=>e.kind==='dispatch'&&e.attempt_status===status).map(e=>activityActor(e.to)))]}
function chainTrouble(chain){   // before any merge, a worker that failed or whose result is unknown is named in the headline
  if(chain.commit)return null;
  var said=[['failed',' gặp lỗi'],['unknown',' chưa rõ kết quả']].map(function(s){var who=chainWorkers(chain,s[0]);return who.length?who.join(' và ')+s[1]:''}).filter(Boolean);
  if(!said.length)return null;
  var running=chainWorkers(chain,'running');
  return {headline:said.join(' và ')+(running.length?' · '+running.join(' và ')+' đang chạy':''),tone:'attention'}}
function chainOutcome(chain,fallback,d){
  if(d.acceptance==='accepted')return fallback;
  var trouble=chainTrouble(chain);
  if(d.verification==='failed'||['failed','blocked','cancelled','cancelling','paused','waiting_input'].includes(d.execution))   // the worker is always named; a headline
    return !trouble?fallback:fallback.tone==='attention'&&fallback.headline?{headline:trouble.headline+' · '+fallback.headline,tone:'attention'}:trouble;           // that already asks for attention is kept after it
  if(trouble)return trouble;
  if(chain.latest_status==='unavailable')return {headline:'Chưa xác minh được lượt QA mới nhất',tone:'attention'};
  if(chain.latest_status==='pending')return {headline:'Đang chờ kết quả QA mới',tone:'neutral'};
  var last=chain.events[chain.events.length-1];
  if(last.kind==='qa_dispatch')return {headline:'Đã giao QA kiểm tra bản ghép',tone:'neutral'};
  var verdict=chain.latest_verdict,ack=chain.lead_ack;
  var text={PASS:'QA đã kiểm đạt',FAIL:'QA phát hiện lỗi',INCONCLUSIVE:'QA chưa đủ bằng chứng để kết luận'}[verdict];
  if(text)return {headline:text+(ack?' · Lead đã nhận':''),tone:verdict==='PASS'?'positive':'attention'};
  if(!chain.commit){
    var active=chainWorkers(chain,'running');
    if(active.length)return {headline:active.join(' và ')+' đang chạy',tone:'neutral'};
    var sent=chain.events.filter(e=>e.kind==='dispatch');
    if(last.kind==='dispatch'&&sent.length&&sent.every(e=>e.attempt_status==='returned')&&!chain.events.some(e=>e.kind==='work'||e.kind==='merge'))
      return {headline:chainWorkers(chain,'returned').join(' và ')+' đã trả kết quả',tone:'neutral'};
  }
  var phase={
    dispatch:'Đã giao việc',work:'Đã có bản sửa',merge:'Đã ghép bản sửa'
  }[last.kind];
  return {headline:phase||fallback.headline,tone:'neutral'};
}
// TRANGV2 (D8): a worker job's page has its details section: the contract page holding the job, or the statement that none does
function jobDeep(d){var c=d.contract_link;if(c===undefined)return '';
  return '<section class="deep" data-k="job-deep" aria-label="Xem sâu"><h3>Xem sâu</h3>'
    +(c?'<p>Việc này thuộc hợp đồng '+esc(c.plan)+'. <a class="golink" data-job-contract="1" href="'+esc(urlOf({plan:c.selector,project:c.project_id,so:typeof selected!=='undefined'&&selected?selected.so:''}))+'">Mở trang hợp đồng</a> để xem yêu cầu và phạm vi, mốc và lần kiểm, bằng chứng, thời gian và ai chờ ai, phiên đã làm.</p>'
      :'<p data-job-contract="0">Việc này không thuộc hợp đồng nào, nên không có trang hợp đồng để xem sâu.</p>')+'</section>'}
function renderJobActivity(d){
  var h=d.handoff||{},items=d.items||[],edits=new Map(),tone=h.tone||'neutral';
  var chain=d.chain&&Array.isArray(d.chain.events)&&d.chain.events.length?d.chain:null;
  var outcome=chain?chainOutcome(chain,h,d):h;tone=outcome.tone||tone;
  var title=h.title||d.title||d.task_id;
  if(chain&&d.title&&d.title.length>86){
    var firstClause=d.title.split(': ')[0];
    if(firstClause.length>=16&&firstClause.length<=86)title=firstClause;
  }
  var hasDispatch=items.some(function(e){return e.kind==='assignment'&&e.assignee});
  var part=d.run_part;      // TRANGTHAT: the task of a part of a run shows what the lead handed that part and what it answered, not the generic assignment
  var feed=items.filter(function(e){return part?e.kind!=='assignment':!(hasDispatch&&e.kind==='assignment'&&e.actor==='OneCrew'&&e.worker)});
  var entries=feed.map(function(e){
    if(e.kind==='edit'&&e.id)edits.set(e.id,e);
    return activityEntry(e,edits);
  }).join('');
  var original=chain&&items.find(function(e){return e.kind==='assignment'&&e.actor==='OneCrew'&&e.id.startsWith('assignment:')&&e.detail});
  var goal=original?activityDisclosure(original,'goal','Xem mục tiêu đã giao','<div class="chain-message">'+esc(original.detail)+'</div>'):'';
  var where=d.project_name?'<p class="tmeta"><span>'+ic('box','sm')+esc(d.project_name)+'</span></p>':'';
  var html='<section id="task-activity"'+(chain?' class="chain-view"':'')+'><div class="thead"><div class="ttop"><button type="button" id="back">‹ Quay lại danh sách</button></div><h2 id="dtitle" data-k="dtitle" tabindex="-1">'+esc(title)+'</h2>'+where+goal+'</div>';
  if(detailError)html+='<div id="dstatus" class="dstatus stale" role="status" data-k="dstatus" data-state="stale" tabindex="-1">Đang hiện dữ liệu cũ lúc '+clockMs(detailOkAt)+' · '+esc(detailError.message)+'. <span id="dnote">'+noteHtml()+'</span></div>';
  html+='<div class="act-outcome"><strong id="handoff-result" data-tone="'+esc(tone)+'">'+ic(tone==='positive'?'ok':tone==='attention'?'need':'sign','sm')+esc(outcome.headline||jobStatus(d.execution))+'</strong>'
    +'<div class="chain-actions">'+(chain&&chain.latest_verdict&&chain.commit?'<button type="button" class="qa-jump" data-k="latest-qa">Xem kết quả QA · '+esc(chain.commit.slice(0,7))+'</button>':'')+'<span id="handoff-action">'+esc(h.action||'Chưa xác định việc cần bạn xử lý.')+'</span></div></div>'
    +'<div class="act-mode" role="group" aria-label="Nội dung hoạt động">'+[['feed','Trao đổi công việc'],['log',chain?'Sự kiện của task gốc':'Sự kiện đã ghi']].map(function(x){return '<button type="button" data-handoff-view="'+x[0]+'" data-k="handoff:'+x[0]+'" aria-controls="handoff-'+x[0]+'" aria-pressed="'+(x[0]===handoffView)+'">'+x[1]+'</button>'}).join('')+'</div>';
  if(d.truncated||(chain&&chain.truncated))html+='<p class="act-basis act-empty">Đang hiện một phần lịch sử của công việc.</p>';
  var generic=feed.length?'<ol class="act-feed">'+entries+'</ol>':'<p class="act-empty">Chưa có trao đổi được ghi nhận.</p>';
  html+='<div id="handoff-feed"'+(handoffView==='feed'?'':' hidden')+'>'+(chain?chainFeed(chain):part?runTalk(d,part)+(feed.length?generic:''):generic)+'</div>'
    +'<div id="handoff-log" class="act-raw"'+(handoffView==='log'?'':' hidden')+'>'+(items.length?'<ol>'+items.map(activityLog).join('')+'</ol>':'Chưa có sự kiện.')+'</div>'
    +'<div class="act-facts"><span data-execution="'+esc(d.execution)+'">Worker · '+esc(jobStatus(d.execution))+'</span>'
    +(part?[RW.rwCheck+' · '+runCheckWord(part.check)]:[d.verification&&'Kiểm chứng chính thức · '+jobStatus(d.verification),d.acceptance&&'Nghiệm thu · '+jobStatus(d.acceptance)]).filter(Boolean).map(function(v){return '<span>'+esc(v)+'</span>'}).join('')+'</div>'+jobDeep(d)+'</section>';
  $('#detail').innerHTML=html}
// TRANGTHAT: a plan that was run as parts shows, in place of the four tiles, its head, who gave work to whom, and its runs (mockup, direction B).
// Every word taken from the ledger goes through esc(); what the ledger does not hold is said as such.
var RW={rwGoal:'Mục tiêu ghi trong sổ: ',rwAgents:' phiên AI',rwWorked:' làm trong ',rwRecorded:'đã ghi ',rwNone:'chưa ghi trong sổ',rwLead:'Điều phối là lệnh bộ chạy, không phải phiên AI.',
  rwCheck:'Kiểm của lượt',rwPass:'Đạt',rwFail:'Trượt',rwStop:'Bị dừng',rwUnknown:'Chưa rõ',rwNoCheck:'không chạy',rwAt:'ở ',rwRun:'lượt ',rwRunCap:'Lượt ',rwAnd:' và ',rwNoPass:'Chưa lượt nào kiểm Đạt',
  rwSessTok:'Token của phiên gắn việc: ',rwCutTok:'Token của phần bị dừng: ',rwTok:' token',rwTin:'vào ',rwTout:'ra ',rwTcw:'ghi đệm ',rwTcr:'đọc đệm ',rwNeed:'Cần bạn',rwSec:' giây',
  rwWho:'Ai giao việc cho ai',rwWhoLead:'Trao đổi ở đây là lời giao của điều phối và lời trả của từng phiên AI. Các phiên AI này không nói chuyện với nhau.',rwLeadName:'Điều phối',
  rwGave:'giao việc ',rwTimes:' lần, nhận ',rwReplies:' lời trả',rwAll:'Xem mọi lượt ở trang Phiên',rwSee:'Xem trao đổi',rwRuns:'Lượt chạy',
  rwDef:'Lượt là một lần điều phối giao một đợt phần cho các phiên AI. Các phần trong đợt chạy song song; xong thì gộp lại và kiểm một lần (Kiểm của lượt).',
  rwPartCol:'Phần',rwMoneyCol:'Tiền đã ghi',rwTotal:'Tổng',rwTotalNote:'tiền của các lời trả; token không cộng vào tiền',rwNotSent:'không giao',
  rwDone:'Xong',rwFailed:'Có lỗi',rwOutside:'Sửa ngoài phạm vi',rwNoChange:'Không sửa gì',rwPartOpen:'Đang chạy',rwCut:'bị dừng giữa chừng',rwAnswered:'trả lời sau ',rwMoney:'tiền: ',rwWhy:'lý do dừng: ',rwTokens:'token: ',
  rwRecovered:'đã khôi phục',rwRunStopped:'bị dừng',rwRunFailed:'không đạt',rwRunOpen:'chưa xong',rwCheckStopped:', lượt bị dừng',
  cInterrupted:'bị ngắt',cError:'lỗi bộ chạy',cRestart:'máy khởi động lại',cController:'tiến trình điều phối đã dừng',cUnknown:'không rõ',
  rwNoTalk:'Chưa ghi lời giao, lời trả của phần này trong sổ.',rwStderr:'lỗi phần việc ghi ra',nApprove:'duyệt',nAccept:'nghiệm thu',nRequest:'trả lời',nStopped:'quyết định sau khi dừng',nTry:'tự thử rồi ghi kết quả',nStuck:'xem lỗi',
  xTimeout:'hết giờ',xDeadline:'quá hạn',xCancelled:'bị hủy',xPaused:'tạm dừng',xOutput:'quá giới hạn đầu ra',xRecovery:'bị dừng khi khôi phục',xMerge:'gộp bị xung đột',
  pTitle:'Các bên',pLead:'Việc này đi qua các bên dưới đây. Điều phối, phiên viết mã và bên soát là các phiên AI; máy kiểm chạy lệnh, không phải phiên AI.',pLeadDo:'đề xuất hợp đồng',
  pMsgs:'Lời nhắn của các phiên gắn việc',pWriter:'Phiên viết mã',pWriterDo:'làm phần việc theo hợp đồng',pReview:' soát',pReviewer:'Bên soát',pMachine:'Máy kiểm',pMachineDo:'Chạy các lệnh kiểm của hợp đồng',
  pMsg:'lời nhắn: ',pOlder:' lời nhắn cũ hơn xem ở trang Phiên',pNotRun:'chưa chạy',pWaitYou:'chờ bạn',pRecheck:'cần kiểm lại',pInconclusive:'Không kết luận',
  pMain:'Phiên chính',pSub:'Agent con',pNew:'phiên mới',pPart:'Phần việc',pOther:'Phiên khác',
  oBan:'Bạn',oBanNone:'lời bạn: chưa ghi trong sổ',oApproved:'duyệt bản ',oChoice:', phương án ',oAccepted:'nghiệm thu',oAnswered:'đã trả lời câu hỏi: ',
  oExchange:'Trao đổi',oExchangeDo:'phiên trò chuyện với bạn, chuyển lời bạn cho điều phối',oExchangeNone:'lời nhắn với điều phối: chưa ghi trong sổ',
  sSee:'Xem trao đổi lần ',sCrumb:'Lần soát',sTitle:'Trao đổi của lần ',sNone:'lần soát này: chưa ghi trong sổ.',sAt:'ghi lúc ',sTook:'kéo dài ',sTokens:'token: ',
  sQA:'Hỏi và đáp',sQ:'Câu ',sQFrom:'câu hỏi trong hợp đồng',sQRaw:'Câu hỏi (nguyên văn)',sReplied:' trả lời',sNoCite:'dòng mã: chưa ghi trong sổ',sRaw:'Nguyên văn',
  sRawCut:'Đã cắt bớt: chỉ hiện phần đầu của câu trả lời.',sRawNone:'chưa ghi trong sổ',sPrev:'Trước đó',sNext:'Tiếp theo',sBackPlan:'‹ Về trang việc',
  sStale:'Đang hiện dữ liệu cũ lúc ',sUnproven:'nội dung lần soát này: chưa ghi trong sổ (biên nhận không đọc được hoặc không khớp với sổ). Sổ chỉ ghi kết quả: ',sNoCriteria:'câu hỏi và trả lời: chưa ghi trong sổ'};
function runCause(c){var m={interrupted:RW.cInterrupted,error:RW.cError,machine_restarted:RW.cRestart,controller_ended:RW.cController,unknown:RW.cUnknown};return c?m[c]||c:''}
function runReason(c){var m={timeout:RW.xTimeout,deadline:RW.xDeadline,cancelled:RW.xCancelled,paused:RW.xPaused,output_limit:RW.xOutput,stopped_by_recovery:RW.xRecovery,merge_conflict:RW.xMerge};return c?m[c]||c:''}
function runTok(t){if(!t)return RW.rwNone;var a=t.input||0,b=t.output||0,c=t.cache_write||0,e=t.cache_read||0;return (a+b+c+e)+RW.rwTok+' ('+RW.rwTin+a+', '+RW.rwTout+b+', '+RW.rwTcw+c+', '+RW.rwTcr+e+')'}
// TRANGTHAT: the rule of tracking_parts.usd (a test runs both on the same amounts): four decimals, a half goes up, not toFixed's binary rounding
function runUsd(n){var p=String(Number(n.toFixed(10))).split('e');return (Math.round(Number(p[0]+'e'+((+p[1]||0)+4)))/10000).toFixed(4).replace('.',',')+' USD'}
function runMoney(list){return list.length?list.map(function(m){return m.unit==='usd'?runUsd(m.total):(Math.round(m.total*1e6)/1e6)+' '+(m.unit||'')}).join(' + '):RW.rwNone}
function runSpent(parts){var out=[];parts.forEach(function(x){if(typeof x.spent!=='number')return;var m=out.filter(function(o){return o.unit===x.unit})[0];if(!m)out.push(m={unit:x.unit,total:0});m.total+=x.spent});return out}
function runDur(s){if(typeof s!=='number')return RW.rwNone;return s<10?String(Math.round(s*10)/10).replace('.',',')+RW.rwSec:s<60?Math.round(s)+RW.rwSec:hms(s)}
function runList(items){return items.length>1?items.slice(0,-1).join(', ')+RW.rwAnd+items[items.length-1]:items.join('')}
function runChip(tone,word){return '<span class="rst '+tone+'">'+esc(word)+'</span>'}
function runPartChip(x,run){
  if(x.state==='done')return runChip('ok',RW.rwDone);if(x.state==='interrupted')return runChip('stop',RW.rwStop);
  if(x.state==='failed')return runChip('fail',RW.rwFailed);if(x.state==='outside_scope')return runChip('fail',RW.rwOutside);if(x.state==='no_change')return runChip('idle',RW.rwNoChange);
  return runChip('idle',run.state==='running'?RW.rwPartOpen:RW.rwUnknown)}
function runCheckChip(c){return c.state==='passed'?runChip('ok',RW.rwPass):c.state==='failed'?runChip('fail',RW.rwFail):c.state==='stopped'?runChip('stop',RW.rwStop):runChip('idle',RW.rwUnknown)}
function runCheckWord(c){return c.state==='passed'?RW.rwPass:c.state==='failed'?RW.rwFail:c.state==='stopped'?RW.rwStop:c.state==='none'?RW.rwNoCheck:RW.rwUnknown}
// TRANGTHAT: the task of a part: its run, then what was handed to it and what it answered in that run
function runTalk(d,r){
  var q=urlOf({plan:r.selector,project:d.project_id,so:typeof selected!=='undefined'&&selected?selected.so:''});
  var head='<p class="b-muc run-at">'+RW.rwRunCap+esc(r.number)+' · '+esc(clock(r.started_at))+' · '+esc(r.title?r.part+' · '+r.title:r.part)
    +' · <a class="lnk" href="'+esc('/sessions'+q+'&session='+encodeURIComponent(r.key)+'&part='+encodeURIComponent(r.part))+'">'+ic('robot','sm')+esc(RW.rwSee)+'</a></p>';
  var rows=r.talk.map(function(s){return '<li data-talk="'+(s.told?'giao':'tra')+'"><p class="b-muc">'+esc((s.told?RW.rwLeadName+' → '+r.part:r.part+' → '+RW.rwLeadName)+' · '+clock(s.at))+(s.stderr?' · '+RW.rwStderr:'')+'</p><div class="chain-message">'+esc(s.text||'')+'</div></li>'});
  return head+(r.part==='check'?'':rows.length?'<ol class="run-talk">'+rows.join('')+'</ol>':'<p class="act-empty">'+RW.rwNoTalk+'</p>')}
function runParts(p){var names={},ids=[];p.runs.forEach(function(r){r.parts.forEach(function(x){var k='$'+x.part;if(!(k in names)){names[k]={id:x.part,title:null,ran:false,all:[],state:null,run:null};ids.push(k)}
    var n=names[k];if(x.title)n.title=x.title;if(x.attempt)n.ran=true;n.all.push(x);n.state=x;n.run=r})});
  return ids.map(function(k){var n=names[k];n.label=n.title?n.id+' · '+n.title:n.id;return n})}
function runBlocks(d){
  var p=d.parts,parts=runParts(p),agents=parts.filter(function(n){return n.ran}),q=urlOf({plan:d.selector,project:d.project_id,so:typeof selected!=='undefined'&&selected?selected.so:''});
  function link(extra,word){return '<a class="lnk" href="'+esc('/sessions'+q+extra)+'">'+ic('robot','sm')+esc(word)+'</a>'}
  var passed=p.passed_runs.map(function(n){return RW.rwRun+n}),needs=d.needs_user||[];
  var h='<div class="b-dau" data-dau-trang><div class="b-say"><p class="b-muc">'+RW.rwGoal+'"'+esc(d.goal||d.headline||'')+'"</p>'
    +'<p class="b-line"><span><b>'+p.agents+RW.rwAgents+'</b> <span class="b-ai">('+esc(agents.map(function(n){return n.label}).join(', '))+')</span>'+RW.rwWorked+'<b>'+runDur(p.seconds)+'</b>, '+RW.rwRecorded+'<b>'+esc(runMoney(p.spent))+'</b>.</span></p>'
    +'<p class="b-muc">'+RW.rwLead+'</p>'
    +'<p class="b-kq">'+RW.rwCheck+' '+(passed.length?runChip('ok',RW.rwPass)+'<span>'+RW.rwAt+esc(runList(passed))+'.</span>':runChip('idle',RW.rwNoPass))+'</p>'
    +'<p class="b-muc">'+RW.rwSessTok+(p.sessions.length?p.sessions.map(function(s){return esc(s.model||RW.cUnknown)+': '+runTok(s.tokens)}).join('; '):RW.rwNone)+'</p></div>'
    +(needs.length?'<a class="b-can" href="#needs"><span class="h">'+RW.rwNeed+'</span>'+needs.map(function(n){return '<span>'+esc(needTitle(n))+'</span>'}).join('')+'</a>':'')+'</div>';
  var given=0,replies=0;p.runs.forEach(function(r){r.parts.forEach(function(x){if(x.attempt)given++;if(x.answered)replies++})});
  var range=RW.rwRunCap+(p.runs.length>1?'1–'+p.runs.length:'1')+' · '+p.agents+RW.rwAgents+'.';
  h+='<section class="b-sec" data-cay><h3 class="b-h">'+RW.rwWho+'</h3><p class="b-lead">'+range+' '+RW.rwWhoLead+'</p><ol class="b-relay">'
    +ownerRows(p.owner||[],partyRow)+'<li data-ben="dieu-phoi"><span class="r-who">'+RW.rwLeadName+'</span><span>'+RW.rwGave+given+RW.rwTimes+replies+RW.rwReplies+'</span>'+link('&runs='+encodeURIComponent(d.id),RW.rwAll)+'</li>'
    +'<li><span class="r-who">'+p.agents+RW.rwAgents+'</span><ul class="r-parts">'+parts.map(function(n){
      return '<li data-phan="'+esc(n.id)+'"><b>'+esc(n.label)+'</b>'+runPartChip(n.state,n.run)+'<span class="money">'+esc(runMoney(runSpent(n.all)))+'</span>'+link('&runs='+encodeURIComponent(d.id)+'&part='+encodeURIComponent(n.id),RW.rwSee)+'</li>'}).join('')+'</ul></li></ol></section>';
  var head=p.runs.map(function(r){var words=[];
    if(r.state==='interrupted')words.push(RW.rwRunStopped);else if(r.state==='failed')words.push(RW.rwRunFailed);else if(r.state==='running')words.push(RW.rwRunOpen);
    if(r.cause)words.push(runCause(r.cause));if(r.recovered)words.push(RW.rwRecovered);
    return '<th scope="col"'+(r.state==='done'?'':' class="stop"')+'>'+RW.rwRunCap+r.number+' · '+esc(clock(r.started_at))+(words.length?'<span>'+esc(words.join(' · '))+'</span>':'')+'</th>'}).join('');
  var cut=[];
  var body=parts.map(function(n){return '<tr><th scope="row">'+esc(n.label)+'</th>'+p.runs.map(function(r){
      var x=r.parts.filter(function(y){return y.part===n.id})[0],at=esc(n.id+':'+r.number);
      if(!x)return '<td class="e" data-o="'+at+'"><span class="vh">'+RW.rwNotSent+'</span></td>';
      var lost=x.state==='interrupted'||x.state==='unknown'&&r.state!=='running',cell='<span class="c">'+runPartChip(x,r)
        +(x.state==='interrupted'?'<span>'+RW.rwCut+'</span>':x.state==='done'&&typeof x.seconds==='number'?'<span>'+RW.rwAnswered+runDur(x.seconds)+'</span>':'')+'</span>';
      if(typeof x.spent==='number')cell+='<span class="c mut">'+esc(runMoney(runSpent([x])))+'</span>';else if(lost)cell+='<span class="c mut">'+RW.rwMoney+RW.rwNone+'</span>';
      if(x.reason||lost)cell+='<span class="c mut">'+RW.rwWhy+esc(x.reason?runReason(x.reason):RW.rwNone)+'</span>';
      if(x.tokens){cell+='<span class="c mut">'+runTok(x.tokens)+'</span>';cut.push(RW.rwRun+r.number+' '+n.id+': '+runTok(x.tokens))}else if(lost)cell+='<span class="c mut">'+RW.rwTokens+RW.rwNone+'</span>';
      return '<td data-o="'+at+'" data-th="'+RW.rwRunCap+r.number+'"'+(x.state==='done'?'':' class="bad"')+'>'+cell+'<span class="c">'+link('&session='+encodeURIComponent(r.key)+'&part='+encodeURIComponent(n.id),RW.rwSee)+'</span></td>'}).join('')
    +'<td class="t" data-th="'+RW.rwMoneyCol+'">'+esc(runMoney(runSpent(n.all)))+'</td></tr>'}).join('');
  var checks=p.runs.map(function(r){var c=r.check;return '<td data-th="'+RW.rwRunCap+r.number+'">'
    +(c.state==='none'?RW.rwNoCheck+(r.state==='interrupted'?RW.rwCheckStopped:''):runCheckChip(c)+(typeof c.seconds==='number'?' '+runDur(c.seconds):''))+'</td>'}).join('');
  var note=[RW.rwTotalNote];if(cut.length)note.push(RW.rwCutTok+cut.join('; '));
  note.push(RW.rwSessTok+(p.sessions.length?p.sessions.map(function(s){return (s.model||RW.cUnknown)+': '+runTok(s.tokens)}).join('; '):RW.rwNone));
  h+='<section class="b-sec" data-luot><h3 class="b-h">'+RW.rwRuns+'</h3><p class="b-def">'+RW.rwDef+'</p><div class="mx-wrap"><table class="mx"><thead><tr><th scope="col">'+RW.rwPartCol+'</th>'+head+'<th scope="col" class="t">'+RW.rwMoneyCol+'</th></tr></thead>'
    +'<tbody>'+body+'</tbody><tfoot><tr class="k"><th scope="row">'+RW.rwCheck+'</th>'+checks+'<td class="e"></td></tr>'
    +'<tr class="sum"><th scope="row">'+RW.rwTotal+'</th><td class="mut" colspan="'+p.runs.length+'">'+note.map(esc).join('<br>')+'</td><td class="t" data-th="'+RW.rwTotal+'">'+esc(runMoney(p.spent))+'</td></tr></tfoot></table></div></section>';
  return h}
// TRANGTHAT: the parties of a plan under contract that has no runs, in the order the work passes them. Names and messages are the ledger's
// own, escaped; what the ledger does not hold is said as such.
function partyName(p){
  if(p.role==='lead')return RW.pMain;
  var name=p.name||(p.role==='session'||p.role==='worker'?p.id:null),w=p.role==='subagent'?RW.pSub:p.role==='new_session'?RW.pNew:p.role==='worker'?RW.pPart:'';
  return w?w+(name?' · '+name:''):name||RW.pOther}
function partyState(m){var s={passed:['ok',RW.rwPass],failed:['fail',RW.rwFail],owner:['stop',RW.pWaitYou],none:['idle',RW.pNotRun],recheck:['idle',RW.pRecheck]}[m.state]||['idle',RW.rwUnknown];
  return '<span class="p-st">'+esc(m.id)+' '+runChip(s[0],s[1])+'</span>'}
function reviewWord(r){return r==='pass'?RW.rwPass:r==='fail'?RW.rwFail:r==='inconclusive'?RW.pInconclusive:r||RW.rwUnknown}
function reviewerName(provider){var n=String(provider||'');return n?n.charAt(0).toUpperCase()+n.slice(1)+RW.pReview:RW.pReviewer}
// TRANGTHAT P4: what the reader said in the plan's ledger and the exchange with the lead (the ledger of the plan holds none of the exchange), then the
// screen of one review. Every word taken from the ledger goes through esc().
function partyRow(ben,who,body){return '<li data-ben="'+ben+'"><span class="r-who">'+esc(who)+'</span>'+body+'</li>'}
function ownerWords(list){return list.map(function(s){
  var head=clock(s.at)+' · '+(s.what==='approved'?RW.oApproved+(typeof s.revision==='number'?s.revision:RW.rwNone)+(s.choice?RW.oChoice+s.choice:''):s.what==='accepted'?RW.oAccepted
    :RW.oAnswered+(s.question||'')+(s.choice?' → '+s.choice:''));
  return '<li data-loi-ban><p class="b-muc">'+esc(head)+'</p>'+(s.text?'<div class="chain-message">'+esc(s.text)+'</div>':'')+'</li>'}).join('')}
function ownerRows(list,row){
  return row('ban',RW.oBan,list.length?'<ul class="p-list">'+ownerWords(list)+'</ul>':'<span class="b-muc">'+RW.oBanNone+'</span>')
    +row('trao-doi',RW.oExchange,'<span>'+RW.oExchangeDo+'</span><span class="b-muc">'+RW.oExchangeNone+'</span>')}
function reviewAt(t){var d=new Date(t);return isNaN(d)?esc(t||'—'):d.toLocaleTimeString('vi-VN',{hour:'2-digit',minute:'2-digit',hour12:false})}
function reviewChip(r){return r==='pass'?runChip('ok',RW.rwPass):r==='fail'?runChip('fail',RW.rwFail):runChip('stop',reviewWord(r))}
function reviewHref(d,n){return urlOf({plan:d.selector,project:d.project_id,so:typeof selected!=='undefined'&&selected?selected.so:''})+'&soat='+encodeURIComponent(n)}
function reviewLink(d,r,word,mark){return '<a class="lnk" '+mark+' href="'+esc(reviewHref(d,r.n))+'">'+ic('robot','sm')+esc(word)+'</a>'}
function reviewNear(d,n,word,mark){var r=n&&d.reviews.filter(function(x){return x.n===n})[0];
  return r?'<p class="rv-near">'+reviewLink(d,r,word+': '+reviewerName(r.provider)+' '+reviewAt(r.at)+' · '+reviewWord(r.result),mark)+'</p>':''}
function renderReview(d,want){
  var r=d.reviews.filter(function(x){return String(x.n)===String(want)})[0],name=String(d.selector||'').replace(/^plan(-ns)?:/,''),planHref=urlOf({plan:d.selector,project:d.project_id,so:typeof selected!=='undefined'&&selected?selected.so:''});
  var main=$('#main');if(main&&main.setAttribute)main.setAttribute('data-runs','1');
  var h='<section id="task-review" data-lan-soat="'+esc(want)+'">'+crumbs(name,RW.sCrumb)+'<p class="b-muc"><a class="lnk" href="'+esc(planHref)+'">'+RW.sBackPlan+' '+esc(name)+'</a></p>';
  if(detailError)h+='<div id="dstatus" class="dstatus stale" role="status" data-k="dstatus" data-state="stale" tabindex="-1">'+RW.sStale+clockMs(detailOkAt)+' · '+esc(detailError.message)+'. <span id="dnote">'+noteHtml()+'</span></div>';
  if(!r){$('#detail').innerHTML=h+'<p class="act-empty">'+RW.sNone+'</p></section>';return}
  var who=reviewerName(r.provider),answerer=r.provider?r.provider.charAt(0).toUpperCase()+r.provider.slice(1):RW.pReviewer;
  h+='<div class="thead"><h2 id="dtitle" data-k="dtitle" tabindex="-1">'+RW.sTitle+esc(who+' '+reviewAt(r.at))+'</h2></div>'
    +'<p class="b-kq">'+reviewChip(r.result)+'<span>'+RW.sAt+esc(clock(r.at))+' · '+RW.sTook+esc(runDur(r.seconds))+' · '+RW.sTokens+esc(runTok(r.tokens))+(r.model?' · '+esc(r.model):'')+'</span></p>'
    +'<h3 class="b-h">'+RW.sQA+'</h3>';
  if(!r.proven)h+='<p class="act-empty" data-chua-chung>'+RW.sUnproven+esc(reviewWord(r.result))+'.</p>';
  else if(!r.criteria.length)h+='<p class="act-empty">'+RW.sNoCriteria+'</p>';
  else h+=r.criteria.map(function(c){
    return '<div class="rv-qa" data-cau="'+esc(c.id)+'"><p class="b-muc"><b>'+RW.sQ+esc(c.id)+'</b> · '+RW.sQFrom+'</p>'
      +'<details class="nv"><summary>'+RW.sQRaw+'</summary><pre>'+esc(c.question)+'</pre></details>'
      +'<p class="b-kq"><b>'+esc(answerer)+RW.sReplied+'</b>'+reviewChip(c.verdict)+c.evidence.map(function(e){return '<code>'+esc(e.file+(e.line===null?'':':'+e.line))+'</code>'}).join('')+(c.evidence.length?'':'<span class="b-muc">'+RW.sNoCite+'</span>')+'</p>'
      +c.evidence.map(function(e){return e.note?'<div class="chain-message">'+esc(e.note)+'</div>':''}).join('')+'</div>'}).join('');
  h+='<details class="nv rv-raw" data-nguyen-van><summary>'+RW.sRaw+'</summary>'+(r.answer===null?'<p class="b-muc">'+RW.sRawNone+'</p>':'<pre>'+esc(r.answer)+'</pre>'+(r.answer_cut?'<p class="b-muc">'+RW.sRawCut+'</p>':''))+'</details>'
    +'<nav class="rv-nav">'+reviewNear(d,r.previous,RW.sPrev,'data-truoc')+reviewNear(d,r.next,RW.sNext,'data-tiep')+'</nav></section>';
  $('#detail').innerHTML=h}
function partiesBlock(d){
  var p=d.parties,q=urlOf({plan:d.selector,project:d.project_id,so:typeof selected!=='undefined'&&selected?selected.so:''}),quiet='<span class="b-muc">'+RW.pMsg+RW.rwNone+'</span>';
  var talk=p.messages.length?'<ol class="p-talk">'+p.messages.map(function(m){
      return '<li data-loi-nhan><p class="b-muc">'+esc(clock(m.at)+' · '+partyName(m.from)+' → '+partyName(m.to))+' · <a class="lnk" href="'+esc('/sessions'+q+'&session='+encodeURIComponent(m.key))+'">'
        +ic('robot','sm')+esc(RW.rwSee)+'</a></p><div class="chain-message">'+esc(m.text)+(m.more?'…':'')+'</div></li>'}).join('')+'</ol>'
    +(p.older?'<p class="b-muc">'+esc(p.older)+RW.pOlder+'</p>':''):'<p class="b-muc">'+RW.rwNone+'</p>';
  var row=partyRow;
  var rows=[ownerRows(p.owner||[],row),row('dieu-phoi',RW.rwLeadName,'<span>'+RW.pLeadDo+'</span>'),'<li data-loi><span class="r-who">'+RW.pMsgs+'</span>'+talk+'</li>',row('viet-ma',RW.pWriter,'<span>'+RW.pWriterDo+'</span>')];
  p.reviewers.forEach(function(r){rows.push(row('soat',reviewerName(r.provider),'<span>'+r.milestones.map(partyState).join(' ')+'</span>'
    +(r.reviews.length?'<ul class="p-list">'+r.reviews.map(function(v){return '<li data-lan>'+esc(clock(v.at)+' · '+v.milestone+' · '+reviewWord(v.result))
      +' <a class="lnk" data-lan-ben href="'+esc(q+'&soat='+encodeURIComponent(v.n))+'">'+ic('robot','sm')+esc(RW.sSee+reviewerName(r.provider)+' '+reviewAt(v.at))+'</a></li>'}).join('')+'</ul>':'')+quiet))});
  if(p.commands.length)rows.push(row('may-kiem',RW.pMachine,'<span>'+p.commands.map(partyState).join(' ')+'</span><span class="b-muc">'+RW.pMachineDo+'</span>'+quiet));
  return '<section class="b-sec" data-cac-ben><h3 class="b-h">'+RW.pTitle+'</h3><p class="b-lead">'+RW.pLead+'</p><ol class="b-parties">'+rows.join('')+'</ol></section>'}
function renderDetail(d){   // UIMOCK: the task's head (title, a short line with icons), the four tiles, the reader's decisions, then "Xem sâu"
  var main=$('#main');if(main&&main.setAttribute)main.setAttribute('data-runs',d&&d.parts&&!(selected&&selected.job)?'1':'0');   // TRANGTHAT: a plan with runs takes the whole width
  if(selected&&selected.job){renderJobActivity(d);return}
  if(selected&&selected.review){renderReview(d,selected.review);return}
  var P=d.evidence_index?prov(d):null;
  var h=[thead(d)];
  if(detailError&&mine())h.push('<div id="dstatus" class="dstatus stale" role="status" data-state="stale" data-k="dstatus" tabindex="-1">Chi tiết chưa cập nhật từ '+clockMs(detailOkAt)+': lỗi tải chi tiết ('+esc(detailError.message)+', lần thử gần nhất <span id="dlast">'+clockMs(detailError.last)+'</span>); đang hiện dữ liệu lúc '+(d.generated_at?clock(d.generated_at):clockMs(detailOkAt))+'. Mẫu lệnh trả lời bên dưới là của lúc đó: nếu câu hỏi đã được trả lời hoặc đổi bản, OneCrew từ chối lệnh nhờ --revision. <span id="dnote" data-cap="1">'+cap(noteHtml())+'</span>.</div>');
  if(detailError&&!mine())h.push('<div id="dstatus" class="dstatus err" role="status" data-state="error" data-k="dstatus" tabindex="-1">Chưa đọc được chi tiết đầy đủ của việc này ('+esc(detailError.message)+') từ '+clockMs(detailError.since)+', lần thử gần nhất <span id="dlast">'+clockMs(detailError.last)+'</span>; <span id="dnote">'+noteHtml()+'</span>. Bốn ô dưới đây là dữ liệu của danh sách.</div>');
  var needs=d.needs_user||[],nq=needs.filter(function(n){return n.kind==='request'}).length,nother=needs.length-nq;
  h.push(d.parts?runBlocks(d):taskTiles(d));                                             // UIMOCK: Đầu ra / Còn tin được? / Bước tiếp / Bạn quyết; TRANGTHAT: the runs instead
  if(d.assignment&&d.assignment.html)h.push(d.assignment.html);                           // PHANCONG: the assignment block, every recorded text escaped by the server
  var done=d.status.kind==='done';
  var nowKeys={};needs.forEach(function(n){nowKeys[needKey(n)]=n});
  if(copied&&!copiedStillValid(copied,d))copied=null;      // R7-1: feedback of a command this data no longer offers (binding lost, other runtime/state) is dropped, never shown again
  Object.keys(knownNeeds).forEach(function(k){var old=knownNeeds[k];if(nowKeys[k]||!old.open)return;
    var same=needs.find(function(n){return n.kind==='request'&&n.id===old.id});
    if(!staleNotes.some(function(x){return x.key===k}))staleNotes.push({key:k,id:old.id,title:old.title,why:same?'đã đổi bản (revision '+String(same.revision).slice(0,12)+'…): mẫu lệnh cũ không còn hiệu lực, đọc lại câu hỏi':'không còn chờ ở bản đang xem: mẫu lệnh cũ không còn hiệu lực'});
    if(copied&&copied.k===k)copied=null});
  if(needs.length||staleNotes.length){h.push('<h3 id="needs">Quyết định cần bạn ('+needs.length+')</h3>');
    staleNotes.forEach(function(x){h.push('<div class="stale-need" data-k="stale:'+esc(x.key)+'" data-stale-id="'+esc(x.id||'')+'">Yêu cầu bạn đang đọc <b>'+esc(String(x.id||'').slice(0,12))+'…</b> ('+esc(x.title||'')+') '+esc(x.why)+'.<button type="button" class="stale-hide" data-key="'+esc(x.key)+'">ẩn</button></div>')});
    needs.forEach(function(n,i){h.push(needCard(n,i))})}
  if(d.parties)h.push(partiesBlock(d));
  var children=Object.entries(d.nodes||{}).filter(function(entry){return entry[1].child});
  if(children.length&&d.project_id)h.push('<h3>Hoạt động của worker</h3>'+children.map(function(entry){
    return activityHref({id:entry[1].child,project_id:d.project_id,so:selected&&selected.so?{id:selected.so}:null},'Xem hoạt động · '+entry[0],entry[1].role)
  }).join(''));
  h.push(deepSections(d));
  $('#detail').innerHTML=h.join('');
  knownNeeds={};needs.forEach(function(n){var el=document.querySelector('#detail details[data-k="'+needKey(n).replace(/"/g,'\\"')+'"]');knownNeeds[needKey(n)]={id:n.id,revision:n.revision,title:needTitle(n),open:!!(el&&el.open)}});
}
function legacyTimeline(d){var h=[],done=(d.status||{}).kind==='done',P=prov(d),cw=[];   // the older progress view, now under "Thời gian và ai chờ ai"
  if(!d.milestone_checks)h.push(gantt(d));
  if(d.measure&&d.elapsed&&d.eta&&d.level&&d.status){
  function brief(t,n){t=String(t||'');return t.length>n?'<span title="'+esc(t)+'">'+esc(t.slice(0,n))+'…</span>':esc(t)}
  h.push('<div class="stats"><div class="tile"><div class="l">Trạng thái</div><div class="v">'+esc(d.status.label)+'</div><div class="s">'+brief(d.status.reason,140)+'</div></div>'
    +'<div class="tile"><div class="l">Đầu ra</div><div class="v">'+esc(d.level.label)+'</div><div class="s">'+brief(d.current_step||'',140)+'</div></div>'
    +'<div class="tile"><div class="l">Từ khi duyệt (lịch)</div><div class="v"'+(!done&&!d.elapsed.until&&typeof d.elapsed.seconds==='number'?' data-live="'+d.elapsed.seconds+'" data-live-at="'+((detailOkAt||Date.now())-((d.server||{}).age_ms||0))+'"':'')+'>'+hms(d.elapsed.seconds)+'</div><div class="s">'+(typeof d.elapsed.seconds==='number'?'gồm cả thời gian chờ'+(d.elapsed.until?' · kết thúc '+when(d.elapsed.until):' · đang tính theo đồng hồ máy này'):'chưa duyệt: chưa có mốc bắt đầu')+'</div></div>'
    +'<div class="tile"><div class="l">Thực hiện (attempt)</div><div class="v">'+hms(d.measure.attempts_wall_seconds)+'</div><div class="s">hợp các khoảng attempt, không cộng đôi</div></div>'
    +'<div class="tile"><div class="l">Chờ</div><div class="v">'+hms(d.measure.wait_seconds)+'</div><div class="s">'+((d.waits||[]).filter(function(w){return w.open}).length?'đang có khoảng chờ mở':'khoảng chờ đã đo; thiếu nguồn = chưa xác định')+'</div></div>'
    +'<div class="tile"><div class="l">Còn lại (ước lượng)</div><div class="v">'+esc(d.eta.label)+'</div><div class="s">'+brief(d.eta.reason||'',140)+(d.eta.deadline?' · hạn '+when(d.eta.deadline):'')+'</div></div></div>');
  var ow=(d.waits||[]).filter(function(w){return w.open}),cw=(d.waits||[]).filter(function(w){return !w.open});
  if(ow.length)h.push('<div class="small"><b>Đang chờ:</b> '+ow.map(function(w){return esc(w.reason||'không rõ')+' từ '+when(w.since)+(w.node?' (phần việc '+esc(w.node)+')':'')}).join('; ')+'</div>');
  if((d.holds||[]).length)h.push('<div class="small"><b>Giữ (finding):</b> '+d.holds.map(function(x){return esc(x.text||x.error)}).join('; ')+'</div>');
  }
  if(d.timeline){
  var G=groups(d),older=d.timeline_total-d.timeline.length;h.push('<details data-k="log"><summary>Nhật ký sự kiện ('+d.timeline.length+'/'+d.timeline_total+', cũ → mới; bấm một bước để xem bằng chứng của bước đó)</summary>');
  if(older>0)h.push('<div class="small mut" id="lognote">đang hiện '+d.timeline.length+'/'+d.timeline_total+' sự kiện mới nhất; '+older+' sự kiện cũ hơn chưa tải ở nhật ký này — bằng chứng của chúng vẫn có ở Gantt (chọn lượt hoặc dấu mốc) và mục Bằng chứng (toàn bộ lịch sử)</div>');
  G.order.forEach(function(key){var x=G.g[key];if(!x.cur.length&&!x.old.length&&!x.tech.length)return;
    h.push('<section class="grp" data-k="grp:'+esc(key)+'"><div class="gh"><h4>'+esc(x.title)+'</h4>'+(x.node?'<span class="small mut">thế hệ '+x.node.generation+(x.node.attempt?' · attempt <code>'+esc(x.node.attempt.slice(0,16))+'</code>':'')+'</span>':'')+'</div>');
    h.push('<ol class="ev">'+x.cur.map(function(e){return evLi(e,P)}).join('')+'</ol>');
    if(x.old.length)h.push('<details data-k="old:'+esc(key)+'"><summary>lịch sử cũ ('+x.old.length+' sự kiện của thế hệ/attempt trước; không đổi trạng thái hiện tại)</summary><ol class="ev">'+x.old.map(function(e){return evLi(e,P)}).join('')+'</ol></details>');
    if(x.tech.length)h.push('<details data-k="tech:'+esc(key)+'"><summary>chi tiết kỹ thuật ('+x.tech.length+')</summary><ol class="ev">'+x.tech.map(function(e){return evLi(e,P)}).join('')+'</ol></details>');
    h.push('</section>')});
  h.push('</details>');
  }
  if(cw.length)h.push('<details data-k="waits"><summary>Đã chờ (lịch sử, '+cw.length+')</summary>'+cw.map(function(w){return '<div class="small">'+esc(w.reason||'không rõ')+' '+when(w.since)+' → '+(w.until==='unknown'?'chưa rõ kết thúc':when(w.until))+' ('+esc(w.source)+')</div>'}).join('')+'</details>');
  return h.join('')}
function legacyEvidence(d){var h=[],P=prov(d);
  function use(x){return '<li>'+esc(x.label||'')+' <span class="mut">· '+occMeta(x)+(x.seq!=null?' · #'+x.seq:'')+'</span></li>'}
  var bk=P.keys.filter(function(k){return P.byKey[k][0].blob!==false}),mk=P.keys.filter(function(k){return P.byKey[k][0].blob===false}),nu=0;bk.forEach(function(k){nu+=P.byKey[k].length});
  function uses(u){return '<ul class="uses">'+(u.length>8?u.slice(0,4).map(use).join('')+'<li class="mut">… '+(u.length-8)+' lần khác …</li>'+u.slice(-4).map(use).join(''):u.map(use).join(''))+'</ul>'}
  h.push('<details data-k="evidence"><summary>Bằng chứng ('+bk.length+' mục trong kho, '+nu+' lần được nêu trong toàn bộ lịch sử'+(mk.length?'; '+mk.length+' khóa đầu ra không còn trong kho':'')+'; lọc bí mật, chỉ đọc)</summary>'+bk.map(function(k){var u=P.byKey[k];   // one stored key (blob or snapshot), its uses (generation / attempt / role)
    return '<div class="small" data-k="evk:'+k+'"><code>'+k.slice(0,12)+'…</code>'+(u[0].stored==='manifest'?' · ảnh chụp':'')+' · '+u.length+' lần được nêu'+openBtn(k)+uses(u)+'</div>'}).join('')
    +mk.map(function(k){var u=P.byKey[k];return '<div class="small" data-k="evm:'+k+'"><code>'+k.slice(0,12)+'…</code> · '+u.length+' lần được nêu · <span class="mut nob">không có trong kho: không mở được</span>'+uses(u)+'</div>'}).join('')+'</details>');
  return h.join('')}
// NHANVAI: the "Danh sách task" block (owner's picture of 25/11 22:34): one row per sub-task in plan order, number and name in bold,
// @role in a monospace line under the name, and the status words on the right. The words come from the engine's own fields only:
// verified/accepted = done with its gate passed; running = being worked on; pending with waits_for = waiting for those sub-tasks (by number).
var TL_DONE='xong · cổng đạt';
function taskStatus(n,num){n=n||{};
  if(n.phase==='held')return ['bad','bị giữ'];
  if(n.verification_result==='fail')return ['bad','kiểm chưa đạt'];
  if(n.state==='verified'||n.state==='accepted')return ['ok',TL_DONE];
  if(n.phase==='running')return ['run','đang làm'];
  if(n.state==='produced')return ['wait','chờ kiểm cổng'];
  var w=(n.waits_for||[]).map(function(id){return num[id]||id});
  if(w.length)return ['wait','chờ task '+w.join(', ')];
  return ['wait','chưa bắt đầu']}
// TENTASK: one summary line above the rows, from ledger figures only (no AI text): the plan's short name, how many sub-tasks are done with
// their gate passed out of all, how many are being worked on, how many are held, and how many sub-tasks each role has (most first).
// Each row's name is the sub-task's short name (node_titles: its "title", else the head of its goal); opening the row shows the whole goal.
function taskSummary(d,ids){var done=0,run=0,held=0,roles={},order=[];
  ids.forEach(function(id){var n=d.nodes[id]||{};if(n.state==='verified'||n.state==='accepted')done++;if(n.phase==='running')run++;if(n.phase==='held')held++;
    if(n.role){if(!roles[n.role]){roles[n.role]=0;order.push(n.role)}roles[n.role]++}});
  order.sort(function(a,b){return roles[b]-roles[a]||order.indexOf(a)-order.indexOf(b)});
  var name=d.row_title||d.short_title||d.plan||'',parts=[done+'/'+ids.length+' phần xong, cổng đạt',run+' đang làm',held+' bị giữ'];
  if(order.length)parts.push(order.map(function(r){return roles[r]+' @'+r}).join(', '));
  return '<p class="tl-sum">'+(name?'<b>'+esc(name)+'</b> · ':'')+esc(parts.join(' · '))+'</p>'}
function taskList(d){var ids=Object.keys(d.nodes||{});if(!ids.length)return '';var num={},titles=d.node_titles||{},goals=d.node_goals||{};ids.forEach(function(id,i){num[id]=i+1});
  return '<section class="tlist" aria-label="Danh sách task"><h3>Danh sách task</h3>'+taskSummary(d,ids)+'<ol>'+ids.map(function(id){var n=d.nodes[id]||{},s=taskStatus(n,num),a=n.role_area;
    var note=a&&a.kind==='role_not_in_table'?'vai @'+n.role+' không có trong bảng vai của plan':a?'ghi ngoài vùng của @'+n.role+': '+(a.paths||[]).join(', '):'';
    var head='<b>'+num[id]+'.</b> <span>'+esc(titles[id]||id)+'</span>'+(n.role?'<code class="tl-role">@'+esc(n.role)+'</code>':'');
    var name=goals[id]?'<details class="tl-open" data-k="tl:'+esc(id)+'"><summary title="Mở để xem cả câu đã giao cho AI">'+head+'</summary><div class="tl-goal">'+esc(goals[id])+'</div></details>':head;
    return '<li data-node="'+esc(id)+'"><div class="tl-name">'+name
      +(note?'<div class="tl-out">'+esc(note)+'</div>':'')+'</div><span class="tl-st '+s[0]+'">'+esc(s[1])+'</span></li>'}).join('')+'</ol></section>'}
// TENTASK rev 3 (I7): the "Phần việc" table names a sub-task with the same short name as the "Danh sách task" block (node_titles), wrapped
// over lines; the whole goal only when the row is opened (or in the tooltip), with the sub-task's id. Without node_titles: nodeName as before.
function partName(d,id){var t=(d.node_titles||{})[id],g=(d.node_goals||{})[id];if(!t)return '<b>'+esc(nodeName(d,id))+'</b>';
  if(!g)return '<b>'+esc(t)+'</b>';
  return '<details class="tl-open pv-open" data-k="pv:'+esc(id)+'"><summary title="'+esc(g)+'"><b>'+esc(t)+'</b></summary><div class="tl-goal">'+esc(g)+' <span class="mut">('+esc(id)+')</span></div></details>'}
function legacyNodes(d){var h=[taskList(d)];
  var ns=Object.keys(d.nodes||{});if(ns.length){h.push('<h3>Phần việc</h3><div class="scroll"><table class="pv"><thead><tr><th>Phần việc</th><th>Trạng thái</th><th>Đầu ra</th><th>Thế hệ</th><th>Quan sát gần nhất</th></tr></thead><tbody>');
    ns.forEach(function(id){var n=d.nodes[id],p=n.progress;h.push('<tr data-node="'+esc(id)+'"><td class="pv-name">'+partName(d,id)+'</td><td>'+word(PHASE,n.phase)+(n.phase==='held'?'<div class="small" style="color:var(--blk)">lý do (engine): '+esc(n.reason)+'</div>':'')+'</td><td>'+word(NSTATE,n.state)+(n.verification_result?' ('+esc(n.verification_result)+')':'')+'</td><td>'+n.generation+(n.continues?' <span class="small mut">tiếp từ '+esc(n.continues)+'</span>':'')+'</td><td class="wrap small">'+(p?esc(p.status)+' '+rel(p.observed_at||p.received_at)+(p.reason?'<br>'+esc(p.reason):''):'—')+'</td></tr>')});h.push('</tbody></table></div>')}
  if((d.attempts||[]).length){var mx={};((d.measure&&d.measure.attempts)||[]).forEach(function(m){mx[m.attempt]=m});var top=0;Object.keys(mx).forEach(function(k){if(typeof mx[k].execution_seconds==='number')top=Math.max(top,mx[k].execution_seconds)});
    h.push('<details data-k="attempts"><summary>Attempt ('+d.attempts.length+')</summary><div class="scroll"><table><thead><tr><th>Attempt</th><th>Trạng thái</th><th>Thế hệ</th><th>Thời lượng (đo)</th><th>Từ</th><th>Cập nhật</th></tr></thead><tbody>'+d.attempts.map(function(a){var m=mx[a.id],sec=m&&typeof m.execution_seconds==='number'&&m.settled_at?m.execution_seconds:null;
      return '<tr><td><code>'+esc(a.id)+'</code></td><td>'+esc(a.status)+'</td><td>'+a.generation+'</td><td class="small">'+(sec!==null?'<span class="dur" style="width:'+Math.max(4,Math.round(sec/(top||1)*80))+'px"></span>'+hms(sec):'chưa xác định')+'</td><td class="small">'+when(a.created_at)+'</td><td class="small">'+when(a.updated_at)+'</td></tr>'}).join('')+'</tbody></table></div></details>')}
  return h.join('')}
function legacyTech(d){var h=[];if(!d.measure||!d.tracking||!d.status||!d.elapsed)return '';
  if((d.notices||[]).length)h.push('<details data-k="notices"><summary>Thông báo ('+d.notices.length+')</summary>'+d.notices.map(function(n){return '<div class="small">'+when(n.at)+' '+esc(n.category)+': '+esc(n.reason)+(n.user_action?' — '+esc(n.user_action):'')+'</div>'}).join('')+'</details>');
  h.push('<details data-k="techinfo"><summary>Kỹ thuật</summary><div class="small">id <code>'+esc(d.id)+'</code> · selector <code>'+esc(d.selector)+'</code> · project <code>'+esc(d.project)+'</code> · project_id <code>'+esc(d.project_id)+'</code><br>root: '+esc(d.root_status)+' · hợp đồng bản '+esc(d.contract_revision)+' · adapter '+esc(d.tracking.adapter)+' — '+esc(d.tracking.coverage)+'<br>nguồn trạng thái: '+esc((d.status.source||[]).join(', '))+'<br>'+esc(d.elapsed.basis||'')+'<br>'+(d.measure.method?'đo: '+esc(JSON.stringify(d.measure.method)):'')+'<br>'+esc(d.controls)+'</div></details>');
  return h.join('')}
function openDeep(k){var el=document.querySelector('#detail details[data-k="deep-'+k+'"]');if(!el)return false;el.open=true;el.scrollIntoView({block:'start'});var s=el.querySelector('summary');if(s)s.focus({preventScroll:true});return true}
function noteOpen(){needs_open_sync()}
// R7-1: what a reader can copy from a need comes from the project's hook binding too, which lives outside the ledger: an unchanged last_seq
// does not mean unchanged cards. needsSig is that copyable surface; copiedStillValid ties copy feedback to a command the data still offers.
function needCopyable(n){return [n.human_command||n.reply_command||null,n.inspect_command||null].concat((n.options||[]).map(function(o){return o.human_command||o.reply_command||null})).filter(Boolean)}
function needsSig(d){return JSON.stringify(((d&&d.needs_user)||[]).map(function(n){return [needKey(n),needCopyable(n),(n.runtime_binding||{}).verified===true,n.binding_reason||null]}))}
function copiedStillValid(c,d){if(!c||!c.text)return false;var n=((d&&d.needs_user)||[]).find(function(x){return needKey(x)===c.k});return !!n&&needCopyable(n).indexOf(c.text)>=0}
function needs_open_sync(){Object.keys(knownNeeds).forEach(function(k){var el=document.querySelector('#detail details[data-k="'+k.replace(/"/g,'\\"')+'"]');if(el)knownNeeds[k].open=el.open})}
// ---- Gantt / waterfall: tree (left) | shared time axis (centre) | step pane (right); every pixel comes from a sourced timestamp
function tms(t){if(t==null||t==='')return null;var v=new Date(t).getTime();return isNaN(v)?null:v}
function gDuration(seconds){if(typeof seconds!=='number'||!Number.isFinite(seconds)||seconds<0)return 'chưa đủ mốc đo';if(seconds===0)return '0s';if(seconds<1)return (seconds*1000<1?'<1':String(Math.round(seconds*1000)))+' ms';if(seconds<60)return Number(seconds.toFixed(2))+'s';if(seconds<3600)return Math.floor(seconds/60)+' phút'+(Math.round(seconds%60)?' '+Math.round(seconds%60)+'s':'');if(seconds>=86400)return Number((seconds/86400).toFixed(2))+' ngày';return Number((seconds/3600).toFixed(2))+' giờ'}
function gTicks(W){var span=W.w1-W.w0,target=span/4,power=Math.pow(10,Math.floor(Math.log10(target))),step=[.5,1,2,5,10,20,50,100,200,500,1000,2000,5000,10000,15000,30000,60000,120000,300000,600000,900000,1800000,3600000,7200000,21600000,43200000,86400000].find(function(x){return x>=target})||86400000*Math.pow(10,Math.floor(Math.log10(target/86400000)))*[1,2,2.5,5,10].find(function(x){return x>=target/86400000/Math.pow(10,Math.floor(Math.log10(target/86400000))) });
  var out=[];for(var t=0;t<=span+.0001&&out.length<8;t+=step)out.push({pct:t/span*100,label:gDuration(t/1000),at:W.w0+t});
  var rest=span-(out[out.length-1].at-W.w0);if(rest>0){if(rest<step*.8&&out.length>1)out.pop();out.push({pct:100,label:gDuration(span/1000),at:W.w1})}return out}   // UX 13/11: '6 phút6 phút 57s' — a near-end tick gives way to the end label
function gWindow(g){if(gPinnedWindow&&gPinnedWindow.range===gRange)return Object.assign({},gPinnedWindow);
  var a=g.axis||{},e0=tms(a.start),e1=tms(a.end);
  if(gRange==='current'){var ts=[];(g.rows||[]).filter(function(r){return r.current||r.active}).forEach(function(r){(r.segments||[]).forEach(function(x){ts.push(tms(x.from),tms(x.to))});(r.waits||[]).forEach(function(x){ts.push(tms(x.from),tms(x.until))});(r.verification||[]).forEach(function(x){ts.push(tms(x.from),tms(x.to))});(r.marks||[]).forEach(function(x){ts.push(tms(x.at))})});ts=ts.filter(function(x){return x!==null});if(ts.length){e0=Math.min.apply(null,ts);e1=Math.max.apply(null,ts)}}
  if(e0===null||e1===null)return null;var w0=e0,w1=e1;if(gRange==='1h')w0=Math.max(e0,e1-3600000);else if(gRange==='15m')w0=Math.max(e0,e1-900000);if(w1<=w0)w1=w0+1;return {w0:w0,w1:w1,e0:e0,e1:e1}}
function gNodeStatus(n){if(n.phase==='held')return 'Bị giữ'+(n.reason?' · '+n.reason:'');if(n.state==='accepted')return 'Đã nghiệm thu';if(n.state==='verified')return 'Đã kiểm đạt';if(n.state==='produced')return 'Đã tạo đầu ra · chờ kiểm';if(n.phase==='running')return 'Đang thực hiện';if(n.phase==='pending')return 'Chưa đến lượt';return 'Chưa xác định'}
function gNodeTime(rows){if(!rows.length)return 'Chưa khởi chạy';if(rows.length===1&&typeof rows[0].execution_seconds==='number')return 'Thực thi: '+gDuration(rows[0].execution_seconds);var intervals=[],unknown=false;rows.forEach(function(r){var a=tms(r.launched_at),b=tms(r.settled_at);if(a===null||b===null)unknown=true;else intervals.push([a,b])});if(unknown)return 'Thực thi: chưa đủ mốc đo';intervals.sort(function(a,b){return a[0]-b[0]});var total=0,end=null;intervals.forEach(function(x){total+=Math.max(0,x[1]-Math.max(x[0],end===null?x[0]:end));end=Math.max(end===null?x[1]:end,x[1])});return 'Thực thi: '+gDuration(total/1000)}
function pct(W,t){var v=tms(t);if(v===null)return null;return (v-W.w0)/(W.w1-W.w0)*100}
function segHtml(W,row,sg,i){var l=pct(W,sg.from),r=pct(W,sg.to);if(l===null||r===null)return '';if(r<0||l>100)return '';var L=Math.max(0,l),Rr=Math.min(100,r);
  var id='seg:'+row.attempt+':'+i,sel=selStep&&selStep.id===id;
  return '<div class="seg '+esc(sg.kind)+(sel?' sel':'')+'" tabindex="0" role="button" data-k="'+esc(id)+'" data-attempt="'+esc(row.attempt)+'" data-kind="'+esc(sg.kind)+'" data-from="'+esc(sg.from)+'" data-to="'+esc(sg.to)+'" data-confirmed="'+sg.confirmed+'" style="left:'+L.toFixed(3)+'%;width:'+Math.max(0.15,Rr-L).toFixed(3)+'%" title="'+esc(segWord(sg.kind))+': '+when(sg.from)+' → '+(sg.kind==='to_now'?'hiện tại (chưa xác nhận)':when(sg.to))+'"></div>'}
function markHtml(W,m,rowKey){var l=pct(W,m.at);if(l===null||l<0||l>100)return '';var id='mk:'+m.seq,sel=selStep&&selStep.id===id,cls=m.kind==='node.held'?' held':/pass/.test(m.label)?' pass':/fail/.test(m.label)?' fail':m.kind.indexOf('plan.')===0||m.kind.indexOf('request.')===0?' plan':'';
  return '<span class="mk'+cls+(sel?' sel':'')+'" tabindex="0" role="button" data-k="'+esc(id)+'" data-seq="'+m.seq+'" data-at="'+esc(m.at)+'" data-row="'+esc(rowKey)+'" style="left:'+l.toFixed(3)+'%" title="'+esc(m.label)+' · '+when(m.at)+'" aria-label="'+esc(m.label)+' '+when(m.at)+'">◆</span>'}
function segWord(k){return {execution:'thực thi',reserved:'Trước khởi chạy',wait:'chờ',verification:'Từ đầu ra đến kết quả kiểm',to_now:'tới hiện tại (chưa xác nhận)'}[k]||k}
function waitSeg(W,row,w,i){if(!w.until)return '';var l=pct(W,w.from),r=pct(W,w.until);if(l===null||r===null||r<0||l>100)return '';var id='wait:'+row.attempt+':'+i,sel=selStep&&selStep.id===id;
  return '<div class="seg wait'+(sel?' sel':'')+'" tabindex="0" role="button" data-k="'+esc(id)+'" data-attempt="'+esc(row.attempt)+'" data-kind="wait" data-from="'+esc(w.from)+'" data-to="'+esc(w.until)+'" style="left:'+Math.max(0,l).toFixed(3)+'%;width:'+Math.max(0.15,Math.min(100,r)-Math.max(0,l)).toFixed(3)+'%" title="chờ: '+esc(w.reason||'')+' '+when(w.from)+' → '+when(w.until)+'"></div>'}
function verSeg(W,row,v,i){var l=pct(W,v.from),r=pct(W,v.to);if(l===null||r===null||r<0||l>100)return '';var id='ver:'+row.attempt+':'+i,sel=selStep&&selStep.id===id;
  return '<div class="seg verification'+(sel?' sel':'')+'" tabindex="0" role="button" data-k="'+esc(id)+'" data-attempt="'+esc(row.attempt)+'" data-kind="verification" data-from="'+esc(v.from)+'" data-to="'+esc(v.to)+'" style="left:'+Math.max(0,l).toFixed(3)+'%;width:'+Math.max(0.15,Math.min(100,r)-Math.max(0,l)).toFixed(3)+'%" title="Từ đầu ra đến kết quả kiểm ('+esc(v.result)+'), có thể gồm chờ: '+when(v.from)+' → '+when(v.to)+'"></div>'}
function gantt(d){var g=d.gantt||{rows:[],plan_marks:[],axis:{}},W=gWindow(g),rows=g.rows||[];
  var h=['<section class="gantt'+(selStep?' has-selection':'')+'" data-k="gantt" aria-label="Tiến trình công việc">'];
  var shown=gRange==='current'?rows.filter(function(r){return r.current||r.active}):rows,types={};shown.forEach(function(r){(r.segments||[]).forEach(function(x){types[x.kind]=true});if((r.waits||[]).some(function(x){return x.until}))types.wait=true;if((r.verification||[]).length)types.verification=true});
  var legend='<div class="legend">'+Object.keys(types).map(function(k){return '<span><i class="sw '+esc(k)+'"></i>'+esc(segWord(k))+'</span>'}).join('')+'</div>';
  h.push('<div class="gmain"><div class="gintro"><b>Tiến trình các phần việc</b><p class="mut">Để xem lịch sử và tìm chỗ chậm; trạng thái của việc nằm ở phần tóm tắt phía trên.</p></div>');
  if(!W){h.push('<p id="gempty" class="mut">Chưa có mốc thời gian có nguồn. Không suy chưa có dữ liệu thành thời lượng 0.</p></div><div id="gside" hidden></div></section>');return h.join('')}
  h.push('<div class="gtop"><label>Xem <select id="grange">'+[['current','Hiện hành'],['all','Toàn bộ lịch sử'],['15m','15 phút cuối'],['1h','1 giờ cuối']].map(function(x){return '<option value="'+x[0]+'"'+(gRange===x[0]?' selected':'')+'>'+x[1]+'</option>'}).join('')+'</select></label><button type="button" id="gfit">Về hiện hành</button><span>Trục tương đối · cửa sổ '+gDuration((W.w1-W.w0)/1000)+'</span></div><div class="ganchor">Mốc 0: '+when(new Date(W.w0).toISOString())+(gPinnedWindow?' · Đang giữ khung lịch sử; bấm Về hiện hành để theo dữ liệu mới.':'')+'</div>');
  if(lostSince||detailError)h.push('<p class="gstale" id="gstale">Dữ liệu cũ · đồng hồ dừng. '+(lostSince?'Mất kết nối.':'Chi tiết chưa cập nhật.')+'</p>');
  h.push(legend);if(types.verification)h.push('<p class="gexplain">Khoảng từ đầu ra đến kết quả kiểm có thể gồm chờ. Chưa có mốc riêng để xác định thời gian chạy bộ kiểm.</p>');
  var ticks=gTicks(W),axis=ticks.map(function(t,i){return '<i style="left:'+t.pct+'%"></i><span class="'+(i===0?'first':t.pct>95?'last':'')+'" style="left:'+t.pct+'%">'+esc(t.label)+'</span>'}).join('');
  var tree=['<div class="grow gh0">Phần việc · trạng thái</div>'],chart=['<div class="gaxis">'+axis+'</div>'];
  var nowL=g.axis.extends_to_now?pct(W,g.axis.now):null;
  function chartRow(inner,cls,nid){return '<div class="grow '+(cls||'')+'"'+(nid?' data-node-row="'+esc(nid)+'"':'')+'>'+ticks.map(function(t){return '<i class="ggrid" style="left:'+t.pct.toFixed(3)+'%"></i>'}).join('')+inner+(nowL!==null&&nowL>=0&&nowL<=100?'<span class="nowline" style="left:'+nowL.toFixed(3)+'%"></span>':'')+'</div>'}
  function bars(r){return (r.segments||[]).map(function(sg,i){return segHtml(W,r,sg,i)}).join('')+(r.waits||[]).map(function(w,i){return waitSeg(W,r,w,i)}).join('')+(r.verification||[]).map(function(v,i){return verSeg(W,r,v,i)}).join('')+(r.marks||[]).map(function(m){return markHtml(W,m,r.attempt)}).join('')}
  var pm=(g.plan_marks||[]).map(function(m){return markHtml(W,m,'plan')}).join('');if(pm){tree.push('<div class="grow planrow">Mốc công việc</div>');chart.push(chartRow(pm,'planrow'))}
  var byNode={};rows.forEach(function(r){var nid=r.node||'?';(byNode[nid]||(byNode[nid]=[])).push(r)});
  Object.keys(d.nodes||{}).concat(Object.keys(byNode).filter(function(k){return !(k in (d.nodes||{}))})).forEach(function(nid){var all=byNode[nid]||[],n=(d.nodes||{})[nid]||{},cur=all.filter(function(r){return r.current||r.active}),old=all.filter(function(r){return !(r.current||r.active)}),folded=gFold['n:'+nid]!==false,hist=gFold['h:'+nid]!==false;
    var selected=selStep&&selStep.id==='node:'+nid;
    tree.push('<div class="grow nodehead'+(selected?' selected':'')+'" data-k="grow:n:'+esc(nid)+'"><button type="button" class="tg" data-fold="n:'+esc(nid)+'" aria-label="'+(folded?'Mở các lượt của ':'Thu gọn ')+esc(nodeName(d,nid))+'" aria-expanded="'+(!folded)+'">'+(folded?'▸':'▾')+'</button><button type="button" class="gnselect" title="'+esc(nodeName(d,nid))+'" data-node-select="'+esc(nid)+'" data-k="node:'+esc(nid)+'" aria-pressed="'+!!selected+'"><strong>'+esc(nodeName(d,nid))+'</strong><span>'+esc(gNodeStatus(n))+'</span><small>'+esc(gNodeTime(cur))+(old.length?' · '+old.length+' lượt cũ':'')+'</small></button></div>');
    chart.push(chartRow(folded?cur.map(bars).join(''):'','nodehead',nid));if(folded)return;
    cur.forEach(function(r){tree.push('<div class="grow att" data-k="grow:'+esc(r.attempt)+'"><b>Lượt hiện hành</b> · '+esc(r.status)+'<small>Mã '+esc(r.attempt.slice(4,12))+' · thế hệ '+r.generation+'</small></div>');chart.push(chartRow(bars(r),'att'))});
    if(old.length){tree.push('<div class="grow hist"><button type="button" class="tg" data-fold="h:'+esc(nid)+'" aria-expanded="'+(!hist)+'">'+(hist?'▸':'▾')+' Lịch sử · '+old.length+' lượt cũ</button></div>');chart.push(chartRow('','hist'));
      if(!hist)old.forEach(function(r){tree.push('<div class="grow att old"><b>Lượt cũ</b><small>'+esc(r.attempt.slice(4,12))+' · thế hệ '+r.generation+'</small></div>');chart.push(chartRow(bars(r),'att old'))})}
  });
  h.push('<div class="gscroll" data-k="gscroll"><div class="gbody"><div class="gtree">'+tree.join('')+'</div><div class="gchart" data-w0="'+new Date(W.w0).toISOString()+'" data-w1="'+new Date(W.w1).toISOString()+'">'+chart.join('')+'</div></div></div><p class="gexplain">Chọn tên bước hoặc thanh để xem kết quả và bằng chứng. Mũi tên mở từng lượt; khoảng trống không chứng minh AI đang làm việc.</p></div><div class="gside" id="gside"'+(!selStep?' hidden':'')+'>'+gside(d,g)+'</div></section>');return h.join('')}
function gIsOutput(x){return x.output&&!/(^|\.)receipt$/.test(x.role||'')}
function gOutputs(list,scope,empty){var grouped={};list.forEach(function(x){(grouped[x.key]||(grouped[x.key]=[])).push(x)});var keys=Object.keys(grouped);
  return keys.length?keys.map(function(k,i){var uses=grouped[k],x=uses[0];return '<div class="goutput" data-k="g-output:'+esc(scope)+':'+esc(k)+'"><b>Đầu ra '+(i+1)+'</b>'+openOr(x)+'<details data-k="g-output-source:'+esc(scope)+':'+esc(k)+'"><summary>Nguồn · '+uses.length+' lần ghi nhận</summary>'+uses.map(function(u){return '<div class="small" data-k="evk:'+esc(u.key)+':'+u.seq+'">'+occLine(u)+'</div>'}).join('')+'</details></div>'}).join(''):'<p class="mut" id="evnone">'+empty+'</p>'}
function gside(d,g){if(!selStep)return '<span class="mut">Chọn một thanh hoặc dấu mốc (chuột hoặc Tab + Enter) để xem mốc chính xác, lý do, đầu ra và bằng chứng của bước đó.</span>';
  var P=prov(d);
  function evRows(list,empty){return list.length?list.map(occDiv).join(''):'<span class="mut small" id="evnone">'+(empty||'bước này không nêu bằng chứng')+'</span>'}
  var parts=selStep.id.split(':');
  if(parts[0]==='node'){var nid=parts.slice(1).join(':'),n=(d.nodes||{})[nid]||{},current=(g.rows||[]).filter(function(r){return r.node===nid&&(r.current||r.active)}),keys=current.map(function(r){return r.attempt}),generations=current.map(function(r){return r.generation});
    var evs=(d.evidence_index||[]).filter(function(x){return x.attempt?keys.indexOf(x.attempt)>=0:x.node===nid&&generations.indexOf(x.generation)>=0});
    var actors=((d.work||{}).actors||[]).filter(function(x){return x.role==='executed'&&x.node===nid&&x.attempt&&keys.indexOf(x.attempt)>=0});
    return '<h4>'+esc(nodeName(d,nid))+'</h4><p>'+esc(gNodeStatus(n))+'</p><p>'+esc(gNodeTime(current))+'</p><p><b>Đã thực hiện:</b> '+(actors.length?actors.map(function(a){return esc(a.actor||a.provider||'chưa rõ')+(a.model?' · '+esc(a.model):'')}).join('; '):'chưa có định danh có nguồn')+'</p><p><b>Đầu ra hiện hành</b></p>'+gOutputs(evs.filter(gIsOutput),'node:'+nid,'Chưa có đầu ra được ghi nhận cho lượt hiện hành.')+'<details data-k="g-node-source:'+esc(nid)+'"><summary>Nguồn và lượt thực hiện</summary>'+current.map(function(r){return '<p>'+esc(r.attempt)+' · thế hệ '+r.generation+' · '+esc(r.launched_at||'chưa xác định')+' → '+esc(r.settled_at||'chưa xác định')+'</p>'}).join('')+evRows(evs.filter(function(x){return !gIsOutput(x)}))+'</details>'}

  if(parts[0]==='mk'){var seq=parseInt(parts[1],10),m=null;(g.plan_marks||[]).concat.apply([],(g.rows||[]).map(function(r){return r.marks})).forEach(function(x){if(x.seq===seq)m=x});if(!m)return '<span class="mut">dấu mốc không còn trong khoảng đang xem</span>';
    var ev=(d.timeline||[]).find(function(e){return e.seq===seq}),ex=P.bySeq[seq]||[];       // exactly this event's occurrences (full history, not the loaded log)
    return '<h4>◆ '+esc(m.label)+'</h4><dl><dt>thời điểm</dt><dd>'+when(m.at)+'<br><code>'+esc(m.at)+'</code></dd><dt>sự kiện</dt><dd><code>#'+seq+' '+esc(m.kind)+'</code></dd>'+(ev?'<dt>nội dung</dt><dd>'+esc(ev.summary)+'</dd>':'<dt>nội dung</dt><dd class="mut">sự kiện cũ hơn phần nhật ký đang tải; bằng chứng bên dưới lấy từ toàn bộ lịch sử</dd>')+'</dl><div class="small"><b>Bằng chứng</b></div>'+evRows(ex)}
  var r=(g.rows||[]).find(function(x){return x.attempt===parts[1]});if(!r)return '<span class="mut">lượt không còn trong dữ liệu</span>';
  var which=parts[0],i=parseInt(parts[2],10),sg=which==='seg'?r.segments[i]:which==='wait'?r.waits[i]:which==='ver'?r.verification[i]:null;
  var inh=r.inherits||[];
  var ex=(d.evidence_index||[]).filter(function(x){if(x.attempt)return x.attempt===r.attempt;return x.node===r.node&&x.generation===r.generation});   // P2-B/R1: the occurrences of this attempt (or of its node in ITS generation); a key it also inherits stays listed: the roles coexist
  var node=(d.nodes||{})[r.node]||{},attemptStatus=r.current?gNodeStatus(node):r.active?'Đang thực hiện':'Lượt trước · '+({settled:'Đã kết thúc',failed:'Không đạt',cancelled:'Đã dừng'}[r.status]||'Trạng thái chưa xác định');
  var h='<h4>'+esc(nodeName(d,r.node))+'</h4><p>'+esc(attemptStatus)+'</p><p><b>Thực thi:</b> '+gDuration(r.execution_seconds)+'</p>';
  var outs=ex.filter(gIsOutput),rest=ex.filter(function(x){return !gIsOutput(x)});
  h+='<p><b>Đầu ra của lượt này</b></p>'+gOutputs(outs,r.attempt,r.active?'Chưa có đầu ra (đang chạy).':'Chưa có đầu ra được ghi nhận.');
  h+='<details data-k="g-attempt-source:'+esc(r.attempt)+'"><summary>Chi tiết lượt và bằng chứng</summary><p>Mã '+esc(r.attempt)+' · thế hệ '+r.generation+' · '+esc(r.status)+(r.current?' · hiện hành':r.active?'':' · lượt cũ')+'</p>';
  if(sg)h+='<div class="small"><b>'+esc(which==='seg'?segWord(sg.kind):which==='wait'?'chờ'+(sg.reason?': '+esc(sg.reason):''):'Từ đầu ra đến kết quả kiểm ('+esc(sg.result)+'), có thể gồm chờ')+'</b> '+when(sg.from)+' → '+(which==='seg'&&sg.kind==='to_now'?'hiện tại (chưa xác nhận)':when(sg.to||sg.until))+(which==='seg'&&sg.kind!=='to_now'?' · '+gDuration((tms(sg.to)-tms(sg.from))/1000):'')+'</div>';
  h+='<dl><dt>đặt chỗ</dt><dd>'+when(r.reserved_at)+'</dd><dt>bắt đầu chạy</dt><dd>'+(r.launched_at?when(r.launched_at):'chưa xác định')+'</dd><dt>kết thúc</dt><dd>'+(r.settled_at?when(r.settled_at):r.active?'đang chạy · mốc dữ liệu mới nhất '+when(r.latest_mark_at):'chưa xác định')+'</dd><dt>thực thi</dt><dd>'+gDuration(r.execution_seconds)+'</dd><dt>chờ</dt><dd>'+(r.waits.length?r.waits.map(function(w){return esc(w.reason||'')+' '+when(w.from)+' → '+(w.until?when(w.until):'chưa rõ kết thúc')}).join('; '):'không ghi nhận')+'</dd><dt>Đầu ra → kết quả kiểm</dt><dd>'+(r.verification.length?r.verification.map(function(v){return esc(v.result)+' ('+gDuration((tms(v.to)-tms(v.from))/1000)+', có thể gồm chờ)'}).join('; '):'chưa')+'</dd></dl>';
  h+='<details data-k="g-attempt-time:'+esc(r.attempt)+'"><summary>Thời điểm chính xác (ISO, có múi giờ)</summary><p>Khởi chạy: <code>'+esc(r.launched_at||'chưa xác định')+'</code></p><p>Kết thúc: <code>'+esc(r.settled_at||'chưa xác định')+'</code></p>'+(sg?'<p>Khoảng chọn: <code>'+esc(sg.from)+'</code> → <code>'+esc(sg.to||sg.until||'chưa xác định')+'</code></p>':'')+'</details>';
  if(node.phase==='held'&&r.current)h+='<div class="small" style="color:var(--blk)">bị giữ — lý do (engine): '+esc(node.reason)+'</div>';
  if(node.progress&&r.current)h+='<div class="small">quan sát gần nhất: '+esc(node.progress.status)+' '+when(node.progress.observed_at||node.progress.received_at)+(node.progress.reason?' — '+esc(node.progress.reason):'')+'</div>';
  if(r.marks.length)h+='<div class="small mut">dấu mốc: '+r.marks.map(function(m){return esc(m.label)+' '+clock(m.at)}).join(' · ')+'</div>';
  if(rest.length)h+='<div class="small" style="margin-top:4px"><b>Bằng chứng khác của lượt này</b></div>'+evRows(rest);
  if(inh.length)h+='<div class="small" style="margin-top:4px" id="inherit"><b>Kế thừa</b> <span class="mut">(hợp lệ, từ lượt trước)</span></div>'+inh.map(function(x){var o=x.source_occurrence;return '<div class="small" data-k="inh:'+esc(x.key||x.kind)+'">'+esc(x.label)+(typeof x.from_generation==='number'?' từ thế hệ '+x.from_generation:'')+(x.from_attempt?' (lượt '+esc(String(x.from_attempt).slice(4,12))+')':'')+' · nguồn <code>'+esc(x.source)+'</code>'
    +(o?' · có từ <code>#'+o.seq+' '+esc(o.kind)+'</code> <span class="mut">('+esc(o.role||'')+(typeof o.generation==='number'?', thế hệ '+o.generation:'')+(o.attempt?', lượt '+esc(String(o.attempt).slice(4,12)):'')+', '+(o.at?when(o.at):'thời điểm chưa rõ')+')</span>':(x.key&&x.source_note?' · <span class="mut">'+esc(x.source_note)+'</span>':''))
    +(x.key?openOr(x):'')+'</div>'}).join('');
  return h+'</details>'}
function repaintGantt(){var d=mine();if(!d)return;var s=snapshot();var el=document.querySelector('#detail .gantt');if(el){var t=document.createElement('div');t.innerHTML=gantt(d);el.replaceWith(t.firstChild)}restore(s)}
function snapshot(){var open={};document.querySelectorAll('#detail details[data-k]').forEach(function(x){open[x.getAttribute('data-k')]=x.open});
  var a=document.activeElement,foc=a&&a.closest&&a.closest('[data-k]'),inner=null,copy=null;
  if(a&&foc){if(a.tagName==='SUMMARY')inner='summary';else if(a.classList.contains('copy')){inner='copy';copy=a.getAttribute('data-copy')}else if(a.classList.contains('ev-open'))inner='ev-open:'+a.getAttribute('data-key');else if(a.id==='dretry')inner='dretry';else if(a.tagName==='A')inner='a'}
  var gs=document.querySelector('#detail .gscroll');
  return {open:open,focus:foc?foc.getAttribute('data-k'):null,inner:inner,copy:copy,pane:$('#detailpane').scrollTop,win:window.scrollY,gs:gs?gs.scrollLeft:0}}
function restore(s){if(!s)return;Object.keys(s.open).forEach(function(k){var x=document.querySelector('#detail details[data-k="'+k.replace(/"/g,'\\"')+'"]');if(x){if(s.open[k]&&!x.open)x.redrawn=true;x.open=s.open[k]}});   // DOT4: a row the redraw opens again fires `toggle` too: marked, it is not the reader asking
  if(s.focus){var f=document.querySelector('[data-k="'+s.focus.replace(/"/g,'\\"')+'"]');if(f){var t=null;
    // the element the reader was on comes first; a <details> container only decides when nothing more precise was focused (dev8 P3: summary won over the copy button)
    if(s.inner==='copy')t=Array.prototype.find.call(f.querySelectorAll('button.copy'),function(b){return b.getAttribute('data-copy')===s.copy})||null;   // the very command, never another option's button; gone (binding lost, revision changed): the card heading below
    else if(s.inner&&s.inner.indexOf('ev-open:')===0)t=f.querySelector('.ev-open[data-key="'+s.inner.slice(8)+'"]');else if(s.inner==='dretry')t=f.querySelector('#dretry');else if(s.inner==='a')t=f.querySelector('a');
    if(!t&&(s.inner==='summary'||s.inner==='copy'||f.tagName==='DETAILS'))t=f.querySelector('summary');
    (t||f).focus({preventScroll:true})}
    else if(s.focus==='dstatus'||s.focus.indexOf('need:')===0){var tt=$('#dtitle');if(tt)tt.focus({preventScroll:true})}}   // P2: the status line is gone (the detail loaded) / the need card itself is gone (answered, new revision): the reader lands on the task heading, not at the top of the page
  var gs=document.querySelector('#detail .gscroll');if(gs&&s.gs)gs.scrollLeft=s.gs;
  $('#detailpane').scrollTop=s.pane;if(Math.abs(window.scrollY-s.win)>2)window.scrollTo(0,s.win)}
function paint(d,sel,why){var s=snapshot();detailData=d;detailFor={plan:sel.plan,project:sel.project,so:sel.so,job:sel.job,review:sel.review};renderDetail(d);restore(s);if(why==='select')afterSelect()}
var listY=0,listReturnY=0;
function reserveListScroll(y){
  // A filtered response can shorten the chips and footer while the detail is open.
  // Keep just enough scroll range for the return position, then give it up as the reader scrolls up.
  y=Math.max(0,y);
  if(y===listReturnY)return;
  listReturnY=y;
  if(y)document.body.style.setProperty('--list-return-height','calc(100vh + '+y+'px)');
  else document.body.style.removeProperty('--list-return-height');
}
window.addEventListener('scroll',function(){if(!selected&&window.scrollY<listReturnY)reserveListScroll(window.scrollY)},{passive:true});
function afterSelect(){setView();window.scrollTo(0,0);
  if(selected&&selected.focusDetail){selected.focusDetail=false;var t=$('#dtitle');if(t)t.focus({preventScroll:true})}}
function restNote(){return detailTimeouts>=DETAIL_TRIES?'trang đã thử '+DETAIL_TRIES+' lần liền, mỗi lần chờ '+DETAIL_TIMEOUT/1000+' s, và ngừng tự thử: <button type="button" id="dretry">Thử lại</button>'
  :'trang tự thử lại'+(detailTimeouts?' (lần '+(detailTimeouts+1)+'/'+DETAIL_TRIES+', mỗi lần chờ tối đa '+DETAIL_TIMEOUT/1000+' s)':' sau mỗi lần làm mới danh sách (mỗi '+(INTERVAL/1000)+' s khi kết nối tốt)')}   // P2: what happens next, said with the failure
function reading(){return detailInflight&&selected&&sameSel(detailInflight.sel,selected)?detailInflight:null}   // the read in flight for the selected task, if any
function noteHtml(){var r=reading();return r?'đang thử lại… (đã chờ <span data-live="0" data-live-at="'+r.since+'">'+hms((Date.now()-r.since)/1000)+'</span>, tối đa '+DETAIL_TIMEOUT/1000+' s)':restNote()}
function refreshNote(){var n=$('#dnote');if(n){var a=document.activeElement,inside=!!(a&&n.contains(a)),h=noteHtml();n.innerHTML=n.getAttribute('data-cap')?cap(h):h;if(inside){var ds=$('#dstatus');if(ds)ds.focus({preventScroll:true})}}dind()}   // a read started or the series was reset: the status line says so (focus stays in the status line)
function cap(s){s=String(s);return s.charAt(0).toUpperCase()+s.slice(1)}
function loadDetail(why){if(!selected)return;
  if(detailInflight&&sameSel(detailInflight.sel,selected))return;   // P2 (Codex, dev12): one read at a time for the selected task: a poll (or the same task selected again) waits for the read in flight instead of replacing it. Replacing a read slower than 20 s threw its answer away on every poll and left "đang tải" for ever; the read ends by itself: its answer, its failure or DETAIL_TIMEOUT
  if(why==='poll'&&detailTimeouts>=DETAIL_TRIES)return;             // DETAIL_TRIES reads in a row without an answer: no more automatic reads; the reader's "Thử lại", another selection or a reconnection starts again
  if(detailInflight){clearTimeout(detailInflight.timer);detailInflight.ctl.abort()}   // the read of a task no longer selected is cancelled; its answer or failure never touches the page (token + selection below)
  var token=++detailToken,sel={plan:selected.plan,project:selected.project,so:selected.so,job:selected.job,review:selected.review},ctl=new AbortController(),me={token:token,sel:sel,since:Date.now(),ctl:ctl,late:false};
  me.timer=setTimeout(function(){me.late=true;ctl.abort()},DETAIL_TIMEOUT);detailInflight=me;if(detailError)refreshNote();
  function current(){return token===detailToken&&sameSel(sel,selected)}
  function settle(){clearTimeout(me.timer);if(detailInflight&&detailInflight.token===token)detailInflight=null}      // a reply OR a failure of a superseded request / a task no longer selected never touches the page
  var api=(sel.job?'/api/activity?task_id=':sel.review?'/api/reviews?plan=':'/api/task?plan=')+encodeURIComponent(sel.plan)+(sel.project?'&project_id='+encodeURIComponent(sel.project):'')+soq(sel)+(sel.job||sel.review?'':'&timeline=300');
  fetch(api,{cache:'no-store',signal:ctl.signal})
  .then(function(r){return r.text().then(function(t){var j=null;try{j=JSON.parse(t)}catch(e){}return {ok:r.ok,status:r.status,j:j}})})
  .then(function(x){settle();if(!current())return;
      if(!x.ok||!x.j||typeof x.j!=='object')return detailFailed(sel,'HTTP '+x.status+(x.j&&x.j.error?': '+x.j.error:x.ok?': trả lời không đọc được':''));
      if(sel.job&&(x.j.task_id!==sel.plan||x.j.project_id!==sel.project||!Array.isArray(x.j.items)))return detailFailed(sel,'dữ liệu không khớp công việc đã chọn');
      if(sel.review&&!Array.isArray(x.j.reviews))return detailFailed(sel,'dữ liệu không khớp công việc đã chọn');
      var prev=mine(),prevFor=detailFor,prevOk=detailOkAt,prevSeq=detailSeq,prevErr=detailError,prevNotes=staleNotes.slice(),prevKnown=Object.assign({},knownNeeds),prevCopied=copied;
      try{detailLoaded(sel,x.j,why);detailTimeouts=0;detailRevived=false}catch(e){if(!current())return;                 // only an answer the page shows ends a timeout series; a reply the page cannot show: the error path with everything as it was before it, never 'đang tải' forever
        detailData=prev;detailFor=prev?prevFor:null;detailOkAt=prevOk;detailSeq=prevSeq;detailError=prevErr;staleNotes=prevNotes;knownNeeds=prevKnown;copied=prevCopied;
        detailFailed(sel,'không hiển thị được chi tiết: '+String(e&&e.message||e).slice(0,160))}},
    function(){settle();if(!current())return;
      if(me.late){detailTimeouts++;return detailFailed(sel,'quá '+DETAIL_TIMEOUT/1000+' s không có trả lời')}    // P2: the wait ends with a clear reason; after DETAIL_TRIES of these the page stops (restNote)
      detailFailed(sel,'mất kết nối khi tải chi tiết')})}     // a quick failure neither counts nor ends a timeout series (alternating hang/error stops too)
function detailLoaded(sel,j,why){var had=mine(),wasErr=!!detailError,seq=j.source&&j.source.last_seq;detailError=null;detailOkAt=Date.now();
  if(sel.job){var sig=JSON.stringify([j.title,j.execution,j.checkpoint,j.verification,j.acceptance,j.truncated,j.handoff,j.items]);
    if(!had||wasErr||detailSeq!==sig){detailSeq=sig;paint(j,sel,had?why:'select')}dind();return}
  if(sel.review){var rsig=JSON.stringify(j.reviews);if(!had||wasErr||detailSeq!==rsig){detailSeq=rsig;paint(j,sel,had?why:'select')}dind();return}
  if(had&&!wasErr&&why!=='select'&&why!=='force'&&seq===detailSeq&&had.selector===j.selector&&had.project_id===j.project_id&&needsSig(had)===needsSig(j)){detailData=j;if(j.gantt&&j.gantt.axis&&(j.gantt.axis.extends_to_now||$('#gstale')))repaintGantt();dind();return}   // nothing moved in the ledger: keep what the reader is looking at; only the server clock parts of the timeline move (P2-A)
  detailSeq=seq;paint(j,sel,had||why==='deep'||why==='poll'?why:'select');dind()}      // recovery from a stale state re-renders once (warning and template marks go; snapshot/restore keep the reader's place)
function detailFailed(sel,msg){var now=Date.now(),note=restNote(),changed=!detailError||detailError.message!==msg||detailError.note!==note,d=mine(),s;   // a new retry state (try 2/3, stopped) is shown too
  detailError={since:detailError?detailError.since:now,last:now,message:msg,note:note};
  if(d){if(changed){s=snapshot();renderDetail(d);restore(s)}else{var l=$('#dlast');if(l)l.textContent=clockMs(now)}}     // the task already shown: its data stays, marked stale
  else if(headOf(sel)){s=snapshot();renderDetail(headOf(sel));restore(s)}     // the head stays; the failure is said above the tiles
  else if(changed||!$('#dstatus')||$('#dstatus').getAttribute('data-state')!=='error'){s=snapshot();pendingPane(sel);restore(s)}   // never loaded: its own heading + the error, nothing else
  else{var l2=$('#dlast');if(l2)l2.textContent=clockMs(now)}
  dind()}
function select(sel,opts){opts=opts||{};
  if(Number.isFinite(opts.listY))listY=opts.listY;
  else if(sel&&!selected)listY=window.scrollY;
  // Save the list entry before pushing its detail. Each visit can be scrolled to a different row.
  if(sel&&!selected&&!opts.silent)history.replaceState(Object.assign({},history.state,{listY:listY}),'');
  if(!sel){reserveListScroll(listY);if(detailInflight){clearTimeout(detailInflight.timer);detailInflight.ctl.abort();detailInflight=null}   // closing cancels the read: selecting the task again starts a fresh one (never a nearly expired one)
    if(headBusy){headBusy.ctl.abort();headBusy=null}headToken++;   // the light read too: its late reply never paints the task opened again
    var was=selected;if(selected){lastViewed=selected}selected=null;selEv=null;evState={};copied=null;detailData=null;detailFor=null;detailError=null;detailOkAt=null;detailSeq=null;detailTimeouts=0;detailRevived=false;headData=null;headFor=null;headSig=null;deepWanted=false;$('#detail').innerHTML='<div id="nodetail" class="pick">Chọn một việc trong danh sách.</div>';setView();render(true);dind();
    var row0=was&&document.querySelector('[data-k="task:'+String(was.project).replace(/"/g,'\\"')+':'+String(was.plan).replace(/"/g,'\\"')+(was.so?':'+String(was.so).replace(/"/g,'\\"'):'')+'"]');if(row0)row0.focus({preventScroll:true});   // UI58 MC: every way back (button, Escape, browser back) lands on the row that was opened, filter and scroll kept
    window.scrollTo(0,listY);
    if(!opts.silent&&location.search){var filters=new URLSearchParams();if($('#kind').value)filters.set('stage',$('#kind').value);if($('#proj').value)filters.set('project',$('#proj').value);
      history.pushState({listY:listY},'',location.pathname+(filters.size?'?'+filters:''))}return}
  var other=!sameSel(selected,sel);if(other){workTab='overview';handoffView='feed'}detailTimeouts=0;detailRevived=false;headFails=0;      // a click on a task (the same one too) is the reader asking again: a new series of tries
  if(other){selEv=null;evState={};copied=null;detailSeq=null;selStep=null;gRange='current';gPinnedWindow=null;gFold={};staleNotes=[];knownNeeds={};detailData=null;detailFor=null;detailError=null;detailOkAt=null;detailTimeouts=0;headData=null;headFor=null;headSig=null;deepWanted=false;$('#detail').innerHTML=''}
  selected={plan:sel.plan,project:sel.project||'',so:sel.so||'',focusDetail:!!opts.focusDetail};if(sel.job){selected.job=true;deepWanted=true}if(sel.review){selected.review=String(sel.review);deepWanted=true}setView();render(true);
  if(!mine()){if(headOf(selected))paintHead(true);else{pendingPane(selected);afterSelect()}if(!selected.job&&!selected.review)loadHead(selected)}dind();   // UIMOCK D4: the tiles at once (list row) or after the light read     // another task: its heading + "đang tải" at once, never the previous task's content
  if(!opts.silent&&location.search!==urlOf(selected))history.pushState({plan:selected.plan,project:selected.project,so:selected.so,listY:listY},'',urlOf(selected));
  if(deepWanted)loadDetail('select')}
function fetchList(done){var gen=listGen,ctl=new AbortController(),late=false,tm=setTimeout(function(){late=true;ctl.abort()},OVERVIEW_TIMEOUT);   // P2 (found with it): an overview read that never answers no longer freezes the page under a green badge
  fetch('/api/overview?'+listQuery(),{cache:'no-store',signal:ctl.signal}).then(function(r){return r.json()}).then(function(j){
    if(gen!==listGen)return;                                   // OBS-2C: the answer of a list the reader has since changed (filter, "Xem thêm") is not shown
    if(j.error&&!j.source){j.source={status:'lỗi',detail:j.error,ledger:''};j.projects=last?last.projects:[];j.untracked=last?last.untracked:{};j.list=last?last.list:null}
    else if(j.list){listFloor=j.list.complete?0:j.list.floor;listMore=0}
    last=j;lastOk=Date.now();if(lostSince&&detailTimeouts&&!detailRevived){detailTimeouts=0;detailRevived=true}lostSince=null;var s=j.source||{};    // reconnected: the detail of the selection is read again (a new, bounded series of tries), once until an answer or the reader's own click: a connection that keeps dropping does not put the button off for ever
    if(s.status!=='ok'){conn('src','NGUỒN '+(s.status||'?')+': '+(s.detail||''))}else{conn('ok','kết nối OK · dữ liệu lúc '+new Date(j.generated_at).toLocaleTimeString()+' · seq '+s.last_seq+' · đọc '+(j.server&&j.server.read_ms)+' ms')}
    $('#src').textContent='Sổ: '+(s.ledger||'')+' · poll '+(INTERVAL/1000)+' s · wheel '+(j.server&&j.server.version||'?');render();if(selected){if(deepWanted||mine())loadDetail('poll');else if(headOf(selected)){if(!taskOf(selected)||headOf(selected)===headData)loadHead(selected);else{if(JSON.stringify(headOf(selected))!==headSig)paintHead(false);if(headFails&&headFails<DETAIL_TRIES)loadHead(selected)}}}
  }).catch(function(e){if(gen!==listGen)return;if(!last)$('#empty').textContent='Chưa đọc được sổ: mất kết nối với server theo dõi; trang tự thử lại.';if(!lostSince){lostSince=new Date();repaintGantt()}conn('bad','MẤT KẾT NỐI với server theo dõi từ '+lostSince.toLocaleTimeString()+(late?' (không trả lời trong '+OVERVIEW_TIMEOUT/60000+' phút)':'')+(lastOk?' — đang hiện dữ liệu cũ lúc '+new Date(lastOk).toLocaleTimeString():' — chưa có dữ liệu')+'; worker không bị ảnh hưởng; trang tự thử lại')})
  .then(function(){clearTimeout(tm);if(done)done()})}
var pollTimer=null,polling=false;
function poll(){clearTimeout(pollTimer);if(polling||document.hidden)return;polling=true;fetchList(function(){polling=false;pollTimer=setTimeout(poll,INTERVAL)})}   // TRANGNHE: a hidden tab asks for no data; one chain of polls
document.addEventListener('visibilitychange',function(){if(document.hidden)return;if(last&&last.generated_at)conn('src','số lúc '+new Date(last.generated_at).toLocaleTimeString()+', đang đọc lại');poll();if(typeof stLoad==='function'&&selected&&stSelKey())stLoad(true)});
setInterval(function(){if(document.hidden)fetch('/api/health',{cache:'no-store'}).catch(function(){})},600000);   // keeps a server with an idle limit; reads no ledger
function copyText(text,k){var c=copied={k:k,text:text,ok:false};var sel0=selected;     // c: this copy's own record (copied is reset when the selection changes)
  function current(){return copied===c&&sameSel(selected,sel0)&&copiedStillValid(c,viewData())}   // dev9 P2 (Codex): only the attempt the page still holds acts on its result. A newer copy, another task (even after coming back), a lost binding or a new revision/command in the CURRENT data makes it stale: its late result starts no fallback write and changes nothing (a clipboard call already sent to the browser cannot be taken back)
  function done(){var d=viewData();if(!d||!sameSel(selected,sel0))return;var s=snapshot();renderDetail(d);restore(s)}   // dev8 P3: the reader's place when the result lands (focus, sections, scroll), not at the click: a late result never pulls them back
  if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(text).then(function(){if(!current())return;c.ok=true;done()},function(){if(!current())return;c.ok=fallback();done()})}else{c.ok=fallback();done()}
  function fallback(){var was=document.activeElement,ta=document.createElement('textarea'),ok=false;ta.value=text;ta.setAttribute('readonly','');ta.style.position='fixed';ta.style.left='-1000px';document.body.appendChild(ta);ta.select();try{ok=document.execCommand('copy')===true}catch(e){ok=false}document.body.removeChild(ta);if(was&&was.focus)was.focus({preventScroll:true});return ok}}
function openEvidence(key,btn){var d0=mine(),sel0=selected;if(!d0)return;if(evState[key]){delete evState[key];var s=snapshot();renderDetail(d0);restore(s);return}
  function show(text){var d=mine();if(!d||!sameSel(selected,sel0))return;evState[key]={text:text};var s=snapshot();renderDetail(d);restore(s)}   // a late blob of a task no longer selected is dropped
  btn.textContent='đang tải…';fetch(evHref(key).replace('&format=text',''),{cache:'no-store'}).then(function(r){return r.json().then(function(j){return [r.ok,j]})}).then(function(x){
    show(x[0]?x[1].text:'không mở được: '+(x[1].error||''))}).catch(function(){show('không mở được (mất kết nối)')})}
document.addEventListener('click',function(ev){var t=ev.target;
  if(t.closest&&t.closest('.qa-jump')){
    if(handoffView!=='feed')document.querySelector('[data-handoff-view="feed"]').click();
    var replies=document.querySelectorAll('[data-chain-kind="qa"]'),reply=replies[replies.length-1];
    if(reply){var evidence=reply.querySelector('details[data-part="message"],details');if(evidence){evidence.open=true;evidence.querySelector('summary').focus()}reply.scrollIntoView({block:'center'})}
    return}
  var hv=t.closest&&t.closest('[data-handoff-view]');if(hv){handoffView=hv.dataset.handoffView;
    document.querySelectorAll('#task-activity [data-handoff-view]').forEach(function(b){var on=b.dataset.handoffView===handoffView;b.setAttribute('aria-pressed',String(on));document.getElementById(b.getAttribute('aria-controls')).hidden=!on});return}
  var job=t.closest&&t.closest('[data-activity-job]');if(job){if(ev.ctrlKey||ev.metaKey||ev.shiftKey||ev.altKey)return;ev.preventDefault();select({plan:job.dataset.activityJob,project:job.dataset.project,so:job.dataset.ledger,job:true},{focusDetail:true});return}
  if(t.id==='dretry'){detailTimeouts=0;detailRevived=false;loadDetail('retry');return}   // P2: the reader starts a new, bounded series of tries (the status line then says "đang thử lại…" and keeps the focus)
  var li=t.closest&&t.closest('li.task');if(li){select({plan:li.dataset.plan,project:li.dataset.project,so:li.dataset.ledger});return}
  if(t.id==='back'||t.id==='close'){select(null);return}
  if(t.classList&&t.classList.contains('copy')){var ck=t.closest('.need').getAttribute('data-k'),ct=t.getAttribute('data-copy'),cd=viewData();
    if(!cd||!copiedStillValid({k:ck,text:ct},cd)){if(cd){var cs=snapshot();renderDetail(cd);restore(cs)}return}   // R7-1: a card painted before the data changed never copies a command the latest data no longer offers
    copyText(ct,ck);return}
  var fc=t.closest&&t.closest('[data-fchip]');if(fc){$('#kind').value=fc.getAttribute('data-fchip');relist();return}   // UIMOCK D5: a chip (or a part of the bar) filters the list
  var lm=t.closest&&t.closest('[data-list-mode]');if(lm){setMode(lm.getAttribute('data-list-mode'));lm.focus({preventScroll:true});return}
  if(t.id==='fclear'){$('#kind').value='';$('#proj').value='';$('#q').value='';$('#origin').value='';$('#since').value='';$('#until').value='';relist();var qq=$('#q');if(qq)qq.focus({preventScroll:true});return}
  if(t.id==='more'){loadMore();return}
  var dp=t.closest&&t.closest('[data-deep]');if(dp){openDeep(dp.getAttribute('data-deep'));return}     // UI58 MC: a tile opens the matching "Xem sâu" section
  var nj=t.closest&&t.closest('[data-need-jump]');if(nj){var nel=document.querySelector('#detail details.need[data-k="'+nj.getAttribute('data-need-jump').replace(/"/g,'\\"')+'"]');if(nel){nel.open=true;nel.scrollIntoView({block:'start'});var ns0=nel.querySelector('summary');if(ns0)ns0.focus({preventScroll:true})}return}
  var wt=t.closest&&t.closest('[data-work-tab]');if(wt){openDeep(({solution:'scope',overview:'scope',changes:'plan',results:'loop',progress:'waits'})[wt.getAttribute('data-work-tab')]||'tech');return}   // the tabs became rows of "Xem sâu"
  if(t.classList&&t.classList.contains('stale-hide')){var key=t.getAttribute('data-key');staleNotes=staleNotes.filter(function(x){return x.key!==key});var d0=viewData();if(d0){var s0=snapshot();renderDetail(d0);restore(s0)}return}
  if(t.classList&&t.classList.contains('tg')){var fk=t.getAttribute('data-fold');if(fk.indexOf('h:')===0){gFold[fk]=gFold[fk]===false?true:false;if(gFold[fk]===false&&gRange==='current'){gRange='all';gPinnedWindow=null;var hd=mine();if(hd){gPinnedWindow=gWindow(hd.gantt);if(gPinnedWindow)gPinnedWindow.range='all'}}}else gFold[fk]=gFold[fk]===false?true:false;repaintGantt();var b=document.querySelector('[data-fold="'+fk+'"]');if(b)b.focus({preventScroll:true});return}
  if(t.id==='gfit'){gPinnedWindow=null;gRange='current';gFold={};repaintGantt();var fit=$('#gfit');if(fit)fit.focus({preventScroll:true});return}
  var ns=t.closest&&t.closest('[data-node-select]');if(ns){var nk='node:'+ns.getAttribute('data-node-select');selStep=selStep&&selStep.id===nk?null:{id:nk};repaintGantt();var nb=document.querySelector('[data-k="'+nk.replace(/"/g,'\\"')+'"]');if(nb)nb.focus({preventScroll:true});return}
  var step=t.closest&&t.closest('.seg,.mk');if(step){var sid=step.getAttribute('data-k');selStep=(selStep&&selStep.id===sid)?null:{id:sid};repaintGantt();var again3=document.querySelector('[data-k="'+sid+'"]');if(again3)again3.focus({preventScroll:true});return}
  if(t.classList&&t.classList.contains('ev-open')){openEvidence(t.getAttribute('data-key'),t);return}
  var e=t.closest&&t.closest('ol.ev > li');if(e&&!(t.closest('.evbox'))){var seq=parseInt(e.dataset.seq,10),d1=mine();if(!d1)return;selEv=(selEv===seq)?null:seq;var s=snapshot();renderDetail(d1);restore(s);var again2=document.querySelector('[data-k="ev:'+seq+'"]');if(again2)again2.focus({preventScroll:true})}
});
document.addEventListener('keydown',function(ev){var t=ev.target;
  if(t.classList&&t.classList.contains('task')){var items=Array.prototype.slice.call(document.querySelectorAll('li.task')),i=items.indexOf(t);
    if(ev.key==='Enter'||ev.key===' '){ev.preventDefault();select({plan:t.dataset.plan,project:t.dataset.project,so:t.dataset.ledger},{focusDetail:true})}
    else if(ev.key==='ArrowDown'&&items[i+1]){ev.preventDefault();items[i+1].focus()}else if(ev.key==='ArrowUp'&&items[i-1]){ev.preventDefault();items[i-1].focus()}
    else if(ev.key==='Home'&&items.length){ev.preventDefault();items[0].focus()}else if(ev.key==='End'&&items.length){ev.preventDefault();items[items.length-1].focus()}return}
  if(t.closest&&t.closest('ol.ev > li')&&(ev.key==='Enter'||ev.key===' ')&&!(t.tagName==='BUTTON'||t.tagName==='A')){ev.preventDefault();t.closest('ol.ev > li').click();return}
  if(t.classList&&(t.classList.contains('seg')||t.classList.contains('mk'))&&(ev.key==='Enter'||ev.key===' ')){ev.preventDefault();t.click();return}
  if(ev.key==='Escape'&&selected&&!(t.closest&&t.closest('input,select,textarea'))){ev.preventDefault();select(null)}
});
document.addEventListener('change',function(ev){if(ev.target&&ev.target.id==='grange'){gRange=ev.target.value;gPinnedWindow=null;var gd=mine();if(gRange==='all'&&gd){(gd.gantt.rows||[]).forEach(function(r){gFold['n:'+r.node]=false;gFold['h:'+r.node]=false});gPinnedWindow=gWindow(gd.gantt);if(gPinnedWindow)gPinnedWindow.range=gRange}repaintGantt()}});
document.addEventListener('toggle',function(ev){if(ev.target&&ev.target.classList&&ev.target.classList.contains('need'))needs_open_sync();
  if(ev.target&&ev.target.classList&&ev.target.classList.contains('deep-d')){var redrawn=ev.target.redrawn;ev.target.redrawn=false;if(ev.target.open&&!redrawn&&!mine())wantDeep()}},true);   // UIMOCK D4: opening a row of "Xem sâu" reads the task in full
$('#sort').addEventListener('change',function(){render(true)});
$('#q').addEventListener('input',function(){render(true);clearTimeout(qTimer);qTimer=setTimeout(relist,350)});$('#kind').addEventListener('change',relist);   // OBS-2C: the loaded rows are filtered at once, the ledger is searched after a short pause
['#origin','#tfield','#since','#until'].forEach(function(s){$(s).addEventListener('change',relist)});
$('#proj').addEventListener('change',function(){var v=$('#proj').value;if(selected&&v&&selected.project){var t=tasks().filter(function(x){return x.project===v&&x.project_id===selected.project});if(!t.length){select(null);$('#detail').innerHTML='<div id="nodetail">Đã đổi sang project '+esc(short(v))+': chọn một task của project này.</div>'}}relist()});
try{if('scrollRestoration' in history)history.scrollRestoration='manual'}catch(e){}   // UI58 MC: the page puts the list back where the reader left it (listY); the browser's own restore would move it to the top on "back"
function selectionFromQuery(q){var job=q.get('task_id'),plan=q.get('plan'),project=q.get('project_id')||'';
  if(job&&project)return {job:true,plan:job,project:project,so:q.get('so')||''};if(!plan)return null;
  var sel={plan:plan,project:project,so:q.get('so')||''};if(q.get('soat'))sel.review=q.get('soat');return sel}
window.addEventListener('popstate',function(ev){var qs=new URLSearchParams(location.search),opts={silent:true,listY:ev.state&&ev.state.listY};
  select(selectionFromQuery(qs),opts)});
window.gopRender=function(){render(true)};
window.matchMedia('(max-width:899px)').addEventListener('change',setView);
if(!window.matchMedia('(max-width:760px)').matches)$('#filters').open=true;   // desktop: the filters are open; phone: folded, the active ones are listed under the search
setInterval(tick,1000);
if(typeof document!=='undefined'&&document.getElementById&&document.documentElement)shellInit();
var qs=new URLSearchParams(location.search);
if(qs.has('project')){var project=qs.get('project');$('#proj').add(new Option(short(project),project,true,true))}
if(qs.has('stage'))$('#kind').value=qs.get('stage');
if(selectionFromQuery(qs))select(selectionFromQuery(qs),{silent:true,listY:history.state&&history.state.listY});
poll();
window.__track={state:function(){return {selected:selected,detailSeq:detailSeq,selEv:selEv,evOpen:Object.keys(evState),copied:copied,lastOk:lastOk,lost:!!lostSince,selStep:selStep,gRange:gRange,stale:staleNotes.map(function(x){return x.id}),axisNow:mine()&&mine().gantt&&mine().gantt.axis?mine().gantt.axis.now:null,
  detailFor:mine()?{plan:detailFor.plan,project:detailFor.project}:null,detailState:detailState(),detailError:detailError?{since:iso(detailError.since),last:iso(detailError.last),message:detailError.message}:null,detailOkAt:iso(detailOkAt),
  detailTimeouts:detailTimeouts,detailInflight:detailInflight?{plan:detailInflight.sel.plan,since:iso(detailInflight.since)}:null,list:{gen:listGen,floor:listFloor,more:listMore,answer:last&&last.list?{total:last.list.total,shown:last.list.shown,complete:last.list.complete,floor:last.list.floor,filters:last.list.filters}:null}}}};   // read-only inspection for tests; no control
})();
</script></body></html>
'''

# Keep the adapter separately testable; it shares the existing read-only evidence door.
from .tracking_work_web import SCRIPT as _WORK_SCRIPT, STYLE as _WORK_STYLE
from .tracking_story_web import STORY_CSS as _STORY_CSS, STORY_JS as _STORY_JS     # TRANGE3 part 2: the story of the task page
# UIMOCK: the shell every tracking page shares (four destinations with icons, i / ? / theme, the legend), the connection line under "i"
_CONNECTION = ('<h4>Kết nối của trang này</h4><ul><li><span id="conn">đang kết nối…</span></li><li><span class="note small mut"><span class="long">Chỉ đọc: không có nút duyệt, '
               'trả lời, dừng hay tiếp tục task; mở bằng chứng không phải là duyệt. Kết nối "OK" chỉ nói trang đang nhận dữ liệu, không nói việc đã xong. </span>'
               '<span id="src"></span></span></li>'
               '<li><span>Số lấy ngoài sổ (git, phiên, việc nền) có thể trễ một tới hai phút; khi sổ đổi liên tục, mục mới có thể hiện chậm hơn trước tới 15 giây.</span></li></ul>')
_TEMPLATE = PAGE


ASSIGN_HTML = {
    'vi': {'title': 'Phân công', 'start': 'Bộ ban đầu (bạn đã duyệt)', 'changes': 'Các lần đổi (theo thời gian)', 'end': 'Bộ cuối', 'calls': 'Số lần gọi theo vai',
           'none': 'không có', 'before': 'trước', 'after': 'sau', 'unread': '(không đọc được từ luồng)', 'absent': '(chưa có)', 'reason': 'lý do',
           'no_reason': 'không ghi lý do', 'times': 'lần', 'last': 'Lời cuối của lead', 'set': 'Thay đổi so với bộ bạn đã duyệt',
           'added': 'thêm vai', 'edited': 'sửa vai', 'removed': 'bỏ vai', 'guide': 'sửa hướng dẫn', 'model': 'model', 'tools': 'công cụ', 'as_lead': 'như lead',
           'talk': 'Trao đổi công việc', 'talk_lead': 'Điều phối', 'talk_owner': 'Bạn', 'talk_state': 'trạng thái', 'talk_tokens': 'token', 'talk_cut': 'đã cắt bớt',
           'talk_more': 'Xem hết lời', 'talk_error': 'lượt kết thúc có lỗi', 'talk_note': 'Lời của AI ghi nguyên văn, đã che bí mật; lời dài mở hết bằng "Xem hết". Không hiện: suy nghĩ của lead và của các vai, và bước của vai do một vai khác khởi động.',
           'talk_whole': 'Xem hết', 'talk_steps': '{n} bước', 'talk_bg': 'chạy nền'},
    'en': {'title': 'Assignment', 'start': 'Start set (you approved it)', 'changes': 'Changes (in time order)', 'end': 'End set', 'calls': 'Calls per role',
           'none': 'none', 'before': 'before', 'after': 'after', 'unread': '(not readable from the stream)', 'absent': '(none yet)', 'reason': 'reason',
           'no_reason': 'no reason written', 'times': 'calls', 'last': 'The lead\'s last text', 'set': 'Changes against the set you approved',
           'added': 'role added', 'edited': 'role edited', 'removed': 'role removed', 'guide': 'guide edited', 'model': 'model', 'tools': 'tools', 'as_lead': 'as the lead',
           'talk': 'Work exchanges', 'talk_lead': 'Lead', 'talk_owner': 'You', 'talk_state': 'state', 'talk_tokens': 'tokens', 'talk_cut': 'cut short',
           'talk_more': 'Show the whole message', 'talk_error': 'the turn ended with an error', 'talk_note': 'The AI\'s words are recorded as written, secrets masked; a long text opens whole with "See all". Not shown: the thinking of the lead and of the roles, and the steps of a role that another role started.',
           'talk_whole': 'See all', 'talk_steps': '{n} steps', 'talk_bg': 'ran in the background'}}


def assignment_html(done, lang='vi'):
    """PHANCONG (I6): the Phân công block of the task page from one run's summary (sandbox_run.summary): the start set, the changes in time
    order (before/after, reason), the end set, the calls per role and the lead's last text. Every recorded text is HTML-escaped here."""
    from . import assignment, report
    w, e = ASSIGN_HTML[lang], lambda text: html.escape(str(text if text is not None else ''), quote=True)

    def roles(snap):
        items = [f'<li><b>{e(r["name"])}</b> · {e(w["model"])} {e(r.get("model") or w["as_lead"])}'
                 + (f' · {e(w["tools"])} {e(r["tools"])}' if r.get('tools') else '') + (f' <span class="mut">({e(r["source"])})</span>' if r.get('source') else '')
                 + '</li>' for r in (snap or {}).get('roles', [])]
        return '<ul>' + (''.join(items) or f'<li class="mut">{e(w["none"])}</li>') + '</ul>'

    def text(value):
        return f'<pre>{e(value)}</pre>' if value is not None else f'<p class="mut">{e(w["unread"])}</p>'
    out = [f'<section class="deep assign" data-k="assignment"><h3>{e(w["title"])}</h3>',
           '<p class="small">' + '<br>'.join(e(line) for line in report.assignment_lines(done, lang)[1:4]) + '</p>',
           f'<h4>{e(w["start"])}</h4>' + roles(done.get('start'))]
    out.append(f'<h4>{e(w["changes"])} ({len(done["edits"])})</h4><ol class="loop">')
    for edit in done['edits']:
        reason = f'{w["reason"]} «{edit["reason"]}»' if edit.get('reason') else ''
        out.append(f'<li><span class="mut">{e(edit.get("time") or edit.get("at"))}</span> <code>{e(edit["file"])}</code> {e(reason)}'
                   f'<details class="deep-d"><summary>{e(w["before"])} / {e(w["after"])}</summary>'
                   + (text(edit.get('before')) if edit.get('before') is not None else f'<p class="mut">{e(w["absent"])}</p>') + text(edit.get('after'))
                   + '</details></li>')
    out.append('</ol>')
    helper = assignment.HELPER if lang == 'vi' else assignment.HELPER_EN
    changes = [f'<li>{e(w[c["kind"]])} <b>{e(c["name"])}</b> · ' + (e(f'{w["reason"]} «{c["reason"]}»') if c.get('reason') else e(w['no_reason'])) + '</li>'
               for c in done['set_changes']]
    out.append(f'<h4>{e(w["set"])}</h4><ul>' + (''.join(changes) or f'<li class="mut">{e(w["none"])}</li>') + '</ul>')
    out.append(f'<h4>{e(w["end"])}</h4>' + roles(done.get('end')))
    calls = [f'<li><b>{e(helper if r["helper"] else r["role"])}</b>: {r["calls"]} {e(w["times"])} · {e(w["model"])} {e(", ".join(r["models"]) or "-")}</li>'
             for r in done['per_role']]
    out.append(f'<h4>{e(w["calls"])}</h4><ul>' + (''.join(calls) or f'<li class="mut">{e(w["none"])}</li>') + '</ul>')
    last = (done.get('finished') or {}).get('last_text')
    if last: out.append(f'<h4>{e(w["last"])}</h4><pre>{e(last)}</pre>')
    out += [f'<p class="small" data-k="talk-end">{e(line)}</p>' for line in report.outcome_lines(done, lang)]
    if done.get('talk'): out.append(_talk_html(done['talk'], w, e, done))
    return ''.join(out) + '</section>'


def _talk_html(talk, w, e, done=None):
    """L0: the conversation of a sandbox run, one bubble per message in the order it was recorded, grouped by call (HOITHOAI: the rows of a call under
    its delegation, steps folded, "Xem hết" to the whole text): who to whom, when, model; a report with its state
    and tokens; a long text folds. Every recorded word is HTML-escaped here; the AI's words are not translated. Built on the server into the
    block's html, which the plan page already shows: the page script PAGE is not changed (D3)."""
    def who(party):
        party = party or {}
        return w['talk_lead'] if party.get('role') == 'lead' else w['talk_owner'] if party.get('role') == 'session' else party.get('name') or party.get('id') or ''

    def when(at):
        """The stream's time (UTC, "Z") in this machine's time, as the rest of the page shows times; a text that is not a time as it is."""
        import datetime as dt
        try:
            moment = dt.datetime.fromisoformat(str(at))
            return (moment.astimezone() if moment.tzinfo else moment).strftime('%Y-%m-%d %H:%M:%S')
        except (TypeError, ValueError, OverflowError, OSError):
            return str(at or '')[:19].replace('T', ' ')
    done = done or {}
    background = set((done.get('finished') or {}).get('background') or []) | {m.get('call') for m in talk if m.get('background')}

    def link(m):
        if not m.get('sha'): return ''
        query = urllib.parse.urlencode({'plan': done.get('plan') or '', 'project_id': done.get('project_id') or '', 'so': done.get('so') or '', 'sha': m['sha']})
        return f' <a href="/api/whole?{e(query)}" target="_blank" rel="noopener">{e(w["talk_whole"])}</a>'

    def step(m):
        text = ('→ ' if m.get('part') == 'result' else '') + (m.get('text') or '')
        more = f'<details><summary>…</summary><span class="mut">{e(text[300:])}</span></details>' if len(text) > 300 else ''      # the rest, closed
        return f'<li data-talk="buoc"><span class="mut">{e(who(m["from"]))} · {e(when(m.get("at")))}</span> <code>{e(text[:300])}</code>{more}{link(m)}</li>'

    def render(items):
        """Bubbles in order; consecutive steps fold into one closed details; a group nests under its delegation."""
        out, run = [], []

        def flush():
            if run: out.append(f'<li><details class="sbx-steps"><summary>{e(w["talk_steps"].format(n=len(run)))}</summary><ol>{"".join(step(s) for s in run)}</ol></details></li>')
            run.clear()
        for m in items:
            if m.get('part') in ('use', 'result'): run.append(m); continue
            flush()
            if 'items' in m: out.append(bubble(m['head'], f'<ol>{render(m["items"])}</ol>') if m['head'] else f'<li data-call="{e(m["call"])}"><ol>{render(m["items"])}</ol></li>')
            else: out.append(bubble(m))
        flush()
        return ''.join(out)

    def bubble(m, inner=''):
        kind = {'delegate': 'giao', 'return': 'tra', 'send': 'gui'}.get(m['direction'], 'loi')
        meta = [who(m['from']) if m['direction'] == 'internal' else f'{who(m["from"])} → {who(m["to"])}', when(m.get('at'))]
        if m.get('call') in background and m['direction'] in ('delegate', 'return'): meta.append(w['talk_bg'])
        if m.get('model'): meta.append(f'{w["model"]} {m["model"]}')
        if m['direction'] == 'return' and m.get('status'): meta.append(f'{w["talk_state"]} {m["status"]}')
        if m['direction'] == 'return' and m.get('tokens') is not None: meta.append(f'{m["tokens"]} {w["talk_tokens"]}')
        if m['direction'] == 'send' and m.get('is_error'): meta.append(w['talk_error'] + (f' ({m["subtype"]})' if m.get('subtype') else ''))
        if m.get('cut'): meta.append(w['talk_cut'])
        text = m.get('text') or ''
        body = (f'<details class="deep-d"><summary>{e(text[:160])}… <span class="mut">{e(w["talk_more"])}</span></summary><div class="chain-message">{e(text)}</div></details>' if len(text) > 400
                else f'<div class="chain-message">{e(text)}</div>')
        return f'<li data-talk="{kind}" data-direction="{e(m["direction"])}"><p class="b-muc">{e(" · ".join(meta))}</p>{body}{link(m)}{inner}</li>'
    top, group = [], None
    for m in talk:                     # one pass in recorded order: a call's rows nest while adjacent; a resumed call opens a group
        call = m.get('call')           # of its own at its place (under no delegation), so no row moves
        if call and group is not None and group['call'] == call: group['items'].append(m); continue
        lead = m['direction'] == 'delegate'
        group = {'call': call, 'head': m if lead else None, 'items': [] if lead else [m]} if call else None
        top.append(group or m)
    return f'<h4>{e(w["talk"])}</h4><p class="small mut">{e(w["talk_note"])}</p><ol class="run-talk sbx-talk">' + render(top) + '</ol>'


def _assemble():
    """The work page with its parts in place, in the Vietnamese words of the sources (the header in the words of this view)."""
    page = (_TEMPLATE.replace('@@WORK_SCRIPT@@', _WORK_SCRIPT + tracking_host_web.SCRIPT + _STORY_JS).replace('@@WORK_STYLE@@', _WORK_STYLE + tracking_host_web.STYLE)
            .replace('@@HOST_HTML@@', tracking_host_web.HTML).replace('</style></head><body data-view="list">', _STORY_CSS + '</style></head><body data-view="list">', 1))
    return (page.replace('@@SHELL_STYLE@@', tracking_dashboard.SHELL_STYLE).replace('@@SPRITE@@', tracking_dashboard.SPRITE)
            .replace('@@HEADER@@', tracking_dashboard.header_html('work', extra='<span id="health" class="hstat" role="status"></span>', limits_extra=_CONNECTION))
            .replace('@@SHELL_JS@@', tracking_dashboard.SHELL_JS).replace('@@LOCK@@', tracking_dashboard.icon('lock', 'sm'))
            .replace('@@SEARCH@@', tracking_dashboard.icon('search', 'sm')))


def _with_lang(page):
    """The cookie script of the language switch, first inside the page script (the header has the switch's place)."""
    return page.replace('<script>\n(function(){\n', '<script>\n(function(){\n' + tracking_text.SCRIPT, 1)


PAGE = _with_lang(_assemble())
with tracking_text.use('en'):                  # TRANGEN: the English page, built once from the same template
    PAGE_EN = _with_lang(tracking_text.page(_assemble()))
with tracking_text.use('en', None):            # NGONNGU: the English page of an address that names no language
    PAGE_EN_PLAIN = _with_lang(tracking_text.page(_assemble()))
