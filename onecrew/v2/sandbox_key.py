"""sandbox_key (contract LUUKHOA): the Claude key of the docker sandbox, stored once in Windows Credential Manager and reused until it is
past the owner's days, refused by Anthropic, or replaced by the owner.

Store (decision D1): one generic credential, target TARGET, persisted on this machine only (CRED_PERSIST_LOCAL_MACHINE, never roaming). The
key is the credential blob; the time it was stored, the number of days it may be used and the time it was refused sit in the credential's
comment as JSON, never the key. Nothing is written to a file. Credential Manager protects the entry per Windows account, not per program.
Order (decision D2): KeySource.obtain(environ): inside an AI session it refuses before the store is read; TOKEN_VARIABLE in environ is used
once (the store is neither read nor written, as in release 39); else a stored key within its days and not refused; else ask().
Ask (decision D3): only at a terminal; runs `claude setup-token`, reads the key with hidden input (getpass), clears the screen, then
L (store it, then 1-365 days, no default) or M (use it once, store nothing); five wrong answers in a row end it with nothing stored.
Refused (decision D4): the docker backend calls KeySource.mark_refused() when the lead's result line has api_error_status 401 or 403 and
the key came from the store or was just stored; only the same key is marked, never one stored since.
Verbs (decision D5): `onecrew sandbox key show|new|forget`; show never prints the key.
The key is never in a file, an argv, a child's environment, a log line, a printed text or an exception text (Refused texts hold reasons only)."""
import ctypes
import getpass as _getpass
import hashlib
import json
import math
import os
import subprocess
import sys
import time

TARGET = 'OneCrew/sandbox-claude-key'
TOKEN_VARIABLE = 'ONECREW_SBX_CLAUDE_TOKEN'           # the same names as sandbox_docker (which imports this module)
AI_SESSION_MARKERS = ('CLAUDECODE', 'CLAUDE_CODE_CHILD_SESSION', 'CLAUDE_CODE_ENTRYPOINT', 'ONECREW_ACTOR')
CRED_TYPE_GENERIC = 1
CRED_PERSIST = 2            # CRED_PERSIST_LOCAL_MACHINE: this machine only, not roaming
ERROR_NOT_FOUND = 1168
DAY = 86400
MIN_DAYS, MAX_DAYS = 1, 365
MAX_TRIES = 5
REVOKE_HINT = ('Revoke the old key at claude.ai: Settings > Claude Code (the bin next to it), or Settings > Account, "Where you\'re '
               'logged in".')


class Refused(Exception):
    """The key cannot be had now; the text says why and never holds a key."""


class Entry:
    """A stored entry: the key (only through key()) and its facts."""

    def __init__(self, key, stored_at, days, refused_at=None):
        self._key, self.stored_at, self.days, self.refused_at = key, stored_at, days, refused_at

    def __repr__(self): return f'<Entry stored_at={self.stored_at} days={self.days} refused_at={self.refused_at} key hidden>'
    __str__ = __repr__

    def key(self): return self._key

    def facts(self): return {'stored_at': self.stored_at, 'days': self.days, 'refused_at': self.refused_at}


def digest(key):
    return hashlib.sha256(str(key).encode('utf-8')).digest()


# ---- Windows Credential Manager -------------------------------------------------------------------------------------------------------
class _CREDENTIAL(ctypes.Structure):
    _fields_ = [('Flags', ctypes.c_uint32), ('Type', ctypes.c_uint32), ('TargetName', ctypes.c_wchar_p), ('Comment', ctypes.c_wchar_p),
                ('LastWritten', ctypes.c_uint64), ('CredentialBlobSize', ctypes.c_uint32), ('CredentialBlob', ctypes.c_void_p),
                ('Persist', ctypes.c_uint32), ('AttributeCount', ctypes.c_uint32), ('Attributes', ctypes.c_void_p),
                ('TargetAlias', ctypes.c_wchar_p), ('UserName', ctypes.c_wchar_p)]


