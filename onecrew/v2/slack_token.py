"""slack_token: the Slack bot token of the phone bell, kept in Windows Credential Manager (one generic credential, this machine only).

The token is never in a file, an argv, a child's environment, a log line, a printed text or an exception text: every failure text is fixed.
Reading it, or asking whether it exists, is refused inside an AI session before the store is touched."""
import ctypes
import getpass as _getpass
import os
import re
import warnings

from ..ledger import LedgerError
from . import ownership

TARGET = 'OneCrew Slack bot token'
CRED_TYPE_GENERIC = 1
CRED_PERSIST = 2            # CRED_PERSIST_LOCAL_MACHINE: this machine only, not roaming
ERROR_NOT_FOUND = 1168
BODY = re.compile(r'[A-Za-z0-9-]+')
NOT_WINDOWS = 'Kho token Slack chỉ có trên Windows (Credential Manager)'
READ_FAILED = 'Không đọc được token Slack từ Credential Manager'
WRITE_FAILED = 'Không ghi được token Slack vào Credential Manager'
DELETE_FAILED = 'Không xoá được token Slack khỏi Credential Manager'
BAD_SHAPE = 'Chuỗi nhập không đúng dạng token bot Slack (xoxb-...)'
NOT_ENTERED = 'Không nhận được token Slack'


def valid_shape(token):
    """'xoxb-' first, then only letters, digits and '-', 20 to 200 characters in all."""
    return isinstance(token, str) and 20 <= len(token) <= 200 and token.startswith('xoxb-') and BODY.fullmatch(token) is not None


class _CREDENTIAL(ctypes.Structure):
    _fields_ = [('Flags', ctypes.c_uint32), ('Type', ctypes.c_uint32), ('TargetName', ctypes.c_wchar_p), ('Comment', ctypes.c_wchar_p),
                ('LastWritten', ctypes.c_uint64), ('CredentialBlobSize', ctypes.c_uint32), ('CredentialBlob', ctypes.c_void_p),
                ('Persist', ctypes.c_uint32), ('AttributeCount', ctypes.c_uint32), ('Attributes', ctypes.c_void_p),
                ('TargetAlias', ctypes.c_wchar_p), ('UserName', ctypes.c_wchar_p)]


class CredStore:
    """advapi32 CredReadW / CredWriteW / CredDeleteW through ctypes. Every failure is a fixed LedgerError text with no Windows detail."""

    def __init__(self, target=TARGET):
        self.target = target
        self._advapi = None

    def _api(self):
        if os.name != 'nt': raise LedgerError(NOT_WINDOWS)
        if self._advapi is None: self._advapi = ctypes.WinDLL('advapi32', use_last_error=True)
        return self._advapi

    def read(self):
        """The token text, or None when there is none. Refuses inside an AI session first, so a direct call of the store is refused too."""
        ownership.refuse_in_ai_session('Reading the Slack token')
        try:
            api = self._api()
            pointer = ctypes.POINTER(_CREDENTIAL)()
            if not api.CredReadW(self.target, CRED_TYPE_GENERIC, 0, ctypes.byref(pointer)):
                if ctypes.get_last_error() == ERROR_NOT_FOUND: return None
                raise LedgerError(READ_FAILED)
            try:
                cred = pointer.contents
                return ctypes.string_at(cred.CredentialBlob, cred.CredentialBlobSize).decode('utf-8') if cred.CredentialBlobSize else None
            finally:
                api.CredFree(pointer)
        except LedgerError:
            raise
        except Exception:
            raise LedgerError(READ_FAILED) from None

    def write(self, token):
        try:
            api = self._api()
            data = token.encode('utf-8')
            buffer = ctypes.create_string_buffer(data, len(data))
            try:
                cred = _CREDENTIAL(Type=CRED_TYPE_GENERIC, TargetName=self.target, CredentialBlobSize=len(data),
                                   CredentialBlob=ctypes.cast(buffer, ctypes.c_void_p), Persist=CRED_PERSIST, UserName='onecrew')
                if not api.CredWriteW(ctypes.byref(cred), 0): raise LedgerError(WRITE_FAILED)
            finally:
                ctypes.memset(buffer, 0, len(data))
        except LedgerError:
            raise
        except Exception:
            raise LedgerError(WRITE_FAILED) from None

    def delete(self):
        """True when an entry was deleted, False when there was none."""
        try:
            api = self._api()
            if api.CredDeleteW(self.target, CRED_TYPE_GENERIC, 0): return True
            if ctypes.get_last_error() == ERROR_NOT_FOUND: return False
            raise LedgerError(DELETE_FAILED)
        except LedgerError:
            raise
        except Exception:
            raise LedgerError(DELETE_FAILED) from None


STORE = CredStore()


def _store(store):
    return store if store is not None else STORE


def read(store=None):
    """The token, or None. Inside an AI session this refuses BEFORE the store is read."""
    ownership.refuse_in_ai_session('Reading the Slack token')
    return _store(store).read()


def exists(store=None):
    """True when a token is stored; the token itself is not returned. Refused inside an AI session before the store is read."""
    ownership.refuse_in_ai_session('Reading the Slack token')
    return _store(store).read() is not None


def write(token, store=None):
    if not isinstance(token, str) or not token: raise LedgerError(BAD_SHAPE)
    _store(store).write(token)


def forget_local(store=None):
    """Remove the stored token from this machine. True when there was one."""
    return _store(store).delete()


def prompt_token(getpass=_getpass.getpass):
    """Ask once for the token with hidden input; the text typed is never repeated, not even in the refusal."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', _getpass.GetPassWarning)         # no hidden input available: refuse, never echo the token
            token = (getpass('Dán token bot Slack (xoxb-..., không hiện ra): ') or '').strip()
    except Exception:
        raise LedgerError(NOT_ENTERED) from None
    if not valid_shape(token): raise LedgerError(BAD_SHAPE)
    return token
