"""DONRAC47: one scratch folder per plan, removed when the plan ends.

`onecrew plan scratch <plan>` makes the folder and records it in the ledger (plan.scratch); trial files, trial clones, venvs and wheels go there. When the owner accepts or
closes the plan, everything in it goes except what must not: every git repository or worktree (whole, whatever its state), a ledger a project is using, anything a
process is using, anything marked `.onecrew-keep`. Links and junctions are removed as links and never followed. A folder that was not made by OneCrew is only listed.
The cleanup never changes the result of the acceptance; what is left shows in `plan digest` and on the tracking page.
"""
import contextlib
import hashlib
import json
import os
import re
import shutil
import sqlite3
import stat
import sys
import tempfile
import uuid
from pathlib import Path

from ..ledger import LedgerError

MARK = '.onecrew-scratch.json'
KEEP = '.onecrew-keep'
LOCK = '.onecrew-lock'
TRASH = '.xoa-'                       # a unit already judged and renamed: a cut cleanup is finished by the next run
HOME_NAME = 'thu-tam'
MIN_FREE_GB = 10
SHOWN = 20
GENERATED = ('.log', '.out', '.err', '.tmp', '.pyc', '.whl', '.tar', '.patch', '.diff')      # loose files right in the scratch folder that may go


def say(text):
    """Vietnamese on stderr, also on a pipe with a legacy code page. Never raises: a closed stderr never fails what was recorded."""
    try:
        try:
            print(text, file=sys.stderr, flush=True)
        except UnicodeEncodeError:
            sys.stderr.buffer.write((text + '\n').encode('utf-8')); sys.stderr.buffer.flush()
    except Exception:                                    # noqa: BLE001
        pass


# ---- paths -----------------------------------------------------------------------------------------------------------------

def _long(path):
    """The path for file calls: on Windows with the \\\\?\\ prefix, so a path over 259 characters works."""
    text = os.path.abspath(str(path))
    if os.name != 'nt' or text.startswith('\\\\?\\'): return text
    return '\\\\?\\UNC\\' + text[2:] if text.startswith('\\\\') else '\\\\?\\' + text


def _norm(path):
    text = os.path.realpath(str(path))
    if text.startswith('\\\\?\\UNC\\'): text = '\\\\' + text[8:]
    elif text.startswith('\\\\?\\'): text = text[4:]
    return os.path.normcase(text)


def _within(child, parent):
    return child == parent or child.startswith(parent.rstrip(os.sep) + os.sep)


def _linked(path):
    """A symlink, a junction or any other reparse point, a mount point; True also when it cannot be read (never follow what is unknown)."""
    try:
        st = os.lstat(_long(path))
    except OSError:
        return True
    if os.name != 'nt' and os.path.ismount(path): return True                  # another file system mounted there is not this folder's content
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, 'st_file_attributes', 0) & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0x400))


def _crooked(path):
    """True when any part of the path, parents too, is a link or junction or cannot be looked at. A part that is not there yet is fine."""
    whole = Path(os.path.abspath(str(path)))
    for part in [*reversed(whole.parents), whole][1:]:           # the drive or root itself is not looked at
        try: st = os.lstat(_long(part))
        except FileNotFoundError: return False
        except OSError: return True
        if stat.S_ISLNK(st.st_mode) or getattr(st, 'st_file_attributes', 0) & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0x400): return True
    return False


class _Changed(Exception):
    """The scratch folder or one of its parents is no longer what was checked."""


def _stamp(folder):
    """Who each part of the path is (device, file number), parents too; None when a part is a link or cannot be looked at."""
    if _crooked(folder): return None
    whole = Path(os.path.abspath(str(folder)))
    try: return [(st.st_dev, st.st_ino) for st in (os.lstat(_long(part)) for part in [*reversed(whole.parents), whole][1:])]
    except OSError: return None


def _entries(path):
    with os.scandir(_long(path)) as found:
        return sorted((entry.name for entry in found), key=str.casefold)