class WindowsCredentialApi:
    """CredWriteW / CredReadW / CredDeleteW of advapi32 through ctypes (no package). Errors become Refused with the Windows error number."""

    def __init__(self):
        if os.name != 'nt': raise Refused(f'the key store is Windows Credential Manager: on this system set {TOKEN_VARIABLE} for one run')
        self.advapi = ctypes.WinDLL('advapi32', use_last_error=True)

    def write(self, target, blob, comment):
        data = blob.encode('utf-8')
        buffer = ctypes.create_string_buffer(data, len(data))
        try:
            cred = _CREDENTIAL(Type=CRED_TYPE_GENERIC, TargetName=target, Comment=comment, CredentialBlobSize=len(data),
                               CredentialBlob=ctypes.cast(buffer, ctypes.c_void_p), Persist=CRED_PERSIST, UserName='onecrew')
            if not self.advapi.CredWriteW(ctypes.byref(cred), 0):
                raise Refused(f'Credential Manager refused the write (error {ctypes.get_last_error()})')
        finally:
            ctypes.memset(buffer, 0, len(data))     # the copy made for the call is wiped

    def read(self, target):
        """(blob text, comment) or None when there is no entry."""
        pointer = ctypes.POINTER(_CREDENTIAL)()
        if not self.advapi.CredReadW(target, CRED_TYPE_GENERIC, 0, ctypes.byref(pointer)):
            error = ctypes.get_last_error()
            if error == ERROR_NOT_FOUND: return None
            raise Refused(f'Credential Manager refused the read (error {error})')
        try:
            cred = pointer.contents
            blob = ctypes.string_at(cred.CredentialBlob, cred.CredentialBlobSize).decode('utf-8', 'replace') if cred.CredentialBlobSize else ''
            return blob, cred.Comment or ''
        finally:
            self.advapi.CredFree(pointer)

    def delete(self, target):
        """True when an entry was deleted, False when there was none."""
        if self.advapi.CredDeleteW(target, CRED_TYPE_GENERIC, 0): return True
        error = ctypes.get_last_error()
        if error == ERROR_NOT_FOUND: return False
        raise Refused(f'Credential Manager refused the delete (error {error})')


class CredentialStore:
    """The key store: read / write / mark_refused / forget on one target. api: an object with write(target, blob, comment),
    read(target) -> (blob, comment) or None, delete(target) -> bool (default WindowsCredentialApi, made at the first use)."""

    def __init__(self, target=TARGET, api=None):
        self.target = target
        self._api = api

    @property
    def api(self):
        if self._api is None: self._api = WindowsCredentialApi()
        return self._api

    def read(self):
        found = self.api.read(self.target)
        if found is None: return None
        blob, comment = found
        try:
            facts = json.loads(comment or '{}')
        except ValueError:
            facts = {}
        if not isinstance(facts, dict): facts = {}
        return Entry(blob, facts.get('stored_at'), facts.get('days'), facts.get('refused_at'))

    def write(self, key, days, now):
        self.api.write(self.target, key, json.dumps({'stored_at': now, 'days': days, 'refused_at': None}))

    def mark_refused(self, now, only=None):
        """Keep the key, set refused_at. only: the sha256 of the key meant (digest()); another key stored since is left as it is.
        False when there is no entry or it holds another key."""
        entry = self.read()
        if entry is None or (only is not None and digest(entry.key()) != only): return False
        self.api.write(self.target, entry.key(), json.dumps(dict(entry.facts(), refused_at=now)))
        return True

    def forget(self):
        return self.api.delete(self.target)


def good_days(days):
    return isinstance(days, int) and not isinstance(days, bool) and MIN_DAYS <= days <= MAX_DAYS


def good_time(when):
    """A finite number of seconds (a stored_at read back from the comment; NaN or Infinity would never expire)."""
    return isinstance(when, (int, float)) and not isinstance(when, bool) and math.isfinite(when)


def usable(entry, now):
    """None when the stored entry may be used now, else the reason (never the key)."""
    if entry is None: return 'no stored key'
    if entry.refused_at is not None: return 'the stored key was refused by Anthropic (401/403)'
    if not good_days(entry.days) or not good_time(entry.stored_at) or entry.stored_at > now + DAY:
        return 'the stored key has no valid date or number of days'
    if now >= entry.stored_at + entry.days * DAY: return f'the stored key is past its {entry.days} days'
    if not entry.key(): return 'the stored key is empty'
    return None


def ai_marker(environ):
    return next((name for name in AI_SESSION_MARKERS if name in environ), None)


