"""slack_config: where the phone bell keeps its small files, and the two ids it needs (a channel and the owner's user id; never the token).

Folder: <LOCALAPPDATA>/OneCrew/slack/<16 hex of the state root>: outside the ledger and outside a venv. No variable moves it elsewhere.
config.json holds {"channel": "C...", "user": "U..."}; phase 2 adds sent.json in the same folder."""
import ctypes
import hashlib
import json
import os
import re
import shutil
import uuid
from pathlib import Path

from ..ledger import LedgerError
from . import where

CONFIG = 'config.json'
SENT = 'sent.json'
CHANNEL = re.compile(r'[CG][A-Z0-9]{8,14}')
USER = re.compile(r'[UW][A-Z0-9]{8,14}')
BAD_CHANNEL = 'Mã kênh Slack không đúng dạng (C... hay G..., chữ hoa và số)'
BAD_USER = 'Mã người dùng Slack không đúng dạng (U... hay W..., chữ hoa và số)'
NO_FOLDER = 'Không xác định được thư mục cấu hình Slack'
NOT_SAVED = 'Không ghi được cấu hình Slack'
NOT_CLEARED = 'Không xoá được cấu hình Slack'
NOT_REAL = 'LOCALAPPDATA khác thư mục thật của tài khoản: tác vụ hẹn giờ sẽ không thấy cấu hình. Chạy lệnh trong terminal thường'


def check_channel(channel):
    if not isinstance(channel, str) or CHANNEL.fullmatch(channel) is None: raise LedgerError(BAD_CHANNEL)
    return channel


def check_user(user):
    if not isinstance(user, str) or USER.fullmatch(user) is None: raise LedgerError(BAD_USER)
    return user


def base_dir(state_root):
    """The folder of this state root's phone-bell files. Nothing is created here."""
    local = os.environ.get('LOCALAPPDATA')
    if not local: raise LedgerError(NO_FOLDER)
    try:
        root = state_root if state_root is not None else where.default_state_root()
        key = os.path.normcase(os.path.realpath(str(root)))
    except (OSError, ValueError):
        raise LedgerError(NO_FOLDER) from None
    return Path(local) / 'OneCrew' / 'slack' / hashlib.sha256(key.encode('utf-8')).hexdigest()[:16]


def real_local():
    """The account's own LocalAppData folder as Windows reports it (FOLDERID_LocalAppData), or None when Windows does not say."""
    try:
        guid = ctypes.create_string_buffer(uuid.UUID('F1B32785-6FBA-4FCF-9D55-7B8E7F157091').bytes_le, 16)
        pointer = ctypes.c_wchar_p()
        if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(guid), 0, None, ctypes.byref(pointer)) != 0: return None
        value = pointer.value
        ctypes.windll.ole32.CoTaskMemFree(pointer)
        return value
    except (OSError, AttributeError, ValueError):
        return None


def require_real_local():
    """Refuse when LOCALAPPDATA is not the account's real folder: the scheduled task would look in a different folder."""
    real = real_local()
    local = os.environ.get('LOCALAPPDATA')
    if not real or not local: raise LedgerError(NOT_REAL)
    try:
        same = os.path.normcase(os.path.realpath(real)) == os.path.normcase(os.path.realpath(local))
    except (OSError, ValueError):
        same = False
    if not same: raise LedgerError(NOT_REAL)


def config_path(state_root):
    return base_dir(state_root) / CONFIG


def sent_path(state_root):
    """Phase 2's table of what was already sent; only the path is given here."""
    return base_dir(state_root) / SENT


def load(state_root):
    """{'channel', 'user', 'threads'} of the saved config (threads: True only when the file says so), or None when there is none or it is not valid."""
    try:
        value = json.loads(config_path(state_root).read_text(encoding='utf-8-sig'))
        found = {'channel': check_channel(value.get('channel')), 'user': check_user(value.get('user')), 'threads': value.get('threads') is True}
        found['threads_channel'] = check_channel(value['threads_channel']) if value.get('threads_channel') is not None else None
        if value.get('replies') is True: found['replies'] = True
        return found
    except (LedgerError, OSError, ValueError, AttributeError):
        return None


def save(state_root, channel, user):
    """Write config.json through a temporary file renamed over it."""
    check_channel(channel)
    check_user(user)
    folder = base_dir(state_root)
    temporary = folder / (CONFIG + '.' + uuid.uuid4().hex + '.tmp')
    try:
        old = load(state_root) or {}
        saved = {'channel': channel, 'user': user}
        if old.get('threads') is True: saved['threads'] = True          # a new setup keeps the threads switch; with it off the file has no extra key
        if old.get('threads_channel'): saved['threads_channel'] = old['threads_channel']
        if old.get('replies'): saved['replies'] = True
        folder.mkdir(parents=True, exist_ok=True)
        temporary.write_text(json.dumps(saved, ensure_ascii=False), encoding='utf-8')
        os.replace(temporary, folder / CONFIG)
    except OSError:
        raise LedgerError(NOT_SAVED) from None


def set_threads(state_root, on, threads_channel=None):
    """Switch the threads; threads_channel: a channel for threads only (None keeps the saved one)."""
    if threads_channel is not None: check_channel(threads_channel)
    old = load(state_root)
    if old is None: raise LedgerError('Chưa cấu hình Slack: chạy slack setup trước')
    folder = base_dir(state_root)
    temporary = folder / (CONFIG + '.' + uuid.uuid4().hex + '.tmp')
    saved = {'channel': old['channel'], 'user': old['user']}
    if on: saved['threads'] = True
    if threads_channel or old.get('threads_channel'): saved['threads_channel'] = threads_channel or old['threads_channel']
    if old.get('replies'): saved['replies'] = True
    _replace(temporary, folder, saved)


def set_replies(state_root, on):
    """Switch the reading of the owner's thread replies on or off; the key is written only when on. Every other key stays as it is."""
    old = load(state_root)
    if old is None: raise LedgerError('Chưa cấu hình Slack: chạy slack setup trước')
    folder = base_dir(state_root)
    saved = {key: value for key, value in old.items() if value and key != 'replies'}
    if on: saved['replies'] = True
    _replace(folder / (CONFIG + '.' + uuid.uuid4().hex + '.tmp'), folder, saved)


def _replace(temporary, folder, saved):
    try:
        temporary.write_text(json.dumps(saved, ensure_ascii=False), encoding='utf-8')
        os.replace(temporary, folder / CONFIG)
    except OSError:
        raise LedgerError(NOT_SAVED) from None


def clear(state_root):
    """Remove the config and the sent table with their folder. True when there was a folder."""
    folder = base_dir(state_root)
    if not folder.is_dir(): return False
    try:
        shutil.rmtree(folder)       # the folder is this module's own (named by a hash of the state root), nothing else lives in it
    except OSError:
        raise LedgerError(NOT_CLEARED) from None
    return True