def home(project, state_root):
    """Where the scratch folders of this ledger are: ONECREW_SCRATCH_ROOT, else `thu-tam` beside the state root, else (that place is inside the project, the
    ledger or a git repository, where it would dirty a tree) `ocw-thu` in the temp folder."""
    wanted = os.environ.get('ONECREW_SCRATCH_ROOT')
    path = Path(os.path.abspath(wanted)) if wanted else Path(os.path.realpath(str(state_root))).parent / HOME_NAME
    project, state_root, real = _norm(project), _norm(state_root), _norm(path)
    repo = any(os.path.lexists(os.path.join(str(p), '.git')) for p in (Path(real), *Path(real).parents))
    if _within(real, project) or _within(real, state_root) or repo:
        if wanted: raise LedgerError('ONECREW_SCRATCH_ROOT is inside the project, the ledger or a git repository; choose another place.')
        return Path(os.path.realpath(tempfile.gettempdir())) / 'ocw-thu'
    return path


def _identity(state_root, task):
    """This plan of this ledger: the same from the main checkout and from any worktree of the project."""
    return hashlib.sha256('\0'.join((_norm(state_root), task)).encode('utf-8', 'surrogatepass')).hexdigest()[:16]


def folder_for(project, state_root, task, name):
    """The one folder of this plan of this ledger. Reads and writes nothing."""
    safe = re.sub(r'[^A-Za-z0-9._-]+', '_', name)[:24].strip('.') or 'viec'
    return home(project, state_root) / f'{safe}-{_identity(state_root, task)[:12]}'


def _plain(path):
    """A real file that stands where it says: not a link, not a folder, and it can be looked at."""
    return not _linked(path) and os.path.isfile(_long(path))


def _marked(folder, identity, record):
    """The mark agrees with the row the ledger holds for exactly this folder. A mark alone proves nothing: it can be copied, linked or written by anyone."""
    mark = os.path.join(str(folder), MARK)
    if not record or not record.get('mark') or not _plain(mark): return False
    here = os.path.normcase(os.path.abspath(str(folder)))
    try:
        with open(_long(mark), encoding='utf-8') as handle: found = json.load(handle)
        return (found.get('id') == identity and found.get('code') == record['mark']
                and os.path.normcase(str(found.get('path'))) == here == os.path.normcase(str(record['path'])))
    except (OSError, ValueError, AttributeError, KeyError):
        return False


def _trusted(state_root, task, path):
    """For the hooks: the folder is registered for this plan as made by OneCrew, is there, is reached through no link and carries the matching mark. Reads only."""
    try:
        conn = sqlite3.connect((Path(state_root) / 'ledger.sqlite3').resolve().as_uri() + '?mode=ro', uri=True, timeout=2)
        try: rows = conn.execute("SELECT payload FROM events WHERE task_id=? AND kind='plan.scratch' ORDER BY seq", (task,)).fetchall()
        finally: conn.close()
        record = None
        for row in rows:
            data = json.loads(row[0])
            if data.get('path') == str(path) and (record or {}).get('kind') != 'listed': record = data
        return bool(record and record.get('kind') in ('home', 'owned') and not _crooked(path) and os.path.isdir(_long(path))
                    and _marked(path, _identity(state_root, task), record))
    except (sqlite3.Error, OSError, ValueError, AttributeError, TypeError):
        return False


# ---- records -----------------------------------------------------------------------------------------------------------------

def _plan(ledger, name):
    from . import plan as plans
    with ledger.transaction() as conn:
        return plans.anchor_events(ledger, conn, name)


def _records(ledger, state):
    """{path: record} of the plan.scratch events of this plan, in order."""
    found = {}
    for event in ledger.events(state['task_id']):
        if event['kind'] == 'plan.scratch':
            if found.get(event['payload']['path'], {}).get('kind') != 'listed': found[event['payload']['path']] = event['payload']      # once listed, always
    return found


def _emit(ledger, state, kind, payload):
    from . import plan as plans
    with ledger.transaction(write=True) as conn:
        plans.emit(ledger, conn, state['task_id'], kind, payload)