def good_shape(key):
    """One word of 20-400 printable ASCII characters (no space)."""
    return 20 <= len(key) <= 400 and all(33 <= ord(c) < 127 for c in key)


def find_claude(environ):
    """The Claude CLI argv, found the way every other caller finds it (claude_cli: PATH first, then the usual install places)."""
    from . import claude_cli
    try:
        return claude_cli.cli_argv(environ)
    except Exception as error:
        raise Refused('the Claude CLI was not found; run `claude setup-token` yourself, then `onecrew sandbox key new` ('
                      + str(error)[:200] + ')') from None


# ---- asking the owner (D3) ------------------------------------------------------------------------------------------------------------
class Terminal:
    """What ask() needs from the owner's window; every part can be replaced in a test."""

    def __init__(self, stdin=None, out=None, getpass=None, run=None, clear=None, environ=None):
        self.stdin = stdin if stdin is not None else sys.stdin
        self.out = out if out is not None else sys.stdout
        self.getpass = getpass if getpass is not None else _getpass.getpass
        self.environ = os.environ if environ is None else environ
        self.run = run if run is not None else self._run_setup_token
        self.clear = clear if clear is not None else self._clear_screen

    def child_environ(self):
        """The environment of a child of this window: never TOKEN_VARIABLE (a key set for one run stays out of every child)."""
        return {k: v for k, v in self.environ.items() if k != TOKEN_VARIABLE}

    def _run_setup_token(self):
        """`claude setup-token` in this window (it opens the sign-in page and prints the key on the screen, which clear() then wipes)."""
        argv = find_claude(self.environ) + ['setup-token']
        try:
            subprocess.run(argv, env=self.child_environ())
        except OSError as error:
            raise Refused(f'claude setup-token did not start ({type(error).__name__}); run it yourself, then onecrew sandbox key new') from None

    def _clear_screen(self):
        try:
            subprocess.run('cls' if os.name == 'nt' else 'clear', shell=True, env=self.child_environ())
        except OSError:
            self.say('\n' * 60)

    def say(self, text): print(text, file=self.out, flush=True)

    def line(self, prompt):
        self.out.write(prompt)
        self.out.flush()
        got = self.stdin.readline()
        if not got: raise Refused('no answer (end of input): nothing stored')
        return got.strip()

    def secret(self, prompt):
        try:
            return (self.getpass(prompt) or '').strip()
        except EOFError:
            raise Refused('no key pasted (end of input): nothing stored') from None


def ask(store, old, now, terminal=None):
    """Ask the owner for a new key in their own window: (key, stored). Refused (nothing stored) when stdin or the output is not a terminal
    (setup-token prints the key: never into a redirected file or pipe) or after five wrong answers in a row to one question.
    old: the entry being replaced, or None."""
    t = terminal if terminal is not None else Terminal()
    if not all(hasattr(stream, 'isatty') and stream.isatty() for stream in (t.stdin, t.out)):
        raise Refused('a new Claude key is needed and this is not a terminal (input and output): run `onecrew sandbox key new` in your own '
                      'PowerShell window, without a redirect')
    if old is not None: t.say(f'A new Claude key is needed: {usable(old, now) or "you asked for one"}.')
    t.say('claude setup-token opens the sign-in page and prints a key; copy it, then paste it here.')
    try:            # setup-token prints the key on the screen: it is cleared however this part ends (pasted, 5 bad pastes, EOF, Ctrl+C)
        t.run()
        for _ in range(MAX_TRIES):
            key = t.secret('Paste the key (it is not shown): ')
            if good_shape(key): break
            t.say('That is not one key (one word, 20-400 printable characters). Paste it again.')
        else:
            raise Refused(f'no key pasted after {MAX_TRIES} tries: nothing stored')
    finally:
        t.clear()
    for _ in range(MAX_TRIES):
        choice = t.line('L = store it on this machine and reuse it; M = use it once, store nothing. Type L or M: ').upper()
        if choice in ('L', 'M'): break
        t.say('Type L or M.')
    else:
        raise Refused(f'no L or M after {MAX_TRIES} tries: nothing stored')
    if choice == 'M':
        t.say('The key is used for this run only; nothing is stored.')
        return key, False
    for _ in range(MAX_TRIES):
        answer = t.line(f'After how many days must a new key be asked ({MIN_DAYS}-{MAX_DAYS})? ')
        if answer.isascii() and answer.isdigit() and good_days(int(answer)): break
        t.say(f'A whole number from {MIN_DAYS} to {MAX_DAYS}.')
    else:
        raise Refused(f'no number of days after {MAX_TRIES} tries: nothing stored')
    store.write(key, int(answer), now)
    t.say(f'Stored in Windows Credential Manager ({store.target}) on this machine for {int(answer)} days.')
    if old is not None: t.say('The old key is replaced. ' + REVOKE_HINT)
    return key, True


