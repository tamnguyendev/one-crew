"""slack_config: where the phone bell keeps its small files, and the two ids it needs (a channel and the owner's user id; never the token).

Folder: ONECREW_SLACK_HOME when set (tests), else <LOCALAPPDATA>/OneCrew/slack/<16 hex of the state root>: outside the ledger and outside a venv.
config.json holds {"channel": "C...", "user": "U..."}; phase 2 adds sent.json in the same folder."""
import hashlib
import json
import os
import re
import shutil
import uuid
from pathlib import Path

from ..ledger import LedgerError
from . import where

HOME_VARIABLE = 'ONECREW_SLACK_HOME'
CONFIG = 'config.json'
SENT = 'sent.json'
CHANNEL = re.compile(r'[CG][A-Z0-9]{8,14}')
USER = re.compile(r'[UW][A-Z0-9]{8,14}')
BAD_CHANNEL = 'Mã kênh Slack không đúng dạng (C... hay G..., chữ hoa và số)'
BAD_USER = 'Mã người dùng Slack không đúng dạng (U... hay W..., chữ hoa và số)'
NO_FOLDER = 'Không xác định được thư mục cấu hình Slack'
NOT_SAVED = 'Không ghi được cấu hình Slack'
NOT_CLEARED = 'Không xoá được cấu hình Slack'


def check_channel(channel):
    if not isinstance(channel, str) or CHANNEL.fullmatch(channel) is None: raise LedgerError(BAD_CHANNEL)
    return channel


def check_user(user):
    if not isinstance(user, str) or USER.fullmatch(user) is None: raise LedgerError(BAD_USER)
    return user


def base_dir(state_root):
    """The folder of this state root's phone-bell files. Nothing is created here."""
    override = os.environ.get(HOME_VARIABLE)
    if override: return Path(override)
    local = os.environ.get('LOCALAPPDATA')
    if not local: raise LedgerError(NO_FOLDER)
    try:
        root = state_root if state_root is not None else where.default_state_root()
        key = os.path.normcase(os.path.realpath(str(root)))
    except (OSError, ValueError):
        raise LedgerError(NO_FOLDER) from None
    return Path(local) / 'OneCrew' / 'slack' / hashlib.sha256(key.encode('utf-8')).hexdigest()[:16]


def config_path(state_root):
    return base_dir(state_root) / CONFIG


def sent_path(state_root):
    """Phase 2's table of what was already sent; only the path is given here."""
    return base_dir(state_root) / SENT


def load(state_root):
    """{'channel', 'user'} of the saved config, or None when there is none or it is not valid."""
    try:
        value = json.loads(config_path(state_root).read_text(encoding='utf-8-sig'))
        return {'channel': check_channel(value.get('channel')), 'user': check_user(value.get('user'))}
    except (LedgerError, OSError, ValueError, AttributeError):
        return None


def save(state_root, channel, user):
    """Write config.json through a temporary file renamed over it."""
    check_channel(channel)
    check_user(user)
    folder = base_dir(state_root)
    temporary = folder / (CONFIG + '.' + uuid.uuid4().hex + '.tmp')
    try:
        folder.mkdir(parents=True, exist_ok=True)
        temporary.write_text(json.dumps({'channel': channel, 'user': user}, ensure_ascii=False), encoding='utf-8')
        os.replace(temporary, folder / CONFIG)
    except OSError:
        raise LedgerError(NOT_SAVED) from None


def clear(state_root):
    """Remove the config and the sent table with their folder. True when there was a folder."""
    folder = base_dir(state_root)
    if not folder.is_dir(): return False
    try:
        if os.environ.get(HOME_VARIABLE):       # a folder named by hand: only this module's files, then the folder if it is empty
            for entry in folder.iterdir():
                if entry.name in (CONFIG, SENT) or (entry.name.startswith(CONFIG + '.') and entry.name.endswith('.tmp')): entry.unlink()
            try:
                folder.rmdir()
            except OSError:
                pass
        else:
            shutil.rmtree(folder)
    except OSError:
        raise LedgerError(NOT_CLEARED) from None
    return True