def _refusal(ledger, folder):
    """Why this folder must not be cleaned at all, or None. It never holds or lies in the project, the ledger or the running OneCrew; it is not, and does not hold,
    the user's folder or the temp folder; it is not an attached project or ledger (one INSIDE it is a trial, judged with its ledger)."""
    from . import where
    real = _norm(folder)
    if Path(real) == Path(real).parent: return 'là gốc ổ đĩa'
    for parent in Path(os.path.abspath(str(folder))).parents:      # what keeps a tree also keeps everything under it
        has = lambda name: os.path.lexists(_long(parent / name))
        if has('.git') or (has('HEAD') and has('objects') and has('refs')): return 'nằm trong một kho git'
        if has('ledger.sqlite3') or has(KEEP): return 'nằm trong thư mục sổ hay thư mục được đánh dấu giữ'
    for path, why in ((ledger.project, 'dự án'), (ledger.state_root, 'sổ'), (sys.prefix, 'bộ chạy OneCrew'),
                      (Path(sys.executable).parent, 'bộ chạy OneCrew'), (Path(__file__).parents[1], 'mã OneCrew đang chạy')):
        if _within(real, _norm(path)) or _within(_norm(path), real): return f'trùng với {why}'
    for path, why in ((Path.home(), 'thư mục người dùng'), (tempfile.gettempdir(), 'thư mục tạm của máy')):
        if _within(_norm(path), real): return f'là hoặc chứa {why}'
    try:
        registry = where.registry_file()
        if registry.exists(): json.loads(registry.read_text(encoding='utf-8-sig'))
        attached = where._read_registry(registry)
    except (OSError, ValueError):
        return 'không đọc được danh sách dự án đã gắn'
    if any(real in (_norm(project), _norm(state_root)) for project, state_root in attached.items()): return 'là dự án hay sổ đã gắn OneCrew'
    return None


def scratch(ledger, name, add=None):
    """Make (or print again) the folder of a plan; `add` records one more folder: made by OneCrew when it does not exist yet, else only listed."""
    state = _plan(ledger, name)
    if state.get('accepted') or state.get('closed'):
        raise LedgerError(f'Plan {state["name"]} is {state["status"]}: it takes no new scratch folder.')
    identity = _identity(ledger.state_root, state['task_id'])
    path = Path(os.path.abspath(add)) if add else folder_for(ledger.project, ledger.state_root, state['task_id'], state['name'])
    records, code = _records(ledger, state), None
    if add:
        own = folder_for(ledger.project, ledger.state_root, state['task_id'], state['name'])
        if _marked(own, identity, records.get(str(own))) and _within(_norm(path), _norm(own)):
            return {'plan': state['name'], 'path': str(path), 'kind': 'home', 'note': 'Đã nằm trong thư mục thử của kế hoạch.'}
    if _crooked(path): raise LedgerError(f'{path} is a link or goes through a link or junction; it is not taken.')
    if not os.path.lexists(_long(path)):
        refused = _refusal(ledger, path)
        if refused: raise LedgerError(f'Cannot make {path}: {refused}.')
        os.makedirs(_long(path.parent), exist_ok=True)
        try: os.mkdir(_long(path))                            # fails when somebody made it meanwhile: it is not ours, nothing is put in it
        except FileExistsError: raise LedgerError(f'{path} appeared while it was being made; it is not taken and nothing was written there. Run the command again.')
        code = uuid.uuid4().hex
        with open(_long(path / MARK), 'x', encoding='utf-8') as handle:
            json.dump({'id': identity, 'plan': state['name'], 'path': str(path), 'code': code}, handle)
    if not os.path.isdir(_long(path)): raise LedgerError(f'{path} is not a folder; it is not taken.')
    before = records.get(str(path))
    owned = (before or {}).get('kind') != 'listed' and bool(code or _marked(path, identity, before))      # made now, or registered and still marked
    if not add and not owned: raise LedgerError(f'{path} exists and was not made by OneCrew for this plan; move it away.')
    kind = ('owned' if add else 'home') if owned else 'listed'
    record = {'plan': state['name'], 'path': str(path), 'kind': kind, 'project': str(ledger.project)}
    if owned: record['mark'] = code or before['mark']
    if not before or (before['kind'], before.get('mark')) != (kind, record.get('mark')):
        _emit(ledger, state, 'plan.scratch', record)
        if state.get('approved'):                             # the hooks read the exported file: the registered folder becomes writable there
            try:
                from . import active_plan
                active_plan.export(ledger, name)
            except Exception:                                 # noqa: BLE001 - the folder is made and recorded either way
                say('Chưa xuất lại được active plan; thư mục thử sẽ được ghi vào khi phiên mở lại.')
    note = ('OneCrew dọn thư mục này khi chủ nghiệm thu hoặc đóng kế hoạch; kho git trong đó được giữ.' if owned else
            'Thư mục này có từ trước, không chứng minh được do kế hoạch tạo: OneCrew chỉ liệt kê, không xóa.')
    return {'plan': state['name'], 'path': str(path), 'kind': kind, 'note': note}