# ---- where the docker backend takes the key from (D2, D4) -----------------------------------------------------------------------------
class KeySource:
    """store, ask (store, old entry, now) -> (key, stored) and clock can be replaced in a test."""

    def __init__(self, store=None, ask=None, clock=None):
        self.store = store if store is not None else CredentialStore()
        self._ask = ask if ask is not None else (lambda store, old, now: globals()['ask'](store, old, now))
        self.clock = clock if clock is not None else time.time
        self._given = None      # the sha256 of the key handed out from the store (or just stored): only that key is ever marked refused

    def obtain(self, environ):
        """(key, source) with source 'variable', 'store', 'asked' (and stored) or 'once'; raises Refused (with the reason) otherwise."""
        marker = ai_marker(environ)
        if marker: raise Refused(f'running inside an AI session ({marker} is set): the stored key is not read')
        if TOKEN_VARIABLE in environ:                 # used once: taken out of the mapping; the store is neither read nor written
            key = environ.pop(TOKEN_VARIABLE)
            if not key: raise Refused(f'{TOKEN_VARIABLE} is set but empty: set the key, or remove the variable to use the stored key')
            return key, 'variable'
        now = self.clock()
        entry = self.store.read()
        if usable(entry, now) is None:
            self._given = digest(entry.key())
            return entry.key(), 'store'
        key, stored = self._ask(self.store, entry, now)
        if stored: self._given = digest(key)
        return key, ('asked' if stored else 'once')

    def mark_refused(self):
        """Mark the stored key refused, only when it is still the key this source handed out. True when marked."""
        if self._given is None: return False
        return self.store.mark_refused(self.clock(), only=self._given)


# ---- onecrew sandbox key show | new | forget (D5) --------------------------------------------------------------------------------------
def day_text(when):
    try:
        return time.strftime('%Y-%m-%d %H:%M', time.localtime(when))
    except (TypeError, ValueError, OverflowError, OSError):
        return None


def show(store, now):
    """What is stored, never the key."""
    entry = store.read()
    if entry is None: return {'stored': False, 'target': store.target}
    why_not = usable(entry, now)
    renew = entry.stored_at + entry.days * DAY if good_days(entry.days) and good_time(entry.stored_at) else None
    return {'stored': True, 'target': store.target, 'stored_at': entry.stored_at, 'days': entry.days, 'refused_at': entry.refused_at,
            'stored_on': day_text(entry.stored_at), 'ask_again_on': day_text(renew) if renew is not None else None,
            'usable': why_not is None, 'why_not': why_not}


def main(argv, environ=None, store=None, terminal=None, clock=None, out=None):
    """`onecrew sandbox key show|new|forget`. JSON out; exit 0 done, 1 not done, 2 refused (AI session, wrong words)."""
    environ = os.environ if environ is None else environ
    out = out if out is not None else sys.stdout
    words = list(argv)
    if len(words) != 1 or words[0] not in ('show', 'new', 'forget'):
        print('usage: onecrew sandbox key show|new|forget', file=out)
        return 2
    marker = ai_marker(environ)
    if marker:
        print(f'refused: running inside an AI session ({marker} is set); the key store is used only in your own PowerShell window', file=out)
        return 2
    store = store if store is not None else CredentialStore()
    now = (clock or time.time)()
    try:
        if words[0] == 'show':
            print(json.dumps(show(store, now), ensure_ascii=False, indent=2), file=out)
        elif words[0] == 'forget':
            print(json.dumps({'forgotten': store.forget(), 'target': store.target}), file=out)
        else:
            _, stored = ask(store, store.read(), now, terminal)
            print(json.dumps({'stored': stored, 'target': store.target}), file=out)
        return 0
    except Refused as error:
        print(f'refused: {error}', file=out)
        return 1
