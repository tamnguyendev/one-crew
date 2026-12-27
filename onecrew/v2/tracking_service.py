"""THEODOI46 P1: the background tracking page as its own Task Scheduler task (never OneCrew-Host), one per state root: OneCrew\\Track-<id>."""
import os
import subprocess
import time
from pathlib import Path
from xml.sax.saxutils import escape

from ..ledger import LedgerError
from . import tracking_web

TASK_NAME = 'OneCrew\\Track'
UP_SECONDS = 5.0       # how long `on` waits for the page to answer before it says it is not up
FILE = 'track-task.xml'
SERVICE_PORT = 8746      # the fixed port when tracking.json names none; `track service on --port N` changes it


def _schtasks(*args):
    # its own two helpers: onecrew.host belongs to the v1 closure and is not in the installed package
    done = subprocess.run(['schtasks', *args], capture_output=True, timeout=60, creationflags=0x08000000 if os.name == 'nt' else 0)
    return done.returncode, (done.stdout + done.stderr).decode(errors='replace').strip()


def task_name(state_root):
    return TASK_NAME + '-' + tracking_web.root_id(state_root)[:12]      # a task of one ledger never replaces or removes another's


def _health(state_root, port):
    """/api/health of this ledger's page on `port`, else None."""
    health = tracking_web.identity(f'http://127.0.0.1:{port}/')
    return health if health and tracking_web._same_root(health, state_root) else None


def _pythonw():
    from ..process_core import native_python
    candidate = Path(native_python()).with_name('pythonw.exe')
    return candidate if candidate.is_file() else Path(native_python())


def task_xml(runtime, state_root, port, user=None):
    user = user or (os.environ.get('USERDOMAIN', '') + '\\' + os.environ.get('USERNAME', '')).strip('\\')
    args = subprocess.list2cmdline(['-X', 'utf8', '-m', 'onecrew.console', '--state-root', str(Path(state_root)), 'track', 'serve', '--port', str(int(port)), '--host', '127.0.0.1', '--wait-port'])
    return f'''<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.4" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Description>OneCrew tracking page on 127.0.0.1:{int(port)} (installed on the user's request).</Description></RegistrationInfo>
  <Triggers><LogonTrigger><Enabled>true</Enabled><UserId>{escape(user)}</UserId></LogonTrigger></Triggers>
  <Principals><Principal id="Author"><UserId>{escape(user)}</UserId><LogonType>InteractiveToken</LogonType><RunLevel>LeastPrivilege</RunLevel></Principal></Principals>
  <Settings><MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy><DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries><StartWhenAvailable>true</StartWhenAvailable><ExecutionTimeLimit>PT0S</ExecutionTimeLimit>
    <RestartOnFailure><Interval>PT1M</Interval><Count>3</Count></RestartOnFailure><Enabled>true</Enabled></Settings>
  <Actions Context="Author"><Exec><Command>{escape(str(_pythonw()))}</Command><Arguments>{escape(args)}</Arguments><WorkingDirectory>{escape(str(runtime))}</WorkingDirectory></Exec></Actions>
</Task>
'''


def busy(state_root, port):
    """Whether `port` is held by something that is not the tracking page of this state root."""
    if not tracking_web._port_taken('127.0.0.1', port): return False
    health = tracking_web.identity(f'http://127.0.0.1:{port}/')
    return not (health and tracking_web._same_root(health, state_root))


def change_port(port):
    return f'cổng {port} đang bị chương trình khác dùng. Chọn cổng khác: `onecrew track service on --port <số khác>`'


def install(runtime, state_root):
    port = tracking_web.default_port(state_root)
    if not port:
        raise LedgerError('No fixed port: tracking.json of this state root has none. Run `track service on --port N` once.')
    path = Path(state_root) / FILE
    xml = task_xml(runtime, state_root, port)
    name = task_name(state_root)
    if path.exists():
        _schtasks('/End', '/TN', name)               # another port or package, or the same folder upgraded: the old page stops, else /Run is ignored
    path.write_text(xml, encoding='utf-16')
    code, text = _schtasks('/Create', '/TN', name, '/XML', str(path), '/F')
    if code: raise LedgerError('Task Scheduler refused the track task: ' + text[:400])
    started, _ = _schtasks('/Run', '/TN', name)          # up now, not only at the next logon
    end = time.monotonic() + (UP_SECONDS if started == 0 else 0)
    health, here = _health(state_root, port), tracking_web.version()
    while (health is None or health.get('version') != here) and time.monotonic() < end:
        time.sleep(0.5); health = _health(state_root, port)
    listening = health is not None and health.get('version') == here      # a page of an older package on the port is not this one
    said = {'status': 'installed', 'task': name, 'started': started == 0, 'listening': listening, 'port': port, 'url': f'http://127.0.0.1:{port}/'}
    if health is None: said['note'] = 'tác vụ đã ghi nhưng trang chưa trả lời: xem lại bằng `onecrew track service status`.'
    elif not listening:
        said['note'] = (f'cổng {port} đang do trang theo dõi bản {health.get("version")} trả lời, chưa phải bản đang cài {here}: dừng trang đó '
                        '(`onecrew track stop`, hay đóng chương trình đã mở nó) rồi xem lại bằng `onecrew track service status`.')
    return said


def uninstall(state_root=None):
    name = TASK_NAME if state_root is None else task_name(state_root)
    _schtasks('/End', '/TN', name)           # deleting a task does not stop the page it is running
    code, text = _schtasks('/Delete', '/TN', name, '/F')
    if code and _schtasks('/Query', '/TN', name)[0] == 0:          # still there: never say it is gone
        raise LedgerError('Task Scheduler refused to remove the track task: ' + text[:400])
    if state_root is not None: (Path(state_root) / FILE).unlink(missing_ok=True)       # the task file this module wrote
    return {'status': 'removed' if code == 0 else 'not_installed', 'scheduler': text[:200]}


def status(state_root):
    code, _ = _schtasks('/Query', '/TN', task_name(state_root), '/FO', 'LIST')
    port = tracking_web.default_port(state_root)
    url = f'http://127.0.0.1:{port}/' if port else None
    health = _health(state_root, port) if port else None
    listening = health is not None and health.get('version') == tracking_web.version()      # this ledger's page of this package, nothing else
    held = {'note': change_port(port) + '.'} if port and health is None and busy(state_root, port) else {}
    if health is not None and not listening:
        held = {'note': f'trang đang chạy bản {health.get("version")}, bản đang cài là {tracking_web.version()}: chạy lại `onecrew track service on`.'}
    return {'installed': code == 0, 'port': port, 'url': url, 'listening': listening, **held}