# ---- what must stay ----------------------------------------------------------------------------------------------------------

def _used_ledger(directory, root):
    """Why the ledger in `directory` must stay, or None: a project outside the folder points to it, or the owner approved a plan there for a project outside."""
    from . import where
    here = _norm(directory)
    outside = lambda project: not _within(_norm(project), _norm(root))          # also a project that is not there right now (another drive, moved)
    try:
        registry = where.registry_file()
        if registry.exists(): json.loads(registry.read_text(encoding='utf-8-sig'))       # unreadable: nothing is known, the ledger stays
        for project, state_root in where._read_registry(registry).items():
            if _norm(state_root) == here and outside(project): return f'sổ mà dự án {project} đang dùng'
        conn = sqlite3.connect((Path(directory) / 'ledger.sqlite3').resolve().as_uri() + '?mode=ro', uri=True, timeout=2)
        try:
            tasks = conn.execute('SELECT project_path, id FROM tasks').fetchall()
            approved = {row[0] for row in conn.execute("SELECT DISTINCT task_id FROM events WHERE kind='plan.approved'")}
        finally:
            conn.close()
    except (sqlite3.Error, OSError, ValueError):
        return 'sổ không đọc được'
    for project, task in tasks:
        if not outside(project): continue
        configured = where.configured_state_root(project)
        if configured is not None and _norm(configured) == here: return f'sổ mà dự án {project} đang dùng'
        if task in approved: return f'sổ có kế hoạch chủ đã duyệt cho dự án {project}'
    return None


def _keepers(root, loose=True):
    """{path: why it stays}; links are never followed. A `.onecrew-keep` mark anywhere keeps the whole folder. A directory that holds `.git` (folder, file or link)
    or is shaped like a bare repository stays whole: nothing here judges what a repository holds. What cannot be listed stays."""
    root = str(root)
    kept, stack = {}, [(root, None)]                             # (directory, the repository it lies in)
    while stack:
        here, repo = stack.pop()
        try:
            names = _entries(here)
            if KEEP in names: kept[root] = f'được đánh dấu giữ (.onecrew-keep) ở {os.path.relpath(here, root)}: giữ cả thư mục'
            low = {name.casefold() for name in names}
            if not repo and ('.git' in low or {'head', 'objects', 'refs'} <= low):
                repo = here
                kept[here] = f'kho git, giữ nguyên ({_human(_size(here, every=True))}); không cần thì tự xóa'
            if not repo and 'ledger.sqlite3' in names:
                beside = [os.path.join(here, n) for n in names if n.startswith('ledger.sqlite3')]
                why = 'sổ có liên kết' if any(_linked(p) for p in beside) else _used_ledger(here, root)
                if why: kept.setdefault(here, why)
            if here == root and loose:                                  # a file somebody left there by hand looks like any other: only generated kinds go
                for name in set(names) - {MARK, LOCK, KEEP}:
                    file = os.path.join(here, name)
                    if _plain(file) and not name.lower().endswith(GENERATED):
                        kept[file] = 'tệp để rời, không phải loại máy sinh'
            for name in names:
                child = os.path.join(here, name)
                if not _linked(child) and os.path.isdir(_long(child)): stack.append((child, repo))
        except (OSError, ValueError) as error:
            kept[repo or here] = 'không kiểm được: ' + type(error).__name__
    return kept


# ---- in use --------------------------------------------------------------------------------------------------------------------

def _mine(process):
    """Whether this /proc entry is a process of this user; yes when that cannot be told, no when it has ended."""
    try:
        status = (process / 'status').read_text(errors='replace')
        # these are never readable by their own user and are there in every SSH login: counted, nothing would ever be cleaned there
        name = re.search(r'^Name:\t(.*)$', status, re.M)
        if name and name[1] in ('(sd-pam)', 'sshd', 'sshd-session', 'ssh-agent'): return False
        return int(re.search(r'^Uid:\s+\d+\s+(\d+)', status, re.M)[1]) == os.geteuid()
    except (FileNotFoundError, ProcessLookupError): return False
    except (OSError, TypeError): return True


def _busy_paths():
    """Programs running from, and (not on Windows) working or open files of, the processes of this user. On Windows an open file or a working folder is found by
    the rename that comes before the delete."""
    found = set()
    if os.name != 'nt' and not os.path.isdir('/proc/self/fd'): return None      # nothing can be told: the caller keeps everything
    if os.name == 'nt':
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        ids, used = (wintypes.DWORD * 8192)(), wintypes.DWORD()
        if not ctypes.WinDLL('psapi').EnumProcesses(ids, ctypes.sizeof(ids), ctypes.byref(used)): return found
        for pid in ids[:used.value // ctypes.sizeof(wintypes.DWORD)]:
            handle = kernel.OpenProcess(0x1000, False, pid)
            if not handle: continue
            text, size = ctypes.create_unicode_buffer(32768), wintypes.DWORD(32768)
            if kernel.QueryFullProcessImageNameW(handle, 0, text, ctypes.byref(size)): found.add(_norm(text.value))
            kernel.CloseHandle(handle)
        return found
    for process in Path('/proc').glob('[0-9]*'):
        try:
            links = [process / 'cwd', process / 'exe', *(process / 'fd').iterdir()]
        except OSError:
            if _mine(process): return None             # what this user's process holds open is unknown: the caller keeps everything
            continue
        for link in links:
            try:
                target = os.readlink(link)
            except FileNotFoundError:
                continue
            except OSError:
                if _mine(process): return None
                continue
            if target.startswith('/'): found.add(os.path.normcase(target))
    return found


# ---- delete --------------------------------------------------------------------------------------------------------------------

def _delete(path, errors):
    """Delete a file, a link (the link only) or a tree; returns the bytes freed. An error is noted and the rest goes on."""
    full = _long(path)
    freed = 0
    try:
        st = os.lstat(full)
        if _linked(path):
            try: os.unlink(full)
            except OSError: os.rmdir(full)
        elif stat.S_ISDIR(st.st_mode):
            for name in _entries(path): freed += _delete(os.path.join(str(path), name), errors)
            try: os.rmdir(full)
            except PermissionError: os.chmod(full, stat.S_IRWXU); os.rmdir(full)
        else:
            try: os.unlink(full)
            except PermissionError: os.chmod(full, stat.S_IWRITE | stat.S_IREAD); os.unlink(full)        # git objects are read-only
            if st.st_nlink <= 1: freed += st.st_size
    except FileNotFoundError:
        pass
    except OSError as error:
        errors.append(f'{type(error).__name__}: {path}')
    return freed


def _size(path, every=False):
    total, stack = 0, [str(path)]
    while stack:
        here = stack.pop()
        try:
            st = os.lstat(_long(here))
            if _linked(here): continue
            if stat.S_ISDIR(st.st_mode): stack += [os.path.join(here, n) for n in _entries(here)]
            elif every or st.st_nlink <= 1: total += st.st_size
        except OSError:
            continue
    return total


def _sweep(folder, kept, busy, result, dry_run, same, top=True):
    """Delete what is under `folder` except the kept directories and what holds them."""
    for name in _entries(folder):
        if top and name in (MARK, LOCK): continue
        if _linked(folder): result['kept'].append({'path': folder, 'why': 'đã thành liên kết: không đụng'}); return
        path = os.path.join(folder, name)
        held = {os.path.normcase(k): why for k, why in kept.items()}
        if os.path.normcase(path) in held: result['kept'].append({'path': path, 'why': held[os.path.normcase(path)]}); continue
        if any(k.startswith(os.path.normcase(path) + os.sep) for k in held):
            if _linked(path): result['kept'].append({'path': path, 'why': 'liên kết dẫn tới thư mục phải giữ'}); continue
            _sweep(path, kept, busy, result, dry_run, same, top=False); continue
        if not _linked(path):
            real = _norm(path)
            if any(_within(used, real) for used in busy):
                result['kept'].append({'path': path, 'why': 'đang có tiến trình dùng'}); continue
        if dry_run:
            result['removed'].append(path); result['freed_bytes'] += _size(path); continue
        if not _linked(path) and os.path.isdir(_long(path)) and _keepers(path, loose=False):     # asked again: it may have appeared since the walk
            result['kept'].append({'path': path, 'why': 'vừa có thứ phải giữ bên trong'}); continue
        target = os.path.join(folder, TRASH + uuid.uuid4().hex + os.path.splitext(name)[1])      # always renamed first, whatever its name says: that is the in-use probe
        if not same(): raise _Changed
        try:
            os.rename(_long(path), _long(target))       # fails on Windows while a file is open or a process works inside: nothing is half deleted
        except FileNotFoundError:
            continue
        except OSError:
            result['kept'].append({'path': path, 'why': 'đang mở hoặc bị khóa'}); continue
        errors = []
        if not same(): raise _Changed
        result['freed_bytes'] += _delete(target, errors)
        if os.path.lexists(_long(target)): result['kept'].append({'path': target, 'why': 'chưa xóa hết (' + (errors or ['bị khóa'])[0][:160] + ')'})
        else: result['removed'].append(path)


class _Lock:
    """One cleanup of a folder at a time: an OS lock on a file inside the marked folder (nothing outside it is written), gone with the process that holds it."""
    def __init__(self, folder):
        self.path, self.handle = os.path.join(str(folder), LOCK), None

    def __enter__(self):
        if os.path.lexists(_long(self.path)) and not _plain(self.path): return False      # never opened through a link
        try: handle = open(_long(self.path), 'a+b')
        except OSError: return False
        try:
            if os.name == 'nt':
                import msvcrt
                handle.seek(0); msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            handle.close()
            return False
        self.handle = handle
        return True

    def __exit__(self, *exc):
        if self.handle is None: return
        self.handle.close()                          # closing releases the lock


def _clean_folder(ledger, state, record, busy, result, dry_run, listed):
    path = record['path']
    keep = lambda why: result['kept'].append({'path': path, 'why': why})
    if not os.path.lexists(_long(path)): return
    if _crooked(path): return keep('đường dẫn đi qua liên kết hay junction: không đụng')
    here = os.path.normcase(os.path.abspath(path))
    if any(_within(here, os.path.normcase(os.path.abspath(o))) or _within(_norm(path), _norm(o)) for o in listed): return keep('nằm trong thư mục chỉ liệt kê')
    if record['kind'] not in ('home', 'owned'): return keep('thư mục có từ trước, không chứng minh được do kế hoạch tạo: chỉ liệt kê')
    if not _marked(path, _identity(ledger.state_root, state['task_id']), record): return keep('mất hoặc sai dấu của OneCrew: không đụng')
    made_in = _norm(record['project'])                      # the checkout it was recorded from: never part of what goes
    if _within(made_in, _norm(path)) and os.path.isdir(_long(record['project'])): return keep('chứa dự án đã ghi thư mục này')
    refused = _refusal(ledger, path)
    if refused: return keep(refused)
    first, identity = _stamp(path), _identity(ledger.state_root, state['task_id'])
    same = lambda: first is not None and _stamp(path) == first and _marked(path, identity, record) and not _refusal(ledger, path) and not os.path.lexists(_long(os.path.join(path, KEEP)))      # asked again before each delete
    changed = 'thư mục thử, thư mục cha hay việc nó được gắn đã đổi sau khi kiểm: dừng, giữ lại'
    lock = os.path.join(path, LOCK)
    if os.path.lexists(_long(lock)) and not _plain(lock): return keep('tệp khóa không phải tệp thường: không đụng')
    if not dry_run:                      # asked before the lock file is made: a folder that stays whole gets nothing written into it
        whole = _keepers(path)
        if path in whole: return keep(whole[path]) if os.path.lexists(_long(path)) else None
    made, mine, swept = not os.path.lexists(_long(lock)), False, False
    try:
        with (contextlib.nullcontext(True) if dry_run else _Lock(path)) as mine:
            if not os.path.lexists(_long(path)): return
            if not mine: return keep('đang có lệnh dọn khác')
            if {_norm(path), _norm(os.path.join(path, MARK))} & busy: return keep('đang có tiến trình dùng')
            kept = _keepers(path)
            if path in kept: return keep(kept[path])
            for other in listed:                          # recorded as not ours, wherever it lies
                if not os.path.lexists(_long(other)): continue
                spelled = _within(os.path.normcase(os.path.abspath(other)), here)
                if not (spelled or _within(_norm(other), _norm(path))): continue
                if _crooked(other) or not spelled: return keep('một thư mục chỉ liệt kê đi qua liên kết tới đây: giữ cả thư mục')
                kept[os.path.join(path, os.path.relpath(os.path.abspath(other), os.path.abspath(path)))] = 'thư mục chỉ liệt kê nằm bên trong'
            before = len(result['kept'])
            try: _sweep(path, kept, busy, result, dry_run, same)
            except _Changed: return keep(changed)
            empty = not dry_run and len(result['kept']) == before
            swept = True
    finally:                             # left early: the lock file this run made goes again, unless the folder changed or must now stay whole
        if made and mine and not swept and not dry_run and same() and path not in _keepers(path) and _plain(lock):
            with contextlib.suppress(OSError): os.unlink(_long(lock))
    if dry_run: return
    if not same(): return keep(changed)
    try:                                             # after the lock is released: its file goes with the mark
        if empty and set(_entries(path)) <= {MARK, LOCK}:
            for name in _entries(path): os.unlink(_long(os.path.join(path, name)))
            os.rmdir(_long(path))
        elif os.path.lexists(_long(os.path.join(path, LOCK))):
            os.unlink(_long(os.path.join(path, LOCK)))
    except FileNotFoundError:
        pass
    except OSError as error:
        keep('còn thư mục rỗng: ' + type(error).__name__)


def clean(ledger, name, *, dry_run=False, trigger='manual'):
    """Preview (any plan) or clean (accepted or closed plan) the recorded folders. A real run writes one plan.cleaned event."""
    state = _plan(ledger, name)
    if not dry_run and not (state.get('accepted') or state.get('closed')):
        raise LedgerError(f'Cannot clean {state["name"]}: the plan is {state["status"]}; only an accepted or closed plan is cleaned (--dry-run previews).')
    records = _records(ledger, state)
    result = {'plan': state['name'], 'dry_run': bool(dry_run), 'trigger': trigger, 'folders': list(records), 'removed': [], 'kept': [], 'freed_bytes': 0}
    if not records: return result
    busy = _busy_paths()
    listed = [r['path'] for r in records.values() if r['kind'] == 'listed']
    for record in records.values():
        try:
            if busy is None:
                if os.path.lexists(_long(record['path'])): result['kept'].append({'path': record['path'], 'why': 'máy này không kiểm được tiến trình đang dùng'})
                continue
            _clean_folder(ledger, state, record, busy, result, dry_run, listed)
        except OSError as error:
            result['kept'].append({'path': record['path'], 'why': 'lỗi khi dọn: ' + type(error).__name__})
    if not dry_run:
        _emit(ledger, state, 'plan.cleaned', {'plan': state['name'], 'project': str(ledger.project), 'trigger': trigger, 'freed_bytes': result['freed_bytes'],
                                              'removed': len(result['removed']), 'kept': result['kept'][:SHOWN], 'kept_count': len(result['kept'])})
    return result


def _human(size):
    return f'{size / 1073741824:.1f} GB' if size >= 1073741824 else f'{size / 1048576:.1f} MB'


def render(result):
    if not result['folders']: return f'{result["plan"]}: không có thư mục thử nào được ghi.'
    head = 'Xem trước (chưa xóa gì), sẽ dọn' if result['dry_run'] else 'Đã dọn'
    lines = [f'{head} {_human(result["freed_bytes"])} ({len(result["removed"])} mục) của {result["plan"]}.']
    if result['dry_run']: lines += [f'  - {p}' for p in result['removed'][:SHOWN]]
    if result['kept']:
        lines.append(f'Còn giữ {len(result["kept"])} mục:')
        shown = result['kept'] if result['dry_run'] else result['kept'][:SHOWN]
        lines += [f'  - {k["path"]}: {k["why"]}' for k in shown]
        if len(shown) < len(result['kept']): lines.append(f'  ... xem đủ: onecrew plan cleanup {result["plan"]} --dry-run')
    return '\n'.join(lines)


def after_end(ledger, name):
    """Called once the acceptance or the closing is recorded. Never raises; silent when the plan has no scratch folder. ONECREW_NO_AUTO_CLEAN=1 skips it."""
    if os.environ.get('ONECREW_NO_AUTO_CLEAN'): return
    try:
        state = _plan(ledger, name)
        if not _records(ledger, state): return
        say(f'Đang dọn thư mục thử của {state["name"]} (lỗi ở bước này không đổi kết quả vừa ghi)...')
        say(render(clean(ledger, name, trigger='end')))
    except Exception as error:                                # noqa: BLE001 - the cleanup never fails what was recorded
        say(f'Chưa dọn được ({type(error).__name__}); chạy lại: onecrew plan cleanup {name}')


# ---- what is left, the reminder, the low disk --------------------------------------------------------------------------------

def leftovers(state_root):
    """One line for plan digest and the tracking page: ended plans whose recorded folders still exist; '' when none or unreadable. Reads only."""
    try:
        conn = sqlite3.connect((Path(state_root) / 'ledger.sqlite3').resolve().as_uri() + '?mode=ro', uri=True, timeout=2)
        try:
            rows = conn.execute("SELECT task_id, kind, payload FROM events WHERE kind IN ('plan.scratch','plan.cleaned','plan.accepted','plan.closed') ORDER BY seq").fetchall()
        finally:
            conn.close()
        folders, ended, last = {}, set(), {}
        for task, kind, payload in rows:
            if kind in ('plan.accepted', 'plan.closed'): ended.add(task); continue
            data = json.loads(payload)
            if kind == 'plan.scratch': folders.setdefault(task, {})[data['path']] = data['plan']
            else: last[task] = data
        left = []
        for task, paths in folders.items():
            present = [p for p in paths if os.path.lexists(_long(p))]
            if task not in ended or not present: continue
            count = (last.get(task) or {}).get('kept_count') or len(present)
            left.append(f'{paths[present[0]]} ({count} mục)')
        if not left: return ''
        more = f' và {len(left) - 5} việc nữa' if len(left) > 5 else ''
        return f'Còn rác: {", ".join(left[:5])}{more}. Xem: onecrew plan cleanup <tên> --dry-run'
    except (sqlite3.Error, OSError, ValueError, KeyError, TypeError):
        return ''


def low_disk(*paths):
    """One warning line when a drive the work writes to has less than ONECREW_MIN_FREE_GB (10) free, else ''. Never blocks, never raises; silent inside a
    verifier (a check that runs verdicts of its own must not get a line that depends on the machine)."""
    if os.environ.get('ONECREW_VERIFIER'): return ''
    try:
        limit = float(os.environ.get('ONECREW_MIN_FREE_GB') or MIN_FREE_GB)
        low = {}
        for path in (*paths, tempfile.gettempdir()):
            free = shutil.disk_usage(str(path)).free / 1073741824
            if free < limit: low[os.path.splitdrive(os.path.abspath(str(path)))[0] or str(path)] = free
        if not low: return ''
        return ('Cảnh báo: ổ sắp đầy (' + ', '.join(f'{drive} còn {free:.1f} GB' for drive, free in low.items()) + f', ngưỡng {limit:g} GB); '
                'việc nặng có thể hỏng giữa chừng. Vẫn chạy tiếp.')
    except (OSError, ValueError):
        return ''


def hook_note(plan, root, only_existing=False):
    """The reminder for the lead: where this plan's trial files go. None on any error (a hook never locks the session)."""
    try:
        path = folder_for(plan.get('project') or root, plan['state_root'], plan['anchor_task'], plan['plan'])
        if _crooked(path): return None
        there = os.path.lexists(_long(path))
        if (there or only_existing) and not _trusted(plan['state_root'], plan['anchor_task'], path): return None
        return (f'Tệp thử, bản clone, venv, gói của {plan["plan"]} để trong {path} (lệnh `onecrew plan scratch {plan["plan"]}` tạo và ghi sổ); '
                'ghi điều này vào lời giao vai. OneCrew dọn thư mục đó khi chủ nghiệm thu.')
    except Exception:                                    # noqa: BLE001
        return None
